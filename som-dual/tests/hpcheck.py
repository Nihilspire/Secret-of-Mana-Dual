"""ENEMY HP (0.43): the core's bars (native/somfix.inc hpFrame, the driver's `hpbars`, as Native.hpBars gives them to the
Java) against the game, and pictures of what GameView draws from them. The user: "Yes, build A. For bosses, we can have
the bar on top right. ... Once hurt (Default), Always, Link Panel, and Off. bar on top would ahve name , health bar and HP
value, kind of how PoR does it".

python3 tests/hpcheck.py OUT [--quick]
  1 placement: at the fight saves and every test save with a monster near (a bot swinging 40 frames first), every
    monster the core gives is a live record in the monster slots (3-14) with its kind, HP and full HP; as the picture
    shows it (the records a frame before): its x is its feet less the sprite shift (16 at the Upper Land's save), the
    off it learned is the one its pieces are drawn at in the OAM less its height (+$45: a hop, a hit's throw), and its
    bar's top is never under the sprite's top.
  2 steadiness: the boy fighting at Lofty Mountain (the party kept alive), every frame: x the picture's; the bar's height
    changes far less often than the sprite's top (the bar is held at the tallest pose); the off learned the drawn one in
    98% of frames; the sprite drawn into the bar in at most 1%; MISS (SHOW MISSES) placed by the shift as GameView does.
  2b sweep: the same every frame of 600 at each test save and ten field maps reached by warp.py (SWEEP_MAPS), a bot
    walking and swinging: at least 8 kinds (Dec 10: 13), x always the picture's, the bar never under the sprite's top,
    the off learned in 97%, the sprite into the bar in at most 1%.
  3 when: in the field 1; the ring open 3 (no bars over monsters, the bosses' kept); the game select screen 0; a talk 0.
  4 bosses (reached as the boss audit did: the Potos inn's exit pointed at the room, warp.py): their records flagged boss,
    their kinds 87-127, names from the ROM; Tropicallo's room and Wall Face's three each (the bars' MOST).
  5 names: every boss name (87-127) whole on the box's first line, in the game's tight letters; the bar beside the HP.
  6 pictures (GameView's drawing, in Python, at 3x): ONCE HURT and ALWAYS at the fight saves, a MISS over a bar, the
    bosses' bars. Game art: OUT under ..\\Renders, local only.
About 8 minutes (--quick: 1 at the two fight saves, 3, 5 and the pictures of 1). Needs the host driver
(`bash tools/build_native.sh host`)."""
import os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dualdrive import Drive, W, ROM as ROMPATH  # noqa: E402
import warp as WP  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else '/tmp/hpcheck'
QUICK = '--quick' in sys.argv
os.makedirs(OUT, exist_ok=True)
ROM = open(ROMPATH, 'rb').read()
WS = 72
Z = 3
fails, checks, notes = [], [0], []


def ok(c, what):
    checks[0] += 1
    if not c:
        fails.append(what)
        print('FAIL', what, flush=True)


def s16(v):
    return v - 65536 if v > 32767 else v


def drive():
    return Drive(opts={'dual_oc': 'on', 'dual_allies': 'on', 'dual_wide': 'on', 'bsnes_mode7_widescreen': '%dpx' % WS},
                 savedir=os.path.join(W, 'dual', 'hpcheck'))


def bars(d):
    """The driver's hpbars: state, shift, and each monster as the Java gets it."""
    p = d.cmd('hpbars', True).split()
    out = []
    for e in p[2:]:
        k, sp, hp, mx, x, y, fl, off = (int(v) for v in e.split(','))
        out.append(dict(k=k, sp=sp, hp=hp, mx=mx, x=x, y=y, fl=fl, off=off))
    return int(p[0]), int(p[1]), out


def records(d):
    return {k: record(d, k) for k in range(3, 15)}


def on_picture(p):
    """A record's sprite whole on the game's 224 rows (the game hides what is under them)."""
    g = p['sy'] - p['z']
    return g + min(dy for dx, dy in p['ps']) - 12 >= 0 and g + max(dy for dx, dy in p['ps']) + 16 - 4 < 224


