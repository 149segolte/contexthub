from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from contexthub.mcp.resources import read_resource
from contexthub.mcp.tools import list_available_knowledge, search_context


def build_server(app_context, vector_store) -> FastMCP:
    server = FastMCP(
        name="ContextHub",
        instructions="Curated repository and dependency context server.",
    )

    @server.tool(
        name="search_context",
        description="Search indexed local code and dependency knowledge.",
    )
    def search_context_tool(
        query: str,
        scope_tags: list[str] | None = None,
        package: str | None = None,
        version: str | None = None,
        top_k: int = 5,
    ) -> dict:
        arguments = {
            "query": query,
            "scope_tags": scope_tags or [],
            "package": package,
            "version": version,
            "top_k": top_k,
        }
        return search_context(app_context, vector_store, arguments)

    @server.tool(
        name="list_available_knowledge",
        description="List indexed sources currently available in ContextHub.",
    )
    def list_available_knowledge_tool() -> dict:
        return list_available_knowledge(app_context)

    @server.resource(
        "contexthub://sources",
        name="Indexed Source Registry",
        description="All registered ContextHub sources.",
        mime_type="application/json",
    )
    def sources_resource() -> str:
        import json

        return json.dumps(read_resource(app_context, "contexthub://sources"), indent=2)

    return server


def serve_stdio(app_context, vector_store) -> None:
    server = build_server(app_context, vector_store)
    server.run(transport="stdio")
