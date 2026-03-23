from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from contexthub.config import build_app_paths, load_config, resolve_project_root
from contexthub.db.repositories import MetadataRepository
from contexthub.models import AppPaths, ProjectConfig


@dataclass(slots=True)
class AppContext:
    project_root: Path
    paths: AppPaths
    config: ProjectConfig
    metadata: MetadataRepository


def load_app_context(project_root: Path | None = None) -> AppContext:
    root = resolve_project_root(project_root)
    paths = build_app_paths(root)
    config = load_config(paths)
    metadata = MetadataRepository(paths.metadata_db_path)
    return AppContext(project_root=root, paths=paths, config=config, metadata=metadata)
