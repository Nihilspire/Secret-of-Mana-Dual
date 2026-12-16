#!/usr/bin/env python3
"""PLAYTEST CODES' EXP MULTIPLIER and DROP MULTIPLIER (Dual 0.49; native/somdev.inc) against the game, on the driver,
set through the core's options as the app sets them (dual_dev_exp 1/2/4/8, dual_dev_drop 1/2/4/8/all). The user, Dec 16:
"ADD an exp and item drop chance multiplier to dev codes".
  1. The bytes: the game's own at load (the hook at $C0:447A, the drop roll's AND operand at $C0:428E, the padding at
     $CA:FF70); set in the field: JSL $CA:FF80 / BRA $448C and the stub (written out here independently), the operand
     1F/0F/07/00; with the ring open nothing changes until it closes; 1x puts the game's bytes back; a state load keeps the
     change (the ROM isn't in a state); none of it at the title with no option.
  2. EXP: from Lofty Mountain (the monsters put on 1 HP, a bot swinging) at 1x, 2x, 4x and 8x: at every kill each living
     hero in the party gets the dead monsters' experience (their +$18D, which equals the enemy stats table's
     0x101C10 + 29 x species) times the multiplier, exactly; a hero not eligible gets none.
  3. The cap: the boy's EXP poked to 9,999,000, a kill at 8x: 9,999,999 (the game's own cap after the stub).
  4. DROPS: watches on the roll (r written to $A8 at $C0:4290, then $C0:42A1 no chest or $C0:42A4 a chest): at every
     death r is 1 to the multiplier's top (64, 32, 16, 8, or 1 for ALWAYS) and the game's choice is (+$1CE & $3F) >= r (or
     +$1CE bit 6); a chest (species $EA 108-150 frames after the death) for each choice of one and no other; at ALWAYS
     every death with a drop byte drops.
Needs the desktop driver built with DUAL_TRACE (tools/build_native.sh host). About 3 minutes.
    python3 tests/devcheck.py [--quick]
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dualdrive import Drive, W, ROM  # noqa: E402

QUICK = '--quick' in sys.argv
ST = os.path.join(W, 'states', 'srm', '13_Lofty_Mountain_pt_2_s3.st')
PLACES = [ST, os.path.join(W, 'states', 'srm', '7_The_Upper_Land_s3.st')]    # misscheck.py's two fights
LOG = os.path.join(W, 'devcheck_watch.log')
rom = open(ROM, 'rb').read()
HOOK, DROP, STUB, PAD = 0x447A, 0x428E, 0xAFF80, 0xAFF70
HOOK_ORIG = bytes([0xB9, 0x8D, 0xE1, 0x18, 0x7D, 0x8D])
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def s16(v):
    return v - 0x10000 if v > 0x7FFF else v


def stub_bytes(sh):
    """The stub as the test reads the plan in somdev.inc: the monster's EXP shifted sh times into 24 bits, then the add."""
    b = [0xB9, 0x8D, 0xE1, 0x85, 0xD0, 0xE2, 0x20, 0x64, 0xD2]
    for i in range(3):
        b += [0xC2, 0x20, 0x06, 0xD0, 0xE2, 0x20, 0x26, 0xD2] if i < sh else [0xC2, 0x20, 0xEA, 0xEA, 0xE2, 0x20, 0xEA, 0xEA]
    b += [0xC2, 0x20, 0xA5, 0xD0, 0x18, 0x7D, 0x8D, 0xE1, 0x85, 0xD0, 0xE2, 0x20, 0xA5, 0xD2, 0x7D, 0x8F, 0xE1, 0x85, 0xD2, 0x6B]
    return bytes(b)


def exp_of(m, k):
    o = k * 0x200
    return m[o + 0x18D] | m[o + 0x18E] << 8 | m[o + 0x18F] << 16


