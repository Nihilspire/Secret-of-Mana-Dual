#!/usr/bin/env python3
"""The launcher and pause menu (app/assets/menu, with the page's kit the build copies into app/assets/link) in headless
Chromium, with a Host mock that serves the player's ROM: every page at a 16:9 screen (960 x 540 CSS: the Retroid Pocket
Duo's top screen is 1920 x 1080 at 369 dpi, 832 x 468 CSS, the same shape, so the same 398 x 224 layout), a 4:3 one and a
portrait one. Checks there are no script errors and that the game's kit was built. Text that doesn't fit: tests/textfit.py.
    python3 tests/menushots.py OUTDIR       (pictures hold game art: keep them under ..\\Renders)
"""
import base64, http.server, json, os, sys, threading
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dualdrive import W  # noqa: E402
from rapics import made_up_png  # noqa: E402

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
ASSETS = os.path.join(HERE, '..', 'app', 'assets')
ROM = open(os.path.join(W, 'rom', 'som.sfc'), 'rb').read()


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ASSETS, **k)

    def log_message(self, *a):
        pass

    def do_GET(self):   # 0.34: made-up badges (not RetroAchievements' own) for the ACHIEVEMENTS page
        if self.path.startswith('/ra-test/'):
            b = made_up_png(self.path)
            self.send_response(200)
            self.send_header('Content-Type', 'image/png')
            self.send_header('Content-Length', str(len(b)))
            self.end_headers()
            self.wfile.write(b)
            return
        super().do_GET()


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
PORT = srv.server_address[1]
# Binds.describe()'s defaults (0.45: pad keys first, then a keyboard's; "pad" the controller's count)
_F = [('UP', ['D-PAD UP']), ('DOWN', ['D-PAD DOWN']), ('LEFT', ['D-PAD LEFT']), ('RIGHT', ['D-PAD RIGHT']), ('B', ['B', 'Z']),
      ('A', ['A', 'X']), ('Y', ['Y', 'A']), ('X', ['X', 'S']), ('L', ['L1', 'Q']), ('R', ['R1', 'W']),
      ('SELECT', ['SELECT', 'R SHIFT']), ('START', ['START', 'ENTER']), ('MENU', ['MODE', 'ESC']), ('FAST', ['R3', 'TAB']),
      ('SAVE', ['L2', 'F5']), ('LOAD', ['R2', 'F7']), ('LINK PANEL', ['L3'])]
BINDS = [{'name': n, 'keys': k, 'pad': 1} for n, k in _F] + [{'name': 'COMBO KEY', 'head': 'COMBOS', 'keys': ['L3'], 'pad': 1}] + [
    {'name': n, 'keys': [k], 'pad': 1} for n, k in (('SAVE SLOT 1', 'L3 & L1'), ('LOAD SLOT 1', 'L3 & L2'), ('REWIND', 'L3 & X'),
                                                     ('FAST FORWARD', 'L3 & R1'))]
