#!/bin/bash
# Build Anaouder.app and wrap it in a .pkg installer.
# Run it on a Mac, from any directory, inside the Python environment used for the build.
# The architecture (arm64 or x86_64) is the one of the running Python, unless ARCH is set
# (e.g. ARCH=x86_64 with an x86_64 Python under Rosetta).
#
# Outputs:
#   dist/release/Anaouder-<version>-macOS-<arch>.pkg  (published)
#   dist/extra/Anaouder-<version>-macOS-<arch>.zip    (app bundle, CI artifact only)

source "$(dirname "$0")/../common.sh"

ARCH="${ARCH:-$(python -c "import platform; print(platform.machine())")}"
case "$ARCH" in
  arm64|x86_64) ;;
  *) echo "ERROR: unsupported architecture '$ARCH'" >&2; exit 1 ;;
esac
BASE_NAME="${APP_NAME}-${VERSION}-macOS-${ARCH}"
APP_PATH="$DIST_DIR/$APP_NAME.app"

ARCH="$ARCH" build_app

echo "== AD-HOC SIGNING APP =="
# arm64 Macs refuse to run unsigned code: an ad-hoc signature is the minimum.
# On Intel it gives the bundle a consistent signature
# (PyInstaller modifies binaries, which invalidates their original signatures)
codesign --force --deep --sign - "$APP_PATH"

echo "== ZIPPING APP BUNDLE =="
# ditto preserves the symlinks and permissions of the .app bundle
ditto -c -k --keepParent "$APP_PATH" "$EXTRA_DIR/$BASE_NAME.zip"

echo "== PREPARING INSTALLER SCRIPTS =="
# Temporary folder for the installer scripts, removed on exit
SCRIPTS_DIR=$(mktemp -d)
trap 'rm -rf "$SCRIPTS_DIR"' EXIT

# The 'postinstall' script runs after installation to fix the "Damaged" error
cat <<EOF > "$SCRIPTS_DIR/postinstall"
#!/bin/bash
# Remove the quarantine flag from the installed app
xattr -cr "/Applications/$APP_NAME.app"
exit 0
EOF
chmod +x "$SCRIPTS_DIR/postinstall"

echo "== BUILDING PACKAGE (.pkg) =="
# --root: the folder containing the app
# --install-location: where to put it on the user's Mac
# --scripts: the folder containing the fix script
pkgbuild --root "$APP_PATH" \
         --install-location "/Applications/$APP_NAME.app" \
         --scripts "$SCRIPTS_DIR" \
         --identifier "com.OTilde.Anaouder" \
         --version "$VERSION" \
         "$RELEASE_DIR/$BASE_NAME.pkg"

echo "Done! Share '$RELEASE_DIR/$BASE_NAME.pkg'"
