#!/usr/bin/env python3
"""reel6.py - the sixth sizzle reel (Dual 0.28 / Link 0.21): longer MP4s, before and after. The user: "Make some more
longform mp4 clips showing off maor features like qoL before and after, widescreen in several rooms, etc".
    python3 tests/sizzle/reel6.py KEY [KEY ...]      (from som-dual; KEY a key of CLIPS, or all)

The rig is reel5.py's Rig5 (0.28's strings, QUALITY OF LIFE to the core, REWIND as the app makes it) filmed as the first
reel films: 2000 x 2240 at 30 fps, H.264 CRF 18, the first reel's backdrop. What it adds:
  - NO SLOWDOWN and ALLIES KEEP UP from the menu reach the core (dual_oc, dual_allies), as MainActivity's onSet does;
  - a clip made of parts: each part its own rig from the same start with the same presses, the MP4s joined end to end
    (a cut, no caption). A before and after is two parts: QUALITY OF LIFE's page shown with the option left OFF, the
    play; then the same start, the option turned ON, the same presses. The bots count only the frames the game runs, so
    the menu doesn't move their plan. WIDESCREEN's places are each a part with it off, then the same part with it on.
Everything filmed is game art: it stays on this PC (..\\..\\..\\Renders)."""
import json, os, shutil, subprocess, sys, time
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rig as R  # noqa: E402
import reel2 as R2  # noqa: E402
import reel3 as R3  # noqa: E402
import reel4 as R4  # noqa: E402
import reel5 as R5  # noqa: E402   (0.28's strings)
from rig import Rig, W  # noqa: E402
from clips import ev, Fighter, chest_bot, lead_of  # noqa: E402
from reel2 import pads  # noqa: E402
from reel3 import to_settings, backs, preset_ai  # noqa: E402
from reel5 import Rig5  # noqa: E402
from warp import warp  # noqa: E402

OUT6 = os.path.join(R.PROJ, 'Renders', 'Sizzle reel 6 MP4s 2026-12-04')
SHEETS6 = os.path.join(R.PROJ, 'Renders', 'sizzle-6 sheets')
R.WORK = os.path.join(W, 'sizzle6')
GAMEPLAY, QOLPAGE = 4, 5                          # their places in SETTINGS' list (DISPLAY is 0)
KEEP = ('MAP CHANGED', 'server ', 'no ', 'qol', 'overclock', 'allies', 'ally', 'warped', 'menu set', 'film ', 'turn',
        'chest', 'preset', 'rewind', 'NO FURTHER', 'duel')


def dur(fn):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', fn]))


class Rig6(Rig5):
    def __init__(self, name, state=None, mode='second', settings=None, **kw):
        super().__init__(name, state=state, mode=mode, settings=settings, **kw)
        self.bg = R.backdrop()                        # an MP4: the first reel's backdrop

    def _apply(self, k):
        if k in ('overclock', 'allies'):
            on = self.settings.get(k) is not False
            self.d.opt({'overclock': 'dual_oc', 'allies': 'dual_allies'}[k], 'on' if on else 'off')
            self.events.append('%s %s at film %d' % (k, 'on' if on else 'off', self.film))
            return
        return super()._apply(k)

    def rec(self, seconds=20.0, sheet=8):
        Rig.rec(self, seconds, sheet)                 # rig.py's MP4 (Rig4's is a GIF)
        self.map_at, self.map_changes = None, 0

    def end(self):
        """The part's MP4 checked for its length and left in its folder (assemble() joins the parts)."""
        if self.left() > 0:
            self.until_end()
        self.recording = False
        self.proc.stdin.close()
        self.proc.wait()
        got = dur(self.tmp)
        want = self.rec_n / 30.0
        if abs(got - want) > 0.1:
            raise RuntimeError('%s came out %.2f s, want %.2f' % (self.name, got, want))
        print('  %s: %.2f s, %.1f MB, events %d, page errors %d, top MISS frames %d, map changes %d' % (
            self.name, got, os.path.getsize(self.tmp) / 1048576.0, len(self.events), len(self.errors), self.top_misses,
            self.map_changes), flush=True)
        for e in self.events:
            if e.startswith(KEEP):
                print('     ', e, flush=True)
        for e in self.errors[:5]:
            print('      page error:', e, flush=True)
        json.dump({'name': self.name, 'seconds': got, 'events': self.events, 'errors': self.errors,
                   'game_frames': self.frame, 'top_miss_frames': self.top_misses},
                  open(os.path.join(self.dir, 'log.json'), 'w'), indent=1)
        return got


