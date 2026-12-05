#!/usr/bin/env python3
"""Text that doesn't fit, at the Retroid Pocket Duo's sizes (DUAL PLAYBOOK porting-log.md, "The Retroid Pocket Duo arrives":
top 1920 x 1080 at 369 dpi, bottom 1280 x 960 at 320 dpi).
  - The Link page (som-link/page) as the Dual shows it: on the lower screen (640 x 480 CSS at 2x, the default), over the game
    on the top screen (832 x 468 at 2.31x: ONE SCREEN, the left stick's click) and as the top screen's side panel (640 of its
    1920 px: 277 x 468, with SECOND DISPLAY off and LINK SIDE PANEL on). ONE SCREEN's slide-in panel is 4:3, the lower screen's
    shape, so it is the same layout. And as the Link app shows it, on the lower screen.
  - The Dual's launcher and pause menu (app/assets/menu) on the top screen (832 x 468).
Every frame drawn is recorded: each piece of text with its ink's box (the game's own glyphs from the ROM), each window
(kit.box), bar and clip area, in drawing order. A frame fails where text
  - is off the screen or cut by its clip area;
  - crosses its own window's frame (the window drawn before it that holds its middle; the frame's width is measured from the
    player's window style);
  - runs into another window, a bar, or other text;
  - or was dropped: a string the scene must show, shown only in part (a line cut short, a line left out).
Reported but not failed: text touching its frame, text under a window drawn later, and text a pop-up covers in part (a
character's card, a chest's card, a toast, the crash report, a question: POPUPS).
The scenes: real save states; one with the worst case poked in (the widest names, 999,999 GP, 999 HP, every orb waiting for
Watts, every spirit, all 11 items); every status; fight cards with the widest monster and boss names; a chest's card for
every kind of find; the shop card for every item in two shops' rings (Dual 0.17), once with the widest names, and for every
weapon in Watts's ring at two forges (Dual 0.18); the header
at every map in maps.js; the story hint at every step, both pages; settings; SAVE STATES with
every message; the Link's start screen and its problems. The menu: every page, its questions, a toast, the crash report.
Pictures where something fails (game art: keep OUTDIR under ..\\Renders).
    python3 tests/textfit.py OUTDIR [--only dual|link|menu]
"""
import base64, http.server, json, os, re, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import page_live_server as pls  # noqa: E402
from dualdrive import W as WORK  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith('--')]
OUT = args[0]
os.makedirs(OUT, exist_ok=True)
ONLY = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else None
if ONLY not in (None, 'dual', 'link', 'menu'):
    # Dec 2: PowerShell dropped an empty argument, '--only 0.9' checked nothing, and that passed
    sys.exit('textfit: --only takes dual, link or menu, not %r' % ONLY)
if ONLY:
    args = [a for a in args if a != ONLY]

TOP_DPR = 369 / 160.0
PAGE_SIZES = [('lower', 640, 480, 2.0), ('over', 832, 468, TOP_DPR), ('side', 277, 468, TOP_DPR)]
LINK_SIZES = [('lower', 640, 480, 2.0)]
MENU_SIZES = [('top', 832, 468, TOP_DPR)]
STATES = ['1_Potos_s1', '3_Haunted_Forest_s1', '7_The_Upper_Land_s1', '9_Ice_Country_s1', '12_Lofty_Mountain_s1',
          '15_Pure_Land_s1', '16_Mana_Fortress_s1', 'op_potos_10-3']
WORST = '16_Mana_Fortress_s1'
HINTS = json.loads(re.search(r'/\*JSON\*/(.*?)/\*END\*/', open(os.path.join(HERE, '..', '..', 'som-link', 'page', 'hints.js')).read(), re.S).group(1))

