from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from contexthub.app import AppContext, load_app_context
from contexthub.config import build_app_paths, ensure_state_dirs, write_config
from contexthub.db.repositories import MetadataRepository
from contexthub.db.sqlite import initialize_database
from contexthub.enums import ResourceType, SourceStatus, SourceType
from contexthub.ingestion.manager import ingest_source
from contexthub.ingestion.manifest_scan import scan_manifests
from contexthub.ingestion.resolver import canonicalize_source, default_alias
from contexthub.mcp.server import serve_stdio
from contexthub.models import AddSourceRequest, ProjectConfig
from contexthub.runtime.locking import ContextHubLockError, project_index_lock
from contexthub.runtime.logging import configure_logging
from contexthub.ui.prompts import choose_dependencies, choose_dependency_source_strategy
from contexthub.ui.tables import render_sources_table
from contexthub.vector.lancedb_store import LanceVectorStore

app = typer.Typer(help="ContextHub CLI")
console = Console()
SCHEMA_PATH = Path(__file__).resolve().parent / "db" / "schema.sql"


def _get_context(project_root: Path | None) -> AppContext:
    return load_app_context(project_root)


@app.command()
def init(project_root: Path = typer.Option(Path.cwd(), "--project-root"), name: str | None = None) -> None:
    root = project_root.resolve()
    paths = build_app_paths(root)
    ensure_state_dirs(paths)
    config = ProjectConfig(project_name=name or root.name)
    write_config(paths, config)
    initialize_database(paths.metadata_db_path, SCHEMA_PATH)
    metadata = MetadataRepository(paths.metadata_db_path)
    metadata.ensure_project(str(root), config.project_name)
    metadata.set_app_state("index_generation", str(
        config.index_generation), config.created_at)
    gitignore = root / ".gitignore"
    existing = gitignore.read_text(
        encoding="utf-8") if gitignore.exists() else ""
    if ".contexthub/" not in existing:
        gitignore.write_text(existing + ("\n" if existing and not existing.endswith(
            "\n") else "") + ".contexthub/\n", encoding="utf-8")
    console.print(
        f"[green]Initialized ContextHub in {paths.state_dir}[/green]")


@app.command()
def status(project_root: Path | None = typer.Option(None, "--project-root")) -> None:
    context = _get_context(project_root)
    console.print(render_sources_table(context.metadata.list_sources()))


@app.command()
def add(
    source: str,
    path: bool = typer.Option(False, "--path"),
    url: bool = typer.Option(False, "--url"),
    git: bool = typer.Option(False, "--git"),
    alias: str | None = None,
    package: str | None = None,
    version: str | None = None,
    resource_type: ResourceType = typer.Option(
        ResourceType.LOCAL_CODE, "--resource-type"),
    scope_tag: str | None = None,
    project_root: Path | None = typer.Option(None, "--project-root"),
) -> None:
    selected = [path, url, git]
    if sum(selected) != 1:
        raise typer.BadParameter(
            "Exactly one of --path, --url, or --git is required")
    source_type = SourceType.LOCAL_DIR if path else SourceType.URL_DOCS if url else SourceType.GIT_REPO
    context = _get_context(project_root)
    vector_store = LanceVectorStore(context.paths.vector_dir)
    canonical_uri, local_path = canonicalize_source(
        source, source_type, context.project_root)
    alias_value = alias or default_alias(source, source_type)
    scope_value = scope_tag or f"{alias_value}-scope"
    project_id = context.metadata.ensure_project(
        str(context.project_root), context.config.project_name)
    request = AddSourceRequest(
        source=local_path or source,
        source_type=source_type,
        alias=alias_value,
        package=package,
        version=version,
        resource_type=resource_type,
        scope_tag=scope_value,
    )
    try:
        with project_index_lock(context.paths.locks_dir):
            source_id = context.metadata.register_source(
                project_id=project_id,
                alias=alias_value,
                source_type=source_type.value,
                resource_type=resource_type.value,
                canonical_uri=canonical_uri,
                local_path=local_path,
                package_name=package,
                version=version,
                scope_tag=scope_value,
                status=SourceStatus.INDEXING,
            )
            result = ingest_source(context, vector_store, request, source_id)
    except ContextHubLockError as exc:
        raise typer.Exit(str(exc)) from exc
    console.print(
        f"[green]Added source {result['source_id']} ({result['chunks']} chunks)[/green]")


