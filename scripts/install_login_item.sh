#!/bin/bash
# Baby — macOS login-item installer
#
# Usage:
#   ./scripts/install_login_item.sh             # install
#   ./scripts/install_login_item.sh --uninstall # remove
#
# What this does:
#   Install:   copies the LaunchAgent plist to ~/Library/LaunchAgents/ and
#              loads it with launchctl so the backend starts immediately and
#              again at every future login.
#   Uninstall: unloads the agent and removes the plist.
#
# Requirements:
#   - Python 3.9+ and a working .venv in backend/ (run scripts/install.sh first)
#   - macOS 12+ (launchctl bootstrap/bootout syntax)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
HOME_DIR="$HOME"

PLIST_SOURCE="$REPO_ROOT/launcher/launchagent/ai.baby.backend.plist"
PLIST_LABEL="ai.baby.backend"
PLIST_DEST="$HOME_DIR/Library/LaunchAgents/${PLIST_LABEL}.plist"
LOG_DIR="$HOME_DIR/Library/Logs"

# ── Uninstall ─────────────────────────────────────────────────────────────────
if [[ "${1:-}" == "--uninstall" ]]; then
    echo "Uninstalling Baby login item..."
    if launchctl list "$PLIST_LABEL" &>/dev/null; then
        launchctl bootout "gui/$(id -u)" "$PLIST_DEST" 2>/dev/null || \
            launchctl unload "$PLIST_DEST" 2>/dev/null || true
        echo "  Unloaded $PLIST_LABEL"
    fi
    if [[ -f "$PLIST_DEST" ]]; then
        rm "$PLIST_DEST"
        echo "  Removed $PLIST_DEST"
    fi
    echo "Done. Baby will no longer start at login."
    exit 0
fi

# ── Install ───────────────────────────────────────────────────────────────────
echo "Installing Baby login item..."

# Validate the virtual environment exists
VENV="$REPO_ROOT/backend/.venv"
if [[ ! -f "$VENV/bin/uvicorn" ]]; then
    echo ""
    echo "ERROR: $VENV/bin/uvicorn not found."
    echo "Run scripts/install.sh first to set up the backend virtual environment."
    exit 1
fi

# Make sure required directories exist
mkdir -p "$LOG_DIR"
mkdir -p "$HOME_DIR/Library/LaunchAgents"

# Substitute real paths into the plist
sed \
    -e "s|baby_INSTALL_DIR|$REPO_ROOT|g" \
    -e "s|baby_HOME_DIR|$HOME_DIR|g" \
    "$PLIST_SOURCE" > "$PLIST_DEST"

echo "  Wrote plist: $PLIST_DEST"

# Unload any previously registered version (safe to skip on first install)
if launchctl list "$PLIST_LABEL" &>/dev/null; then
    launchctl bootout "gui/$(id -u)" "$PLIST_DEST" 2>/dev/null || \
        launchctl unload "$PLIST_DEST" 2>/dev/null || true
fi

# Load the new version
launchctl bootstrap "gui/$(id -u)" "$PLIST_DEST" 2>/dev/null || \
    launchctl load "$PLIST_DEST"

echo "  Loaded $PLIST_LABEL"
echo ""
echo "Baby backend will now start at every login."
echo "  Backend: http://127.0.0.1:8000"
echo "  Logs:    $LOG_DIR/ai.baby.backend.stdout.log"
echo "           $LOG_DIR/ai.baby.backend.stderr.log"
echo ""
echo "To stop the service right now:"
echo "  launchctl stop $PLIST_LABEL"
echo ""
echo "To uninstall:"
echo "  scripts/install_login_item.sh --uninstall"
