#!/usr/bin/env python3
"""The AI grid from the page (Dual 0.21; native/somfix.inc). The user, on the PARTY card: "In DUAL only, can we have just
the grid on click, removing weapon text. Have it so you can tap and change the ai grid right there". The core makes a
tap as the game's ACT. screen makes a change when it is left: the settings, then the game's own JSL $C1:0020 (the hero's
AI script started again, their stats worked out again), through a stub hooked into the field's main loop for one pass.
On the driver (as the app runs: NO SLOWDOWN, WIDESCREEN, ALLIES KEEP UP on):
  1. against the game's own screen: the girl's ACT. screen driven by its buttons to a cell and left with START, and the
     same cell by a tap, from the same state: the settings ($CC73-$CC7F, the screen's cursors $A257-$A259) and the three
     heroes' stats (+$184-$18C) the same, for four cells;
  2. every cell for the girl, the sprite and the leader: the settings, the stats changed by the ROM's own table for a hero
     the AI plays ($C0:473F) and not at all for the leader, the stub run exactly once, the ROM back as it was;
  3. no hook while the game isn't in the player's hands (a talk), the tap made once it is; a state loaded drops a tap
     not yet made; a tap with the ring menu open is made at once or once it closes, the ring's own way;
  4. what the ally's AI reads: the girl at Lofty Mountain set by a tap to Attack/Keep Away and to Guard/Keep Away, the
     boy fighting: her AI script reads her quarter ($CC74) at its decisions and gets the tap's, and she plays on.
    python3 tests/aicheck.py
Needs the desktop driver built with DUAL_TRACE (tools/build_native.sh host): the stub's runs are counted with a read
watch on its first byte.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dualdrive import Drive, W  # noqa: E402

OPTS = {'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on'}
PURE = os.path.join(W, 'states', 'srm', '15_Pure_Land_s1.st')
LOFTY = os.path.join(W, 'states', 'srm', '13_Lofty_Mountain_pt_2_s3.st')
TALK = os.path.join(W, 'states', 'potos_talk.st')
LOG = os.path.join(W, 'aicheck_watch.log')
STUB = 0x08FF40
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def s16(v):
    return v - 0x10000 if v > 0x7FFF else v


def press(d, seq):
    for s in seq.split(','):
        if s.startswith('w'):
            d.run(int(s[1:]))
        elif s[0] == 'h':                       # hR:4 holds a direction 4 frames (the screen's cursor takes a held press)
            b, n = s[1:].split(':')
            d.run(int(n), b)
            d.run(12)
        else:
            d.tap(s, 24)


def snap(d):
    return {'cc': bytes(d.peek(0xCC73, 13)), 'a257': bytes(d.peek(0xA257, 3)),
            'stats': [bytes(d.peek(0xE000 + k * 0x200 + 0x184, 9)) for k in range(3)]}


def ai(d):
    return [int(x) for x in d.cmd('ai', True).split()]


def stub_runs(d):
    d.cmd('watchlog ' + LOG, True)
    return sum(1 for l in open(LOG) if l.startswith('r'))


def rom_clean(d):
    return bytes(d.rompeek(0xB08C, 4)) == b'\x22\x86\xc7\x02' and all(b == 0xFF for b in d.rompeek(STUB, 40))


QUARTER = None
GRIDTAB = None


def tables(d):
    global QUARTER, GRIDTAB
    QUARTER = d.rompeek(0x076D8B, 16)
    GRIDTAB = d.rompeek(0x00473F, 16)


def adj(cell):
    """The three stat changes the ROM's table gives a cell (2 bits each: 0 none, 1 +1, 2 +2, 3 -1)."""
    v = GRIDTAB[cell]
    return [{0: 0, 1: 1, 2: 2, 3: -1}[(v >> (2 * i)) & 3] for i in range(3)]


# ---------------------------------------------------------------- 1. against the game's own ACT. screen
print('--- 1. the game\'s own screen against a tap (the girl, from the Pure Land)', flush=True)
for cell in (15, 6, 9, 3):
    g = Drive(opts=OPTS)
    g.load(PURE); g.run(30)
    if QUARTER is None:
        tables(g)
    moves = ','.join(['hD:4,w20'] * (cell >> 2) + ['hR:4,w20'] * (cell & 3))
    # X, held (ALLIES KEEP UP holds a menu press back two frames when it brings an ally over first): the girl's ring;
    # Up three times: the ring with EQUIP; Left four times: ACT.; B opens it; the cell, B; the charge as it is, B; START
    # leaves the screen (B and START held: a 2-frame tap just after the cursor moves was dropped)
    press(g, 'hX:6,w60,U,w40,U,w40,U,w40,L,w30,L,w30,L,w30,L,w30,B,w90' + (',' + moves if moves else '') + ',w40,hB:4,w40,hB:4,w60,hT:4,w90')
    sg = snap(g)
    g.close()
    p = Drive(opts=OPTS)
    p.load(PURE); p.run(30)
    p.cmd('aiset 1 %d' % cell, True)
    p.run(4)
    sp = snap(p)
    p.close()
    check(sg['cc'][8] == cell, '1. cell %d: the game\'s screen set the girl\'s cell ($CC7B = %d)' % (cell, sg['cc'][8]))
    check(sg == sp, '1. cell %d: a tap leaves the settings and stats as the game\'s screen does%s' % (
        cell, '' if sg == sp else ': game %s, tap %s' % ({k: (v.hex() if isinstance(v, bytes) else [x.hex() for x in v]) for k, v in sg.items()},
                                                          {k: (v.hex() if isinstance(v, bytes) else [x.hex() for x in v]) for k, v in sp.items()})))

