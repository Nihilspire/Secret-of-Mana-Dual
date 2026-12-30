#!/usr/bin/env python3
"""The QUALITY OF LIFE options of Dual 0.54, and 0.55's CENTERED CAMERA (its own test is camcheck.py; here opts and racam) (native/somqol.inc), set as the app sets them, each played from the same state
with it off and on: with it off the original's behaviour must show, with it on it must not.
  opts    nothing but BUG FIXES' bytes at the title, all in the field, the game's own back when off
  mp      MP ON LEVEL UP: a level gained by a kill fills MP too; HP and levels as without it
  magic   EQUAL MAGIC EXP: a cast on a map with the weapons away gains what one gains on a hostile map (2 -> 4), a hostile map
          the same as before
  run     FREE RUNNING: a run costs the gauge nothing with no monster near, what it did with one near; a swing the same
  cancel  BUG FIXES: damage on its way when an item is used still lands
  rope    BUG FIXES: the Magic Rope is used by who opened the ring, also with the boy busy
  save    BUG FIXES: a save made while confused loads with the controls right and the button layout kept
  conf    BUG FIXES: confused, the ring turns the right way, walking stays reversed; button layouts act the same
  charge  BUG FIXES: a charge goes when the weapon is changed
  boss    BUG FIXES: Mantis Ant's fall and what follows end as without them
  hold    (0.72) BUG FIXES: a boss just felled, and Cure Water sent off 90, 50, 30 and 5 frames before the scene that follows, or
          none: with them off the scene hangs for good if the spell is still on its way as it begins, with them on never; a spell
          at work is waited for as without them, a dropped one costs no MP; one that hangs comes free with the option turned on,
          and she casts again after it. Seven rooms; HOLD=all takes every boss's (38, about a minute; three have no such scene)
  ra      RetroAchievements: the addresses of its code notes ("..\\..\\Ram Addresses.txt", RetroAchievements' own list for the
          game, WRAM as the notes count it). (1) what the options' own code writes, read off its bytes, against the notes;
          (2) all four options on against off, the same presses at eight saves, nothing of theirs triggered: every noted
          address the same, all the way; the battery RAM the same
  racam   the same for CENTERED CAMERA, whose camera differs by design: walked up and down at the same eight saves, which noted
          addresses differ, against those that say where the picture is; and it stores nothing in work memory at all
Needs the DUAL_TRACE driver. The parts run side by side, about a minute.
    python3 tests/qolfix.py [part ...]
"""
import glob, os, re, sys, traceback
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, 'gfx')]
from dualdrive import Drive, W  # noqa: E402
from warp import warp  # noqa: E402

NEW = ('mp', 'magic', 'run', 'fix')
ALL = NEW + ('camera',)
HOSTILE, PEACE = '13_Lofty_Mountain_pt_2_s3', '13_Lofty_Mountain_pt_2_s1'
UPPER, PURE, PALACE = '7_The_Upper_Land_s3', '15_Pure_Land_s1', '14_Mana_Palace_s1'
TMP = os.path.join(W, 'qolfix')
os.makedirs(TMP, exist_ok=True)
SITES = {'mp': [(0x44D3, 'bd84e19d82e1')], 'magic': [(0x104DF6, '30')], 'run': [(0xB788, '69329dede1')],
         'fix': [(0x550C, '9ef1e19ef2e1'), (0x586A, '1e'), (0x1DC48, 'adf319'), (0xA978F, '03'), (0x758DC, 'bf006030'),
                 (0x9476, '85028a29c0'), (0xEA67, '9968e0eb'), (0x2B05D, 'f0073005bd60e0d029')],
         'camera': [(0xD951, 'c94800'), (0xD958, 'c9b000')]}


def mk(on=(), **o):
    q = {'dual_oc': 'on', 'dual_allies': 'on', 'dual_wide': 'on'}
    q.update({'dual_qol_' + k: 'on' for k in on})
    q.update(o)
    return Drive(opts=q)


def ld(d, s, n=60):
    d.load(os.path.join(W, 'states', 'srm', s + '.st'))
    d.run(n)


