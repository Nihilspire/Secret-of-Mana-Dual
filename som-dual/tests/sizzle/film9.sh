#!/bin/bash
# The ninth reel (the app's functions at 0.42: GIFs, PNG stills, and the pieces for montage9.py): bash tests/sizzle/film9.sh KEY ... (or all, or probe_boss). Logs to $SIZZLE_LOG (default /tmp/som_sizzle9.log).
cd "$(dirname "$0")/../.."
LOG="${SIZZLE_LOG:-/tmp/som_sizzle9.log}"
echo "=== $(date) start $*" >> "$LOG"
python3 tests/sizzle/reel9.py "$@" >> "$LOG" 2>&1
echo "=== $(date) done" >> "$LOG"
