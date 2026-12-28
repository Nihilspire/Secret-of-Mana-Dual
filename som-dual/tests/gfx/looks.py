#!/usr/bin/env python3
"""SCREEN LOOK on the two pages (Dual 0.59; som-link/page/screen.js), in Chromium's WebGL:
  - off: nothing is laid over the page, and it draws as before;
  - LCD GRID, CRT CURVED, CRT FLAT: the look drawn over the whole page, about as bright as it is without, the pattern there;
  - real taps where things are seen, on the curved glass too: every row of the menu's GRAPHICS page, the Link page's tabs;
  - changed while the page runs (window.onScreen), and off again;
  - with no WebGL the page's own canvas is simply seen;
  - the Link (no N.screen) never makes the canvas.
    python3 tests/gfx/looks.py OUT        (OUT holds game art: under Renders). Build first: the menu takes app/assets/link's copy"""
import io, os, sys
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); TESTS = os.path.dirname(HERE); sys.path.insert(0, TESTS)
from page_live_server import Server  # noqa: E402
OUT = os.path.abspath(sys.argv[1]); os.makedirs(OUT, exist_ok=True); fails = []; n = 0
GL = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']


def ok(c, what):
    global n
    n += 1
    if not c:
        fails.append(what); print('FAIL', what, flush=True)


def pic(pg, name=None):
    b = pg.screenshot()
    if name:
        open(os.path.join(OUT, name + '.png'), 'wb').write(b)
    return np.array(Image.open(io.BytesIO(b)).convert('RGB')).astype(float)


LIGHT = []


def light(p):
    """The light a screen gives for these pixels, not their values: a look's dark lines take off more of the one than of the other
    (by their values 0.59's CRT looks were right; they gave a ninth more light than the picture without)."""
    return float((((p / 255 + .055) / 1.055) ** 2.4).mean())


def seen(x, y, curved):
    """Where the canvas point x, y (0..1) is seen through the curve: SomScreen.from undone."""
    if not curved:
        return x, y
    u, v = x * 2 - 1, y * 2 - 1; a, b = u, v
    for _ in range(12):
        a, b = u / (1 + .028 * b * b), v / (1 + .045 * a * a)
    return a * .5 + .5, b * .5 + .5


BOXES = """(function(){ var a = document.getElementById('screen').getBoundingClientRect(), b = document.getElementById('c').getBoundingClientRect();
  return Math.abs(a.left - b.left) + Math.abs(a.top - b.top) + Math.abs(a.width - b.width) + Math.abs(a.height - b.height); })()"""


def judge(pg, tag, base, kind, name):
    p = pic(pg, name)
    ok(pg.evaluate('SomScreen.showing()'), tag + ': the look shows')
    ok(pg.evaluate(BOXES) < 1, tag + ': over the whole page')
    r = light(p) / light(base); LIGHT.append((r, tag))
    ok(.85 < r < 1.15, '%s: %.2f times the light' % (tag, r))
    ok(np.abs(p - base).mean() > 2, tag + ': a pattern is there')
    if kind == 'crt':
        ok(p[0, 0].max() < 12, tag + ': the corner is past the glass')


SET = "!!JSON.parse(Host.info()).settings.%s"


def changed(pg, key, was):
    """The switch is no longer what it was, within 1.5 s (a busy PC)."""
    for _ in range(50):
        if pg.evaluate(SET % key) != was: return True
        pg.wait_for_timeout(30)
    return False


ROWS = (('SUN RAYS', 'gfxRays'), ('DAPPLED SUNLIGHT', 'gfxDapple'), ('CLOUD SHADE', 'gfxCloud'), ('WEATHER', 'gfxWeather'), ('HEAT HAZE', 'gfxHeat'), ('AMBIENT PARTICLES', 'gfxParticles'), ('WATER EFFECTS', 'gfxWater'),
        ('SHADOWS', 'gfxShadow'), ('GLOW', 'gfxGlow'), ('MAGIC LIGHTING', 'gfxMagic'), ('DEPTH BLUR', 'gfxBlur'), ('LAYER DEPTH', 'gfxDepth'), ('COLOR AND VIGNETTE', 'gfxColor'))


