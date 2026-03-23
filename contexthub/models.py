from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from contexthub.enums import ResourceType, SourceStatus, SourceType


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class EmbeddingConfig(BaseModel):
    provider: str = "stub"
    model: str = "debug"
    mode: str = "byom"
    base_url: str | None = None
    api_key: str | None = None


class MCPConfig(BaseModel):
    default_transport: str = "stdio"
    default_port: int = 8765
    max_search_results: int = 5


class IngestionConfig(BaseModel):
    default_chunk_size: int = 800
    default_chunk_overlap: int = 120
    max_file_size_kb: int = 512
    include_extensions: list[str] = Field(default_factory=list)
    exclude_dirs: list[str] = Field(
        default_factory=lambda: [".git", ".contexthub",
                                 "node_modules", ".venv", "dist", "build"]
    )


class ProjectConfig(BaseModel):
    schema_version: int = 1
    project_name: str
    created_at: str = Field(default_factory=utc_now)
    index_generation: int = 1
    embedding: EmbeddingConfig = Field(default_factory=EmbeddingConfig)
    mcp: MCPConfig = Field(default_factory=MCPConfig)
    ingestion: IngestionConfig = Field(default_factory=IngestionConfig)


class AddSourceRequest(BaseModel):
    source: str
    source_type: SourceType
    alias: str | None = None
    package: str | None = None
    version: str | None = None
    resource_type: ResourceType = ResourceType.LOCAL_CODE
    scope_tag: str | None = None
    title: str | None = None
    description: str | None = None


class SourceRecord(BaseModel):
    id: str
    alias: str
    source_type: SourceType
    resource_type: ResourceType
    canonical_uri: str
    local_path: str | None = None
    package_name: str | None = None
    version: str | None = None
    scope_tag: str
    status: SourceStatus
    created_at: str
    updated_at: str
    last_indexed_at: str | None = None
    chunk_count: int = 0
    last_error: str | None = None


class SearchResult(BaseModel):
    chunk_id: str
    score: float
    content: str
    source_id: str
    document_uri: str
    title: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


@dataclass(slots=True)
class AppPaths:
    project_root: Path
    state_dir: Path
    config_path: Path
    metadata_db_path: Path
    vector_dir: Path
    docs_cache_dir: Path
    repos_cache_dir: Path
    locks_dir: Path
    tmp_dir: Path


@dataclass(slots=True)
class ChunkRecord:
    chunk_id: str
    source_id: str
    document_uri: str
    content: str
    ordinal: int
    title: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
