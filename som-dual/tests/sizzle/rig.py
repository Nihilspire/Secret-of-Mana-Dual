#!/usr/bin/env python3
"""rig.py - films Secret of Mana Dual for the sizzle reel: the game in the app's own core (the desktop driver, NO SLOWDOWN,
WIDESCREEN and ALLIES KEEP UP on) and the app's own pages in headless Chromium, in lockstep on a stepped clock, put
together as the Retroid Pocket Duo shows them.

  - Top screen (1920 x 1080): the core's picture as GameView draws it (800 x 224, rows doubled for the hires text, so 400
    game pixels wide; scaled nearest to 1920 x 1076 at y 2, black above and below), or the launcher / pause menu
    (app/assets/menu, 832 x 468 CSS at 2.31x, its 398 x 224 canvas scaled nearest) while it is open. Messages the app
    draws over the game (GameView.showOsd: PLAYER 2: PRESS START TO JOIN, LOADED SLOT n, QUICK SAVED) are drawn here as
    GameView draws them, in the game's font from the ROM (RomGfx).
  - Lower screen (1280 x 960): the Link page the Dual ships (app/assets/link), 640 x 480 CSS at 2x, its 299 x 224 canvas
    scaled nearest (the page's own image-rendering: pixelated). Its window.Native is the Dual's LinkBridge: read, vram and
    io answered from the driver at that moment (synchronous requests to a server in this process), dual() true, ff(),
    slots and thumbs from this rig's own slot files.
  - Each film frame (30 a second): the game runs 2 frames (6 with FF on, as MainActivity's runs *= 3), then both pages'
    clocks move 33.3 ms (Playwright's clock, installed before the page loads and paused), then the frame is put together.
  - A finger on the lower screen is a white disc that fades over a third of a second (the house reel's taps); nothing
    else is drawn that the app doesn't draw: no captions, no titles.

Everything filmed is game art: frames and clips stay on this PC (~/som-work/sizzle, ..\\..\\..\\Renders).
"""
import base64, http.server, io, json, os, shutil, subprocess, sys, threading, time, urllib.parse
from datetime import datetime, timedelta
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
TESTS = os.path.dirname(HERE)
sys.path.insert(0, TESTS)
from dualdrive import Drive, W  # noqa: E402

PROJ = os.path.abspath(os.path.join(TESTS, '..', '..'))
ASSETS = os.path.abspath(os.path.join(TESTS, '..', 'app', 'assets'))          # link/ (the page as the Dual ships it), menu/
LINKPAGE = os.path.join(PROJ, 'som-link', 'page')                               # the Link app's page (served at /linkapp/)
OUT = os.path.join(PROJ, 'Renders', 'Sizzle reel renders 2026-12-03')
SHEETS = os.path.join(PROJ, 'Renders', 'sizzle-0.19 sheets')
WORK = os.path.join(W, 'sizzle')
ROMF = os.path.join(W, 'rom', 'som.sfc')
ROM = open(ROMF, 'rb').read()
CLOCK0 = datetime(2026, 12, 3, 14, 20, 0)          # the pages' clock (the slots' times are read against it)

# the Duo's two panels, as the house reel lays them out (Dual Playbook 11-showcase-reel.md), the band between them blank
TW, TH, BW, BH = 1920, 1080, 1280, 960
M, HINGE, RIM = 40, 120, 14
FW, FH = TW + 2 * M, TH + BH + HINGE + 2 * M                                    # 2000 x 2240
LX, LY = (FW - BW) // 2, M + TH + HINGE


def u16(b, o):
    return b[o] | b[o + 1] << 8


def s16(b, o):
    v = u16(b, o)
    return v - 65536 if v >= 32768 else v


# ------------------------------------------------------------------ the frame
def backdrop():
    yy = np.linspace(0, 1, FH)[:, None]
    top, bot = np.array([18, 34, 31]), np.array([7, 13, 13])
    g = (top + (bot - top) * yy[..., None]).astype(np.uint8)
    im = Image.fromarray(np.repeat(g, FW, axis=1))
    d = ImageDraw.Draw(im)
    for x, y, w, h in ((M, M, TW, TH), (LX, LY, BW, BH)):
        d.rounded_rectangle([x - RIM, y - RIM, x + w + RIM - 1, y + h + RIM - 1], 22, fill=(8, 9, 10), outline=(62, 92, 84), width=2)
    return np.asarray(im).copy()


