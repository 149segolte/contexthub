from __future__ import annotations

from pathlib import Path

from contexthub.embeddings.registry import build_embedding_provider
from contexthub.enums import SourceStatus, SourceType
from contexthub.ingestion.git_ingestor import clone_and_ingest_git
from contexthub.ingestion.path_ingestor import ingest_path
from contexthub.ingestion.url_ingestor import ingest_url
from contexthub.models import AddSourceRequest, utc_now
from contexthub.runtime.generation import bump_generation


def ingest_source(app_context, vector_store, request: AddSourceRequest, source_id: str) -> dict:
    config = app_context.config
    provider = build_embedding_provider(config)
    if request.source_type == SourceType.LOCAL_DIR:
        documents, chunk_rows, chunk_records = ingest_path(
            source_id,
            Path(request.source),
            chunk_size=config.ingestion.default_chunk_size,
            overlap=config.ingestion.default_chunk_overlap,
            exclude_dirs=config.ingestion.exclude_dirs,
        )
        local_path = request.source
    elif request.source_type == SourceType.URL_DOCS:
        documents, chunk_rows, chunk_records = ingest_url(
            source_id,
            request.source,
            chunk_size=config.ingestion.default_chunk_size,
            overlap=config.ingestion.default_chunk_overlap,
        )
        local_path = None
    else:
        local_path, documents, chunk_rows, chunk_records = clone_and_ingest_git(
            source_id,
            request.source,
            app_context.paths.repos_cache_dir,
            chunk_size=config.ingestion.default_chunk_size,
            overlap=config.ingestion.default_chunk_overlap,
            exclude_dirs=config.ingestion.exclude_dirs,
        )
    embeddings = provider.embed_texts(
        [chunk.content for chunk in chunk_records]) if chunk_records else []
    vector_rows = []
    for chunk, embedding in zip(chunk_records, embeddings or [], strict=False):
        vector_rows.append(
            {
                "chunk_id": chunk.chunk_id,
                "source_id": source_id,
                "document_uri": chunk.document_uri,
                "title": chunk.title,
                "content": chunk.content,
                "embedding": embedding,
                "scope_tag": request.scope_tag,
                "package_name": request.package,
                "version": request.version,
                "resource_type": request.resource_type.value,
            }
        )
    vector_store.upsert_chunks(source_id, vector_rows)
    app_context.metadata.replace_source_documents(
        source_id, documents, chunk_rows)
    app_context.metadata.update_source_status(
        source_id,
        SourceStatus.READY,
        chunk_count=len(chunk_rows),
        last_indexed_at=utc_now(),
    )
    generation = bump_generation(app_context.metadata)
    return {
        "source_id": source_id,
        "documents": len(documents),
        "chunks": len(chunk_rows),
        "generation": generation,
        "local_path": local_path,
    }
