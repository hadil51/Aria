from typing import Any

import httpx

from app.config import settings


def call_mcp_tool_sync(server_url: str, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if not server_url:
        return {"ok": False, "error": "MCP server URL not configured", "result": ""}
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": tool_name, "arguments": arguments},
    }
    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.post(server_url, json=payload)
            response.raise_for_status()
            data = response.json()
            if "error" in data:
                return {"ok": False, "error": str(data["error"]), "result": ""}
            result = data.get("result", {})
            content = result.get("content") if isinstance(result, dict) else result
            if isinstance(content, list):
                texts = [
                    item.get("text", "")
                    for item in content
                    if isinstance(item, dict) and item.get("type") == "text"
                ]
                return {"ok": True, "result": "\n".join(texts), "raw": result}
            return {"ok": True, "result": str(content), "raw": result}
    except Exception as exc:
        return {"ok": False, "error": str(exc), "result": ""}


def list_configured_servers() -> dict[str, str]:
    servers: dict[str, str] = {}
    if settings.mcp_web_search_url:
        servers["web_search"] = settings.mcp_web_search_url
    return servers
