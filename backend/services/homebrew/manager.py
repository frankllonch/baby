import asyncio
import subprocess
import json
from typing import Any


def _run(args: list[str]) -> str:
    result = subprocess.run(args, capture_output=True, text=True, timeout=30)
    return result.stdout.strip()


def get_formulae() -> list[str]:
    return _run(["brew", "list", "--formula"]).splitlines()


def get_casks() -> list[str]:
    return _run(["brew", "list", "--cask"]).splitlines()


def get_outdated() -> list[dict[str, Any]]:
    raw = _run(["brew", "outdated", "--json=v2"])
    try:
        data = json.loads(raw)
        return data.get("formulae", []) + data.get("casks", [])
    except (json.JSONDecodeError, KeyError):
        return []


def get_services() -> list[dict[str, Any]]:
    raw = _run(["brew", "services", "list", "--json"])
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return []


async def _brew(*args: str) -> dict[str, str]:
    proc = await asyncio.create_subprocess_exec(
        "brew", *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    return {"output": (stdout.decode() + stderr.decode()).strip()}


async def update() -> dict[str, str]:
    return await _brew("update")


async def upgrade() -> dict[str, str]:
    return await _brew("upgrade")


async def cleanup() -> dict[str, str]:
    return await _brew("cleanup")
