#!/usr/bin/env python3
"""SHADOWS under monsters and bosses (0.65; until then a flying enemy had two, and a killed one's grew as wide as the burst
it went up in): the core's packet (native/somgfx.inc) every frame against the game's records, the sprite table the
picture was drawn from and the sprites' own graphics. Every one of these fails with 0.64's driver.
Monsters, a kind at a time beside the party on a sunny field, hit, hurt and then killed:
  1. one shadow in the air: from 4 px off the ground the foot says so (no long shadow, which lay apart from the game's own oval), and the soft
     spot is that oval with a rim: its middle the record's place, half its width the oval's and 2 to 8 px more; on the ground it says nothing
     of the kind;
  2. none from the moment they die (the burst is drawn from the same record, up to 72 px wide), nor under the ghosts, whom the game gives none;
  3. whose each sprite pixel is, for the long shadow: everyone's own pixels and no others, from the records' pieces; never on a pixel that is
     no sprite; the numbers of a hit are nobody's, and so is the burst of a death; the ghosts' are theirs since 0.66 (it lights them).
Bosses, each in its room, fought and then felled:
  4. the soft spot lies over all of the oval the boss draws itself (its own characters in the sprite table, every other frame) and on its
     line; none once that hasn't been seen for 8 frames (it leaps, digs in, blows up); never one for the kinds without, but the Bramblers;
  5. back by REWIND a frame at a time it is there whenever it was in play, and from the first picture after a state load.
    python3 tests/gfx/foecheck.py [--jobs N] [--all] [--only 0,41,x104,...]        under a minute; nothing drawn. --all: every kind of monster
    (84) and every boss room (38: in 0F5 the Dark Lich waits off the picture; 0F6 has the fight), 90 s with 12 jobs. The places are shadowstates.py's, made the first time."""
import argparse, atexit, collections, os, shutil, sys, tempfile, time
from multiprocessing import get_context
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
ap = argparse.ArgumentParser(); ap.add_argument('--jobs', type=int, default=6); ap.add_argument('--all', action='store_true'); ap.add_argument('--only', default=''); ap.add_argument('-v', action='store_true'); A = ap.parse_args(); sys.argv = sys.argv[:1]
from packet import Play, own, oval, s16, s8, spots, sprites  # noqa: E402
from shadowstates import boss, foe  # noqa: E402
tempfile.tempdir = tempfile.mkdtemp(prefix='foes'); atexit.register(lambda me=os.getpid(): os.getpid() == me and shutil.rmtree(tempfile.tempdir, True))
# hoppers, fliers that never land, one that comes and goes, ghosts (9 15 29 48), one that draws nothing (50); every way there is to die
FOES = (0, 1, 3, 6, 7, 8, 9, 15, 16, 19, 23, 29, 33, 41, 48, 50, 55, 68)
GHOSTS = (9, 15, 29, 48, 50); LASTING = (32, 46, 63)                       # and the heroes' own shadows, whom nothing kills out here
# wide ovals and narrow, none at all, one that flies, one that digs in, leapers, dragons over the ground, one of sparks, one with a body before its oval
ROOMS = (0x104, 0x122, 0x0D5, 0x0E6, 0x0ED, 0x0F4, 0x0EE, 0x136, 0x16C, 0x1AE, 0x1B2, 0x04F, 0x0A6, 0x145)
OVALS = dict(zip(range(87, 128), map(int, '80448848280488440400808884288884840200800'))); GROUND = {0x73: 32, 0x75: 32, 0x77: 32, 0x6E: 42}; SIZE = (8, 16, 16, 24)


def heal(d):
    for k in range(3): d.poke(0xE182 + 512 * k, 0xE7, 3, 0xE7, 3)


def step(P, b=''):
    """The records the picture was drawn from, its packet's ints and bytes, its shift, the shadows by record"""
    m = P.d.peek(0xE000, 0x1E00); P.d.run(1, b); h, c, shift = P.packet(); return m, h, c, shift, {s[0]: s[1:] for s in spots(h) if s[0] is not None}


