#!/usr/bin/env python3
"""The story hint (som-link/page/hint.js, hints.js, ways.js) on the page, against the Dual's own core, at each save point.
For OhNoMelon's 34 points in story order (tools/re/story_steps.py's list; the states of tests/make_states.py):
  - the page's step and what it goes for now are the ones hints.js gives for the game's own flags (worked out here from
    $CF00 by tools/re/hint_steps.py);
  - its way leads from the map to one of the step's, nothing on it shut, and each of its moves is one the ROM has
    (tools/re/hintroute.py: a door, a person or an event that takes the party there, a cannon's flight, a landing of Flammie's
    from a place outside; or the way back out of a small room, which the game's own memory names);
  - the pop-up says it whole: the place, whether you're there, the line with nothing cut, the way on;
  - the header's place name opens the hint at its first page (where, and whether you're there; SHOW THE HINT, OK), and
    SHOW THE HINT its second (what to do, how far; HIDE THE HINT, SHOW ON MAP, OK);
  - since Dual 0.16 / Link 0.12 both toggle, pressed as a finger does (`toggles`): HIDE THE HINT goes back to the first
    page and takes the way off MAP; SHOW ON MAP opens MAP with the way on, then reads HIDE FROM MAP and turns it off;
  - with SHOW ON MAP on, MAP has an arrow wherever there's something to walk to, at a square of the door it names, a square
    that leads back, the person or the switch (in reach of the leader: hint.js flood, tests/hint_table.js);
  - nothing is thrown.
Then the opening, before the folder's first save (tests/make_opening_states.py: steps 1-5): the same, and on the step's own
map the arrow's people are exactly the ones whose event moves the story on now (hint.js raises): the elder at flag 10 = 3,
not the old man on the south path, who moves it only at A. Since 0.7 also two states between later saves (bt_*): the
library's person at flag 17 = 6 (step 19), the room past Matango's cave at 24 = 6 (step 38). (15 and 26 before Dual 0.67 / Link 0.41.)
Pictures (game art: keep OUTDIR under ..\\Renders) at the Duo's lower screen (640 x 480) and a wide one (1280 x 720).
    python3 tests/hint_live.py OUTDIR [--link] [--part I/N] [STATE ...]
--link: the page as the Link runs it (its reads of the map come a moment later). --part: one of N shares of the states.
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools', 're'))
import page_live_server as pls  # noqa: E402
import hintroute as HR  # noqa: E402
import hint_steps as HS  # noqa: E402
from story_order import ORDER  # noqa: E402

LINK = '--link' in sys.argv
PART = sys.argv[sys.argv.index('--part') + 1] if '--part' in sys.argv else '0/1'
args = [a for i, a in enumerate(sys.argv[1:]) if not a.startswith('--') and sys.argv[i] != '--part']
OUT = args[0]
os.makedirs(OUT, exist_ok=True)
# the opening's states, and on the step's own map the people (tiles) the arrow may point at: None where the step is elsewhere
OPENING = [
    ('op_river_10-0', 'the river room, before the sword', [(31, 59)]),
    ('op_way_10-3', 'the way into Potos, with the sword', None),
    ('op_potos_10-3', 'Potos with the sword: the elder outside his house', [(36, 19)]),
    ('op_pit_10-6', 'the pit under Potos', [(13, 14)]),
    ('op_potos_10-9', 'Potos after the pit', None),
    ('op_potos_10-A', "Potos after the elder's talk: the old man on the south path", [(33, 37)]),
    ('bt_library_17-6', "Elinee's castle's library after its boss: the one to talk to", [(8, 23)]),
    ('bt_flammie_24-6', 'the cave past Matango after its boss: the room where the story goes on', [(30, 34), (30, 34)]),
]
STATES = args[1:] or [s for s, _ in ORDER] + [s for s, _, _ in OPENING]
STATES = STATES[int(PART.split('/')[0])::int(PART.split('/')[1])]
NOTE = dict(ORDER)
NOTE.update({s: n for s, n, _ in OPENING})
WHO = {s: p for s, _, p in OPENING}
LANDS = {HR.landing_map(n) for n in range(256)}


def moves_wrong(hs):
    """The moves of the way that the ROM doesn't have: [(from, to, how)]."""
    path, kinds, out = hs['path'], hs['kinds'], []
    if len(path) != len(kinds) + (0 if hs['sky'] else 1):
        return [('length', len(path), len(kinds))]
    for i, k in enumerate(kinds):
        a, b = (None if hs['sky'] and not i else path[i - 1 if hs['sky'] else i]), path[i if hs['sky'] else i + 1]
        if k == 'fly':                       # from the sky, or from a place Flammie comes to
            ok = (b in LANDS or b == 255) and (a is None or HR.outside(a) or any(HR.outside(m) for m in HR.G[a]))
        elif k == 'cannon':
            ok = any(b in HR.ev_flights(e) for e in [x for _, x in HR.triggers(a) if x < 0x800] + [r['ev'] for r in HR.records(a) if r['ev'] < 0x800])
        else:                                # a door; or a room the party is only taken through; or the way back
            ok = a == b or b in HR.G[a] or any(b in HR.ev_dests(HR.entry(m)) for m in HR.G[a] if HR.entry(m)) or (i == 0 and b == hs['back'][0] & 0x1FF)
        if not ok:
            out.append((a, b, k))
    return out


