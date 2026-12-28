#!/bin/bash
# Builds "Secret of Mana Dual X.Y.apk" (no Gradle, no NDK): the native library (bsnes-hd + somcore, zig for aarch64 Android),
# the Java host, the menus, and Secret of Mana Link's page copied in from ../som-link/page (the same files the Link
# ships). Standalone source archives use the bundled Link page.
# VERSION in MainActivity.java is the one source of truth: stamped into the manifest (versionCode = major*1000+minor).
# Needs: tools/setup_toolchain.sh run once; aapt zipalign apksigner dalvik-exchange javac; android.jar (API 33).
# KS=path/to.keystore picks the signing key (its password is the one line of KS.pass); default tools/somdual.keystore.
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd)
LINK=$ROOT/../som-link
C=$HOME/.cache/som-dual-build
ANDROID_JAR=${ANDROID_JAR:-$HOME/src/platforms/android-33/android.jar}
VER=$(grep -o 'VERSION = "[^"]*"' "$ROOT/app/src/com/jack/somdual/MainActivity.java" | cut -d'"' -f2)
CODE=$(echo "$VER" | awk -F. '{print $1*1000+$2}')
LVER=embedded
if [ -f "$LINK/linkapp/src/com/jack/somlink/MainActivity.java" ]; then
  LVER=$(grep -o 'VERSION = "[^"]*"' "$LINK/linkapp/src/com/jack/somlink/MainActivity.java" | cut -d'"' -f2)
fi
echo "Secret of Mana Dual $VER (versionCode $CODE), Link page $LVER"
sed -i "s/android:versionName=\"[^\"]*\"/android:versionName=\"$VER\"/; s/android:versionCode=\"[^\"]*\"/android:versionCode=\"$CODE\"/" "$ROOT/app/AndroidManifest.xml"

# the Link's page, byte for byte but for the version the Link's build would stamp into it
mkdir -p "$ROOT/app/assets/link" "$ROOT/app/assets/licenses"
if [ "$LVER" != embedded ]; then
cp "$LINK/page/index.html" "$LINK/page/rom.js" "$LINK/page/kit.js" "$LINK/page/maps.js" "$LINK/page/hints.js" "$LINK/page/ways.js" "$LINK/page/hint.js" "$LINK/page/sprite.js" "$LINK/page/scene.js" "$LINK/page/screen.js" "$LINK/page/app.js" "$ROOT/app/assets/link/"
sed -i "s/var SOM = window.SOM, VERSION = '[^']*'/var SOM = window.SOM, VERSION = '$LVER'/" "$ROOT/app/assets/link/app.js"
grep -q "VERSION = '$LVER'" "$ROOT/app/assets/link/app.js" || { echo "page VERSION not stamped"; exit 1; }
else
  for asset in index.html rom.js kit.js maps.js hints.js ways.js hint.js sprite.js scene.js screen.js app.js; do
    test -s "$ROOT/app/assets/link/$asset" || { echo "Missing Link asset $asset"; exit 1; }
  done
fi
[ -f "$ROOT/app/assets/licenses/bsnes-hd-GPL-3.0.txt" ] || cp "$HOME/src/bsnes-hd-som/LICENSE" "$ROOT/app/assets/licenses/bsnes-hd-GPL-3.0.txt"
cp "$ROOT/native/rcheevos/LICENSE" "$ROOT/app/assets/licenses/rcheevos-MIT.txt"   # 0.33: RetroAchievements

# the native library, and the symbol check against what a device has
bash "$ROOT/tools/build_native.sh" android
python3 "$ROOT/tools/symcheck.py" "$C/out/android/libsomdual.so" "$ROOT/app/src/com/jack/somdual/Native.java"
mkdir -p "$ROOT/out/android" "$ROOT/out/symbols"
cp "$C/out/android/libsomdual.so" "$ROOT/out/android/"
cp "$C/out/android/libsomdual.debug.so" "$ROOT/out/symbols/libsomdual-$VER.debug.so"   # crash reports: llvm-symbolizer --obj=this

B=$C/apk; rm -rf "$B"; mkdir -p "$B/gen" "$B/classes" "$B/lib/arm64-v8a"
aapt package -f -m -J "$B/gen" -M "$ROOT/app/AndroidManifest.xml" -S "$ROOT/app/res" -A "$ROOT/app/assets" -I "$ANDROID_JAR" -F "$B/res.apk"
find "$B/gen" "$ROOT/app/src" -name '*.java' -printf '"%p"\n' > "$B/sources.txt"
if ! javac -nowarn --release 8 -encoding UTF-8 -cp "$ANDROID_JAR" -d "$B/classes" @"$B/sources.txt" > "$B/javac.log" 2>&1; then
  grep -v "^Note:" "$B/javac.log"; echo "javac failed"; exit 1
fi
dalvik-exchange --dex --min-sdk-version=28 --output="$B/classes.dex" "$B/classes"
cp "$B/res.apk" "$B/unsigned.apk"
cp "$ROOT/out/android/libsomdual.so" "$B/lib/arm64-v8a/"
(cd "$B" && aapt add unsigned.apk classes.dex >/dev/null && aapt add -0 so unsigned.apk lib/arm64-v8a/libsomdual.so >/dev/null)
zipalign -f -p 16 "$B/unsigned.apk" "$B/aligned.apk"

# Signing: the key stays out of source zips (tools/*.keystore*), its password in KS.pass, never in a script or a doc.
KS=${KS:-$ROOT/tools/somdual.keystore}
ALIAS=${KS_ALIAS:-$(basename "$KS" .keystore)}
if [ ! -f "$KS" ] && [ "$KS" = "$ROOT/tools/somdual.keystore" ]; then
  # the Dual's own key, made once on the first build (2026-11-30). An APK signed with another key can't update it.
  [ -f "$KS.pass" ] || { head -c 18 /dev/urandom | base64 | tr -d '/+=' > "$KS.pass"; chmod 600 "$KS.pass"; }
  P=$(cat "$KS.pass")
  keytool -genkeypair -keystore "$KS" -storetype PKCS12 -storepass "$P" -keypass "$P" -alias somdual \
    -keyalg RSA -keysize 2048 -validity 20000 -dname "CN=Secret of Mana Dual, O=Jack" >/dev/null 2>&1
  unset P
  echo "made a new signing key: $KS (password in its .pass file; back both up)"
fi
[ -f "$KS" ] || { echo "no signing key at $KS"; exit 1; }
[ -f "$KS.pass" ] || { echo "missing $KS.pass (the keystore's password, one line)"; exit 1; }
OUT="$ROOT/../Secret of Mana Dual $VER.apk"
apksigner sign --ks "$KS" --ks-pass "file:$KS.pass" --ks-key-alias "$ALIAS" --out "$OUT" "$B/aligned.apk"
apksigner verify "$OUT" && ls -la "$OUT"
# nothing from the game in the APK: pieces of the ROM must not appear in it, in any entry (the page, the menus, the library)
python3 "$ROOT/tools/romcheck_apk.py" "$OUT" "${SOM_ROM:-$HOME/som-work/rom/som.sfc}"