def row(pg, label):
    """Where a row is drawn. The page scrolls where fifteen don't fit (0.66): the cursor is taken there, which brings it in sight."""
    for _ in range(40):
        L = pg.evaluate('(refresh(), __menu.layout())'); b = [x for x in L['buttons'] if x['label'] == label][0]
        if b['sel'] and b['box']: return L, b['box']
        pg.evaluate("window.pad('down')")
    raise SystemExit('no row ' + label)


def menu(pw):
    fn = os.path.join(TESTS, 'menushots.py'); src = open(fn, encoding='utf8').read(); ns = {'__file__': fn, '__name__': 'm'}
    exec(compile(src[:src.index('errors = []')], fn, 'exec'), ns)          # its Host mock and server
    url = 'http://127.0.0.1:%d/menu/index.html' % ns['PORT']
    br = pw.chromium.launch(args=GL)
    for w, h in ((1200, 675), (960, 640)):
        pg = br.new_page(viewport={'width': w, 'height': h}); err = []; pg.on('pageerror', lambda e: err.append(str(e)))
        pg.add_init_script(ns['MOCK']); pg.goto(url); pg.wait_for_timeout(700)
        pg.evaluate("window.__mode = 'pause'; show('pause'); __menu.go('graphics')"); pg.wait_for_timeout(250); base = pic(pg)
        ok(not pg.evaluate("!!document.getElementById('screen')"), 'menu %d: off, nothing laid over it' % w)
        for kind in ('lcd', 'crt', 'crtflat'):
            tag = 'menu %dx%d %s' % (w, h, kind)
            pg.evaluate("Host.set('screen', '%s'); refresh()" % kind); pg.wait_for_timeout(250)
            judge(pg, tag, base, kind, 'menu %d %s' % (w, kind))
            for label, key in ROWS:
                L, b = row(pg, label)
                for fx, fy in ((.04, .15), (.96, .85)):          # by its corners, where the bend counts
                    x, y = seen((b[0] + b[2] * fx) / L['W'], (b[1] + b[3] * fy) / L['H'], kind == 'crt')
                    was = pg.evaluate(SET % key); pg.mouse.click(x * w, y * h)
                    ok(changed(pg, key, was), '%s: a tap on %s' % (tag, label))
            row(pg, 'SUN RAYS')
        # the driver takes the context away: the page itself, taps unbent; given back, the look again
        pg.evaluate("Host.set('screen', 'crt'); refresh()"); pg.wait_for_timeout(200)
        pg.evaluate("window.__lose = document.getElementById('screen').getContext('webgl').getExtension('WEBGL_lose_context'); __lose.loseContext()"); pg.wait_for_timeout(300)
        ok(not pg.evaluate('SomScreen.showing()') and pic(pg).mean() > base.mean() * .7, 'menu %d: context lost, the page itself is seen' % w)
        L = pg.evaluate('__menu.layout()'); b = [x['box'] for x in L['buttons'] if x['label'] == 'SUN RAYS'][0]; was = pg.evaluate(SET % 'gfxRays')
        pg.mouse.click((b[0] + 3) / L['W'] * w, (b[1] + 2) / L['H'] * h); pg.wait_for_timeout(30); ok(pg.evaluate(SET % 'gfxRays') != was, 'menu %d: context lost, a tap where the row is' % w)
        pg.evaluate('__lose.restoreContext()'); pg.wait_for_timeout(300); pg.evaluate('refresh()'); pg.wait_for_timeout(200)
        judge(pg, 'menu %d: context back' % w, base, 'crt', None)
        pg.evaluate("Host.set('screen', 'off'); refresh()"); pg.wait_for_timeout(250)
        ok(not pg.evaluate('SomScreen.showing()') and pg.evaluate("document.getElementById('screen').style.display") == 'none', 'menu %d: off again' % w)
        pg.evaluate("Host.set('screen', 'crt'); Host.set('gfxCant', 'NEEDS ANDROID 10'); refresh()"); pg.wait_for_timeout(200)
        ok(not pg.evaluate('SomScreen.showing()'), 'menu %d: no look where the game can have none' % w); pic(pg, 'menu %d cannot' % w)
        ok(not err, 'menu %d: no script errors %s' % (w, err)); pg.close()
    br.close()
    br = pw.chromium.launch(args=['--disable-gpu', '--disable-3d-apis'])
    pg = br.new_page(viewport={'width': 960, 'height': 540}); err = []; pg.on('pageerror', lambda e: err.append(str(e)))
    pg.add_init_script(ns['MOCK']); pg.goto(url); pg.wait_for_timeout(500); a = pic(pg)
    pg.evaluate("Host.set('screen', 'crt'); refresh()"); pg.wait_for_timeout(300)
    ok(not pg.evaluate('SomScreen.showing()') and not err and pic(pg).mean() > a.mean() * .7, 'no WebGL: the page itself is seen %s' % err); br.close()
    ns['srv'].shutdown()


