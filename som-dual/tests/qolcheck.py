#!/usr/bin/env python3
"""Feasibility checks for the game changes ranked 11, 15 and 16 in `Secret of Mana - what a companion can fix.md` (Dec 3;
the user: "11, 15, 16 and 20 work on feasibility"; the findings in that file's "Feasibility checks" and in
`..\\som-link\\RAM-MAP.md`, "Changes tested for feasibility, not built"). Each change is made to the ROM in memory
(`rompoke`, the original bytes checked first, as the core's options would make it), and the same presses are played from
the same state with it and without it:
  swing  (11) the leader swings at a monster set beside it, the allies and the other monsters moved away, the gauge
         (+$1ED) set full or short, at five saves: with an unready swing's second halving taken out (C0:5383 LSR $89 ->
         NOP NOP) the roll is the same and an unready hit does twice the damage (or kills), a full gauge's the same;
         with the accuracy's halving skipped too (C0:50A0 BEQ -> BRA) a full gauge's swing is the same, an early hit
         still hits for at least as much, and early swings that missed land;
  ring   (15) the ring's turn step ($1824 0x12 -> 0x24 at C0:6C7C, C0:6CEE, C0:6CFF) and radius steps (10 -> 20 at
         C0:6C2F, 6C3A, 6C45) doubled: each step in a slot of the same length, so at the slot's end the picture is the
         same as without it and so is memory (but the ring's page and the sprites) with the ring open; the turn, the
         open, a ring change and the close each come to rest sooner;
  chest  (16) the lock-breaking animations end at once (D1:5FB8, D1:ED01, D1:EC84 -> FF), opened from the side and from
         above: the same find in the bag, sooner;
  mkchest  makes the chest part's state: monsters at Lofty Mountain at 1 HP until one drops a chest.
Needs the driver built with DUAL_TRACE (tools/build_native.sh host). About 1.5 minutes in all. Pictures (game art) to
OUT under ..\\Renders.
    python3 tests/qolcheck.py OUT [swing] [ring] [chest] [mkchest]
"""
import hashlib, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dualdrive import Drive, W  # noqa: E402

ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
OUT = ARGS[0] if ARGS else os.path.join(HERE, '..', '..', 'Renders', 'qol')
PARTS = set(ARGS[1:]) or {'opts', 'swing', 'ring', 'chest'}
os.makedirs(OUT, exist_ok=True)
ON = {'dual_wide': 'on', 'dual_oc': 'on', 'dual_allies': 'on'}
LOFTY = os.path.join(W, 'states', 'srm', '13_Lofty_Mountain_pt_2_s3.st')
QDIR = os.path.join(W, 'states', 'qol')
CHEST_ST = os.path.join(QDIR, 'chest_lofty.st')
LOG = os.path.join(W, 'qol_watch.log')
CHEST_SP = (0x56, 0xFA, 0xEA)
fails = []

SWING = [(0x5383, [0x46, 0x89], [0xEA, 0xEA])]
SWING_ACC = [(0x50A0, [0xF0], [0x80])]   # the hit roll's halving of an unready attacker's accuracy (C0:509D) skipped
# The ring's states ($1812, JMP ($6C0F,X)): 0 at rest (6C6D), 1 grows to 0x24 (6C28), 2 and 6 grow to 0xFE (6C33), 3 and
# 5 shrink to 0x24 (6C3E), 4 shrinks to 0x10 (6C1D). 4's step (C0:6C24) is left at -10: at -20 its radius went to -4
# for the 6 frames before the next ring, for one frame saved.
RING = [(0x6C7C, [0x12], [0x24]), (0x6CEE, [0x12], [0x24]), (0x6CFF, [0x12], [0x24]),
        (0x6C2F, [0x0A], [0x14]), (0x6C3A, [0x0A], [0x14]), (0x6C45, [0xF6, 0xFF], [0xEC, 0xFF])]
