#!/usr/bin/env python3
"""TAP TO SIGN on the end card (Link 0.34 / Dual 0.52; the Dual Playbook's "Tap to sign: the field fills the screen",
Portrait of Ruin Dual 0.54-0.59's). The page from ..\\som-link\\page in headless Chromium with no ROM (its stand-in kit), the
ending forced (__som.set('ending')), and signcard.App in the app's place, in every SCREENS layout of the Retroid Pocket
Duo, the Konkr, the AYANEO Pocket S, the AYN Thor and the Surface Duo at its real size and density, and in the Link:

  1. the card: TAP TO SIGN, SIGN and CLOSE (CARDS only in the Link, whose cards have no other place);
  2. the field: asked of the app on the finger's lift, by a tap, by SIGN and by a stroke begun on it (which leaves no
     ink); over 95% of the width of the screen it's on; CLEAR, BACK and SAVE 48 dp high or a sixth of the page;
  3. the same handwriting (200 x 45 dp) where the finger went, in the same shape on the card, the small box and kept;
  4. a double tap (the second tap 120 ms after the first) on the field, BACK and SAVE: the second does nothing;
  5. a palm on the glass while writing: one stroke, no button pressed; a touch the system takes away (pointercancel);
  6. BACK: the ink kept, not saved, the card's button SAVE; SAVE: one card; SIGN AGAIN: the same card, replaced;
  7. the controller's Back and MENU a step a press; the pause menu; the panel shut and opened again with the ink;
     a CLOSEd card back with the panel; the field refused where the panel is shut;
  8. the ending running out: not under the field, nor with ink unsaved; a saved card goes;
  9. what the app's menus get (saveCards): each card ready to draw; a card deleted there gone here, now or at the next
     start; cards signed before 0.34 in their own shape.
No page errors, no drawing errors. Pictures of each layout (no game art: the stand-in kit) to OUT.
    python3 tests/endpads.py OUT        (about 1 minute)
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from playwright.sync_api import sync_playwright  # noqa: E402
from signcard import App, at, click_button, click_page, css_rect, end, open_pad, sign, strokes  # noqa: E402

OUT = os.path.abspath(sys.argv[1])
os.makedirs(OUT, exist_ok=True)
PAGE = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'som-link', 'page')
# name, layout, the window (or second display) in px, px a dp, HINGE GAP in dp
LAYOUTS = [('Duo second display', 'second', (1280, 960), 2.0, 0),
           ('Duo top ONE SCREEN', 'single', (1920, 1080), 2.31, 0),
           ('Duo top SIDE PANEL', 'side', (1920, 1080), 2.31, 0),
           ('Duo top SPLIT across', 'lr', (1920, 1080), 2.31, 0),
           ('Duo top SPLIT down', 'tb', (1920, 1080), 2.31, 0),
           ('Konkr ONE SCREEN', 'single', (960, 640), 1.5, 0),
           ('Konkr SIDE PANEL', 'side', (960, 640), 1.5, 0),
           ('Pocket S ONE SCREEN', 'single', (2560, 1440), 4.0, 0),
           ('Pocket S upright', 'single', (1440, 2560), 4.0, 0),
           ('Thor second display', 'second', (1240, 1080), 1.5, 0),
           ('two screens, a gap set', 'lr', (2784, 1800), 2.5, 34),
           ('Link on the Duo', 'link', (1280, 960), 2.0, 0)]
fails = []


def ok(c, what):
    print(('ok   ' if c else 'FAIL ') + what, flush=True)
    if not c:
        fails.append(what)


def mock(mode, hall='', cards='[]', gone='[]'):
    dual = mode != 'link'
    return """