MOCK = """
(function(){
  var ROM = '%s';
  function bytes(b){ var s = atob(b), u = new Uint8Array(s.length); for (var i=0;i<s.length;i++) u[i]=s.charCodeAt(i); return u; }
  var rom = bytes(ROM);
  function b64(u){ var s=''; for (var i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); return btoa(s); }
  window.__mode = 'launcher';
  try { localStorage.setItem('somd.tour', '1'); } catch (e) {}     // the launcher's tour (0.30): tests/tourcheck.py
  // CONTROLLER BUTTONS as Binds.describe() gives the defaults since 0.45 (the controller's keys first, "pad" of them)
  window.__binds = %s;
  var settings = {wide:true, overclock:true, allies:true, touch:'auto', padOpacity:70, layout:'second', split:'auto', audio:true, devUnlock:true};
  window.Host = {
    info: function(){ return JSON.stringify({version:'0.1', mode: window.__mode, rom:{present:true, ok:true, crc:'d0176b24', name:'som.sfc'}, auto: true,
      saves: window.__saves === undefined ? 2 : window.__saves,                                  // 0.51: SAVE FILE (files 1 and 3, 2, none)
      saveFiles: {0: 0, 1: 2, 2: 5}[window.__saves === undefined ? 2 : window.__saves],
      settings: settings, slots:[{n:1,time:Date.now()-3600e3},{n:2,time:0},{n:3,time:0},{n:4,time:0}], screens:{how: window.__how || 'external'}, linkShown:true,
      ra:{on:true, user:'PLAYER', points:'125', saved:'PLAYER', state:'in', err:'', game:'Secret of Mana', unlocked:'1', total:'85',
          loading:false, noSet:false, gameErr:''}}); },
    // 0.33: RetroAchievements, a set loaded (made-up entries, Ra.achievementsJson's shape)
    raOn: function(){}, raLogin: function(){}, raLogout: function(){},
    // 0.34: badges and the icon as the tests' made-up /ra-test/ pictures (the app gives file:// ones); one not fetched yet
    raList: function(){ return JSON.stringify({title:'Secret of Mana', icon:'/ra-test/g_1.png', unlocked:1, total:85, points:10, pointsTotal:800, unsupported:0, list:[
      {b:5,id:1,pts:10,title:'Sample: a recent unlock',desc:'Made up.',prog:'',pct:0,time:1764856800,type:2,rarity:41.5,badge:'/ra-test/b_1.png'},
      {b:7,id:2,pts:5,title:'Sample: almost there',desc:'Made up, counting.',prog:'480/600',pct:80,time:0,type:0,rarity:12.25,badge:'/ra-test/b_2.png'},
      {b:1,id:3,pts:25,title:'Sample: a locked one with a title long enough to wrap',desc:'A made-up description long enough to take more than one line here.',prog:'',pct:0,time:0,type:1,rarity:3.1,badge:''},
      {b:3,id:4,pts:5,title:'Sample: not checked',desc:'Made up.',prog:'',pct:0,time:0,type:0,rarity:0,badge:'/ra-test/b_4.png'}]}); },
    rom: function(off,len){ return off >= rom.length ? '' : b64(rom.subarray(off, Math.min(rom.length, off+len))); },
    binds: function(){ return JSON.stringify(window.__binds); },
    // 0.45: the wait for a key, and its clear after 4 s with none (MainActivity.clearBind: only the row still waiting)
    rebind: function(i){ window.__rebind = i; }, cancelRebind: function(){ window.__rebind = -1; }, resetBinds: function(){},
    clearBind: function(i){ window.__cleared = (window.__cleared || []).concat([i]); if (window.__rebind !== i) return;
      window.__rebind = -1; window.__binds[i].keys = []; window.__binds[i].pad = 0; setTimeout(function(){ onRebind(i, -3); }, 0); },
    set: function(k,v){ settings[k] = v === 'true' ? true : v === 'false' ? false : v; }, thumb: function(){ return ''; },
    start: function(){}, resume: function(){}, pickRom: function(){}, save: function(){ return true; }, load: function(){ return true; }, dev: function(){ return 'DONE'; },
    // 0.51: SAVE FILE's IMPORT and EXPORT (MainActivity.pickSave, makeSave), counted
    pickSave: function(){ window.__calls = (window.__calls || []).concat(['pickSave']); },
    exportSave: function(){ window.__calls = (window.__calls || []).concat(['exportSave']); }
  };
})();
""" % (base64.b64encode(ROM).decode(), json.dumps(BINDS))
errors = []


def layout_check(pg, tag):
    """0.45, the standard layout as drawn (__menu.layout()): every button inside the screen and clear of the others, the
    lines under the buttons and above the foot, the foot inside the screen. A page drawn otherwise (SAVE STATES,
    ACHIEVEMENTS) has no layout to check."""
    L = pg.evaluate('__menu.page() === "states" || __menu.page() === "ach" ? null : (window.refresh(), __menu.layout())')
    if not L:
        return
    W, H = L['W'], L['H']
    boxes = [b['box'] for b in L['buttons'] if b['box'] and not b['head']]
    for b in L['buttons']:
        x = b['box']
        if x and not (x[0] >= 0 and x[1] >= 0 and x[0] + x[2] <= W and x[1] + x[3] <= H):
            errors.append('%s: %s off the %dx%d screen: %s' % (tag, b['label'], W, H, x))
        if x and b['sel'] and x[0] < 7:
            errors.append('%s: no room for the cursor left of %s' % (tag, b['label']))
    for i, a in enumerate(boxes):
        for c in boxes[i + 1:]:
            if a[0] < c[0] + c[2] and c[0] < a[0] + a[2] and a[1] < c[1] + c[3] and c[1] < a[1] + a[3]:
                errors.append('%s: buttons overlap: %s %s' % (tag, a, c))
    fy = L['footBox'][1]
    if fy + 12 > H or L['footBox'][0] < 0 or L['footBox'][0] + L['footBox'][2] > W:
        errors.append('%s: the foot off the screen: %s' % (tag, L['footBox']))
    low = max([x[1] + x[3] for x in boxes] or [0])
    for l in L['lines']:
        if l['y'] < low or l['y'] + 12 > fy or l['x'] < 0 or l['x'] + l['w'] > W:
            errors.append('%s: the line "%s" at %d,%d (buttons end %d, the foot at %d)' % (tag, l['text'], l['x'], l['y'], low, fy))


