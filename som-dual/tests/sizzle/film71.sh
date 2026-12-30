#!/bin/bash
# The 0.71 patch notes GIF (reel71.py): bash tests/sizzle/film71.sh KEY [KEY ...]
# One key after another, never two at once. Each waits (WAIT seconds at most, 600) until WSL has NEED MB to spare (1800) and Windows WNEED (700),
# so a busy PC isn't pushed over. Logs: ~/som-work/sizzle71/logs/KEY.log
cd "$(dirname "$0")/../.."
L=~/som-work/sizzle71/logs
mkdir -p "$L"
NEED=${NEED:-1800}; WNEED=${WNEED:-700}; WAIT=${WAIT:-600}
free_wsl() { awk '/MemAvailable/ {print int($2 / 1024)}' /proc/meminfo; }
free_win() { powershell.exe -NoProfile -Command '[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1024)' 2>/dev/null | tr -dc 0-9; }
for k in "$@"; do
  t=0
  while :; do
    a=$(free_wsl); w=$(free_win); w=${w:-9999}
    [ "$a" -ge "$NEED" ] && [ "$w" -ge "$WNEED" ] && break
    if [ $t -ge "$WAIT" ]; then echo "=== $k NOT RUN: $a MB free in WSL, $w in Windows"; exit 3; fi
    sleep 15; t=$((t + 15))
  done
  echo "=== $k (waited $t s; $a MB free in WSL, $w in Windows)"
  nice -n 15 python3 tests/sizzle/reel71.py $(echo "$k" | tr : ' ') > "$L/$k.log" 2>&1
  tail -${TAIL:-14} "$L/$k.log" | cut -c1-${CUT:-420}
done
