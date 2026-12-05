#!/usr/bin/env python3
"""The map names in som-link/page/maps.js, to and from a list you can edit: "Map names.csv" in the project folder.

  py som-link/tools/mapnames.py apply  ["Map names.csv"]   the list's "name" column -> maps.js (prints what changed)
  py som-link/tools/mapnames.py check  ["Map names.csv"]   only the checks, nothing written
  py som-link/tools/mapnames.py export ["Map names.csv"]   maps.js -> the list (its other columns kept by id)

A name is "Place-part". The page splits it at the first dash: maps with the same place are one place to the page (MAP's
names for the ways out, LIVES HERE, the hint's "Next:"), so spell a place the same way on every map. The header shows
"Place: part" on one line where it fits beside the gold, else the two on two lines. som-dual/tests/mapwidths.py (WSL)
measures the list's names in the game's font and fills in its "header shows", "width" and "one line" columns.
Letters, digits, spaces and . , / ' : - % ! & ? only: the page's font has no other signs.
A Link page change: bump and build both apps after applying (som-link/CLAUDE.md, som-dual/CLAUDE.md)."""
import csv, io, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(HERE, '..', '..'))
MAPS_JS = os.path.join(PROJ, 'som-link', 'page', 'maps.js')
LIST = os.path.join(PROJ, 'Map names.csv')
COLS = ['id', 'old name', 'name (edit this)', 'header shows', 'width', 'one line', 'note']
OK = re.compile(r"^[A-Za-z0-9 .,/':%!&?-]+$")

HEAD = '''/* maps.js - names for the game's maps (the map number at $7E:00DC). The game names only 33 places, for Flammie's map
 * (rom.js names().places); these finer names began as RetroAchievements' code notes for this game ("Ram Addresses.txt" in
 * the project folder), shortened to fit the page's header. "Place-part": the page splits a name at its first dash, and
 * maps with the same place are one place to it. Edit "Map names.csv" in the project folder, then
 * som-link/tools/mapnames.py apply writes this file.
 */
(function () {
  'use strict';
  window.SOM = window.SOM || {};
  window.SOM.MAPS = {
'''
TAIL = '''  };
})();
'''


def read_js():
    return {int(k, 16): v for k, v in re.findall(r'0x([0-9a-fA-F]+):\s*"([^"]*)"', open(MAPS_JS, encoding='utf-8').read())}


def read_list(path):
    raw = open(path, 'rb').read()
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        text = raw.decode('cp1252')            # Excel's "CSV" (not "CSV UTF-8") save
    first = text.split('\n', 1)[0]
    delim = ';' if first.count(';') > first.count(',') else ','   # Excel in some regions saves with ;
    rows = list(csv.reader(io.StringIO(text), delimiter=delim))
    head = [h.strip().lower() for h in rows[0]]

    def col(name):
        for i, h in enumerate(head):
            if h.startswith(name):
                return i
        sys.exit('%s: no "%s" column' % (path, name))
    out = []
    for n, r in enumerate(rows[1:], 2):
        if not any(c.strip() for c in r):
            continue
        r = r + [''] * (len(head) - len(r))
        out.append((n, r[col('id')].strip(), r[col('name')].strip(), r, head))
    return out


def check(path):
    known = read_js()
    names, bad, seen = {}, [], set()
    for n, sid, name, _, _ in read_list(path):
        m = re.match(r'^(?:0x)?([0-9a-fA-F]{1,3})$', sid)
        if not m:
            bad.append('line %d: id "%s" is not a map number like 0x0a6' % (n, sid))
            continue
        mid = int(m.group(1), 16)
        if mid in seen:
            bad.append('line %d: map 0x%03x is in the list twice' % (n, mid))
        seen.add(mid)
        if mid not in known:
            bad.append('line %d: map 0x%03x is not in maps.js (the list can rename maps, not add them)' % (n, mid))
        if not name:
            bad.append('line %d: map 0x%03x has no name' % (n, mid))
        elif not OK.match(name):
            bad.append('line %d: "%s" has a sign the page can\'t draw (%s)' % (
                n, name, ' '.join(sorted(set(c for c in name if not OK.match(c))))))
        elif name.startswith('-') or name.endswith('-') or ': ' in name:
            bad.append('line %d: "%s": write "Place-part" (one dash; the page adds the colon)' % (n, name))
        names[mid] = name
    for mid in sorted(set(known) - seen):
        bad.append('map 0x%03x (%s) is missing from the list: it keeps its name' % (mid, known[mid]))
    return known, names, bad


def apply(path, write=True):
    known, names, bad = check(path)
    for b in bad:
        print('!', b)
    if any(not b.startswith('map 0x') for b in bad):
        sys.exit('nothing written: fix the lines above')
    new = dict(known)
    new.update(names)
    changed = [(mid, known[mid], new[mid]) for mid in sorted(new) if known[mid] != new[mid]]
    for mid, a, b in changed:
        print('0x%03x  %s  ->  %s' % (mid, a, b))
    places = {}
    for mid, s in new.items():
        places.setdefault(s.split('-')[0], []).append(mid)
    lone = sorted(p for p, ids in places.items() if len(ids) == 1 and '-' in new[ids[0]])
    if lone:
        print('places with one map (a spelling apart from the rest?):', ', '.join(lone))
    print('%d changed, %d places' % (len(changed), len(places)))
    if write and changed:
        body = ',\n'.join('    0x%03x: "%s"' % (mid, new[mid]) for mid in sorted(new))
        with open(MAPS_JS, 'w', encoding='utf-8', newline='\n') as f:
            f.write(HEAD + body + '\n' + TAIL)
        print('wrote', MAPS_JS)


def export(path):
    known = read_js()
    keep = {}
    if os.path.exists(path):
        for _, sid, _, r, head in read_list(path):
            m = re.match(r'^(?:0x)?([0-9a-fA-F]{1,3})$', sid)
            if m:
                keep[int(m.group(1), 16)] = dict(zip(head, r))
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(COLS)
        for mid in sorted(known):
            k = keep.get(mid, {})
            old = k.get('old name', '') or known[mid]
            same = k.get('name (edit this)', '') == known[mid]
            w.writerow(['0x%03x' % mid, old, known[mid]] + [k.get(c, '') if same else '' for c in COLS[3:6]]
                       + [k.get('note', '')])
    print('wrote', path, len(known), 'maps')


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else ''
    path = sys.argv[2] if len(sys.argv) > 2 else LIST
    if what == 'apply':
        apply(path)
    elif what == 'check':
        apply(path, write=False)
    elif what == 'export':
        export(path)
    else:
        sys.exit(__doc__)
