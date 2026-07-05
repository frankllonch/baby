from __future__ import annotations

import logging
from typing import Any

from models.ai import CalendarEvent, CalendarSummary, ToolAvailability, ToolStatus
from services.ai.tools.base import ToolBase
from services.devenv.shell import run_cmd

logger = logging.getLogger("baby.ai.tools.calendar")

_CALENDARS_SCRIPT = 'tell application "Calendar" to return name of every calendar'

_EVENTS_SCRIPT = """
tell application "Calendar"
    set today_start to current date
    set hours of today_start to 0
    set minutes of today_start to 0
    set seconds of today_start to 0
    set range_end to today_start + {days} * days
    set out to ""
    repeat with cal in every calendar
        set cal_name to name of cal as string
        try
            set evts to (every event of cal whose start date is greater than or equal to today_start and start date is less than range_end)
            repeat with e in evts
                set title to summary of e as string
                set sdate to start date of e as string
                try
                    set edate to end date of e as string
                on error
                    set edate to ""
                end try
                try
                    set loc to location of e as string
                on error
                    set loc to ""
                end try
                set out to out & title & "|||" & cal_name & "|||" & sdate & "|||" & edate & "|||" & loc & "\\n"
            end repeat
        end try
    end repeat
    return out
end tell
"""


async def _osascript(script: str, timeout: float = 10.0) -> tuple[bool, str]:
    return await run_cmd(["osascript", "-e", script.strip()], timeout=timeout)


class CalendarTool(ToolBase):
    """
    Apple Calendar read-only integration via AppleScript.

    Reads calendar names and upcoming events.
    Event creation returns a structured preview; no calendar writes are automatic.
    """

    @property
    def name(self) -> str:
        return "calendar"

    @property
    def description(self) -> str:
        return "Read Apple Calendar events for upcoming days, list calendars"

    async def status(self) -> ToolStatus:
        ok, _ = await _osascript('tell application "Calendar" to return "ok"', timeout=3.0)
        return self._available() if ok else self._unavailable(
            "Apple Calendar not accessible via AppleScript"
        )

    async def gather_context(self, params: dict[str, Any] | None = None) -> dict[str, Any]:
        p = params or {}
        days = int(p.get("days", 7))
        summary = await self.get_summary(days=days)
        return {
            "calendars": summary.calendars,
            "upcoming_events": [
                {
                    "title": e.title,
                    "calendar": e.calendar,
                    "start": e.start,
                    "end": e.end,
                    "location": e.location,
                }
                for e in summary.upcoming
            ],
        }

    async def get_summary(self, days: int = 7) -> CalendarSummary:
        # Calendar names
        ok_cal, cal_out = await _osascript(_CALENDARS_SCRIPT)
        calendars: list[str] = []
        if ok_cal and cal_out.strip():
            calendars = [c.strip() for c in cal_out.strip().split(",") if c.strip()]

        if not calendars:
            return CalendarSummary(
                calendars=[],
                upcoming=[],
                availability=ToolAvailability.DEGRADED,
                reason="No calendars found or Calendar app not accessible",
            )

        # Upcoming events
        script = _EVENTS_SCRIPT.format(days=days)
        ok_evt, evt_out = await _osascript(script, timeout=15.0)
        events: list[CalendarEvent] = []
        if ok_evt and evt_out.strip():
            for line in evt_out.strip().splitlines():
                parts = line.split("|||")
                if len(parts) < 3:
                    continue
                title = parts[0].strip()
                cal   = parts[1].strip()
                start = parts[2].strip()
                end   = parts[3].strip() if len(parts) > 3 else None
                loc   = parts[4].strip() or None if len(parts) > 4 else None
                events.append(CalendarEvent(
                    title=title, calendar=cal, start=start, end=end, location=loc
                ))

        return CalendarSummary(calendars=calendars, upcoming=events)
