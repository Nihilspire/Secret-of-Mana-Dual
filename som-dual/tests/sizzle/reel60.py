#!/usr/bin/env python3
"""reel60.py - eight GIFs of about 6 seconds, one a feature, of what is new since the 0.53 GIF (Dual 0.54-0.60 / Link
0.36-0.38). The user: "Let's make a new patch gifs of the new features since last one. We are on 0.60 now. I'll approve the
clips; you suggest them. Aim for 6 second showcases", then of the twelve proposed "Skip 1-4, film rest" (1-4 were GRAPHICS'
sun rays, glow, depth blur and all together), so the numbers here start at 5.
    bash tests/sizzle/film60.sh [KEY ...]            the takes side by side, then the GIFs (from som-dual)
    python3 tests/sizzle/reel60.py KEY [KEY ...]     a take of TAKES, 'look N' (screen look's Nth part), 'gif CLIP' (a clip of CLIPS),
                                                     'all' (one GIF of the eight behind the tree opening, as 0.53's)

The rig is reel53.py's Rig53 (the game in the core, the app's own page on the Duo's lower screen) with 0.60's version
strings, and CHARGE METER drawn on the picture by ChargeMeter.java's rules in Python (chargecheck.py's), from the driver's
`charge` read after the same frames. The BEFORE takes run the version they name: the entry way on 0.56's own core
(SOM_DRIVE=drive056, set by film60.sh), the fog room with 0.59's own page (out of its source zip).
SCREEN LOOK's clip puts the rig's frames through the app's own shader (screen.js's BODY, which screen_same.py holds to
GfxRenderer's) in Chromium's WebGL, at the Duo's real sizes (the game 1920 x 1075, the page 1280 x 960).
Each take is kept lossless with nothing written on it (WORK/<take>/seg.mkv, 800 x 896); the title between the screens and
the box at the upper left are put on with the GIF, so words can change without filming again.
Everything filmed is game art: it stays on this PC (..\\..\\..\\Renders)."""
import base64, io, json, os, shutil, subprocess, sys, time, zipfile
from datetime import datetime, timedelta

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))
import reel53 as R53  # noqa: E402
from reel53 import Rig53, shoot, held, GW, GH, BAND, MORE  # noqa: E402
import reelhp as RH  # noqa: E402
import rig as R  # noqa: E402
import reel5 as R5  # noqa: E402
import reel7 as R7  # noqa: E402
import chargecheck_rules as CR  # noqa: E402
from rig import W  # noqa: E402
from clips import Fighter, lead_of, dir_to  # noqa: E402
from warp import warp  # noqa: E402

VER = '0.60'
OUT = os.path.join(R.PROJ, 'Renders', 'Sizzle GIFs 0.60 2026-12-23')
RH.SHEETS = os.path.join(R.PROJ, 'Renders', 'sizzle-60 sheets')
R.WORK = os.path.join(W, 'sizzle60')
R.CLOCK0 = datetime(2026, 12, 23, 20, 30, 0)
R53.FULLS = os.path.join(R.WORK, 'fulls')
R.NATIVE = R.NATIVE.replace("'0.53'", "'%s'" % VER)
R.HOST = R.HOST.replace("'0.53'", "'%s'" % VER)
assert "'0.60'" in R.NATIVE and "'0.60'" in R.HOST
R7.VER = VER
RH.draw_option = lambda P, value: None                    # the boxes go on with the GIF
# The rig stops a page's clock at 1 s; on a busy PC the page is still loading then ("Cannot fast-forward to the past"): at 40 s here.
R.timedelta = lambda **k: timedelta(seconds=40) if k == {'seconds': 1} else timedelta(**k)
FPS = 12.5
TAKES = {}
CLOSE_W, CLOSE_H, CLOSE_Z = 48, 40, 10                   # the charge meter's close-up: game pixels, and the screen's to one of them


def take(key):
    def deco(fn):
        TAKES[key] = fn
        return fn
    return deco


