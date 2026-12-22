#!/usr/bin/env python3
"""TAP TO CAST, a matrix of cases (the user, Dec 4: "Run more simulated tests to make sure it functions without bugs. Check
with full MP and not enought, with some spirits and none. Also try with faster ring on and off").

The game in the Dual's core on the desktop driver and the page (som-link/page, the Dual's mode) in lockstep, as
castclip.py films it, with a stand-in host for N.castSpell. The host refuses as a real one should (no game, the pause menu,
a cast already being made, the ring open, a scene, the caster down) and otherwise presses the game's own ring press by
press, each checked against the ring's state (castclip.cast_gen). Fingers are real clicks on the page's tap boxes.

Cast cases (the host makes them): full MP, MP exactly the cost, MP taken away after the tap, one spirit, two, seven, the
spirits poked down to Shade alone and Lumina alone, Revivifier on a fallen hero, one monster and all of them, the whole
party, a second tap while a cast is being made, a tap with the ring open. Page cases: no spirits (two saves and poked),
the girl not in the party, MP 1 and 0, MP or spirits taken away with a card open, the caster down, Revivifier with no one
down. Each with FAST RING MENU (dual_qol_ring) off and on, at 640 x 480 and 277 x 468.
    castmatrix.py OUT [--rings off,on] [--sizes 640,277] [--only a,b] [--host core|py]
--host core (Dual 0.35, the default): the cast is the core's own (somfix.inc, the driver's `cast` and `caststate`), and
each tap's answer is checked against the stand-in's refusals; --host py: the stand-in.
Pictures (game art) to OUT, under Renders; results.json there."""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ARGV = sys.argv[1:]
sys.argv = sys.argv[:1]
import castclip as C  # noqa: E402
R = C.R

OUT = ARGV[0]
os.makedirs(OUT, exist_ok=True)


def arg(name, dflt):
    return ARGV[ARGV.index(name) + 1].split(',') if name in ARGV else dflt


RINGS = arg('--rings', ['off', 'on'])
SIZES = [int(s) for s in arg('--sizes', ['640', '277'])]
ONLY = set(arg('--only', []))
# --host core (Dual 0.35, the default): N.castSpell is the core's own (the driver's `cast` and `caststate`, somfix.inc's
# TAP TO CAST), checked against the stand-in's refusals; --host py: the stand-in (castclip.cast_gen) as before
HOST = arg('--host', ['core'])[0]
STEPS = ['open', 'owner', 'magic', 'spirit', 'turn', 'spells', 'place', 'pick', 'list', 'hand', 'go', 'done', 'quit', 'check', 'shut']
ALL = ['Gnome', 'Undine', 'Salamando', 'Sylphid', 'Luna', 'Dryad', 'Shade', 'Lumina']
FLAG = [0, 1, 2, 3, 6, 7, 5, 4]
VIEW = {640: (640, 480), 277: (277, 468)}
RES = []
TIMES = []
CTX = {'ring': '', 'size': 0}


def tag(case):
    return '%s [ring %s, %d]' % (case, CTX['ring'], CTX['size'])


def check(case, ok, what):
    RES.append({'case': case, 'ring': CTX['ring'], 'size': CTX['size'], 'ok': bool(ok), 'what': what})
    print(('ok   ' if ok else 'FAIL ') + tag(case) + ': ' + what, flush=True)
    return ok


def note(case, what):
    RES.append({'case': case, 'ring': CTX['ring'], 'size': CTX['size'], 'ok': None, 'what': what})
    print('note ' + tag(case) + ': ' + what, flush=True)


def spell_index(k, s, i):
    return 6 * s + (3 if k == 1 else 0) + i if s < 6 else (36 if s == 6 else 39) + i


