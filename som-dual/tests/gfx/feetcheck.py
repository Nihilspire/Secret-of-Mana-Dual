#!/usr/bin/env python3
"""SHADOWS (0.61): the feet in the core's packet (native/somgfx.inc) are where everyone stands in the picture. Test saves played
by a bot, at 72, 40 and 0 a side, among them places at a map's edge, where the picture is moved (the sprite shift):
  1. every foot is a record's (+$20/+$22) of the frame before, less the shift; everyone the picture shows has one, a parked
     record none;
  2. the picture agrees: whoever stands on the ground (+$45 is 0) and isn't behind a tree or off the screen has their lowest
     sprite pixels 3 px under the record's place, give or take 1, for at least 95%;
  3. the reach holds them: at least 95% have no sprite pixel of their own pieces outside it;
  4. (0.62) the first picture after a state is loaded has the feet of that state, and each step of REWIND the very packet the
     moment had (0.61: the feet of the picture before the jump, for one picture);
  5. (0.62) nobody the picture doesn't show has a foot. A scene can hide somebody and keep their record going (the opening's
     log, the ending): 0.61 laid a shadow there under nobody. Seen in play: the sprite table the picture was drawn from has none
     of their pieces.
0.64: how each shadow lies (ints 26-31; the places are shadowstates.py's, made the first time). An older driver is measured by the
middle of the reach, which is where its renderer drew the spot (0.63's fails all three):
  6. the soft spot is under the figure: its middle within 4 px of the lowest rows' own, for at least 95%; and it never moves over 2 px
     from one picture to the next under a merchant who dances on the spot;
  7. walking and running on open ground, all four ways, it swings 2 px at most from side to side under each hero;
  8. through a door as the picture goes dark: until it is taken everybody has all of their shadow; going up into a wall it only gets
     less, a step at a time, and nobody the wall hides has any; on a way out in the open everybody keeps it;
  9. whoever stands behind something wide, a tent, a counter, a tree, has as much of a shadow as their feet show: how many of the pixels
     of their lowest 10 rows something in front covers on the picture, worked out here from the sprite table and the sprites' own
     graphics. Behind something small (a fire, a post: under a square and a half of the three beside them) they have all of it.
0.65: whom the game gives no oval on the ground (a ghost, somebody dying) has a foot and none of a shadow, and a boss's place is on the
ground under it; the rest about monsters and bosses is foecheck.py's.
    python3 tests/gfx/feetcheck.py [--samples N] [--jobs N]        under a minute; nothing drawn"""
import argparse, atexit, concurrent.futures as cf, glob, os, random, shutil, sys, tempfile, threading, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
import dualdrive  # noqa: E402
from shadowstates import place, PLACES  # noqa: E402
from packet import oval, spots, sprites, tile  # noqa: E402
tempfile.tempdir = tempfile.mkdtemp(prefix='feet'); atexit.register(shutil.rmtree, tempfile.tempdir, True)   # every work folder of the run in one, gone at its end: /tmp is memory in WSL
S = os.path.expanduser('~/som-work/states/')
ap = argparse.ArgumentParser(); ap.add_argument('--samples', type=int, default=24); ap.add_argument('--jobs', type=int, default=4); ap.add_argument('--spread', action='store_true'); A = ap.parse_args()
s16 = lambda r, a: int(np.frombuffer(r[a:a + 2], '<i2')[0]); s8 = lambda v: v - 256 if v > 127 else v
HIDDEN = ('newgame/log3841', 'newgame/afterstart', 'ending/m06b_f24573', 'ending/m06c_f09508', 'ending/m093_f10534', 'ending/m096_f08890', 'ending/m008_f00881')
STATES = sorted(glob.glob(S + 'srm/*_s1.st') + glob.glob(S + 'srm/*_s3.st'))


def shown(m, q, O):
    """Is one of this record's pieces among the sprites the picture was drawn from: the same character, x, and about y."""
    x, y = s16(m, q + 0x20), s16(m, q + 0x22) - s8(m[q + 0x45]); P = [q + 0x90 + 4 * j for j in range(m[q + 0x83] & 15)]
    return any((o[0] - x - s8(m[p])) % 512 == 0 and o[3] & 255 == m[p + 2] and -8 <= s8((y + s8(m[p + 1]) - o[1]) & 255) <= 24 for p in P for o in O)


