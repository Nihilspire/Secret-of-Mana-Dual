#!/usr/bin/env python3
"""reel4.py - the fourth sizzle reel (Dual 0.22 / Link 0.19): GIFs again, the AI grid and the screen settings, in places
none of the first three reels used.
    python3 tests/sizzle/reel4.py KEY [KEY ...]      (from som-dual; KEY a key of CLIPS, or all)

The rig is reel3.py's Rig3 (0.22, the pause menu's LINK SCREEN over the game) written as reel2.py writes GIFs (800 x 896,
15 fps, one palette a clip), with the rest of DualLayout.compute:
  - SPLIT SIDE BY SIDE / TOP AND BOTTOM: the top screen's window in halves, HINGE GAP dp between them (density 2.31);
  - SWAP SCREENS: the game's and the page's panes exchanged where both are in one window (split, side panel). With the
    side panel that puts the page in the 1280 px side and the game in the 640 px one, as compute() does.
SPLIT with SECOND DISPLAY on isn't modelled (the page stays on the second display and the split's other half is empty):
the clips turn SECOND DISPLAY off first. Everything filmed is game art: it stays on this PC (..\\..\\..\\Renders)."""
import json, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rig as R  # noqa: E402
import reel2 as R2  # noqa: E402
import reel3 as R3  # noqa: E402   (0.22's strings, Host.showLink)
from rig import Rig, _near, TW, TH, BW, BH, M, LX, LY, W  # noqa: E402
from clips import ev, Fighter, lead_of  # noqa: E402
from reel2 import Rig2, VIEW, PANEL_W, ARROW_W, ARROW_H, arrow_img, jround, tab_any, pads, ai_open, ai_cell, ai_close  # noqa: E402
from reel3 import Rig3, OVERLAY_VIEW, preset_ai, ai_switch, tab_low, to_settings, backs  # noqa: E402
from warp import warp  # noqa: E402

OUT4 = os.path.join(R.PROJ, 'Renders', 'Sizzle reel 4 GIFs 2026-12-03')
SHEETS4 = os.path.join(R.PROJ, 'Renders', 'sizzle-4 sheets')
R.WORK = os.path.join(W, 'sizzle4')
R2.OUT2, R2.SHEETS2 = OUT4, SHEETS4               # Rig2.end writes the GIF and its sheet there
SECONDS = 12.0
D = TW / 832.0                                    # the top screen's density (1920 px = 832 dp)