def monster(kind):
    P = Play(foe(kind), dual_rewind='off'); d = P.d; T = collections.Counter(); bad = []; dead = None; q = None; seen = 9
    def no(what): bad.append('kind %d, frame %d: %s' % (kind, i, what))
    for i in range(420):
        if q is None:
            m = d.peek(0xE000, 0x1E00); q = next((512 * k for k in range(3, 15) if m[512 * k] and m[512 * k + 0x180] == kind), None)
            if q is None: bad.append('kind %d is not there' % kind); break
        if i % 8 == 0:
            heal(d)
            if i < 200: d.poke(0xE182 + q, *d.peek(0xE184 + q, 2))
        if i in (110, 155): d.poke(0xE1F1 + q, 7, 0)                           # damage waiting: its number comes up over it, and a flier comes down
        if i >= 200 and dead is None and (i - 200) % 40 == 0: d.poke(0xE182 + q, 1, 0); d.poke(0xE1F1 + q, 0xE7, 3)
        m, h, c, shift, R = step(P); k = q // 512; s = R.get(k); much = s[4] if s else 0; now = m[q + 0x180]
        if dead is None and now != kind: dead = i
        if not m[q] or m[q] & 0x80 or (dead is not None and i > dead + 130): break
        if not m[q + 0x83] & 15: continue
        if dead is not None:
            if now >= 0xF9: T['dying'] += 1; T['dying with one'] += much > 0
            continue
        z = s16(m, q + 0x45); mine = oval(m, q)
        if not mine: T['no oval'] += 1; T['a shadow all the same'] += much > 0
        elif z >= 4:
            T['in the air'] += 1; T['with one there'] += much > 0
            if much and not (s[5] and s[2] == 0 and 2 <= s[3] - SIZE[m[q + 0x89] & 3] <= 8 and s[0] == s16(m, q + 0x20) - shift + 72 and s[1] == s16(m, q + 0x22)):
                T['not the oval'] += 1
                if T['not the oval'] == 1: no('%d px up, its shadow %s, the oval %d wide' % (z, s, 2 * SIZE[m[q + 0x89] & 3]))
        else: T['on the ground'] += 1; T['with one on it'] += much > 0; T['said to be in the air'] += bool(s and s[5])
        if i % 3 == 0:                                                       # whose each pixel is
            who, spr, V = np.where((c == 0xB1) | (c == 0x31), 0, c & 15), c >> 5 == 3, sprites(d);          # those two are still water (0.66), nobody's
            O = own(m, P.vram(), c.shape[1], 72 - shift, V); every = sum(a.astype(int) for a in O.values()) if O else np.zeros(c.shape, int)
            T['on no sprite'] += int((who[~spr] > 0).sum())
            for j, a in O.items():
                T['marked'] += int((who == j + 1).sum()); T['not theirs'] += int(((who == j + 1) & ~a).sum())
                if j < 3 or m[512 * j + 0x180] < 0xF9: T['theirs'] += int((a & (every == 1) & spr).sum()); T['unmarked'] += int((a & (every == 1) & spr & (who != j + 1)).sum())
            T['looks at a number'] += any(o[3] in (0xC8, 0xCA, 0xCC) and o[1] < 224 for o in V); T['pixels of nobody'] += int((spr & (every == 0) & (who == 0)).sum())
    d.close(); n = T['in the air'] + T['on the ground']
    if kind in GHOSTS: bad += ['kind %d: the game gives it no oval, but it was seen with one' % kind] * (n > 0) + ['kind %d: hardly seen' % kind] * (T['no oval'] < 100)
    elif T['with one there'] + T['with one on it'] < .85 * n or n < 100: bad.append('kind %d: a shadow in %d of %d frames alive' % (kind, T['with one there'] + T['with one on it'], n))
    if T['dying'] < 10 and kind not in LASTING: bad.append('kind %d: not seen dying (%s)' % (kind, dead))
    bad += ['kind %d: %s in %d frames' % (kind, w, T[w]) for w in ('dying with one', 'a shadow all the same', 'not the oval', 'said to be in the air') if T[w]]
    if T['on no sprite'] or T['not theirs'] > .01 * T['marked'] or T['unmarked'] > .01 * T['theirs']: bad.append('kind %d: whose the pixels are: %d of %d marked are not theirs, %d of %d not marked, %d on no sprite' % (kind, T['not theirs'], T['marked'], T['unmarked'], T['theirs'], T['on no sprite']))
    return kind, T, bad


