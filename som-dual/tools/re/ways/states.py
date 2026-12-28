#!/usr/bin/env python3
"""states.py - the maps whose bridges, stairs and doors move (a switch in the floor or in a wall, a crystal orb, the story): what can be
walked to from where in each of their states.

    python3 tools/re/ways/states.py          the table's size (tests/hint_flood.py holds the page against it)
SOM.STATES[map] = [conditions [[flag, lowest, highest], ..], regions [[cells, records, hits, doors, back, landings, stood], ..],
                   {state: [[region, ..], [[a, b, whip], ..], [cells, SHUTS below]]}]: a state is a 0 or a 1 for each condition; a, b places
                   in its list of regions.
Where water falls (graph.current) a region is what can be walked to from somewhere, so one can lie inside another; such a map has a 1 after its states.
"""
import json
from collections import defaultdict
from game import DOWN, LIFTS, OVER, POST, SKIP, UP, across, by_value, climb, door_at, ev_writes, grips, near, nm, pieces, records, springs, triggers, TURNS
from graph import CROSS, DB, falls, land_at, load, returns, squares, stand, start, trod, walk

G = load()
# the levers of Gaia's Navel (event 1AF) do what the map's own entry has set flag 61 for; elsewhere the same square is only a wall
LEVERS = {0x11D, 0x11E, 0x123}
NOHIT = {0x6F8}
# {(map, state): the trigger squares nobody gets past in that state}: stepped on, they shut the way on. In the Ice Palace's hall the plate on
# the carpet opens the door and the two squares before it shut it again; only the switch in the right wing keeps it open (walked in the
# running game, Dec 26). The game has no others: tests/hint_flood.py looks for them on every map.
SHUTS = {(352, (True, False)): (0xC4, 0xC5)}
PLATES = dict(SHUTS)
SHUTS.update({(m, (False,)): cells for m, (cond, cells) in TURNS.items()})


def story_hit(m, e): return e not in NOHIT and (e != 0x1AF or m in LEVERS)


def struck_squares(m, lay):
    """The switches in a map's walls: [(x, y, event)] (walk byte 0 a wall, byte 2's high nibble F: $C1:D3C8)."""
    out = set()
    for mw, mh, g, at in lay:
        hot = {c: at[4 * c + 3] << 4 | at[4 * c + 2] & 15 for c in range(256) if at[4 * c] & 7 == 3 and at[4 * c + 2] >> 4 == 15} if g else {}
        hot = {c: e for c, e in hot.items() if story_hit(m, e)}
        if hot: out |= {(x, y, hot[g[y * 128 + x]]) for y in range(mh) for x in range(mw) if g[y * 128 + x] in hot}
    return sorted(out)


def struck(s, x, y):
    """Whether the switch in the wall at (x, y) can be struck from these squares: two off, or the third straight below."""
    return near(s, 0, x, y, 2) or (0, x, y + 3) in s or (1, x, y + 3) in s


def back_squares(lay):
    """The squares that send the party back the way they came (walk byte 1 bit 4)."""
    out = []
    for n in (0, 1):
        mw, mh, g, at = lay[n]
        hot = {c for c in range(256) if at[4 * c + 1] & 0x10} if g else ()
        if hot: out += [(n, x, y) for y in range(mh) for x in range(mw) if g[y * 128 + x] in hot]
    return out