class Rig60(Rig53):
    """CHARGE METER as GameView.drawCharge draws it, when meter is on."""

    def __init__(self, name, **kw):
        self.meter, self.charge_now, self.metered, self.lead_k, self.at_xy = False, (0, 0, {}), 0, 0, None
        super().__init__(name, **kw)

    def _read_ppm(self):
        img = super()._read_ppm()
        if self.meter:
            with self.lock:
                self.charge_now = CR.meters(self.d)
        return img

    def _game_into(self, pane, ox, oy, Wp, Hp):
        if not self.meter:
            return super()._game_into(pane, ox, oy, Wp, Hp)
        g = self.top
        self.top = g.copy()
        P = RH.Pic(self.top)
        st, _, ms = self.charge_now
        for k, m in ms.items():
            v = CR.look(st, m)
            if v:
                self.metered += 1
                CR.draw(P, v, P.wide)
        try:
            d = super()._game_into(pane, ox, oy, Wp, Hp)
            self._close(pane, P, ms)
            return d
        finally:
            self.top = g

    def _close(self, pane, P, ms):
        """The film's own, not the app's: the hero and the meter at twice the size, in a gold frame at the upper right."""
        if self.lead_k in ms:
            x, top = ms[self.lead_k][5:7]
            self.at_xy = (P.wide + x - CLOSE_W // 2, top - 10)
        if not self.at_xy:
            return
        x0, y0 = max(0, min(P.w - CLOSE_W, self.at_xy[0])), max(0, min(P.h - CLOSE_H, self.at_xy[1]))
        z = np.kron(P.img[y0:y0 + CLOSE_H, x0 * P.k:(x0 + CLOSE_W) * P.k:P.k], np.ones((CLOSE_Z, CLOSE_Z, 1), np.uint8))
        h, w = z.shape[:2]
        X, Y = R.TW - w - 25, 25
        pane[Y - 5:Y + h + 5, X - 5:X + w + 5] = RH.GOLD
        pane[Y:Y + h, X:X + w] = z

    def opt(self, name, on):
        with self.lock:
            self.d.opt('dual_qol_' + name, 'on' if on else 'off')
        self.events.append('%s %s at film %d' % (name, 'on' if on else 'off', self.film))


def ready(r, tab='map', film=60):
    """The page on tab with its pictures built, the game held where it is."""
    r.names(); r.heal(True)
    r.set('tab', tab)
    RH.settle(r, film)


def warped(name, m, pick=0, settle=90, tab='map', **kw):
    """Map m reached from the Potos inn's door (the lone boy), as edgewalk.py and fogcheck.py do."""
    r = Rig60(name, state='1_Potos_s1', prefs={'tab': tab}, **kw)
    r.run(5)
    with r.lock:
        got = warp(r.d, m, pick=pick, settle=settle, verbose=False)
        r.frame += settle
    r.events.append('warped to %03x (asked %03x)' % (got, m))
    assert got == m, got
    return r


def keep(r):
    """The heroes' HP full, so a walk isn't ended by a monster."""
    r.heal()


def lead(r):
    return {1: 0, 2: 1, 4: 2}.get(r.u8(0xD9) & 7, 0)


def clear(r):
    """The monsters of the room set far away (the walk is what's shown)."""
    with r.lock:
        for m in range(3, 15):
            b = 0xE000 + m * 0x200
            if r.d.u8(b) and r.d.u8(b + 0x180) < 0x80:
                r.d.poke(b + 2, 0, 0x7F, 0, 0x7F)


# ------------------------------------------------------------------ 6: the charge meter
@take('charge')
def t_charge():
    """The boy on open grass (the save has him behind a tree's blossom): a swing (grey while the gauge fills again), B
    held (blue, then gold at his weapon's highest), and let go with it in reach. One monster only, held in its place
    until it is hit (its HP full until he lets go); the others are sent away."""
    r = Rig60('charge', state='7_The_Upper_Land_s3', prefs={'tab': 'map'})
    r.meter = True
    r.run(10)
    for keys, n in (('R', 32), ('DR', 14), ('', 150)):    # short of Neko; the monsters away first, or their spells hold him
        for _ in range(n):
            clear(r); r.heal(); r.run(1, keys)
    z0 = 0xE000 + lead(r) * 512
    x, y = r.d.u16(z0 + 2), r.d.u16(z0 + 4)
    near = sorted((0, b) for b in range(0xE600, 0xFE00, 512)
                  if r.d.u8(b) and r.d.u8(b + 0x180) < 0x57 and r.d.u16(b + 0x182))
    one, X, Y = near[0][1], x + 56, y + 14

    def hold():
        with r.lock:
            for b in range(0xE600, 0xFE00, 512):
                if r.d.u8(b) and r.d.u8(b + 0x180) < 0x80:
                    if b != one:
                        r.d.poke(b + 2, 0, 0x7F, 0, 0x7F)
                        continue
                    if s['go'] is None:
                        r.d.poke(b + 0x182, r.d.u8(b + 0x184), r.d.u8(b + 0x185))
                    elif s['hit'] is None and r.d.u16(b + 0x182) < r.d.u16(b + 0x184):
                        s['hit'] = r.rec_n; r.events.append('hit %d in, for %d' % (r.rec_n, r.d.u16(b + 0x184) - r.d.u16(b + 0x182)))
                    if s['hit'] is None:
                        r.d.poke(b + 2, X & 255, X >> 8, Y & 255, Y >> 8)
    s = {'gold': None, 'go': None, 'hit': None}
    hold(); r.run(20)
    ready(r)

    def fn(i):
        r.heal(True); hold()
        if i < 9:
            return ''
        if i < 11:
            return 'B'
        if i < 14:
            return ''
        if s['go'] is not None:
            return ''
        z = 0xE000 + lead(r) * 512
        lev, top = r.u8(z + 0x1B), r.u8(z + 0x19C)
        if s['gold'] is None and top and lev >= top:
            s['gold'] = i; r.events.append('gold %d in' % i)
        if s['gold'] is None or i < s['gold'] + 16:
            return 'B'
        s['go'] = i; r.events.append('let go %d in' % i)
        return ''
    shoot(r, 8.0, [], fn)
    print('RESULT charge: %s, the meter on %d pictures' % (s, r.metered), flush=True)
    r.close()


# ------------------------------------------------------------------ 7: centered camera
def cam(name, on):
    """Down the castle hall's stairs and back up; the same buttons with CENTERED CAMERA off and on."""
    r = warped(name, 0x030, settle=150)
    r.opt('camera', on)
    clear(r); ready(r)
    ys = []

    def fn(i):
        keep(r); clear(r)
        ys.append((r.u16(0xE004), r.u16(0xAA)))
        return 'D' if 6 <= i < 86 else 'U' if 98 <= i < 178 else ''
    shoot(r, 6.0, [], fn)
    print('RESULT %s: (y, camera) %s' % (name, ys[::15]), flush=True)
    r.close()


@take('cam_off')
def t_cam_off():
    cam('cam_off', False)


@take('cam_on')
def t_cam_on():
    cam('cam_on', True)


# ------------------------------------------------------------------ 8: free running
def running(name, on):
    """Up the altar hall at a run (74 frames, to the steps); then still, as the gauge fills again, or needn't."""
    r = Rig60(name, state='7_The_Upper_Land_s1', prefs={'tab': 'map'})
    r.opt('run', on)
    r.run(30)
    ready(r)
    g = []

    def fn(i):
        g.append(r.u8(0xE1ED + lead(r) * 512))
        return '' if i < 4 else 'U' if i < 6 else 'UA' if i < 41 else ''
    shoot(r, 3.4, [], fn)
    print('RESULT %s: gauge %s' % (name, g[::6]), flush=True)
    r.close()


@take('run_off')
def t_run_off():
    running('run_off', False)


@take('run_on')
def t_run_on():
    running('run_on', True)


# ------------------------------------------------------------------ 9: MP on level up
@take('mp')
def t_mp():
    """Lofty Mountain's fight, the party one point short of a level with 3 MP or less, the monsters near on 1 HP: the
    first to fall levels all three, and MP ON LEVEL UP fills their MP."""
    r = Rig60('mp', state='13_Lofty_Mountain_pt_2_s3', prefs={'tab': 'party'})
    r.opt('mp', True)
    r.names(); r.heal(True)
    with r.lock:
        for k in range(3):
            b = 0xE000 + k * 512
            lv = r.d.u8(b + 0x181)                       # from 0: the next is lv + 2 as the game shows it
            o = 0x104B58 + 3 * lv
            need = (R.ROM[o] | R.ROM[o + 1] << 8 | R.ROM[o + 2] << 16) - 1
            r.d.poke(b + 0x18D, need & 255, need >> 8 & 255, need >> 16)
            r.d.poke(b + 0x186, min(3, r.d.u8(b + 0x187)))
            r.events.append('hero %d level %d, experience set to %d, MP %d of %d' % (k, lv + 1, need, r.d.u8(b + 0x186), r.d.u8(b + 0x187)))
        for m in range(3, 15):
            b = 0xE000 + m * 512
            if r.d.u8(b) and r.d.u8(b + 0x180) < 0x57 and r.d.u16(b + 0x182):
                r.d.poke(b + 0x182, 1, 0)
    r.set('tab', 'party')
    RH.settle(r, 75)
    bot = Fighter(r, walk=('R', 'D'), every=30, heal=False)
    seen = {}

    def fn(i):
        now = [(r.u8(0xE181 + k * 512) + 1, r.u8(0xE186 + k * 512), r.u8(0xE187 + k * 512)) for k in range(3)]
        if now != seen.get('v'):
            seen['v'] = now; r.events.append('%d in: level, MP, most %s' % (i, now))
        return bot(i)
    shoot(r, 9.0, [], fn)
    r.close()


# ------------------------------------------------------------------ 10: Flammie's world map
@take('fly')
def t_fly():
    """From over Lofty Mountain north, then B held until he lands where the page's line said."""
    r = Rig60('fly', state=os.path.join(W, 'states', 'flammie', 'try_13_Lofty_Mountain_pt_2_s3.st'), prefs={'tab': 'map'})
    ready(r, film=75)
    r.warm(18, 'U')                                       # 36 of the 168 frames north that end over a landing place
    s, up = {'down': None}, 66

    def fn(i):
        if i % 12 == 0 or i == up:
            w = r.js('__som.world()')
            r.events.append('%d in: %s' % (i, json.dumps({k: w.get(k) for k in ('x', 'y', 'line', 'to')}) if w else 'no world; map %03x' % r.u16(0xDC)))
        if i < up:
            return 'U'
        if s['down'] is None and r.u8(0x105) != 0x4B:
            s['down'] = i; r.events.append('down %d in' % i)
        return 'B' if s['down'] is None else ''
    shoot(r, 9.0, [], fn)
    print('RESULT fly: %s, map %03x %s' % (s, r.u16(0xDC), r.js('SOM.MAPS[__som.S.map]')), flush=True)
    r.close()


# ------------------------------------------------------------------ 11: the entry way's wall
def wall(name):
    """Pandora Ruins' entry way, from the left wall to the right one, on the core this process runs (SOM_DRIVE)."""
    r = warped(name, 0x0A1)
    clear(r)
    r.run(200, 'L')
    ready(r)
    was, jumps = [None], []

    def fn(i):
        keep(r); clear(r)
        with r.lock:
            q = [int(x) for x in r.d.cmd('wideinfo', True).split()]
        z = (q[4] + q[5]) % 4096
        if was[0] is not None and abs(z - was[0]) > 12:
            jumps.append((i, was[0], z))
        was[0] = z
        return 'R'
    r.warm(36, 'R')
    shoot(r, 4.0, [], fn)
    print('RESULT %s on %s: jumps %s' % (name, os.environ.get('SOM_DRIVE', 'the newest core'), jumps), flush=True)
    r.close()


@take('wall_before')
def t_wall_before():
    assert 'drive056' in os.environ.get('SOM_DRIVE', ''), 'SOM_DRIVE must be drive056'
    wall('wall_before')


@take('wall_now')
def t_wall_now():
    wall('wall_now')


# ------------------------------------------------------------------ 12: MAP in the fog
FOG = os.environ.get('FOG', '0a2')


def fog(name, seconds=8.0):
    r = Rig60(name, state=os.path.join(W, 'states', 'fog', 'fog_%s.st' % FOG), prefs={'tab': 'map'})
    clear(r); ready(r, film=45)
    at, last = [], [None]
    go = os.environ.get('FOGWALK', '---UUURR')

    def fn(i):
        keep(r); clear(r)
        v = r.js("(function(){ var s = __som.scroll(), c = __som.S.chars[__som.S.leader]; return [s && s.x, s && s.y, c && c.x, c && c.y]; })()")
        now = json.dumps(v)
        if now != last[0]:
            at.append((i, v)); last[0] = now
        return go[(i // 30) % len(go)].replace('-', '')
    shoot(r, seconds, [], fn)
    print('RESULT %s: scroll %s' % (name, at[:40]), flush=True)
    r.close()


@take('fog_before')
def t_fog_before():
    """0.59's own page, out of its source zip."""
    d = os.path.join(R.WORK, 'assets059')
    z = zipfile.ZipFile(os.path.join(R.PROJ, 'Secret of Mana Dual 0.59 source.zip'))
    for n in z.namelist():
        p = n.split('/app/assets/', 1)
        if len(p) == 2 and p[1].startswith(('link/', 'menu/')) and not n.endswith('/') and '..' not in n:
            f = os.path.join(d, p[1]); os.makedirs(os.path.dirname(f), exist_ok=True)
            open(f, 'wb').write(z.read(n))
    R.ASSETS = d
    fog('fog_before')


@take('fog_now')
def t_fog_now():
    fog('fog_now')


# ------------------------------------------------------------------ 5: screen look
LOOKS = [('off', 0), ('lcd', 1), ('crtflat', 3), ('crt', 2)]        # SETTINGS' order, OFF first; GfxRenderer's numbers
LOOK_AT = [0.0, 0.8, 2.4, 4.0, 6.0]                                 # each look's seconds of the clip


@take('scene')
def t_scene():
    """The party fighting at Lofty Mountain: the top screen (1920 x 1080) and the page's own canvas kept whole, one a GIF frame."""
    r = Rig60('scene', state='13_Lofty_Mountain_pt_2_s3', prefs={'tab': 'party'})
    ready(r, 'party', 75)
    d = os.path.join(R.WORK, 'scene', 'pics'); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    bot = Fighter(r, walk=('',), every=30)
    n, want = 0, int(round(LOOK_AT[-1] * FPS))
    for i in range(int(LOOK_AT[-1] * 30) + 6):
        r.step(bot(i))
        if n < want and i >= round(n * 30 / FPS):
            top = np.zeros((R.TH, R.TW, 3), np.uint8)
            r._game_into(top, 0, 0, R.TW, R.TH)
            Image.fromarray(top).save(os.path.join(d, 'top_%03d.png' % n), compress_level=1)
            Image.fromarray(r._canvas(r.link)).save(os.path.join(d, 'low_%03d.png' % n))
            n += 1
    print('RESULT scene: %d pictures, size %s' % (n, r.top.shape), flush=True)
    r.close()


HARNESS = """<body style="margin:0"><canvas id=v></canvas><script src="screen.js"></script><script>
var gl, uS, uK, cv = document.getElementById('v');
function init() {
  gl = cv.getContext('webgl', { alpha: false, antialias: false, preserveDrawingBuffer: true });
  function sh(t, s) { var x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw gl.getShaderInfoLog(x); return x; }
  var p = gl.createProgram();
  gl.attachShader(p, sh(gl.VERTEX_SHADER, 'attribute vec2 aPos; varying vec2 vUv; void main(){ vUv = aPos * .5 + .5; gl_Position = vec4(aPos, 0., 1.); }'));
  gl.attachShader(p, sh(gl.FRAGMENT_SHADER, 'precision highp float;\\nvarying vec2 vUv;\\nuniform vec2 uT;\\n' + SomScreen.BODY));
  gl.bindAttribLocation(p, 0, 'aPos'); gl.linkProgram(p); gl.useProgram(p); uS = gl.getUniformLocation(p, 'uS'); uK = gl.getUniformLocation(p, 'uK');
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1,1,-1,-1,1,1,1]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, 1);
  [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]].forEach(function (a) { gl.texParameteri(gl.TEXTURE_2D, a[0], a[1]); });
  return gl.getParameter(gl.MAX_TEXTURE_SIZE);
}
async function look(u, w, h, kind) {      // the picture already at the screen's size; w x h its own pixels; kind as GfxRenderer's
  var im = new Image(); im.src = u; await im.decode();
  cv.width = im.width; cv.height = im.height; gl.viewport(0, 0, im.width, im.height);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, im);
  var k = Math.max(0, Math.min(1, (Math.min(im.width / w, im.height / h) - 1.5) / 1.5));
  gl.uniform4f(uS, w, h, im.width, im.height); gl.uniform3f(uK, Math.min(kind, 2), kind === 2 ? 1 : 0, k); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  return cv.toDataURL();
}
</script>"""


def look_part(k):
    """The scene's pictures of the kth look through the app's shader, put on the Duo's two screens at full size."""
    from playwright.sync_api import sync_playwright
    name, kind = LOOKS[k]
    d, out = os.path.join(R.WORK, 'scene', 'pics'), os.path.join(R.WORK, 'scene', 'look_%s' % name)
    shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    a, b = (int(round(s * FPS)) for s in LOOK_AT[k:k + 2])
    uri = lambda im: 'data:image/png;base64,' + base64.b64encode((lambda f: (im.save(f, 'PNG', compress_level=1), f.getvalue())[1])(io.BytesIO())).decode()
    back = lambda u: Image.open(io.BytesIO(base64.b64decode(u.split(',', 1)[1]))).convert('RGB')
    with sync_playwright() as p:
        br = p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = br.new_page()
        pg.set_content(HARNESS.replace('<script src="screen.js"></script>', '<script>%s</script>' % open(os.path.join(R.LINKPAGE, 'screen.js')).read()))
        if kind:
            pg.evaluate('init()')
        for n in range(a, b):
            top = Image.open(os.path.join(d, 'top_%03d.png' % n)).convert('RGB')
            low = Image.open(os.path.join(d, 'low_%03d.png' % n)).convert('RGB')
            lw, lh = low.size
            low = low.resize((R.BW, R.BH), Image.NEAREST)
            if kind:
                pic = top.crop((0, 2, R.TW, 1078))                    # the picture's own rectangle: 400 x 224 as wide as the screen
                top = Image.new('RGB', top.size); top.paste(back(pg.evaluate('a => look(a[0], a[1], a[2], a[3])', [uri(pic), 400, 224, kind])), (0, 2))
                low = back(pg.evaluate('a => look(a[0], a[1], a[2], a[3])', [uri(low), lw, lh, kind]))
            top.save(os.path.join(out, 'top_%03d.png' % n), compress_level=1); low.save(os.path.join(out, 'low_%03d.png' % n), compress_level=1)
        br.close()
    print('RESULT look %s: %d pictures' % (name, b - a), flush=True)


CLOSE = (450, 330, 380, 175)                               # where the close-up looks: the top screen's x, y; the lower one's


def look_seg():
    """The four parts as one take: OFF, LCD and CRT FLAT close up, pixel for pixel (scaled down, the grid and the scanlines
    would turn to moire), CRT CURVED whole, so its bend shows."""
    d = os.path.join(R.WORK, 'look'); os.makedirs(d, exist_ok=True)
    bg = R.backdrop() if hasattr(R, 'backdrop') else None
    if bg is None:
        import reel2
        bg = reel2.flat_backdrop('second')
    base = Image.fromarray(np.asarray(bg)).resize((800, 896), Image.BOX)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '800x896', '-r', str(FPS), '-i', '-', '-c:v', 'libx264rgb',
                          '-qp', '0', '-preset', 'ultrafast', os.path.join(d, 'seg.mkv')], stdin=subprocess.PIPE)
    x, y, lx, ly = CLOSE
    for k, (name, kind) in enumerate(LOOKS):
        a, b = (int(round(s * FPS)) for s in LOOK_AT[k:k + 2])
        for n in range(a, b):
            top, low = (Image.open(os.path.join(R.WORK, 'scene', 'look_' + name, '%s_%03d.png' % (w, n))) for w in ('top', 'low'))
            if kind == 2:
                top, low = top.resize((768, 432), Image.LANCZOS), low.resize((512, 384), Image.LANCZOS)
            else:
                top, low = top.crop((x, y, x + 768, y + 432)), low.crop((lx, ly, lx + 512, ly + 384))
            f = base.copy(); f.paste(top, (16, 16)); f.paste(low, (R.LX * 2 // 5, R.LY * 2 // 5))
            if n % 12 == 6:
                os.makedirs(R53.FULLS, exist_ok=True); f.save(os.path.join(R53.FULLS, 'look_%03d.png' % n))
            p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait()
    print('RESULT look: %d frames' % int(round(LOOK_AT[-1] * FPS)), flush=True)


# ------------------------------------------------------------------ the GIFs
LAV, GREEN = (0xC8, 0xC8, 0xE0), (0x58, 0xD8, 0x50)
UNDER = 72                                                 # a box's rows further down: clear of the game's own message window
SIDE = (208, 384)                                          # clip 7: the 384 columns of the top screen each half shows
# key: (file, title, [(take, from s, to s)], [(from s, to s, the box's line, its value, colour, x, y)])  the seconds of the clip
CLIPS = {
    'look': ('05 Screen look', 'Screen look', [('look', 0, 6.0)],
             [(LOOK_AT[0], LOOK_AT[1], 'SCREEN LOOK', 'OFF', LAV, 0, UNDER), (LOOK_AT[1], LOOK_AT[2], 'SCREEN LOOK', 'LCD GRID', RH.GOLD, 0, UNDER),
              (LOOK_AT[2], LOOK_AT[3], 'SCREEN LOOK', 'CRT FLAT', RH.GOLD, 0, UNDER), (LOOK_AT[3], 99, 'SCREEN LOOK', 'CRT CURVED', RH.GOLD, 0, UNDER)]),
    'charge': ('06 Charge meter', 'Charge meter', [('charge', 0.1, 6.1)], [(0, 99, 'CHARGE METER', 'ON', GREEN, 0)]),
    'camera': ('07 Centered camera', 'Centered camera', [('cam_off', 0, 6.0), ('cam_on', 0, 6.0)],
               [(0, 99, 'CENTERED CAMERA', 'OFF', LAV, 0), (0, 99, 'CENTERED CAMERA', 'ON', GREEN, 386)]),
    'run': ('08 Free running', 'Free running', [('run_off', 0.1, 3.1), ('run_on', 0.1, 3.1)],
            [(0, 3.0, 'FREE RUNNING', 'OFF', LAV, 0), (3.0, 99, 'FREE RUNNING', 'ON', GREEN, 0)]),
    'mp': ('09 MP on level up', 'MP on level up', [('mp', 2.8, 8.8)], [(0, 99, 'MP ON LEVEL UP', 'ON', GREEN, 0, UNDER)]),
    'fly': ("10 Flammie's world map", "Flammie's world map", [('fly', 0.7, 6.7)], []),
    'wall': ('11 Fixed - shifting wall', 'Fixed: shifting wall', [('wall_before', 0.5, 3.5), ('wall_now', 0.5, 3.5)],
             [(0, 3.0, 'BEFORE', 'v0.56', LAV, 0), (3.0, 99, 'NOW', 'v0.60', GREEN, 0)]),
    'fog': ('12 Fixed - jumping mini-map', 'Fixed: jumping mini-map', [('fog_before', 3.4, 6.4), ('fog_now', 3.4, 6.4)],
            [(0, 3.0, 'BEFORE', 'v0.59', LAV, 0), (3.0, 99, 'NOW', 'v0.60', GREEN, 0)]),
}
SETS = [(FPS, 255, 20), (FPS, 200, 30), (FPS, 160, 40), (FPS, 128, 60), (10, 160, 50), (10, 128, 60), (10, 96, 80), (10, 64, 120)]     # fps, colours, gifsicle's --lossy


def box_png(clip, i, head, value, col, x, y=0):
    """The setting's box, as ENEMY HP's GIF had it: the bosses' box and letters, 2 px a dot, at the top screen's upper left."""
    w = max(RH.H.tight_w(s) for s in (head, value)) + 2 * RH.PAD
    h = RH.ROW
    P = RH.Pic(np.zeros((h, w, 3), np.uint8)); P.k, P.w = 1, w
    bg = (0x10, 0x10, 0x18)
    P.box(0, 0, w, h, bg)
    for r in ((0, 0, w, 1), (0, h - 1, w, h), (0, 0, 1, h), (w - 1, 0, w, h)):
        P.box(*r, RH.GOLD)
    RH.text_tight(P, head, RH.PAD - 1, RH.NAME_Y, RH.WHITE)
    RH.text_tight(P, value, RH.PAD - 1, RH.LINE_Y, col)
    a = np.where((P.img == bg).all(2), 0xDC, 255).astype(np.uint8)
    b = np.kron(np.dstack([P.img, a]), np.ones((2, 2, 1), np.uint8))
    pic = np.zeros((GH, GW, 4), np.uint8)
    pic[24 + y:24 + y + 2 * h, 24 + x:24 + x + 2 * w] = b
    fn = os.path.join(R.WORK, 'gif', 'box_%s_%d.png' % (clip, i))
    Image.fromarray(pic).save(fn)
    return fn


def title_png(clip, title):
    pic = np.zeros((GH, GW, 4), np.uint8)
    k = 3
    R53.lettering(title, k, pic, (GW - len(title) * 8 * k) // 2, BAND + MORE // 2 - 6 * k - 1)
    fn = os.path.join(R.WORK, 'gif', 'title_%s.png' % clip)
    Image.fromarray(pic).save(fn)
    return fn


def graph(clip, fps, cut=None):
    """ffmpeg's inputs and filter: the takes cut and joined (clip 7: side by side), the band's rows, the title, the boxes.
    cut: (parts, boxes) in place of the clip's own."""
    title = CLIPS[clip][1]
    parts, boxes = cut or CLIPS[clip][2:]
    src, f = [], []
    for t, a, b in parts:
        src += ['-i', os.path.join(R.WORK, t, 'seg.mkv')]
    n = len(parts)
    for i, (t, a, b) in enumerate(parts):
        f.append('[%d:v]trim=%.3f:%.3f,setpts=PTS-STARTPTS,fps=%s%s[t%d];' % (i, a, b, fps, ',tpad=stop_mode=clone:stop_duration=%s' % HOLD[clip] if cut and clip in HOLD else '', i))
    both = clip == 'camera' or cut and clip == 'run'       # off on the left, on on the right
    if both:
        x, w = SIDE
        if clip == 'run':                                 # each one's own gauge, twice the size, over the foot of its half
            for i in (0, 1):
                f.append('[t%d]split[t%dw][g];[g]crop=154:38:168:396,scale=iw*2:-1:flags=neighbor,pad=iw+4:ih+4:2:2:color=0xF8D048,pad=%d:ih:%d:0:color=0x101018[g2];'
                         '[t%dw][g2]overlay=%d:358[t%d];' % (i, i, w + 4, (w + 4 - 312) // 2, i, x - 2, i))
        f.append('[t1]split[on][k];[t0]crop=%d:432:%d:16[lh];[on]crop=%d:432:%d:16[rh];' % (w - 2, x, w - 2, x + 2))
        f.append('[k][lh]overlay=16:16[k1];[k1][rh]overlay=%d:16[k2];[k2]drawbox=x=%d:y=16:w=4:h=432:color=0xF8D048:t=fill[j];' % (18 + w, 14 + w))
    else:
        f.append('%sconcat=n=%d:v=1:a=0[j];' % (''.join('[t%d]' % i for i in range(n)), n) if n > 1 else '[t0]null[j];')
    if clip == 'run' and not both:                        # the leader's own gauge from the game's HUD, twice the size at the upper right
        f.append('[j]split[k][h];[h]crop=154:38:168:396,scale=iw*2:-1:flags=neighbor,pad=iw+4:ih+4:2:2:color=0xF8D048[h2];[k][h2]overlay=784-8-w:24[j];')
    f.append('[j]split[u][l];[u]crop=%d:%d:0:0,pad=%d:%d:0:0:color=0x0C1615[u2];' % (GW, BAND, GW, BAND + MORE))
    f.append('[l]crop=%d:%d:0:%d[l2];[u2][l2]vstack[v0];' % (GW, 896 - BAND, BAND))
    src += ['-i', title_png(clip, title)]
    f.append('[v0][%d:v]overlay=0:0:format=rgb[v1]' % n)
    for i, (a, b, head, value, col, *xy) in enumerate(boxes):
        src += ['-i', box_png(clip, i, head, value, col, *xy)]
        f.append(";[v%d][%d:v]overlay=0:0:format=rgb:enable='gte(t,%.3f)*lt(t,%.3f)'[v%d]" % (i + 1, n + 1 + i, a - 0.001, b - 0.001, i + 2))
    return src, ''.join(f), '[v%d]' % (len(boxes) + 1), n + 1 + len(boxes)


def make_gif(clip):
    d = os.path.join(R.WORK, 'gif'); os.makedirs(d, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    pal, raw, out = (os.path.join(d, clip + e) for e in ('_pal.png', '_raw.gif', '.gif'))
    q = ['ffmpeg', '-v', 'error', '-y', '-threads', '2']
    for fps, cols, lossy in SETS:
        src, f, last, n = graph(clip, fps)
        subprocess.check_call(q + src + ['-filter_complex', f + ';%spalettegen=stats_mode=full:max_colors=%d' % (last, cols), pal])
        subprocess.check_call(q + src + ['-i', pal, '-filter_complex', f + ';%s[%d:v]paletteuse=dither=none:diff_mode=rectangle' % (last, n), '-loop', '0', raw])
        subprocess.check_call(['gifsicle', '--no-warnings', '-O3', '--lossy=%d' % lossy, '--loopcount=forever', raw, '-o', out])
        size = os.path.getsize(out)
        if size <= R5.MAX_BYTES:
            break
    im = Image.open(out); ms = 0
    for i in range(im.n_frames):
        im.seek(i); ms += im.info.get('duration', 0)
    shutil.copy(out, os.path.join(OUT, CLIPS[clip][0] + '.gif'))
    print('GIF %s.gif: %d x %d, %.1f s, %s fps, %d colours, lossy %d, %.2f MB%s' % (CLIPS[clip][0], im.size[0], im.size[1], ms / 1000.0, fps, cols, lossy, size / 1048576.0,
                                                                                   '' if size <= R5.MAX_BYTES else ' (OVER the limit)'), flush=True)


# ------------------------------------------------------------------ the one GIF
ALL_NAME = "Secret of Mana Dual 0.60 - what's new"
ALL = {                                                    # each clip's kept stretches: its own moment, at about 4 s
    'look': [('look', 0.2, 0.8), ('look', 0.8, 1.8), ('look', 2.4, 3.4), ('look', 4.0, 5.2)],
    'charge': [('charge', 0.2, 5.8)],
    'camera': [('cam_off', 1.6, 3.2), ('cam_on', 1.6, 3.2)],
    'run': [('run_off', 0.4, 3.2), ('run_on', 0.4, 3.2)],
    'mp': [('mp', 3.6, 7.8)],
    'fly': [('fly', 2.6, 6.2)],
    'wall': [('wall_before', 1.2, 3.2), ('wall_now', 1.2, 3.2)],
    'fog': [('fog_before', 4.2, 5.8), ('fog_now', 4.2, 5.8)],
}
HOLD = {'camera': 0.9}                                      # seconds the last picture stays: how much farther ahead it shows
# fps, colours, gifsicle's --lossy, each smaller than the one before: the fps go before the colours (64 turn the small faces grey)
STEPS = [(FPS, 255, 20), (FPS, 160, 40), (FPS, 128, 60), (10, 128, 60), (10, 96, 80), (8, 128, 60), (8, 96, 80), (8, 80, 110), (8, 64, 160)]
OWN = {'look': [(FPS, 255, 20), (10, 255, 20), (8, 255, 20)]}   # fewer colours tint the panel's greys, and here the picture is the point


def steps(clip):
    return OWN.get(clip, STEPS)


def all_cut(clip):
    """(parts, boxes) for graph: a box a stretch where the clip has several, else its own from start to end."""
    parts, boxes, t, out = ALL[clip], CLIPS[clip][3], 0.0, []
    if clip == 'run':
        return parts, [(0, 99) + tuple(b[2:5]) + (x,) for b, x in zip(boxes, (0, 386))]
    if clip == 'camera' or len(boxes) < 2:
        return parts, boxes
    for (_, a, b), box in zip(parts, boxes):
        out.append((t, t + b - a) + tuple(box[2:])); t += b - a
    return parts, out[:-1] + [(out[-1][0], 99) + out[-1][2:]]


def small(clip, step, plan):
    fps, cols, lossy = steps(clip)[step]
    d = os.path.join(R.WORK, 'all'); os.makedirs(d, exist_ok=True)
    pal, raw, out = (os.path.join(d, '%s_%d%s' % (clip, step, e)) for e in ('_pal.png', '_raw.gif', '.gif'))
    q = ['ffmpeg', '-v', 'error', '-y', '-threads', '2']
    if clip == 'open':
        src = ['-loop', '1', '-r', str(fps), '-t', str(R53.OPEN_S), '-i', os.path.join(R.WORK, 'open.png')]
        f, last, n = '[0:v]null[o]', '[o]', 1
    else:
        src, f, last, n = plan[clip, fps]
    key = json.dumps([src, f, steps(clip)[step], [os.path.getmtime(v) for v in src if v.endswith('seg.mkv')]])
    if os.path.exists(out) and os.path.exists(out + '.key') and open(out + '.key').read() == key:
        return out                                        # made before, from the same cut of the same take
    subprocess.check_call(q + src + ['-filter_complex', f + ';%spalettegen=stats_mode=full:max_colors=%d' % (last, cols), pal])
    subprocess.check_call(q + src + ['-i', pal, '-filter_complex', f + ';%s[%d:v]paletteuse=dither=none:diff_mode=rectangle' % (last, n), '-loop', '0', raw])
    subprocess.check_call(['gifsicle', '--no-warnings', '-O3', '--lossy=%d' % lossy, raw, '-o', out])
    open(out + '.key', 'w').write(key)
    return out


def make_all():
    """The tree opening (DUAL v0.60, Patch Notes) and the eight clips. Every clip is made at every step, then the one
    that saves the most is taken a step down until the whole is under Discord's limit, so the still ones keep their colours."""
    from concurrent.futures import ThreadPoolExecutor
    R53.TITLES['open'] = 'DUAL v' + VER
    R53.opening()
    # graph writes the title's and the boxes' pictures: before the encodes start, or one reads a picture another is writing
    plan = {(c, fps): graph(c, fps, all_cut(c)) for c in ALL for fps in {st[0] for st in steps(c)}}
    jobs = [(c, k) for c in ALL for k in range(len(steps(c)))]
    with ThreadPoolExecutor(10) as ex:
        made = dict(zip(jobs, ex.map(lambda j: small(*j, plan), jobs)))
    first = small('open', 0, plan)
    at, final = {c: 0 for c in ALL}, os.path.join(R.WORK, 'all', 'all.gif')
    size = lambda c, k=0: os.path.getsize(made[c, at[c] + k])
    while True:                                           # joined each time: every picture gets its own colours then, 768 bytes more
        subprocess.check_call(['gifsicle', '--no-warnings', '--loopcount=forever', first] + [made[c, at[c]] for c in ALL] + ['-o', final])
        left = [c for c in ALL if at[c] < len(steps(c)) - 1]
        if os.path.getsize(final) <= R5.MAX_BYTES or not left:
            break
        c = max(left, key=lambda c: (size(c) - size(c, 1)) / (at[c] + 1.0))
        at[c] += 1
    im = Image.open(final); ms = 0
    for i in range(im.n_frames):
        im.seek(i); ms += im.info.get('duration', 0)
    for c in ALL:
        print('    %-7s %s fps, %d colours, lossy %d: %.2f MB   (at each step: %s)' % ((c,) + steps(c)[at[c]] + (size(c) / 1048576.0, ' '.join('%.1f' % (os.path.getsize(made[c, k]) / 1048576.0) for k in range(len(steps(c)))))))
    n = os.path.getsize(final)
    shutil.copy(final, os.path.join(OUT, ALL_NAME + '.gif'))
    print('GIF %s.gif: %d x %d, %.1f s, %d bytes%s' % (ALL_NAME, im.size[0], im.size[1], ms / 1000.0, n, '' if n <= R5.MAX_BYTES else ' (OVER the limit)'), flush=True)


if __name__ == '__main__':
    a, bad = sys.argv[1:], 0
    while a:
        k, t0 = a.pop(0), time.time()
        try:
            if k == 'look':
                look_part(int(a.pop(0)))
            elif k == 'lookseg':
                look_seg()
            elif k == 'gif':
                make_gif(a.pop(0))
            elif k == 'all':
                make_all()
            else:
                TAKES[k]()
        except Exception as e:                            # noqa: BLE001
            import traceback
            traceback.print_exc(); bad = 1
            print('%s FAILED: %s' % (k, e), flush=True)
        print('%s took %.0f s' % (k, time.time() - t0), flush=True)
    sys.exit(bad)
