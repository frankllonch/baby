from __future__ import annotations

import asyncio
import logging
import os
import shutil
from functools import lru_cache
from pathlib import Path

logger = logging.getLogger("baby.devenv.shell")


@lru_cache(maxsize=1)
def _extended_path() -> str:
    """
    Build a PATH string that covers common macOS developer tool locations.

    LaunchAgents inherit a minimal PATH (/usr/bin:/bin:/usr/sbin:/sbin).
    This supplements it with Homebrew, Docker CLI, uv/pipx, Cargo, and fnm.
    """
    home = Path.home()
    extras: list[str] = [
        "/opt/homebrew/bin",                           # Homebrew (Apple Silicon)
        "/opt/homebrew/sbin",
        "/usr/local/bin",                              # Homebrew (Intel) + Docker CLI
        "/usr/local/sbin",
        str(home / ".local" / "bin"),                  # uv, pipx, rye …
        str(home / ".cargo" / "bin"),                  # Rust / cargo-installed tools
    ]

    # fnm: stable alias path beats the ephemeral multishell symlink
    fnm_default = home / ".local" / "share" / "fnm" / "aliases" / "default" / "bin"
    if fnm_default.is_dir():
        extras.insert(0, str(fnm_default))
    else:
        # Fall back: pick the highest version directory
        fnm_versions = home / ".local" / "share" / "fnm" / "node-versions"
        if fnm_versions.is_dir():
            candidates = sorted(fnm_versions.iterdir(), reverse=True)
            if candidates:
                extras.insert(0, str(candidates[0] / "installation" / "bin"))

    system = os.environ.get("PATH", "")
    seen: set[str] = set()
    ordered: list[str] = []
    for p in extras + system.split(":"):
        if p and p not in seen:
            seen.add(p)
            ordered.append(p)
    return ":".join(ordered)


# Some tools have versioned fallback names (e.g. `pip` → `pip3` on macOS).
_FALLBACKS: dict[str, list[str]] = {
    "pip":    ["pip3", "pip3.12", "pip3.11", "pip3.10", "pip3.9"],
    "python": ["python3"],
}


def _resolve(name: str) -> str | None:
    """Return the absolute path for *name*, searching the extended PATH.
    Falls back to versioned aliases (pip→pip3, python→python3) when needed."""
    p = _extended_path()
    found = shutil.which(name, path=p)
    if found:
        return found
    for alias in _FALLBACKS.get(name, []):
        found = shutil.which(alias, path=p)
        if found:
            return found
    return None


async def run_cmd(args: list[str], timeout: float = 10.0) -> tuple[bool, str]:
    """
    Run a subprocess command safely.  Returns (success, output).  Never raises.

    The first element of *args* is resolved via the extended PATH so commands
    work even when the process PATH (e.g. inside a LaunchAgent) is minimal.
    """
    resolved = _resolve(args[0]) or args[0]
    cmd = [resolved, *args[1:]]
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env={**os.environ, "PATH": _extended_path()},
        )
        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.communicate()
            logger.debug("command timed out after %.1fs: %s", timeout, args[0])
            return False, f"timeout after {timeout:.0f}s"

        output = (
            stdout.decode(errors="replace") + stderr.decode(errors="replace")
        ).strip()
        return proc.returncode == 0, output

    except FileNotFoundError:
        return False, f"command not found: {args[0]}"
    except Exception as exc:
        logger.debug("command error [%s]: %s", args[0], exc)
        return False, str(exc)


def cmd_exists(name: str) -> bool:
    """Return True if *name* is found on the extended PATH."""
    return _resolve(name) is not None
