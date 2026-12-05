#!/bin/bash
# Secret of Mana Dual's native toolchain (Soul Blazer Dual's), no NDK: the core checkout, the build cache tree (the Windows path has spaces), and
# zig's libc description for aarch64 Android (bionic headers and stub libraries from River King Dual's sysroot, plus a
# minimal crtbegin_so), so `zig c++` builds the core with a static libc++.
# Run once:  bash tools/setup_toolchain.sh
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd)
C=$HOME/.cache/som-dual-build
SRC=$HOME/src
mkdir -p "$C/out" "$SRC"
ln -sfn "$ROOT/native" "$C/native"
ln -sfn "$ROOT/tools" "$C/tools"

# the core: DerKoun/bsnes-hd @ fc26b25 + native/bsnes-dual.patch, this project's own copy
if [ ! -d "$SRC/bsnes-hd-som" ]; then
  git clone -q https://github.com/DerKoun/bsnes-hd.git "$SRC/bsnes-hd-som"
  git -C "$SRC/bsnes-hd-som" checkout -q fc26b25ea236f0f877f0265d2a2c37dfd93dfde9
  git -C "$SRC/bsnes-hd-som" apply "$ROOT/native/bsnes-dual.patch"
fi

# a bionic sysroot: River King Dual's, or make one with its setup script (mkstubs from bionic's map files)
SYS=$C/out/sysroot
if [ ! -d "$SYS/usr/include" ]; then
  RK=$HOME/.cache/riverking-dual-build/out/sysroot
  [ -d "$RK/usr/include" ] || { echo "no bionic sysroot: run River King Dual's tools/setup_toolchain.sh first"; exit 1; }
  mkdir -p "$SYS"; cp -r "$RK/." "$SYS/"
fi
grep -q 'aligned_alloc' "$SYS/usr/include/stdlib.h" || echo "warning: old bionic headers"
[ -f "$SYS/usr/include/jni.h" ] || cp "$ROOT/tools/include/jni.h" "$SYS/usr/include/" 2>/dev/null || true

# zig's libc file: headers from the sysroot, crt objects and stub libraries in out/zig/crt
Z=$C/out/zig; mkdir -p "$Z/crt"
clang --target=aarch64-linux-android23 -O2 -fPIC -c "$ROOT/tools/crtbegin_so.c" -o "$Z/crt/crtbegin_so.o"
echo '' | clang --target=aarch64-linux-android23 -x assembler -c - -o "$Z/crt/crtend_so.o"
for n in crtbegin_dynamic crtbegin_static crtend_android; do cp "$Z/crt/crtend_so.o" "$Z/crt/$n.o"; done
cp "$SYS/usr/lib/"lib{c,m,dl,log}.so "$Z/crt/"
cat > "$Z/libc.txt" <<EOF
include_dir=$SYS/usr/include
sys_include_dir=$SYS/usr/include
crt_dir=$Z/crt
cc_dir=$Z/crt
msvc_lib_dir=
kernel32_lib_dir=
darwin_sdk_dir=
EOF
echo "toolchain ready: $C (zig $(python3 -m ziglang version))"