@app.command()
def remove(source_id: str, project_root: Path | None = typer.Option(None, "--project-root")) -> None:
    context = _get_context(project_root)
    vector_store = LanceVectorStore(context.paths.vector_dir)
    with project_index_lock(context.paths.locks_dir):
        vector_store.delete_by_source(source_id)
        context.metadata.delete_source(source_id)
    console.print(f"[yellow]Removed source {source_id}[/yellow]")


@app.command()
def update(source_id: str, project_root: Path | None = typer.Option(None, "--project-root")) -> None:
    context = _get_context(project_root)
    source = context.metadata.get_source(source_id)
    if source is None:
        raise typer.BadParameter(f"Unknown source id: {source_id}")
    source_type = SourceType(source.source_type)
    request = AddSourceRequest(
        source=source.local_path or source.canonical_uri,
        source_type=source_type,
        alias=source.alias,
        package=source.package_name,
        version=source.version,
        resource_type=source.resource_type,
        scope_tag=source.scope_tag,
    )
    vector_store = LanceVectorStore(context.paths.vector_dir)
    with project_index_lock(context.paths.locks_dir):
        context.metadata.update_source_status(source_id, SourceStatus.INDEXING)
        result = ingest_source(context, vector_store, request, source_id)
    console.print(f"[green]Updated source {result['source_id']}[/green]")


@app.command()
def scan(project_root: Path | None = typer.Option(None, "--project-root")) -> None:
    context = _get_context(project_root)
    vector_store = LanceVectorStore(context.paths.vector_dir)
    candidates = scan_manifests(context.project_root)
    project_id = context.metadata.ensure_project(
        str(context.project_root), context.config.project_name)
    context.metadata.record_manifest_entries(project_id, candidates)
    selected = choose_dependencies(candidates)
    if not selected:
        console.print("[yellow]No dependencies selected.[/yellow]")
        return
    indexed = 0
    skipped = 0
    try:
        with project_index_lock(context.paths.locks_dir):
            for dependency in selected:
                source = choose_dependency_source_strategy(dependency)
                if not source:
                    skipped += 1
                    continue
                source_path = Path(source)
                if source_path.exists():
                    source_type = SourceType.LOCAL_DIR
                else:
                    source_type = SourceType.GIT_REPO if source.endswith(
                        '.git') or 'github.com' in source else SourceType.URL_DOCS
                alias_value = dependency['package_name']
                scope_value = f"{alias_value}-docs"
                canonical_uri, local_path = canonicalize_source(
                    source, source_type, context.project_root)
                request = AddSourceRequest(
                    source=local_path or source,
                    source_type=source_type,
                    alias=alias_value,
                    package=dependency['package_name'],
                    version=dependency.get('declared_version'),
                    resource_type=ResourceType.DEPENDENCY_DOCS if source_type == SourceType.URL_DOCS else ResourceType.DEPENDENCY_SOURCE if source_type == SourceType.GIT_REPO else ResourceType.LOCAL_CODE,
                    scope_tag=scope_value,
                )
                source_id = context.metadata.register_source(
                    project_id=project_id,
                    alias=alias_value,
                    source_type=source_type.value,
                    resource_type=request.resource_type.value,
                    canonical_uri=canonical_uri,
                    local_path=local_path,
                    package_name=dependency['package_name'],
                    version=dependency.get('declared_version'),
                    scope_tag=scope_value,
                    status=SourceStatus.INDEXING,
                )
                ingest_source(context, vector_store, request, source_id)
                console.print(
                    f"[green]Indexed {dependency['package_name']} from {source}[/green]")
                indexed += 1
    except ContextHubLockError as exc:
        raise typer.Exit(str(exc)) from exc
    console.print(
        f"[green]Dependency scan complete. Indexed: {indexed}, skipped: {skipped}[/green]")


@app.command()
def serve(project_root: Path | None = typer.Option(None, "--project-root"), transport: str = typer.Option("stdio", "--transport")) -> None:
    if transport != "stdio":
        raise typer.BadParameter(
            "Only stdio transport is implemented in this milestone")
    context = _get_context(project_root)
    vector_store = LanceVectorStore(context.paths.vector_dir)
    serve_stdio(context, vector_store)


@app.callback()
def main(verbose: bool = typer.Option(False, "--verbose")) -> None:
    configure_logging(verbose)
