#!/usr/bin/env python3
"""reel53.py - one sizzle GIF of what is new and fixed since the GitHub release v0.50 (Dual 0.51-0.53 / Link 0.34-0.35).
The user: "Make a sizzle gif of the new features and bug fixes. I'll approve titles first", then "10 - View signed cards,
Opening - DUAL v0.53, 3 - Name toggle for map exits" (the other titles as proposed).
    python3 tests/sizzle/reel53.py KEY [KEY ...]     (from som-dual; the keys of TAKES, 'gif', or 'exits I N' = the probe)
    bash tests/sizzle/film53.sh                       all of it, side by side ('cards' after 'sign', whose card it shows)

The rig is reelhp.py's RigHP (reel9's Rig9: the game in the core, the app's own page on the Duo's lower screen, its own
menus on the top one) with 0.53's version strings and the calls 0.51 and 0.52 added to the bridge: the field as large as
the screen (N.panelFull), the signed cards (N.saveCards to the page's window, Host.cards to the menu) and the launcher's
SAVE FILE (Host.pickSave, exportSave). No setting box.
Each take is kept lossless without its title (WORK/<take>/seg.mkv, 800 x 896), so a title can change without filming
again. The GIF: every take cut to CUTS, the band between the screens 16 rows higher, its title in it in the game's own
letters (3 px a dot, gold, a dark drop), its own colours; put together by gifsicle behind the opening card (the
launcher's own pixel art and the title: nothing from the game but the letters).
Everything filmed is game art: it stays on this PC (..\\..\\..\\Renders)."""
import json, os, shutil, subprocess, sys, time
from datetime import datetime

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))
import reelhp as RH  # noqa: E402
import reelend as RE  # noqa: E402   (0.44's strings; the hand that signs "Randi"; the Mana Beast's room)
import rig as R  # noqa: E402
import reel2 as R2  # noqa: E402
import reel5 as R5  # noqa: E402
import reel7 as R7  # noqa: E402
from rig import W  # noqa: E402

VER = '0.53'
OUT = os.path.join(R.PROJ, 'Renders', 'Sizzle reel 0.53 2026-12-22')
RH.SHEETS = os.path.join(R.PROJ, 'Renders', 'sizzle-53 sheets')
GIF_NAME = "Secret of Mana Dual 0.53 - what's new"
R.WORK = os.path.join(W, 'sizzle53')
R.CLOCK0 = datetime(2026, 12, 22, 20, 30, 0)
R2.GIF_W = 800
FULLS = os.path.join(R.WORK, 'fulls')
CARDS = os.path.join(R.WORK, 'cards.json')           # the signed cards as the page hands them to the app
R.NATIVE = R.NATIVE.replace("'0.44'", "'%s'" % VER).replace(
    "    N.enemyHp = function()",
    "    N.panelFull = function(){}; N.saveCards = function(s){ window.__cards = s; };\n"
    "    N.goneCards = function(){ return '[]'; }; N.signedCards = function(){ return window.__cards || '[]'; };\n"
    "    N.enemyHp = function()")
R.HOST = R.HOST.replace("'0.44'", "'%s'" % VER).replace(
    "crashSeen: function(){},",
    "crashSeen: function(){}, pickSave: function(){}, exportSave: function(){}, "
    "cards: function(){ return get('/cards'); }, dropCard: function(){ return false; },")
assert "'0.53'" in R.NATIVE and 'N.saveCards' in R.NATIVE and "'0.53'" in R.HOST and 'exportSave' in R.HOST
R7.VER = VER

TITLES = {
    'open': 'DUAL v0.53',
    'spell': 'Fixed: casts the right spell',
    'wait': 'Fixed: taps wait their turn',
    'exits': 'Name toggle for map exits',
    'follow': 'Follow and zoom on MAP',
    'next': 'Closest to a level up',
    'ready': 'Ready to forge first',
    'skill': 'Nearest level ups on top',
    'export': 'Export your save file',
    'sign': 'Sign across the screen',
    'cards': 'View signed cards',
}
ORDER = list(TITLES)
TAKES = {}


def take(key):
    def deco(fn):
        TAKES[key] = fn
        return fn
    return deco


