#!/usr/bin/env python3
"""Every tap box the page draws, measured as a finger meets it (Dual 0.30 / Link 0.23; the user: "Let's do another cleanup
pass. Check text for akward english, touch targets, and clarity of hints").
In the Dual's mode and the Link's, at the Duo's lower screen (640 x 480) and the side panel (277 x 468), at two saves, on
every screen with taps: PARTY, GEAR, SKILL, MAP (with LIVES HERE open, and a way's name open), the stats card, the AI card,
the story hint's two pages, SETTINGS, SAVE STATES (the Dual) and the start screen (the Link). For each box from
__som.hits(): its size, and the largest square inside it where it is the tap found (hits are searched from the last, so a
later box over it takes that part), in page px and in CSS px (dp on Android: the canvas's size on the screen over the
page's). A box that closes a card or backs a window (the whole pane) is listed but not judged.
  fail  a reachable square under MIN_DP (44 dp) on the Duo's lower screen; on the side panel (about 1.08 dp a page px,
        every 24-px button 26 dp) under SIDE_PX (22 page px, 24 dp: WCAG's least); a box with no reachable part at all,
        unless an open card's closer covers it (a tap closes the card first);
  note  under 48 dp (Android's touch target) on the lower screen.
The first survey (on the page as Link 0.22 had it): everything at least 48 dp on the lower screen but MAP's way bands
(16 px, 34 dp; 17 dp on the side panel), so EXIT_HIT went to 24 and the gear's tap to the header's height.
Writes OUT/targets.txt (the table) and pictures (game art) to OUT under ..\\Renders.
    python3 tests/targets.py OUT [--page DIR] [--only dual|link]
"""
import os, sys, time, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from page_live_server import Server  # noqa: E402

a = sys.argv[1:]
PAGE = a[a.index('--page') + 1] if '--page' in a else None
ONLY = a[a.index('--only') + 1] if '--only' in a else None
OUT = [x for i, x in enumerate(a) if not x.startswith('--') and (i == 0 or a[i - 1] not in ('--page', '--only'))]
OUT = OUT[0] if OUT else os.path.join(HERE, '..', '..', 'Renders', 'checks-0.30', 'targets')
os.makedirs(OUT, exist_ok=True)
OPTS = {'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on'}
STATES = ['1_Potos_s1', '7_The_Upper_Land_s3', '13_Lofty_Mountain_pt_2_s3']
MIN_DP, GOOD_DP, SIDE_PX = 44, 48, 22
# boxes that cover a pane or a window to close it or to catch stray taps: not targets themselves
BACKS = ('zoom', 'stats card', 'ai card', 'hint backdrop', 'hint window', 'lives card', 'name', 'version', 'tour backdrop')
fails, notes, table = [], [], []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def reach(hits, i, W, H):
    """The largest square (page px) inside box i where box i is the one found: no later box over it."""
    x, y, w, h = [int(round(v)) for v in hits[i][:4]]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return 0
    # a way's open name over its band hides the name as the band's own tap would: not counted against the band
    later = [b for b in hits[i + 1:] if not (b[4] == 'name' and hits[i][4].startswith('way '))]
    best, prev = 0, [0] * (x1 - x0 + 1)
    for py in range(y0, y1):
        cur = [0] * (x1 - x0 + 1)
        for px in range(x0, x1):
            cx, cy = px + 0.5, py + 0.5
            top = not any(b[0] <= cx < b[0] + b[2] and b[1] <= cy < b[1] + b[3] for b in later)
            if top:
                k = px - x0 + 1
                cur[k] = 1 + min(cur[k - 1], prev[k], prev[k - 1])
                best = max(best, cur[k])
        prev = cur
    return best


def scenes(link):
    s = [('party', "__som.set('tab', 'party')"), ('gear', "__som.set('tab', 'gear')"), ('skill', "__som.set('tab', 'skill')"),
         ('map 1x', "__som.set('tab', 'map'); __som.set('zoom', 1)"), ('map 1/2x', "__som.set('tab', 'map'); __som.set('zoom', 0.5)"),
         ('map 1/4x', "__som.set('tab', 'map'); __som.set('zoom', 0.25)"),
         ('lives', "__som.set('tab', 'map'); __som.set('zoom', 0.5); __som.set('lives', true)"),
         ('way name', "__som.set('tab', 'map'); __som.set('zoom', 0.5); var e = __som.exits(); if (e && e.bands.length) __som.set('exit', e.bands[0].key)"),
         ('stats', "__som.set('tab', 'party'); __som.set('sel', {kind: 'char', k: 0})"),
         ('ai', "__som.set('tab', 'party'); __som.set('sel', {kind: 'ai', k: 1})"),
         ('hint 1', "__som.set('tab', 'party'); __somHint.forget(); __somHint.open()"),
         ('hint 2', "__som.set('tab', 'party'); __somHint.forget(); __somHint.reveal(); __somHint.open()"),
         ('settings', "__som.set('overlay', 'settings')"),
         # the game screen's tour (Link 0.24 / Dual 0.31): its first step, and the AI step (a card beside a small frame)
         ('run tour', '__som.runTourGo(0)'),
         ('run tour ai', "var s = __som.runTour().steps.map(function (x) { return x[0]; }); __som.runTourGo(Math.max(0, s.indexOf('AI')))")]
    # the start screen without its tour, then the tour (0.23) at its first step and at a framed one
    s += [('start', "__som.tourGo(-1); __som.set('screen', 'start')"), ('tour', "__som.set('screen', 'start'); __som.tourGo(0)"),
          ('tour 4', "__som.set('screen', 'start'); __som.tourGo(3)")] if link else [('states', '__somStates.open()')]
    return s


