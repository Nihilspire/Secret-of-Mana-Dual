#!/bin/bash
# The 0.60 GIFs (reel60.py): bash tests/sizzle/film60.sh [KEY ...]   a take, 'look' (screen look's parts, after 'scene'), gif:CLIP, or all (the one GIF).
# None given: all the takes, then every GIF. At most JOBS (5) at once: a take is a core and a Chromium, about 1 GB.
# Logs: ~/som-work/sizzle60/logs/KEY.log
cd "$(dirname "$0")/../.."
L=~/som-work/sizzle60/logs
mkdir -p "$L"
JOBS=${JOBS:-5}
export L
one() {
  k=$1
  case $k in
    wall_before) export SOM_DRIVE=~/.cache/som-dual-build/out/host/drive056;;
  esac
  case $k in
    gif:*) python3 tests/sizzle/reel60.py gif "${k#gif:}";;
    look:*) python3 tests/sizzle/reel60.py look "${k#look:}";;
    *) python3 tests/sizzle/reel60.py "$k";;
  esac > "$L/$k.log" 2>&1
}
export -f one
go() { printf '%s\n' "$@" | xargs -P "$JOBS" -I{} bash -c 'one {}'; }
KEYS="$*"
[ -z "$KEYS" ] && KEYS="charge cam_off cam_on run_off run_on mp fly wall_before wall_now fog_before fog_now scene look gif:look gif:charge gif:camera gif:run gif:mp gif:fly gif:wall gif:fog all"
T=(); G=(); K=; A=()
for k in $KEYS; do case $k in gif:*) G+=("$k");; look) K=1;; all) A=(all);; *) T+=("$k");; esac; done
[ ${#T[@]} -gt 0 ] && go "${T[@]}"
[ -n "$K" ] && go look:0 look:1 look:2 look:3 && go lookseg
[ ${#G[@]} -gt 0 ] && go "${G[@]}"
[ ${#A[@]} -gt 0 ] && go all
for k in "${T[@]}" ${K:+look:0 look:1 look:2 look:3 lookseg} "${G[@]}" "${A[@]}"; do echo "=== $k"; grep -v '^    aiset\|page [0-9]*x' "$L/$k.log" | cut -c1-${CUT:-420} | tail -${TAIL:-12}; done
