#!/usr/bin/env python3
"""SINGLE SCREEN: the end card shrinks after it's signed (Link 0.33 / Dual 0.48; the Dual Playbook's standard,
05-standard-features.md, as Wario Land 2 Dual 0.22's tests/cardsmalltest.py).

The page in headless Chromium as MainActivity's slide-in panel: a mock Native with panelOn() true that records panel(o)
and panelCompact(o), the page's size set to the panel's as DualLayout sets it (PanelGeom: the full panel 4:3 at the
screen's height; the small box 4:3 at 3/10 of it), at three screens (16:9, the Konkr's 3:2, 4:3).

  1. The Dual's mode on the driver, at the montage's last map (~/som-work/states/ending/lastmap.st, which
     tests/endcard.py makes): the card opens by itself and asks for the panel; signed by real strokes and SAVEd, it asks
     for the small box; at the box's size the page draws the time, the date and the signature, each inside the box and
     apart, and one tap box, the whole box; a real tap asks for the full card again, which comes back saved (SAVE off,
     CLOSE on); CLEAR, signed again and SAVEd, it shrinks again; the panel shut while small (onPanelShut, as
     MainActivity.setPanel calls it) shuts the card, asks for nothing more, and it stays shut through the ending. A second
     screen (panelOn false) and a host without panelCompact (the Dual before 0.48) keep the full card. Pictures of the
     whole screen (the game's frame scaled to the height, the box and the arrow at the right edge) and the share of the
     game the box covers: with the game's letters and picture, OUT/game (local: ..\\Renders).
  2. No ROM and no game (the page's stand-in kit, SOM.Plain): the same steps with the card opened by hand, and the same
     whole-screen pictures with a plain stand-in where the game's picture goes: OUT/plain, with no game art in them.
No page errors and no drawing errors throughout.
    python3 tests/cardsmall.py OUT [--plain]      (--plain: part 2 only; about 1 minute in all)
"""
import base64, io, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

OUT = os.path.abspath(sys.argv[1])
PLAIN_ONLY = '--plain' in sys.argv
PAGE = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'som-link', 'page')
SIZES = ((1920, 1080, '16x9'), (960, 640, '3x2 Konkr'), (1280, 960, '4x3'))
K = 0.5                                     # CSS px a device px in the tests' viewports
fails = []


def ok(c, what):
    print(('ok   ' if c else 'FAIL ') + what, flush=True)
    if not c:
        fails.append(what)


