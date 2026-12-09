#!/usr/bin/env python3
"""SKILL and the stats card on the AYN Thor's lower screen (Dual 0.40 / Link 0.29). The user: "So on Ayn Thor bottom screen,
the magic levels in SKILL tab don't show and you can't scroll down. Same with stats pop-up", then, with a picture of the
Duo's SKILL: "Should be like this with two panels, just scrollable if it doesn't fit".
In the Dual's mode and the Link's, at the Thor's lower screen (826 x 720 CSS: a 257 x 224 page), the Duo's (640 x 480) and
the side panel (277 x 468), at four saves (the Upper Land's header is two lines at 257), and again with a door warning up
(a hero's status poked to a snowman), by real mouse moves at page pixels:
  SKILL
  1. the layout: the Duo's lower screen side by side as before (no scroll), the side panel one over the other (no
     scroll); the Thor side by side at the width the faces need whole (298 with three heroes), scrolling across, and
     down too where the pane is shorter than the windows at rows of 12;
  2. both windows inside the content, the faces as wide as on the Duo's lower screen (none narrowed);
  3. a drag left (and up) moves the view to its end: MAGIC's right and bottom edges then in the view; the drag opens
     nothing;
  4. the scroll's tap box inside the pane (never over the tabs or the header); a tap on PARTY's tab while scrolled
     opens PARTY, and SKILL opened again starts at its top left;
  5. the mouse's wheel scrolls it;
  the stats card, each hero
  6. two columns on every one of the three screens, all ten stats, the experience and the next level drawn, the
     level, the card inside the view (or scrolling, and wholly seen at its end after a drag);
  7. a tap on it closes it;
  8. no page errors, nothing painted as a drawing error.
Pictures (game art) to OUT under ..\\Renders.
    python3 tests/thorfit.py OUT [--page DIR] [--only dual|link]
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from page_live_server import Server  # noqa: E402

a = sys.argv[1:]
PAGE = a[a.index('--page') + 1] if '--page' in a else None
ONLY = a[a.index('--only') + 1] if '--only' in a else None
OUT = [x for i, x in enumerate(a) if not x.startswith('--') and (i == 0 or a[i - 1] not in ('--page', '--only'))]
OUT = OUT[0] if OUT else os.path.join(HERE, '..', '..', 'Renders', 'checks-0.40', 'thorfit')
os.makedirs(OUT, exist_ok=True)
OPTS = {'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on'}
STATES = ['15_Pure_Land_s1', '7_The_Upper_Land_s1', '13_Lofty_Mountain_pt_2_s3', '1_Potos_s1']
SIZES = [(826, 720), (640, 480), (277, 468)]
THOR, DUO, SIDE = SIZES
NAMES = ['Strength', 'Agility', 'Constitution', 'Intelligence', 'Wisdom', 'Attack', 'Hit %', 'Defense', 'Evade %', 'Magic Def']
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def fmt(n):
    return '{:,}'.format(n)


def geom(pg):
    return pg.evaluate("(function () { var r = document.getElementById('c').getBoundingClientRect(), i = __som.info();"
                       " return [r.left, r.top, r.width, r.height, i.W, i.H]; })()")


def at(pg, x, y):
    l, t, w, h, W_, H_ = geom(pg)
    return l + x * w / W_, t + y * h / H_


def click(pg, x, y):
    pg.mouse.click(*at(pg, x, y))


def drag(pg, x0, y0, dx, dy, steps=12):
    """A finger's drag from page px (x0, y0) by (dx, dy) page px."""
    wx, wy = at(pg, x0, y0)
    ex, ey = at(pg, x0 + dx, y0 + dy)
    pg.mouse.move(wx, wy); pg.mouse.down()
    for i in range(1, steps + 1):
        pg.mouse.move(wx + (ex - wx) * i / steps, wy + (ey - wy) * i / steps)
        pg.wait_for_timeout(16)
    pg.mouse.up()
    pg.wait_for_timeout(120)


def inside(b, v):
    return b[0] >= v[0] and b[1] >= v[1] and b[0] + b[2] <= v[0] + v[2] and b[1] + b[3] <= v[1] + v[3]


def tabbox(pg, name):
    for h in pg.evaluate('__som.hits()'):
        if h[4] == name:
            return h
    return None