# The lock-breaking scripts: on the character, the chest from the side, from above or below (the list at D1:5AF2).
CHEST = [(0x115FB8, [0x83], [0xFF]), (0x11ED01, [0x8F], [0xFF]), (0x11EC84, [0x8F], [0xFF])]


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def s16(v):
    return v - 0x10000 if v > 0x7FFF else v


KEYS = {id(SWING): 'dual_qol_swing', id(SWING_ACC): 'dual_qol_aim', id(RING): 'dual_qol_ring', id(CHEST): 'dual_qol_chest'}
FIELD = os.path.join(W, 'states', 'srm', '15_Pure_Land_s1.st')


def holds(d, recs):
    """'new', 'orig' or None: what the ROM holds at every one of recs' bytes."""
    got = [list(d.rompeek(off, len(orig))) for off, orig, new in recs]
    if got == [r[2] for r in recs]:
        return 'new'
    if got == [r[1] for r in recs]:
        return 'orig'
    return None


def patch(d, recs, on):
    """Dual 0.25: the change made by the core's QUALITY OF LIFE option, as the app sets it (native/somqol.inc), which
    makes it at a frame end in the player's hands. So the option is set at a field state and frames run until the ROM
    holds it; the caller loads its own state after (the ROM isn't in a state). Until 0.25 (feasibility) this was rompoke."""
    want = 'new' if on else 'orig'
    assert holds(d, recs) in ('new', 'orig'), ('not this ROM', recs)
    d.opt(KEYS[id(recs)], 'on' if on else 'off')
    if holds(d, recs) == want:
        return
    d.load(FIELD)
    for f in range(60):
        d.run(1)
        if holds(d, recs) == want:
            return
    raise AssertionError('the core did not make %s %s in 60 frames' % (KEYS[id(recs)], want))


def hps(d):
    blk = d.peek(0xE000, 0x200 * 15)
    return blk, [blk[k * 0x200 + 0x182] | blk[k * 0x200 + 0x183] << 8 for k in range(15)]


