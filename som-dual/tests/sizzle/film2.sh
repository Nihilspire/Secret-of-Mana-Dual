#!/bin/bash
# The second reel's GIFs: bash tests/sizzle/film2.sh KEY ... (or all). Logs to $SIZZLE_LOG (default /tmp/som_sizzle2.log).
cd "$(dirname "$0")/../.."
LOG="${SIZZLE_LOG:-/tmp/som_sizzle2.log}"
echo "=== $(date) start $*" >> "$LOG"
python3 tests/sizzle/reel2.py "$@" >> "$LOG" 2>&1
echo "=== $(date) done" >> "$LOG"
