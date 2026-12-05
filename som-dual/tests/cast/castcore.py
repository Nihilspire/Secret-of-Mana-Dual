#!/usr/bin/env python3
"""TAP TO CAST in the core (Dual 0.35; native/somfix.inc): what castmatrix.py (the page and the core together) doesn't
reach, on the driver alone, as the app runs (NO SLOWDOWN, WIDESCREEN, ALLIES KEEP UP, REWIND on):
  1. a cast made while the player holds Right and B: the player's buttons wait, the game takes the cast's;
  2. the core's refusals: a cast being made, the ring open, a scene ($D9 bit 7), the caster down, numbers out of range;
  3. the caster leading (player 1 switched to the girl with SELECT): the ring opened with Y, not X;
  4. an ally outside the game's box: ALLIES KEEP UP brings her over and holds the press back two frames, and the press
     still reaches the game (held again until it does);
  5. a state loaded and a rewind in the middle of a cast: given up ('failed'), no press after, the game in the player's
     hands;
  6. giving up: a spirit not on the ring, a target not in the game's list: the ring closed with Y, no MP spent.
    python3 tests/cast/castcore.py
Nothing is drawn (no game art)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from dualdrive import Drive, W  # noqa: E402

OPTS = {'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on', 'dual_rewind': 'on'}
LOFTY = os.path.join(W, 'states', 'srm', '13_Lofty_Mountain_pt_2_s3.st')
BOY, GIRL = 0xE000, 0xE200
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)
    return ok


def cstate(d):
    s = d.cmd('caststate', True).split(' ', 4)
    return {'st': int(s[0]), 'step': int(s[1]), 'frames': int(s[2]), 'casts': int(s[3]), 'why': s[4] if len(s) > 4 else ''}


def hp(d, k):
    return d.u16(0xE000 + 0x200 * k + 0x182)


def mp(d, k):
    return d.u8(0xE000 + 0x200 * k + 0x186)


def hands(d):
    return d.u8(0x7D) == 0 and not d.u8(0xD9) & 0x80


def fresh(d):
    d.load(LOFTY)
    d.run(30)
    d.poke(GIRL + 0x186, d.u8(GIRL + 0x187))           # the girl's MP full
    d.poke(BOY + 0x182, 30, 0)                          # the boy hurt
    d.run(2)


def cast(d, k, flag, place, rec):
    return d.cmd('cast %d %d %d %d' % (k, flag, place, rec), True) == '1'


RING = []                                               # the magic ring's spirits as the game laid them out (icons)


def until_done(d, btn='', most=1500):
    for f in range(most):
        d.run(1, btn)
        s = cstate(d)
        if s['step'] == 4 and not RING:                  # turning to the spirit: the magic ring is up
            RING[:] = [d.u8(0x1881 + 2 * p) for p in range(d.u8(0x180B))]
        if s['st'] != 1:
            return s, f + 1
    return cstate(d), most


def settle(d, k, mp0, most=400):
    """Frames until hero k's MP isn't mp0 (the game takes it about 2 s after the last press), then the ring shut."""
    got = None
    for f in range(most):
        if mp(d, k) != mp0:
            got = f
            break
        d.run(1)
    for _ in range(120):
        if hands(d):
            break
        d.run(1)
    d.run(60)
    return got


def made(d, tag, k, flag, place, rec, btn='', cost=2, target=None):
    mp0, hp0 = mp(d, k), hp(d, target) if target is not None else None
    if not check(cast(d, k, flag, place, rec), '%s: taken' % tag):
        return None
    s, f = until_done(d, btn)
    check(s['st'] == 2, '%s: made in %d frames (%s)' % (tag, f, s))
    if btn:
        d.run(1)
    at = settle(d, k, mp0)
    check(mp0 - mp(d, k) == cost, '%s: MP %d -> %d, the cost %d (taken %s frames on)' % (tag, mp0, mp(d, k), cost, at))
    if target is not None:
        d.run(120)
        check(hp(d, target) > hp0, '%s: the target\'s HP %d -> %d' % (tag, hp0, hp(d, target)))
    check(hands(d), '%s: the ring closed, the game in the player\'s hands' % tag)
    return s


def gives_up(d, tag, k, flag, place, rec, why):
    mp0 = mp(d, k)
    if not check(cast(d, k, flag, place, rec), '%s: taken' % tag):
        return
    s, f = until_done(d)
    check(s['st'] == 3 and why in s['why'], '%s: given up in %d frames: %r (step %d)' % (tag, f, s['why'], s['step']))
    d.run(200)
    check(hands(d), '%s: the ring closed again ($7D %d)' % (tag, d.u8(0x7D)))
    check(mp(d, k) == mp0, '%s: no MP spent (%d -> %d)' % (tag, mp0, mp(d, k)))


def main():
    d = Drive(opts=OPTS)
    try:
        d.run(60)
        # 1. made, the player holding Right and B; 2. a second tap while it is made
        fresh(d)
        x0 = d.u16(BOY + 0x02)
        made_ok = cast(d, 1, 1, 2, BOY)
        check(made_ok, 'Cure Water on the boy: taken')
        check(not cast(d, 2, 0, 0, 0xE600), 'a second tap while it is made: refused')
        s, f = until_done(d, 'RB')
        check(s['st'] == 2, 'made with Right and B held throughout, %d frames (%s)' % (f, s))
        check(abs(d.u16(BOY + 0x02) - x0) < 4, 'the boy didn\'t walk on the held Right (x %d -> %d)' % (x0, d.u16(BOY + 0x02)))
        settle(d, 1, d.u8(GIRL + 0x187))
        check(mp(d, 1) == d.u8(GIRL + 0x187) - 2, 'MP spent: 2 (%d of %d)' % (mp(d, 1), d.u8(GIRL + 0x187)))
        d.run(120)
        check(hp(d, 0) > 30, 'the boy healed (HP %d)' % hp(d, 0))
        check(hands(d), 'the game in the player\'s hands after')

        # 2. the core's refusals
        fresh(d)
        d.tap('Y', 60)
        check(d.u8(0x7D) != 0, 'the boy\'s ring opened by the player')
        check(not cast(d, 1, 1, 2, BOY), 'the ring open: refused')
        d.tap('Y', 60)
        d.run(30)
        check(hands(d), 'the player closed it')
        ctl = d.u8(0xD9)
        d.poke(0xD9, ctl | 0x80)
        check(not cast(d, 1, 1, 2, BOY), 'a scene ($D9 bit 7): refused')
        d.poke(0xD9, ctl)
        hg = hp(d, 1)
        d.poke(GIRL + 0x182, 0, 0)
        check(not cast(d, 1, 1, 2, BOY), 'the caster down: refused')
        d.poke(GIRL + 0x182, hg & 255, hg >> 8)
        bad = [(3, 1, 2, BOY), (-1, 1, 2, BOY), (1, 8, 2, BOY), (1, 1, 3, BOY), (1, 1, 2, 0x1234), (1, 1, 2, 0x10000)]
        check(not any(cast(d, *a) for a in bad), 'numbers out of range: refused (%s)' % bad)
        check(cstate(d)['st'] != 1, 'nothing being made after the refusals')

        # 3. the girl leading: Y opens her ring
        fresh(d)
        d.tap('E', 40)
        check(d.u8(0xD9) & 7 == 2, 'SELECT: player 1 has the girl ($D9 %02x)' % d.u8(0xD9))
        made(d, 'the girl leading', 1, 1, 2, BOY, target=0)

        # 4. an ally outside the box: brought over, the X held back, still reaching the game
        fresh(d)
        w0 = int(d.cmd('allies', True).split()[0])
        d.poke(GIRL + 0x02, *divmod(d.u16(BOY + 0x02) + 100, 256)[::-1])
        d.poke(GIRL + 0x04, *divmod(d.u16(BOY + 0x04), 256)[::-1])
        d.run(2)
        sx = d.u16(GIRL + 0x20)
        check(not 0x38 <= sx < 0xC8, 'the girl outside the box (screen x %d)' % sx)
        made(d, 'an ally outside the box', 1, 1, 2, BOY, target=0)
        w1 = int(d.cmd('allies', True).split()[0])
        check(w1 > w0, 'ALLIES KEEP UP brought her over for the ring (warps %d -> %d)' % (w0, w1))

        # 5. a state loaded, a rewind
        fresh(d)
        cast(d, 1, 1, 2, BOY)
        d.run(40)
        check(cstate(d)['st'] == 1, 'a cast being made 40 frames on')
        d.load(LOFTY)
        s = cstate(d)
        check(s['st'] == 3 and 'loaded' in s['why'], 'a state loaded: given up (%s)' % s)
        d.run(10)
        check(hands(d), 'the loaded game in the player\'s hands')
        fresh(d)
        d.run(120)
        mp0 = mp(d, 1)
        cast(d, 1, 1, 2, BOY)
        d.run(60)
        check(cstate(d)['st'] == 1, 'a cast being made 60 frames on ($7D %d)' % d.u8(0x7D))
        r = d.cmd('rw 90', True)
        s = cstate(d)
        check(s['st'] == 3 and 'loaded' in s['why'], 'a rewind of 90 steps (%s): given up (%s)' % (r, s))
        d.run(300)
        check(hands(d) and mp(d, 1) == mp0, 'after: the game in the player\'s hands, no MP spent (%d -> %d), no press made' % (mp0, mp(d, 1)))

        # 6. giving up
        # (a spirit the game's own ring lacks: poking $CFA8, as the page's tests do, doesn't take one off the ring)
        fresh(d)
        lack = [f for f in range(8) if 0x96 + f not in RING]
        if check(bool(lack), 'the girl\'s magic ring here: %s; a spirit not on it: flag %s' % (' '.join('%02x' % c for c in RING), lack[:1])):
            gives_up(d, 'a spirit not on the ring', 1, lack[0], 0, BOY, 'no such spirit')
        fresh(d)
        gives_up(d, 'Cure Water on a monster', 1, 1, 2, 0xE600, 'not in the game\'s list')
        fresh(d)
        made(d, 'made again after', 1, 1, 2, BOY, target=0)
    finally:
        d.close()
    print('castcore: %d failed' % len(fails), flush=True)
    for f in fails:
        print('FAILED', f)
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
