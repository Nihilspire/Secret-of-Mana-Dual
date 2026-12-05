#!/bin/bash
# The fifth reel's GIFs: bash tests/sizzle/film5.sh KEY ... (or all). Logs to $SIZZLE_LOG (default /tmp/som_sizzle5.log).
cd "$(dirname "$0")/../.."
LOG="${SIZZLE_LOG:-/tmp/som_sizzle5.log}"
echo "=== $(date) start $*" >> "$LOG"
python3 tests/sizzle/reel5.py "$@" >> "$LOG" 2>&1
echo "=== $(date) done" >> "$LOG"
