from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

from models.ai import ToolAvailability, ToolStatus
from services.ai.tools.base import ToolBase
from services.maintenance import huge_folders, duplicates

logger = logging.getLogger("baby.ai.tools.filesystem")

# Safety: tool may only access paths under these roots by default.
_SAFE_ROOTS = [
    Path.home(),
    Path("/tmp"),
    Path("/var/folders"),
]


def _is_safe_path(p: Path) -> bool:
    try:
        resolved = p.resolve()
        return any(
            resolved == r or r in resolved.parents
            for r in _SAFE_ROOTS
        )
    except Exception:
        return False


class FilesystemTool(ToolBase):
    """Search, read, list, find-large-files, find-duplicates within safe boundaries."""

    @property
    def name(self) -> str:
        return "filesystem"

    @property
    def description(self) -> str:
        return "Search files, list folders, find large files and duplicates"

    async def status(self) -> ToolStatus:
        return self._available()

    async def gather_context(self, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """
        Gather filesystem context.

        params:
          root       - path to scan (default: home directory)
          min_size_gb - float, min folder size for large-file scan (default: 0.5)
          max_depth  - int (default: 2)
          top_n      - int (default: 20)
        """
        p = params or {}
        root = os.path.expanduser(p.get("root", "~"))
        min_size_gb = float(p.get("min_size_gb", 0.5))
        max_depth = int(p.get("max_depth", 2))
        top_n = int(p.get("top_n", 20))

        root_path = Path(root)
        if not _is_safe_path(root_path):
            return {"error": f"Path not in allowed roots: {root}"}

        try:
            scan = await huge_folders.scan(
                root=str(root_path),
                min_size_gb=min_size_gb,
                max_depth=max_depth,
                top_n=top_n,
            )
            return {
                "root": str(root_path),
                "large_folders": [
                    {
                        "path": f.path,
                        "size_gb": f.size_gb,
                        "size_human": f.size_human,
                    }
                    for f in scan.folders
                ],
                "scanned_at": scan.scanned_at.isoformat(),
                "total_found": scan.total_found,
            }
        except Exception as exc:
            logger.warning("FilesystemTool.gather_context failed: %s", exc)
            return {"error": str(exc)}

    async def list_folder(self, path: str, limit: int = 50) -> dict[str, Any]:
        """List immediate children of a directory."""
        p = Path(os.path.expanduser(path))
        if not _is_safe_path(p):
            return {"error": f"Path not allowed: {path}"}
        if not p.is_dir():
            return {"error": f"Not a directory: {path}"}
        try:
            entries = []
            for child in sorted(p.iterdir())[:limit]:
                stat = child.stat()
                entries.append({
                    "name": child.name,
                    "type": "dir" if child.is_dir() else "file",
                    "size_bytes": stat.st_size if child.is_file() else None,
                })
            return {"path": str(p), "entries": entries}
        except Exception as exc:
            return {"error": str(exc)}

    async def read_file(self, path: str, max_bytes: int = 32_768) -> dict[str, Any]:
        """Read a text file (capped at max_bytes for safety)."""
        p = Path(os.path.expanduser(path))
        if not _is_safe_path(p):
            return {"error": f"Path not allowed: {path}"}
        if not p.is_file():
            return {"error": f"Not a file: {path}"}
        try:
            content = p.read_bytes()[:max_bytes].decode(errors="replace")
            return {"path": str(p), "content": content, "truncated": len(content) == max_bytes}
        except Exception as exc:
            return {"error": str(exc)}

    async def find_duplicates(self, root: str, min_size_mb: float = 1.0) -> dict[str, Any]:
        """Find duplicate files by content hash."""
        p = Path(os.path.expanduser(root))
        if not _is_safe_path(p):
            return {"error": f"Path not allowed: {root}"}
        try:
            scan = await duplicates.scan(root=str(p), min_size_mb=min_size_mb, max_files=5000)
            return {
                "groups": [
                    {
                        "size_bytes": g.size_bytes,
                        "count": g.count,
                        "wasted_bytes": g.wasted_bytes,
                        "paths": g.paths[:5],
                    }
                    for g in scan.groups[:20]
                ],
                "total_wasted_bytes": scan.total_wasted_bytes,
                "scanned_at": scan.scanned_at.isoformat(),
            }
        except Exception as exc:
            logger.warning("find_duplicates failed: %s", exc)
            return {"error": str(exc)}
