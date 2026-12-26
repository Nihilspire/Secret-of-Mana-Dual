#!/usr/bin/env python3
"""CHARGE METER (Dual 0.56): the core's numbers (native/somfix.inc chargeFrame, the driver's `charge`, as Native.charge gives
them to the app) against the game, and pictures of what GameView draws from them (ChargeMeter.java's rules, in Python).
    python3 tests/chargecheck.py OUT [--quick]          (OUT under ..\\Renders: game art)
  1. a real charge at two saves (the boy, B held): grey while the gauge empties, never going back; then blue to each level, the
     number up by one each; gold at the weapon's highest; let go, it swings and the meter starts again.
  2. when it shows: nothing standing still, nothing in the ring, a talk or on Flammie; a tap of B then nothing held: grey only,
     then gone; a run: grey; the leader changed: over the new one only; a second player: over both; none over a hero at 0 HP;
     after a state load and going back by REWIND the numbers are the game's.
  3. where: at the field saves and ten field maps (warp.py), each hero leading, walked with B held in all four ways: x and the height the ones the picture's sprites have
     (OAM), the bar moving only as the hero does, its foot against the sprite's highest piece.
"""
import collections, glob, os, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from PIL import Image  # noqa: E402
import warp as WP  # noqa: E402
from dualdrive import Drive, W  # noqa: E402

SWEEP_MAPS = (0x045, 0x04d, 0x050, 0x0c2, 0x0c3, 0x0c6, 0x0c8, 0x019, 0x017, 0x027)      # hpcheck.py's
FIELD = ('13_Lofty_Mountain_pt_2_s3', '14_Mana_Palace_s1', '3_Haunted_Forest_s1', '3_Haunted_Forest_s3', '7_The_Upper_Land_s1', '7_The_Upper_Land_s3')

QUICK = '--quick' in sys.argv
OUT = os.path.abspath([a for a in sys.argv[1:] if not a.startswith('-')][0])
OPTS = {'dual_oc': 'on', 'dual_allies': 'on', 'dual_wide': 'on', 'bsnes_mode7_widescreen': '72px', 'dual_misses': 'on', 'dual_rewind': 'on', 'dual_threads': '0'}
DARK, EMPTY, GREY, BLUE, GOLD, WHITE = (16, 16, 24), (52, 52, 68), (200, 204, 216), (88, 184, 255), (255, 208, 64), (255, 255, 255)
DIGIT = [0, 0b010110010010111, 0b111001111100111, 0b111001111001111, 0b101101111001001, 0b111100111001111, 0b111100111101111, 0b111001010010010, 0b111101111101111]
s8 = lambda v: v - 256 if v > 127 else v


def s16(b, o):
    v = b[o] | b[o + 1] << 8
    return v - 65536 if v > 32767 else v


def drive(tag):
    return Drive(opts=OPTS, savedir=os.path.join(W, 'chg', tag))


def load(d, name, sub='srm', settle=60):
    d.load(os.path.join(W, 'states', sub, name + '.st'))
    if settle:
        d.run(settle)


def meters(d):
    """state, shift, {k: (gauge, most, count, level, highest, x, top)}"""
    p = d.cmd('charge', True).split()
    return int(p[0]), int(p[1]), {int(q.split(',')[0]): tuple(int(v) for v in q.split(',')[1:]) for q in p[2:]}


def look(state, m):
    """ChargeMeter.set: (color name, fill, level, left, top) or None."""
    g, most, n, lev, mx, x, top = m
    if not state & 1 or state & 2:
        return None
    full = False
    if g > 0:
        c, f = 'grey', round(16 * max(0, most - g) / max(most, g))
    else:
        if mx <= 0 or (lev <= 0 and n <= 1):
            return None
        full = lev >= mx
        c, f = ('gold', 16) if full else ('blue', min(16, int(16 * n / 44 + 0.5)))
    lev = max(0, min(8, lev))
    return c, f, lev, x - 9 + (3 if lev else 0), max(2, top - 6)


