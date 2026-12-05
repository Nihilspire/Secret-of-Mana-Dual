#!/usr/bin/env python3
"""MAP's marks that weren't there (Dual 0.28 / Link 0.21), both seen on the Retroid Pocket Duo on Dual 0.27:
  1. A gold square beside the party where a chest had been: once a dropped chest is opened and gone, the game frees its
     slot (+$00 = 0) but leaves its species ($EA) and place, and MAP still marked it. Here the chest at Lofty Mountain
     (qolcheck.py mkchest's state): MAP marks it while it's there, and not once it's gone, for 2 s of polls.
  2. A light blue square in the middle of the Mantis Ant's room: every boss's record has an event (its fall) that moves
     the party, and MAP marked it as a way off, at the boss's starting tile. Here the pit under Potos (op_pit_10-6): no
     way marked at the boss's record; and from the ROM, no map's ways from a monster's record are marked while the
     records of people whose talk moves the party are.
    python3 tests/markcheck.py OUT [--link] [--page DIR]
--page app/assets/link runs the last build's page (Dual 0.27's fails 1 and 2). OUT under ../Renders (game art)."""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from page_live_server import Server  # noqa: E402
from dualdrive import W  # noqa: E402

LINK = '--link' in sys.argv
PAGE = sys.argv[sys.argv.index('--page') + 1] if '--page' in sys.argv else None
ARGS = [a for a in sys.argv[1:] if not a.startswith('--') and a != PAGE]
OUT = ARGS[0] if ARGS else os.path.join(HERE, '..', '..', 'Renders', 'markcheck')
os.makedirs(OUT, exist_ok=True)
MODE = 'link' if LINK else 'dual'
CHEST_ST = os.path.join(W, 'states', 'qol', 'chest_lofty.st')
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + '%s: %s' % (MODE, what), flush=True)
    if not ok:
        fails.append(what)


srv = Server(link=LINK, opts={'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on'}, page=PAGE and os.path.abspath(PAGE))
d = srv.d


def frames(pg, n, btns='', each=2):
    """n frames at about real time, the page polling between."""
    for i in range(0, n, each):
        with srv.lock:
            d.run(each, btns)
        pg.wait_for_timeout(int(each * 1000 / 60))


def drawn(pg):
    return pg.evaluate("(function(){var x=__som.drawn();return {map:x.map,ways:x.mapWays||null,at:x.mapAt}})()")


