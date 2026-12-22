#!/usr/bin/env python3
"""The app tours (Dual 0.30 / Link 0.23; the user: "In launcher for DUAL and in setup screen for LINK, we need an app tour
like xenogears, that highlights the areas and explains the function. If the rom is not loaded yet, have it state it needs
the rom"): the Dual's launcher (app/assets/menu/menu.js) and the Link's start screen (..\\som-link\\page\\app.js), in
headless Chromium with mocks (no game needed), the menu loading the page's kit from ..\\som-link\\page, not the last build's
copy.

At each size and each ROM case (none, the wrong one, the right one; on the launcher with and without CONTINUE):
  - the tour comes up by itself the first time, and not again once done (a reload);
  - every step: the card inside the screen and clear of the gold frame, the frame inside the screen, each line inside the
    card, the title and the count on one line; every step but the first and last frames something;
  - with no ROM a step says the app needs it, and none speaks of rows that aren't there;
  - real taps: NEXT through to DONE, then BACK, SKIP on the first; a tap off the card does nothing and reaches nothing
    under it (the menu's PICK ROM, the Link's START);
  - the menu's pad: A and right NEXT, B BACK and SKIP on the first, left on the first nothing; the cursor on the row the
    step is about; APP TOUR in SYSTEM shows it again (and isn't in the pause menu's SYSTEM); the Link's TOUR does too;
  - the buttons at least 24 page px high and 48 wide; every word in the page's letters (rom.js has no ( ) ; or quotes);
  - no page errors, and the Link page's frame() never painted one.
OUT/words.txt lists every step's words for reading; OUT gets a picture of every step (the game's letters: keep OUT under
..\\Renders).
    python3 tests/tourcheck.py OUT
"""
import base64, http.server, json, os, re, sys, threading
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dualdrive import W as WORK  # noqa: E402

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
MENU = os.path.join(HERE, '..', 'app', 'assets', 'menu')
PAGE = os.path.join(HERE, '..', '..', 'som-link', 'page')
ROM = open(os.path.join(WORK, 'rom', 'som.sfc'), 'rb').read()
ROM64 = base64.b64encode(ROM).decode()
CHARSET = re.compile(r"^[A-Za-z0-9 .,/':%!&?-]*$")
# steps that tell rather than point (Dual 0.31: IN PLAY is no longer the last, THE LINK SCREEN after it)
NOFRAME = ('IN PLAY', 'THE LINK SCREEN')