def skill(pg, tag, w, h, face_duo):
    pg.evaluate("__som.set('sel', null); __som.set('tab', 'party')")
    pg.wait_for_timeout(120)
    pg.evaluate("__som.set('tab', 'skill')")
    pg.wait_for_timeout(250)
    s = pg.evaluate('__som.scroll()')
    k = s['skill']
    if not k:
        check(False, '%s: SKILL drawn' % tag); return None
    v = s['views'].get('skill')
    view, cw, ch = k['view'], k['cw'], k['ch']
    mx, my = max(0, cw - view[2]), max(0, ch - view[3])
    # 1. the layout
    if (w, h) == DUO:
        check(k['wide'] and cw == view[2] and ch == view[3] and not v, '%s: SKILL side by side, no scroll (%dx%d)' % (tag, cw, ch))
    elif (w, h) == SIDE:
        check(not k['wide'] and cw == view[2] and ch == view[3] and not v, '%s: SKILL one over the other, no scroll (%dx%d)' % (tag, cw, ch))
    else:
        check(k['wide'] and cw == k['need'] and cw > view[2] and v and v['max'] == [mx, my] and (my > 0) == (view[3] < ch),
              '%s: SKILL side by side at %d (need %d) in a %dx%d view, scrolling %s' % (tag, cw, k['need'], view[2], view[3], [mx, my]))
    # 2. both windows inside the content, at the screen's offset 0
    cont = [view[0], view[1], cw, ch]
    check(inside(k['weapons'], cont) and inside(k['magic'], cont) and k['at'] == [0, 0],
          '%s: WEAPON %s and MAGIC %s inside the content %s' % (tag, k['weapons'], k['magic'], cont))
    faces = {kk: f[2] for kk, f in (s['face'] or {}).items() if f}
    if face_duo is not None and faces:
        check(all(faces.get(kk) == face_duo.get(kk) for kk in faces), '%s: the faces as wide as on the Duo\'s screen %s (Duo %s)' % (tag, faces, face_duo))
    pg.screenshot(path=os.path.join(OUT, '%s_skill.png' % tag.replace(' ', '_')))
    if not v:
        return faces
    # 4. the scroll's tap box inside the pane
    sb = [hb for hb in pg.evaluate('__som.hits()') if hb[4] == 'skill scroll']
    check(len(sb) == 1 and inside(sb[0][:4], s['pane']), '%s: the scroll\'s tap box %s inside the pane %s' % (tag, sb[0][:4] if sb else None, s['pane']))
    # 3. a drag to the end
    drag(pg, view[0] + view[2] * 0.6, view[1] + view[3] * 0.6, -(mx + 20), -(my + 20))
    s2 = pg.evaluate('__som.scroll()'); k2 = s2['skill']
    viewb, mg = k2['view'], k2['magic']
    # its right and bottom edges in the view (its top too where the view is as high as it is)
    seen = mg[0] + mg[2] <= viewb[0] + viewb[2] and mg[1] + mg[3] <= viewb[1] + viewb[3] and (mg[1] >= viewb[1] or mg[3] > viewb[3] - 8)
    check(k2['at'] == [mx, my] and seen and s2['tab'] == 'skill' and pg.evaluate('__som.stats().sel') is None,
          '%s: a drag scrolls to %s: MAGIC %s, its right and bottom edges in the view %s; nothing opened' % (tag, k2['at'], mg, viewb))
    pg.screenshot(path=os.path.join(OUT, '%s_skill_scrolled.png' % tag.replace(' ', '_')))
    # 4. the tabs still answer, and SKILL comes back at its top left
    pt = tabbox(pg, 'PARTY')
    if pt:
        click(pg, pt[0] + pt[2] / 2, pt[1] + pt[3] / 2)
        pg.wait_for_timeout(200)
        check(pg.evaluate('__som.scroll().tab') == 'party', '%s: a tap on PARTY\'s tab while scrolled opens PARTY' % tag)
    sk = tabbox(pg, 'SKILL')
    if sk:
        click(pg, sk[0] + sk[2] / 2, sk[1] + sk[3] / 2)
        pg.wait_for_timeout(200)
        k3 = pg.evaluate('__som.scroll().skill')
        check(k3 and k3['at'] == [0, 0], '%s: SKILL again starts at its top left %s' % (tag, k3 and k3['at']))
    # 5. the wheel
    pg.mouse.move(*at(pg, view[0] + view[2] / 2, view[1] + view[3] / 2))
    pg.mouse.wheel(0, 120)
    pg.wait_for_timeout(150)
    k4 = pg.evaluate('__som.scroll().skill')
    check(k4 and (k4['at'][1] > 0 if my else k4['at'][0] > 0), '%s: the wheel scrolls it %s' % (tag, k4 and k4['at']))
    return faces


