from __future__ import annotations

import json
from pathlib import Path


class LanceVectorStore:
    """Simple JSON-backed stand-in for a local vector store during bootstrap."""

    def __init__(self, vector_dir: Path) -> None:
        self.vector_dir = vector_dir
        self.index_path = vector_dir / "chunks.json"
        self.vector_dir.mkdir(parents=True, exist_ok=True)
        if not self.index_path.exists():
            self.index_path.write_text("[]", encoding="utf-8")

    def _load(self) -> list[dict]:
        return json.loads(self.index_path.read_text(encoding="utf-8"))

    def _save(self, rows: list[dict]) -> None:
        self.index_path.write_text(json.dumps(
            rows, indent=2), encoding="utf-8")

    def upsert_chunks(self, source_id: str, rows: list[dict]) -> None:
        current = [row for row in self._load() if row.get(
            "source_id") != source_id]
        current.extend(rows)
        self._save(current)

    def delete_by_source(self, source_id: str) -> None:
        current = [row for row in self._load() if row.get(
            "source_id") != source_id]
        self._save(current)

    def search(self, query: str, *, filters: dict | None = None, top_k: int = 5) -> list[dict]:
        filters = filters or {}
        results: list[tuple[float, dict]] = []
        terms = {term.lower() for term in query.split() if term.strip()}
        for row in self._load():
            if any(row.get(key) != value for key, value in filters.items() if value is not None):
                continue
            haystack = f"{row.get('title', '')}\n{row.get('content', '')}".lower(
            )
            score = sum(1 for term in terms if term in haystack)
            if score > 0 or not terms:
                results.append((float(score or 0.1), row))
        results.sort(key=lambda item: item[0], reverse=True)
        return [dict(row, score=score) for score, row in results[:top_k]]