def play(d, frames, on_frame, one_hp=True, until=None):
    """The kill bot (misscheck.py's): faces the nearest monster on the screen and swings; monsters on 1 HP."""
    blk = d.peek(0xE000, 0x200 * 15)
    plan, stuck, lastd = [], 0, None
    for f in range(frames):
        if one_hp:
            for k in range(3, 15):
                o = k * 0x200
                sp, hp, mx = blk[o + 0x180], blk[o + 0x182] | blk[o + 0x183] << 8, blk[o + 0x184] | blk[o + 0x185] << 8
                if sp < 0x55 and 0 < mx < 30000 and hp > 1:
                    d.poke(0xE000 + o + 0x182, 1, 0)
        lead = next((k for k in range(3) if blk[k * 0x200 + 0x2C] == 1), 0)
        lo = lead * 0x200
        lx, ly = s16(blk[lo + 0x20] | blk[lo + 0x21] << 8), s16(blk[lo + 0x22] | blk[lo + 0x23] << 8)
        best = None
        for k in range(3, 15):
            o = k * 0x200
            sp, hp, mx = blk[o + 0x180], blk[o + 0x182] | blk[o + 0x183] << 8, blk[o + 0x184] | blk[o + 0x185] << 8
            if sp >= 0x55 or not mx or mx > 30000 or not hp:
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
            plan = [['U', 'D', 'L', 'R'][(f // 41) % 4]] * 30
            b = plan.pop(0); stuck = 0
        elif best:
            dd, k, dx, dy = best
            face = ('L' if dx < 0 else 'R') if abs(dx) > abs(dy) else ('U' if dy < 0 else 'D')
            if abs(dx) < 26 and abs(dy) < 26:
                plan = [face, 'B', 'B'] + [''] * 30
                b = plan.pop(0)
            else:
                b = face
        else:
            b = 'RD'[(f // 90) % 2]
        d.run(1, b)
        after = d.peek(0xE000, 0x200 * 15)
        on_frame(f, blk, after)
        blk = after
        if until and until():
            break


def deaths(before, after):
    """Monster slots whose HP went to 0 this frame: [(slot, species, its EXP +$18D, its drop byte +$1CE)]."""
    out = []
    for k in range(3, 15):
        o = k * 0x200
        hp0, hp1 = before[o + 0x182] | before[o + 0x183] << 8, after[o + 0x182] | after[o + 0x183] << 8
        if hp0 and not hp1 and before[o + 0x180] < 0x80 and before[o + 0x184]:
            out.append((k, before[o + 0x180], before[o + 0x18D] | before[o + 0x18E] << 8, before[o + 0x1CE]))
    return out


# ---------------------------------------------------------------- 1. the bytes
d = Drive()
d.run(600)                                                       # the title, no option set
check(d.rompeek(HOOK, 6) == HOOK_ORIG and d.rompeek(DROP)[0] == 0x3F and d.rompeek(PAD, 144) == b'\xff' * 144,
      'at the title with no option: the hook, the drop roll and the padding are the game\'s own')
d.load(ST)
d.run(2)
d.opt('dual_dev_exp', '2'); d.run(1)
check(d.rompeek(HOOK, 6) == bytes([0x22, 0x80, 0xFF, 0xCA, 0x80, 0x0C]) and d.rompeek(STUB, 53) == stub_bytes(1),
      'EXP 2x in the field: JSL $CA:FF80 / BRA $448C, and the stub with one shift')
for m, sh in ((4, 2), (8, 3)):
    d.opt('dual_dev_exp', str(m)); d.run(1)
    check(d.rompeek(STUB, 53) == stub_bytes(sh) and d.rompeek(HOOK, 2) == b'\x22\x80', 'EXP %dx: the stub with %d shifts' % (m, sh))
check(d.cmd('getopt dual_dev_exp', True) == '8', 'getopt dual_dev_exp reads 8')
d.opt('dual_dev_exp', '1'); d.run(1)
check(d.rompeek(HOOK, 6) == HOOK_ORIG, 'EXP 1x: the game\'s own bytes back at the hook')
for v, b in (('2', 0x1F), ('4', 0x0F), ('8', 0x07), ('all', 0x00), ('1', 0x3F)):
    d.opt('dual_dev_drop', v); d.run(1)
    check(d.rompeek(DROP)[0] == b, 'DROP %s: the roll\'s AND #$%02X' % (v, b))
check(d.cmd('getopt dual_dev_drop', True) == '1', 'getopt dual_dev_drop reads 1')
# the ring open: nothing changes until it closes
for i in range(40):
    d.run(1, 'Y' if i < 3 else '')
    if d.u8(0x7D):
        break
ring = d.u8(0x7D)
d.run(40)                                                        # the ring at rest
d.opt('dual_dev_drop', '8'); d.opt('dual_dev_exp', '4'); d.run(5)
held = d.rompeek(DROP)[0] == 0x3F and d.rompeek(HOOK, 6) == HOOK_ORIG
d.run(2, 'Y')
for i in range(120):
    d.run(1)
    if not d.u8(0x7D):
        break
d.run(3)
check(ring == 1 and held and d.rompeek(DROP)[0] == 0x07 and d.rompeek(HOOK, 2) == b'\x22\x80',
      'with the ring open (ring %d) both wait, and come once it closes' % ring)
d.load(ST); d.run(2)
check(d.rompeek(DROP)[0] == 0x07 and d.rompeek(HOOK, 2) == b'\x22\x80', 'a state load keeps them (the ROM isn\'t in a state)')
d.close()
d = Drive(opts={'dual_dev_exp': '8', 'dual_dev_drop': 'all'})
d.run(600)
check(d.rompeek(HOOK, 6) == HOOK_ORIG and d.rompeek(DROP)[0] == 0x3F,
      'set before a game: at the title (no leader) nothing changes yet')
d.close()

# ---------------------------------------------------------------- 2. EXP at each multiplier
FR = 900 if QUICK else 1500
for m in (1, 2, 4, 8):
    d = Drive()
    d.opt('dual_dev_exp', str(m))
    res = {'kills': 0, 'bad': [], 'table': [], 'heroes': 0, 'kinds': set()}

    def on_frame(f, before, after, m=m, res=res):
        dead = deaths(before, after)
        gain = [exp_of(after, h) - exp_of(before, h) for h in range(3)]
        if not dead:
            if any(gain):
                res['bad'].append('f%d: EXP %s with no kill' % (f, gain))
            return
        want = sum(e for _, _, e, _ in dead) * m
        for k, sp, e, _ in dead:
            t = rom[0x101C10 + 29 * sp] | rom[0x101C11 + 29 * sp] << 8
            res['kinds'].add(sp)
            if t != e:
                res['table'].append((sp, e, t))
        for h in range(3):
            o = h * 0x200
            ok_h = before[o] == 1 and (before[o + 0x182] | before[o + 0x183] << 8)
            exp_want = min(exp_of(before, h) + want, 9999999) - exp_of(before, h) if ok_h else 0
            if gain[h] != exp_want:
                res['bad'].append('f%d: hero %d +%d, wanted +%d (%d killed)' % (f, h, gain[h], exp_want, len(dead)))
            res['heroes'] += bool(ok_h)
        res['kills'] += len(dead)

    for path in PLACES:                                          # set once, kept through the loads
        d.load(path)
        d.run(2)
        play(d, FR, on_frame)
    d.close()
    check(res['kills'] >= 4 and not res['bad'],
          'EXP %dx: %d kills of %d kinds at %d places, every hero\'s gain the monsters\' EXP x %d exactly (%d hero awards)%s'
          % (m, res['kills'], len(res['kinds']), len(PLACES), m, res['heroes'],
             '; ' + '; '.join(res['bad'][:4]) if res['bad'] else ''))
    check(not res['table'], 'EXP %dx: each dead monster\'s +$18D is the stats table\'s 0x101C10 + 29 x species %s'
          % (m, res['table'][:3] if res['table'] else ''))

# ---------------------------------------------------------------- 3. the cap
d = Drive()
d.load(ST)
d.opt('dual_dev_exp', '8')
d.run(2)
v = 9999000
d.poke(0xE18D, v & 255, v >> 8 & 255, v >> 16)
cap = {'done': False, 'exp': None}


def on_cap(f, before, after):
    if deaths(before, after) and not cap['done']:
        cap['done'] = True
        cap['exp'] = exp_of(after, 0)


play(d, 3000, on_cap, until=lambda: cap['done'])
d.close()
check(cap['exp'] == 9999999, 'the cap: the boy at 9,999,000, a kill at 8x: %s (9,999,999)' % cap['exp'])

# ---------------------------------------------------------------- 4. DROPS
TOP = {'1': 64, '2': 32, '4': 16, '8': 8, 'all': 1}
ROUNDS = 2 if QUICK else 6
for v in ('1', '2', '8', 'all'):
    d = Drive()
    d.opt('dual_dev_drop', v)
    d.cmd('watch w 7E0000 7E1FFF')                               # the roll's STA $A8 (the direct page is $0300)
    d.cmd('watch r C042A1 C042A5')                               # the choice: $C0:42A1 none, $C0:42A4 a chest
    st = {'rolls': [], 'bad': [], 'chests': 0, 'deaths': 0, 'chosen': [], 'late': 0}

    def on_drop(f, before, after, st=st, v=v):
        # The death (HP to 0), the species to a death type ($C0:4278: $F9 + (+$1CA & $1E) / 2, $F9 at the Upper Land,
        # $FA or $FD at Lofty Mountain), the EXP and the roll come in one frame (seen on the driver): each roll is a
        # monster whose HP went to 0 and species changed this frame, in slot order.
        d.cmd('watchlog ' + LOG, True)
        rs, picks = [], []
        for line in open(LOG):
            p = line.split()
            if len(p) < 4:
                continue
            a, pc = int(p[1], 16), int(p[3], 16)
            if p[0] == 'w' and pc == 0xC04292 and (a & 0xFF) == 0xA8:
                rs.append(int(p[2], 16))
            elif p[0] == 'r' and a in (0xC042A1, 0xC042A4):
                picks.append(a == 0xC042A4)
        dead = deaths(before, after)
        fell = [k for k, sp, _, _ in dead if after[k * 0x200 + 0x180] != sp]
        st['deaths'] += len(dead)
        if len(rs) != len(fell) or len(picks) != len(rs):
            st['bad'].append('f%d: %d rolls, %d choices, %d monsters fallen' % (f, len(rs), len(picks), len(fell)))
            return
        for r, pick, k in zip(rs, picks, fell):
            c = before[k * 0x200 + 0x1CE]
            st['rolls'].append((r, c, pick))
            if not 1 <= r <= TOP[v]:
                st['bad'].append('f%d: r %d past %d' % (f, r, TOP[v]))
            if pick != (bool(c & 0x40) or (c & 0x3F) >= r):
                st['bad'].append('f%d: r %d, drop byte %02X, the game chose %s' % (f, r, c, pick))
            if pick:
                st['chosen'].append(f)
        for k in range(3, 15):                                   # a chest: $EA once it has fallen (108-150 frames on)
            if after[k * 0x200 + 0x180] == 0xEA and before[k * 0x200 + 0x180] != 0xEA:
                st['chests'] += 1

    # rounds from each place, each after a different wait, so the random numbers differ
    for path in PLACES:
        for rnd in range(ROUNDS):
            d.load(path)
            d.run(2 + 23 * rnd)
            d.cmd('watchlog ' + LOG, True)                       # nothing from the wait
            st['chosen'] = []
            play(d, 520, on_drop)
            st['late'] += sum(1 for f in st['chosen'] if f > 520 - 160)   # chosen too late to have fallen in the round
    d.close()
    n = len(st['rolls'])
    drops = sum(1 for r in st['rolls'] if r[2])
    cs = sorted({r[1] for r in st['rolls']})
    rmax = max([r[0] for r in st['rolls']] or [0])
    check(n >= 10 and n == st['deaths'] and not st['bad'],
          'DROP %s: %d deaths, %d rolls, r 1-%d (at most %d seen) and the game\'s choice (+$1CE & $3F) >= r every time; '
          '%d chests chosen (drop bytes %s)%s' % (v, st['deaths'], n, TOP[v], rmax, drops, ['%02X' % c for c in cs],
                                                  '; ' + '; '.join(st['bad'][:4]) if st['bad'] else ''))
    check(drops - st['late'] <= st['chests'] <= drops, 'DROP %s: a chest came out for each choice of one and no other '
          '(%d chests, %d chosen, %d of them too late in a round to have fallen)' % (v, st['chests'], drops, st['late']))
    if v == 'all':
        check(drops == sum(1 for r in st['rolls'] if r[1] & 0x7F), 'DROP ALWAYS: every death with a drop byte dropped')
    else:                                                        # the share chosen against the chance, loosely
        want = sum(min(1.0, (r[1] & 0x3F) / TOP[v]) if not r[1] & 0x40 else 1.0 for r in st['rolls'])
        print('     DROP %s: %d chests chosen, %.1f expected from the drop bytes' % (v, drops, want), flush=True)

print('%d failed' % len(fails))
if fails:
    print('FAILED:\n  ' + '\n  '.join(fails))
    sys.exit(1)
print('DEVCHECK PASS')
