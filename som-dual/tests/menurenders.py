#!/usr/bin/env python3
"""Every screen of the launcher and pause menu (app/assets/menu), for editing its words (Dec 3; the user: "give me a
render of every screen in launcher portion for text editing"). Headless Chromium with a Host mock that serves the
player's ROM and the app's default settings and buttons, at the Retroid Pocket Duo's top screen's shape (16:9, the menu's
398 x 224) at 3 pixels a menu pixel. Each page that scrolls is taken at as few scroll places as show every row. Also the
questions, the toasts, SAVE STATES' messages, the crash report (sample lines) and the screens before a ROM; since 0.33
RETROACHIEVEMENTS in each login and set state and ACHIEVEMENTS with a made-up list (Host.raList). Writes
NN name.png and index.md (each picture with the words drawn on it, and where each is written: menu.js, Sfc.java or
MainActivity.java, by line). Pictures hold the game's letters and frames (game art): OUT under ..\\Renders, local only.
    python3 tests/menurenders.py OUT
"""
import base64, http.server, json, os, re, sys, threading
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dualdrive import W  # noqa: E402
from rapics import made_up_png  # noqa: E402

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
APP = os.path.join(HERE, '..', 'app')
ASSETS = os.path.join(APP, 'assets')
ROM = open(os.path.join(W, 'rom', 'som.sfc'), 'rb').read()
SRC = {
    'menu.js': os.path.join(ASSETS, 'menu', 'menu.js'),
    'Sfc.java': os.path.join(APP, 'src', 'com', 'jack', 'somdual', 'Sfc.java'),
    'MainActivity.java': os.path.join(APP, 'src', 'com', 'jack', 'somdual', 'MainActivity.java'),
}
LINES = {k: open(p, encoding='utf-8').read().split('\n') for k, p in SRC.items()}
VERSION = re.search(r'VERSION = "([^"]+)"', '\n'.join(LINES['MainActivity.java'])).group(1)


def literals(f):
    """(line, string) for every string literal in the code of file f (comments left out)."""
    q = r"'((?:[^'\\]|\\.)*)'" if f == 'menu.js' else r'"((?:[^"\\]|\\.)*)"'
    out = []
    for i, l in enumerate(LINES[f]):
        code = re.sub(r'(^|\s)//.*$', '', l)
        if code.lstrip().startswith(('*', '/*')):
            continue
        out += [(i + 1, s.replace("\\'", "'").replace('\\"', '"')) for s in re.findall(q, code)]
    return out


LITS = {f: literals(f) for f in LINES}


def where(t):
    """Where a piece of text is written, as file:line (up to three places): the literals equal to it, else those it is
    built from (a literal of 4 or more letters inside it, or it inside a literal)."""
    t = t.strip()
    if not re.search('[A-Za-z0-9]', t):
        return ''
    exact, part = [], []
    for f in ('menu.js', 'Sfc.java', 'MainActivity.java'):
        for ln, s in LITS[f]:
            s2 = s.strip()
            if s2 == t:
                exact.append('%s:%d' % (f, ln))
            elif len(s2) >= 4 and re.search('[A-Z]{2}', s2) and (s2 in t or (len(t) >= 8 and t in s2)):
                part.append('%s:%d' % (f, ln))
    got = list(dict.fromkeys(exact or part))
    return ', '.join(got[:3]) + (', ...' if len(got) > 3 else '')


# The app's buttons as Binds.describe() gives them with its defaults: since 0.45 a row's controller keys first (key code
# order), then a keyboard's, and "pad" the controller's count (keyName's names: D-PAD UP, R SHIFT, ESC since 0.45).
BINDS = [
    ('UP', ['D-PAD UP'], 1), ('DOWN', ['D-PAD DOWN'], 1), ('LEFT', ['D-PAD LEFT'], 1), ('RIGHT', ['D-PAD RIGHT'], 1),
    ('B', ['B', 'Z'], 1), ('A', ['A', 'X'], 1), ('Y', ['Y', 'A'], 1), ('X', ['X', 'S'], 1), ('L', ['L1', 'Q'], 1),
    ('R', ['R1', 'W'], 1), ('SELECT', ['SELECT', 'R SHIFT'], 1), ('START', ['START', 'ENTER'], 1),
    ('MENU', ['MODE', 'ESC'], 1), ('FAST', ['R3', 'TAB'], 1), ('SAVE', ['L2', 'F5'], 1), ('LOAD', ['R2', 'F7'], 1),
    ('LINK PANEL', ['L3'], 1)]
