#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
SERVICE_DIR="${HOME}/.local/share/kio/servicemenus"

mkdir -p "${SERVICE_DIR}"
cp "${REPO_DIR}/adapters/linux/kde/klikconvert.desktop" "${SERVICE_DIR}/klikconvert.desktop"
chmod +x "${SERVICE_DIR}/klikconvert.desktop"

echo "Installed KDE Dolphin service menu to: ${SERVICE_DIR}/klikconvert.desktop"
echo "Make sure 'klikconvert' is on PATH (e.g. via pipx or standalone release binary)."
