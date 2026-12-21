#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SCRIPTS_DIR="${HOME}/.local/share/nautilus/scripts/KlikConvert"
PY_BIN="${REPO_DIR}/.venv/bin/python"
if [ ! -x "${PY_BIN}" ]; then
    PY_BIN="python3"
fi

rm -rf "${SCRIPTS_DIR}"
mkdir -p "${SCRIPTS_DIR}"

make_script() {
    local name="$1"
    local body="$2"
    cat > "${SCRIPTS_DIR}/${name}" <<EOF
#!/usr/bin/env bash
set -euo pipefail
export PYTHONPATH="${REPO_DIR}\${PYTHONPATH:+:\${PYTHONPATH}}"
${body}
EOF
    chmod +x "${SCRIPTS_DIR}/${name}"
}

make_script "01 Word (.docx)" '
while IFS= read -r file; do
    [ -n "$file" ] && "'"${PY_BIN}"'" -m klikconvert.core.cli pdf-to-word "$file" --notify
done <<< "${NAUTILUS_SCRIPT_SELECTED_FILE_PATHS:-}"
'

make_script "02 JPG" '
while IFS= read -r file; do
    [ -n "$file" ] && "'"${PY_BIN}"'" -m klikconvert.core.cli pdf-to-jpg "$file" --notify
done <<< "${NAUTILUS_SCRIPT_SELECTED_FILE_PATHS:-}"
'

make_script "03 JPG (<= 700 KB)" '
while IFS= read -r file; do
    [ -n "$file" ] && "'"${PY_BIN}"'" -m klikconvert.core.cli pdf-to-jpg "$file" --max-kb 700 --notify
done <<< "${NAUTILUS_SCRIPT_SELECTED_FILE_PATHS:-}"
'

make_script "04 PNG" '
while IFS= read -r file; do
    [ -n "$file" ] && "'"${PY_BIN}"'" -m klikconvert.core.cli pdf-to-png "$file" --notify
done <<< "${NAUTILUS_SCRIPT_SELECTED_FILE_PATHS:-}"
'

make_script "05 Compress (<= 1 MB)" '
while IFS= read -r file; do
    [ -n "$file" ] && "'"${PY_BIN}"'" -m klikconvert.core.cli compress "$file" --max-kb 1000 --notify
done <<< "${NAUTILUS_SCRIPT_SELECTED_FILE_PATHS:-}"
'

make_script "06 Clean Metadata" '
while IFS= read -r file; do
    [ -n "$file" ] && "'"${PY_BIN}"'" -m klikconvert.core.cli clean "$file" --notify
done <<< "${NAUTILUS_SCRIPT_SELECTED_FILE_PATHS:-}"
'

make_script "07 Split Pages" '
while IFS= read -r file; do
    [ -n "$file" ] && "'"${PY_BIN}"'" -m klikconvert.core.cli split "$file" --notify
done <<< "${NAUTILUS_SCRIPT_SELECTED_FILE_PATHS:-}"
'

make_script "08 Rotate 90 Right" '
while IFS= read -r file; do
    [ -n "$file" ] && "'"${PY_BIN}"'" -m klikconvert.core.cli rotate "$file" 90 --notify
done <<< "${NAUTILUS_SCRIPT_SELECTED_FILE_PATHS:-}"
'

make_script "09 Rotate 90 Left" '
while IFS= read -r file; do
    [ -n "$file" ] && "'"${PY_BIN}"'" -m klikconvert.core.cli rotate "$file" 270 --notify
done <<< "${NAUTILUS_SCRIPT_SELECTED_FILE_PATHS:-}"
'

make_script "10 Office to PDF" '
while IFS= read -r file; do
    [ -n "$file" ] && "'"${PY_BIN}"'" -m klikconvert.core.cli office-to-pdf "$file" --notify
done <<< "${NAUTILUS_SCRIPT_SELECTED_FILE_PATHS:-}"
'

make_script "11 Image to PDF" '
while IFS= read -r file; do
    [ -n "$file" ] && "'"${PY_BIN}"'" -m klikconvert.core.cli img-to-pdf "$file" --notify
done <<< "${NAUTILUS_SCRIPT_SELECTED_FILE_PATHS:-}"
'

make_script "12 Merge to PDF" '
files=()
while IFS= read -r file; do
    [ -n "$file" ] && files+=("$file")
done <<< "${NAUTILUS_SCRIPT_SELECTED_FILE_PATHS:-}"
if [ "${#files[@]}" -gt 0 ]; then
    "'"${PY_BIN}"'" -m klikconvert.core.cli merge "${files[@]}" --notify
fi
'

echo "Installed KlikConvert Nautilus Scripts to: ${SCRIPTS_DIR}"
echo "Python runtime: ${PY_BIN}"
