from __future__ import annotations

import pytest
from httpx import AsyncClient


async def test_snapshot_top_level_keys(client: AsyncClient) -> None:
    resp = await client.get("/api/metrics/snapshot")
    assert resp.status_code == 200
    data = resp.json()
    for key in ("cpu", "memory", "disk", "network", "battery", "gpu",
                "processes", "processes_by_mem"):
        assert key in data, f"missing key: {key}"


async def test_snapshot_cpu_shape(client: AsyncClient) -> None:
    resp = await client.get("/api/metrics/snapshot")
    cpu = resp.json()["cpu"]
    assert "total_percent" in cpu
    assert "per_core" in cpu
    assert "load_avg" in cpu
    assert isinstance(cpu["per_core"], list)
    assert len(cpu["per_core"]) > 0
    assert 0.0 <= cpu["total_percent"] <= 100.0


async def test_snapshot_memory_shape(client: AsyncClient) -> None:
    resp = await client.get("/api/metrics/snapshot")
    mem = resp.json()["memory"]
    for field in ("total", "available", "used", "percent",
                  "swap_total", "swap_used", "swap_percent"):
        assert field in mem
    assert mem["total"] > 0
    assert 0.0 <= mem["percent"] <= 100.0


async def test_snapshot_disk_shape(client: AsyncClient) -> None:
    resp = await client.get("/api/metrics/snapshot")
    disk = resp.json()["disk"]
    for field in ("total", "used", "free", "percent",
                  "read_bytes_sec", "write_bytes_sec"):
        assert field in disk
    assert disk["total"] > 0


async def test_snapshot_network_shape(client: AsyncClient) -> None:
    resp = await client.get("/api/metrics/snapshot")
    net = resp.json()["network"]
    assert "bytes_sent_sec" in net
    assert "bytes_recv_sec" in net
    assert "connections" in net


async def test_snapshot_battery_shape(client: AsyncClient) -> None:
    resp = await client.get("/api/metrics/snapshot")
    bat = resp.json()["battery"]
    for field in ("percent", "charging", "time_left",
                  "power_plugged", "cycle_count", "power_source"):
        assert field in bat
    # power_source is None or a known string — never an unexpected value
    if bat["power_source"] is not None:
        assert bat["power_source"] in ("battery", "ac")


async def test_snapshot_gpu_shape(client: AsyncClient) -> None:
    resp = await client.get("/api/metrics/snapshot")
    gpu = resp.json()["gpu"]
    assert "available" in gpu
    assert isinstance(gpu["available"], bool)


async def test_processes_by_cpu_shape(client: AsyncClient) -> None:
    resp = await client.get("/api/metrics/snapshot")
    procs = resp.json()["processes"]
    assert isinstance(procs, list)
    if procs:
        p = procs[0]
        for field in ("pid", "name", "cpu_percent", "memory_mb",
                      "memory_percent", "status", "username"):
            assert field in p


async def test_processes_by_mem_present(client: AsyncClient) -> None:
    resp = await client.get("/api/metrics/snapshot")
    by_mem = resp.json()["processes_by_mem"]
    assert isinstance(by_mem, list)
    if len(by_mem) >= 2:
        # Verify descending memory order
        assert by_mem[0]["memory_mb"] >= by_mem[1]["memory_mb"]


async def test_processes_cpu_ranked(client: AsyncClient) -> None:
    resp = await client.get("/api/metrics/snapshot")
    procs = resp.json()["processes"]
    if len(procs) >= 2:
        assert procs[0]["cpu_percent"] >= procs[1]["cpu_percent"]


async def test_snapshot_battery_degraded(client: AsyncClient) -> None:
    """Battery fields are nullable — all None is valid (desktop/VM)."""
    resp = await client.get("/api/metrics/snapshot")
    bat = resp.json()["battery"]
    # Either percent is a float or the machine has no battery and all are None
    if bat["percent"] is None:
        assert bat["charging"] is None
        assert bat["power_source"] is None
    else:
        assert 0.0 <= bat["percent"] <= 100.0
