#!/bin/bash
# The public copy for GitHub (Nihilspire/Secret-of-Mana-Dual), the Dual and the Link, from both source zips:
#   bash tools/make_public_tree.sh 0.37 0.28 [out-dir]        (Dual version, Link version; default ~/som-release/tree)
# Then <out-dir>-dual.zip is the release's "Secret.of.Mana.Dual.<D>.source.zip" (the whole tree: the Dual's build copies
# the page from som-link/page) and <out-dir>-link.zip its "Secret.of.Mana.Link.<L>.source.zip" (som-link alone).
#
# README.md = som-dual/RELEASE.md as it is now (the players' page; GitHub shows it), LICENSE = GPL-3.0 (bsnes-hd's).
# som-dual/ and som-link/ keep their own README.md (build, test, changes). Left out: out/ (built libraries),
# RELEASE.md, RELEASE-discord.txt and Claude's notes (CLAUDE.md and the like, since Dec 16: "There should be no
# claude.md in github ever"; both zips are checked for them at the end). The devices' serials and display ids are blanked.
# Since v0.39 the personal values themselves are not in this script (it is public too): they're in a private file,
# ~/som-release/private.txt, never zipped. One per line, tab-separated: "blank<TAB>text<TAB>replacement" (put the
# replacement in wherever the text is) or "refuse<TAB>text" (stop if the text is anywhere). Fixed text, any case.
# The source zips are make_source_zip.py's, which refuse keys and passwords; this only takes files away, renames and
# blanks, then checks again for key files, the ROM's kinds of files, saves and states, built binaries, pictures other
# than the icons, paths on this machine, the user's e-mail and the device's serial. (Wario Land 2's and Portrait of
# Ruin's tools/make_public_tree.sh did the same for their first releases.)
set -euo pipefail
D=${1:?Dual version, e.g. 0.37}
L=${2:?Link version, e.g. 0.28}
OUT=${3:-$HOME/som-release/tree}
HERE=$(cd "$(dirname "$0")/.." && pwd)          # som-dual
PROJ=$(dirname "$HERE")
DZ="$PROJ/Secret of Mana Dual $D source.zip"
LZ="$PROJ/Secret of Mana Link $L source.zip"
[ -f "$DZ" ] || { echo "no source zip: $DZ"; exit 1; }
[ -f "$LZ" ] || { echo "no source zip: $LZ"; exit 1; }
grep -q "Dual $D" "$HERE/RELEASE.md" || { echo "RELEASE.md doesn't name Dual $D"; exit 1; }
if grep -q '<LINK>' "$HERE/RELEASE.md"; then echo "RELEASE.md still has <LINK>"; exit 1; fi

rm -rf "$OUT" "$OUT-dual.zip" "$OUT-link.zip"; mkdir -p "$OUT"
T=$(mktemp -d); unzip -q "$DZ" -d "$T"; unzip -q "$LZ" -d "$T"
cp -a "$T/som-dual" "$T/som-link" "$OUT/"; rm -rf "$T"
cd "$OUT"
rm -rf som-dual/out som-link/out
rm -f som-dual/RELEASE.md som-dual/RELEASE-discord.txt
# No CLAUDE.md on GitHub, ever (the user, Dec 16): Claude's notes at any depth and in any case (CLAUDE.md,
# CLAUDE.local.md, any claude*.md, a .claude folder). Source zips made before Dec 16 still hold som-dual/CLAUDE.md
# and som-link/CLAUDE.md.
cl=$(find . \( -iname 'claude*.md' -o -iname '.claude' \) -print)
if [ -n "$cl" ]; then
  printf '%s\n' "$cl" | sed 's/^/left out: /'
  printf '%s\n' "$cl" | while IFS= read -r f; do rm -rf -- "$f"; done