class Rig53(RH.RigHP):
    PATHS = RH.RigHP.PATHS + ('/cards',)

    def __init__(self, name, **kw):
        self.signed, self.saves = '[]', 2            # the app's signed cards; the game's files with a game in them
        self.full_at = set()
        super().__init__(name, hp='hurt', **kw)

    def _answer(self, p, q):
        if p == '/cards':
            return self.signed
        r = super()._answer(p, q)
        if p == '/menuinfo':
            j = json.loads(r)
            j.update(cards=len(json.loads(self.signed)), saves=self.saves, saveFiles=(1 << self.saves) - 1)
            r = json.dumps(j)
        return r

    def tap_box(self, b, what):
        self.tap(b[0] + b[2] / 2.0, b[1] + b[3] / 2.0)
        self.events.append('tap on %s at film %d' % (what, self.film))

    def _compose(self):
        """One full-size frame a second kept too (FULLS), to look at each clip as it is."""
        out = self.proc.stdin
        if self.rec_n % 30 == 15:
            os.makedirs(FULLS, exist_ok=True)
            rig, n = self, self.rec_n

            class Tee:
                def write(self, b):
                    Image.fromarray(np.frombuffer(b, np.uint8).reshape(R.FH, R.FW, 3)).save(os.path.join(FULLS, '%s_%03d.png' % (rig.name, n)))
                    return out.write(b)
            self.proc.stdin = Tee()
        try:
            super()._compose()
        finally:
            self.proc.stdin = out


def shoot(r, seconds, plan=(), fn=None):
    """The take: plan = [(second, fn(r))], fn(i) the buttons held."""
    todo = sorted(((int(round(s * 30)), i, f) for i, (s, f) in enumerate(plan)))
    r.rec(seconds, sheet=16)
    while r.left():
        while todo and todo[0][0] <= r.rec_n:
            todo.pop(0)[2](r)
        r.step((fn(r.rec_n) if fn else '') or '')
    r.end()


def lab(name):
    return lambda r: r.tap_label(name)


def layout(r):
    return r.js('__som.layout()')


def held(table):
    """{(from s, to s): button}."""
    return lambda i: next((b for (a, z), b in table.items() if a * 30 <= i < z * 30), '')


# ------------------------------------------------------------------ 1, 2: TAP TO CAST
GIRL = 0xE200


class CastLog:
    """The girl's MP, the spell the game cast ($E370), her busy record ($E260) and the page's word, as they change."""

    def __init__(self, r):
        self.r, self.last, self.mp, self.landed = r, None, None, []

    def __call__(self):
        r = self.r
        with r.lock:
            b = r.d.peek(GIRL, 0x188)
            ring = r.d.u8(0x7D)
        now = (b[0x186], b[0x170], b[0x60], ring)
        if self.mp is not None and b[0x186] < self.mp:
            self.landed.append((r.film, b[0x170]))
            r.events.append('CAST: spell %d, %d MP, at film %d (%d in)' % (b[0x170], self.mp - b[0x186], r.film, r.rec_n))
        self.mp = b[0x186]
        if now != self.last:
            r.events.append('girl at film %d (%d in): mp %d spell %d busy %02x ring %d' % ((r.film, r.rec_n) + now))
            self.last = now


def cast_rig(name):
    r = Rig53(name, state='13_Lofty_Mountain_pt_2_s3', prefs={'tab': 'party'}, settings={'qolRing': True})
    r.names(); r.heal(True)
    r.warm(75)
    r.set('tab', 'party')
    r.warm(30)
    return r


def hurt(r, k, share):
    """Hero k at share % of their HP, off the film. The game draws its HUD's numbers again only when its own code changes an
    HP, so poison (the status word's 0x2000) takes one point, and is then taken off: both screens say the same."""
    b = 0xE000 + 0x200 * k
    with r.lock:
        mx = r.d.u16(b + 0x184)
        v = mx * share // 100
        r.d.poke(b + 0x182, v & 255, v >> 8)
        r.d.poke(b + 0x191, r.d.u8(b + 0x191) | 0x20)
    n = 0
    while r.u16(b + 0x182) == v and n < 240:
        r.warm(1); n += 1
    with r.lock:
        r.d.poke(b + 0x191, r.d.u8(b + 0x191) & ~0x20)
    r.warm(110)                                           # the game's own "poisoned!" line gone
    r.events.append('hero %d HP set to %d of %d, %d after %d film frames of poison' % (k, v, mx, r.u16(b + 0x182), n))


@take('spell')
def t_spell():
    """Ice Saber on Randi, then Cure Water on Randi, FAST RING MENU on: four real taps each, the core at the ring."""
    r = cast_rig('spell')
    r.heal(True); hurt(r, 0, 30)
    log = CastLog(r)
    state = {'second': None}

    def fn(i):
        log()
        if log.landed and state['second'] is None:
            f = r.film
            state['second'] = f
            for d, name in ((14, 'cast 1'), (24, 'spirit Undine'), (34, 'spell 2'), (44, 'target Randi')):
                r.at(f + d, lab(name))
        return ''
    shoot(r, 17.5, [(0.4, lab('cast 1')), (0.75, lab('spirit Undine')), (1.1, lab('spell 0')), (1.45, lab('target Randi'))], fn)
    print('RESULT spell: cast %s (9 Ice Saber, 11 Cure Water)' % [s for _, s in log.landed], flush=True)
    r.close()


