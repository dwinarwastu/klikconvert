#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
EXT_DIR="${HOME}/.local/share/nautilus-python/extensions"

mkdir -p "${EXT_DIR}"
ln -sf "${REPO_DIR}/adapters/linux/klikconvert_nautilus.py" "${EXT_DIR}/klikconvert_nautilus.py"

echo "Linked extension into: ${EXT_DIR}/klikconvert_nautilus.py"
echo "Make sure 'nautilus-python' is installed, then run: nautilus -q"
