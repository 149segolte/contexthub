from __future__ import annotations

from contexthub.models import ChunkRecord


def chunk_text(
    *,
    source_id: str,
    document_uri: str,
    content: str,
    title: str | None = None,
    chunk_size: int = 800,
    overlap: int = 120,
) -> list[ChunkRecord]:
    text = content.strip()
    if not text:
        return []
    chunks: list[ChunkRecord] = []
    step = max(chunk_size - overlap, 1)
    ordinal = 0
    for start in range(0, len(text), step):
        part = text[start:start + chunk_size].strip()
        if not part:
            continue
        chunks.append(
            ChunkRecord(
                chunk_id=f"{source_id}_chunk_{ordinal}",
                source_id=source_id,
                document_uri=document_uri,
                content=part,
                ordinal=ordinal,
                title=title,
                metadata={"start": start, "end": min(
                    start + chunk_size, len(text))},
            )
        )
        ordinal += 1
        if start + chunk_size >= len(text):
            break
    return chunks
