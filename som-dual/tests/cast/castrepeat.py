#!/usr/bin/env python3
"""TAP TO CAST, one cast after another with nothing reloaded between (Dual 0.53). The user, Dec 22: "I can consistently cast the
wrong spell when ring speed is increased. Reproduce this bug with taps for lady's Ice saber and Cure water". The game opens a
spirit's spell ring at the spell last at its top, and until 0.52 the core counted from the first; castmatrix.py and
castcore.py load a fresh state for each case and check the MP and HP, so they never saw it. Here every cast is judged by the
spell the GAME cast: the caster's +$170, the number its MP code reads (the ROM's list, 0xA98E1).
    castrepeat.py OUT            every part, side by side, at both ring speeds; about 1.5 minutes
      rand  the girl and the sprite, 30 spells at random of every spirit they have (Dryad's at another save)
      left  Ice Saber and Cure Water after the ring was left in eleven ways (a spell cast by a tap, by hand on herself or on the
            boy, a ring turned and shut, the boy's own ring), at ten frame offsets each
      taps  real taps on the page's cards, Ice Saber and Cure Water in turn, at two saves
    SOM_DRIVE names another driver (0.52's fails rand, left and taps)."""
import json, os, random, subprocess, sys
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
SRM = os.path.join(os.path.expanduser(os.environ.get('SOM_WORK', '~/som-work')), 'states', 'srm')
OPTS = {'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on', 'dual_rewind': 'off'}
BASE = [0, 6, 12, 18, 39, 36, 24, 30]                 # by the spirit's flag: the sprite's first in the ROM's list (Lumina's is the girl's)
UNDINE = {9: 'Ice Saber', 10: 'Remedy', 11: 'Cure Water', None: 'nothing'}


def number(k, flag, place):
    return BASE[flag] + (3 if k == 1 and flag not in (4, 5) else 0) + place


class Game:
    def __init__(self, state, ring):
        from dualdrive import Drive
        self.d = d = Drive(opts=OPTS)
        d.run(30); d.load(os.path.join(SRM, state + '.st')); d.opt('dual_qol_ring', ring); d.run(60)
        assert d.rompeek(0x6C7C)[0] == (0x24 if ring == 'on' else 0x12), 'FAST RING MENU not made'

    def cstate(self):
        s = self.d.cmd('caststate', True).split(' ', 4)
        return int(s[0]), int(s[1]), s[4] if len(s) > 4 else ''

    def hands(self):
        return self.d.u8(0x7D) == 0 and not self.d.u8(0xD9) & 0x80

    def idle(self, n=0):
        for _ in range(900):
            if self.hands():
                break
            self.d.run(1)
        self.d.run(n)

    def full(self):
        """MP full, no one hurt or under a status, the monsters alive."""
        d = self.d
        for k in range(3):
            A = 0xE000 + 0x200 * k
            d.poke(A + 0x186, d.u8(A + 0x187)); d.poke(A + 0x182, *d.peek(A + 0x184, 2)); d.poke(A + 0x190, 0, 0)
        for m in range(3, 15):
            A = 0xE000 + 0x200 * m
            if d.u8(A) and d.u8(A + 0x180) < 0x57:      # 9,999 of 9,999: a dead one leaves the game's list
                d.poke(A + 0x182, 0x0F, 0x27, 0x0F, 0x27)

    def cast(self, k, flag, place, rec):
        """(the spell the game cast, the MP it took, why nothing)."""
        d, A = self.d, 0xE000 + 0x200 * k
        self.full(); mp0 = d.u8(A + 0x186)
        for _ in range(300):
            if d.cmd('cast %d %d %d %d' % (k, flag, place, rec), True) == '1':
                break
            d.run(1)
        else:
            return None, 0, 'refused'
        for _ in range(1900):
            d.run(1)
            st, _s, why = self.cstate()
            if st != 1:
                break
        if st != 2:
            return None, 0, 'gave up: ' + why
        for _ in range(900):
            if d.u8(A + 0x186) != mp0:
                return d.u8(A + 0x170), mp0 - d.u8(A + 0x186), ''
            d.run(1)
        return None, 0, 'made, no MP taken'

    def rest(self):
        q = 0
        for _ in range(200):
            self.d.run(1)
            q = q + 1 if self.d.u8(0x7D) and self.d.u8(0x1812) == 0 and self.d.u8(0x1806) == 0 and self.d.u8(0x181E) == 0x24 else 0
            if q >= 8:
                return

    def press(self, b):
        self.d.run(3, b); self.d.run(12); self.rest()

    def by_hand(self, k, flag, n, rec):
        """The same cast as a player makes it, slowly, the ring at rest before each press: True if the game takes the MP."""
        d, A = self.d, 0xE000 + 0x200 * k
        self.full(); mp0 = d.u8(A + 0x186)
        self.press('X')
        for done, b in ((lambda: d.u8(0x1808) == k, 'X'), (lambda: d.u8(0x1809) == 1, 'D'),
                        (lambda: d.u8(0x1881 + 2 * d.u8(0x180A)) == 0x96 + flag, 'L')):
            for _ in range(9):
                if done(): break
                self.press(b)
        self.press('B')
        for _ in range(3):
            if d.u8(0x19D3) == n: break
            self.press('L')
        d.run(3, 'B'); d.run(40)
        for _ in range(9):
            if d.u16(0x1800 + d.u8(0x1822)) == rec & 0xFFFF: break
            d.run(3, 'R'); d.run(14)
        else:
            return False
        d.run(3, 'B')
        for _ in range(900):
            d.run(1)
            if d.u8(A + 0x186) != mp0: return True
        return False


