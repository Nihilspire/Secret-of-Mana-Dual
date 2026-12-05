#!/usr/bin/env python3
"""reel7.py - the seventh sizzle reel (Dual 0.37 / Link 0.28): GIFs of what came after the fifth and sixth reels (0.28).
The user: "Okay we need gif sizzles of the new features since last sizzle run, like auto cast, etc."
    python3 tests/sizzle/reel7.py KEY [KEY ...]      (from som-dual; KEY a key of CLIPS, or all; or probe)

The rig is reel5.py's Rig5 (GIFs at 800 x 896, each kept under 9.5 MB for Discord; QUALITY OF LIFE to the core) with:
  - 0.37's version strings; the page is the one the Dual ships (app/assets/link, Link 0.28, byte for byte som-link/page);
  - TAP TO CAST (0.35) as the Dual has it: N.castSpell and N.castState answered by the core's own cast (the driver's
    `cast` and `caststate`, somfix.inc), as tests/cast/castmatrix.py --host core does, so the ring turns by itself on
    the top screen and the page's taps are the only input;
  - tour=True: the launcher's tour (Dual 0.30) left to show itself (the reels before marked it seen in localStorage);
    the game screen's tour (Link 0.24 / Dual 0.31) is brought back with __som.runTourReset(), so it comes up by itself;
  - fingers on the page's tap boxes found by their labels (tests/cast/castclip.py's box and tap_label).
Not filmed: RetroAchievements (0.33/0.34: the user's own account and RA's server), IMPORT SAVE (0.31: Android's picker),
the FAST key and combo as toggles (0.29: keys; the page's FF is filmed).
Everything filmed is game art: it stays on this PC (..\\..\\..\\Renders)."""
import json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rig as R  # noqa: E402
import reel2 as R2  # noqa: E402
import reel3 as R3  # noqa: E402
import reel4 as R4  # noqa: E402
import reel5 as R5  # noqa: E402   (0.28's strings, the GIF under the limit)
from rig import W  # noqa: E402
from clips import ev, Fighter, Walker, LIVES_JS, lives_tap, lead_of  # noqa: E402
from reel2 import ai_open, ai_cell, ai_close, preset_ai  # noqa: E402
from reel5 import Rig5  # noqa: E402
from warp import warp  # noqa: E402
import warp as WP  # noqa: E402

OUT7 = os.path.join(R.PROJ, 'Renders', 'Sizzle reel 7 GIFs 2026-12-04')
SHEETS7 = os.path.join(R.PROJ, 'Renders', 'sizzle-7 sheets')
R.WORK = os.path.join(W, 'sizzle7')
R5.OUT5, R5.SHEETS5 = OUT7, SHEETS7               # Rig5.end writes the GIF and its sheet there
VER = '0.37'

R.NATIVE = R.NATIVE.replace("'0.28'", "'%s'" % VER).replace(
    "    N.thumb = function(n){ return get('/thumb?n=' + n); };",
    "    N.thumb = function(n){ return get('/thumb?n=' + n); };\n"
    "    N.castSpell = function(k, f, i, r){ return get('/castspell?k=' + k + '&f=' + f + '&i=' + i + '&r=' + r) === '1'; };\n"
    "    N.castState = function(){ return get('/caststate'); };")
R.HOST = R.HOST.replace("'0.28'", "'%s'" % VER)
assert 'N.castSpell' in R.NATIVE and "'0.37'" in R.NATIVE and "'0.37'" in R.HOST
TOUR_SEEN = "localStorage.setItem('somd.tour', '1');"
assert TOUR_SEEN in R.HOST
SHOW = ('cast', 'NO BOX', 'tour', 'door', 'QUIET', 'ff ', 'stats', 'ai ', 'party', 'menu tour', 'aiset', 'preset', 'lives')