# ------------------------------------------------------------------ in the page: record every frame's text, windows, bars, clips
INSTR = r"""
window.__tfInstall = function () {
  if (window.__tf) return true;
  var SOM = window.SOM, cv = document.getElementById('c');
  if (!SOM || !SOM.Kit || !cv) return false;
  var g = cv.getContext('2d');
  var tf = window.__tf = { frames: [], cur: [], clip: null, stack: [], pend: null, n: 0, kit: null };
  function tr(x, y) { var m = g.getTransform(); return [m.a * x + m.c * y + m.e, m.b * x + m.d * y + m.f]; }
  function R(x, y, w, h) { var p = tr(x, y), q = tr(x + w, y + h); return [Math.min(p[0], q[0]), Math.min(p[1], q[1]), Math.max(p[0], q[0]), Math.max(p[1], q[1])]; }
  function grow(a, r) { return a ? [Math.min(a[0], r[0]), Math.min(a[1], r[1]), Math.max(a[2], r[2]), Math.max(a[3], r[3])] : r; }
  function push(e) { tf.cur.push(e); }
  var o = {};
  ['fillRect', 'save', 'restore', 'beginPath', 'rect', 'clip'].forEach(function (k) { o[k] = g[k]; });
  // a frame starts from black over the whole canvas; any fill over the whole canvas covers what was drawn before it
  g.fillRect = function (x, y, w, h) {
    var r = R(x, y, w, h);
    if (r[0] <= 0 && r[1] <= 0 && r[2] >= cv.width && r[3] >= cv.height) {
      var fs = g.fillStyle, op = g.globalAlpha >= 1 && (typeof fs !== 'string' || fs.charAt(0) === '#');
      if (fs === '#000000' && op) {
        if (tf.cur.length) { tf.frames.push({ W: cv.width, H: cv.height, els: tf.cur }); if (tf.frames.length > 2) tf.frames.shift(); }
        tf.cur = []; tf.n++;
      }
      push({ k: 'cover', opaque: op });
    }
    return o.fillRect.apply(g, arguments);
  };
  g.save = function () { tf.stack.push(tf.clip); return o.save.apply(g, arguments); };
  g.restore = function () { if (tf.stack.length) tf.clip = tf.stack.pop(); return o.restore.apply(g, arguments); };
  g.beginPath = function () { tf.pend = null; return o.beginPath.apply(g, arguments); };
  g.rect = function (x, y, w, h) { tf.pend = grow(tf.pend, R(x, y, w, h)); return o.rect.apply(g, arguments); };
  g.clip = function () {
    if (tf.pend) { var c = tf.clip, p = tf.pend; tf.clip = c ? [Math.max(c[0], p[0]), Math.max(c[1], p[1]), Math.min(c[2], p[2]), Math.min(c[3], p[3])] : p; }
    return o.clip.apply(g, arguments);
  };
  var inkC = {};
  function inkOf(kit, code) {
    if (code in inkC) return inkC[code];
    var gl = kit.rom.glyph(code), l = 8, r = -1, t = 12, b = -1;
    for (var y = 0; y < 12; y++) for (var x = 0; x < 8; x++) if (gl[y] >> (7 - x) & 1) { if (x < l) l = x; if (x > r) r = x; if (y < t) t = y; if (y > b) b = y; }
    return (inkC[code] = r < 0 ? null : [l, t, r + 1, b + 1]);
  }
  var K = SOM.Kit.prototype, P = SOM.Plain.prototype;
  var kt = K.text;
  K.text = function (gg, s, x, y, color, tight) {
    var ret = kt.apply(this, arguments);
    if (gg === g) {
      s = String(s); var cx = x | 0, yy = y | 0, ink = null;
      for (var i = 0; i < s.length; i++) {
        var code = SOM.code(s[i]); if (code < 0) code = 0x80;
        var k = code !== 0x80 ? inkOf(this, code) : null, st = this.step(code, tight);   // the kit's own placing (0.9)
        if (k) ink = grow(ink, R(cx + st[0] + k[0], yy + k[1], k[2] - k[0], k[3] - k[1]));
        cx += st[1];
      }
      if (ink) push({ k: 'text', s: s, ink: ink, clip: tf.clip });
    }
    return ret;
  };
  var pt = P.text;
  P.text = function (gg, s, x, y) {
    var ret = pt.apply(this, arguments);
    if (gg === g && String(s).trim()) push({ k: 'text', s: String(s), ink: R(x, y + 1, g.measureText(String(s)).width, 9), clip: tf.clip, plain: true });
    return ret;
  };
  [K, P].forEach(function (Q) {
    var b = Q.box;
    Q.box = function (gg, x, y, w, h) { if (gg === g) { push({ k: 'box', r: R(x | 0, y | 0, w | 0, h | 0), plain: Q === P }); if (Q === K) tf.kit = this; } return b.apply(this, arguments); };
  });
  var kb = K.bar;
  K.bar = function (gg, x, y, w, h) { if (gg === g) push({ k: 'bar', r: R(x | 0, y | 0, w, h) }); return kb.apply(this, arguments); };
  var kd = K.digits;
  K.digits = function (gg, s, x, y) { var ret = kd.apply(this, arguments); if (gg === g && String(s)) push({ k: 'text', s: String(s), ink: R(x | 0, y | 0, String(s).length * 7, 8), clip: tf.clip }); return ret; };
  // the window frame's width, from the player's style: the side tile's innermost column, the top edge's lowest row
  tf.inset = function () {
    var k = tf.kit; if (!k || !k.frame) return [3, 3];
    var d = k.frame.getContext('2d').getImageData(0, 0, 32, 8).data, ix = 0, iy = 0;
    for (var y = 0; y < 8; y++) for (var x = 0; x < 8; x++) {
      if (d[(y * 32 + 24 + x) * 4 + 3]) ix = Math.max(ix, x + 1);
      if (d[(y * 32 + 8 + x) * 4 + 3]) iy = Math.max(iy, y + 1);
    }
    return [ix, iy];
  };
  tf.take = function () { var f = tf.frames[tf.frames.length - 1]; return f ? { W: f.W, H: f.H, els: f.els, inset: tf.inset() } : null; };
  return true;
};
"""

# the page's names and widths, from the ROM, as the page builds them
NAMES_JS = r"""
(function () {
  var parts = [], total = 0, off = 0;
  for (;;) { var b = SOM.b64(Native.rom(off, 0x40000) || ''); if (!b.length) break; parts.push(b); total += b.length; off += b.length; if (b.length < 0x40000) break; }
  var all = new Uint8Array(total), o = 0; parts.forEach(function (p) { all.set(p, o); o += p.length; });
  var r = new SOM.Rom(all), k = new SOM.Kit(r), n = r.names();
  function wl(list) { return list.map(function (s, i) { return [i, s, k.width(s, true)]; }); }
  var letters = [];
  for (var c = 65; c <= 90; c++) letters.push(String.fromCharCode(c));
  for (c = 97; c <= 122; c++) letters.push(String.fromCharCode(c));
  return { items: wl(n.items), enemies: wl(n.enemies), after: wl(n.afterEnemies), weapons: r.list(0x60E2, 8), spirits: ['Gnome', 'Undine', 'Salamando', 'Sylphid', 'Luna', 'Dryad', 'Shade', 'Lumina'],
           letters: letters.map(function (ch) { return [ch, k.width(ch, true)]; }), maps: SOM.MAPS };
})()
"""

# the page's bridge, beyond page_live_server's: a status and failing reads to order (the Link's problems), the last run's
# stop, and the Dual's save slots (YESTERDAY 23:59, TODAY 12:59, a month back, empty; a load fails, for its message)
EXTRA = r"""
(function(){
  var st0 = Native.status, rd0 = Native.read;
  Native.status = function(){ return window.__st ? JSON.stringify(window.__st) : st0(); };
  Native.read = function(s){ return window.__noread ? '' : rd0(s); };
  window.__hang = %s;
  Native.lastHang = function(){ return window.__hang || ''; };
  if (Native.dual) {
    var now = new Date(), t = function(dd, h, m){ return new Date(now.getFullYear(), now.getMonth(), now.getDate() - dd, h, m).getTime(); };
    window.__slots = [{n:1, time: t(1, 23, 59)}, {n:2, time: t(0, 12, 59)}, {n:3, time: t(40, 23, 59)}, {n:4, time: 0}];
    Native.slots = function(){ return JSON.stringify(window.__slots); };
    Native.saveSlot = function(){ return true; }; Native.loadSlot = function(){ return false; };
    Native.thumb = function(){ return ''; }; Native.playing = function(){ return true; };
    Native.version = function(){ return '0.7'; };
  }
})();
"""
HANG = 'ANDROID: Input dispatching timed out (2f1c3a7 com.jack.somlink/com.jack.somlink.MainActivity is not responding. Waited 5001ms for KeyEvent)'


def inside(p, r):
    return r[0] <= p[0] < r[2] and r[1] <= p[1] < r[3]