# nearest sampling as Android's drawBitmap (filter off) and Chromium's image-rendering: pixelated do it: a destination
# pixel's middle, mapped back
def _near(dst, src):
    return np.minimum(src - 1, ((np.arange(dst) + 0.5) * src / dst).astype(int))


GX, GY = _near(TW, 800), _near(1076, 224)
CX, CY = _near(BW, 299), _near(BH, 224)
MX, MY = _near(TW, 398), _near(TH, 224)


# ------------------------------------------------------------------ the app's messages over the game (GameView.drawOsd)
def _glyphs():
    """RomGfx: 8 x 12 one-bit glyphs at 0x12DC00 + (code - 0x80) * 12, each with a one-pixel shadow (0xC0 black) below
    and right, in a 9 x 13 cell."""
    out = {}
    punct = ".,/'“”:-%!&?"
    def code(ch):
        if 'a' <= ch <= 'z': return 0x81 + ord(ch) - 97
        if 'A' <= ch <= 'Z': return 0x9B + ord(ch) - 65
        if '0' <= ch <= '9': return 0xB5 + ord(ch) - 48
        k = punct.find(ch)
        return 0xBF + k if k >= 0 else (0xC3 if ch == '"' else -1)
    for ch in set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,/':-%!&?"):
        c = code(ch)
        if c <= 0x80:
            continue
        a = np.zeros((13, 9), np.uint8)              # 0 clear, 1 shadow, 2 letter
        o = 0x12DC00 + (c - 0x80) * 12
        for y in range(12):
            b = ROM[o + y]
            for x in range(8):
                if b >> (7 - x) & 1:
                    if a[y + 1, x + 1] == 0:
                        a[y + 1, x + 1] = 1
        for y in range(12):
            b = ROM[o + y]
            for x in range(8):
                if b >> (7 - x) & 1:
                    a[y, x] = 2
        out[ch] = a
    return out


GLYPHS = _glyphs()


