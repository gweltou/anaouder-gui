#!/bin/bash
# Build Anaouder for Windows (x86_64) and wrap it in an Inno Setup installer.
# Run it with Git Bash, from any directory, inside the Python environment used for the build.
# Needs Inno Setup 6 (ISCC.exe), e.g. `choco install innosetup`.
#
# Outputs:
#   dist/release/Anaouder-<version>-windows-x86_64-setup.exe  (published)
#   dist/extra/Anaouder-<version>-windows-x86_64-portable.zip (CI artifact only)

source "$(dirname "$0")/../common.sh"

BASE_NAME="${APP_NAME}-${VERSION}-windows-x86_64"
ISCC="${ISCC:-/c/Program Files (x86)/Inno Setup 6/ISCC.exe}"

if [ ! -x "$ISCC" ] && ! ISCC=$(command -v iscc); then
  echo "ERROR: Inno Setup compiler (ISCC.exe) not found; set ISCC to its path" >&2
  exit 1
fi

ARCH=x86_64 build_app

if [ ! -f "$DIST_DIR/$APP_NAME/$APP_NAME.exe" ]; then
  echo "ERROR: $DIST_DIR/$APP_NAME/$APP_NAME.exe not found" >&2
  exit 1
fi

echo "== ZIPPING PORTABLE VERSION =="
python -m zipfile -c "$EXTRA_DIR/$BASE_NAME-portable.zip" "$DIST_DIR/$APP_NAME"

echo "== BUILDING INSTALLER =="
# Git Bash converts arguments that look like POSIX paths (such as "/DMyAppVersion=..."):
# disable the conversion for ISCC's options
MSYS2_ARG_CONV_EXCL="*" "$ISCC" \
  "/DMyAppVersion=$VERSION" \
  "building\\Windows\\anaouder_installer.iss"

echo "Done! Share '$RELEASE_DIR/$BASE_NAME-setup.exe'"
