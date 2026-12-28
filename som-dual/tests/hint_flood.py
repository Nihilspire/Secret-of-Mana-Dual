#!/usr/bin/env python3
"""hint_flood.py - what the page finds the party can walk to (som-link/page/hint.js, flood) against the tables' own reckoning
(tools/re/ways), on every map as the game loads it, in every state, from every door and landing. No game running.

    python3 tests/hint_flood.py [--page DIR] [-v] [MAP ..]        (MAP hex, or 139d; all of them without one; a few seconds)
1. From each place the party can come in: the trigger squares, people, switches in walls and ways back in reach; the parts a whip post,
   a rope or a spring leads on to, and on from there; and from each of those, the way across again. The two are written apart (JavaScript on the
   page's copy of memory, Python on the maps), so a slip in one shows here.
2. Every switch that moves a bridge, a stair or a door (presses), in every state and from every region that has it, with every value of
   the flags that gives that state: the region the page thinks they are in after it is the one with the squares they stand on (one of
   them where water falls: it depends which square they struck it from).
3. The trigger squares that shut the way on as they are stepped on (states.SHUTS): the ones named there, and no others.
Needs ~/som-work/re/ways/rooms.pkl (tools/re/ways/rooms.py).
Exit 1 if anything differs. Names no text of the game's.
"""
import json, os, struct, subprocess, sys, tempfile
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools', 're', 'ways'))
from game import by_value, door_at, nm, num, pieces, records, triggers  # noqa: E402
import graph  # noqa: E402
import states  # noqa: E402

args = sys.argv[1:]
PAGE = args[args.index('--page') + 1] if '--page' in args else os.path.join(HERE, '..', '..', 'som-link', 'page')
V = '-v' in args
want = {num(a) for i, a in enumerate(args) if not a.startswith('-') and (not i or args[i - 1] != '--page')}
FOG = {0xA2, 0xA3, 0xA4, 0xA7, 0x191, 0x192, 0x193, 0x194, 0x195}         # app.js FOG_ROOMS: walked on layer 2 alone
G = graph.load()

JS = r"""
'use strict';
const fs = require('fs'), path = require('path'), [dir, page, romfile] = process.argv.slice(2);
global.window = {};
['rom.js', 'maps.js', 'hints.js', 'ways.js', 'hint.js'].forEach(f => (0, eval)(fs.readFileSync(path.join(page, f), 'utf8')));
const SOM = window.SOM, hint = new SOM.Hint(new SOM.Rom(new Uint8Array(fs.readFileSync(romfile))));
const jobs = JSON.parse(fs.readFileSync(path.join(dir, 'jobs.json'))), bin = fs.readFileSync(path.join(dir, 'maps.bin'));
const out = jobs.map(j => {
  const ram = new Uint8Array(0x20000), w16 = (a, v) => { ram[a] = v & 255; ram[a + 1] = v >> 8; };
  j.lay.forEach((l, k) => {
    w16(0xC0 + 4 * k, l.w * 16); w16(0xC2 + 4 * k, l.h * 16); w16(0xC8 + 2 * k, 0x4000 * k);
    ram.set(bin.subarray(l.at, l.at + 128 * l.h), 0x10000 + 0x4000 * k); ram.set(bin.subarray(l.walk, l.walk + 1024), 0x1B800 + 0x400 * k);
  });
  for (const f in j.flags) ram[0xCF00 + +f] = j.flags[f];
  return j.from.map(f => {
    const rs = hint.flood(j.m, ram, f[1] * 16 + 8, f[2] * 16 + 8, f[0] << 7, j.fog);
    return rs && rs.map(r => ({ cells: Object.keys(r.cells).map(Number), recs: Object.keys(r.recs).map(Number), hits: Object.keys(r.hits).map(q => hint.hits(j.m)[q].slice(0, 2)),
      back: r.back.length ? 1 : 0, links: r.links.map(l => [l.to, l.whip ? 1 : 0]) }));
  });
});
fs.writeFileSync(path.join(dir, 'out.json'), JSON.stringify(out));

// 2. the switches: truth = {map: {'state region thing state after': the regions with the squares they set it off from}}
const [truth, falls] = JSON.parse(fs.readFileSync(path.join(dir, 'truth.json'))), res = { n: 0, bad: [], turns: {} };
for (const m of Object.keys(truth).map(Number)) {
  const st = hint.states(m); if (!st) { res.bad.push([m, 'no states on the page']); continue; }
  const on = [...new Set(st[0].map(c => c[0]))], seen = {}, turns = res.turns[m] = {};      // {state: [flag values, {cell: [times it moves the map, {state after}]}]}
  let combos = [{}];
  on.forEach(f => {      // every value of the flags where there are up to three, else one for each answer the conditions can give
    const cs = st[0].filter(c => c[0] === f), says = v => cs.map(c => v >= c[1] && v <= c[2] ? 1 : 0).join('');
    const vals = [...Array(16).keys()].filter((v, i, l) => on.length <= 3 || !l.slice(0, i).some(u => says(u) === says(v)));
    combos = [].concat(...combos.map(c => vals.map(v => Object.assign({}, c, { [f]: v }))));
  });
  combos.forEach(c => {
    const flags = new Uint8Array(256); for (const f in c) flags[f] = c[f];
    const s = hint.stateOf(m, flags), regs = st[2][s] && hint.stateRegs(m, s); if (!regs) return;
    const mine = turns[s] = turns[s] || [0, {}], once = {}; mine[0]++;
    hint.presses(m, flags).forEach(q => {
      const w = q.w; if (q.state === s) return;
      if (w.cell != null) { const t = mine[1][w.cell] = mine[1][w.cell] || [0, {}]; if (!once[w.cell]) t[0]++; once[w.cell] = t[1][q.state] = 1; }
      regs.forEach((g, i) => {
        if (!(w.cell != null ? g.cells[w.cell] : w.rec != null ? g.recs[w.rec] : g.hits[w.hit])) return;
        const k = [s, i, w.cell != null ? 'c' + w.cell : w.rec != null ? 'r' + w.rec : 'h' + w.hit, q.state].join(' ');
        if (seen[k]) return;
        seen[k] = 1; res.n++;
        const got = hint.mineOf(hint.stateRegs(m, q.state), g, w), t = truth[m][k] || [];
        if ((t.length !== 1 && !falls.includes(m)) || !t.includes(got)) res.bad.push([m, 'state ' + s + ', region ' + i + ', ' + k.split(' ')[2] + ' > ' + q.state + ': region ' + got + ' on the page, ' + (t.join(' or ') || 'none') + ' by the squares']);
      });
    });
  });
}
fs.writeFileSync(path.join(dir, 'pressed.json'), JSON.stringify(res));
"""


