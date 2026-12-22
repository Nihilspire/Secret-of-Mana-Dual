#!/usr/bin/env python3
"""SIGNED CARDS in the launcher's SETTINGS and the pause menu (Dual 0.52): menu.js in headless Chromium with a Host mock
that has the player's ROM, at the Duo's top screen, 4:3, the Konkr, the AYANEO Pocket S across and upright and 256 x 224,
each at its density. The row only once there's a card, in its place in both menus, every page round it still fitting; the
card's three sides (numbers, weapon levels, magic levels) with the widest names and figures: every word on the screen, in
the card's window and clear of the others; the signature's ink inside its box; the pad (up and down, left and right, A, B);
DELETE asked first, a double press not its answer, the Host given the card's time as text; a card deleted, the last one, a
delete that fails; every tap; a card signed while the page is open. No script errors.
    python3 tests/cardsmenu.py OUT        (about 30 s; pictures hold the game's letters: OUT under ..\\Renders)
"""
import base64, http.server, json, os, sys, threading
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from playwright.sync_api import sync_playwright  # noqa: E402
from dualdrive import W as WORK  # noqa: E402

OUT = os.path.abspath(sys.argv[1])
os.makedirs(OUT, exist_ok=True)
ASSETS = os.path.join(HERE, '..', 'app', 'assets')
LINK = os.path.join(HERE, '..', '..', 'som-link', 'page')
SIZES = [('Duo top', 832, 468, 2.31), ('4x3', 640, 480, 2), ('Konkr', 640, 427, 1.5), ('Pocket S', 640, 360, 4), ('Pocket S upright', 360, 640, 4), ('256x224', 256, 224, 1)]
fails = []


def ok(c, what):
    print(('ok   ' if c else 'FAIL ') + what, flush=True)
    if not c:
        fails.append(what)


class H(http.server.SimpleHTTPRequestHandler):
    """The menu from app/assets, the Link's kit from ..\\som-link\\page (app/assets/link is only the last build's copy)."""
    def log_message(self, *a):
        pass

    def translate_path(self, path):
        p = path.split('?')[0].lstrip('/')
        return os.path.join(LINK, p[5:]) if p.startswith('link/') else os.path.join(ASSETS, p)


def card(at, names=('Randi', 'Purim', 'Popoie'), end=True, dev=False, wide=False, ink=None):
    wl = ['Glove', 'Sword', 'Axe', 'Spear', 'Whip', 'Bow', 'Boomerang', 'Javelin']
    sp = ['Gnome', 'Undine', 'Salamando', 'Sylphid', 'Luna', 'Dryad', 'Shade', 'Lumina']
    lv = 99 if wide else 63
    tiles = [[names[0], 'Lv %d' % lv, lv / 99], [names[1], 'Lv %d' % lv, lv / 99], [names[2], 'Lv %d' % lv, lv / 99], ['Spirits', '8/8', 1],
             ['Weapon orbs', '64/64', 1], ['Gold', '9,999,999' if wide else '48,210', -1], ['Weapon skill', '100%', 1], ['Magic', '100%' if wide else '61%', 1 if wide else .61],
             ['Forged', '64/64' if wide else '41/64', 1 if wide else .64], ['Party exp', '29,999,997' if wide else '1,204,331', -1]]
    return {'at': at, 'v': '0.52', 'end': end, 'dev': dev, 'tiles': tiles,
            'lists': [{'n': 'Weapons', 'h': list(names), 'r': [[w, 8, (i * 3) % 9, i % 5] for i, w in enumerate(wl)]},
                      {'n': 'Magic', 'h': list(names[1:]), 'r': [[s, None if i == 6 else 8, None if i == 7 else i] for i, s in enumerate(sp)]}],
            's': ink if ink is not None else [[[.1, .3], [.2, .1], [.3, .3], [.4, .1], [.5, .3]], [[.6, .2], [.9, .25]]]}


