#!/usr/bin/env python3
"""reel3.py - the third sizzle reel (Dual 0.22 / Link 0.19): MP4s of 20 s, the AI grid and the screen settings, in places
the first two reels didn't use.
    python3 tests/sizzle/reel3.py KEY [KEY ...]      (from som-dual; KEY a key of CLIPS, or all)

The rig is reel2.py's Rig2 (the 0.21 bridge, MISS over the game, the screen settings as the app applies them, the
ONE SCREEN panel, the side panel), filmed as rig.py films: 2000 x 2240 at 30 fps, H.264 CRF 18. What it adds:
  - the 0.22 version strings;
  - the pause menu's LINK SCREEN (menu.js shows the row while the Link page is on no screen): Host.showLink(true) as
    MainActivity.MenuBridge.showLink answers it, the page over the whole top screen (DualLayout's linkMode 2, 832 x 468
    CSS), the game running under it; MENU takes it away (MainActivity.dispatchKeyEvent). In the ONE SCREEN layout the
    row opens the panel instead.
Everything filmed is game art: it stays on this PC (..\\..\\..\\Renders)."""
import json, os, sys, time
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rig as R  # noqa: E402
import reel2 as R2  # noqa: E402   (patches R.NATIVE / R.HOST with the 0.21 bridge)
from rig import Rig, _near, TW, TH, BW, BH, M, LX, LY, FW, FH, W  # noqa: E402
from clips import ev, Fighter, TABX  # noqa: E402
from reel2 import Rig2, VIEW, PANEL_W, ARROW_W, ARROW_H, arrow_img, jround, tab_any, pads, ai_open, ai_cell, ai_close  # noqa: E402
from warp import warp  # noqa: E402

OUT3 = os.path.join(R.PROJ, 'Renders', 'Sizzle reel 3 MP4s 2026-12-03')
SHEETS3 = os.path.join(R.PROJ, 'Renders', 'sizzle-3 sheets')
R.WORK = os.path.join(W, 'sizzle3')
R.OUT, R.SHEETS = OUT3, SHEETS3                  # Rig.end writes the MP4 and its sheet there
SECONDS = 20.0
OVERLAY_VIEW = (832, 468)                         # the top screen's 1920 x 1080 at density 2.31

R.NATIVE = (R.NATIVE.replace("version: function(){ return '0.21'; }", "version: function(){ return '0.22'; }")
            .replace("version:'0.21'", "version:'0.22'"))
R.HOST = (R.HOST.replace("version: function(){ return '0.21'; }", "version: function(){ return '0.22'; }")
          .replace("showLink: function(){}", "showLink: function(on){ get('/showlink?on=' + (on ? 1 : 0)); }"))
assert "'0.22'" in R.NATIVE and '/showlink' in R.HOST


