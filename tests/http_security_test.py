"""Security smoke tests for the remote Streamable HTTP MCP endpoint (offline)."""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

TOKEN = "test-token-0123456789abcdef"
os.environ.setdefault("MCP_AUTH_TOKEN", TOKEN)
os.environ.setdefault("MCP_ALLOWED_HOSTS", "radhikachain.xyz,radhikachain.xyz:*")
os.environ.setdefault("MCP_ALLOWED_ORIGINS", "https://radhikachain.xyz")
os.environ.setdefault("MCP_RATE_LIMIT_PER_MINUTE", "1000")

from starlette.testclient import TestClient  # noqa: E402

from radhika_mcp.http_server import (  # noqa: E402
    SlidingWindowRateLimiter,
    app,
)

INIT = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2025-06-18",
        "capabilities": {},
        "clientInfo": {"name": "security-test", "version": "0"},
    },
}
MCP_HEADERS = {
    "Accept": "application/json, text/event-stream",
    "Content-Type": "application/json",
}


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
    if not ok:
        raise SystemExit(1)


def main() -> None:
    with TestClient(app, base_url="https://radhikachain.xyz") as client:
        r = client.get("/healthz")
        check("healthz público", r.status_code == 200 and r.json().get("status") == "ok")

        r = client.post("/mcp", json=INIT, headers=MCP_HEADERS)
        check("POST /mcp sin token -> 401", r.status_code == 401)

        r = client.post(
            "/mcp",
            json=INIT,
            headers={**MCP_HEADERS, "Authorization": "Bearer wrong-token-000000"},
        )
        check("POST /mcp token inválido -> 401", r.status_code == 401)

        r = client.post(
            "https://evil.example/mcp",
            json=INIT,
            headers={**MCP_HEADERS, "Authorization": f"Bearer {TOKEN}"},
        )
        check("Host no permitido -> 421/403", r.status_code in (403, 421), f"status={r.status_code}")

        r = client.post(
            "/mcp",
            json=INIT,
            headers={**MCP_HEADERS, "Authorization": f"Bearer {TOKEN}"},
        )
        ok = r.status_code == 200 and "radhika-x402-server" in r.text
        check(
            "initialize autenticado -> 200",
            ok,
            f"status={r.status_code} body={r.text[:120]}",
        )

    limiter = SlidingWindowRateLimiter(limit=2, window_seconds=60)
    check("rate limit permite 1", limiter.check("client-a", now=0.0)[0])
    check("rate limit permite 2", limiter.check("client-a", now=1.0)[0])
    allowed, retry = limiter.check("client-a", now=2.0)
    check("rate limit bloquea 3 -> 429/retry", not allowed and retry >= 1)
    check("rate limit aísla otro cliente", limiter.check("client-b", now=2.0)[0])

    print("\nRESULTADO: HTTP security tests PASS")


if __name__ == "__main__":
    main()