def mine(job):
    """The tables' side: for each place the party comes in, the regions from there on: {start: (its own, {region: those a post or rope leads to})}"""
    m, v = job
    lay = graph.DB[job][0]
    regs = states.regions(m, lay, v)
    sig = [(tuple(r['cells']), tuple(r['recs']), tuple(sorted((h[0], h[1]) for h in r['hits'])), r['back']) for r in regs]
    near = {i: set() for i in range(len(regs))}
    for i, r in enumerate(regs):
        for j, whip in r['links'].items(): near[i].add((j, whip))
    out = {}
    for kind, k in G[m]['ent']:
        n, x, y = door_at(k, lay) if kind == 'door' else graph.land_at(m, k, lay)
        st = graph.start(lay, n, x, y) if lay[n][2] else None
        i = next((i for i, r in enumerate(regs) if k in r['doors' if kind == 'door' else 'lands']), None)
        if i is None: continue
        seen, todo = {i}, [i]
        while todo:
            for j, w in near[todo.pop()]:
                if j not in seen: seen.add(j); todo.append(j)
        out[(n,) + st] = (sig[i], sorted((sig[a], sorted((sig[b], w) for b, w in near[a])) for a in seen), '%s %03X' % (kind, k))
    return job, out


def theirs(m, regs):
    """The page's side in the same words: only what the tables count (posts and ropes are links there, events 0 and 1 nobody's)."""
    trig, ev = dict(triggers(m)), [r['ev'] for r in records(m)]
    sig = [(tuple(sorted(c for c in r['cells'] if trig.get(c, 0) not in states.SKIP)), tuple(sorted(q for q in r['recs'] if ev[q] > 1)), tuple(sorted(map(tuple, r['hits']))), r['back'])
           for r in regs]
    return sig[0], sorted((sig[i], sorted((sig[j], w) for j, w in r['links'])) for i, r in enumerate(regs))


def pressed():
    """{map: {'state region thing state after': [the regions, as the table lists them, with the squares they set it off from]}}"""
    import mkways
    hits, out = mkways.hits_table(), {}
    for m, st in states.table(hits)[1].items():
        if want and m not in want: continue
        at, t = {s: states.order(rs) for s, rs in st.items()}, out.setdefault(m, {})
        place = {(h[0], h[1], h[2]): i for i, h in enumerate(hits.get(m, []))}
        for a, ra in st.items():
            for ia, i in enumerate(at[a]):
                for (kind, k), sq in ra[i]['by'].items():
                    for b, rb in st.items(): t['%s %d %s%d %s' % (a, ia, kind, place[k] if kind == 'h' else k, b)] = [n for n, j in enumerate(at[b]) if rb[j]['own'] & sq]
    return out


