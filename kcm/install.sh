#!/usr/bin/env bash
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
prefix="${PREFIX:-$HOME/.local}"
plugin_dir="lib/qt6/plugins"

if [ -d "$prefix/lib/plugins" ] && [ ! -d "$prefix/$plugin_dir" ]; then
  plugin_dir="lib/plugins"
fi

if ! command -v cmake >/dev/null; then
  echo "cmake not found; skipping KCM build." >&2
  exit 1
fi

cmake -S "$here" -B "$here/build" \
  -DCMAKE_INSTALL_PREFIX="$prefix" \
  -DKDE_INSTALL_PLUGINDIR="$plugin_dir" \
  -DCMAKE_BUILD_TYPE=RelWithDebInfo
cmake --build "$here/build"
cmake --install "$here/build"

echo "KCM installed to $prefix/$plugin_dir"
