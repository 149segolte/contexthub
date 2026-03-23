from __future__ import annotations

import subprocess
from pathlib import Path

from contexthub.ingestion.path_ingestor import ingest_path


def clone_and_ingest_git(
    source_id: str,
    url: str,
    cache_dir: Path,
    *,
    chunk_size: int,
    overlap: int,
    exclude_dirs: list[str],
) -> tuple[str, list[dict], list[dict], list]:
    target_dir = cache_dir / source_id
    if not target_dir.exists():
        subprocess.run(["git", "clone", "--depth", "1",
                       url, str(target_dir)], check=True)
    documents, chunk_rows, chunk_records = ingest_path(
        source_id,
        target_dir,
        chunk_size=chunk_size,
        overlap=overlap,
        exclude_dirs=exclude_dirs,
    )
    return str(target_dir), documents, chunk_rows, chunk_records
