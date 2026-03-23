from __future__ import annotations

from pathlib import Path

import tomllib
import tomli_w

from contexthub.models import AppPaths, ProjectConfig


STATE_DIRNAME = ".contexthub"


def resolve_project_root(start: Path | None = None) -> Path:
    current = (start or Path.cwd()).resolve()
    for candidate in [current, *current.parents]:
        if (candidate / STATE_DIRNAME / "config.toml").exists():
            return candidate
    return current


def build_app_paths(project_root: Path) -> AppPaths:
    state_dir = project_root / STATE_DIRNAME
    return AppPaths(
        project_root=project_root,
        state_dir=state_dir,
        config_path=state_dir / "config.toml",
        metadata_db_path=state_dir / "metadata.db",
        vector_dir=state_dir / "vector",
        docs_cache_dir=state_dir / "cache" / "docs",
        repos_cache_dir=state_dir / "cache" / "repos",
        locks_dir=state_dir / "locks",
        tmp_dir=state_dir / "tmp",
    )


def ensure_state_dirs(paths: AppPaths) -> None:
    paths.state_dir.mkdir(parents=True, exist_ok=True)
    paths.vector_dir.mkdir(parents=True, exist_ok=True)
    paths.docs_cache_dir.mkdir(parents=True, exist_ok=True)
    paths.repos_cache_dir.mkdir(parents=True, exist_ok=True)
    paths.locks_dir.mkdir(parents=True, exist_ok=True)
    paths.tmp_dir.mkdir(parents=True, exist_ok=True)


def write_config(paths: AppPaths, config: ProjectConfig) -> None:
    ensure_state_dirs(paths)
    payload = config.model_dump(exclude_none=True)
    paths.config_path.write_text(tomli_w.dumps(payload), encoding="utf-8")


def load_config(paths: AppPaths) -> ProjectConfig:
    data = tomllib.loads(paths.config_path.read_text(encoding="utf-8"))
    return ProjectConfig.model_validate(data)