def rand(k, ring, seed, state='13_Lofty_Mountain_pt_2_s3'):
    g = Game(state, ring); d = g.d
    rnd = random.Random(seed)
    spells = []
    for flag in range(8):
        if (k == 1 and flag == 5) or (k == 2 and flag == 4) or not d.u8(0xCFA8 + flag):
            continue
        for p in range(3):
            n = number(k, flag, p)
            f, down, cost = d.rompeek(0x102AD8 + 64 * n)[0], d.rompeek(0x102ADE + 64 * n)[0], d.rompeek(0x102ADF + 64 * n)[0]
            # on the ring (not Mana Magic), not only for the fallen; no monsters near at _s2 (the save with Dryad)
            if not f & 0x40 and not down & 0x80 and not (f & 0x80 and state.endswith('_s2')):
                spells.append((flag, p, n, f, cost))
    bag = [rnd.choice(spells) for _ in range(30)]
    rnd.shuffle(bag)
    res = Counter(); odd = []; tmp = '/tmp/castrepeat_r%d.st' % os.getpid()
    for flag, p, n, f, cost in bag:
        g.idle(rnd.randrange(0, 90))
        # a monster the game would list ($D0:DAAA: its place on the screen 8-247 across, under 216 down)
        foes = [m for m in range(3, 15) if d.u8(0xE000 + 0x200 * m) == 1 and d.u8(0xE180 + 0x200 * m) < 0x57
                and 16 <= d.u16(0xE020 + 0x200 * m) < 240 and d.u16(0xE022 + 0x200 * m) < 208]
        if f & 0x80 and not foes:
            res['no monster on the screen'] += 1; d.run(120); continue
        rec = 0xE000 if not f & 0x80 else -1 if f & 1 else 0xE000 + 0x200 * foes[0]
        d.save(tmp)
        sid, mp, why = g.cast(k, flag, p, rec)
        kind = 'right' if sid == n and mp == cost else 'WRONG' if sid is not None else 'none'
        if kind == 'none':                            # does the game itself take it there, pressed by hand?
            d.save(tmp + '2'); d.load(tmp)
            if not g.by_hand(k, flag, n, rec):
                kind = 'the game refused by hand too'
            d.load(tmp + '2')
        res[kind] += 1
        if kind in ('WRONG', 'none'):
            odd.append('%s asked %d (spirit %d place %d), cast %s, MP %d of %d %s' % (kind, n, flag, p, sid, mp, cost, why))
    d.close()
    for x in (tmp, tmp + '2'):
        if os.path.exists(x): os.remove(x)
    return dict(res), odd, len(bag) - res.pop('no monster on the screen', 0)