binds = [{'name': n, 'keys': k, 'pad': p} for n, k, p in BINDS] + [{'name': 'COMBO KEY', 'head': 'COMBOS', 'keys': ['L3'], 'pad': 1}] + [
    {'name': n, 'keys': [k], 'pad': 1} for n, k in (('SAVE SLOT 1', 'L3 & L1'), ('LOAD SLOT 1', 'L3 & L2'),
                                                     ('REWIND', 'L3 & X'), ('FAST FORWARD', 'L3 & R1'))]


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
  var now = new Date(), today = new Date(now.getFullYear(), now.getMonth(), now.getDate(), 14, 5).getTime();
  window.__settings = {wide:true, aspect:'square', integer:false, touch:'auto', padOpacity:70, split:'auto', swap:false, gap:0,
    side:false, useExternal:true, layout:'second', skipLauncher:false, audio:true, overclock:true, allies:true, misses:true,
    rewind:true, qolSwing:false, qolAim:false, qolRing:false, qolChest:false, qolMp:false, qolMagic:false, qolRun:false, qolFix:false, qolCamera:false, stats:false, devUnlock:false, codeHp:false};
  window.__info = {version:'%s', rom:{present:true, ok:true, crc:'d0176b24', name:'som.sfc'}, auto:true, crash:[], crashFile:false,
    saves:3, saveFiles:11,                                         // 0.51: SAVE FILE's line (the battery save's games: files 1, 2 and 4)
    slots:[{n:1,time:today},{n:2,time:today-864e5-3600e3*5},{n:3,time:0},{n:4,time:0}], screens:{how:'hinge'}, linkShown:false,
    ra:{on:false, user:'', points:'', saved:'', state:'none', err:'', loading:false, noSet:false, gameErr:''}};   // 0.33, MainActivity.raJson
  window.__raList = 'null';                                       // Ra.achievementsJson
  window.__binds = %s;
  window.__saveOk = true; window.__loadOk = true;
  try { localStorage.setItem('somd.tour', '1'); } catch (e) {}     // the launcher's tour (0.30) only where asked for
  window.Host = {
    info: function(){ var o = JSON.parse(JSON.stringify(window.__info)); o.mode = window.__mode; o.settings = window.__settings; return JSON.stringify(o); },
    rom: function(off,len){ return off >= rom.length ? '' : b64(rom.subarray(off, Math.min(rom.length, off+len))); },
    binds: function(){ return JSON.stringify(window.__binds); },
    set: function(k,v){ window.__settings[k] = v === 'true' ? true : v === 'false' ? false : v; }, thumb: function(){ return ''; },
    start: function(){}, resume: function(){}, pickRom: function(){}, save: function(){ return window.__saveOk; },
    load: function(){ return window.__loadOk; }, dev: function(w){ return w === 'hp' ? 'HP AND MP FULL' : '999999 GP'; },
    rebind: function(i){ window.__rebind = i; }, cancelRebind: function(){ window.__rebind = -1; }, resetBinds: function(){},
    clearBind: function(i){ if (window.__rebind !== i) return; window.__rebind = -1;     // 0.45: as MainActivity's, on its UI thread
      var b = window.__binds[i]; if (b) { b.keys = []; b.pad = 0; }
      if (b && b.head) window.__binds.forEach(function (c, j) { if (j > i) c.keys = c.keys.map(function (k) { return '& ' + k.split(' & ').pop(); }); });
      setTimeout(function () { window.onRebind && onRebind(i, -3); }, 0); },
    crashSeen: function(){}, showLink: function(){},
    reset: function(){}, quit: function(){}, exit: function(){},
    pickSave: function(){}, importSave: function(yes){ window.__imported = yes; }, exportSave: function(){ window.__exported = true; },
    raOn: function(v){ window.__info.ra.on = v === true || v === 'true'; }, raLogin: function(){ window.__raLogin = true; },
    raLogout: function(){}, raList: function(){ return window.__raList; }
  };
})();
""" % (base64.b64encode(ROM).decode(), VERSION, json.dumps(binds))
# Every piece of text the menu draws goes through the kit's text(): recorded while one frame is drawn.
REC = """
(function(){
  ['Kit', 'Plain'].forEach(function (k) {
    var o = SOM[k].prototype.text;
    SOM[k].prototype.text = function (g, s, x, y, c) { if (window.__rec) window.__rec.push([String(s), Math.round(x), Math.round(y), c || 'w']); return o.apply(this, arguments); };
  });
  window.__cap = function () { window.__rec = []; window.refresh(); var r = window.__rec; window.__rec = null; return r; };
})();
"""

shots = []          # (file, title, note, texts)


def lines_of(rec):
    """The text drawn, as lines: pieces on one row (within 3 px) joined with ' | ', top to bottom."""
    rows = []
    for s, x, y, c in sorted(rec, key=lambda r: (r[2], r[1])):
        if not s.strip():
            continue
        if rows and abs(rows[-1][0] - y) <= 3:
            rows[-1][1].append((x, s))
        else:
            rows.append([y, [(x, s)]])
    return [[s for x, s in sorted(r[1])] for r in rows]


def shot(pg, title, note=''):
    n = len(shots) + 1
    rec = pg.evaluate('__cap()')
    fn = '%02d %s.png' % (n, title)
    pg.screenshot(path=os.path.join(OUT, fn))
    shots.append((fn, title, note, lines_of(rec)))
    print(fn, flush=True)


def show(pg, mode='launcher', page='main', downs=0):
    pg.evaluate("window.__mode = '%s'; window.show('%s')" % (mode, mode))
    if page == 'buttons':                           # its row on CONTROLS loads the buttons first, as a player gets there
        pg.evaluate("__menu.go('controls'); window.pad('down'); window.pad('down'); window.pad('ok')")
    elif page != 'main':
        pg.evaluate("__menu.go('%s')" % page)
    for _ in range(downs):
        pg.evaluate("window.pad('down')")
    pg.wait_for_timeout(120)


def page_shots(pg, mode, page, title, note=''):
    """A page at as few scroll places as show every row: the d-pad's places down the list, then a greedy cover."""
    show(pg, mode, page)
    n_rows = len(pg.evaluate('__menu.rows()'))
    places, last = [], None
    for n in range(n_rows + 2):
        v = pg.evaluate('__menu.view()')
        if last is not None and v[0] < last:
            break
        places.append((n, v[0], v[1]))
        last = v[0]
        pg.evaluate("window.pad('down')")
    vis = places[0][2]
    if n_rows <= vis:
        show(pg, mode, page)
        shot(pg, title, note)
        return
    chosen, cover = [places[0]], vis
    while cover < n_rows:
        nxt = [p for p in places if p[1] <= cover and p[1] > chosen[-1][1]]
        if not nxt:
            break
        p = max(nxt, key=lambda p: p[1])
        chosen.append(p)
        cover = p[1] + vis
    for k, (n, s, v) in enumerate(chosen):
        show(pg, mode, page, n)
        shot(pg, '%s, part %d of %d' % (title, k + 1, len(chosen)), note if k == 0 else '')