def drawn_off(p, at):
    """The off the OAM shows for a record's pieces, less its height (every piece at its x, one off for all), or None."""
    got = None
    for dx, dy in p['ps']:
        x = (p['sx'] + dx) & 511
        cand = [((p['sy'] + dy - p['z'] - y) + 128) % 256 - 128 for (ox, y) in at if ox == x]
        cand = [c for c in cand if -8 <= c <= 24]
        if not cand:
            return None
        c = min(cand, key=lambda v: abs(v - 9))
        if got is not None and c != got:
            return None
        got = c
    return got


def record(d, k):
    b = 0xE000 + 0x200 * k
    r = d.peek(b, 0x100)
    t = d.peek(b + 0x180, 6)
    n = r[0x83] & 15
    ps = [(r[0x90 + 4 * i] - 256 if r[0x90 + 4 * i] > 127 else r[0x90 + 4 * i],
           r[0x91 + 4 * i] - 256 if r[0x91 + 4 * i] > 127 else r[0x91 + 4 * i]) for i in range(n)]
    return dict(live=r[0], sp=t[0], hp=t[2] | t[3] << 8, mx=t[4] | t[5] << 8, sx=s16(r[0x20] | r[0x21] << 8),
                sy=s16(r[0x22] | r[0x23] << 8), z=r[0x45] - 256 if r[0x45] > 127 else r[0x45], ps=ps)


def keep_party(d):
    for k in range(3):
        b = 0xE000 + 0x200 * k
        if d.u16(b + 0x184):
            d.poke(b + 0x182, 0xE7, 3, 0xE7, 3)


def load(d, name):
    for sub in ('srm', 'opening', 'shop'):
        p = os.path.join(W, 'states', sub, name + '.st')
        if os.path.exists(p):
            d.load(p); return
    d.load(os.path.join(W, 'states', name + '.st'))


# ---------------------------------------------------------------- the game's letters, as RomGfx draws them
PUNCT = ".,/'“”:-%!&?"


def code(ch):
    k = ord(ch)
    if ch == ' ':
        return 0x80
    if 97 <= k <= 122:
        return 0x81 + k - 97
    if 65 <= k <= 90:
        return 0x9B + k - 65
    if 48 <= k <= 57:
        return 0xB5 + k - 48
    p = PUNCT.find(ch)
    return 0xBF + p if p >= 0 else 0x80


def glyph(c):
    return ROM[0x12DC00 + (c - 0x80) * 12:0x12DC00 + (c - 0x80) * 12 + 12]


def ink(c):
    g = glyph(c)
    cols = [x for r in g for x in range(8) if r >> (7 - x) & 1]
    return (min(cols), max(cols) + 1) if cols else (0, 0)


def step(c):
    if c <= 0x80:
        return 4
    lo, hi = ink(c)
    return hi - lo + 2


def tight_w(s):
    return sum(step(code(ch)) for ch in s)


def put_glyph(img, c, x, y, col, shadow=(16, 16, 24)):
    g = glyph(c)
    for gy in range(12):
        for gx in range(8):
            if g[gy] >> (7 - gx) & 1:
                for dx, dy, cc in ((1, 1, shadow), (0, 0, col)):
                    yy, xx = y + gy + dy, x + gx + dx
                    if 0 <= yy < img.shape[0] and 0 <= xx < img.shape[1]:
                        img[yy, xx] = cc


def text_tight(img, s, x, y, col):
    pen = 0
    for ch in s:
        c = code(ch)
        if c > 0x80:
            put_glyph(img, c, x + pen + 1 - ink(c)[0], y, col)
        pen += step(c)


def text_mono(img, s, x, y, col):
    for i, ch in enumerate(s):
        c = code(ch)
        if c > 0x80:
            put_glyph(img, c, x + i * 8, y, col)


def names():
    out, o = [], 0x0AA1CA
    for _ in range(128):
        s = []
        while ROM[o]:
            c = ROM[o]; o += 1
            s.append(' ' if c == 0x80 else chr(97 + c - 0x81) if 0x81 <= c < 0x9B else chr(65 + c - 0x9B) if 0x9B <= c < 0xB5
                     else chr(48 + c - 0xB5) if 0xB5 <= c < 0xBF else PUNCT[c - 0xBF] if 0xBF <= c < 0xBF + len(PUNCT) else '')
        out.append(''.join(s).strip()); o += 1
    return out


NAMES = names()

