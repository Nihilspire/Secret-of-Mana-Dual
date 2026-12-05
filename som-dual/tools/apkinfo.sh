#!/bin/bash
# What's in a delivered APK: entries (no icons), badging, signer.   bash tools/apkinfo.sh [VERSION]
ROOT=$(cd "$(dirname "$0")/.." && pwd)
VER=${1:-$(grep -o 'VERSION = "[^"]*"' "$ROOT/app/src/com/jack/somdual/MainActivity.java" | cut -d'"' -f2)}
APK="$ROOT/../Secret of Mana Dual $VER.apk"
unzip -lv "$APK" | grep -v -E "res/mipmap"
aapt dump badging "$APK" | head -6
apksigner verify --print-certs "$APK" | head -3
