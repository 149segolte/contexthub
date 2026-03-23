from __future__ import annotations

from pathlib import Path

from contexthub.enums import SourceType


def canonicalize_source(source: str, source_type: SourceType, project_root: Path) -> tuple[str, str | None]:
    if source_type == SourceType.LOCAL_DIR:
        resolved = (project_root / source).resolve() if not Path(
            source).is_absolute() else Path(source).resolve()
        return resolved.as_uri(), str(resolved)
    return source, None


def default_alias(source: str, source_type: SourceType) -> str:
    if source_type == SourceType.LOCAL_DIR:
        return Path(source).resolve().name
    cleaned = source.rstrip("/").split("/")[-1]
    return cleaned.replace(".", "-") or source_type.value
