#!/bin/bash
# The seventh reel's GIFs: bash tests/sizzle/film7.sh KEY ... (or all, or probe). Logs to $SIZZLE_LOG (default /tmp/som_sizzle7.log).
cd "$(dirname "$0")/../.."
LOG="${SIZZLE_LOG:-/tmp/som_sizzle7.log}"
echo "=== $(date) start $*" >> "$LOG"
python3 tests/sizzle/reel7.py "$@" >> "$LOG" 2>&1
echo "=== $(date) done" >> "$LOG"
