#!/bin/bash
# Baby — Ollama setup and login-item installer
#
# Usage:
#   ./scripts/setup_ollama.sh             # check/install Ollama and set up LaunchAgent
#   ./scripts/setup_ollama.sh --uninstall # remove the baby-managed Ollama LaunchAgent
#
# Ollama installation strategies (in preference order):
#   1. Ollama.app already installed in /Applications — manages itself, no LaunchAgent needed
#   2. Homebrew: brew install ollama — we install a LaunchAgent to keep it alive at login
#   3. Not installed — provide install guidance
#
# The baby LaunchAgent (ai.baby.ollama) is ONLY installed in case 2.
# Case 1 already has com.ollama.ollama managed by the Ollama.app itself.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
HOME_DIR="$HOME"

PLIST_SOURCE="$REPO_ROOT/launcher/launchagent/ai.baby.ollama.plist"
PLIST_LABEL="ai.baby.ollama"
PLIST_DEST="$HOME_DIR/Library/LaunchAgents/${PLIST_LABEL}.plist"
LOG_DIR="$HOME_DIR/Library/Logs"
OLLAMA_APP="/Applications/Ollama.app"
OFFICIAL_LAUNCHAGENT="$HOME_DIR/Library/LaunchAgents/com.ollama.ollama.plist"

# ── Uninstall ─────────────────────────────────────────────────────────────────
if [[ "${1:-}" == "--uninstall" ]]; then
    echo "Uninstalling baby Ollama login item..."
    if launchctl list "$PLIST_LABEL" &>/dev/null; then
        launchctl bootout "gui/$(id -u)" "$PLIST_DEST" 2>/dev/null || \
            launchctl unload "$PLIST_DEST" 2>/dev/null || true
        echo "  Unloaded $PLIST_LABEL"
    fi
    if [[ -f "$PLIST_DEST" ]]; then
        rm "$PLIST_DEST"
        echo "  Removed $PLIST_DEST"
    fi
    echo "Done. baby will no longer auto-start Ollama."
    exit 0
fi

# ── Detect Ollama installation ────────────────────────────────────────────────
echo "Checking Ollama installation..."

# Case 1: Official Ollama.app in /Applications
if [[ -d "$OLLAMA_APP" ]]; then
    echo ""
    echo "  Ollama.app found in /Applications."
    echo "  The official app manages its own startup — no LaunchAgent needed."
    echo ""
    echo "  To start Ollama:"
    echo "    open -a Ollama        # starts from Dock/menu bar"
    echo "    or open '$OLLAMA_APP'"
    echo ""
    echo "  To auto-start at login:"
    echo "    Open Ollama → menu bar icon → Settings → 'Launch at login'"
    echo ""

    # If Ollama.app manages a LaunchAgent, verify it exists
    if [[ -f "$OFFICIAL_LAUNCHAGENT" ]]; then
        echo "  Official LaunchAgent already installed: $OFFICIAL_LAUNCHAGENT"
        if launchctl list "com.ollama.ollama" &>/dev/null; then
            echo "  Status: running ✓"
        else
            echo "  Status: not loaded (open Ollama.app to start it)"
        fi
    fi
    exit 0
fi

# Resolve the Ollama binary path
OLLAMA_BIN=""
for candidate in \
    /opt/homebrew/bin/ollama \
    /usr/local/bin/ollama \
    "$HOME/.ollama/bin/ollama"; do
    if [[ -x "$candidate" ]]; then
        OLLAMA_BIN="$candidate"
        break
    fi
done

# Case 3: Not installed at all
if [[ -z "$OLLAMA_BIN" ]]; then
    echo ""
    echo "  Ollama is not installed."
    echo ""
    echo "  Option A — Official macOS app (recommended):"
    echo "    Download from https://ollama.com/download"
    echo "    Installs Ollama.app with built-in login-item management."
    echo ""
    echo "  Option B — Homebrew:"
    echo "    brew install ollama"
    echo "    Then re-run this script: ./scripts/setup_ollama.sh"
    echo ""
    exit 0
fi

# Case 2: Homebrew (or standalone binary) — install our LaunchAgent
echo "  Found Ollama at: $OLLAMA_BIN"
echo ""

# Check if already running
if launchctl list "$PLIST_LABEL" &>/dev/null; then
    echo "  baby Ollama LaunchAgent already installed and loaded."
    if curl -sf http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
        echo "  Ollama is running ✓  (http://127.0.0.1:11434)"
    else
        echo "  Service registered but Ollama not yet responding."
    fi
    exit 0
fi

echo "Installing baby Ollama login item..."

mkdir -p "$LOG_DIR"
mkdir -p "$HOME_DIR/Library/LaunchAgents"

# Substitute real paths into the plist
sed \
    -e "s|OLLAMA_BIN|$OLLAMA_BIN|g" \
    -e "s|baby_HOME_DIR|$HOME_DIR|g" \
    "$PLIST_SOURCE" > "$PLIST_DEST"

echo "  Wrote plist: $PLIST_DEST"

# Unload any old version
if launchctl list "$PLIST_LABEL" &>/dev/null; then
    launchctl bootout "gui/$(id -u)" "$PLIST_DEST" 2>/dev/null || \
        launchctl unload "$PLIST_DEST" 2>/dev/null || true
fi

# Load the new version
launchctl bootstrap "gui/$(id -u)" "$PLIST_DEST" 2>/dev/null || \
    launchctl load "$PLIST_DEST"

echo "  Loaded $PLIST_LABEL"
echo ""
echo "Ollama will now start automatically at every login."
echo "  API:  http://127.0.0.1:11434"
echo "  Logs: $LOG_DIR/ai.baby.ollama.stdout.log"
echo ""
echo "Pull a model to get started:"
echo "  ollama pull llama3.2"
echo ""
echo "To uninstall:"
echo "  scripts/setup_ollama.sh --uninstall"
