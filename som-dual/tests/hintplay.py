#!/usr/bin/env python3
"""Follow the story hint from NEW GAME, headless (2026-12-03; the user: "another headless test, focusing on story hint
progression. Start at begining, follllow hints, and propose new ones if needed for clarity").

The Link page runs beside the Dual's own core (page_live_server, the Dual's bridge), and the bot does only what the hint
tells it, the way a player would read it:
  - the page's step (hints.js) and its route (hint.js: the fewest doors to the step's map, the MAP tab's arrow);
  - off the step's map: it takes the exit the route names to its next place (a door's trigger cell, or a person whose
    talk moves the party), first on foot, then set down on the cell (as tests/warp.py does) if walking didn't reach it;
  - on the step's map: it goes to the people and cells the page's arrow points at (hint.js setters) and talks to them or
    steps on them;
  - through scenes it presses A and B; fights: monsters near are swung at, and a fight that holds the story (a boss) is
    ended by setting the monsters' HP to 0 (tests only); the party is kept alive.
Every help the bot needed is logged: set down on a cell or beside a person, a door of our own (a "lift"), a fight ended
by hand, a warp where the hint has no route (Flammie, the cannon), and, when a step can't be done in its time, a jump to
the next save point past it (tools/re/story_order.py). For each step it records what the hint said (both pages, the
route by name), the doors taken against the route, and what actually moved the story on.
OUT gets log.jsonl, steps.json, notes.txt and pictures of the hint and MAP at each new step (game art: keep OUT under
..\\Renders).
    python3 tests/hintplay.py OUT [--start newgame/river_free] [--until HH:MM] [--last N] [--steptime S]
"""
import json, os, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools', 're'))
import page_live_server as pls  # noqa: E402
from dualdrive import Drive, W  # noqa: E402
import contextlib, io  # noqa: E402
with contextlib.redirect_stdout(io.StringIO()):
    import hintroute as HR  # noqa: E402  (builds the door graph; prints a line)
from story_order import ORDER  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith('--')]
OUT = args[0]
os.makedirs(OUT, exist_ok=True)


def opt(name, default):
    for i, a in enumerate(sys.argv):
        if a == '--' + name and i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return default


START = opt('start', 'newgame/river_free')
UNTIL = opt('until', '')
LAST = int(opt('last', '99'))   # the step to stop after (default: none, play on)
STEPTIME = float(opt('steptime', '420'))
BOSS0 = 84 + 3                 # species from here on are bosses (the page's fight card: names.enemies.length + 3)
PROJ = os.path.join(HERE, '..', '..')
PAGEDIR = opt('page', os.path.join(PROJ, 'som-link', 'page'))   # --page: a copy of the page with other steps (proposals)
pls.PAGE = PAGEDIR
HJ = open(os.path.join(PAGEDIR, 'hints.js')).read()
STEPS = json.loads(re.search(r'/\*JSON\*/(.*?)/\*END\*/', HJ, re.S).group(1))
MAPS = {int(k, 16): v for k, v in re.findall(r'0x([0-9a-fA-F]+):\s*"([^"]*)"', open(os.path.join(PROJ, 'som-link', 'page', 'maps.js')).read())}
LOG = open(os.path.join(OUT, 'log.jsonl'), 'a')
NOTES = open(os.path.join(OUT, 'notes.txt'), 'a')
T0 = time.time()


def mname(m):
    return '%03X %s' % (m, MAPS.get(m, '?')) if m is not None else '-'


def note(*a):
    s = ' '.join(str(x) for x in a)
    line = '[%5.0fs] %s' % (time.time() - T0, s)
    print(line, flush=True)
    NOTES.write(line + '\n'); NOTES.flush()


def log(kind, **kw):
    kw.update(kind=kind, t=round(time.time() - T0, 1))
    LOG.write(json.dumps(kw) + '\n'); LOG.flush()


def step_of(fl):
    for s in STEPS:
        v = fl[int(s['f'], 16)] & 15
        if v < int(s['v'], 16) or ('is' in s and v == int(s['is'], 16)):
            return s
    return None


def past_deadline():
    if not UNTIL:
        return False
    h, m = map(int, UNTIL.split(':'))
    now = time.localtime()
    return now.tm_hour * 60 + now.tm_min >= h * 60 + m and now.tm_hour < 12


