import asyncio
import subprocess
import json
from typing import Any


def _run(args: list[str]) -> str:
    result = subprocess.run(args, capture_output=True, text=True, timeout=10)
    return result.stdout.strip()


def get_containers() -> list[dict[str, Any]]:
    raw = _run(["docker", "ps", "-a", "--format", "json"])
    return [json.loads(line) for line in raw.splitlines() if line.strip()]


def get_images() -> list[dict[str, Any]]:
    raw = _run(["docker", "images", "--format", "json"])
    return [json.loads(line) for line in raw.splitlines() if line.strip()]


def get_volumes() -> list[dict[str, Any]]:
    raw = _run(["docker", "volume", "ls", "--format", "json"])
    return [json.loads(line) for line in raw.splitlines() if line.strip()]


def get_networks() -> list[dict[str, Any]]:
    raw = _run(["docker", "network", "ls", "--format", "json"])
    return [json.loads(line) for line in raw.splitlines() if line.strip()]


async def _docker(*args: str) -> dict[str, Any]:
    proc = await asyncio.create_subprocess_exec(
        "docker", *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    return {
        "success": proc.returncode == 0,
        "output": (stdout.decode() + stderr.decode()).strip(),
    }


async def start_container(container_id: str) -> dict[str, Any]:
    return await _docker("start", container_id)


async def stop_container(container_id: str) -> dict[str, Any]:
    return await _docker("stop", container_id)


async def restart_container(container_id: str) -> dict[str, Any]:
    return await _docker("restart", container_id)


async def prune() -> dict[str, Any]:
    return await _docker("system", "prune", "-a", "-f")
