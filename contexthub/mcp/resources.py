from __future__ import annotations


def read_resource(app_context, uri: str) -> dict:
    if uri == "contexthub://sources":
        return {"sources": [source.model_dump() for source in app_context.metadata.list_sources()]}
    raise ValueError(f"Unknown resource URI: {uri}")