def stats(pg, tag, w, h, joined):
    pg.evaluate("__som.set('sel', null); __som.set('tab', 'party')")
    pg.wait_for_timeout(250)
    for k in range(3):
        if not (k < len(joined) and joined[k]):
            continue
        pg.evaluate("__som.set('sel', {kind: 'char', k: %d})" % k)
        pg.wait_for_timeout(250)
        c = pg.evaluate('__som.stats().card')
        if not c:
            check(False, '%s: hero %d: the stats card drawn' % (tag, k)); continue
        lines = c['lines']
        vals = c['values']
        shown = all(n in lines for n in NAMES) and all(str(x) in lines for x in vals['stats'])
        foot = fmt(vals['exp']) in lines and (vals['next'] is None or fmt(vals['next']) in lines)
        view = c['view']
        ok = shown and foot and c['two'] and (inside(c['box'], view) if not c['scroll'] else c['box'][3] > view[3] - 8)
        check(ok, '%s: hero %d: two columns, all ten stats, the experience (%d rows, foot %s), the card %s in the view %s%s' % (
            tag, k, c['rows'], 'beside' if c['footTwo'] else 'a row each', c['box'], view, ', scrolling' if c['scroll'] else ''))
        pg.screenshot(path=os.path.join(OUT, '%s_stats%d.png' % (tag.replace(' ', '_'), k)))
        if c['scroll']:
            drag(pg, view[0] + view[2] / 2, view[1] + view[3] - 10, 0, -(c['box'][3] + 20))
            c2 = pg.evaluate('__som.stats().card')
            check(c2 is not None and c2['box'][1] + c2['box'][3] <= view[1] + view[3],
                  '%s: hero %d: dragged, the card\'s foot %s in the view, still open' % (tag, k, c2 and c2['box']))
            pg.screenshot(path=os.path.join(OUT, '%s_stats%d_scrolled.png' % (tag.replace(' ', '_'), k)))
            c = c2 or c
        # 7. a tap closes it
        b = c['box']
        tx, ty = b[0] + b[2] / 2, max(view[1] + 4, min(b[1] + 20, view[1] + view[3] - 4))
        click(pg, tx, ty)
        pg.wait_for_timeout(200)
        check(pg.evaluate('__som.stats().card') is None, '%s: hero %d: a tap on the card closes it' % (tag, k))


def run(link):
    mode = 'link' if link else 'dual'
    print('--- the %s' % ('Link' if link else 'Dual'), flush=True)
    srv = Server(link=link, opts=OPTS, page=PAGE)
    with srv.browser(SIZES) as pages:
        for st in STATES:
            for warn in (False, True):
                srv.load_state(st)
                if warn:
                    with srv.lock:
                        b = 0xE000 + 0x200 * 1 + 0x190      # the girl a snowman: the door warning
                        v = srv.d.peek(b, 2)
                        srv.d.poke(b, v[0] | 0x20, v[1])
                time.sleep(1.5)
                face_duo = None
                for w, h, pg in sorted(pages, key=lambda p: (p[0], p[1]) != DUO):   # the Duo's lower screen first
                    tag = '%s %s%s %dx%d' % (mode, st, ' warn' if warn else '', w, h)
                    pg.evaluate("__som.set('overlay', null); __som.set('sel', null)")
                    pg.wait_for_timeout(300)
                    i = pg.evaluate('__som.info()')
                    joined = pg.evaluate('__som.S.chars ? __som.S.chars.map(function (c) { return c.joined; }) : []')
                    if not joined:
                        check(False, '%s: a party' % tag); continue
                    f = skill(pg, tag, w, h, face_duo)
                    if (w, h) == DUO:
                        face_duo = f
                    stats(pg, tag, w, h, joined)
                    pg.evaluate("__som.set('sel', null); __som.set('tab', 'party')")
                    i = pg.evaluate('__som.info()')
                    check(not i.get('drawErr'), '%s: nothing painted as a drawing error (%s)' % (tag, i.get('drawErr')))
        errs = list(srv.errors)
    srv.close()
    check(not errs, 'the %s: no page errors %s' % (mode, errs[:3]))


if ONLY != 'link':
    run(False)
if ONLY != 'dual':
    run(True)
print('THORFIT %s' % ('PASS' if not fails else 'FAIL: %d' % len(fails)))
sys.exit(1 if fails else 0)