class Rig2(C.CastRig):
    """CastRig with a host that refuses as a real one should, a game frame at a time, and no pictures of the top screen."""
    watch = None
    cast_start = None
    cast_end = None
    core_step = None

    def _answer(self, p, q):
        if p == '/caststate' and HOST == 'core':
            st = self.d.cmd('caststate', True).split(' ', 4)
            return {'1': 'busy', '2': 'made', '3': 'failed'}.get(st[0], '')
        if p == '/castspell':
            k, f, i, rr = (int(q[x]) for x in 'kfir')
            d, why = self.d, None
            if not self.started or self.menu_open:
                why = 'no game'
            elif self.cast is not None:
                why = 'a cast being made'
            elif d.u8(0x7D):
                why = 'the ring open'
            elif d.u8(0xD9) & 0x80:
                why = 'a scene'
            else:
                b = d.peek(0xE000 + 0x200 * k, 0x188)
                if not b[0] & 1 or (b[0x182] | b[0x183] << 8) == 0:
                    why = 'the caster down'
            if HOST == 'core' and why != 'no game':     # the Java refuses that one itself; the core is asked the rest
                took = d.cmd('cast %d %d %d %d' % (k, f, i, rr), True) == '1'
                if took != (why is None):
                    self.events.append('castSpell %d %d %d %d MISMATCH: the core %s, the stand-in %s, at film %d' % (
                        k, f, i, rr, 'took it' if took else 'refused it', why or 'would take it', self.film))
                if not took:
                    self.events.append('castSpell %d %d %d %d refused: %s at film %d' % (k, f, i, rr, why or 'by the core', self.film))
                    return '0'
                self.cast, self.core_step = 'core', None
                self.cast_start, self.cast_end = self.frame, None
                self.events.append('castSpell %d %d %d %d at film %d (the core)' % (k, f, i, rr, self.film))
                return '1'
            if why:
                self.events.append('castSpell %d %d %d %d refused: %s at film %d' % (k, f, i, rr, why, self.film))
                return '0'
            self.cast = C.cast_gen(self, k, f, i, rr)
            self.cast_start, self.cast_end = self.frame, None
            self.events.append('castSpell %d %d %d %d at film %d' % (k, f, i, rr, self.film))
            return '1'
        return super()._answer(p, q)

    def core_frame(self):
        """After a frame of the core's cast: its state; the events the stand-in logs (the game's list, made, STOP)."""
        st = self.d.cmd('caststate', True).split(' ', 4)
        s, step = int(st[0]), int(st[1])
        if step == STEPS.index('hand') and self.core_step != step:
            lst, j, d = [], 0x12, self.d
            while j <= 0x2E:
                w = d.u16(0x1800 + j)
                j += 2
                if w == 0:
                    continue
                if not (0xE000 <= w <= 0xFFFF):
                    break
                lst.append(w)
                if w == 0xFFFF:
                    break
            self.events.append('cast: the game\'s target list %s (raw %s), hand %02x' % (' '.join('%04x' % w for w in lst), d.peek(0x1812, 16).hex(), d.u8(0x1822)))
        self.core_step = step
        if s == 1:
            return
        self.cast, self.cast_end = None, self.frame
        if s == 2:
            self.events.append('cast: made by the core, %d game frames (film %d)' % (int(st[2]), self.film))
        else:
            self.events.append('cast: STOP %s (the core, at step %s, %s frames, film %d)' % (
                st[4] if len(st) > 4 else '?', STEPS[step] if 0 <= step < len(STEPS) else step, st[2], self.film))

    def step(self, btn='', pads=None, n=2):
        if HOST == 'core':
            with self.lock:
                for _ in range(n):
                    self.d.run(1, btn)
                    self.frame += 1
                    if self.cast == 'core':
                        self.core_frame()
                    if self.watch:
                        self.watch(self)
            self._tick('link', self.link)
            self.film += 1
            return
        with self.lock:
            for _ in range(n):
                b = btn
                if self.cast is not None:
                    try:
                        b = next(self.cast)
                    except StopIteration:
                        self.cast = None
                        self.cast_end = self.frame
                        b = btn
                self.d.run(1, b)
                self.frame += 1
                if self.watch:
                    self.watch(self)
        self._tick('link', self.link)
        self.film += 1


# ------------------------------------------------------------------ helpers
def warm(r, k, btn=''):
    for _ in range(k):
        r.step(btn)


def cs(r):
    return r.js('__som.cast()')


def to_css(r, x, y):
    b = r.js("(function(){var cv=document.getElementById('c'),b=cv.getBoundingClientRect();"
             "return [b.left,b.top,b.width/cv.width,b.height/cv.height];})()")
    return b[0] + x * b[2], b[1] + y * b[3]


def click_at(r, x, y, steps=2):
    cx, cy = to_css(r, x, y)
    r.link.mouse.click(cx, cy)
    warm(r, steps)


def click(r, label, steps=2):
    p = r.box(label)
    if not p:
        return False
    click_at(r, p[0], p[1], steps)
    return True


def until(r, cond, most):
    """Film frames until cond() holds (None if not within most)."""
    for f in range(most + 1):
        if cond():
            return f
        r.step()
    return None


def labels(r):
    return [h[4] for h in r.js('__som.hits()')]


def hero(r, k):
    b = r.peek(0xE000 + 0x200 * k, 0x188)
    return {'on': bool(b[0] & 1), 'hp': b[0x182] | b[0x183] << 8, 'max': b[0x184] | b[0x185] << 8, 'mp': b[0x186], 'mpmax': b[0x187]}


def set_mp(r, k, v):
    r.poke(0xE000 + 0x200 * k + 0x186, v)


def set_hp(r, k, v):
    r.poke(0xE000 + 0x200 * k + 0x182, v & 255, v >> 8)


def keep_spirits(r, keep):
    o = r.peek(0xCFA8, 8)
    b = [0] * 8
    for s in range(8):
        if ALL[s] in keep:
            b[FLAG[s]] = o[FLAG[s]] or 1
    r.poke(0xCFA8, *b)


def note_of(r, k):
    p = cs(r)['party']
    return p[k][6] if p else None


def page_errs(r):
    e = r.js('__som.info().drawErr')
    return ([str(e)] if e else []) + list(r.errors)


def shot(r, case, what):
    if CTX['ring'] != 'off':
        return
    fn = os.path.join(OUT, '%s_%d_%s.png' % (case, CTX['size'], what))
    r.link.screenshot(path=fn)


def setup(r, state, mp=True, pokes=None):
    r.cast = None
    r.watch = None
    r.load(state)
    r.names()
    r.heal(mp=mp)
    if pokes:
        pokes(r)
    r.js("__som.set('sel', null); __som.set('castNow', null); __som.set('overlay', null)")
    warm(r, 60)
    r.set('tab', 'party')
    warm(r, 8)
    r.errors[:] = []


def open_card(r, case, k, spirit):
    if not click(r, 'cast %d' % k):
        check(case, False, 'no CAST tap on hero %d (labels %s)' % (k, sorted(set(l for l in labels(r) if 'cast' in l))))
        return None
    c = cs(r)['card']
    if not c or c['kind'] != 'cast':
        check(case, False, 'CAST %d opened %s' % (k, c and c['kind']))
        return None
    if not click(r, 'spirit ' + spirit):
        check(case, False, 'no %s button (spirits %s)' % (spirit, [s[0] for s in c['spirits'] if s[6]]))
        return None
    c = cs(r)['card']
    lit = [s[0] for s in c['spirits'] if s[5]]
    if lit != [spirit]:
        check(case, False, 'tapped %s, lit %s' % (spirit, lit))
        return None
    return c


