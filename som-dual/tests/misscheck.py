#!/usr/bin/env python3
"""SHOW MISSES (Dual 0.21; native/somfix.inc) against the game's own hit roll. The user, on Dual 0.20: "Let's also work
on a visual for when you miss. Right now you can hit an enemy but do no damage because you "missed" a roll."
The boy swings at monsters at Lofty Mountain (several starts) while the driver's watches say, frame by frame, which roll
missed (the game's code read at $C0:4FE0; a hit reads $C0:4FD0) and on whom (+$059 cleared at $C0:4F92). Then:
  1. most misses are shown: an event for that monster within 30 frames (the dodge can show a little late);
  2. no event where the hit took HP off (a MISS over a monster that was hurt);
  3. with dual_misses off, no events;
  4. a state load or a new place starts it afresh (no event from the last one's monsters);
  5. (0.46) no event where the hit's damage was held to land later (+$1F1/+$1F2 left set by the take: the monster still
     reacting to an earlier hit), and none while held damage waits to land. The user, Dec 14: "SOmetimes it shows miss
     but enemy still seemsto take damage". Lofty Mountain's monsters take damage at once, so since 0.46 the Upper Land
     (7_The_Upper_Land_s3), whose monsters hold it, is played too; 0.45's core fails 5 there.
Needs the desktop driver built with DUAL_TRACE (tools/build_native.sh host).
    python3 tests/misscheck.py [--quick]
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dualdrive import Drive, W  # noqa: E402

QUICK = '--quick' in sys.argv
ST = os.path.join(W, 'states', 'srm', '13_Lofty_Mountain_pt_2_s3.st')
UL = os.path.join(W, 'states', 'srm', '7_The_Upper_Land_s3.st')
LOG = os.path.join(W, 'misscheck_watch.log')
SEEDS = [0, 1, 2] if QUICK else [0, 1, 2, 3, 5, 7, 8]
PLAYS = [(ST, s) for s in SEEDS] + [(UL, s) for s in ([0] if QUICK else [0, 1, 2])]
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


def run(seed, opts, st=ST):
    """Plays N frames from the state; returns the rolls [(frame, k, 'hit'|'miss', hp before, hp after, damage held
    after)], the events [(frame, k)] and the held damage's landings [(frame, k, the frame of the take that held it)]."""
    d = Drive(opts=opts)
    d.load(st)
    d.run(30 + 37 * seed)
    d.cmd('watch r C04FD0 C04FE1')
    d.cmd('watch w 7EE000 7EFE00')
    d.cmd('watchlog ' + LOG, True)
    rolls, evs, seen, lands = [], [], set(), []
    heldAt = {}                                  # monster -> the frame of the take that left its damage waiting
    plan, stuck, lastd = [], 0, None
    blk = d.peek(0xE000, 0x200 * 15)
    for f in range(N):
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
        after = d.peek(0xE000, 0x200 * 15)
        hp = lambda m, k: m[k * 0x200 + 0x182] | m[k * 0x200 + 0x183] << 8
        held = lambda m, k: m[k * 0x200 + 0x1F1] or m[k * 0x200 + 0x1F2]
        if who and (hit or miss):
            for k in who:
                if k >= 3:
                    rolls.append((f, k, 'mixed' if (hit and miss) or len(who) > 1 else 'hit' if hit else 'miss',
                                  hp(blk, k), hp(after, k), bool(held(after, k))))
        for k in range(3, 15):                   # held damage: where it was left, and where it lands
            if k in who and held(after, k):
                heldAt.setdefault(k, f)
            elif held(blk, k) and not held(after, k):
                if hp(after, k) < hp(blk, k) and k not in who and k in heldAt:
                    lands.append((f, k, heldAt[k]))
                heldAt.pop(k, None)
        blk = after
        for seq, k, sp, ago in events(d, 5):
            if seq not in seen:
                seen.add(seq)
                evs.append((f - ago, k))
    d.close()
    return rolls, evs, lands


ON = {'dual_wide': 'on', 'dual_oc': 'on', 'dual_allies': 'on'}
tot_miss = shown = bad = tot_held = bad_held = bad_wait = 0
for st, seed in PLAYS:
    rolls, evs, lands = run(seed, ON, st)
    misses = [r for r in rolls if r[2] == 'miss']
    got = [r for r in misses if any(k == r[1] and r[0] - 1 <= f <= r[0] + 30 for f, k in evs)]
    hurt = [(f, k) for f, k in evs if any(r[1] == k and r[4] < r[3] and abs(r[0] - f) <= 2 for r in rolls)]
    helds = [r for r in rolls if r[5] and r[4] == r[3]]
    onheld = [(f, k) for f, k in evs if any(r[1] == k and abs(r[0] - f) <= 2 for r in helds)]
    # a roll that really missed meanwhile may still show
    waiting = [(f, k) for f, k in evs if any(lk == k and at - 2 <= f < lf for lf, lk, at in lands)
               and not any(r[1] == k and r[2] == 'miss' and abs(r[0] - f) <= 30 for r in rolls)]
    tot_miss += len(misses); shown += len(got); bad += len(hurt)
    tot_held += len(helds); bad_held += len(onheld); bad_wait += len(waiting)
    print('%s start %d: %d rolls (%d misses, %d hits held, %d held ones landing), %d events; misses shown %d; events '
          'on a hurt monster %s, on a held hit %s, while held damage waited %s' % (
              os.path.basename(st)[:-3], seed, len(rolls), len(misses), len(helds), len(lands), len(evs), len(got),
              hurt, onheld, waiting), flush=True)
check(tot_miss >= (8 if QUICK else 20), 'enough misses rolled to judge (%d)' % tot_miss)
check(shown >= 0.75 * tot_miss, '1. misses shown: %d of %d (%.0f%%)' % (shown, tot_miss, 100.0 * shown / max(1, tot_miss)))
check(bad == 0, '2. no MISS on a monster the hit hurt (%d)' % bad)
# a "held" roll is any take that left damage waiting: a hit held, or a roll (even a miss) while an earlier hit's waited.
# 0.46 shows no MISS for either (a real miss then shows only by the monster's dodge, which it seldom has room for)
check(tot_held >= (3 if QUICK else 8), '5. enough rolls with damage held to judge (%d)' % tot_held)
check(bad_held == 0 and bad_wait == 0, '5. no MISS on a roll that left damage held (%d), nor while held damage waited '
      'to land (%d)' % (bad_held, bad_wait))

off = dict(ON, dual_misses='off')
rolls, evs, _ = run(0, off)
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