# ---------------------------------------------------------------- 2. every cell, three heroes
print('--- 2. every cell for the girl, the sprite and the leader', flush=True)
d = Drive(opts=OPTS)
d.load(PURE); d.run(30)
d.cmd('watch r C8FF40 C8FF41')
stub_runs(d)
lead = [k for k in range(3) if d.u8(0xE000 + k * 0x200 + 0x2C) == 1]
check(lead == [0], '2. the boy leads at the Pure Land (%s)' % lead)
bad = []
runs_ok = 0
for k in (1, 2, 0):
    prev = snap(d)
    for cell in list(range(16)) + [0]:
        d.cmd('aiset %d %d' % (k, cell), True)
        d.run(3)
        now = snap(d)
        runs = stub_runs(d)
        old = prev['cc'][7 + k]
        want_st = list(prev['stats'][k])
        if k != 0:
            for i in range(3):
                want_st[4 + i] = (want_st[4 + i] + adj(cell)[i] - adj(old)[i]) & 0xFF
        why = []
        if now['cc'][7 + k] != cell: why.append('cell %d' % now['cc'][7 + k])
        if now['cc'][k] != (prev['cc'][k] & 0x80) | QUARTER[cell]: why.append('quarter %02x' % now['cc'][k])
        if now['a257'][k] != cell: why.append('cursor %d' % now['a257'][k])
        if list(now['stats'][k]) != want_st: why.append('stats %s want %s' % (now['stats'][k].hex(), bytes(want_st).hex()))
        others = [j for j in range(3) if j != k and now['stats'][j] != prev['stats'][j]]
        if others: why.append('another hero\'s stats changed %s' % others)
        if runs != 1: why.append('stub ran %d times' % runs)
        if not rom_clean(d): why.append('ROM not back')
        if ai(d)[0] != -1: why.append('hook still in')
        if why:
            bad.append((k, cell, why))
        else:
            runs_ok += 1
        prev = now
check(not bad, '2. %d taps made as the game makes them, the stub run once each, the ROM back%s' % (runs_ok, '' if not bad else ': %s' % bad[:4]))
d.close()

# ---------------------------------------------------------------- 3. when it is made
print('--- 3. when a tap is made', flush=True)
if os.path.exists(TALK):
    d = Drive(opts=OPTS)
    d.load(TALK); d.run(5)
    ctl = d.u8(0xD9)
    d.cmd('watch r C8FF40 C8FF41'); stub_runs(d)
    before = snap(d)
    d.cmd('aiset 0 9', True)
    hooked = 0
    for i in range(120):
        d.run(1)
        hooked += ai(d)[0] >= 0
    st = ai(d)
    check(ctl & 0x80 and hooked == 0 and st[2] == 9 and snap(d)['cc'] == before['cc'] and stub_runs(d) == 0 and rom_clean(d),
          '3. in a talk ($D9 = %02x): no hook in 120 frames, nothing written, the tap waits (%s)' % (ctl, st))
    d.close()
else:
    check(False, '3. the talk state %s is missing' % TALK)
d = Drive(opts=OPTS)
d.load(PURE); d.run(30)
d.cmd('aiset 2 12', True)
d.load(PURE)
d.run(5)
check(ai(d)[4] == -1 and d.u8(0xCC7C) == 0 and rom_clean(d), '3. a state loaded before the tap is made drops it (%s, $CC7C %d)' % (ai(d), d.u8(0xCC7C)))
d.cmd('watch r C8FF40 C8FF41'); stub_runs(d)
press(d, 'Y,w60')
d.cmd('aiset 1 5', True)
d.run(60)
mid = (ai(d), d.u8(0xCC7B), stub_runs(d))
press(d, 'Y,w60,w60')
end = (ai(d), d.u8(0xCC7B), stub_runs(d))
made = mid[1] == 5 or end[1] == 5
check(made and mid[2] + end[2] == 1 and rom_clean(d),
      '3. a tap with the ring menu open is made %s (ring open: %s; closed: %s)' % ('while it is open' if mid[1] == 5 else 'once it closes', mid, end))
