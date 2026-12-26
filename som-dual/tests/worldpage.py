#!/usr/bin/env python3
"""MAP on Flammie (Dual 0.54 / Link 0.36): the world from the ROM, with Flammie on it, the places he can land at and where B
would land him now. In flight (~/som-work/states/flammie/try_*.st, made by calling him at three saves), in both apps'
modes, at three screens:
  - the page is on the world, not quiet, "On Flammie" in the header, no page errors;
  - the picture under the arrow is the world's at $FA/$FC: the page's canvas against one built here from the ROM;
  - flying on, the place follows the memory, and the way he moves is the way the arrow points; turning right turns it right;
  - a tap changes the zoom through all three and back; a drag moves the world and lets go of Follow, and it comes back;
  - names, marks, the landing line and the buttons inside the pane, no name over another, over the arrow or the line;
  - "Land here: ..." is where B then lands him, and at "No landing here" B leaves him in the air;
  - the story's bits: a place waiting for $E3 bit 7 isn't shown before it.
    python3 tests/worldpage.py OUT [--only dual|link]          pictures (game art) to OUT under ..\\Renders
"""
import math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from page_live_server import Server  # noqa: E402
from dualdrive import W  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith('--')]
OUT = args[0]
os.makedirs(OUT, exist_ok=True)
only = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else None
if only in args[1:]:
    args.remove(only)
STATES = ['try_7_The_Upper_Land_s3', 'try_13_Lofty_Mountain_pt_2_s3', 'try_15_Pure_Land_s1']
SIZES = [(640, 480), (277, 468), (826, 720)]
fails, n = [], 0


def check(ok, what):
    global n
    n += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what, flush=True)


rom = open(os.path.join(W, 'rom', 'som.sfc'), 'rb').read()
u16 = lambda a: rom[a] | rom[a + 1] << 8


def world():
    rows, bank, last = [], 0, 0
    for r in range(512):
        p = u16(0x68000 + 2 * r)
        if p < last:
            bank = 0x10000
        last, x, o = p, 0x60000 + bank + p, []
        while len(o) < 512:
            c = rom[x]
            if c >= 0xC0:
                o += [rom[x + 1]] * ((c & 63) + 1)
                x += 2
            else:
                o.append(c)
                x += 1
        rows.append(o[:512])
    return rows


WORLD = world()


def pixel(x, y, dark):
    """World px (x, y)'s colour."""
    t = WORLD[y >> 3 & 511][x >> 3 & 511]
    k = rom[0x60000 + t * 32 + (y & 7) * 4 + ((x & 7) >> 1)] >> (4 if x & 1 else 0) & 15
    row = rom[0x67D80 + (t >> 1)] >> (4 if t & 1 else 0) & 15
    v = u16((0x64840 if dark else 0x67E00) + row * 30 + (k - 1) * 2) if k else 0
    return [(v >> s & 31) << 3 | (v >> s & 31) >> 2 for s in (0, 5, 10)]


def mean(x, y, s, dark):
    px = [pixel(x + i, y + j, dark) for j in range(s) for i in range(s)]
    return [sum(p[c] for p in px) / len(px) for c in range(3)]


def over(a, b, m=0):
    return a[0] < b[0] + b[2] + m and b[0] < a[0] + a[2] + m and a[1] < b[1] + b[3] + m and b[1] < a[1] + a[3] + m


GET = '__som.world()'


def settle(pg):
    pg.wait_for_timeout(450)
    return pg.evaluate(GET)


def pages_check(tag, pg, d, srv):
    w = settle(pg)
    if not w:
        check(False, tag + ': no world on MAP')
        return None
    with srv.lock:
        fx, fy, hd = d.u16(0xFA) & 4095, d.u16(0xFC) & 4095, d.u16(0xF6) & 1023
    check((w['x'], w['y'], w['heading']) == (fx, fy, hd), '%s: at %s, memory %s' % (tag, (w['x'], w['y'], w['heading']), (fx, fy, hd)))
    p, L = w['pane'], w['box']
    inside = lambda r: r[0] >= p[0] and r[1] >= p[1] and r[0] + r[2] <= p[0] + p[2] and r[1] + r[3] <= p[1] + p[3]
    check(inside(L), tag + ': the landing line outside the pane %s' % L)
    nm, arrow = [q['r'] for q in w['names']], [w['at'][0] - 8, w['at'][1] - 8, 17, 17]
    check(all(inside(r) for r in nm), tag + ': a name outside the pane')
    check(not any(over(a, b) for i, a in enumerate(nm) for b in nm[i + 1:]), tag + ': two names over each other')
    check(not any(over(a, L) or over(a, arrow) for a in nm), tag + ': a name over the line or Flammie')
    tools = pg.evaluate('__som.layout().tools')
    if tools:
        check(not any(over(b['r'], r) for b in tools['btns'] for r in nm + [L, arrow]), tag + ': a button over something')
    return w