class Rig7(Rig5):
    PATHS = Rig5.PATHS + ('/castspell', '/caststate')

    def __init__(self, name, state=None, mode='second', settings=None, tour=False, **kw):
        self.tour = tour
        self.cast_on, self.cast_last = False, None
        super().__init__(name, state=state, mode=mode, settings=settings, **kw)

    # -------------------------------------------------------------- the bridge: TAP TO CAST as LinkBridge has it
    def _answer(self, p, q):
        if p == '/caststate':
            st = self.d.cmd('caststate', True).split(' ', 4)
            return {'1': 'busy', '2': 'made', '3': 'failed'}.get(st[0], '')
        if p == '/castspell':
            k, f, i, rr = (int(q[x]) for x in 'kfir')
            took = False
            if self.started and not self.menu_open:      # the Java refuses with no game running; the core the rest
                took = self.d.cmd('cast %d %d %d %d' % (k, f, i, rr), True) == '1'
            self.events.append('cast %d %d %d %d %s at film %d' % (k, f, i, rr, 'taken' if took else 'REFUSED', self.film))
            if took:
                self.cast_on, self.cast_last = True, None
            return '1' if took else '0'
        r = super()._answer(p, q)
        if p == '/menuinfo':
            j = json.loads(r)
            j['version'] = VER
            r = json.dumps(j)
        return r

    def step(self, btn='', pads=None, n=2):
        super().step(btn, pads, n)
        if self.cast_on:
            with self.lock:
                st = self.d.cmd('caststate', True).split(' ', 4)
            if tuple(st[:2]) != self.cast_last:
                self.cast_last = tuple(st[:2])
                self.events.append('cast state %s at film %d' % (' '.join(st), self.film))
            if st[0] in ('2', '3'):
                self.cast_on = False

    # -------------------------------------------------------------- the launcher's tour left to show itself
    def want_menu(self, prefs=None):
        if self.menu or not self.tour:
            return super().want_menu(prefs)
        old = R.HOST
        R.HOST = old.replace(TOUR_SEEN, "localStorage.removeItem('somd.tour');")
        try:
            super().want_menu(prefs)
        finally:
            R.HOST = old

    # -------------------------------------------------------------- fingers on tap boxes by label (castclip.py)
    def box(self, label):
        """The middle of the largest part of label's tap box that a finger reaches (later boxes win), canvas px."""
        hs = self.js('__som.hits()')
        mine = [h for h in hs if h[4] == label]
        if not mine:
            return None
        x, y, w, h = mine[-1][:4]
        top = mine[-1][5]
        best = None
        for gy in range(int(y) + 2, int(y + h) - 1, 2):
            for gx in range(int(x) + 2, int(x + w) - 1, 2):
                over = [o for o in hs if o[5] > top and o[0] <= gx < o[0] + o[2] and o[1] <= gy < o[1] + o[3] and o[4] not in ('none',)]
                if over:
                    continue
                dd = (gx - (x + w / 2)) ** 2 + (gy - (y + h / 2)) ** 2
                if best is None or dd < best[0]:
                    best = (dd, gx, gy)
        return (best[1], best[2]) if best else None

    def tap_label(self, label):
        p = self.box(label)
        if not p:
            self.events.append('NO BOX %s at film %d (labels %s)' % (label, self.film, sorted(set(h[4] for h in self.js('__som.hits()')))))
            return False
        self.tap(*p)
        self.events.append('tap on %s at film %d' % (label, self.film))
        return True

    def end(self):
        got = super().end()
        for e in self.events:
            if e.startswith(SHOW):
                print('   ', e, flush=True)
        return got


# ------------------------------------------------------------------ helpers
film = R4.film


def warped7(name, m, prefs=None, heal=True, **kw):
    """A Rig7 in map m, warped from 16_Mana_Fortress_s1 (the whole party, high levels). heal=False where no fight follows:
    the game redraws its HUD's numbers only when its own code changes HP, so a written HP leaves the top screen at the
    save's 641/699 while the Link screen says 699/699 (the first cut of 03 and 04)."""
    r = Rig7(name, state='16_Mana_Fortress_s1', prefs=prefs, **kw)
    r.warm(45)
    with r.lock:
        got = warp(r.d, m, verbose=False)
        r.frame += 300
    r.events.append('warped to %03x (asked %03x)' % (got, m))
    r.names()
    if heal:
        r.heal(True)
    return r


def hero(r, k):
    b = r.peek(0xE000 + 0x200 * k, 0x188)
    return R.u16(b, 0x182), R.u16(b, 0x184), b[0x186], b[0x187]


def log_party(r):
    r.events.append('party at film %d: %s; foes %s' % (
        r.film, ' '.join('%d/%d hp %d mp' % hero(r, k)[:3] for k in range(3)),
        [(f['k'], f['hp']) for f in r.game()['foes'] if -32 < f['sx'] < 288 and -32 < f['sy'] < 256]))