def shutting(turns):
    """{(map, state): the cells that shut the way on}: they put the map in another state whatever the flags, somebody standing on them has less else
    in reach then than before, and without their squares the ground falls apart, with something to get to in two of the pieces."""
    out, have = {}, lambda r: {(k, str(x)) for k in ('cells', 'recs', 'hits', 'doors', 'lands') for x in r[k]}
    text = lambda v: ''.join('1' if b else '0' for b in v)
    for (m, v), (lay, tb) in graph.DB.items():
        n, cells = turns.get(str(m), {}).get(text(v), (0, {}))
        always = {int(c): t[1] for c, t in cells.items() if t[0] == n}
        if not always: continue
        after = {text(u): states.regions(m, graph.DB[(k, u)][0]) for k, u in graph.DB if k == m and any(text(u) in to for to in always.values())}
        for r in states.regions(m, lay):
            less = lambda c, q: any(have(r) - have(a) - {('cells', str(c))} for to in always[c] for a in after.get(to, ()) if q in a['sq'])
            hot = {c: [q for q in by_value(m, lay)[c] if q in r['sq']] for c in always if c in r['cells']}
            hot = {c: qs for c, qs in hot.items() if any(less(c, q) for q in qs)}
            left, full = r['sq'] - {q for qs in hot.values() for q in qs}, 0
            while hot and left:
                todo = [left.pop()]; got = set(todo)
                while todo:
                    a = todo.pop()
                    for b in ((k, a[1] + dx, a[2] + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) for k in (0, 1)):
                        if b in left: left.discard(b); got.add(b); todo.append(b)
                full += any(not got.isdisjoint(by_value(m, lay)[c]) for c in r['cells'] if c not in hot)
            if full > 1: out.setdefault((m, v), set()).update(hot)
    return out


def say(s): return 'cells %s people %s switches %s%s' % (' '.join('%02X' % c for c in s[0]) or '-', ' '.join(map(str, s[1])) or '-', ' '.join('%d,%d' % h for h in s[2]) or '-', ' back' if s[3] else '')


if __name__ == '__main__':
    todo = sorted(k for k in graph.DB if k[0] in G and (not want or k[0] in want))
    with Pool(min(6, os.cpu_count() or 1)) as p: ours = [r for r in p.imap(mine, todo, chunksize=8) if r[1]]
    with tempfile.TemporaryDirectory() as tmp:
        jobs, at = [], 0
        with open(os.path.join(tmp, 'maps.bin'), 'wb') as f:
            for (m, v), starts in ours:
                lay, ls = graph.DB[(m, v)][0], []
                for mw, mh, g, walk in lay:
                    ls.append({'w': mw, 'h': mh, 'at': at, 'walk': at + len(g)}); f.write(g + walk); at += len(g) + len(walk)
                fl = {f: next((x for x in range(16) if all((lo <= x <= hi) == b for (g, lo, hi), b in zip(pieces(m), v) if g == f)), 0) for f, lo, hi in pieces(m)}
                jobs.append({'m': m, 'flags': fl, 'fog': m in FOG and lay[0][0] == 120 or m == 0x198 and lay[0][0] == 30, 'lay': ls, 'from': sorted(starts)})
        json.dump(jobs, open(os.path.join(tmp, 'jobs.json'), 'w')); json.dump([pressed(), [m for m in G if G[m]['falls']]], open(os.path.join(tmp, 'truth.json'), 'w'))
        open(os.path.join(tmp, 'run.js'), 'w').write(JS)
        subprocess.run(['node', os.path.join(tmp, 'run.js'), tmp, os.path.abspath(PAGE), os.path.expanduser('~/som-work/rom/som.sfc')], check=True)
        got, sw = json.load(open(os.path.join(tmp, 'out.json'))), json.load(open(os.path.join(tmp, 'pressed.json')))
    n, bad = 0, {}
    for ((m, v), starts), page in zip(ours, got):
        for st, regs in zip(sorted(starts), page):
            n += 1
            own, all_, how = starts[st]
            if regs is None: bad.setdefault(m, []).append((v, st, how, 'the page finds no floor there')); continue
            o, a = theirs(m, regs)
            if o != own: bad.setdefault(m, []).append((v, st, how, 'in reach on the page: %s; in the tables: %s' % (say(o), say(own))))
            elif a != all_: bad.setdefault(m, []).append((v, st, how, 'over posts and ropes: %d parts and %d ways across on the page, %d and %d in the tables' % (
                len(a), sum(len(x[1]) for x in a), len(all_), sum(len(x[1]) for x in all_))))
    for m, l in sorted(bad.items()):
        print('FAIL %s: %d of its ways in' % (nm(m), len(l)))
        for v, st, how, what in l[:None if V else 2]: print('     from %s, layer %d (%d,%d), state %s: %s' % (how, st[0] + 1, st[1], st[2], ''.join('1' if b else '0' for b in v) or '-', what))
    print('%d maps in %d states, %d ways in looked at, %d differ on %d maps' % (len({m for m, v in todo}), len(ours), n, sum(map(len, bad.values())), len(bad)))
    for m, what in sw['bad'][:None if V else 12]: print('FAIL %s: %s' % (nm(m), what))
    print('%d switches set off, %d leave the party elsewhere than the page thinks' % (sw['n'], len(sw['bad'])))
    shut, told = shutting(sw['turns']), {k: set(c) for k, c in states.PLATES.items() if not want or k[0] in want}
    for k in sorted({k for k in set(shut) | set(told) if shut.get(k) != told.get(k)}):
        print('FAIL %s, state %s: squares %s shut the way on, states.SHUTS says %s' % (nm(k[0]), k[1], *(' '.join('%02X' % c for c in sorted(o.get(k, ()))) or '-' for o in (shut, told))))
    print('%d of them have squares that shut the way on' % len(shut))
    sys.exit(1 if bad or sw['bad'] or shut != told else 0)
