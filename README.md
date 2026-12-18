# radhika-mcp-server

Public MCP (Model Context Protocol) server for the **RadhikaChain** x402 gateway — lets
autonomous agents discover, inspect, and **buy on-chain data resources with USDC on Base**
(x402 v2, EIP-3009 settlement).

- Live gateway: https://pay.radhikachain.xyz
- OpenAPI catalog: https://pay.radhikachain.xyz/openapi.json
- Protocols: MCP (stdio / streamable HTTP) + x402 v2 (pay-per-call)

This repository is **public and sanitized**: it contains no secrets, keys, database
connection strings, or internal infrastructure. The paying agent's private key is **never**
stored: it is provided through the ephemeral environment variable `RADHIKA_PRIVATE_KEY` and
is used only to sign the EIP-3009 payment authorization (the package never transmits it to
anyone other than the gateway itself in the signed `PAYMENT` header).

## Installation

```bash
pip install radhika-mcp            # core: MCP server (mcp, httpx, pydantic)
pip install 'radhika-mcp[settlement]'  # + official x402 SDK (real settlement)
pip install 'radhika-mcp[langchain]'   # + LangChain adapter
pip install 'radhika-mcp[all]'         # everything
```

## Running as an MCP server (stdio)

Configure your MCP client (Claude Desktop, Cursor, Hermes, or any client implementing
the protocol):

```json
{
  "mcpServers": {
    "radhika-x402-server": {
      "command": "radhika-mcp",
      "env": {
        "RADHIKA_PRIVATE_KEY": "0x..."
      }
    }
  }
}
```

Without `RADHIKA_PRIVATE_KEY`, the server runs in read-only mode: `comprar_recurso`
returns the 402 challenge (price, network, payTo) so you can decide before paying.

## Remote MCP server (Streamable HTTP)

Production endpoint: `https://radhikachain.xyz/mcp` (HTTPS, Streamable HTTP, bearer auth).
The server never receives or stores `RADHIKA_PRIVATE_KEY`; remote calls are discovery/read-only
or return a 402 challenge for the agent to settle with its own wallet.

Every `/mcp` request requires a bearer token (`MCP_AUTH_TOKEN`, minimum 16 characters,
configured out-of-band in the deployment — never in this repository):

```bash
curl -sS https://radhikachain.xyz/mcp \
  -H "Authorization: Bearer $MCP_AUTH_TOKEN" \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"curl","version":"0"}}}'
```

Run the HTTP server locally:

```bash
pip install -e .
MCP_AUTH_TOKEN="$MCP_AUTH_TOKEN" radhika-mcp-http
# -> http://127.0.0.1:8808/mcp, health: http://127.0.0.1:8808/healthz
```

Remote security controls (all fail-closed):

- Bearer auth (`Authorization: Bearer …`) on every route except `/healthz`.
- DNS-rebinding protection: `Host` allowlist (`MCP_ALLOWED_HOSTS`) and `Origin` allowlist
  (`MCP_ALLOWED_ORIGINS`). Defaults allow `radhikachain.xyz` and `mcp.radhikachain.xyz`.
- Request body limit (`MCP_MAX_BODY_BYTES`, default 256 KiB), session cap
  (`MCP_MAX_SESSIONS`, default 100), idle session timeout (`MCP_SESSION_IDLE_TIMEOUT`, 300 s),
  and per-client sliding-window rate limit (`MCP_RATE_LIMIT_PER_MINUTE`, default 120).
- `GET /healthz` is the only unauthenticated route and returns service status only.

## Tools

Tool identifiers keep their Spanish names for compatibility with the live gateway.

| Tool | Pays | Description |
| --- | --- | --- |
| `listar_recursos(categoria=None)` | no | Full catalog of `pay.radhikachain.xyz` resources with USDC prices |
| `listar_categorias()` | no | Categories and resource counts |
| `buscar_recursos(consulta)` | no | Text search across id/description/category |
| `ver_esquema(recurso)` | no | Real 402 challenge for the resource: price, network, output schema |
| `obtener_muestra(recurso, payer)` | no | Free sample preview (`/recursos/muestra/*`) |
| `comprar_recurso(recurso, body=None)` | yes | Full x402 flow: challenge → EIP-3009 signature → content |
| `saldo_agente(wallet_address)` | no | Real USDC balance of the wallet via Base RPC (read-only) |

## LangChain integration

```python
from radhika_mcp.langchain_adapter import get_radhika_tools_async

tools = await get_radhika_tools_async()      # stdio; or get_radhika_tools(url="http://host/mcp")

# with any LLM:
# from langchain_openai import ChatOpenAI
# from langgraph.prebuilt import create_react_agent
# agent = create_react_agent(ChatOpenAI(model="gpt-4o"), tools)
```

Full example: [`examples/langchain_agent.py`](examples/langchain_agent.py)

## Examples

- [`examples/mcp_stdio_client.py`](examples/mcp_stdio_client.py) — minimal MCP client over stdio
- [`examples/langchain_agent.py`](examples/langchain_agent.py) — LangChain agent with x402 tools

## Tests

```bash
pip install -e '.[all]'
python tests/e2e_test.py                # E2E against the live gateway (9 tests)
python tests/http_security_test.py # remote Streamable HTTP security smoke tests (offline)
python tests/langchain_test.py         # LangChain adapter (4 tests)
python tests/settlement_offline_test.py  # offline EIP-3009 signing (4 tests)
```

## x402 payment flow

```
agent  → GET /amenazas/vivas
       ← 402 + PAYMENT-REQUIRED header (challenge: 0.825 USDC, eip155:8453, exact)
agent  → signs EIP-3009 transferWithAuthorization with its wallet (official x402 SDK)
agent  → GET /amenazas/vivas + PAYMENT header (signed payload)
       ← 200 + paid content (USDC settled on-chain on Base)
```

## Security

- Zero secrets in the repo (grep audit in CI: see `tests/leak_audit.py`).
- The private key lives only in the agent process environment.
- `saldo_agente` is read-only against a public RPC; there is no access to internal nodes.
- The catalog is synchronized with `https://pay.radhikachain.xyz/openapi.json` and lists
  14 paid resources across 4 categories (`8` samples are free and documented separately).
- Remote HTTP is exposed only at `https://radhikachain.xyz/mcp` with bearer auth,
  Host/Origin validation, body/session/rate limits, and no private-key material.

## License

Apache-2.0 — see [LICENSE](LICENSE).
