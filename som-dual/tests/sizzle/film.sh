#!/bin/bash
# film.sh CLIP [CLIP ...]: films the clips one after another, gently (nice 19, at most 6 CPUs), logging to LOG (a Windows
# path is fine). From any folder: the script finds som-dual itself.
cd "$(dirname "$0")/../.."
LOG="${SIZZLE_LOG:-/tmp/som_sizzle.log}"
echo "=== $(date) film $*" >> "$LOG"
nice -n 19 taskset -c 0-5 python3 tests/sizzle/clips.py "$@" >> "$LOG" 2>&1
echo "=== $(date) exit $?" >> "$LOG"
