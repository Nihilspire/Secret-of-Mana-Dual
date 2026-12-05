#!/usr/bin/env python3
"""reel2.py - the second sizzle reel (Dual 0.21 / Link 0.17): GIFs, one feature each, in places the first reel didn't use.
    python3 tests/sizzle/reel2.py KEY [KEY ...]      (from som-dual; KEY a key of CLIPS, or all)

The rig is rig.py's (lockstep, the app's own pages), with what the first reel left out:
  - the Dual 0.21 bridge: N.loads, N.misses (the core's misses), N.aiSet (a tap on the AI grid, made by the core);
  - MISS drawn over the game as GameView.drawMisses draws it (MainActivity.missPopups' places, RomGfx's letters, blue);
  - the screen settings as the app applies them (MainActivity.applyCoreOptions, DualLayout, GameView.layoutGame):
    WIDESCREEN (the core's dual_wide), SHAPE (square pixels, TV 4:3, stretch), INTEGER SCALE, LAYOUT ONE SCREEN (the
    game fills the top screen; PanelArrow on its right edge slides the Link page in, PanelGeom's 1440 x 1080, 260 ms
    decelerating), SECOND DISPLAY off, LINK SIDE PANEL (the game in 1280 x 1080, the page in 640 x 1080 beside it);
  - where the app shows nothing on the lower screen (ONE SCREEN, SECOND DISPLAY off) the rig leaves it black: on the Duo
    that screen shows whatever Android puts there;
  - taps on the page wherever the page is (lower screen, panel, side panel), and on the panel's arrow, as white discs;
  - the clip written as a GIF (15 fps, 800 x 896), through a lossless intermediate and one palette for the clip.
Everything filmed is game art: it stays on this PC (..\\..\\..\\Renders)."""
import json, math, os, shutil, subprocess, sys, time
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rig as R  # noqa: E402
from rig import Rig, GLYPHS, _near, TW, TH, BW, BH, M, LX, LY, FW, FH, HINGE, RIM, W, s16  # noqa: E402
from clips import ev, presses, Fighter, Walker, lead_of, TABX, hint_state  # noqa: E402
from warp import warp  # noqa: E402

OUT2 = os.path.join(R.PROJ, 'Renders', 'Sizzle reel 2 GIFs 2026-12-03')
SHEETS2 = os.path.join(R.PROJ, 'Renders', 'sizzle-2 sheets')
R.WORK = os.path.join(W, 'sizzle2')
GIF_W, GIF_FPS = 800, 15

# the Dual 0.21 bridge (MainActivity.LinkBridge): loads, misses, aiSet
R.NATIVE = (R.NATIVE.replace("version: function(){ return '0.19'; }", "version: function(){ return '0.21'; }")
            .replace("version:'0.19'", "version:'0.21'")
            .replace("    N.thumb = function(n){ return get('/thumb?n=' + n); };",
                     "    N.thumb = function(n){ return get('/thumb?n=' + n); };\n"
                     "    N.loads = function(){ return +get('/loads'); };\n"
                     "    N.misses = function(){ return window.__status ? get('/misses') : ''; };\n"
                     "    N.aiSet = function(k, c){ return get('/aiset?k=' + k + '&c=' + c) === '1'; };"))
R.HOST = R.HOST.replace("version: function(){ return '0.19'; }", "version: function(){ return '0.21'; }")
assert 'N.aiSet' in R.NATIVE

PANEL_W, ARROW_W, ARROW_H = 1440, 88, 149        # PanelGeom at 1920 x 1080: min(1080 * 4/3, 1920 * 3/4); 1080 * 26/320, * 44/320
VIEW = {'second': (640, 480), 'panel': (624, 468), 'side': (277, 468), 'single': (624, 468)}   # the page's CSS size (density 2.31 on top)
BLUE = np.array([0x88, 0xB8, 0xF8], np.uint16)     # RomGfx.blue, SHOW MISSES' letters
MISS_LIFE = 48


def jround(v):
    """Java's Math.round."""
    return int(math.floor(v + 0.5))


def layout_game(Wp, Hp, fw, fh, aspect, integer):
    """GameView.layoutGame: the picture's rectangle in a pane Wp x Hp."""
    if aspect == 'stretch':
        return 0, 0, Wp, Hp
    par = 8.0 / 7.0 if aspect == '4:3' else 1.0
    pw = (fw / 2.0 if fw >= 512 else fw) * par
    s = min(Wp / pw, Hp / float(fh))
    if integer and s >= 1:
        s = math.floor(s)
    gw, gh = pw * s, fh * s
    x, y = (Wp - gw) / 2.0, (Hp - gh) / 2.0
    return jround(x), jround(y), jround(x + gw), jround(y + gh)


