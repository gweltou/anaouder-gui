#!/bin/bash
# Steps shared by every platform build script. Source it, don't run it:
#   source "$(dirname "$0")/../common.sh"
#
# After sourcing, the current directory is the repository root and these are set:
#   APP_NAME, VERSION, DIST_DIR, BUILD_DIR,
#   RELEASE_DIR (files to publish on GitHub Releases),
#   EXTRA_DIR (other build outputs, kept as CI artifacts only).
# Call `build_app` to install the dependencies and run PyInstaller.
#
# Output file names follow: Anaouder-<version>-<os>-<arch>[-<kind>].<ext>

set -euo pipefail

# Work from the repository root, wherever the script is called from
cd "$(dirname "${BASH_SOURCE[0]}")/.."

APP_NAME="Anaouder"
DIST_DIR="dist"
BUILD_DIR="build"
RELEASE_DIR="$DIST_DIR/release"
EXTRA_DIR="$DIST_DIR/extra"

# Single source of truth for the version number
VERSION=$(python -c "import tomllib; print(tomllib.load(open('pyproject.toml', 'rb'))['project']['version'])")

# Install the dependencies, compile the translations and run PyInstaller.
# Extra environment variables for anaouder.spec (ARCH, DEBUG) are passed through.
build_app() {
  echo "== BUILDING ${APP_NAME} ${VERSION} =="

  # Install the package so its metadata (read at runtime by anaouder/version.py) matches pyproject.toml
  python -m pip install -e ".[build]"

  # static_ffmpeg downloads its binaries on first use only; the spec file bundles them
  python -c "import static_ffmpeg; static_ffmpeg.add_paths()"

  rm -rf "$BUILD_DIR" "$DIST_DIR"
  mkdir -p "$RELEASE_DIR" "$EXTRA_DIR"

  pyside6-lrelease translations/anaouder_fr.ts -qm translations/anaouder_fr.qm
  pyside6-lrelease translations/anaouder_br.ts -qm translations/anaouder_br.qm

  pyinstaller --noconfirm anaouder.spec
}