def aim_right(d, hs):
    """What the arrow points at: a square of the door it goes by, a square that leads back, a person or a switch."""
    x, y = hs['aim']['x'], hs['aim']['y']
    tx, ty = int(x) >> 4, int(y) >> 4
    if hs['link']:
        return 'a post or a rope' if (hs['link']['x'], hs['link']['y']) == (tx, ty) else None
    for w in (hs['ways'] if hs['here'] else hs['off']) or []:
        if 'cell' in w or 'back' in w:
            for n in (0, 1):
                v = d.peek(0x10000 + d.u16(0xC8 + 2 * n) + ty * 128 + tx, 1)[0]
                if v == w.get('cell'):
                    return 'cell %02X' % v
                if 'back' in w and d.peek(0x1B801 + 0x400 * n + 4 * v, 1)[0] & 16:
                    return 'the way back'
        elif abs(w['x'] - tx) + abs(w['y'] - ty) <= (8 if 'rec' in w else 0):
            return 'the person' if 'rec' in w else 'the switch'
    return None


fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


PAGE2_OFF = ['HIDE THE HINT', 'SHOW ON MAP', 'OK']
PAGE2_ON = ['HIDE THE HINT', 'HIDE FROM MAP', 'OK']


def tap(pg, name, wait=200):
    """A hint button pressed as a finger does: the mouse at its middle (pointerdown, pointerup), not its function."""
    p = pg.evaluate('__somHint.where(%s)' % json.dumps(name))
    if not p:
        return False
    pg.mouse.click(p['x'], p['y'])
    pg.wait_for_timeout(wait)
    return True


def map_drawn(pg):
    """MAP drawn again since now (the Link says "Reading the map" first: a second or so on a new place), 4 s at most."""
    t0 = pg.evaluate('Date.now()')
    for _ in range(40):
        if pg.evaluate('__som.drawn().mapAt') > t0:
            return
        pg.wait_for_timeout(100)


