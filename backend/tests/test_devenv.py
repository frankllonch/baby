from __future__ import annotations

import pytest
from httpx import AsyncClient


# ── /api/devenv/snapshot ──────────────────────────────────────────────────────

async def test_devenv_snapshot_returns_200(client: AsyncClient) -> None:
    resp = await client.get("/api/devenv/snapshot")
    assert resp.status_code == 200


async def test_devenv_snapshot_shape(client: AsyncClient) -> None:
    resp = await client.get("/api/devenv/snapshot")
    data = resp.json()
    assert "docker" in data
    assert "homebrew" in data
    assert "python" in data
    assert "node" in data
    assert "git" in data


async def test_devenv_snapshot_tool_status_valid(client: AsyncClient) -> None:
    resp = await client.get("/api/devenv/snapshot")
    data = resp.json()
    valid_statuses = {"available", "degraded", "unavailable"}

    for key in ("docker", "homebrew"):
        assert data[key]["tool"]["status"] in valid_statuses, (
            f"{key}.tool.status is invalid"
        )

    for key in ("python", "node"):
        for sub in ("tool",):
            assert data[key][sub]["status"] in valid_statuses

    assert data["git"]["tool"]["status"] in valid_statuses


async def test_devenv_snapshot_lists_are_lists(client: AsyncClient) -> None:
    resp = await client.get("/api/devenv/snapshot")
    data = resp.json()
    assert isinstance(data["docker"]["containers"], list)
    assert isinstance(data["docker"]["images"], list)
    assert isinstance(data["docker"]["volumes"], list)
    assert isinstance(data["docker"]["networks"], list)
    assert isinstance(data["homebrew"]["outdated"], list)
    assert isinstance(data["homebrew"]["services"], list)
    assert isinstance(data["git"]["repos"], list)


# ── sub-endpoints ─────────────────────────────────────────────────────────────

async def test_devenv_docker_endpoint(client: AsyncClient) -> None:
    resp = await client.get("/api/devenv/docker")
    assert resp.status_code == 200
    data = resp.json()
    assert "tool" in data
    assert "containers" in data
    assert data["tool"]["status"] in {"available", "degraded", "unavailable"}


async def test_devenv_homebrew_endpoint(client: AsyncClient) -> None:
    resp = await client.get("/api/devenv/homebrew")
    assert resp.status_code == 200
    data = resp.json()
    assert "tool" in data
    assert "outdated" in data


async def test_devenv_python_endpoint(client: AsyncClient) -> None:
    resp = await client.get("/api/devenv/python")
    assert resp.status_code == 200
    data = resp.json()
    for field in ("tool", "pyenv", "uv", "pip"):
        assert field in data
        assert data[field]["status"] in {"available", "degraded", "unavailable"}


async def test_devenv_node_endpoint(client: AsyncClient) -> None:
    resp = await client.get("/api/devenv/node")
    assert resp.status_code == 200
    data = resp.json()
    for field in ("tool", "nvm", "npm"):
        assert field in data
        assert data[field]["status"] in {"available", "degraded", "unavailable"}


async def test_devenv_git_endpoint(client: AsyncClient) -> None:
    resp = await client.get("/api/devenv/git")
    assert resp.status_code == 200
    data = resp.json()
    assert "tool" in data
    assert "repos" in data
    assert isinstance(data["repos"], list)
    assert isinstance(data["scan_paths"], list)


async def test_devenv_git_repo_shape(client: AsyncClient) -> None:
    resp = await client.get("/api/devenv/git")
    repos = resp.json()["repos"]
    for repo in repos:
        assert "name" in repo
        assert "path" in repo
        assert isinstance(repo["uncommitted_count"], int)
        assert isinstance(repo["ahead"], int)
        assert isinstance(repo["behind"], int)
        assert isinstance(repo["has_remote"], bool)


# ── degraded capability handling ──────────────────────────────────────────────

async def test_devenv_unavailable_tool_has_reason(client: AsyncClient) -> None:
    """Any tool that is unavailable must explain why."""
    resp = await client.get("/api/devenv/snapshot")
    data = resp.json()

    def check(obj: dict, path: str) -> None:
        status = obj.get("status")
        if status == "unavailable":
            assert obj.get("reason"), f"{path} is unavailable but has no reason"

    for section in ("docker", "homebrew"):
        check(data[section]["tool"], f"{section}.tool")

    for section in ("python", "node"):
        check(data[section]["tool"], f"{section}.tool")

    check(data["git"]["tool"], "git.tool")