def pieces(O, w, x, g):
    """Which pieces of its own oval are there: {the place from the left: its line}. 64 px wide: 6 8 8 6, 32: 4 4 or 2 2 in the middle two"""
    G = {}
    for o in O:
        i, e = divmod((o[0] - x + 40) % 512, 16)
        if i < 4 and 6 <= e <= 10 and o[3] == (w if i in (1, 2) else 6 if w == 8 else -1) and 7 <= s8((g - o[1]) & 255) <= 13: G[i] = o[1]
    return G


def room(m):
    P = Play(boss(m)); d = P.d; T = collections.Counter(); bad = []; gone = {}; F = []; done = False; kinds = set()
    for i in range(640):
        e = d.peek(0xE000, 0x1E00); B = [512 * k for k in range(3, 15) if e[512 * k] and 87 <= e[512 * k + 0x180] < 128]
        if i % 8 == 0:
            heal(d)
            if i >= 260:
                for q in B: d.poke(0xE182 + q, 0, 0)
        ctl = d.u8(0xD9); p = 512 * (0 if ctl & 1 else 1 if ctl & 2 else 2); b = 'B' if i % 50 < 2 else ''
        if B and i < 260 and not b: dx, dy = min(((s16(e, q + 2) - s16(e, p + 2), s16(e, q + 4) - s16(e, p + 4)) for q in B), key=lambda v: abs(v[0]) + abs(v[1])); b = ('R' if dx > 6 else 'L' if dx < -6 else '') + ('D' if dy > 6 else 'U' if dy < -6 else '')
        e, h, c, shift, R = step(P, b); O = sprites(d); now = set()
        F.append({k: s[4] for k, s in R.items()}); T['off the field'] += not h[3] & 1; T['feet off the field'] += len(R) if not h[3] & 1 else 0
        for q in B:
            k = q // 512; kind = e[q + 0x180]; x, g = s16(e, q + 0x20), s16(e, q + 0x22) + GROUND.get(kind, 0); w = OVALS.get(kind); s = R.get(k); much = s[4] if s else 0
            if w is None or not h[3] & 1 or e[q] & 0x80 or not e[q]: continue
            now.add(k); G = pieces(O, w, x, g) if w else {}; mine = 1 in G or 2 in G; gone[k] = 0 if mine else gone.get(k, 20 if i > 8 else 3) + 1
            if not (-60 < x < 316 and 14 < g < 214) or not h[9]: continue        # off the picture, or it is dark
            kinds.add(kind)
            if not w: T['with no oval'] += 1; T['a spot all the same'] += much > 0 and kind != 0x67; T['Bramblers with one'] += much > 0 and kind == 0x67; continue
            if gone[k] <= 2:
                T['the oval seen'] += 1; T['no spot'] += much != 7; a, z = x - (32 if w == 8 else 16) - shift + 72, x + (32 if w == 8 else 16) - shift + 72
                if much and mine: T['not over it'] += s[0] + s[2] - s[3] - 1 > a + 1 or s[0] + s[2] + s[3] + 1 < z - 1; T['off its line'] += not 0 <= s[1] - (list(G.values())[0] + 8) <= 5
            elif gone[k] >= 8: T['the oval gone'] += 1; T['a spot left'] += much > 0
        for k in set(gone) - now: gone.pop(k)
        if not done and 120 <= i < 260 and any(F[-1].get(k) == 7 and OVALS.get(e[512 * k + 0x180]) for k in now):      # back 30 frames, and from a state
            done = True; k = next(k for k in now if F[-1].get(k) == 7 and OVALS.get(e[512 * k + 0x180])); d.sync()
            for j in range(1, 31): d.cmd('rw 1', True); v = {s[0]: s[5] for s in spots(P.packet()[0])}.get(k, 0); T['steps back'] += 1; T['blinks going back'] += F[-1 - j].get(k, 0) > 0 and not v
            st = os.path.join(P.t, 's.st'); d.save(st); L = [step(P)[4].get(k, (0,) * 6)[4] for _ in range(6)]; d.load(st); L2 = [step(P)[4].get(k, (0,) * 6)[4] for _ in range(6)]; T['pictures after a load'] += 6; T['none after a load'] += sum(a > 0 and not b for a, b in zip(L, L2)); gone = dict.fromkeys(gone, 3)
    d.close(); own_ = [v for v in kinds if OVALS[v]]
    if not kinds and T['off the field'] < 300 or (own_ and T['the oval seen'] < 60): bad.append('room %03x: too little seen of it: %s' % (m, dict(T)))      # (three rooms are mode 7: no field, no shadows)
    if own_ and not done: bad.append('room %03x: never a moment to go back from' % m)
    if T['no spot'] > 3: bad.append('room %03x: no whole shadow in %d of %d frames with its oval there' % (m, T['no spot'], T['the oval seen']))
    bad += ['room %03x: %s in %d frames' % (m, w, T[w]) for w in ('a spot all the same', 'not over it', 'off its line', 'a spot left', 'blinks going back', 'none after a load', 'feet off the field') if T[w]]
    return m, T, bad