def draw_osd(top, text):
    """GameView.drawOsd on the 1920 x 1080 top screen: spx = round(1080 / 200) = 5; a box (len x 8 + 8) x 16 font pixels,
    0xC0 black, centred, 28 font pixels under the picture's top (2); the text gold (0xF8D048) 4 in and 2 down."""
    spx = 5
    tw = (len(text) * 8 + 8) * spx
    x = (TW - tw) / 2.0
    y = 2 + 28 * spx
    x0, y0, x1, y1 = int(round(x)), int(round(y)), int(round(x + tw)), int(round(y + 16 * spx))
    reg = top[y0:y1, x0:x1].astype(np.uint16)
    top[y0:y1, x0:x1] = (reg * 63 // 255).astype(np.uint8)           # black at 0xC0 alpha: 63/255 of the picture left
    gold = np.array([0xF8, 0xD0, 0x48], np.uint16)
    for i, ch in enumerate(text):
        g = GLYPHS.get(ch)
        if g is None:
            continue
        gx, gy = int(round(x + 4 * spx + i * 8 * spx)), int(round(y + 2 * spx))
        big = np.kron(g, np.ones((spx, spx), np.uint8))                 # 45 x 65: 9 x 13 at 5
        hh, ww = big.shape
        sub = top[gy:gy + hh, gx:gx + ww].astype(np.uint16)
        sh = big == 1
        sub[sh] = sub[sh] * 63 // 255
        sub[big == 2] = gold
        top[gy:gy + hh, gx:gx + ww] = sub.astype(np.uint8)


# ------------------------------------------------------------------ the bridges
NATIVE = """
(function(){
  function get(url){ var x = new XMLHttpRequest(); x.open('GET', url, false); x.send(); return x.responseText; }
  var ROMB64 = null;
  function romb(off, len){ return get('/rom?o=' + off + '&n=' + len); }
  window.__ff = false;
  window.__status = '%(status)s';
  window.Native = {
    version: function(){ return '0.19'; }, beat: function(){}, lastHang: function(){ return ''; },
    romInfo: function(){ return JSON.stringify({name:'Secret of Mana (USA).sfc', crc:'d0176b24', ok:true}); },
    rom: function(off, len){ return romb(off, len); },
    status: function(){ return JSON.stringify({linked:true, state: window.__status, system:'bsnes-hd', game:'Secret of Mana (USA)', crc:'d0176b24', version:'0.19', memErr:'', mode: %(link)s ? 'ram' : 'dual', sent:0, got:0, rounds:0, reads:0, age:0}); },
    read: function(spec){ return window.__status ? get('/mem?s=' + encodeURIComponent(spec)) : ''; },
    setHot: function(){}, setPace: function(){}, setCold: function(){},
    send: function(c){ if (c === 'FAST_FORWARD') window.__ff = !window.__ff; },
    pickRom: function(){}
  };
  if (!%(link)s) {
    var N = window.Native;
    N.dual = function(){ return true; };
    N.vram = function(o, n){ return window.__status ? get('/vram?o=' + o + '&n=' + n) : ''; };
    N.io = function(y){ return window.__status ? get('/io?y=' + y) : ''; };
    N.logo = function(){ return ''; };
    N.ff = function(m){ if (m === 0) window.__ff = false; else if (m === 1) window.__ff = true; else if (m === 2) window.__ff = !window.__ff; return window.__ff; };
    N.panelOn = function(){ return false; }; N.panel = function(){}; N.close = function(){}; N.overlay = function(){ return false; };
    N.devUsed = function(){ return false; }; N.menu = function(){ get('/menu'); };
    N.slots = function(){ return get('/slots'); };
    N.playing = function(){ return !!window.__status; };
    N.saveSlot = function(n){ return get('/save?n=' + n) === 'true'; };
    N.loadSlot = function(n){ return get('/load?n=' + n) === 'true'; };
    N.thumb = function(n){ return get('/thumb?n=' + n); };
  }
  try { localStorage.setItem('soml.prefs', JSON.stringify(%(prefs)s)); localStorage.setItem('soml.pics', JSON.stringify(%(pics)s)); } catch (e) {}
})();
"""

HOST = """
(function(){
  function get(url){ var x = new XMLHttpRequest(); x.open('GET', url, false); x.send(); return x.responseText; }
  window.Host = {
    info: function(){ return get('/menuinfo'); },
    rom: function(off, len){ return get('/rom?o=' + off + '&n=' + len); },
    binds: function(){ return JSON.stringify([{name:'UP',keys:['DPAD UP']},{name:'DOWN',keys:['DPAD DOWN']},{name:'B',keys:['A']},{name:'A',keys:['B']},{name:'START',keys:['START']}]); },
    set: function(k, v){ get('/set?k=' + encodeURIComponent(k) + '&v=' + encodeURIComponent(v)); },
    thumb: function(n){ return get('/thumb?n=' + n); },
    start: function(cont){ get('/start?cont=' + (cont ? 1 : 0)); }, resume: function(){ get('/resume'); },
    reset: function(){}, quit: function(){}, exit: function(){}, pickRom: function(){},
    save: function(n){ return get('/save?n=' + n) === 'true'; }, load: function(n){ return get('/load?n=' + n) === 'true'; },
    dev: function(){ return 'DONE'; }, rebind: function(){}, cancelRebind: function(){}, resetBinds: function(){},
    showLink: function(){}, crashSeen: function(){}, version: function(){ return '0.19'; }
  };
  try { localStorage.setItem('soml.prefs', JSON.stringify(%(prefs)s)); localStorage.setItem('somd.tour', '1'); } catch (e) {}   // no tour (Dual 0.30) in the reel
})();
"""


class Rig:
    """One clip. name: the file's name (NN Feature); state: a test state to start from (or None)."""

    def __init__(self, name, state=None, link=False, menu=False, prefs=None, pics=None, started=True, sizes_ok=True):
        self.name = name
        self.dir = os.path.join(WORK, name.replace(' ', '_'))
        shutil.rmtree(self.dir, ignore_errors=True)
        os.makedirs(self.dir, exist_ok=True)
        self.lock = threading.RLock()
        self.d = Drive(opts={'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on'}, savedir=os.path.join(self.dir, 'save'))
        self.frame = 0                    # game frames run in this rig
        self.film = 0                     # film frames made (recorded or not)
        self.rec_n = 0                    # film frames recorded
        self.recording = False
        self.started = started            # a game runs (the launcher has been left)
        self.menu_open = menu
        self.menu_mode = 'pause' if started else 'launcher'
        self.ff = False
        self.hold = False                 # the game held still while the pages run (warming them after a load)
        self.osd = None                  # (text, film frame it started)
        self.taps = []                    # (film frame, x, y) in lower-screen pixels
        self.finger = None                # a finger held down: (x, y) lower-screen pixels
        self.gest = []                    # pending page gestures: (film frame, kind, x, y)
        self.at_fns = {}                  # film frame -> [fn]
        self.slots = {}                   # n -> {'time': ms, 'st': path, 'png': path}
        self.settings = {'wide': True, 'overclock': True, 'allies': True, 'aspect': 'square', 'integer': False, 'touch': 'auto',
                         'padOpacity': 70, 'split': 'auto', 'swap': False, 'gap': 0, 'side': False, 'useExternal': True,
                         'layout': 'second', 'skipLauncher': False, 'audio': True, 'stats': False, 'devUnlock': False, 'codeHp': False,
                         'players': 1}
        self.events = []
        self.ppm = os.path.join(self.dir, 'shot.ppm')
        self.top = np.zeros((224, 800, 3), np.uint8)
        self.vcache = (-1, b'')
        self.bg = backdrop()
        self.proc = None
        self.on_start = None              # the launcher's CONTINUE: fn(rig)
        self.link_mode = link
        self._serve()
        self._browse(prefs or {}, pics or {})
        if state:
            self.load(state)

    # -------------------------------------------------------------- the server the pages' bridges call
    def _serve(self):
        rig = self

        class H(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *a, **k):
                super().__init__(*a, directory=ASSETS, **k)

            def log_message(self, *a):
                pass

            def translate_path(self, path):
                p = urllib.parse.urlparse(path).path
                if p.startswith('/linkapp/'):
                    return os.path.join(LINKPAGE, urllib.parse.unquote(p[len('/linkapp/'):]))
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
                        return self.reply(base64.b64encode(ROM[o:o + n]) if o < len(ROM) else b'')
                    if p in ('/mem', '/vram', '/io', '/slots', '/save', '/load', '/thumb', '/menuinfo', '/set', '/start', '/resume', '/menu'):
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
        d = self.d
        if p == '/mem':
            return d.mem(q.get('s', ''))
        if p == '/io':
            return d.cmd('lineio %d' % int(q.get('y', '100')), True)
        if p == '/vram':
            if self.vcache[0] != self.frame:
                fn = os.path.join(self.dir, 'dump.bin')
                self.vcache = (self.frame, d.dump(fn))
            o, n = int(q['o']), int(q['n'])
            return base64.b64encode(self.vcache[1][0x20000 + o:0x20000 + o + n])
        if p == '/slots':
            return json.dumps([{'n': i, 'time': self.slots[i]['time'] if i in self.slots else 0} for i in range(1, 5)])
        if p == '/thumb':
            s = self.slots.get(int(q['n']))
            if not s or not os.path.exists(s['png']):
                return ''
            return 'data:image/png;base64,' + base64.b64encode(open(s['png'], 'rb').read()).decode()
        if p == '/save':
            n = int(q['n'])
            if not self.started:
                return 'false'
            self.save_slot(n)
            self.events.append('saved slot %d at film %d' % (n, self.film))
            return 'true'
        if p == '/load':
            n = int(q['n'])
            s = self.slots.get(n)
            if not s:
                return 'false'
            d.load(s['st'])
            self.frame += 1
            self.started = True
            self.menu_open = False
            self.osd = ('LOADED SLOT %d' % n, self.film)
            self.events.append('loaded slot %d at film %d' % (n, self.film))
            self._status_dirty = True
            return 'true'
        if p == '/menuinfo':
            return json.dumps({'version': '0.19', 'mode': self.menu_mode, 'rom': {'present': True, 'ok': True, 'crc': 'd0176b24', 'name': 'Secret of Mana (USA).sfc'},
                               'auto': True, 'settings': self.settings, 'devUsed': False, 'screens': {'how': 'external', 'split': 0, 'external': True},
                               'linkShown': True, 'slots': json.loads(self._answer('/slots', {}))})
        if p == '/set':
            k, v = q.get('k', ''), q.get('v', '')
            self.settings[k] = True if v == 'true' else False if v == 'false' else v
            self.events.append('menu set %s %s' % (k, v))
            return ''
        if p == '/start':
            self.events.append('menu start %s at film %d' % (q.get('cont'), self.film))
            if self.on_start:
                self.on_start(self)
            self.started = True
            self.menu_open = False
            self.menu_mode = 'pause'
            self._status_dirty = True
            return ''
        if p == '/resume':
            self.menu_open = False
            self._status_dirty = True
            self.events.append('menu resume at film %d' % self.film)
            return ''
        if p == '/menu':
            self.open_menu()
            return ''
        return ''

    # -------------------------------------------------------------- the pages
    def _browse(self, prefs, pics):
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start()
        self.br = self.pw.chromium.launch()
        self.errors = []
        self.link = self.br.new_page(viewport={'width': 640, 'height': 480}, device_scale_factor=2)
        self.link.on('pageerror', lambda e: self.errors.append('link: %s' % e))
        self.link.on('console', lambda m: self.errors.append('link console: %s' % m.text) if m.type == 'error' else None)
        self.link.clock.install(time=CLOCK0)
        prefs = dict({'runTourDone': True}, **prefs)   # no game screen's tour (Link 0.24 / Dual 0.31) in the reel
        self.link.add_init_script(NATIVE % {'status': self._status(), 'link': 'true' if self.link_mode else 'false',
                                            'prefs': json.dumps(prefs), 'pics': json.dumps(pics)})
        self.link.goto('http://127.0.0.1:%d/%s/index.html' % (self.port, 'linkapp' if self.link_mode else 'link'))
        self.link.clock.pause_at(CLOCK0 + timedelta(seconds=1))
        self.menu = None
        self._carry = {'link': 0.0, 'menu': 0.0}
        self._done = {'link': 0, 'menu': 0}
        self._status_dirty = False
        self._last_status = self._status()

    def want_menu(self, prefs=None):
        """The launcher / pause menu page (the top screen's WebView), made once."""
        if self.menu:
            return
        self.menu = self.br.new_page(viewport={'width': 832, 'height': 468}, device_scale_factor=1920 / 832)
        self.menu.on('pageerror', lambda e: self.errors.append('menu: %s' % e))
        self.menu.on('console', lambda m: self.errors.append('menu console: %s' % m.text) if m.type == 'error' else None)
        self.menu.clock.install(time=CLOCK0)
        self.menu.add_init_script(HOST % {'prefs': json.dumps(prefs or {})})
        self.menu.goto('http://127.0.0.1:%d/menu/index.html' % self.port)
        self.menu.clock.pause_at(CLOCK0 + timedelta(seconds=1))
        self.menu_cmd("window.show('%s')" % self.menu_mode)

    def menu_cmd(self, js):
        return self.menu.evaluate(js)

    def pad(self, k):
        """A controller button on the menu (MainActivity hands the menu WebView up/down/left/right/ok/back)."""
        self.menu_cmd("pad('%s')" % k)

    def open_menu(self):
        self.menu_open = True
        self.menu_mode = 'pause' if self.started else 'launcher'
        self._status_dirty = True
        self._menu_show = True

    def _status(self):
        return '' if not self.started else 'PAUSED' if self.menu_open else 'PLAYING'

    def js(self, s):
        return self.link.evaluate(s)

    def set(self, k, v):
        self.js("__som.set(%s, %s)" % (json.dumps(k), json.dumps(v)))

    # -------------------------------------------------------------- the game
    def load(self, state, run=30):
        for sub in ('srm', 'opening', 'shop', 'newgame', 'logo', '.', ''):
            fn = os.path.join(W, 'states', sub, state + '.st') if sub else state
            if os.path.exists(fn):
                break
        with self.lock:
            r = self.d.load(fn)
            if r:
                raise RuntimeError('load %s: %s' % (fn, r))
            if run:
                self.d.run(run)
            self.frame += run + 1
        return fn

    def names(self):
        """The saves' heroes carry their player's names: neutral ones (the manual's) are written over them."""
        with self.lock:
            nm = self.d.peek(0xCC00, 36)
            for k, s in enumerate(['Randi', 'Primm', 'Popoi']):
                if nm[12 * k] == 0xFF:
                    continue
                b = [0x9B + ord(c) - 65 if c.isupper() else 0x81 + ord(c) - 97 for c in s] + [0] * (12 - len(s))
                self.d.poke(0xCC00 + 12 * k, *b)

    def peek(self, a, n=1):
        with self.lock:
            return self.d.peek(a, n)

    def poke(self, a, *v):
        with self.lock:
            self.d.poke(a, *v)

    def u8(self, a):
        return self.peek(a)[0]

    def u16(self, a):
        b = self.peek(a, 2)
        return b[0] | b[1] << 8

    def run(self, n, b=''):
        """Game frames off the film (setting up)."""
        with self.lock:
            self.d.run(n, b)
            self.frame += n

    def heal(self, mp=False):
        with self.lock:
            for k in range(3):
                b = 0xE000 + 0x200 * k
                blk = self.d.peek(b, 0x188)
                if not blk[0] & 1:
                    continue
                mx = u16(blk, 0x184)
                if 0 < mx < 10000 and u16(blk, 0x182) != mx:
                    self.d.poke(b + 0x182, mx & 255, mx >> 8)
                if mp and blk[0x186] != blk[0x187]:
                    self.d.poke(b + 0x186, blk[0x187])

    def save_slot(self, n, minutes_ago=0):
        """A numbered slot: the state, and its picture as MainActivity.saveSlot makes it (the last frame at half width)."""
        st, png = os.path.join(self.dir, 'slot%d.st' % n), os.path.join(self.dir, 'slot%d.png' % n)
        with self.lock:
            self.d.save(st)
            self.d.cmd('shot ' + self.ppm); self.d.sync()
            a = self._read_ppm()
        Image.fromarray(a[:, ::2]).save(png)
        t = int((CLOCK0 + timedelta(seconds=1 + self.film / 30.0) - timedelta(minutes=minutes_ago)).timestamp() * 1000)
        self.slots[n] = {'time': t, 'st': st, 'png': png}

    def _read_ppm(self):
        b = open(self.ppm, 'rb').read()
        p = b.split(b'\n', 3)
        w, h = map(int, p[1].split())
        return np.frombuffer(p[3][:w * h * 3], np.uint8).reshape(h, w, 3)

    # -------------------------------------------------------------- the lower screen's fingers
    def css(self, x, y):
        """The page's canvas pixels (299 x 224) to CSS pixels (640 x 480)."""
        return x * 640.0 / 299, y * 480.0 / 224

    def tap(self, x, y, at=None):
        """A finger's tap at canvas (x, y), now or at film frame at."""
        self.gest.append((self.film if at is None else at, 'tap', x, y))

    def drag(self, x0, y0, x1, y1, frames=12, at=None):
        """A finger put down, moved at a person's pace over frames film frames, and lifted."""
        f0 = self.film if at is None else at
        self.gest.append((f0, 'down', x0, y0))
        for i in range(1, frames + 1):
            t = i / frames
            t = t * t * (3 - 2 * t)
            self.gest.append((f0 + i, 'move', x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
        self.gest.append((f0 + frames + 1, 'up', x1, y1))

    def at(self, f, fn):
        self.at_fns.setdefault(f, []).append(fn)

    def hint_tap(self, name):
        """A finger on one of the hint's buttons, at its middle (__somHint.where, window pixels)."""
        w = self.js('__somHint.where(%s)' % json.dumps(name))
        if not w:
            self.events.append('no hint button %s at film %d' % (name, self.film))
            return False
        self.gest.append((self.film, 'tapcss', w['x'], w['y']))
        return True

    def _gestures(self):
        now = [g for g in self.gest if g[0] <= self.film]
        self.gest = [g for g in self.gest if g[0] > self.film]
        m = self.link.mouse
        for f, kind, x, y in now:
            if kind == 'tapcss':
                cx, cy = x, y
            else:
                cx, cy = self.css(x, y)
            if kind in ('tap', 'tapcss'):
                m.move(cx, cy); m.down(); m.up()
                self.taps.append((self.film, cx * 2, cy * 2))
                self.events.append('tap %s %.0f,%.0f at film %d' % (kind, cx, cy, self.film))
            elif kind == 'down':
                m.move(cx, cy); m.down()
                self.finger = (cx * 2, cy * 2)
            elif kind == 'move':
                m.move(cx, cy)
                self.finger = (cx * 2, cy * 2)
            elif kind == 'up':
                m.move(cx, cy); m.up()
                self.finger = None
                self.taps.append((self.film, cx * 2, cy * 2))
        self.ff = bool(self.js('window.__ff'))

    # -------------------------------------------------------------- a film frame
    def step(self, btn='', pads=None, n=2):
        """One film frame: the game n frames (n x 3 with FF), btn held (player 1; pads: {2: 'T', 3: ''} for the others),
        then the pages' clocks 33.3 ms, then the frame put together (when recording)."""
        for fn in self.at_fns.pop(self.film, []):
            fn(self)
        if self.gest:
            self._gestures()
        with self.lock:
            if self.started and not self.menu_open and not self.hold:
                if pads:
                    for p, b in pads.items():
                        self.d.cmd('pad %d %s' % (p, b))
                runs = n * (3 if self.ff else 1)
                self.d.run(runs, btn)
                self.frame += runs
                self.d.cmd('shot ' + self.ppm); self.d.sync()
                self.top = self._read_ppm()
        st = self._status()
        if st != self._last_status:
            self.js("window.__status = '%s'" % st)
            self._last_status = st
        if getattr(self, '_menu_show', False) and self.menu:
            self._menu_show = False
            self.menu_cmd("window.show('%s')" % self.menu_mode)
        self._tick('link', self.link)
        if self.menu:
            self._tick('menu', self.menu)
        if self.recording:
            self._compose()
            self.rec_n += 1
        self.film += 1

    def _tick(self, k, pg):
        self._carry[k] += 1000.0 / 30
        n = int(round(self._carry[k])) - self._done[k]
        self._done[k] += n
        if n:
            pg.clock.run_for(n)

    def steps(self, k, btn='', pads=None):
        for _ in range(k):
            self.step(btn, pads)

    def warm(self, k, btn=''):
        """Film frames off the film: the page builds MAP, takes its pictures, settles."""
        was = self.recording
        self.recording = False
        for _ in range(k):
            self.step(btn)
        self.recording = was

    # -------------------------------------------------------------- putting it together
    def _canvas(self, pg):
        u = pg.evaluate("document.getElementById('c').toDataURL()")
        return np.asarray(Image.open(io.BytesIO(base64.b64decode(u.split(',', 1)[1]))).convert('RGB'))

    def _compose(self):
        f = self.bg.copy()
        if self.menu_open and self.menu:
            m = self._canvas(self.menu)
            mx, my = (MX if m.shape[1] == 398 else _near(TW, m.shape[1])), (MY if m.shape[0] == 224 else _near(TH, m.shape[0]))
            f[M:M + TH, M:M + TW] = m[my][:, mx]
        else:
            top = np.zeros((TH, TW, 3), np.uint8)
            if self.started:
                g = self.top
                gx = GX if g.shape[1] == 800 else _near(TW, g.shape[1])
                top[2:1078] = g[GY][:, gx]
            if self.osd and self.film - self.osd[1] < 45:              # 1.5 s, GameView.osdUntil
                draw_osd(top, self.osd[0])
            f[M:M + TH, M:M + TW] = top
        c = self._canvas(self.link)
        low = c[CY][:, CX] if c.shape[:2] == (224, 299) else np.asarray(Image.fromarray(c).resize((BW, BH), Image.NEAREST))
        marks = [(self.film - t, x, y) for t, x, y in self.taps if 0 <= self.film - t < 11]
        if marks or self.finger:
            im = Image.fromarray(low).convert('RGBA')
            o = Image.new('RGBA', im.size, (0, 0, 0, 0))
            dr = ImageDraw.Draw(o)
            for age, x, y in marks:
                t = age / 11.0
                r = 26 + 30 * t
                a = int(210 * (1 - t))
                dr.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, a // 2), outline=(255, 255, 255, a), width=5)
            if self.finger:
                x, y = self.finger
                dr.ellipse([x - 26, y - 26, x + 26, y + 26], fill=(255, 255, 255, 105), outline=(255, 255, 255, 210), width=5)
            low = np.asarray(Image.alpha_composite(im, o).convert('RGB'))
        f[LY:LY + BH, LX:LX + BW] = low
        if self.rec_n in self.sheet_at:
            Image.fromarray(f).resize((FW // 4, FH // 4), Image.BILINEAR).save(os.path.join(self.dir, 'sheet_%04d.png' % self.rec_n))
        self.proc.stdin.write(f.tobytes())

    def rec(self, seconds=11.0, sheet=12):
        """From here the film frames are the clip's, until it has seconds of them (end() also stops it)."""
        self.want = int(round(seconds * 30))
        self.sheet_at = set(int(i * (self.want - 1) / (sheet - 1)) for i in range(sheet))
        self.tmp = os.path.join(self.dir, 'clip.mp4')
        self.proc = subprocess.Popen(['nice', '-n', '19', 'ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (FW, FH),
                                      '-r', '30', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-threads', '4',
                                      '-pix_fmt', 'yuv420p', '-movflags', '+faststart', self.tmp], stdin=subprocess.PIPE)
        self.recording = True
        self.rec_start = self.film
        self.events.append('recording from film %d (game frame %d)' % (self.film, self.frame))

    def left(self):
        """Film frames still to record."""
        return self.want - self.rec_n if self.recording else 0

    def until_end(self, btn='', pads=None):
        while self.left() > 0:
            self.step(btn, pads)

    def end(self):
        """Finishes the clip: the MP4 checked for its length (ffprobe) and copied to OUT, a contact sheet to SHEETS."""
        if self.left() > 0:
            self.until_end()
        self.recording = False
        self.proc.stdin.close()
        self.proc.wait()
        got = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', self.tmp]))
        want = self.rec_n / 30.0
        if abs(got - want) > 0.1:
            raise RuntimeError('%s came out %.2f s, want %.2f' % (self.name, got, want))
        os.makedirs(OUT, exist_ok=True)
        shutil.copy(self.tmp, os.path.join(OUT, self.name + '.mp4'))
        os.makedirs(SHEETS, exist_ok=True)
        sh = sorted(f for f in os.listdir(self.dir) if f.startswith('sheet_'))
        if sh:
            ims = [Image.open(os.path.join(self.dir, f)) for f in sh]
            w, h = ims[0].size
            cols = 4
            S = Image.new('RGB', (cols * w, ((len(ims) + cols - 1) // cols) * h))
            for i, im in enumerate(ims):
                S.paste(im, ((i % cols) * w, (i // cols) * h))
            S.save(os.path.join(SHEETS, self.name + ' sheet.png'))
        print('%s: %.2f s, %d KB, events %d, page errors %d' % (self.name, got, os.path.getsize(self.tmp) // 1024, len(self.events), len(self.errors)), flush=True)
        for e in self.errors[:5]:
            print('   page error:', e, flush=True)
        json.dump({'name': self.name, 'seconds': got, 'events': self.events, 'errors': self.errors, 'game_frames': self.frame},
                  open(os.path.join(self.dir, 'log.json'), 'w'), indent=1)
        return got

    def close(self):
        try:
            self.br.close()
            self.pw.stop()
        except Exception:                                 # noqa: BLE001
            pass
        self.d.close()
        self.http.shutdown()

    # -------------------------------------------------------------- reading the game, for the scripts
    def ram(self):
        """$00-$FF and the actors $E000-$FDFF."""
        with self.lock:
            blocks = self.d.mem('0:256,' + ','.join('%x:1024' % x for x in range(0xE000, 0xFE00, 1024))).split(',')
        p = [bytes.fromhex(x) for x in blocks]
        return p[0], b''.join(p[1:])

    def game(self):
        zp, obj = self.ram()
        ctl = zp[0xD9]
        lead = 0 if ctl & 1 else 1 if ctl & 2 else 2 if ctl & 4 else -1
        g = {'map': u16(zp, 0xDC), 'ctl': ctl, 'lead': lead, 'ev': zp[0xD0], 'ring': zp[0x7D],
             'load': zp[0xE6] != 0x0F or zp[0xE4] != 1}
        g['busy'] = bool(ctl & 0x80) or g['ev'] != 0 or g['load']
        g['chars'] = []
        for k in range(3):
            b = k * 0x200
            g['chars'].append({'st': obj[b], 'x': u16(obj, b + 2), 'y': u16(obj, b + 4), 'sx': s16(obj, b + 0x20), 'sy': s16(obj, b + 0x22),
                               'hp': u16(obj, b + 0x182), 'max': u16(obj, b + 0x184), 'mp': obj[b + 0x186], 'status': u16(obj, b + 0x190)})
        foes = []
        for k in range(3, 15):
            b = k * 0x200
            sp, hp, mx = obj[b + 0x180], u16(obj, b + 0x182), u16(obj, b + 0x184)
            if sp >= 0xF0 or not mx or mx > 30000 or hp > mx or not hp:
                continue
            foes.append({'k': k, 'sp': sp, 'hp': hp, 'max': mx, 'x': u16(obj, b + 2), 'y': u16(obj, b + 4),
                         'sx': s16(obj, b + 0x20), 'sy': s16(obj, b + 0x22)})
        g['foes'] = foes
        return g

    def grids(self):
        out = []
        with self.lock:
            for n in (0, 1):
                base = 0x10000 + self.d.u16(0xC8 + 2 * n)
                mw, mh = self.d.u16(0xC0 + 4 * n) >> 4, self.d.u16(0xC2 + 4 * n) >> 4
                if 0 < mw <= 128 and 0 < mh <= 128:
                    out.append((n, mw, mh, self.d.peek(base, 128 * mh)))
        return out
