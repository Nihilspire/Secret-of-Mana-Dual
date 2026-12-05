#!/usr/bin/env python3
"""MISS on the page (Dual 0.21 / Link 0.17; the user, on Dual 0.20: "Let's also work on a visual for when you miss").
The boy swings at monsters at Lofty Mountain in real time (60 frames a second) while two pages watch at the Duo's lower
screen, one on PARTY (the fight card) and one on MAP. The core's own misses (the driver's `misses`, which
tests/misscheck.py holds against the game's hit roll) are the truth:
  1. the page's misses: in the Dual's mode it takes the core's (N.misses), so nearly all reach it; in the Link's it reads
     the monsters' dodge (+$011 $8C-$8F) itself, so it catches what its reads see; either way none the core didn't have;
  2. MISS is drawn on the fight card and over the monster on MAP while it shows, never on another monster;
  3. the Link reads the fight's monsters at every poll and asks RetroArch to poll them hot (N.setHot).
Modes: dual (N.misses), link (every read fresh), ra (the Link as RetroArch.java answers: a round late, hot blocks every
66 ms, the rest every 300 ms; page_live_server /memra), java (Dec 4: through the Link app's own RetroArch.java against
the stand-in RetroArch over UDP, page_live_server java=True). Default: all four.
    python3 tests/misspage.py [dual|link|ra|java ...] [--frames N]
"""
import os, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from page_live_server import Server  # noqa: E402

args = sys.argv[1:]
FR = int(args[args.index('--frames') + 1]) if '--frames' in args else 1500
MODES = [m for m in args if m in ('dual', 'link', 'ra', 'java')] or ['dual', 'link', 'ra', 'java']
ST = '13_Lofty_Mountain_pt_2_s3'
SEEDS = [1, 2, 3, 5]             # starts that meet monsters (0 meets none in 2400 frames)
STEP = 4                         # frames the bot runs at a time
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def s16(v):
    return v - 0x10000 if v > 0x7FFF else v