# ------------------------------------------------------------------ the game (call with srv.lock held)
def u16(d, a):
    return d.u16(a)


def lead_k(d):
    b = d.u8(0xD9) & 7
    return 0 if b & 1 or not b else 1 if b & 2 else 2


def pos(d, k=None):
    k = lead_k(d) if k is None else k
    b = d.peek(0xE002 + 0x200 * k, 4)
    return b[0] | b[1] << 8, b[2] | b[3] << 8


def busy(d):
    """A scene, dialogue or a door: the player has no control."""
    return bool(d.u8(0xD9) & 0x80) or d.u8(0xD0) != 0 or not (d.u8(0xE6) == 0x0F and d.u8(0xE4) == 1)


def heal(d):
    for k in range(3):
        b = 0xE000 + 0x200 * k
        if d.u8(b) & 1:
            mx = d.u16(b + 0x184)
            if 0 < mx < 10000:
                d.poke(b + 0x182, mx & 255, mx >> 8)
            st = d.u16(b + 0x190)
            if st & 0x8000:
                d.poke(b + 0x190, 0, 0)


def foes(d):
    out = []
    blk = d.peek(0xE600, 0x200 * 12)
    for i in range(12):
        o = 0x200 * i
        sp, hp, mx = blk[o + 0x180], blk[o + 0x182] | blk[o + 0x183] << 8, blk[o + 0x184] | blk[o + 0x185] << 8
        if sp >= 0xF0 or not mx or mx > 30000 or hp > mx or not hp:
            continue
        sx = blk[o + 0x20] | blk[o + 0x21] << 8
        sy = blk[o + 0x22] | blk[o + 0x23] << 8
        sx, sy = (sx - 0x10000 if sx > 0x7FFF else sx), (sy - 0x10000 if sy > 0x7FFF else sy)
        out.append({'k': i + 3, 'sp': sp, 'hp': hp, 'mx': mx, 'x': blk[o + 2] | blk[o + 3] << 8, 'y': blk[o + 4] | blk[o + 5] << 8,
                    'on': -32 <= sx < 288 and -32 <= sy < 256})
    return out


def end_fight(d):
    """Every monster with HP near the screen to 0 (tests only)."""
    n = 0
    for f in foes(d):
        if f['on']:
            d.poke(0xE000 + 0x200 * f['k'] + 0x182, 0, 0)
            n += 1
    return n


def grids(d):
    out = []
    for n in (0, 1):
        base = 0x10000 + d.u16(0xC8 + 2 * n)
        mw, mh = d.u16(0xC0 + 4 * n) >> 4, d.u16(0xC2 + 4 * n) >> 4
        if not (0 < mw <= 128 and 0 < mh <= 128):
            continue
        out.append((n, mw, mh, d.peek(base, 128 * mh)))
    return out


def cells_of(d, tv):
    cs = []
    for n, mw, mh, g in grids(d):
        cs += [(x, y) for y in range(mh) for x in range(mw) if g[y * 128 + x] == tv]
    return cs


def set_party(d, px, py):
    for k in range(3):
        b = 0xE000 + 0x200 * k
        d.poke(b + 2, px & 255, px >> 8, py & 255, py >> 8)


BLOCKED = {}                  # map -> tiles found not walkable (learned while walking)


def bfs(start, goal, bad, mw, mh):
    from collections import deque
    if start == goal:
        return [start]
    prev = {start: None}
    q = deque([start])
    while q:
        c = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (c[0] + dx, c[1] + dy)
            if n in prev or not (0 <= n[0] < mw and 0 <= n[1] < mh) or (n in bad and n != goal):
                continue
            prev[n] = c
            if n == goal:
                out = [n]
                while prev[out[-1]] is not None:
                    out.append(prev[out[-1]])
                return out[::-1]
            q.append(n)
    return None


