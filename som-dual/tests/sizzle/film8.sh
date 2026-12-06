#!/bin/bash
# The eighth reel's GIFs (RetroAchievements): bash tests/sizzle/film8.sh KEY ... (or all, or probe). Logs to $SIZZLE_LOG (default /tmp/som_sizzle8.log).
cd "$(dirname "$0")/../.."
LOG="${SIZZLE_LOG:-/tmp/som_sizzle8.log}"
echo "=== $(date) start $*" >> "$LOG"
python3 tests/sizzle/reel8.py "$@" >> "$LOG" 2>&1
echo "=== $(date) done" >> "$LOG"