# ---------------------------------------------------------------- GameView's drawing (HpBars.java's numbers)
GOLD, WHITE, LAV = (0xF8, 0xD0, 0x48), (0xF8, 0xF8, 0xF8), (0xC8, 0xB8, 0xF8)
TOP, ROW, GAP, WIDE, EDGE, PAD, OVER_W = 4, 28, 2, 124, 4, 5, 16
NAME_Y, LINE_Y, BAR_Y, BAR_H = 3, 16, 18, 5


def color(hp, mx):
    f = hp / mx if mx else 0
    return (0x58, 0xD8, 0x50) if f > 0.5 else (0xF8, 0xD0, 0x30) if f > 0.25 else (0xF8, 0x48, 0x30)


def rect(img, x, y, w, h, col, a=1.0):
    x0, y0, x1, y1 = max(0, x), max(0, y), min(img.shape[1], x + w), min(img.shape[0], y + h)
    if x1 <= x0 or y1 <= y0:
        return
    if a >= 1:
        img[y0:y1, x0:x1] = col
    else:
        img[y0:y1, x0:x1] = (img[y0:y1, x0:x1] * (1 - a) + np.array(col) * a).astype(np.uint8)


def shows_over(mode, state, m):
    if mode not in ('hurt', 'always') or not state & 1 or state & 2:
        return False
    if m['fl'] & 1 or not m['fl'] & 2 or m['hp'] <= 0 or m['mx'] <= 0:
        return False
    return mode == 'always' or m['hp'] < m['mx']


def over_at(m):
    return WS + m['x'] - OVER_W // 2 - 1, max(1, m['y'] - 6)


def draw_monsters(img, mode, state, ms):
    for m in ms:
        if not shows_over(mode, state, m):
            continue
        x, y = over_at(m)
        rect(img, x, y, OVER_W + 2, 4, (8, 8, 16))
        rect(img, x + 1, y + 1, OVER_W, 2, (0x28, 0x28, 0x30))
        fl = max(1, min(OVER_W, round(OVER_W * m['hp'] / m['mx'])))
        rect(img, x + 1, y + 1, fl, 2, color(m['hp'], m['mx']))
        rect(img, x + 1, y + 1, fl, 1, (255, 255, 255), 0.3)


def draw_miss(img, mode, state, shift, mx_, my_, k, age, ms):
    top = my_ - 36
    for m in ms:
        if m['k'] == k and shows_over(mode, state, m):
            top = min(my_ - 36, over_at(m)[1] - 14)
    rise = 8 * age / 48
    text_mono(img, 'MISS', WS + mx_ - shift - 16, int(round(top - rise)), (0x88, 0xB8, 0xF8))


def draw_bosses(img, rows):
    """rows: (name, hp, max, trail) a boss each, in order."""
    picw = img.shape[1]
    for i, (nm, hp, mx, trail) in enumerate(rows):
        right, w, t = picw - EDGE, min(WIDE, picw - 2 * EDGE), TOP + i * (ROW + GAP)
        L, T, R, B = right - w, t, right, t + ROW
        rect(img, L, T, R - L, B - T, (0x10, 0x10, 0x18), 200 / 255)
        rect(img, L, T, R - L, 1, GOLD); rect(img, L, B - 1, R - L, 1, GOLD)
        rect(img, L, T, 1, B - T, GOLD); rect(img, R - 1, T, 1, B - T, GOLD)
        inner = (R - L) - 2 * PAD
        while len(nm) > 1 and tight_w(nm) > inner:
            nm = nm[:-1].strip()
        text_tight(img, nm, L + PAD - 1, T + NAME_Y, GOLD)
        if hp == 0:
            text_tight(img, 'DEFEATED', L + PAD - 1, T + LINE_Y, LAV)
            continue
        num = str(hp)
        numw, fullw = tight_w(num), tight_w(str(mx))
        text_tight(img, num, R - (PAD + numw - 1), T + LINE_Y, WHITE)
        bl, br, bt = L + PAD, R - (PAD + fullw + 4), T + BAR_Y
        bb, bw = bt + BAR_H, br - bl - 2
        rect(img, bl, bt, br - bl, 5, (8, 8, 16))
        rect(img, bl, bt, br - bl, 1, (0x3A, 0x3A, 0x42)); rect(img, bl, bb - 1, br - bl, 1, (0x3A, 0x3A, 0x42))
        hx, tx = bl + 1 + round(bw * min(1, hp / mx)), bl + 1 + round(bw * min(1, max(hp, trail) / mx))
        if tx > hx:
            rect(img, hx, bt + 1, tx - hx, 3, (0xF0, 0xD8, 0xA0))
        if hx > bl + 1:
            rect(img, bl + 1, bt + 1, hx - bl - 1, 3, color(hp, mx))
            rect(img, bl + 1, bt + 1, hx - bl - 1, 1, (255, 255, 255), 0x59 / 255)


