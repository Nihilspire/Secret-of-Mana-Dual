#!/bin/bash
# The third reel's MP4s: bash tests/sizzle/film3.sh KEY ... (or all). Logs to $SIZZLE_LOG (default /tmp/som_sizzle3.log).
cd "$(dirname "$0")/../.."
LOG="${SIZZLE_LOG:-/tmp/som_sizzle3.log}"
echo "=== $(date) start $*" >> "$LOG"
python3 tests/sizzle/reel3.py "$@" >> "$LOG" 2>&1
echo "=== $(date) done" >> "$LOG"