def bot(srv, seed, stop, log):
    """Plays FR frames from the state at 60 a second, swinging at the nearest monster; logs (wall time, frame) and the core's
    misses (seq, k, sp, wall time it happened)."""
    # the core's events before this start (its ring goes on over a load), so neither side counts the last start's
    with srv.lock:
        ev0 = srv.d.cmd('misses 100000', True).split()
    log['seq0'] = int(ev0[0].split(',')[0]) if ev0 else 0
    srv.load_state(ST, 30 + 37 * seed)
    plan, stuck, lastd, seen = [], 0, None, set()
    t0 = time.time()
    log['t0'] = t0
    f = 0
    while f < FR and not stop.is_set():
        with srv.lock:
            blk = srv.d.peek(0xE000, 0x200 * 15)
        lead = next((k for k in range(3) if blk[k * 0x200 + 0x2C] == 1), 0)
        lo = lead * 0x200
        lx, ly = s16(blk[lo + 0x20] | blk[lo + 0x21] << 8), s16(blk[lo + 0x22] | blk[lo + 0x23] << 8)
        best = None
        for k in range(3, 15):
            o = k * 0x200
            sp, hp, mx = blk[o + 0x180], blk[o + 0x182] | blk[o + 0x183] << 8, blk[o + 0x184] | blk[o + 0x185] << 8
            if sp >= 0x80 or not mx or mx > 30000 or hp > mx or not hp:
                continue
            x, y = s16(blk[o + 0x20] | blk[o + 0x21] << 8), s16(blk[o + 0x22] | blk[o + 0x23] << 8)
            if -16 <= x < 272 and -16 <= y < 240:
                dd = abs(x - lx) + abs(y - ly)
                if not best or dd < best[0]:
                    best = (dd, k, x - lx, y - ly)
        key = best and best[0]
        stuck = stuck + 1 if key and key == lastd else 0
        lastd = key
        if plan:
            b = plan.pop(0)
        elif stuck > 10:
            plan = [['U', 'D', 'L', 'R'][(f // 41 + seed) % 4]] * 8
            b = plan.pop(0); stuck = 0
        elif best:
            dd, k, dx, dy = best
            face = ('L' if dx < 0 else 'R') if abs(dx) > abs(dy) else ('U' if dy < 0 else 'D')
            if abs(dx) < 26 and abs(dy) < 26:
                plan = [face, 'B'] + [''] * 10
                b = plan.pop(0)
            else:
                b = face
        else:
            b = 'RD'[(f // 90) % 2]
        with srv.lock:
            if b == 'B':
                srv.d.run(2, 'B'); srv.d.run(STEP - 2)
            else:
                srv.d.run(STEP, b)
            ev = srv.d.cmd('misses 240', True).split()     # 240: the start's own frames before the first step too
        f += STEP
        now = time.time()
        log['frames'].append((now, f))
        for t in ev:
            seq, k, sp, ago = (int(x) for x in t.split(','))
            if seq not in seen and seq > log['seq0']:
                seen.add(seq)
                log['core'].append((seq, k, sp, now - ago / 60.0))
        # 60 frames a second, as the device runs it
        lag = t0 + f / 60.0 - time.time()
        if lag > 0:
            time.sleep(lag)
    log['done'] = True


def run_mode(mode):
    print('--- %s' % mode, flush=True)
    # java: the page's calls go to RetroArch.java (its JAVA_MOCK keeps the hot set in window.__hot as the others do)
    srv = Server(link=mode != 'dual', java=mode == 'java', opts={'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on'})
    if mode == 'ra':
        srv.mock = srv.mock.replace("get('/mem?s='", "get('/memra?s='").replace(
            "setHot: function(){}", "setHot: function(s){ window.__hot = s; get('/hot?s=' + encodeURIComponent(s)); }")
        assert '/memra' in srv.mock and '/hot?s=' in srv.mock
    elif mode == 'link':
        srv.mock = srv.mock.replace("setHot: function(){}", "setHot: function(s){ window.__hot = s; }")
    tot = {'core': 0, 'page': 0, 'caught': 0, 'extra': 0, 'card': 0, 'map': 0, 'wrong': 0, 'oncard': 0, 'onmap': 0, 'hot': 0, 'fightPolls': 0, 'mpage': 0}
    with srv.browser([(640, 480), (640, 480)]) as pages:
        party, mp = pages[0][2], pages[1][2]
        party.evaluate("__som.set('tab', 'party')")
        mp.evaluate("__som.set('tab', 'map'); __som.set('zoom', 1)")
        for seed in SEEDS:
            log = {'frames': [], 'core': [], 'done': False}
            stop = threading.Event()
            th = threading.Thread(target=bot, args=(srv, seed, stop, log), daemon=True)
            th.start()
            # (k, sp, wall time) as each page has them: each page reads and finds them on its own (in the Link's modes at
            # its own moments), so each page's MISS is held against its own
            pev = {'card': [], 'map': []}
            drawn = {'card': [], 'map': []}
            last = {'card': {}, 'map': {}}
            seqs = {'card': set(), 'map': set()}
            try:
                while not log['done']:
                    for pg, where in ((party, 'card'), (mp, 'map')):
                        r = pg.evaluate("[Date.now(), __som.misses(), __som.drawn().miss, (Date.now() <= __som.fight.until ? __som.fight.list : []).map(function (f) { return [f.k, f.sp]; }), "
                                        "__som.drawn().map.map(function (f) { return [f.k, f.sp]; })]")
                        now_ms, ms, dm, card, onmap = r
                        for k, m in ms['at'].items():
                            at = (now_ms - m['ago']) / 1000.0
                            key = (int(k), m['sp'])
                            if m.get('seq') is not None:     # the Dual's: the core's own event, by its number
                                if m['seq'] not in seqs[where]:
                                    seqs[where].add(m['seq'])
                                    pev[where].append((int(k), m['sp'], at, m['seq']))
                            elif key not in last[where] or abs(last[where][key] - at) > 0.25:
                                last[where][key] = at
                                pev[where].append((int(k), m['sp'], at, None))
                        if where == 'card':
                            if mode != 'dual' and card:
                                tot['fightPolls'] += 1
                                hot = pg.evaluate('window.__hot || ""')
                                ks = {'%x' % (0xE000 + 0x200 * k) for k, sp in card}
                                tot['hot'] += ks <= set(hot.split(','))
                        # by the page that drew it (MAP's page draws the fight card's rows too): each against its own misses
                        for e in dm:
                            drawn[where].append((e['k'], e['sp'], now_ms / 1000.0,
                                                 [tuple(c) for c in (onmap if e['where'] == 'map' else card)], e['where']))
                    party.wait_for_timeout(60)
            finally:
                stop.set(); th.join(5)
            time.sleep(0.3)
            # each page keeps its last misses over a load onto the same map (shown for 1 s, then only remembered): the
            # Dual's by the core's number, the Link's by time, those from before this start aren't this start's
            def ours(p):
                return p[3] > log.get('seq0', 0) if p[3] is not None else p[2] >= log.get('t0', 0)
            pev_all, pev = pev, {w: [p for p in pev[w] if ours(p)] for w in pev}
            core = log['core']
            if mode != 'dual':                              # the Link's pages can't read during the start's own frames
                core = [c for c in core if c[3] >= log.get('t0', 0)]
            page_ev = pev['card']
            # 1. caught (by the PARTY page): a page miss on that monster from 0.1 s before the core's to 0.8 s after (the
            # Link reads a round late); not the core's: either page's with no core miss so near
            # (the Dual's by the core's own numbers: the times are estimates from frames ago, and the game can fall behind
            # real time under load)
            def same(c, p):
                if p[3] is not None:
                    return c[0] == p[3]
                return c[1] == p[0] and c[2] == p[1] and -0.1 <= p[2] - c[3] <= 0.8
            caught = [c for c in core if any(same(c, p) for p in page_ev)]
            extra = [p for p in page_ev + pev['map'] if not any(same(c, p) for c in core)]
            # 2. drawn: each MISS drawn was for that page's miss showing then (1 s; from 0.1 s before, as a miss's time is
            # worked out from how long ago the page says it was, and a page's reads are each at their own moment)
            def showing(d, p):
                return p[0] == d[0] and p[1] == d[1] and -0.1 <= d[2] - p[2] <= 1.2
            wrong = [d for w in ('card', 'map') for d in drawn[w] if not any(showing(d, p) for p in pev_all[w])]
            on_card = [p for p in page_ev if any(showing(d, p) for d in drawn['card'] if d[4] in ('card', 'boss'))]
            on_map = [p for p in pev['map'] if any(showing(d, p) for d in drawn['map'] if d[4] == 'map')]
            print('start %d: %d frames in %.1f s; core misses %d, the page has %d (caught %d, not the core\'s %d); drawn on the card %d, '
                  'on MAP %d; drawn for no miss %d' % (seed, log['frames'][-1][1] if log['frames'] else 0,
                                                       (log['frames'][-1][0] - log['frames'][0][0]) if log['frames'] else 0,
                                                       len(core), len(page_ev), len(caught), len(extra), len(on_card), len(on_map), len(wrong)), flush=True)
            if extra:
                print('   not the core\'s: %s' % extra[:6])
            if wrong:
                print('   drawn for no miss: %s; the page\'s: %s' % (wrong[:3], {w: pev[w][-6:] for w in pev}))
            tot['core'] += len(core); tot['page'] += len(page_ev); tot['caught'] += len(caught); tot['extra'] += len(extra)
            tot['wrong'] += len(wrong); tot['oncard'] += len(on_card); tot['onmap'] += len(on_map); tot['mpage'] += len(pev['map'])
    errs = srv.close()
    pct = 100.0 * tot['caught'] / max(1, tot['core'])
    check(tot['core'] >= 6, '%s: enough misses to judge (%d)' % (mode, tot['core']))
    need = 90 if mode == 'dual' else 60
    check(pct >= need, '%s: 1. the page has %d of the core\'s %d misses (%.0f%%; at least %d%%)' % (mode, tot['caught'], tot['core'], pct, need))
    check(tot['extra'] <= max(1, (tot['page'] + tot['mpage']) // 20), '%s: 1. misses the core didn\'t have: %d of %d' % (mode, tot['extra'], tot['page'] + tot['mpage']))
    check(tot['wrong'] == 0, '%s: 2. MISS drawn only for a miss showing (%d not)' % (mode, tot['wrong']))
    check(tot['oncard'] >= 0.6 * max(1, tot['page']), '%s: 2. drawn on the fight card: %d of %d' % (mode, tot['oncard'], tot['page']))
    check(tot['onmap'] >= 0.6 * max(1, tot['mpage']), '%s: 2. drawn on MAP: %d of %d' % (mode, tot['onmap'], tot['mpage']))
    if mode != 'dual':
        check(tot['fightPolls'] > 0 and tot['hot'] >= 0.9 * tot['fightPolls'], '%s: 3. the fight\'s monsters polled hot: %d of %d samples'
              % (mode, tot['hot'], tot['fightPolls']))
    check(not errs, '%s: no page errors %s' % (mode, errs[:3]))


for m in MODES:
    run_mode(m)
print('MISSPAGE', 'FAIL: %d' % len(fails) if fails else 'PASS')
sys.exit(1 if fails else 0)