def link(pw, dual):
    srv = Server(link=not dual)
    try:
        srv.load_state('7_The_Upper_Land_s3'); br = pw.chromium.launch(args=GL)
        mock = srv.mock + ("\nwindow.Native.screen = function(){ return 'off'; };\n" if dual else '')
        for w, h in ((640, 480), (277, 468)):
            pg = br.new_page(viewport={'width': w, 'height': h}, device_scale_factor=2); err = []; pg.on('pageerror', lambda e: err.append(str(e)))
            pg.add_init_script(mock); pg.goto('http://127.0.0.1:%d/index.html' % srv.port); pg.wait_for_timeout(300)
            if not dual:
                pg.evaluate("__som.set('screen', 'run')")
            pg.evaluate("__som.set('tab', 'party')"); pg.wait_for_timeout(900); base = pic(pg)
            tag = '%s %dx%d' % ('Dual' if dual else 'Link', w, h)
            ok(not pg.evaluate("!!document.getElementById('screen')"), tag + ': off, nothing laid over it')
            if not dual:
                ok(pg.evaluate('typeof window.onScreen') == 'undefined', tag + ': no hook in the Link')
                ok(not err and not pg.evaluate('__som.info().drawErr'), tag + ': no errors'); pg.close(); continue
            for kind in ('lcd', 'crt', 'crtflat'):
                pg.evaluate("onScreen('%s'); __som.set('tab', 'party')" % kind); pg.wait_for_timeout(300)
                judge(pg, tag + ' ' + kind, base, kind, 'link %d %s' % (w, kind))
                for tab in ('gear', 'skill', 'party'):
                    v = pg.evaluate("__som.runTour && document.getElementById('c') ? [document.getElementById('c').width, document.getElementById('c').height] : null")
                    hs = [x if isinstance(x, list) else [x['x'], x['y'], x['w'], x['h'], x.get('label')] for x in pg.evaluate('__som.hits()')]
                    # the tabs: the row of boxes at the page's foot, MAP PARTY GEAR SKILL FF from the left
                    row = sorted([x for x in hs if x[1] + x[3] >= v[1] - 1 and x[1] > v[1] * .8]); b = row[['map', 'party', 'gear', 'skill'].index(tab)]
                    x, y = seen((b[0] + b[2] * .1) / v[0], (b[1] + b[3] * .15) / v[1], kind == 'crt')
                    pg.mouse.click(x * w, y * h); pg.wait_for_timeout(120)
                    ok(pg.evaluate('__som.info().tab') == tab, '%s %s: a tap on %s (%s)' % (tag, kind, tab, pg.evaluate('__som.info().tab')))
            pg.evaluate("onScreen('off')"); pg.wait_for_timeout(200); ok(not pg.evaluate('SomScreen.showing()'), tag + ': off again')
            ok(not err and not pg.evaluate('__som.info().drawErr'), '%s: no errors %s' % (tag, err)); pg.close()
        br.close()
    finally:
        e = srv.close(); ok(not e, 'server: %s' % e)


with sync_playwright() as pw:
    menu(pw); link(pw, True); link(pw, False)
print('the light: %.2f (%s) to %.2f (%s) times what it is without' % (*min(LIGHT), *max(LIGHT)))
print('SCREEN LOOK on the pages: %d checks, %d failed' % (n, len(fails)))
sys.exit(1 if fails else 0)
