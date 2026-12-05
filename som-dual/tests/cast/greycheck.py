#!/usr/bin/env python3
"""The cast card's spirits, all seven shown with the ones not found grey (the user: "Show all, greyed"), by real taps in
the Dual's mode at 640 x 480 and 277 x 468, at a save with one spirit, two, five and seven: the girl's and the sprite's
card has their seven in the ROM list's order, the found ones tappable and the rest grey; a tap on a grey one keeps the
card and the spirit chosen; a found one changes it; each button inside the card, none overlapping; no page errors.
    greycheck.py OUT"""
import json, os, sys, time
T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))    # som-dual/tests
sys.path.insert(0, T)
from page_live_server import Server  # noqa: E402

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
OPTS = {'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on'}
STATES = ['4_Elinees_castle_s1', '7_The_Upper_Land_s3', '11_Empire_s1', '13_Lofty_Mountain_pt_2_s2']
ALL = ['Gnome', 'Undine', 'Salamando', 'Sylphid', 'Luna', 'Dryad', 'Shade', 'Lumina']
FLAG = [0, 1, 2, 3, 6, 7, 5, 4]
MOCK = """
;(function () { window.__castCalls = [];
  window.Native.castSpell = function (k, flag, i, rec) { window.__castCalls.push([k, flag, i, rec]); return true; }; })();
"""
fails = []


def fail(m):
    fails.append(m); print('FAIL', m, flush=True)


def click(pg, lab):
    b = pg.evaluate("""(function (lab) { var cv = document.getElementById('c'), r = cv.getBoundingClientRect();
      var hs = __som.hits().filter(function (h) { return h[4] === lab; }); if (!hs.length) return null;
      var h = hs[hs.length - 1], sx = r.width / cv.width, sy = r.height / cv.height;
      return { x: r.left + (h[0] + h[2] / 2) * sx, y: r.top + (h[1] + h[3] / 2) * sy }; })(%s)""" % json.dumps(lab))
    if not b:
        return False
    pg.mouse.click(b['x'], b['y']); pg.wait_for_timeout(250)
    return True


srv = Server(link=False, opts=OPTS)
srv.mock += MOCK
with srv.browser([(640, 480), (277, 468)]) as pages:
    for st in STATES:
        srv.load_state(st)
        with srv.lock:
            fl = srv.d.peek(0xCFA8, 8)
        had = [ALL[s] for s in range(8) if fl[FLAG[s]]]
        time.sleep(1.5)
        for w, h, pg in pages:
            for k in (1, 2):
                tag = '%s %dx%d hero %d' % (st, w, h, k)
                pg.evaluate("__som.set('overlay', null); __som.set('sel', null); __som.set('tab', 'party')")
                pg.wait_for_timeout(500)
                if not click(pg, 'cast %d' % k):
                    fail('%s: no CAST' % tag); continue
                card = pg.evaluate('__som.cast().card')
                sp = card['spirits']
                want = [n for n in ALL if not (k == 1 and n == 'Shade') and not (k == 2 and n == 'Lumina')]
                if [s[0] for s in sp] != want:
                    fail('%s: spirits %s, want %s' % (tag, [s[0] for s in sp], want))
                for s in sp:
                    if bool(s[6]) != (s[0] in had):
                        fail('%s: %s shown %s, the party has it %s' % (tag, s[0], 'found' if s[6] else 'grey', s[0] in had))
                bx, by, bw, bh = card['box']
                for i, a in enumerate(sp):
                    if a[1] < bx + 4 or a[1] + a[3] > bx + bw - 4 or a[2] < by or a[2] + a[4] > by + bh:
                        fail('%s: %s outside the card' % (tag, a[0]))
                    for b in sp[i + 1:]:
                        if a[1] < b[1] + b[3] and b[1] < a[1] + a[3] and a[2] < b[2] + b[4] and b[2] < a[2] + a[4]:
                            fail('%s: %s overlaps %s' % (tag, a[0], b[0]))
                lit = [s[0] for s in sp if s[5]]
                grey = [s[0] for s in sp if not s[6]]
                if grey:
                    click(pg, 'spirit %s none' % grey[0])
                    c2 = pg.evaluate('__som.cast()')
                    if not c2['card'] or c2['card']['kind'] != 'cast':
                        fail('%s: a tap on grey %s closed the card' % (tag, grey[0]))
                    elif [s[0] for s in c2['card']['spirits'] if s[5]] != lit:
                        fail('%s: a tap on grey %s changed the spirit' % (tag, grey[0]))
                other = [s[0] for s in sp if s[6] and not s[5]]
                if other:
                    click(pg, 'spirit %s' % other[0])
                    c3 = pg.evaluate('__som.cast().card')
                    if [s[0] for s in c3['spirits'] if s[5]] != [other[0]]:
                        fail('%s: a tap on %s chose %s' % (tag, other[0], [s[0] for s in c3['spirits'] if s[5]]))
                pg.screenshot(path=os.path.join(OUT, '%s_%dx%d_hero%d.png' % (st, w, h, k)))
                ys = sorted(set(s[2] for s in sp))
                counts = [sum(1 for s in sp if s[2] == y) for y in ys]
                if len(counts) > 1 and min(counts) < 2:
                    fail('%s: a spirit alone on a row: %s' % (tag, counts))
                print('ok %s: %d found %s, %d grey, per row %s' % (tag, len(sp) - len(grey), [s[0] for s in sp if s[6]], len(grey),
                                                                     counts), flush=True)
                err = pg.evaluate('__som.info().drawErr')
                if err:
                    fail('%s: draw error %s' % (tag, err))
            pg.evaluate("__som.set('sel', null)")
for e in srv.errors:
    fail('page error %s' % e)
print('failed', len(fails), flush=True)