# ------------------------------------------------------------------ 11: the unready swing
def bot_step(blk, f, seed, plan, st):
    """misscheck.py's fighter, swinging again soon after a swing (so swings come before the gauge is full)."""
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
    st['stuck'] = st.get('stuck', 0) + 1 if key and key == st.get('last') else 0
    st['last'] = key
    if plan:
        return plan.pop(0)
    if st['stuck'] > 40:
        plan.extend([['U', 'D', 'L', 'R'][(f // 41 + seed) % 4]] * 30)
        st['stuck'] = 0
        return plan.pop(0)
    if best:
        dd, k, dx, dy = best
        face = ('L' if dx < 0 else 'R') if abs(dx) > abs(dy) else ('U' if dy < 0 else 'D')
        if abs(dx) < 26 and abs(dy) < 26:
            gap = (6, 14, 24, 40)[(f // 97 + seed) % 4]
            plan.extend(['B', 'B'] + [''] * gap)
            return face
        return face
    return 'RD'[(f // 90) % 2]


def put_beside(d, lb, mb):
    """The monster 18 px right of the leader, on its row and height."""
    p = d.peek(lb + 2, 10)
    d.poke(mb + 2, (p[0] + 18) & 255, (p[1] + ((p[0] + 18) >> 8)) & 255, p[2], p[3])
    d.poke(mb + 0x0B, p[9])


def swing_trial(d, lead, k, gauge):
    """Faces right with the monster beside, sets the leader's gauge (+$1ED: 0 full, else how far from full), swings.
    Returns the monster's HP lost over 30 frames, and the leader's first roll: 'hit' (the damage routine ran for the
    leader), 'unready' (and through C0:5381), 'miss' ($C0:4FE0 first), or None (no roll)."""
    lb, mb = 0xE000 + lead * 0x200, 0xE000 + k * 0x200
    allies = [0xE000 + j * 0x200 for j in range(3) if j != lead]
    blk = d.peek(0xE000, 0x200 * 15)
    others = [0xE000 + j * 0x200 for j in range(3, 15) if j != k and blk[j * 0x200 + 0x180] < 0x80]

    def away():
        """The allies 80 px left of the leader, so only the leader swings, and the other monsters 120 px right, so the
        swing hits only the one beside (Dec 3: a swing that also hit a second monster first killed it with the change,
        and the timing and the next roll after that were the kill's, not the change's)."""
        p = d.peek(lb + 2, 4)
        x = (p[0] | p[1] << 8) - 80
        for ab in allies:
            d.poke(ab + 2, x & 255, (x >> 8) & 255, p[2], p[3])
        x += 200
        for ob in others:
            d.poke(ob + 2, x & 255, (x >> 8) & 255)
    for _ in range(3):
        put_beside(d, lb, mb)
        away()
        d.run(1, 'R')
    put_beside(d, lb, mb)
    away()
    d.run(6)
    hp0 = d.u16(mb + 0x182)
    d.cmd('watchlog ' + LOG, True)
    put_beside(d, lb, mb)
    d.poke(lb + 0x1ED, gauge)
    roll, low = None, hp0
    for f in range(40):
        away()
        if f < 3:
            put_beside(d, lb, mb)
        d.run(1, 'B' if f < 2 else '')
        h = d.u16(mb + 0x182)
        low = min(low, h) if h <= hp0 else low        # a kill takes it to 0; a slot used again after can read anything
        d.cmd('watchlog ' + LOG, True)
        seq = [int(l.split()[1], 16) for l in open(LOG) if l.startswith('r')]
        if roll is None and seq:
            if 0xC04FE0 in seq and 0xC04FD0 not in seq:
                roll = 'miss'
            elif 0xC05381 in seq:
                roll = 'unready'
            elif 0xC05338 in seq:
                roll = 'hit'
    return hp0 - low, roll, hp0


SWING_STATES = ['3_Haunted_Forest_s3', '2_Gaias_Navel_s1', '7_The_Upper_Land_s3', '5_Gaias_Navel_s1', '13_Lofty_Mountain_pt_2_s3']

if 'swing' in PARTS:
    d = Drive(opts=ON)
    d.cmd('watch r C04F80 C05400')
    tmp = os.path.join(W, 'qol_swing.st')
    res = []
    for st in SWING_STATES:
        for trial in range(18):
            d.load(os.path.join(W, 'states', 'srm', st + '.st'))
            d.run(60 + 17 * trial)
            blk, hp = hps(d)
            lead = next((j for j in range(3) if blk[j * 0x200 + 0x2C] == 1), 0)
            live = [k for k in range(3, 15) if blk[k * 0x200 + 0x180] < 0x80 and 0 < hp[k] <= (blk[k * 0x200 + 0x184] | blk[k * 0x200 + 0x185] << 8) <= 30000]
            if not live:
                continue
            k = live[trial % len(live)]
            gauge = (0, 8, 24, 48)[trial % 4]
            d.save(tmp)
            outs = []
            for on, acc in ((False, False), (True, False), (True, True)):
                patch(d, SWING, on)
                patch(d, SWING_ACC, acc)
                d.load(tmp)
                outs.append(swing_trial(d, lead, k, gauge))
            patch(d, SWING, False)
            patch(d, SWING_ACC, False)
            res.append((st, trial, k, gauge, outs))
        got = [r for r in res if r[0] == st]
        print('%s: %d trials; rolls %s' % (st, len(got), ['%d:%s %s/%s, acc %s %s' % (r[3], r[4][0][1], r[4][0][0], r[4][1][0], r[4][2][1], r[4][2][0]) for r in got]), flush=True)
    d.close()
    unready = [r for r in res if r[4][0][1] == 'unready' and r[4][0][0] > 0]
    ready = [r for r in res if r[4][0][1] == 'hit' and r[4][0][0] > 0]
    early = [r for r in res if r[3] > 0 and r[4][0][1]]
    full = [r for r in res if r[3] == 0 and r[4][0][1]]
    print('swing: rolls with the gauge full: %d, %d missed; before it was full: %d, %d missed' % (
        len(full), sum(r[4][0][1] == 'miss' for r in full), len(early), sum(r[4][0][1] == 'miss' for r in early)), flush=True)
    check(len(unready) >= 3, 'swing: unready hits landed (%d)' % len(unready))
    check(len(ready) >= 3, 'swing: ready hits landed (%d)' % len(ready))
    check(all(r[4][1][1] == r[4][0][1] for r in res), 'swing: the same roll with and without, every trial')
    check(all(abs(r[4][1][0] - 2 * r[4][0][0]) <= 2 or (r[4][1][0] == r[4][1][2] and 2 * r[4][0][0] + 2 >= r[4][1][2]) for r in unready),
          'swing: an unready hit does twice the damage with it, within 2, or kills (%s)' % [
              '%d->%d%s' % (r[4][0][0], r[4][1][0], ' (killed, HP %d)' % r[4][1][2] if r[4][1][0] == r[4][1][2] else '') for r in unready])
    check(all(r[4][1][0] == r[4][0][0] for r in ready), 'swing: a ready hit the same with it (%s)' % ['%d->%d' % (r[4][0][0], r[4][1][0]) for r in ready])
    # The accuracy change on top: a full gauge's swing as before; an early swing that hit still hits, for at least as
    # much (the accuracy is also the glancing-hit roll's chance, C0:528E: under it a clean hit, else the damage scaled
    # down by it); one that missed may hit now (the same random number, held against twice the chance).
    check(all(r[4][2][:2] == r[4][1][:2] for r in res if r[3] == 0), 'swing+acc: a full gauge\'s swing the same as without it')
    more = [r for r in res if r[3] > 0 and r[4][1][1] == 'unready']
    check(all(r[4][2][1] == 'unready' and r[4][2][0] >= r[4][1][0] for r in more),
          'swing+acc: an early swing that hit still hits, for at least as much (%s)' % ['%d->%d' % (r[4][1][0], r[4][2][0]) for r in more])
    flips = [r for r in res if r[3] > 0 and r[4][1][1] == 'miss' and r[4][2][1] == 'unready']
    stays = [r for r in res if r[3] > 0 and r[4][1][1] == 'miss' and r[4][2][1] == 'miss']
    print('swing+acc: early swings that missed: %d now hit (%s), %d still miss' % (
        len(flips), ['%s %d' % (r[0][:12], r[4][2][0]) for r in flips], len(stays)), flush=True)
    check(not [r for r in res if r[4][1][1] != 'miss' and r[4][2][1] == 'miss'], 'swing+acc: no swing misses that hit without it')
    check(len(flips) >= 3, 'swing+acc: early swings that missed land with it (%d)' % len(flips))


# ------------------------------------------------------------------ 15: the ring
def shot_hash(d):
    px = d.shot_ppm(os.path.join(W, 'qol_shot.ppm'))
    return hashlib.sha1(px[2] if isinstance(px, tuple) else px).hexdigest()


# Y opens and closes the ring (B does nothing in it); U and D change rings.
RING_STEPS = ['Y'] + ['R'] * 9 + ['L'] * 9 + ['U'] + ['R'] * 9 + ['U'] + ['R'] * 9 + ['D'] + ['L'] * 5 + ['D'] + ['Y']
SLOT = 90       # frames a step: the slowest (a turn at Potos, 57) and the open (36) inside it, both runs in step


def ring_run(on, st):
    """Each step in a slot of SLOT frames, so both runs are at the same frame when the picture is taken (the ring's
    picture changes by itself at rest). The time to rest: the first frame of the slot from which the ring is open
    ($7D, closed after the last Y) with no animation ($1812 0) and no turn ($1806 0) to the slot's end."""
    d = Drive(opts=ON)
    patch(d, RING, on)
    d.load(os.path.join(W, 'states', 'srm', st + '.st'))
    d.run(90)
    out = []
    for i, b in enumerate(RING_STEPS):
        want = 0 if i == len(RING_STEPS) - 1 else 1
        d.run(2, b)
        ok = []
        for f in range(SLOT - 2):
            d.run(1)
            ok.append(d.u8(0x7D) == want and d.u8(0x1812) == 0 and d.u8(0x1806) == 0)
        t = next((f for f in range(len(ok)) if all(ok[f:])), None)
        out.append((b, None if t is None else t + 2, d.u8(0x7D), shot_hash(d), d.peek(0xE000, 6)))
        if i == len(RING_STEPS) - 2:        # the ring open and still, before the last Y
            ram = d.peek(0x0000, 0x2000) + d.peek(0x2000, 0x2000) + d.peek(0xC000, 0x2000) + d.peek(0xE000, 0x2000)
        if i in (0, 5, 20):
            d.shot(os.path.join(OUT, 'ring_%s_%s_%02d.png' % (st, 'on' if on else 'off', i)))
    d.close()
    return out, ram


if 'ring' in PARTS:
    for st in ('15_Pure_Land_s1', '1_Potos_s1'):
        (off, ram0), (on, ram1) = ring_run(False, st), ring_run(True, st)
        last = len(off) - 1
        same = [i for i in range(last) if off[i][3] == on[i][3]]
        print('%s: frames to rest without/with: %s' % (st, ' '.join('%s:%s/%s' % (o[0], o[1], n[1]) for o, n in zip(off, on))), flush=True)
        check(off[0][2] == 1 and on[0][2] == 1, '%s ring: Y opens the ring in both ($7D %d, %d)' % (st, off[0][2], on[0][2]))
        check(off[-1][2] == 0 and on[-1][2] == 0, '%s ring: Y closes it in both' % st)
        check(len(same) == last, '%s ring: the picture at the end of every step with the ring open the same with and without (%d of %d; differ at %s)'
              % (st, len(same), last, [i for i in range(last) if i not in same][:8]))
        check(all(o[1] is not None and n[1] is not None for o, n in zip(off, on)), '%s ring: every step comes to rest in its slot' % st)
        # With the ring open and still before the last Y: the game's memory the same but the ring's own page
        # ($1800-$18FF) and the sprite buffer ($0800-$0A1F: hidden entries left from the shorter animation; the
        # pictures, checked above, are the same). After the close the field runs on sooner with it (its timer, the
        # random numbers at $03F0, the people), so there only the party's place is held the same.
        addrs = [0x0000, 0x2000, 0xC000, 0xE000]
        diff = [addrs[i // 0x2000] + i % 0x2000 for i in range(len(ram0)) if ram0[i] != ram1[i]]
        other = [a for a in diff if not (0x1800 <= a < 0x1900 or 0x0800 <= a < 0x0A20)]
        print('%s ring: memory with the ring open at the end: %d bytes differ, %d outside the ring\'s page and the sprites %s' % (
            st, len(diff), len(other), ['%04x' % a for a in other[:16]]), flush=True)
        check(not other, '%s ring: the game\'s memory with the ring open the same with and without, but the ring\'s page and the sprites' % st)
        check(off[-1][4] == on[-1][4], '%s ring: the leader where it was after the close, with and without' % st)
        last = len(off) - 1
        for kind, pick in (('a turn', lambda j, b: b in 'LR'), ('the open', lambda j, b: j == 0),
                           ('a ring change', lambda j, b: b in 'UD'), ('the close', lambda j, b: j == last)):
            pairs = [(o[1], n[1]) for j, (o, n) in enumerate(zip(off, on)) if pick(j, o[0]) and o[1] and n[1]]
            if pairs:
                print('%s ring: %s %.1f frames without, %.1f with' % (st, kind, sum(p[0] for p in pairs) / len(pairs),
                                                                       sum(p[1] for p in pairs) / len(pairs)), flush=True)
                check(all(p[1] < p[0] for p in pairs), '%s ring: %s sooner with it, every time' % (st, kind))


# ------------------------------------------------------------------ 16: the chest
def chest_slot(blk):
    for k in range(3, 15):
        b = k * 0x200
        if blk[b + 0x180] in CHEST_SP and blk[b]:
            return k
    return None


if 'mkchest' in PARTS:
    os.makedirs(QDIR, exist_ok=True)
    made = False
    for seed in range(12):
        d = Drive(opts=ON)
        d.load(LOFTY)
        d.run(30 + 53 * seed)
        plan, st = [], {}
        for f in range(4000):
            blk, hp = hps(d)
            for k in range(3, 15):
                o = k * 0x200
                if blk[o + 0x180] < 0x80 and 1 < hp[k] <= 30000:
                    d.poke(0xE000 + o + 0x182, 1, 0)
            k = chest_slot(blk)
            if k is not None and blk[k * 0x200 + 0x180] == 0xEA:
                d.run(60)
                d.save(CHEST_ST)
                print('mkchest: start %d, frame %d: a chest in slot %d, saved %s' % (seed, f, k, CHEST_ST), flush=True)
                made = True
                break
            d.run(1, bot_step(blk, f, seed, plan, st))
        d.close()
        if made:
            break
    check(made, 'mkchest: a monster dropped a chest')


def chest_run(on, how, n=900):
    """The leader set beside the chest (the way there at Lofty Mountain is blocked; the walk isn't what is tested),
    facing it: how 'side' 12 px right on its row (the lock's left/right animation, D1:ED01), 'above' 12 px over it (the
    up/down one, D1:EC84). Then B every 8 frames until the opening starts ($D0 to 1). Returns the frame of that
    B, the frame its animation ends ($D0 back to 0), the frame the chest is gone (its message over: the find goes in
    the bag then), and the bag's change."""
    d = Drive(opts=ON)
    patch(d, CHEST, on)
    d.load(CHEST_ST)
    # Room in the bag: at this save the chest's Medical Herb "won't fit". $CC48 lists the items carried, the item in
    # bits 0-4 and how many in bits 5-7 (0x84: item 4, 4 of them), FF none: each count over 2 made 2.
    items = d.peek(0xCC48, 12)
    d.poke(0xCC48, *[v if v == 0xFF or v >> 5 <= 2 else (v & 0x1F) | 0x40 for v in items])
    bag0 = d.peek(0xCC24, 73)
    start, end = None, None
    for f in range(n):
        blk = d.peek(0xE000, 0x200 * 15)
        if start is not None and d.u8(0xD0) == 0:
            end = f
            break
        k = chest_slot(blk)
        b = ''
        if start is None and k is not None:
            lead = next((j for j in range(3) if blk[j * 0x200 + 0x2C] == 1), 0)
            cb = k * 0x200
            if f < 6:
                x, y = blk[cb + 2] | blk[cb + 3] << 8, blk[cb + 4] | blk[cb + 5] << 8
                if how == 'side':
                    x += 12 + (1 if f < 3 else 0)
                else:
                    y -= 12 + (1 if f < 3 else 0)
                d.poke(0xE000 + lead * 0x200 + 2, x & 255, x >> 8, y & 255, y >> 8)
                d.poke(0xE000 + lead * 0x200 + 0x0B, blk[cb + 0x0B])
            b = ('L' if how == 'side' else 'D') if f < 3 else ('B' if f % 8 in (6, 7) else '')
        d.run(1, b)
        if start is None and d.u8(0xD0) == 1:
            start = f
    gone = None
    for f in range(end or n, n):
        if chest_slot(d.peek(0xE000, 0x200 * 15)) is None:
            gone = f
            break
        d.run(1)
    bag1 = d.peek(0xCC24, 73)
    d.shot(os.path.join(OUT, 'chest_%s_%s.png' % (how, 'on' if on else 'off')))
    d.close()
    got = [(i, bag0[i], bag1[i]) for i in range(73) if bag0[i] != bag1[i]]
    return start, end, gone, got


if 'chest' in PARTS:
    if not os.path.exists(CHEST_ST):
        check(False, 'chest: no state (run mkchest first)')
    else:
        for how in ('side', 'above'):
            a, b = chest_run(False, how), chest_run(True, how)
            print('chest %s: without: opened at %s, animation over at %s, chest gone at %s, bag %s; with: %s, %s, %s, %s' % ((how,) + a + b), flush=True)
            check(None not in a[:3] and None not in b[:3], 'chest %s: opened, finished and gone in both' % how)
            check(a[3] and a[3] == b[3], 'chest %s: the same find in the bag with and without' % how)
            if None not in a[:3] and None not in b[:3]:
                check(b[1] - b[0] < a[1] - a[0], 'chest %s: the animation sooner with it (%d frames against %d)' % (how, b[1] - b[0], a[1] - a[0]))
                check(b[2] - b[0] < a[2] - a[0], 'chest %s: from the B to the find, sooner with it (%d frames against %d)' % (how, b[2] - b[0], a[2] - a[0]))

# ------------------------------------------------------------------ the options themselves (Dual 0.25)
if 'opts' in PARTS:
    ALL = (SWING, SWING_ACC, RING, CHEST)
    d = Drive(opts=ON)
    d.run(30)
    check(all(holds(d, r) == 'orig' for r in ALL), 'opts: off by default, the ROM the game\'s own')
    for r in ALL:
        d.opt(KEYS[id(r)], 'on')
    d.run(600)                                               # the title (map 0): no change there
    check(all(holds(d, r) == 'orig' for r in ALL), 'opts: set at the title, nothing changed there')
    d.load(FIELD)
    t = next((f for f in range(30) if d.run(1) or all(holds(d, r) == 'new' for r in ALL)), None)
    check(t is not None, 'opts: all four made in the field (frame %s)' % t)
    # With the ring open nothing changes, the ring's own change included; it goes once the ring closes.
    d.run(90)
    d.run(2, 'Y')
    d.run(60)
    opened = d.u8(0x7D)
    d.opt('dual_qol_ring', 'off')
    d.opt('dual_qol_chest', 'off')
    d.run(30)
    check(opened == 1 and holds(d, RING) == 'new' and holds(d, CHEST) == 'new',
          'opts: with the ring open ($7D %d) nothing changes, the ring\'s own included' % opened)
    d.run(2, 'Y')
    t = next((f for f in range(90) if d.run(1) or (holds(d, RING) == 'orig' and holds(d, CHEST) == 'orig')), None)
    check(t is not None and d.u8(0x7D) == 0, 'opts: the ring closed, the ring\'s and the chests\' bytes back (frame %s)' % t)
    check(holds(d, SWING) == 'new' and holds(d, SWING_ACC) == 'new', 'opts: the swing\'s two still on')
    for r in ALL:
        d.opt(KEYS[id(r)], 'off')
    d.run(5)
    check(all(holds(d, r) == 'orig' for r in ALL), 'opts: all off, the ROM the game\'s own again')
    # A state loaded keeps the options (the ROM isn't in a state), and a load in a scene waits for the field.
    for r in ALL:
        d.opt(KEYS[id(r)], 'on')
    d.run(5)
    d.load(LOFTY)
    d.run(5)
    check(all(holds(d, r) == 'new' for r in ALL), 'opts: a state loaded keeps them')
    for r in ALL:
        d.opt(KEYS[id(r)], 'off')
    d.run(5)
    d.close()

print('%d failed' % len(fails))
sys.exit(1 if fails else 0)
