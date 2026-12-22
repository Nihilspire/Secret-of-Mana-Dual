#!/bin/bash
# The 0.53 reel (reel53.py): bash tests/sizzle/film53.sh [KEY ...]   the takes side by side (none given: all, then the GIF).
# Logs: ~/som-work/sizzle53/logs/KEY.log
cd "$(dirname "$0")/../.."
L=~/som-work/sizzle53/logs
mkdir -p "$L"
run() { python3 tests/sizzle/reel53.py "$1" > "$L/$1.log" 2>&1; }
KEYS="$*"
[ -z "$KEYS" ] && KEYS="spell wait exits follow next ready skill export sign cards gif"
P=()
for k in $KEYS; do
  case $k in
    cards|gif) wait; run "$k" ;;                     # cards shows what sign signed; the GIF needs every take
    *) run "$k" & ;;
  esac
done
wait
for k in $KEYS; do echo "=== $k"; grep -v '^    girl\|^    aiset\|page [0-9]*x' "$L/$k.log" | cut -c1-260 | tail -${TAIL:-14}; done
