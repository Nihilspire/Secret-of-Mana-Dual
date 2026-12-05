#!/usr/bin/env python3
"""clips.py - the sizzle reel's clips: what happens in each, film frame by film frame (rig.py films it).
    python3 tests/sizzle/clips.py NAME [NAME ...]      (from som-dual; NAME a key of CLIPS, or all)
Each clip is 10-12 s, named for what it shows (the file name is the only label: no captions).

Staging, for every clip (README.md in the output folder says it per clip):
  - a test state (~/som-work/states), the heroes' names written over with the manual's (Randi, Primm, Popoi);
  - fields with monsters reached with tests/warp.py from 16_Mana_Fortress_s1 (a high-level party with everyone);
  - the party's HP kept full where a fight runs (heal), unless the clip is about HP;
  - the game played by a small bot (walk to the nearest monster on the screen and swing) or by fixed presses;
  - the Link page tapped at its real buttons (canvas coordinates, or __somHint.where / __somStates.state for the
    hint's and the save sheet's buttons), each tap shown as a white disc."""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rig import Rig  # noqa: E402
from warp import warp  # noqa: E402  (rig.py put tests/ on the path)

CLIPS = {}


def clip(key, name):
    def deco(fn):
        CLIPS[key] = (name, fn)
        return fn
    return deco


TABX = {'map': 33, 'party': 98, 'gear': 163, 'skill': 230, 'ff': 281}     # the tabs' middles (canvas 299 x 224)
GEAR_BTN = (284, 15)                                                        # the settings button, top right
HEADER = (60, 15)                                                           # the place's name (the hint opens from it)


# ------------------------------------------------------------------ timing
def ev(r, s, fn):
    """fn(r) when the clip is s seconds in (counted in recorded frames, so set-up steps inside the clip don't move it)."""
    if not hasattr(r, 'rec_at'):
        r.rec_at = {}
    r.rec_at.setdefault(int(round(s * 30)), []).append(fn)


def tap_at(r, s, x, y):
    ev(r, s, lambda r: r.tap(x, y))


def tab(r, which, s):
    tap_at(r, s, TABX[which], 212)


def presses(table, hold=3):
    """{seconds: button}: each pressed for hold film frames at its time. Returns fn(i) -> button or None."""
    fr = {int(round(s * 30)): b for s, b in table.items()}
    def get(i):
        for f, b in fr.items():
            if f <= i < f + hold:
                return b
        return None
    return get


def film(r, fn, seconds=11.0):
    """Records seconds of film frames; fn(i) gives player 1's buttons (or (buttons, pads)) for recorded frame i."""
    if not r.recording:
        r.rec(seconds)
    while r.left():
        for f in getattr(r, 'rec_at', {}).pop(r.rec_n, []):
            f(r)
        out = fn(r.rec_n)
        if isinstance(out, tuple):
            r.step(out[0] or '', out[1])
        else:
            r.step(out or '')
    r.end()
    r.close()


# ------------------------------------------------------------------ setting up
def warped(name, m, prefs=None, pick=0, **kw):
    """A rig in field m, reached with warp.py from 16_Mana_Fortress_s1."""
    r = Rig(name, state='16_Mana_Fortress_s1', prefs=prefs, **kw)
    # 1.5 s in the inn first. For its first second the page held the bag bytes it read before the state was loaded
    # (zeros) as fresh, and took them as the bag in play; a scene in that second (the warp's arrival) then brought the
    # real bag and FOUND listed all of it. From its second cold read (about 1.2 s) the page has the real bag.
    r.warm(45)
    with r.lock:
        got = warp(r.d, m, pick=pick, verbose=False)
        r.frame += 300
    r.events.append('warped to %03x (asked %03x)' % (got, m))
    r.names()
    r.heal(True)
    return r


# ------------------------------------------------------------------ the bots
def lead_of(g):
    return g['chars'][g['lead'] if g['lead'] >= 0 else 0]