def fx_walk(pg, tag):
    """0.66: GRAPHICS' 15 rows by the controller alone, whatever the screen: down goes through every row once and round to the first, the row with the cursor always drawn whole; where there are two columns, right and left
    go across and change nothing (from the odd row at the longer one's foot to the nearest, and back to the row above it); SCREEN LOOK is reached and turned by A, the last switch too; B leaves the page."""
    pg.evaluate("window.__mode = 'pause'; window.show('pause'); __menu.go('settings'); __menu.pick('GRAPHICS')")
    look = lambda: pg.evaluate('(window.refresh(), __menu.layout())')
    L = look(); labels = [b['label'] for b in L['buttons']]; seen = []
    values = lambda: pg.evaluate("JSON.stringify(__menu.rows().map(function (r) { return r.value || ''; }))")
    was = values()
    for i in range(len(labels)):
        L = look(); at = [b for b in L['buttons'] if b['sel']]
        if len(at) != 1 or not at[0]['box'] or at[0]['box'][1] < 0 or at[0]['box'][1] + at[0]['box'][3] > L['H']:
            errors.append('%s: the row with the cursor is not drawn whole: %s' % (tag, at))
            return
        seen.append(at[0]['label'])
        layout_check(pg, '%s graphics by the pad, %s' % (tag, seen[-1]))
        if L['cols'] > 1 and seen[-1] != 'BACK':
            side = 'right' if i < len(labels) / 2 else 'left'
            pg.evaluate("window.pad('%s')" % side)
            now = [b['label'] for b in look()['buttons'] if b['sel']][0]
            pg.evaluate("window.pad('%s')" % ('left' if side == 'right' else 'right'))
            odd = sum(b['box'][1] == at[0]['box'][1] for b in L['buttons']) < 2
            if odd and [b['label'] for b in look()['buttons'] if b['sel']][0] == seen[-2]: pg.evaluate("window.pad('down')")
            if now == seen[-1] or [b['label'] for b in look()['buttons'] if b['sel']][0] != seen[-1]:
                errors.append('%s: %s from %s: %s, and back to %s' % (tag, side, seen[-1], now, [b['label'] for b in look()['buttons'] if b['sel']]))
        pg.evaluate("window.pad('down')")
    if seen != labels or len(seen) != 15 or [b['label'] for b in look()['buttons'] if b['sel']] != labels[:1]:
        errors.append('%s: GRAPHICS by the pad: %s' % (tag, seen))
    if values() != was:
        errors.append('%s: a walk over GRAPHICS changed %s to %s' % (tag, was, values()))
    for want, times, val in (('SCREEN LOOK', 1, 'LCD GRID'), ('COLOR AND VIGNETTE', 1, 'ON')):
        pg.evaluate("for (var i = 0; i < %d; i++) window.pad('up')" % (2 if want == 'SCREEN LOOK' else 1))
        pg.evaluate("window.pad('ok')")
        got = pg.evaluate("__menu.rows().filter(function (r) { return r.label === '%s'; })[0].value" % want)
        if got != val:
            errors.append('%s: %s by the pad: %s' % (tag, want, got))
    pg.evaluate("Host.set('screen', 'off'); Host.set('gfxColor', 'false'); window.refresh(); window.pad('back')")
    if pg.evaluate('__menu.page()') != 'settings':
        errors.append('%s: B from GRAPHICS went to %s' % (tag, pg.evaluate('__menu.page()')))
    print('%s GRAPHICS by the pad: %d column%s%s' % (tag, L['cols'], 's' if L['cols'] > 1 else '', ', scrolling' if L['scroll'] else ''))
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for (w, h) in [(960, 540), (640, 480), (480, 800)]:
        pg = br.new_page(viewport={'width': w, 'height': h})
        pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
        pg.add_init_script(MOCK)
        pg.goto('http://127.0.0.1:%d/menu/index.html' % PORT)
        pg.wait_for_timeout(700)
        pages_all = ['main', 'states', 'settings', 'display', 'graphics', 'screens', 'controls', 'buttons', 'gameplay', 'qol', 'system', 'ra']
        for mode, pages in (('launcher', pages_all + ['save']), ('pause', pages_all + ['dev'])):
            pg.evaluate("window.__mode = '%s'; window.show('%s')" % (mode, mode))
            for p in pages:
                if p != 'main':
                    pg.evaluate("__menu.go('%s')" % p)
                pg.wait_for_timeout(250)
                pg.screenshot(path=os.path.join(OUT, 'menu_%s_%s_%dx%d.png' % (mode, p, w, h)))
                layout_check(pg, '%dx%d %s %s' % (w, h, mode, p))
                pg.evaluate("window.show('%s')" % mode)
        # each page's last row (up from the first wraps round to it), and each row of the pages with notes (tips): 0.45
        for p in ('graphics', 'buttons', 'gameplay', 'qol', 'system', 'save'):
            pg.evaluate("window.show('launcher'); __menu.go('%s'); window.pad('up')" % p)
            pg.wait_for_timeout(250)
            pg.screenshot(path=os.path.join(OUT, 'menu_launcher_%s_foot_%dx%d.png' % (p, w, h)))
            n = pg.evaluate('__menu.rows().filter(function (r) { return !r.head; }).length')
            for i in range(n):
                layout_check(pg, '%dx%d %s row %d' % (w, h, p, i))
                pg.evaluate("window.pad('down')")
        # 0.49: PLAYTEST CODES (the pause menu's, the codes unlocked): every row with its tip, and EXP and DROP MULTIPLIER
        # turned through their values by presses (the Host's settings follow), the widest left on for the layout
        pg.evaluate("window.__mode = 'pause'; window.show('pause'); __menu.go('dev')")
        pg.wait_for_timeout(250)
        n = pg.evaluate('__menu.rows().filter(function (r) { return !r.head; }).length')
        for i in range(n):
            layout_check(pg, '%dx%d dev row %d' % (w, h, i))
            pg.evaluate("window.pad('down')")
        for label, key, want in (('EXP MULTIPLIER', 'codeExp', [('2X', '2'), ('4X', '4'), ('8X', '8'), ('OFF', '1')]),
                                 ('DROP MULTIPLIER', 'codeDrop', [('2X', '2'), ('4X', '4'), ('8X', '8'), ('ALWAYS', 'all'), ('OFF', '1')])):
            got = []
            for shown, stored in want:
                pg.evaluate("__menu.pick('%s')" % label)
                row = pg.evaluate("__menu.rows().filter(function (r) { return r.label === '%s'; })[0]" % label)
                got.append((row and row['value'], pg.evaluate("JSON.parse(Host.info()).settings['%s']" % key)))
                if row and row['value'] == shown:
                    layout_check(pg, '%dx%d dev %s %s' % (w, h, label, shown))
            if [g[0] for g in got] != [s for s, _ in want] or [str(g[1]) for g in got] != [v for _, v in want]:
                errors.append('%dx%d: %s by presses: %s, wanted %s' % (w, h, label, got, want))
        pg.evaluate("__menu.pick('DROP MULTIPLIER'); __menu.pick('DROP MULTIPLIER'); __menu.pick('DROP MULTIPLIER'); __menu.pick('DROP MULTIPLIER')")
        pg.screenshot(path=os.path.join(OUT, 'menu_pause_dev_always_%dx%d.png' % (w, h)))
        layout_check(pg, '%dx%d dev ALWAYS' % (w, h))
        pg.evaluate("__menu.pick('DROP MULTIPLIER')")
        # 0.59: GRAPHICS: SETTINGS' second row; everything off at first; each switch by a press to its own setting, on and off;
        # SCREEN LOOK round its four; all of it dim, saying why, where the effects can't run
        pg.evaluate("window.__mode = 'pause'; window.show('pause'); __menu.go('settings')")
        if pg.evaluate("__menu.rows().slice(0, 2).map(function (r) { return r.label; })") != ['DISPLAY', 'GRAPHICS']:
            errors.append('%dx%d: GRAPHICS is not under DISPLAY' % (w, h))
        pg.evaluate("__menu.pick('GRAPHICS')")
        FX = (('SUN RAYS', 'gfxRays'), ('DAPPLED SUNLIGHT', 'gfxDapple'), ('CLOUD SHADE', 'gfxCloud'), ('WEATHER', 'gfxWeather'), ('HEAT HAZE', 'gfxHeat'), ('AMBIENT PARTICLES', 'gfxParticles'), ('WATER EFFECTS', 'gfxWater'),
              ('SHADOWS', 'gfxShadow'), ('GLOW', 'gfxGlow'), ('MAGIC LIGHTING', 'gfxMagic'), ('DEPTH BLUR', 'gfxBlur'), ('LAYER DEPTH', 'gfxDepth'), ('COLOR AND VIGNETTE', 'gfxColor'))
        val = "__menu.rows().filter(function (r) { return r.label === '%s'; })[0].value"
        ROWS = "__menu.rows().map(function (r) { return [r.label, r.value || '', !!r.dim]; })"
        rows = pg.evaluate(ROWS)
        if rows != [[f[0], 'OFF', False] for f in FX] + [['SCREEN LOOK', 'OFF', False], ['BACK', '', False]]:
            errors.append('%dx%d: GRAPHICS as it opens: %s' % (w, h, rows))
        for label, key in FX:
            got = []
            for _ in range(2):
                pg.evaluate("__menu.pick('%s')" % label)
                got.append((pg.evaluate(val % label), pg.evaluate("JSON.parse(Host.info()).settings.%s" % key)))
            if got != [('ON', True), ('OFF', False)]:
                errors.append('%dx%d: %s by presses: %s' % (w, h, label, got))
        got = []
        for _ in range(4):
            pg.evaluate("__menu.pick('SCREEN LOOK')")
            got.append((pg.evaluate(val % 'SCREEN LOOK'), pg.evaluate("JSON.parse(Host.info()).settings.screen")))
            layout_check(pg, '%dx%d graphics %s' % (w, h, got[-1][0]))
        if got != [('LCD GRID', 'lcd'), ('CRT CURVED', 'crt'), ('CRT FLAT', 'crtflat'), ('OFF', 'off')]:
            errors.append('%dx%d: SCREEN LOOK by presses: %s' % (w, h, got))
        for why, say in (('NEEDS ANDROID 10', 'THESE NEED ANDROID 10 OR NEWER'), ('no OpenGL ES 2 context 3009', 'THIS DEVICE COULD NOT RUN THEM')):
            pg.evaluate("Host.set('gfxCant', '%s'); Host.set('gfxRays', 'true'); window.refresh(); __menu.pick('SUN RAYS')" % why)
            rows = pg.evaluate(ROWS)
            lines = ' '.join(l['text'] for l in pg.evaluate('(window.refresh(), __menu.layout())')['lines'])
            if any(not r[2] or r[1] != 'OFF' for r in rows[:-1]) or rows[-1][2] or say not in lines or not pg.evaluate("JSON.parse(Host.info()).settings.gfxRays"):
                errors.append('%dx%d: GRAPHICS where it cannot run (%s): %s | %s' % (w, h, why, rows, lines))
            layout_check(pg, '%dx%d graphics, cannot run' % (w, h))
        pg.evaluate("Host.set('gfxCant', ''); Host.set('gfxRays', 'false'); window.refresh()")
        fx_walk(pg, '%dx%d' % (w, h))
        # 0.45: a press that asks first: SURE? and its line; a move lets go of it
        pg.evaluate("window.__mode = 'pause'; window.show('pause'); __menu.pick('RESET')")
        a = pg.evaluate('__menu.armed()')
        L = pg.evaluate('__menu.layout()')
        if not a or a['label'] != 'RESET' or not any('PRESS AGAIN TO RESET' in l['text'] for l in L['lines']):
            errors.append('%dx%d: RESET did not ask first: %s %s' % (w, h, a, [l['text'] for l in L['lines']]))
        pg.screenshot(path=os.path.join(OUT, 'menu_pause_reset_asked_%dx%d.png' % (w, h)))
        pg.evaluate("window.pad('down')")
        if pg.evaluate('__menu.armed()'):
            errors.append('%dx%d: a move did not let go of SURE?' % (w, h))
        # 0.51: SAVE FILE (as Portrait of Ruin Dual has it): its row on the launcher just
        # above CHANGE ROM and never in the pause menu; its page IMPORT SAVE FILE, EXPORT SAVE FILE, BACK, the save in use
        # on the first line; each row's press reaching the Host; EXPORT dim with no saved game, and its press then nothing;
        # BACK to the main page on the SAVE FILE row; SYSTEM without IMPORT SAVE
        main_l = pg.evaluate("window.__mode = 'launcher'; window.show('launcher'); __menu.rows().map(function (r) { return r.label; })")
        if 'SAVE FILE' not in main_l or main_l.index('SAVE FILE') + 1 != main_l.index('CHANGE ROM'):
            errors.append('%dx%d: the launcher\'s SAVE FILE row: %s' % (w, h, main_l))
        main_p = pg.evaluate("window.__mode = 'pause'; window.show('pause'); __menu.rows().map(function (r) { return r.label; })")
        if 'SAVE FILE' in main_p:
            errors.append('%dx%d: SAVE FILE in the pause menu: %s' % (w, h, main_p))
        sys_l = pg.evaluate("window.__mode = 'launcher'; window.show('launcher'); __menu.go('settings'); __menu.go('system'); __menu.rows().map(function (r) { return r.label || r.head; })")
        if any('IMPORT SAVE' == x for x in sys_l):
            errors.append('%dx%d: IMPORT SAVE still in SYSTEM: %s' % (w, h, sys_l))
        for saves in (2, 1, 0):
            pg.evaluate("window.__saves = %d; window.__calls = []; window.show('launcher')" % saves)
            # by the pad, as a player gets there: down from the row the launcher opens on, then A
            k = pg.evaluate("__menu.rows().map(function (r) { return r.label; }).indexOf('SAVE FILE')")
            cur = pg.evaluate("__menu.layout().buttons.filter(function (b) { return b.sel; })[0].i")
            pg.evaluate("for (var i = 0; i < %d; i++) window.pad('down'); window.pad('ok')" % (k - cur))
            if pg.evaluate('__menu.page()') != 'save':
                errors.append('%dx%d: SAVE FILE\'s row did not open its page (%s)' % (w, h, pg.evaluate('__menu.page()')))
                continue
            rs = pg.evaluate('__menu.rows()')
            labels = [r.get('label') for r in rs if not r.get('head')]
            if labels != ['IMPORT SAVE FILE', 'EXPORT SAVE FILE', 'BACK']:
                errors.append('%dx%d: SAVE FILE\'s rows: %s' % (w, h, labels))
            exp = [r for r in rs if r.get('label') == 'EXPORT SAVE FILE']
            if exp and bool(exp[0].get('dim')) != (saves == 0):
                errors.append('%dx%d: EXPORT SAVE FILE dim %s with %d saved games' % (w, h, exp[0].get('dim'), saves))
            first = [l['text'] for l in pg.evaluate('(window.refresh(), __menu.layout())')['lines']]
            want = {2: 'IN USE: SAVED GAMES IN FILES 1 AND 3', 1: 'IN USE: A SAVED GAME IN FILE 2', 0: 'IN USE: NO SAVED GAMES YET'}[saves]
            if not first or not ' '.join(first).startswith(want):
                errors.append('%dx%d: SAVE FILE\'s first line with %d saved games: %s' % (w, h, saves, first))
            for i in range(len(labels)):
                layout_check(pg, '%dx%d save (%d games) row %d' % (w, h, saves, i))
                if saves == 2 and w == 960:
                    pg.screenshot(path=os.path.join(OUT, 'menu_launcher_save_row%d_%dx%d.png' % (i, w, h)))
                pg.evaluate("window.pad('down')")
            pg.evaluate("window.pad('ok')")                         # the cursor back on IMPORT (down from BACK wraps)
            pg.evaluate("window.pad('down'); window.pad('ok')")     # EXPORT
            calls = pg.evaluate('window.__calls')
            if calls != (['pickSave', 'exportSave'] if saves else ['pickSave']):
                errors.append('%dx%d: SAVE FILE\'s presses with %d saved games reached the Host as %s' % (w, h, saves, calls))
            if saves == 0 and w == 960:
                pg.screenshot(path=os.path.join(OUT, 'menu_launcher_save_none_%dx%d.png' % (w, h)))
            pg.evaluate("window.pad('down'); window.pad('ok')")     # BACK
            if pg.evaluate('__menu.page()') != 'main':
                errors.append('%dx%d: BACK on SAVE FILE did not go back' % (w, h))
            elif pg.evaluate("(function(){ var L = __menu.layout(); return L.buttons.filter(function (b) { return b.sel; }).map(function (b) { return b.label; }); })()") != ['SAVE FILE']:
                errors.append('%dx%d: BACK from SAVE FILE left the cursor off its row' % (w, h))
        pg.evaluate("window.__saves = 2; window.__calls = []")
        # 0.45: CONTROLLER BUTTONS' wait: no press in its time (here 0.3 s) leaves the row with no key; BACK cancels
        pg.evaluate("window.__mode = 'launcher'; window.show('launcher'); __menu.go('buttons'); __menu.waitMs(300); window.pad('down'); window.pad('ok')")
        wt = pg.evaluate('__menu.waiting()')
        lines = [l['text'] for l in pg.evaluate('(window.refresh(), __menu.layout())')['lines']]
        if wt['i'] != 1 or not any('NO PRESS IN' in l for l in lines):
            errors.append('%dx%d: no wait for DOWN\'s key: %s %s' % (w, h, wt, lines))
        pg.screenshot(path=os.path.join(OUT, 'menu_launcher_buttons_wait_%dx%d.png' % (w, h)))
        pg.wait_for_timeout(700)
        wt = pg.evaluate('__menu.waiting()')
        down = pg.evaluate('__menu.rows()[1]')
        if wt['i'] != -1 or down['keys'] or 'DOWN: NONE' not in wt['msg']:
            errors.append('%dx%d: DOWN not cleared after the wait: %s %s' % (w, h, wt, down))
        pg.screenshot(path=os.path.join(OUT, 'menu_launcher_buttons_cleared_%dx%d.png' % (w, h)))
        pg.evaluate("window.pad('down'); window.pad('ok'); window.pad('back')")
        wt = pg.evaluate('__menu.waiting()')
        pg.wait_for_timeout(500)
        if wt['i'] != -1 or 'NOT CHANGED' not in wt['msg'] or pg.evaluate('__menu.rows()[2].keys').__len__() != 1:
            errors.append('%dx%d: BACK did not cancel the wait: %s' % (w, h, wt))
        pg.evaluate("__menu.waitMs(4000); window.__binds = %s; window.__cleared = []" % json.dumps(BINDS))
        # 0.47: SCREENS shows SWAP SCREENS only where there are two places to swap (DualLayout's how: the hinge, a SPLIT,
        # the side panel, a second display), last before BACK; never on one screen (0.1-0.46 showed it always)
        for how, want in (('hinge', True), ('split', True), ('side', True), ('external', True), ('single', False), ('panel', False)):
            labels = pg.evaluate("window.__how = '%s'; window.show('launcher'); __menu.go('screens');"
                                 " __menu.rows().filter(function (r) { return !r.head; }).map(function (r) { return r.label; })" % how)
            if ('SWAP SCREENS' in labels) != want or (want and labels[-2:] != ['SWAP SCREENS', 'BACK']):
                errors.append('%dx%d: SCREENS with %s: %s' % (w, h, how, labels))
            if want:
                pg.evaluate("window.pad('up'); window.pad('up')")      # up from the first row wraps round to BACK, then SWAP
                layout_check(pg, '%dx%d screens %s, SWAP SCREENS picked' % (w, h, how))
                if w == 960:
                    pg.screenshot(path=os.path.join(OUT, 'menu_launcher_screens_%s_swap_%dx%d.png' % (how, w, h)))
        pg.evaluate("window.__how = 'external'")
        # 0.33: ACHIEVEMENTS from the pause menu's row, at its top and with BACK picked; its list's box on the screen
        pg.evaluate("window.__mode = 'pause'; window.show('pause'); (function(){ var r = __menu.rows(); for (var i = 0; i < r.length; i++) if (r[i].label === 'ACHIEVEMENTS') { r[i].fn(); return; } })()")
        pg.wait_for_timeout(500)                    # the pictures loaded and drawn
        if pg.evaluate('__menu.page()') != 'ach':
            errors.append('%dx%d: no ACHIEVEMENTS row on the pause menu with a set loaded' % (w, h))
        pg.screenshot(path=os.path.join(OUT, 'menu_pause_ach_%dx%d.png' % (w, h)))
        a = pg.evaluate('__menu.ach()')
        v = a['view'] or {}
        if not (a['list'] and len(a['list']['list']) == 4 and v.get('x', -1) >= 0 and v.get('y', -1) >= 0
                and v['x'] + v['w'] <= a['W'] and v['y'] + v['h'] <= a['H'] and v['h'] >= 40):
            errors.append('%dx%d: ACHIEVEMENTS list or its box wrong: %s' % (w, h, v))
        # 0.34: the game's icon and each fetched badge drawn on #pics at the screen's resolution, locked ones grey; the
        # rarity only on unlocked rows
        pics = a.get('pics') or []
        icon = [p for p in pics if p['u'].endswith('g_1.png')]
        badges = [p for p in pics if '/b_' in p['u']]
        if not (icon and icon[0]['shown'] and badges and all(p['shown'] for p in badges)):
            errors.append('%dx%d: ACHIEVEMENTS pictures not drawn: %s' % (w, h, pics))
        for p in badges:
            want_grey = not p['u'].endswith('b_1.png')
            if p['grey'] != want_grey:
                errors.append('%dx%d: %s grey %s' % (w, h, p['u'], p['grey']))
        ink = pg.evaluate("""(function(p){ var c = document.getElementById('pics'), g = c.getContext('2d'), m = __menu.ach();
            var x = Math.round((p.x + p.s / 2) * c.width / m.W), y = Math.round((p.y + p.s / 2) * c.height / m.H);
            return Array.from(g.getImageData(x, y, 1, 1).data); })(%s)""" % json.dumps(icon[0] if icon else {'x': 0, 'y': 0, 's': 0}))
        if not ink or ink[3] != 255:
            errors.append('%dx%d: the icon not on #pics at its place: %s' % (w, h, ink))
        for r in (a['lay'] or {}).get('rows', []):
            if r['kind'] != 'ach':
                continue
            st = ' '.join(r['st'])
            if ('% OF PLAYERS' in st) != (r['a']['time'] > 0 and r['a']['rarity'] > 0):
                errors.append('%dx%d: rarity shown wrong for %s: %s' % (w, h, r['a']['title'], st))
        pg.evaluate("for (var i = 0; i < 4; i++) window.pad('down')")
        pg.wait_for_timeout(250)
        pg.screenshot(path=os.path.join(OUT, 'menu_pause_ach_back_%dx%d.png' % (w, h)))
        pg.evaluate("window.pad('ok')")
        if pg.evaluate('__menu.page()') == 'ach':
            errors.append('%dx%d: BACK on ACHIEVEMENTS did not go back' % (w, h))
        kit = pg.evaluate("document.title")
        print('%dx%d ok (%s)' % (w, h, kit))
    # 0.39: DISPLAY's note names the shape WIDESCREEN fits to the screen (MainActivity.wideShape), at the Konkr Pocket
    # Advance's 3:2 (960 x 640): 3:2 there, 16:9 on the Duo, and none on a screen no wider
    # than the game; an older Host without it reads 16:9
    pg = br.new_page(viewport={'width': 960, 'height': 640})
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.add_init_script(MOCK)
    pg.goto('http://127.0.0.1:%d/menu/index.html' % PORT)
    pg.wait_for_timeout(700)
    for shape, want in (('3:2', ['WIDESCREEN: 3:2 FULL RENDERING', 'FITTED TO THIS SCREEN']),
                        ('16:9', ['WIDESCREEN: 16:9 FULL RENDERING', 'FITTED TO THIS SCREEN']),
                        ('', ['WIDESCREEN: NOT ON THIS SCREEN', 'IT IS NO WIDER THAN THE GAME']),
                        (None, ['WIDESCREEN: 16:9 FULL RENDERING'])):
        # undefined drops out of Host.info()'s JSON, as from a Host that never sent it
        pg.evaluate("Host.set('wideShape', %s)" % ('undefined' if shape is None else json.dumps(shape)))
        pg.evaluate("window.__mode = 'launcher'; window.show('launcher'); __menu.go('display')")
        pg.wait_for_timeout(250)
        heads = [r.get('head') for r in pg.evaluate('__menu.rows()') if r.get('head')]
        if not all(x in heads for x in want):
            errors.append('960x640 DISPLAY with wideShape %r: %s' % (shape, heads))
        pg.screenshot(path=os.path.join(OUT, 'menu_launcher_display_%s_960x640.png' % ('none' if shape == '' else 'old' if shape is None else shape.replace(':', 'x'))))
    print('960x640 DISPLAY notes ok' if not any('DISPLAY' in e for e in errors) else '960x640 DISPLAY notes WRONG')
    # 0.66: GRAPHICS by the pad on the Konkr's 3:2, the smallest the menu is drawn at (256 x 224) and the Pocket S upright
    for w, h in ((960, 640), (512, 448), (720, 1280)):
        pg.set_viewport_size({'width': w, 'height': h})
        pg.wait_for_timeout(200)
        fx_walk(pg, '%dx%d' % (w, h))
        pg.evaluate("__menu.go('graphics'); for (var i = 0; i < 2; i++) window.pad('up')")
        pg.wait_for_timeout(150)
        pg.screenshot(path=os.path.join(OUT, 'menu_pause_graphics_look_%dx%d.png' % (w, h)))
    br.close()
srv.shutdown()
for e in errors:
    print('ERROR', e)
print('MENU', 'FAIL' if errors else 'PASS')
sys.exit(1 if errors else 0)
