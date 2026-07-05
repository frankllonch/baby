from __future__ import annotations

"""
Local runtime preferences — selected provider/model and related UX settings.

Stored as JSON at ~/.baby/preferences.json so the user's choice persists
across backend restarts and machine reboots.
"""

import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path

from models.runtime import RuntimePrefs, RuntimePrefsUpdate

logger = logging.getLogger("baby.runtime.preferences")

_PREFS_PATH: Path | None = None


def setup_preferences(data_dir: str) -> None:
    global _PREFS_PATH
    p = Path(os.path.expanduser(data_dir))
    p.mkdir(parents=True, exist_ok=True)
    _PREFS_PATH = p / "preferences.json"
    logger.info("preferences path=%s", _PREFS_PATH)


def _path() -> Path:
    if _PREFS_PATH is None:
        fallback = Path.home() / ".baby" / "preferences.json"
        fallback.parent.mkdir(parents=True, exist_ok=True)
        return fallback
    return _PREFS_PATH


def read() -> RuntimePrefs:
    p = _path()
    if not p.exists():
        return RuntimePrefs()
    try:
        raw = json.loads(p.read_text())
        return RuntimePrefs.model_validate(raw)
    except Exception as exc:
        logger.warning("preferences read failed: %s — returning defaults", exc)
        return RuntimePrefs()


def write(update: RuntimePrefsUpdate) -> RuntimePrefs:
    current = read()
    patch = update.model_dump(exclude_none=True)
    updated = current.model_copy(update={**patch, "updated_at": datetime.now(tz=timezone.utc)})
    p = _path()
    try:
        p.write_text(updated.model_dump_json(indent=2))
        logger.info("preferences updated fields=%s", list(patch.keys()))
    except Exception as exc:
        logger.error("preferences write failed: %s", exc)
    return updated
