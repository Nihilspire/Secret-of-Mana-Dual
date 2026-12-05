#!/usr/bin/env python3
"""TAP TO CAST as proposed (the page's castCard / castTargetCard, gated on N.castInfo + N.castSpell), rendered with
numbered tap markers. The Dual's mode on the driver, with the host's two calls mocked: castInfo from the costs and
targets measured by castall.py, castSpell recording its arguments. Real taps through the flow:
  1 CAST on the girl's column -> 2 a spirit -> 3 a spell -> 4 a target -> CASTING on her column.
Then the sprite's monster spell's target card. Pictures (game art) stay local under Renders.
    castui.py OUT"""
import json, os, sys, time
T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))    # som-dual/tests
sys.path.insert(0, T)
from page_live_server import Server  # noqa: E402

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
OPTS = {'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on'}
STATES = sys.argv[2].split(',') if len(sys.argv) > 2 else ['13_Lofty_Mountain_pt_2_s3']

COST = [3, 2, 1, 4, 3, 2, 2, 3, 2, 2, 1, 2, 2, 4, 3, 2, 3, 4, 2, 4, 2, 3, 2, 1, 5, 1, 8, 3, 2, 2,
        None, None, None, None, None, None, 8, 2, 4, 5, 8, 4]
TGT = ['m'] * 42
for i in (3, 4, 5, 9, 10, 11, 15, 21, 27, 28, 39, 41):
    TGT[i] = 'h'
for i in (16, 17, 22, 40):
    TGT[i] = 'm'
TGT[23] = 'M'
TGT[29] = 'H'
MOCK = """
;(function () {
  window.__castCalls = [];
  window.Native.castInfo = function () { return %s; };
  window.Native.castSpell = function (k, flag, i, rec) { window.__castCalls.push([k, flag, i, rec]); return true; };
})();
""" % json.dumps(json.dumps({'cost': COST, 'tgt': TGT}))

# a numbered marker at window px (x, y): a gold ring on a dark disc, the number in white
# a hollow ring where the finger goes (the label shows through) and the step's number in a gold badge at its upper right
MARK_JS = """(function (a) {
  var r = a[3] || 18, d = document.createElement('div'); d.className = 'tapmark';
  d.style.cssText = 'position:fixed;z-index:99;pointer-events:none;left:' + (a[1] - r) + 'px;top:' + (a[2] - r) + 'px;width:' +
    (2 * r - 6) + 'px;height:' + (2 * r - 6) + 'px;border:3px solid #ffd23c;border-radius:50%;' +
    'box-shadow:0 0 0 2px rgba(0,0,0,0.8),inset 0 0 0 2px rgba(0,0,0,0.8),0 0 10px 3px rgba(255,210,60,0.45)';
  var b = document.createElement('div'); b.className = 'tapmark';
  b.style.cssText = 'position:fixed;z-index:100;pointer-events:none;left:' + (a[1] + r - 12) + 'px;top:' + (a[2] - r - 10) + 'px;' +
    'width:22px;height:22px;border-radius:50%;background:#ffd23c;color:#14102a;font:bold 14px/22px sans-serif;text-align:center;' +
    'box-shadow:0 0 0 2px rgba(0,0,0,0.85)';
  b.textContent = a[0]; document.body.appendChild(d); document.body.appendChild(b);
})"""
CLEAR_JS = "document.querySelectorAll('.tapmark').forEach(function (e) { e.remove(); })"
BOX_JS = """(function (lab) {
  var cv = document.getElementById('c'), r = cv.getBoundingClientRect();
  var hs = __som.hits().filter(function (h) { return h[4] === lab; });
  if (!hs.length) return null;
  var h = hs[hs.length - 1], sx = r.width / cv.width, sy = r.height / cv.height;
  return { x: r.left + (h[0] + h[2] / 2) * sx, y: r.top + (h[1] + h[3] / 2) * sy, box: h.slice(0, 4), scale: sx };
})"""


def where(pg, lab):
    return pg.evaluate(BOX_JS + '(%s)' % json.dumps(lab))