CARDS = [card(1797663900000, names=('WWWWWW', 'MMMMMM', 'QWQWQW'), dev=True, wide=True), card(1797577500000), card(1797400000000, end=False, ink=[]), card(1797300000000, ink=[[[.2, .2]]])]
MOCK = """
(function(){
  var rom = atob('%s'); window.__mode = 'launcher'; window.__list = %s; window.__ra = true; window.__drops = []; window.__dropOk = true;
  try { localStorage.setItem('somd.tour', '1'); if (window.__blue) localStorage.setItem('soml.prefs', '{"grey":false}'); } catch (e) {}
  window.Host = {
    info: function(){ return JSON.stringify({version:'0.52', mode: __mode, rom:{present:true, ok:true, crc:'d0176b24', name:'som.sfc'}, auto:true, saves:2, saveFiles:5, cards: __list.length,
      settings:{wide:true, audio:true, layout:'single', split:'auto'}, slots:[], screens:{how:'panel'}, linkShown: false,
      ra: __ra ? {on:true, user:'PLAYER', points:'1', saved:'PLAYER', state:'in', err:'', game:'Secret of Mana', unlocked:'1', total:'85', loading:false, noSet:false, gameErr:''} : null}); },
    rom: function(o,n){ return btoa(rom.substr(o, n)); }, binds: function(){ return '[]'; }, thumb: function(){ return ''; }, set: function(){}, pickSave: function(){}, exportSave: function(){},
    start: function(){}, resume: function(){ window.__resumed = true; }, pickRom: function(){}, raList: function(){ return '{"list":[]}'; },
    cards: function(){ return JSON.stringify(__list); },
    dropCard: function(at){ __drops.push(at); if (!__dropOk) return false; __list = __list.filter(function(c){ return String(c.at) !== at; }); return true; }
  };
})();
""" % (base64.b64encode(open(os.path.join(WORK, 'rom', 'som.sfc'), 'rb').read()).decode(), json.dumps(CARDS))