def hides(m, v, O, c, q, X):
    """How much of record q's lowest 10 rows something wide in front of it covers on the picture (0 to 1), and the pixels asked: from the
    sprites drawn for its pieces (their own x and y) and the graphics in video memory; less where little of the ground beside its feet is
    covered (none under 35% of 48 x 10 px, all of it from 55% on). 1 for somebody with no pixels at all. None where a piece isn't drawn."""
    x, y, z, P = s16(m, q + 0x20), s16(m, q + 0x22), s8(m[q + 0x45]), set(); L = [(s8(m[p]), s8(m[p + 1]), m[p + 2], m[p + 3]) for p in range(q + 0x90, q + 0x90 + 4 * (m[q + 0x83] & 15), 4)]
    D = [[(s8((y + dy - z - o[1]) & 255), o) for o in O if (o[0] - x - dx) % 512 == 0 and o[3] & 255 == ch] for dx, dy, ch, at in L]; n = [e[0] for v_ in D for e in v_ if -8 <= e[0] <= 24]
    if not n: return None
    high = max(sorted(set(n)), key=n.count)                                  # a twin right behind has the same characters: the height most pieces are at
    for (dx, dy, ch, at), v_ in zip(L, D):
        o = next((e[1] for e in v_ if e[0] == high), None)
        if o is None: return None
        oy = o[1] - 256 * (o[1] > 239); P |= {(oy + j, X + dx + i) for j, i in zip(*map(np.ndarray.tolist, np.nonzero(tile(v, ch, at))))}
    if not P: return 1., 99
    low = max(p[0] for p in P); k = [int(c[p]) for p in P if p[0] > low - 10 and 0 <= p[0] < 224 and 0 <= p[1] < c.shape[1]]; k = [e for e in k if e != 4]
    y = s16(m, q + 0x22); g = c[max(0, y - 6):max(0, y + 4), max(0, X - 24):max(0, X + 24)]; g = g[g != 4]; wide = ((g == 2).mean() - .35) / .2 if g.size else 0
    return (min(sum(e == 2 for e in k) / len(k), max(0., float(wide))), len(k)) if k else None


def agrees(share, much):
    """All of the shadow to 3 tenths hidden, none from 8 on, a step in 7 each way let be."""
    return min(7, max(0, 14 * (.7 - share))) - 1.01 <= much <= min(7, max(0, 14 * (.9 - share))) + 1.01


class Play:
    """One of shadowstates.py's places, a frame at a time."""
    def __init__(self, name):
        self.t = tempfile.mkdtemp(prefix='feet'); self.st = place(name); self.d = dualdrive.Drive(opts={'dual_wide': 'on', 'bsnes_mode7_widescreen': '72px', 'dual_oc': 'on', 'dual_allies': 'on', 'dual_gfx': 'on', 'dual_rewind': 'on'}, savedir=self.t); self.d.run(2); self.again()

    def again(self): self.d.load(self.st); self.d.run(2)

    def step(self, b=''):
        """The records the picture was drawn from, the packet's ints and classes, and the shadows by record; None off the field."""
        m = self.d.peek(0xE000, 0x1E00); self.d.run(1, b); g = os.path.join(self.t, 'g'); self.d.cmd('gfx ' + g, True); p = open(g, 'rb').read(); h = np.frombuffer(p[:128], np.int32); w = int(h[1])
        if not h[3] & 1: return None
        shift = int(self.d.cmd('hpbars', True).split()[1]); R = {}
        for k, x, y, *s in spots(h):
            if k is None: k = next((j for j in range(15) if j not in R and m[512 * j] and not m[512 * j] & 0x80 and s16(m, 512 * j + 0x20) - shift + 72 == x and s16(m, 512 * j + 0x22) == y), None)
            if k is not None: R[k] = (x, y, *s)
        return m, h, np.frombuffer(p[128:128 + w * 224], np.uint8).reshape(224, w) >> 5, R


def dance(name):
    """6: the merchants (kind $CF) turning on the spot: how often seen, in how many poses, the furthest their spot goes in one picture"""
    P = Play(name); was, far, poses, n = {}, 0, set(), 0
    for i in range(150):
        q = P.step()
        for k, (x, y, mid, half, much, air) in (q[3] if q else {}).items():
            r = q[0][512 * k:512 * k + 512]
            if r[0x180] != 0xCF: continue
            n += 1; poses.add(r[0x90:0x90 + 4 * (r[0x83] & 15)]); far = max(far, abs(mid - was[k][1])) if k in was and was[k][0] == r[2:6] else far; was[k] = r[2:6], mid
    P.d.close(); return name, n, len(poses), far


