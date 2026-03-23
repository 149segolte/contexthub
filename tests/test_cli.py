from pathlib import Path
import asyncio
from unittest.mock import patch

from typer.testing import CliRunner

from contexthub.cli import app
from contexthub.mcp.server import build_server
from contexthub.app import load_app_context
from contexthub.vector.lancedb_store import LanceVectorStore


runner = CliRunner()


def test_init_and_status(tmp_path: Path) -> None:
    result = runner.invoke(app, ["init", "--project-root", str(tmp_path)])
    assert result.exit_code == 0
    assert (tmp_path / ".contexthub" / "config.toml").exists()

    status_result = runner.invoke(
        app, ["status", "--project-root", str(tmp_path)])
    assert status_result.exit_code == 0
    assert "ContextHub Sources" in status_result.output


def test_build_mcp_server(tmp_path: Path) -> None:
    result = runner.invoke(app, ["init", "--project-root", str(tmp_path)])
    assert result.exit_code == 0

    context = load_app_context(tmp_path)
    vector_store = LanceVectorStore(context.paths.vector_dir)
    server = build_server(context, vector_store)

    tools = {tool.name for tool in asyncio.run(server.list_tools())}
    resources = {str(resource.uri)
                 for resource in asyncio.run(server.list_resources())}

    assert "search_context" in tools
    assert "list_available_knowledge" in tools
    assert "contexthub://sources" in resources


def test_scan_indexes_selected_dependencies(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(
        '{"dependencies": {"astro": "^2.5.5", "svelte": "^3.54.0"}}',
        encoding="utf-8",
    )
    result = runner.invoke(app, ["init", "--project-root", str(tmp_path)])
    assert result.exit_code == 0

    with patch("contexthub.cli.choose_dependencies", return_value=[
        {
            "package_name": "astro",
            "declared_version": "^2.5.5",
            "ecosystem": "npm",
            "dependency_type": "prod",
            "manifest_path": "package.json",
        }
    ]), patch("contexthub.cli.choose_dependency_source_strategy", return_value=str(tmp_path)), patch("contexthub.cli.SourceType", __import__("contexthub.enums", fromlist=["SourceType"]).SourceType):
        scan_result = runner.invoke(
            app, ["scan", "--project-root", str(tmp_path)])

    assert scan_result.exit_code == 0
    status_result = runner.invoke(
        app, ["status", "--project-root", str(tmp_path)])
    assert "astro" in status_result.output
    assert "local_dir" in status_result.output or "url_docs" in status_result.output


def test_removed_alias_can_be_reindexed(tmp_path: Path) -> None:
    result = runner.invoke(app, ["init", "--project-root", str(tmp_path)])
    assert result.exit_code == 0

    add_result = runner.invoke(
        app,
        ["add", str(tmp_path), "--path", "--alias", "astro",
         "--project-root", str(tmp_path)],
    )
    assert add_result.exit_code == 0

    context = load_app_context(tmp_path)
    source_id = context.metadata.list_sources()[0].id

    remove_result = runner.invoke(
        app, ["remove", source_id, "--project-root", str(tmp_path)])
    assert remove_result.exit_code == 0

    readd_result = runner.invoke(
        app,
        ["add", str(tmp_path), "--path", "--alias", "astro",
         "--project-root", str(tmp_path)],
    )
    assert readd_result.exit_code == 0

    status_result = runner.invoke(
        app, ["status", "--project-root", str(tmp_path)])
    assert "astro" in status_result.output