def regions(m, lay, v=()):
    """One state's (v's) regions: [dict(stands, sq, own, cells, recs, hits, back, doors, lands, links)]: wherever the party can be on this map, by
    the doors and with the switches moved behind them. own: the squares they can be on and have all of it in reach, and no more: every one
    of it, but where water falls. Somebody at the top of a waterfall has its foot in reach, somebody at its foot not the top."""
    trig, where, backs, hits, regs, at = dict(triggers(m)), by_value(m, lay), back_squares(lay), struck_squares(m, lay), [], defaultdict(list)
    down1, stop = falls(lay), {q for c in SHUTS.get((m, v), ()) for q in where[c]}
    for p in G[m]['stands']:
        for k in p: at[k[:3]].append(k)

    def add(n, x, y):
        for k in {stand(lay, *k) for k in at.get((n, x, y), ())} - {None}:
            if k[:3] not in stop and not any(k in r['top'] for r in regs):
                a = walk(lay, [k], stop, m in OVER)
                for r in regs: assert down1 or a.isdisjoint(r['top']), 'one-way ground on %s' % nm(m)
                top = returns(lay, a, k, m in OVER) if down1 else {q for q in a if q[:3] not in stop}
                regs.append({'top': top, 'own': squares(a if stop else top), 'sq': squares(a)})
    door, land = {}, {}
    for kind, k in G[m]['ent']:
        n, x, y = door_at(k, lay) if kind == 'door' else land_at(m, k, lay)
        st = start(lay, n, x, y) if lay[n][2] else None
        if st and (n,) + st in at:
            (door if kind == 'door' else land)[k] = (n,) + st
            add(n, *st)
    for qs in where.values():
        for n, x, y in qs:
            for dx, dy in CROSS: add(n, x + dx, y + dy)
    for r in records(m):
        for n in (0, 1):
            for dx, dy in CROSS + ((0, 2),): add(n, r['x'] + dx, r['y'] + dy)
    for x, y, e in hits:
        for n in (0, 1):
            for dx, dy in CROSS[1:]: add(n, x + dx, y + dy)
    leap = [((n,) + a, (n,) + b) for a, b in springs(m) for n in (0, 1)]
    for a, b in leap:
        if a in at:
            for dx, dy in CROSS: add(b[0], b[1] + dx, b[2] + dy)
    for r in regs:
        s = r['sq']; on = trod(lay, s)
        r['cells'] = sorted(c for c in where if trig[c] not in SKIP and not on.isdisjoint(where[c]))
        r['recs'] = sorted(q['r'] for q in records(m) if q['ev'] > 1 and near(s, 0, q['x'], q['y'], 3))
        r['hits'] = [h for h in hits if struck(s, h[0], h[1])]
        r['back'] = int(any(q in s for q in backs))
        r['doors'] = sorted(k for k, q in door.items() if q in r['own'])
        r['lands'] = sorted(k for k, q in land.items() if q in r['own'])
        r['links'], r['stood'] = {}, []
        # the squares the party can set each thing off from: they stand there still once a switch has moved the map
        r['by'] = {('c', c): {(k, x, y) for n, x, y in where[c] for k in (0, 1) if (k, x, y) in s} for c in r['cells']}
        r['by'].update({('r', i): {q for q in s if abs(q[1] - p['x']) + abs(q[2] - p['y']) <= 3} for i in r['recs'] for p in [records(m)[i]]})
        r['by'].update({('h', h): {q for q in s if abs(q[1] - h[0]) + abs(q[2] - h[1]) <= 2 or (q[1], q[2]) == (h[0], h[1] + 3)} for h in r['hits']})

    def join(pi, pj, whip, back=True):
        for i in pi:
            for j in pj:
                for a, b in ((i, j), (j, i)) if back else ((i, j),):
                    if a != b and regs[a]['links'].get(b) != 0: regs[a]['links'][b] = whip
    beside = lambda q, l='sq': [i for i, r in enumerate(regs) if any((q[0], q[1] + dx, q[2] + dy) in r[l] for dx, dy in CROSS)]
    spot = lambda word: {q: beside(q) for c, x in trig.items() if x == word for q in where.get(c, [])}
    posts, up, down = spot(POST), spot(UP), spot(DOWN)
    for q, pi in posts.items():
        o = across(q, posts)
        if o and grips(lay, q, o): join(pi, posts[o], 1, False)
    for a, b in leap: join([i for i, r in enumerate(regs) if a in r['sq']], beside(b, 'own')[:1], 0, False)
    for c, (x, y) in LIFTS.get(m, {}).items():
        join([i for i, r in enumerate(regs) if c in r['cells']], [i for i, r in enumerate(regs) if (0, x, y) in r['own'] or (1, x, y) in r['own']][:1], 0, False)
    for q, pi in up.items():
        o = climb(q, down, -1, lay[q[0]][1])
        if o: join(pi, down[o], 0)
    return regs