RESET = ("__som.set('screen', 'run'); __som.set('overlay', null); __som.set('sel', null); __som.set('lives', false);"
         " __som.set('exit', null)" + "; if (__som.tourGo) __som.tourGo(-1); if (__som.runTourGo) __som.runTourGo(-1)")


def run(link):
    mode = 'link' if link else 'dual'
    print('--- the %s' % ('Link' if link else 'Dual'), flush=True)
    srv = Server(link=link, opts=OPTS, page=PAGE)
    with srv.browser([(640, 480), (277, 468)]) as pages:
        for st in STATES:
            srv.load_state(st)
            time.sleep(1.5)
            for w, h, pg in pages:
                side = (w, h) != (640, 480)
                for name, js in scenes(link):
                    pg.evaluate(RESET)
                    pg.wait_for_timeout(150)
                    pg.evaluate(js)
                    pg.wait_for_timeout(900 if name.startswith(('map', 'lives', 'way')) else 350)
                    if name == 'way name':                    # the name opens once the band was drawn: again, now
                        pg.evaluate(js)
                        pg.wait_for_timeout(250)
                    if name == 'states' and not pg.evaluate('__somStates.state().on'):
                        print('note %s %s %dx%d: no SAVE STATES in this bridge' % (mode, st, w, h), flush=True)
                        continue
                    g = pg.evaluate("(function () { var r = document.getElementById('c').getBoundingClientRect(), i = __som.info();"
                                    " return [r.width, r.height, i.W, i.H, i.drawErr]; })()")
                    dp = g[0] / g[2]
                    hits = pg.evaluate('__som.hits()')
                    tag = '%s %s %dx%d %s' % (mode, st, w, h, name)
                    check(not g[4], '%s: drawn without an error %s' % (tag, g[4] or ''))
                    pg.screenshot(path=os.path.join(OUT, ('%s_%s_%dx%d_%s.png' % (mode, st, w, h, name)).replace(' ', '-')))
                    for i, b in enumerate(hits):
                        lab = b[4]
                        sq = reach(hits, i, g[2], g[3])
                        row = {'scene': tag, 'label': lab, 'box': [round(v, 1) for v in b[:4]], 'reach_px': sq,
                               'reach_dp': round(sq * dp, 1), 'w_dp': round(b[2] * dp, 1), 'h_dp': round(b[3] * dp, 1), 'dp_per_px': round(dp, 3)}
                        table.append(row)
                        if lab in BACKS:
                            continue
                        under = any(c[4] in BACKS and c[0] <= b[0] and c[1] <= b[1] and b[0] + b[2] <= c[0] + c[2] and
                                    b[1] + b[3] <= c[1] + c[3] for c in hits[i + 1:])
                        if sq == 0 and under:                   # under an open card, which a tap closes first
                            row['under'] = True
                            continue
                        if sq == 0:
                            check(False, '%s: %s %s has no part a tap reaches' % (tag, lab, row['box']))
                        elif (not side and sq * dp < MIN_DP) or (side and sq < SIDE_PX):
                            check(False, '%s: %s %s: %d px reachable square, %.0f dp (under %s)' % (
                                tag, lab, row['box'], sq, sq * dp, '%d px' % SIDE_PX if side else '%d dp' % MIN_DP))
                        elif not side and sq * dp < GOOD_DP:
                            notes.append('%s: %s %s: %d px, %.0f dp' % (tag, lab, row['box'], sq, sq * dp))
        errs = list(srv.errors)
    srv.close()
    check(not errs, 'the %s: no page errors %s' % (mode, errs[:3]))


if ONLY != 'link':
    run(False)
if ONLY != 'dual':
    run(True)
with open(os.path.join(OUT, 'targets.json'), 'w') as f:
    json.dump(table, f, indent=0)
with open(os.path.join(OUT, 'targets.txt'), 'w') as f:
    last = None
    for r in table:
        if r['scene'] != last:
            f.write('\n%s  (%.2f dp a page px)\n' % (r['scene'], r['dp_per_px']))
            last = r['scene']
        f.write('  %-18s box %-26s %3dx%-3d dp  reach %3d px = %3.0f dp%s\n' % (
            r['label'], r['box'], r['w_dp'], r['h_dp'], r['reach_px'], r['reach_dp'],
            '  (back)' if r['label'] in BACKS else '  (under the card)' if r.get('under') else ''))
print('notes (%d):' % len(notes))
for n in notes:
    print('  ' + n)
print('TARGETS %s' % ('PASS' if not fails else 'FAIL: %d' % len(fails)))
sys.exit(1 if fails else 0)
