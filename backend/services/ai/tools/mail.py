from __future__ import annotations

import logging
import uuid
from typing import Any

from models.ai import (
    DraftRequest,
    DraftResult,
    MailInboxSummary,
    MailMessage,
    ToolAvailability,
    ToolStatus,
)
from services.ai.tools.base import ToolBase
from services.devenv.shell import run_cmd

logger = logging.getLogger("baby.ai.tools.mail")

# ── AppleScript helpers ───────────────────────────────────────────────────────

# Count total + unread across all account INBOXes.
# Uses `mailbox "INBOX" of account` instead of the pseudo `inbox` object
# which is unreliable when Mail has not been the front app recently.
# Uses the mailbox's own `unread count` property rather than filtering
# `messages whose read status is false` — that predicate forces Mail to
# check every message individually and can take minutes (or blow Mail's
# own 120s AppleEvent timeout) on large mailboxes, silently zeroing out
# the whole summary.
_INBOX_SUMMARY_SCRIPT = """
tell application "Mail"
    set totalCount to 0
    set unreadCount to 0
    repeat with acct in every account
        try
            set mb to mailbox "INBOX" of acct
            set totalCount to totalCount + (count of messages of mb)
            set unreadCount to unreadCount + (unread count of mb)
        end try
    end repeat
    return (totalCount as string) & "|" & (unreadCount as string)
end tell
"""

_LIST_ACCOUNTS_SCRIPT = """
tell application "Mail"
    set names to {}
    repeat with acct in every account
        set names to names & {name of acct as string}
    end repeat
    return names
end tell
"""


def _build_read_script(per_acct: int) -> str:
    # Reads the most recent `per_acct` messages from *each* account's INBOX.
    # Messages in Mail's AppleScript are indexed oldest-first, so we take
    # from the end of each mailbox.
    return f"""
tell application "Mail"
    set out to ""
    repeat with acct in every account
        try
            set mb to mailbox "INBOX" of acct
            set n to count of messages of mb
            if n > 0 then
                set startIdx to n - {per_acct} + 1
                if startIdx < 1 then set startIdx to 1
                set recentMsgs to messages startIdx through n of mb
                repeat with m in recentMsgs
                    set subj to subject of m as string
                    set sndr to sender of m as string
                    set isReadStr to read status of m as string
                    set dt to date received of m as string
                    set acctName to name of acct as string
                    set out to out & subj & "|||" & sndr & "|||" & isReadStr & "|||" & dt & "|||" & acctName & "\\n"
                end repeat
            end if
        end try
    end repeat
    return out
end tell
"""


def _build_draft_script(to: str, subject: str, body: str) -> str:
    to_esc      = to.replace('"', '""')
    subject_esc = subject.replace('"', '""')
    body_esc    = body.replace('"', '""').replace("\n", "\\n")
    return f"""
tell application "Mail"
    set newMsg to make new outgoing message with properties {{subject:"{subject_esc}", content:"{body_esc}", visible:true}}
    tell newMsg
        make new to recipient with properties {{address:"{to_esc}"}}
    end tell
    activate
    return id of newMsg as string
end tell
"""


async def _osascript(script: str, timeout: float = 10.0) -> tuple[bool, str]:
    return await run_cmd(["osascript", "-e", script.strip()], timeout=timeout)


# ── MailTool ──────────────────────────────────────────────────────────────────