def shown(d):
    st, _, ms = meters(d)
    return {k: v for k, v in ((k, look(st, m)) for k, m in ms.items()) if v}


def picture(d, fn, crop=None, scale=3):
    ppm = fn[:-4] + '.ppm'
    pw, ph, px = d.shot_ppm(ppm)
    os.remove(ppm)
    im = Image.frombytes('RGB', (pw, ph), bytes(px)).resize((pw // 2, 224), Image.NEAREST)
    band = (im.width - 256) // 2

    def rect(x, y, w, h, c):
        for j in range(y, y + h):
            for i in range(x, x + w):
                if 0 <= i < im.width and 0 <= j < im.height:
                    im.putpixel((i, j), c)
    for k, (c, f, lev, left, top) in shown(d).items():
        left += band
        col = {'grey': GREY, 'blue': BLUE, 'gold': GOLD}[c]
        rect(left, top, 18, 4, DARK)
        rect(left + 1, top + 1, 16, 2, EMPTY)
        rect(left + 1, top + 1, f, 2, col)
        ink = lambda x, y: lev and 0 <= x < 3 and 0 <= y < 5 and DIGIT[lev] >> (14 - y * 3 - x) & 1
        for y in range(-1, 6):
            for x in range(-1, 4):
                if ink(x, y):
                    rect(left - 4 + x, top - 1 + y, 1, 1, GOLD if c == 'gold' else WHITE)
                elif any(ink(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)):
                    rect(left - 4 + x, top - 1 + y, 1, 1, DARK)
        if crop:
            im = im.crop((left - 32, top - 24, left + 50, top + 48))
            break
    im.resize((im.width * scale, im.height * scale), Image.NEAREST).save(fn)


def keep(d):
    for q in range(3):
        d.poke(0xE182 + q * 512, 0xE7, 3)


def part1(name):
    res = []
    ok = lambda c, w: res.append((bool(c), '1 %s: %s' % (name, w)))
    d = drive('c1' + name[:3])
    load(d, name)
    ok(not shown(d), 'nothing before the swing')
    seq, prev, pic = [], None, set()
    for f in range(700):
        keep(d)
        d.run(1, 'B')
        r = d.peek(0xE000, 512)
        v = shown(d).get(0)
        st, _, ms = meters(d)
        if 0 in ms:
            ok(ms[0][:5] == (r[0x1ED], ms[0][1], r[0x1A], r[0x1B], r[0x19C]), 'the numbers are the record\'s') if f % 50 == 0 else None
            if v and prev and v[0] == prev[0] == 'grey':
                ok(v[1] >= prev[1], 'grey went back at %d' % f) if v[1] < prev[1] else None
        if v and (not seq or seq[-1] != (v[0], v[2])):
            seq.append((v[0], v[2]))
        key = v and (v[0], v[2], v[1] >= 8)
        if v and v[1] >= 8 and key not in pic:
            pic.add(key)
            picture(d, os.path.join(OUT, 'charge %s %d %s %d.png' % (name, len(pic), v[0], v[2])), crop=True, scale=4)
        prev = v
    mx = d.u8(0xE19C)
    want = [('grey', 0)] + [('blue', n) for n in range(mx)] + [('gold', mx)]
    ok(seq == want, 'the steps %s, wanted %s' % (seq, want))
    after = []
    for f in range(200):
        keep(d)
        d.run(1)
        v = shown(d).get(0)
        w = v and (v[0], v[2])
        if not after or after[-1] != w:
            after.append(w)
    ok(after[-1] is None and ('grey', 0) in after and after[0] == ('gold', mx), 'let go: %s' % after)
    d.close()
    return res


def part2(_):
    res = []
    ok = lambda c, w: res.append((bool(c), '2: ' + w))
    d = drive('c2')
    S = '13_Lofty_Mountain_pt_2_s3'

    def play(n, b=''):
        got = collections.Counter()
        for _ in range(n):
            keep(d)
            d.run(1, b)
            for k, v in shown(d).items():
                got[(k, v[0])] += 1
        return dict(got)
    load(d, S)
    ok(not play(120), 'nothing standing still')
    d.tap('B', 4)
    g = play(200)
    ok(set(g) == {(0, 'grey')} and g[(0, 'grey')] > 50, 'a tap of B: grey only %s' % g)
    ok(not play(60), 'then gone')
    load(d, S)
    d.run(1, 'BL')
    g = {}
    for f in range(60):
        d.run(1, 'AL' if f % 20 < 18 else 'A')
        for k, v in shown(d).items():
            g[(k, v[0])] = g.get((k, v[0]), 0) + 1
    ok(set(g) <= {(0, 'grey')}, 'a run: %s' % g)
    # half a charge, then let go
    load(d, S)
    play(150, 'B')
    ok(shown(d).get(0, (0,))[0] == 'blue', 'half a charge: %s' % shown(d))
    g = play(200)
    left = shown(d)
    ok(not left, 'let go halfway: nothing left on the hero %s (%s)' % (left, g))
    # the ring
    load(d, S)
    play(40, 'B')                                  # the gauge emptying: the game opens no ring while a charge is held
    before = shown(d)
    d.run(4, 'Y')
    d.run(40)
    st, _, _ = meters(d)
    ok(before and st & 2 and not shown(d), 'the ring open: nothing (state %d, before %s)' % (st, before))
    # the leader changed (Select)
    load(d, S)
    d.tap('E', 30)
    c = d.u8(0xD9) & 7
    k = {1: 0, 2: 1, 4: 2}.get(c)
    g = play(200, 'B')
    ok(k not in (None, 0) and g and {q[0] for q in g} == {k}, 'the leader changed to %s: %s' % (k, g))
    picture(d, os.path.join(OUT, 'leader changed.png'), crop=True, scale=4)
    # 0 HP
    load(d, S)
    play(150, 'B')
    d.poke(0xE182, 0, 0)
    d.run(3)
    ok(0 not in meters(d)[2], 'none at 0 HP')
    # a second player
    load(d, S)
    d.opt('dual_multitap', 'on')
    d.run(10)
    d.cmd('pad 2 T')
    d.run(10)
    d.cmd('pad 2')
    d.run(60)
    two = [q for q in range(3) if d.u8(0xE02C + q * 512)]
    d.cmd('pad 2 B')
    g = play(150, 'B')
    d.cmd('pad 2')
    ok(len(two) == 2 and {q[0] for q in g} == set(two), 'two players: %s of %s' % (g, two))
    picture(d, os.path.join(OUT, 'two players.png'))
    # a state loaded midway, and REWIND
    d2 = drive('c2b')
    load(d2, S)
    d2.run(40, 'B')
    fn = os.path.join(W, 'chg', 'mid.st')
    want = d2.u8(0xE1ED)
    d2.save(fn)
    d2.run(200)
    d2.load(fn)
    d2.run(3)
    v = shown(d2).get(0)
    ok(want > 0 and v and v[0] == 'grey' and 0 <= v[1] <= 16, 'a load midway: gauge %d, %s' % (want, v))
    d2.close()
    # a talk and Flammie
    d.opt('dual_multitap', 'off')
    d.load(os.path.join(W, 'states', 'potos_talk.st'))
    d.run(5)
    ok(not shown(d), 'none in a talk (state %d)' % meters(d)[0])
    for st in sorted([os.path.join(W, 'states', 'flammie', 'try_%s.st' % s) for s in ('7_The_Upper_Land_s3', '13_Lofty_Mountain_pt_2_s3', '15_Pure_Land_s1')]):
        d.load(st)
        d.run(30)
        n = 0
        for f in range(120):
            d.poke(0xE1ED, 40)
            d.poke(0xE01A, 20, 1)
            d.run(1, 'U')
            n += bool(meters(d)[2])
        ok(n == 0, 'none on Flammie, a charge put in by hand (%s, %d)' % (os.path.basename(st), n))
    d.close()
    return res


def part3(a):
    place, turns = a
    name = '%s hero %d' % (place if isinstance(place, str) else 'map %03x' % place, turns)
    res = []
    ok = lambda c, w: res.append((bool(c), '3 %s: %s' % (name, w)))
    d = drive('c3' + name.replace(' ', '_'))
    if isinstance(place, str):
        load(d, place)
    else:
        load(d, '1_Potos_s1')
        WP.warp(d, place, settle=120, verbose=False)
    for _ in range(turns):                                      # Select: the next hero leads
        d.tap('E', 30)
    was = d.u16(0xDC)
    gap, off, n, bare, jump = collections.Counter(), 0, 0, 0, 0
    prev, last = None, None
    pics = 0
    for f in range(360 if QUICK else 720):
        keep(d)
        d.run(1, 'B' + 'DLUR'[(f // 60) % 4])
        r = d.peek(0xE000, 0x600)
        st, sh, ms = meters(d)
        O = d.oam()
        if d.u16(0xDC) != was:                                 # through a door
            was, last = d.u16(0xDC), None
        for k, m in ms.items():
            if not look(st, m) or not prev:
                continue
            q = prev[k * 512:k * 512 + 512]
            n += 1
            tops, found = [], 0
            cnt = q[0x83] & 15
            for i in range(cnt):
                dx, dy = s8(q[0x90 + 4 * i]), s8(q[0x91 + 4 * i])
                ys = [o[1] for o in O if (o[0] & 511) == ((m[5] + sh + dx) & 511) and s8((s16(q, 0x22) + dy - s8(q[0x45]) - 13 - o[1]) & 255) in (-1, 0, 1)]
                if ys:
                    found += 1
                    tops.append(min(ys))
            if not cnt:
                bare += 1
            elif not found:
                off += 1
            else:
                gap[min(tops) + 1 - (m[6] - 2)] += 1          # rows between the bar's foot and the highest piece
            if last and last[0] == k and last[2] == f - 1 and abs(m[5] - last[1]) > 8:      # frames in a row: doors leave a gap
                jump += 1
            last = (k, m[5], f)
        if n and f % 60 == 47 and pics < 4:
            pics += 1
            picture(d, os.path.join(OUT, 'place %s %d.png' % (name, pics)), crop=True, scale=4)
        prev = r
    d.close()
    lead = last and last[0]
    if n:
        ok(off <= 0.03 * n, 'the sprite where the meter has it, all but %d of %d frames' % (off, n))
        ok(jump == 0, 'no jumps (%d)' % jump)
    res.append((True, '3 %s (leading: %s): %d frames shown, not drawn %d, rows from the bar to the highest piece: %s' % (name, lead, n, bare, dict(gap.most_common(7)))))
    return res


def job(a):
    try:
        return a[0](a[1])
    except Exception as e:
        import traceback
        traceback.print_exc()
        return [(False, '%s %s: %r' % (a[0].__name__, a[1], e))]


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(os.path.join(W, 'chg'), exist_ok=True)
    places = [(s, t) for s in FIELD + SWEEP_MAPS for t in ((0,) if QUICK else (0, 1, 2))]
    jobs = [(part1, '13_Lofty_Mountain_pt_2_s3'), (part1, '7_The_Upper_Land_s3'), (part2, 0)] + [(part3, a) for a in places]
    bad = tot = 0
    log = []
    with Pool(int(os.environ.get('JOBS', '6'))) as p:      # a driver takes 330 to 400 MB: 14 at once couldn't all start (0.64)
        for r in p.imap(job, jobs):
            for good, w in r:
                tot += 1
                log.append(w)
                bad += not good
                print('ok  ' if good else 'FAIL', w)
    n3 = sum(1 for a in log if a.startswith('3 ') and ' frames shown' in a and ': 0 frames' not in a)
    if n3 < len(places) // 2:
        bad += 1
        print('FAIL too few places with the meter shown (%d of %d)' % (n3, len(places)))
    print('chargecheck: %d checks, %d failed' % (tot, bad))
    sys.exit(bool(bad))
