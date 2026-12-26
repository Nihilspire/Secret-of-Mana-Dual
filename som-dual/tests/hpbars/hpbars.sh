#!/bin/bash
# ENEMY HP (0.43) and CHARGE METER (0.56): the app's HpBars.java and ChargeMeter.java with their tests on the PC's JVM. Under a second.
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
OUT=$(mktemp -d)
javac -nowarn -encoding UTF-8 -d "$OUT" "$ROOT/app/src/com/jack/somdual/HpBars.java" "$ROOT/app/src/com/jack/somdual/ChargeMeter.java" "$HERE/HpBarsTest.java" "$HERE/ChargeMeterTest.java" || exit 1
java -cp "$OUT" com.jack.somdual.HpBarsTest; r=$?
java -cp "$OUT" com.jack.somdual.ChargeMeterTest || r=1
rm -rf "$OUT"
exit $r