@take('wait')
def t_wait():
    """Cure Water just cast on Primm herself (off the film); Ice Saber on Randi tapped while that is still at work on her."""
    r = cast_rig('wait')
    r.heal(True); hurt(r, 1, 40)
    log = CastLog(r)
    for name in ('cast 1', 'spirit Undine', 'spell 2', 'target Primm'):
        r.tap_label(name); r.warm(9)
    for _ in range(400):                                 # until the game is at work on the spell
        r.warm(1); log()
        if log.landed and r.u8(GIRL + 0x60):
            break
    r.events.append('busy %02x as the take starts, film %d' % (r.u8(GIRL + 0x60), r.film))
    seen = {}

    def fn(i):
        log()
        st = r.js('__som.cast()')
        note = json.dumps([st.get('now'), [h.get('note') for h in st.get('party') or [] if isinstance(h, dict)]])[:160]
        if note != seen.get('n'):
            seen['n'] = note; r.events.append('page at film %d (%d in): %s' % (r.film, i, note))
        return ''

    def target(r):
        r.events.append('BUSY %02x at the tap' % r.u8(GIRL + 0x60)); r.tap_label('target Randi')
    shoot(r, 8.0, [(0.1, lab('cast 1')), (0.35, lab('spirit Undine')), (0.6, lab('spell 0')), (0.85, target)], fn)
    print('RESULT wait: cast %s (11 before the film, then 9)' % [s for _, s in log.landed], flush=True)
    r.close()


# ------------------------------------------------------------------ 3, 4: MAP
FOREST = 0x010                                           # from Potos to Pandora: three names in sight at 1/4x (probe_fields)


def map_btn(name):
    def f(r):
        b = next((b for b in layout(r)['tools']['btns'] if b['s'] == name), None)
        if b:
            r.tap_box(b['r'], 'map ' + name)
        else:
            r.events.append('NO BOX map %s' % name)
    return f


def say_map(r):
    l = layout(r)
    r.events.append('map at film %d (%d in): follow %s zoom %s exits %s' % (r.film, r.rec_n, l['follow'], l['z'], [e['s'] for e in l['exits'] or []]))


@take('exits')
def t_exits():
    r = Rig53('exits', state='16_Mana_Fortress_s1', prefs={'tab': 'map'})
    r.warm(45)
    with r.lock:
        got = R7.warp(r.d, FOREST, verbose=False)
        r.frame += 300
    r.events.append('warped to %03x' % got)
    r.names()
    r.warm(60); r.set('zoom', 0.25); r.warm(60)
    shoot(r, 4.4, [(0.8, map_btn('Exits')), (1.2, say_map), (2.4, map_btn('Exits')), (2.8, say_map), (3.2, map_btn('Exits')), (3.6, say_map)])
    r.close()


FOLLOW = int(os.environ.get('FOLLOW', '073'), 16)        # a map larger than the pane at 1/2x


@take('follow')
def t_follow():
    """A finger drags the map off the party (Follow goes out), Follow brings it back, Zoom goes round, and the map keeps to
    them as they walk."""
    r = Rig53('follow', state='16_Mana_Fortress_s1', prefs={'tab': 'map'})
    r.warm(45)
    with r.lock:
        got = R7.warp(r.d, FOLLOW, verbose=False)
        r.frame += 300
    r.events.append('warped to %03x' % got)
    r.names()
    r.warm(120)
    p = r.js('__som.scroll()')['pane']
    cx, cy = p[0] + p[2] / 2.0, p[1] + p[3] / 2.0
    sx = 1 if r.js('__som.S.chars[__som.S.leader].x') * 2 < r.u16(0xC0) else -1      # off to the map's wider side

    def pull(dx, dy):
        return lambda r: r.drag(cx + dx * sx, cy + dy, cx - dx * sx, cy - dy, frames=13)
    shoot(r, 5.4, [(0.35, pull(70, 25)), (1.0, pull(60, 10)), (1.6, say_map), (1.9, map_btn('Follow')), (2.2, say_map), (2.7, map_btn('Zoom')), (3.4, map_btn('Zoom')),
                   (3.8, say_map)], held({(3.7, 5.4): os.environ.get('WALK', 'D')}))
    r.close()


