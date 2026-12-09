#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "=================================================================="
echo " Retro PC + 3D Explainer Skill - macOS/Linux Dependency Installer"
echo "=================================================================="

OS="$(uname -s)"
echo "[1/5] Checking core tools (python3 / node / ffmpeg / git / blender)..."
for cmd in python3 node ffmpeg git; do
  if command -v "$cmd" >/dev/null 2>&1; then
    echo "  [OK] $cmd -> $(command -v "$cmd")"
  else
    echo "  [MISSING] $cmd"
    if [ "$OS" = "Darwin" ] && command -v brew >/dev/null 2>&1; then
      brew install "$cmd" || true
    elif command -v apt-get >/dev/null 2>&1; then
      sudo apt-get update && sudo apt-get install -y "$cmd" || true
    fi
  fi
done

echo "[2/5] Installing Python packages + Playwright Chromium..."
python3 -m pip install --upgrade pip
python3 -m pip install -r "$SCRIPT_DIR/requirements.txt"
python3 -m playwright install chromium

echo "[3/5] Checking uv / uvx (for mcp-for-blender)..."
if ! command -v uvx >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi
echo "  [OK] uvx -> $(command -v uvx || echo "$HOME/.local/bin/uvx")"

echo "[4/5] Installing Blender MCP addon (ahujasid/mcp-for-blender)..."
if [ "$OS" = "Darwin" ]; then
  ADDON_DIR="$HOME/Library/Application Support/Blender/4.4/scripts/addons"
else
  ADDON_DIR="$HOME/.config/blender/4.4/scripts/addons"
fi
mkdir -p "$ADDON_DIR"
if [ ! -f "$ADDON_DIR/blender_mcp.py" ]; then
  curl -fsSL "https://raw.githubusercontent.com/ahujasid/mcp-for-blender/main/addon.py" -o "$ADDON_DIR/blender_mcp.py"
  echo "  [OK] Downloaded -> $ADDON_DIR/blender_mcp.py"
else
  echo "  [OK] Already present -> $ADDON_DIR/blender_mcp.py"
fi

echo "[5/5] Pre-warming mcp-for-blender via uvx..."
uvx mcp-for-blender --help >/dev/null 2>&1 || true

echo ""
echo "Done! Next:"
echo "  1. Ensure Blender 4.4+ is installed (https://www.blender.org/download/)."
echo "  2. Enable 'Blender MCP' in Blender Preferences > Add-ons."
echo "  3. Add templates/codex_blender_mcp.toml or templates/standard_mcp_config.json to your AI client."
echo "  4. (Optional) Clone IndexTTS: git clone https://github.com/index-tts/index-tts.git"