def toggles(pg, label, route, step):
    """Link 0.12 / Dual 0.16: both of the second page's buttons toggle, each way, more than once (until then each could only
    be turned on). From the second page just
    opened by SHOW THE HINT, the way not on MAP; leaves the hint read and the way on MAP."""
    def st():
        return pg.evaluate('__somHint.state()')

    def drawn_ok(s):                         # MAP draws the arrow where there's something to walk to, none where there isn't
        return (s['drawn'] is not None) == bool(route)
    t = tap(pg, 'HIDE THE HINT'); s = st()
    check(t and s['overlay'] == 'hint' and s['level'] == 0 and s['buttons'] == ['SHOW THE HINT', 'OK'] and s['seen'] == 0,
          '%s: HIDE THE HINT, back to the first page (%s, seen %s)' % (label, s['buttons'], s['seen']))
    tap(pg, 'SHOW THE HINT')
    t = tap(pg, 'SHOW ON MAP', 600)
    map_drawn(pg); s = st()
    check(t and s['overlay'] is None and s['tab'] == 'map' and s['shown'] and drawn_ok(s),
          '%s: SHOW ON MAP, MAP open, the way on (drawn %s)' % (label, s['drawn']))
    pg.evaluate('__somHint.open()'); pg.wait_for_timeout(200); s0 = st()
    t = tap(pg, 'HIDE FROM MAP', 500); s = st()
    check(s0['level'] == 1 and s0['buttons'] == PAGE2_ON and t and s['overlay'] is None and s['tab'] == 'map'
          and not s['shown'] and s['drawn'] is None and s['seen'] == step,
          '%s: reopened at the second page (%s), HIDE FROM MAP, the way off, the hint still read' % (label, s0['buttons']))
    pg.evaluate('__somHint.open()'); pg.wait_for_timeout(200); s0 = st()
    t = tap(pg, 'SHOW ON MAP', 500); s = st()
    check(s0['buttons'] == PAGE2_OFF and t and s['shown'] and drawn_ok(s),
          '%s: SHOW ON MAP again, the way on again (drawn %s)' % (label, s['drawn']))
    pg.evaluate('__somHint.open()'); pg.wait_for_timeout(200)
    t = tap(pg, 'HIDE THE HINT'); s = st()
    t2 = tap(pg, 'OK', 500); s2 = st()
    check(t and s['level'] == 0 and not s['shown'] and s['seen'] == 0 and t2 and s2['overlay'] is None and s2['drawn'] is None,
          '%s: HIDE THE HINT with the way on: first page, the way off MAP too' % label)
    pg.evaluate('__somHint.open()'); pg.wait_for_timeout(200); s = st()
    check(s['level'] == 0 and s['buttons'] == ['SHOW THE HINT', 'OK'], '%s: then the hint opens at its first page' % label)
    tap(pg, 'SHOW THE HINT')
    tap(pg, 'SHOW ON MAP')


