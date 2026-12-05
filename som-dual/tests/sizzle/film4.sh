#!/bin/bash
# The fourth reel's GIFs: bash tests/sizzle/film4.sh KEY ... (or all). Logs to $SIZZLE_LOG (default /tmp/som_sizzle4.log).
cd "$(dirname "$0")/../.."
LOG="${SIZZLE_LOG:-/tmp/som_sizzle4.log}"
echo "=== $(date) start $*" >> "$LOG"
python3 tests/sizzle/reel4.py "$@" >> "$LOG" 2>&1
echo "=== $(date) done" >> "$LOG"
