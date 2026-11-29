#!/bin/bash
# Build Anaouder as an x86_64 AppImage.
# Run it from any directory, inside the Python environment used for the build.
# appimagetool is downloaded (and its checksum verified) when it isn't already in building/Linux/.
#
# Output: dist/release/Anaouder-<version>-linux-x86_64.AppImage

source "$(dirname "$0")/../common.sh"

LINUX_DIR="building/Linux"
APPIMAGETOOL="$LINUX_DIR/appimagetool-x86_64.AppImage"
APPIMAGETOOL_VERSION="1.9.1"
APPIMAGETOOL_SHA256="ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0"
APPIMAGE_NAME="${APP_NAME}-${VERSION}-linux-x86_64.AppImage"

if [ ! -x "$APPIMAGETOOL" ]; then
  echo "== DOWNLOADING appimagetool ${APPIMAGETOOL_VERSION} =="
  curl -fsSL -o "$APPIMAGETOOL.part" \
    "https://github.com/AppImage/appimagetool/releases/download/${APPIMAGETOOL_VERSION}/appimagetool-x86_64.AppImage"
  echo "${APPIMAGETOOL_SHA256}  $APPIMAGETOOL.part" | sha256sum -c -
  chmod +x "$APPIMAGETOOL.part"
  mv "$APPIMAGETOOL.part" "$APPIMAGETOOL"
fi

build_app

echo "== PREPARING AppDir =="
# Temporary AppDir, removed on exit
TMP_DIR=$(mktemp -d)
trap 'rm -rf "$TMP_DIR"' EXIT
APPDIR="$TMP_DIR/$APP_NAME.AppDir"
mkdir "$APPDIR"
cp -a "$DIST_DIR/$APP_NAME/." "$APPDIR/"
cp icons/anaouder_256.png "$APPDIR/anaouder.png"
cp "$LINUX_DIR/Anaouder.desktop" "$APPDIR/"
mkdir -p "$APPDIR/usr/share/mime/packages"
cp "$LINUX_DIR/anaouder-ali_filetype.xml" "$APPDIR/usr/share/mime/packages/"
ln -s "$APP_NAME" "$APPDIR/AppRun"

echo "== BUILDING AppImage =="
# ARCH and VERSION are read by appimagetool from the environment.
# APPIMAGE_EXTRACT_AND_RUN lets appimagetool run without FUSE (e.g. on CI runners)
ARCH=x86_64 VERSION="$VERSION" APPIMAGE_EXTRACT_AND_RUN=1 \
  "$APPIMAGETOOL" "$APPDIR" "$RELEASE_DIR/$APPIMAGE_NAME"

echo "Done! Share '$RELEASE_DIR/$APPIMAGE_NAME'"