try:
    with srv.browser([(640, 480)]) as pages:
        pg = pages[0][2]
        pg.evaluate("__som.set('tab', 'map'); __som.set('zoom', 0.5)")
        # ---- 1. the chest
        if not os.path.exists(CHEST_ST):
            check(False, 'chest: no state %s (python3 tests/qolcheck.py OUT mkchest)' % CHEST_ST)
        else:
            with srv.lock:
                d.load(CHEST_ST)
                srv.loads += 1
                items = d.peek(0xCC48, 12)     # room in the bag (the chest's herb "won't fit" at this save)
                d.poke(0xCC48, *[v if v == 0xFF or v >> 5 <= 2 else (v & 0x1F) | 0x40 for v in items])
            frames(pg, 150)
            with srv.lock:
                blk = d.peek(0xE000, 0x200 * 15)
            k = next((j for j in range(3, 15) if blk[j * 0x200 + 0x180] == 0xEA and blk[j * 0x200]), None)
            check(k is not None, 'chest: a dropped chest in a slot in use at the state')
            seen = [m for m in drawn(pg)['map'] if m['how'] == 'chest']
            check(any(m['k'] == k for m in seen), 'chest: MAP marks it while it is there (%s)' % seen)
            pg.screenshot(path=os.path.join(OUT, '%s chest there.png' % MODE))
            # the leader beside it, facing it, B until the lock opens; then on until the chest is gone
            start, gone = None, None
            for f in range(1200):
                with srv.lock:
                    blk = d.peek(0xE000, 0x200 * 15)
                    cb = k * 0x200
                    b = ''
                    if start is None:
                        lead = next((j for j in range(3) if blk[j * 0x200 + 0x2C] == 1), 0)
                        if f < 6:
                            x, y = (blk[cb + 2] | blk[cb + 3] << 8) + 12 + (1 if f < 3 else 0), blk[cb + 4] | blk[cb + 5] << 8
                            d.poke(0xE000 + lead * 0x200 + 2, x & 255, x >> 8, y & 255, y >> 8)
                            d.poke(0xE000 + lead * 0x200 + 0x0B, blk[cb + 0x0B])
                        b = 'L' if f < 3 else ('B' if f % 8 in (6, 7) else '')
                    d.run(1, b)
                    if start is None and d.u8(0xD0) == 1:
                        start = f
                    if start is not None and d.u8(0xE000 + cb) == 0:
                        gone = f
                if gone is not None:
                    break
                if f % 4 == 0:
                    pg.wait_for_timeout(50)
            check(start is not None and gone is not None, 'chest: opened (frame %s) and gone (frame %s)' % (start, gone))
            with srv.lock:
                left = d.peek(0xE000 + k * 0x200, 6) + d.peek(0xE180 + k * 0x200, 1)
            check(left[6] == 0xEA and (left[2] or left[4]), 'chest: its slot keeps $EA and a place once gone (the case: %s)' % bytes(left).hex())
            bad = []
            t0 = time.time()
            while time.time() - t0 < 2.5:
                frames(pg, 10)
                dm = drawn(pg)
                bad += [m for m in dm['map'] if m['how'] == 'chest' and m['k'] == k]
            check(not bad, 'chest: MAP marks no chest once it is gone, 2.5 s of polls (%d marked)' % len(bad))
            pg.screenshot(path=os.path.join(OUT, '%s chest gone.png' % MODE))
        # ---- 2. the Mantis Ant's room
        flags, m = srv.load_state('op_pit_10-6', 60)
        frames(pg, 120)
        pg.evaluate("__som.set('remap', true)")
        frames(pg, 90)
        dm = drawn(pg)
        boss = (13 * 16 + 8, 14 * 16 + 8)
        check(m == 0x104, 'boss: the Mantis Ant\'s room (map %03x)' % m)
        check(any(f['how'] in ('foe', 'still') for f in dm['map']), 'boss: the boss on MAP (%s)' % dm['map'])
        check(dm['ways'] is not None, 'boss: the page logs the ways it marks (drawn().mapWays, 0.21)')
        check(list(boss) not in (dm['ways'] or []), 'boss: no way marked at its record (%d,%d; ways %s)' % (boss + (dm['ways'],)))
        pg.screenshot(path=os.path.join(OUT, '%s mantis ant.png' % MODE))
        # ---- 3. from the ROM: every map's ways from records, as MAP takes them
        res = pg.evaluate(r"""(function () {
          var parts = [], off = 0;
          for (;;) { var b = SOM.b64(Native.rom(off, 0x40000) || ''); if (!b.length) break; parts.push(b); off += b.length; if (b.length < 0x40000) break; }
          var all = new Uint8Array(off), o = 0; parts.forEach(function (p) { all.set(p, o); o += p.length; });
          var h = new SOM.Hint(new SOM.Rom(all)), mon = 0, ppl = 0, noObj = 0;
          Object.keys(SOM.MAPS).forEach(function (m) { var ex = h.exits(+m);
            Object.keys(ex).forEach(function (t) { ex[t].forEach(function (w) {
              if (w.cell != null) return;
              if (w.obj == null) noObj++; else if (w.obj < 0x80 && w.obj !== 0x55) mon++; else ppl++; }); }); });
          return { mon: mon, ppl: ppl, noObj: noObj };
        })()""")
        check(res['noObj'] == 0, 'rom: every record way says its object (%s)' % res)
        check(res['mon'] > 0 and res['ppl'] > 0, 'rom: ways from monsters\' records (left off MAP) and from people\'s (kept): %s' % res)
finally:
    errs = srv.close()
check(not errs, 'no page errors %s' % errs[:3])
print('%d failed' % len(fails))
sys.exit(1 if fails else 0)
