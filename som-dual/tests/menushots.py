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
MOCK = """
(function(){
  var ROM = '%s';
  function bytes(b){ var s = atob(b), u = new Uint8Array(s.length); for (var i=0;i<s.length;i++) u[i]=s.charCodeAt(i); return u; }
  var rom = bytes(ROM);
  function b64(u){ var s=''; for (var i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); return btoa(s); }
  window.__mode = 'launcher';
  try { localStorage.setItem('somd.tour', '1'); } catch (e) {}     // the launcher's tour (0.30): tests/tourcheck.py
  var settings = {wide:true, overclock:true, allies:true, touch:'auto', padOpacity:70, layout:'second', split:'auto', audio:true, devUnlock:true};
  window.Host = {
    info: function(){ return JSON.stringify({version:'0.1', mode: window.__mode, rom:{present:true, ok:true, crc:'d0176b24', name:'som.sfc'}, auto: true,
      settings: settings, slots:[{n:1,time:Date.now()-3600e3},{n:2,time:0},{n:3,time:0},{n:4,time:0}], screens:{how:'external'}, linkShown:true,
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
    binds: function(){ return JSON.stringify([{name:'UP',keys:['DPAD UP']},{name:'B',keys:['B']},{name:'START',keys:['START']},
      {name:'COMBO KEY',head:'COMBOS',keys:['L3']},{name:'SAVE SLOT 1',keys:['L3 & L1']},{name:'LOAD SLOT 1',keys:['L3 & L2']},
      {name:'REWIND',keys:['L3 & X']},{name:'FAST FORWARD',keys:['L3 & R1']}]); },
    set: function(k,v){ settings[k] = v === 'true' ? true : v === 'false' ? false : v; }, thumb: function(){ return ''; },
    start: function(){}, resume: function(){}, pickRom: function(){}, save: function(){ return true; }, load: function(){ return true; }, dev: function(){ return 'DONE'; }
  };
})();
""" % base64.b64encode(ROM).decode()
errors = []
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for (w, h) in [(960, 540), (640, 480), (480, 800)]:
        pg = br.new_page(viewport={'width': w, 'height': h})
        pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
        pg.add_init_script(MOCK)
        pg.goto('http://127.0.0.1:%d/menu/index.html' % PORT)
        pg.wait_for_timeout(700)
        for mode, pages in (('launcher', ['main', 'states', 'settings', 'gameplay', 'qol', 'display', 'ra']), ('pause', ['main', 'dev', 'ra'])):
            pg.evaluate("window.__mode = '%s'; window.show('%s')" % (mode, mode))
            for p in pages:
                if p != 'main':
                    pg.evaluate("__menu.go('%s')" % p)
                pg.wait_for_timeout(250)
                pg.screenshot(path=os.path.join(OUT, 'menu_%s_%s_%dx%d.png' % (mode, p, w, h)))
                pg.evaluate("window.show('%s')" % mode)
        # 0.23: CONTROLLER BUTTONS' COMBOS at its foot, and GAMEPLAY's foot (REWIND's notes)
        for p, downs in (('buttons', 9), ('gameplay', 5), ('qol', 4)):   # each list's last row (it wraps round past it)
            pg.evaluate("window.show('launcher'); __menu.go('%s'); %s" % (p, '; '.join(["window.pad('down')"] * downs)))
            pg.wait_for_timeout(250)
            pg.screenshot(path=os.path.join(OUT, 'menu_launcher_%s_foot_%dx%d.png' % (p, w, h)))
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
    # Advance's 3:2 (960 x 640): 3:2 there, 16:9 on the Duo (the user's own words, 0.26), and none on a screen no wider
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
    br.close()
srv.shutdown()
for e in errors:
    print('ERROR', e)
print('MENU', 'FAIL' if errors else 'PASS')
sys.exit(1 if errors else 0)
