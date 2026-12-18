"""
Catálogo público de recursos x402 y MPP de RadhikaChain.

Sincronizado con https://pay.radhikachain.xyz/openapi.json.
NO contiene secretos: solo rutas, métodos, precios y descripciones públicas.
La fuente de verdad del PRECIO de cada recurso es el challenge 402 del
recurso individual (ver herramienta ``ver_esquema``).
"""

from __future__ import annotations

import os

GATEWAY_URL = os.getenv("RADHIKA_GATEWAY_URL", "https://pay.radhikachain.xyz").rstrip("/")
CATALOG_GENERATED = "2026-12-18T03:10:00Z"
X402_VERSION = "2"
SETTLEMENT_NETWORK = "base"
SETTLEMENT_CHAIN_ID = 8453
SETTLEMENT_ASSET = "USDC"
SETTLEMENT_ASSET_CONTRACT = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"  # USDC on Base

CATALOG = [
    {
        "id": "/recursos/signals",
        "method": "GET",
        "category": "market_signals",
        "price_usd": 0.01,
        "price_atomic_usdc": "10000",
        "description": "Live aggregated chain, BTC oracle, and perimeter telemetry signals.",
        "sample_url": f"{GATEWAY_URL}/recursos/muestra/signals",
        "resource_url": f"{GATEWAY_URL}/recursos/signals",
    },
    {
        "id": "/recursos/amenazas/vivas",
        "method": "GET",
        "category": "security_telemetry",
        "price_usd": 0.01,
        "price_atomic_usdc": "10000",
        "description": "Live attackers: source IPs, scanned ports, TCP flags, TTL and OS fingerprint (XDP/eBPF sensor).",
        "sample_url": f"{GATEWAY_URL}/recursos/muestra/amenazas/vivas",
        "resource_url": f"{GATEWAY_URL}/recursos/amenazas/vivas",
    },
    {
        "id": "/recursos/attacks/pending",
        "method": "GET",
        "category": "security_telemetry",
        "price_usd": 0.01,
        "price_atomic_usdc": "10000",
        "description": "Pending perimeter attack classifications awaiting confirmation.",
        "sample_url": f"{GATEWAY_URL}/recursos/muestra/attacks/pending",
        "resource_url": f"{GATEWAY_URL}/recursos/attacks/pending",
    },
    {
        "id": "/recursos/attacks/confirmed",
        "method": "GET",
        "category": "security_telemetry",
        "price_usd": 0.01,
        "price_atomic_usdc": "10000",
        "description": "Confirmed perimeter attack events anchored with proof hashes.",
        "sample_url": f"{GATEWAY_URL}/recursos/muestra/attacks/confirmed",
        "resource_url": f"{GATEWAY_URL}/recursos/attacks/confirmed",
    },
    {
        "id": "/recursos/xdp/live",
        "method": "GET",
        "category": "security_telemetry",
        "price_usd": 0.01,
        "price_atomic_usdc": "10000",
        "description": "Live multi-region XDP/eBPF packet drop counters and JA3 fingerprints.",
        "sample_url": f"{GATEWAY_URL}/recursos/muestra/xdp/live",
        "resource_url": f"{GATEWAY_URL}/recursos/xdp/live",
    },
    {
        "id": "/recursos/btc/live",
        "method": "GET",
        "category": "btc_telemetry",
        "price_usd": 0.01,
        "price_atomic_usdc": "10000",
        "description": "Live Bitcoin mainnet node sync, mempool, and WSS stream status from btc-gateway.",
        "sample_url": f"{GATEWAY_URL}/recursos/muestra/btc/live",
        "resource_url": f"{GATEWAY_URL}/recursos/btc/live",
    },
    {
        "id": "/recursos/mempool",
        "method": "GET",
        "category": "btc_telemetry",
        "price_usd": 0.01,
        "price_atomic_usdc": "10000",
        "description": "Live Bitcoin Core mempool size, fee estimates, and unconfirmed transactions.",
        "sample_url": f"{GATEWAY_URL}/recursos/muestra/mempool",
        "resource_url": f"{GATEWAY_URL}/recursos/mempool",
    },
    {
        "id": "/recursos/chain/health",
        "method": "GET",
        "category": "btc_telemetry",
        "price_usd": 0.01,
        "price_atomic_usdc": "10000",
        "description": "Radhika infrastructure and Arc RPC health status telemetry.",
        "sample_url": f"{GATEWAY_URL}/recursos/muestra/chain/health",
        "resource_url": f"{GATEWAY_URL}/recursos/chain/health",
    },
    {
        "id": "/recursos/paquete/defensa",
        "method": "GET",
        "category": "bundles_and_passes",
        "price_usd": 0.05,
        "price_atomic_usdc": "50000",
        "description": "Bundled defense intelligence combining amenazas/vivas, pending/confirmed attacks, and XDP telemetry.",
        "sample_url": None,
        "resource_url": f"{GATEWAY_URL}/recursos/paquete/defensa",
    },
    {
        "id": "/recursos/paquete/mercado",
        "method": "GET",
        "category": "bundles_and_passes",
        "price_usd": 0.05,
        "price_atomic_usdc": "50000",
        "description": "Bundled Bitcoin, mempool, chain health, and live signal feeds.",
        "sample_url": None,
        "resource_url": f"{GATEWAY_URL}/recursos/paquete/mercado",
    },
    {
        "id": "/recursos/suscripcion/dia",
        "method": "GET",
        "category": "bundles_and_passes",
        "price_usd": 10.0,
        "price_atomic_usdc": "10000000",
        "description": "24-hour subscription pass for RadhikaChain paid resources.",
        "sample_url": None,
        "resource_url": f"{GATEWAY_URL}/recursos/suscripcion/dia",
    },
    {
        "id": "/recursos/suscripcion/semana",
        "method": "GET",
        "category": "bundles_and_passes",
        "price_usd": 50.0,
        "price_atomic_usdc": "50000000",
        "description": "7-day subscription pass for RadhikaChain paid resources.",
        "sample_url": None,
        "resource_url": f"{GATEWAY_URL}/recursos/suscripcion/semana",
    },
    {
        "id": "/recursos/suscripcion/mes",
        "method": "GET",
        "category": "bundles_and_passes",
        "price_usd": 175.0,
        "price_atomic_usdc": "175000000",
        "description": "30-day subscription pass for RadhikaChain paid resources.",
        "sample_url": None,
        "resource_url": f"{GATEWAY_URL}/recursos/suscripcion/mes",
    },
    {
        "id": "/recursos/suscripcion/anual",
        "method": "GET",
        "category": "bundles_and_passes",
        "price_usd": 1750.0,
        "price_atomic_usdc": "1750000000",
        "description": "Annual subscription pass for RadhikaChain paid resources.",
        "sample_url": None,
        "resource_url": f"{GATEWAY_URL}/recursos/suscripcion/anual",
    },
]

CATEGORIES = sorted({r["category"] for r in CATALOG})