def grab(d):
    w, h, px = d.shot_ppm('/tmp/hpcheck.ppm')
    a = np.frombuffer(px, np.uint8).reshape(h, w, 3)
    return (a[:, ::2] if w >= 512 else a).copy()


def save(img, name):
    Image.fromarray(np.repeat(np.repeat(img, Z, 0), Z, 1)).save(os.path.join(OUT, name + '.png'))


# ---------------------------------------------------------------- 1 placement
def oam_list(d):
    return [[int(v) for v in e.split(',')] for e in d.cmd('oam', True).split()]


def placement(d, tag, want_shift=None):
    """After a frame: the bars against the records the frame before (the picture's) and the OAM."""
    prev = records(d)
    d.run(1); d.sync()
    state, shift, ms = bars(d)
    ok(state & 1, '%s: in the player\'s hands (state %d)' % (tag, state))
    if want_shift is not None:
        ok(shift == want_shift, '%s: the sprite shift %d (want %d)' % (tag, shift, want_shift))
    ok(len(ms) > 0, '%s: monsters given' % tag)
    at = set((o[0] & 511, o[1] & 255) for o in oam_list(d))
    for m in ms:
        r, p = record(d, m['k']), prev[m['k']]
        ok(3 <= m['k'] <= 14 and r['live'] and r['sp'] == m['sp'] and r['hp'] == m['hp'] and r['mx'] == m['mx'],
           '%s: k%d is its record (%s)' % (tag, m['k'], r))
        ok(m['x'] == p['sx'] - shift, '%s: k%d x %d = feet %d a frame before less the shift %d' % (tag, m['k'], m['x'], p['sx'], shift))
        if p['ps'] and not m['fl'] & 1 and on_picture(p):
            off = drawn_off(p, at)
            ok(off == m['off'], '%s: k%d the off learned %d is the picture\'s %s' % (tag, m['k'], m['off'], off))
            top = p['sy'] - p['z'] + min(dy for dx, dy in p['ps']) - m['off'] + 1
            ok(m['y'] <= top, '%s: k%d bar reference %d not under the sprite top %d' % (tag, m['k'], m['y'], top))
            ok(m['fl'] & 2, '%s: k%d placed' % (tag, m['k']))
    print('%s: state %d shift %d, %s' % (tag, state, shift, ', '.join('k%d %s %d/%d at %d,%d fl %d off %d' % (
        m['k'], NAMES[m['sp']], m['hp'], m['mx'], m['x'], m['y'], m['fl'], m['off']) for m in ms)), flush=True)
    return state, shift, ms


def pictures(d, tag, state, shift, ms):
    a = grab(d)
    for mode in ('hurt', 'always'):
        b = a.copy(); draw_monsters(b, mode, state, ms)
        save(b, '%s %s' % (tag, 'ONCE HURT' if mode == 'hurt' else 'ALWAYS'))


def part1(d):
    for st, tag, sh in (('13_Lofty_Mountain_pt_2_s3', '1 Lofty Mountain', 0), ('7_The_Upper_Land_s3', '1 Upper Land', 16)):
        load(d, st); d.run(20)
        state, shift, ms = placement(d, tag, sh)
        pictures(d, tag, state, shift, ms)
    if QUICK:
        return
    # every test save with a monster in the player's hands (a bot's swings for 40 frames, to have them move and hop)
    import glob
    kinds = set()
    for p in sorted(glob.glob(os.path.join(W, 'states', 'srm', '*.st'))):
        st = os.path.basename(p)[:-3]
        load(d, st)
        for f in range(40):
            keep_party(d)
            d.run(1, 'B' if f % 10 < 2 else '')
        d.sync()
        s, sh, ms = bars(d)
        if s & 1 and any(m['fl'] == 2 for m in ms):
            placement(d, '1 ' + st)
            kinds |= set(m['sp'] for m in ms if not m['fl'] & 1)
    print('1: %d monster kinds placed: %s' % (len(kinds), ', '.join(sorted(NAMES[k] for k in kinds))), flush=True)