def dir_to(dx, dy, dead=6):
    b = ''
    if dy < -dead:
        b += 'U'
    elif dy > dead:
        b += 'D'
    if dx < -dead:
        b += 'L'
    elif dx > dead:
        b += 'R'
    return b


class Fighter:
    """The leader walks to the nearest monster on the (wide) screen and swings at it; with none, the walk plan
    (a button per `every` film frames, in turn). HP kept full every 10 film frames when heal."""

    def __init__(self, r, walk=('R',), every=45, swing=14, heal=True, reach=(22, 18), target=None, near=150):
        self.r, self.walk, self.every, self.swing, self.heal, self.reach, self.target = r, walk, every, swing, heal, reach, target
        self.near = near
        self.n = 0
        self.aim = None                   # (object k, its HP, film frames on it with no HP lost)
        self.skip = {}                    # object k -> frame index until which it's left alone (out of reach)

    def __call__(self, i):
        r = self.r
        if self.heal and i % 10 == 0:
            r.heal(True)
        g = r.game()
        if g['busy']:
            return ''
        L = lead_of(g)
        fs = [f for f in g['foes'] if -64 < f['sx'] < 320 and -32 < f['sy'] < 240 and self.skip.get(f['k'], -1) < i
              and (f['x'] - L['x']) ** 2 + (f['y'] - L['y']) ** 2 < self.near ** 2]
        if self.target:
            fs = [f for f in fs if self.target(f)]
        if fs:
            f = min(fs, key=lambda f: (f['x'] - L['x']) ** 2 + (f['y'] - L['y']) ** 2)
            if self.aim and self.aim[0] == f['k'] and self.aim[1] == f['hp']:
                self.aim = (f['k'], f['hp'], self.aim[2] + 1)
            else:
                self.aim = (f['k'], f['hp'], 0)
            if self.aim[2] > 60:                          # two seconds on it and no HP lost: out of reach, leave it
                self.skip[f['k']] = i + 240
                self.aim = None
            dx, dy = f['x'] - L['x'], f['y'] - L['y']
            if abs(dx) <= self.reach[0] and abs(dy) <= self.reach[1]:
                self.n += 1
                return 'B' if self.n % self.swing < 2 else ''
            self.n = 0
            return dir_to(dx, dy, 4)
        return self.walk[(i // self.every) % len(self.walk)]


class Walker:
    """Toward a map point (tx, ty) as a player would, sidestepping when stuck."""

    def __init__(self, r):
        self.r, self.last, self.still, self.side = r, None, 0, 0

    def to(self, tx, ty):
        g = self.r.game()
        if g['busy']:
            return ''
        L = lead_of(g)
        p = (L['x'], L['y'])
        self.still = self.still + 1 if p == self.last else 0
        self.last = p
        dx, dy = tx - L['x'], ty - L['y']
        if self.side > 0:
            self.side -= 1
            return self.sidestep
        if self.still > 6:
            self.still = 0
            self.side = 12
            self.sidestep = ('L' if dx < 0 else 'R') if abs(dy) >= abs(dx) else ('U' if dy < 0 else 'D')
            return self.sidestep
        return dir_to(dx, dy, 6)


def hint_state(r):
    return r.js('__somHint.state()')


def st_button(r, slot, act):
    """The middle of the Link page's SAVE STATES button for slot n (save / load), canvas pixels."""
    s = r.js('__somStates.state()')
    for b in s.get('buttons') or []:
        if b['n'] == slot and b['act'] == act:
            return b['x'] + b['w'] / 2.0, b['y'] + b['h'] / 2.0
    r.events.append('no states button %d %s at film %d' % (slot, act, r.film))
    return None


def st_tap(r, slot, act):
    p = st_button(r, slot, act)
    if p:
        r.tap(p[0], p[1])


# ================================================================== the clips
@clip('test', '00 Rig test')
def c_test():
    r = Rig('00 Rig test', state='7_The_Upper_Land_s1', prefs={'tab': 'map'})
    r.names()
    r.warm(60)
    r.rec(4)
    r.at(r.film + 30, lambda r: r.tap(150, 110))
    r.at(r.film + 70, lambda r: r.drag(150, 110, 90, 80, 20))
    film(r, lambda i: 'R' if i < 60 else 'D')


# ------------------------------------------------------------------ the game screen
@clip('wide', '01 Widescreen field and monsters')
def c_wide():
    r = warped('01 Widescreen field and monsters', 0x019, prefs={'tab': 'map'})
    r.warm(45)
    bot = Fighter(r, walk=('L', 'D', 'R', 'R', 'D', 'L'), every=36, near=90)
    film(r, lambda i: 'L' if i < 30 else bot(i))


@clip('text', '02 Sharp text in widescreen and the ring menu')
def c_text():
    r = Rig('02 Sharp text in widescreen and the ring menu', state='7_The_Upper_Land_s3', prefs={'tab': 'party'})
    r.names()
    r.heal(True)
    r.warm(45)
    bot = Fighter(r, walk=('R', 'D'), every=30)
    ring = presses({5.0: 'X', 6.0: 'R', 6.8: 'R', 7.6: 'R', 8.4: 'U', 9.4: 'Y'})
    def fn(i):
        p = ring(i)
        if p is not None:
            return p
        if 150 <= i < 300:
            return ''                       # the ring open: nothing else pressed
        return bot(i)
    film(r, fn)


@clip('narrow', '03 Narrow room and game select screen filled to the edges')
def c_narrow():
    r = warped('03 Narrow room and game select screen filled to the edges', 0x018, prefs={'tab': 'map'})
    r.warm(40)
    r.rec(11)
    ev(r, 6.0, lambda r: r.load('select', run=2))
    walk = presses({0.0: 'L', 1.2: 'R', 3.2: 'D', 4.4: 'U'}, hold=36)
    menu = presses({7.4: 'D', 8.6: 'U', 9.8: 'D'}, hold=10)
    film(r, lambda i: menu(i) if i >= 180 else walk(i))


@clip('tree', '04 Opening Mana Tree horizon drawn wide')
def c_tree():
    # the page watches from the opening's first frame, as after NEW GAME on the Duo (started mid-opening, its first look
    # at the bag is taken while the game is still filling it, and it showed FOUND: Armor over the opening's text)
    r = Rig('04 Opening Mana Tree horizon drawn wide', state='afterstart', prefs={'tab': 'map'})
    r.names()
    r.warm((1990 - 30) // 2)
    film(r, lambda i: '')


@clip('flight', '05 Opening flight drawn wide')
def c_flight():
    r = Rig('05 Opening flight drawn wide', state='afterstart', prefs={'tab': 'map'})
    r.names()
    r.warm((3150 - 30) // 2)
    film(r, lambda i: '')


@clip('log', '06 Opening log fall drawn wide')
def c_log():
    # the scene waits for a press after each line: B every 1.5 s from frame 3760 (as a player reading along), so the hero
    # falls off the log (about frame 5450) and the scene ends at the river (map 080, about 5680) within the clip
    r = Rig('06 Opening log fall drawn wide', state='afterstart', prefs={'tab': 'map'})
    r.names()
    r.warm((3760 - 30) // 2)

    def pat(k):
        return 'B' if k % 45 in (30, 31) else ''
    for k in range(620):                                  # to frame 5000
        r.step(pat(k))
    film(r, lambda i: pat(620 + i))


@clip('boss', '07 Mode 7 boss room drawn wide and the boss bar')
def c_boss():
    r = Rig('07 Mode 7 boss room drawn wide and the boss bar', state='16_Mana_Fortress_s1', prefs={'tab': 'map'})
    r.warm(45)
    with r.lock:
        cur = r.d.u8(0xCF00 + 173)                       # the Lime Slime's record shows while flag 0xAD is 0
        r.d.poke(0xCF00 + 173, cur & 0xF0)
        got = warp(r.d, 0x1E9, verbose=False)
        r.frame += 300
    r.events.append('warped to %03x' % got)
    r.names()
    r.heal(True)
    bot = Fighter(r, walk=('U',), reach=(40, 34), swing=16)
    r.warm(75, '')
    r.rec(11)
    tab(r, 'party', 5.5)
    film(r, bot)


@clip('noslow', '08 No slowdown in a busy fight')
def c_noslow():
    r = warped('08 No slowdown in a busy fight', 0x031, prefs={'tab': 'map'})
    r.want_menu()
    r.warm(30)
    bot = Fighter(r, walk=('D', 'R'), every=30)
    r.rec(11)
    ev(r, 6.3, lambda r: r.open_menu())
    for s, k in ((6.9, 'down'), (7.3, 'down'), (7.8, 'ok'), (8.3, 'down'), (8.6, 'down'), (8.9, 'down'), (9.2, 'down'), (9.7, 'ok')):
        ev(r, s, lambda r, k=k: r.pad(k))
    film(r, bot)


@clip('allies', '09 Allies keep up')
def c_allies():
    r = warped('09 Allies keep up', 0x046, prefs={'tab': 'party'})
    r.warm(45)
    r.rec(11)

    def push(r, k, dx, dy):
        L = lead_of(r.game())
        x, y = L['x'] + dx, L['y'] + dy
        r.poke(0xE002 + 0x200 * k, x & 255, x >> 8, y & 255, y >> 8)
        r.events.append('ally %d put %+d,%+d from the leader at film %d' % (k, dx, dy, r.film))
    # off the wide picture (the bands reach 200 + 72 px from the middle): the game's AI leaves them there, so ALLIES KEEP
    # UP brings each over after a second off the screen, while PARTY says LEFT BEHIND
    ev(r, 0.8, lambda r: push(r, 1, -330, 30))
    ev(r, 5.6, lambda r: push(r, 2, 30, -220))
    walk = presses({0.0: 'R', 2.4: 'DR', 4.0: 'R', 6.4: 'D', 7.6: 'R', 9.4: 'UR'}, hold=48)
    film(r, lambda i: walk(i) or 'R')


@clip('players', '10 Players 2 and 3 join')
def c_players():
    r = warped('10 Players 2 and 3 join', 0x035, prefs={'tab': 'party'})
    with r.lock:
        r.d.opt('dual_multitap', 'on')
    r.warm(45)
    r.rec(11)
    ev(r, 1.6, lambda r: setattr(r, 'osd', ('PLAYER 2: PRESS START TO JOIN', r.film)))
    ev(r, 5.6, lambda r: setattr(r, 'osd', ('PLAYER 3: PRESS START TO JOIN', r.film)))
    def fn(i):
        t = i / 30.0
        p1 = 'R' if t < 3.2 else 'L' if t < 7.4 else 'D'
        p2 = 'T' if 1.6 <= t < 1.75 else '' if t < 3.0 else 'U' if t < 5.0 else 'L' if t < 8.0 else 'R'
        p3 = 'T' if 5.6 <= t < 5.75 else '' if t < 7.0 else 'D' if t < 9.0 else 'R'
        return p1, {2: p2, 3: p3}
    film(r, fn)


@clip('menustates', '11 Save states in the pause menu')
def c_menustates():
    r = Rig('11 Save states in the pause menu', state='1_Potos_s3', prefs={'tab': 'map'})
    r.names()
    r.run(30, 'D'); r.run(260)
    r.save_slot(1, minutes_ago=95)
    r.load('9_Ice_Country_s1'); r.names(); r.run(40, 'L')
    r.save_slot(2, minutes_ago=21)
    r.load('13_Lofty_Mountain_pt_2_s3'); r.names(); r.heal(True)
    r.want_menu()
    r.warm(40)
    bot = Fighter(r, walk=('L', 'D'), every=30)
    r.rec(11)
    ev(r, 1.4, lambda r: r.open_menu())
    for s, k in ((2.0, 'down'), (2.6, 'ok'), (3.7, 'down'), (4.3, 'ok'), (5.9, 'up'), (6.4, 'right'), (7.0, 'ok'), (7.9, 'ok')):
        ev(r, s, lambda r, k=k: r.pad(k))
    film(r, bot)


@clip('pagestates', '12 Save states on the Link screen and quick save')
def c_pagestates():
    r = Rig('12 Save states on the Link screen and quick save', state='1_Potos_s3', prefs={'tab': 'map'})
    r.names()
    r.run(30, 'D'); r.run(260)
    r.save_slot(1, minutes_ago=95)
    r.load('9_Ice_Country_s1'); r.names(); r.run(40, 'L')
    r.save_slot(2, minutes_ago=21)
    r.load('16_Mana_Fortress_s1')
    r.warm(45)
    with r.lock:
        warp(r.d, 0x036, verbose=False)
        r.frame += 300
    r.names(); r.heal(True)
    r.warm(40)
    quick = os.path.join(r.dir, 'quick.st')

    def qsave(r):
        with r.lock:
            r.d.save(quick)
        r.osd = ('QUICK SAVED', r.film)
        r.events.append('quick saved at film %d' % r.film)

    def qload(r):
        with r.lock:
            r.d.load(quick)
        r.osd = ('QUICK LOADED', r.film)
        r.events.append('quick loaded at film %d' % r.film)
    bot = Fighter(r, walk=('R', 'D'), every=30)
    r.rec(11.5)
    ev(r, 0.7, qsave)
    tap_at(r, 2.0, GEAR_BTN[0], GEAR_BTN[1])
    tap_at(r, 3.0, 150, 156)                         # SAVE STATES under the settings' toggles
    ev(r, 4.2, lambda r: st_tap(r, 3, 'save'))
    ev(r, 5.8, lambda r: st_tap(r, 2, 'load'))
    ev(r, 6.6, lambda r: st_tap(r, 2, 'load'))
    ev(r, 9.6, qload)
    film(r, bot, 11.5)


@clip('launcher', '13 Launcher scene and continue')
def c_launcher():
    r = Rig('13 Launcher scene and continue', state='16_Mana_Fortress_s1', prefs={'tab': 'map'}, menu=True, started=False)
    r.warm(20)
    with r.lock:
        warp(r.d, 0x019, verbose=False)
    r.names(); r.heal(True)
    auto = os.path.join(r.dir, 'auto.st')
    with r.lock:
        r.d.save(auto)

    def start(r):
        r.d.load(auto)
        r.frame += 1
    r.on_start = start
    r.want_menu()
    r.warm(20)
    r.rec(11)
    for s, k in ((5.0, 'down'), (5.6, 'up'), (6.3, 'ok')):
        ev(r, s, lambda r, k=k: r.pad(k))
    bot = Fighter(r, walk=('L', 'D', 'R'), every=36, near=90)
    film(r, lambda i: bot(i) if i > 200 else '')


# ------------------------------------------------------------------ the Link screen
@clip('map', '14 Live MAP with exits drag and zoom')
def c_map():
    r = Rig('14 Live MAP with exits drag and zoom', state='1_Potos_s3', prefs={'tab': 'map'})
    r.names(); r.heal(True)
    r.run(30, 'D')                                        # out of the inn: Potos's street, no monsters (no fight card on MAP)
    r.run(260)
    r.warm(60)
    r.rec(11)
    ev(r, 0.9, lambda r: r.drag(150, 120, 230, 70, 18))
    tap_at(r, 6.0, 150, 120)
    tap_at(r, 7.6, 150, 120)
    tap_at(r, 9.4, 150, 120)
    walk = presses({0.0: 'R', 1.6: 'D', 3.0: 'R', 4.4: 'D', 5.8: 'L', 7.4: 'D', 8.8: 'R'}, hold=42)
    film(r, lambda i: walk(i) or 'D')


# The LIVES HERE tab moves: 2 under MAP's top, or under the fight card while there is one. Its tap box from the last
# frame, labelled 'lives tab' (__som.hits(), Link 0.23 / Dual 0.30). Until Dual 0.32 the rig watched kit.box for its
# solid '#24242a' fill; it's the theme's see-through 'foe' fill now, as the fight card's.
LIVES_JS = """(function () { var b = (window.__som && __som.hits ? __som.hits() : []).filter(function (h) { return h[4] === 'lives tab'; })[0];
  return b ? { x: b[0], y: b[1], w: b[2] } : null; })()"""


def lives_tap(r):
    t = r.js(LIVES_JS)
    if t:
        r.tap(t['x'] + t['w'] / 2.0, t['y'] + 13.5)
    else:
        r.events.append('no LIVES HERE tab at film %d' % r.film)


@clip('lives', '15 Lives here monster list')
def c_lives():
    r = Rig('15 Lives here monster list', state='7_The_Upper_Land_s3', prefs={'tab': 'map'})
    r.names(); r.heal(True)
    r.js(LIVES_JS)
    bot = Fighter(r, walk=('R', 'D'), every=30)
    for i in range(150):                                  # the page meets the monsters and takes their pictures
        r.step(bot(i))
    r.rec(11)
    ev(r, 1.2, lives_tap)
    ev(r, 4.6, lives_tap)
    def winter(r):
        was = r.recording
        r.recording = False
        r.load('16_Mana_Fortress_s1')
        r.warm(20)
        with r.lock:
            warp(r.d, 0x031, verbose=False)
            r.frame += 300
        r.names(); r.heal(True)
        b2 = Fighter(r, walk=('D',), every=30)
        for i in range(120):
            r.step(b2(i))
        r.recording = was
    ev(r, 5.6, winter)
    ev(r, 7.0, lives_tap)
    bot2 = Fighter(r, walk=('D', 'L'), every=30)
    film(r, lambda i: bot(i) if i < 168 else bot2(i))


@clip('hint', '16 Story hint pop-up')
def c_hint():
    r = Rig('16 Story hint pop-up', state='7_The_Upper_Land_s3', prefs={'tab': 'map', 'hint': True, 'hintSeen': 0, 'hintMap': 0})
    r.names(); r.heal(True)
    r.warm(60)
    r.events.append('hint %s' % json.dumps(hint_state(r)))
    r.rec(11)
    tap_at(r, 1.0, HEADER[0], HEADER[1])
    ev(r, 3.4, lambda r: r.hint_tap('SHOW THE HINT'))
    ev(r, 6.6, lambda r: r.hint_tap('HIDE THE HINT'))
    ev(r, 8.6, lambda r: r.hint_tap('OK'))
    walk = presses({0.0: 'D'}, hold=24)
    film(r, lambda i: walk(i) if i < 30 else ('R' if i > 270 else ''))


@clip('arrow', '17 Story hint arrow on MAP')
def c_arrow():
    r = Rig('17 Story hint arrow on MAP', state='7_The_Upper_Land_s3', prefs={'tab': 'party', 'hint': True, 'hintSeen': 0, 'hintMap': 0})
    r.names(); r.heal(True)
    r.warm(45)
    r.js('__somHint.reveal()')
    r.events.append('hint %s' % json.dumps(hint_state(r)))
    w = Walker(r)
    r.rec(11)
    tap_at(r, 0.6, HEADER[0], HEADER[1])
    ev(r, 2.0, lambda r: r.hint_tap('SHOW ON MAP'))
    tap_at(r, 8.4, HEADER[0], HEADER[1])
    ev(r, 9.6, lambda r: r.hint_tap('HIDE FROM MAP'))

    def fn(i):
        if i % 10 == 0:
            r.heal(True)
        if 75 <= i < 250:
            a = hint_state(r).get('aim')
            if a:
                return w.to(a['x'], a['y'])
        return ''
    film(r, fn)


@clip('party', '18 Party tab statuses and door warning')
def c_party():
    r = warped('18 Party tab statuses and door warning', 0x046, prefs={'tab': 'party'})
    r.warm(45)
    bot = Fighter(r, walk=('R', 'D'), every=30, heal=False)
    r.rec(11)

    def status(r, k, v):
        with r.lock:
            o = 0xE000 + 0x200 * k + 0x190
            s = r.d.peek(o, 2)
            w = (s[0] | s[1] << 8) | v
            r.d.poke(o, w & 255, w >> 8)
        r.events.append('status %x on %d at film %d' % (v, k, r.film))
    ev(r, 3.6, lambda r: status(r, 1, 0x2000))           # the girl poisoned
    ev(r, 6.2, lambda r: status(r, 2, 0x0020))           # the sprite a snowman: the door warning
    film(r, bot)


@clip('gear', '19 Gear and skill tabs')
def c_gear():
    r = Rig('19 Gear and skill tabs', state='15_Pure_Land_s1', prefs={'tab': 'gear'})
    r.names(); r.heal(True)
    r.warm(45)
    r.rec(11)
    tab(r, 'skill', 5.6)
    walk = presses({0.8: 'D', 3.0: 'R', 6.4: 'L', 8.6: 'D'}, hold=30)
    film(r, lambda i: walk(i) or '')


@clip('fight', '20 Fight card with monster HP')
def c_fight():
    r = warped('20 Fight card with monster HP', 0x029, prefs={'tab': 'map'})
    r.warm(60)
    bot = Fighter(r, walk=('D', 'R'), every=30)
    r.rec(11)
    tab(r, 'party', 6.0)
    film(r, bot)


CHEST_SP = (0x56, 0xFA, 0xEA)       # a placed chest is species $56; a dropped one is the dead monster's own slot, its +$180
                                    # $FA as it falls, then $EA (Dec 3, clip 15's Winter part: k5 at the Steamed Crab's kill)


def chest_on_screen(r):
    zp, obj = r.ram()
    for k in range(3, 15):
        b = k * 0x200
        sx = obj[b + 0x20] | obj[b + 0x21] << 8
        sx = sx - 65536 if sx >= 32768 else sx
        if obj[b + 0x180] in CHEST_SP and obj[b] and -64 < sx < 320:
            return obj[b + 2] | obj[b + 3] << 8, obj[b + 4] | obj[b + 5] << 8
    return None


def chest_bot(r, bot, i, st):
    """Fights; once a monster has dropped a chest, walks up to its side and opens it with B."""
    chest = chest_on_screen(r)
    if chest and st.get('chest_at') is None:
        st['chest_at'] = i
    if chest:
        g = r.game()
        if g['busy']:
            return ''
        L = lead_of(g)
        # Found on the driver (Dec 3): the chest is pushed by whoever walks into it, A beside it does nothing, and B
        # facing it from its side, on its row, about 11 px off, opens it ($D0 01, then 85, about 3 s); B any other way
        # is a swing that knocks it away. So: onto its row with room to spare, then at it side-on, then B.
        side = 1 if L['x'] >= chest[0] else -1
        dx, dy = chest[0] + 12 * side - L['x'], chest[1] - L['y']
        if abs(dy) > 2:
            st['near'] = 0
            if abs(L['x'] - chest[0]) < 20:
                return 'R' if side > 0 else 'L'
            return 'U' if dy < 0 else 'D'
        if abs(dx) > 2:
            st['near'] = 0
            return 'L' if dx < 0 else 'R'
        st['near'] = st.get('near', 0) + 1
        return 'B' if st['near'] % 8 in (1, 2) else ''
    return bot(i)


@clip('chest', '21 Found card for a chest drop')
def c_chest():
    """Clip 15's Winter part played again (the same presses from the same save give the same play: the page only reads):
    the Steamed Crab killed at the walk's step 109 drops a chest; the bot walks up to its side and opens it (B at step
    224 of the clip-15 count, the armour in it at 231, the scene to 317). No bag or luck poked."""
    name = '21 Found card for a chest drop'
    r = Rig(name, state='16_Mana_Fortress_s1', prefs={'tab': 'map'})
    r.warm(45)                                            # the page's first reads, before anything happens
    r.load('16_Mana_Fortress_s1')
    r.warm(20)
    with r.lock:
        got = warp(r.d, 0x031, verbose=False)
        r.frame += 300
    r.events.append('warped to %03x' % got)
    r.names(); r.heal(True)
    walk = Fighter(r, walk=('D',), every=30)
    START = 40                                            # the crab's death 2.3 s in, the chest opened at 4.5 s
    for i in range(START):
        r.step(walk(i))
    after = Fighter(r, walk=('D', 'L'), every=30)
    st = {}

    def fn(k):
        i = START + k
        if i < 120:
            return walk(i)
        return chest_bot(r, after, 168 + i - 120, st)     # clip 15's count: its film resumed at 168
    r.rec(11)
    for s in (4.4, 4.7, 5.5, 7.6, 8.0):
        ev(r, s, lambda r: r.events.append('film %d: D0 %02x, $CC28 %02x' % (r.film, r.u8(0xD0), r.peek(0xCC28)[0])))
    film(r, fn)


@clip('shop', '22 Shop card with item and armor notes')
def c_shop():
    r = Rig('22 Shop card with item and armor notes', state='neko_buy_item', prefs={'tab': 'map'})
    r.names()
    r.warm(45)
    turns = presses({0.9 + 0.95 * k: 'L' for k in range(11)})
    film(r, turns)


@clip('watts', '23 Watts forge card')
def c_watts():
    r = Rig('23 Watts forge card', state='watts_menu', prefs={'tab': 'map'})
    r.names()
    r.warm(45)
    turns = presses({0.9 + 1.2 * k: 'L' for k in range(9)})
    film(r, turns)


@clip('ff', '24 Fast forward from the Link screen')
def c_ff():
    r = warped('24 Fast forward from the Link screen', 0x04d, prefs={'tab': 'map'})
    r.warm(45)
    r.rec(11)
    tab(r, 'ff', 2.8)
    tab(r, 'ff', 7.8)
    walk = presses({0.0: 'D', 1.4: 'R', 2.8: 'D', 3.6: 'L', 4.4: 'D', 5.2: 'R', 6.0: 'U', 6.8: 'R', 7.8: 'D', 9.2: 'L'}, hold=42)
    def fn(i):
        if i % 10 == 0:
            r.heal(True)
        return walk(i) or 'D'
    film(r, fn)


@clip('windows', '25 Window styles and grey windows')
def c_windows():
    r = Rig('25 Window styles and grey windows', state='7_The_Upper_Land_s3', prefs={'tab': 'party', 'grey': False})
    r.names(); r.heal(True)
    r.warm(45)
    r.rec(11)
    for k, s in enumerate((0.6, 1.8, 3.0, 4.2)):
        ev(r, s, lambda r, k=k: (r.poke(0xA24E, k + 1), r.events.append('window style %d at film %d' % (k + 1, r.film))))
    tap_at(r, 5.6, GEAR_BTN[0], GEAR_BTN[1])
    tap_at(r, 7.0, 150, 102)                          # GREY WINDOWS
    tap_at(r, 9.0, 150, 183)                          # BACK
    walk = presses({0.0: 'D', 2.6: 'R'}, hold=30)
    film(r, lambda i: walk(i) or '')


if __name__ == '__main__':
    keys = sys.argv[1:] or ['test']
    if keys == ['all']:
        keys = [k for k in CLIPS if k != 'test']
    for k in keys:
        t = time.time()
        try:
            CLIPS[k][1]()
            print('%s done in %.0f s' % (CLIPS[k][0], time.time() - t), flush=True)
        except Exception as e:                            # noqa: BLE001
            import traceback
            traceback.print_exc()
            print('%s FAILED: %s' % (CLIPS[k][0], e), flush=True)