LEFT = ['fresh', 'tap0', 'tap1', 'tap2', 'hand0', 'hand1', 'hand2', 'hand2b', 'magicY', 'spellY', 'boyY']


def left(sc, ring):
    g = Game('13_Lofty_Mountain_pt_2_s3', ring); d = g.d
    A = 0xE200
    tmp = '/tmp/castrepeat_%s_%s_%d.st' % (sc, ring, os.getpid())

    press = g.press


    def shut():
        for _ in range(6):
            if not d.u8(0x7D):
                break
            d.run(3, 'Y'); d.run(50)
        assert not d.u8(0x7D), 'the ring would not shut'
        g.idle()

    def magic():
        press('X')
        for _ in range(3):
            if d.u8(0x1808) == 1: break
            press('X')
        for _ in range(4):
            if d.u8(0x1809) == 1: break
            press('D')
        for _ in range(9):
            if d.u8(0x1881 + 2 * d.u8(0x180A)) == 0x97: break
            press('L')
    if sc.startswith('tap'):
        assert g.cast(1, 1, int(sc[3]), 0xE000)[0] is not None; g.idle()
    elif sc.startswith('hand'):                       # by hand, on herself (the hand's first) or, b, on the boy
        g.full(); mp0 = d.u8(A + 0x186)
        magic(); press('B')
        for _ in range(int(sc[4])): press('L')
        d.run(3, 'B'); d.run(40)
        if sc.endswith('b'):
            for _ in range(5):
                if d.u16(0x1800 + d.u8(0x1822)) == 0xE000: break
                d.run(3, 'R'); d.run(14)
        d.run(3, 'B')
        for _ in range(600):
            d.run(1)
            if d.u8(A + 0x186) != mp0: break
        assert d.u8(A + 0x170) == 9 + int(sc[4]), 'the cast by hand'
        g.idle()
    elif sc == 'magicY':
        magic(); shut()
    elif sc == 'spellY':                              # turned to the second spell, then shut: nothing cast
        magic(); press('B'); press('L'); shut()
    elif sc == 'boyY':
        press('Y'); shut()
    d.save(tmp)
    res = Counter(); odd = []
    for off in range(10):
        for place in (0, 2):
            d.load(tmp); d.run(off)
            sid, _mp, why = g.cast(1, 1, place, 0xE000)
            kind = 'right' if sid == 9 + place else 'WRONG' if sid is not None else 'none'
            res[kind] += 1
            if kind != 'right':
                odd.append('%s +%d frames: asked %s, cast %s %s' % (kind, off, UNDINE[9 + place], UNDINE.get(sid, sid), why))
    d.close(); os.remove(tmp)
    return dict(res), odd, 20