def at_box(pg, box):
    """A page-px box's middle in window px (CAST's word, which its tap box is wider than)."""
    return pg.evaluate("""(function (h) { var cv = document.getElementById('c'), r = cv.getBoundingClientRect(),
      sx = r.width / cv.width, sy = r.height / cv.height;
      return { x: r.left + (h[0] + h[2] / 2) * sx, y: r.top + (h[1] + h[3] / 2) * sy, box: h, scale: sx }; })(%s)""" % json.dumps(box))


def tap(pg, lab):
    b = where(pg, lab)
    if not b:
        raise SystemExit('no tap box %r; have %s' % (lab, sorted(set(h[4] for h in pg.evaluate('__som.hits()')))))
    pg.mouse.click(b['x'], b['y'])
    pg.wait_for_timeout(250)
    return b


def mark(pg, n, b):
    r = max(14, min(22, round(10 * b['scale'])))
    pg.evaluate(MARK_JS + '(%s)' % json.dumps([n, b['x'], b['y'], r]))


def shot(pg, name):
    pg.wait_for_timeout(120)
    err = pg.evaluate('__som.info().drawErr')
    if err:
        print('  DRAW ERROR', err)
    pg.screenshot(path=os.path.join(OUT, name))
    pg.evaluate(CLEAR_JS)
    print('  ', name, flush=True)


