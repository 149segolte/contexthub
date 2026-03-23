from __future__ import annotations

import hashlib
from pathlib import Path

from contexthub.ingestion.chunker import chunk_text
from contexthub.models import ChunkRecord, utc_now


TEXT_EXTENSIONS = {
    ".py", ".md", ".txt", ".rst", ".json", ".toml", ".yaml", ".yml", ".js", ".ts", ".tsx", ".jsx"
}


def ingest_path(source_id: str, path: Path, *, chunk_size: int, overlap: int, exclude_dirs: list[str]) -> tuple[list[dict], list[dict], list[ChunkRecord]]:
    documents: list[dict] = []
    chunk_rows: list[dict] = []
    chunk_records: list[ChunkRecord] = []
    timestamp = utc_now()
    doc_counter = 0
    for file_path in sorted(path.rglob("*")):
        if not file_path.is_file():
            continue
        if any(part in exclude_dirs for part in file_path.parts):
            continue
        if file_path.suffix.lower() not in TEXT_EXTENSIONS:
            continue
        content = file_path.read_text(encoding="utf-8", errors="ignore")
        relative = file_path.relative_to(path)
        document_id = f"doc_{source_id}_{doc_counter}"
        checksum = hashlib.sha256(content.encode("utf-8")).hexdigest()
        documents.append(
            {
                "id": document_id,
                "uri": relative.as_posix(),
                "title": relative.name,
                "doc_type": file_path.suffix.lstrip(".") or "text",
                "checksum": checksum,
                "size_bytes": len(content.encode("utf-8")),
                "discovered_at": timestamp,
                "updated_at": timestamp,
            }
        )
        chunks = chunk_text(
            source_id=source_id,
            document_uri=relative.as_posix(),
            content=content,
            title=relative.name,
            chunk_size=chunk_size,
            overlap=overlap,
        )
        for chunk in chunks:
            chunk_rows.append(
                {
                    "id": chunk.chunk_id,
                    "document_id": document_id,
                    "ordinal": chunk.ordinal,
                    "chunk_type": "text",
                    "token_estimate": max(len(chunk.content.split()), 1),
                    "content_preview": chunk.content[:200],
                    "vector_ref": chunk.chunk_id,
                    "metadata": chunk.metadata,
                    "created_at": timestamp,
                }
            )
            chunk_records.append(chunk)
        doc_counter += 1
    return documents, chunk_rows, chunk_records
