"""Remote Streamable HTTP entrypoint for radhika-mcp.

Security posture (fail-closed):
- Requires a bearer token (``MCP_AUTH_TOKEN`` / ``RADHIKA_MCP_AUTH_TOKEN``).
- Validates Host/Origin headers via the MCP SDK DNS-rebinding protection.
- Caps request body size, concurrent sessions, idle sessions, and per-client rate.
- Never reads or stores wallet private keys; remote calls stay read-only unless the
  caller settles the x402 402 challenge themselves.
"""

from __future__ import annotations

import hmac
import math
import os
import time
from collections import OrderedDict, deque
from contextlib import asynccontextmanager
from typing import Any

from mcp.server.transport_security import TransportSecuritySettings
from starlette.applications import Starlette
from starlette.datastructures import Headers
from starlette.middleware import Middleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from . import __version__
from .server import mcp

DEFAULT_ALLOWED_HOSTS = (
    "radhikachain.xyz,radhikachain.xyz:*,"
    "mcp.radhikachain.xyz,mcp.radhikachain.xyz:*"
)
DEFAULT_ALLOWED_ORIGINS = (
    "https://radhikachain.xyz,"
    "https://www.radhikachain.xyz,"
    "https://mcp.radhikachain.xyz"
)


def _env_list(name: str, default: str) -> list[str]:
    raw = os.getenv(name, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


def _env_int(name: str, default: int, minimum: int = 1) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except ValueError:
        return default
    return max(minimum, value)


def _env_float(name: str, default: float, minimum: float = 1.0) -> float:
    try:
        value = float(os.getenv(name, str(default)))
    except ValueError:
        return default
    return max(minimum, value)


class SlidingWindowRateLimiter:
    """Small in-memory per-client sliding-window limiter (single replica)."""

    def __init__(
        self, limit: int, window_seconds: float = 60.0, max_clients: int = 4096
    ) -> None:
        self.limit = max(1, limit)
        self.window = max(1.0, window_seconds)
        self.max_clients = max(1, max_clients)
        self._hits: OrderedDict[str, deque[float]] = OrderedDict()

    def check(self, key: str, now: float | None = None) -> tuple[bool, int]:
        now = time.monotonic() if now is None else now
        cutoff = now - self.window
        hits = self._hits.get(key)
        if hits is None:
            hits = deque()
            self._hits[key] = hits
        else:
            self._hits.move_to_end(key)

        while hits and hits[0] <= cutoff:
            hits.popleft()

        if len(hits) >= self.limit:
            retry_after = max(1, int(math.ceil(hits[0] + self.window - now)))
            return False, retry_after

        hits.append(now)
        while len(self._hits) > self.max_clients:
            self._hits.popitem(last=False)
        return True, 0


def _client_key(scope: Scope, headers: Headers) -> str:
    # Cloudflare overwrites CF-Connecting-IP; nginx forwards it untouched.
    for name in ("cf-connecting-ip", "x-real-ip"):
        value = headers.get(name)
        if value:
            return value.strip()[:128]
    forwarded = headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",", 1)[0].strip()[:128]
    client = scope.get("client")
    if client:
        return str(client[0])[:128]
    return "unknown"


class BearerAuthMiddleware:
    """Constant-time bearer-token gate; /healthz is unauthenticated."""

    def __init__(self, app: ASGIApp, token: str) -> None:
        self.app = app
        self._token = token.encode("utf-8")

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope.get("path") == "/healthz":
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)
        authorization = headers.get("authorization", "")
        scheme, _, provided = authorization.partition(" ")
        if (
            scheme.lower() != "bearer"
            or not provided
            or not hmac.compare_digest(provided.encode("utf-8"), self._token)
        ):
            response = JSONResponse(
                {"error": "unauthorized", "error_description": "valid bearer token required"},
                status_code=401,
                headers={"WWW-Authenticate": 'Bearer realm="radhika-mcp"'},
            )
            await response(scope, receive, send)
            return

        await self.app(scope, receive, send)


class RateLimitMiddleware:
    """Per-client sliding-window rate limiter; /healthz is exempt."""

    def __init__(self, app: ASGIApp, limiter: SlidingWindowRateLimiter) -> None:
        self.app = app
        self.limiter = limiter

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope.get("path") == "/healthz":
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)
        allowed, retry_after = self.limiter.check(_client_key(scope, headers))
        if not allowed:
            response = JSONResponse(
                {"error": "rate_limited", "error_description": "too many requests"},
                status_code=429,
                headers={"Retry-After": str(retry_after)},
            )
            await response(scope, receive, send)
            return

        await self.app(scope, receive, send)


def _require_auth_token() -> str:
    token = os.getenv("MCP_AUTH_TOKEN") or os.getenv("RADHIKA_MCP_AUTH_TOKEN") or ""
    token = token.strip()
    if len(token) < 16:
        raise RuntimeError(
            "MCP_AUTH_TOKEN (or RADHIKA_MCP_AUTH_TOKEN) must be set to at least 16 characters"
        )
    return token


def create_app() -> Starlette:
    token = _require_auth_token()

    security = TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=_env_list("MCP_ALLOWED_HOSTS", DEFAULT_ALLOWED_HOSTS),
        allowed_origins=_env_list("MCP_ALLOWED_ORIGINS", DEFAULT_ALLOWED_ORIGINS),
    )

    mcp_app = mcp.streamable_http_app(
        streamable_http_path="/mcp",
        json_response=False,
        stateless_http=False,
        max_request_body_size=_env_int("MCP_MAX_BODY_BYTES", 262_144),
        session_idle_timeout=_env_float("MCP_SESSION_IDLE_TIMEOUT", 300.0),
        max_sessions=_env_int("MCP_MAX_SESSIONS", 100),
        transport_security=security,
        host="0.0.0.0",
    )

    @asynccontextmanager
    async def lifespan(_app: Starlette):
        async with mcp.session_manager.run():
            yield

    async def healthz(_request: Request) -> JSONResponse:
        return JSONResponse(
            {
                "status": "ok",
                "service": "radhika-mcp",
                "version": __version__,
                "transport": "streamable-http",
            }
        )

    limiter = SlidingWindowRateLimiter(
        limit=_env_int("MCP_RATE_LIMIT_PER_MINUTE", 120),
        window_seconds=60.0,
    )

    routes = [
        Route("/healthz", healthz, methods=["GET", "HEAD"]),
        Mount("/", app=mcp_app),
    ]
    middleware = [
        Middleware(RateLimitMiddleware, limiter=limiter),
        Middleware(BearerAuthMiddleware, token=token),
    ]

    return Starlette(routes=routes, middleware=middleware, lifespan=lifespan)


app = create_app()


def main() -> None:
    import uvicorn

    host = os.getenv("MCP_HOST", "0.0.0.0")
    port = _env_int("MCP_PORT", 8808)
    uvicorn.run(
        "radhika_mcp.http_server:app",
        host=host,
        port=port,
        log_level=os.getenv("MCP_LOG_LEVEL", "info"),
    )


if __name__ == "__main__":
    main()
