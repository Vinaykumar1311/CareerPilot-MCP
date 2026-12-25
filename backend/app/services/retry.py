from __future__ import annotations

import asyncio
import random
import time
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")

TRANSIENT_STATUS_CODES = {429, 500, 502, 503, 504}
PERMANENT_STATUS_CODES = {400, 401, 403, 404}


def status_code_of(exc: BaseException) -> int | None:
    """Return an HTTP-like status code from an exception when it exposes one."""
    for attr in ("status_code", "code"):
        value = getattr(exc, attr, None)
        if isinstance(value, bool):
            continue
        if isinstance(value, int):
            return value
        if isinstance(value, str) and value.isdigit():
            return int(value)
    return None


def is_transient_error(exc: BaseException) -> bool:
    """True only for temporary upstream/network failures safe to retry."""
    code = status_code_of(exc)
    if code is not None:
        if code in PERMANENT_STATUS_CODES:
            return False
        return code in TRANSIENT_STATUS_CODES
    if isinstance(exc, (ConnectionError, TimeoutError)):
        return True
    message = str(exc).upper()
    if any(token in message for token in ("401", "403", "API_KEY_INVALID", "PERMISSION_DENIED")):
        return False
    return any(
        token in message
        for token in ("503", "UNAVAILABLE", "HIGH DEMAND", "429", "RESOURCE_EXHAUSTED", "TIMEOUT")
    )


def backoff_delay(attempt: int, base_delay: float = 0.5, max_delay: float = 4.0) -> float:
    """Bounded exponential backoff with jitter. attempt is zero-based."""
    ceiling = min(max_delay, base_delay * (2**attempt))
    return ceiling * (0.5 + random.random() * 0.5)


def call_with_retry(
    func: Callable[[], T],
    *,
    max_attempts: int = 3,
    base_delay: float = 0.5,
    max_delay: float = 4.0,
    sleep: Callable[[float], None] = time.sleep,
) -> T:
    """Call func and retry only transient errors with bounded backoff and jitter."""
    for attempt in range(max_attempts):
        try:
            return func()
        except Exception as exc:
            if attempt >= max_attempts - 1 or not is_transient_error(exc):
                raise
            sleep(backoff_delay(attempt, base_delay, max_delay))
    raise AssertionError("unreachable")


async def call_with_retry_async(
    func: Callable[[], Awaitable[T]],
    *,
    max_attempts: int = 3,
    base_delay: float = 0.5,
    max_delay: float = 4.0,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
) -> T:
    """Async version of call_with_retry. func must create a new awaitable each call."""
    for attempt in range(max_attempts):
        try:
            return await func()
        except Exception as exc:
            if attempt >= max_attempts - 1 or not is_transient_error(exc):
                raise
            await sleep(backoff_delay(attempt, base_delay, max_delay))
    raise AssertionError("unreachable")
