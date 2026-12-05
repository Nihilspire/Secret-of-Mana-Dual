#!/usr/bin/env python3
"""reel5.py - the fifth sizzle reel (Dual 0.28 / Link 0.21): GIFs for the Discord release post, of what the first four
reels didn't show as 0.28 has it: MAP's ways out named only on a tap (0.24), a chest's card over the dimmed tab (0.20),
QUALITY OF LIFE (0.25) and REWIND (0.23). Each GIF is kept under Discord's 10 MB upload limit.
    python3 tests/sizzle/reel5.py KEY [KEY ...]      (from som-dual; KEY a key of CLIPS, or all)

The rig is reel4.py's Rig4 (GIFs, 800 x 896, the layouts) with:
  - 0.28's version strings;
  - QUALITY OF LIFE's settings applied to the core as MainActivity.applyCoreOptions does (dual_qol_*);
  - REWIND as MainActivity's emulation loop makes it: while held, one step back a display refresh (two a film frame),
    each a state loaded and a frame with no buttons (the driver's "rw"), the OSD's REWIND (shown again every 60 frames)
    or NO FURTHER BACK, and the page told of a load as it starts and as it ends (stateLoads);
  - the GIF made again at a lower frame rate or fewer colours when it comes out over 9.5 MB.
Everything filmed is game art: it stays on this PC (..\\..\\..\\Renders)."""
import json, os, shutil, subprocess, sys, time
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rig as R  # noqa: E402
import reel2 as R2  # noqa: E402
import reel3 as R3  # noqa: E402
import reel4 as R4  # noqa: E402
from rig import W  # noqa: E402
from clips import ev, presses, Fighter, LIVES_JS, lives_tap, chest_bot  # noqa: E402
from reel2 import Rig2, pads  # noqa: E402
from reel3 import to_settings, backs  # noqa: E402
from reel4 import Rig4  # noqa: E402
from warp import warp  # noqa: E402

OUT5 = os.path.join(R.PROJ, 'Renders', 'Sizzle reel 5 GIFs 2026-12-04')
SHEETS5 = os.path.join(R.PROJ, 'Renders', 'sizzle-5 sheets')
R.WORK = os.path.join(W, 'sizzle5')
MAX_BYTES = int(9.5 * 1024 * 1024)               # Discord's free upload limit is 10 MB: room to spare
TRIES = [(15, 256), (12, 256), (12, 128), (10, 128), (10, 96)]   # (fps, colours), the first that fits

R.NATIVE = (R.NATIVE.replace("version: function(){ return '0.22'; }", "version: function(){ return '0.28'; }")
            .replace("version:'0.22'", "version:'0.28'"))
R.HOST = R.HOST.replace("version: function(){ return '0.22'; }", "version: function(){ return '0.28'; }")
assert "'0.28'" in R.NATIVE and "'0.28'" in R.HOST

QOL = {'qolSwing': 'dual_qol_swing', 'qolAim': 'dual_qol_aim', 'qolRing': 'dual_qol_ring', 'qolChest': 'dual_qol_chest'}