def tour_shots(pg, when, note):
    """The launcher's tour (0.30), every step as the launcher stands now."""
    show(pg)
    n = len(pg.evaluate('__menu.tour().steps'))
    for i in range(n):
        pg.evaluate('__menu.tourGo(%d)' % i)
        shot(pg, 'Tour %s, step %d of %d, %s' % (when, i + 1, n, pg.evaluate('__menu.tour().card.title')), note if i == 0 else '')
    pg.evaluate('__menu.tourGo(-1)')


def settings(pg, **kv):
    pg.evaluate('Object.assign(window.__settings, %s)' % json.dumps(kv))


def info(pg, **kv):
    pg.evaluate('Object.assign(window.__info, %s)' % json.dumps(kv))


def ra(pg, **kv):
    """RetroAchievements' state as MainActivity.raJson gives it (0.33)."""
    pg.evaluate('Object.assign(window.__info.ra, %s)' % json.dumps(kv))


RA_OFF = dict(on=False, user='', points='', saved='', state='none', err='', loading=False, noSet=False, gameErr='',
              game=None, unlocked=None, total=None)
# ACHIEVEMENTS' list as Ra.achievementsJson gives it: made-up entries (not RetroAchievements' own), one in each group;
# 0.34: made-up badges and icon (/ra-test/, rapics.py; the app gives file:// ones), "one point" with none fetched yet
_t = 1796392800   # Dec 4 2026
RA_LIST = {'title': 'Secret of Mana', 'icon': '/ra-test/g_1.png', 'unlocked': 2, 'total': 85, 'points': 15, 'pointsTotal': 800,
           'unsupported': 1, 'list': [
    {'b': 5, 'id': 1, 'pts': 10, 'title': 'Sample: a recent unlock', 'desc': 'A made-up achievement unlocked in this session.',
     'prog': '', 'pct': 0, 'time': _t, 'type': 2, 'rarity': 41.5, 'badge': '/ra-test/b_1.png'},
    {'b': 7, 'id': 2, 'pts': 5, 'title': 'Sample: almost there', 'desc': 'A made-up one that counts, at 80%.',
     'prog': '480/600', 'pct': 80, 'time': 0, 'type': 0, 'rarity': 12.25, 'badge': '/ra-test/b_2.png'},
    {'b': 1, 'id': 3, 'pts': 25, 'title': 'Sample: a locked one with a title long enough to wrap',
     'desc': 'A made-up description long enough to take more than one line here, as many in the set do.',
     'prog': '', 'pct': 0, 'time': 0, 'type': 1, 'rarity': 3.1, 'badge': '/ra-test/b_3.png'},
    {'b': 1, 'id': 4, 'pts': 1, 'title': 'Sample: one point', 'desc': 'A made-up win condition.',
     'prog': '', 'pct': 0, 'time': 0, 'type': 3, 'rarity': 0.4, 'badge': ''},
    {'b': 3, 'id': 5, 'pts': 5, 'title': 'Sample: not checked', 'desc': 'A made-up one that reads memory the app has not got.',
     'prog': '', 'pct': 0, 'time': 0, 'type': 0, 'rarity': 0, 'badge': '/ra-test/b_5.png'},
    {'b': 2, 'id': 6, 'pts': 5, 'title': 'Sample: unlocked before', 'desc': 'A made-up one unlocked in another session.',
     'prog': '', 'pct': 0, 'time': _t - 86400 * 40, 'type': 0, 'rarity': 60, 'badge': '/ra-test/b_6.png'}]}


