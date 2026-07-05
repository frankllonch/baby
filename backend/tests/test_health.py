from __future__ import annotations

import pytest
from httpx import AsyncClient


async def test_health_score_shape(client: AsyncClient) -> None:
    resp = await client.get("/api/health/score")
    assert resp.status_code == 200
    data = resp.json()
    assert "score" in data
    assert "grade" in data
    assert "penalties" in data
    assert isinstance(data["score"], (int, float))
    assert data["grade"] in ("A", "B", "C", "D", "F")
    assert isinstance(data["penalties"], list)


async def test_health_score_in_range(client: AsyncClient) -> None:
    resp = await client.get("/api/health/score")
    score = resp.json()["score"]
    assert 0 <= score <= 100