class Rig4(Rig3):
    def __init__(self, name, state=None, mode='second', settings=None, **kw):
        super().__init__(name, state=state, mode=mode, settings=settings, **kw)
        self.bg = R2.flat_backdrop(self.mode)        # a GIF again: reel 2's flat backdrop (a gradient bands)

    # -------------------------------------------------------------- DualLayout.compute
    def _apply(self, k):
        if k not in ('layout', 'useExternal', 'side', 'split', 'swap', 'gap'):
            return super()._apply(k)
        s = self.settings
        sp = s.get('split', 'auto')
        m = ('panel' if s.get('layout') == 'single' else 'split_' + sp if sp in ('lr', 'tb')
             else 'second' if s.get('useExternal', True) else 'side' if s.get('side') else 'single')
        if m.startswith('split') and s.get('useExternal', True):
            self.events.append('SPLIT WITH SECOND DISPLAY ON at film %d: not modelled' % self.film)
        if m != self.mode:
            self.events.append('layout %s -> %s at film %d' % (self.mode, m, self.film))
            self.mode = m
            self.panel_open, self.panelT, self.panel_anim = False, 0.0, None
        else:
            self.events.append('screens %s=%s at film %d' % (k, s.get(k), self.film))
        self.view_due = True                          # on the main thread at the next step (swap and gap move panes too)

    def panes(self):
        """(game rectangle, page rectangle or None) on the top screen, as DualLayout.compute places them."""
        s, m = self.settings, self.mode
        g, k = (0, 0, TW, TH), None
        if m == 'side':
            g, k = (0, 0, 1280, TH), (1280, 0, TW, TH)
        elif m in ('split_lr', 'split_tb'):
            gap = jround(int(s.get('gap', 0) or 0) * D)
            if m == 'split_lr':
                g, k = (0, 0, (TW - gap) // 2, TH), ((TW + gap) // 2, 0, TW, TH)
            else:
                g, k = (0, 0, TW, (TH - gap) // 2), (0, (TH + gap) // 2, TW, TH)
        if k and s.get('swap'):
            g, k = k, g
        return g, k

    def _view(self):
        g, k = self.panes()
        if self.overlay_shown():
            w, h = OVERLAY_VIEW
        elif k:
            w, h = int(round((k[2] - k[0]) / D)), int(round((k[3] - k[1]) / D))
        else:
            w, h = VIEW[self.mode]
        self.link.set_viewport_size({'width': w, 'height': h})
        self.events.append('page %dx%d (%s) at film %d' % (w, h, self.mode, self.film))

    def screen_of(self, cx, cy):
        g, k = self.panes()
        if k and not self.overlay_shown():
            vw, vh = self.link.viewport_size['width'], self.link.viewport_size['height']
            return 'top', k[0] + cx * (k[2] - k[0]) / vw, k[1] + cy * (k[3] - k[1]) / vh
        return super().screen_of(cx, cy)

    def _answer(self, p, q):
        if p == '/menuinfo':
            how = {'second': 'external', 'panel': 'panel', 'side': 'side', 'single': 'single', 'split_lr': 'split',
                   'split_tb': 'split'}[self.mode]
            return json.dumps({'version': '0.22', 'mode': self.menu_mode,
                               'rom': {'present': True, 'ok': True, 'crc': 'd0176b24', 'name': 'Secret of Mana (USA).sfc'},
                               'auto': True, 'settings': self.settings, 'devUsed': False,
                               'screens': {'how': how, 'split': {'split_lr': 1, 'split_tb': 2}.get(self.mode, 0),
                                           'external': self.mode == 'second'},
                               # MainActivity.linkVisibleSomewhere
                               'linkShown': self.mode in ('second', 'side', 'split_lr', 'split_tb') or self.panel_open or self.overlay,
                               'slots': json.loads(Rig._answer(self, '/slots', {}))})
        return super()._answer(p, q)

    def _compose(self):
        self._panel_tick()
        f = self.bg.copy()
        top = np.zeros((TH, TW, 3), np.uint8)
        if self.menu_open and self.menu:
            mc = self._canvas(self.menu)
            top[:] = mc[_near(TH, mc.shape[0])][:, _near(TW, mc.shape[1])]
        elif self.overlay_shown():
            top[:] = self._page(TW, TH)
        else:
            g, k = self.panes()
            gw, gh = g[2] - g[0], g[3] - g[1]
            if self.started:
                d = self._game_into(top, g[0], g[1], gw, gh)
                self._osd(top, g[0], gw, g[1] + d[1])
            if k:
                top[k[1]:k[3], k[0]:k[2]] = self._page(k[2] - k[0], k[3] - k[1])
            if self.mode == 'panel' and self.started:
                x0 = jround(TW - PANEL_W * self.panelT)
                if x0 < TW:
                    top[:, x0:] = self._page(PANEL_W, TH)[:, :TW - x0]
                a, alpha = arrow_img(self.panelT)
                ax, ay = jround(TW - ARROW_W - PANEL_W * self.panelT), (TH - ARROW_H) // 2
                x0, x1 = max(ax, 0), min(ax + ARROW_W, TW)
                reg = top[ay:ay + ARROW_H, x0:x1].astype(np.float32)
                src = a[:, x0 - ax:x1 - ax]
                kk = (src[..., 3:4] / 255.0) * alpha
                top[ay:ay + ARROW_H, x0:x1] = (reg * (1 - kk) + src[..., :3] * kk).astype(np.uint8)
        top = self._discs(top, 'top')
        f[M:M + TH, M:M + TW] = top
        if self.mode == 'second':
            f[LY:LY + BH, LX:LX + BW] = self._discs(self._page(BW, BH), 'low')
        else:
            f[LY:LY + BH, LX:LX + BW] = 0
        if self.rec_n in self.sheet_at:
            from PIL import Image
            Image.fromarray(f).resize((R.FW // 4, R.FH // 4), Image.BILINEAR).save(os.path.join(self.dir, 'sheet_%04d.png' % self.rec_n))
        self.proc.stdin.write(f.tobytes())

    # -------------------------------------------------------------- the clip as a GIF (reel2.py's)
    def rec(self, seconds=SECONDS, sheet=12):
        Rig2.rec(self, seconds, sheet)

    def end(self):
        got = Rig2.end(self)
        for e in self.events:
            if e.startswith(('showLink', 'overlay', 'layout', 'screens', 'aiset', 'preset', 'SPLIT')):
                print('   ', e, flush=True)
        return got


# ------------------------------------------------------------------ helpers
def film(r, fn, seconds=SECONDS):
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


def warped4(name, m, prefs=None, **kw):
    """A Rig4 in map m, warped from 16_Mana_Fortress_s1 (the whole party, high levels)."""
    r = Rig4(name, state='16_Mana_Fortress_s1', prefs=prefs, **kw)
    r.warm(45)
    with r.lock:
        got = warp(r.d, m, verbose=False)
        r.frame += 300
    r.events.append('warped to %03x (asked %03x)' % (got, m))
    r.names()
    r.heal(True)
    return r


ALONE = {'useExternal': False}                    # SECOND DISPLAY off: the game alone on the top screen
SQUARE = ('R', 'D', 'L', 'U')                     # a town walk, 0.8 s a side (the map watch says if it leaves)


def screens(t, link_row=False):
    """The pause menu at t to SETTINGS, SCREENS: (presses, time of the last)."""
    seq, t = to_settings(t, link_row)
    return seq + [(t + 0.4, 'down'), (t + 0.7, 'ok')], t + 0.7


# ================================================================== the clips
CLIPS = {}


def clip(key, name):
    def deco(fn):
        CLIPS[key] = (name, fn)
        return fn
    return deco


@clip('test', '00 Rig4 test')
def c_test():
    r = warped4('00 Rig4 test', 0x19f, prefs={'tab': 'party'}, mode='single', settings={'side': True})
    r.want_menu()
    r.warm(30)
    r.rec(6)
    ev(r, 0.5, lambda r: ai_open(r, 1))
    ev(r, 1.5, lambda r: ai_cell(r, 15))
    ev(r, 2.5, ai_close)
    seq, t = screens(3.0)
    pads(r, seq + [(t + 0.4, 'down'), (t + 0.6, 'right'), (t + 0.8, 'right')] + backs(t + 1.2))
    film(r, lambda i: '', 6)


# ------------------------------------------------------------------ the AI grid
@clip('ai_side', '01 AI grid in the Link side panel in the Grand Palace stained glass room')
def c_ai_side():
    name = CLIPS['ai_side'][0]
    r = warped4(name, 0x19f, prefs={'tab': 'party'}, mode='single', settings={'side': True})
    preset_ai(r, 1, 15)                                   # Guard / Keep Away first
    bot = Fighter(r, walk=('',), every=40)
    for i in range(40):
        r.step(bot(i))
    r.rec()
    ai_switch(r, 1, 0, 2.0)                               # Attack / Approach
    film(r, lambda i: bot(40 + i))


@clip('ai_over', '02 AI grid on the Link screen over the game in the Sunken Continent lost city')
def c_ai_over():
    # the first run was in the Haunted Forest's second room: WIDESCREEN showed one column of tiles repeated past the
    # forest's right edge, and the one monster was gone by the time the page went away
    name = CLIPS['ai_over'][0]
    r = warped4(name, 0x02b, prefs={'tab': 'party'}, mode='single')
    r.want_menu()
    preset_ai(r, 2, 15)
    bot = Fighter(r, walk=('',), every=40)
    for i in range(30):
        r.step(bot(i))
    r.rec()
    pads(r, [(1.0, 'menu'), (1.4, 'down'), (1.7, 'down'), (2.2, 'ok')])            # LINK SCREEN
    ai_switch(r, 2, 0, 3.4)                               # Popoi: Attack / Approach
    ev(r, 7.2, lambda r: r.overlay_off())                 # MENU
    film(r, lambda i: bot(30 + i))


@clip('ai_both', '03 AI grid sets both allies in the Grand Palace brazier hall')
def c_ai_both():
    # the first run was in Undine's Cave's entryway: its two fish were gone in a second and the room is mostly black
    name = CLIPS['ai_both'][0]
    r = warped4(name, 0x19e, prefs={'tab': 'party'})
    preset_ai(r, 1, 15)
    preset_ai(r, 2, 0)
    # only monsters no lower than where the party came in (the hall's bottom door): the second run's leader chased a
    # Gremlin down through that door and out into the entryway (map 19c) 9 s in
    y0 = lead_of(r.game())['y']
    bot = Fighter(r, walk=('',), every=40, target=lambda f: f['y'] <= y0)
    for i in range(40):
        r.step(bot(i))
    r.rec(12.5)
    ai_switch(r, 1, 5, 1.2)                               # Primm: the middle
    ai_switch(r, 2, 15, 5.6)                              # Popoi: Guard / Keep Away
    film(r, lambda i: bot(40 + i), 12.5)


# ------------------------------------------------------------------ the screen settings
@clip('split_lr', '04 Split screen side by side in Todo Village')
def c_split_lr():
    name = CLIPS['split_lr'][0]
    r = warped4(name, 0x0e4, prefs={'tab': 'map'}, mode='single')
    r.want_menu()
    r.warm(30)
    bot = Fighter(r, walk=SQUARE, every=24)
    r.rec()
    seq, t = screens(1.2, link_row=True)
    pads(r, seq + [(t + 0.4, 'down'), (t + 0.9, 'right'), (t + 1.4, 'right')] + backs(t + 2.1))      # SPLIT: OFF, SIDE BY SIDE
    ev(r, 7.4, lambda r: tab_any(r, 'party'))
    ev(r, 9.6, lambda r: tab_any(r, 'map'))
    film(r, bot)


@clip('swap_gap', '05 Swap screens and a hinge gap in the split in Northtown')
def c_swap_gap():
    name = CLIPS['swap_gap'][0]
    r = warped4(name, 0x073, prefs={'tab': 'map'}, mode='single', settings={'split': 'lr'})
    r.want_menu()
    r.warm(30)
    bot = Fighter(r, walk=SQUARE, every=24)
    r.rec()
    seq, t = screens(1.2)
    pads(r, seq + [(t + 0.4, 'down'), (t + 0.7, 'down'), (t + 1.2, 'right'), (t + 1.7, 'right'),     # HINGE GAP 16, 26 DP
                   (t + 2.2, 'down'), (t + 2.7, 'ok')] + backs(t + 3.4))                            # SWAP SCREENS ON
    ev(r, 9.0, lambda r: tab_any(r, 'party'))
    film(r, bot)


@clip('split_tb', '06 Split screen top and bottom in Moogle Village')
def c_split_tb():
    name = CLIPS['split_tb'][0]
    r = warped4(name, 0x03b, prefs={'tab': 'map'}, mode='single')
    r.want_menu()
    r.warm(30)
    bot = Fighter(r, walk=SQUARE, every=24)
    r.rec()
    seq, t = screens(1.2, link_row=True)
    pads(r, seq + [(t + 0.4, 'down'), (t + 0.8, 'right'), (t + 1.2, 'right'), (t + 1.6, 'right')] + backs(t + 2.3))   # TOP AND BOTTOM
    ev(r, 7.6, lambda r: tab_any(r, 'party'))
    ev(r, 9.8, lambda r: tab_any(r, 'map'))
    film(r, bot)


@clip('integer', '07 Integer scale on the widescreen picture on the Sandship deck')
def c_integer():
    name = CLIPS['integer'][0]
    r = warped4(name, 0x063, prefs={'tab': 'map'})
    r.want_menu()
    r.warm(30)
    bot = Fighter(r, walk=SQUARE, every=24)
    r.rec()
    seq, t = to_settings(2.0)
    pads(r, seq + [(t + 0.4, 'ok'), (t + 0.8, 'down'), (t + 1.1, 'down'), (t + 1.7, 'ok')] + backs(t + 2.5))   # INTEGER SCALE ON
    film(r, bot)


@clip('side_swap', '08 Swap screens with the Link side panel on the Sunken Continent')
def c_side_swap():
    name = CLIPS['side_swap'][0]
    r = warped4(name, 0x0c3, prefs={'tab': 'map'}, mode='single', settings={'side': True})
    r.want_menu()
    r.warm(30)
    bot = Fighter(r, walk=SQUARE, every=24)
    r.rec()
    seq, t = screens(1.2)
    pads(r, seq + [(t + 0.4, 'down'), (t + 0.7, 'down'), (t + 1.3, 'ok')] + backs(t + 2.0))   # SWAP SCREENS ON
    ev(r, 7.0, lambda r: tab_any(r, 'party'))
    ev(r, 9.4, lambda r: tab_any(r, 'gear'))
    film(r, bot)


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
