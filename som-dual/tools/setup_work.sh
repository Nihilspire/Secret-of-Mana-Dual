#!/bin/bash
# Sets up ~/som-work: the ROM copy, the player's saves unpacked, scratch folders.
# Run from WSL: bash tools/setup_work.sh   (the project folder has spaces: always run scripts from files)
set -e
P="$(cd "$(dirname "$0")/../.." && pwd)"
W=~/som-work
mkdir -p $W/{rom,saves,zst,ref,states,dumps,bin}
cp "$P/Secret of Mana (USA).sfc" $W/rom/som.sfc
python3 -c "import zlib;d=open('$W/rom/som.sfc','rb').read();print('rom',len(d),hex(zlib.crc32(d)))"
cp "$P"/*.bin $W/bin/ 2>/dev/null || true
cd $W/saves
for z in "$P"/*.zip; do n=$(basename "$z" .zip); mkdir -p "$n"; (cd "$n" && unzip -o -q "$z"); done
ls $W/saves | wc -l