class MailTool(ToolBase):
    """
    Apple Mail integration via AppleScript.

    Read operations:  inbox summary across all accounts, recent message listing.
    Write operations: draft creation only — never sends automatically.

    Sending requires explicit user confirmation via a separate API endpoint.
    All drafts are created in Mail.app for the user to review before sending.
    """

    @property
    def name(self) -> str:
        return "mail"

    @property
    def description(self) -> str:
        return "Read Apple Mail inbox, classify messages, create drafts (never auto-send)"

    async def status(self) -> ToolStatus:
        ok, _ = await _osascript('tell application "Mail" to return "ok"', timeout=5.0)
        if ok:
            return self._available()
        return self._unavailable("Apple Mail is not accessible via AppleScript")

    async def gather_context(self, params: dict[str, Any] | None = None) -> dict[str, Any]:
        summary = await self.read_inbox(limit=20)
        return {
            "total_messages": summary.total,
            "unread_messages": summary.unread,
            "mailboxes": summary.mailboxes,
            "recent_messages": [
                {
                    "subject": m.subject,
                    "sender": m.sender,
                    "date": m.date_received,
                    "read": m.is_read,
                    "account": m.mailbox,
                }
                for m in summary.messages[:10]
            ],
        }

    async def read_inbox(self, limit: int = 50) -> MailInboxSummary:
        """
        Read inbox across all Mail accounts.

        Returns a snapshot of what's currently in each account's INBOX right
        now (most recent first) — not a "new since last check" feed. `limit`
        is a per-account floor: at least this many of the latest messages are
        fetched from *each* account, so a mailbox with few recent messages
        never crowds out another account's inbox.
        """
        # Counts across all accounts. `unread count of mb` is a cached property
        # (fast even on huge mailboxes) but Mail itself can still be slow to
        # respond to any AppleEvent while it's busy indexing/syncing in the
        # background, so allow real headroom rather than a tight timeout.
        ok, out = await _osascript(_INBOX_SUMMARY_SCRIPT, timeout=45.0)
        total = unread = 0
        if ok and "|" in out:
            parts = out.strip().split("|")
            try:
                total, unread = int(parts[0]), int(parts[1])
            except (ValueError, IndexError):
                pass

        # Account names (used as mailbox labels in UI)
        ok_accts, accts_out = await _osascript(_LIST_ACCOUNTS_SCRIPT, timeout=5.0)
        mailboxes: list[str] = []
        if ok_accts and accts_out.strip():
            mailboxes = [a.strip() for a in accts_out.strip().split(",") if a.strip()]

        # Message details — read most recent `per_acct` messages from each account
        per_acct = max(limit, 50)
        messages: list[MailMessage] = []
        if total > 0:
            ok_msgs, msgs_out = await _osascript(_build_read_script(per_acct), timeout=90.0)
            if ok_msgs and msgs_out.strip():
                for line in msgs_out.strip().splitlines():
                    parts = line.split("|||")
                    if len(parts) < 4:
                        continue
                    subj   = parts[0].strip()
                    sender = parts[1].strip()
                    rd     = parts[2].strip()
                    dt     = parts[3].strip()
                    acct   = parts[4].strip() if len(parts) > 4 else "inbox"
                    messages.append(MailMessage(
                        id=str(uuid.uuid4()),
                        subject=subj,
                        sender=sender,
                        date_received=dt,
                        is_read=(rd.lower() == "true"),
                        mailbox=acct,
                    ))

        # Sort newest first — AppleScript returns oldest-first within each account.
        # No global truncation here: each account already contributed at most
        # `per_acct` messages, so the combined list keeps that per-account floor
        # intact instead of one busy account crowding out another.
        messages.sort(key=lambda m: m.date_received, reverse=True)

        return MailInboxSummary(
            total=total,
            unread=unread,
            messages=messages,
            mailboxes=mailboxes,
        )

    async def create_draft(self, req: DraftRequest) -> DraftResult:
        """
        Create a draft in Apple Mail.
        Opens the draft in Mail.app for user review. Never sends automatically.
        """
        script = _build_draft_script(to=req.to, subject=req.subject, body=req.body)
        ok, out = await _osascript(script, timeout=15.0)
        draft_id = out.strip() if ok and out.strip() else None
        note = (
            "Draft opened in Mail.app for review. You must send it manually."
            if ok
            else f"Failed to create draft in Mail.app: {out}"
        )
        return DraftResult(
            created=ok,
            draft_id=draft_id,
            preview=req,
            note=note,
        )
