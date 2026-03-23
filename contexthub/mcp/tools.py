from __future__ import annotations


def search_context(app_context, vector_store, arguments: dict) -> dict:
    filters = {}
    scope_tags = arguments.get("scope_tags") or []
    if scope_tags:
        filters["scope_tag"] = scope_tags[0]
    if arguments.get("package"):
        filters["package_name"] = arguments["package"]
    if arguments.get("version"):
        filters["version"] = arguments["version"]
    results = vector_store.search(
        arguments["query"], filters=filters, top_k=arguments.get("top_k", 5))
    return {"results": results}


def list_available_knowledge(app_context) -> dict:
    sources = [source.model_dump()
               for source in app_context.metadata.list_sources()]
    return {
        "sources": sources,
        "summary": {
            "total_sources": len(sources),
            "ready_sources": len([item for item in sources if item["status"] == "ready"]),
        },
    }
