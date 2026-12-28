#!/usr/bin/env python3
"""The story hint in the sky (0.67 / Link 0.41): MAP's world with the hint's SHOW ON MAP on, flown by its green arrow alone.
At each of the story's save points whose next step is a flight away (tools/re/story_steps.py's points, their event flags put
into a flight of ours, ~/som-work/states/flammie, in the air over another part of the world):
  - the page's step is the point's, its words name the landing ("Next landing: ..."), and the pop-up says MAP shows the way;
  - the green mark is at a landing of that map (ROM, $C6:7780), and the arrow's way is the way to it from where he flies;
  - flown only by that: turned till he heads down the arrow, on till the line at the foot goes green ("Land here: ..."), B
    held: the party comes down on the map the hint named, and the hint's way from there is the one it gave in the air;
  - the Mana Fortress, which flies itself: the mark is where the game has it ($7E:0128), and held high beside it he goes in.
    python3 tests/hint_fly.py OUTDIR [--link] [--part I/N] [POINT ...]        (pictures hold game art: OUTDIR under ..\\Renders)
"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools', 're'))
import page_live_server as pls  # noqa: E402
from dualdrive import W  # noqa: E402
import contextlib, io  # noqa: E402
with contextlib.redirect_stdout(io.StringIO()):
    import hintroute as HR  # noqa: E402  (prints a line)
import hint_steps as HS  # noqa: E402

LINK = '--link' in sys.argv
PART = sys.argv[sys.argv.index('--part') + 1] if '--part' in sys.argv else '0/1'
args = [a for i, a in enumerate(sys.argv[1:]) if not a.startswith('--') and sys.argv[i] != '--part']
OUT = args[0]
os.makedirs(OUT, exist_ok=True)
PTS = json.load(open(os.path.join(W, 're', 'story_points.json')))
# point, the flight it is put into, what $E3 says of the world by then (as in the saves: 80 from the Tree Palace's seed on, the Lost
# Continent; 40 from the Grand Palace on, the Pure Land and the Fortress, and the Lost Continent is shut).
# These three are the ones in the air: over the Upper Land, the Lofty Mountains and the Pure Land
UL, LM, PL = 'try_7_The_Upper_Land_s3', 'try_13_Lofty_Mountain_pt_2_s3', 'try_15_Pure_Land_s1'
CASES = [(21, LM, 0), (23, UL, 0), (24, PL, 0), (25, UL, 0x80), (26, PL, 0x80), (27, LM, 0x40), (30, PL, 0x40)]
if args[1:]:
    CASES = [c for c in CASES if str(c[0]) in args[1:]]
CASES = CASES[int(PART.split('/')[0])::int(PART.split('/')[1])]
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)
    return ok


def wrap(v):
    return (v + 2048) % 4096 - 2048


srv = pls.Server(link=LINK)
d = srv.d


def place():
    return d.u16(0xFA) & 4095, d.u16(0xFC) & 4095, d.u16(0xF6) & 1023


def turn_to(dx, dy):
    """The d-pad for one short move toward (dx, dy): turned on the spot where he isn't heading there (0 north, more is to the
    left), else on. Let go, he hangs still."""
    want = math.atan2(-dx, -dy) / (2 * math.pi) * 1024
    off = (want - (d.u16(0xF6) & 1023) + 512) % 1024 - 512
    return 'U' if abs(off) < 30 else 'L' if off > 0 else 'R'


def world(pg):
    """The page's world, once it is where he is now (its reads come after the game's frames)."""
    w = None
    for _ in range(60):
        w = pg.evaluate('__som.world()')
        with srv.lock:
            now = place()
        if w and (w['x'], w['y']) == now[:2]:
            return w
        pg.wait_for_timeout(30)
    return w


with srv.browser([(640, 480)]) as pages:
    pg = pages[0][2]
    for n, st, e3 in CASES:
        p = PTS[n]
        fl = bytes.fromhex(p['flags'])
        step = HS.step_of(fl)
        label = 'point %d (%s), step %d' % (n, p['note'][:40], step['n'])
        srv.load_state(os.path.join(W, 'states', 'flammie', st), 10)
        with srv.lock:
            for a in range(0, 256, 32):
                d.poke(0xCF00 + a, *fl[a:a + 32])
            d.poke(0xE3, d.u8(0xE3) & 0x3F | e3)
            d.run(20)
        pg.evaluate("__somHint.forget(); __som.set('overlay', null); __som.set('tab', 'map')")
        pg.wait_for_timeout(2200 if LINK else 1300)
        pg.evaluate("__somHint.showMap(true); __somHint.reveal(); __somHint.open()")
        pg.wait_for_timeout(400)
        hs = pg.evaluate('__somHint.state()')
        lines = ' '.join(hs['lines'] or [])
        pg.screenshot(path=os.path.join(OUT, 'fly_%02d_1hint.png' % n))
        check(hs['sky'] and hs['step'] == step['n'] and hs['path'] and hs['path'][-1] in HS.goal(step, fl)[1] and not hs['shut'],
              '%s: from the sky by %s (%s)' % (label, hs['path'], hs['kinds']))
        check(lines.endswith(' ' + hs['words'] + ' MAP shows the way.') and hs['words'].startswith('Next landing: '), '%s: "%s"' % (label, lines[-60:]))
        pg.evaluate("__som.set('overlay', null)")
        pg.wait_for_timeout(500)
        w = world(pg)
        pg.screenshot(path=os.path.join(OUT, 'fly_%02d_2world.png' % n))
        g = w and w['goal']
        if not check(bool(g), '%s: MAP has the landing marked' % label):
            continue
        fort = g['map'] == 255
        with srv.lock:
            x, y, _ = place()
            f = (d.u16(0x128) & 4095, d.u16(0x12A) & 4095)
        there = ((x + g['dx']) & 4095, (y + g['dy']) & 4095)
        if fort:
            check(math.hypot(wrap(there[0] - f[0]), wrap(there[1] - f[1])) < 60, '%s: the mark at %s, the Fortress at %s' % (label, there, f))
        else:
            cx, cy = there[0] >> 8, there[1] >> 8
            rec = ((cy & 12) | cx >> 2) * 16 + (cy & 3) * 4 + (cx & 3)
            check(HR.landing_map(rec) == g['map'] == hs['path'][0], '%s: the mark in world cell %d,%d, landing %d on map %d' % (label, cx, cy, rec, HR.landing_map(rec)))
        # flown by it
        used, down, pressed, still = 0, False, 0, False
        with srv.lock:
            if fort:                                 # high up first: hold A
                d.run(150, 'A')
        while used < 6000:
            w = world(pg)
            g = w and w['goal']
            if not g:
                break
            with srv.lock:
                if fort:                             # A held, the d-pad let go beside it: within 64 of it, high, for 348 frames he lands
                    d.run(12, ('' if math.hypot(g['dx'], g['dy']) < 50 else turn_to(g['dx'], g['dy'])) + 'A')
                    down = d.u8(0x105) != 0x4B
                elif g['under'] and still:           # hanging over it, the line at the foot green: B
                    for _ in range(700):
                        d.run(1, 'B')
                        if d.u8(0x105) != 0x4B:
                            down = True
                            break
                    pressed += 1
                else:
                    near = math.hypot(g['dx'], g['dy'])
                    if g['under'] or near < 120:     # close: a short push, then let go until he hangs still
                        if not g['under']:
                            d.run(max(4, int(near / 6)), turn_to(g['dx'], g['dy']))
                        for _ in range(40):          # from full speed he glides on for a while
                            was = place()[:2]
                            d.run(8)
                            if place()[:2] == was:
                                break
                    else:
                        d.run(12, turn_to(g['dx'], g['dy']))
                    still = near < 120 or g['under']
            used += 12
            if down or pressed > 2:
                break
        pg.screenshot(path=os.path.join(OUT, 'fly_%02d_3there.png' % n))
        with srv.lock:
            d.run(420)
            m = d.u16(0xDC)
        check(down and m == hs['path'][0] and pressed < 2, '%s: flown there by the arrow (%d moves), %s on map %d (%s), B %d times' % (
            label, used // 12, 'down' if down else 'NOT down', m, w and w['line'], pressed))
        for _ in range(40):
            pg.wait_for_timeout(150)
            h2 = pg.evaluate('__somHint.state()')
            if h2['map'] == m and not h2['sky'] and not h2['wait'] and h2['path']:
                break
        pg.wait_for_timeout(1200)
        h2 = pg.evaluate('__somHint.state()')
        pg.screenshot(path=os.path.join(OUT, 'fly_%02d_4down.png' % n))
        check(h2['path'] == hs['path'] and not h2['shut'] and (h2['aim'] or h2['here']), '%s: the way on from there: %s ("%s"), an arrow at %s' % (
            label, h2['path'], h2['words'], h2['aim'] and (h2['aim']['x'], h2['aim']['y'])))
errs = srv.close()
for e in errs:
    print('ERROR', e)
    fails.append(e)
print('HINT FLY', 'FAIL: %d' % len(fails) if fails else 'PASS')
sys.exit(1 if fails else 0)