class Rig3(Rig2):
    PATHS = Rig2.PATHS + ('/showlink',)

    def __init__(self, name, state=None, mode='second', settings=None, **kw):
        self.overlay = False
        super().__init__(name, state=state, mode=mode, settings=settings, **kw)
        self.bg = R.backdrop()                            # an MP4 again: the first reel's backdrop, not the GIFs' flat one

    def _answer(self, p, q):
        if p == '/showlink':
            on = q.get('on') == '1'
            if self.mode == 'panel':
                self.panel(on)
            else:
                self.overlay = on
                self.view_due = True
            if on:
                self.menu_open = False
                self._status_dirty = True
            self.events.append('showLink %s (%s) at film %d' % (on, self.mode, self.film))
            return ''
        r = super()._answer(p, q)
        if p == '/menuinfo':
            j = json.loads(r)
            j['version'] = '0.22'
            j['linkShown'] = j['linkShown'] or self.overlay
            r = json.dumps(j)
        return r

    def _view(self):
        w, h = OVERLAY_VIEW if self.overlay_shown() else VIEW[self.mode]
        self.link.set_viewport_size({'width': w, 'height': h})
        self.events.append('page %dx%d (overlay %s) at film %d' % (w, h, self.overlay_shown(), self.film))

    def overlay_shown(self):
        """DualLayout.compute: linkMode 2 only where the page has no pane of its own and no second display."""
        return self.overlay and self.mode == 'single'

    def overlay_off(self):
        """MENU (or BACK) on the controller while the page is over the game: MainActivity takes it away."""
        self.overlay = False
        self.view_due = True
        self.events.append('overlay off (MENU) at film %d' % self.film)

    def screen_of(self, cx, cy):
        if self.overlay_shown():
            vw, vh = OVERLAY_VIEW
            return 'top', cx * TW / vw, cy * TH / vh
        return super().screen_of(cx, cy)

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
            gw = 1280 if self.mode == 'side' else TW
            if self.started:
                d = self._game_into(top, 0, 0, gw, TH)
                self._osd(top, 0, gw, d[1])
            if self.mode == 'side':
                top[:, 1280:] = self._page(640, TH)
            if self.mode == 'panel' and self.started:
                x0 = jround(TW - PANEL_W * self.panelT)
                if x0 < TW:
                    top[:, x0:] = self._page(PANEL_W, TH)[:, :TW - x0]
                a, alpha = arrow_img(self.panelT)
                ax, ay = jround(TW - ARROW_W - PANEL_W * self.panelT), (TH - ARROW_H) // 2
                x0, x1 = max(ax, 0), min(ax + ARROW_W, TW)
                reg = top[ay:ay + ARROW_H, x0:x1].astype(np.float32)
                src = a[:, x0 - ax:x1 - ax]
                k = (src[..., 3:4] / 255.0) * alpha
                top[ay:ay + ARROW_H, x0:x1] = (reg * (1 - k) + src[..., :3] * k).astype(np.uint8)
        top = self._discs(top, 'top')
        f[M:M + TH, M:M + TW] = top
        if self.mode == 'second':
            f[LY:LY + BH, LX:LX + BW] = self._discs(self._page(BW, BH), 'low')
        else:
            f[LY:LY + BH, LX:LX + BW] = 0
        if self.rec_n in self.sheet_at:
            Image.fromarray(f).resize((FW // 4, FH // 4), Image.BILINEAR).save(os.path.join(self.dir, 'sheet_%04d.png' % self.rec_n))
        self.proc.stdin.write(f.tobytes())

    # -------------------------------------------------------------- the clip as an MP4 (rig.py's), with reel 2's checks
    def rec(self, seconds=SECONDS, sheet=16):
        Rig.rec(self, seconds, sheet)
        self.map_at, self.map_changes = None, 0

    def end(self):
        got = Rig.end(self)
        print('    top MISS frames %d, map changes %d' % (self.top_misses, self.map_changes), flush=True)
        for e in self.events:
            if e.startswith(('MAP CHANGED', 'server ', 'no AI', 'showLink', 'overlay', 'layout', 'aiset', 'preset')):
                print('   ', e, flush=True)
        os.remove(self.tmp)
        return got


# ------------------------------------------------------------------ helpers (reel2.py's, for Rig3)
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


def warped3(name, m, prefs=None, **kw):
    """A Rig3 in map m, warped from 16_Mana_Fortress_s1 (the whole party, high levels)."""
    r = Rig3(name, state='16_Mana_Fortress_s1', prefs=prefs, **kw)
    r.warm(45)
    with r.lock:
        got = warp(r.d, m, verbose=False)
        r.frame += 300
    r.events.append('warped to %03x (asked %03x)' % (got, m))
    r.names()
    r.heal(True)
    return r


def preset_ai(r, k, cell):
    with r.lock:
        got = r.d.cmd('aiset %d %d' % (k, cell), True)
    r.warm(10)
    r.events.append('preset aiset %d %d -> %s, $CC7A+k %d' % (k, cell, got, r.u8(0xCC7A + k)))


def ai_switch(r, k, cell, t, pick=1.2, close=2.6):
    """The hero's chip at t s, the cell pick s later, a tap off the grid close s after t."""
    ev(r, t, lambda r: ai_open(r, k))
    ev(r, t + pick, lambda r: ai_cell(r, cell))
    ev(r, t + close, ai_close)


def tab_low(r, which, s):
    ev(r, s, lambda r: r.tap(TABX[which], 212) if r.mode == 'second' else tab_any(r, which))


def to_settings(t, link_row=False):
    """The pause menu from the game at t, down to SETTINGS and into it (LINK SCREEN is one more row while the page is on
    no screen)."""
    seq = [(t, 'menu'), (t + 0.4, 'down'), (t + 0.7, 'down')]
    t += 0.7
    if link_row:
        seq.append((t + 0.3, 'down'))
        t += 0.3
    seq.append((t + 0.3, 'ok'))
    return seq, t + 0.3


def backs(t):
    return [(t, 'back'), (t + 0.25, 'back'), (t + 0.5, 'back')]


# ================================================================== the clips
CLIPS = {}


def clip(key, name):
    def deco(fn):
        CLIPS[key] = (name, fn)
        return fn
    return deco


@clip('test', '00 Rig3 test')
def c_test():
    r = warped3('00 Rig3 test', 0x03f, prefs={'tab': 'map'}, mode='single')
    r.want_menu()
    r.warm(30)
    r.rec(5)
    pads(r, [(0.5, 'menu'), (0.9, 'down'), (1.2, 'down'), (1.6, 'ok')])
    ev(r, 3.5, lambda r: r.overlay_off())
    film(r, lambda i: '', 5)


# ------------------------------------------------------------------ the AI grid
@clip('ai_moon', '01 AI grid switches Primm twice in the Moon Palace')
def c_ai_moon():
    name = CLIPS['ai_moon'][0]
    r = warped3(name, 0x030, prefs={'tab': 'party'})
    preset_ai(r, 1, 15)                                   # Guard / Keep Away first: she hangs back
    bot = Fighter(r, walk=('',), every=40)                # no walk: warp.py leaves the party at a door
    for i in range(40):
        r.step(bot(i))
    r.rec()
    ai_switch(r, 1, 0, 2.0)                               # Attack / Approach: in close
    ai_switch(r, 1, 10, 11.0)                             # the middle of the grid
    film(r, lambda i: bot(40 + i))


@clip('ai_both', '02 AI grid sets both allies on the Mana Fortress 1st floor')
def c_ai_both():
    name = CLIPS['ai_both'][0]
    r = warped3(name, 0x0f8, prefs={'tab': 'party'})
    preset_ai(r, 1, 0)
    preset_ai(r, 2, 15)
    bot = Fighter(r, walk=('',), every=40)
    for i in range(40):
        r.step(bot(i))
    r.rec()
    ai_switch(r, 1, 12, 1.5)                              # Primm: Attack / Keep Away
    ai_switch(r, 2, 3, 6.5)                               # Popoi: Guard / Approach
    film(r, lambda i: bot(40 + i))


@clip('ai_panel', '03 AI grid in the one screen panel on the Mana Fortress 2nd floor')
def c_ai_panel():
    # the Mana Fortress's 2nd floor: three wolves in the room from the start, and a map wide enough for WIDESCREEN. The
    # first runs had small rooms (the Imperial Palace's 2nd floor, Gaia's Navel's entryway, both 640 wide: black past
    # the map's edge) and their one monster dead or out of reach in the first seconds
    name = CLIPS['ai_panel'][0]
    r = warped3(name, 0x0f9, prefs={'tab': 'party'}, mode='panel')
    preset_ai(r, 1, 0)
    preset_ai(r, 2, 15)
    bot = Fighter(r, walk=('',), every=40, near=200)
    for i in range(40):
        r.step(bot(i))
    r.rec()
    ev(r, 1.5, lambda r: r.tap_arrow())                   # the panel in
    ai_switch(r, 2, 4, 3.0)                               # Popoi
    ev(r, 6.8, lambda r: r.tap_arrow())                   # out: the fight
    ev(r, 12.0, lambda r: r.tap_arrow())
    ai_switch(r, 1, 9, 13.4)                              # Primm
    ev(r, 17.4, lambda r: r.tap_arrow())
    film(r, lambda i: bot(40 + i))


# ------------------------------------------------------------------ the screen settings
@clip('wide', '04 Widescreen off and back on in Gold City')
def c_wide():
    name = CLIPS['wide'][0]
    r = warped3(name, 0x071, prefs={'tab': 'map'})
    r.want_menu()
    r.warm(30)
    bot = Fighter(r, walk=('R', 'D', 'L', 'U'), every=24)
    r.rec()
    seq, t = to_settings(2.0)
    pads(r, seq + [(t + 0.4, 'ok'), (t + 1.0, 'ok')] + backs(t + 1.8))            # DISPLAY, WIDESCREEN OFF
    seq, t = to_settings(11.5)
    pads(r, seq + [(t + 0.4, 'ok'), (t + 1.0, 'ok')] + backs(t + 1.8))            # WIDESCREEN ON
    film(r, bot)


@clip('original', '05 Original picture TV 4x3 and integer scale in Pandora')
def c_original():
    name = CLIPS['original'][0]
    r = warped3(name, 0x090, prefs={'tab': 'map'})
    r.want_menu()
    r.warm(30)

    def bot(i):
        # down into the town from the forest's gate, then side to side: the first run's loop went back up through the
        # gate into the forest (map 010) and out again
        return 'D' if i < 48 else 'R' if (i // 24) % 2 else 'L'
    r.rec()
    seq, t = to_settings(1.5)
    pads(r, seq + [(t + 0.4, 'ok'), (t + 1.0, 'ok'), (t + 1.6, 'down'), (t + 2.2, 'right')] + backs(t + 3.0))   # WIDE OFF, TV 4:3
    seq, t = to_settings(10.5)
    pads(r, seq + [(t + 0.4, 'ok'), (t + 0.9, 'down'), (t + 1.3, 'down'), (t + 1.9, 'ok')] + backs(t + 2.7))     # INTEGER SCALE ON
    film(r, bot)


@clip('one', '06 One screen and back to two screens at the Imperial Castle')
def c_one():
    name = CLIPS['one'][0]
    r = warped3(name, 0x052, prefs={'tab': 'map'})
    r.want_menu()
    r.warm(30)
    bot = Fighter(r, walk=('',), every=40)
    r.rec()
    seq, t = to_settings(1.4)
    pads(r, seq + [(t + 0.4, 'down'), (t + 0.7, 'ok'), (t + 1.3, 'ok')] + backs(t + 1.9))      # SCREENS, LAYOUT ONE SCREEN
    ev(r, 6.0, lambda r: r.tap_arrow())
    ev(r, 7.6, lambda r: tab_any(r, 'party'))
    ev(r, 9.2, lambda r: r.tap_arrow())
    seq, t = to_settings(11.0, link_row=True)
    pads(r, seq + [(t + 0.4, 'down'), (t + 0.7, 'ok'), (t + 1.3, 'ok')] + backs(t + 1.9))      # LAYOUT SECOND SCREEN
    tab_low(r, 'map', 17.0)
    film(r, bot)


@clip('overlay', '07 Second display off and the Link screen from the pause menu in Mandala')
def c_overlay():
    name = CLIPS['overlay'][0]
    r = warped3(name, 0x03f, prefs={'tab': 'map'})
    r.want_menu()
    r.warm(30)
    bot = Fighter(r, walk=('R', 'D', 'L', 'U'), every=24)
    r.rec()
    seq, t = to_settings(1.5)
    pads(r, seq + [(t + 0.4, 'down'), (t + 0.7, 'ok'), (t + 1.1, 'down'), (t + 1.35, 'down'), (t + 1.6, 'down'), (t + 1.85, 'down'),
                   (t + 2.4, 'ok')] + backs(t + 3.1))                                         # SCREENS, SECOND DISPLAY OFF
    pads(r, [(8.6, 'menu'), (9.0, 'down'), (9.3, 'down'), (9.8, 'ok')])                    # LINK SCREEN
    ev(r, 11.4, lambda r: tab_any(r, 'party'))
    ev(r, 13.0, lambda r: tab_any(r, 'gear'))
    ev(r, 14.6, lambda r: tab_any(r, 'map'))
    ev(r, 16.4, lambda r: r.overlay_off())
    film(r, bot)


@clip('side', '08 Link side panel with the original 4x3 picture at Matango')
def c_side():
    name = CLIPS['side'][0]
    r = warped3(name, 0x0de, prefs={'tab': 'map'})
    r.want_menu()
    r.warm(30)
    bot = Fighter(r, walk=('',), every=40)
    r.rec()
    seq, t = to_settings(1.4)
    pads(r, seq + [(t + 0.4, 'down'), (t + 0.7, 'ok'), (t + 1.1, 'down'), (t + 1.35, 'down'), (t + 1.6, 'down'), (t + 1.85, 'down'),
                   (t + 2.4, 'ok'), (t + 3.0, 'up'), (t + 3.5, 'ok')] + backs(t + 4.2))        # SECOND DISPLAY OFF, LINK SIDE PANEL ON
    ev(r, 8.6, lambda r: tab_any(r, 'party'))
    seq, t = to_settings(11.0)
    pads(r, seq + [(t + 0.4, 'ok'), (t + 1.0, 'ok')] + backs(t + 1.8))                    # DISPLAY, WIDESCREEN OFF
    ev(r, 16.5, lambda r: tab_any(r, 'map'))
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