# ------------------------------------------------------------------ parts and clips
def run_part(r, fn, seconds):
    """Films the part (fn(i): player 1's buttons for recorded frame i) and closes the rig; returns its folder."""
    try:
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
    finally:
        r.close()
    return r.dir


def assemble(name, dirs):
    """The parts' MP4s joined end to end (the same encoder settings, so copied, not encoded again) into OUT6, and one
    contact sheet of every part's moments in order."""
    os.makedirs(OUT6, exist_ok=True)
    out = os.path.join(OUT6, name + '.mp4')
    parts = [os.path.join(d, 'clip.mp4') for d in dirs]
    if len(parts) == 1:
        shutil.copy(parts[0], out)
    else:
        lst = os.path.join(R.WORK, name.replace(' ', '_') + '.txt')
        with open(lst, 'w') as f:
            for p in parts:
                f.write("file '%s'\n" % p)
        subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy',
                               '-movflags', '+faststart', out])
    want = sum(dur(p) for p in parts)
    got = dur(out)
    if abs(got - want) > 0.1 * len(parts):
        raise RuntimeError('%s came out %.2f s, want %.2f' % (name, got, want))
    ims = []
    for d in dirs:
        ims += [Image.open(os.path.join(d, f)) for f in sorted(os.listdir(d)) if f.startswith('sheet_')]
    if ims:
        across = 4
        if len(ims) > 32:
            ims = [im.resize((im.width // 2, im.height // 2), Image.BILINEAR) for im in ims]
            across = 8
        w, h = ims[0].size
        S = Image.new('RGB', (across * w, ((len(ims) + across - 1) // across) * h))
        for i, im in enumerate(ims):
            S.paste(im, ((i % across) * w, (i // across) * h))
        os.makedirs(SHEETS6, exist_ok=True)
        S.save(os.path.join(SHEETS6, name + ' sheet.png'))
    print('%s: %.1f s, %.1f MB, %d part(s)' % (name, got, os.path.getsize(out) / 1048576.0, len(parts)), flush=True)
    return out


def warped6(name, m, prefs=None, flag=None, **kw):
    """A Rig6 in map m, warped from 16_Mana_Fortress_s1 (the whole party, high levels); flag: an event flag's index
    whose low nibble is cleared first (a boss's record shows while it's 0)."""
    r = Rig6(name, state='16_Mana_Fortress_s1', prefs=prefs, **kw)
    r.warm(45)
    with r.lock:
        if flag is not None:
            cur = r.d.u8(0xCF00 + flag)
            r.d.poke(0xCF00 + flag, cur & 0xF0)
        got = warp(r.d, m, verbose=False)
        r.frame += 300
    r.events.append('warped to %03x (asked %03x)' % (got, m))
    r.names()
    r.heal(True)
    return r


def page_seq(t, page, row, toggle):
    """The pause menu at t: SETTINGS, the page (its place in SETTINGS' list), down to the row, OK there if toggle (else
    the row is only shown), a beat on it, back to the game. Returns (presses, the time the game runs again); the same
    times either way, so a part that only shows the row and one that turns it on run the game at the same moments."""
    seq, t = to_settings(t)
    for k in range(page):
        seq.append((t + 0.3 + 0.2 * k, 'down'))
    t += 0.3 + 0.2 * max(page - 1, 0)
    seq.append((t + 0.35, 'ok'))
    t += 0.35
    for k in range(row):
        seq.append((t + 0.45 + 0.3 * k, 'down'))
    t += 0.45 + 0.3 * max(row - 1, 0)
    t += 0.6
    if toggle:
        seq.append((t, 'ok'))
    seq += backs(t + 1.1)
    return seq, t + 1.6


def in_play(r, fn):
    """fn(g) with g the frames the game has run in the part (not counted while the menu is open)."""
    st = {'g': 0}

    def f(i):
        if r.menu_open:
            return ''
        g = st['g']
        st['g'] += 1
        return fn(g)
    return f


CLIPS = {}


def clip(key, name):
    def deco(fn):
        CLIPS[key] = (name, fn)
        return fn
    return deco


@clip('test', '00 Rig6 test')
def c_test():
    name = CLIPS['test'][0]
    dirs = []
    for on in (False, True):
        r = warped6('%s part %d' % (name, len(dirs) + 1), 0x0e4, prefs={'tab': 'map'})
        r.want_menu()
        r.warm(30)
        seq, t = page_seq(0.3, QOLPAGE, 2, on)
        r.rec(t + 1.0, sheet=4)
        pads(r, seq)
        dirs.append(run_part(r, lambda i: '', t + 1.0))
    assemble(name, dirs)


# ------------------------------------------------------------------ QUALITY OF LIFE, before and after
class Duel:
    """The leader against one monster, staged as qolcheck.py's swing part stages it: the monster kept 18 px right of the
    leader (written every film frame, so it stands there), the allies kept 56 px left (out of the swing), the other
    monsters kept off the wide picture, and the leader swinging every `every` film frames (before the gauge is full).
    A bot walking to monsters (clips.Fighter) left the ones it missed, and in the first cut of 01 and 02 the leader
    walked about and landed almost nothing (Dec 4). When the monster falls the next nearest is taken, unless one (then
    the leader stands, the rest still kept off the picture). Before `start` (film frames) it only holds them in place.
    log: each swing's gauge (+$1ED, 0 full) and each drop in the monster's HP."""

    def __init__(self, r, every=15, heal=True, start=0, one=False):
        self.r, self.every, self.heal, self.start, self.one = r, every, heal, start, one
        self.k, self.hp, self.n = None, None, 0
        self.log = []

    def poke(self, a, *v):
        with self.r.lock:
            self.r.d.poke(a, *v)

    def pin(self, g):
        L = lead_of(g)
        lb = 0xE000 + 0x200 * max(g['lead'], 0)
        with self.r.lock:
            z = self.r.d.u8(lb + 0x0B)
        x, y = L['x'], L['y']
        self.poke(0xE002 + 0x200 * self.k, (x + 18) & 255, ((x + 18) >> 8) & 255, y & 255, (y >> 8) & 255)
        self.poke(0xE00B + 0x200 * self.k, z)
        allies = [j for j in range(3) if j != max(g['lead'], 0) and g['chars'][j]['max']]
        for n, j in enumerate(allies):
            ax, ay = x - 56, y - 12 + 24 * n
            self.poke(0xE002 + 0x200 * j, ax & 255, (ax >> 8) & 255, ay & 255, (ay >> 8) & 255)
        for f in g['foes']:
            if f['k'] != self.k:
                ox = x + 320
                self.poke(0xE002 + 0x200 * f['k'], ox & 255, (ox >> 8) & 255)

    def __call__(self, i):
        r = self.r
        if self.heal and i % 10 == 0:
            r.heal(True)
        g = r.game()
        if g['busy']:
            return ''
        L = lead_of(g)
        live = {f['k']: f for f in g['foes']}
        if self.k in live and self.hp is not None and live[self.k]['hp'] < self.hp:
            self.log.append((i, 'hit', self.hp - live[self.k]['hp']))
        if self.k not in live:
            if self.k is not None and self.k != 'done':
                self.log.append((i, 'down', self.k))
                if self.one:
                    self.k = 'done'
            if self.k == 'done' or not live:
                x = L['x'] + 320
                for f in g['foes']:
                    self.poke(0xE002 + 0x200 * f['k'], x & 255, (x >> 8) & 255)
                return ''
            self.k = min(live, key=lambda k: (live[k]['x'] - L['x']) ** 2 + (live[k]['y'] - L['y']) ** 2)
            self.log.append((i, 'target', self.k, live[self.k]['sp'], live[self.k]['hp']))
            self.n = 0
        self.hp = live[self.k]['hp']
        self.pin(g)
        if i < self.start:
            return ''
        self.n += 1
        if self.n <= 3:
            return 'R'                                        # face it
        if (self.n - 4) % self.every == 0:
            with r.lock:
                self.log.append((i, 'swing', r.d.u8(0xE000 + 0x200 * max(g['lead'], 0) + 0x1ED)))
            return 'B'
        return ''


class Lite:
    """Rig.game and Rig.heal on a bare driver, for probes without the pages."""
    ram, game, heal = Rig.ram, Rig.game, Rig.heal

    def __init__(self, d):
        import threading
        self.d, self.lock = d, threading.RLock()


DUEL_PLACES = [('7_The_Upper_Land_s3', None), ('13_Lofty_Mountain_pt_2_s3', None), ('12_Lofty_Mountain_s3', None),
               ('10_Kakkra_Desert_s1', None), ('9_Ice_Country_s1', None), ('16_Mana_Fortress_s1', 0x0f9)]


def duel_probe(every=15):
    """Each place's duel for 15 s with the two options off, each on, and both: the hits' sizes, the misses, the falls
    and the gauge at each swing; to choose the places and the swing rate for clips 01 and 02."""
    from dualdrive import Drive
    for st, m in DUEL_PLACES:
        print(st, '%03x' % m if m else '', flush=True)
        for opts in ((), ('dual_qol_swing',), ('dual_qol_aim',), ('dual_qol_swing', 'dual_qol_aim')):
            d = Drive(opts={'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on', 'dual_misses': 'on'})
            d.load(os.path.join(W, 'states', 'srm', st + '.st'))
            d.run(90)
            if m:
                warp(d, m, verbose=False)
            d.cmd('aiset 1 15', True)
            d.cmd('aiset 2 15', True)
            d.run(30)
            for o in opts:
                d.opt(o, 'on')
            lr = Lite(d)
            duel = Duel(lr, every=every)
            seen, misses = set(), 0
            for i in range(450):
                d.run(2, duel(i))
                for mm in d.cmd('misses 2', True).split():
                    seq = mm.split(',')[0].lstrip('=')
                    if seq and seq not in seen:
                        seen.add(seq)
                        misses += 1
            d.close()
            hits = [e[2] for e in duel.log if e[1] == 'hit']
            sw = [e[2] for e in duel.log if e[1] == 'swing']
            tg = [e[2:] for e in duel.log if e[1] == 'target']
            print('   %-30s swings %d (gauge %s) hits %d %s misses %d downs %d targets %s' % (
                '+'.join(o[9:] for o in opts) or 'off', len(sw), sorted(set(sw))[:6], len(hits), hits[:14], misses,
                sum(e[1] == 'down' for e in duel.log), tg[:4]), flush=True)


def duel_part(name, on, row, every, base=None):
    """The Mana Fortress room of the widescreen clip (0x0F9, warped from 16_Mana_Fortress_s1): the leader against the
    nearest Heck Hound (550 HP), staged by Duel, swinging every `every` film frames once the menu is done. base: QUALITY
    OF LIFE settings on from the start (in the menu as ON and in the core). Link screen on PARTY (the fight card).
    The probe (duel_probe, Dec 4): with neither option, the first swing (a full gauge) hits for 197 and every early one
    after it misses; EARLY SWING AIM, the early ones land for 19-25 (every 15) or 36-43 (every 22); with EARLY SWING
    DAMAGE too, 59-69 or 93-97, and the hound falls."""
    r = warped6(name, 0x0f9, prefs={'tab': 'party'}, settings=dict(base or {}))
    r.want_menu()
    with r.lock:
        for k in base or {}:
            r._apply(k)
    preset_ai(r, 1, 15)                                   # Guard / Keep Away (and Duel holds them out of the swing)
    preset_ai(r, 2, 15)
    seq, t = page_seq(0.4, QOLPAGE, row, on)
    duel = Duel(r, every=every, start=int(0.4 * 30) + 2, one=True)
    for i in range(30):                                   # the page meets the hound, the hound comes to the leader
        r.step(duel(-1))
    T = t + 15.0
    r.rec(T)
    pads(r, seq)

    def report(r):
        hits = [e[2] for e in duel.log if e[1] == 'hit']
        r.events.append('duel at film %d: swings %d, hits %s, down %s' % (
            r.film, sum(e[1] == 'swing' for e in duel.log), hits, [e[0] for e in duel.log if e[1] == 'down']))
    for s in (t + 5.0, t + 10.0, T - 0.2):
        ev(r, s, report)
    return run_part(r, in_play(r, duel), T)


@clip('qol_aim', '01 Early swing aim before and after in the Mana Fortress')
def c_qol_aim():
    """EARLY SWING AIM off, then on: swings every half second, MISS after MISS, then hits."""
    name = CLIPS['qol_aim'][0]
    assemble(name, [duel_part(name + ' part %d' % (k + 1), on, 1, 15) for k, on in enumerate((False, True))])


@clip('qol_damage', '02 Early swing damage before and after in the Mana Fortress')
def c_qol_damage():
    """EARLY SWING DAMAGE off, then on, with EARLY SWING AIM on in both (without it the early swings here all miss)."""
    name = CLIPS['qol_damage'][0]
    assemble(name, [duel_part(name + ' part %d' % (k + 1), on, 0, 22, base={'qolAim': True})
                    for k, on in enumerate((False, True))])


def ring_part(name, on):
    """Todo Village, the party standing: the ring opened, right pressed four times 1.1 s apart (a slow turn is about a
    second), up to the next ring, right four times again, closed. The same presses both times: at the game's speed each
    turn takes most of the gap; with FAST RING MENU it's done in half and rests. (The first cuts held right, then tapped
    it every 0.27 s: the ring takes every press, queueing the ones that come mid-turn, so both runs made the same turns
    and the slow one only fell behind.)"""
    r = warped6(name, 0x0e4, prefs={'tab': 'map'})
    r.want_menu()
    r.warm(45)
    seq, t = page_seq(0.4, QOLPAGE, 2, on)
    T = t + 13.2
    taps = {int(round(s * 30)): b for s, b in [(0.5, 'Y'), (1.6, 'R'), (2.7, 'R'), (3.8, 'R'), (4.9, 'R'), (6.0, 'U'),
                                                (7.3, 'R'), (8.4, 'R'), (9.5, 'R'), (10.6, 'R'), (11.8, 'Y')]}

    def play(g):
        return taps.get(g, '')                            # each press one film frame (2 game frames)
    r.rec(T)
    pads(r, seq)
    return run_part(r, in_play(r, play), T)


@clip('qol_ring', '03 Fast ring menu before and after in Todo Village')
def c_qol_ring():
    name = CLIPS['qol_ring'][0]
    assemble(name, [ring_part(name + ' part %d' % (k + 1), on) for k, on in enumerate((False, True))])


def chest_part(name, on):
    """reel5.py's chest_clip: the first reel's clip 21 played again (16_Mana_Fortress_s1 warped to the winter field, the
    same presses, the Steamed Crab it kills drops a chest that chest_bot opens), QUALITY OF LIFE's page first."""
    r = Rig6(name, state='16_Mana_Fortress_s1', prefs={'tab': 'map'})
    r.want_menu()
    r.warm(45)
    r.load('16_Mana_Fortress_s1')
    r.warm(20)
    with r.lock:
        got = warp(r.d, 0x031, verbose=False)
        r.frame += 300
    r.events.append('warped to %03x' % got)
    r.names()
    r.heal(True)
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
    seq, t = page_seq(0.4, QOLPAGE, 3, on)
    T = t + 11.5
    r.rec(T)
    pads(r, seq)
    for s in [x / 2.0 for x in range(2, int(T * 2))]:
        ev(r, s, lambda r: r.events.append('film %d: D0 %02x' % (r.film, r.u8(0xD0))) if r.u8(0xD0) else None)
    return run_part(r, fn, T)


@clip('qol_chest', '04 Fast chests before and after in the Upper Land winter')
def c_qol_chest():
    name = CLIPS['qol_chest'][0]
    assemble(name, [chest_part(name + ' part %d' % (k + 1), on) for k, on in enumerate((False, True))])


@clip('qol_all', '05 Quality of life before and after all four')
def c_qol_all():
    """Clips 01 to 04 joined (film those first)."""
    name = CLIPS['qol_all'][0]
    dirs = []
    for k in ('qol_aim', 'qol_damage', 'qol_ring', 'qol_chest'):
        n = CLIPS[k][0]
        dirs += [os.path.join(R.WORK, (n + ' part %d' % p).replace(' ', '_')) for p in (1, 2)]
    for d in dirs:
        if not os.path.exists(os.path.join(d, 'clip.mp4')):
            raise RuntimeError('film %s first' % d)
    assemble(name, dirs)


# ------------------------------------------------------------------ WIDESCREEN in eight places, off then on
SIDE = 4.5                                        # seconds a half


def room_tree(name, s):
    # the opening's Mana Tree on the horizon (the first reel's clip 04): the page watches from the opening's first frame.
    # From frame 1990 (the first reel's start, a 20-s clip) 4.5 s showed only the night sky and the first line; the
    # camera comes down onto the tree from about 2200 and the screen goes black at about 2500 (Dec 4, a probe's strip)
    r = Rig6(name, state='afterstart', prefs={'tab': 'map'}, settings=s)
    r.names()
    r.warm((2220 - 30) // 2)
    return r, lambda i: ''


def room_forest(name, s):
    r = Rig6(name, state='7_The_Upper_Land_s3', prefs={'tab': 'map'}, settings=s)
    r.names()
    r.heal(True)
    bot = Fighter(r, walk=('R', 'D'), every=30)
    for i in range(60):
        r.step(bot(i))
    return r, lambda i: bot(60 + i)


def room_desert(name, s):
    r = warped6(name, 0x046, prefs={'tab': 'map'}, settings=s)
    r.warm(45)
    return r, lambda i: 'R'


def room_winter(name, s):
    r = warped6(name, 0x031, prefs={'tab': 'map'}, settings=s)
    r.warm(30)
    bot = Fighter(r, walk=('D', 'R'), every=30)
    return r, bot


def room_gold(name, s):
    r = warped6(name, 0x071, prefs={'tab': 'map'}, settings=s)
    r.warm(30)
    return r, Fighter(r, walk=('R', 'D', 'L', 'U'), every=24)


def room_moon(name, s):
    r = warped6(name, 0x030, prefs={'tab': 'map'}, settings=s)
    bot = Fighter(r, walk=('',), every=40)
    for i in range(40):
        r.step(bot(i))
    return r, lambda i: bot(40 + i)


def room_fortress(name, s):
    r = warped6(name, 0x0f9, prefs={'tab': 'map'}, settings=s)
    bot = Fighter(r, walk=('',), every=40, near=200)
    for i in range(40):
        r.step(bot(i))
    return r, lambda i: bot(40 + i)


def room_slime(name, s):
    # the Lime Slime's mode 7 room (the first reel's clip 07): its record shows while flag 0xAD's low nibble is 0
    r = warped6(name, 0x1E9, prefs={'tab': 'map'}, flag=173, settings=s)
    bot = Fighter(r, walk=('U',), reach=(40, 34), swing=16)
    r.warm(75, '')
    return r, bot


ROOMS = [('tree', room_tree), ('forest', room_forest), ('desert', room_desert), ('winter', room_winter),
         ('gold', room_gold), ('moon', room_moon), ('fortress', room_fortress), ('slime', room_slime)]


@clip('wide', '06 Widescreen before and after in eight places')
def c_wide():
    name = CLIPS['wide'][0]
    only = [a for a in sys.argv[2:] if a in dict(ROOMS)]       # reel6.py wide ROOM ... films only those again
    dirs = []
    for k, make in ROOMS:
        for half, wide in (('43', False), ('wide', True)):
            pn = '%s %s %s' % (name, k, half)
            d = os.path.join(R.WORK, pn.replace(' ', '_'))
            if only and k not in only and os.path.exists(os.path.join(d, 'clip.mp4')):
                dirs.append(d)
                continue
            r, fn = make(pn, {'wide': wide})
            r.rec(SIDE, sheet=4)
            dirs.append(run_part(r, fn, SIDE))
    assemble(name, dirs)


# ------------------------------------------------------------------ ALLIES KEEP UP, off then on (one take)
@clip('allies', '07 Allies keep up off then on in Kakkara Desert')
def c_allies():
    """ALLIES KEEP UP off (the game's own tether): Primm held where she stands (her place written back every film frame,
    as if caught on something) and Randi, walking right, is stopped by the game. The pause menu: GAMEPLAY, ALLIES KEEP
    UP from OFF to ON. Randi walks on, Primm drops off the wide picture, the rig lets go, and the app brings her over
    after a second off it; then a step down-left so she isn't drawn on top of him (reel5.py's clip 07)."""
    name = CLIPS['allies'][0]
    r = warped6(name, 0x046, prefs={'tab': 'party'}, settings={'allies': False})
    r.want_menu()
    r.warm(45)
    st = {'hold': None, 'pos': None, 'let': None, 'warp': None}

    def warps(r):
        with r.lock:
            return r.d.cmd('allies', True).strip()

    def count(r):
        return int(warps(r).lstrip('=').split()[0])

    def hold(r, k):
        c = r.game()['chars'][k]
        st['hold'], st['pos'] = k, (c['x'], c['y'])
        st['w0'] = count(r)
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
                st['hold'], st['let'] = None, i
                r.events.append('ally %d off the picture at %d,%d, let go at film %d' % (k, c['sx'], c['sy'], r.film))
        elif st['let'] is not None and st['warp'] is None and count(r) > st['w0']:
            st['warp'] = i
            r.events.append('ally brought over at film %d (allies: %s)' % (r.film, warps(r)))
        if st['warp'] is not None:
            d = i - st['warp']
            return 'R' if d < 24 else 'DL' if d < 33 else ''
        return 'R'
    seq, t = page_seq(6.0, GAMEPLAY, 1, True)              # ALLIES KEEP UP, OFF to ON
    T = t + 8.5
    r.rec(T, sheet=12)
    ev(r, 0.6, lambda r: hold(r, 1))                      # Primm
    for s in (1.5, 3.0, 4.5, 5.8, t + 1.0, t + 2.0, t + 3.0, t + 4.0, t + 6.0):
        ev(r, s, lambda r: r.events.append('film %d allies: %s, chars %s' % (
            r.film, warps(r), [(c['sx'], c['sy']) for c in r.game()['chars']])))
    pads(r, seq)
    assemble(name, [run_part(r, fn, T)])


if __name__ == '__main__':
    if sys.argv[1:2] == ['duelprobe']:
        duel_probe(*[int(a) for a in sys.argv[2:3]])
        sys.exit(0)
    keys = sys.argv[1:2] if sys.argv[1:2] == ['wide'] else (sys.argv[1:] or ['test'])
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