# ------------------------------------------------------------------ 5, 6, 7: PARTY, GEAR, SKILL
@take('next')
def t_next():
    r = Rig53('next', state='15_Pure_Land_s1', prefs={'tab': 'party'})
    r.names(); r.heal(True)
    r.warm(75)

    def go(r):
        n = layout(r)['next']
        if not n:
            r.events.append('NO BOX next skill'); return
        r.events.append('next skill %s' % json.dumps(n['rows'])[:300]); r.tap_box(n['btn'], 'NEXT SKILL')
    shoot(r, 4.0, [(1.7, go), (2.2, lambda r: r.events.append('tab %s %s' % (layout(r)['tab'], layout(r)['skillTab'])))])
    r.close()


@take('ready')
def t_ready():
    r = Rig53('ready', state='11_Empire_s1', prefs={'tab': 'gear'})
    r.names(); r.heal(True)
    r.warm(75)

    def go(r):
        G = layout(r)['gear']
        if not G['btn']:
            r.events.append('NO BOX ready first'); return
        r.events.append('gear order %s %s' % (G['order'], G['words'])); r.tap_box(G['btn'], 'Ready first')
    shoot(r, 3.8, [(1.5, go), (2.0, lambda r: r.events.append('gear order %s' % layout(r)['gear']['order']))])
    r.close()


@take('skill')
def t_skill():
    r = Rig53('skill', state='13_Lofty_Mountain_pt_2_s3', prefs={'tab': 'skill'})
    r.names(); r.heal(True)
    r.warm(75)
    shoot(r, 4.2, [(2.0, lab('skill tab magic')), (2.5, lambda r: r.events.append('skill tab %s' % layout(r)['skillTab']))])
    r.close()


# ------------------------------------------------------------------ 8: the launcher's SAVE FILE
def say_menu(r):
    m = r.menu_cmd("(function(){ return [__menu.page(), __menu.rows().map(function(x){ return x.label; }), __menu.tour().sel]; })()")
    r.events.append('menu at film %d (%d in): %s' % (r.film, r.rec_n, json.dumps(m)))


def pad(k):
    return lambda r: r.pad(k)


@take('export')
def t_export():
    """The launcher as the app opens it, a game saved: down to SAVE FILE, into it, EXPORT SAVE FILE. It stops at the button:
    the press opens Android's own file picker, which this PC doesn't have."""
    r = Rig53('export', state='15_Pure_Land_s1', prefs={'tab': 'map'}, menu=True, started=False)
    r.want_menu()
    r.warm(30); say_menu(r)
    rows = r.menu_cmd("__menu.rows().map(function(x){ return x.label; })")
    n = rows.index('SAVE FILE') - r.menu_cmd('__menu.tour().sel')
    plan = [(0.5 + 0.28 * i, pad('down')) for i in range(n)]
    t = 0.5 + 0.28 * n + 0.15
    shoot(r, t + 3.4, plan + [(t, pad('ok')), (t + 0.3, say_menu), (t + 0.8, pad('down')), (t + 1.1, say_menu)])
    r.close()


# ------------------------------------------------------------------ 9, 10: the end card
FLIGHT = 215                                             # film frames from the card's opening to the flight over the world
INK = 0.79                                               # the line of RE.STROKES' field