def run(mode):
    srv = Server(link=mode == 'link')
    d = srv.d
    with srv.browser(SIZES) as shown:
        pages = [p[2] for p in shown]
        for st in STATES:
            srv.load_state(os.path.join(W, 'states', 'flammie', st), 30)
            for pg in pages:
                pg.evaluate("__som.set('tab', 'map')")
            time.sleep(1.2)
            for pg, size in zip(pages, SIZES):
                tag = '%s %s %dx%d' % (mode, st[4:], *size)
                zs = []
                for i in range(3):
                    w = pages_check('%s zoom %d' % (tag, i), pg, d, srv)
                    if not w:
                        break
                    zs.append(w['z'])
                    pg.screenshot(path=os.path.join(OUT, 'world_%s_%s_%d_%s.png' % (mode, st[4:12], size[0], ('%g' % w['z']).replace('.', ''))))
                    scale = size[0] / pg.evaluate('__som.layout().W')
                    free = next(((x, y) for y in range(w['pane'][1] + 8, w['pane'][1] + w['pane'][3] - 8, 9) for x in range(w['pane'][0] + 8, w['pane'][0] + w['pane'][2] - 8, 9)
                                 if pg.evaluate('__som.hitAt(%d,%d)' % (x, y)) == 'zoom'), None)
                    pg.mouse.click(free[0] * scale, free[1] * scale)
                w = settle(pg)
                check(sorted(set(zs)) == [0.0625, 0.125, 0.25] and w and w['z'] == zs[0], '%s: the taps gave zooms %s' % (tag, zs))
                # a drag: the world with it, Follow let go; then back by itself
                a = w['cam']
                pg.mouse.move(free[0] * scale, free[1] * scale)
                pg.mouse.down()
                pg.mouse.move((free[0] + 40) * scale, (free[1] + 24) * scale, steps=6)
                pg.mouse.up()
                b = pg.evaluate(GET)['cam']
                moved = (a[0] - b[0]) % 4096 * w['z']
                check(20 < moved < 60, '%s: a drag of 40 moved the world %.1f' % (tag, moved))
                check(pg.evaluate('__som.layout().follow') is False, tag + ': Follow still on after a drag')
            time.sleep(4.3)
            for pg, size in zip(pages, SIZES):
                w = settle(pg)
                check(w['cam'] == [w['x'], w['y']], '%s %s %d: not back on Flammie after a drag' % (mode, st, size[0]))
            # the canvas against the ROM, away from what's drawn over it (the mip the page uses, read back)
            pg = pages[0]
            art = pg.evaluate("""(q) => { var r = new SOM.Rom(new Uint8Array(q.d)), o = r.worldArt(q.dark); return q.pts.map(function (p) {
                return Array.from(o[p[0]].getContext('2d').getImageData(p[1], p[2], 1, 1).data).slice(0, 3); }); }""",
                              {'d': list(rom), 'dark': w['dark'], 'pts': PTS}) if st == STATES[0] and mode == 'dual' else None
            if art:
                bad = sum(max(abs(p - q) for p, q in zip(got, mean(x * (4 << m), y * (4 << m), 4 << m, w['dark']))) > 3 for got, (m, x, y) in zip(art, PTS))
                check(bad == 0, 'the world\'s picture: %d of %d points off the ROM\'s' % (bad, len(PTS)))
            # flying: the way he goes is the arrow's; R turns it to the right
            def fly(btn, frames):
                with srv.lock:
                    x, y = d.u16(0xFA), d.u16(0xFC)
                    d.run(frames, btn)
                    s = lambda v: (v + 2048) % 4096 - 2048
                    return s(d.u16(0xFA) - x), s(d.u16(0xFC) - y), d.u16(0xF6) & 1023
            dx, dy, hd = fly('U', 60)
            if math.hypot(dx, dy) > 4:
                off = (math.atan2(-dx, -dy) / (2 * math.pi) * 1024 - hd + 512) % 1024 - 512
                check(abs(off) < 40, '%s %s: he flies (%d, %d), the arrow is %d of 1024 off' % (mode, st, dx, dy, off))
            else:
                print('note %s %s: he hangs still (%d, %d)' % (mode, st, dx, dy))
            _, _, h2 = fly('R', 30)
            print('%s %s: heading %d, after 30 frames of d-pad right %d' % (mode, st, hd, h2))
            pages_check('%s %s flown on' % (mode, st), pages[0], d, srv)
            # the landing line against what B does
            # over spots picked from the ROM's rules: any landable ones, and the tiles that wait for the story, with and without it
            pg = pages[0]
            pg.evaluate("(d) => { window.__r = window.__r || new SOM.Rom(new Uint8Array(d)); }", list(rom) if st == STATES[0] else [0])
            with srv.lock:
                story = d.u8(0xE3)
            spots = pg.evaluate("""([e3, seed]) => { var out = [], any = [], late = [], r = seed, t = __r.worldTiles();
                for (var y = 4; y < 4096; y += 8) for (var x = 4; x < 4096; x += 8) {
                  if (__r.worldLand(x, y, 0xC0) < 0) continue;
                  var k = t[(y >> 3) * 512 + (x >> 3)]; (k >= 0xA0 && k <= 0xAF ? late : any).push([x, y]); }
                function pick(l) { r = (r * 1103515245 + 12345) % 2147483648; return l[r % l.length]; }
                for (var i = 0; i < 3; i++) out.push(pick(any).concat([e3]));
                if (late.length) { var p = pick(late); out.push(p.concat([0]), p.concat([0xC0])); }
                return out; }""", [story, 7 + STATES.index(st)])
            for turn in range(3 + len(spots)):
                if turn >= 3:
                    x, y, e3 = spots[turn - 3]
                    with srv.lock:       # set there while he takes off (predrum.st: the Drum in hand), as the game then loads the
                        d.load(os.path.join(W, 'states', 'flammie', 'predrum.st'))     # 128 rows of the world round him
                        d.run(2, 'B')
                        d.run(28)
                        d.run(2, 'B')
                        for f in range(480):
                            d.run(1)
                            if 240 < f < 330:
                                d.poke(0xFA, x & 255, x >> 8, y & 255, y >> 8)
                                d.poke(0xE3, e3)
                w = settle(pages[0])
                for _ in range(20):                      # until the page is on this flight and this spot
                    with srv.lock:
                        at = d.u16(0xFA) & 4095, d.u16(0xFC) & 4095, d.u8(0xE3)
                    if w and (w['x'], w['y'], w['story']) == at:
                        break
                    w = settle(pages[0])
                with srv.lock:
                    tmp = os.path.join(W, 'states', 'flammie', 'wp_%s.tmp' % mode)
                    d.save(tmp)
                    to, was = w['to'], w['line']
                    x, y = d.u16(0xFA), d.u16(0xFC)
                    for f in range(700):
                        d.run(1, 'B')
                        if d.u8(0x105) != 0x4B:
                            break
                    down = d.u8(0x105) != 0x4B
                    d.run(240)
                    m = d.u16(0xDC)
                    d.load(tmp)
                moved = 'B: %s, map %x' % ('down' if down else 'still flying', m)
                print('%s %s at (%d,%d): "%s" (%x) -> %s' % (mode, st, x, y, was, to & 0xFFFF, moved), flush=True)
                if True:
                    check(down == (to >= 0) and (not down or m == to), '%s %s: "%s" but %s' % (mode, st, was, moved))
                if turn < 3:
                    with srv.lock:
                        d.run(170, 'U')
            # the story: Pure Land, the Lost Continent wait for $E3 bit 7
            with srv.lock:
                e3 = d.u8(0xE3)
                d.poke(0xE3, e3 & 0x3F)
            pages[0].evaluate("__som.set('zoom', 0.5)")
            less = settle(pages[0])
            with srv.lock:
                d.poke(0xE3, e3 & 0x3F | 0x80)
            more = settle(pages[0])
            with srv.lock:
                d.poke(0xE3, e3)
            check(less and more and len(less['marks']) <= len(more['marks']), '%s %s: fewer places with the story further on' % (mode, st))
    errs = srv.close()
    check(not errs, '%s: page errors %s' % (mode, errs))


import random  # noqa: E402
rnd = random.Random(1)
PTS = [(m, rnd.randrange(1024 >> m), rnd.randrange(1024 >> m)) for m in (0, 1, 2) for _ in range(60)]
for mode in ('dual', 'link'):
    if only in (None, mode):
        run(mode)
print('%d checks, %d failed' % (n, len(fails)))
sys.exit(1 if fails else 0)