def steps(name):
    """7: [(running, hero, the spot's swing from side to side)] for every hero who went 24 px or more"""
    P = Play(name); out = []
    for run in (0, 1):
        P.again(); T = {}
        for i in range(60 if run else 80):
            if run: P.d.poke(0xE1ED, 0)                                      # the gauge full: they run on
            q = P.step(PLACES[name][3] + 'A' * run)
            for k in range(3):
                if q and i >= 12 and k in q[3]: T.setdefault(k, []).append((s16(q[0], 512 * k + 2), s16(q[0], 512 * k + 4), q[3][k][2]))
        for k, v in T.items():
            if len(v) > 20 and abs(v[-1][0] - v[0][0]) + abs(v[-1][1] - v[0][1]) >= 24: out.append((run, k, float(np.ptp([u[2] for u in v]))))
    P.d.close(); return name, out


def ways(name):
    """8: (looks at a hero, looks at one the wall hides, what was wrong)"""
    P = Play(name); at = P.d.u16(0xDC) & 511; took, was, last, bad, n, hid = None, {}, {}, [], 0, 0; into = name.startswith('in')
    for i in range(260):
        q = P.step(PLACES[name][3] if took is None else '')
        if took is None and P.d.u16(0xDC) & 511 != at: took = i
        if took is None and i > 130: bad.append('the door never taken'); break
        if took is not None and (q is None or q[1][8] < 10 or i > took + 100): break
        for k in range(3):
            if not q or k not in q[3]: continue
            x, y, mid, half, much, air = q[3][k]; shows = int((q[2][max(0, y - 40):max(0, y + 3), max(0, x - 14):max(0, x + 14)] == 3).sum()); f = '%+d hero %d (%d px of them show): shadow %d of 7' % (i - (took or 999), k, shows, much); n += 1
            if (took is None or not into) and much < 7:                      # only somebody whose feet go out of sight behind something
                u = hides(q[0], P.d.dump(os.path.join(P.t, 'm'))[0x20000:0x30000], sprites(P.d), q[2], 512 * k, x)
                if u is None or not agrees(u[0], much): bad.append(f + ', their feet hidden by %s' % (u and round(u[0], 2)))
            if into and took is not None:
                if much > was.get(k, 7) or much < was.get(k, 7) - 4: bad.append(f + ', was %d' % was.get(k, 7))
                if shows < 40: hid += 1; bad += [f] * (much > 0)
            was[k] = much
    if into and took is not None and sum(v == 0 for v in was.values()) < 2: bad.append('at the dark the heroes still have %s of 7' % was)
    P.d.close(); return name, n, hid, bad