def ach_shots(pg, title, note=''):
    """ACHIEVEMENTS (0.33), opened from the pause menu's row as a player does: the top, then down the list to BACK."""
    show(pg, 'pause')
    pg.evaluate("(function(){ var r = __menu.rows(); for (var i = 0; i < r.length; i++) if (r[i].label === 'ACHIEVEMENTS') { r[i].fn(); return; } })()")
    pg.wait_for_timeout(400)                         # 0.34: the badges loaded and drawn
    n = len(json.loads(pg.evaluate('window.__raList')).get('list', [])) if pg.evaluate('window.__raList') != 'null' else 0
    seen, k = -1, 0
    while True:
        a = pg.evaluate('__menu.ach()')
        if a['top'] != seen or a['sel'] >= n:
            shot(pg, '%s, %s' % (title, 'BACK picked' if a['sel'] >= n else 'part %d' % (k + 1)), note if k == 0 else '')
            seen, k = a['top'], k + 1
        if a['sel'] >= n:
            break
        pg.evaluate("window.pad('down')")
        pg.wait_for_timeout(60)
    pg.evaluate("window.pad('back')")


errors = []
with sync_playwright() as pw:
    br = pw.chromium.launch()
    pg = br.new_page(viewport={'width': 1194, 'height': 672})
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
    pg.add_init_script(MOCK)
    pg.goto('http://127.0.0.1:%d/menu/index.html' % PORT)
    pg.wait_for_timeout(800)
    pg.evaluate(REC)
    pg.evaluate('window.refresh()')
    pg.wait_for_timeout(1500)                       # the kit built from the ROM

    # ---- the launcher
    show(pg)
    shot(pg, 'Launcher, a game saved', 'The launcher once a ROM is picked and a game has been played (CONTINUE). Since 0.45 the standard layout (Portrait of Ruin Dual 0.35\'s): one column of buttons, the ROM\'s line under it, and at the foot the version, the core and its licence, and how the screens are used: DUAL SCREEN here; also SPLIT, SECOND DISPLAY, SIDE PANEL or ONE SCREEN.')
    info(pg, auto=False)
    show(pg)
    shot(pg, 'Launcher, no game yet', 'The ROM picked, no game played yet: START GAME starts at once.')
    info(pg, auto=True)
    tour_shots(pg, 'with a game saved', 'The app tour (0.30): it shows the first time the launcher does, and again from APP TOUR in SYSTEM. SKIP or BACK, NEXT or DONE; the pad\'s A is NEXT, B BACK. Its steps follow the rows the launcher has.')
    show(pg, downs=1)
    pg.evaluate("window.pad('ok')")
    shot(pg, 'Launcher, START GAME asked', 'With a game saved START GAME asks first: the button turns red and reads SURE?, the line says what a second press does. A move, B or 3 s lets go.')
    pg.evaluate("window.pad('back')")
    show(pg, 'launcher', 'states')
    shot(pg, 'SAVE STATES (the launcher)', 'From the launcher SAVE is dim: only a load. Slot pictures are blank in this mock (the app shows each save\'s picture).')
    pg.evaluate('__menu.tap(1)')
    shot(pg, 'SAVE STATES, a load armed', 'A first tap on LOAD arms it (SURE?) and says what the second tap does.')
    show(pg, 'launcher', 'settings')
    shot(pg, 'SETTINGS')
    page_shots(pg, 'launcher', 'display', 'DISPLAY')
    page_shots(pg, 'launcher', 'graphics', 'GRAPHICS', 'New in Dual 0.59, everything off at first; CLOUD SHADE, WEATHER and SHADOWS since 0.61.')
    page_shots(pg, 'launcher', 'screens', 'SCREENS', 'LAYOUT SECOND SCREEN with SPLIT AUTO (the default).')
    settings(pg, split='lr')
    page_shots(pg, 'launcher', 'screens', 'SCREENS, split side by side', 'SPLIT SIDE BY SIDE or TOP AND BOTTOM adds HINGE GAP.')
    settings(pg, split='auto', layout='single')
    page_shots(pg, 'launcher', 'screens', 'SCREENS, one screen', 'LAYOUT ONE SCREEN hides the rest.')
    settings(pg, layout='second')
    page_shots(pg, 'launcher', 'controls', 'CONTROLS')
    page_shots(pg, 'launcher', 'buttons', 'CONTROLLER BUTTONS', 'Each button\'s keys, the app\'s defaults: the controller\'s first, then a keyboard\'s in grey (since 0.45; before, the keyboard\'s letters came first, as "Z B"). A key\'s name is Android\'s (D-PAD UP, ...) but for the face buttons and stick clicks, ESC and R SHIFT (MainActivity.java keyName).')
    show(pg, 'launcher', 'buttons')
    pg.evaluate("window.pad('ok')")
    shot(pg, 'CONTROLLER BUTTONS, waiting for a key', 'After A on a row, until a key is pressed (BACK cancels). 0.45: with no press in 4 s the row is left with no key.')
    pg.evaluate("window.pad('back')")
    shot(pg, 'CONTROLLER BUTTONS, wait cancelled', 'BACK while waiting: nothing changed.')
    for _ in range(17):                              # the COMBO KEY
        pg.evaluate("window.pad('down')")
    pg.evaluate("__menu.waitMs(300); window.pad('ok')")
    pg.wait_for_timeout(700)
    shot(pg, 'CONTROLLER BUTTONS, COMBO KEY cleared', 'No press in 4 s (here 0.3 s): the COMBO KEY has none, and the combos show their own key alone until one is set.')
    pg.evaluate("window.pad('down')")
    shot(pg, 'CONTROLLER BUTTONS, a combo with no COMBO KEY', 'The line under the columns on a combo\'s row while there is no COMBO KEY.')
    pg.evaluate("__menu.waitMs(4000); window.__binds = %s" % json.dumps(binds))
    page_shots(pg, 'launcher', 'gameplay', 'GAMEPLAY')
    pg.evaluate("window.__binds = window.__binds.map(function (b) { return b.name === 'REWIND' ? {name: b.name, keys: []} : b; })")
    page_shots(pg, 'launcher', 'gameplay', 'GAMEPLAY, no REWIND combo', 'REWIND\'s note when its combo has been unbound.')
    pg.evaluate("window.__binds = %s" % json.dumps(binds))
    settings(pg, devUnlock=True)
    page_shots(pg, 'launcher', 'gameplay', 'GAMEPLAY, playtest codes shown', 'With the Konami code entered on the launcher: PLAYTEST CODES at the list\'s foot.')
    page_shots(pg, 'launcher', 'dev', 'PLAYTEST CODES')
    settings(pg, devUnlock=False)
    page_shots(pg, 'launcher', 'qol', 'QUALITY OF LIFE', 'New in Dual 0.25.')
    # RetroAchievements (0.33): the page in each login state. LOG IN opens Android's dialog (name, password), not drawn here
    page_shots(pg, 'launcher', 'ra', 'RETROACHIEVEMENTS, off', 'New in Dual 0.33, off by default. The lines under the rows are drawn in green, red or gold by state.')
    ra(pg, on=True)
    page_shots(pg, 'launcher', 'ra', 'RETROACHIEVEMENTS, on, not logged in', 'LOG IN opens a dialog with the player\'s RetroAchievements name and password (Android\'s own, not the game\'s letters).')
    ra(pg, state='busy', saved='PLAYER')
    page_shots(pg, 'launcher', 'ra', 'RETROACHIEVEMENTS, logging in')
    ra(pg, state='failed', err='Invalid user/password combination. Please try again.')
    page_shots(pg, 'launcher', 'ra', 'RETROACHIEVEMENTS, login failed', 'The reason is RetroAchievements\' own words (a sample here), in the game\'s letters.')
    ra(pg, state='none', err='The access token has expired. Please log in again.')
    page_shots(pg, 'launcher', 'ra', 'RETROACHIEVEMENTS, log in again', 'The kept login refused (an expired token): it is forgotten and the player asked to log in again.')
    ra(pg, state='in', err='', user='PLAYER', points='125', saved='PLAYER')
    page_shots(pg, 'launcher', 'ra', 'RETROACHIEVEMENTS, logged in', 'From the launcher: no set until a game starts.')
    page_shots(pg, 'launcher', 'system', 'SYSTEM', 'APP TOUR from the launcher only. IMPORT SAVE was here until 0.50; since 0.51 it is on the launcher\'s SAVE FILE page.')
    # SAVE FILE (0.51; the user: "Look at PoR for layout: We need a export save option"): Portrait of Ruin Dual 0.37's page
    page_shots(pg, 'launcher', 'save', 'SAVE FILE', 'New in 0.51, from the launcher\'s SAVE FILE row (Portrait of Ruin Dual\'s layout): IMPORT SAVE FILE (IMPORT SAVE in SYSTEM until 0.50) and EXPORT SAVE FILE. The first line says which of the game\'s four files hold a game; then the row\'s note.')
    info(pg, saves=1, saveFiles=2)
    page_shots(pg, 'launcher', 'save', 'SAVE FILE, one saved game', 'The line\'s words for one file.')
    info(pg, saves=0, saveFiles=0)
    page_shots(pg, 'launcher', 'save', 'SAVE FILE, no saved games', 'No game in the Dual\'s save (none played yet): EXPORT SAVE FILE is dim.')
    info(pg, saves=3, saveFiles=11)
    show(pg, 'launcher', 'save')
    pg.evaluate('window.saveAsk(3, 2)')
    shot(pg, 'IMPORT SAVE FILE, asked', 'After a file that is the game\'s save is picked, when the Dual\'s own save has a game in it (with none it imports at once). NO or BACK drops it.')
    pg.evaluate("window.pad('back')")
    for t, why, p in (('PLAYTEST CODES ON', 'the Konami code entered', 'main'), ('PLAYTEST CODES HIDDEN', 'the Konami code again', 'main'),
                      ('IMPORTED 3 SAVED GAMES', 'IMPORT SAVE FILE, YES (or a file picked when the Dual had no save)', 'save'),
                      ('NOT A SECRET OF MANA SAVE', 'IMPORT SAVE FILE, a file that isn\'t the game\'s 8 KB save', 'save'),
                      ('NO SAVED GAMES IN THAT FILE', 'IMPORT SAVE FILE, the game\'s save with no game in it', 'save'),
                      ('COULD NOT READ THAT FILE', 'IMPORT SAVE FILE or PICK ROM, a file Android wouldn\'t open', 'save'),
                      ('EXPORTED 3 SAVED GAMES', 'EXPORT SAVE FILE, written where the player picked (0.51)', 'save'),
                      ('COULD NOT WRITE THE FILE', 'EXPORT SAVE FILE, a place Android wouldn\'t write to (0.51)', 'save'),
                      ('NO SAVED GAMES TO EXPORT', 'EXPORT SAVE FILE with no game saved (its row is dim then; 0.51)', 'save'),
                      ('THE GAME IS STILL CLOSING', 'IMPORT or EXPORT SAVE FILE straight after QUIT TO TITLE (0.51)', 'save'),
                      ('DEFAULTS BACK', 'CONTROLLER BUTTONS, BACK TO DEFAULTS', 'buttons'),
                      ('START A GAME FIRST', 'a playtest code from the launcher', 'dev'),
                      ('HP AND MP FULL', 'REFILL HP AND MP, in a game', 'dev'), ('999999 GP', '999999 GP, in a game', 'dev')):
        show(pg, 'launcher', p)
        pg.evaluate('window.toast(%s)' % json.dumps(t))
        shot(pg, 'Toast, %s' % t.replace('?', ''), 'A message at the foot for 2 s: after %s.' % why)
    # 0.33: RetroAchievements' messages (Ra's say) as toasts when the menu is on another page than RETROACHIEVEMENTS;
    # one too long for a toast shows its start (the page has the rest)
    for m, why in (('LOGGED IN AS PLAYER', 'LOG IN went through'),
                   ('THE ACCESS TOKEN HAS EXPIRED. PLEASE LOG IN AGAIN.', 'the kept login refused at the app\'s start (RetroAchievements\' words)'),
                   ('COULD NOT LOG IN: NO RESPONSE', 'the kept login at the app\'s start with no network')):
        show(pg, 'launcher', 'main')
        pg.evaluate('window.say(%s)' % json.dumps(m))
        shot(pg, 'Toast, RA, %s' % m[:24].strip(' .'), 'A RetroAchievements message: after %s. Given "%s".' % (why, m))
    pg.wait_for_timeout(2300)                       # the last toast gone before the next pictures
    info(pg, crash=['THE LAST RUN STOPPED', 'SAMPLE LINE: WHAT ANDROID SAW', 'SAMPLE: AT COM.JACK.SOMDUAL.MAINACTIVITY'], crashFile=True)
    show(pg)
    shot(pg, 'Crash report', 'On the start after a run that stopped, until a press. Only the first line and the two at the foot are the app\'s; the rest is what Android saw (sample lines here).')
    pg.evaluate("window.pad('ok')")
    info(pg, crash=[], crashFile=False)

    # ---- the pause menu
    show(pg, 'pause')
    shot(pg, 'Pause menu', 'In a game. LINK SCREEN shows only while the Link screen is hidden.')
    show(pg, 'pause', 'main', 4)
    pg.evaluate("window.pad('ok')")
    shot(pg, 'Pause menu, RESET asked')
    pg.evaluate("window.pad('back')")
    show(pg, 'pause', 'states')
    shot(pg, 'SAVE STATES (in a game)')
    pg.evaluate('__menu.tap(0)')
    shot(pg, 'SAVE STATES, a save over armed', 'SAVE on a used slot arms first.')
    pg.evaluate('__menu.tap(4)')
    shot(pg, 'SAVE STATES, saved', 'SAVE on an empty slot saves at once.')
    pg.evaluate('window.__saveOk = false; __menu.tap(6)')
    shot(pg, 'SAVE STATES, save failed')
    pg.evaluate('window.__saveOk = true; window.__loadOk = false; __menu.tap(1); __menu.tap(1)')
    shot(pg, 'SAVE STATES, load failed')
    pg.evaluate('window.__loadOk = true')
    show(pg, 'pause', 'settings')
    shot(pg, 'SETTINGS (in a game)', 'The same pages as from the launcher.')
    page_shots(pg, 'pause', 'system', 'SYSTEM (in a game)', 'No APP TOUR in a game; the note says where SAVE FILE is (the launcher, since 0.51).')

    # ---- RetroAchievements in a game (0.33)
    ra(pg, loading=True)
    page_shots(pg, 'pause', 'ra', 'RETROACHIEVEMENTS (in a game), fetching', 'The set asked for at the game\'s start.')
    ra(pg, loading=False, noSet=True)
    page_shots(pg, 'pause', 'ra', 'RETROACHIEVEMENTS (in a game), no set', 'A ROM RetroAchievements has no set for (only a changed ROM: the USA ROM has its set).')
    ra(pg, noSet=False, gameErr='No response')
    page_shots(pg, 'pause', 'ra', 'RETROACHIEVEMENTS (in a game), could not fetch', 'No network: asked again when the game goes on after the menu.')
    ra(pg, gameErr='', game='Secret of Mana', unlocked='2', total='85')
    page_shots(pg, 'pause', 'ra', 'RETROACHIEVEMENTS (in a game), the set loaded', 'The set\'s title as RetroAchievements gives it, and the core set\'s count (the bonus set, Rare Drops, isn\'t counted).')
    show(pg, 'pause')
    shot(pg, 'Pause menu with ACHIEVEMENTS', 'ACHIEVEMENTS under SAVE STATES while a set is loaded (not on the launcher: its rows fill the screen).')
    pg.evaluate('window.__raList = %s' % json.dumps(json.dumps(RA_LIST)))
    ach_shots(pg, 'ACHIEVEMENTS', 'Up and down move a row (BACK after the last), left and right a group, B goes back; a finger scrolls. The entries and their badges are made up (not RetroAchievements\' own): one in each group. Titles turn gold once unlocked; a locked badge is grey and dark; how many players have one shows once it is unlocked; "one point" has no picture yet (a dark square).')
    pg.evaluate("window.__raList = 'null'")
    ach_shots(pg, 'ACHIEVEMENTS, none loaded', 'What the page says if it finds no set (its row shows only while one is loaded, so rarely seen).')
    ra(pg, **RA_OFF)

    # ---- before a ROM
    info(pg, rom={'present': True, 'ok': False, 'crc': '1a2b3c4d', 'name': 'other.sfc'})
    show(pg)
    pg.wait_for_timeout(300)
    shot(pg, 'Launcher, not this ROM', 'A ROM that isn\'t Secret of Mana (USA): its CRC32 in the line (here a made-up one). Until a good ROM is picked, the menus are drawn in a plain font.')
    info(pg, rom={'present': False, 'ok': False})
    show(pg)
    shot(pg, 'Launcher, no ROM yet', 'The first start.')
    tour_shots(pg, 'with no ROM', 'The app tour on the first start, before a ROM: it says the Dual needs one.')
    page_shots(pg, 'launcher', 'system', 'SYSTEM, no ROM yet', 'PICK ROM in place of CHANGE ROM.')
    br.close()
