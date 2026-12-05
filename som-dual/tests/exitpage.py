#!/usr/bin/env python3
"""MAP's place names only on a tap (Dual 0.24 / Link 0.20). The user: "hide location name on the mini map unless
transition area is tapped".
At the Duo's lower screen (640 x 480) and the side panel (277 x 468), at states with ways to other places:
  1. MAP opened: no place name drawn, at 1/4x, 1/2x and 1x; each way to another place has a tap box at least 16 px a
     side where the pane doesn't cut it.
  2. A tap as a finger makes it (the mouse at the middle of a band's box, where that band is the tap there): its name
     shows, inside the screen; the zoom doesn't change.
  3. The same band again: hidden. Another band while one shows: only the other's.
  4. A tap on the name: hidden, the zoom as it was.
  5. At 1/4x and 1x: a tap on a band shows its name too.
  6. A tap off every band: the zoom changes as before, and no name.
  7. A drag that starts on a band moves the map and opens nothing.
  8. Another map: the open name goes.
Pictures (game art) to OUT under ..\\Renders. --java (Dec 4; implies --link): the page's reads through the Link app's own
RetroArch.java from the stand-in RetroArch.
    python3 tests/exitpage.py [OUT] [--link | --java]
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from page_live_server import Server  # noqa: E402

JAVA = '--java' in sys.argv
LINK = '--link' in sys.argv or JAVA
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
OUT = ARGS[0] if ARGS else os.path.join(HERE, '..', '..', 'Renders', 'checks-0.24', 'exitpage' + ('-link' if LINK else ''))
os.makedirs(OUT, exist_ok=True)
OPTS = {'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on'}
STATES = ['op_potos_10-3', '1_Potos_s1', '7_The_Upper_Land_s3', '8_Matango_s1', '9_Ice_Country_s1', '10_Kakkra_Desert_s1',
          '11_Empire_s1', '3_Haunted_Forest_s3', '15_Pure_Land_s1']
ZOOMS = [1, 0.5, 0.25]
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def geom(pg):
    return pg.evaluate("(function () { var r = document.getElementById('c').getBoundingClientRect(), i = __som.info();"
                       " return [r.left, r.top, r.width, r.height, i.W, i.H]; })()")


def to_win(pg, x, y):
    l, t, w, h, W, H = geom(pg)
    return l + x * w / W, t + y * h / H


def click(pg, x, y):
    """A finger at page pixel (x, y): the mouse there, down and up."""
    pg.mouse.click(*to_win(pg, x, y))
    pg.wait_for_timeout(150)


def ex(pg):
    return pg.evaluate('__som.exits()')


def mid(r):
    return r[0] + r[2] / 2.0, r[1] + r[3] / 2.0


def at(pg, x, y):
    return pg.evaluate('__som.hitAt(%r, %r)' % (x, y))


def tappable(pg):
    e = ex(pg) or {'bands': []}
    return [b for b in e['bands'] if at(pg, *mid(b['r'])) == b['key']]


def zoom(pg, z):
    pg.evaluate("__som.set('zoom', %r)" % z)
    pg.wait_for_timeout(200)


srv = Server(link=LINK, java=JAVA, opts=OPTS)
mode = 'java' if JAVA else 'link' if LINK else 'dual'
seen_bands = 0
with srv.browser([(640, 480), (277, 468)]) as pages:
    left_open = {}                            # per page: the map a name was left open on
    for st in STATES:
        _, mp = srv.load_state(st)
        for w, h, pg in pages:
            tag = '%s %s %dx%d' % (mode, st, w, h)
            pg.evaluate("__som.set('overlay', null); __som.set('sel', null); __som.set('lives', false); __som.set('tab', 'map')")
            pg.wait_for_timeout(1500)
            # Link 0.28 / Dual 0.37: a state loaded without telling the page, onto another map with the game held (here
            # 1_Potos_s1 after the opening), looks like a door's first sign, and the page draws its last picture up to
            # 1.5 s (`doorPhase`), so the bands and the name as last drawn are the last map's. Wait for that to end, for the
            # quiet screen after it (the game held), and in the Link for "Reading the map" (RetroArch's 0.7 s), which draws
            # no bands: until MAP itself has been drawn again (`drawn().mapAt`), on this map.
            for _ in range(40):
                if not pg.evaluate('(function () { var i = __som.info(); return !!(i.door || i.doorDrawn || i.quiet)'
                                   ' || Date.now() - __som.drawn().mapAt > 250; })()'):
                    break
                pg.wait_for_timeout(150)
            e = ex(pg)
            for _ in range(20):                   # the Link's first map waits for the ROM and RetroArch's pace
                if e is not None:
                    break
                pg.wait_for_timeout(250)
                e = ex(pg)
            if e is None:
                check(False, '%s: MAP drawn' % tag)
                continue
            # 8. the name left open on the last map is gone here
            if left_open.get(w) is not None and left_open[w] != e['map']:
                # __som.exits() gives the map as it is now but the bands and the name as last drawn: where the map changed
                # after that frame (the Link's RetroArch pace; Dual 0.32 / Link 0.25's run, map 131 to 259), the name of the
                # last map still shows. Judge the next frame, drawn on this map.
                if e['open'] is not None or e['name'] is not None:
                    pg.wait_for_timeout(400)
                    e = ex(pg) or e
                check(e['open'] is None and e['name'] is None, '%s: the name open on map %d is gone on map %d' % (tag, left_open[w], e['map']))
            left_open[w] = None
            pg.evaluate("__som.set('exit', null)")
            # 1. no name at any zoom; the tap boxes' size
            for z in (0.25, 0.5, 1):
                zoom(pg, z)
                e = ex(pg)
                check(e['name'] is None and e['open'] is None, '%s at %sx: no place name drawn' % (tag, z))
                l, t, cw, chh, W, H = geom(pg)
                small = [b['r'] for b in e['bands'] if (b['r'][2] < 16 and 0 < b['r'][0] and b['r'][0] + b['r'][2] < W)]
                check(not small, '%s at %sx: every band\'s tap box at least 16 px across (%d bands; small: %s)' % (tag, z, len(e['bands']), small[:3]))
            zoom(pg, 0.5)
            bands = tappable(pg)
            if not bands:
                print('note %s: no way to another place to tap at 1/2x (%d bands)' % (tag, len(ex(pg)['bands'])), flush=True)
                continue
            seen_bands += len(bands)
            b = bands[0]
            # 2. a tap shows its name
            click(pg, *mid(b['r']))
            e = ex(pg)
            nm = e['name']
            W, H = geom(pg)[4:]
            check(nm is not None and nm['key'] == b['key'] and e['z'] == 0.5,
                  '%s: a tap on the way to %s shows its name, the zoom kept (%s)' % (tag, b['s'], nm and nm['r']))
            if nm:
                r = nm['r']
                check(r[0] >= 0 and r[1] >= 0 and r[0] + r[2] <= W and r[1] + r[3] <= H, '%s: the name inside the screen %s' % (tag, r))
                pg.screenshot(path=os.path.join(OUT, '%s_%dx%d_open.png' % (st, w, h)))
            # 3. again: hidden; another band: only it
            click(pg, *mid(b['r']))
            e = ex(pg)
            check(e['name'] is None and e['open'] is None and e['z'] == 0.5, '%s: a second tap on it hides it' % tag)
            if len(bands) > 1:
                b2 = bands[1]
                click(pg, *mid(b['r']))
                bb = [x for x in tappable(pg) if x['key'] == b2['key']]
                if bb:
                    click(pg, *mid(bb[0]['r']))
                    e = ex(pg)
                    check(e['name'] is not None and e['name']['key'] == b2['key'], '%s: a tap on another way (%s) shows only its name' % (tag, b2['s']))
                pg.evaluate("__som.set('exit', null)")
                pg.wait_for_timeout(150)
            # 4. a tap on the name hides it
            click(pg, *mid(b['r']))
            e = ex(pg)
            if e['name']:
                nx, ny = mid(e['name']['r'])
                if at(pg, nx, ny) == 'name':
                    click(pg, nx, ny)
                    e = ex(pg)
                    check(e['name'] is None and e['z'] == 0.5, '%s: a tap on the name hides it, the zoom kept' % tag)
                else:
                    print('note %s: the name\'s middle is under %s' % (tag, at(pg, nx, ny)), flush=True)
            pg.evaluate("__som.set('exit', null)")
            # 5. at 1/4x and 1x
            for z in (0.25, 1):
                zoom(pg, z)
                bz = tappable(pg)
                if not bz:
                    print('note %s at %sx: no band to tap on the screen' % (tag, z), flush=True)
                    continue
                click(pg, *mid(bz[0]['r']))
                e = ex(pg)
                check(e['name'] is not None and e['name']['key'] == bz[0]['key'] and e['z'] == z,
                      '%s at %sx: a tap on the way to %s shows its name' % (tag, z, bz[0]['s']))
                if e['name']:
                    pg.screenshot(path=os.path.join(OUT, '%s_%dx%d_z%s.png' % (st, w, h, z)))
                pg.evaluate("__som.set('exit', null)")
            # 6. a tap off every band changes the zoom
            zoom(pg, 0.5)
            spot = None
            for yy in range(int(H * 0.3), int(H * 0.8), 9):
                for xx in range(8, int(W) - 8, 11):
                    if at(pg, xx, yy) == 'zoom':
                        spot = (xx, yy)
                        break
                if spot:
                    break
            if spot:
                click(pg, *spot)
                e = ex(pg)
                check(e['z'] == ZOOMS[(ZOOMS.index(0.5) + 1) % 3] and e['name'] is None, '%s: a tap off the bands changes the zoom (%s), no name' % (tag, e['z']))
            else:
                check(False, '%s: a spot on MAP off the bands' % tag)
            # 7. a drag from a band moves the map, opens nothing (where the map is bigger than the pane: a drag from off the
            #    bands says whether it can move at all)
            def drag_from(x, y, key):
                before = [b3['r'] for b3 in ex(pg)['bands'] if b3['key'] == key]
                wx, wy = to_win(pg, x, y)
                pg.mouse.move(wx, wy)
                pg.mouse.down()
                for i in range(1, 9):
                    pg.mouse.move(wx + 5 * i, wy + 3 * i)
                    pg.wait_for_timeout(20)
                pg.mouse.up()
                pg.wait_for_timeout(200)
                after = [b3['r'] for b3 in ex(pg)['bands'] if b3['key'] == key]
                return before[:1] != after[:1]
            zoom(pg, 1)
            bd = tappable(pg) or (zoom(pg, 0.5) or tappable(pg))
            if bd:
                moved = drag_from(*(mid(bd[0]['r']) + (bd[0]['key'],)))
                e = ex(pg)
                check(e['name'] is None and e['open'] is None, '%s: a drag from a band opens nothing' % tag)
                if not moved:
                    spot = None
                    for yy in range(int(H * 0.3), int(H * 0.8), 9):
                        for xx in range(8, int(W) - 50, 11):
                            if at(pg, xx, yy) == 'zoom':
                                spot = (xx, yy)
                                break
                        if spot:
                            break
                    if spot and not drag_from(spot[0], spot[1], bd[0]['key']):
                        print('note %s: the map fits the pane at %sx, no drag moves it' % (tag, ex(pg)['z']), flush=True)
                        moved = None
                if moved is not None:
                    check(moved, '%s: a drag from a band moves the map' % tag)
            # 8, set up: leave a name open for the next state
            bo = tappable(pg)
            if bo:
                click(pg, *mid(bo[0]['r']))
                e = ex(pg)
                if e['open']:
                    left_open[w] = e['map']
    for w, h, pg in pages:
        d = pg.evaluate('__som.info().drawErr')
        check(not d, '%s %dx%d: no drawing error (%s)' % (mode, w, h, d))
errs = srv.close()
check(seen_bands > 0, '%s: ways to other places found to tap (%d)' % (mode, seen_bands))
check(not errs, '%s: no page errors %s' % (mode, errs[:3]))
print('%d failed' % len(fails))
sys.exit(1 if fails else 0)