# ---------------------------------------------------------------- 2 steadiness, MISS
def part2(d):
    load(d, '13_Lofty_Mountain_pt_2_s3'); d.run(10)
    bar_moves = top_moves = frames = below = xoff = seen = overlap = drawn = learned = 0
    last = {}
    shot = None
    prev = records(d)
    for f in range(900):
        keep_party(d)
        btn = 'B' if (f // 6) % 3 else ('Left' if (f // 60) % 2 else 'Right')
        d.run(1, btn)
        state, shift, ms = bars(d)
        at = set((o[0] & 511, o[1] & 255) for o in oam_list(d))
        for m in ms:
            if m['fl'] & 1 or not m['fl'] & 2:
                continue
            p = prev[m['k']]
            if not p['ps'] or not p['live'] or not on_picture(p):
                continue
            seen += 1
            xoff += m['x'] != p['sx'] - shift
            ground = p['sy'] - p['z']                      # the feet, raised by its height (a hop, a hit's throw)
            top = ground + min(dy for dx, dy in p['ps']) - m['off'] + 1
            off = drawn_off(p, at)
            if off is not None:                            # the sprite's top as drawn: into the bar's 4 rows?
                drawn += 1
                overlap += ground + min(dy for dx, dy in p['ps']) - off + 1 < m['y'] - 2
                learned += off == m['off']
            key = m['k']
            if key in last:
                lb, lt, lg = last[key]
                if ground == lg:                           # the monster still: its pose alone moves its top
                    frames += 1
                    bar_moves += (m['y'] - ground) != (lb - lg)
                    top_moves += (top - ground) != (lt - lg)
            below += m['y'] > top
            last[key] = (m['y'], top, ground)
        prev = records(d)
        if shot is None and state & 1:
            mi = d.cmd('misses 48', True).split()
            live = [e for e in mi if int(e.split(',')[3]) <= 6]
            if live:
                seq, k, sp, ago = (int(v) for v in live[0].split(','))
                r = record(d, k)
                if r['live'] and r['sp'] == sp:
                    shot = (grab(d), state, shift, ms, k, r['sx'], r['sy'], ago)
    print('2 steadiness: %d still frames, the bar moved in %d, the sprite top in %d; bar under the top %d times; '
          'x off the picture\'s %d of %d; of %d frames found in the OAM the off learned %d, the sprite drawn into the '
          'bar %d' % (frames, bar_moves, top_moves, below, xoff, seen, drawn, learned, overlap), flush=True)
    ok(frames > 200, '2: enough still frames (%d)' % frames)
    ok(below == 0, '2: the bar never under the sprite top (%d)' % below)
    ok(xoff == 0, '2: x always the picture\'s (%d of %d off)' % (xoff, seen))
    ok(learned * 100 >= drawn * 98, '2: the off learned the drawn one in 98%% of frames (%d of %d)' % (learned, drawn))
    ok(overlap * 100 <= drawn, '2: the sprite into the bar in at most 1%% of frames: %d of %d' % (overlap, drawn))
    ok(bar_moves * 4 <= max(4, top_moves), '2: the bar steadier than the sprite (%d against %d)' % (bar_moves, top_moves))
    if shot:
        a, state, shift, ms, k, sx, sy, ago = shot
        for mode in ('hurt', 'always'):
            b = a.copy(); draw_monsters(b, mode, state, ms); draw_miss(b, mode, state, shift, sx, sy, k, ago, ms)
            save(b, '2 MISS over a bar %s' % ('ONCE HURT' if mode == 'hurt' else 'ALWAYS'))
    else:
        notes.append('2: no MISS seen in 900 frames (no picture of one)')


# field maps with monsters, reached from the Potos inn (warp.py) with the first save's flags: the desert, Ice Country, the
# tropics, the Lost Continent, the Pure Land, Gaia's Navel and the forest before it, the Upper Land
SWEEP_MAPS = (0x045, 0x04d, 0x050, 0x0c2, 0x0c3, 0x0c6, 0x0c8, 0x019, 0x017, 0x027)


def play(d, frames, tally, tot, rnd):
    """A bot walking and swinging, the party kept alive; every frame the bars against the picture (see sweep)."""
    prev = records(d)
    btn = ''
    for f in range(frames):
        keep_party(d)
        if f % 40 == 0:
            btn = rnd.choice(['U', 'D', 'L', 'R', 'UL', 'DR', ''])     # the driver's letters, one word
        d.run(1, (btn + 'B') if f % 12 < 2 else btn)
        state, shift, ms = bars(d)
        if ms:
            at = set((o[0] & 511, o[1] & 255) for o in oam_list(d))
            for m in ms:
                if m['fl'] & 1 or not m['fl'] & 2 or not state & 1:
                    continue
                p = prev[m['k']]
                if not p['ps'] or not p['live'] or p['sp'] != m['sp'] or not on_picture(p):
                    continue
                t = tally.setdefault(m['sp'], dict(seen=0, drawn=0, learned=0, below=0, overlap=0, xoff=0, offs=set()))
                ground = p['sy'] - p['z']
                top = ground + min(dy for dx, dy in p['ps']) - m['off'] + 1
                off = drawn_off(p, at)
                for key, v in (('seen', 1), ('xoff', m['x'] != p['sx'] - shift), ('below', m['y'] > top)):
                    t[key] += v; tot[key] += v
                if off is not None:
                    t['offs'].add(off)
                    for key, v in (('drawn', 1), ('learned', off == m['off']),
                                   ('overlap', ground + min(dy for dx, dy in p['ps']) - off + 1 < m['y'] - 2)):
                        t[key] += v; tot[key] += v
        prev = records(d)


def sweep(d):
    """2b: every test save, and ten field maps reached by warp.py, played 600 frames by a bot walking and swinging: per
    kind, how often the off learned is the one drawn, the bar under the sprite's top, the sprite drawn into the bar, x
    off the picture's."""
    import glob, random
    rnd = random.Random(7)
    tally = {}
    tot = dict(seen=0, drawn=0, learned=0, below=0, overlap=0, xoff=0)
    for path in sorted(glob.glob(os.path.join(W, 'states', 'srm', '*_s[13].st'))):
        load(d, os.path.basename(path)[:-3]); d.run(10)
        play(d, 600, tally, tot, rnd)
    for m in SWEEP_MAPS:
        dw = drive()
        try:
            load(dw, '1_Potos_s1'); dw.run(5)
            WP.warp(dw, m, settle=120, verbose=False)
            if dw.u16(0xDC) != m:
                notes.append('2b: map %03x not reached (%03x)' % (m, dw.u16(0xDC)))
            else:
                play(dw, 600, tally, tot, rnd)
        except Exception as e:
            notes.append('2b: map %03x: %s' % (m, e))
        dw.close()
    for sp in sorted(tally):
        t = tally[sp]
        print('2b %-14s seen %5d drawn %5d learned %5d below %d overlap %d x off %d, offs %s' % (
            NAMES[sp], t['seen'], t['drawn'], t['learned'], t['below'], t['overlap'], t['xoff'], sorted(t['offs'])), flush=True)
    print('2b: %d kinds; %s' % (len(tally), tot), flush=True)
    ok(len(tally) >= 8, '2b: at least 8 kinds met (%d)' % len(tally))
    ok(tot['xoff'] == 0, '2b: x always the picture\'s (%d off)' % tot['xoff'])
    ok(tot['below'] == 0, '2b: the bar never under the sprite\'s top (%d)' % tot['below'])
    ok(tot['learned'] * 100 >= tot['drawn'] * 97, '2b: the off learned the drawn one in 97%% of frames (%d of %d)' % (tot['learned'], tot['drawn']))
    ok(tot['overlap'] * 100 <= tot['drawn'], '2b: the sprite into the bar in at most 1%% of frames (%d of %d)' % (tot['overlap'], tot['drawn']))


# ---------------------------------------------------------------- 3 when
def part3(d):
    load(d, '13_Lofty_Mountain_pt_2_s3'); d.run(20); d.sync()
    ok(bars(d)[0] == 1, '3: the field: state 1 (%d)' % bars(d)[0])
    d.tap('X', 4); d.run(40); d.sync()
    st = bars(d)[0]
    ok(d.u8(0x7D) == 1 and st == 3, '3: the ring open: state 3 ($7D %d, state %d)' % (d.u8(0x7D), st))
    if os.path.exists(os.path.join(W, 'states', 'select.st')):
        load(d, 'select'); d.run(10); d.sync()
        st, sh, ms = bars(d)
        ok(st == 0 and not ms, '3: the game select screen: state 0, none (%d, %d)' % (st, len(ms)))
    if os.path.exists(os.path.join(W, 'states', 'potos_talk.st')):
        load(d, 'potos_talk'); d.run(10); d.sync()
        st = bars(d)[0]
        dlg = d.u8(0xD0)
        if dlg >= 0x80:
            ok(st & 1 == 0, '3: a talk: no bars (state %d, $D0 %02x)' % (st, dlg))
        else:
            notes.append('3: potos_talk has no dialogue up at its frame ($D0 %02x)' % dlg)


# ---------------------------------------------------------------- 4 bosses
BOSSES = ((0x104, 'Mantis Ant', 16, 0, 15, 1), (0x122, 'Tropicallo', 20, 0, 3, 3), (0x0A6, 'Wall Face', 0, 0, 15, 3),
          (0x136, 'Spikey Tiger', 23, 5, 5, 1))


def part4():
    for m, title, flag, lo, hi, want in BOSSES:
        d = drive()
        load(d, '1_Potos_s1'); d.run(5)
        if not (lo == 0 and hi == 15):
            d.poke(0xCF00 + flag, lo)
        WP.warp(d, m, settle=200, verbose=False)
        for f in range(40):
            keep_party(d)
            d.tap('A', 6) if f % 4 == 0 else d.run(8)
        d.sync()
        state, shift, ms = bars(d)
        bs = [b for b in ms if b['fl'] & 1]
        ok(d.u16(0xDC) == m, '4 %s: in its room (%03x)' % (title, d.u16(0xDC)))
        ok(len(bs) >= want, '4 %s: %d boss records (want %d): %s' % (title, len(bs), want, [NAMES[b['sp']] for b in bs]))
        ok(all(87 <= b['sp'] <= 127 for b in bs), '4 %s: boss kinds' % title)
        ok(any(NAMES[b['sp']] == title for b in bs), '4 %s: its name from the ROM' % title)
        ok(state & 1, '4 %s: in the player\'s hands (state %d)' % (title, state))
        print('4 %s: state %d, %s' % (title, state, ', '.join('k%d %s %d/%d fl %d' % (b['k'], NAMES[b['sp']], b['hp'], b['mx'], b['fl']) for b in ms)), flush=True)
        a = grab(d)
        main = sorted(bs, key=lambda b: b['k'])[:3]
        rows = [(NAMES[b['sp']], b['hp'] * 2 // 5 if i == 0 else b['hp'], b['mx'], b['hp'] * 11 // 20 if i == 0 else b['hp'])
                for i, b in enumerate(main)]
        b2 = a.copy(); draw_monsters(b2, 'hurt', state, ms); draw_bosses(b2, rows)
        save(b2, '4 %s' % title)
        if title == 'Mantis Ant':
            b3 = a.copy(); draw_bosses(b3, [(NAMES[main[0]['sp']], 0, main[0]['mx'], 0)])
            save(b3, '4 %s DEFEATED' % title)
        d.close()


# ---------------------------------------------------------------- 5 names in the box
def part5():
    """Every boss name whole on its line; DEFEATED on the second; the bar at least 48 long beside a 5-digit HP."""
    inner = WIDE - 2 * PAD
    long = [nm for nm in NAMES[87:128] if tight_w(nm) > inner]
    ok(not long, '5: every boss name fits its line (%d): %s' % (inner, long))
    ok(tight_w('DEFEATED') <= inner, '5: DEFEATED fits')
    bar = inner - tight_w('99999') - 4
    ok(bar >= 48, '5: the bar beside a 5-digit HP %d long' % bar)
    print('5: widest boss name %d of %d (%s); the bar %d beside 99999' % (
        max(tight_w(n) for n in NAMES[87:128]), inner, max(NAMES[87:128], key=tight_w), bar), flush=True)


def main():
    d = drive()
    part1(d)
    part3(d)
    if not QUICK:
        part2(d)
        sweep(d)
    d.close()
    part5()
    if not QUICK:
        part4()
    for n in notes:
        print('note:', n)
    print('%d checks, %d failed' % (checks[0], len(fails)))
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
