#!/usr/bin/env python3
"""SKILL and the stats card on the AYN Thor's lower screen (Dual 0.40 / Link 0.29). The user: "So on Ayn Thor bottom screen,
the magic levels in SKILL tab don't show and you can't scroll down. Same with stats pop-up", then, with a picture of the
Duo's SKILL: "Should be like this with two panels, just scrollable if it doesn't fit". Since Dual 0.41 / Link 0.30 each
SKILL window lists every weapon kind (or spirit) with each hero's level, a bar and the % to the next ("it pops up all of
them with little progress bars kinda of like deathblows in Xenogeras"), and where both don't fit, WEAPON and MAGIC are
tabs over one window ("Maybe instead of vertical scroll we do tabs on the top like Xenogears does for some of its bigger
tabs. As long as one card fits completely on a thor screen with the upper tabs that switch between WEAPON or MAGIC").
In the Dual's mode and the Link's, at the Thor's lower screen (826 x 720 CSS: a 257 x 224 page), the Duo's (640 x 480),
the side panel (277 x 468) and a wide screen (1050 x 480: a page 490 wide), at four saves (the Upper Land's header is two
lines at 257), and again with a door warning up (a hero's status poked to a snowman), by real mouse moves at page pixels:
  SKILL
  1. the layout: WEAPON and MAGIC tabs over one window on every screen ("So SKILL would get WEAPON AND MAGIC tab on top
     and you select with one"); never wider than the pane; no scroll (the window whole in the view) but with the door
     warning, which may scroll down; the % beside a bar in every window;
  2. each window drawn inside the content, the faces as wide as on the Duo's lower screen (none narrowed), the first
     row 3 px or more under its faces (Dual 0.41: "Text needs moved dwn 3 pixels from face sprite"); every weapon kind
     (or spirit) by name, a cell for each hero who has it, each cell's level and % the game's memory's (the hero's
     record +$1C0/+$1D0, +$1C4/+$1D8), its bar that % full (full at level 8), 10 long or more and inside the window;
  3. the tabs by real taps: MAGIC's shows MAGIC, WEAPON's WEAPON, each tab's box above the view, the two across the
     window's width ("Weapon and magic tab should stretch the whole width"); a tap on the window changes nothing;
  4. where it scrolls: a drag up moves the view to its end, the window's foot then in the view, the tab kept; the
     scroll's tap box inside the pane under the tabs; a tap on PARTY's tab while scrolled opens PARTY, and SKILL opened
     again starts at its top; the mouse's wheel scrolls it;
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
OUT = OUT[0] if OUT else os.path.join(HERE, '..', '..', 'Renders', 'checks-0.41', 'thorfit')
os.makedirs(OUT, exist_ok=True)
OPTS = {'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on'}
STATES = ['15_Pure_Land_s1', '7_The_Upper_Land_s1', '13_Lofty_Mountain_pt_2_s3', '1_Potos_s1']
SIZES = [(826, 720), (640, 480), (277, 468), (1050, 480)]
THOR, DUO, SIDE, WIDE = SIZES
NAMES = ['Strength', 'Agility', 'Constitution', 'Intelligence', 'Wisdom', 'Attack', 'Hit %', 'Defense', 'Evade %', 'Magic Def']
WEAPONS = ['Gloves', 'Sword', 'Axe', 'Spear', 'Whip', 'Arrow', 'Boomerang', 'Javelin']
SPIRITS = ['Gnome', 'Undine', 'Salamando', 'Sylphid', 'Luna', 'Dryad', 'Shade', 'Lumina']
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


def window(pg, tag, which, k, s):
    """2. A window as drawn: inside the content, its rows against memory, its bars, its first row under its faces."""
    c = k['wins'].get(which)
    if not c:
        check(False, '%s: %s drawn (%s)' % (tag, which.upper(), sorted(k['wins']))); return
    view = k['view']
    cont = [view[0], view[1], k['cw'], k['ch']]
    box0 = [c['box'][0] + k['at'][0], c['box'][1] + k['at'][1], c['box'][2], c['box'][3]]
    check(inside(box0, cont), '%s: %s %s inside the content %s' % (tag, which.upper(), box0, cont))
    mag = which == 'magic'
    faces = s['face'] or {}
    own = (1, 2) if mag else (0, 1, 2)          # its own heroes' faces
    joined = pg.evaluate('__som.S.chars.map(function (c) { return !!c.joined; })')
    gaps = {kk: c['rowTop'] - (f[1] + f[3]) for kk, f in faces.items() if f and int(kk) in own}
    if gaps:
        check(min(gaps.values()) >= 3, '%s: %s\'s first row 3 px or more under its faces %s' % (tag, which.upper(), gaps))
    else:
        # no face to measure: only where none of its heroes has joined (MAGIC before the girl: their names in grey)
        check(not any(joined[kk] for kk in own), '%s: %s has no faces, and none of its heroes has joined %s' % (
            tag, which.upper(), [joined[kk] for kk in own]))
    names = SPIRITS if mag else WEAPONS
    had = pg.evaluate('[0,1,2,3,4,5,6,7].map(function (s) { return !!__som.S.spirit(s); })') if mag else [True] * 8
    want = sum(1 for r in range(8) if had[r] for kk in ([1, 2] if mag else [0, 1, 2])
               if kk < len(joined) and joined[kk] and not (mag and ((kk == 1 and r == 6) or (kk == 2 and r == 7))))
    bad, n = [], 0
    for row in c['rows']:
        r = row['id']                           # its own number: the Dual lists the closest level first since 0.53 (layoutpage.py)
        for cell in row['cells']:
            n += 1
            b0 = 0xE000 + 0x200 * cell['k']
            lb = pg.evaluate('__som.peek(%d, 1)[0]' % (b0 + (0x1C4 if mag else 0x1C0) + (r >> 1)))
            lv = lb & 15 if r & 1 else lb >> 4
            e = pg.evaluate('__som.peek(%d, 1)[0]' % (b0 + (0x1D8 if mag else 0x1D0) + r))
            frac = 1 if lv >= 8 else e / 100
            if cell['lv'] != lv or cell['exp'] != e or abs(cell['frac'] - frac) > 1e-9:
                bad.append('%s hero %d: %s/%s%% drawn, %s/%s%% in memory' % (row['name'], cell['k'], cell['lv'], cell['exp'], lv, e))
            if not inside(cell['bar'], c['box']) or cell['bar'][2] < 10:
                bad.append('%s hero %d: bar %s in the window %s' % (row['name'], cell['k'], cell['bar'], c['box']))
    check([names[r['id']] for r in c['rows']] == [r['name'] for r in c['rows']] and sorted(r['id'] for r in c['rows']) == list(range(8)) and n == want and not bad and c['pct'],
          '%s: %s: the 8 rows, %d cells (want %d), each level and %% the record\'s, each bar inside, the %% beside (%s) %s' % (
              tag, which.upper(), n, want, c['pct'], bad[:3]))


def skill(pg, tag, w, h, face_duo, warn):
    pg.evaluate("__som.set('sel', null); __som.set('skillTab', 'weapons'); __som.set('tab', 'party')")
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
    # 1. the layout: the tabs over one window, never wider than the pane, no scroll but under the door warning
    scroll_ok = mx == 0 and ((my > 0) == bool(v)) and (not v or v['max'] == [0, my]) and (warn or my == 0)
    check(sorted(k['tabs'] or {}) == ['magic', 'weapons'] and cw == view[2] and scroll_ok,
          '%s: SKILL\'s tabs over one window in a %dx%d view, content %dx%d, rows %d, scrolling down %d' % (
              tag, view[2], view[3], cw, ch, k['rowH'], my))
    faces = {kk: f[2] for kk, f in (s['face'] or {}).items() if f}
    if face_duo is not None and faces:
        check(all(faces.get(kk) == face_duo.get(kk) for kk in faces), '%s: the faces as wide as on the Duo\'s screen %s (Duo %s)' % (tag, faces, face_duo))
    pg.screenshot(path=os.path.join(OUT, '%s_skill.png' % tag.replace(' ', '_')))
    # 3. the tabs by real taps: each tab's box above the view
    tabs = k['tabs']
    wb0 = k['wins'].get('weapons', {}).get('box', [0, 0, 0, 0])
    across = tabs['weapons'][0] == wb0[0] and tabs['magic'][0] + tabs['magic'][2] == wb0[0] + wb0[2] and \
        abs(tabs['weapons'][2] - tabs['magic'][2]) <= 1 and tabs['magic'][0] - (tabs['weapons'][0] + tabs['weapons'][2]) <= 2
    check(k['tab'] == 'weapons' and sorted(k['wins']) == ['weapons'] and across and all(
        t[1] + t[3] <= view[1] + 6 and t[1] >= s['pane'][1] for t in tabs.values()),
        '%s: WEAPON\'s tab lit, its window alone; the tabs %s across the window %s, above the view at %d' % (tag, tabs, wb0, view[1]))
    window(pg, tag, 'weapons', k, s)
    for which in ('magic', 'weapons'):
        t = tabs[which]
        click(pg, t[0] + t[2] / 2, t[1] + (t[3] - 6) / 2)
        pg.wait_for_timeout(250)
        s1 = pg.evaluate('__som.scroll()'); k1 = s1['skill']
        check(k1 and k1['tab'] == which and sorted(k1['wins']) == [which] and s1['tab'] == 'skill',
              '%s: a tap on %s\'s tab shows %s (%s)' % (tag, which.upper(), which.upper(), k1 and k1['tab']))
        if which == 'magic' and k1:
            window(pg, tag, 'magic', k1, s1)
            pg.screenshot(path=os.path.join(OUT, '%s_skill_magic.png' % tag.replace(' ', '_')))
    # a tap on the window changes nothing
    wb = pg.evaluate('__som.scroll().skill.wins.weapons.box')
    click(pg, wb[0] + wb[2] / 2, max(view[1] + 4, min(wb[1] + wb[3] / 2, view[1] + view[3] - 4)))
    pg.wait_for_timeout(200)
    s1 = pg.evaluate('__som.scroll()')
    check(s1['sel'] is None and s1['skill']['tab'] == 'weapons' and s1['skill']['at'] == k['at'],
          '%s: a tap on the window changes nothing (%s, %s)' % (tag, s1['sel'], s1['skill']['tab']))
    if not v:
        check(not [hb for hb in pg.evaluate('__som.hits()') if hb[4] == 'skill scroll'], '%s: no scroll box' % tag)
        return faces
    # 4. the scroll's tap box inside the pane under the tabs
    sb = [hb for hb in pg.evaluate('__som.hits()') if hb[4] == 'skill scroll']
    check(len(sb) == 1 and inside(sb[0][:4], view), '%s: the scroll\'s tap box %s inside the view %s' % (tag, sb[0][:4] if sb else None, view))
    # drags to the end, each kept inside the view (a finger's strokes)
    for _ in range(6):
        at0 = pg.evaluate('__som.scroll().skill.at')
        if at0 == [mx, my]:
            break
        drag(pg, view[0] + view[2] * 0.6, view[1] + view[3] - 6, 0, -(view[3] - 12))
    s2 = pg.evaluate('__som.scroll()'); k2 = s2['skill']
    mg = k2['wins']['weapons']['box']
    check(k2['at'] == [mx, my] and mg[1] + mg[3] <= view[1] + view[3] and k2['tab'] == 'weapons' and s2['tab'] == 'skill'
          and s2['sel'] is None, '%s: a drag scrolls to %s: WEAPON %s, its foot in the view %s; nothing opened' % (tag, k2['at'], mg, view))
    pg.screenshot(path=os.path.join(OUT, '%s_skill_scrolled.png' % tag.replace(' ', '_')))
    # the tabs still answer, and SKILL comes back at its top left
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
    check(k4 and k4['at'][1] > 0, '%s: the wheel scrolls it %s' % (tag, k4 and k4['at']))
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
                    f = skill(pg, tag, w, h, face_duo, warn)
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
