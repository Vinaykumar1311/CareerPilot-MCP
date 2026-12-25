from __future__ import annotations

import asyncio
import socket

import pytest

from app.services import mcp_manager
from app.services.mcp_manager import _wrap_url_tool, validate_fetch_url
from app.services.retry import call_with_retry, call_with_retry_async, is_transient_error


class TransientError(RuntimeError):
    status_code = 503


class AuthError(RuntimeError):
    status_code = 401


def _addrinfo(address: str):
    family = socket.AF_INET6 if ":" in address else socket.AF_INET
    return [(family, socket.SOCK_STREAM, 6, "", (address, 80))]


def test_is_transient_error_classification():
    assert is_transient_error(TransientError("503 UNAVAILABLE"))
    assert not is_transient_error(AuthError("401 API_KEY_INVALID"))


def test_call_with_retry_sync_and_async():
    attempts = {"count": 0}

    def flaky():
        attempts["count"] += 1
        if attempts["count"] < 2:
            raise TransientError("503 UNAVAILABLE")
        return "ok"

    delays: list[float] = []
    assert call_with_retry(flaky, max_attempts=3, sleep=delays.append) == "ok"
    assert len(delays) == 1
    assert 0 <= delays[0] <= 4.0

    async_attempts = {"count": 0}

    async def async_flaky():
        async_attempts["count"] += 1
        if async_attempts["count"] < 2:
            raise TransientError("503 UNAVAILABLE")
        return "async-ok"

    async_delays: list[float] = []

    async def fake_sleep(delay: float) -> None:
        async_delays.append(delay)

    assert asyncio.run(call_with_retry_async(async_flaky, max_attempts=3, sleep=fake_sleep)) == "async-ok"
    assert len(async_delays) == 1


def test_validate_fetch_url_blocks_localhost_and_private_targets(monkeypatch):
    import ipaddress

    def fake_dns(host, port, **kw):
        try:
            ipaddress.ip_address(str(host).strip("[]"))
            return _addrinfo(str(host).strip("[]"))
        except ValueError:
            return _addrinfo("93.184.216.34")

    monkeypatch.setattr(mcp_manager.socket, "getaddrinfo", fake_dns)

    with pytest.raises(ValueError, match="Blocked URL"):
        validate_fetch_url("http://localhost:8003/api/health")
    with pytest.raises(ValueError, match="Blocked URL"):
        validate_fetch_url("http://127.0.0.1:8003/api/health")
    with pytest.raises(ValueError, match="Blocked URL"):
        validate_fetch_url("file:///etc/passwd")
    with pytest.raises(ValueError, match="Blocked URL"):
        validate_fetch_url("http://metadata.google.internal/computeMetadata/v1/")

    monkeypatch.setattr(mcp_manager.socket, "getaddrinfo", lambda host, port, **kw: _addrinfo("10.0.0.5"))
    with pytest.raises(ValueError, match="Blocked URL"):
        validate_fetch_url("http://internal.example/")
    with pytest.raises(ValueError, match="Blocked URL"):
        validate_fetch_url("http://example.com/")

    monkeypatch.setattr(mcp_manager.socket, "getaddrinfo", lambda host, port, **kw: _addrinfo("169.254.169.254"))
    with pytest.raises(ValueError, match="Blocked URL"):
        validate_fetch_url("http://169.254.169.254/latest/meta-data/")

    monkeypatch.setattr(mcp_manager.socket, "getaddrinfo", lambda host, port, **kw: _addrinfo("::ffff:127.0.0.1"))
    with pytest.raises(ValueError, match="Blocked URL"):
        validate_fetch_url("http://[::ffff:127.0.0.1]/")


def test_validate_fetch_url_allows_public_https(monkeypatch):
    monkeypatch.setattr(mcp_manager.socket, "getaddrinfo", lambda host, port, **kw: _addrinfo("93.184.216.34"))
    assert validate_fetch_url("https://example.com/page") == "https://example.com/page"


def test_validate_fetch_url_blocks_unresolvable_host(monkeypatch):
    def fail(host, port, **kw):
        raise socket.gaierror("name not known")

    monkeypatch.setattr(mcp_manager.socket, "getaddrinfo", fail)
    with pytest.raises(ValueError, match="Blocked URL"):
        validate_fetch_url("http://does-not-exist.invalid/")


def test_wrapped_fetch_tool_blocks_private_url_before_calling_server(monkeypatch):
    called = {"count": 0}

    async def original(url: str) -> str:
        called["count"] += 1
        return "content"

    from langchain_core.tools import StructuredTool

    tool = StructuredTool.from_function(
        coroutine=original,
        name="fetch",
        description="Fetch a URL",
        args_schema={
            "type": "object",
            "properties": {"url": {"type": "string"}},
            "required": ["url"],
        },
    )
    wrapped = _wrap_url_tool(tool)
    monkeypatch.setattr(mcp_manager.socket, "getaddrinfo", lambda host, port, **kw: _addrinfo("10.0.0.5"))
    with pytest.raises(Exception):
        asyncio.run(wrapped.ainvoke({"url": "http://internal.example/"}))
    assert called["count"] == 0

    monkeypatch.setattr(mcp_manager.socket, "getaddrinfo", lambda host, port, **kw: _addrinfo("93.184.216.34"))
    assert asyncio.run(wrapped.ainvoke({"url": "https://example.com/"})) == "content"
    assert called["count"] == 1


def test_wrap_url_tool_ignores_tools_without_url_field():
    from langchain_core.tools import StructuredTool

    async def add(a: int, b: int) -> int:
        return a + b

    tool = StructuredTool.from_function(
        coroutine=add,
        name="add",
        description="Add numbers",
        args_schema={
            "type": "object",
            "properties": {"a": {"type": "integer"}, "b": {"type": "integer"}},
            "required": ["a", "b"],
        },
    )
    assert _wrap_url_tool(tool) is tool