def over(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def page_check(pg, tag):
    c = pg.evaluate('__menu.cards()'); d = c['drawn']; W, H, B = d['W'], d['H'], d['boxes']
    inside = lambda r: r[0] >= 0 and r[1] >= 0 and r[0] + r[2] <= W and r[1] + r[3] <= H
    words = [[x, y, w, 11] for s, x, y, w in d['words']]
    win = B['card']
    off = [s for (s, x, y, w), r in zip(d['words'], words) if r[0] < win[0] + 8 or r[0] + r[2] > win[0] + win[2] - 8 or r[1] < win[1] + 7 or r[1] + r[3] > win[1] + win[3] - 4]
    both = [(d['words'][i][0], d['words'][j][0]) for i in range(len(words)) for j in range(i) if over(words[i], words[j])]
    cut = [s for s, x, y, w in d['words'] if s.endswith('...')]
    ok(not off and not both and all(inside(b) for b in B.values()), '%s: %d words in the window, apart, every box on the screen%s' % (tag, len(words), ' %s %s' % (off, both) if off or both else ''))
    names = [k for k in B if k != 'card']
    ok(not [1 for i, a in enumerate(names) for b in names[:i] if over(B[a], B[b]) and {a, b} != {'sign'}] and all(not over(B['card'], B[k]) for k in names), '%s: the boxes apart' % tag)
    lw = pg.evaluate('__menu.tw(%s)' % json.dumps(d['line']))
    ok(lw <= W - 4, '%s: the line fits ("%s", %d of %d)' % (tag, d['line'], lw, W))
    return c, cut


def ink_check(pg, tag, some=True, least=30):
    """The #pics canvas' lit pixels, all inside the signature's box."""
    r = pg.evaluate("""(function(){ var p = document.getElementById('pics'), c = __menu.cards().drawn, d = p.getContext('2d').getImageData(0, 0, p.width, p.height).data, x0=1e9, y0=1e9, x1=-1, y1=-1, n=0;
      for (var y = 0; y < p.height; y++) for (var x = 0; x < p.width; x++) if (d[(y * p.width + x) * 4 + 3] > 40) { n++; x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
      return [n, x0 * c.W / p.width, y0 * c.H / p.height, x1 * c.W / p.width, y1 * c.H / p.height, c.boxes.sign]; })()""")
    n, x0, y0, x1, y1, b = r
    if not some:
        ok(n == 0, '%s: no ink' % tag)
        return
    ok(n > least and x0 >= b[0] and y0 >= b[1] and x1 <= b[0] + b[2] and y1 <= b[1] + b[3], '%s: the signature inside its box (%d px lit)' % (tag, n))


def tap(pg, name):
    b = pg.evaluate('__menu.cards().drawn')['boxes'][name]; d = pg.evaluate('[innerWidth / __menu.cards().drawn.W, innerHeight / __menu.cards().drawn.H]')
    pg.mouse.click((b[0] + b[2] / 2) * d[0], (b[1] + b[3] / 2) * d[1]); pg.wait_for_timeout(40)


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for name, w, h, dpr in SIZES:
        pg = br.new_page(viewport={'width': w, 'height': h}, device_scale_factor=dpr)
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        if name == '4x3':
            pg.add_init_script('window.__blue = true;')
        pg.add_init_script(MOCK)
        pg.goto('http://127.0.0.1:%d/menu/index.html' % srv.server_address[1]); pg.wait_for_timeout(600)
        P = lambda *k: [pg.evaluate("pad('%s')" % x) for x in k]
        rows = lambda: [r.get('label') for r in pg.evaluate('__menu.rows()')]
        shot = lambda what: pg.screenshot(path=os.path.join(OUT, '%s %s.png' % (name, what)))
        # the row
        for mode, where in (('launcher', 'settings'), ('pause', 'main')):
            for n in (0, 1):
                pg.evaluate("window.__keep = window.__keep || __list; __list = %s; __mode = '%s'; show('%s'); %s" % ('[]' if not n else '__keep', mode, mode, "__menu.go('settings'); refresh()" if where == 'settings' else 'refresh()'))
                L, R = pg.evaluate('__menu.layout()'), rows()
                bx = [b['box'] for b in L['buttons'] if b['box']]
                good = len(bx) == len(R) and not L['scroll'] and all(b[0] >= 0 and b[1] >= 0 and b[0] + b[2] <= L['W'] and b[1] + b[3] <= L['footBox'][1] for b in bx) and not [1 for i, a in enumerate(bx) for b in bx[:i] if over(a, b)]
                ok(('SIGNED CARDS' in R) == bool(n) and good, '%s, %s: SIGNED CARDS %s, the %d rows all on the screen in %d column%s' % (name, mode, 'there' if n else 'not there with none', len(R), L['cols'], '' if L['cols'] == 1 else 's'))
                if n:
                    shot('%s row' % mode)
            ok('SIGNED CARDS' not in (pg.evaluate("show('%s')" % mode), rows())[1] or mode == 'pause', '%s, %s: not on the launcher\'s first page' % (name, mode))
        # the page, by the pad, from SETTINGS
        pg.evaluate("__mode = 'launcher'; show('launcher'); __menu.go('settings'); __menu.pick('SIGNED CARDS')"); pg.wait_for_timeout(60)
        ok(pg.evaluate('__menu.page()') == 'cards', '%s: the row opens the page' % name)
        for side, what in enumerate(('numbers', 'weapons', 'magic')):
            c, cut = page_check(pg, '%s %s, the widest' % (name, what))
            ok(c['show'] == side and not [x for x in cut if x.startswith('W') and side], '%s: side %d (%s%s)' % (name, side, what, ', cut: %s' % cut if cut else ''))
            shot('card 1 %s' % what)
            P('ok'); pg.wait_for_timeout(30)
        ink_check(pg, name)
        c = pg.evaluate('__menu.cards()')
        ok(c['show'] == 0 and c['n'] == 4 and c['at'] == 0 and c['drawn']['title'] == 'SIGNED CARD 1 OF 4' and 'PLAYTEST CODES WERE USED' in [x[0] for x in c['drawn']['words']], '%s: the newest first, its playtest mark' % name)
        P('left'); ok(pg.evaluate('__menu.cards().at') == 0, '%s: left on the newest stays' % name)
        P('right'); pg.wait_for_timeout(30); c, cut = page_check(pg, '%s card 2' % name)
        ok(c['at'] == 1 and not cut, '%s: right, an older card, nothing cut %s' % (name, cut)); shot('card 2')
        P('right'); pg.wait_for_timeout(30); c, cut = page_check(pg, '%s card 3' % name); ink_check(pg, '%s card 3, not signed' % name, False)
        ok('THE RUN SO FAR' in [x[0] for x in c['drawn']['words']], '%s: a card from before the end says so' % name)
        P('right'); pg.wait_for_timeout(30); ink_check(pg, '%s card 4, one dot' % name, least=2)
        P('right'); ok(pg.evaluate('__menu.cards().at') == 3, '%s: right on the oldest stays' % name)
        # DELETE
        P('left', 'left', 'down', 'ok'); c = pg.evaluate('__menu.cards()')
        ok(c['at'] == 1 and c['sel'] == 1 and c['armed'] and c['drawn']['line'] == 'PRESS AGAIN TO DELETE THIS CARD', '%s: DELETE asks first' % name); shot('delete asked')
        pg.wait_for_timeout(120); P('ok'); ok(pg.evaluate('__drops.length') == 0 and pg.evaluate('__menu.cards().armed'), '%s: a press 120 ms later isn\'t the answer' % name)
        P('back'); ok(not pg.evaluate('__menu.cards().armed') and pg.evaluate('__menu.page()') == 'cards', '%s: B lets go of the question' % name)
        P('ok', 'right'); ok(not pg.evaluate('__menu.cards().armed') and pg.evaluate('__menu.cards().at') == 2, '%s: another card lets go of it too' % name)
        P('left', 'ok'); pg.wait_for_timeout(420); pg.evaluate('__dropOk = false'); P('ok')
        ok(pg.evaluate('__menu.cards().n') == 4 and pg.evaluate('__menu.cards().drawn.line') == 'COULD NOT DELETE IT', '%s: a delete that fails says so, the card kept' % name)
        pg.evaluate('__dropOk = true; __drops = []'); P('ok'); pg.wait_for_timeout(420); P('ok'); c = pg.evaluate('__menu.cards()')
        ok(c['n'] == 3 and pg.evaluate('__drops') == [str(CARDS[1]['at'])] and c['card']['at'] == CARDS[2]['at'] and c['drawn']['line'] == 'CARD DELETED', '%s: deleted, by its time as text; the next older card up' % name)
        # a card signed on the Link screen meanwhile
        pg.evaluate("__list = [JSON.parse('%s')].concat(__list); refresh()" % json.dumps(card(1797700000000))); c = pg.evaluate('__menu.cards()')
        ok(c['n'] == 4 and c['card']['at'] == CARDS[2]['at'] and c['at'] == 2, '%s: a new card in the list, the one on show stays' % name)
        # taps
        tap(pg, 'NEWER'); a1 = pg.evaluate('__menu.cards().at'); tap(pg, 'OLDER'); a2 = pg.evaluate('__menu.cards().at'); tap(pg, 'card'); s1 = pg.evaluate('__menu.cards().show')
        ok((a1, a2, s1) == (1, 2, 1), '%s: NEWER, OLDER and the window by taps %s' % (name, (a1, a2, s1)))
        if pg.evaluate('__menu.cards().show'):
            P('up', 'up', 'ok', 'ok')
        for i in range(4):
            tap(pg, 'DELETE'); pg.wait_for_timeout(400); tap(pg, 'DELETE'); pg.wait_for_timeout(40)
            if i == 2:
                ok(pg.evaluate('__menu.cards().n') == 1 and 'NEWER' not in pg.evaluate('__menu.cards().drawn.boxes'), '%s: one card left: BACK alone under it' % name)
                page_check(pg, '%s the last card' % name)
        R = rows(); sel = [b['label'] for b in pg.evaluate('__menu.layout()')['buttons'] if b['sel']]
        ok(pg.evaluate('__menu.page()') == 'settings' and 'SIGNED CARDS' not in R and len(sel) == 1, '%s: the last card deleted: back in SETTINGS, the row gone, the cursor on %s' % (name, sel))
        # in the pause menu, and out by BACK
        pg.evaluate("__list = __keep; __mode = 'pause'; show('pause'); __menu.pick('SIGNED CARDS')"); pg.wait_for_timeout(60)
        tap(pg, 'BACK'); ok(pg.evaluate('__menu.page()') == 'main', '%s: BACK to the pause menu' % name)
        ok(not errs, '%s: no script errors (%s)' % (name, errs[:3]))
        pg.close()
    br.close()
print('CARDSMENU', 'FAIL: %d' % len(fails) if fails else 'PASS', flush=True)
sys.exit(1 if fails else 0)
