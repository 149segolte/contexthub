from __future__ import annotations

import hashlib

import httpx
from bs4 import BeautifulSoup

from contexthub.ingestion.chunker import chunk_text
from contexthub.models import ChunkRecord, utc_now


def ingest_url(source_id: str, url: str, *, chunk_size: int, overlap: int) -> tuple[list[dict], list[dict], list[ChunkRecord]]:
    response = httpx.get(url, timeout=30, follow_redirects=True)
    response.raise_for_status()
    content_type = response.headers.get("content-type", "")
    raw = response.text
    if "html" in content_type:
        soup = BeautifulSoup(raw, "lxml")
        title = soup.title.string.strip() if soup.title and soup.title.string else url
        text = soup.get_text("\n", strip=True)
    else:
        title = url
        text = raw
    timestamp = utc_now()
    document_id = f"doc_{source_id}_0"
    chunks = chunk_text(
        source_id=source_id,
        document_uri=url,
        content=text,
        title=title,
        chunk_size=chunk_size,
        overlap=overlap,
    )
    documents = [{
        "id": document_id,
        "uri": url,
        "title": title,
        "doc_type": "html" if "html" in content_type else "text",
        "checksum": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "size_bytes": len(text.encode("utf-8")),
        "discovered_at": timestamp,
        "updated_at": timestamp,
    }]
    chunk_rows = [{
        "id": chunk.chunk_id,
        "document_id": document_id,
        "ordinal": chunk.ordinal,
        "chunk_type": "text",
        "token_estimate": max(len(chunk.content.split()), 1),
        "content_preview": chunk.content[:200],
        "vector_ref": chunk.chunk_id,
        "metadata": chunk.metadata,
        "created_at": timestamp,
    } for chunk in chunks]
    return documents, chunk_rows, chunks
