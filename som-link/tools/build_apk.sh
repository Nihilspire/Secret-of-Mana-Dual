#!/bin/bash
# Builds "Secret of Mana Link X.Y.apk" (no native code, no Gradle): page/ as assets/link, linkapp/ as the host.
# VERSION in MainActivity.java is the one source of truth: it is stamped into the manifest and page/app.js.
# Needs: aapt zipalign apksigner dalvik-exchange javac, android.jar (API 33) at $ANDROID_JAR.
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd)
ANDROID_JAR=${ANDROID_JAR:-$HOME/src/platforms/android-33/android.jar}
VER=$(grep -o 'VERSION = "[^"]*"' "$ROOT/linkapp/src/com/jack/somlink/MainActivity.java" | cut -d'"' -f2)
CODE=$(echo "$VER" | awk -F. '{print $1*1000+$2}')
sed -i "s/android:versionName=\"[^\"]*\"/android:versionName=\"$VER\"/; s/android:versionCode=\"[^\"]*\"/android:versionCode=\"$CODE\"/" "$ROOT/linkapp/AndroidManifest.xml"
sed -i "s/var SOM = window.SOM, VERSION = '[^']*'/var SOM = window.SOM, VERSION = '$VER'/" "$ROOT/page/app.js"
grep -q "VERSION = '$VER'" "$ROOT/page/app.js" || { echo "page VERSION not stamped"; exit 1; }
B=${BUILD_DIR:-$HOME/.cache/som-link-build}; rm -rf "$B"; mkdir -p "$B/gen" "$B/classes" "$B/assets/link" "$B/res"
cp -r "$ROOT/linkapp/res/." "$B/res/"
cp "$ROOT/page/index.html" "$ROOT/page/rom.js" "$ROOT/page/kit.js" "$ROOT/page/maps.js" "$ROOT/page/hints.js" "$ROOT/page/ways.js" "$ROOT/page/hint.js" "$ROOT/page/sprite.js" "$ROOT/page/scene.js" "$ROOT/page/screen.js" "$ROOT/page/app.js" "$B/assets/link/"
aapt package -f -m -J "$B/gen" -M "$ROOT/linkapp/AndroidManifest.xml" -S "$B/res" -A "$B/assets" -I "$ANDROID_JAR" -F "$B/res.apk"
find "$B/gen" "$ROOT/linkapp/src" -name '*.java' -printf '"%p"\n' > "$B/sources.txt"
if ! javac -nowarn --release 8 -encoding UTF-8 -cp "$ANDROID_JAR" -d "$B/classes" @"$B/sources.txt" > "$B/javac.log" 2>&1; then
  grep -v "^Note:" "$B/javac.log"; echo "javac failed"; exit 1
fi
dalvik-exchange --dex --min-sdk-version=23 --output="$B/classes.dex" "$B/classes"
cp "$B/res.apk" "$B/unsigned.apk"
(cd "$B" && aapt add unsigned.apk classes.dex >/dev/null)
zipalign -f -p 4 "$B/unsigned.apk" "$B/aligned.apk"
# Signing key and its password stay out of source zips (tools/*.keystore*). A missing key is made with a random
# password in $KS.pass; an APK signed with a new key can't update one signed with the old.
KS=$ROOT/tools/somlink.keystore
if [ ! -f "$KS" ]; then
  [ -f "$KS.pass" ] || { head -c 18 /dev/urandom | base64 | tr -d '/+=' > "$KS.pass"; chmod 600 "$KS.pass"; }
  P=$(cat "$KS.pass")
  keytool -genkeypair -keystore "$KS" -storetype PKCS12 -storepass "$P" -keypass "$P" -alias somlink \
    -keyalg RSA -keysize 2048 -validity 20000 -dname "CN=Secret of Mana Link, O=Jack" >/dev/null 2>&1
fi
[ -f "$KS.pass" ] || { echo "missing $KS.pass (the keystore's password, one line)"; exit 1; }
OUT="$ROOT/../Secret of Mana Link $VER.apk"
apksigner sign --ks "$KS" --ks-pass "file:$KS.pass" --ks-key-alias somlink --out "$OUT" "$B/aligned.apk"
apksigner verify "$OUT" && ls -la "$OUT"
# no game data in the APK: a few ROM pieces must not appear in it
python3 "$ROOT/tools/romcheck_apk.py" "$OUT" "${SOM_ROM:-$HOME/som-work/rom/som.sfc}"