(function(){
  window.__calls = []; window.__cards = %s; window.__gone = %s;
  try { if (!sessionStorage.getItem('t')) { localStorage.clear(); sessionStorage.setItem('t', '1'); localStorage.setItem('soml.prefs', '{"runTourDone":true,"tourDone":true}'); %s } } catch (e) {}
  window.Native = {
    version: function(){ return 'test'; }, beat: function(){}, lastHang: function(){ return ''; },
    romInfo: function(){ return ''; }, rom: function(){ return ''; }, pickRom: function(){},
    status: function(){ return JSON.stringify({linked:true, state:'', crc:'', mode:'dual', age:0, rounds:0, reads:0, memErr:''}); },
    read: function(){ return ''; }, setHot: function(){}, setPace: function(){}, setCold: function(){}, send: function(){}
  };
  if (%s) {
    var D = { dual: function(){ return true; }, vram: function(){ return ''; }, io: function(){ return ''; }, logo: function(){ return ''; },
      ff: function(){ return false; }, loads: function(){ return 0; }, misses: function(){ return ''; },
      devUsed: function(){ return false; }, playing: function(){ return false; }, slots: function(){ return '[]'; },
      panelOn: function(){ return %s; }, panel: function(o){ __calls.push('panel ' + o); }, panelCompact: function(o){ __calls.push('compact ' + o); },
      panelFull: function(o){ __calls.push('full ' + o); },
      saveCards: function(s){ window.__cards = s; window.__sent = (window.__sent || 0) + 1; }, signedCards: function(){ return window.__cards; }, goneCards: function(){ return window.__gone; } };
    for (var k in D) window.Native[k] = D[k];
  }
})();
""" % (json.dumps(cards), json.dumps(gone), "localStorage.setItem('soml.hall', %s);" % json.dumps(hall) if hall else '',
       'true' if dual else 'false', 'true' if mode == 'single' else 'false')


def ending(pg, on):
    pg.evaluate("__som.set('ending', %s)" % ('true' if on else 'false'))
    pg.wait_for_timeout(200)                       # two polls


def bounds(sig):
    xs, ys = [p[0] for s in sig for p in s], [p[1] for s in sig for p in s]
    return min(xs), min(ys), max(xs), max(ys)


def shape(sig):
    b = bounds(sig)
    return (b[2] - b[0]) / max(1e-6, b[3] - b[1])


class Touch:
    """Real touches, two fingers' worth, through the browser's input (Input.dispatchTouchEvent)."""
    def __init__(self, pg):
        self.c, self.on = pg.context.new_cdp_session(pg), {}

    def send(self, kind):
        self.c.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [{'x': p[0], 'y': p[1], 'id': i} for i, p in self.on.items()]})

    def down(self, i, p):
        self.on[i] = p; self.send('touchStart')

    def move(self, i, p):
        self.on[i] = p; self.send('touchMove')

    def up(self, i):
        self.on.pop(i); self.send('touchMove' if self.on else 'touchEnd')      # touchEnd lifts every finger; a point left out, its own

    def cancel(self):
        self.on.clear(); self.send('touchCancel')


def handwriting(pg, dp_w=200, dp_h=45):
    """One zigzag dp_w x dp_h dp in the middle of the field (in the window's CSS px, which are dp)."""
    r = css_rect(pg)
    cx, cy = r[0] + r[2] / 2, r[1] + r[3] * 0.4
    pts = [(cx - dp_w / 2 + dp_w * i / 8, cy + (dp_h / 2 if i % 2 else -dp_h / 2)) for i in range(9)]
    pg.mouse.move(*pts[0]); pg.mouse.down()
    for p in pts[1:]:
        pg.mouse.move(*p, steps=4)
    pg.mouse.up(); pg.wait_for_timeout(60)
    return dp_w / dp_h


def one(br, name, mode, win, dpr, gap):
    link = mode == 'link'
    ctx = br.new_context(viewport={'width': 400, 'height': 300}, device_scale_factor=dpr, has_touch=True)
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append('console ' + m.text) if m.type == 'error' else None)
    pg.add_init_script(mock(mode))
    app = App(pg, 'second' if link else mode, win, dpr, gap)
    pg.goto('file://' + os.path.join(PAGE, 'index.html')); pg.wait_for_timeout(500)
    single, t = mode == 'single', Touch(pg)
    shot = lambda what: pg.screenshot(path=os.path.join(OUT, '%s %s.png' % (name, what)))
    ending(pg, True); got = app.sync(); pg.wait_for_timeout(320)
    e = end(pg)
    ok(e['open'] and (not single or (got[:1] == ['panel true'] and app.open)), '%s: the card opens at the ending%s' % (name, ' and the panel slides in' if single else ''))
    b = e['box']
    ok(b.get('hint') == 'TAP TO SIGN' and sorted(b['buttons']) == (['cards', 'close', 'sign'] if link else ['close', 'sign']),
       '%s: TAP TO SIGN on the field, the buttons %s' % (name, sorted(b['buttons'])))
    shot('1 card')
    # 2. the field by a tap, and a double tap on it
    s = b['sig']; p = at(pg, s[0] + s[2] / 2, s[1] + s[3] / 2)
    small = app.size
    pg.mouse.move(*p); pg.mouse.down(); pg.wait_for_timeout(40)
    ok(end(pg)['view'] == 'card' and not app.sync(), '%s: nothing until the finger lifts' % name)
    pg.mouse.up(); pg.wait_for_timeout(30)
    e = end(pg)
    ok(e['view'] == 'pad' and (link or pg.evaluate('__calls.join()') == 'full true'), '%s: a tap on the field opens it as the finger lifts' % name)
    app.sync(); pg.wait_for_timeout(20)
    pg.mouse.down(); pg.mouse.move(p[0] + 8, p[1] + 5); pg.mouse.up()              # the double tap's second half, well inside 250 ms
    e = end(pg)
    ok(e['waiting'] and e['strokes'] == 0 and e['view'] == 'pad', '%s: a double tap\'s second tap leaves no ink' % name)
    pg.wait_for_timeout(330)
    e = end(pg); pad, r = e['pad'], css_rect(pg)
    disp = win if mode not in ('lr', 'tb') or not gap else app.rect()
    ok(app.size == tuple(disp) and pad['box'][2] / e['W'] > 0.95 and abs(r[2] - disp[0] / dpr) <= 1,
       '%s: the field over the whole screen: %d x %d px of %s (the page had %s), %.0f%% of the width' % (
           name, pad['box'][2] * r[2] / e['W'] * dpr, pad['box'][3] * r[3] / e['H'] * dpr, disp, small, 100 * pad['box'][2] / e['W']))
    bt = e['box']['buttons']; css = r[2] / e['W']
    tall = min(v[3] for v in bt.values()) * css
    ok(list(bt) == ['clear', 'back', 'save'] and (tall >= 48 or min(v[3] for v in bt.values()) >= int(e['H'] * 0.16)),
       '%s: CLEAR, BACK, SAVE %.0f dp high (%.0f%% of the page)' % (name, tall, 100 * min(v[3] for v in bt.values()) / e['H']))
    ok(not bt['clear'][4] and not bt['save'][4] and bt['back'][4], '%s: CLEAR and SAVE dim with no ink' % name)
    ok(all(v[0] >= 0 and v[0] + v[2] <= e['W'] and v[1] >= pad['box'][1] + pad['box'][3] and v[1] + v[3] <= e['H'] for v in bt.values()) and
       'SIGN YOUR CARD' in e['box']['lines'], '%s: the buttons under the field, all on the screen; the words to sign' % name)
    shot('2 field')
    # 3. the handwriting
    want = handwriting(pg)
    e = end(pg); bb = bounds(e['sig']); u = pad['unit'] * css
    w_dp, h_dp = (bb[2] - bb[0]) * u, (bb[3] - bb[1]) * u
    ok(e['strokes'] == 1 and abs(w_dp - 200) < 4 and abs(h_dp - 45) < 4, '%s: the ink where the finger went (%.0f x %.0f dp for 200 x 45)' % (name, w_dp, h_dp))
    left = bb[0] * u + (pad['box'][0] * css) + r[0]
    ok(abs(left - (r[0] + r[2] / 2 - 100)) < 3, '%s: and under it (%.0f dp from the left, %.0f drawn)' % (name, r[2] / 2 - 100, left))
    # 5. a palm, then a touch taken away
    P = lambda fx, fy: at(pg, pad['box'][0] + fx * pad['box'][2], pad['box'][1] + fy * pad['box'][3])
    t.down(0, P(0.2, 0.2)); t.move(0, P(0.3, 0.25))
    back = e['box']['buttons']['back']
    t.down(1, P(0.8, 0.7)); t.move(1, P(0.7, 0.75)); t.move(0, P(0.4, 0.2))
    t.up(1)
    t.down(2, at(pg, back[0] + back[2] / 2, back[1] + back[3] / 2)); t.up(2)
    t.move(0, P(0.45, 0.22)); n = len(end(pg)['sig'][-1]); t.up(0); pg.wait_for_timeout(40)
    e = end(pg)
    ok(e['strokes'] == 2 and e['view'] == 'pad' and e['signing'] is None and n >= 3 and max(q[0] for q in e['sig'][1]) * pad['unit'] < 0.6 * pad['box'][2],
       '%s: a palm while writing draws nothing and presses nothing (%d strokes)' % (name, e['strokes']))
    t.down(0, P(0.2, 0.5)); t.move(0, P(0.25, 0.5)); t.cancel(); pg.wait_for_timeout(40)
    t.down(1, P(0.6, 0.5)); t.move(1, P(0.65, 0.5)); t.up(1); pg.wait_for_timeout(40)
    ok(end(pg)['strokes'] == 4 and end(pg)['signing'] is None, '%s: a touch the system takes away ends its stroke, the next one draws' % name)
    # CLEAR, then the handwriting alone again
    click_button(pg, 'clear'); e = end(pg)
    ok(e['strokes'] == 0 and not e['box']['buttons']['clear'][4] and not e['box']['buttons']['save'][4], '%s: CLEAR' % name)
    want = handwriting(pg); src = shape(end(pg)['sig'])
    # BACK: the ink on the card, a double tap on it
    bk = end(pg)['box']['buttons']['back']; q = at(pg, bk[0] + bk[2] / 2, bk[1] + bk[3] / 2)
    pg.mouse.click(*q); pg.wait_for_timeout(40); app.sync(); pg.mouse.click(*q); app.sync(); pg.wait_for_timeout(320)
    e = end(pg); ink = e['box']['ink']
    ok(e['view'] == 'card' and e['open'] and not e['full'] and not app.full and e['strokes'] == 1 and not e['saved'] and 'save' in e['box']['buttons'] and e['hall'] == 0,
       '%s: BACK (tapped twice) folds the field, the ink kept, SAVE on the card' % name)
    sg = e['box']['sig']
    ok(ink and abs(ink[2] / ink[3] - src) < 0.03 * src and ink[0] >= sg[0] and ink[0] + ink[2] <= sg[0] + sg[2] and ink[1] >= sg[1] and ink[1] + ink[3] <= sg[1] + sg[3],
       '%s: the same shape on the card (%.2f, written %.2f, the finger\'s %.2f), inside its field' % (name, ink[2] / ink[3] if ink else 0, src, want))
    shot('3 card with ink')
    # a stroke begun on the card's field opens it, with no ink of its own
    p0, p1 = at(pg, sg[0] + 10, sg[1] + sg[3] / 2), at(pg, sg[0] + sg[2] - 10, sg[1] + sg[3] / 2 + 6)
    pg.mouse.move(*p0); pg.mouse.down(); pg.mouse.move(*p1, steps=5); pg.mouse.up(); pg.wait_for_timeout(30); app.sync(); pg.wait_for_timeout(320)
    ok(end(pg)['view'] == 'pad' and end(pg)['strokes'] == 1, '%s: a stroke begun on the card\'s field opens it and leaves no ink' % name)
    # 7. Back, a step a press
    if not link:
        a = app.step_back(); pg.wait_for_timeout(60); e = end(pg)
        ok(a == 'fold' and e['view'] == 'card' and e['open'] and e['strokes'] == 1 and not e['full'], '%s: Back folds the field, the ink kept' % name)
        a = app.step_back(); pg.wait_for_timeout(60)
        if single:
            ok(a == 'shut' and not app.open, '%s: Back again shuts the panel' % name)
            app.set_panel(True); app.sync(); pg.wait_for_timeout(320); e = end(pg)
            ok(e['open'] and e['strokes'] == 1 and not e['saved'] and 'save' in e['box']['buttons'], '%s: the panel opened again: the card, its ink unsaved' % name)
        else:
            ok(a == 'menu' and end(pg)['open'], '%s: Back again opens the pause menu' % name); app.menu = False
        pg.wait_for_timeout(260)
        open_pad(pg, app); app.open_menu(); pg.wait_for_timeout(60); e = end(pg)
        ok(e['view'] == 'card' and not app.full and e['strokes'] == 1, '%s: the pause menu folds the field' % name)
        # asked for while the menu is up: refused, the card again
        pg.wait_for_timeout(260); s = end(pg)['box']['sig']; click_page(pg, s[0] + s[2] / 2, s[1] + s[3] / 2); app.sync(); pg.wait_for_timeout(60)
        ok(end(pg)['view'] == 'card' and not app.full and not end(pg)['full'], '%s: the field refused behind the menu: the card stays' % name)
        app.menu = False
        if single:
            app.set_panel(True); app.sync()
        pg.wait_for_timeout(320)
        # CLOSE, and the way back
        click_button(pg, 'close'); app.sync(); pg.wait_for_timeout(260); e = end(pg)
        ok(not e['open'] and e['shut'] and (not single or not app.open), '%s: CLOSE shuts the card%s' % (name, ' and the panel' if single else ''))
        if single:
            app.set_panel(True)
        else:
            ok(pg.evaluate('__som.endBack()'), '%s: a closed card can come back while the ending runs' % name)
        app.sync(); pg.wait_for_timeout(320); e = end(pg)
        ok(e['open'] and e['strokes'] == 1 and not e['saved'], '%s: the closed card back, its ink with it' % name)
    else:
        pg.keyboard.press('Escape'); pg.wait_for_timeout(60)
        ok(end(pg)['view'] == 'card' and end(pg)['strokes'] == 1, '%s: Back (the app\'s Escape) folds the field, the ink kept' % name)
        pg.wait_for_timeout(260)
    # 8. the ending runs out with ink unsaved, and under the field
    ending(pg, False); app.sync()
    ok(end(pg)['open'], '%s: the ending over, the unsaved card stays' % name)
    open_pad(pg, app); click_button(pg, 'clear')
    ending(pg, True); ending(pg, False); app.sync()
    ok(end(pg)['view'] == 'pad' and end(pg)['open'], '%s: the ending over, the field stays under the finger' % name)
    # 6. SAVE on the field, tapped twice
    ending(pg, True); strokes(pg); src = shape(end(pg)['sig'])
    sv = end(pg)['box']['buttons']['save']; q = at(pg, sv[0] + sv[2] / 2, sv[1] + sv[3] / 2)
    pg.mouse.click(*q); pg.wait_for_timeout(40); got = app.sync(); pg.mouse.click(*q); got += app.sync(); pg.wait_for_timeout(320)
    e = end(pg); hall = pg.evaluate('__som.endHall()')
    ok(e['saved'] and len(hall) == 1 and hall[0].get('u') == 1 and len(hall[0]['s']) == 3, '%s: SAVE keeps one card, its ink in one length both ways' % name)
    if single:
        ok(got == ['compact true'] and app.compact and not app.full and e['smallNow'], '%s: straight to the small box (%s)' % (name, got))
        sm = e['small']
        ok(abs(sm['ink'][2] / sm['ink'][3] - src) < 0.03 * src, '%s: the same shape in the box (%.2f, %.2f)' % (name, sm['ink'][2] / sm['ink'][3], src))
        shot('4 small')
        click_page(pg, e['W'] / 2, e['H'] / 2); app.sync(); pg.wait_for_timeout(320); e = end(pg)
        ok(not app.compact and e['open'] and not e['smallNow'], '%s: a tap on it, the whole card' % name)
    else:
        ok(e['view'] == 'card' and not e['full'] and (link or got == ['full false']), '%s: the whole card again (%s)' % (name, got))
    ok('again' in e['box']['buttons'] and 'save' not in e['box']['buttons'], '%s: SIGN AGAIN on the saved card' % name)
    shot('5 saved')
    open_pad(pg, app); e = end(pg)
    ok(e['strokes'] == 3 and not e['box']['buttons']['save'][4] and e['saved'], '%s: SIGN AGAIN opens the field with the ink; SAVE dim until it changes' % name)
    click_button(pg, 'clear'); strokes(pg, [[(0.3, 0.3), (0.6, 0.6)]]); click_button(pg, 'save'); app.sync(); pg.wait_for_timeout(320)
    h2 = pg.evaluate('__som.endHall()')
    ok(len(h2) == 1 and len(h2[0]['s']) == 1 and h2[0]['c']['at'] == hall[0]['c']['at'], '%s: signed again and SAVEd: the same card, replaced' % name)
    # 9. the menus' cards
    if not link:
        cards = json.loads(pg.evaluate('window.__cards')); c = cards[0]
        ok(len(cards) == 1 and c['at'] == h2[0]['c']['at'] and c['s'] == h2[0]['s'] and len(c['tiles']) == 10 and c['end'] is True,
           '%s: the app has the card, ready to draw (%d tiles)' % (name, len(c['tiles'])))
        if single:                                     # small: the panel shut shuts the card; opened, the whole card
            app.set_panel(False); app.sync(); pg.wait_for_timeout(60); e = end(pg)
            ok(not e['open'] and not e['compact'] and e['shut'], '%s: the panel shut on the small card shuts the card' % name)
            app.set_panel(True); app.sync(); pg.wait_for_timeout(320); e = end(pg)
            ok(e['open'] and e['saved'] and not e['smallNow'], '%s: opened again: the whole card, saved' % name)
        pg.evaluate('dropCard(%d)' % c['at']); pg.wait_for_timeout(60); e = end(pg)
        ok(e['hall'] == 0 and not e['saved'] and 'save' in e['box']['buttons'], '%s: deleted in the app\'s menus: gone here, the one still up can be kept as a new card' % name)
        click_button(pg, 'save'); app.sync(); pg.wait_for_timeout(320)
        ok(end(pg)['hall'] == 1 and pg.evaluate('__som.endHall()[0].c.at') != c['at'], '%s: and is' % name)
    ending(pg, False); app.sync(); pg.wait_for_timeout(100)
    ok(not end(pg)['open'] and (not single or not app.open), '%s: the ending over, the saved card goes%s' % (name, ', the panel with it' if single else ''))
    info = pg.evaluate('__som.info()')
    ok(not info['drawErr'] and not errs, '%s: no page or drawing errors (%s %s)' % (name, info['drawErr'], errs[:2]))
    ctx.close()


