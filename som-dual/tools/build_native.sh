#!/bin/bash
# Native builds through the cache tree (make can't take the Windows path's spaces).
#   bash tools/build_native.sh host       -> ~/.cache/som-dual-build/out/host/drive
#   bash tools/build_native.sh android    -> ~/.cache/som-dual-build/out/android/libsomdual.so
set -e
C=$HOME/.cache/som-dual-build
[ -d "$C/native" ] || { echo "run tools/setup_toolchain.sh first"; exit 1; }
ROOT=$(cd "$(dirname "$0")/.." && pwd)
if ! [ "$C/native" -ef "$ROOT/native" ]; then
  echo "Run tools/setup_toolchain.sh from this source tree to refresh the native build cache."
  exit 1
fi
T=${1:-host}
make -C "$C/native" ROOT="$C" TARGET="$T" -j8 "$T"
