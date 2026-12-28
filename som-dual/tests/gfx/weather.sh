#!/bin/bash
# GRAPHICS' WEATHER (0.61): GfxWeather and GfxMaps as the app has them, run on the PC's JVM (WeatherTest.java); and since 0.62
# what GfxRenderer remembers from picture to picture (StateTest.java, over mkstub.py's GL), 0.66's effects too (LightTest.java).
# Some seconds.
set -e
H="$(cd "$(dirname "$0")" && pwd)"; A="${1:-$H/../../app/src/com/jack/somdual}"; T="$(mktemp -d)"      # another folder's GfxRenderer.java, GfxMaps.java, GfxWeather.java: an older build's
python3 "$H/mkstub.py" "$T/src"; L=(); if grep -q "int\[\] floats(" "$A/GfxMaps.java"; then L=("$H/LightTest.java"); fi      # 0.65 and before have none of it
javac -nowarn -d "$T" "$T/src/android/opengl/GLES20.java" "$A/GfxRenderer.java" "$A/GfxWeather.java" "$A/GfxMaps.java" "$H/WeatherTest.java" "$H/StateTest.java" "${L[@]}"
java -cp "$T" com.jack.somdual.WeatherTest && r=0 || r=$?
java -cp "$T" com.jack.somdual.StateTest || r=1
[ ! -e "$T/com/jack/somdual/LightTest.class" ] || java -cp "$T" com.jack.somdual.LightTest || r=1
rm -r "$T"; exit $r