fi
cp "$HERE/RELEASE.md" README.md
cp som-dual/app/assets/licenses/bsnes-hd-GPL-3.0.txt LICENSE
PRIV="$HOME/som-release/private.txt"
[ -f "$PRIV" ] || { echo "no $PRIV: the serials and names to blank and refuse (see the top)"; exit 1; }
while IFS=$'\t' read -r k s r; do
  [ "$k" = blank ] && [ -n "$s" ] || continue
  # (a value may be found nowhere: since Dec 16 the notes, where these were, are left out first)
  { grep -rIliF -- "$s" . || true; } | xargs -r sed -i "s|$s|$r|gI"
done < "$PRIV"

bad=$(find . -type f \( -iname '*.keystore*' -o -iname '*.jks*' -o -iname '*.p12' -o -iname '*.pfx' -o -iname '*.pass' \
  -o -iname '*.keypass' -o -iname '*.sfc' -o -iname '*.smc' -o -iname '*.swc' -o -iname '*.fig' -o -iname '*.srm' \
  -o -iname '*.sav' -o -iname '*.st' -o -iname '*.state*' -o -iname '*.zst' -o -iname '*.ra' -o -iname '*.bin' \
  -o -iname '*.apk' -o -iname '*.idsig' -o -iname '*.dex' -o -iname '*.so' -o -iname '*.a' -o -iname '*.o' \
  -o -iname '*.gif' -o -iname '*.mp4' -o -iname '*.jpg' -o -iname '*.webp' -o -iname '*.zip' \) )
[ -z "$bad" ] || { echo "refusing, these shouldn't be public:"; echo "$bad"; exit 1; }
# (tools/icon/*-512.png: the app icon at 512, the hand-drawn Mana Seeds of som-link/tools/icon/options.py, no ROM pixels)
left=$(find . -path ./som-dual/app/res -prune -o -path ./som-link/linkapp/res -prune -o -path ./som-dual/tools/icon/som_dual-512.png \
  -prune -o -path ./som-link/tools/icon/som_link-512.png -prune -o -type f -iname '*.png' -print)
[ -z "$left" ] || { echo "refusing, pictures outside the icons (game art?):"; echo "$left"; exit 1; }
big=$(find . -type f -size +4M)
[ -z "$big" ] || { echo "refusing, files over 4 MB:"; echo "$big"; exit 1; }
mine=$(grep -rIil --exclude=make_public_tree.sh -e 'C:\\Users' -e 'C:\\\\Users' -e 'C:/Users' -e '/mnt/c/Users' -e '/home/nihilspire' \
  -e '@gmail' . || true)
[ -z "$mine" ] || { echo "refusing, paths on this machine or personal details in:"; echo "$mine"; exit 1; }
mine=$(awk -F'\t' '($1 == "blank" || $1 == "refuse") && $2 != "" { print $2 }' "$PRIV" | grep -rIliF -f - . || true)
[ -z "$mine" ] || { echo "refusing, the private file's details in:"; echo "$mine"; exit 1; }

P=$(mktemp -d); ln -s "$OUT" "$P/sword-of-mana-dual"
(cd "$P" && zip -qr -X "$OUT-dual.zip" sword-of-mana-dual/ -x 'sword-of-mana-dual/.git/*')
(cd "$OUT" && zip -qr -X "$OUT-link.zip" som-link/)
rm -rf "$P"
for zz in "$OUT-dual.zip" "$OUT-link.zip"; do
  z=$(unzip -Z1 "$zz" | grep -iE '(^|/)(claude[^/]*\.md|\.claude)(/|$)' || true)
  [ -z "$z" ] || { echo "refusing, Claude's notes in $zz:"; echo "$z"; rm -f "$OUT-dual.zip" "$OUT-link.zip"; exit 1; }
done
echo "$OUT: $(find . -type f | wc -l) files; $OUT-dual.zip $(( $(stat -c %s "$OUT-dual.zip") / 1024 )) KB; $OUT-link.zip $(( $(stat -c %s "$OUT-link.zip") / 1024 )) KB"
