from __future__ import annotations

import json
import uuid
from pathlib import Path

from contexthub.db.sqlite import connect
from contexthub.enums import SourceStatus
from contexthub.models import SourceRecord, utc_now


class MetadataRepository:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def _connect(self):
        return connect(self.db_path)

    def ensure_project(self, root_path: str, name: str) -> str:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT id FROM projects WHERE root_path = ?", (root_path,)
            ).fetchone()
            if row:
                return row["id"]
            project_id = f"prj_{uuid.uuid4().hex[:12]}"
            timestamp = utc_now()
            connection.execute(
                "INSERT INTO projects (id, root_path, name, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                (project_id, root_path, name, timestamp, timestamp),
            )
            connection.commit()
            return project_id

    def set_app_state(self, key: str, value: str, updated_at: str | None = None) -> None:
        timestamp = updated_at or utc_now()
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO app_state (key, value, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
                """,
                (key, value, timestamp),
            )
            connection.commit()

    def get_app_state_int(self, key: str, default: int = 0) -> int:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT value FROM app_state WHERE key = ?", (key,)).fetchone()
            return int(row["value"]) if row else default

    def register_source(
        self,
        *,
        project_id: str,
        alias: str,
        source_type: str,
        resource_type: str,
        canonical_uri: str,
        local_path: str | None,
        package_name: str | None,
        version: str | None,
        scope_tag: str,
        status: SourceStatus,
    ) -> str:
        timestamp = utc_now()
        with self._connect() as connection:
            existing = connection.execute(
                "SELECT id FROM sources WHERE project_id = ? AND alias = ?",
                (project_id, alias),
            ).fetchone()
            if existing:
                source_id = existing["id"]
                connection.execute(
                    """
                    UPDATE sources
                    SET source_type = ?, resource_type = ?, canonical_uri = ?, local_path = ?,
                        package_name = ?, version = ?, scope_tag = ?, status = ?,
                        is_active = 1, last_error = NULL, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        source_type,
                        resource_type,
                        canonical_uri,
                        local_path,
                        package_name,
                        version,
                        scope_tag,
                        status.value,
                        timestamp,
                        source_id,
                    ),
                )
                connection.commit()
                return source_id
            source_id = f"src_{uuid.uuid4().hex[:12]}"
            connection.execute(
                """
                INSERT INTO sources (
                    id, project_id, alias, source_type, resource_type, canonical_uri,
                    local_path, package_name, version, scope_tag, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    source_id,
                    project_id,
                    alias,
                    source_type,
                    resource_type,
                    canonical_uri,
                    local_path,
                    package_name,
                    version,
                    scope_tag,
                    status.value,
                    timestamp,
                    timestamp,
                ),
            )
            connection.commit()
        return source_id

    def update_source_status(
        self,
        source_id: str,
        status: SourceStatus,
        *,
        chunk_count: int | None = None,
        last_error: str | None = None,
        last_indexed_at: str | None = None,
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                UPDATE sources
                SET status = ?, chunk_count = COALESCE(?, chunk_count), last_error = ?,
                    last_indexed_at = COALESCE(?, last_indexed_at), updated_at = ?
                WHERE id = ?
                """,
                (status.value, chunk_count, last_error,
                 last_indexed_at, utc_now(), source_id),
            )
            connection.commit()

    def list_sources(self) -> list[SourceRecord]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM sources WHERE is_active = 1 ORDER BY created_at"
            ).fetchall()
        return [
            SourceRecord(
                id=row["id"],
                alias=row["alias"],
                source_type=row["source_type"],
                resource_type=row["resource_type"],
                canonical_uri=row["canonical_uri"],
                local_path=row["local_path"],
                package_name=row["package_name"],
                version=row["version"],
                scope_tag=row["scope_tag"],
                status=row["status"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
                last_indexed_at=row["last_indexed_at"],
                chunk_count=row["chunk_count"],
                last_error=row["last_error"],
            )
            for row in rows
        ]

    def get_source(self, source_id: str) -> SourceRecord | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM sources WHERE id = ?", (source_id,)).fetchone()
        if row is None:
            return None
        return SourceRecord(
            id=row["id"],
            alias=row["alias"],
            source_type=row["source_type"],
            resource_type=row["resource_type"],
            canonical_uri=row["canonical_uri"],
            local_path=row["local_path"],
            package_name=row["package_name"],
            version=row["version"],
            scope_tag=row["scope_tag"],
            status=row["status"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            last_indexed_at=row["last_indexed_at"],
            chunk_count=row["chunk_count"],
            last_error=row["last_error"],
        )

    def delete_source(self, source_id: str) -> None:
        with self._connect() as connection:
            connection.execute("UPDATE sources SET is_active = 0, status = ?, updated_at = ? WHERE id = ?",
                               (SourceStatus.REMOVED.value, utc_now(), source_id))
            connection.commit()

    def replace_source_documents(self, source_id: str, documents: list[dict], chunks: list[dict]) -> None:
        with self._connect() as connection:
            connection.execute(
                "DELETE FROM chunks WHERE source_id = ?", (source_id,))
            connection.execute(
                "DELETE FROM documents WHERE source_id = ?", (source_id,))
            for document in documents:
                connection.execute(
                    "INSERT INTO documents (id, source_id, uri, title, doc_type, checksum, size_bytes, discovered_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        document["id"],
                        source_id,
                        document["uri"],
                        document.get("title"),
                        document["doc_type"],
                        document.get("checksum"),
                        document.get("size_bytes"),
                        document["discovered_at"],
                        document["updated_at"],
                    ),
                )
            for chunk in chunks:
                connection.execute(
                    "INSERT INTO chunks (id, source_id, document_id, ordinal, chunk_type, token_estimate, content_preview, vector_ref, metadata_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        chunk["id"],
                        source_id,
                        chunk["document_id"],
                        chunk["ordinal"],
                        chunk["chunk_type"],
                        chunk.get("token_estimate"),
                        chunk.get("content_preview"),
                        chunk.get("vector_ref"),
                        json.dumps(chunk.get("metadata", {})),
                        chunk["created_at"],
                    ),
                )
            connection.commit()

    def record_manifest_entries(self, project_id: str, entries: list[dict]) -> None:
        with self._connect() as connection:
            for entry in entries:
                connection.execute(
                    """
                    INSERT INTO dependency_manifest_entries (
                        id, project_id, manifest_path, package_name, declared_version,
                        resolved_version, ecosystem, dependency_type, discovered_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(project_id, manifest_path, package_name, dependency_type)
                    DO UPDATE SET declared_version = excluded.declared_version,
                                  resolved_version = excluded.resolved_version,
                                  ecosystem = excluded.ecosystem,
                                  discovered_at = excluded.discovered_at
                    """,
                    (
                        f"dep_{uuid.uuid4().hex[:12]}",
                        project_id,
                        entry["manifest_path"],
                        entry["package_name"],
                        entry.get("declared_version"),
                        entry.get("resolved_version"),
                        entry["ecosystem"],
                        entry.get("dependency_type"),
                        utc_now(),
                    ),
                )
            connection.commit()
