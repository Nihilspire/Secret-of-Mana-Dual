#!/bin/bash
# RetroAchievements (softcore) on the Dual's own somcore, the feasibility test of 2026-12-04: native/ra.c with rcheevos
# 12.3.0 (native/rcheevos, MIT), against ratest.c's mock server (never RA's real one). The set in mock/ is made up,
# under this ROM's real RA hash (10a894199a9adc50ff88815fd9853e19, RA game 400) and RA's SNES addresses:
#   900001 TEST WALK           20 frames with the boy's X ($E002) changing (Potos: left has room, right a wall after 16)
#   900002 TEST LOW HP         the boy's HP ($E182) 1-9 on a map ($00DC not 0 or 8)
#   900003 TEST GOLD           1,000,000 GP ($CC6A, 24 bits)
#   900004 TEST 600 FRAMES     a measured hit count, 600 frames on a map
#   900005 TEST BATTERY RAM    the battery RAM's last byte (RA 0x021FFF) 0x5A
#   900006 TEST PAST ...       RA 0x022000, past this game's 8 KB: should be refused as RetroArch would
#   900101 TEST BONUS          a bonus subset (as RA's Rare Drops), 30 frames on a map
# With the app's options on (WIDESCREEN, NO SLOWDOWN, ALLIES KEEP UP, SHOW MISSES, REWIND). Builds into
# ~/.cache/som-dual-build/out/host/ra from the host build's somcore.o and libbsnes.a (tools/build_native.sh host first);
# the Makefile and drive.c aren't touched. B (0.33): a state loaded before its set came (CONTINUE), and the ACHIEVEMENTS
# page's list (som_ra_list). C (0.36): such a state saved before the set came, a failed fetch and the retry's unload.
# Then tests/ra/racheck.py checks the runs. The app (0.33) builds the same ra.c with
# rajni.c into libsomdual.so; tests/ra/jvm runs the app's Ra.java over them on the PC.
# Usage: bash tests/ra/ra.sh   (WSL)
set -e
P=$(cd "$(dirname "$0")/../.." && pwd)
N=$P/native
RC=$N/rcheevos
H=${SOM_BUILD:-$HOME/.cache/som-dual-build}/out/host
B=$H/ra
W=${SOM_WORK:-$HOME/som-work}
O=$W/ra/test
mkdir -p "$B/rc"
RCDEFS="-DRC_DISABLE_LUA=1 -DRC_HASH_NO_DISC -DRC_HASH_NO_ENCRYPTED -DRC_HASH_NO_ZIP -DNDEBUG"
for s in $(cd "$RC/src" && find . -name '*.c' | sed 's|^\./||' | sort); do
  o="$B/rc/$(echo "${s%.c}" | tr / _).o"
  [ "$o" -nt "$RC/src/$s" ] || gcc -O2 -fPIC $RCDEFS -I"$RC/include" -I"$RC/src" -c "$RC/src/$s" -o "$o"
done
gcc -O2 -g -fPIC -Wall -I"$RC/include" -I"$N" -c "$N/ra.c" -o "$B/ra.o"
gcc -O2 -g -Wall -I"$N" -c "$P/tests/ra/ratest.c" -o "$B/ratest.o"
g++ "$B/ratest.o" "$B/ra.o" "$B"/rc/*.o "$H/obj/somcore.o" "$H/libbsnes.a" -ldl -lpthread -o "$B/ratest"
echo "built $B/ratest"

rm -rf "$O"; mkdir -p "$O/A"
cp -r "$P/tests/ra/mock" "$O/A/mock"
cat > "$O/A/script.txt" <<EOF
ra init $O/A/mock
ra login TestUser mockpass
ra sync
ra events
ra user
ra load
ra sync
ra events
ra game
load $W/states/srm/1_Potos_s1.st
run 2
echo MARK loaded
ra events
peek 00dc 2
peek e002 2
peek e182 2
peek cc6a 3
peek 21fff 1
peek 22000 1
run 80 L
ra sync
echo MARK walked
ra events
poke e182 05 00
run 3
poke cc6a 40 42 0f
run 3
poke 21fff 5a
run 3
ra sync
echo MARK poked
ra events
run 100
frame
save $O/A/s2.st
echo MARK saved
run 150
echo MARK before-load
ra events
load $O/A/s2.st
run 3
echo MARK restored
ra events
run 420
ra sync
echo MARK end
ra events
rw 120
echo MARK rewound
ra events
time 600
ra game
quit
EOF
SOM_OPTS="dual_wide=on;dual_oc=on;dual_allies=on;dual_misses=on;dual_rewind=on" SOM_RA_VERBOSE=1 \
  "$B/ratest" "$W/rom/som.sfc" < "$O/A/script.txt" > "$O/A/out.txt" 2> "$O/A/err.txt" || echo "A: exit $?"
echo "A: done, $O/A"

# B (0.33): a state loaded before its set has come, as CONTINUE does (the app loads auto.st at once; the set comes over
# the network after). Its progress is kept and put in when the set loads. Then the ACHIEVEMENTS page's list.
mkdir -p "$O/B"
cp -r "$P/tests/ra/mock" "$O/B/mock"
cat > "$O/B/script.txt" <<EOF
ra init $O/B/mock
ra login TestUser mockpass
ra sync
ra events
load $O/A/s2.st
run 2
echo MARK early
ra load
ra sync
echo MARK setloaded
ra events
run 450
ra sync
echo MARK end
ra events
ra list
quit
EOF
SOM_OPTS="dual_wide=on;dual_oc=on;dual_allies=on;dual_misses=on;dual_rewind=on" SOM_RA_VERBOSE=1 \
  "$B/ratest" "$W/rom/som.sfc" < "$O/B/script.txt" > "$O/B/out.txt" 2> "$O/B/err.txt" || echo "B: exit $?"
echo "B: done, $O/B"

# C (0.36): the Duo's order on 0.35. A state loaded before its set (CONTINUE) and saved at once (the app paused 4 s
# later): the waiting bytes go beside the new state (0.35 removed its ".ra"). Then the set's fetch fails (offline), the
# app's retry unloads first: the bytes still wait, a save still carries them, and they go in when the set comes.
mkdir -p "$O/C"
cp -r "$P/tests/ra/mock" "$O/C/mock"
cat > "$O/C/script.txt" <<EOF
ra init $O/C/mock
ra login TestUser mockpass
ra sync
ra events
load $O/A/s2.st
run 2
save $O/C/s3.st
echo MARK saved-early
ra offline 1
ra load
ra sync 2000
echo MARK failed
ra events
ra unload
run 2
save $O/C/s4.st
echo MARK saved-after-unload
ra offline 0
ra load
ra sync
echo MARK setloaded
ra events
run 450
ra sync
echo MARK end
ra events
quit
EOF
SOM_OPTS="dual_wide=on;dual_oc=on;dual_allies=on;dual_misses=on;dual_rewind=on" SOM_RA_VERBOSE=1 \
  "$B/ratest" "$W/rom/som.sfc" < "$O/C/script.txt" > "$O/C/out.txt" 2> "$O/C/err.txt" || echo "C: exit $?"
echo "C: done, $O/C"
[ -f "$P/tests/ra/racheck.py" ] && python3 -I "$P/tests/ra/racheck.py" "$O" || true
