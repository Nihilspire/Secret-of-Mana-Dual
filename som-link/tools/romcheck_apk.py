#!/usr/bin/env python3
"""Fails if pieces of the ROM appear in the APK (uncompressed or inside its zip entries): nothing from the game ships.
    python3 tools/romcheck_apk.py APK ROM"""
import random, sys, zipfile
apk, rom = sys.argv[1], open(sys.argv[2], 'rb').read()
blobs = [open(apk, 'rb').read()]
with zipfile.ZipFile(apk) as z:
    for n in z.namelist():
        blobs.append(z.read(n))
random.seed(7)
bad = 0
for _ in range(200):
    o = random.randrange(0, len(rom) - 32)
    piece = rom[o:o + 32]
    if len(set(piece)) < 8:            # skip runs of padding
        continue
    if any(piece in b for b in blobs):
        bad += 1
        print('ROM bytes at %06x found in the APK' % o)
print('romcheck:', 'FAIL' if bad else 'no ROM pieces in the APK')
sys.exit(1 if bad else 0)