d.close()

# ---------------------------------------------------------------- 4. the ally plays differently
print('--- 4. what the girl does (Lofty Mountain)', flush=True)


def foes(blk):
    out = []
    for k in range(3, 15):
        o = k * 0x200
        sp, hp, mx = blk[o + 0x180], blk[o + 0x182] | blk[o + 0x183] << 8, blk[o + 0x184] | blk[o + 0x185] << 8
        if sp >= 0x80 or not mx or mx > 30000 or not hp or hp > mx:
            continue
        out.append((s16(blk[o + 0x20] | blk[o + 0x21] << 8), s16(blk[o + 0x22] | blk[o + 0x23] << 8)))
    return out


def play(cell, seed):
    """The boy walks at the nearest monster and swings (misscheck.py's bot); the girl as the AI plays her. Returns her
    mean distance to the nearest monster while one is within 160 px, the looks that counted, how often she had moved, the
    frame count, and the AI script's reads of her quarter ($CC74: the values read, from code in bank $C1)."""
    d = Drive(opts=OPTS)
    d.load(LOFTY); d.run(20 + 37 * seed)
    d.cmd('aiset 1 %d' % cell, True)
    d.run(3)
    d.cmd('watch r 7ECC74 7ECC75')
    d.cmd('watchlog ' + LOG, True)
    reads = []
    dist, n, moved, lastp, plan, stuck, lastd = 0.0, 0, 0, None, [], 0, None
    for f in range(2400):
        blk = d.peek(0xE000, 0x200 * 15)
        bx, by = s16(blk[0x20] | blk[0x21] << 8), s16(blk[0x22] | blk[0x23] << 8)
        fs = foes(blk)
        if f % 5 == 0:
            gx, gy = s16(blk[0x220] | blk[0x221] << 8), s16(blk[0x222] | blk[0x223] << 8)
            near = min((((x - gx) ** 2 + (y - gy) ** 2) ** 0.5 for x, y in fs), default=None)
            if near is not None and near < 160:
                dist += near; n += 1
            moved += (gx, gy) != lastp
            lastp = (gx, gy)
        best = min(((abs(x - bx) + abs(y - by), x - bx, y - by) for x, y in fs), default=None)
        stuck = stuck + 1 if best and lastd == best[0] else 0
        lastd = best and best[0]
        if plan:
            b = plan.pop(0)
        elif stuck > 40:
            plan = [['U', 'D', 'L', 'R'][(f // 41 + seed) % 4]] * 30
            b = plan.pop(0); stuck = 0
        elif best:
            dd, dx, dy = best
            face = ('L' if dx < 0 else 'R') if abs(dx) > abs(dy) else ('U' if dy < 0 else 'D')
            if abs(dx) < 26 and abs(dy) < 26:
                plan = [face, 'B', 'B'] + [''] * 40
                b = plan.pop(0)
            else:
                b = face
        else:
            b = 'RD'[(f // 90) % 2]
        d.run(1, b)
        if f % 100 == 99:
            d.cmd('watchlog ' + LOG, True)
            reads += [int(l.split()[2], 16) for l in open(LOG) if l.startswith('r') and l.split()[3].startswith('c1')]
    fr = d.cmd('frame', True)
    d.close()
    return (dist / n if n else None), n, moved, fr, reads


SEEDS4 = (0, 2, 3)
res = {}
for cell in (12, 15):
    res[cell] = [play(cell, s) for s in SEEDS4]
    print('   cell %2d: %s' % (cell, ['near %.1f px over %d looks, moved %d of 480, frame %s, the script read her quarter %s'
                                     % (r[0] or -1, r[1], r[2], r[3], r[4]) for r in res[cell]]), flush=True)
# The AI script reads the hero's quarter ($CC73+k: Attack or Guard half, Approach or Keep Away half) at its decisions,
# through its compare ops ($C1:208D: LDA $0180,X with the address from the script), a few times a fight; the cell itself
# only through the stats. So: the script reads the quarter the tap wrote. How near she keeps is printed, not judged: the
# decisions are few and the monsters move, so two runs differ more by the start than by the setting.
for cell in (12, 15):
    rd = [v for r in res[cell] for v in r[4]]
    want = QUARTER[cell]
    check(rd and all(v & 0x7F == want for v in rd), '4. cell %d: her AI script read her quarter %d times, each the tap\'s (%d): %s'
          % (cell, len(rd), want, sorted(set(rd))))
check(all(r[2] > 30 for c in res for r in res[c]), '4. she plays on after every tap (moves in each run)')

print('AICHECK %s' % ('PASS' if not fails else 'FAIL: %d' % len(fails)))
sys.exit(1 if fails else 0)
