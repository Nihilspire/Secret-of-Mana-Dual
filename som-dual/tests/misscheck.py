#!/usr/bin/env python3
"""SHOW MISSES (Dual 0.21; native/somfix.inc) against the game's own hit roll. The user, on Dual 0.20: "Let's also work
on a visual for when you miss. Right now you can hit an enemy but do no damage because you "missed" a roll."
The boy swings at monsters at Lofty Mountain (several starts) while the driver's watches say, frame by frame, which roll
missed (the game's code read at $C0:4FE0; a hit reads $C0:4FD0) and on whom (+$059 cleared at $C0:4F92). Then:
  1. most misses are shown: an event for that monster within 30 frames (the dodge can show a little late);
  2. no event where the hit took HP off (a MISS over a monster that was hurt);
  3. with dual_misses off, no events;
  4. a state load or a new place starts it afresh (no event from the last one's monsters).
Needs the desktop driver built with DUAL_TRACE (tools/build_native.sh host).
    python3 tests/misscheck.py [--quick]
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dualdrive import Drive, W  # noqa: E402

QUICK = '--quick' in sys.argv
ST = os.path.join(W, 'states', 'srm', '13_Lofty_Mountain_pt_2_s3.st')
LOG = os.path.join(W, 'misscheck_watch.log')
SEEDS = [0, 1, 2] if QUICK else [0, 1, 2, 3, 5, 7, 8]
N = 2500 if QUICK else 4000
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def s16(v):
    return v - 0x10000 if v > 0x7FFF else v


def events(d, within=600):
    out = []
    for t in d.cmd('misses %d' % within, True).split():
        seq, k, sp, ago = (int(x) for x in t.split(','))
        out.append((seq, k, sp, ago))
    return out


def run(seed, opts):
    """Plays N frames from the state; returns the rolls [(frame, k, 'hit'|'miss', hp before, hp after)] and the events
    [(frame, k)]."""
    d = Drive(opts=opts)
    d.load(ST)
    d.run(30 + 37 * seed)
    d.cmd('watch r C04FD0 C04FE1')
    d.cmd('watch w 7EE000 7EFE00')
    d.cmd('watchlog ' + LOG, True)
    rolls, evs, seen = [], [], set()
    plan, stuck, lastd = [], 0, None
    for f in range(N):
        blk = d.peek(0xE000, 0x200 * 15)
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
        elif stuck > 40:
            plan = [['U', 'D', 'L', 'R'][(f // 41 + seed) % 4]] * 30
            b = plan.pop(0); stuck = 0
        elif best:
            dd, k, dx, dy = best
            face = ('L' if dx < 0 else 'R') if abs(dx) > abs(dy) else ('U' if dy < 0 else 'D')
            if abs(dx) < 26 and abs(dy) < 26:
                plan = [face, 'B', 'B'] + [''] * 40
                b = plan.pop(0)
            else:
                b = face
        else:
            b = 'RD'[(f // 90) % 2]
        d.run(1, b)
        d.cmd('watchlog ' + LOG, True)
        hit = miss = 0
        who = []
        for line in open(LOG):
            p = line.split()
            if p[0] != 'r' and p[0] != 'w':
                continue
            a, pc = int(p[1], 16), int(p[3], 16)
            if p[0] == 'r':
                hit += a == 0xC04FD0
                miss += a == 0xC04FE0
            elif pc == 0xC04F95 and (a - 0x7EE000) % 0x200 == 0x59:
                who.append((a - 0x7EE000) // 0x200)
        if who and (hit or miss):
            after = d.peek(0xE000, 0x200 * 15)
            for k in who:
                if k >= 3:
                    o = k * 0x200
                    rolls.append((f, k, 'mixed' if (hit and miss) or len(who) > 1 else 'hit' if hit else 'miss',
                                  blk[o + 0x182] | blk[o + 0x183] << 8, after[o + 0x182] | after[o + 0x183] << 8))
        for seq, k, sp, ago in events(d, 5):
            if seq not in seen:
                seen.add(seq)
                evs.append((f - ago, k))
    d.close()
    return rolls, evs


ON = {'dual_wide': 'on', 'dual_oc': 'on', 'dual_allies': 'on'}
tot_miss = shown = bad = 0
for seed in SEEDS:
    rolls, evs = run(seed, ON)
    misses = [r for r in rolls if r[2] == 'miss']
    got = [r for r in misses if any(k == r[1] and r[0] - 1 <= f <= r[0] + 30 for f, k in evs)]
    hurt = [(f, k) for f, k in evs if any(r[1] == k and r[4] < r[3] and abs(r[0] - f) <= 2 for r in rolls)]
    tot_miss += len(misses); shown += len(got); bad += len(hurt)
    print('start %d: %d rolls (%d misses), %d events; misses shown %d; events on a hurt monster %s' % (
        seed, len(rolls), len(misses), len(evs), len(got), hurt), flush=True)
check(tot_miss >= (8 if QUICK else 20), 'enough misses rolled to judge (%d)' % tot_miss)
check(shown >= 0.75 * tot_miss, '1. misses shown: %d of %d (%.0f%%)' % (shown, tot_miss, 100.0 * shown / max(1, tot_miss)))
check(bad == 0, '2. no MISS on a monster the hit hurt (%d)' % bad)

off = dict(ON, dual_misses='off')
rolls, evs = run(0, off)
check(not evs and any(r[2] == 'miss' for r in rolls), '3. dual_misses off: no events (%d; %d misses rolled)' % (len(evs), sum(r[2] == 'miss' for r in rolls)))

# 4. a state loaded over a fight: nothing from the last one's monsters
d = Drive(opts=ON)
d.load(ST); d.run(120)
n0 = len(events(d, 100000))
for st in ('13_Lofty_Mountain_pt_2_s3', '7_The_Upper_Land_s3', '13_Lofty_Mountain_pt_2_s3'):
    d.load(os.path.join(W, 'states', 'srm', st + '.st'))
    d.run(2)
n1 = len(events(d, 100000))
d.close()
check(n1 == n0, '4. loading states one after another raises no event (%d before, %d after)' % (n0, n1))

print('MISSCHECK', 'FAIL: %d' % len(fails) if fails else 'PASS')
sys.exit(1 if fails else 0)