# PanelGeom, as the app sizes the panel and the arrow
def full(W, H):
    return min(round(H * 4 / 3), W * 3 // 4 if W > H else W * 7 // 8), H


def small(W, H):
    ch = min(round(H * 0.3), round(W / 3 * 3 / 4))
    return round(ch * 4 / 3), ch


def arrow(W, H):
    return round(min(W, H) * 26 / 320), round(min(W, H) * 44 / 320)


def font(px, bold=False):
    for f in ('/mnt/c/Windows/Fonts/segoeuib.ttf' if bold else '/mnt/c/Windows/Fonts/segoeui.ttf',
              '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, px)
    return ImageFont.load_default()


def draw_arrow(img, x, y, w, h, right):
    """PanelArrow.onDraw: a black tab, its outer corners cut, a gold arrow of blocks; see-through 0.85 when open."""
    tab = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(tab)
    u = max(1, round(w / 13))
    d.rectangle([u, 0, w - 1, h - 1], fill=(0, 0, 0, 255))
    d.rectangle([0, u, u - 1, h - u - 1], fill=(0, 0, 0, 255))
    cx, cy = w / 2, h / 2
    for i in range(-4, 5):
        n = 5 - abs(i)
        yy = cy + (i - 0.5) * u
        x0 = cx - 2.5 * u if right else cx + 2.5 * u - n * u
        d.rectangle([round(x0), round(yy), round(x0 + n * u) - 1, round(yy + u) - 1], fill=(248, 208, 104, 255))
    a = tab.split()[3].point(lambda v: int(v * 0.85))
    tab.putalpha(a)
    img.paste(tab, (x, y), tab)


def canvas_png(pg):
    """The page's canvas at its own pixels (what the WebView scales to the pane)."""
    url = pg.evaluate("document.getElementById('c').toDataURL('image/png')")
    return Image.open(io.BytesIO(base64.b64decode(url.split(',', 1)[1]))).convert('RGB')


def screen(SW, SH, game, panel, box):
    """The whole screen: the game's picture (or the stand-in) fitted to the height, the panel at the right edge, the
    arrow beside it. Returns the picture and the share of the game's picture the panel covers."""
    scr = Image.new('RGB', (SW, SH), (0, 0, 0))
    vw = round(game.height * SW / SH)               # WIDESCREEN fits the screen's shape: the middle of the 72-a-side frame
    if game.width > vw:
        game = game.crop(((game.width - vw) // 2, 0, (game.width - vw) // 2 + vw, game.height))
    gw = min(SW, round(SH * game.width / game.height))
    gx = (SW - gw) // 2
    scr.paste(game.resize((gw, SH), Image.NEAREST), (gx, 0))
    pw, ph = box
    py = (SH - ph) // 2
    scr.paste(panel.resize((pw, ph), Image.NEAREST), (SW - pw, py))
    aw, ah = arrow(SW, SH)
    draw_arrow(scr, SW - pw - aw, (SH - ah) // 2, aw, ah, True)
    covered = max(0, min(gx + gw, SW) - (SW - pw)) * ph / (gw * SH)
    return scr, covered


def stand_in(w, h):
    """Where the game's picture goes in the plain pictures: no game art, a flat field and a word."""
    im = Image.new('RGB', (w, h), (52, 60, 78))
    d = ImageDraw.Draw(im)
    for x in range(0, w, 64):
        d.rectangle([x, 0, x + 3, h], fill=(58, 67, 86))
    for y in range(0, h, 64):
        d.rectangle([0, y, w, y + 3], fill=(58, 67, 86))
    # the words at the top left, clear of the panel and the arrow
    f = font(max(10, h // 16), True)
    d.text((w * 0.15, h * 0.06), 'THE GAME PLAYS ON HERE', font=f, fill=(150, 160, 182))
    f2 = font(max(8, h // 26))
    d.text((w * 0.15, h * 0.06 + h // 12), '(a stand-in: no game picture in this render)', font=f2, fill=(118, 128, 150))
    return im


def css_rect(pg):
    return pg.evaluate("(function(){var r=document.getElementById('c').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")


def click_page(pg, x, y):
    r = css_rect(pg)
    e = pg.evaluate('__som.end()')
    pg.mouse.click(r[0] + x * r[2] / e['W'], r[1] + y * r[3] / e['H'])
    pg.wait_for_timeout(200)


def click_button(pg, name):
    b = pg.evaluate('__som.end()')['box']['buttons'][name]
    click_page(pg, b[0] + b[2] / 2, b[1] + b[3] / 2)


def sign(pg):
    """Three strokes across the field with the mouse (pointer events), as a finger would (endcard.py's)."""
    r = css_rect(pg)
    e = pg.evaluate('__som.end()')
    sx, sy, sw, sh = e['box']['sig']
    k = r[2] / e['W']

    def P(fx, fy):
        return r[0] + (sx + fx * sw) * k, r[1] + (sy + fy * sh) * k
    for stroke in ([(0.1, 0.7), (0.2, 0.3), (0.3, 0.7), (0.4, 0.3)], [(0.5, 0.6), (0.7, 0.4), (0.9, 0.6)], [(0.15, 0.85), (0.85, 0.85)]):
        x, y = P(*stroke[0]); pg.mouse.move(x, y); pg.mouse.down()
        for p in stroke[1:]:
            x, y = P(*p); pg.mouse.move(x, y, steps=6)
        pg.mouse.up()
    pg.wait_for_timeout(100)


def calls(pg):
    return pg.evaluate('window.__calls')


def inside(r, W, H):
    return r[0] >= 0 and r[1] >= 0 and r[0] + r[2] <= W and r[1] + r[3] <= H


def apart(a, b):
    return a[1] + a[3] <= b[1] or b[1] + b[3] <= a[1] or a[0] + a[2] <= b[0] or b[0] + b[2] <= a[0]


def small_case(pg, tag, SW, SH, game, out):
    """Steps for one panel page with the card open and auto: SAVE, small, tap back, shrink again; pictures to out."""
    fw, fh = full(SW, SH)
    cw, ch = small(SW, SH)
    pg.set_viewport_size({'width': round(fw * K), 'height': round(fh * K)}); pg.wait_for_timeout(250)
    full_open = canvas_png(pg)
    sign(pg)
    signed_full = canvas_png(pg)                    # signed, before SAVE
    click_button(pg, 'save')
    e = pg.evaluate('__som.end()')
    ok(calls(pg)[-1:] == ['compact true'] and e['compact'] and e['saved'] and e['hall'] == 1,
       '%s: SAVE keeps the card and asks for the small box (%s)' % (tag, calls(pg)))
    pg.set_viewport_size({'width': round(cw * K), 'height': round(ch * K)}); pg.wait_for_timeout(300)   # DualLayout's new size
    e = pg.evaluate('__som.end()')
    hits = pg.evaluate('__som.hits()')
    sm = e['small'] or {}
    ok(e['smallNow'] and sm and sm.get('W') == e['W'] and sm.get('H') == e['H'],
       '%s: the box %dx%d px: the page %dx%d draws the small card' % (tag, cw, ch, e['W'], e['H']))
    ok(len(hits) == 1 and hits[0][4] == 'end small' and hits[0][:4] == [0, 0, e['W'], e['H']],
       '%s: one tap box, the whole box, and no buttons (%s)' % (tag, [h[4] for h in hits]))
    if sm:
        t, d, s = sm['time'], sm['date'], sm['sig']
        ok(all(inside(r, e['W'], e['H']) for r in (t, d, s)) and apart(t, d) and apart(d, s) and apart(t, s),
           '%s: the time %s at %dx, the date %s at %dx and the signature %dx%d, inside the box and apart' % (
               tag, t[5], t[4], d[5], d[4], s[2], s[3]))
        ok(t[4] >= 4 and d[4] >= 2 and s[3] >= 40, '%s: large enough to read on a box this small (time %dx, date %dx, the signature %d high)' % (
            tag, t[4], d[4], s[3]))
        asp = e['sigAspect']
        ok(asp > 0 and abs(s[2] / s[3] - asp) < 0.08 * asp, '%s: the signature in the field\'s own shape (%.2f, the field %.2f)' % (tag, s[2] / s[3], asp))
    small_pic = canvas_png(pg)
    # pictures: the whole screen with the full card after SAVE, and with the small box
    scr_full, cov_full = screen(SW, SH, game, signed_full, (fw, fh))
    scr_small, cov_small = screen(SW, SH, game, small_pic, (cw, ch))
    ok(cov_small < 0.15, '%s: the small box covers %.1f%% of the game\'s picture (the full panel %.0f%%)' % (tag, cov_small * 100, cov_full * 100))
    full_open.save(os.path.join(out, '%s page full.png' % tag))
    small_pic.save(os.path.join(out, '%s page small.png' % tag))
    scr_full.save(os.path.join(out, '%s screen 1 signed.png' % tag))
    scr_small.save(os.path.join(out, '%s screen 2 small.png' % tag))
    # a real tap on the box: the whole card again, saved
    click_page(pg, e['W'] / 2, e['H'] / 2)
    e = pg.evaluate('__som.end()')
    ok(calls(pg)[-1:] == ['compact false'] and not e['compact'] and e['open'], '%s: a tap on the box asks for the full card' % tag)
    pg.set_viewport_size({'width': round(fw * K), 'height': round(fh * K)}); pg.wait_for_timeout(300)
    e = pg.evaluate('__som.end()')
    b = e['box']['buttons']
    ok(not e['smallNow'] and e['saved'] and b.get('close', [0] * 5)[4] and not b.get('save', [0] * 5)[4] and e['strokes'] == 3,
       '%s: the full card back, saved (SAVE off, CLOSE on), the signature kept' % tag)
    scr_back, _ = screen(SW, SH, game, canvas_png(pg), (fw, fh))
    scr_back.save(os.path.join(out, '%s screen 3 tapped back.png' % tag))
    # CLEAR, sign again, SAVE: small again
    click_button(pg, 'clear'); sign(pg); click_button(pg, 'save')
    e = pg.evaluate('__som.end()')
    ok(calls(pg)[-1:] == ['compact true'] and e['compact'] and e['hall'] == 2, '%s: signed again and SAVEd, small again (2 cards kept)' % tag)
    pg.set_viewport_size({'width': round(cw * K), 'height': round(ch * K)}); pg.wait_for_timeout(250)
    # the panel shut while small (the arrow, LINK PANEL, Back): MainActivity.setPanel lets the panel go and calls this
    n = len(calls(pg))
    pg.evaluate('onPanelShut()'); pg.wait_for_timeout(150)
    e = pg.evaluate('__som.end()')
    ok(not e['open'] and not e['compact'] and calls(pg)[n:] == [],
       '%s: the panel shut while small shuts the card and asks for nothing more (%s)' % (tag, calls(pg)[n:]))
    return e


def plain_mock(panel=True, compact=True):
    return """
(function(){
  window.__calls = [];
  try { localStorage.clear(); localStorage.setItem('soml.prefs', '{"runTourDone":true}'); } catch (e) {}
  window.Native = {
    version: function(){ return 'test'; }, beat: function(){}, lastHang: function(){ return ''; },
    romInfo: function(){ return ''; }, rom: function(){ return ''; }, pickRom: function(){},
    status: function(){ return JSON.stringify({linked:true, state:'', crc:'', mode:'dual', age:0, rounds:0, reads:0, memErr:''}); },
    read: function(){ return ''; }, setHot: function(){}, setPace: function(){}, setCold: function(){}, send: function(){},
    dual: function(){ return true; }, vram: function(){ return ''; }, io: function(){ return ''; }, logo: function(){ return ''; },
    ff: function(){ return false; }, loads: function(){ return 0; }, misses: function(){ return ''; },
    devUsed: function(){ return false; }, playing: function(){ return false; }, slots: function(){ return '[]'; },
    panelOn: function(){ return %s; }, panel: function(o){ __calls.push('panel ' + o); }
  };
  if (%s) Native.panelCompact = function(o){ __calls.push('compact ' + o); };
})();
""" % ('true' if panel else 'false', 'true' if compact else 'false')


DUAL_MOCKS = ("window.__calls = []; Native.panelOn = function(){ return %s; }; Native.panel = function(o){ __calls.push('panel ' + o); }; "
              "%s; null")


def part_game():
    from page_live_server import Server
    from dualdrive import W
    LASTMAP = os.path.join(W, 'states', 'ending', 'lastmap.st')
    if not os.path.exists(LASTMAP):
        ok(False, 'the montage\'s state %s (tests/endcard.py makes it)' % LASTMAP)
        return
    out = os.path.join(OUT, 'game')
    os.makedirs(out, exist_ok=True)
    srv = Server(opts={'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on'})
    try:
        cases = [(s, True, True) for s in SIZES] + [(SIZES[1], False, True), (SIZES[1], True, False)]
        with srv.browser([(round(full(s[0], s[1])[0] * K), round(s[1] * K)) for (s, _, _) in cases]) as pages:
            for (s, panel, compact), (_, _, pg) in zip(cases, pages):
                pg.evaluate(DUAL_MOCKS % ('true' if panel else 'false',
                                          "Native.panelCompact = function(o){ __calls.push('compact ' + o); }" if compact else 'delete Native.panelCompact'))
            with srv.lock:
                srv.d.load(LASTMAP); srv.loads += 1; srv.d.run(10)
                m = srv.d.u16(0xDC)
            ok(m == 0x6B, 'the montage\'s last map (%03x)' % m)
            for i in range(0, 240, 16):
                with srv.lock:
                    srv.d.run(16)
                time.sleep(0.04)
            pages[0][2].wait_for_timeout(1500)
            shot = os.path.join(out, 'game frame.png')
            with srv.lock:
                srv.d.shot(shot, 1, 2)
            game = Image.open(shot).convert('RGB')
            for (s, panel, compact), (_, _, pg) in zip(cases, pages):
                SW, SH, name = s
                e = pg.evaluate('__som.end()')
                if panel and compact:
                    ok(e['open'] and e['auto'] and calls(pg)[:1] == ['panel true'], '%s: the card opens by itself at the ending and asks for the panel' % name)
                    if e['open']:
                        small_case(pg, name, SW, SH, game, out)
                        pg.wait_for_timeout(1500)           # polls on, the ending on: held shut, as CLOSE holds it
                        e = pg.evaluate('__som.end()')
                        ok(not e['open'] and e['shut'] and e['now'], '%s: shut for the rest of the ending' % name)
                else:
                    tag = '%s %s' % (name, 'second screen' if not panel else 'no panelCompact (the Dual before 0.48)')
                    ok(e['open'], '%s: the card open' % tag)
                    if e['open']:
                        sign(pg); click_button(pg, 'save')
                        e = pg.evaluate('__som.end()')
                        ok(e['saved'] and not e['compact'] and not e['smallNow'] and 'compact true' not in calls(pg),
                           '%s: SAVE keeps the full card (%s)' % (tag, calls(pg)))
                info = pg.evaluate('__som.info()')
                ok(not info['drawErr'], '%s: no drawing error (%s)' % (name, info['drawErr']))
    finally:
        for err in srv.close():
            ok(False, 'page error ' + err)


def part_plain():
    """No ROM, no game: the page's stand-in kit. Pictures for chat (no game art)."""
    from playwright.sync_api import sync_playwright
    out = os.path.join(OUT, 'plain')
    os.makedirs(out, exist_ok=True)
    errs = []
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        for SW, SH, name in SIZES:
            fw, fh = full(SW, SH)
            pg = br.new_page(viewport={'width': round(fw * K), 'height': round(fh * K)}, device_scale_factor=1)
            pg.on('pageerror', lambda e, n=name: errs.append('%s %s' % (n, e)))
            pg.on('console', lambda m, n=name: errs.append('%s console %s' % (n, m.text)) if m.type == 'error' else None)
            pg.add_init_script(plain_mock())
            pg.goto('file://' + os.path.join(PAGE, 'index.html')); pg.wait_for_timeout(700)
            pg.evaluate('__som.endOpen(false)'); pg.wait_for_timeout(300)   # as the ending opens it: auto, the panel asked
            e = pg.evaluate('__som.end()')
            ok(e['open'] and e['auto'] and calls(pg)[:1] == ['panel true'], 'plain %s: the card open, the panel asked' % name)
            small_case(pg, 'plain ' + name, SW, SH, stand_in(1600, 896), out)
            info = pg.evaluate('__som.info()')
            ok(not info['rom'] and not info['drawErr'], 'plain %s: no ROM read, no drawing error (%s)' % (name, info['drawErr']))
            pg.close()
        br.close()
    for e in errs:
        ok(False, 'page error ' + e)
    # one picture for chat: the Konkr's screen with the signed card, then small
    a = Image.open(os.path.join(out, 'plain 3x2 Konkr screen 1 signed.png'))
    b = Image.open(os.path.join(out, 'plain 3x2 Konkr screen 2 small.png'))
    pad, head = 24, 54
    sheet = Image.new('RGB', (a.width * 2 + pad * 3, a.height + head + pad), (24, 24, 30))
    d = ImageDraw.Draw(sheet)
    f = font(22, True)
    d.text((pad, 16), 'Signed: the whole card on the panel', font=f, fill=(236, 236, 240))
    d.text((pad * 2 + a.width, 16), 'After SAVE: small, the game round it', font=f, fill=(248, 208, 104))
    sheet.paste(a, (pad, head)); sheet.paste(b, (pad * 2 + a.width, head))
    sheet.save(os.path.join(OUT, 'end card small, Konkr 3x2, no game art.png'))


if not PLAIN_ONLY:
    part_game()
part_plain()
print('CARDSMALL', 'FAIL: %d' % len(fails) if fails else 'PASS', flush=True)
sys.exit(1 if fails else 0)
