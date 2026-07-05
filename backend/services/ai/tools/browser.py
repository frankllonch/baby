from __future__ import annotations

import logging
from typing import Any
from urllib.parse import urlparse

from models.ai import ToolAvailability, ToolStatus
from services.ai.tools.base import ToolBase
from services.devenv.shell import run_cmd

logger = logging.getLogger("baby.ai.tools.browser")

# Schemes that may be opened
_ALLOWED_SCHEMES = {"http", "https"}


def _is_safe_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        return parsed.scheme in _ALLOWED_SCHEMES and bool(parsed.netloc)
    except Exception:
        return False


class BrowserTool(ToolBase):
    """
    Minimal browser integration: open URLs and read open Safari tabs.

    Opening a URL uses the system default browser — no remote API calls.
    Tab reading uses AppleScript against Safari when available.
    """

    @property
    def name(self) -> str:
        return "browser"

    @property
    def description(self) -> str:
        return "Open URLs in the default browser, read open Safari tabs"

    async def status(self) -> ToolStatus:
        return self._available()

    async def gather_context(self, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Return list of open Safari tab URLs."""
        return await self.list_tabs()

    async def open_url(self, url: str) -> dict[str, Any]:
        if not _is_safe_url(url):
            return {"error": f"URL not allowed or malformed: {url}"}
        ok, out = await run_cmd(["open", url], timeout=5.0)
        return {"opened": ok, "url": url, "note": out if not ok else ""}

    async def list_tabs(self) -> dict[str, Any]:
        script = """
tell application "Safari"
    set tab_list to {}
    repeat with w in every window
        repeat with t in every tab of w
            set tab_list to tab_list & {URL of t as string}
        end repeat
    end repeat
    return tab_list
end tell
"""
        ok, out = await run_cmd(["osascript", "-e", script.strip()], timeout=5.0)
        if not ok:
            return {"tabs": [], "note": "Safari not running or tabs not accessible"}
        tabs = [t.strip() for t in out.strip().split(",") if t.strip()]
        return {"tabs": tabs}
