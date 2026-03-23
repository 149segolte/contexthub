from __future__ import annotations

from rich.table import Table


def _enum_value(value) -> str:
    return getattr(value, "value", str(value))


def render_sources_table(sources: list) -> Table:
    table = Table(title="ContextHub Sources")
    for column in ["ID", "Alias", "Type", "Version", "Status", "Chunks", "Last Indexed"]:
        table.add_column(column)
    for source in sources:
        table.add_row(
            source.id,
            source.alias,
            _enum_value(source.source_type),
            source.version or "—",
            _enum_value(source.status),
            str(source.chunk_count),
            source.last_indexed_at or "—",
        )
    return table