def lead(d):
    return next((k for k in range(3) if d.u8(0xE02C + k * 0x200) == 1), 0)


def foes(d):
    return [0xE000 + m * 0x200 for m in range(3, 15) if d.u8(0xE000 + m * 0x200) and d.u8(0xE180 + m * 0x200) < 0x80]


def far(d):
    for b in foes(d):
        d.poke(b + 2, 0, 0x7F, 0, 0x7F)


class Ring:
    """The game's ring by its buttons, each press waited out."""
    def __init__(self, d):
        self.d = d

    def rest(self):
        q = 0
        for _ in range(200):
            self.d.run(1)
            q = q + 1 if (self.d.u8(0x7D), self.d.u8(0x1812), self.d.u8(0x1806), self.d.u8(0x181E)) == (1, 0, 0, 0x24) else 0
            if q >= 6:
                return

    def press(self, b):
        self.d.run(3, b)
        self.d.run(12)
        self.rest()

    def open(self, who):
        self.press('Y' if who == lead(self.d) else 'X')
        for _ in range(3):
            if self.d.u8(0x1808) == who:
                return True
            self.press('X')
        return False

    def ring(self, n):
        for _ in range(5):
            if self.d.u8(0x1809) == n:
                return True
            self.press('D')
        return False

    def top(self, want):
        for _ in range(20):
            if want(self.d.u8(0x19D3)):
                return True
            self.press('L')
        return False


def choose(d, frames, look):
    """B, and B again once the ring asks for whom; look() after each frame, the changes kept."""
    h = []
    for f in range(frames):
        d.run(1, 'B' if f < 3 or 30 <= f < 33 else '')
        v = look()
        if not h or h[-1] != v:
            h.append(v)
    return h


