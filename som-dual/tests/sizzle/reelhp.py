#!/usr/bin/env python3
"""reelhp.py - a sizzle of ENEMY HP (Dual 0.43 / Link 0.31): one GIF of five takes of 8 s each, cut straight from one
to the next. The user: "Make a sizzle of the new HP bar system, showing the option in the upper left in a box. Show OFF
first, then ONCE HURT, the ALWAYS with a group of enemies, then BOSS, and the LINK panel. film about 8 seconds before
switching right away. Only gifs".
    python3 tests/sizzle/reelhp.py [KEY ...]     (from som-dual; KEY off, hurt, always, boss, link or gif; none = all)
    python3 tests/sizzle/reelhp.py probe [group|boss]

The rig is reel9.py's Rig9 (the earlier reels' rig: the game in the core, the Link page from ..\\som-link\\page on the
lower screen) with 0.43's version strings, the page's N.enemyHp answering the take's ENEMY HP (the page hides its fight
card unless LINK PANEL), and over the game's picture what 0.43's GameView draws there (GameView.drawOver, HpBars.java),
in Python, in game pixels on the picture as the core gives it:
  - the bars over the monsters (drawMonsterBars), from the driver's hpbars read after the same frames as the picture;
  - MISS (drawMisses) where 0.43 puts it: the picture's shift taken off, over the monster's bar where one shows;
  - the bosses' boxes at the top right (drawBosses), with HpBars' animation (the pop, the fill, the HP just lost pale
    until it drains, DEFEATED, the fades) on the film's clock;
  - not the app's: a box at the picture's top left naming the take's setting as GAMEPLAY's row has it (ENEMY HP and its
    value), in the bosses' box and letters.
Each take is kept lossless (WORK/<take>/seg.mkv); the GIF is the five in order, 800 wide, under 9.5 MB where it can be.
Everything filmed is game art: it stays on this PC (..\\..\\..\\Renders)."""
import json, os, shutil, subprocess, sys, time
from datetime import datetime

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))
import reel9 as R9  # noqa: E402   (imports the earlier reels and points their rigs at Rig9)
import rig as R  # noqa: E402
import reel2 as R2  # noqa: E402
import reel5 as R5  # noqa: E402
import reel7 as R7  # noqa: E402
import hpcheck as H  # noqa: E402   (the game's letters from the ROM, the monsters' names, the bars' rules)
from rig import W  # noqa: E402
from clips import Fighter  # noqa: E402
from reel8 import BossFighter  # noqa: E402
from warp import warp  # noqa: E402

OUT = os.path.join(R.PROJ, 'Renders', 'Sizzle reel HP bars 2026-12-11')
SHEETS = os.path.join(R.PROJ, 'Renders', 'sizzle-hp sheets')
GIF_NAME = 'Secret of Mana Dual 0.43 - ENEMY HP'
R.WORK = os.path.join(W, 'sizzlehp')
R.CLOCK0 = datetime(2026, 12, 11, 12, 0, 0)
VER = '0.43'
R.NATIVE = R.NATIVE.replace("'0.42'", "'%s'" % VER).replace(
    "    N.castState = function(){ return get('/caststate'); };",
    "    N.castState = function(){ return get('/caststate'); };\n"
    "    N.enemyHp = function(){ return window.__enemyHp || 'hurt'; };")
R.HOST = R.HOST.replace("'0.42'", "'%s'" % VER)
assert 'N.enemyHp' in R.NATIVE and "'0.43'" in R.NATIVE and "'0.43'" in R.HOST
R7.VER = VER

SEG_S = 8.0
GIF_W = 800
TRIES = [(15, 256), (12, 256), (12, 128), (12, 96), (10, 128), (10, 96), (10, 64), (8, 64)]
LABEL = {'off': 'OFF', 'hurt': 'ONCE HURT', 'always': 'ALWAYS', 'link': 'LINK PANEL'}   # menu.js GAMEPLAY's words
GOLD, WHITE, LAV, BLUE = (0xF8, 0xD0, 0x48), (0xF8, 0xF8, 0xF8), (0xC8, 0xC8, 0xE0), (0x88, 0xB8, 0xF8)  # RomGfx
TOP, ROW, GAP, WIDE, EDGE, PAD, NAME_Y, LINE_Y, BAR_Y, BAR_H = 4, 28, 2, 124, 4, 5, 3, 16, 18, 5    # HpBars
OVER_W = 16
jround = R2.jround


