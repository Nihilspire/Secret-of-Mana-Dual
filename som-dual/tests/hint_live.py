#!/usr/bin/env python3
"""The story hint (som-link/page/hint.js, hints.js) on the page, against the Dual's own core, at each save point.
For OhNoMelon's 34 points in story order (tools/re/story_steps.py's list; the states of tests/make_states.py):
  - the page's step is the one hints.js gives for the game's own flags (computed here from $CF00);
  - its route has the length tools/re/hintroute.py finds (the same door graph, in Python), and ends on a target;
  - the header's place name opens the hint at its first page (where, and whether you're there; SHOW THE HINT, OK), and
    SHOW THE HINT its second (what to do, how far; HIDE THE HINT, SHOW ON MAP, OK);
  - since Dual 0.16 / Link 0.12 both toggle, pressed as a finger does (`toggles`): HIDE THE HINT goes back to the first
    page and takes the way off MAP; SHOW ON MAP opens MAP with the way on, then reads HIDE FROM MAP and turns it off;
  - with SHOW ON MAP on, MAP has an arrow wherever there's a route (a door on the way, or the step's own spot);
  - nothing is thrown.
Then the opening, before the folder's first save (tests/make_opening_states.py: steps 1-5): the same, and on the step's own
map the arrow's people are exactly the ones whose event moves the story on now (hint.js raises): the elder at flag 10 = 3,
not the old man on the south path, who moves it only at A. Since 0.7 also two states between later saves (bt_*): the
library's person at flag 17 = 6 (step 15), the room past Matango's cave at 24 = 6 (step 26; 14 and 24 before Link 0.15).
Pictures (game art: keep OUTDIR under ..\\Renders) at the Duo's lower screen (640 x 480) and a wide one (1280 x 720).
    python3 tests/hint_live.py OUTDIR [STATE ...]
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools', 're'))
import page_live_server as pls  # noqa: E402
import hintroute  # noqa: E402
from story_order import ORDER  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith('--')]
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
NOTE = dict(ORDER)
NOTE.update({s: n for s, n, _ in OPENING})
WHO = {s: p for s, _, p in OPENING}
HJ = open(os.path.join(HERE, '..', '..', 'som-link', 'page', 'hints.js')).read()
STEPS = json.loads(re.search(r'/\*JSON\*/(.*?)/\*END\*/', HJ, re.S).group(1))


def step_of(flags):
    for s in STEPS:
        if (flags[int(s['f'], 16)] & 15) < int(s['v'], 16):
            return s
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


def toggles(pg, label, route, step):
    """Link 0.12 / Dual 0.16: both of the second page's buttons toggle, each way, more than once (the user: "Show on map
    in the Hint tab only toggles on, never toggles off", "Show hint should also toggle"). From the second page just
    opened by SHOW THE HINT, the way not on MAP; leaves the hint read and the way on MAP."""
    def st():
        return pg.evaluate('__somHint.state()')

    def drawn_ok(s):                         # MAP draws the arrow where there's a route, none where there isn't
        return (s['drawn'] is not None) == bool(route)
    t = tap(pg, 'HIDE THE HINT'); s = st()
    check(t and s['overlay'] == 'hint' and s['level'] == 0 and s['buttons'] == ['SHOW THE HINT', 'OK'] and s['seen'] == 0,
          '%s: HIDE THE HINT, back to the first page (%s, seen %s)' % (label, s['buttons'], s['seen']))
    tap(pg, 'SHOW THE HINT')
    t = tap(pg, 'SHOW ON MAP', 600); s = st()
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


srv = pls.Server(link=False)
with srv.browser([(640, 480), (1280, 720)]) as pages:
    pg0 = pages[0][2]
    for st in STATES:
        flags, mp = srv.load_state(st)
        want = step_of(flags)
        for w, h, pg in pages:
            pg.evaluate("__somHint.forget(); __som.set('overlay', null); __som.set('tab', 'party')")
        pg0.wait_for_timeout(1400)
        hs = pg0.evaluate('__somHint.state()')
        label = '%s (%s)' % (st, NOTE.get(st, ''))
        if mp in (0, 8):                     # the title or its file select (17_The_End_s1 was saved there): no hint
            check(not hs['on'], '%s: off the field (map %d), no hint' % (label, mp))
            continue
        if not hs['on'] and want is None:
            check(True, '%s: no step left, no hint' % label)
            continue
        check(hs['step'] == (want and want['n']), '%s: step %s, as the flags give (%s)' % (label, hs['step'], want and want['n']))
        py = hintroute.route(mp, set(want['to'])) if want else None
        js = hs['path']
        check((py is None) == (js is None) and (py is None or (len(py) == len(js) and js[-1] in want['to'] and js[0] == mp)),
              '%s: route %s (Python %s)' % (label, js and len(js), py and len(py)))
        for w, h, pg in pages:
            pg.evaluate('__somHint.open()')
            pg.wait_for_timeout(250)
            s1 = pg.evaluate('__somHint.state()')
            pg.screenshot(path=os.path.join(OUT, '%s_1hint_%dx%d.png' % (st, w, h)))
            t1 = tap(pg, 'SHOW THE HINT')
            s2 = pg.evaluate('__somHint.state()')
            pg.screenshot(path=os.path.join(OUT, '%s_2hint_%dx%d.png' % (st, w, h)))
            if pg is pg0:
                check(s1['overlay'] == 'hint' and s1['level'] == 0 and s1['buttons'] == ['SHOW THE HINT', 'OK'],
                      '%s: the name opens the hint, first page (%s)' % (label, s1['buttons']))
                check(t1 and s2['level'] == 1 and s2['buttons'] == PAGE2_OFF and s2['seen'] == hs['step'] and not s2['shown'],
                      '%s: SHOW THE HINT, second page, the way not on MAP yet (%s)' % (label, s2['buttons']))
                toggles(pg, label, js, hs['step'])
            else:                            # the wide page: its pictures, the way shown
                tap(pg, 'SHOW ON MAP')
            pg.evaluate("__som.set('overlay', null); __som.set('tab', 'map')")
            pg.wait_for_timeout(700)
            pg.screenshot(path=os.path.join(OUT, '%s_3map_%dx%d.png' % (st, w, h)))
            s3 = pg.evaluate('__somHint.state()')
            if pg is pg0:
                ok = ((s3['aim'] is not None) if js else (s3['aim'] is None)) and (s3['drawn'] is not None) == (s3['aim'] is not None)
                check(ok, '%s: MAP arrow %s (route %s, aim %s, drawn %s, leader %s)' % (
                    label, 'shown' if s3['aim'] else 'none', js and len(js), s3['aim'], s3['drawn'], s3['lead']))
                if WHO.get(st):
                    people = sorted((wy['x'], wy['y']) for wy in (s3['ways'] or []) if 'x' in wy)
                    aim = s3['aim'] and (s3['aim']['x'], s3['aim']['y'])
                    check(people == sorted(WHO[st]) and aim in [(x * 16 + 8, y * 16 + 8) for x, y in WHO[st]],
                          '%s: the arrow\'s people %s (want %s), aim %s' % (label, people, sorted(WHO[st]), aim))
errs = srv.close()
for e in errs:
    print('ERROR', e)
    fails.append(e)
print('HINT', 'FAIL: %d' % len(fails) if fails else 'PASS')
sys.exit(1 if fails else 0)
