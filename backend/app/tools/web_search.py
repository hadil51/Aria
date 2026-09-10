from typing import Any

import httpx

from app.config import settings
from app.tools.mcp_client import call_mcp_tool_sync


def _fallback_search(query: str) -> str:
    return (
        f"Live web search is unavailable for '{query}'. "
        "Configure MCP_WEB_SEARCH_URL to enable real-time lookups."
    )


def web_search(query: str) -> dict[str, Any]:
    if settings.mcp_web_search_url:
        result = call_mcp_tool_sync(
            settings.mcp_web_search_url,
            "web_search",
            {"query": query},
        )
        if result.get("ok") and result.get("result"):
            return {"tool": "web_search", "result": result["result"]}
        if result.get("error"):
            return {
                "tool": "web_search",
                "result": f"MCP web search failed: {result['error']}. {_fallback_search(query)}",
            }

    try:
        with httpx.Client(timeout=15.0) as client:
            response = client.get(
                "https://api.duckduckgo.com/",
                params={"q": query, "format": "json", "no_redirect": 1, "no_html": 1},
            )
            response.raise_for_status()
            data = response.json()
            abstract = data.get("AbstractText") or ""
            related = data.get("RelatedTopics") or []
            snippets = []
            if abstract:
                snippets.append(abstract)
            for item in related[:3]:
                if isinstance(item, dict) and item.get("Text"):
                    snippets.append(item["Text"])
            if snippets:
                return {"tool": "web_search", "result": "\n".join(snippets)}
    except Exception:
        pass

    return {"tool": "web_search", "result": _fallback_search(query)}