class Rig5(Rig4):
    def __init__(self, name, state=None, mode='second', settings=None, **kw):
        self.rw_on, self.rw_msg, self.rw_at, self.rw_steps, self.rw_last = False, '', 0, 0, None
        super().__init__(name, state=state, mode=mode, settings=settings, **kw)
        for k in QOL:
            self.settings.setdefault(k, False)
        self.settings.setdefault('rewind', True)
        self.settings.setdefault('misses', True)

    def _answer(self, p, q):
        r = super()._answer(p, q)
        if p == '/menuinfo':
            j = json.loads(r)
            j['version'] = '0.28'
            r = json.dumps(j)
        return r

    def _apply(self, k):
        if k in QOL:
            on = bool(self.settings.get(k))
            self.d.opt(QOL[k], 'on' if on else 'off')
            self.events.append('qol %s %s at film %d' % (k, 'on' if on else 'off', self.film))
            return
        return super()._apply(k)

    # -------------------------------------------------------------- REWIND (MainActivity.Emu.run)
    def rewind_on(self):
        """REWIND on in the core (the app sets it from its setting at the start); the history starts from here."""
        with self.lock:
            self.d.opt('dual_rewind', 'on')
        self.events.append('dual_rewind on at film %d' % self.film)

    def rewind(self, held):
        if held != self.rw_on:
            self.rw_on = held
            self.loads_n += 1                              # stateLoads++ as a rewind starts and as it ends
            self.rw_msg = ''
            self.events.append('rewind %s at film %d (game frame %d)' % ('held' if held else 'let go', self.film, self.frame))

    def _rw(self, k, b=''):
        got = self.d.cmd('rw %d' % k, True).split()
        r, back = int(got[0]), int(got[1])
        self.rw_steps += back
        self.rw_last = r
        m = 'NO FURTHER BACK' if r == 0 else 'REWIND'
        if m != self.rw_msg or self.frame - self.rw_at >= 60:
            self.rw_msg, self.rw_at = m, self.frame
            self.osd = (m, self.film)
        if r == 0:
            self.events.append('NO FURTHER BACK at film %d' % self.film)

    def step(self, btn='', pads=None, n=2):
        if self.rw_on:
            self.d.run = self._rw                         # Rig.step's run, as the app's loop runs a refresh while held
            try:
                super().step('', None, n)
            finally:
                del self.d.run
        else:
            super().step(btn, pads, n)

    # -------------------------------------------------------------- the GIF, under the limit
    def end(self):
        if self.left() > 0:
            self.until_end()
        self.recording = False
        self.proc.stdin.close()
        self.proc.wait()
        got = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', self.tmp]))
        want = self.rec_n / 30.0
        if abs(got - want) > 0.1:
            raise RuntimeError('%s came out %.2f s, want %.2f' % (self.name, got, want))
        pal = os.path.join(self.dir, 'pal.png')
        gif = os.path.join(self.dir, 'clip.gif')
        for fps, cols in TRIES:
            subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', self.tmp, '-vf',
                                   'fps=%d,palettegen=stats_mode=full:max_colors=%d' % (fps, cols), pal])
            subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', self.tmp, '-i', pal, '-lavfi',
                                   'fps=%d[x];[x][1:v]paletteuse=dither=none:diff_mode=rectangle' % fps, '-loop', '0', gif])
            size = os.path.getsize(gif)
            print('    GIF at %d fps, %d colours: %.1f MB' % (fps, cols, size / 1048576.0), flush=True)
            if size <= MAX_BYTES:
                break
        gs = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', gif]))
        os.makedirs(OUT5, exist_ok=True)
        shutil.copy(gif, os.path.join(OUT5, self.name + '.gif'))
        os.makedirs(SHEETS5, exist_ok=True)
        sh = sorted(f for f in os.listdir(self.dir) if f.startswith('sheet_'))
        if sh:
            ims = [Image.open(os.path.join(self.dir, f)) for f in sh]
            w, h = ims[0].size
            across = 4
            S = Image.new('RGB', (across * w, ((len(ims) + across - 1) // across) * h))
            for i, im in enumerate(ims):
                S.paste(im, ((i % across) * w, (i // across) * h))
            S.save(os.path.join(SHEETS5, self.name + ' sheet.png'))
        print('%s: %.2f s film, GIF %.2f s %.1f MB (%d fps, %d colours), events %d, page errors %d, top MISS frames %d, '
              'map changes %d, rewind steps %d' % (self.name, got, gs, os.path.getsize(gif) / 1048576.0, fps, cols,
                                                   len(self.events), len(self.errors), self.top_misses, self.map_changes,
                                                   self.rw_steps), flush=True)
        for e in self.events:
            if e.startswith(('MAP CHANGED', 'server ', 'no ', 'qol', 'rewind', 'NO FURTHER', 'band', 'zoom', 'lives',
                             'menu set', 'chest', 'film ', 'ally', 'warped')):
                print('   ', e, flush=True)
        for e in self.errors[:5]:
            print('   page error:', e, flush=True)
        json.dump({'name': self.name, 'seconds': got, 'gif_seconds': gs, 'gif_fps': fps, 'gif_colours': cols,
                   'events': self.events, 'errors': self.errors, 'game_frames': self.frame, 'rewind_steps': self.rw_steps},
                  open(os.path.join(self.dir, 'log.json'), 'w'), indent=1)
        os.remove(self.tmp)
        return got


# ------------------------------------------------------------------ helpers
film = R4.film


def warped5(name, m, prefs=None, **kw):
    """A Rig5 in map m, warped from 16_Mana_Fortress_s1 (the whole party, high levels)."""
    r = Rig5(name, state='16_Mana_Fortress_s1', prefs=prefs, **kw)
    r.warm(45)
    with r.lock:
        got = warp(r.d, m, verbose=False)
        r.frame += 300
    r.events.append('warped to %03x (asked %03x)' % (got, m))
    r.names()
    r.heal(True)
    return r


def _mid(b):
    return b['r'][0] + b['r'][2] / 2.0, b['r'][1] + b['r'][3] / 2.0


def bands(r):
    """MAP's ways to other places a finger can tap now (exitpage.py's test: the band is what a tap at its middle hits),
    inside the map's part of the page (not under the tabs)."""
    e = r.js('__som.exits()') or {}
    i = r.js('__som.info()')
    out = []
    for b in e.get('bands') or []:
        x, y = _mid(b)
        if 10 < x < i['W'] - 10 and 30 < y < i['H'] - 30 and r.js('__som.hitAt(%r, %r)' % (x, y)) == b['key']:
            out.append(b)
    return out


def band_tap(r, which=0, key=None):
    bs = bands(r)
    if key is not None:
        bs = [b for b in bs if b['key'] == key] or bs
    if len(bs) <= which:
        r.events.append('no band %d to tap at film %d (%d)' % (which, r.film, len(bs)))
        return None
    b = bs[which]
    r.tap(*_mid(b))
    r.events.append('band %s (%s) tapped at film %d' % (b['key'], b.get('s'), r.film))
    r.last_band = b['key']
    return b['key']


def off_band_tap(r):
    """A tap on MAP away from every band and from LIVES HERE's tab: the zoom changes (__som.hitAt says 'zoom' for
    MAP's own box, app.js drawMap's hits.unshift(... tag: 'zoom'))."""
    for x, y in ((150, 130), (120, 150), (190, 110), (100, 120), (210, 150), (160, 90)):
        if r.js('__som.hitAt(%r, %r)' % (x, y)) == 'zoom':
            r.tap(x, y)
            r.events.append('zoom tap at %d,%d at film %d' % (x, y, r.film))
            return
    r.events.append('no off-band point at film %d' % r.film)


def log_zoom(r):
    e = r.js('__som.exits()') or {}
    r.events.append('zoom now %s, name %s at film %d' % (e.get('z'), (e.get('name') or {}).get('key'), r.film))


def qol_seq(t, downs):
    """The pause menu at t to SETTINGS, QUALITY OF LIFE, the row `downs` under the first, OK, and back to the game:
    (presses, time the game runs again)."""
    seq, t = to_settings(t)
    for k in range(5):                                    # DISPLAY, SCREENS, CONTROLS, SOUND, GAMEPLAY, QUALITY OF LIFE
        seq.append((t + 0.3 + 0.2 * k, 'down'))
    t += 0.3 + 0.2 * 4
    seq.append((t + 0.35, 'ok'))
    t += 0.35
    for k in range(downs):
        seq.append((t + 0.4 + 0.25 * k, 'down'))
    t += 0.4 + 0.25 * max(downs - 1, 0)
    seq.append((t + 0.45, 'ok'))
    t += 0.45
    seq += backs(t + 0.7)
    return seq, t + 1.2


# ================================================================== the clips
CLIPS = {}


def clip(key, name):
    def deco(fn):
        CLIPS[key] = (name, fn)
        return fn
    return deco


@clip('test', '00 Rig5 test')
def c_test():
    r = Rig5('00 Rig5 test', state='15_Pure_Land_s1', prefs={'tab': 'map'})
    r.names(); r.heal(True)
    r.want_menu()
    r.rewind_on()
    r.warm(45)
    r.rec(5)
    seq, t = qol_seq(0.3, 2)
    pads(r, seq)
    film(r, lambda i: '', 5)


# ------------------------------------------------------------------ MAP (0.24's names on a tap)
def ruins_tap(r):
    """At 1/4x Northtown's map shows a second way, to the Northtown Ruins (the probe: key 21@1000,264)."""
    bs = [b for b in bands(r) if b['key'] != r.first_band]
    if bs:
        band_tap(r, 0, key=bs[0]['key'])
    else:
        r.events.append('no second band at film %d' % r.film)


@clip('map', '01 MAP names a way out on a tap then drag and zoom in Northtown')
def c_map():
    """Northtown (warped; no monsters, so no fight card over MAP). The probe: at 1/2x one way to another place (the
    Empire Castle), at 1/4x a second (the Northtown Ruins). The party stands; the town's people walk."""
    name = CLIPS['map'][0]
    r = warped5(name, 0x073, prefs={'tab': 'map'})
    r.warm(60)
    bs = bands(r)
    r.first_band = bs[0]['key'] if bs else None
    r.last_band = None
    r.events.append('bands at the start: %s' % json.dumps([(b['key'], b.get('s')) for b in bs]))
    r.rec(12.0)
    ev(r, 0.8, lambda r: band_tap(r, 0))                  # Empire Castle's name
    ev(r, 1.4, log_zoom)
    ev(r, 2.6, lambda r: band_tap(r, 0, key=r.last_band))   # hidden
    ev(r, 3.4, lambda r: r.drag(150, 120, 215, 85, 18))   # the map moved by a finger
    ev(r, 5.4, off_band_tap)                              # 1/2x -> 1/4x
    ev(r, 5.8, log_zoom)
    ev(r, 6.6, ruins_tap)                                 # the Northtown Ruins' name
    ev(r, 7.2, log_zoom)
    ev(r, 8.4, lambda r: band_tap(r, 0, key=r.last_band))   # hidden
    ev(r, 9.4, off_band_tap)                              # -> 1x
    ev(r, 9.8, log_zoom)
    ev(r, 10.8, off_band_tap)                             # -> 1/2x
    ev(r, 11.2, log_zoom)
    film(r, lambda i: '', 12.0)


@clip('lives', '02 Lives here lists the monsters of the Upper Land')
def c_lives():
    """The Upper Land in spring (7_The_Upper_Land_s3), the party fighting what comes: MAP under the fight card, and the
    LIVES HERE tab opening the list of the place's monsters and closing it."""
    name = CLIPS['lives'][0]
    r = Rig5(name, state='7_The_Upper_Land_s3', prefs={'tab': 'map'})
    r.names(); r.heal(True)
    r.js(LIVES_JS)
    bot = Fighter(r, walk=('R', 'D'), every=30)
    for i in range(150):                                  # the page meets the place's monsters and takes their pictures
        r.step(bot(i))
    idle = Fighter(r, walk=('',), every=40, near=70)
    r.rec(7.0)
    ev(r, 1.2, lives_tap)                                 # LIVES HERE opens
    ev(r, 5.4, lives_tap)                                 # and closes
    film(r, idle, 7.0)


# ------------------------------------------------------------------ a chest (0.20's card) and FAST CHESTS (0.25)
def chest_clip(name, menu=False, seconds=12.0):
    """The first reel's clip 21 played again: from 16_Mana_Fortress_s1 warped to the winter field (map 031), the same
    presses give the same play, and the Steamed Crab it kills drops a chest that chest_bot opens. With menu, the pause
    menu first turns FAST CHESTS on; the game doesn't run while the menu is open, and the bots count only frames the
    game runs, so the play is the same."""
    r = Rig5(name, state='16_Mana_Fortress_s1', prefs={'tab': 'map'})
    if menu:
        r.want_menu()
    r.warm(45)                                            # the page's first reads, before anything happens
    r.load('16_Mana_Fortress_s1')
    r.warm(20)
    with r.lock:
        got = warp(r.d, 0x031, verbose=False)
        r.frame += 300
    r.events.append('warped to %03x' % got)
    r.names(); r.heal(True)
    walk = Fighter(r, walk=('D',), every=30)
    START = 40
    for i in range(START):
        r.step(walk(i))
    after = Fighter(r, walk=('D', 'L'), every=30)
    st = {'g': 0}

    def fn(k):
        if r.menu_open:
            return ''
        i = START + st['g']
        st['g'] += 1
        if i < 120:
            return walk(i)
        b = chest_bot(r, after, 168 + i - 120, st)
        if st.get('chest_at') is not None and not st.get('logged'):
            st['logged'] = True
            r.events.append('chest on the screen at film %d (game step %d)' % (r.film, i))
        return b
    r.rec(seconds)
    if menu:
        seq, t = qol_seq(0.4, 3)                          # FAST CHESTS
        pads(r, seq)
        r.events.append('the game runs again from %.1f s' % t)
    for s in [x / 2.0 for x in range(2, int(seconds * 2))]:
        ev(r, s, lambda r: r.events.append('film %d: D0 %02x' % (r.film, r.u8(0xD0))) if r.u8(0xD0) else None)
    film(r, fn, seconds)


@clip('chest', '03 Chest find card names the Quill Cap over the dimmed MAP in the Upper Land winter')
def c_chest():
    chest_clip(CLIPS['chest'][0])


@clip('qol_chest', '04 Fast chests turned on in Quality of life')
def c_qol_chest():
    chest_clip(CLIPS['qol_chest'][0], menu=True, seconds=14.0)


# ------------------------------------------------------------------ FAST RING MENU (0.25)
@clip('qol_ring', '05 Fast ring menu off then on in Todo Village')
def c_qol_ring():
    """The ring at the game's own speed, then QUALITY OF LIFE's FAST RING MENU turned on, then the ring again. Y opens and
    closes the ring, L and R turn it (tests/qolcheck.py); each press 2 game frames. The first run was in the Pure Land
    (15_Pure_Land_s1): the party stands at the map's left edge, so a fifth of the picture was black."""
    name = CLIPS['qol_ring'][0]
    r = warped5(name, 0x0e4, prefs={'tab': 'map'})
    r.want_menu()
    r.warm(45)
    slow = {0.4: 'Y', 1.3: 'R', 2.3: 'R', 3.3: 'R', 4.3: 'Y'}             # a turn about a second at the game's speed
    seq, t = qol_seq(5.0, 2)                                                 # FAST RING MENU
    t += 0.2
    fast = {t: 'Y', t + 0.65: 'R', t + 1.05: 'R', t + 1.45: 'R', t + 1.85: 'R', t + 2.25: 'R', t + 2.65: 'R', t + 3.2: 'Y'}
    both = dict(slow)
    both.update(fast)
    press = presses(both, hold=1)
    total = t + 3.9
    r.events.append('the fast ring from %.1f s, the clip %.1f s' % (t, total))
    r.rec(total)
    pads(r, seq)
    film(r, lambda i: press(i) or '', total)


# ------------------------------------------------------------------ REWIND (0.23)
@clip('rewind', '06 Rewind held in a fight on the Lofty Mountains')
def c_rewind():
    name = CLIPS['rewind'][0]
    r = warped5(name, 0x03e, prefs={'tab': 'map'})
    r.rewind_on()
    bot = Fighter(r, walk=('R', 'D', 'L', 'U'), every=40)
    for i in range(60):
        r.step(bot(i))
    r.rec(12.0)
    ev(r, 5.0, lambda r: r.rewind(True))                  # L3 + X held about 3 s
    ev(r, 8.2, lambda r: r.rewind(False))
    film(r, lambda i: bot(60 + i), 12.0)


# ------------------------------------------------------------------ ALLIES KEEP UP (0.1)
@clip('allies', '07 Allies keep up brings a stuck ally over in Kakkara Desert')
def c_allies():
    """An ally held where she stands (her place written back every film frame, as if caught on something) while the
    leader walks on: with ALLIES KEEP UP the game's tether doesn't stop him, and once she is off the wide picture the
    rig lets go; the app brings her over after a second off it (somfix.inc alliesFrame, 60 frames). Reel 1's clip 09
    put each ally off the screen in one write instead, and was 13.3 MB as an MP4."""
    name = CLIPS['allies'][0]
    r = warped5(name, 0x046, prefs={'tab': 'party'})
    r.warm(45)
    st = {'hold': None, 'pos': None}

    def warps(r):
        with r.lock:
            return r.d.cmd('allies', True).strip()

    def hold(r, k):
        c = r.game()['chars'][k]
        st['hold'], st['pos'] = k, (c['x'], c['y'])
        r.events.append('ally %d held at %d,%d at film %d (allies: %s)' % (k, c['x'], c['y'], r.film, warps(r)))

    def fn(i):
        if i % 10 == 0:
            r.heal(True)
        k = st['hold']
        if k is not None:
            x, y = st['pos']
            r.poke(0xE002 + 0x200 * k, x & 255, x >> 8, y & 255, y >> 8)
            c = r.game()['chars'][k]
            if not (-88 < c['sx'] < 344 and -24 < c['sy'] < 248):      # off the wide picture (72 px each side)
                st['hold'] = None
                r.events.append('ally %d off the picture at %d,%d, let go at film %d' % (k, c['sx'], c['sy'], r.film))
        s = i / 30.0
        return 'R' if s < 4.2 else 'DL' if s < 4.5 else ''

    # One ally only: the first cut held the sprite too from 6.0 s while the leader went on down-right, but he stopped at
    # the desert's cliff with the sprite still on the picture, so no second warp (and 12 s made 11.6 MB at 15 fps).
    # The warp puts her on the leader's very spot, and walking on to the right she stayed on it, one sprite with his:
    # the turn down after it is so she comes out from under him.
    r.rec(7.5)
    ev(r, 0.6, lambda r: hold(r, 1))                      # Primm
    for s in (2.0, 3.0, 4.0, 4.4, 4.8, 5.2, 5.6, 6.2, 7.0):
        ev(r, s, lambda r: r.events.append('film %d allies: %s, chars %s' % (
            r.film, warps(r), [(c['sx'], c['sy']) for c in r.game()['chars']])))
    film(r, fn, 7.5)


def probe():
    """Where MAP has ways to other places a finger can tap, with no monster near: each state or warped town, its map, the
    bands at 1/2x and 1/4x, monsters on the screen, the party's picture width (black past a narrow room's edge)."""
    cands = [('op_potos_10-3', None), ('11_Empire_s1', None), ('1_Potos_s1', None), ('8_Matango_s1', None),
             ('9_Ice_Country_s1', None), (None, 0x0e4), (None, 0x073), (None, 0x03b), (None, 0x07e), (None, 0x0ff)]
    for st, m in cands:
        try:
            r = Rig5('probe', state=st, prefs={'tab': 'map'}) if st else warped5('probe', m, prefs={'tab': 'map'})
            r.names()
            r.warm(75)
            out = []
            for z in (0.5, 0.25):
                r.js("__som.set('zoom', %r)" % z)
                r.warm(8)
                out.append('%sx: %s' % (z, [(b['key'], b.get('s')) for b in bands(r)]))
            r.js("__som.set('zoom', 0.5)")
            g = r.game()
            print('PROBE %s map %03x foes on screen %d | %s' % (st or 'warp %03x' % m, g['map'], len(g['foes']), ' | '.join(out)), flush=True)
            r.close()
        except Exception as e:                            # noqa: BLE001
            print('PROBE %s failed: %s' % (st or m, e), flush=True)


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
