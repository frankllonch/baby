from __future__ import annotations

import asyncio
import logging
import time
from pathlib import Path

from models.common import CapabilityStatus
from models.devenv import GitRepoInfo, GitSnapshot, ToolInfo
from services.devenv.shell import cmd_exists, run_cmd

logger = logging.getLogger("baby.devenv.git")

_cache: GitSnapshot | None = None
_cache_expires: float = 0.0
_CACHE_TTL = 300.0

# Default scan roots; configurable via Settings.git_scan_paths.
_DEFAULT_SCAN_ROOTS = [
    "~/Projects",
    "~/Developer",
    "~/dev",
    "~/src",
    "~/code",
    "~/workspace",
]

_MAX_REPOS = 30
_MAX_DEPTH = 2


async def get_git_snapshot(scan_paths: list[str] | None = None) -> GitSnapshot:
    global _cache, _cache_expires
    if _cache is not None and time.monotonic() < _cache_expires:
        return _cache

    snap = await _fetch(scan_paths or _DEFAULT_SCAN_ROOTS)
    _cache = snap
    _cache_expires = time.monotonic() + _CACHE_TTL
    return snap


async def _fetch(raw_paths: list[str]) -> GitSnapshot:
    if not cmd_exists("git"):
        return GitSnapshot(
            tool=ToolInfo(status=CapabilityStatus.UNAVAILABLE, reason="git not found on PATH"),
            scan_paths=raw_paths,
        )

    ok, version_out = await run_cmd(["git", "--version"], timeout=5.0)
    if not ok:
        return GitSnapshot(
            tool=ToolInfo(status=CapabilityStatus.DEGRADED, reason="git --version failed"),
            scan_paths=raw_paths,
        )

    version = version_out.replace("git version ", "").strip()
    tool = ToolInfo(status=CapabilityStatus.AVAILABLE, version=version)

    # Find all git repos synchronously (fast filesystem walk, no I/O blocking).
    expanded_paths = [str(Path(p).expanduser()) for p in raw_paths]
    repo_paths = await asyncio.to_thread(_find_git_repos, expanded_paths)

    # Probe each repo in parallel with a per-repo timeout.
    tasks = [_probe_repo(p) for p in repo_paths]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    repos = [r for r in results if isinstance(r, GitRepoInfo)]

    return GitSnapshot(
        tool=tool,
        repos=repos,
        scan_paths=expanded_paths,
    )


def _find_git_repos(base_paths: list[str]) -> list[Path]:
    repos: list[Path] = []
    for base_str in base_paths:
        base = Path(base_str)
        if not base.is_dir():
            continue
        _walk(base, 0, repos)
        if len(repos) >= _MAX_REPOS:
            break
    return repos[:_MAX_REPOS]


def _walk(path: Path, depth: int, repos: list[Path]) -> None:
    if len(repos) >= _MAX_REPOS:
        return
    if (path / ".git").is_dir():
        repos.append(path)
        return  # don't recurse into a git repo's subdirectories
    if depth >= _MAX_DEPTH:
        return
    try:
        children = sorted(path.iterdir())
    except OSError:
        return
    for child in children:
        if child.name.startswith("."):
            continue
        if child.name in ("node_modules", "__pycache__", ".venv", "venv", "vendor"):
            continue
        if child.is_dir() and not child.is_symlink():
            _walk(child, depth + 1, repos)
            if len(repos) >= _MAX_REPOS:
                return


async def _probe_repo(path: Path) -> GitRepoInfo:
    """
    One call to `git status --porcelain=v2 --branch` gives branch, upstream
    ahead/behind, and all uncommitted changes in a single round-trip.
    """
    ok, out = await run_cmd(
        ["git", "-C", str(path), "status", "--porcelain=v2", "--branch"],
        timeout=3.0,
    )
    if not ok:
        # Fallback: at minimum report the repo exists.
        return GitRepoInfo(
            path=str(path),
            name=path.name,
            branch=None,
            uncommitted_count=0,
            ahead=0,
            behind=0,
            has_remote=False,
        )

    branch: str | None = None
    has_remote = False
    ahead = 0
    behind = 0
    uncommitted_count = 0

    for line in out.splitlines():
        if line.startswith("# branch.head "):
            branch = line[len("# branch.head "):].strip()
            if branch == "(detached)":
                branch = "HEAD (detached)"
        elif line.startswith("# branch.upstream "):
            has_remote = True
        elif line.startswith("# branch.ab "):
            parts = line[len("# branch.ab "):].strip().split()
            if len(parts) == 2:
                try:
                    ahead = int(parts[0].lstrip("+"))
                    behind = int(parts[1].lstrip("-"))
                except ValueError:
                    pass
        elif not line.startswith("#"):
            # Ordinary status entries (modified, untracked, renamed, …)
            uncommitted_count += 1

    return GitRepoInfo(
        path=str(path),
        name=path.name,
        branch=branch,
        uncommitted_count=uncommitted_count,
        ahead=ahead,
        behind=behind,
        has_remote=has_remote,
    )