def taps(out, ring):
    sys.argv = ['castmatrix.py', out, '--host', 'core']
    import castmatrix as M
    G = 0xE200
    r = M.Rig2('castrepeat_' + ring, state='4_Elinees_castle_s1')
    res = Counter(); odd = []; n = 0
    try:
        r.link.set_viewport_size({'width': 640, 'height': 480})
        M.CTX.update(size=640, ring=ring); M.set_ring(r, ring == 'on')
        for st in ('13_Lofty_Mountain_pt_2_s3', '4_Elinees_castle_s1'):
            M.setup(r, st)
            for want in ['Ice Saber', 'Cure Water'] * 3:
                n += 1
                M.set_mp(r, 1, r.u8(G + 0x187)); M.hurt(r, 0, 0.5); M.warm(r, 6)
                M.open_card(r, 'repeat', 1, 'Undine')
                sp = next(s for s in M.spells_of(r, 1, 'Undine') if s['name'] == want)
                tc = M.tap_spell(r, 'repeat', sp)
                mp0 = r.u8(G + 0x186)
                M.tap_target(r, 'repeat', tc, 0xE000)
                for _ in range(900):
                    if r.cast is None:
                        break
                    r.step()
                for _ in range(360):
                    if r.u8(G + 0x186) != mp0:
                        break
                    r.step()
                sid = r.u8(G + 0x170) if r.u8(G + 0x186) != mp0 else None
                kind = 'right' if sid == sp['ix'] else 'WRONG' if sid is not None else 'none'
                res[kind] += 1
                if kind != 'right':
                    odd.append('%s %s: tapped %s, cast %s' % (kind, st, want, UNDINE.get(sid, sid)))
                M.until(r, lambda: M.in_hands(r), 200); M.warm(r, 120)
    finally:
        r.close()
    return dict(res), odd, n


def main():
    out = os.path.abspath(sys.argv[1])
    if '--part' in sys.argv:
        a = sys.argv[sys.argv.index('--part') + 1].split(',')
        got = rand(int(a[1]), a[2], int(a[3]), *a[4:]) if a[0] == 'rand' else left(a[1], a[2]) if a[0] == 'left' else taps(out, a[1])
        print('\nRESULT ' + json.dumps(got))
        return 0
    os.makedirs(out, exist_ok=True)
    parts = ['taps,%s' % r for r in ('off', 'on')] + ['rand,%d,%s,%d' % (k, r, s) for k in (1, 2) for r, s in (('off', 1), ('on', 2))] \
        + ['rand,1,off,3,13_Lofty_Mountain_pt_2_s2', 'rand,1,on,4,13_Lofty_Mountain_pt_2_s2'] \
        + ['left,%s,%s' % (s, r) for s in LEFT for r in ('off', 'on')]
    live, fails, tot = [], 0, Counter()

    def reap(p, part, log):
        nonlocal fails
        p.wait(); log.close()
        txt = open(log.name).read()
        line = [x for x in txt.splitlines() if x.startswith('RESULT ')]
        if not line and 'Cannot fast-forward to the past' in txt:      # the rig's page took over a second to load: once more
            subprocess.run([sys.executable, os.path.abspath(__file__), out, '--part', part], stdout=open(log.name, 'w'), stderr=subprocess.STDOUT)
            line = [x for x in open(log.name).read().splitlines() if x.startswith('RESULT ')]
        if not line:
            print('FAIL %-22s no result: %s' % (part, txt.strip().splitlines()[-1:] or '')); fails += 1; return
        res, odd, n = json.loads(line[-1][7:])
        no = res.get('the game refused by hand too', 0)
        ok = res.get('right', 0) + no == n and res.get('right', 0) > n // 2
        fails += not ok
        tot.update({(part.split(',')[0], kk): v for kk, v in res.items()})
        print('%s %-22s %d of %d the spell asked for%s' % ('ok  ' if ok else 'FAIL', part, res.get('right', 0), n, ('' if not no else '; %d the game would not take by hand either' % no) if ok else '  ' + str(res)))
        for o in odd[:4]:
            print('       ' + o)
    for part in parts:
        if len(live) >= 12:                           # 12 drivers at once
            reap(*live.pop(0))
        log = open(os.path.join(out, 'castrepeat_%s.log' % part.replace(',', '_')), 'w')
        live.append((subprocess.Popen([sys.executable, os.path.abspath(__file__), out, '--part', part], stdout=log, stderr=subprocess.STDOUT), part, log))
    for x in live:
        reap(*x)
    print('castrepeat: %s; %d parts failed' % (', '.join('%s %s %d' % (a, b, v) for (a, b), v in sorted(tot.items())), fails))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
