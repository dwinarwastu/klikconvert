#!/usr/bin/env bash
set -euo pipefail

BIN_PATH="${1:-$(command -v klikconvert || true)}"
if [ -z "${BIN_PATH}" ]; then
    echo "Error: 'klikconvert' binary not found on PATH. Pass its path as the first argument." >&2
    exit 1
fi

SERVICES_DIR="${HOME}/Library/Services"
mkdir -p "${SERVICES_DIR}"

create_workflow() {
    local title="$1"
    local command="$2"
    local mode="${3:-each}"
    local shell_body=""
    if [ "${mode}" = "merge" ]; then
        shell_body="\"${BIN_PATH}\" merge \"\$@\" --reveal"
    else
        shell_body="for f in \"\$@\"; do \"${BIN_PATH}\" ${command} \"\$f\"; done"
    fi

    local bundle="${SERVICES_DIR}/${title}.workflow/Contents"
    rm -rf "${SERVICES_DIR}/${title}.workflow"
    mkdir -p "${bundle}"

    cat > "${bundle}/Info.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>NSServices</key><array><dict>
    <key>NSMenuItem</key><dict><key>default</key><string>${title}</string></dict>
    <key>NSMessage</key><string>runWorkflowAsService</string>
    <key>NSSendFileTypes</key><array><string>public.item</string></array>
  </dict></array>
</dict></plist>
EOF

    cat > "${bundle}/document.wflow" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>AMApplicationBuild</key><string>523</string>
  <key>AMApplicationVersion</key><string>2.10</string>
  <key>AMDocumentVersion</key><string>2</string>
  <key>actions</key><array><dict>
    <key>action</key><dict>
      <key>ActionBundlePath</key><string>/System/Library/Automator/Run Shell Script.action</string>
      <key>ActionName</key><string>Run Shell Script</string>
      <key>ActionParameters</key><dict>
        <key>COMMAND_STRING</key><string>${shell_body}</string>
        <key>CheckedForUserDefaultShell</key><true/>
        <key>inputMethod</key><integer>1</integer>
        <key>shell</key><string>/bin/bash</string>
        <key>source</key><string></string>
      </dict>
    </dict>
  </dict></array>
  <key>workflowMetaData</key><dict>
    <key>serviceInputTypeIdentifier</key><string>com.apple.Automator.fileSystemObject</string>
    <key>serviceOutputTypeIdentifier</key><string>com.apple.Automator.nothing</string>
    <key>workflowTypeIdentifier</key><string>com.apple.Automator.servicesMenu</string>
  </dict>
</dict></plist>
EOF
}

create_workflow "KlikConvert - Clean Metadata" "clean --reveal"
create_workflow "KlikConvert - Compress (1 MB)" "compress --max-kb 1000 --reveal"
create_workflow "KlikConvert - PDF to JPG (700 KB)" "pdf-to-jpg --max-kb 700 --reveal"
create_workflow "KlikConvert - PDF to Word" "pdf-to-word --reveal"
create_workflow "KlikConvert - Office to PDF" "office-to-pdf --reveal"
create_workflow "KlikConvert - Portal Check" "portal-check"
create_workflow "KlikConvert - Split Pages" "split --reveal"
create_workflow "KlikConvert - Merge to PDF" "merge" "merge"

echo "Installed KlikConvert Finder Quick Actions to: ${SERVICES_DIR}"
echo "Right-click a file in Finder -> Quick Actions -> KlikConvert - ..."
