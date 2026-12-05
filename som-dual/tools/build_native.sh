#!/bin/bash
# Native builds through the cache tree (make can't take the Windows path's spaces).
#   bash tools/build_native.sh host       -> ~/.cache/som-dual-build/out/host/drive
#   bash tools/build_native.sh android    -> ~/.cache/som-dual-build/out/android/libsomdual.so
set -e
C=$HOME/.cache/som-dual-build
[ -d "$C/native" ] || { echo "run tools/setup_toolchain.sh first"; exit 1; }
T=${1:-host}
make -C "$C/native" ROOT="$C" TARGET="$T" -j8 "$T"
