from __future__ import annotations


def tool_definitions() -> list[dict]:
    return [
        {
            "name": "search_context",
            "description": "Semantic-ish search over indexed knowledge.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "scope_tags": {"type": "array", "items": {"type": "string"}},
                    "package": {"type": "string"},
                    "version": {"type": "string"},
                    "top_k": {"type": "integer", "default": 5},
                },
                "required": ["query"],
            },
        },
        {
            "name": "list_available_knowledge",
            "description": "List indexed sources known to ContextHub.",
            "inputSchema": {"type": "object", "properties": {}},
        },
    ]


def resource_definitions() -> list[dict]:
    return [
        {
            "uri": "contexthub://sources",
            "name": "Indexed Source Registry",
            "description": "All registered ContextHub sources.",
            "mimeType": "application/json",
        }
    ]