def one(job):
    st, ws = job; n = os.path.basename(st)[:-3]; t = tempfile.mkdtemp(prefix='feet'); rnd = random.Random(sum(map(ord, n)))
    d = dualdrive.Drive(opts={'dual_wide': 'on' if ws else 'off', 'bsnes_mode7_widescreen': '%dpx' % ws, 'dual_oc': 'on', 'dual_gfx': 'on'}, savedir=t)
    r = dict(fail=[], feet=0, stood=0, near=0, held=0, boxes=0, shifts=set(), air=0, bare=0, kept=0, unseen=0, under=0, alone=0, asked=0, hid=0, some=0, cover=[])
    try:
        d.run(2); d.load(st); d.run(20); f, g = os.path.join(t, 'm'), os.path.join(t, 'g')
        for i in range(A.samples):
            d.run(rnd.choice((7, 12, 19)), rnd.choice(['U', 'D', 'L', 'R', 'B', 'UB', 'LB', 'RB', 'Y', '', 'A'])); m = d.dump(f)
            d.run(1); d.cmd('gfx ' + g, True); b = open(g, 'rb').read(); shift = int(d.cmd('hpbars', True).split()[1]); O = sprites(d)
            h = np.frombuffer(b[:128], np.int32); w = int(h[1]); c = np.frombuffer(b[128:128 + w * 224], np.uint8).reshape(224, w) >> 5
            got = [((v & 2047) - 512, (v >> 11 & 1023) - 256, (v >> 21 & 31) * 2, (v >> 26 & 31) * 2) for v in map(int, h[11:26]) if v]
            if not h[3] & 1:
                if got: r['fail'].append('%s %d: feet off the field' % (n, i))
                continue
            r['shifts'].add(shift); left = list(got); v = d.dump(f)[0x20000:0x30000]; S6 = spots(h)
            for k in range(15):
                q = 0xE000 + k * 0x200; on = m[q] and not m[q] & 0x80; x, y = s16(m, q + 0x20), s16(m, q + 0x22); X = x - shift + ws; num = m[q + 0x83] & 15
                boss = k >= 3 and 87 <= m[q + 0x180] < 128; bare = k >= 3 and not boss and not oval(m, q) and (m[q + 0x180] < 87 or m[q + 0x180] >= 0xF9)
                if boss: y += {0x73: 32, 0x75: 32, 0x77: 32, 0x6E: 42}.get(m[q + 0x180], 0)
                if not on or not (num or boss) or not (x or y) or X < -64 or X > w + 64 or y < -32 or y > 288: continue
                hit = [p for p in left if p[0] == X and p[1] == y]
                see = not boss and shown(m, q, O)
                if not hit:
                    if see: r['fail'].append('%s %d: record %d at %d,%d has no foot: %s' % (n, i, k, X, y, got))
                    r['unseen'] += 1; continue
                p = hit[0]; left.remove(p); r['feet'] += 1; r['kept'] += not see and not boss; much = next(s[5] for s in S6 if s[0] in (k, None) and s[1:3] == p[:2])
                if bare:
                    r['bare'] += 1
                    if much: r['fail'].append('%s %d: record %d (kind %02x) at %d,%d has %d of 7 of a shadow, the game gives it none' % (n, i, k, m[q + 0x180], X, y, much))
                if boss or not num or bare: continue
                dx = [s8(m[q + 0x90 + 4 * j]) for j in range(num)]; r['boxes'] += 1; r['held'] += -min(dx) <= p[2] + 1 and max(dx) + 16 <= p[3] + 1
                if m[q + 0x45]: r['air'] += 1; continue
                u = hides(m, v, O, c, q, X) if k > 2 or m[0xE7] else None        # (a hero going into a door has a rule of their own: 8)
                if u and u[1] >= 24:
                    r['asked'] += 1; r['hid'] += u[0] >= .8; r['some'] += .3 < u[0] < .8
                    if not agrees(u[0], much): r['cover'].append('%s %d: record %d at %d,%d has %d of 7 of a shadow, their feet hidden by %.2f' % (n, i, k, X, y, much, u[0]))
                if '/shadows/' in st: continue                         # (one monster there, seen all the while, hangs 5 px under its place)
                if X < 12 or X > w - 12 or y < 30 or y > 212 or any(abs(o[0] - X) < 18 and -14 < o[1] - y < 34 for o in got if o is not p): continue
                box = c[y - 26:y + 10, X - 8:X + 9]
                if np.isin(box, (2, 4, 5)).mean() > .02: continue        # behind a tree, a window, in water
                rows = np.nonzero((box == 3).sum(1) >= 2)[0]
                if len(rows) < 8 or rows[-1] > 32: continue              # not drawn this frame (hit, or the game's flicker), or something else goes on below
                r['stood'] += 1; e = int(rows[-1]) - 25; r['near'] += abs(e - 3) <= 1; r.setdefault('off', []).append(e)
                if any(abs(o[0] - X) < 48 and abs(o[1] - y) < 40 for o in got if o is not p) or X < 24 or X > w - 24: continue
                low = np.nonzero((c[y + e - 9:y + e + 1, X - 22:X + 22] == 3).any(0))[0]; mid = next(s[3] for s in S6 if s[0] in (k, None) and s[1:3] == p[:2]); r['alone'] += 1; r['under'] += abs((low[0] + low[-1] + 1) / 2 - 22 - mid) <= 4
            if left: r['fail'].append('%s %d: feet that are nobody\'s: %s' % (n, i, left))
    finally: d.close()
    return r


