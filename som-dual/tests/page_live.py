#!/usr/bin/env python3
"""The Link page against the Dual's own core: headless Chromium opens som-link/page (the files the APKs ship) from a small
local server; its window.Native is the Dual's bridge shape (dual() true, status PLAYING while a game runs), read() is a
synchronous request answered by the desktop driver's `mem` (somcore's som_read_hex: the very function the JNI read calls),
and vram() by the driver's video memory. With --link the bridge is the Link's (no dual(), no vram()).
Checks: quiet before a game and at the title; in each state: the map (built in both: the Link's tiles from the ROM since its
0.7), the party, the gear, the skills, the fight card where monsters are about; pictures at the Retroid Pocket Duo's lower
screen (640 x 480), the Thor's (826 x 720) and a wide one.
    python3 tests/page_live.py OUTDIR [--link] [STATE ...]     (OUTDIR holds game art: keep it under ..\\Renders)
"""
import base64, http.server, json, os, sys, threading, urllib.parse
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dualdrive import Drive, W  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith('--')]
LINK = '--link' in sys.argv
OUT = args[0]
os.makedirs(OUT, exist_ok=True)
PAGE = os.path.join(HERE, '..', '..', 'som-link', 'page')
ROM = open(os.path.join(W, 'rom', 'som.sfc'), 'rb').read()
STATES = args[1:] or ['7_The_Upper_Land_s1', '3_Haunted_Forest_s1', '9_Ice_Country_s1', '15_Pure_Land_s1', '1_Potos_s1']
d = Drive(opts={'dual_oc': 'on', 'dual_wide': 'on'})
lock = threading.Lock()
state = {'started': False}


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=PAGE, **k)

    def log_message(self, *a):
        pass

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path in ('/mem', '/vram', '/io'):
            q = urllib.parse.parse_qs(u.query)
            with lock:
                if not state['started']:
                    body = b''
                elif u.path == '/mem':
                    body = d.mem(q.get('s', [''])[0]).encode()
                elif u.path == '/io':
                    body = d.cmd('lineio %d' % int(q.get('y', ['100'])[0]), True).encode()
                else:
                    off, n = int(q.get('o', ['0'])[0]), int(q.get('n', ['0'])[0])
                    tmp = '/tmp/som_page_dump_%d.bin' % os.getpid()
                    dump = d.dump(tmp)
                    os.unlink(tmp)      # /tmp is memory in WSL
                    body = base64.b64encode(dump[0x20000 + off:0x20000 + off + n])
            self.send_response(200); self.send_header('Content-Type', 'text/plain'); self.end_headers(); self.wfile.write(body)
            return
        return super().do_GET()


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
PORT = srv.server_address[1]

MOCK = """
(function(){
  var ROM = '%s', LINK = %s;
  function bytes(b){ var s = atob(b), u = new Uint8Array(s.length); for (var i=0;i<s.length;i++) u[i]=s.charCodeAt(i); return u; }
  var rom = bytes(ROM);
  function b64(u){ var s=''; for (var i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); return btoa(s); }
  function get(url){ var x = new XMLHttpRequest(); x.open('GET', url, false); x.send(); return x.responseText; }
  window.__started = false;
  // the game screen's tour (0.24 / 0.31) seen, the other prefs kept: tests/runtour.py tests it
  try { var p = JSON.parse(localStorage.getItem('soml.prefs') || '{}'); if (!('runTourDone' in p)) { p.runTourDone = true; localStorage.setItem('soml.prefs', JSON.stringify(p)); } } catch (e) {}
  window.Native = {
    version: function(){ return '0.1'; }, beat: function(){}, lastHang: function(){ return ''; },
    romInfo: function(){ return JSON.stringify({name:'som.sfc', crc:'d0176b24', ok:true}); },
    rom: function(off,len){ return off >= rom.length ? '' : b64(rom.subarray(off, Math.min(rom.length, off+len))); },
    status: function(){ return JSON.stringify({linked:true, state: window.__started ? 'PLAYING' : '', crc:'d0176b24', mode: LINK ? 'ram' : 'dual', age:0, rounds:0, reads:0, memErr:''}); },
    read: function(spec){ return get('/mem?s=' + encodeURIComponent(spec)); },
    setHot: function(){}, setPace: function(){}, setCold: function(){}, send: function(c){ window.__sent=(window.__sent||[]).concat([c]); },
    pickRom: function(){}
  };
  if (!LINK) {
    Native.dual = function(){ return true; };
    Native.vram = function(o, n){ return get('/vram?o=' + o + '&n=' + n); };
    Native.io = function(y){ return get('/io?y=' + y); };
    Native.ff = function(){ return false; }; Native.panelOn = function(){ return false; };
  }
})();
""" % (base64.b64encode(ROM).decode(), 'true' if LINK else 'false')

fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def drawn(pg, what):
    """The page catches an error while drawing and paints it on screen (so a player can report it), which Playwright
    never sees: 0.9's info().drawErr holds the last one."""
    e = pg.evaluate('__som.info().drawErr')
    check(not e, '%s: drawn without an error%s' % (what, '' if not e else ' (%s)' % e))
    if e:
        pg.evaluate('__som.clearErr()')


errors = []
with sync_playwright() as pw:
    br = pw.chromium.launch()
    sizes = [(640, 480), (826, 720), (1280, 720)]
    pages = []
    for (w, h) in sizes:
        pg = br.new_page(viewport={'width': w, 'height': h}, device_scale_factor=1)
        pg.on('pageerror', lambda e, w=w, h=h: errors.append('%dx%d %s' % (w, h, e)))
        pg.on('console', lambda m, w=w, h=h: errors.append('%dx%d console %s' % (w, h, m.text)) if m.type == 'error' else None)
        pg.add_init_script(MOCK)
        pg.goto('http://127.0.0.1:%d/index.html' % PORT)
        if LINK:
            pg.evaluate("__som.set('screen', 'run')")
        pages.append((w, h, pg))
    pg0 = pages[0][2]
    pg0.wait_for_timeout(800)
    info = pg0.evaluate('__som.info()')
    check(info['rom'], 'the ROM is read and the kit built')
    if not LINK:
        check(info['quiet'], 'before a game runs the Dual page is quiet (%s)' % json.dumps(info))
    for w, h, pg in pages:
        pg.screenshot(path=os.path.join(OUT, 'a_nogame_%dx%d.png' % (w, h)))
        # every tab before a game runs (the Link's run screen, with RetroArch up and no game, threw in 0.7: QC 0.8 no. 1)
        for t in ['map', 'party', 'gear', 'skill']:
            pg.evaluate("__som.set('tab', '%s')" % t)
            pg.wait_for_timeout(150)
            drawn(pg, 'no game, %s (%dx%d)' % (t, w, h))
    with lock:
        state['started'] = True
    for w, h, pg in pages:
        pg.evaluate('window.__started = true')
    with lock:
        d.run(1200)
    pg0.wait_for_timeout(1200)
    info = pg0.evaluate('__som.info()')
    check(info['quiet'] and not info['field'], 'at the title the page reads the game and stays quiet (%s)' % json.dumps(info))
    for w, h, pg in pages:
        pg.screenshot(path=os.path.join(OUT, 'b_title_%dx%d.png' % (w, h)))
    for st in STATES:
        with lock:
            d.load(os.path.join(W, 'states', 'srm', st + '.st'))
            d.run(30)
        pg0.wait_for_timeout(1300)
        info = pg0.evaluate('__som.info()')
        S = pg0.evaluate('({map: __som.S.map, lead: __som.S.leader, chars: __som.S.chars.map(function(c){return [c.name, c.lv, c.hp, c.hpMax, c.mp, c.mpMax, c.joined]}), gold: __som.S.gold})')
        print(st, json.dumps(info), json.dumps(S))
        check(info['field'] and not info['quiet'], '%s: in the field, the page shows it' % st)
        with lock:
            lv = d.u8(0xE181) + 1
        check(S['chars'][0][1] == lv, '%s: the boy\'s level as the game holds it (%d)' % (st, lv))
        tabs = ['map', 'party', 'gear', 'skill']           # MAP in the Link too since 0.7 (its tiles from the ROM)
        for w, h, pg in pages:
            for t in tabs:
                pg.evaluate("__som.set('overlay', null); __som.set('tab', '%s')" % t)
                # the Link builds MAP from blocks asked for over 0.7 s (RetroArch answers a round later)
                pg.wait_for_timeout((1000 if LINK else 400) if t == 'map' else 250)
                if t == 'map':
                    check(pg.evaluate('__som.mapPixels(0, 0, 1, 1)') is not None, '%s: MAP is built (%dx%d)' % (st, w, h))
                pg.screenshot(path=os.path.join(OUT, 'c_%s_%s_%dx%d.png' % (st, t, w, h)))
                drawn(pg, '%s: %s (%dx%d)' % (st, t, w, h))
        with lock:
            d.shot(os.path.join(OUT, 'c_%s_game.png' % st), squash=2)
    for w, h, pg in pages:
        pg.evaluate("__som.set('tab', 'party'); __som.set('overlay', 'settings')")
        pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(OUT, 'd_settings_%dx%d.png' % (w, h)))
        drawn(pg, 'settings (%dx%d)' % (w, h))
        pg.evaluate("__som.set('overlay', null)")
    br.close()
d.close()
srv.shutdown()
for e in errors:
    print('ERROR', e)
    fails.append(e)
print('PAGE', 'FAIL: %d' % len(fails) if fails else 'PASS')
sys.exit(1 if fails else 0)
