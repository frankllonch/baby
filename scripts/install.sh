#!/bin/bash
# Baby — one-time dependency installer
#
# Usage:
#   ./scripts/install.sh           # install backend + frontend deps
#   ./scripts/install.sh --tauri   # also install Tauri launcher deps
#
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

echo "Installing baby backend dependencies..."
cd "$ROOT/backend"
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt

echo "Installing baby frontend dependencies..."
cd "$ROOT/frontend"
npm install

if [[ "${1:-}" == "--tauri" ]]; then
    echo "Installing Tauri launcher dependencies..."
    cd "$ROOT/launcher"
    npm install

    echo ""
    echo "Checking Rust toolchain..."
    if ! command -v cargo &>/dev/null; then
        echo ""
        echo "  Rust is not installed. The Tauri native app requires Rust."
        echo ""
        echo "  Install Rust:"
        echo "    curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh"
        echo "    source \$HOME/.cargo/env"
        echo ""
        echo "  After installing Rust, re-run:"
        echo "    ./scripts/install.sh --tauri"
        echo ""
        echo "  Then launch the native app:"
        echo "    ./scripts/dev.sh --tauri"
    else
        echo "  Rust: $(rustc --version)"
        echo "  Cargo: $(cargo --version)"

        # Generate app icons from a 1024x1024 source if available
        ICON_SRC="$ROOT/launcher/src-tauri/icons/icon-source.png"
        if [[ -f "$ICON_SRC" ]]; then
            echo "  Generating app icons..."
            cd "$ROOT/launcher"
            npx tauri icon "$ICON_SRC"
        else
            echo "  Note: No icon source found at launcher/src-tauri/icons/icon-source.png"
            echo "  The app will use default icons until you provide one."
        fi
    fi
fi

echo ""
echo "Done."
echo ""
echo "  Browser mode:   ./scripts/dev.sh"
echo "  Native app:     ./scripts/dev.sh --tauri     (requires Rust)"
echo "  Backend only:   ./scripts/dev.sh --backend"
echo "  Login item:     ./scripts/install_login_item.sh"
echo "  Ollama setup:   ./scripts/setup_ollama.sh"