def text_on(img, text, x, y, px, color):
    """RomGfx.text: each 9 x 13 glyph (letter and its shadow) drawn at round(9 px) x round(13 px), 8 px apart."""
    sw, sh = max(1, jround(9 * px)), max(1, jround(13 * px))
    H, Wd = img.shape[:2]
    for i, ch in enumerate(text):
        g = GLYPHS.get(ch)
        if g is None:
            continue
        gx, gy = jround(x + i * 8 * px), jround(y)
        big = g[_near(sh, 13)][:, _near(sw, 9)]
        x0, y0, x1, y1 = max(gx, 0), max(gy, 0), min(gx + sw, Wd), min(gy + sh, H)
        if x0 >= x1 or y0 >= y1:
            continue
        b = big[y0 - gy:y1 - gy, x0 - gx:x1 - gx]
        sub = img[y0:y1, x0:x1].astype(np.uint16)
        sh_ = b == 1
        sub[sh_] = sub[sh_] * 63 // 255
        sub[b == 2] = color
        img[y0:y1, x0:x1] = sub.astype(np.uint8)


def arrow_img(t):
    """PanelArrow: the black tab with its corners cut and the gold arrow in blocks (u = round(w / 13))."""
    w, h = ARROW_W, ARROW_H
    u = max(1, jround(w / 13.0))
    a = np.zeros((h, w, 4), np.uint8)
    a[0:h, u:w] = (0, 0, 0, 255)
    a[u:h - u, 0:u] = (0, 0, 0, 255)
    right = t > 0.5
    cx, cy = w / 2.0, h / 2.0
    for i in range(-4, 5):
        ln = 5 - abs(i)
        y = cy + (i - 0.5) * u
        x0 = cx - 2.5 * u if right else cx + 2.5 * u - ln * u
        a[jround(y):jround(y + u), jround(x0):jround(x0 + ln * u)] = (0xF8, 0xD0, 0x68, 255)
    alpha = 0.55 + 0.30 * t
    return a, alpha