def lists_case(br):
    """The page's start: its own cards and the app's put together, deleted ones dropped, 0.33's in their own shape."""
    old = {'c': {'at': 1000, 'v': '0.33', 'ending': True, 'names': ['A', 'B', 'C'], 'joined': [1, 1, 1], 'lv': [99, 50, 7], 'gold': 1234567, 'spirits': 8, 'orbs': 64,
                 'forged': 12, 'wl': [[8] * 8, [1] * 8, [0] * 8], 'ml': [[0] * 8, [3] * 8, [8] * 8], 'exp': [10, 20, 30]},
           's': [[[0.1, 0.5], [0.5, 0.1], [0.9, 0.9]]]}                        # shares of a field about 3.8 times as wide as high
    gone = {'c': dict(old['c'], at=2000), 's': [[[0.2, 0.2]]]}
    theirs = {'at': 3000, 'v': '0.52', 'end': True, 'dev': True, 'tiles': [], 'lists': [], 's': [[[0.1, 0.1], [0.2, 0.2]]]}
    ctx = br.new_context(viewport={'width': 640, 'height': 480}); pg = ctx.new_page()
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script(mock('second', json.dumps([gone, old]), json.dumps([theirs]), '[2000]'))
    pg.goto('file://' + os.path.join(PAGE, 'index.html')); pg.wait_for_timeout(500)
    cards = json.loads(pg.evaluate('window.__cards'))
    ok([c['at'] for c in cards] == [3000, 1000], 'the start: the app\'s card kept, the page\'s added, the deleted one dropped (%s)' % [c['at'] for c in cards])
    ok(pg.evaluate('__som.endHall().length') == 1, 'and dropped from the page\'s own')
    c = cards[1]
    ok(abs(shape(c['s']) - 0.8 / (0.8 / 3.8)) < 0.02, '0.33\'s signature in its own shape (%.2f, 3.80)' % shape(c['s']))
    t = dict((a[0], a[1]) for a in c['tiles'])
    ok(t.get('A') == 'Lv 99' and t.get('Gold') == '1,234,567' and t.get('Spirits') == '8/8' and t.get('Weapon orbs') == '64/64' and t.get('Party exp') == '60', 'its numbers (%s)' % t)
    w, m = c['lists']
    ok(len(w['r']) == 8 and w['r'][0][1:] == [8, 1, 0] and w['h'] == ['A', 'B', 'C'] and len(m['r']) == 8 and m['h'] == ['B', 'C']
       and sum(r[1] is None for r in m['r']) == 1 and sum(r[2] is None for r in m['r']) == 1, 'its weapon and magic levels, a hero\'s missing spirit as none')
    ok(not errs, 'no page errors (%s)' % errs)
    ctx.close()


with sync_playwright() as pw:
    br = pw.chromium.launch()
    for L in LAYOUTS:
        one(br, *L)
    lists_case(br)
    br.close()
print('ENDPADS', 'FAIL: %d' % len(fails) if fails else 'PASS', flush=True)
sys.exit(1 if fails else 0)