srv = Server(link=False, opts=OPTS)
srv.mock += MOCK
with srv.browser([(640, 480), (277, 468)]) as pages:
    for st in STATES:
        srv.load_state(st)
        with srv.lock:                       # the boy hurt, so a heal has a reason (the driver's memory, test only)
            hp = srv.d.peek(0xE184, 2); hp = (hp[0] | hp[1] << 8) * 2 // 5
            srv.d.poke(0xE182, hp & 255, hp >> 8)
        time.sleep(1.5)
        for w, h, pg in pages:
            pre = '%s_%dx%d_' % (st, w, h)
            pg.evaluate("__som.set('overlay', null); __som.set('sel', null); __som.set('tab', 'party')")
            pg.wait_for_timeout(700)
            c = pg.evaluate('__som.cast()')
            print(st, w, h, 'on', c['on'], 'spirits', c['spirits'], 'tags', c['tags'], 'hits', c['hits'], flush=True)
            # 1: CAST on the girl's column
            b1 = where(pg, 'cast 1')
            if not b1:
                print('  no CAST on the girl; hits:', sorted(set(x[4] for x in pg.evaluate('__som.hits()'))))
                continue
            mark(pg, 1, at_box(pg, c['tags']['1']))
            shot(pg, pre + '1_party.png')
            b = at_box(pg, c['tags']['1'])            # the tap where the marker is: on the word
            pg.mouse.click(b['x'], b['y']); pg.wait_for_timeout(250)
            if pg.evaluate('__som.cast().sel') is None:
                raise SystemExit('a tap on CAST opened nothing')
            card = pg.evaluate('__som.cast().card')
            print('  card', json.dumps(card))
            # 2: a spirit with a heal (Undine), 3: its first girl's spell (Cure Water)
            had = [s[0] for s in card['spirits'] if len(s) < 7 or s[6]]      # the grey ones (not found yet) aren't tappable
            sp = 'spirit Undine' if 'Undine' in had else 'spirit ' + had[0]
            b2 = tap(pg, sp)
            card = pg.evaluate('__som.cast().card')
            print('  after', sp, json.dumps(card['spells']))
            names = [s[0] for s in card['spells']]
            si = names.index('Cure Water') if 'Cure Water' in names else 0
            b3 = where(pg, 'spell %d' % si)
            mark(pg, 2, b2); mark(pg, 3, b3)
            shot(pg, pre + '2_spells.png')
            tap(pg, 'spell %d' % si)
            card = pg.evaluate('__som.cast().card')
            print('  target card', json.dumps(card))
            labs = [o for o in pg.evaluate('__som.hits()') if o[4].startswith('target ')]
            boy = [o[4] for o in labs if o[4] != 'target all']
            b4 = where(pg, boy[0]) if boy else where(pg, 'target all')
            mark(pg, 4, b4)
            bb = where(pg, 'BACK')
            shot(pg, pre + '3_target.png')
            pg.mouse.click(b4['x'], b4['y'])
            pg.wait_for_timeout(400)
            print('  calls', pg.evaluate('window.__castCalls'), 'now', pg.evaluate('__som.cast().now'), 'sel', pg.evaluate('__som.cast().sel'))
            shot(pg, pre + '4_casting.png')
            # the sprite: a monster spell's targets (in a fight: the fight card's monsters, and ALL); the girl's CASTING off
            pg.evaluate("__som.set('sel', null); __som.set('castNow', null)")
            pg.wait_for_timeout(300)
            if where(pg, 'cast 2'):
                tap(pg, 'cast 2')
                card = pg.evaluate('__som.cast().card')
                sp = [s[0] for s in card['spirits'] if len(s) < 7 or s[6]]
                pick = 'spirit Salamando' if 'Salamando' in sp else 'spirit ' + sp[0]
                tap(pg, pick)
                card = pg.evaluate('__som.cast().card')
                ok = [i for i, s in enumerate(card['spells']) if s[6]]
                mark(pg, 1, where(pg, pick))
                if ok:
                    mark(pg, 2, where(pg, 'spell %d' % ok[0]))
                shot(pg, pre + '5_sprite_spells.png')
                if ok:
                    tap(pg, 'spell %d' % ok[0])
                    card = pg.evaluate('__som.cast().card')
                    print('  sprite target card', json.dumps(card))
                    t = where(pg, 'target all')
                    if t:
                        mark(pg, 3, t)
                    shot(pg, pre + '6_sprite_target.png')
                pg.evaluate("__som.set('sel', null)")
    # the steps side by side with what each tap does, one sheet a size
    CAP = [('1_party', '<b>1</b> On PARTY, tap CAST on the girl\'s or the sprite\'s column.'),
           ('2_spells', '<b>2</b> Pick a spirit: its spells show with their MP cost. <b>3</b> Pick a spell (grey, its cost red, where the MP is short).'),
           ('3_target', '<b>4</b> Pick who it is for: a hero, or the whole party where the game allows it. BACK returns to the spells.'),
           ('4_casting', 'The card closes and the column says CASTING while the Dual makes the ring menu\'s presses (about 3.5 s; the game waits under the ring).'),
           ('5_sprite_spells', 'The sprite\'s card: the spirits he can call on. <b>1</b> spirit, <b>2</b> spell.'),
           ('6_sprite_target', '<b>3</b> His attack spells list the monsters near, as the fight card does, and ALL where there are two or more.')]
    for w, h, pg in pages:
        for st in STATES:
            pre = '%s_%dx%d_' % (st, w, h)
            cells = ''.join('<figure><img src="%s%s.png"><figcaption>%s</figcaption></figure>' % (pre, k, t)
                            for k, t in CAP if os.path.exists(os.path.join(OUT, pre + k + '.png')))
            html = ('<!DOCTYPE html><html><head><meta charset="utf-8"><style>body{margin:0;padding:16px;background:#1b1b22;'
                    'color:#e8e8f0;font:15px/1.35 sans-serif}h1{font-size:18px;margin:0 0 4px}p{margin:0 0 14px;color:#b8b8c8}'
                    '.g{display:grid;grid-template-columns:repeat(%d,%dpx);gap:14px}figure{margin:0}img{display:block;'
                    'width:%dpx;image-rendering:pixelated;border:1px solid #444}figcaption{margin-top:6px}b{display:inline-block;'
                    'width:20px;height:20px;border-radius:50%%;background:#ffd23c;color:#14102a;text-align:center;line-height:20px;'
                    'font-size:13px}</style></head><body><h1>Tap to cast (proposed, Dual only)</h1><p>%s, %d x %d. Mock-up: '
                    'the host calls are stand-ins; nothing is built into an app.</p><div class="g">%s</div></body></html>'
                    % (3 if w > 400 else 6, w, w, st.replace('_', ' '), w, h, cells))
            path = os.path.join(OUT, pre + 'sheet.html')
            open(path, 'w').write(html)
            pg.set_viewport_size({'width': (3 * w + 2 * 14 + 32) if w > 400 else (6 * w + 5 * 14 + 32), 'height': 400})
            pg.goto('file://' + path)
            pg.wait_for_timeout(300)
            pg.screenshot(path=os.path.join(OUT, pre + 'sheet.png'), full_page=True)
            print('  sheet', pre + 'sheet.png')
print('errors', srv.errors[:5])
print('done')