def hidden(st):
    """5: the scenes with somebody in play whom they don't draw. Frame by frame: a foot for nobody unseen for longer than 4."""
    t = tempfile.mkdtemp(prefix='feet'); d = dualdrive.Drive(opts={'dual_wide': 'on', 'bsnes_mode7_widescreen': '72px', 'dual_oc': 'on', 'dual_gfx': 'on'}, savedir=t); bad, seen, none = [], 0, 0
    f, g = os.path.join(t, 'm'), os.path.join(t, 'g'); gone = {}
    try:
        d.run(2); d.load(S + st + '.st'); d.run(2)
        for i in range(40):
            m = d.dump(f); d.run(1); d.cmd('gfx ' + g, True); h = np.frombuffer(open(g, 'rb').read()[:128], np.int32); shift = int(d.cmd('hpbars', True).split()[1]); O = sprites(d)
            got = {((v & 2047) - 512, (v >> 11 & 1023) - 256) for v in map(int, h[11:26]) if v}; may, must = set(), set()
            for k in range(15):
                q = 0xE000 + k * 0x200; x, y = s16(m, q + 0x20), s16(m, q + 0x22); X = x - shift + 72
                if not m[q] or m[q] & 0x80 or not m[q + 0x83] & 15 or not (x or y) or X < -64 or X > 464 or y < -32 or y > 288: gone.pop(k, None); continue
                gone[k] = 0 if shown(m, q, O) else gone.get(k, 9) + 1
                if gone[k] <= 4: may.add((X, y))
                if not gone[k]: must.add((X, y))
                none += gone[k] > 4
            if h[3] & 1 and not must <= got <= may: bad.append('%s, frame %d: feet %s, drawn %s' % (st, i, sorted(got), sorted(must)))
            seen += len(got)
    finally: d.close()
    return seen, none, bad


def jumps():
    """4: loads and steps back."""
    t = tempfile.mkdtemp(prefix='feet'); d = dualdrive.Drive(opts={'dual_wide': 'on', 'bsnes_mode7_widescreen': '72px', 'dual_oc': 'on', 'dual_gfx': 'on', 'dual_rewind': 'on'}, savedir=t); bad, seen, back = [], 0, 0
    f, g = os.path.join(t, 'm'), os.path.join(t, 'g')
    def packet(): d.cmd('gfx ' + g, True); return open(g, 'rb').read()
    try:
        d.run(2)
        for st in STATES:
            n = os.path.basename(st)[:-3]; d.load(st); m = d.dump(f); d.run(1); h = np.frombuffer(packet()[:128], np.int32); w = int(h[1]); O = sprites(d)
            if not h[3] & 1: continue
            boss = [k for k in range(3, 15) if 87 <= m[0xE180 + k * 0x200] < 128]; got = {s[1:3] for s in spots(h) if s[0] not in boss}; shift = int(d.cmd('hpbars', True).split()[1]); want = set()
            for k in range(15):
                q = 0xE000 + k * 0x200; x, y = s16(m, q + 0x20), s16(m, q + 0x22); X = x - shift + 72
                if k not in boss and m[q] and not m[q] & 0x80 and m[q + 0x83] & 15 and shown(m, q, O) and (x or y) and -64 <= X <= w + 64 and -32 <= y <= 288: want.add((X, y))
            seen += len(want)
            if got != want: bad.append('%s loaded: feet %s, the state\'s %s' % (n, sorted(got), sorted(want)))
        for st in [s for s in STATES if 'Lofty' in s or 'Upper' in s][:4]:
            d.load(st); d.run(40, 'R'); P = []
            for i in range(30): d.run(1); P.append(packet())
            off = 0
            for i in range(1, 16): d.cmd('rw 1', True); off += packet() != P[30 - i]; back += 1
            if off: bad.append('%s: %d of 15 steps back have another packet than their moment had' % (os.path.basename(st)[:-3], off))
        d.load(place('in_083')); at = d.u16(0xDC); P = []                    # and back out of a door, while the picture goes dark
        while d.u16(0xDC) == at and len(P) < 130: d.run(1, 'U'); P.append(packet())
        for i in range(24): d.run(1); P.append(packet())
        off = 0
        for i in range(1, 21): d.cmd('rw 1', True); off += packet() != P[-i]; back += 1
        if off: bad.append('at a door: %d of 20 steps back say something else than their moment said' % off)
    finally: d.close()
    return seen, back, bad


t0 = time.time(); J = [(s, 72) for s in STATES] + [(s, w) for w in (40, 0) for s in STATES[::4]]
with cf.ThreadPoolExecutor(A.jobs + 1) as ex:
    J += [(s, 72) for s in ex.map(place, PLACES)]; far = ex.submit(jumps); H = [ex.submit(hidden, s) for s in HIDDEN]; N = [[ex.submit(f, n) for n in PLACES if n.startswith(k)] for f, k in ((dance, 'spin'), (steps, 'open'), (ways, ('in', 'out')))]
    R = list(ex.map(one, J)); seen, back, jbad = far.result(); H = [q.result() for q in H]; DN, SP, WY = [[q.result() for q in v] for v in N]
