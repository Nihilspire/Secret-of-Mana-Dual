#!/usr/bin/env python3
"""Makes "<GAME> X.Y source.zip" in the project folder, one level above this repo.

    python3 tools/make_source_zip.py              writes it beside the APKs
    python3 tools/make_source_zip.py --out DIR    writes it to DIR instead
    python3 tools/make_source_zip.py --force      replaces a zip of this version

It leaves out signing keys and their passwords, ROMs, saves, states, APKs and build output, and keeps
out/android/lib*.so so the core needn't be rebuilt. Then it opens the finished zip and checks every entry.
If a key or a password got in, it deletes the zip and stops. Standard library only.
Claude's notes (CLAUDE.md, CLAUDE.local.md, any claude*.md, a .claude folder) are left out too, at any depth,
and a zip with one in it is refused: no CLAUDE.md on GitHub, ever (the user, 2026-12-16).
"""
import argparse
import fnmatch
import os
import re
import sys
import zipfile

GAME = "Secret of Mana Link"     # as in the APK's name
PACKAGE = "somlink"   # linkapp/src/com/jack/<pkg>/MainActivity.java holds VERSION

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOP = os.path.basename(ROOT)

SKIP_DIRS = {".git", "__pycache__", "node_modules", "Renders", "renders", "out"}
SECRET_NAMES = ("*.keystore", "*.keystore.*", "*.jks", "*.jks.*", "*.p12", "*.pfx", "*.pass", "*.keypass")
OTHER_NAMES = (
    "*.apk", "*.aab", "*.idsig", "*.dex",                                     # builds
    "*.gba", "*.gb", "*.gbc", "*.nes", "*.sfc", "*.smc", "*.z64", "*.iso", "*.chd", "*.cue",  # ROMs and discs
    "*.sav", "*.srm", "*.st", "*.state", "*.sps", "*.gme", "*.mdrec", "*.s3d",  # saves, states, dumps of them
)
# A password written out on a signing command, whichever password it is.
LITERAL = re.compile(rb"--(?:ks|key)-pass\s+pass:[^\s\"'$]|-(?:store|key)pass\s+[^\s\"'$\\]")
# Claude's notes never go to GitHub, and these zips can (the user, 2026-12-16: "There should be no claude.md in
# github ever"): CLAUDE.md, CLAUDE.local.md, any claude*.md and a .claude folder, at any depth and in any case.
NOTES = re.compile(r"(^|/)(claude[^/]*\.md|\.claude)(/|$)", re.I)


def named(name, patterns):
    low = name.lower()
    return any(fnmatch.fnmatch(low, p) for p in patterns)


def wanted(rel):
    if NOTES.search(rel):
        return False
    parts = rel.split("/")
    if parts[0] == "out":
        return len(parts) == 3 and parts[1] == "android" and fnmatch.fnmatch(parts[2], "lib*.so")
    if any(p in SKIP_DIRS for p in parts[:-1]):
        return False
    return not named(parts[-1], SECRET_NAMES + OTHER_NAMES)


def is_keystore(data):
    if data[:4] == b"\xfe\xed\xfe\xed":                                  # JKS
        return True
    return data[:2] == b"\x30\x82" and data[4:7] == b"\x02\x01\x03"       # PKCS12


def problems(zip_path, passwords):
    """What's wrong with a finished zip, by entry name. Never returns a password."""
    shapes = []
    for p in passwords:
        v = re.escape(p)
        shapes.append(re.compile(rb"(?i)(?:pass:\s*|(?:store|key)pass\s+|password\s+`?)" + v + rb"(?![\w.])"))
    found = []
    with zipfile.ZipFile(zip_path) as z:
        for e in z.infolist():
            base = e.filename.rsplit("/", 1)[-1]
            if e.is_dir():
                continue
            if NOTES.search(e.filename):
                found.append(f"{e.filename}: Claude's notes (never on GitHub)")
                continue
            if named(base, SECRET_NAMES + OTHER_NAMES):
                found.append(f"{e.filename}: forbidden file type")
                continue
            data = z.read(e)
            if is_keystore(data):
                found.append(f"{e.filename}: this is a keystore")
            if LITERAL.search(data):
                found.append(f"{e.filename}: a password on a signing command")
            for p, shape in zip(passwords, shapes):
                if (len(p) >= 12 and p in data) or shape.search(data):
                    found.append(f"{e.filename}: holds a password from a .pass file")
                    break
    return found


def pass_values():
    values = []
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for f in fn:
            if f.endswith(".pass"):
                with open(os.path.join(dp, f), "rb") as h:
                    v = h.read().split(b"\n", 1)[0].strip()
                if v:
                    values.append(v)
    return values


def main():
    if "<" in GAME or "<" in PACKAGE:
        sys.exit("Set GAME and PACKAGE at the top of this script first.")
    ap = argparse.ArgumentParser(description="Make the source zip, with no keys in it.")
    ap.add_argument("--out", default=os.path.dirname(ROOT), help="folder for the zip (default: the project folder)")
    ap.add_argument("--force", action="store_true", help="replace a zip of this version")
    a = ap.parse_args()

    with open(os.path.join(ROOT, "linkapp", "src", "com", "jack", PACKAGE, "MainActivity.java"), encoding="utf-8") as h:
        m = re.search(r'VERSION\s*=\s*"([^"]+)"', h.read())
    if not m:
        sys.exit("No VERSION in MainActivity.java")
    os.makedirs(a.out, exist_ok=True)
    final = os.path.join(a.out, f"{GAME} {m.group(1)} source.zip")
    if os.path.exists(final) and not a.force:
        sys.exit(f"Already there, use --force to replace it: {final}")

    tmp = final + ".tmp"
    count = 0
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as z:
        for dp, dn, fn in os.walk(ROOT):
            dn.sort()
            rel_dir = os.path.relpath(dp, ROOT).replace(os.sep, "/")
            rel_dir = "" if rel_dir == "." else rel_dir + "/"
            # Keep walking into out/ only for out/android.
            dn[:] = [d for d in dn if (d != "out" or rel_dir == "") and d not in (SKIP_DIRS - {"out"})]
            if rel_dir == "out/":
                dn[:] = [d for d in dn if d == "android"]
            elif rel_dir.startswith("out/"):
                dn[:] = []
            for f in sorted(fn):
                rel = rel_dir + f
                p = os.path.join(dp, f)
                if wanted(rel) and not os.path.islink(p):
                    z.write(p, f"{TOP}/{rel}")
                    count += 1

    bad = problems(tmp, pass_values())
    if bad:
        os.remove(tmp)
        print("NOT MADE. These got in:")
        for b in bad:
            print("  " + b)
        sys.exit(1)
    os.replace(tmp, final)
    print(f"{final}: {count} files, {os.path.getsize(final) // 1024} KB, no keys or passwords found in it")


if __name__ == "__main__":
    main()