class H(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        p = path.split('?')[0]
        if p.startswith('/menu/'):
            return os.path.join(MENU, p[6:])
        if p.startswith('/link/'):
            return os.path.join(PAGE, p[6:])
        return '/nonexistent'

    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
PORT = srv.server_address[1]

MENU_MOCK = """
(function(){
  var ROM = '%(rom)s', CASE = %(case)s;
  function bytes(b){ var s = atob(b), u = new Uint8Array(s.length); for (var i=0;i<s.length;i++) u[i]=s.charCodeAt(i); return u; }
  var rom = bytes(ROM);
  function b64(u){ var s=''; for (var i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); return btoa(s); }
  window.__mode = 'launcher'; window.__calls = [];
  var settings = {wide:true, overclock:true, allies:true, touch:'auto', padOpacity:70, layout:'second', split:'auto', audio:true};
  var romInfo = CASE.rom === 'none' ? {present:false} : CASE.rom === 'wrong' ? {present:true, ok:false, crc:'a1b2c3d4', name:'other.sfc'}
    : {present:true, ok:true, crc:'d0176b24', name:'som.sfc'};
  function call(n){ return function(){ window.__calls.push(n); return true; }; }
  window.Host = {
    info: function(){ return JSON.stringify({version:'0.30', mode: window.__mode, rom: romInfo, auto: !!CASE.auto,
      saves: CASE.auto ? 2 : 0, saveFiles: CASE.auto ? 5 : 0,                                   // 0.51: SAVE FILE
      settings: settings, slots:[{n:1,time:Date.now()-3600e3},{n:2,time:0},{n:3,time:0},{n:4,time:0}], screens: CASE.how ? {how: CASE.how} : {}, linkShown:true}); },
    rom: function(off,len){ return romInfo.ok === true ? (off >= rom.length ? '' : b64(rom.subarray(off, Math.min(rom.length, off+len)))) : ''; },
    binds: function(){ return '[]'; },
    set: function(k,v){ settings[k] = v === 'true' ? true : v === 'false' ? false : v; }, thumb: function(){ return ''; },
    start: call('start'), resume: call('resume'), pickRom: call('pickRom'), exit: call('exit'), save: call('save'), load: call('load'),
    dev: function(){ return 'DONE'; }, crashSeen: function(){},
    pickSave: call('pickSave'), exportSave: call('exportSave')       // 0.51: SAVE FILE's row and its tour step
  };
})();
"""

LINK_MOCK = """
(function(){
  var ROM = '%(rom)s', CASE = %(case)s;
  function bytes(b){ var s = atob(b), u = new Uint8Array(s.length); for (var i=0;i<s.length;i++) u[i]=s.charCodeAt(i); return u; }
  var rom = bytes(ROM);
  function b64(u){ var s=''; for (var i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); return btoa(s); }
  window.__calls = [];
  window.Native = {
    version: function(){ return 'test'; }, beat: function(){}, lastHang: function(){ return ''; },
    romInfo: function(){ return CASE.rom === 'none' ? '' : JSON.stringify(CASE.rom === 'wrong' ? {name:'other.sfc', crc:'a1b2c3d4', ok:false} : {name:'som.sfc', crc:'d0176b24', ok:true}); },
    rom: function(off,len){ return CASE.rom === 'ok' ? (off >= rom.length ? '' : b64(rom.subarray(off, Math.min(rom.length, off+len)))) : ''; },
    status: function(){ return JSON.stringify({linked:false}); },
    read: function(){ return ''; }, setHot: function(){}, setPace: function(){}, setCold: function(){}, send: function(){},
    pickRom: function(){ window.__calls.push('pickRom'); }
  };
})();
"""

fails, notes, words = [], [], []


def fail(m):
    fails.append(m)
    print('FAIL', m)


def inside(r, W, H):
    return r[0] >= 0 and r[1] >= 0 and r[0] + r[2] <= W and r[1] + r[3] <= H


def apart(a, b, pad):
    return a[0] + a[2] <= b[0] - pad or b[0] + b[2] <= a[0] - pad or a[1] + a[3] <= b[1] - pad or b[1] + b[3] <= a[1] - pad


class Pg:
    """One page: the menu ('menu') or the Link page ('link'), with its hooks."""
    def __init__(self, br, kind, vw, vh, case):
        self.kind, self.case, self.vw, self.vh = kind, case, vw, vh
        self.ctx = br.new_context(viewport={'width': vw, 'height': vh})
        self.pg = self.ctx.new_page()
        self.errors = []
        self.pg.on('pageerror', lambda e: self.errors.append(str(e)))
        self.pg.on('console', lambda m: self.errors.append(m.text) if m.type == 'error' else None)
        mock = (MENU_MOCK if kind == 'menu' else LINK_MOCK) % {'rom': ROM64, 'case': json.dumps(case)}
        self.pg.add_init_script(mock)
        self.url = 'http://127.0.0.1:%d/%s/index.html' % (PORT, kind)
        self.pg.goto(self.url)
        self.pg.wait_for_timeout(900)
        self.hook = '__menu' if kind == 'menu' else '__som'

    def tour(self):
        return self.pg.evaluate('%s.tour()' % self.hook)

    def js(self, s):
        return self.pg.evaluate(s)

    def redraw(self):
        self.pg.wait_for_timeout(160 if self.kind == 'menu' else 80)

    def tap(self, x, y):
        """A real tap at page px (x, y)."""
        t = self.tour()
        self.pg.mouse.click(x * self.vw / t['W'], y * self.vh / t['H'])
        self.redraw()

    def button(self, label):
        t = self.tour()
        c = t['card']
        if not c:
            return None
        if self.kind == 'menu':
            for b in c['buttons']:
                if b[0] == label:
                    return b[1:]
            return None
        for h in self.js('__som.hits()'):
            if h[4] == label:
                return h[:4]
        return None

    def press(self, label):
        b = self.button(label)
        if not b:
            return False
        self.tap(b[0] + b[2] / 2, b[1] + b[3] / 2)
        return True

    def close(self):
        self.ctx.close()


def check_steps(p, name):
    """Walk the tour from its first step by NEXT, checking each step's card; back by BACK; returns the step list."""
    t = p.tour()
    if not t['card'] or t['at'] != 0:
        fail('%s: the tour isn\'t at its first step (%s)' % (name, t['at']))
        return []
    steps = t['steps']
    W, H = t['W'], t['H']
    taps = [0]
    for i in range(len(steps)):
        t = p.tour()
        c = t['card']
        if not c or c['step'] != i:
            fail('%s: step %d not shown (%s)' % (name, i + 1, c and c['step']))
            return steps
        title, text, r = c['title'], c['text'], c['r']
        tag = '%s step %d %s' % (name, i + 1, title)
        p.pg.screenshot(path=os.path.join(OUT, '%s_%02d.png' % (name, i + 1)))
        if not inside(c['card'], W, H):
            fail('%s: the card %s is off the %dx%d screen' % (tag, c['card'], W, H))
        if r:
            if not inside([r[0] - 3, r[1] - 3, r[2] + 6, r[3] + 6], W, H):
                fail('%s: the frame %s is off the screen' % (tag, r))
            if not apart(c['card'], r, 3):
                fail('%s: the card %s covers the framed part %s' % (tag, c['card'], r))
        elif 0 < i < len(steps) - 1 and title not in NOFRAME:
            fail('%s: frames nothing' % tag)
        tw = (lambda s: p.js('__som.tw(%s)' % json.dumps(s))) if p.kind == 'link' else None
        if tw:
            for l in c['lines']:
                if tw(l) > c['card'][2] - 20:
                    fail('%s: the line "%s" is %d px, the card has %d' % (tag, l, tw(l), c['card'][2] - 20))
        for s in (title, text):
            if not CHARSET.match(s):
                fail('%s: a letter the font hasn\'t: %r' % (tag, s))
        for lab in ('BACK' if i else 'SKIP', 'DONE' if i == len(steps) - 1 else 'NEXT'):
            b = p.button(lab)
            if not b:
                fail('%s: no %s' % (tag, lab))
            elif b[3] < 24 or b[2] < 48:
                fail('%s: %s is %dx%d' % (tag, lab, b[2], b[3]))
        if p.kind == 'menu' and r and title in p.js('__menu.rows().map(function (x) { return x.label || ""; })'):
            sel = p.js('__menu.rows().map(function (x) { return x.label || ""; })')[t['sel']]
            if sel != title:
                fail('%s: the cursor is on %s' % (tag, sel))
        # a tap on the framed part itself (a row or a button that does something) reaches nothing under the tour
        if r and title in ('PICK ROM', 'CHANGE ROM', 'CONTINUE', 'START GAME'):   # 0.45's rows (START until 0.44)
            before = p.js('window.__calls.length')
            p.tap(r[0] + r[2] / 2, r[1] + r[3] / 2)
            t2 = p.tour()
            if not t2['card'] or t2['at'] != i:
                fail('%s: a tap on the framed part changed the step (to %s)' % (tag, t2['at']))
            if p.js('window.__calls.length') != before:
                fail('%s: a tap on the framed part reached it (%s)' % (tag, p.js('window.__calls')))
            taps[0] += 1
        if i < len(steps) - 1:
            p.press('NEXT')
    if not taps[0]:
        fail('%s: no step framed a part to tap' % name)
    # back one by BACK, then on again
    if len(steps) > 1:
        p.press('BACK')
        if p.tour()['at'] != len(steps) - 2:
            fail('%s: BACK from the last step went to %s' % (name, p.tour()['at']))
        p.press('NEXT')
    return steps


def run_case(br, kind, size, case):
    name = '%s_%s_%dx%d%s%s' % (kind, case['rom'], size[0], size[1], '_cont' if case.get('auto') else '', ('_' + case['how']) if case.get('how') else '')
    p = Pg(br, kind, size[0], size[1], case)
    steps = check_steps(p, name)
    if steps:
        words.append((name, steps))
        texts = ' '.join(s[1] for s in steps)
        if case['rom'] != 'ok' and 'needs' not in texts.lower():
            fail('%s: no step says it needs the ROM' % name)
        if case['rom'] == 'none' and kind == 'menu' and 'CONTINUE' in [s[0] for s in steps]:
            fail('%s: a step for CONTINUE with no ROM' % name)
        # DONE ends it, marks it seen, and a reload doesn't bring it back
        p.press('DONE')
        if p.tour()['card'] or not p.js('%s.tourSeen()' % p.hook):
            fail('%s: DONE didn\'t end the tour or mark it seen' % name)
        p.pg.reload()
        p.pg.wait_for_timeout(900)
        if kind == 'link':
            p.js("__som.set('screen', 'start')")
            p.redraw()
        if p.tour()['card']:
            fail('%s: the tour came back after DONE' % name)
        # again from its own button: APP TOUR in SYSTEM, or the start screen's TOUR
        if kind == 'menu':
            rows = p.js("__menu.go('settings'); __menu.go('system'); __menu.rows().map(function (x) { return x.label || ''; })")
            if 'APP TOUR' not in rows:
                fail('%s: no APP TOUR in SYSTEM (%s)' % (name, rows))
            else:
                # the cursor to it with the pad (SYSTEM's rows are all rows above it), then A, as a player would
                for _ in range(rows.index('APP TOUR')):
                    p.js("window.pad('down')")
                p.js("window.pad('ok')")
                p.redraw()
                t = p.tour()
                if not t['card'] or t['at'] != 0 or p.js('__menu.page()') != 'main':
                    fail('%s: APP TOUR didn\'t show the tour from its first step' % name)
                # the pad: B on the first skips
                p.js("window.pad('left')")
                p.redraw()
                if p.tour()['at'] != 0:
                    fail('%s: left on the first step did something' % name)
                p.js("window.pad('ok')"); p.redraw()
                p.js("window.pad('right')"); p.redraw()
                if p.tour()['at'] != 2:
                    fail('%s: A and right didn\'t step on (%s)' % (name, p.tour()['at']))
                p.js("window.pad('left')"); p.redraw()
                p.js("window.pad('back')"); p.redraw()
                if p.tour()['at'] != 0:
                    fail('%s: left and B didn\'t step back (%s)' % (name, p.tour()['at']))
                p.js("window.pad('back')"); p.redraw()
                if p.tour()['card']:
                    fail('%s: B on the first step didn\'t skip' % name)
                p.js("window.__mode = 'pause'; window.show('pause'); __menu.go('settings'); __menu.go('system')")
                if 'APP TOUR' in p.js("__menu.rows().map(function (x) { return x.label || ''; })"):
                    fail('%s: APP TOUR in the pause menu' % name)
        else:
            if not tap_label(p, 'TOUR'):
                fail('%s: no TOUR on the start screen' % name)
            t = p.tour()
            if not t['card'] or t['at'] != 0:
                fail('%s: TOUR didn\'t show the tour from its first step' % name)
            p.press('SKIP')
            if p.tour()['card']:
                fail('%s: SKIP didn\'t end the tour' % name)
            if p.js('__som.info().drawErr'):
                fail('%s: the page painted an error: %s' % (name, p.js('__som.info().drawErr')))
    for e in p.errors:
        fail('%s: page error %s' % (name, e))
    p.close()


def tap_label(p, label):
    for h in p.js('__som.hits()'):
        if h[4] == label:
            p.tap(h[0] + h[2] / 2, h[1] + h[3] / 2)
            return True
    return False


MENU_SIZES = [(832, 468), (640, 480), (480, 800), (960, 640), (768, 672)]     # the Duo's top; 4:3; portrait; the Konkr; 256 x 224
LINK_SIZES = [(640, 480), (277, 468), (768, 672)]                             # the Duo's lower screen, its side panel; 256 x 224
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for size in MENU_SIZES:
        for case in ({'rom': 'none', 'how': 'hinge'}, {'rom': 'wrong'}, {'rom': 'ok', 'how': 'hinge'}, {'rom': 'ok', 'auto': True, 'how': 'external'}):
            run_case(br, 'menu', size, case)
    for size in LINK_SIZES:
        for case in ({'rom': 'none'}, {'rom': 'wrong'}, {'rom': 'ok'}):
            run_case(br, 'link', size, case)
    br.close()
srv.shutdown()

seen = {}
with open(os.path.join(OUT, 'words.txt'), 'w') as f:
    for name, steps in words:
        key = json.dumps([s[:2] for s in steps])
        if key in seen:
            continue
        seen[key] = name
        f.write('== %s\n' % name)
        for i, s in enumerate(steps):
            f.write('%d %s: %s\n' % (i + 1, s[0], s[1]))
        f.write('\n')
for n in notes:
    print('note', n)
print('%d cases, %d step lists written to %s' % (len(words), len(seen), os.path.join(OUT, 'words.txt')))
print('TOURCHECK', 'FAIL: %d' % len(fails) if fails else 'PASS')
sys.exit(1 if fails else 0)