srv = pls.Server(link=LINK)
with srv.browser([(640, 480), (1280, 720)]) as pages:
    pg0 = pages[0][2]
    for st in STATES:
        flags, mp = srv.load_state(st)
        want = HS.step_of(flags)
        for w, h, pg in pages:
            pg.evaluate("__somHint.forget(); __som.set('overlay', null); __som.set('tab', 'party')")
        pg0.wait_for_timeout(1400)
        hs = pg0.evaluate('__somHint.state()')
        for _ in range(30):                  # the Link's reads of the map in memory take their time (app.js hintWait)
            if not hs['wait']:
                break
            pg0.wait_for_timeout(100)
            hs = pg0.evaluate('__somHint.state()')
        label = '%s (%s)' % (st, NOTE.get(st, ''))
        if mp in (0, 8):                     # the title or its file select (17_The_End_s1 was saved there): no hint
            check(not hs['on'], '%s: off the field (map %d), no hint' % (label, mp))
            continue
        if not hs['on'] and want is None:
            check(True, '%s: no step left, no hint' % label)
            continue
        gf, gto = HS.goal(want, flags) if want else (None, [])
        check(want and hs['step'] == want['n'] and hs['key'] == HS.key(want) and hs['goal']['f'] == gf and hs['goal']['to'] == gto,
              '%s: step %s, as the flags give (%s), for flag %02X on %s' % (label, hs['step'], want and want['n'], gf or 0, gto))
        js = hs['path']
        wrong = moves_wrong(hs) if js else ['no way']
        check(js and (hs['sky'] or js[0] == mp) and js[-1] in gto and not hs['shut'] and not wrong,
              '%s: the way %s by %s%s (%s)%s' % (label, js, hs['kinds'], ', here' if hs['here'] else '', hs['words'], ' WRONG %s' % wrong if wrong else ''))
        check(hs['regs'] >= 0 or hs['sky'], '%s: the way from what the leader can walk to (%s kinds of square in reach)' % (label, hs['regs']))
        route = js and (hs['off'] or hs['link'])          # something to walk to: MAP's arrow
        for w, h, pg in pages:
            pg.evaluate('__somHint.open()')
            pg.wait_for_timeout(250)
            s1 = pg.evaluate('__somHint.state()')
            pg.screenshot(path=os.path.join(OUT, '%s_1hint_%dx%d.png' % (st, w, h)))
            t1 = tap(pg, 'SHOW THE HINT')
            s2 = pg.evaluate('__somHint.state()')
            pg.screenshot(path=os.path.join(OUT, '%s_2hint_%dx%d.png' % (st, w, h)))
            l1, l2 = ' '.join(s1['lines'] or []), ' '.join(s2['lines'] or [])
            place = want['at'][0].upper() + want['at'][1:] + '.'
            check(l1.startswith('STORY HINT WHERE THE STORY GOES ON ' + place) and re.search(r'(You are here|You are in the right area|You are not there yet)\.$', l1),
                  '%s: %d x %d, the first page whole: %s' % (label, w, h, l1[11:]))
            check(l2.startswith('STORY HINT ' + want['line']) and l2.endswith(('.', '!')) and '...' not in l2 and (hs['words'] or 'x') in l2,
                  '%s: %d x %d, the second page whole, %d lines: %s' % (label, w, h, len(s2['lines'] or []), l2[len('STORY HINT ' + want['line']):]))
            if pg is pg0:
                check(s1['overlay'] == 'hint' and s1['level'] == 0 and s1['buttons'] == ['SHOW THE HINT', 'OK'],
                      '%s: the name opens the hint, first page (%s)' % (label, s1['buttons']))
                check(t1 and s2['level'] == 1 and s2['buttons'] == PAGE2_OFF and s2['seen'] == hs['key'] and not s2['shown'],
                      '%s: SHOW THE HINT, second page, the way not on MAP yet (%s)' % (label, s2['buttons']))
                toggles(pg, label, route, hs['key'])
            else:                            # the wide page: its pictures, the way shown
                tap(pg, 'SHOW ON MAP')
            pg.evaluate("__som.set('overlay', null); __som.set('tab', 'map')")
            pg.wait_for_timeout(700)
            pg.screenshot(path=os.path.join(OUT, '%s_3map_%dx%d.png' % (st, w, h)))
            s3 = pg.evaluate('__somHint.state()')
            if pg is pg0:
                with srv.lock:
                    what = aim_right(srv.d, s3) if s3['aim'] else None
                ok = (s3['aim'] is not None) == bool(route) and (s3['drawn'] is not None) == (s3['aim'] is not None) and bool(what) == bool(route)
                check(ok, '%s: MAP arrow %s, at %s (aim %s, drawn %s, leader %s)' % (
                    label, 'shown' if s3['aim'] else 'none', what, s3['aim'], s3['drawn'], s3['lead']))
                if WHO.get(st):
                    people = sorted((wy['x'], wy['y']) for wy in (s3['ways'] or []) if 'x' in wy)
                    aim = s3['aim'] and (s3['aim']['x'], s3['aim']['y'])
                    check(people == sorted(WHO[st]) and aim and min(abs(x * 16 + 8 - aim[0]) + abs(y * 16 + 8 - aim[1]) for x, y in WHO[st]) <= 48,
                          '%s: the arrow\'s people %s (want %s), aim %s' % (label, people, sorted(WHO[st]), aim))
errs = srv.close()
for e in errs:
    print('ERROR', e)
    fails.append(e)
print('HINT', 'FAIL: %d' % len(fails) if fails else 'PASS')
sys.exit(1 if fails else 0)