class Rig2(Rig):
    # the bridge calls the server answers (reel3.py adds /showlink)
    PATHS = ('/mem', '/vram', '/io', '/slots', '/save', '/load', '/thumb', '/menuinfo', '/set', '/start', '/resume', '/menu',
             '/loads', '/misses', '/aiset')

    def __init__(self, name, state=None, mode='second', settings=None, **kw):
        self.mode = mode
        self.panelT, self.panel_open, self.panel_anim = 0.0, False, None
        self.loads_n = 0
        self.marks = []                   # (film frame, 'top' | 'low', x, y)
        self.finger2 = None
        self.mseq, self.mpx, self.mpy = {}, {}, {}
        self.aspect, self.integer = 'square', False
        self.top_misses = 0
        super().__init__(name, state=state, **kw)
        self.bg = flat_backdrop(mode)
        self.settings['layout'] = 'single' if mode == 'panel' else 'second'
        self.settings['useExternal'] = mode in ('second', 'panel')
        self.settings['side'] = mode == 'side'
        for k, v in (settings or {}).items():
            self.settings[k] = v
            self._apply(k)
        self._view()

    # -------------------------------------------------------------- the bridge's new calls, and the settings
    def _serve(self):
        import http.server, threading, urllib.parse, base64
        rig = self

        class H(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *a, **k):
                super().__init__(*a, directory=R.ASSETS, **k)

            def log_message(self, *a):
                pass

            def translate_path(self, path):
                p = urllib.parse.urlparse(path).path
                if p.startswith('/linkapp/'):
                    return os.path.join(R.LINKPAGE, urllib.parse.unquote(p[len('/linkapp/'):]))
                return super().translate_path(path)

            def reply(self, body):
                if isinstance(body, str):
                    body = body.encode()
                self.send_response(200); self.send_header('Content-Type', 'text/plain'); self.send_header('Content-Length', str(len(body)))
                self.end_headers(); self.wfile.write(body)

            def do_GET(self):
                u = urllib.parse.urlparse(self.path)
                q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
                p = u.path
                try:
                    if p == '/rom':
                        o, n = int(q['o']), int(q['n'])
                        return self.reply(base64.b64encode(R.ROM[o:o + n]) if o < len(R.ROM) else b'')
                    if p in rig.PATHS:
                        with rig.lock:
                            return self.reply(rig._answer(p, q))
                except Exception as e:                    # noqa: BLE001
                    rig.events.append('server %s: %s' % (p, e))
                    return self.reply(b'')
                return super().do_GET()

        self.http = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.port = self.http.server_address[1]

    def _answer(self, p, q):
        if p == '/loads':
            return str(self.loads_n)
        if p == '/misses':
            return ';'.join(self.d.cmd('misses 180', True).split()) if self.started else ''
        if p == '/aiset':
            got = self.d.cmd('aiset %d %d' % (int(q['k']), int(q['c'])), True).strip()
            self.events.append('aiset %s %s -> %s at film %d' % (q['k'], q['c'], got, self.film))
            return got
        if p == '/load':
            r = super()._answer(p, q)
            self.loads_n += 1
            return r
        if p == '/menuinfo':
            how = {'second': 'external', 'panel': 'panel', 'side': 'side', 'single': 'single'}[self.mode]
            return json.dumps({'version': '0.21', 'mode': self.menu_mode, 'rom': {'present': True, 'ok': True, 'crc': 'd0176b24', 'name': 'Secret of Mana (USA).sfc'},
                               'auto': True, 'settings': self.settings, 'devUsed': False,
                               'screens': {'how': how, 'split': 0, 'external': self.mode == 'second'},
                               'linkShown': self.mode in ('second', 'side') or self.panel_open, 'slots': json.loads(super()._answer('/slots', {}))})
        if p == '/set':
            r = super()._answer(p, q)
            self._apply(q.get('k', ''))
            return r
        return super()._answer(p, q)

    def _apply(self, k):
        """MainActivity's onSet: the core's options at once, the picture's shape, the layout (updatePresentation)."""
        s = self.settings
        if k == 'wide':
            self.d.opt('dual_wide', 'on' if s['wide'] else 'off')
        elif k == 'misses':
            self.d.opt('dual_misses', 'on' if s['misses'] else 'off')
        elif k == 'aspect':
            self.aspect = s['aspect']
            self.d.opt('bsnes_mode7_widescreen', '16:10' if self.aspect == '4:3' else '16:9')
        elif k == 'integer':
            self.integer = bool(s['integer'])
        elif k in ('layout', 'useExternal', 'side'):
            m = 'panel' if s.get('layout') == 'single' else 'second' if s.get('useExternal', True) else 'side' if s.get('side') else 'single'
            if m != self.mode:
                self.events.append('layout %s -> %s at film %d' % (self.mode, m, self.film))
                self.mode = m
                self.panel_open, self.panelT, self.panel_anim = False, 0.0, None
                # /set comes on the server's thread, and Playwright answers only the thread that started it: the page's
                # size changes at the next step (Dec 3: from here the first run's ONE SCREEN kept the page 640 x 480)
                self.view_due = True

    def _view(self):
        w, h = VIEW[self.mode]
        self.link.set_viewport_size({'width': w, 'height': h})
        self.events.append('page %dx%d at film %d' % (w, h, self.film))

    def load(self, state, run=30):
        fn = super().load(state, run)
        self.loads_n += 1
        return fn

    # -------------------------------------------------------------- the panel (ONE SCREEN)
    def panel(self, open_=None):
        """MainActivity.setPanel(open, true): 260 ms, decelerating, from where it is."""
        if self.mode != 'panel':
            return
        open_ = (not self.panel_open) if open_ is None else open_
        self.panel_open = open_
        self.panel_anim = (self.film, self.panelT, 1.0 if open_ else 0.0)
        self.events.append('panel %s at film %d' % ('open' if open_ else 'shut', self.film))

    def arrow_xy(self):
        return TW - ARROW_W / 2.0 - PANEL_W * self.panelT, TH / 2.0

    def tap_arrow(self):
        x, y = self.arrow_xy()
        self.marks.append((self.film, 'top', x, y))
        self.panel()

    def _panel_tick(self):
        if not self.panel_anim:
            return
        f0, a, b = self.panel_anim
        u = min(1.0, (self.film - f0) * (1000.0 / 30) / 260.0)
        self.panelT = a + (b - a) * (1 - (1 - u) * (1 - u))
        if u >= 1:
            self.panel_anim = None

    # -------------------------------------------------------------- fingers wherever the page is
    def css(self, x, y):
        l, t, w, h, cw, ch = self.js("(function () { var r = document.getElementById('c').getBoundingClientRect(), i = __som.info();"
                                     " return [r.left, r.top, r.width, r.height, i.W, i.H]; })()")
        return l + x * w / cw, t + y * h / ch

    def screen_of(self, cx, cy):
        vw, vh = VIEW[self.mode]
        if self.mode == 'panel':
            return 'top', TW - PANEL_W * self.panelT + cx * PANEL_W / vw, cy * TH / vh
        if self.mode == 'side':
            return 'top', 1280 + cx * 640.0 / vw, cy * TH / vh
        return 'low', cx * 2, cy * 2

    def _gestures(self):
        now = [g for g in self.gest if g[0] <= self.film]
        self.gest = [g for g in self.gest if g[0] > self.film]
        m = self.link.mouse
        for f, kind, x, y in now:
            cx, cy = (x, y) if kind == 'tapcss' else self.css(x, y)
            scr, sx, sy = self.screen_of(cx, cy)
            if kind in ('tap', 'tapcss'):
                m.move(cx, cy); m.down(); m.up()
                self.marks.append((self.film, scr, sx, sy))
                self.events.append('tap %s %.0f,%.0f (%s %.0f,%.0f) at film %d' % (kind, cx, cy, scr, sx, sy, self.film))
            elif kind == 'down':
                m.move(cx, cy); m.down(); self.finger2 = (scr, sx, sy)
            elif kind == 'move':
                m.move(cx, cy); self.finger2 = (scr, sx, sy)
            elif kind == 'up':
                m.move(cx, cy); m.up(); self.finger2 = None
                self.marks.append((self.film, scr, sx, sy))
        self.ff = bool(self.js('window.__ff'))

    # -------------------------------------------------------------- MISS over the game (MainActivity.missPopups)
    def _misses_now(self):
        out = []
        with self.lock:
            toks = self.d.cmd('misses %d' % MISS_LIFE, True).split()
            for tk in toks:
                seq, k, sp, ago = [int(v) for v in tk.split(',')]
                b = 0xE000 + k * 0x200
                blk = self.d.peek(b, 0x184)
                slot = seq & 15
                if blk[0x180] == sp and (blk[0x182] | blk[0x183] << 8) > 0:
                    self.mpx[slot], self.mpy[slot], self.mseq[slot] = s16(blk, 0x20), s16(blk, 0x22), seq
                elif self.mseq.get(slot) != seq:
                    continue
                if ago < MISS_LIFE:
                    out.append((self.mpx[slot], self.mpy[slot], ago))
        return out

    # -------------------------------------------------------------- putting it together
    def _game_into(self, pane, ox, oy, Wp, Hp):
        """GameView in a pane Wp x Hp at (ox, oy) of the top screen; returns the picture's rectangle (for the messages)."""
        g = self.top
        fh, fw = g.shape[:2]
        x0, y0, x1, y1 = layout_game(Wp, Hp, fw, fh, self.aspect, self.integer)
        dw, dh = x1 - x0, y1 - y0
        img = g[_near(dh, fh)][:, _near(dw, fw)]
        cx0, cy0, cx1, cy1 = max(x0, 0), max(y0, 0), min(x1, Wp), min(y1, Hp)
        pane[oy + cy0:oy + cy1, ox + cx0:ox + cx1] = img[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]
        ms = self._misses_now()
        if ms:
            self.top_misses += 1
            pw = fw / 2.0 if fw >= 512 else fw
            s, sv = dw / pw, dh / float(fh)
            wide = 72 if fw == 800 else 0
            sub = pane[oy:oy + Hp, ox:ox + Wp].copy()
            for mx, my, age in ms:
                rise = 8.0 * age / MISS_LIFE
                text_on(sub, 'MISS', x0 + (wide + mx - 16) * s, y0 + (my - 36 - rise) * sv, s, BLUE)
            pane[oy:oy + Hp, ox:ox + Wp] = sub
        return x0, y0, x1, y1

    def _osd(self, top, ox, Wp, dst_top):
        """GameView.drawOsd in a pane at ox of width Wp."""
        if not (self.osd and self.film - self.osd[1] < 45):
            return
        text = self.osd[0]
        spx = 5
        tw = (len(text) * 8 + 8) * spx
        x = ox + (Wp - tw) / 2.0
        y = dst_top + 28 * spx
        x0, y0, x1, y1 = jround(x), jround(y), jround(x + tw), jround(y + 16 * spx)
        top[y0:y1, x0:x1] = (top[y0:y1, x0:x1].astype(np.uint16) * 63 // 255).astype(np.uint8)
        text_on(top, text, x + 4 * spx, y + 2 * spx, spx, np.array([0xF8, 0xD0, 0x48], np.uint16))

    def _page(self, w, h):
        c = self._canvas(self.link)
        return c[_near(h, c.shape[0])][:, _near(w, c.shape[1])]

    def _discs(self, img, scr, ox=0, oy=0):
        marks = [(self.film - t, x, y) for t, s_, x, y in self.marks if s_ == scr and 0 <= self.film - t < 11]
        fing = self.finger2 if self.finger2 and self.finger2[0] == scr else None
        if not marks and not fing:
            return img
        im = Image.fromarray(img).convert('RGBA')
        o = Image.new('RGBA', im.size, (0, 0, 0, 0))
        dr = ImageDraw.Draw(o)
        for age, x, y in marks:
            t = age / 11.0
            r = 26 + 30 * t
            a = int(210 * (1 - t))
            x, y = x - ox, y - oy
            dr.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, a // 2), outline=(255, 255, 255, a), width=5)
        if fing:
            x, y = fing[1] - ox, fing[2] - oy
            dr.ellipse([x - 26, y - 26, x + 26, y + 26], fill=(255, 255, 255, 105), outline=(255, 255, 255, 210), width=5)
        return np.asarray(Image.alpha_composite(im, o).convert('RGB'))

    def _compose(self):
        self._panel_tick()
        f = self.bg.copy()
        top = np.zeros((TH, TW, 3), np.uint8)
        if self.menu_open and self.menu:
            mc = self._canvas(self.menu)
            top[:] = mc[_near(TH, mc.shape[0])][:, _near(TW, mc.shape[1])]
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
            low = self._discs(self._page(BW, BH), 'low')
            f[LY:LY + BH, LX:LX + BW] = low
        else:
            f[LY:LY + BH, LX:LX + BW] = 0
        if self.rec_n in self.sheet_at:
            Image.fromarray(f).resize((FW // 4, FH // 4), Image.BILINEAR).save(os.path.join(self.dir, 'sheet_%04d.png' % self.rec_n))
        self.proc.stdin.write(f.tobytes())

    def step(self, btn='', pads=None, n=2):
        if getattr(self, 'view_due', False):
            self.view_due = False
            self._view()
        if not self.recording:
            self._panel_tick()
        super().step(btn, pads, n)
        if self.recording:                                # a door taken on film: a load's black and the page's quiet hold
            m = self.u16(0xDC)
            if getattr(self, 'map_at', None) is not None and m != self.map_at:
                self.map_changes += 1
                self.events.append('MAP CHANGED %03x -> %03x at film %d' % (self.map_at, m, self.film))
            self.map_at = m

    # -------------------------------------------------------------- the clip as a GIF
    def rec(self, seconds=11.0, sheet=12):
        self.want = int(round(seconds * 30))
        self.sheet_at = set(int(i * (self.want - 1) / (sheet - 1)) for i in range(sheet))
        self.tmp = os.path.join(self.dir, 'clip.mkv')
        gh = int(round(FH * GIF_W / FW / 2.0)) * 2
        self.proc = subprocess.Popen(['nice', '-n', '19', 'ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (FW, FH),
                                      '-r', '30', '-i', '-', '-vf', 'scale=%d:%d:flags=area' % (GIF_W, gh),
                                      '-c:v', 'libx264rgb', '-qp', '0', '-preset', 'ultrafast', self.tmp], stdin=subprocess.PIPE)
        self.recording = True
        self.rec_start = self.film
        self.map_at, self.map_changes = None, 0
        self.events.append('recording from film %d (game frame %d)' % (self.film, self.frame))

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
        subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', self.tmp, '-vf', 'fps=%d,palettegen=stats_mode=full:max_colors=256' % GIF_FPS, pal])
        subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', self.tmp, '-i', pal, '-lavfi',
                               'fps=%d[x];[x][1:v]paletteuse=dither=none:diff_mode=rectangle' % GIF_FPS, '-loop', '0', gif])
        gs = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', gif]))
        os.makedirs(OUT2, exist_ok=True)
        shutil.copy(gif, os.path.join(OUT2, self.name + '.gif'))
        os.makedirs(SHEETS2, exist_ok=True)
        sh = sorted(f for f in os.listdir(self.dir) if f.startswith('sheet_'))
        if sh:
            ims = [Image.open(os.path.join(self.dir, f)) for f in sh]
            w, h = ims[0].size
            cols = 4
            S = Image.new('RGB', (cols * w, ((len(ims) + cols - 1) // cols) * h))
            for i, im in enumerate(ims):
                S.paste(im, ((i % cols) * w, (i // cols) * h))
            S.save(os.path.join(SHEETS2, self.name + ' sheet.png'))
        print('%s: %.2f s film, GIF %.2f s %d KB, events %d, page errors %d, top MISS frames %d, map changes %d' % (
            self.name, got, gs, os.path.getsize(gif) // 1024, len(self.events), len(self.errors), self.top_misses,
            self.map_changes), flush=True)
        for e in self.events:
            if e.startswith(('MAP CHANGED', 'server ', 'no AI')):
                print('   ', e, flush=True)
        for e in self.errors[:5]:
            print('   page error:', e, flush=True)
        json.dump({'name': self.name, 'seconds': got, 'gif_seconds': gs, 'events': self.events, 'errors': self.errors,
                   'game_frames': self.frame, 'top_miss_frames': self.top_misses},
                  open(os.path.join(self.dir, 'log.json'), 'w'), indent=1)
        os.remove(self.tmp)
        return got


def flat_backdrop(mode):
    """The Duo's two panels on a flat dark backdrop (a gradient bands in a GIF)."""
    im = Image.new('RGB', (FW, FH), (12, 22, 21))
    d = ImageDraw.Draw(im)
    for x, y, w, h in ((M, M, TW, TH), (LX, LY, BW, BH)):
        d.rounded_rectangle([x - RIM, y - RIM, x + w + RIM - 1, y + h + RIM - 1], 22, fill=(8, 9, 10), outline=(62, 92, 84), width=2)
    return np.asarray(im).copy()


# ------------------------------------------------------------------ timing (clips.py's, for Rig2)
def film(r, fn, seconds=11.0):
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


def tap_at(r, s, x, y):
    ev(r, s, lambda r: r.tap(x, y))


def tab(r, which, s):
    ev(r, s, lambda r: r.tap(TABX[which], 212) if r.mode == 'second' else tab_any(r, which))


def tab_any(r, which):
    """A tab in any shape of the page, placed as app.js drawTabs places them: MAP, PARTY, GEAR, SKILL from x 2 to W - 36
    in the bottom row, 2 apart, then FF."""
    i = r.js('__som.info()')
    Wc, Hc = i['W'], i['H']
    end = Wc - 34 - 2
    tw = (end - 2 - 3 * 2) // 4
    k = ['map', 'party', 'gear', 'skill'].index(which)
    r.tap(2 + k * (tw + 2) + tw / 2.0, Hc - 10)


def pads(r, table):
    """Pause-menu buttons at their times: {seconds: 'down' | 'ok' | 'back' | 'right' | 'menu' ...}."""
    for s, k in table:
        if k == 'menu':
            ev(r, s, lambda r: r.open_menu())
        else:
            ev(r, s, lambda r, k=k: r.pad(k))


def warped2(name, m, prefs=None, flag=None, **kw):
    """A Rig2 in map m, warped from 16_Mana_Fortress_s1 (the whole party, high levels); flag: (index, lo) for a boss."""
    r = Rig2(name, state='16_Mana_Fortress_s1', prefs=prefs, **kw)
    r.warm(45)
    with r.lock:
        if flag:
            cur = r.d.u8(0xCF00 + flag[0])
            r.d.poke(0xCF00 + flag[0], (cur & 0xF0) | flag[1])
        got = warp(r.d, m, verbose=False)
        r.frame += 300
    r.events.append('warped to %03x (asked %03x)' % (got, m))
    r.names()
    r.heal(True)
    return r


def ai_chip(r, k):
    c = r.js('__som.ai().chips')
    p = c.get(str(k)) if c else None
    if not p:
        r.events.append('no AI chip for %d at film %d' % (k, r.film))
        return None
    return p[0] + p[2] / 2.0, p[1] + p[3] / 2.0


def ai_open(r, k):
    p = ai_chip(r, k)
    if p:
        r.tap(*p)


def ai_cell(r, cell):
    c = r.js('__som.ai().card')
    if not c or not c.get('cells'):
        r.events.append('no AI card at film %d' % r.film)
        return
    x = [q for q in c['cells'] if q[4] == cell][0]
    r.tap(x[0] + x[2] / 2.0, x[1] + x[3] / 2.0)


def ai_close(r):
    """A tap off the grid, left of it at its middle row (the card closes; nothing is set)."""
    c = r.js('__som.ai().card')
    if not c or not c.get('cells'):
        return
    xs = [q[0] for q in c['cells']]
    ys = [q[1] + q[3] / 2.0 for q in c['cells']]
    r.tap(max(4, min(xs) - 40), sum(ys) / len(ys))


def preset_ai(r, k, cell):
    """The hero's AI set before the clip (the core makes it at the field's next safe frame end)."""
    with r.lock:
        got = r.d.cmd('aiset %d %d' % (k, cell), True)
    r.warm(10)
    r.events.append('preset aiset %d %d -> %s, $CC7A+k %d' % (k, cell, got, r.u8(0xCC7A + k)))


# ================================================================== the clips
CLIPS = {}


def clip(key, name):
    def deco(fn):
        CLIPS[key] = (name, fn)
        return fn
    return deco


@clip('test', '00 Rig2 test')
def c_test():
    r = warped2('00 Rig2 test', 0x03e, prefs={'tab': 'party'})
    r.want_menu()
    r.warm(40)
    bot = Fighter(r, walk=('R', 'D'), every=30)
    r.rec(4)
    ev(r, 0.5, lambda r: ai_open(r, 1))
    ev(r, 1.5, lambda r: ai_cell(r, 15))
    ev(r, 2.5, lambda r: ai_close(r))
    film(r, bot, 4)


# ------------------------------------------------------------------ the AI grid (Dual 0.21)
@clip('ai_keep', '01 AI grid on the Link screen sets Primm to keep away')
def c_ai_keep():
    r = warped2('01 AI grid on the Link screen sets Primm to keep away', 0x03e, prefs={'tab': 'party'})
    preset_ai(r, 1, 0)                                    # Attack / Approach first: she fights up close
    bot = Fighter(r, walk=('R', 'D', 'L', 'U'), every=40)
    for i in range(40):
        r.step(bot(i))
    r.rec(11.5)
    ev(r, 2.0, lambda r: ai_open(r, 1))
    ev(r, 3.6, lambda r: ai_cell(r, 15))                  # Guard / Keep Away
    ev(r, 5.4, ai_close)
    film(r, lambda i: bot(40 + i), 11.5)


@clip('ai_charge', '02 AI grid on the Link screen sets Popoi to charge in')
def c_ai_charge():
    # the Dragon Cave's first chamber; the leader only fights what comes (the first run, in the Haunted Forest, walked
    # back out the door it came in by: warp.py leaves the party at the door)
    r = warped2('02 AI grid on the Link screen sets Popoi to charge in', 0x143, prefs={'tab': 'party'})
    preset_ai(r, 2, 15)                                   # Guard / Keep Away first: the sprite hangs back
    bot = Fighter(r, walk=('',), every=40)
    for i in range(40):
        r.step(bot(i))
    r.rec(11.5)
    ev(r, 2.0, lambda r: ai_open(r, 2))
    ev(r, 3.6, lambda r: ai_cell(r, 0))                   # Attack / Approach
    ev(r, 5.4, ai_close)
    film(r, lambda i: bot(40 + i), 11.5)


# the girl's ring, then the ring with EQUIP, then ACT.: tests/aicheck.py's presses and waits, in film frames (2 game
# frames each): X held 6 frames and 72 to the ring; a 2-frame tap and 64 frames for each Up, 54 for each Left; B and 114
ACT_PATH = [('X', 3, 36), ('U', 1, 31), ('U', 1, 31), ('U', 1, 31), ('L', 1, 26), ('L', 1, 26), ('L', 1, 26), ('L', 1, 26), ('B', 1, 56)]


@clip('ai_act', '03 AI set on the Link screen matches the game ACT grid')
def c_ai_act():
    r = Rig2('03 AI set on the Link screen matches the game ACT grid', state='15_Pure_Land_s1', prefs={'tab': 'party'})
    r.names(); r.heal(True)
    r.warm(45)
    seq = []
    t0 = 66                                               # the ring from 2.2 s
    for b, hold, wait in ACT_PATH:
        seq += [b] * hold + [''] * wait
    r.rec(14)
    ev(r, 0.4, lambda r: ai_open(r, 1))
    ev(r, 1.0, lambda r: ai_cell(r, 3))                   # Guard / Approach: gold until the ring opens and the page goes quiet
    r.events.append('the ring from film %d to %d' % (t0, t0 + len(seq)))

    def fn(i):
        if t0 <= i < t0 + len(seq):
            return seq[i - t0]
        return ''
    film(r, fn, 14)


# ------------------------------------------------------------------ the screen settings
@clip('wide_off', '04 Widescreen off for the original 4x3 picture')
def c_wide_off():
    r = warped2('04 Widescreen off for the original 4x3 picture', 0x0ff, prefs={'tab': 'map'})
    r.want_menu()
    r.warm(30)
    bot = Fighter(r, walk=('D', 'R', 'U', 'L'), every=36)
    r.rec(11.5)
    pads(r, [(2.0, 'menu'), (2.5, 'down'), (2.8, 'down'), (3.2, 'ok'), (3.8, 'ok'), (4.5, 'ok'), (5.3, 'back'), (5.6, 'back'), (5.9, 'back')])
    film(r, bot, 11.5)


@clip('shape', '05 Picture shape square pixels TV 4x3 and stretch')
def c_shape():
    r = warped2('05 Picture shape square pixels TV 4x3 and stretch', 0x0ca, prefs={'tab': 'map'}, settings={'wide': False})
    r.want_menu()
    r.warm(30)
    bot = Fighter(r, walk=('U', 'R', 'D', 'L'), every=36)
    r.rec(12)
    pads(r, [(2.0, 'menu'), (2.4, 'down'), (2.7, 'down'), (3.0, 'ok'), (3.4, 'ok'), (3.8, 'down'), (4.3, 'right'), (4.8, 'back'), (5.05, 'back'), (5.3, 'back')])
    pads(r, [(7.4, 'menu'), (7.8, 'down'), (8.1, 'down'), (8.4, 'ok'), (8.8, 'ok'), (9.2, 'down'), (9.7, 'right'), (10.2, 'back'), (10.45, 'back'), (10.7, 'back')])
    film(r, bot, 12)


@clip('panel', '06 One screen layout with the sliding Link panel')
def c_panel():
    r = warped2('06 One screen layout with the sliding Link panel', 0x053, prefs={'tab': 'map'})
    r.want_menu()
    r.warm(30)
    bot = Fighter(r, walk=('',), every=40)                # no walk: the first run went out the door it came in by
    r.rec(12)
    pads(r, [(1.4, 'menu'), (1.8, 'down'), (2.1, 'down'), (2.4, 'ok'), (2.8, 'down'), (3.1, 'ok'), (3.7, 'ok'), (4.3, 'back'), (4.55, 'back'), (4.8, 'back')])
    ev(r, 6.0, lambda r: r.tap_arrow())
    ev(r, 8.0, lambda r: tab_any(r, 'party'))
    ev(r, 10.0, lambda r: r.tap_arrow())
    film(r, bot, 12)


@clip('side', '07 Second display off and the Link side panel')
def c_side():
    r = warped2('07 Second display off and the Link side panel', 0x0c8, prefs={'tab': 'map'})
    r.want_menu()
    r.warm(30)
    bot = Fighter(r, walk=('',), every=40)
    r.rec(12)
    pads(r, [(1.4, 'menu'), (1.8, 'down'), (2.05, 'down'), (2.3, 'ok'), (2.7, 'down'), (2.95, 'ok'), (3.4, 'down'), (3.65, 'down'), (3.9, 'down'),
             (4.15, 'down'), (4.7, 'ok'), (5.4, 'up'), (5.9, 'ok'), (6.5, 'back'), (6.75, 'back'), (7.0, 'back')])
    ev(r, 9.0, lambda r: tab_any(r, 'party'))
    film(r, bot, 12)


# ------------------------------------------------------------------ 0.21's page, and other places
def miss_window(name, setup, bot_of, total, length):
    """A dry run of total film frames from the clip's own start: the 'length' frames holding the most new misses."""
    r = setup(name + ' dry')
    bot = bot_of(r)
    seen, new = set(), []
    for i in range(total):
        r.step(bot(i))
        toks = r.d.cmd('misses 600', True).split()
        n = 0
        for t in toks:
            sq = t.split(',')[0]
            if sq not in seen:
                seen.add(sq); n += 1
        new.append(n)
    r.close()
    best, at = -1, 0
    for s in range(0, total - length):
        c = sum(new[s + 15:s + length - 30])             # a miss not right at either end
        if c > best:
            best, at = c, s
    return at, best, sum(new)


@clip('miss', '08 MISS on both screens when a hit does nothing')
def c_miss():
    name = '08 MISS on both screens when a hit does nothing'

    def setup(nm):
        r = Rig2(nm, state='13_Lofty_Mountain_pt_2_s3', prefs={'tab': 'map'})
        r.names(); r.heal(True)
        r.warm(45)
        return r

    def bot_of(r):
        return Fighter(r, walk=('L', 'D', 'R', 'U'), every=40, near=170)
    at, n, total = miss_window(name, setup, bot_of, 900, 345)
    print('miss window from film %d: %d misses (%d in all)' % (at, n, total), flush=True)
    r = setup(name)
    bot = bot_of(r)
    for i in range(at):
        r.step(bot(i))
    r.events.append('miss window at %d: %d of %d' % (at, n, total))
    film(r, lambda i: bot(at + i), 11.5)


@clip('mapzoom', '09 MAP at half zoom with monster stills and the party at 1x')
def c_mapzoom():
    r = warped2('09 MAP at half zoom with monster stills and the party at 1x', 0x19d, prefs={'tab': 'map'})
    r.warm(45)
    w = presses({0.0: 'U', 1.6: 'R', 3.2: 'U', 4.6: 'L', 6.2: 'D', 7.8: 'R', 9.2: 'U'}, hold=42)
    r.rec(11.5)
    tap_at(r, 3.0, 150, 120)                              # 1/2x -> 1/4x
    tap_at(r, 6.0, 150, 120)                              # -> 1x: the party at their full size
    tap_at(r, 9.4, 150, 120)                              # -> 1/2x

    def fn(i):
        if i % 10 == 0:
            r.heal(True)
        return w(i) or 'U'
    film(r, fn, 11.5)


@clip('boss', '10 Boss fight card in the Fire Temple')
def c_boss():
    r = warped2('10 Boss fight card in the Fire Temple', 0x15b, prefs={'tab': 'map'}, flag=(44, 0))
    bot = Fighter(r, walk=('U',), reach=(40, 34), swing=16)
    r.warm(60)
    r.rec(11.5)
    tab(r, 'party', 6.0)
    film(r, bot, 11.5)


@clip('todo', '11 Shop card at Todo Village')
def c_todo():
    r = Rig2('11 Shop card at Todo Village', state='todo_buy_armor', prefs={'tab': 'map'})
    r.names()
    r.warm(45)
    turns = presses({0.9 + 0.95 * k: 'L' for k in range(11)})
    film(r, turns, 11.5)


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