srv.shutdown()

# ---- the index
out = ['# Secret of Mana Dual %s: the launcher and pause menu, every screen' % VERSION, '',
       'Made by `som-dual\\tests\\menurenders.py` for editing the menu\'s words: each picture, then the words drawn on it, line by line',
       '(` | ` between pieces on one line), and where each is written (up to three places; a word used in more places shows each,',
       'such as a page\'s row and its title). Lines with no place are built from pieces (a version, a time, a count) or come from',
       'Android (key names, a crash\'s lines). Not here: the messages over the game itself (LOADED SLOT 1, REWIND and the like) and',
       'the Link screen.', '',
       '**How to ask for changes:** name the picture\'s number and the words as they are, and the words you want. The menu\'s',
       'letters are the game\'s: letters, digits and `. , / \' : - % ! & ?` only (no `+`, no brackets). A note line holds about 28',
       'letters; a row\'s name and its value share about 28.', '',
       'The pictures hold the game\'s letters and window frames from the ROM: keep them on this PC.', '']
for fn, title, note, lines in shots:
    out += ['## %s' % fn[:-4], '']
    if note:
        out += [note, '']
    out += ['![%s](%s)' % (title, fn.replace(' ', '%20')), '', '| Line | Words | Where |', '|---|---|---|']
    for i, parts in enumerate(lines):
        w = list(dict.fromkeys(where(p) for p in parts if where(p)))
        out.append('| %d | %s | %s |' % (i + 1, ' &#124; '.join(p.replace('|', '&#124;') for p in parts), '; '.join(w)))
    out.append('')
open(os.path.join(OUT, 'index.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
for e in errors:
    print('ERROR', e)
print('%d pictures, %s' % (len(shots), 'FAIL' if errors else 'PASS'))
sys.exit(1 if errors else 0)