# ================================================================== the clips
CLIPS = {}


def clip(key, name):
    def deco(fn):
        CLIPS[key] = (name, fn)
        return fn
    return deco


@clip('test', '00 Rig7 test')
def c_test():
    """Cure Water's four taps on the boy at 30%, 9 s: the cast through the core, the page's cards, the GIF."""
    cast_clip('00 Rig7 test', True, 9.0)


# ------------------------------------------------------------------ TAP TO CAST (0.35, 0.36)
def cast_clip(name, heal, seconds=14.0):
    """castclip.py's staging on the Lofty Mountain with seven spirits (13_Lofty_Mountain_pt_2_s3), the PARTY tab. Heal:
    the boy hurt to 30% of his HP, the girl's CAST, Undine, Cure Water (place 2), the boy. Attack: the sprite's CAST,
    Gnome, Earth Slide (place 0), ALL. Each a real tap on the page's tap box by its label, 0.8 s apart; the core turns the
    ring and casts (somfix.inc), the page shows CASTING until N.castState says made. The first cut (12 s): the target
    tapped at 3.0 s, the core's presses made by 7.2 s, the spell landing at about 11 s; 14 s leaves it on the screen."""
    r = Rig7(name, state='13_Lofty_Mountain_pt_2_s3', prefs={'tab': 'party'})
    r.names()
    r.heal(True)
    if heal:
        mx = hero(r, 0)[1]
        r.poke(0xE000 + 0x182, (mx * 3 // 10) & 255, (mx * 3 // 10) >> 8)
    r.warm(75)
    r.set('tab', 'party')
    r.warm(30)
    on = r.js('__som.cast()')
    r.events.append('cast on the page %s, tags %s' % (on['on'], sorted((on['tags'] or {}).keys())))
    log_party(r)
    script = ([(0.6, 'cast 1'), (1.4, 'spirit Undine'), (2.2, 'spell 2'), (3.0, 'target Randi')] if heal else
              [(0.6, 'cast 2'), (1.4, 'spirit Gnome'), (2.2, 'spell 0'), (3.0, 'target all')])
    for s, lab in script:
        ev(r, s, lambda r, lab=lab: r.tap_label(lab))
    for s in (2.9, 4.0, 5.5, 7.0, 8.5, 10.0, 11.0, 12.0, seconds - 0.2):
        if s < seconds:
            ev(r, s, log_party)
    film(r, lambda i: '', seconds)


@clip('heal', '01 Tap to cast Cure Water on Randi from the Link screen')
def c_heal():
    cast_clip(CLIPS['heal'][0], True)


@clip('slide', '02 Tap to cast Earth Slide on all monsters from the Link screen')
def c_slide():
    cast_clip(CLIPS['slide'][0], False)


# ------------------------------------------------------------------ PARTY's stats card and the AI grid's tap (0.29)
def col_tap(r, k):
    col = (r.js('__som.stats()')['cols'] or {}).get(str(k))
    if not col:
        r.events.append('stats: no column for hero %d at film %d' % (k, r.film))
        return
    r.tap(col[0] + 10, col[1] + col[3] - 6)                # the column's bottom left, away from the AI grid (statspage.py)
    r.events.append('stats tap on hero %d (%s) at film %d' % (k, col[4], r.film))


def card_log(r):
    c = r.js('__som.stats().card')
    r.events.append('stats card at film %d: %s' % (r.film, c and (c['k'], c['lines'][:4])))


def card_tap(r):
    c = r.js('__som.stats().card')
    if not c:
        r.events.append('stats: no card to close at film %d' % r.film)
        return
    bx, by, bw, bh = c['box']
    r.tap(bx + bw / 2.0, by + bh / 2.0)


def ai_log(r):
    c = r.js('__som.ai().card')
    r.events.append('ai card at film %d: %s' % (r.film, c and (c['k'], c.get('set'), c.get('grid'), len(c.get('cells') or []))))


@clip('stats', '03 Party stats card and the AI grid tap in Northtown')
def c_stats():
    """Northtown (warped; no monsters), the PARTY tab: a tap on Randi's column opens his stats card, a tap on it closes
    it; the same for Popoi; then Primm's AI grid icon opens her AI card, a tap on a cell sets it (gold), and a tap off
    the grid closes it. Primm's AI is set to cell 0 before the clip, so the new cell is a move across the grid."""
    name = CLIPS['stats'][0]
    r = warped7(name, 0x073, prefs={'tab': 'party'}, heal=False)
    r.warm(45)
    preset_ai(r, 1, 0)
    r.set('tab', 'party')
    r.warm(20)
    r.rec(13.0)
    ev(r, 0.6, lambda r: col_tap(r, 0))
    ev(r, 1.2, card_log)
    ev(r, 3.6, card_tap)
    ev(r, 4.4, lambda r: col_tap(r, 2))
    ev(r, 5.0, card_log)
    ev(r, 7.2, card_tap)
    ev(r, 8.0, lambda r: ai_open(r, 1))
    ev(r, 8.5, ai_log)
    ev(r, 9.6, lambda r: ai_cell(r, 10))
    ev(r, 10.1, ai_log)
    ev(r, 11.6, ai_close)
    ev(r, 12.1, ai_log)
    film(r, lambda i: '', 13.0)


# ------------------------------------------------------------------ the game screen's tour (Link 0.24 / Dual 0.31)
def tour_now(r):
    return r.js('__som.runTour()') or {}


@clip('linktour', '04 Link screen tour in Northtown')
def c_linktour():
    """Northtown (warped; calm, no fight card), the MAP tab. At 0.4 s the tour is reset as TOUR in SETTINGS does, and it
    comes up by itself on the next calm frame (the probe: one film frame); then NEXT every 1.6 s through its 15 steps,
    DONE on the last, and the player's tab comes back."""
    name = CLIPS['linktour'][0]
    r = warped7(name, 0x073, prefs={'tab': 'map'}, heal=False)
    r.warm(60)
    n = int(os.environ.get('TOUR_STEPS', '0')) or len(tour_now(r).get('steps') or []) or 15
    EVERY = 1.6
    total = 1.4 + n * EVERY + 1.4
    r.events.append('tour: %d steps, %.1f s' % (n, total))
    r.rec(total)
    ev(r, 0.4, lambda r: r.js('__som.runTourReset()'))
    st = {'at': None, 'next': None}

    def fn(i):
        t = tour_now(r)
        c = t.get('card')
        if c and st['at'] is None:
            st['at'] = i
            st['next'] = i + int(EVERY * 30)
            r.events.append('tour up at film %d: step %s %s' % (r.film, c.get('step'), c.get('title')))
        if c and st['next'] is not None and i >= st['next']:
            last = c.get('step') == len(t.get('steps') or []) - 1
            r.tap_label('DONE' if last else 'NEXT')
            st['next'] = i + int(EVERY * 30)
            r.events.append('tour step %s %s left at film %d' % (c.get('step'), c.get('title'), r.film))
        if st['at'] is not None and not c and st.get('done') is None:
            st['done'] = i
            r.events.append('tour done at film %d, tab %s' % (r.film, r.js('__som.info().tab')))
        return ''
    film(r, fn, total)


# ------------------------------------------------------------------ the launcher's tour (Dual 0.30, 0.31)
@clip('apptour', '05 Launcher app tour')
def c_apptour():
    """The launcher as the app opens with a game saved (CONTINUE), its tour never seen: it comes up by itself, and A
    (the pad's ok) steps it on every 1.8 s to DONE. The lower screen shows the page as it waits for a game."""
    name = CLIPS['apptour'][0]
    r = Rig7(name, state='16_Mana_Fortress_s1', prefs={'tab': 'map'}, menu=True, started=False, tour=True)
    r.want_menu()
    r.warm(20)
    t = r.menu_cmd('__menu.tour()') or {}
    n = len(t.get('steps') or []) or 9
    EVERY = 1.8
    total = 1.2 + n * EVERY + 1.0
    r.events.append('menu tour: %d steps, up %s at %s, %.1f s' % (n, bool(t.get('card')), t.get('at'), total))
    r.rec(total)
    for j in range(n):
        ev(r, 1.2 + j * EVERY, lambda r, j=j: (r.pad('ok'), r.events.append('menu tour A at step %s at film %d' % (
            (r.menu_cmd('__menu.tour()') or {}).get('at'), r.film))))
    film(r, lambda i: '', total)


# ------------------------------------------------------------------ doors keep the picture (0.37)
def exit_cell(r):
    """The way-out cell nearest the leader (doorcheck.py's)."""
    d = r.d
    with r.lock:
        here = d.u16(0xDC)
        hp = WP.w16(0x087000 + 2 * here)
        tbase = 0xC0 - (WP.ROM[0x080000 + hp + 3] & 3)
        hx, hy = d.u16(0xE002), d.u16(0xE004)
        cells = []
        for n in (0, 1):
            base = 0x10000 + d.u16(0xC8 + 2 * n)
            mw, mh = d.u16(0xC0 + 4 * n) >> 4, d.u16(0xC2 + 4 * n) >> 4
            grid = d.peek(base, 128 * mh)
            cells += [(x, y) for y in range(mh) for x in range(mw) if grid[y * 128 + x] >= tbase]
    return min(cells, key=lambda c: (c[0] * 16 + 8 - hx) ** 2 + (c[1] * 16 + 8 - hy) ** 2) if cells else None


@clip('doors', '06 Doors keep the Link screen picture out of the Potos inn and back')
def c_doors():
    """Potos's inn (1_Potos_s1), the MAP tab: the party walks out of the inn's door, a few steps down in the village,
    and back in. Since 0.37 the page holds its picture through the door's fade and draws the new place as the party
    walks in (it went quiet, dimmed, in 0.36). Every film frame the page's info() is read: a quiet frame is logged."""
    name = CLIPS['doors'][0]
    r = Rig7(name, state='1_Potos_s1', prefs={'tab': 'map'})
    r.names()
    r.warm(75)
    cell = exit_cell(r)
    home = r.u16(0xDC)
    L = lead_of(r.game())
    r.events.append('door: map %03x, the leader at %d,%d, the way out cell %s' % (home, L['x'], L['y'], cell))
    # The first cut (11 s) walked at once: the door 46 px away was taken in a third of a second, and the last 5 s stood
    # in the inn. Now a second standing first, and 8.5 s.
    seconds = float(os.environ.get('DOOR_SECONDS', '8.5'))
    r.rec(seconds)
    wk = Walker(r)
    st = {'phase': 'still', 'n': 0, 'map': home, 'quiet': 0}

    def fn(i):
        g = r.game()
        info = r.js('__som.info()')
        if info.get('quiet'):
            st['quiet'] += 1
            r.events.append('QUIET at film %d (map %03x, ev %02x)' % (r.film, g['map'], g['ev']))
        if g['map'] != st['map']:
            r.events.append('door: map %03x -> %03x at film %d' % (st['map'], g['map'], r.film))
            st['map'] = g['map']
        if g['busy']:
            return ''
        if st['phase'] == 'still':
            st['n'] += 1
            if st['n'] >= 30:
                st['phase'] = 'out'
            return ''
        if st['phase'] == 'out':
            if g['map'] != home:
                st['phase'], st['n'] = 'down', 0
                return ''
            return wk.to(cell[0] * 16 + 8, cell[1] * 16 + 20) if cell else ''
        if st['phase'] == 'down':
            st['n'] += 1
            if st['n'] > 24:
                st['phase'], st['n'] = 'wait', 0
            return 'D'
        if st['phase'] == 'wait':
            st['n'] += 1
            if st['n'] > 12:
                st['phase'] = 'in'
            return ''
        if st['phase'] == 'in':
            if g['map'] == home:
                st['phase'] = 'home'
                return ''
            return 'U'
        return ''
    film(r, fn, seconds)


# ------------------------------------------------------------------ the see-through fight card and LIVES HERE (0.31, 0.32)
@clip('lives', '07 See-through fight card and Lives here over MAP in the Upper Land')
def c_lives():
    """reel5.py's clip 02 on the 0.37 page: the Upper Land in spring (7_The_Upper_Land_s3), the party fighting what
    comes; MAP under the fight card (see-through since 0.31), and LIVES HERE (see-through since 0.32) opened and closed."""
    name = CLIPS['lives'][0]
    r = Rig7(name, state='7_The_Upper_Land_s3', prefs={'tab': 'map'})
    r.names()
    r.heal(True)
    r.js(LIVES_JS)
    bot = Fighter(r, walk=('R', 'D'), every=30)
    for i in range(150):                                  # the page meets the place's monsters and takes their pictures
        r.step(bot(i))
    idle = Fighter(r, walk=('',), every=40, near=70)
    r.rec(9.0)
    ev(r, 2.4, lives_tap)                                 # LIVES HERE opens
    ev(r, 6.8, lives_tap)                                 # and closes
    film(r, idle, 9.0)


# ------------------------------------------------------------------ FF a toggle (0.29)
def ff_tap(r):
    r.tap_label('FF')
    r.at(r.film + 2, lambda r: r.events.append('ff now %s at film %d (game frame %d)' % (r.ff, r.film, r.frame)))


@clip('ff', '08 FF on the Link screen turns fast forward on and off on the Lofty Mountains')
def c_ff():
    """The Lofty Mountains (warped, map 03e, reel5.py's REWIND place), the bot fighting: the page's FF tapped once
    turns fast forward on (the rig runs three game frames for one), a second tap turns it off (0.29: a toggle, not
    held)."""
    name = CLIPS['ff'][0]
    r = warped7(name, 0x03e, prefs={'tab': 'map'})
    bot = Fighter(r, walk=('R', 'D', 'L', 'U'), every=40)
    for i in range(60):
        r.step(bot(i))
    r.rec(10.0)
    ev(r, 2.4, ff_tap)
    ev(r, 7.0, ff_tap)
    film(r, lambda i: bot(60 + i), 10.0)


# ================================================================== the probe
def probe():
    """What the clips need before they're filmed: the game screen's tour (steps and titles) in Northtown, the launcher's
    tour unseen, the Potos inn's way out, the cast's tap boxes on the Lofty Mountain, the stats columns and AI chips."""
    r = warped7('probe', 0x073, prefs={'tab': 'map'})
    r.warm(60)
    r.js('__som.runTourReset()')
    for j in range(40):
        r.step()
        if (tour_now(r).get('card')):
            break
    t = tour_now(r)
    print('PROBE linktour: up after %d film frames; %d steps: %s' % (j, len(t.get('steps') or []),
          [s[:2] + [s[2]] if isinstance(s, list) else s for s in (t.get('steps') or [])]), flush=True)
    print('PROBE linktour card:', json.dumps(t.get('card'))[:400], flush=True)
    print('PROBE linktour labels:', sorted(set(h[4] for h in r.js('__som.hits()'))), flush=True)
    r.js("__som.set('tab', 'party')")
    r.warm(10)
    s = r.js('__som.stats()')
    print('PROBE stats cols:', s.get('cols'), flush=True)
    print('PROBE ai chips:', r.js('__som.ai().chips'), flush=True)
    r.close()

    r = Rig7('probe', state='16_Mana_Fortress_s1', prefs={'tab': 'map'}, menu=True, started=False, tour=True)
    r.want_menu()
    r.warm(20)
    t = r.menu_cmd('__menu.tour()') or {}
    print('PROBE apptour: card %s at %s; steps %s' % (bool(t.get('card')), t.get('at'),
          [s[:2] if isinstance(s, list) else s for s in (t.get('steps') or [])]), flush=True)
    print('PROBE apptour card:', json.dumps(t.get('card'))[:400], flush=True)
    r.close()

    for st in ('1_Potos_s1', '8_Matango_s1'):
        r = Rig7('probe', state=st, prefs={'tab': 'map'})
        r.warm(75)
        g = r.game()
        L = lead_of(g)
        c = exit_cell(r)
        dist = ((c[0] * 16 + 8 - L['x']) ** 2 + (c[1] * 16 + 8 - L['y']) ** 2) ** 0.5 if c else None
        print('PROBE doors %s: map %03x leader %d,%d exit %s (%s px) foes %d' % (st, g['map'], L['x'], L['y'], c, dist and int(dist), len(g['foes'])), flush=True)
        r.close()

    r = Rig7('probe', state='13_Lofty_Mountain_pt_2_s3', prefs={'tab': 'party'})
    r.warm(75)
    r.set('tab', 'party')
    r.warm(30)
    c = r.js('__som.cast()')
    print('PROBE cast: on %s tags %s labels %s' % (c['on'], c['tags'], sorted(set(h[4] for h in r.js('__som.hits()')))), flush=True)
    with r.lock:
        print('PROBE caststate idle:', r.d.cmd('caststate', True), flush=True)
    r.close()


if __name__ == '__main__':
    if sys.argv[1:] == ['probe']:
        probe()
        sys.exit(0)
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