# ------------------------------------------------------------------ drawing on the picture, in game pixels
class Pic:
    """The core's picture (hires-doubled when 512 wide or more), drawn on in game pixels as GameView's canvas is."""

    def __init__(self, img):
        self.img = img
        self.k = 2 if img.shape[1] >= 512 else 1
        self.w, self.h = img.shape[1] // self.k, img.shape[0]
        self.wide = max(0, (self.w - 256) // 2)

    def box(self, x0, y0, x1, y1, col, a=1.0):
        x0, y0, x1, y1 = max(0, int(x0)), max(0, int(y0)), min(self.w, int(x1)), min(self.h, int(y1))
        if x1 <= x0 or y1 <= y0:
            return
        reg = self.img[y0:y1, x0 * self.k:x1 * self.k]
        if a >= 1:
            reg[:] = col
        else:
            reg[:] = (reg.astype(np.float32) * (1 - a) + np.array(col, np.float32) * a + 0.5).astype(np.uint8)

    def glyph(self, c, x, y, col):
        """RomGfx.glyph: the 8 x 12 letter and its shadow (0xC0000000) one below and right."""
        g = H.glyph(c)
        for gy in range(12):
            for gx in range(8):
                if g[gy] >> (7 - gx) & 1:
                    self.box(x + gx + 1, y + gy + 1, x + gx + 2, y + gy + 2, (0, 0, 0), 0xC0 / 255.0)
        for gy in range(12):
            for gx in range(8):
                if g[gy] >> (7 - gx) & 1:
                    self.box(x + gx, y + gy, x + gx + 1, y + gy + 1, col)


def text_tight(P, s, x, y, col):
    """RomGfx.textTight."""
    pen = 0
    for ch in s:
        c = H.code(ch)
        if c > 0x80:
            P.glyph(c, x + pen + 1 - H.ink(c)[0], y, col)
        pen += H.step(c)


def text_mono(P, s, x, y, col):
    """RomGfx.text: 8 apart."""
    for i, ch in enumerate(s):
        c = H.code(ch)
        if c > 0x80:
            P.glyph(c, x + i * 8, y, col)


def color(hp, mx):
    f = hp / float(mx) if mx > 0 else 0
    return (0x58, 0xD8, 0x50) if f > 0.5 else (0xF8, 0xD0, 0x30) if f > 0.25 else (0xF8, 0x48, 0x30)


def floating(mode):
    return mode in ('hurt', 'always')


def shows_over(mode, st, m):
    """HpBars.showsOver."""
    if not floating(mode) or not st & 1 or st & 2:
        return False
    if m['fl'] & 1 or not m['fl'] & 2 or m['hp'] <= 0 or m['mx'] <= 0:
        return False
    return mode == 'always' or m['hp'] < m['mx']


def over_at(P, m):
    """HpBars.overAt on the wide picture."""
    return P.wide + m['x'] - OVER_W // 2 - 1, max(1, m['y'] - 6)


def draw_monsters(P, mode, st, ms):
    """GameView.drawMonsterBars."""
    n = 0
    for m in ms:
        if not shows_over(mode, st, m):
            continue
        x, y = over_at(P, m)
        P.box(x, y, x + OVER_W + 2, y + 4, (8, 8, 16))
        P.box(x + 1, y + 1, x + OVER_W + 1, y + 3, (0x28, 0x28, 0x30))
        fl = max(1, min(OVER_W, jround(OVER_W * m['hp'] / float(m['mx']))))
        P.box(x + 1, y + 1, x + 1 + fl, y + 3, color(m['hp'], m['mx']))
        P.box(x + 1, y + 1, x + 1 + fl, y + 2, (255, 255, 255), 0x4C / 255.0)
        n += 1
    return n


def draw_misses(P, mode, st, shift, ms, misses):
    """GameView.drawMisses (0.43): MISS over the monster's bar where one shows, the picture's shift taken off."""
    for k, mx_, my_, age in misses:
        rise = 8.0 * age / R2.MISS_LIFE
        top = my_ - 36
        for m in ms:
            if m['k'] == k and shows_over(mode, st, m):
                top = min(my_ - 36, over_at(P, m)[1] - 14)
        text_mono(P, 'MISS', P.wide + mx_ - shift - 16, jround(top - rise), BLUE)
    return len(misses)


# ------------------------------------------------------------------ HpBars' bosses (Portrait of Ruin Dual's BossBars)
POP_MS, FILL_MS, TRAIL_WAIT, DEAD_MS, FADE_DEAD_MS, FADE_MS, DRAIN, MOST = 200, 700, 450, 2200, 500, 350, 0.6, 3


class Bar:
    def __init__(self, key, name, now):
        self.key, self.name, self.born = key, name, now
        self.hp = self.max = 0
        self.trail = 0.0
        self.hitAt = self.deadAt = self.goneAt = 0

    def alpha(self, now):
        a = min(1.0, (now - self.born) / float(POP_MS))
        if self.goneAt > 0:
            a *= max(0.0, 1.0 - (now - self.goneAt) / float(FADE_MS))
        if self.deadAt > 0:
            a *= max(0.0, min(1.0, (DEAD_MS - (now - self.deadAt)) / float(FADE_DEAD_MS)))
        return max(0.0, a)

    def grow(self, now):
        f = min(1.0, max(0.0, (now - self.born) / float(FILL_MS)))
        return 1 - (1 - f) * (1 - f)

    def hp_share(self, now):
        return min(1.0, self.hp / float(self.max)) * self.grow(now)

    def trail_share(self, now):
        return min(1.0, max(self.hp, self.trail) / float(self.max)) * self.grow(now)

    def label(self):
        return 'DEFEATED' if self.hp == 0 else str(self.hp)


class BossBars:
    """HpBars.set, tick and drop, on the film's clock (ms)."""

    def __init__(self):
        self.bars, self.done, self.ticked = [], set(), 0

    def live(self):
        return sum(1 for b in self.bars if b.goneAt == 0)

    def set(self, rows, now):
        """rows: (key, hp, max, name) for this frame's bosses."""
        keys = [r[0] for r in rows]
        for k in list(self.done):
            if k not in keys or rows[keys.index(k)][1] > 0:
                self.done.discard(k)
        for b in self.bars:
            if b.key not in keys:
                if b.goneAt == 0 and b.deadAt == 0:
                    b.goneAt = now
                continue
            _, hp, mx, _ = rows[keys.index(b.key)]
            b.goneAt = 0
            b.max = max(1, mx)
            h = max(0, hp)
            if h < b.hp:
                if now - b.hitAt > TRAIL_WAIT:
                    b.trail = b.hp
                b.hitAt = now
            if h > b.hp:
                b.trail = h
            b.hp = h
            if h == 0 and b.deadAt == 0:
                b.deadAt = now
            if h > 0:
                b.deadAt = 0
        for key, hp, mx, name in rows:
            if key in self.done or any(b.key == key and b.goneAt == 0 for b in self.bars) or hp <= 0:
                continue
            self.bars = [b for b in self.bars if b.key != key]
            if self.live() >= MOST:
                continue
            b = Bar(key, name, now)
            b.max, b.hp = max(1, mx), max(0, hp)
            b.trail = b.hp
            self.bars.append(b)
        self.drop(now, keys)

    def tick(self, now):
        dt = min(100.0, max(0.0, now - self.ticked)) / 1000.0
        self.ticked = now
        for b in self.bars:
            if now - b.hitAt > TRAIL_WAIT and b.trail > b.hp:
                b.trail = max(b.hp, b.trail - b.max * DRAIN * dt)
        self.drop(now, None)

    def drop(self, now, keys):
        keep = []
        for b in self.bars:
            if b.goneAt > 0 and now - b.goneAt > FADE_MS:
                continue
            if b.deadAt > 0 and now - b.deadAt > DEAD_MS:
                if keys is None or b.key in keys:
                    self.done.add(b.key)
                continue
            keep.append(b)
        self.bars = keep
        if keys is not None and not keys:
            self.done.clear()


def draw_bosses(P, bb, now):
    """GameView.drawBosses: each box at the top right, faded as a layer while it pops up or goes."""
    bb.tick(now)
    shown = 0
    for row, b in enumerate(bb.bars):
        right, w, t = P.w - EDGE, min(WIDE, P.w - 2 * EDGE), TOP + row * (ROW + GAP)
        L, T, Rr, B = right - w, t, right, t + ROW
        a = b.alpha(now)
        if a <= 0:
            continue
        shown += 1
        before = P.img.copy() if a < 1 else None
        P.box(L, T, Rr, B, (0x10, 0x10, 0x18), 0xC8 / 255.0)
        P.box(L, T, Rr, T + 1, GOLD); P.box(L, B - 1, Rr, B, GOLD); P.box(L, T, L + 1, B, GOLD); P.box(Rr - 1, T, Rr, B, GOLD)
        nm, inner = b.name, (Rr - L) - 2 * PAD
        while len(nm) > 1 and H.tight_w(nm) > inner:
            nm = nm[:-1].strip()
        text_tight(P, nm, L + PAD - 1, T + NAME_Y, GOLD)
        if b.hp == 0:
            text_tight(P, b.label(), L + PAD - 1, T + LINE_Y, LAV)
        else:
            num = b.label()
            numw, fullw = H.tight_w(num), H.tight_w(str(b.max))
            text_tight(P, num, Rr - (PAD + numw - 1), T + LINE_Y, WHITE)
            bl, br, bt = L + PAD, Rr - (PAD + fullw + 4), T + BAR_Y
            bot, bw = bt + BAR_H, br - bl - 2
            P.box(bl, bt, br, bot, (8, 8, 16))
            P.box(bl, bt, br, bt + 1, (0x3A, 0x3A, 0x42)); P.box(bl, bot - 1, br, bot, (0x3A, 0x3A, 0x42))
            hx, tx = bl + 1 + jround(bw * b.hp_share(now)), bl + 1 + jround(bw * b.trail_share(now))
            if tx > hx:
                P.box(hx, bt + 1, tx, bot - 1, (0xF0, 0xD8, 0xA0))
            if hx > bl + 1:
                P.box(bl + 1, bt + 1, hx, bot - 1, color(b.hp, b.max))
                P.box(bl + 1, bt + 1, hx, bt + 2, (255, 255, 255), 0x59 / 255.0)
        if before is not None:                         # saveLayerAlpha: the box at a over what was there
            k = P.k
            x0, x1, y0, y1 = max(0, L - 1) * k, min(P.w, Rr + 1) * k, max(0, T - 1), min(P.h, B + 1)
            reg = P.img[y0:y1, x0:x1].astype(np.float32)
            P.img[y0:y1, x0:x1] = (before[y0:y1, x0:x1].astype(np.float32) * (1 - a) + reg * a + 0.5).astype(np.uint8)
    return shown


OPT_HEAD = 'ENEMY HP'
OPT_W = max(H.tight_w(s) for s in [OPT_HEAD] + list(LABEL.values())) + 2 * PAD


def draw_option(P, value):
    """The take's setting at the picture's top left, as the bosses' box at the top right: ENEMY HP in white, as the menu's
    row, its value in gold, as the row has it chosen."""
    L, T = EDGE, TOP
    Rr, B = L + OPT_W, T + ROW
    P.box(L, T, Rr, B, (0x10, 0x10, 0x18), 0xC8 / 255.0)
    P.box(L, T, Rr, T + 1, GOLD); P.box(L, B - 1, Rr, B, GOLD); P.box(L, T, L + 1, B, GOLD); P.box(Rr - 1, T, Rr, B, GOLD)
    text_tight(P, OPT_HEAD, L + PAD - 1, T + NAME_Y, WHITE)
    text_tight(P, value, L + PAD - 1, T + LINE_Y, GOLD)


# ------------------------------------------------------------------ the rig
class RigHP(R9.Rig9):
    def __init__(self, name, hp='hurt', label=None, **kw):
        self.hp_mode, self.hp_label = hp, label or LABEL[hp]
        self.bosses = BossBars()
        self.hp_now = (0, 0, [])
        self.hold_bosses = False                     # True: no boss fed (the box pops when the take starts)
        self.counts = dict(bars=0, boss=0, miss=0, frames=0)
        self._no_miss = False
        super().__init__(name, **kw)
        self.set_hp(hp)

    def set_hp(self, mode):
        self.hp_mode = mode
        self.js("window.__enemyHp = '%s'" % mode)
        self.events.append('enemy hp %s at film %d' % (mode, self.film))

    def rec(self, *a, **kw):
        R9.Rig8.rec(self, *a, **kw)                  # no full-size frames: no PNG this time

    def _read_ppm(self):
        """The picture, and the bars as the core gives them after the same frames (FrameQueue.Over)."""
        img = super()._read_ppm()
        with self.lock:
            p = self.d.cmd('hpbars', True).split()
        ms = []
        for e in p[2:]:
            k, sp, hp, mx, x, y, fl, off = (int(v) for v in e.split(','))
            ms.append(dict(k=k, sp=sp, hp=hp, mx=mx, x=x, y=y, fl=fl, off=off))
        st, sh = int(p[0]), int(p[1])
        self.hp_now = (st, sh, ms)
        rows = []
        if floating(self.hp_mode) and st & 1 and not self.hold_bosses:      # GameView.feedBosses
            rows = [(m['k'] << 8 | m['sp'], m['hp'], m['mx'], H.NAMES[m['sp']]) for m in ms if m['fl'] & 1]
        self.bosses.set(rows, self.film * 1000.0 / 30)
        return img

    def _misses_k(self):
        """reel2's _misses_now with each miss's monster slot."""
        out = []
        with self.lock:
            for tk in self.d.cmd('misses %d' % R2.MISS_LIFE, True).split():
                seq, k, sp, ago = [int(v) for v in tk.split(',')]
                blk = self.d.peek(0xE000 + k * 0x200, 0x184)
                slot = seq & 15
                if blk[0x180] == sp and (blk[0x182] | blk[0x183] << 8) > 0:
                    self.mpx[slot], self.mpy[slot], self.mseq[slot] = R.s16(blk, 0x20), R.s16(blk, 0x22), seq
                elif self.mseq.get(slot) != seq:
                    continue
                if ago < R2.MISS_LIFE:
                    out.append((k, self.mpx[slot], self.mpy[slot], ago))
        return out

    def _misses_now(self):
        return [] if self._no_miss else super()._misses_now()

    def _game_into(self, pane, ox, oy, Wp, Hp):
        """GameView.drawOver on the picture, then the picture into the pane as before."""
        g = self.top
        pic = g.copy()
        P = Pic(pic)
        st, sh, ms = self.hp_now
        now = self.film * 1000.0 / 30
        nb = draw_monsters(P, self.hp_mode, st, ms)
        nm = draw_misses(P, self.hp_mode, st, sh, ms, self._misses_k())
        nbo = draw_bosses(P, self.bosses, now)
        draw_option(P, self.hp_label)
        if self.recording:
            self.counts['frames'] += 1
            self.counts['bars'] += nb > 0
            self.counts['boss'] += nbo > 0
            self.counts['miss'] += nm > 0
        self.top, self._no_miss = pic, True
        try:
            return super()._game_into(pane, ox, oy, Wp, Hp)
        finally:
            self.top, self._no_miss = g, False

    def end(self):
        if self.left() > 0:
            self.until_end()
        self.recording = False
        self.proc.stdin.close()
        self.proc.wait()
        got = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', self.tmp]))
        if abs(got - self.rec_n / 30.0) > 0.1:
            raise RuntimeError('%s came out %.2f s, want %.2f' % (self.name, got, self.rec_n / 30.0))
        seg = os.path.join(self.dir, 'seg.mkv')
        shutil.move(self.tmp, seg)
        os.makedirs(SHEETS, exist_ok=True)
        sh = sorted(f for f in os.listdir(self.dir) if f.startswith('sheet_'))
        if sh:
            ims = [Image.open(os.path.join(self.dir, f)) for f in sh]
            w, h = ims[0].size
            S = Image.new('RGB', (4 * w, ((len(ims) + 3) // 4) * h))
            for i, im in enumerate(ims):
                S.paste(im, ((i % 4) * w, (i // 4) * h))
            S.save(os.path.join(SHEETS, self.name + ' sheet.png'))
        c = self.counts
        print('%s: %.2f s, frames %d: monster bars in %d, a boss box in %d, MISS in %d; page errors %d' % (
            self.name, got, c['frames'], c['bars'], c['boss'], c['miss'], len(self.errors)), flush=True)
        for e in self.events:
            if not e.startswith(('tap ', 'recording')):
                print('   ', e, flush=True)
        for e in self.errors[:5]:
            print('   page error:', e, flush=True)
        json.dump({'name': self.name, 'seconds': got, 'counts': c, 'events': self.events, 'errors': self.errors,
                   'game_frames': self.frame}, open(os.path.join(self.dir, 'log.json'), 'w'), indent=1)
        return got


def shoot(r, fn, seconds=SEG_S, on_start=None):
    r.rec(seconds)
    if on_start:
        on_start(r)
    while r.left():
        out = fn(r.rec_n)
        if isinstance(out, tuple):
            r.step(out[0] or '', out[1])
        else:
            r.step(out or '')
    r.end()
    r.close()


def foes(r):
    st, sh, ms = r.hp_now
    return 'st %d sh %d %s' % (st, sh, ' '.join('%s%s %d/%d @%d,%d fl%d' % ('*' if m['fl'] & 1 else '', H.NAMES[m['sp']], m['hp'], m['mx'], m['x'], m['y'], m['fl'])
                                               for m in ms))


# ------------------------------------------------------------------ the takes
GROUP = '13_Lofty_Mountain_pt_2_s3'      # a Bomb Bee and two Eggatrices on the screen as it loads, two of them hurt
GROUP_WALK = ('R', 'D')
MANTIS, PIT = 0x57, 0x104                # the Mantis Ant (150 HP) in the pit under Potos
BOSS_FROM = '4_Elinees_castle_s3'        # set by the probe: the party whose swings take its HP in steps (warp.py
#                                          works from a save standing where there are doors: an inn, a house)
TAKES = {}
ORDER = []


def take(key, name):
    def deco(fn):
        TAKES[key] = (name, fn)
        ORDER.append(key)
        return fn
    return deco


def settle(r, k=45):
    """The page's film frames with the game held: MAP built and the pictures taken while the game stays where it was
    loaded (a monster an ally would kill in those frames is still there when the take starts)."""
    r.hold = True
    r.warm(k)
    r.hold = False


def group_rig(name, mode, full=False):
    """The Lofty Mountains save, mid-fight: the Bomb Bee and one Eggatrice hurt, the other Eggatrice not (ONCE HURT: two
    bars, the third when it's hit). full: the monsters' HP set full (ALWAYS: a full bar on each from the start)."""
    r = RigHP(name, hp=mode, state=GROUP, prefs={'tab': 'map'})
    r.names(); r.heal(True)
    with r.lock:
        for k in range(3, 15) if full else ():
            b = 0xE000 + 0x200 * k
            sp, hp, mx = r.d.u8(b + 0x180), r.d.u16(b + 0x182), r.d.u16(b + 0x184)
            if r.d.u8(b) and sp < 87 and 0 < hp < mx:
                r.d.poke(b + 0x182, mx & 255, mx >> 8)
                r.events.append('monster k %d %s HP %d/%d set full' % (k, H.NAMES[sp], hp, mx))
    settle(r)
    return r


def group_take(key):
    r = group_rig(TAKES[key][0], key, full=key == 'always')
    bot = Fighter(r, walk=GROUP_WALK, every=30)
    shoot(r, bot)


@take('off', '1 OFF')
def t_off():
    group_take('off')


@take('hurt', '2 ONCE HURT')
def t_hurt():
    group_take('hurt')


@take('always', '3 ALWAYS')
def t_always():
    group_take('always')


def pit_rig(name, start, mode='hurt', label=None):
    """The pit under Potos with the Mantis Ant: the opening's own state, or another save's party warped there."""
    r = RigHP(name, hp=mode, label=label, state=start, prefs={'tab': 'map'})
    if start != 'op_pit_10-6':
        r.warm(30)
        with r.lock:
            got = warp(r.d, PIT, verbose=False)
            r.frame += 300
        r.events.append('warped to %03x from %s' % (got, start))
    r.names(); r.heal(True)
    return r


def boss_rig(name, start, m, mode='hurt'):
    """Boss room m reached from a save standing where there are doors (warp.py), the room's boss records' flags set in
    their range (reel9.boss_room's way)."""
    recs = R9.boss_records(m)
    r = RigHP(name, hp=mode, state=start, prefs={'tab': 'map'})
    r.warm(30)
    with r.lock:
        for b in recs:
            cur = r.d.u8(0xCF00 + b['flag'])
            if not b['lo'] <= (cur & 15) <= b['hi']:
                r.d.poke(0xCF00 + b['flag'], (cur & 0xF0) | b['lo'])
        got = warp(r.d, m, verbose=False)
        r.frame += 300
    r.events.append('warped to %03x (asked %03x) from %s; boss records %s' % (got, m, start, recs))
    r.names(); r.heal(True)
    return r


class AnyBoss(Fighter):
    """Fighter on the bosses (kinds 87-127, their minions too), never giving up on one."""

    def __init__(self, r, **kw):
        kw.setdefault('reach', (40, 34))
        kw.setdefault('swing', 16)
        kw.setdefault('near', 400)
        super().__init__(r, target=lambda f: 87 <= f['sp'] <= 127, **kw)

    def __call__(self, i):
        self.skip.clear()
        self.aim = None
        return super().__call__(i)


BOSS_HP = 100                            # the Mantis Ant's HP (of 150) as the take starts, so the fight ends in it


@take('boss', '4 BOSS')
def t_boss():
    """The Mantis Ant fought by the party from the Elinee's Castle save, warped into the pit. Its HP set to BOSS_HP as
    the take starts (the probe: that party takes 30, 2, 71 and 12 in the first 7.5 s, so from 150 the fight would not
    end in 8 s). The game held while the page builds MAP, so the box pops and fills as the take starts."""
    r = pit_rig(TAKES['boss'][0], BOSS_FROM)
    with r.lock:
        for k in range(3, 15):
            b = 0xE000 + 0x200 * k
            if r.d.u8(b + 0x180) == MANTIS and r.d.u16(b + 0x184):
                r.d.poke(b + 0x182, BOSS_HP & 255, BOSS_HP >> 8)
                r.events.append('boss k %d HP %d/%d set to %d' % (k, r.d.u16(b + 0x182), r.d.u16(b + 0x184), BOSS_HP))
    settle(r, 30)
    bot = BossFighter(r, MANTIS, walk=('',), every=30)

    def fn(i):
        if i % 15 == 0:
            r.events.append('boss at %d: %s' % (i, foes(r)))
        return bot(i)
    shoot(r, fn)


@take('link', '5 LINK PANEL')
def t_link():
    group_take('link')


# ------------------------------------------------------------------ the GIF
def make_gif():
    segs = [os.path.join(R.WORK, TAKES[k][0].replace(' ', '_'), 'seg.mkv') for k in ORDER]
    miss = [s for s in segs if not os.path.exists(s)]
    if miss:
        raise RuntimeError('takes not filmed: %s' % miss)
    lst = os.path.join(R.WORK, 'concat.txt')
    open(lst, 'w').write(''.join("file '%s'\n" % s for s in segs))
    allm = os.path.join(R.WORK, 'all.mkv')
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', allm])
    dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', allm]))
    print('the takes together: %.2f s' % dur, flush=True)
    pal, gif = os.path.join(R.WORK, 'pal.png'), os.path.join(R.WORK, 'all.gif')
    sc = 'scale=%d:-2:flags=area' % GIF_W
    best = None
    for fps, cols in TRIES:
        subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', allm, '-vf',
                               'fps=%d,%s,palettegen=stats_mode=full:max_colors=%d' % (fps, sc, cols), pal])
        subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', allm, '-i', pal, '-lavfi',
                               '[0:v]fps=%d,%s[x];[x][1:v]paletteuse=dither=none:diff_mode=rectangle' % (fps, sc), '-loop', '0', gif])
        size = os.path.getsize(gif)
        print('    GIF at %d fps, %d colours: %.1f MB' % (fps, cols, size / 1048576.0), flush=True)
        best = (fps, cols, size)
        if size <= R5.MAX_BYTES:
            break
    gs = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', gif]))
    os.makedirs(OUT, exist_ok=True)
    shutil.copy(gif, os.path.join(OUT, GIF_NAME + '.gif'))
    print('%s.gif: %.2f s, %d fps, %d colours, %.1f MB%s' % (GIF_NAME, gs, best[0], best[1], best[2] / 1048576.0,
                                                             '' if best[2] <= R5.MAX_BYTES else ' (OVER the limit)'), flush=True)
    json.dump({'takes': ORDER, 'seconds': dur, 'gif_seconds': gs, 'fps': best[0], 'colours': best[1], 'bytes': best[2]},
              open(os.path.join(R.WORK, 'gif.json'), 'w'), indent=1)


# ------------------------------------------------------------------ probes
def probe(what):
    if what in ('group', 'all'):
        for walk in (('R', 'D'), ('L', 'D'), ('',)):
            r = group_rig('probe_group', 'always')
            bot = Fighter(r, walk=walk, every=30)
            for i in range(270):
                r.step(bot(i))
                if i % 15 == 0:
                    print('PROBE group %s %3d: %s' % ('/'.join(walk) or '-', i, foes(r)), flush=True)
            r.close()
    if what in ('boss', 'all'):
        for start in ('op_pit_10-6', '2_Gaias_Navel_s3', '4_Elinees_castle_s3', '6_Water_Palace_s3', '8_Matango_s1'):
            try:
                r = pit_rig('probe', start)
            except Exception as e:  # noqa: BLE001
                print('PROBE boss %s: %s' % (start, e), flush=True)
                continue
            bot = BossFighter(r, MANTIS, walk=('',), every=30)
            for i in range(300):
                r.step(bot(i))
                if i % 15 == 0:
                    print('PROBE boss %-20s %3d: %s' % (start, i, foes(r)), flush=True)
            r.close()
    if what in ('boss2', 'all'):
        for m in (0x122, 0x0A6):
            for start in ('4_Elinees_castle_s3', '6_Water_Palace_s3', '8_Matango_s1'):
                try:
                    r = boss_rig('probe_boss2', start, m)
                except Exception as e:  # noqa: BLE001
                    print('PROBE boss2 %03x %s: %s' % (m, start, e), flush=True)
                    continue
                bot = AnyBoss(r, walk=('',), every=30)
                for i in range(360):
                    r.step(bot(i))
                    if i % 15 == 0:
                        print('PROBE boss2 %03x %-20s %3d: map %03x %s' % (m, start, i, r.u16(0xDC), foes(r)), flush=True)
                r.close()


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['probe']:
        probe(a[1] if len(a) > 1 else 'all')
        sys.exit(0)
    keys = a or ORDER + ['gif']
    for k in keys:
        t0 = time.time()
        if k == 'gif':
            make_gif()
            continue
        name, fn = TAKES[k]
        print('=== %s' % name, flush=True)
        try:
            fn()
        except Exception as e:                        # noqa: BLE001
            import traceback
            traceback.print_exc()
            print('%s FAILED: %s' % (name, e), flush=True)
        print('%s took %.0f s' % (name, time.time() - t0), flush=True)
