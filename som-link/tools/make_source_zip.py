#!/usr/bin/env python3
"""Makes "<GAME> X.Y source.zip" in the project folder, one level above this repo.

    python3 tools/make_source_zip.py              writes it beside the APKs
    python3 tools/make_source_zip.py --out DIR    writes it to DIR instead
    python3 tools/make_source_zip.py --force      replaces a zip of this version

It leaves out signing keys and their passwords, ROMs, saves, states, APKs and build output, and keeps
out/android/lib*.so so the core needn't be rebuilt. Then it opens the finished zip and checks every entry.
If a key or a password got in, it deletes the zip and stops. Standard library only.
Its last line says how many passwords it looked for: 0 means it looked for none.
Claude's notes (CLAUDE.md, CLAUDE.local.md, any claude*.md, a .claude or Claude Handoff folder) are left out too, at
any depth, and a zip with one in it is refused: no CLAUDE.md on GitHub, ever (Dual Playbook, rule 17). So is one with a
chat quote in a comment, by its shape (rule 18): put it in words of your own.
"""
import argparse
import fnmatch
import os
import re
import sys
import zipfile

GAME = "Secret of Mana Link"  # as in the APK's name
PACKAGE = "somlink"   # linkapp/src/com/jack/<pkg>/MainActivity.java holds VERSION

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOP = os.path.basename(ROOT)

SKIP_DIRS = {".git", "__pycache__", "node_modules", "Renders", "renders", "out", "signing"}
SECRET_NAMES = ("*.keystore", "*.keystore.*", "*.jks", "*.jks.*", "*.p12", "*.pfx", "*.pass", "*.keypass")
OTHER_NAMES = (
    "*.apk", "*.aab", "*.idsig", "*.dex",                                     # builds
    "*.gba", "*.gb", "*.gbc", "*.nes", "*.sfc", "*.smc", "*.z64", "*.iso", "*.chd", "*.cue",  # ROMs and discs
    "*.sav", "*.srm", "*.st", "*.state", "*.sps", "*.gme", "*.mdrec", "*.s3d",  # saves, states, dumps of them
)
# A password written out on a signing command, whichever password it is.
LITERAL = re.compile(rb"--(?:ks|key)-pass\s+pass:[^\s\"'$]|-(?:store|key)pass\s+[^\s\"'$\\]")
# Claude's notes never go to GitHub, and these zips can (Dual Playbook, rule 17): CLAUDE.md, CLAUDE.local.md, any
# claude*.md, a .claude and a Claude Handoff folder, at any depth and in any case.
NOTES = re.compile(r"(^|/)(claude[^/]*\.md|\.claude|claude handoff)(/|$)", re.I)

# No chat quotes in what can go out (Dual Playbook, rule 18): a comment says what a thing does and why in words of its
# own, not what was typed in a chat, by whom or when. Found by shape only: the name, or "user" beside a date, a quote or
# a wish. (The one with the device is "the player" here.)
DAY = r"(?:\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? \d|20\d\d-\d\d)"
CHAT = re.compile(
    r"(?<![\w=/\\.])[J]ack\b"                                         # not the package's name, nor the one in a key
    r"|\b[Uu]ser(?:['’]s)?[ ,:;(]+" + DAY +
    r"|\b[Tt]he +user(?:['’]s)?[ ,:;(]+(?:\"[^\"\n]* [^\"\n]*\"|“[^”\n]* [^”\n]*”|`[^`\n]* [^`\n]*`)"
    r"|\b[Tt]he +user +(?:asked|said|wrote|decided|named|approved|declined|agreed)\b"
    r"|\b[Tt]he +user['’]s +(?:own +)?(?:wish(?:es)?|rules?|decision|words?)\b")
WRAP = re.compile(r"\r?\n[ \t]*(?:\*(?!/)|//+|#+|--+|;+)?[ \t]*")      # a comment going on in the next line
THEIRS = re.compile(r"(^|/)(rcheevos|licen[cs]es?|third_party|sysroot)/|(^|/)(libretro\.h|(licen[cs]e|copying)[^/]*)$", re.I)     # other people's files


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


def chat(name, data):
    """The places in a text file that look like a chat quote: "line: the words"."""
    if THEIRS.search(name) or b"\0" in data[:4000]:
        return []
    text = data.decode("utf-8", "replace")
    flat = WRAP.sub(lambda m: " " * len(m[0]), text)                  # as long as before, so a place here is one there
    return ["%d: %s" % (text.count("\n", 0, m.start()) + 1, " ".join(flat[m.start():m.end() + 60].split())) for m in CHAT.finditer(flat)]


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
            found += [f"{e.filename}:{c}  <- a chat quote, or who asked" for c in chat(e.filename, data)]
    return found


def pass_values():
    values = []
    for dp, dn, fn in os.walk(ROOT):
        # a signing/ folder stays out of the zip, but a .pass in it must be read here, or the check looks for nothing
        dn[:] = [d for d in dn if d not in SKIP_DIRS - {"signing"}]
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
                    with open(p, "rb") as h:
                        data = h.read()
                    e = zipfile.ZipInfo.from_file(p, f"{TOP}/{rel}", strict_timestamps=False)
                    # What may be run is marked here: Windows' Python knows no such mark, and a zip made with it had none.
                    e.create_system, e.compress_type = 3, zipfile.ZIP_DEFLATED
                    e.external_attr = (0o100755 if data[:2] == b"#!" else 0o100644) << 16
                    z.writestr(e, data)
                    count += 1

    passwords = pass_values()
    bad = problems(tmp, passwords)
    if bad:
        os.remove(tmp)
        print("NOT MADE. These got in:")
        for b in bad:
            print("  " + b)
        sys.exit(1)
    os.replace(tmp, final)
    print(f"{final}: {count} files, {os.path.getsize(final) // 1024} KB, no keys and no chat quotes in it, nor the {len(passwords)} password(s) of this folder's .pass files")
    if not passwords:
        print("NOTE: no .pass file here, so only keys and passwords on signing commands were looked for")


if __name__ == "__main__":
    main()
