from __future__ import annotations

import pytest
from httpx import AsyncClient


async def test_diagnostics_info_shape(client: AsyncClient) -> None:
    resp = await client.get("/api/diagnostics/info")
    assert resp.status_code == 200
    data = resp.json()
    assert data["app"] == "baby"
    assert "version" in data
    assert "uptime_seconds" in data
    assert "python" in data
    assert "capabilities" in data
    assert "providers" in data
    assert "services" in data


async def test_diagnostics_capabilities_list(client: AsyncClient) -> None:
    resp = await client.get("/api/diagnostics/capabilities")
    assert resp.status_code == 200
    caps = resp.json()
    assert isinstance(caps, list)
    names = {c["name"] for c in caps}
    assert "cpu" in names
    assert "memory" in names
    assert "network" in names
    for cap in caps:
        assert cap["status"] in ("available", "degraded", "unavailable")


async def test_diagnostics_providers_listed(client: AsyncClient) -> None:
    resp = await client.get("/api/diagnostics/info")
    providers = resp.json()["providers"]
    provider_names = {p["name"] for p in providers}
    assert "ollama" in provider_names
    assert "lmstudio" in provider_names