def hand(r, strokes, at, x0, w, line, h, step=3.0, per=5, lift=4):
    """Strokes (RE.STROKES' space) as a finger's on the open field from film frame at: per moves of step page px a film frame."""
    f = at
    for st in strokes:
        pts = [(x0 + p[0] * w, line + (p[1] - INK) * h) for p in RE.catmull(st)]
        pts = RE.even(pts, 1.0, 1.0, step)
        r.gest.append((f, 'down') + tuple(pts[0]))
        for i, p in enumerate(pts[1:]):
            r.gest.append((f + 1 + i // per, 'move') + tuple(p))
        f += 2 + (len(pts) - 2) // per if len(pts) > 1 else 1
        r.gest.append((f, 'up') + tuple(pts[-1]))
        f += lift
    return f


POPOI = [[(0.09, 0.16), (0.085, 0.45), (0.08, 0.80)],
         [(0.09, 0.18), (0.17, 0.10), (0.24, 0.20), (0.20, 0.38), (0.095, 0.46)],
         [(0.31, 0.52), (0.27, 0.60), (0.28, 0.76), (0.33, 0.78), (0.36, 0.64), (0.31, 0.52)],
         [(0.42, 0.52), (0.42, 0.74), (0.41, 1.02)], [(0.42, 0.56), (0.48, 0.50), (0.52, 0.62), (0.48, 0.77), (0.42, 0.74)],
         [(0.61, 0.52), (0.57, 0.60), (0.58, 0.76), (0.63, 0.78), (0.66, 0.64), (0.61, 0.52)],
         [(0.73, 0.53), (0.735, 0.72), (0.78, 0.78), (0.86, 0.66)], [(0.73, 0.36), (0.74, 0.35)]]


def end(r):
    return r.js('__som.end()')


def button(name):
    def f(r):
        b = end(r)['box']['buttons'].get(name)
        if not b:
            r.events.append('NO BOX end %s: %s' % (name, list(end(r)['box']['buttons']))); return
        r.tap_box(b, 'end ' + name)
    return f


def on_pad(r, strokes, at, **kw):
    p = end(r)['pad']
    x, y, w, h = p['box']
    return hand(r, strokes, at, x + 26, w - 52, p['line'], 104, **kw)


@take('sign')
def t_sign():
    """The Mana Beast's room (reelend.py's: his HP set to 0, the game plays on into the ending and the card opens by itself).
    Before it, off the film, a card of the run so far signed "Popoi" from SETTINGS' END CARD: the older one 'cards' shows."""
    r = Rig53('sign', state=RE.BEAST, prefs={'tab': 'party'})
    r.names(); r.heal(True)
    RH.settle(r, 45)
    r.hold = True
    r.js('__som.endOpen(true)'); r.warm(15)
    button('sign')(r); r.warm(15)
    f = on_pad(r, POPOI, r.film + 2); r.warm(f - r.film + 4)
    button('save')(r); r.warm(15)
    r.events.append('first card: %s' % json.dumps({k: end(r)[k] for k in ('open', 'view', 'saved', 'hall')}))
    button('close')(r); r.warm(15)
    r.hold = False
    RE.kill(r)
    for _ in range(2400):
        r.warm(1)
        if end(r)['open']:
            break
    r.events.append('the ending card opened at film %d' % r.film)
    r.warm(FLIGHT)

    def open_field(r):
        r.tap_box(end(r)['box']['sig'], 'the signature field')

    def write(r):
        e = end(r)
        r.events.append('field open: view %s box %s' % (e['view'], e['pad']['box']))
        f = on_pad(r, RE.STROKES, r.film, per=4)
        r.events.append('signed by film %d (%d in)' % (f, r.rec_n + f - r.film))
        r.at(f + 10, button('save'))
        r.stop = r.rec_n + (f - r.film) + 10 + 45
    r.stop = None
    r.rec(12.0, sheet=16)
    todo = {15: open_field, 33: write}
    while r.left() and not (r.stop and r.rec_n >= r.stop):
        if r.rec_n in todo:
            todo[r.rec_n](r)
        r.step()
    r.want = r.rec_n
    e = end(r)
    r.events.append('at the end: %s' % json.dumps({k: e[k] for k in ('open', 'view', 'saved', 'hall')}))
    cards = r.js('window.__cards') or '[]'
    open(CARDS, 'w').write(cards)
    print('RESULT sign: %d cards kept, saved %s, %.1f s' % (len(json.loads(cards)), e['saved'], r.rec_n / 30.0), flush=True)
    r.end()
    r.close()


@take('cards')
def t_cards():
    """The pause menu, SIGNED CARDS, the cards signed in 'sign': the newest, its weapon levels, the older one."""
    r = Rig53('cards', state='7_The_Upper_Land_s3', prefs={'tab': 'map'})
    r.names(); r.heal(True)
    r.signed = open(CARDS).read()
    r.want_menu()
    r.warm(75)

    def log(r):
        c = r.menu_cmd('__menu.cards()')
        r.events.append('cards at %d in: page %s n %s at %s show %s' % (r.rec_n, r.menu_cmd('__menu.page()'), c['n'], c['at'], c['show']))
    shoot(r, 5.6, [(0.4, lambda r: r.open_menu()), (0.6, say_menu), (0.9, pad('down')), (1.2, pad('down')), (1.4, say_menu), (1.6, pad('ok')), (1.9, log),
                   (3.0, pad('ok')), (3.2, log), (4.2, pad('right')), (4.4, log)])
    r.close()


# ------------------------------------------------------------------ the probe: which save names the most ways out
def probe_exits(i, n):
    states = sorted(f[:-3] for f in os.listdir(os.path.join(W, 'states', 'srm')) if f.endswith('.st'))[i::n]
    r = Rig53('probe%d' % i, state=states[0], prefs={'tab': 'map', 'mapExits': True})
    for st in states:
        r.load(st); r.warm(50)
        for z in (0.5, 0.25, 1):
            r.set('zoom', z); r.warm(25)
            l = layout(r)
            print('PROBE %-28s %4s exits %s' % (st, z, [e['s'] for e in l['exits'] or []]), flush=True)
    r.close()


def probe_party(i, n):
    """What PARTY, GEAR and SKILL have to show at each save, and where it stands."""
    states = sorted(f[:-3] for f in os.listdir(os.path.join(W, 'states', 'srm')) if f.endswith('.st'))[i::n]
    r = Rig53('probep%d' % i, state=states[0], prefs={'tab': 'party'})
    for st in states:
        r.load(st); r.warm(45)
        nx = layout(r)['next']
        r.set('tab', 'gear'); r.warm(10)
        G = layout(r)['gear'] or {}
        print('PROBE %-26s %-26s next %s | ready %s | ring %s' % (st, r.js('SOM.MAPS[__som.S.map]'), ['%s %d' % (q['name'], q['exp']) for q in (nx or {}).get('rows', [])],
              [q['name'] for q in G.get('rows', []) if q['can']], r.u8(0x7D)), flush=True)
        r.set('tab', 'party'); r.warm(5)
    r.close()


def probe_fields(i, n):
    """The maps with ways to the most other places (the page's own door graph), warped to; what Exits names there. (No save
    stands where more than one name shows: they are at inns and in caves.)"""
    r = Rig53('probef%d' % i, state='16_Mana_Fortress_s1', prefs={'tab': 'map', 'mapExits': True})
    ms = r.js("""(function () { var d = new Uint8Array(0x200000), o, i, s, N = window.Native;
      for (o = 0; o < d.length; o += 0x10000) { s = atob(N.rom(o, 0x10000)); for (i = 0; i < s.length; i++) d[o + i] = s.charCodeAt(i); }
      var h = new SOM.Hint({ d: d }), out = [], pl = function (m) { return (SOM.MAPS[m] || '').split('-')[0]; };
      for (i = 9; i < 512; i++) { var ex; try { ex = h.exits(i); } catch (e) { continue; }
        var set = {}; Object.keys(ex).forEach(function (t) { if (pl(t) && pl(t) !== pl(i)) set[pl(t)] = 1; });
        if (Object.keys(set).length > 1) out.push([i, SOM.MAPS[i], Object.keys(set)]); }
      return out; })()""")
    ms.sort(key=lambda m: -len(m[2]))
    if i == 0:
        print('FIELDS %d: %s' % (len(ms), ms[:40]), flush=True)
    for m, name, pl in ms[i::n]:
        r.load('16_Mana_Fortress_s1')
        try:
            with r.lock:
                got = R7.warp(r.d, m, verbose=False)
                r.frame += 300
        except Exception as e:                            # noqa: BLE001
            print('PROBE %03x %s: %s' % (m, name, e), flush=True); continue
        r.warm(50)
        for z in (0.5, 0.25):
            r.set('zoom', z); r.warm(25)
            print('PROBE %d %03x got %03x %-26s %4s %s of %s' % (len(layout(r)['exits'] or []), m, got, name, z, [e['s'] for e in layout(r)['exits'] or []], pl), flush=True)
    r.close()


# ------------------------------------------------------------------ the GIF
CUTS = {                                                 # key: [(from s, to s)] of its take; none = the whole take
    # Ice Saber's taps, its banner, the saber on Randi with Cure Water's taps, its banner, the heal: the ring's turning left out
    'spell': [(0.2, 2.0), (4.6, 5.6), (6.3, 8.6), (12.7, 13.7), (15.1, 17.4)],
    'wait': [(0.0, 2.5), (3.9, 5.0), (6.2, 7.7)],         # the tap while she's busy, the ring opening after; the banner; the saber
    'exits': [(0.2, 4.2)],
    'follow': [(0.1, 4.8)],
    'next': [(0.6, 3.9)],
    'ready': [(0.7, 3.7)],
    'skill': [(0.5, 3.9)],
    'export': [(0.2, 4.5)],
    'sign': [(0.3, 6.2)],
}
BAND, MORE = 472, 16                                     # the band's middle row at 800 wide; rows put in there
GW, GH = 800, 896 + MORE
GOLD, DROP = (0xF8, 0xD0, 0x48), (4, 7, 7)
OPEN_S = 1.6
UNDER = 'Patch Notes'                                    # the opening's big line, under TITLES['open']
LIGHT = (12.5, 255, 20)                                  # fps, colours, gifsicle --lossy: clips where little moves, the small faces' colours kept
HEAVY = ('follow', 'sign')                               # the scrolling street and the flight over the world: nearly all the bytes
SETS = [(12.5, 160, 40), (12.5, 128, 60), (12.5, 96, 80), (10, 96, 80), (10, 80, 110), (10, 64, 140), (8, 64, 160)]     # theirs, tried in turn


def lettering(text, k, pic, x, y):
    """The game's letters (R.GLYPHS: 9 x 13, 8 apart; 1 its shadow, 2 the letter), k px a dot, on pic."""
    for i, ch in enumerate(text):
        if ch == ' ':
            continue
        g = np.kron(R.GLYPHS[ch], np.ones((k, k), np.uint8))
        gx = x + i * 8 * k
        reg = pic[y:y + g.shape[0], gx:gx + g.shape[1]]
        reg[g == 1] = DROP + (255,)
        reg[g == 2] = GOLD + (255,)


KINDS = {'Bug Fix': ('spell', 'wait'), 'Ease of Use': ('exits', 'follow', 'next', 'ready', 'skill'), 'Misc Changes': ('export', 'sign', 'cards')}


def tag(text, pic, x, y, k=2):
    """A small window as the page draws one, its words in white: the game's letters with each one's ink trimmed, 2 dots apart."""
    gs = []
    for ch in text:
        g = R.GLYPHS[ch] if ch != ' ' else np.zeros((13, 9), np.uint8)
        c = np.flatnonzero((g == 2).any(0))
        gs.append(g[:, c[0]:c[-1] + 2] if len(c) else g[:, :3])
    w = sum(g.shape[1] + 1 for g in gs) - 2
    W, H = w + 12, 13 + 8                                 # in dots
    b = np.zeros((H, W, 4), np.uint8)
    b[:, :] = (4, 7, 7, 255); b[1:-1, 1:-1] = (232, 232, 240, 255); b[3:-3, 3:-3] = (40, 40, 50, 255)
    for cy, cx in ((0, 0), (0, W - 1), (H - 1, 0), (H - 1, W - 1)):
        b[cy, cx] = 0
    at = 6
    for g in gs:
        reg = b[4:4 + g.shape[0], at:at + g.shape[1]]
        reg[g == 1] = DROP + (255,)
        reg[g == 2] = (255, 255, 255, 255)
        at += g.shape[1] + 1
    b = np.kron(b, np.ones((k, k, 1), np.uint8))
    pic[y:y + b.shape[0], x:x + b.shape[1]] = b


def title_png(key):
    pic = np.zeros((GH, GW, 4), np.uint8)
    tag([t for t, ks in KINDS.items() if key in ks][0], pic, 12, 10)
    t, k = TITLES[key], 3
    w = len(t) * 8 * k
    lettering(t, k, pic, (GW - w) // 2, BAND + MORE // 2 - 6 * k - 1)
    fn = os.path.join(R.WORK, 'title_%s.png' % key)
    Image.fromarray(pic).save(fn)
    return fn


def opening():
    """The launcher's scene (page/scene.js, our own pixel art) at 2 px a dot, darkened behind DUAL v0.53 and Patch Notes."""
    from playwright.sync_api import sync_playwright
    w, h = GW // 2, GH // 2
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.set_content('<canvas id=c width=%d height=%d></canvas>' % (w, h))
        pg.add_script_tag(path=os.path.join(R.LINKPAGE, 'scene.js'))
        u = pg.evaluate("(function(){ var c = document.getElementById('c'), g = c.getContext('2d'); MScene.draw(g, %d, %d, 40); return c.toDataURL(); })()" % (w, h))
        b.close()
    import base64, io
    im = Image.open(io.BytesIO(base64.b64decode(u.split(',', 1)[1]))).convert('RGBA').resize((GW, GH), Image.NEAREST)
    pic = np.asarray(im).copy()
    lines = [(TITLES['open'], 5), (UNDER, 8)]
    y = GH // 2 - (13 * 5 + 24 + 13 * 8) // 2
    pic[y - 32:y + 13 * 5 + 24 + 13 * 8 + 32, :, :3] //= 4
    for t, k in lines:
        lettering(t, k, pic, (GW - len(t) * 8 * k) // 2, y)
        y += 13 * k + 24
    fn = os.path.join(R.WORK, 'open.png')
    Image.fromarray(pic).convert('RGB').save(fn)
    return fn


def cut_filter(key, fps):
    """The take cut to CUTS, the band's rows put in, the title laid on it."""
    f, outs = [], CUTS.get(key) or [(0, 999)]
    n = len(outs)
    f.append('[0:v]%s' % ('split=%d%s;' % (n, ''.join('[s%d]' % i for i in range(n))) if n > 1 else 'null[s0];'))
    for i, (a, b) in enumerate(outs):
        f.append('[s%d]trim=%.3f:%.3f,setpts=PTS-STARTPTS[t%d];' % (i, a, b, i))
    f.append('%sconcat=n=%d:v=1:a=0[j];' % (''.join('[t%d]' % i for i in range(n)), n))
    f.append('[j]split[u][l];[u]crop=%d:%d:0:0,pad=%d:%d:0:0:color=0x0C1615[u2];' % (GW, BAND, GW, BAND + MORE))
    f.append('[l]crop=%d:%d:0:%d[l2];[u2][l2]vstack[v];[v][1:v]overlay=0:0:format=rgb,fps=%s' % (GW, 896 - BAND, BAND, fps))
    return ''.join(f)


def one_gif(key, fps, cols):
    d = os.path.join(R.WORK, 'gif'); os.makedirs(d, exist_ok=True)
    out, pal = os.path.join(d, key + '.gif'), os.path.join(d, key + '_pal.png')
    q = ['ffmpeg', '-v', 'error', '-y', '-threads', '2']
    if key == 'open':
        src = ['-loop', '1', '-r', str(fps), '-t', str(OPEN_S), '-i', os.path.join(R.WORK, 'open.png')]
        subprocess.check_call(q + src + ['-vf', 'palettegen=stats_mode=full:max_colors=%d' % cols, pal])
        subprocess.check_call(q + src + ['-i', pal, '-lavfi', 'paletteuse=dither=none:diff_mode=rectangle', '-loop', '0', out])
        return out
    src = ['-i', os.path.join(R.WORK, key, 'seg.mkv'), '-i', title_png(key)]
    flt = cut_filter(key, fps)
    subprocess.check_call(q + src + ['-filter_complex', flt + ',palettegen=stats_mode=full:max_colors=%d' % cols, pal])
    subprocess.check_call(q + src + ['-i', pal, '-filter_complex', flt + '[x];[x][2:v]paletteuse=dither=none:diff_mode=rectangle', '-loop', '0', out])
    return out


def make_gif():
    from concurrent.futures import ThreadPoolExecutor
    opening()
    final = os.path.join(R.WORK, 'all.gif')

    def small(key, fps, cols, lossy):
        g = one_gif(key, fps, cols)
        subprocess.check_call(['gifsicle', '--no-warnings', '-O3', '--lossy=%d' % lossy, g, '-o', g + '.s'])
        return g + '.s'
    with ThreadPoolExecutor(6) as ex:
        done = dict(zip(ORDER, ex.map(lambda k: None if k in HEAVY else small(k, *LIGHT), ORDER)))
    for st in SETS:
        with ThreadPoolExecutor(len(HEAVY)) as ex:
            done.update(zip(HEAVY, ex.map(lambda k: small(k, *st), HEAVY)))
        subprocess.check_call(['gifsicle', '--no-warnings', '--loopcount=forever'] + [done[k] for k in ORDER] + ['-o', final])
        best = st + (os.path.getsize(final),)
        print('    %s: %s fps, %d colours, lossy %d: %.2f MB (%s)' % ((' and '.join(HEAVY),) + st + (best[3] / 1048576.0,
              ' '.join('%s %.2f' % (k, os.path.getsize(done[k]) / 1048576.0) for k in ORDER))), flush=True)
        if best[3] <= R5.MAX_BYTES:
            break
    im = Image.open(final)
    ms = 0
    for i in range(im.n_frames):
        im.seek(i); ms += im.info.get('duration', 0)
    os.makedirs(OUT, exist_ok=True)
    shutil.copy(final, os.path.join(OUT, GIF_NAME + '.gif'))
    print('%s.gif: %d x %d, %d frames, %.1f s, %.2f MB%s' % (GIF_NAME, im.size[0], im.size[1], im.n_frames, ms / 1000.0, best[3] / 1048576.0,
                                                             '' if best[3] <= R5.MAX_BYTES else ' (OVER the limit)'), flush=True)
    json.dump({'seconds': ms / 1000.0, 'light': LIGHT, 'heavy': best[:3], 'bytes': best[3]}, open(os.path.join(R.WORK, 'gif.json'), 'w'), indent=1)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] in (['exits'], ['fields'], ['party']) and len(a) == 3:
        {'exits': probe_exits, 'fields': probe_fields, 'party': probe_party}[a[0]](int(a[1]), int(a[2])); sys.exit(0)
    bad = 0
    for k in a:
        t0 = time.time()
        try:
            make_gif() if k == 'gif' else TAKES[k]()
        except Exception as e:                            # noqa: BLE001
            import traceback
            traceback.print_exc(); bad = 1
            print('%s FAILED: %s' % (k, e), flush=True)
        print('%s took %.0f s' % (k, time.time() - t0), flush=True)
    sys.exit(bad)
