#!/usr/bin/env python3
"""mkways.py - writes som-link/page/ways.js: which ways off a map can be walked to from where, for the story hint (hint.js).

    python3 tools/re/ways/rooms.py                 once: the maps as the game loads them (a driver and a few minutes)
    python3 tools/re/ways/mkways.py [--check]      ways.js again; with --check only whether it is what this would write (exit 1 if not)
What each table holds: ways_head.txt, which ways.js starts with. Our own numbers, nothing from the game.
"""
import json, os, sys, textwrap
from game import HERE, LIFTS, OVER, PAGE, SKIP, by_value, entry, near, nm, records, triggers
from graph import DB, load, trod

G = load()
OUT = os.path.join(PAGE, 'ways.js')


def table(m):
    """A map's parts as ways.js has them, {part of the graph: its place in the table}, and whether the map is one whole."""
    g, parts = G[m], []
    for i in range(g['n']):
        of = lambda kind: sorted(k for (kd, k), p in g['ent'].items() if p == i and kd == kind)
        cells = sorted(k for kind, k, x, ds in g['ways'].get(i, []) if kind == 'cell' and x not in SKIP)
        recs = sorted(k for kind, k, x, ds in g['ways'].get(i, []) if kind == 'rec' and x > 1)
        ropes = sorted(b for a, b in g['ropes'] if a == i)
        links = sorted({b for a, b in g['links'] if a == i} - set(ropes))
        parts.append([of('door'), cells, recs, links, of('land'), ropes])
    # only what a door, a landing or a post leads into: the rest is other houses of a shared layout, or nothing
    keep = {i for i, p in enumerate(parts) if p[0] or p[4]}
    while True:
        more = {j for i in keep for j in parts[i][3] + parts[i][5]} - keep
        if not more: break
        keep |= more
    new = {i: k for k, i in enumerate(sorted(keep))}
    out = [[p[0], p[1], p[2], [new[j] for j in p[3] if j in new], p[4], [new[j] for j in p[5] if j in new]] for p in (parts[i] for i in sorted(keep))]
    cells = sorted(v for v, x in triggers(m) if x < 0xC00 and x not in SKIP)
    recs = sorted(r['r'] for r in records(m) if 1 < r['ev'] < 0x800)
    return out, new, len(out) == 1 and out[0][1] == cells and out[0][2] == recs


_tables = {}


def tables():
    if not _tables: _tables.update({m: table(m) for m in sorted(G)})
    return _tables


def hits_table():
    """{map: [[x, y, event, part, ..]]}: the parts it can be struck from (more than one only where water falls)."""
    from states import struck, struck_squares
    out = {}
    for (m, v), (lay, tb) in DB.items():
        for h in struck_squares(m, lay): out.setdefault(m, set()).add(h)
    where = lambda m, x, y: [k for i, k in tables()[m][1].items() if struck(G[m]['sq'][i], x, y)] if m in G else []
    return {m: [[x, y, e] + (where(m, x, y) or [0]) for x, y, e in sorted(hs)] for m, hs in sorted(out.items())}


def backs():
    """{map: [parts]}"""
    from states import back_squares
    out = {}
    for (m, v), (lay, tb) in DB.items():
        sq = back_squares(lay) if m in G else []
        for i, k in tables()[m][1].items() if sq else ():
            if any(q in G[m]['sq'][i] for q in sq): out.setdefault(m, set()).add(k)
    return {m: sorted(s) for m, s in sorted(out.items())}


def dead():
    """{map: [[x, y]]}: trigger squares the party walks past or over on the other layer, where they do nothing, with none beside them that does:
    the light beside each Mana Seed. MAP would mark them as a way out."""
    out = {}
    for (m, v), (lay, tb) in DB.items():
        if m not in G: continue
        sq = set().union(*[G[m]['sq'][i] for i in tables()[m][1]]) if tables()[m][1] else set()
        on = trod(lay, sq)
        for c, qs in by_value(m, lay).items():
            if dict(triggers(m))[c] in SKIP: continue
            live = [q for q in qs if q in on]
            for n, x, y in qs:
                if (n, x, y) in on or not near(sq, n, x, y, 2): continue
                if live and not any(abs(q[1] - x) + abs(q[2] - y) <= 2 for q in live): out.setdefault(m, set()).add((x, y))
    return {m: sorted(map(list, s)) for m, s in sorted(out.items())}


def text():
    import states
    js = lambda o: json.dumps(o, separators=(',', ':'))
    rows = lambda o: ',\n'.join('    %d: %s' % (m, js(t)) for m, t in o.items())
    folded = lambda o: '\n'.join('    ' + l for l in textwrap.wrap(', '.join('%d: %s' % (m, js(b)) for m, b in o.items()), 120))
    ways = {m: t for m, (t, new, whole) in tables().items() if t and not whole}
    hits = hits_table()
    st, full = states.table(hits)
    srow = ',\n'.join('    %d: [%s]' % (m, ',\n      '.join(map(js, t))) for m, t in st.items())
    b, dd = backs(), dead()
    print('%d maps in parts; switches in the walls of %d; ways back on %d; %d with states; dead trigger squares on %d' % (len(ways), len(hits), len(b), len(st), len(dd)))
    print('in no part a door leads to:')
    for m, t in ways.items():
        cells = {v for v, x in triggers(m) if x < 0xC00 and x not in SKIP} - {c for p in t for c in p[1]}
        recs = {r['r'] for r in records(m) if 1 < r['ev'] < 0x800} - {r for p in t for r in p[2]}
        if cells or recs: print('   %s%s%s' % (nm(m), ' cells ' + ' '.join('%02X' % c for c in sorted(cells)) if cells else '', ' people ' + ' '.join(map(str, sorted(recs))) if recs else ''))
    head = open(os.path.join(HERE, 'ways_head.txt'), encoding='utf-8').read()
    return head + ''.join('  window.SOM.%s = {\n%s\n  };\n' % (k, v) for k, v in (('WAYS', rows(ways)), ('HITS', rows(hits)), ('BACKS', folded(b)), ('DEAD', folded(dd)), ('OVER', folded({m: 1 for m in sorted(OVER)})), ('LIFTS', folded({m: [[c, x, y] for c, (x, y) in sorted(l.items())] for m, l in sorted(LIFTS.items())})), ('STATES', srow))) + '})();\n'


if __name__ == '__main__':
    body = text()
    if '--check' in sys.argv:
        same = open(OUT, encoding='utf-8', newline='').read() == body
        print('ways.js is', 'as this writes it' if same else 'NOT what this would write'); sys.exit(0 if same else 1)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f: f.write(body)
    print('wrote', len(body), 'bytes')