def spells_of(r, k, spirit):
    st = cs(r)
    c, info = st['card'], st['info']
    hs = [h for h in r.js('__som.hits()') if h[4].startswith('spell ')]
    out = []
    for sp in c['spells']:
        h = [x for x in hs if abs(x[1] - sp[3]) < 0.5 and abs(x[0] - sp[2]) < 0.5]
        lab = h[-1][4] if h else None
        i = int(lab.split()[1]) if lab else None
        d = {'i': i, 'name': sp[0], 'shown': sp[1], 'ok': sp[6], 'label': lab}
        if i is not None:
            ix = spell_index(k, ALL.index(spirit), i)
            d.update(ix=ix, cost=info['cost'][ix], tgt=info['tgt'][ix], down=info['down'][ix])
        out.append(d)
    return out


def pick(r, case, k, spirit, pred):
    for sp in spells_of(r, k, spirit):
        if sp['i'] is not None and pred(sp):
            return sp
    check(case, False, 'no spell of %s for hero %d fits (%s)' % (spirit, k, [(s['name'], s['shown'], s['ok']) for s in spells_of(r, k, spirit)]))
    return None


def tap_spell(r, case, sp):
    if not click(r, sp['label']):
        check(case, False, 'no tap box %s' % sp['label'])
        return None
    c = cs(r)['card']
    if not c or c['kind'] != 'castTarget':
        check(case, False, '%s opened %s' % (sp['name'], c and c['kind']))
        return None
    return c


def tap_target(r, case, c, rec):
    o = [x for x in c['opts'] if x[6] == rec]
    if not o:
        check(case, False, 'no target %s on the card (%s)' % (rec, [(x[0], x[6]) for x in c['opts']]))
        return False
    x = o[0]
    click_at(r, x[2] + x[4] / 2, x[3] + x[5] / 2, steps=1)
    return True


def events_since(r, n):
    return r.events[n:]


def run_host(r, case, maxfilm=900, k=None, mp0=None):
    """Film frames until the host's cast ends (or maxfilm); then, the spell landing a few seconds after the last press,
    until hero k's MP isn't mp0 (at most 360 film frames, 12 s), and 30 more; True if the host ended."""
    f = 0
    while r.cast is not None and f < maxfilm:
        r.step()
        f += 1
    if r.cast is not None:
        check(case, False, 'the host still pressing after %d film frames' % maxfilm)
        r.cast = None
        return False
    if mp0 == -1:                                  # nothing should land: 8 s to be sure nothing does
        warm(r, 240)
    elif k is not None:
        for _ in range(360):
            if hero(r, k)['mp'] != mp0:
                break
            r.step()
    warm(r, 30)
    return True


def in_hands(r):
    return r.u8(0x7D) == 0 and not (r.u8(0xD9) & 0x80)


def mons(r):
    """The page's monsters near, as the target card lists them (the last reading's, 0.36): (rec, hp)."""
    return r.js('__som.fight ? (__som.fight.now || __som.fight.list).map(function (m) { return [0xE000 + m.k * 0x200, m.hp, m.name]; }) : []') or []