T = {k: sum(r[k] for r in R) for k in ('feet', 'stood', 'near', 'held', 'boxes', 'air', 'bare', 'kept', 'unseen', 'under', 'alone', 'asked', 'hid', 'some')}; fails = [f for r in R for f in r['fail']]
off = np.array([e for r in R for e in r.get('off', [])]); sh = sorted(set().union(*(r['shifts'] for r in R)))
print('%d plays; %d feet, all a record\'s: %s; %d of them without a shadow in the game; shifts seen %s' % (len(J), T['feet'], not fails, T['bare'], sh))
print('standing in the open %d: the lowest pixels 3 px under the foot, give or take 1, %.1f%% (middle %d, 5%%-95%% %d to %d); in the air %d; the reach holds %.1f%% of %d' % (
    T['stood'], 100 * T['near'] / max(1, T['stood']), np.median(off) if len(off) else 0, *(np.percentile(off, (5, 95)) if len(off) else (0, 0)), T['air'], 100 * T['held'] / max(1, T['boxes']), T['boxes']))
if T['feet'] < 1000 or T['stood'] < 120 or len(sh) < 2: fails.append('too little seen')
if T['near'] < .95 * T['stood']: fails.append('the feet are off the picture')
if T['held'] < .95 * T['boxes']: fails.append('the reach is too short')
print('loads: %d feet in the first picture; %d steps back; %d wrong' % (seen, back, len(jbad))); fails += jbad
if seen < 60 or back < 45: fails.append('too few loads or steps back')
print('not drawn: in play %d times somebody without a foot, %d with one kept over a few frames; in %d scenes %d feet, %d times nobody there and no foot; %d wrong' % (T['unseen'], T['kept'], len(H), sum(q[0] for q in H), sum(q[1] for q in H), sum(len(q[2]) for q in H)))
fails += [b for q in H for b in q[2]]
if T['kept'] > .02 * T['feet']: fails.append('feet for people the picture does not show')
if sum(q[1] for q in H) < 100: fails.append('too few scenes with somebody hidden')
print('the soft spot under the lowest rows, give or take 4 px: %.1f%% of %d; merchants on the spot: %s' % (100 * T['under'] / max(1, T['alone']), T['alone'], ', '.join('%s %d looks, %d poses, %g px in a picture' % q for q in DN)))
if T['alone'] < 60 or any(q[1] < 100 or q[2] < 4 for q in DN): fails.append('too little seen of the soft spot')
if T['under'] < .95 * T['alone']: fails.append('the soft spot is not under the figures')
fails += ['%s: the spot jumps %g px under somebody turning on the spot' % (q[0], q[3]) for q in DN if q[3] > 2]
for run in (0, 1): print('%s: the spot swings %s' % ('running' if run else 'walking', ', '.join('%s %g px at most (%d heroes)' % (n[5:], max([v[2] for v in L if v[0] == run], default=-1), sum(v[0] == run for v in L)) for n, L in SP)))
if any(not any(v[0] == run for v in L) for n, L in SP for run in (0, 1)): fails.append('too few steps seen')
fails += ['%s, hero %d %s: the spot swings %g px' % (n, k, 'running' if run else 'walking', w) for n, L in SP for run, k, w in L if w > 2]
print('doors: %d looks at a hero, %d at one the wall hides; %d wrong' % (sum(q[1] for q in WY), sum(q[2] for q in WY), sum(len(q[3]) for q in WY))); fails += ['%s %s' % (q[0], b) for q in WY for b in q[3][:3]]
if sum(q[2] for q in WY) < 100: fails.append('too few heroes behind a wall')
cov = [f for r in R for f in r['cover']]; print('behind something: %d looks, the feet hidden in %d, partly in %d; %d shadows not as much as their feet show' % (T['asked'], T['hid'], T['some'], len(cov))); fails += cov[:6]
if T['hid'] < 40 or T['some'] < 40: fails.append('too few behind something')
for f in fails[:24]: print('FAIL', f)
if '--spread' in sys.argv: print(dict(zip(*[x.tolist() for x in np.unique(off, return_counts=True)])))
print('%d failed, %.0f s' % (len(fails), time.time() - t0)); sys.exit(1 if fails else 0)