def walk_to(d, tx, ty, budget=900, tol=6):
    """On foot toward map pixel (tx, ty), as a player would: tile by tile on the shortest way not yet found blocked,
    keeping off the map's other doors (so the party doesn't step back through the door it came in by). True when
    within tol."""
    k = lead_k(d)
    here = d.u16(0xDC)
    gs = grids(d)
    mw = max([g[1] for g in gs] or [128]); mh = max([g[2] for g in gs] or [128])
    goal = (tx // 16, ty // 16)
    avoid = set((x, y) for x, y, n in door_cells(d, here)) - {goal}
    blocked = BLOCKED.setdefault(here, set())
    used, fails, cleared = 0, 0, False
    while used < budget:
        x, y = pos(d, k)
        if abs(tx - x) <= tol and abs(ty - y) <= tol:
            return True
        if busy(d) or d.u16(0xDC) != here:
            return False
        if used % 120 < 14:
            heal(d)
        cx, cy = x // 16, y // 16
        path = bfs((cx, cy), goal, blocked | avoid, mw, mh)
        if not path:
            if cleared or not blocked:
                return False
            blocked.clear(); cleared = True
            continue
        if len(path) > 1:
            nx, ny = path[1]
            px, py = nx * 16 + 8, ny * 16 + 8
        else:
            nx, ny, px, py = cx, cy, tx, ty
        dx, dy = px - x, py - y
        horiz = abs(dx) >= abs(dy) if (nx, ny) == (cx, cy) else nx != cx
        # square up on the other axis first, so a wall's corner isn't taken for a wall
        if horiz and abs(dy) > 5 and (nx, ny) != (cx, cy):
            b, n = ('D' if dy > 0 else 'U'), max(2, min(8, abs(dy) // 2))
        elif not horiz and abs(dx) > 5 and (nx, ny) != (cx, cy):
            b, n = ('R' if dx > 0 else 'L'), max(2, min(8, abs(dx) // 2))
        else:
            b = ('R' if dx > 0 else 'L') if horiz else ('D' if dy > 0 else 'U')
            n = max(2, min(10, (abs(dx) if horiz else abs(dy)) // 2 + 2))
        d.run(n, b); used += n
        d.sync()
        if pos(d, k) == (x, y):
            fails += 1
            if fails >= 3:
                blocked.add((nx, ny)); fails = 0
        else:
            fails = 0
    return False

def mash(d, limit=1800, fights=True):
    """Through a scene: A and B in turn while the player has no control, the party kept alive. A hold that goes on
    (HOLD counts presses across calls until the player has control again) gets a move before each confirm, R, D, L then
    U in turn (a question whose first answer loops, as Luka's does), and START now and then (a name entry). Returns
    frames used."""
    global BUSY_SHOTS, HOLD
    used = 0
    d.run(20); used += 20
    while used < limit:
        d.sync()
        heal(d)
        if not busy(d):
            HOLD = 0
            return used
        i = HOLD; HOLD += 1
        if i == 50 and BUSY_SHOTS < 30:
            # one picture of the screen and a state to probe (game art: OUT is under Renders)
            BUSY_SHOTS += 1
            fn = os.path.join(OUT, 'busy%02d_map%03X.png' % (BUSY_SHOTS, d.u16(0xDC)))
            d.shot(fn)
            d.save(fn[:-4] + '.st')
            note('  a long scene on %s (D9 %02X D0 %02X E6 %02X E4 %02X): picture %s' % (
                mname(d.u16(0xDC)), d.u8(0xD9), d.u8(0xD0), d.u8(0xE6), d.u8(0xE4), os.path.basename(fn)))
        if i >= 30:
            d.tap('RDLU'[(i // 30) % 4], 6)
        b = 'T' if i >= 40 and i % 9 == 8 else 'A' if i % 2 else 'B'
        d.tap(b, 10); used += 30
        d.run(18)
    return used


HOLD = 0

# ------------------------------------------------------------------ the page (call without the lock)
def hint(pg):
    return pg.evaluate('__somHint.state()')


def setup_page(pg):
    pg.evaluate("__som.set('tab', 'map')")


def shoot(pg, name):
    try:
        pg.screenshot(path=os.path.join(OUT, name + '.png'))
    except Exception as e:
        note('  (picture %s failed: %s)' % (name, e))


def show_hint(pg, n):
    """The hint as a player opens it: the place name (first page), SHOW THE HINT (second), then SHOW ON MAP; pictures."""
    pg.evaluate('__somHint.forget()')
    pg.wait_for_timeout(250)
    opened = pg.evaluate('__somHint.open()')
    pg.wait_for_timeout(300)
    shoot(pg, 'step%02d_a_first' % n)
    pg.evaluate('__somHint.reveal()')
    pg.wait_for_timeout(300)
    shoot(pg, 'step%02d_b_second' % n)
    pg.evaluate("__som.set('overlay', null)")
    pg.evaluate('__somHint.showMap(true)')
    pg.evaluate("__som.set('tab', 'map')")
    pg.wait_for_timeout(1200)
    shoot(pg, 'step%02d_c_map' % n)
    return opened


# ------------------------------------------------------------------ help: a door of our own, a warp, the next save
def door_cells(d, m):
    """The map's cells whose trigger is a door (not an event), with the door's number."""
    out = []
    tv_door = {tv: x - 0x800 for tv, x in HR.triggers(m) if 0x800 <= x < 0xC00}
    for n, mw, mh, g in grids(d):
        for y in range(mh):
            for x in range(mw):
                v = g[y * 128 + x]
                if v in tv_door:
                    out.append((x, y, tv_door[v]))
    return out


def lift(d, m, tx, ty, why):
    """A door of our own: the current map's doors pointed at map m, tile (tx, ty), and the party set on one of them, so
    the game itself carries the party there and sets its camera (STORY-FLAGS.md, "Steps 6-43": moving the party by hand
    left people out of reach). Returns the map reached."""
    here = d.u16(0xDC)
    cells = door_cells(d, here)
    if not cells:
        return -1
    into = [HR.rom[0x083000 + 4 * n:0x083000 + 4 * n + 4] for n in range(0x400) if (HR.w(0x083000 + 4 * n) & 0x1FF) == m]
    kind = into[0][3] if into else 0
    raw = bytes([m & 255, (tx << 1) | (m >> 8 & 1), ty << 1, kind])
    doors = sorted(set(c[2] for c in cells))
    for n in doors:
        d.cmd('rompoke %x %s' % (0x083000 + 4 * n, raw.hex(' ')))
    hx, hy = pos(d)
    cx, cy, _ = min(cells, key=lambda c: (c[0] * 16 + 8 - hx) ** 2 + (c[1] * 16 + 8 - hy) ** 2)
    set_party(d, cx * 16 + 8, cy * 16 + 8)
    got = -1
    for b in ('D', 'U', 'L', 'R'):
        d.run(4, b); d.run(200); d.sync()
        got = d.u16(0xDC)
        if got == m:
            break
        set_party(d, cx * 16 + 8, cy * 16 + 8)
    for n in doors:
        d.cmd('rompoke %x %s' % (0x083000 + 4 * n, HR.rom[0x083000 + 4 * n:0x083000 + 4 * n + 4].hex(' ')))
    return got


SAVE_STEPS = None
BUSY_SHOTS = 0


def save_steps():
    """Each save point's step (the first not done), by loading it in a driver of its own; cached in OUT."""
    global SAVE_STEPS
    if SAVE_STEPS is not None:
        return SAVE_STEPS
    fn = os.path.join(OUT, 'save_steps.json')
    if os.path.exists(fn):
        SAVE_STEPS = json.load(open(fn))
        return SAVE_STEPS
    e = Drive()
    SAVE_STEPS = []
    for st, nt in ORDER:
        e.load(os.path.join(W, 'states', 'srm', st + '.st')); e.run(5); e.sync()
        s = step_of(e.peek(0xCF00, 256))
        SAVE_STEPS.append([st, s['n'] if s else 99, nt])
    e.close()
    json.dump(SAVE_STEPS, open(fn, 'w'), indent=1)
    return SAVE_STEPS


# ------------------------------------------------------------------ the run
def main():
    srv = pls.Server()
    steps_out = {}
    with srv.browser([(640, 480)]) as pages:
        pg = pages[0][2]
        d = srv.d
        with srv.lock:
            d.load(START if START.endswith('.st') else         # --start: a state file (a run's stepNN.st), states/X or a save
                   os.path.join(W, 'states', START + '.st') if '/' in START else os.path.join(W, 'states', 'srm', START + '.st'))
            d.run(30); d.sync()
            for kv in filter(None, opt('poke', '').split(',')):          # --poke 35=7,24=8: event flags set at the start (tests)
                k, v = kv.split('=')
                a = 0xCF00 + int(k, 16)
                d.poke(a, (d.u8(a) & 0xF0) | int(v, 16))
                note('  flag %s set to %s (--poke)' % (k, v))
            if opt('gold', ''):
                g = int(opt('gold', '0'))
                d.poke(0xCC6A, g & 255, g >> 8 & 255, g >> 16 & 255)
                note('  gold set to %d (--gold)' % g)
        pg.wait_for_timeout(1500)
        setup_page(pg)
        cur, t_step, acts, tried = None, time.time(), 0, set()
        while True:
            if past_deadline():
                note('== the time set (%s) is up' % UNTIL)
                break
            with srv.lock:
                d.sync()
                b = busy(d)
                fl = d.peek(0xCF00, 256)
                here = d.u16(0xDC)
            s = step_of(fl)
            if s is None or s['n'] > LAST:
                note('== no step left (or past %d): done' % LAST)
                break
            if b and (cur is None or time.time() - t_step <= STEPTIME):
                with srv.lock:
                    used = mash(d)
                continue
            pg.wait_for_timeout(350)
            h = hint(pg)
            if h['step'] != s['n']:
                pg.wait_for_timeout(700)
                h = hint(pg)
            if cur is None or s['n'] != cur['n']:
                # a new step: what the hint says, as a player sees it
                if cur is not None:
                    cur['secs'] = round(time.time() - t_step, 1)
                    cur['done_on'] = mname(here)
                    steps_out[cur['n']] = cur
                    json.dump(steps_out, open(os.path.join(OUT, 'steps.json'), 'w'), indent=1)
                show_hint(pg, s['n'])
                with srv.lock:
                    d.save(os.path.join(OUT, 'step%02d.st' % s['n']))    # to try a step again by hand
                h = hint(pg)
                route = h.get('path')
                cur = {'n': s['n'], 'f': s['f'], 'v': s['v'], 'at': s['at'], 'line': s['line'], 'to': s['to'],
                       'from': mname(here), 'route': [mname(m) for m in route] if route else None,
                       'where': 'here' if route and len(route) == 1 else ('route of %d doors' % (len(route) - 1) if route else 'no route'),
                       'doors': [], 'actions': [], 'help': [], 'flag_moves': []}
                note('== step %d (%s >= %s): "%s" / "%s"; from %s; %s: %s' % (
                    s['n'], s['f'], s['v'], s['at'], s['line'], mname(here), cur['where'],
                    ' > '.join(cur['route']) if route else '-'))
                log('step', n=s['n'], at=s['at'], line=s['line'], here=here, route=route, aim=h.get('aim'))
                t_step, acts, tried = time.time(), 0, set()
                last_flag = fl[int(s['f'], 16)] & 15
            # the flag moved on, but not to the step's value: note it
            fv = fl[int(s['f'], 16)] & 15
            if fv != last_flag:
                cur['flag_moves'].append('%s: %X -> %X on %s' % (s['f'], last_flag, fv, mname(here)))
                note('  flag %s %X -> %X on %s' % (s['f'], last_flag, fv, mname(here)))
                last_flag = fv
                tried = set()
            # too long on the step: to the next save point past it
            if time.time() - t_step > STEPTIME or acts > 40:
                nxt = [x for x in save_steps() if x[1] > s['n']]
                if not nxt:
                    note('  stuck on step %d and no save point past it: stop' % s['n'])
                    break
                st, sn, nt = nxt[0]
                cur['help'].append('jumped to the save %s (%s), at step %d' % (st, nt, sn))
                note('  STUCK on step %d after %d actions, %.0f s: jump to %s ("%s", step %d)' % (s['n'], acts, time.time() - t_step, st, nt, sn))
                log('jump', n=s['n'], to=st)
                srv.load_state(st)
                pg.wait_for_timeout(1500)
                continue
            acts += 1
            route = h.get('path')
            with srv.lock:
                fs = [f for f in foes(d) if f['on']]
                boss = any(f['sp'] >= BOSS0 for f in fs)
            if fs and (boss or acts % 4 == 0):
                # a boss (a species past the monsters' list), or monsters in the way: swing, then end it by hand
                with srv.lock:
                    fight_all(d, cur, here)
                continue
            if not route:
                # no way on foot (Flammie, the cannon): a warp to the step's map
                tgt = s['to'][0]
                with srv.lock:
                    import warp as WP
                    got = WP.warp(d, tgt, verbose=False)
                    if got != tgt:
                        got = lift(d, tgt, *first_door_tile(tgt), why='no route')
                    d.sync()
                cur['help'].append('no route on foot from %s: warped to %s (reached %s)' % (mname(here), mname(tgt), mname(got)))
                note('  no route from %s: warp to %s -> %s' % (mname(here), mname(tgt), mname(got)))
                continue
            if len(route) > 1:
                nxt = route[1]
                ways = HR.G[here].get(nxt, [])
                ok = take_exit(srv, pg, d, here, nxt, ways, cur)
                if not ok:
                    if explore(srv, d, here, cur, 'the exit to %s not found' % mname(nxt)):
                        continue
                    with srv.lock:
                        got = lift(d, nxt, *first_door_tile(nxt), why='exit not found')
                    cur['help'].append('could not take the exit %s -> %s: a door of our own (reached %s)' % (mname(here), mname(nxt), mname(got)))
                    note('  exit %s -> %s not taken: lift -> %s' % (mname(here), mname(nxt), mname(got)))
                continue
            # on the step's map: the arrow's people and cells (hint.js setters)
            ways = h.get('ways') or []
            todo = [w for w in ways if json.dumps(w) not in tried]
            if not todo:
                tried = set()
                cur['actions'].append('nothing left to try on %s (ways %s): wait and look around' % (mname(here), ways))
                note('  on %s, the arrow\'s %d spots tried without the flag moving' % (mname(here), len(ways)))
                explore(srv, d, here, cur, 'the arrow\'s spots tried')
                continue
            w = todo[0]
            tried.add(json.dumps(w))
            do_setter(srv, pg, d, here, w, cur, s)
        if cur is not None:
            cur['secs'] = round(time.time() - t_step, 1)
            steps_out[cur['n']] = cur
            json.dump(steps_out, open(os.path.join(OUT, 'steps.json'), 'w'), indent=1)
    errs = srv.close()
    for e in errs[:20]:
        note('PAGE ERROR', e)
    note('== %d steps logged in %.0f s' % (len(steps_out), time.time() - T0))


def first_door_tile(m):
    """Where a door into map m sets the party down (the first door record into it)."""
    for n in range(0x400):
        if (HR.w(0x083000 + 4 * n) & 0x1FF) == m:
            b = HR.rom[0x083000 + 4 * n:0x083000 + 4 * n + 4]
            return b[1] >> 1, b[2] >> 1
    return 16, 16


def take_exit(srv, pg, d, here, nxt, ways, cur):
    """The route's next door: on foot to the nearest of its cells, else set down on it; or the person whose talk moves
    the party. True if the map is the route's next one after."""
    for w in ways:
        if w[0] == 'cell':
            with srv.lock:
                cs = cells_of(d, w[1])
                if not cs:
                    continue
                hx, hy = pos(d)
                cx, cy = min(cs, key=lambda c: (c[0] * 16 + 8 - hx) ** 2 + (c[1] * 16 + 8 - hy) ** 2)
                on_foot = walk_to(d, cx * 16 + 8, cy * 16 + 8, budget=900, tol=4)
                d.run(30); d.sync()
                got = d.u16(0xDC)
                how = 'on foot'
                if got == here and not busy(d):
                    for b in ('D', 'U', 'L', 'R'):
                        set_party(d, cx * 16 + 8, cy * 16 + 8)
                        d.run(4, b); d.run(160); d.sync()
                        got = d.u16(0xDC)
                        if got != here or busy(d):
                            break
                    how = 'set down on the cell'
                mash(d, 600, fights=False)
                d.sync()
                got = d.u16(0xDC)
            if got == nxt:
                cur['doors'].append('%s -> %s: %s (cell %02X at %d,%d)' % (mname(here), mname(nxt), how, w[1], cx, cy))
                if how != 'on foot':
                    cur['help'].append('set down on the door %s -> %s' % (mname(here), mname(nxt)))
                note('  door %s -> %s %s' % (mname(here), mname(nxt), how))
                return True
            if got != here:
                cur['doors'].append('%s -> %s: the route said %s (cell %02X)' % (mname(here), mname(got), mname(nxt), w[1]))
                note('  door %s led to %s, not the route\'s %s' % (mname(here), mname(got), mname(nxt)))
                return True
        else:
            ok = talk_to(srv, d, here, w[1], w[2], cur, 'the exit to %s' % mname(nxt))
            with srv.lock:
                got = d.u16(0xDC)
            if got != here:
                cur['doors'].append('%s -> %s: by talking to the person at %d,%d%s' % (mname(here), mname(got), w[1], w[2], '' if got == nxt else ' (the route said %s)' % mname(nxt)))
                return True
    return False


EXPLORED = {}


def explore(srv, d, here, cur, why):
    """Look around as a player walking in would: step on the map's event cells (triggers that aren't doors), nearest
    first, a few a call, and fight what turns up. Returns True if the flags or the map changed."""
    with srv.lock:
        fl0 = d.peek(0xCF00, 256)
        evs = set(tv for tv, x in HR.triggers(here) if not 0x800 <= x < 0xC00)
        done = EXPLORED.setdefault(here, set())
        hx, hy = pos(d)
        cells = []
        for n, mw, mh, g in grids(d):
            for y in range(mh):
                for x in range(mw):
                    v = g[y * 128 + x]
                    if v in evs and v not in done:
                        cells.append(((x * 16 + 8 - hx) ** 2 + (y * 16 + 8 - hy) ** 2, x, y, v))
        cells.sort()
        seen_tv, picked = set(), []
        for c in cells:
            if c[3] not in seen_tv:
                seen_tv.add(c[3]); picked.append(c)
        if not picked:
            # every event cell stood on: walk to the map's middle and its four sides once more
            done.clear()
            gs = grids(d)
            mw = max([g[1] for g in gs] or [32]); mh = max([g[2] for g in gs] or [32])
            for px, py in ((mw * 8, mh * 8), (mw * 8, 24), (mw * 8, mh * 16 - 24), (24, mh * 8), (mw * 16 - 24, mh * 8)):
                walk_to(d, px, py, budget=300, tol=12)
                if busy(d) or d.u16(0xDC) != here:
                    break
            mash(d)
        for _, x, y, v in picked[:4]:
            done.add(v)
            if not walk_to(d, x * 16 + 8, y * 16 + 8, budget=500, tol=4) and not busy(d) and d.u16(0xDC) == here:
                set_party(d, x * 16 + 8, y * 16 + 8); d.run(4, 'D')
            d.run(30); mash(d); d.sync()
            fight_all(d, cur, here)
            if d.u16(0xDC) != here:
                break
        fl1 = d.peek(0xCF00, 256)
        got = d.u16(0xDC)
    moved = ['%02X %X->%X' % (i, fl0[i] & 15, fl1[i] & 15) for i in range(256) if fl0[i] != fl1[i]]
    cur['actions'].append('%s: looked around %s (event cells %s); flags %s%s' % (
        why, mname(here), ' '.join('%02X' % c[3] for c in picked[:4]) or 'all again', ', '.join(moved) or 'none',
        '' if got == here else '; now on %s' % mname(got)))
    note('  look around %s (%s): flags %s%s' % (mname(here), why, ', '.join(moved) or 'none', '' if got == here else '; now on %s' % mname(got)))
    return bool(moved) or got != here


def fight_all(d, cur, here):
    """Monsters on the screen: swing at them a while, then end the fight by hand (tests only). Call with the lock."""
    fs = [f for f in foes(d) if f['on']]
    if not fs:
        return False
    for i in range(24):
        d.tap('B', 12); heal(d)
    d.sync()
    left = [f for f in foes(d) if f['on']]
    if left:
        n = end_fight(d)
        d.run(120); d.sync()
        mash(d)
        kinds = sorted(set(f['sp'] for f in left))
        boss = any(k >= BOSS0 for k in kinds)
        cur['help'].append('ended a %s on %s (%d left, kinds %s)' % ('boss fight' if boss else 'fight', mname(here), n, kinds))
        note('  %s on %s: %d left after swinging, ended by hand (kinds %s)' % ('boss' if boss else 'fight', mname(here), n, kinds))
    return True

def actor_near(d, tx, ty):
    """The object nearest tile (tx, ty) that isn't the party (people stand off their record's tile)."""
    best = None
    blk = d.peek(0xE600, 0x200 * 12)
    for i in range(12):
        o = 0x200 * i
        x, y = blk[o + 2] | blk[o + 3] << 8, blk[o + 4] | blk[o + 5] << 8
        if not x and not y:
            continue
        dd = (x - (tx * 16 + 8)) ** 2 + (y - (ty * 16 + 8)) ** 2
        if best is None or dd < best[0]:
            best = (dd, x, y, i + 3)
    return best


def talk_to(srv, d, here, tx, ty, cur, why):
    """Walk up to the person (as they stand now, else their record's tile) and talk; then through the scene."""
    with srv.lock:
        fl0 = d.peek(0xCF00, 256)
        a = actor_near(d, tx, ty)
        px, py = (a[1], a[2]) if a and a[0] < (6 * 16) ** 2 else (tx * 16 + 8, ty * 16 + 8)
        how = 'on foot'
        ok = walk_to(d, px, py + 18, budget=900, tol=8)
        if not ok and not busy(d):
            hx, hy = pos(d)
            if (hx - px) ** 2 + (hy - py) ** 2 > (14 * 16) ** 2:
                got = lift(d, here, tx, min(127, ty + 1), why)
                how = 'a door of our own beside them'
                d.run(30)
            else:
                set_party(d, px, py + 18)
                how = 'set down beside them'
            d.run(10); d.sync()
        # People on a raised floor (Luka on the seed's dais, Matango's courtyard) answer only a party on their floor
        # level (+0B). Walking gets there by the stairs; setting the party down doesn't, so match it (a help).
        z = d.u8(0xE600 + 0x200 * (a[3] - 3) + 0x0B) if a and a[0] < (6 * 16) ** 2 else None
        if z is not None and d.u8(0xE000 + 0x0B) != z:
            how += ', on their floor level'
        for face, dx, dy in (('U', 0, 18), ('D', 0, -18), ('L', 18, 0), ('R', -18, 0)):
            if busy(d):
                break
            if face != 'U':
                set_party(d, px + dx, py + dy)
                d.run(4)
            if z is not None and d.u8(0xE000 + 0x0B) != z:
                for k in range(3):
                    d.poke(0xE000 + 0x200 * k + 0x0B, z)
                d.run(2)
            d.run(3, face)
            d.tap('A', 12); d.run(20); d.sync()
            if not busy(d):
                d.tap('B', 12); d.run(20); d.sync()
        talked = busy(d)
        mash(d)
        d.sync()
        fl1 = d.peek(0xCF00, 256)
        moved = ['%02X %X->%X' % (i, fl0[i] & 15, fl1[i] & 15) for i in range(256) if fl0[i] != fl1[i]]
    cur['actions'].append('%s: talked to the person at %d,%d on %s (%s)%s; flags %s' % (
        why, tx, ty, mname(here), how, '' if talked else ' NO SCENE', ', '.join(moved) or 'none'))
    if how != 'on foot':
        cur['help'].append('%s to the person at %d,%d on %s' % (how, tx, ty, mname(here)))
    note('  talk %d,%d on %s (%s): %s; flags %s' % (tx, ty, mname(here), how, 'scene' if talked else 'no scene', ', '.join(moved) or 'none'))
    return talked


def do_setter(srv, pg, d, here, w, cur, s):
    if 'cell' in w:
        with srv.lock:
            fl0 = d.peek(0xCF00, 256)
            cs = cells_of(d, w['cell'])
            if not cs:
                cur['actions'].append('the arrow\'s cell %02X on %s is not on the map now' % (w['cell'], mname(here)))
                note('  cell %02X not on %s' % (w['cell'], mname(here)))
                return
            hx, hy = pos(d)
            cx, cy = min(cs, key=lambda c: (c[0] * 16 + 8 - hx) ** 2 + (c[1] * 16 + 8 - hy) ** 2)
            how = 'on foot' if walk_to(d, cx * 16 + 8, cy * 16 + 8, budget=900, tol=4) else 'set down on it'
            if how != 'on foot' and not busy(d):
                set_party(d, cx * 16 + 8, cy * 16 + 8)
                d.run(4, 'D')
            d.run(30)
            mash(d)
            d.sync()
            fl1 = d.peek(0xCF00, 256)
            moved = ['%02X %X->%X' % (i, fl0[i] & 15, fl1[i] & 15) for i in range(256) if fl0[i] != fl1[i]]
        cur['actions'].append('stood on the arrow\'s cell %02X at %d,%d on %s (%s); flags %s' % (w['cell'], cx, cy, mname(here), how, ', '.join(moved) or 'none'))
        if how != 'on foot':
            cur['help'].append('set down on the cell %02X on %s' % (w['cell'], mname(here)))
        note('  cell %02X at %d,%d on %s (%s): flags %s' % (w['cell'], cx, cy, mname(here), how, ', '.join(moved) or 'none'))
    else:
        talk_to(srv, d, here, w['x'], w['y'], cur, 'the arrow\'s person')


if __name__ == '__main__':
    main()