# ------------------------------------------------------------------ a cast, the host making it
def do_cast(r, case, k, spirit, pred, target, after_tap=None, expect='made', effect=None, between=None):
    """Opens the card, taps the spirit, the spell (pred picks it), the target ('all', a hero k, 'mon' the first monster,
    'fallen'), then lets the host make it. expect: 'made' (the MP spent is the cost) or 'kept' (no MP spent, the ring
    closed again, the page's note not left saying CASTING)."""
    c = open_card(r, case, k, spirit)
    if not c:
        return None
    shot(r, case, '1card')
    sp = pick(r, case, k, spirit, pred)
    if not sp:
        return None
    if not check(case, sp['ok'] == (hero(r, k)['mp'] >= sp['cost']), '%s (%s, %d MP) shown %s with %d MP' % (
            sp['name'], sp['tgt'], sp['cost'], 'tappable' if sp['ok'] else 'short', hero(r, k)['mp'])):
        return None
    tc = tap_spell(r, case, sp)
    if not tc:
        return None
    shot(r, case, '2targets')
    if between:
        between(r, tc)
        tc = cs(r)['card']
        if not tc or tc['kind'] != 'castTarget':
            return {'sp': sp, 'card': tc}
    if target == 'all':
        rec = -1
    elif target == 'mon':
        ms = [o for o in tc['opts'] if o[6] >= 0xE600]
        if not ms:
            check(case, False, 'no monster on the target card')
            return None
        rec = ms[0][6]
    elif target == 'fallen':
        rec = tc['opts'][0][6] if tc['opts'] else None
        if rec is None:
            check(case, False, 'no fallen hero on the card')
            return None
    else:
        rec = 0xE000 + 0x200 * target
    page_opts = [o[6] for o in tc['opts']]
    mp0 = hero(r, k)['mp']
    tgt0 = hero(r, (rec - 0xE000) // 0x200) if 0xE000 <= rec < 0xE600 else None
    mon0 = {m[0]: m[1] for m in mons(r)}
    party0 = [hero(r, kk) for kk in range(3)]
    n0 = len(r.events)
    trace = []
    r.watch = lambda rr: trace.append((rr.frame, rr.d.u8(0xE000 + 0x200 * k + 0x186), rr.d.u8(0x7D)))
    if not tap_target(r, case, tc, rec):
        return None
    t_tap = r.frame
    now = cs(r)['now']
    ok = check(case, now and now['ok'] and now['k'] == k, 'the host took the cast (castNow %s)' % now)
    if not ok:
        r.watch = None
        return None
    check(case, note_of(r, k) == 'CASTING', 'the column says %r right after the tap' % note_of(r, k))
    shot(r, case, '3casting')
    if after_tap:
        after_tap(r)
        mp0 = hero(r, k)['mp']
    # the host's presses
    f = 0
    while r.cast is not None and f < 900:
        r.step()
        f += 1
    ended = r.cast is None
    if not ended:
        check(case, False, 'the host still pressing after 900 film frames')
        r.cast = None
    warm(r, 4)
    end_note = note_of(r, k)
    if expect == 'made':
        landed = hero(r, k)['mp'] != mp0
        check(case, end_note == 'CASTING' or landed, 'the host done, the spell not landed yet: the column says %r' % end_note)
        for _ in range(360):
            if hero(r, k)['mp'] != mp0:
                break
            r.step()
        warm(r, 4)
        check(case, note_of(r, k) != 'CASTING', 'the spell landed (MP taken): the column says %r' % note_of(r, k))
        def landed_fx():
            if effect in ('heal', 'revive') and tgt0:
                return hero(r, (rec - 0xE000) // 0x200)['hp'] > tgt0['hp']
            if effect == 'healall':
                return all(hero(r, kk)['hp'] > party0[kk]['hp'] for kk in range(3) if party0[kk]['on'] and party0[kk]['hp'] < party0[kk]['max'])
            if effect == 'mon':
                m1 = {m[0]: m[1] for m in mons(r)}
                return any(m1.get(x, 0) < mon0.get(x, 0) for x in ([rec] if rec >= 0 else list(mon0)))
            return True
        for _ in range(300):
            if landed_fx():
                break
            r.step()
        warm(r, 20)
    else:
        check(case, end_note == "CAN'T CAST", 'the host gave up: the column says %r' % end_note)
        shot(r, case, '4gaveup')
        warm(r, 240)
        check(case, note_of(r, k) != "CAN'T CAST", 'CAN\'T CAST gone 8 s on (%r)' % note_of(r, k))
    r.watch = None
    ev = events_since(r, n0)
    made = [e for e in ev if e.startswith('cast: made')]
    stop = [e for e in ev if 'STOP' in e]
    lst = [e for e in ev if 'target list' in e]
    mp1 = hero(r, k)['mp']
    spent_at = next((f for f, m, _ in trace if m != mp0), None)
    ring_shut = next((f for f, _, o in reversed(trace) if o), None)
    info = {'case': case, 'ring': CTX['ring'], 'size': CTX['size'], 'spell': sp['name'], 'cost': sp['cost'], 'mp': [mp0, mp1],
            'host_frames': (r.cast_end - r.cast_start) if r.cast_end and r.cast_start else None,
            'tap_to_mp': (spent_at - t_tap) if spent_at else None, 'made': bool(made), 'stop': stop, 'list': lst}
    if expect == 'made':
        check(case, ended and made and not stop, 'the host made it%s' % (': ' + '; '.join(stop) if stop else ''))
        check(case, mp0 - mp1 == sp['cost'], 'MP %d -> %d, the cost %d' % (mp0, mp1, sp['cost']))
    else:
        check(case, mp1 == mp0, 'no MP spent (%d -> %d)%s' % (mp0, mp1, ': ' + '; '.join(stop) if stop else ''))
    check(case, in_hands(r), 'the ring closed and the game in the player\'s hands ($7D %d, $D9 %02x)' % (r.u8(0x7D), r.u8(0xD9)))
    if lst and target == 'mon':
        game = set(int(w, 16) for w in lst[0].split('list ')[1].split(' (raw')[0].split() if w != 'ffff')
        pm = set(o for o in page_opts if o >= 0xE600)
        if pm != game:
            note(case, 'the page offered monsters %s, the game\'s list %s' % (sorted('%04x' % x for x in pm), sorted('%04x' % x for x in game)))
    if effect == 'heal' and tgt0:
        t1 = hero(r, (rec - 0xE000) // 0x200)
        check(case, t1['hp'] > tgt0['hp'], 'the target\'s HP %d -> %d' % (tgt0['hp'], t1['hp']))
    if effect == 'healall':
        hurt0 = [kk for kk in range(3) if party0[kk]['on'] and party0[kk]['hp'] < party0[kk]['max']]
        hs = [(kk, party0[kk]['hp'], hero(r, kk)['hp']) for kk in hurt0]
        check(case, hurt0 and all(b > a for _, a, b in hs), 'every hurt hero healed (hero, HP before, after: %s)' % hs)
    if effect == 'revive' and tgt0:
        t1 = hero(r, (rec - 0xE000) // 0x200)
        check(case, t1['hp'] > 0, 'the fallen hero\'s HP %d -> %d' % (tgt0['hp'], t1['hp']))
    if effect == 'mon':
        mon1 = {m[0]: m[1] for m in mons(r)}
        hit = [rr for rr in ([rec] if rec >= 0 else list(mon0)) if mon1.get(rr, 0) < mon0.get(rr, 0)]
        check(case, hit, 'monsters hurt or gone: %d of %d (%s -> %s)' % (len(hit), 1 if rec >= 0 else len(mon0), mon0, mon1))
    pm = cs(r)['party'][k]
    check(case, pm[4] == mp1, 'the page\'s MP %d, the game\'s %d' % (pm[4], mp1))
    errs = page_errs(r)
    check(case, not errs, 'no page errors %s' % errs[:3])
    print('     %s: %s %d MP, host %s game frames, tap to MP %s' % (tag(case), sp['name'], sp['cost'], info['host_frames'], info['tap_to_mp']), flush=True)
    TIMES.append(info)
    return info


def hurt(r, k, frac=0.3):
    h = hero(r, k)
    set_hp(r, k, max(1, int(h['max'] * frac)))


def is_heal(sp):
    return sp['name'].startswith('Cure') and sp['ok']


def foe(sp):
    return sp['tgt'] in 'mM' and sp['ok']


def foe_all(sp):
    return sp['tgt'] == 'm' and sp['ok']


# ------------------------------------------------------------------ the cases
def c_heal_one_spirit(r, case):
    setup(r, '4_Elinees_castle_s1', pokes=lambda rr: hurt(rr, 0))
    do_cast(r, case, 1, 'Undine', is_heal, 0, effect='heal')


def c_heal_exact_mp(r, case):
    def p(rr):
        hurt(rr, 0)
    setup(r, '4_Elinees_castle_s1', pokes=p)
    c = open_card(r, case, 1, 'Undine')
    if not c:
        return
    sp = pick(r, case, 1, 'Undine', is_heal)
    r.js("__som.set('sel', null)")
    set_mp(r, 1, sp['cost'])
    warm(r, 8)
    do_cast(r, case, 1, 'Undine', is_heal, 0, effect='heal')
    check(case, hero(r, 1)['mp'] == 0, 'MP 0 after (%d)' % hero(r, 1)['mp'])


def c_heal_all(r, case):
    def p(rr):
        hurt(rr, 0)
        hurt(rr, 2)
    setup(r, '5_Gaias_Navel_s1', pokes=p)
    do_cast(r, case, 1, 'Undine', lambda sp: is_heal(sp) and sp['tgt'] == 'h', 'all', effect='healall')


def c_attack_one(r, case):
    setup(r, '13_Lofty_Mountain_pt_2_s3')
    do_cast(r, case, 2, 'Gnome', foe, 'mon', effect='mon')


def c_attack_all(r, case):
    setup(r, '13_Lofty_Mountain_pt_2_s3')
    do_cast(r, case, 2, 'Gnome', foe_all, 'all', effect='mon')


def c_shade_only(r, case):
    setup(r, '13_Lofty_Mountain_pt_2_s3', pokes=lambda rr: keep_spirits(rr, ['Shade']))
    st = cs(r)
    check(case, '1' not in st['tags'] and '2' in st['tags'], 'CAST on the sprite only (tags %s)' % sorted(st['tags']))
    do_cast(r, case, 2, 'Shade', foe, 'mon', effect='mon')


def c_lumina_only(r, case):
    def p(rr):
        keep_spirits(rr, ['Lumina'])
        hurt(rr, 0)
    setup(r, '13_Lofty_Mountain_pt_2_s3', pokes=p)
    st = cs(r)
    check(case, '1' in st['tags'] and '2' not in st['tags'], 'CAST on the girl only (tags %s)' % sorted(st['tags']))
    c = open_card(r, case, 1, 'Lumina')
    if not c:
        return
    sps = spells_of(r, 1, 'Lumina')
    note(case, 'Lumina\'s spells for the girl: %s' % [(s['name'], s['shown'], s['tgt']) for s in sps])
    r.js("__som.set('sel', null)")
    warm(r, 2)
    party = [s for s in sps if s['tgt'] in 'hH' and s['ok'] and not s['down']]
    if party:
        do_cast(r, case, 1, 'Lumina', lambda sp: sp['name'] == party[0]['name'], 0)
    else:
        do_cast(r, case, 1, 'Lumina', foe, 'mon', effect='mon')


def c_revive(r, case):
    def p(rr):
        set_hp(rr, 2, 0)
    setup(r, '14_Mana_Palace_s3', pokes=p)
    warm(r, 30)
    note(case, 'the sprite\'s HP %d, the page says %r' % (hero(r, 2)['hp'], note_of(r, 2)))
    do_cast(r, case, 1, 'Dryad', lambda sp: sp['down'] and sp['ok'], 'fallen', effect='revive')


def c_mp_gone(r, case):
    setup(r, '4_Elinees_castle_s1', pokes=lambda rr: hurt(rr, 0))
    do_cast(r, case, 1, 'Undine', is_heal, 0, after_tap=lambda rr: set_mp(rr, 1, 0), expect='kept')


def c_busy(r, case):
    setup(r, '13_Lofty_Mountain_pt_2_s3', pokes=lambda rr: hurt(rr, 0))

    def second(rr):
        n0 = len(rr.events)
        c = open_card(rr, case, 1, 'Undine')
        if not c:
            return
        sp = pick(rr, case, 1, 'Undine', is_heal)
        tc = tap_spell(rr, case, sp)
        if not tc:
            return
        tap_target(rr, case, tc, 0xE000)
        ev = events_since(rr, n0)
        check(case, any('refused: a cast being made' in e for e in ev), 'the girl\'s tap refused while the sprite\'s cast is made (%s)' % [e for e in ev if 'castSpell' in e])
        check(case, note_of(rr, 1) == "CAN'T CAST", 'the girl\'s column says %r' % note_of(rr, 1))
        check(case, note_of(rr, 2) == 'CASTING', 'the sprite\'s column still says %r' % note_of(rr, 2))
        shot(rr, case, '4refused')
    do_cast(r, case, 2, 'Gnome', foe, 'mon', after_tap=second, effect='mon')


def c_ring_open(r, case):
    setup(r, '4_Elinees_castle_s1', pokes=lambda rr: hurt(rr, 0))
    r.step('Y')
    warm(r, 30)
    check(case, r.u8(0x7D) == 1, 'the player\'s ring open ($7D %d)' % r.u8(0x7D))
    n0 = len(r.events)
    c = open_card(r, case, 1, 'Undine')
    if c:
        sp = pick(r, case, 1, 'Undine', is_heal)
        tc = tap_spell(r, case, sp) if sp else None
        if tc:
            tap_target(r, case, tc, 0xE000)
            ev = events_since(r, n0)
            check(case, any('refused: the ring open' in e for e in ev), 'refused with the ring open (%s)' % [e for e in ev if 'castSpell' in e])
            check(case, note_of(r, 1) == "CAN'T CAST", 'the column says %r' % note_of(r, 1))
            warm(r, 20)
            check(case, r.u8(0x7D) == 1 and hero(r, 1)['mp'] == hero(r, 1)['mpmax'], 'the ring left as it was, no MP spent')
    r.step('Y')
    warm(r, 40)
    check(case, in_hands(r), 'the player closes the ring')
    check(case, not page_errs(r), 'no page errors %s' % page_errs(r)[:3])


# ---- the page alone
def no_cast(r, case, want):
    st = cs(r)
    tags = sorted(int(k) for k in st['tags'])
    hit = sorted(int(l.split()[1]) for l in labels(r) if l.startswith('cast ') and l[5:].isdigit())
    check(case, tags == want and hit == want, 'CAST on %s (tags %s, taps %s); the party %s' % (want, tags, hit, [(p[0], p[1], p[4], p[5], p[7]) for p in st['party']]))
    shot(r, case, 'party')


def c_none_haunted(r, case):
    setup(r, '3_Haunted_Forest_s1')
    no_cast(r, case, [])
    cols = r.js('__som.drawn().cols')
    if '1' in cols:
        x, y, w, h = cols['1'][:4]
        click_at(r, x + w / 2, y + 12)
        s = cs(r)['sel']
        check(case, s and s['kind'] == 'char', 'a tap on the girl\'s column opens her stats (%s)' % s)
        r.js("__som.set('sel', null)")
    check(case, not page_errs(r), 'no page errors %s' % page_errs(r)[:3])


def c_none_elinee(r, case):
    setup(r, '4_Elinees_castle_s3')
    no_cast(r, case, [])
    check(case, not page_errs(r), 'no page errors %s' % page_errs(r)[:3])


def c_none_poked(r, case):
    setup(r, '13_Lofty_Mountain_pt_2_s3', pokes=lambda rr: keep_spirits(rr, []))
    no_cast(r, case, [])
    keep_spirits(r, ['Luna'])
    f = until(r, lambda: sorted(int(k) for k in cs(r)['tags']) == [1, 2], 60)
    check(case, f is not None, 'Luna found mid-play: CAST back on both within %s film frames (the spirits are read once a second)' % f)
    no_cast(r, case, [1, 2])
    check(case, not page_errs(r), 'no page errors %s' % page_errs(r)[:3])


def c_girl_away(r, case):
    setup(r, '9_Ice_Country_s1')
    no_cast(r, case, [2])
    c = open_card(r, case, 2, 'Undine')
    check(case, bool(c), 'the sprite\'s card opens')
    r.js("__som.set('sel', null)")
    check(case, not page_errs(r), 'no page errors %s' % page_errs(r)[:3])


def short_sweep(r, case, k, mp):
    bad, seen, n0 = [], 0, len(r.events)
    for sp_name in cs(r)['spirits'][k - 1]:
        if not click(r, 'spirit ' + sp_name):
            bad.append('no %s' % sp_name)
            continue
        for sp in spells_of(r, k, sp_name):
            seen += 1
            if sp['ok'] != (sp['cost'] <= mp):
                bad.append('%s %s %s' % (sp_name, sp['name'], sp['shown']))
            if sp['label'] != 'spell %d%s' % (sp['i'], '' if sp['cost'] <= mp else ' short'):
                bad.append('%s label %s' % (sp['name'], sp['label']))
    check(case, not bad and seen, 'hero %d with %d MP: %d spells, each shown short exactly when it costs more (%s)' % (k, mp, seen, bad[:4]))
    return n0


def c_short(r, case):
    def p(rr):
        set_mp(rr, 1, 1)
        set_mp(rr, 2, 1)
    setup(r, '13_Lofty_Mountain_pt_2_s1', pokes=p)
    for k in (1, 2):
        if not click(r, 'cast %d' % k):
            check(case, False, 'no CAST %d with 1 MP' % k)
            continue
        n0 = short_sweep(r, case, k, 1)
        shot(r, case, 'hero%d' % k)
        # a short spell's tap: the card stays, nothing sent
        c = cs(r)['card']
        lab = next((l for l in labels(r) if l.endswith(' short')), None)
        if lab:
            click(r, lab)
            c2 = cs(r)['card']
            check(case, c2 and c2['kind'] == 'cast' and not any('castSpell' in e for e in events_since(r, n0)),
                  'a tap on a short spell keeps the card, nothing sent')
        # a 1-MP spell's tap opens its targets
        cheap = None
        for sp_name in cs(r)['spirits'][k - 1]:
            click(r, 'spirit ' + sp_name)
            cheap = next((s for s in spells_of(r, k, sp_name) if s['ok']), None)
            if cheap:
                break
        if cheap:
            tc = tap_spell(r, case, cheap)
            check(case, bool(tc), 'a 1-MP spell (%s) opens its targets' % cheap['name'])
        else:
            note(case, 'no 1-MP spell for hero %d' % k)
        r.js("__som.set('sel', null)")
        warm(r, 2)
    check(case, not page_errs(r), 'no page errors %s' % page_errs(r)[:3])


def c_zero(r, case):
    def p(rr):
        set_mp(rr, 1, 0)
        set_mp(rr, 2, 0)
    setup(r, '13_Lofty_Mountain_pt_2_s1', pokes=p)
    st = cs(r)
    note(case, 'with 0 MP: CAST tags %s' % sorted(st['tags']))
    for k in (1, 2):
        if click(r, 'cast %d' % k):
            short_sweep(r, case, k, 0)
            c = cs(r)['card']
            check(case, c['lines'][1].startswith('MP 0/'), 'the card says %r' % c['lines'][1])
            shot(r, case, 'hero%d' % k)
            r.js("__som.set('sel', null)")
            warm(r, 2)
    check(case, not page_errs(r), 'no page errors %s' % page_errs(r)[:3])


def c_mp_drops_card(r, case):
    setup(r, '4_Elinees_castle_s1')
    c = open_card(r, case, 1, 'Undine')
    if not c:
        return
    before = [s['ok'] for s in spells_of(r, 1, 'Undine')]
    set_mp(r, 1, 0)
    warm(r, 8)
    after = [s['ok'] for s in spells_of(r, 1, 'Undine')]
    check(case, all(before) and not any(after), 'the spells tappable at full MP %s, short once it\'s gone %s' % (before, after))


def c_mp_drops_target(r, case):
    setup(r, '4_Elinees_castle_s1', pokes=lambda rr: hurt(rr, 0))
    c = open_card(r, case, 1, 'Undine')
    if not c:
        return
    sp = pick(r, case, 1, 'Undine', is_heal)
    tc = tap_spell(r, case, sp)
    if not tc:
        return
    set_mp(r, 1, 0)
    warm(r, 8)
    c2 = cs(r)['card']
    n0 = len(r.events)
    offered = c2 and c2['kind'] == 'castTarget' and any(o[6] == 0xE000 for o in c2['opts'])
    if offered:
        tap_target(r, case, c2, 0xE000)
    sent = [e for e in events_since(r, n0) if 'castSpell' in e]
    shot(r, case, 'after')
    check(case, not sent, 'MP gone with the targets open: the card %s, a tap on the boy sent %s' % (c2 and c2['kind'], sent))
    if r.cast is not None:
        run_host(r, case)
    check(case, in_hands(r), 'the game in the player\'s hands after')


def c_spirits_gone(r, case):
    setup(r, '13_Lofty_Mountain_pt_2_s3')
    c = open_card(r, case, 2, 'Gnome')
    if not c:
        return
    keep_spirits(r, [])
    f = until(r, lambda: cs(r)['sel'] is None, 60)
    st = cs(r)
    check(case, f is not None and st['card'] is None, 'the card closes when the spirits are gone, within %s film frames (sel %s)' % (f, st['sel']))
    check(case, not page_errs(r), 'no page errors %s' % page_errs(r)[:3])


def c_caster_down(r, case):
    setup(r, '13_Lofty_Mountain_pt_2_s3', pokes=lambda rr: set_hp(rr, 1, 0))
    warm(r, 10)
    st = cs(r)
    check(case, '1' in st['tags'] and '1' not in st['hits'] and 'cast 1' not in labels(r), 'the girl down: CAST grey with no tap (tags %s, taps %s)' % (sorted(st['tags']), sorted(st['hits'])))
    shot(r, case, 'down')
    hurt(r, 1, 0.5)
    warm(r, 10)
    c = open_card(r, case, 1, 'Undine')
    if c:
        set_hp(r, 1, 0)
        warm(r, 10)
        st = cs(r)
        check(case, st['card'] is None, 'her card closes when she falls (sel %s)' % st['sel'])
    check(case, not page_errs(r), 'no page errors %s' % page_errs(r)[:3])


def c_revive_none(r, case):
    setup(r, '14_Mana_Palace_s3')
    c = open_card(r, case, 1, 'Dryad')
    if not c:
        return
    sps = spells_of(r, 1, 'Dryad')
    note(case, 'Dryad\'s spells for the girl: %s' % [(s['name'], s['shown'], s['tgt'], s['down']) for s in sps])
    rv = next((s for s in sps if s['down']), None)
    if not check(case, rv is not None and len(sps) == 2, 'two spells on the card (Mana Magic not), one only for the fallen'):
        return
    tc = tap_spell(r, case, rv)
    if tc:
        check(case, tc['opts'] == [], 'no one down: no targets (%s)' % tc['opts'])
        shot(r, case, 'none')
        click_at(r, tc['back'][0] + tc['back'][2] / 2, tc['back'][1] + tc['back'][3] / 2)
        c2 = cs(r)['card']
        check(case, c2 and c2['kind'] == 'cast', 'BACK goes to the spells')
    check(case, not page_errs(r), 'no page errors %s' % page_errs(r)[:3])


def c_foes_gone(r, case):
    """(Dual 0.36 / Link 0.27) On the Duo with 0.35 the target card offered a monster the allies had killed: it listed
    the page's kept list (`fight.list`, emptied only by another map), and the core refused the tap. The monsters seen on
    the card, then their slots freed as the game frees a dead one's (+$00 0): the card names none, while it's open and
    opened again, and a tap there sends nothing."""
    setup(r, '13_Lofty_Mountain_pt_2_s3')
    c = open_card(r, case, 2, 'Gnome')
    if not c:
        return
    sp = pick(r, case, 2, 'Gnome', foe_all)
    tc = tap_spell(r, case, sp) if sp else None
    if not tc:
        return
    seen = [(o[0], o[6]) for o in tc['opts'] if o[6] >= 0xE600]
    check(case, len(seen) >= 1, 'monsters on the target card first: %s' % seen)
    for k in range(3, 15):
        if r.u8(0xE000 + 0x200 * k):
            r.poke(0xE000 + 0x200 * k, 0)
    warm(r, 8)
    c2 = cs(r)['card']
    left = [(o[0], o[6]) for o in (c2['opts'] if c2 else []) if o[6] >= 0xE600 or o[6] == -1]
    check(case, bool(c2) and c2['kind'] == 'castTarget' and not left,
          'gone with the card open: no monster or ALL left on it (%s)' % (left if c2 else 'card closed'))
    shot(r, case, 'open')
    if c2 and c2.get('back'):
        b = c2['back']
        click_at(r, b[0] + b[2] / 2, b[1] + b[3] / 2)
    sp2 = pick(r, case, 2, 'Gnome', foe_all)
    n0 = len(r.events)
    tc2 = tap_spell(r, case, sp2) if sp2 else None
    left2 = [(o[0], o[6]) for o in (tc2['opts'] if tc2 else []) if o[6] >= 0xE600 or o[6] == -1]
    check(case, bool(tc2) and not left2, 'opened again: no monster or ALL on it (%s)' % (left2 if tc2 else 'not opened'))
    shot(r, case, 'again')
    if tc2:                                    # where the first row would be: nothing to tap
        b = tc2['box']
        click_at(r, b[0] + b[2] / 2, b[1] + 22 + 12)
    sent = [e for e in events_since(r, n0) if 'castSpell' in e]
    check(case, not sent and r.cast is None, 'a tap on the empty card sent nothing (%s)' % sent)
    r.js("__som.set('sel', null)")
    warm(r, 2)
    check(case, not page_errs(r), 'no page errors %s' % page_errs(r)[:3])


CAST_CASES = [c_heal_one_spirit, c_heal_exact_mp, c_heal_all, c_attack_one, c_attack_all, c_shade_only, c_lumina_only,
              c_revive, c_mp_gone, c_busy, c_ring_open]
PAGE_CASES = [c_none_haunted, c_none_elinee, c_none_poked, c_girl_away, c_short, c_zero, c_mp_drops_card,
              c_mp_drops_target, c_spirits_gone, c_caster_down, c_revive_none, c_foes_gone]


def set_ring(r, on):
    r.load('4_Elinees_castle_s1')
    r.d.opt('dual_qol_ring', 'on' if on else 'off')
    want = 0x24 if on else 0x12
    for _ in range(600):
        if r.d.rompeek(0x6C7C)[0] == want:
            return True
        r.d.run(1)
    return False


def main():
    t0 = time.time()
    # a work folder for these rings and sizes: runs side by side shared one until Dec 22, and two in four died in it
    r = Rig2('castmatrix_%s_%s' % ('-'.join(RINGS), '-'.join(map(str, SIZES))), state='4_Elinees_castle_s1')
    try:
        for ring in RINGS:
            CTX['ring'] = ring
            ok = set_ring(r, ring == 'on')
            print('== FAST RING MENU %s: %s (C0:6C7C holds %02x)' % (ring, 'made' if ok else 'NOT MADE', r.d.rompeek(0x6C7C)[0]), flush=True)
            if not ok:
                check('ring', False, 'the option not made')
                continue
            for size in SIZES:
                CTX['size'] = size
                w, h = VIEW[size]
                r.link.set_viewport_size({'width': w, 'height': h})
                warm(r, 4)
                for fn in CAST_CASES + PAGE_CASES:
                    name = fn.__name__[2:]
                    if ONLY and name not in ONLY:
                        continue
                    t = time.time()
                    try:
                        fn(r, name)
                    except Exception as e:                   # noqa: BLE001
                        import traceback
                        check(name, False, 'raised %r %s' % (e, traceback.format_exc().splitlines()[-3:]))
                        r.cast = None
                        r.watch = None
                    print('   (%s %.0f s)' % (name, time.time() - t), flush=True)
        if HOST == 'core':
            mm = [e for e in r.events if 'MISMATCH' in e]
            CTX['ring'], CTX['size'] = 'all', 0
            check('host', not mm, 'the core took and refused as the stand-in would, every tap (%s)' % (mm[:3] or 'no mismatch'))
    finally:
        r.close()
    fails = [x for x in RES if x['ok'] is False]
    json.dump({'host': HOST, 'results': RES, 'casts': TIMES}, open(os.path.join(OUT, 'results.json'), 'w'), indent=1)
    print('\n== casts (game frames the host pressed; tap to the MP taken)', flush=True)
    for t in TIMES:
        print('   ring %-3s %d  %-16s %-14s %2d MP  %s -> %s  host %s  tap->MP %s' % (t['ring'], t['size'], t['case'], t['spell'], t['cost'], t['mp'][0], t['mp'][1], t['host_frames'], t['tap_to_mp']), flush=True)
    print('checks %d, failed %d, notes %d, took %.0f s' % (sum(1 for x in RES if x['ok'] is not None), len(fails), sum(1 for x in RES if x['ok'] is None), time.time() - t0), flush=True)
    for f in fails:
        print('FAILED', f['case'], f['ring'], f['size'], f['what'], flush=True)


if __name__ == '__main__':
    main()