def one(job):
    f, n = job
    try: return (f.__name__, *f(n))
    except Exception as x: return f.__name__, n, collections.Counter(), ['%s %s: %r' % (f.__name__, n, x)]


if __name__ == '__main__':
    t0 = time.time(); import camcheck  # noqa: E402  (its list of rooms, once for all)
    J = [(room, m) for m in ([m for m in sorted(camcheck.rooms()) if m != 0x0F5] if A.all else ROOMS)] + [(monster, k) for k in (range(84) if A.all else FOES)]
    if A.only: J = [(room, int(s[1:], 16)) if s[0] == 'x' else (monster, int(s)) for s in A.only.split(',')]
    with get_context('fork').Pool(A.jobs, maxtasksperchild=1) as p: R = list(p.imap_unordered(one, J))
    fails = [b for r in sorted(R, key=lambda r: r[:2]) for b in r[3]]; M, B = (sum((r[2] for r in R if r[0] == n), collections.Counter()) for n in ('monster', 'room')); t = lambda T, *n: tuple(T[q] for q in n)
    if A.v:
        for r in sorted(R, key=lambda r: r[:2]): print('x%03x' % r[1] if r[0] == 'room' else r[1], dict(r[2]))
    if M:
        print('%d kinds of monster. In the air %d frames, a shadow in %d, not the oval in %d; on the ground %d; dying %d, with a shadow %d; with no oval %d, with a shadow %d' % (sum(r[0] == 'monster' for r in R), *t(M, 'in the air', 'with one there', 'not the oval', 'on the ground', 'dying', 'dying with one', 'no oval', 'a shadow all the same')))
        print('whose the pixels are: %d marked, %d of them not theirs; %d of %d not marked; %d on no sprite; a number up in %d looks, %d pixels nobody\'s' % t(M, 'marked', 'not theirs', 'unmarked', 'theirs', 'on no sprite', 'looks at a number', 'pixels of nobody'))
        if not A.only and (M['in the air'] < 300 or M['looks at a number'] < 60 or M['pixels of nobody'] < 1000): fails.append('too little seen of the monsters')
    if B:
        print('%d boss rooms. The oval there %d frames, no whole shadow in %d, not over all of it in %d, off its line in %d; the oval gone %d, a shadow left in %d; no oval ever %d, a shadow in %d (Bramblers %d); %d steps back, %d blinks; %d pictures after a load, %d without' % (
            sum(r[0] == 'room' for r in R), *t(B, 'the oval seen', 'no spot', 'not over it', 'off its line', 'the oval gone', 'a spot left', 'with no oval', 'a spot all the same', 'Bramblers with one', 'steps back', 'blinks going back', 'pictures after a load', 'none after a load')))
        if not A.only and (B['the oval gone'] < 200 or B['with no oval'] < 300 or B['steps back'] < 200): fails.append('too little seen of the bosses')
    for f in fails[:30]: print('FAIL', f)
    print('%d places, %d failed, %.0f s' % (len(R), len(fails), time.time() - t0)); sys.exit(1 if fails else 0)