def meets(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > 0 and min(a[3], b[3]) - max(a[1], b[1]) > 0


def rr(r):
    return '[%s]' % ', '.join('%g' % round(v, 1) for v in r)


def analyze(fr):
    """(kind, text, detail, fails) for each fault in a frame; and the strings shown."""
    W, H = fr['W'], fr['H']
    ix, iy = fr['inset']
    layers, start = [[]], 0
    for e in fr['els']:
        if e['k'] == 'cover':
            layers.append([])
            if e['opaque']:
                start = len(layers) - 1
        else:
            layers[-1].append(e)
    out, shown = [], []
    for L in layers[start:]:
        texts = []
        for j, t in enumerate(L):
            if t['k'] != 'text':
                continue
            texts.append(t)
            shown.append(t['s'])
            a = t['ink']
            c = ((a[0] + a[2]) / 2, (a[1] + a[3]) / 2)
            if a[0] < 0 or a[1] < 0 or a[2] > W or a[3] > H:
                out.append(('off the screen', t['s'], 'ink %s on %d x %d' % (rr(a), W, H), True))
            cl = t.get('clip')
            if cl and (a[0] < cl[0] or a[1] < cl[1] or a[2] > cl[2] or a[3] > cl[3]):
                out.append(('cut by its clip area', t['s'], 'ink %s, area %s' % (rr(a), rr(cl)), True))
            cont = None
            for jb in range(j):
                if L[jb]['k'] == 'box' and inside(c, L[jb]['r']):
                    cont = jb
            if cont is not None:
                r = L[cont]['r']
                jx, jy = (2, 2) if L[cont].get('plain') else (ix, iy)
                gaps = [a[0] - (r[0] + jx), a[1] - (r[1] + jy), (r[2] - jx) - a[2], (r[3] - jy) - a[3]]
                # the game's capitals are 9 px of ink and its frame 8 px a side: a 24-px button holds them with one row on the
                # frame's inner line, as the menu has always drawn them. More than that is a fault
                if min(gaps) < -1:
                    out.append(("crosses its window's frame", t['s'], 'gaps left/top/right/bottom %s, window %s' % (rr(gaps), rr(r)), True))
                elif min(gaps) <= 0:
                    out.append(("grazes its window's frame", t['s'], 'gaps %s, window %s' % (rr(gaps), rr(r)), False))
            # windows and bars drawn before its own window are under it (a card over the pane): only the rest count
            low = cont if cont is not None else -1
            for jb, b in enumerate(L):
                if b['k'] != 'box' or jb <= low or not meets(a, b['r']):
                    continue
                if jb < j:
                    if not inside(c, b['r']):
                        out.append(('runs into another window', t['s'], 'ink %s, window %s' % (rr(a), rr(b['r'])), True))
                else:
                    r = b['r']
                    whole = r[0] <= a[0] and r[1] <= a[1] and r[2] >= a[2] and r[3] >= a[3]
                    if whole:                             # a pop-up over it: hidden, not cut
                        out.append(('under a window drawn later', t['s'], 'ink %s, window %s' % (rr(a), rr(r)), False))
                    else:
                        out.append(('cut by a window drawn over it', t['s'], 'ink %s, window %s' % (rr(a), rr(r)), True))
            # a bar drawn on a window that already hides the text (a card's grid over PARTY's numbers, 0.21) isn't over it
            hid = min([jb for jb, b in enumerate(L) if jb > j and b['k'] == 'box' and b['r'][0] <= a[0] and b['r'][1] <= a[1]
                       and b['r'][2] >= a[2] and b['r'][3] >= a[3]] or [len(L)])
            for jb, b in enumerate(L):
                if b['k'] == 'bar' and low < jb < hid and meets(a, b['r']):
                    out.append(('over a bar', t['s'], 'ink %s, bar %s' % (rr(a), rr(b['r'])), True))
        idx = {id(t): j for j, t in enumerate(L)}
        for i in range(len(texts)):
            for k in range(i + 1, len(texts)):
                a, b = texts[i]['ink'], texts[k]['ink']
                if not meets(a, b):
                    continue
                # a window drawn between them over the place they meet covers the first (a pop-up over a pane)
                m = ((max(a[0], b[0]) + min(a[2], b[2])) / 2, (max(a[1], b[1]) + min(a[3], b[3])) / 2)
                if any(L[j]['k'] == 'box' and inside(m, L[j]['r']) for j in range(idx[id(texts[i])] + 1, idx[id(texts[k])])):
                    continue
                out.append(('overlaps other text', texts[i]['s'], 'with %r (%s, %s)' % (texts[k]['s'], rr(a), rr(b)), True))
    return out, shown


class Report:
    def __init__(self):
        self.found = {}
        self.frames = 0
        self.pics = 0

    def add(self, part, size, scene, kind, text, detail, fails, pg):
        key = (part, size, kind, text)
        e = self.found.get(key)
        if not e:
            e = self.found[key] = {'part': part, 'size': size, 'kind': kind, 'text': text, 'detail': detail, 'fails': fails, 'scenes': [], 'pic': ''}
            if fails and self.pics < 80:
                self.pics += 1
                e['pic'] = '%03d_%s_%s.png' % (self.pics, part, size)
                pg.screenshot(path=os.path.join(OUT, e['pic']))
        if scene not in e['scenes']:
            e['scenes'].append(scene)

    def summary(self):
        bad = [e for e in self.found.values() if e['fails']]
        warn = [e for e in self.found.values() if not e['fails']]
        for title, lst in (('FAULTS', bad), ('NOTED', warn)):
            print('\n== %s: %d' % (title, len(lst)))
            for e in sorted(lst, key=lambda e: (e['part'], e['kind'], e['size'], e['text'])):
                sc = e['scenes']
                print('%-5s %-6s %-27s %-40r %s | %d scene(s): %s%s' % (e['part'], e['size'], e['kind'], e['text'][:40], e['detail'],
                      len(sc), '; '.join(sc[:3]) + (' ...' if len(sc) > 3 else ''), ('  [%s]' % e['pic']) if e['pic'] else ''))
        json.dump(list(self.found.values()), open(os.path.join(OUT, 'textfit.json'), 'w'), indent=1)
        return len(bad)


REP = Report()
ERRORS = []
# scenes whose last window is a pop-up over the screen (a tapped character's card, a chest's card, a toast, the crash report,
# a question): text it covers in part is noted, not failed. The pop-up's own text is checked as any other
POPUPS = (' card', 'found ', 'toast', 'crash report', 'confirm ')


class Pages:
    """The same scene on several pages (one per size) at once."""
    def __init__(self, br, part, sizes, url, scripts):
        self.part, self.pages = part, []
        for label, w, h, dpr in sizes:
            pg = br.new_page(viewport={'width': w, 'height': h}, device_scale_factor=dpr)
            pg.on('pageerror', lambda e, l=label: ERRORS.append('%s %s %s' % (part, l, e)))
            pg.on('console', lambda m, l=label: ERRORS.append('%s %s console %s' % (part, l, m.text)) if m.type == 'error' else None)
            for s in scripts:
                pg.add_init_script(s)
            pg.add_init_script(INSTR)
            pg.goto(url)
            self.pages.append((label, pg))
        for label, pg in self.pages:
            pg.wait_for_function('window.__tfInstall && window.__tfInstall()', timeout=20000)

    def js(self, code):
        return [pg.evaluate(code) for _, pg in self.pages]

    def snap(self, scene, wait=0.25, want=(), only=None):
        time.sleep(wait)
        for label, pg in self.pages:
            if only and label not in only:
                continue
            n0 = pg.evaluate('__tf.n')
            try:
                pg.wait_for_function('__tf.n >= %d' % (n0 + 2), timeout=10000)
            except Exception:                                 # the page stopped drawing: say where, and what it said
                print('STALLED at %s %s %s (frames %d)' % (self.part, label, scene, n0), file=sys.stderr)
                for e in ERRORS[-8:]:
                    print('ERROR', e, file=sys.stderr)
                raise
            fr = pg.evaluate('__tf.take()')
            if not fr:
                continue
            REP.frames += 1
            faults, shown = analyze(fr)
            pop = any(k in scene for k in POPUPS)
            for kind, text, detail, fails in faults:
                if pop and kind == 'cut by a window drawn over it':   # the pop-up is meant to cover the screen under it
                    kind, fails = 'under a pop-up, in part', False
                REP.add(self.part, label, scene, kind, text, detail, fails, pg)
            joined = ' '.join(' '.join(shown).split())
            for w in want:
                w2 = ' '.join(str(w).split())
                if w2 and w2 not in joined and w2.replace(' ', '') not in joined.replace(' ', ''):   # a long word may be cut over lines
                    cut = [s for s in shown if s.endswith('...') and len(s) > 3 and w2.startswith(s[:-3].rstrip())]
                    if cut:                                   # cut where the room ends, and shown to be
                        REP.add(self.part, label, scene, 'shortened, with ...', w2, 'shown: %r' % cut[0], False, pg)
                        continue
                    part = max((s for s in shown if s and w2.startswith(s)), key=len, default='')
                    REP.add(self.part, label, scene, 'dropped', w2, 'shown: %r' % (part or '(none of it)'), True, pg)


# ------------------------------------------------------------------ the game's memory
def enc(s):
    out = []
    for ch in s:
        k = ord(ch)
        out.append(0x81 + k - 97 if 97 <= k <= 122 else 0x9B + k - 65 if 65 <= k <= 90 else 0xB5 + k - 48 if 48 <= k <= 57 else 0x80)
    return out


def poke(srv, a, *v):
    with srv.lock:
        srv.d.poke(a, *v)


def worst(srv, name):
    """The widest the page can be asked to show, poked into a late save: names, levels, HP, MP, gold, levels with their
    progress, every spirit, every orb found and none forged, all 11 items four each."""
    with srv.lock:
        d = srv.d
        for k in range(3):
            b = 0xE000 + 0x200 * k
            nm = enc(name)
            d.poke(0xCC00 + 12 * k, *(nm + [0] * (12 - len(nm))))
            d.poke(b + 0x181, 98)
            d.poke(b + 0x182, 0xE7, 0x03, 0xE7, 0x03)
            if k:
                d.poke(b + 0x186, 99, 99)
            d.poke(b + 0x190, 0, 0)
            d.poke(b + 0x1C0, *[0x77] * 8)
            d.poke(b + 0x1D0, *[99] * 16)
        d.poke(0xCC6A, 0x3F, 0x42, 0x0F)
        d.poke(0xCC48, *([0x80 | i for i in range(11)] + [0xFF]))
        d.poke(0xCFA8, *[2] * 8)
        d.poke(0xCFB0, *[0] * 8)
        d.poke(0xCFB8, *[8] * 8)
        # the AI settings (Dual 0.21 / Link 0.17): the bottom row's widest words ("Mostly attacks, keeps well away"), and
        # a charge level
        d.poke(0xCC7A, 13, 14, 15, 8, 0, 5)


def run_page(br, link):
    part = 'link' if link else 'dual'
    srv = pls.Server(link=link)
    srv.load_state(WORST)
    P = Pages(br, part, LINK_SIZES if link else PAGE_SIZES, 'http://127.0.0.1:%d/index.html' % srv.port,
              [srv.mock, EXTRA % json.dumps(HANG if link else '')])
    nm = P.pages[0][1].evaluate(NAMES_JS)
    if link:
        P.js("__som.set('screen', 'run')")
    tabs = ['map', 'party', 'gear', 'skill']    # the page's order (0.6); MAP in the Link too since its 0.7
    mapWait = 1.0 if link else 0.4              # the Link builds MAP from blocks asked for over 0.7 s
    time.sleep(1.2)

    def ui(code):
        P.js("__som.set('sel', null); __som.set('overlay', null); " + code)

    # 1. real saves: every tab, each character's card, the hint's two pages, settings
    for st in STATES:
        srv.load_state(st)
        time.sleep(1.2)
        for t in tabs:
            ui("__som.set('tab', '%s')" % t)
            P.snap('%s %s' % (st, t), wait=mapWait if t == 'map' else 0.25)
        # MAP with LIVES HERE's card open (0.10: a tab on MAP, Xenogears Link's way)
        ui("__som.set('tab', 'map'); __som.set('lives', true)")
        P.snap('%s map lives' % st, wait=mapWait)
        P.js("__som.set('lives', false)")
        for k in range(3):
            ui("__som.set('tab', 'party'); __som.set('sel', {kind: 'char', k: %d})" % k)     # Dual 0.29: the stats card
            P.snap('%s card %d' % (st, k))
            ui("__som.set('tab', 'party'); __som.set('sel', {kind: 'ai', k: %d})" % k)       # the AI card (the grid's tap)
            P.snap('%s ai card %d' % (st, k))
        ui("__som.set('tab', 'party'); __somHint.forget(); __somHint.open()")
        P.snap('%s hint 1' % st)
        P.js('__somHint.reveal()')
        P.snap('%s hint 2' % st)
        P.js('__somHint.showMap(true)')          # Dual 0.16 / Link 0.12: the second page with HIDE FROM MAP
        P.snap('%s hint 2 map' % st)
        P.js('__somHint.showMap(false)')
        ui("__som.set('overlay', 'settings')")
        P.snap('%s settings' % st)

    # 2. the worst case
    srv.load_state(WORST)
    widest = max(nm['letters'], key=lambda l: l[1])[0]
    name = widest * 6
    worst(srv, name)
    time.sleep(1.3)
    for t in tabs:
        ui("__som.set('tab', '%s')" % t)
        # PARTY: the names; GEAR: every weapon (the bag by name where the names fit, else the ring's icons) and what Watts can
        # forge (every kind, or the key alone where they don't fit: Link page 0.11 moved it from PARTY); SKILL: every weapon
        # and spirit
        want = {'party': [name], 'gear': nm['weapons'] + ['Watts can forge'], 'skill': nm['weapons'] + nm['spirits']}.get(t, [])
        P.snap('worst %s' % t, wait=mapWait if t == 'map' else 0.25, want=want)
    for k in range(3):
        ui("__som.set('tab', 'party'); __som.set('sel', {kind: 'ai', k: %d})" % k)
        # 0.21: the Link's card leads with the AI and how to change it, the weapons where the pane has room (SKILL has
        # them); the Dual's is the grid itself, tapped to set, its four words around it and the name over it. Since Dual
        # 0.29 it opens from the grid's own tap, and the column's opens the stats card
        P.snap('worst card %d' % k, want=["'s AI", 'To change it:'] if link else ['APPROACH', 'KEEP AWAY', 'ATTACK', 'GUARD', "'s AI"])
        ui("__som.set('tab', 'party'); __som.set('sel', {kind: 'char', k: %d})" % k)
        P.snap('worst stats %d' % k, want=['Strength', 'Constitution', 'Intelligence', 'Magic Def'])
    ui("__som.set('overlay', 'settings')")
    P.snap('worst settings')
    # the player's eight window styles (Window Edit): the frames' widths differ
    with srv.lock:
        st0 = srv.d.peek(0xA24E, 1)[0]
    for n in range(8):
        poke(srv, 0xA24E, (st0 & 0xF8) | n)
        time.sleep(1.1)
        for t in tabs:
            ui("__som.set('tab', '%s')" % t)
            P.snap('style %d %s' % (n, t), wait=mapWait if t == 'map' else 0.25)
        ui("__som.set('tab', 'party'); __som.set('sel', {kind: 'char', k: 0})")
        P.snap('style %d card' % n)
    poke(srv, 0xA24E, st0)
    if not link:
        ui('__somStates.open()')
        P.snap('states')
        for taps, what in (([0], 'arm save over'), ([3], 'arm load'), ([6], 'saved'), ([1, 1], 'load failed')):
            ui('__somStates.open()')
            P.js('; '.join('__somStates.tap(%d)' % i for i in taps))
            P.snap('states %s' % what)

    # 3. every note under a character (on the girl, not leading), and the door warning
    ui("__som.set('tab', 'party')")
    b1 = 0xE200
    for bit, what in ((0x0020, 'frostied'), (0x0040, 'petrified'), (0x1000, 'moogled'), (0x0200, 'pygmized'), (0x0080, 'confused'),
                      (0x0010, 'asleep'), (0x0400, 'barreled'), (0x0800, 'transformed'), (0x0100, 'spaced out'), (0x2000, 'poisoned'),
                      (0x4000, 'engulfed'), (0x0004, 'slowed')):
        poke(srv, b1 + 0x190, bit & 255, bit >> 8)
        P.snap('note %s' % what, wait=0.2)
    poke(srv, b1 + 0x190, 0, 0)
    with srv.lock:
        sx = srv.d.u16(b1 + 0x20)
        hp = srv.d.u16(b1 + 0x182)
        srv.d.poke(b1 + 0x182, 0, 0)
    P.snap('note down', wait=0.2)
    with srv.lock:
        srv.d.poke(b1 + 0x182, hp & 255, hp >> 8)
        srv.d.poke(b1 + 0x20, 400 & 255, 400 >> 8)
    P.snap('note left behind', wait=0.2)
    with srv.lock:
        srv.d.poke(b1 + 0x20, sx & 255, sx >> 8)
        srv.d.poke(b1 + 0x2C, 3)
    P.snap('note player 3', wait=0.2)
    ui("__som.set('sel', {kind: 'ai', k: 1})")           # 0.21: the card's AI note for a hero a person plays
    P.snap('player 3 card', wait=0.2)
    ui("__som.set('tab', 'party')")
    poke(srv, b1 + 0x2C, 0)

    # 4. fight cards: the three widest monsters' names at 9999 HP; the widest boss at 29999
    with srv.lock:
        lx, ly = srv.d.u16(0xE002), srv.d.u16(0xE004)
    skip = ('Crystal Orb', 'Treasure Chest', '?', '')
    mons = sorted([e for e in nm['enemies'] if e[1] not in skip], key=lambda e: -e[2])[:3]
    boss = max([e for e in nm['after'][3:] if e[1] not in skip], key=lambda e: e[2])

    def foe(k, sp, hp):
        b = 0xE000 + 0x200 * k
        with srv.lock:
            srv.d.poke(b + 0x180, sp)                        # +$180 the species, +$182 HP, +$184 its most
            srv.d.poke(b + 0x182, hp & 255, hp >> 8, hp & 255, hp >> 8)
            srv.d.poke(b + 0x20, 100, 0, 100, 0)
            srv.d.poke(b + 2, lx & 255, lx >> 8, ly & 255, ly >> 8)
    saved = {}
    with srv.lock:
        for k in range(3, 15):
            saved[k] = srv.d.peek(0xE000 + 0x200 * k + 0x180, 6)
            srv.d.poke(0xE000 + 0x200 * k + 0x180, 0xFF)
    for i, (sp, n, w) in enumerate(mons):
        foe(3 + i, sp, 9999)
    for t in [x for x in tabs if x not in ('gear', 'skill')]:
        ui("__som.set('tab', '%s')" % t)
        P.snap('fight %s' % t, wait=0.5, want=[m[1] for m in mons])
    # 0.21: MISS on every row (each name cut for it where it must be) and over each monster on MAP, held for the snaps
    P.js("__som.set('missMs', 1e9); " + '; '.join("__som.set('miss', [%d, %d])" % (3 + i, m[0]) for i, m in enumerate(mons)))
    for t in [x for x in tabs if x not in ('gear', 'skill')]:
        ui("__som.set('tab', '%s')" % t)
        P.snap('fight miss %s' % t, wait=0.5, want=['MISS'])
    foe(6, len(nm['enemies']) + boss[0], 29999)
    for t in [x for x in tabs if x not in ('gear', 'skill')]:
        ui("__som.set('tab', '%s')" % t)
        P.snap('boss %s' % t, wait=0.5, want=[boss[1]])
    P.js("__som.set('miss', [6, %d])" % (len(nm['enemies']) + boss[0]))
    for t in [x for x in tabs if x not in ('gear', 'skill')]:
        ui("__som.set('tab', '%s')" % t)
        P.snap('boss miss %s' % t, wait=0.5, want=['MISS'])
    P.js("__som.set('missMs', 1000)")
    with srv.lock:
        for k, v in saved.items():
            srv.d.poke(0xE000 + 0x200 * k + 0x180, *v)

    # 5. a chest's card for every kind of find: the bag in play first, then a scene holds the party and the find is in it
    ui("__som.set('tab', 'party')")
    base_items = [0x60 | i for i in range(11)] + [0xFF]

    def bag(items, orbs, wpn, armor, gold):
        with srv.lock:
            d = srv.d
            d.poke(0xCC48, *items)
            d.poke(0xCFB8, *orbs)
            d.poke(0xCC54, *wpn)
            d.poke(0xCC24, *armor)
            d.poke(0xCC6A, gold & 255, gold >> 8 & 255, gold >> 16)
    base = ([0x60 | i for i in range(11)] + [0xFF], [1] * 8, [0xFF] * 8, [0] * 0x21, 500000)
    finds = [('item %s' % n, (lambda i: lambda b: (b[0][:i] + [0x80 | i] + b[0][i + 1:],) + b[1:])(i)) for i, n, _ in nm['items']]
    finds += [('orb %s' % n, (lambda w: lambda b: (b[0], b[1][:w] + [2] + b[1][w + 1:]) + b[2:])(w)) for w, n in enumerate(nm['weapons'])]
    finds += [('weapon %s' % n, (lambda w: lambda b: b[:2] + (b[2][:w] + [w] + b[2][w + 1:],) + b[3:])(w)) for w, n in enumerate(nm['weapons'])]
    # every piece of equipment (Dual 0.20 / Link 0.16: the card names it, its kind, what it gives and who of the party,
    # here the widest names, can wear it), first in its kind's list ($CC24 + 12 kind)
    finds += [('gear %02d' % e, (lambda e: lambda b: b[:3] + ([e if i == 12 * (e // 21) else 0 for i in range(0x21)], b[4]))(e))
              for e in range(1, 63) if e % 21]
    finds += [('gold', lambda b: b[:4] + (b[4] + 123456,))]
    for what, f in finds:
        poke(srv, 0xD0, 0)
        bag(*base)
        time.sleep(1.25)                                  # the bag in play (read once a second)
        bag(*f(base))
        poke(srv, 0xD0, 0x81)                             # a scene holds the party
        P.snap('found %s' % what, wait=0.5)
    poke(srv, 0xD0, 0)

    # 5b. the shop card (Dual 0.17 / Link 0.13): every item in Neko's and Todo Village's rings (tests/make_shop_states.py),
    # to buy and to sell, then Todo's again with the widest names in the party (the card's first column)
    rom = open(os.path.join(WORK, 'rom', 'som.sfc'), 'rb').read()
    def rom_names(o, n):
        out = []
        for i in range(n):
            e = rom.index(b'\0', o)
            out.append(''.join(chr(97 + c - 0x81) if 0x81 <= c <= 0x9A else chr(65 + c - 0x9B) if 0x9B <= c <= 0xB4 else
                               chr(48 + c - 0xB5) if 0xB5 <= c <= 0xBE else ".,/'\"\":-%!&?"[c - 0xBF] if 0xBF <= c <= 0xCA else ' '
                               for c in rom[o:e]))
            o = e + 1
        return out
    gear = rom_names(0xA9E0E, 75)                         # the game's ids from 0x48: the equipment, then the items
    wnames = rom_names(0xA9ADB, 72)                       # Watts's ring (Dual 0.18): 9 kind + level
    # (Dual 0.18) Watts's forge: every weapon in his ring at the Dwarven Village and at Northtown, there with the widest
    # names in the party (who holds it) and 1 GP short of the claymore's price; the glove forged as far as it goes, and
    # the gold short at the Dwarves'
    for st, wide in (('neko_buy_item', False), ('neko_sell', False), ('todo_buy_item', False), ('todo_buy_item', True),
                     ('watts_menu', False), ('watts_north', True), ('watts_max', False), ('watts_nogold', False)):
        srv.load_state(st)
        if wide:
            with srv.lock:
                for k in range(3):
                    nm2 = enc(name)
                    srv.d.poke(0xCC00 + 12 * k, *(nm2 + [0] * (12 - len(nm2))))
                if st == 'watts_north':
                    srv.d.poke(0xCC6A, 1599 & 255, 1599 >> 8, 0)
        time.sleep(1.2)
        with srv.lock:
            n = 1 if st in ('watts_max', 'watts_nogold') else srv.d.u8(0x180B)
        for i in range(n):
            with srv.lock:
                gid = srv.d.u8(0x19D3)
            P.snap('shop %s%s %02X' % (st, ' wide names' if wide else '', gid), wait=0.4,
                   want=[wnames[gid]] if st.startswith('watts') else [gear[gid - 0x48]])
            with srv.lock:
                srv.d.tap('L', 40)
                srv.d.sync()
    srv.load_state(WORST)
    worst(srv, name)
    time.sleep(4.2)                                       # the last find's card stays 4 s: gone before the next scenes

    # 6. the header at every map with a name
    ui("__som.set('tab', 'party')")
    with srv.lock:
        m0 = srv.d.u16(0xDC)
    for mid, full in sorted(nm['maps'].items(), key=lambda kv: int(kv[0])):
        m = int(mid)
        if m in (0, 8):
            continue
        poke(srv, 0xDC, m & 255, m >> 8)
        # a map poked with the game free is a jump with no load to the page (0.16 staleNow): it stays quiet until it has
        # read its cold blocks again, about 0.1 s in the Dual's mode and 0.8 s in the Link's. Wait that out, not the header;
        # and (Dual 0.37 / Link 0.28) the picture held as for a door, at most 0.25 s (doorPhase)
        for _, pg in P.pages:
            try:
                pg.wait_for_function('(function (i) { return i.map === %d && !i.stale && !i.door && !i.doorDrawn; })(__som.info())' % m, timeout=5000)
            except Exception:
                print('header map %d: the page still quiet after 5 s' % m, file=sys.stderr)
        i = full.find('-')
        want = [full[:i], full[i + 1:]] if i > 0 else [full]
        P.snap('header map %d' % m, wait=0.12, want=[w for w in want if w])
    poke(srv, 0xDC, m0 & 255, m0 >> 8)

    # 7. the story hint at every step, both pages (the flags of the steps before it reached, its own not)
    with srv.lock:
        flags0 = list(srv.d.peek(0xCF00, 256))
    table = sorted({int(s['f'], 16) for s in HINTS})
    for s in HINTS:
        fl = {f: 0 for f in table}
        for e in HINTS:
            if e['n'] >= s['n']:
                break
            fl[int(e['f'], 16)] = max(fl[int(e['f'], 16)], int(e['v'], 16))
        with srv.lock:
            for f, v in fl.items():
                srv.d.poke(0xCF00 + f, (flags0[f] & 0xF0) | v)
        time.sleep(1.2)
        ui("__somHint.forget(); __somHint.open()")
        P.snap('hint step %d page 1' % s['n'], want=[s['at'][0].upper() + s['at'][1:] + '.'])
        P.js('__somHint.reveal()')
        P.snap('hint step %d page 2' % s['n'], want=[s['line']])
    with srv.lock:
        srv.d.poke(0xCF00, *flags0)

    # 8. the Link: its start screen, and its problems in the header
    if link:
        probs = [('no reply', {'linked': False}), ('no game', {'linked': True, 'state': ''}),
                 ('wrong game', {'linked': True, 'state': 'PLAYING', 'crc': 'a1b2c3d4'})]
        P.js('__som.tourGo(-1)')                    # the start screen's own words, not its tour (0.23: tests/tourcheck.py)
        for scr in ('start', 'run'):
            for what, st in probs:
                P.js("window.__st = %s; __som.set('screen', '%s')" % (json.dumps(st), scr))
                P.snap('%s %s' % (scr, what), wait=0.5)
            P.js("window.__st = {linked: true, state: 'PLAYING', crc: 'd0176b24', memErr: 'read failed'}; window.__noread = true; __som.set('screen', '%s')" % scr)
            P.snap('%s memory reads fail' % scr, wait=3.4)
            P.js('window.__st = null; window.__noread = false')
        P.js("__som.set('screen', 'start'); onRomPicked('That file is not the USA Secret of Mana: CRC A1B2C3D4')")
        P.snap('start not the ROM', wait=0.3, want=['That file is not the USA Secret of Mana: CRC A1B2C3D4', 'Last run stopped: ' + re.sub(r"[^A-Za-z0-9 .,/':%!&?-]", '', HANG)])
        P.js("onRomPicked(''); __som.set('screen', 'run')")
    for label, pg in P.pages:
        pg.close()
    errs = srv.close()
    ERRORS.extend(errs)


# ------------------------------------------------------------------ the Dual's menus
MENU_MOCK = r"""
(function(){
  var ROM = '%s';
  function bytes(b){ var s = atob(b), u = new Uint8Array(s.length); for (var i=0;i<s.length;i++) u[i]=s.charCodeAt(i); return u; }
  var rom = bytes(ROM);
  function b64(u){ var s=''; for (var i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); return btoa(s); }
  var now = new Date(), t = function(dd, h, m){ return new Date(now.getFullYear(), now.getMonth(), now.getDate() - dd, h, m).getTime(); };
  window.__mi = {version:'0.7', mode:'launcher', rom:{present:true, ok:true, crc:'d0176b24', name:'som.sfc'}, auto:true,
    slots:[{n:1,time:t(1,23,59)},{n:2,time:t(0,12,59)},{n:3,time:t(40,23,59)},{n:4,time:0}], screens:{how:'external'}, linkShown:true};
  var settings = window.__settings = {wide:true, overclock:true, allies:true, touch:'auto', padOpacity:100, layout:'second', split:'auto', audio:true, devUnlock:true, aspect:'square'};
  window.__loadOk = true;
  try { localStorage.setItem('somd.tour', '1'); } catch (e) {}     // the launcher's tour (0.30): tests/tourcheck.py
  window.Host = {
    info: function(){ var i = JSON.parse(JSON.stringify(window.__mi)); i.settings = settings; return JSON.stringify(i); },
    rom: function(off,len){ return off >= rom.length ? '' : b64(rom.subarray(off, Math.min(rom.length, off+len))); },
    // MainActivity's default map as Binds.describe() lists it (by key code; since 0.23 the face buttons by position as the
    // SNES's, the sticks' clicks L3 and R3, and the combos), and LINK PANEL given a second key
    binds: function(){ return JSON.stringify([{name:'UP',keys:['DPAD UP']},{name:'DOWN',keys:['DPAD DOWN']},{name:'LEFT',keys:['DPAD LEFT']},
      {name:'RIGHT',keys:['DPAD RIGHT']},{name:'B',keys:['Z','B']},{name:'A',keys:['X','A']},{name:'Y',keys:['A','Y']},{name:'X',keys:['S','X']},
      {name:'L',keys:['Q','L1']},{name:'R',keys:['W','R1']},{name:'SELECT',keys:['SHIFT RIGHT','SELECT']},{name:'START',keys:['ENTER','START']},
      {name:'MENU',keys:['MODE','ESCAPE']},{name:'FAST',keys:['TAB','R3']},{name:'SAVE',keys:['L2','F5']},{name:'LOAD',keys:['R2','F7']},
      {name:'LINK PANEL',keys:['MEDIA PLAY PAUSE','L3']},{name:'COMBO KEY',head:'COMBOS',keys:['L3']},{name:'SAVE SLOT 1',keys:['L3 & L1']},
      {name:'LOAD SLOT 1',keys:['L3 & L2']},{name:'REWIND',keys:['L3 & X']},{name:'FAST FORWARD',keys:['L3 & R1']}]); },
    set: function(k,v){ settings[k] = v === 'true' ? true : v === 'false' ? false : v; }, thumb: function(){ return ''; },
    start: function(){}, resume: function(){}, pickRom: function(){}, save: function(){ return true; }, load: function(){ return window.__loadOk; },
    dev: function(w){ return w === 'hp' ? 'HP AND MP REFILLED' : '999999 GP'; }, showLink: function(){}, reset: function(){}, quit: function(){}, exit: function(){},
    rebind: function(){}, cancelRebind: function(){}, resetBinds: function(){}, crashSeen: function(){}
  };
})();
"""


class MenuServer:
    def __init__(self):
        assets = os.path.join(HERE, '..', 'app', 'assets')

        class H(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *a, **k):
                super().__init__(*a, directory=assets, **k)

            def log_message(self, *a):
                pass
        self.http = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.port = self.http.server_address[1]


def run_menu(br):
    ms = MenuServer()
    rom = open(os.path.join(WORK, 'rom', 'som.sfc'), 'rb').read()
    P = Pages(br, 'menu', MENU_SIZES, 'http://127.0.0.1:%d/menu/index.html' % ms.port, [MENU_MOCK % base64.b64encode(rom).decode()])
    time.sleep(0.8)

    def mi(**kw):
        P.js('Object.assign(window.__mi, %s)' % json.dumps(kw))

    def rows_want():
        """The rows on screen (the list scrolls): each label, and each value whole."""
        time.sleep(0.15)
        rows, view, page = P.pages[0][1].evaluate('[__menu.rows().map(function(r){ return [r.label || "", r.value || "", !!r.sub, !!r.head]; }), __menu.view(), __menu.page()]')
        if page == 'states':
            return []
        out = []
        for l, v, sub, head in rows[view[0]:view[0] + view[1]]:
            if l and not head:
                out.append(l)
            if v and not sub and not head:
                out.append(v)
        return out

    # the button page as a player reaches it (CONTROLS, CONTROLLER BUTTONS: the bindings are read there)
    BUTTONS = "__menu.go('controls'); window.pad('down'); window.pad('down'); window.pad('ok')"

    def show(mode, page=None, scene=None, extra=''):
        go = BUTTONS if page == 'buttons' else "__menu.go('%s')" % page if page else ''
        P.js("window.show('%s')" % mode + ('; ' + go if go else '') + ('; ' + extra if extra else ''))
        P.snap(scene or '%s %s' % (mode, page or 'main'), wait=0.3, want=rows_want())

    for mode in ('launcher', 'pause'):
        mi(mode=mode)
        show(mode)
        for pg in ('states', 'settings', 'display', 'screens', 'controls', 'buttons', 'sound', 'gameplay', 'system', 'dev'):
            show(mode, pg)
        for n in range(4, 28, 4):                          # down the button list, as it scrolls (0.23: to the combos' foot)
            show(mode, 'buttons', '%s buttons row %d' % (mode, n), '; '.join(["window.pad('down')"] * n))
        show(mode, 'gameplay', '%s gameplay foot' % mode, '; '.join(["window.pad('down')"] * 5))   # BACK: REWIND's notes
    mi(mode='launcher', auto=False)
    show('launcher', scene='launcher first start')
    mi(auto=True, rom={'present': False})
    show('launcher', scene='launcher no ROM')
    mi(rom={'present': True, 'ok': False, 'crc': 'a1b2c3d4'})
    show('launcher', scene='launcher not the ROM')
    mi(rom={'present': True, 'ok': True, 'crc': 'd0176b24', 'name': 'som.sfc'})
    show('launcher', 'screens', 'screens one screen', "window.__settings.layout = 'single'; window.refresh()")
    show('launcher', 'screens', 'screens side by side', "window.__settings.layout = 'second'; window.__settings.split = 'lr'; window.refresh()")
    P.js("window.__settings.split = 'auto'")
    show('launcher', 'buttons', 'buttons waiting', "window.pad('ok')")
    P.js("window.pad('back')")
    # 0.23: the longest combo's row waiting (FAST FORWARD, the last: 17 buttons, then the COMBO KEY and four combos)
    show('launcher', 'buttons', 'buttons waiting fast forward', '; '.join(["window.pad('down')"] * 21) + "; window.pad('ok')")
    P.js("window.pad('back')")
    mi(mode='pause', linkShown=False)
    show('pause', scene='pause no link screen')
    mi(linkShown=True)
    for taps, what in (([0], 'arm save over'), ([3], 'arm load'), ([6], 'saved'), ([1, 1], 'load failed')):
        P.js('window.__loadOk = false')
        show('pause', 'states', 'pause states %s' % what, '; '.join('__menu.tap(%d)' % i for i in taps))
    P.js('window.__loadOk = true')
    mi(mode='launcher')
    P.js("window.show('launcher'); window.pad('down'); window.pad('ok')")
    P.snap('confirm start over', wait=0.3, want=['START FROM THE TITLE?'])
    mi(mode='pause')
    P.js("window.show('pause'); window.pad('down'); window.pad('down'); window.pad('down'); window.pad('ok')")
    P.snap('confirm reset', wait=0.3, want=['RESET THE GAME?'])
    mi(mode='launcher')
    P.js("window.show('launcher'); window.toast('PLAYTEST CODES HIDDEN')")
    P.snap('toast', wait=0.2, want=['PLAYTEST CODES HIDDEN'])
    mi(crash=['THE LAST RUN STOPPED', 'JAVA.LANG.ILLEGALSTATEEXCEPTION: THE SURFACE WAS RELEASED WHILE A FRAME WAS DRAWN',
              'AT COM.JACK.SOMDUAL.GAMEVIEW.ONDRAW(GAMEVIEW.JAVA:88)', 'NATIVE: LIBSOMDUAL.SO+0X1A2B3C'], crashFile=True)
    show('launcher', scene='crash report')
    mi(crash=None)
    for label, pg in P.pages:
        pg.close()
    ms.http.shutdown()


with sync_playwright() as pw:
    br = pw.chromium.launch()
    if ONLY in (None, 'dual'):
        run_page(br, False)
    if ONLY in (None, 'link'):
        run_page(br, True)
    if ONLY in (None, 'menu'):
        run_menu(br)
    br.close()
nbad = REP.summary()
for e in ERRORS:
    print('ERROR', e)
print('\n%d frames checked' % REP.frames)
if not REP.frames:
    ERRORS.append('no frames were checked')
print('TEXTFIT', 'FAIL: %d' % (nbad + len(ERRORS)) if nbad or ERRORS else 'PASS')
sys.exit(1 if nbad or ERRORS else 0)
