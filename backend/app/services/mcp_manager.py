from __future__ import annotations

import ipaddress
import logging
import socket
from typing import Any
from urllib.parse import urlparse

from app.config import get_settings
from app.services.logs import add_log

logger = logging.getLogger(__name__)

BLOCKED_HOSTNAMES = {
    "localhost",
    "metadata",
    "metadata.google.internal",
    "metadata.goog",
    "instance-data",
}
BLOCKED_SUFFIXES = (".localhost", ".internal", ".local", ".home.arpa")


def _is_blocked_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    # is_global is False for loopback, private, link-local (169.254.0.0/16,
    # fe80::/10), CGNAT (100.64.0.0/10), reserved, multicast and unspecified.
    return not ip.is_global


def validate_fetch_url(url: str) -> str:
    """Block SSRF targets: non-HTTP schemes, localhost and private/internal IPs.

    The check resolves the hostname and rejects the URL if any resolved address
    is not globally routable. This protects MCP tools that accept a URL.
    """
    raw = (url or "").strip()
    try:
        parsed = urlparse(raw)
    except ValueError as exc:
        raise ValueError("The URL could not be parsed.") from exc
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Blocked URL: only http and https URLs are allowed.")
    host = parsed.hostname
    if not host:
        raise ValueError("Blocked URL: the URL must include a hostname.")
    hostname = host.lower().rstrip(".")
    if hostname in BLOCKED_HOSTNAMES or hostname.endswith(BLOCKED_SUFFIXES):
        raise ValueError("Blocked URL: local and internal hostnames are not allowed.")
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise ValueError("Blocked URL: the hostname could not be resolved.") from exc
    except Exception as exc:
        raise ValueError("Blocked URL: the hostname could not be validated.") from exc
    if not infos:
        raise ValueError("Blocked URL: the hostname could not be resolved.")
    for info in infos:
        address = str(info[4][0]).split("%", 1)[0]
        try:
            ip = ipaddress.ip_address(address)
        except ValueError as exc:
            raise ValueError("Blocked URL: the host resolved to an invalid address.") from exc
        if _is_blocked_ip(ip):
            raise ValueError("Blocked URL: private, local and internal network targets are not allowed.")
    return raw


def _wrap_url_tool(tool: Any) -> Any:
    """Add SSRF validation to any MCP tool whose schema has a url field."""
    schema = getattr(tool, "args_schema", None)
    properties = schema.get("properties", {}) if isinstance(schema, dict) else {}
    if "url" not in properties:
        return tool
    original = getattr(tool, "coroutine", None)
    if original is None:
        # The guard only supports async MCP tools. Skip wrapping a sync tool rather
        # than running it without validation.
        logger.warning("MCP tool %s has a url field but no async coroutine; not exposing it.", getattr(tool, "name", "tool"))
        raise ValueError("Unsupported synchronous URL tool.")

    async def guarded(**kwargs: Any) -> Any:
        if kwargs.get("url") is not None:
            validate_fetch_url(str(kwargs["url"]))
        return await original(**kwargs)

    return tool.model_copy(update={"coroutine": guarded})


class MCPManager:
    def __init__(self) -> None:
        self.client: Any = None
        self.connected = False
        self.status = "disconnected"
        self.tools: list[dict] = []
        self.tool_objects: list[Any] = []
        self.error = ""

    def reset(self) -> None:
        self.client = None
        self.connected = False
        self.status = "disconnected"
        self.tools = []
        self.tool_objects = []
        self.error = ""

    def snapshot(self) -> dict:
        settings = get_settings()
        configured = bool(settings.mcp_servers)
        return {
            "configured": configured,
            "connected": self.connected,
            "status": self.status if configured or self.status == "connected" else "not_configured",
            "servers": list(settings.mcp_servers.keys()),
            "tools": self.tools,
            "error": self.error if self.status != "not_configured" else "MCP_SERVERS_JSON is not configured.",
        }

    async def connect(self) -> dict:
        settings = get_settings()
        config = settings.mcp_servers
        if not config:
            self.reset()
            self.status = "not_configured"
            self.error = "MCP_SERVERS_JSON is not configured."
            add_log("mcp_connect", status="error", detail="No MCP servers configured.")
            return self.snapshot()
        try:
            from langchain_mcp_adapters.client import MultiServerMCPClient
        except ImportError:
            self.status = "error"
            self.error = "The MCP adapter package is not installed. Run pip install -r requirements.txt."
            add_log("mcp_connect", status="error", detail=self.error)
            return self.snapshot()
        try:
            client = MultiServerMCPClient(config)
            tools = await client.get_tools()
            guarded_tools = []
            for tool in tools:
                try:
                    guarded_tools.append(_wrap_url_tool(tool))
                except ValueError:
                    logger.warning("Skipping MCP tool without SSRF protection: %s", getattr(tool, "name", "tool"))
            tools = guarded_tools
            self.client = client
            self.tool_objects = list(tools)
            self.tools = [
                {
                    "name": getattr(tool, "name", "tool"),
                    "description": (getattr(tool, "description", "") or "")[:400],
                    "source": "mcp",
                }
                for tool in self.tool_objects
            ]
            self.connected = True
            self.status = "connected"
            self.error = ""
            add_log(
                "mcp_connect",
                status="ok",
                detail=f"Connected to {len(config)} server(s) and discovered {len(self.tools)} tool(s).",
            )
        except Exception:
            logger.exception("MCP connection failed")
            self.connected = False
            self.status = "error"
            self.error = "Could not connect to the configured MCP server."
            add_log("mcp_connect", status="error", detail=self.error)
        return self.snapshot()

    async def ensure_tools(self) -> list[Any]:
        if not self.connected:
            await self.connect()
        return self.tool_objects if self.connected else []


mcp_manager = MCPManager()
