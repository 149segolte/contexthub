from __future__ import annotations

from typing import Protocol


class VectorRepository(Protocol):
    def upsert_chunks(self, source_id: str, rows: list[dict]) -> None: ...

    def delete_by_source(self, source_id: str) -> None: ...

    def search(self, query: str, *, filters: dict |
               None = None, top_k: int = 5) -> list[dict]: ...
