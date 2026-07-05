from __future__ import annotations

"""
Startup health checks — run once at app start and on-demand via the API.

Each check is fast (HTTP probe or subprocess) with a short timeout so the
startup endpoint responds in under 5 seconds even when everything is down.
"""

import asyncio
import logging
import os
import subprocess
import time
from pathlib import Path

import httpx

from models.runtime import ServiceCheck, StartupStatus
from services.devenv.shell import _extended_path

logger = logging.getLogger("baby.runtime.startup")

_PROBE_TIMEOUT = 2.5  # seconds


async def _probe_http(url: str) -> tuple[bool, str]:
    try:
        async with httpx.AsyncClient(timeout=_PROBE_TIMEOUT) as client:
            r = await client.get(url)
            return r.status_code < 500, f"HTTP {r.status_code}"
    except Exception as exc:
        return False, str(exc)


def _probe_docker_sync() -> tuple[bool, str]:
    import shutil
    docker_bin = shutil.which("docker", path=_extended_path())
    if not docker_bin:
        return False, "docker not found"
    try:
        result = subprocess.run(
            [docker_bin, "info", "--format", "{{.ServerVersion}}"],
            capture_output=True, text=True, timeout=3,
            env={**os.environ, "PATH": _extended_path()},
        )
        if result.returncode == 0:
            return True, result.stdout.strip()
        return False, result.stderr.strip() or "docker info failed"
    except FileNotFoundError:
        return False, "docker not found"
    except subprocess.TimeoutExpired:
        return False, "docker info timed out"


async def run_startup_checks(
    ollama_url: str,
    lmstudio_url: str,
    data_dir: str,
) -> StartupStatus:
    t0 = time.perf_counter()

    # Run HTTP probes concurrently (LM Studio is optional — probe only to show status if present)
    ollama_task   = asyncio.create_task(_probe_http(f"{ollama_url}/api/tags"))
    lmstudio_task = asyncio.create_task(_probe_http(f"{lmstudio_url}/v1/models"))
    docker_task   = asyncio.get_event_loop().run_in_executor(None, _probe_docker_sync)

    (ollama_ok, ollama_msg), (lm_ok, lm_msg), (docker_ok, docker_msg) = await asyncio.gather(
        ollama_task, lmstudio_task, docker_task
    )

    # Data dir / DB check (sync, instant)
    data_path = Path(data_dir).expanduser()
    db_path   = data_path / "telemetry.db"
    audit_path = data_path / "audit.db"
    data_ok = data_path.exists()
    data_msg = f"{data_path}" if data_ok else f"missing: {data_path}"

    elapsed_ms = int((time.perf_counter() - t0) * 1000)

    checks = [
        ServiceCheck(
            name="ollama",
            ok=ollama_ok,
            message=ollama_msg,
            hint="Run: ollama serve" if not ollama_ok else None,
        ),
        # LM Studio is optional — only include the check when it's actually running
        *(
            [ServiceCheck(name="lmstudio", ok=True, message=lm_msg, hint=None)]
            if lm_ok else []
        ),
        ServiceCheck(
            name="docker",
            ok=docker_ok,
            message=docker_msg,
            hint="Open Docker Desktop to start the Docker daemon" if not docker_ok else None,
        ),
        ServiceCheck(
            name="data_dir",
            ok=data_ok,
            message=data_msg,
            hint=f"Run: mkdir -p {data_path}" if not data_ok else None,
        ),
        ServiceCheck(
            name="telemetry_db",
            ok=db_path.exists(),
            message=str(db_path) if db_path.exists() else "not yet created",
            hint=None,
        ),
        ServiceCheck(
            name="audit_db",
            ok=audit_path.exists(),
            message=str(audit_path) if audit_path.exists() else "not yet created",
            hint=None,
        ),
    ]

    ai_available = ollama_ok or lm_ok
    all_critical = data_ok  # only data dir is truly critical

    return StartupStatus(
        ok=all_critical,
        ai_available=ai_available,
        checks=checks,
        probe_ms=elapsed_ms,
    )