# ------------------------------------------------------------------ the parts: each job returns [(ok, words)]
def opts():
    d, o = mk(ALL), []
    # the app hands each setting to the core by these two lists: every one of the core's options, in step, and a menu row each
    src = lambda *p: open(os.path.join(HERE, '..', *p), encoding='utf-8').read()
    java, menu = src('app', 'src', 'com', 'jack', 'somdual', 'MainActivity.java'), src('app', 'assets', 'menu', 'menu.js')
    keys, names = [re.findall(r'"(\w+)"', re.search(r'%s = \{(.*?)\}' % n, java, re.S).group(1)) for n in ('QOL_KEYS', 'QOL_OPTS')]
    core = set(re.findall(r'\{ "(dual_qol_\w+)"', src('native', 'somqol.inc')))      # BUG FIXES is two entries
    o.append((['dual_qol_' + k[3:].lower() for k in keys] == names and sorted(names) == sorted(core) and all("'%s'" % k in menu for k in keys),
              'opts: the app, the menu and the core name the same %d options' % len(core)))
    d.run(700)
    game = lambda k: all(d.rompeek(a, len(b) // 2).hex() == b for a, b in SITES[k])
    none = lambda k: not any(d.rompeek(a, len(b) // 2).hex() == b for a, b in SITES[k])
    o.append((none('fix') and all(game(k) for k in ALL if k != 'fix'), 'opts: at the title only BUG FIXES is in'))
    ld(d, PURE, 20)
    o.append((all(none(k) for k in ALL), 'opts: all in, in the field'))
    for k in ALL:
        d.opt('dual_qol_' + k, 'off')
    d.run(10)
    o.append((all(game(k) for k in ALL), 'opts: off, the game\'s own bytes back at all %d sites' % sum(len(v) for v in SITES.values())))
    d.close()
    d = mk()
    ld(d, PURE, 20)
    o.append((all(game(k) for k in ALL) and d.rompeek(0xB3400, 0x110) == b'\xff' * 0x110, 'opts: off by default, the ROM the game\'s own'))
    d.close()
    return o


def mp(on):
    d = mk(['mp'] if on else [])
    ld(d, HOSTILE, 30)
    H = [0xE000 + k * 0x200 for k in range(3)]
    for b in H:
        d.poke(b + 0x186, 1 if d.u8(b + 0x187) else 0)
    lv = [d.u8(b + 0x181) for b in H]
    for b in foes(d):
        if 0 < d.u16(b + 0x182) <= d.u16(b + 0x184) < 30000:
            d.poke(b + 0x18D, 0xFF, 0xFF)                    # worth a level
            d.poke(b + 0x182, 1, 0)
    ns = {'__name__': 'x', 's16': lambda v: v - 0x10000 if v > 0x7FFF else v}
    exec(re.search(r'def play\(.*?(?=\ndef deaths)', open(os.path.join(HERE, 'devcheck.py')).read(), re.S).group(0), ns)
    ns['play'](d, 2500, lambda *a: None, True, lambda: any(d.u8(b + 0x181) != v for b, v in zip(H, lv)))
    d.run(120)
    r = [(d.u8(b + 0x181) - v, d.u16(b + 0x182) == d.u16(b + 0x184), d.u8(b + 0x186), d.u8(b + 0x187)) for b, v in zip(H, lv)]
    d.close()
    return r


def magic(a):
    st, on = a
    d = mk(['magic'] if on else [])
    ld(d, st)
    A = 0xE200
    d.poke(A + 0x186, d.u8(A + 0x187))
    e0 = d.peek(A + 0x1D8, 8)
    for f in range(300):
        if d.cmd('cast 1 1 2 57344', True) == '1':
            break
        d.run(1)
    for f in range(1500):
        d.run(1)
        if d.peek(A + 0x1D8, 8) != e0:
            break
    r = sum(y - x for x, y in zip(e0, d.peek(A + 0x1D8, 8)))
    d.close()
    return r


def run(a):
    st, on, away = a
    d = mk(['run'] if on else [])
    ld(d, st, 90)
    g, o = 0xE1ED + lead(d) * 0x200, []
    for way in 'RLUD':
        mx = 0
        for f in range(110):
            if away:
                far(d)
            d.run(1, way + ('A' if 4 <= f else '') if f < 70 else '')
            mx = max(mx, d.u8(g))
        o.append(mx)
    mx = 0
    for f in range(50):
        d.run(1, 'B' if f < 3 else '')
        mx = max(mx, d.u8(g))
    d.close()
    return max(o), mx


def cancel(on):
    d = mk(['fix'] if on else [])
    ld(d, HOSTILE)
    b, r = 0xE000 + lead(d) * 0x200, Ring(d)
    d.poke(0xCC48, 0x80)                                     # four Candy
    d.poke(b + 0x182, 100, 0)
    r.press('Y')
    assert r.ring(0) and r.top(lambda i: i == 0x88)
    d.poke(b + 0x1F1, 40, 0)
    most, last = 0, 0
    for f in range(330):
        far(d)
        d.run(1, 'B' if f < 3 or 23 <= f < 26 else '')
        last = d.u16(b + 0x182)
        most = max(most, last)
    d.close()
    return most, last


def rope(a):
    on, who, busy = a
    d = mk(['fix'] if on else [])
    ld(d, PALACE)
    r = Ring(d)
    d.poke(0xCC48, 0x86, 0xFF)
    assert r.open(who) and r.ring(0) and r.top(lambda i: i == 0x8E)
    if busy:
        d.poke(0xE060, 0x40)
    h = choose(d, 200, lambda: [k for k in range(3) if d.u8(0xE121 + k * 0x200) == 6])
    d.close()
    return h[-1]


def save(on):
    srm = [s for s in sorted(glob.glob(W + '/saves/som-srm_*/*/*.srm')) if 'Potos' in s][0]
    b = bytearray(open(srm, 'rb').read())
    for o in [c + f * 0x400 for c in (0, 0x1000) for f in range(4)]:
        if b[o] == 0xC5:
            b[o + 0x295] = 0x83                              # player 1's layout byte: 0x80 a layout's, 3 confusion's
            s = sum(b[o + 3:o + 3 + 0x2B8]) & 0xFFFF
            b[o + 1], b[o + 2] = s & 255, s >> 8
    p2 = os.path.join(TMP, 'conf_%d.srm' % on)
    open(p2, 'wb').write(b)
    d = Drive(srm=p2, opts={'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on', 'dual_qol_fix': 'on' if on else 'off'}, savedir=os.path.join(TMP, 'sv%d' % on))
    d.run(1500)
    d.tap('T', 10)
    for _ in range(40):
        d.run(30)
        p = d.ppu()
        if p[5] & 0x100 == 0 and (p[5] & 7) == 5 and (p[5] >> 4 & 15) == 15:
            break
    d.run(30)
    for bt, n in (('D', 20), ('B', 60), ('B', 120), ('B', 400)):
        d.tap(bt, n)
    d.run(300)
    x = 0xE002 + lead(d) * 0x200
    q, ee = d.u16(x), d.u8(0xEE)
    d.run(15, 'L')
    r = ee, d.u16(x) - q
    d.close()
    return r


def conf(on):
    d, o = mk(['fix'] if on else []), []
    ld(d, UPPER)
    x = 0xE002 + lead(d) * 0x200
    for c in (0, 3):
        ld(d, UPPER)
        d.poke(0xEE, c)
        q = d.u16(x)
        d.run(20, 'L')
        o.append(d.u16(x) - q)
        ld(d, UPPER)
        d.poke(0xEE, c)
        d.run(2, 'Y')
        d.run(60)
        d.run(2, 'R')
        d.run(80)
        o.append(d.u8(0x19D3))
    lay = []
    for c in (0x80, 0x40, 0x20, 0x10, 0x08, 0x04):
        ld(d, UPPER)
        d.poke(0xEE, c)
        for b in 'BYAXQWLRUDET':
            d.run(1, b)
            lay.append(d.peek(0x42, 2))
            d.run(1)
    d.close()
    return o, b''.join(lay).hex()


def charge(a):
    on, k = a
    d = mk(['fix'] if on else [], dual_allies='off')
    ld(d, HOSTILE, 30)
    b, r = 0xE000 + k * 0x200, Ring(d)
    d.poke(0xCC7D, 4, 4, 4)
    for f in range(1500):
        for q in range(3):
            d.poke(0xE182 + q * 0x200, *d.peek(0xE184 + q * 0x200, 2))
        d.run(1)
        if d.u8(b + 0x1B) >= 3:
            break
    was = d.u8(b + 0x1B)
    assert r.open(k) and r.ring(3)
    own, w0 = [d.u8(0xE1E3 + q * 0x200) for q in range(3)], d.u8(b + 0x68)
    r.press('L')
    assert r.top(lambda i: i not in own)
    choose(d, 46, lambda: 0)
    v = was, d.u8(b + 0x1B), w0 != d.u8(b + 0x68)
    d.close()
    return v


def boss(on):
    d = mk(['fix'] if on else [])
    ld(d, '1_Potos_s1', 5)
    warp(d, 0x104, verbose=False)
    for f in range(900):
        if f > 120 and not d.u8(0xD9) & 0x80 and not d.u8(0xD0):
            break
        d.run(1, 'B' if f % 20 < 2 else '')
    d.run(60)
    fs = [b for b in foes(d) if d.u8(b + 0x180) >= 0x57]
    for b in fs:
        d.poke(b + 0x182, 1, 0)
        d.poke(b + 0x1F1, 50, 0)
        d.poke(b + 0x59, 1)
    for f in range(1700):
        d.run(1, 'B' if f % 24 < 2 else '')
    r = len(fs), len([b for b in foes(d) if d.u8(b + 0x180) >= 0x57]), d.u16(0xDC)
    d.close()
    return r


HOLD, HELD, GIRL = (0x0D5, 0x02E, 0x04F, 0x136, 0x145, 0x1EF, 0x0E2), (None, 90, 50, 30, 5), 0xE200      # in 0E2 the boss's own spell is at work on her as he falls


def fall(m):
    import shadowstates as SS
    return SS.fallen(m)


def hold(a):
    """How the scene after boss m's fall goes with Cure Water sent off `before` frames before it: (the spell as it began: 0 none, $20 on
    its way, over $20 at work; 'on' or 'HUNG'; the MP it took; that with the option turned on in it; a second Cure Water's (MP, HP))"""
    import shadowstates as SS
    m, on, before = a
    d = mk(['fix'] if on else [])

    def scene(most):
        """On till the event waits ($D0, $F1 bit 7), then till it is past the wait, or 500 frames without a move of it."""
        n = still = 0
        was = begun = None
        while n < most:
            if n % 40 == 0:
                SS.heal(d)
            d.run(1 if begun is None else 5, 'B' if begun is not None and n > begun + 330 and n % 40 < 2 else '')
            n += 1 if begun is None else 5
            z, s = d.peek(0xD0, 0x22), d.u8(GIRL + 0x60)
            if begun is None:
                if not (z[0] and z[0x21] & 0x80):
                    continue
                begun, first = n, s
            still = still + 5 if z[:4] == was else 0
            was = z[:4]
            if still >= 500 and s:
                return n, first, 'HUNG'
            if n > begun + 40 and not s and still < 5:
                return n, first, 'on'
        return n, None, 'no scene'
    d.load(fall(m))
    begins = next((n for n in range(1500) if n % 40 or not SS.heal(d) if d.run(1) is None and d.u8(0xD0)), None)
    if begins is None or not any(d.run(1) is None and d.u8(0xD0) and d.u8(0xF1) & 0x80 for _ in range(60)):
        d.close()
        return None
    d.load(fall(m))
    if before is not None:
        for n in range(max(0, begins - before)):
            d.run(1)
            if n % 40 == 0:
                SS.heal(d)
    mp = d.u8(GIRL + 0x186)
    if before is not None:
        d.cmd('cast 1 1 2 65535', True)
    _, first, how = scene(2000)
    cost, freed, again = mp - d.u8(GIRL + 0x186), None, None
    if how == 'HUNG' and not on:
        d.opt('dual_qol_fix', 'on')
        freed = scene(600)[2]
    if on and before == 30 and m == HOLD[0]:                 # to the scene's end, then she casts again
        calm = 0
        for n in range(900):
            d.run(5, 'B' if n % 8 == 0 else '')
            calm = calm + 1 if not d.u8(0xD0) and not d.u8(0xD9) & 0x80 else 0
            if calm > 30:
                break
        mp = d.u8(GIRL + 0x186)
        d.poke(0xE182, 100, 0)
        d.cmd('cast 1 1 2 57344', True)
        for n in range(120):
            d.run(10)
            if d.u16(0xE182) > 100:
                break
        again = mp - d.u8(GIRL + 0x186), d.u16(0xE182)
    d.close()
    return first, how, cost, freed, again


def notes():
    """Every byte a RetroAchievements code note names (WRAM), each with the byte after it (many are 16-bit)."""
    s = set()
    for l in open(os.path.join(HERE, '..', '..', 'Ram Addresses.txt'), encoding='utf-8', errors='replace'):
        m = re.match(r'0x([0-9a-fA-F]{4,6})\s*(?:-\s*0x([0-9a-fA-F]{4,6}))?\s*$', l.strip())
        if m:
            a, b = int(m.group(1), 16), int(m.group(2) or m.group(1), 16)
            s.update(range(a, min(b, a + 0x200) + 2))
    return s


RA_STATES = [PURE, UPPER, HOSTILE, PEACE, '1_Potos_s1', '5_Gaias_Navel_s1', '9_Ice_Country_s1', '11_Empire_s1']


def ra(st):
    """All four on against off, in step: walks, the ring turned and shut, a talk or a swing with B."""
    ds, nt = [mk(NEW), mk()], notes()
    for d in ds:
        ld(d, st, 30)
    plan = [('R', 25), ('', 20), ('Y', 3), ('', 60), ('R', 3), ('', 60), ('D', 3), ('', 60), ('Y', 3), ('', 60), ('D', 25), ('', 15), ('B', 3), ('', 60), ('L', 40), ('U', 25), ('', 60)]
    bad, other = set(), set()
    for b, n in plan:
        for i in range(0, n, 5):
            for d in ds:
                d.run(min(5, n - i), b)
            a, c = [d.peek(0, 0x10000) for d in ds]
            for x in range(0x10000):
                if a[x] != c[x]:
                    (bad if x in nt else other).add(x)
    f = [os.path.join(TMP, 'ra_%s_%d.dump' % (st, i)) for i in (0, 1)]
    for d, p in zip(ds, f):
        d.dump(p)
        d.close()
    s = [open(p, 'rb').read()[0x30000:0x32000] for p in f]
    return sorted(bad), sorted(other), s[0] == s[1]


def racam(st):
    ds, nt = [mk(['camera']), mk()], notes()
    for d in ds:
        ld(d, st, 30)
    bad, cam = {}, 0
    for b, n in [('D', 90), ('', 20), ('U', 160), ('', 20), ('D', 80), ('', 60)]:
        for i in range(0, n, 5):
            for d in ds:
                d.run(5, b)
            a, c = [d.peek(0, 0x10000) for d in ds]
            cam = max(cam, abs((a[0xAA] | a[0xAB] << 8) - (c[0xAA] | c[0xAB] << 8)))
            for x in nt:
                if x < 0x10000 and a[x] != c[x]:
                    bad[x] = bad.get(x, 0) + 1
    f = [os.path.join(TMP, 'racam_%s_%d.dump' % (st, i)) for i in (0, 1)]
    s = []
    for d, p in zip(ds, f):
        s.append(d.dump(p)[0x30000:0x32000])
        d.close()
    return sorted(bad.items()), cam, s[0] == s[1]


def stores():
    """The stores in the options' own code: the stubs in $CB:3400 and the bytes at the sites, from the ROM in memory."""
    d = mk(NEW)
    ld(d, PURE, 20)
    b = d.rompeek(0xB3400, 0x110)
    d.close()
    size = {0x9D: 3, 0x99: 3, 0x85: 2, 0x8D: 3, 0x8F: 4, 0x9E: 3, 0x64: 2, 0x9C: 3}
    out = set()
    for at, code in ((0x10, 17), (0x30, 16), (0x40, 32), (0x60, 23), (0x80, 7), (0xE0, 29)):
        i, end, m8 = at, at + code, at != 0x10
        length = {0xBD: 3, 0xE2: 2, 0xC2: 2, 0x6B: 1, 0x69: 2, 0x48: 1, 0xAF: 4, 0xF0: 2, 0x68: 1, 0xA5: 2, 0x30: 2, 0x29: 2, 0x05: 2, 0xD0: 2, 0xC9: 2,
                  0x8A: 1, 0xAA: 1, 0xD9: 3, 0xA9: 2, 0xEB: 1, 0xBF: 4}
        while i < end:
            op = b[i]
            if op in size:
                out.add((at, int.from_bytes(b[i + 1:i + size[op]], 'little')))
                i += size[op]
            else:
                i += length[op]
        assert i == end
    return out


def job(a):
    try:
        return a, globals()[a[0]](*a[1:])
    except Exception:
        return a, traceback.format_exc()[-700:]


if __name__ == '__main__':
    J = {'opts': [('opts',)], 'mp': [('mp', o) for o in (0, 1)], 'magic': [('magic', (s, o)) for s in (HOSTILE, PEACE) for o in (0, 1)],
         'run': [('run', (s, o, f)) for s, f in ((PEACE, 0), (HOSTILE, 0), (HOSTILE, 1)) for o in (0, 1)],
         'cancel': [('cancel', o) for o in (0, 1)], 'rope': [('rope', (o, k, b)) for o in (0, 1) for k, b in ((0, 0), (2, 0), (2, 1))],
         'save': [('save', o) for o in (0, 1)], 'conf': [('conf', o) for o in (0, 1)], 'charge': [('charge', (o, k)) for o in (0, 1) for k in (1, 2)],
         'boss': [('boss', o) for o in (0, 1)], 'hold': [], 'ra': [('stores',)] + [('ra', s) for s in RA_STATES], 'racam': [('racam', s) for s in RA_STATES]}
    parts = sys.argv[1:] or list(J)
    with Pool(int(os.environ.get('JOBS', '6'))) as p:      # a driver takes about 330 MB
        if 'hold' in parts:                                 # the places first, or two jobs would make the same one
            import camcheck
            rooms = [m for m in camcheck.rooms() if m != 0xFD] if os.environ.get('HOLD') == 'all' else HOLD
            made = [m for m, r in zip(rooms, p.map(job, [('fall', m) for m in rooms])) if 'Error' not in r[1]]
            J['hold'] = [('hold', (m, o, n)) for m in made for n in (HELD if m in HOLD else (30, 5)) for o in (0, 1)]
        R = dict(p.imap_unordered(job, [j for k in parts for j in J[k]]))
    fails = 0

    def check(ok, what):
        global fails
        fails += not ok
        print(('ok   ' if ok else 'FAIL ') + what)

    for k, v in list(R.items()):
        if isinstance(v, str):
            check(False, '%s: %s' % (k, v))
    g = lambda *k: R.get(k) if not isinstance(R.get(k), str) else None
    for ok, w in g('opts') or []:
        check(ok, w)
    a, b = g('mp', 0), g('mp', 1)
    if a and b:
        check(all(x[0] > 0 and x[1] for x in a + b) and [x[0] for x in a] == [x[0] for x in b], 'mp: levels gained, HP full, the same with and without %s' % [x[0] for x in a])
        check(all(x[2] < x[3] for x in a[1:]) and all(x[2] == x[3] for x in b), 'mp: MP after it, off %s, on %s' % ([x[2:] for x in a], [x[2:] for x in b]))
    if 'magic' in parts:
        m = [g('magic', (s, o)) for s in (HOSTILE, PEACE) for o in (0, 1)]
        check(m == [4, 4, 2, 4], 'magic: a cast\'s experience, hostile off/on, weapons away off/on: %s' % m)
    if 'run' in parts:
        m = [g('run', (s, o, f)) for s, f in ((PEACE, 0), (HOSTILE, 0), (HOSTILE, 1)) for o in (0, 1)]
        print('     run: (gauge a run cost, a swing cost) no monsters off/on, near off/on, sent away off/on: %s' % m)
        check(all(m) and m[0][0] > 0 and m[1][0] == 0 and m[2][0] == m[3][0] > 0 and m[5][0] == 0 < m[4][0], 'run: free only with no monster near')
        check(m[2][1] == m[3][1] > 0 and m[4][1] == m[5][1] > 0, 'run: a swing costs the same')
    a, b = g('cancel', 0), g('cancel', 1)
    if a and b:
        check(a[1] == a[0] > 100 and b[1] == b[0] - 40, 'cancel: HP healed to and after, off %s (the 40 lost), on %s' % (a, b))
    if 'rope' in parts:
        m = [g('rope', (o, k, b)) for o in (0, 1) for k, b in ((0, 0), (2, 0), (2, 1))]
        check(m[0] == m[3] == [0], 'rope: the boy opening it uses it')
        check(m[1] == [0] and m[4] == [2], 'rope: opened by the sprite, used by: off %s, on %s' % (m[1], m[4]))
        check(m[2] == [] and m[5] == [2], 'rope: and with the boy busy: off %s, on %s' % (m[2], m[5]))
    a, b = g('save', 0), g('save', 1)
    if a and b:
        check(a[0] == 0x83 and a[1] > 0 and b[0] == 0x80 and b[1] < 0, 'save: layout byte and a step left, off %02x %+d, on %02x %+d' % (a + b))
    a, b = g('conf', 0), g('conf', 1)
    if a and b:
        check(a[0][:2] == b[0][:2] and a[0][2] == b[0][2] > 0 and a[0][3] != a[0][1] and b[0][3] == b[0][1], 'conf: (left, ring) clear, confused: off %s, on %s' % (a[0], b[0]))
        check(a[1] == b[1], 'conf: every button in six layouts the same with and without')
    for k in (1, 2):
        a, b = g('charge', (0, k)), g('charge', (1, k))
        if a and b:
            check(a[0] == a[1] >= 3 and b[0] >= 3 and b[1] == 0 and a[2] and b[2], 'charge: hero %d, before and after another weapon, off %s, on %s' % (k, a[:2], b[:2]))
    a, b = g('boss', 0), g('boss', 1)
    if a and b:
        check(a == b and a[0] == 1 and a[1] == 0, 'boss: Mantis Ant down and the story on, the same with and without %s' % (b,))
    if 'hold' in parts:
        T = {(m, n): (g('hold', (m, 0, n)), g('hold', (m, 1, n))) for _, (m, _, n) in J['hold']}
        way = {k: v for k, v in T.items() if v[0] and v[1] and v[0][0] == 0x20}          # as the scene began, with them off
        rest = {k: v for k, v in T.items() if v[0] and v[1] and k not in way}
        none = sorted({m for (m, n), v in T.items() if not v[0] and not v[1]})
        check(len({m for m, _ in way}) >= (32 if len(rooms) > len(HOLD) else len(HOLD) - 1) and all(a[1:4] == ('HUNG', 0, 'on') for a, b in way.values()),
              'hold: off, a spell on its way as the scene begins hangs it, and the option turned on frees it: %d of %d in %d rooms' % (sum(a[1:4] == ('HUNG', 0, 'on') for a, b in way.values()), len(way), len({m for m, _ in way})))
        check(way and all(b[1:3] == ('on', 0) for a, b in way.values()), 'hold: on, it goes on and no MP is taken: %d of %d' % (sum(b[1:3] == ('on', 0) for a, b in way.values()), len(way)))
        check(len(rest) >= 6 and all(a[:3] == b[:3] and a[1] == 'on' for a, b in rest.values()), 'hold: with no spell, or one at work, the same off and on: %d of %d (%d with one at work)' % (
            sum(a[:3] == b[:3] and a[1] == 'on' for a, b in rest.values()), len(rest), sum(a[0] > 0x20 for a, b in rest.values())))
        v = T.get((HOLD[0], 30))
        check(bool((HOLD[0], 30) in way and v[1][4] and v[1][4][0] == 2 and v[1][4][1] > 100), 'hold: after a dropped one she casts again: (MP, HP from 100) %s' % (v and v[1] and v[1][4],))
        if none or len(made) < len(rooms):
            print('     hold: no scene that waits in %s; no such place: %s' % (' '.join('%03X' % m for m in none) or '-', ' '.join('%03X' % m for m in rooms if m not in made) or '-'))
    if 'ra' in parts:
        nt = notes()
        st = g('stores') or set()
        mine = sorted({a for _, a in st})
        print('     ra: %d bytes named in the notes; the options\' own stores: %s' % (len(nt), ['%02X: %04X' % s for s in sorted(st)]))
        # HP and MP at a level (the game's own places and values), the charge (what the game's own clear writes, $C1:CACD), a spell that never
        # comes (0, as the game's own count for one puts there, $C0:3AAA)
        want = {0xE182, 0xE186, 0xE1ED, 0x02, 0xE01A, 0xE01B, 0xE19B, 0xE068, 0xE060}
        check(len(nt) > 215 and set(mine) == want, 'ra: the stores are the ones listed in this test')
        hits = sorted({a + k * 0x200 for a in mine if a > 0xE000 for k in range(3)} & nt)
        print('     ra: of them in the notes: %s' % ['%04X' % a for a in hits])
        check({(a - 0xE000) % 0x200 for a in hits} <= {0x182, 0x186, 0x1A, 0x1B}, 'ra: only HP, MP and the charge, each with a value the game itself puts there')
        for s in RA_STATES:
            r = g('ra', s)
            if r:
                check(not r[0] and r[2], 'ra: %s, on against off: noted addresses that differ %s, battery RAM the same %s (others: %s)' % (s, ['%04X' % a for a in r[0]], r[2], ['%04X' % a for a in r[1]][:12]))
    for s in RA_STATES if 'racam' in parts else ():
        r = g('racam', s)
        if r:
            check(r[2], 'racam: %s: the picture up to %d px apart; noted addresses that differ (readings): %s; battery RAM the same %s' % (s, r[1], ' '.join('%04X(%d)' % q for q in r[0]) or 'none', r[2]))
    print('%d failed' % fails)
    sys.exit(1 if fails else 0)