def key(r): return r['cells'], r['recs'], r['hits'], r['doors'], r['back'], r['lands'], r['stood']


def order(regs):
    """The regions as the table lists them, whatever order they were found in: [place in regs]."""
    return sorted(range(len(regs)), key=lambda i: (key(regs[i]), i))


def shape(regs):
    """A state as the table has it."""
    o = order(regs); new = {i: k for k, i in enumerate(o)}
    both = {(new[i], new[j]): whip for i in range(len(regs)) for j, whip in regs[i]['links'].items()}
    links = sorted([i, j, whip] if both.get((j, i)) == whip else [i, j, whip + 2] for (i, j), whip in both.items() if i < j or both.get((j, i)) != whip)
    return [key(regs[i]) for i in o], links


def nested(st):
    """Whether regions of a map's states lie inside one another: water falls there."""
    return any(r['own'] != r['sq'] for rs in st.values() for r in rs)


def stand_by(m, st, hx):
    """A door that slides open as somebody steps up to it: its trigger squares go into the walls beside it, so in the new state they are
    in nobody's reach. Such a region says which of them the party set off standing on its squares ('stood'). So do the regions of a map
    where water falls, of the switches in the walls that are gone once struck (hx: their places in SOM.HITS)."""
    conds, trig = pieces(m), dict(triggers(m))
    for a, ra in st.items():
        for (kind, k), sq in ((what, sq) for r in ra for what, sq in r['by'].items()):
            if not (kind == 'c' and trig[k] < 0x800 or kind == 'h' and nested(st)): continue
            moved, c = ev_writes(trig[k] if kind == 'c' else k[2]), k if kind == 'c' else hx[k]
            for b, rb in st.items():
                if b == a or any(a[i] != b[i] and f[0] not in moved for i, f in enumerate(conds)): continue
                for q in rb:
                    if k not in q['cells' if kind == 'c' else 'hits'] and c not in q['stood'] and not sq.isdisjoint(q['own']): q['stood'] = sorted(q['stood'] + [c])


def table(hits):
    """{map: [conditions, regions, states]}, for the maps whose states differ; hits: {map: [[x, y, event, part]]} (SOM.HITS)."""
    by_map, out, full = defaultdict(list), {}, {}
    for (m, v), (lay, tb) in DB.items():
        if m in G and pieces(m): by_map[m].append((v, lay))
    for m, vs in sorted(by_map.items()):
        if len(vs) < 2: continue
        st = {''.join('1' if b else '0' for b in v): regions(m, lay, v) for v, lay in vs}
        hx = {(h[0], h[1], h[2]): i for i, h in enumerate(hits.get(m, []))}
        stand_by(m, st, hx)
        sh = {k: shape(r) for k, r in st.items()}
        if len({json.dumps(s) for s in sh.values()}) < 2: continue
        rows, idx, states = [], {}, {}
        for k in sorted(sh):
            regs, links = sh[k]
            ids = []
            for cells, recs, hs, doors, back, lands, stood in regs:
                row = [cells, recs, [hx[h] for h in hs], doors] + ([back, lands, stood] if stood else [back, lands] if lands else [1] if back else [])
                j = json.dumps(row)
                if j not in idx: idx[j] = len(rows); rows.append(row)
                ids.append(idx[j])
            shut = SHUTS.get((m, tuple(c == '1' for c in k)))
            states[k] = [ids, links, list(shut)] if shut else [ids, links] if links else [ids]
        out[m] = [[list(c) for c in pieces(m)], rows, states] + ([1] if nested(st) else [])
        full[m] = st
    return out, full


if __name__ == '__main__':
    import mkways
    out, full = table(mkways.hits_table())
    print('%d maps, %d bytes' % (len(out), len(json.dumps(out, separators=(',', ':')))))
