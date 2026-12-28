#!/usr/bin/env python3
"""The story played by the hint alone, headless: from the beginning, following each hint and nothing else, to find the steps
that are missing or unclear (2026-12-03; written again on Dec 26 for the table of 86 steps and the way the page finds by
itself).

The Link page runs beside the Dual's own core (page_live_server, the Dual's bridge). The bot reads the hint as a player does and
goes where MAP's green arrow points, nowhere else:
  - on foot, square by square, by the game's own rule for walking (the map in memory), cutting what is in the way;
  - there it does what stands there asks for: steps on it, talks (of a question's answers the one the hint is after: the event
    is read ahead; then the others, one a visit), walks into it, strikes it, casts at a crystal orb, crosses a whip post with
    the whip, fights; monsters and bosses are ended by setting their HP to 0, a boss that stands on by its own rules;
  - at a cannon it asks for the place the hint names; where Flammie is next, it is set down at the landing the hint names
    (tests/hint_fly.py flies there for real).
The weapon the line asks for is put in the leader's hand (the axe for the plants, the whip once there are posts): the game loads
it at the next door, as after the ring.
After each door the way has to be the rest of the one before; where it isn't, that is noted (TURNED).
Every help is logged (HELP): set down where it couldn't walk, an event started by hand, a flag set by
hand when even that did nothing, a jump to the next save point past a step that can't be done in its time.
OUT gets notes.txt, steps.json and, at each new step, pictures of the hint's two pages and MAP and a state stepNN.st (game art:
keep OUT under ..\\Renders).
    python3 tests/hintplay.py OUT [--start newgame/river_free] [--last N] [--steptime S] [--until HH:MM] [--page DIR]
                              [--poke F=V,...] [--shots]
--start: a save's state (states/srm), another by its folder (opening/op_pit_10-6) or a .st file (a run's stepNN.st).
"""
import contextlib, io, json, os, re, sys, time
from collections import deque
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools', 're'))
import page_live_server as pls  # noqa: E402
from dualdrive import Drive, W  # noqa: E402
with contextlib.redirect_stdout(io.StringIO()):
    import hintroute as HR  # noqa: E402  (builds the door graph; prints a line)
import hint_steps as HS  # noqa: E402
from story_order import ORDER  # noqa: E402

args = [a for i, a in enumerate(sys.argv[1:]) if not a.startswith('--') and (not sys.argv[i].startswith('--') or sys.argv[i] == '--shots')]
OUT = args[0]
os.makedirs(OUT, exist_ok=True)


def opt(name, default):
    return sys.argv[sys.argv.index('--' + name) + 1] if '--' + name in sys.argv else default


START, UNTIL, LAST = opt('start', 'newgame/river_free'), opt('until', ''), int(opt('last', '99'))
STEPTIME, SHOTS = float(opt('steptime', '150')), '--shots' in sys.argv
BOSS0 = 84 + 3                 # kinds from here on are bosses (the page's fight card: names.enemies.length + 3)
PROJ = os.path.join(HERE, '..', '..')
PAGEDIR = opt('page', os.path.join(PROJ, 'som-link', 'page'))   # --page: a copy of the page with other steps (proposals)
pls.PAGE = PAGEDIR
STEPS = HS.table(PAGEDIR)
MAPS = {int(k, 16): v for k, v in re.findall(r'0x([0-9a-fA-F]+):\s*"([^"]*)"', open(os.path.join(PAGEDIR, 'maps.js'), encoding='utf-8').read())}
NOTES = open(os.path.join(OUT, 'notes.txt'), 'a', encoding='utf-8')
T0 = time.time()
rom, w16 = HR.rom, HR.w


def mname(m):
    return '%d %s' % (m, MAPS.get(m, '?')) if m is not None else '-'


def note(*a):
    line = '[%4.0fs] %s' % (time.time() - T0, ' '.join(str(x) for x in a))
    print(line, flush=True)
    NOTES.write(line + '\n'); NOTES.flush()


def past_deadline():
    if not UNTIL:
        return False
    h, m = map(int, UNTIL.split(':'))
    now = time.localtime()
    return now.tm_hour * 60 + now.tm_min >= h * 60 + m


# ------------------------------------------------------------------ the game (call with srv.lock held)
def lead_k(d):
    b = d.u8(0xD9) & 7
    return 0 if b & 1 or not b else 1 if b & 2 else 2


def pos(d, k):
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
            if d.u16(b + 0x190):
                d.poke(b + 0x190, 0, 0)


def foes(d):
    out, blk = [], d.peek(0xE600, 0x200 * 12)
    for i in range(12):
        o = 0x200 * i
        u = lambda a: blk[o + a] | blk[o + a + 1] << 8
        s = lambda a: u(a) - 0x10000 if u(a) > 0x7FFF else u(a)
        kind, hp, mx = blk[o + 0x180], u(0x182), u(0x184)
        if not blk[o] or kind >= 0x80 or not mx or mx > 30000 or not 0 < hp <= mx:
            continue
        out.append({'k': i + 3, 'kind': kind, 'x': u(2), 'y': u(4), 'on': -32 <= s(0x20) < 288 and -32 <= s(0x22) < 256})
    return out


# the edges a slanting wall leaves open (walk byte 2 $14-$17), as steps out of the square
SLANT = {4: ((0, -1), (1, 0)), 5: ((-1, 0), (0, 1)), 6: ((1, 0), (0, 1)), 7: ((-1, 0), (0, -1))}
# the step a strong current (walk byte 2 $38-$3F: a waterfall) stops, by the way it runs: up, down, left, right
AGAINST = ((0, 1), (0, -1), (1, 0), (-1, 0))


class Ground:
    """The map in memory as the leader can walk it: the game's rule ($C0:D74F-$D88C, $01:BBE3), as hint.js flood has it."""

    def __init__(s, d):
        s.L = []
        for n in (0, 1):
            mw, mh = d.u16(0xC0 + 4 * n) >> 4, d.u16(0xC2 + 4 * n) >> 4
            if not (0 < mw <= 128 and 0 < mh <= 128):
                mw = mh = 0
            s.L.append((mw, mh, d.peek(0x10000 + d.u16(0xC8 + 2 * n), 128 * mh) if mh else b'', d.peek(0x1B800 + 0x400 * n, 1024)))

    def at(s, n, x, y):
        """(walk byte 0, whether a weapon clears it away)"""
        mw, mh, g, b = s.L[n]
        if not (0 <= x < mw and 0 <= y < mh):
            return 3, False
        a = 4 * g[y * 128 + x]
        cut = b[a] & 7 == 3 and not b[a + 1] and b[a + 2] != 0
        return (b[a] & 0xF8 if cut else b[a]), cut

    def edges(s, n, x, y):
        """The steps a slanting wall on this square allows, or None where there's none."""
        mw, mh, g, b = s.L[n]
        if not (0 <= x < mw and 0 <= y < mh):
            return None
        a = 4 * g[y * 128 + x]
        return SLANT.get(b[a + 2] & 7) if b[a] & 7 != 3 and not b[a] & 8 and b[a + 2] >> 4 == 1 else None

    def against(s, n, x, y):
        """The step off this square that a waterfall there stops, or None."""
        mw, mh, g, b = s.L[n]
        if not (0 <= x < mw and 0 <= y < mh):
            return None
        a = 4 * g[y * 128 + x]
        return AGAINST[b[a + 2] & 3] if b[a] & 7 != 3 and b[a + 2] >> 4 == 3 and b[a + 2] & 8 else None

    def slants(s):
        """The squares cut by a slanting wall: the leader slides along them, so he goes round where he can."""
        return {(x, y) for y in range(s.L[0][1]) for x in range(s.L[0][0]) if s.edges(0, x, y)}

    def flood(s, x, y, bits, bad=()):
        s.dist, s.prev, s.first = {}, {}, {}
        q = deque()

        def push(k, frm, dd):
            if k in s.prev or (frm is not None and k[1:3] in bad):
                return
            s.prev[k] = frm
            if k[1:3] not in s.dist:
                s.dist[k[1:3]] = dd; s.first[k[1:3]] = k
            q.append((k, dd))
        for n in ((bits >> 7) & 1, 1 - (bits >> 7 & 1)):
            for ox, oy in ((0, 0), (0, 1), (0, -1), (1, 0), (-1, 0), (0, 2)):
                v, _ = s.at(n, x + ox, y + oy)
                if v & 7 != 3:
                    push((n, x + ox, y + oy, 1 if v & 8 else 0, 0 if v & 8 or v & 7 > 2 else v & 7), None, 0)
                    break
            if q:
                break
        while q:
            (n, cx, cy, b3, lv), dd = q.popleft()
            out, fall = s.edges(n, cx, cy), s.against(n, cx, cy)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if out and (dx, dy) not in out or (dx, dy) == fall:
                    continue
                v, _ = s.at(n, cx + dx, cy + dy)
                t = v & 7
                if t == 3 or (t in (1, 2) and lv and lv != t):
                    continue
                into = s.edges(n, cx + dx, cy + dy)
                if into and (-dx, -dy) not in into:
                    continue
                push((n if b3 or not v & 8 else 1 - n, cx + dx, cy + dy, 1, 0) if v & 8 else (n, cx + dx, cy + dy, 0, t if t < 3 else lv), (n, cx, cy, b3, lv), dd + 1)
        return s

    def path(s, goal):
        k, out = s.first[goal], []
        while k is not None:
            out.append(k); k = s.prev[k]
        return out[::-1]


def ground(d, bad=()):
    k = lead_k(d)
    x, y = pos(d, k)
    return Ground(d).flood(x >> 4, y >> 4, d.u8(0xE00B + 0x200 * k), bad)


def end_fight(d, all_of_them=False):
    """Every monster on the screen (or of the map) to 0 HP (tests only; they fall by themselves within a second), a boss after a few
    swings; True where there were any."""
    fs = [f for f in foes(d) if f['on'] or all_of_them]
    if not fs:
        return False
    boss = any(f['kind'] >= BOSS0 for f in fs)
    for i in range(6 if boss else 0):
        d.tap('B', 14)
    for f in fs:
        d.poke(0xE000 + 0x200 * f['k'] + 0x182, 0, 0)
    for i in range(6 if boss else 0):
        d.tap('B', 14)
    d.run(70); d.sync(); heal(d)
    return True


def end_boss(d, limit=1500):
    """A boss that 0 HP by hand didn't end: every part of it on 1 HP, walked up to and struck, so the game's own blow ends it."""
    here, t, k = d.u16(0xDC), 0, lead_k(d)
    while t < limit and not busy(d) and d.u16(0xDC) == here:
        fs = [f for f in foes(d) if f['kind'] >= BOSS0]
        if not fs:
            return True
        heal(d)
        for f in fs:
            d.poke(0xE000 + 0x200 * f['k'] + 0x182, 1, 0)
        x, y = pos(d, k)
        f = min(fs, key=lambda f: abs(f['x'] - x) + abs(f['y'] - y))
        dx, dy = f['x'] - x, f['y'] - y
        b = ('R' if dx > 0 else 'L') if abs(dx) > abs(dy) else ('D' if dy > 0 else 'U')
        d.run(3 if abs(dx) + abs(dy) < 48 else 14, b)
        d.tap('B', 30); d.sync(); t += 40
    return busy(d) or d.u16(0xDC) != here


def drop_near(d, k):
    """The monsters within five squares of the leader to 0 HP as they walk by."""
    x, y = pos(d, k)
    for f in foes(d):
        if f['kind'] < BOSS0 and abs(f['x'] - x) < 80 and abs(f['y'] - y) < 80:
            d.poke(0xE000 + 0x200 * f['k'] + 0x182, 0, 0)


DIR = {(1, 0): 'R', (-1, 0): 'L', (0, 1): 'D', (0, -1): 'U'}


def shunned(d, goals):
    """The squares somebody on their way elsewhere walks round: other doors, switches and what else a step sets off."""
    sq = [(x, y, w16(a)) for x, y, a in trigger_squares(d, d.u16(0xDC))]
    mine = {v for x, y, v in sq if (x, y) in goals}
    return {(x, y) for x, y, v in sq if v not in mine and v not in (0, 0x6D8, 0x780, 0x781)}


WHY = ['']                                          # where and why the last walk gave up


def walk(d, goals, budget=0):
    """On foot to the nearest of these squares by the shortest way. 'there', 'left' (a scene began or the map changed), '' where it
    can't (WHY says where). What a weapon clears away is struck; monsters near are ended. The leader is a box, 14 px wide and 11 high: beside walls he
    stands 6 to 8 px from a square's left edge and 4 to 10 from its top (measured), so he goes down the middle of narrow ways."""
    here, k, used, bad, goals, best, stuck = d.u16(0xDC), lead_k(d), 0, set(), set(goals), 1 << 30, 0
    shun, slant = shunned(d, goals), Ground(d).slants() - goals
    while True:
        if d.u16(0xDC) != here or busy(d):
            return 'left'
        for soft in (shun | slant, slant, shun, set()):  # where there's no way round them, over them
            gr = ground(d, bad | soft)
            can = [g for g in goals if g in gr.dist]
            if can:
                break
        if not can:
            WHY[0] = 'no way from %s%s' % (tuple(v >> 4 for v in pos(d, k)), ' round %s' % sorted(bad) if bad else '')
            return ''
        path = gr.path(min(can, key=lambda g: gr.dist[g]))
        budget = budget or 1500 + 40 * len(path)
        if used > budget:
            WHY[0] = 'too long, at %s' % (tuple(v >> 4 for v in pos(d, k)),)
            return ''
        if len(path) < best:
            best, stuck = len(path), 0
        else:
            stuck += 1
            if stuck > 2 and len(path) > 1:
                bad.add(path[1][1:3]); stuck = 0
                if len(bad) > 10:
                    WHY[0] = 'stopped at %s, blocked: %s' % (tuple(v >> 4 for v in pos(d, k)), sorted(bad))
                    return ''
        drop_near(d, k); heal(d)
        blocked = slid = False
        wall = lambda n, x, y: gr.at(n, x, y)[0] & 7 == 3
        for i, (n, tx, ty, _, _) in enumerate(path[:16]):
            if i == 0 and len(path) > 1:
                continue
            px, py = path[i - 1][1:3] if i else (tx, ty)
            last, up, still, since = i == len(path) - 1, py != ty, 0, used
            slim = last or any(wall(n, x + (s if up else 0), y + (0 if up else s)) for x, y in ((tx, ty), (px, py)) for s in (1, -1))
            while used <= budget:
                if d.u16(0xDC) != here or busy(d):
                    return 'left'
                x, y = pos(d, k)
                ox, oy = x - tx * 16, y - ty * 16
                if (4 <= ox <= 10 and 3 <= oy <= 10) if last else (0 <= ox < 16 and 3 <= oy <= 12 if up else 3 <= ox <= 12 and 0 <= oy < 16):
                    break
                side = (6 <= ox <= 8 if up else 4 <= oy <= 9) if slim else (0 <= ox < 16 if up else 0 <= oy < 16)
                horiz = up != side if still % 4 != 3 else up == side      # in line first, then on; now and then the other way
                gap = 7 - ox if horiz else 7 - oy
                if not gap:
                    horiz = not horiz
                    gap = 7 - ox if horiz else 7 - oy
                b = ('R' if gap > 0 else 'L') if horiz else ('D' if gap > 0 else 'U')
                f = max(1, min(10, abs(gap) // 2))
                d.run(f, b); d.sync(); used += f
                still = still + 1 if pos(d, k) == (x, y) else 0
                nx, ny = pos(d, k)
                slid = (nx >> 4, ny >> 4) not in ((px, py), (tx, ty)) and i > 0
                if slid:                                 # along a slanting wall: the way from here again
                    break
                if still > 10 or used - since > 70:
                    blocked = True
                    break
            if blocked or slid or used > budget:
                break
        if blocked:
            x, y = pos(d, k)
            if gr.at(n, tx, ty)[1] or gr.at(n, x >> 4, y >> 4)[1]:      # a bush, grass, a rock, or in one: struck, with a weapon that cuts
                if held(d) not in (1, 2):
                    x, y = pos(d, k)
                    for i in range(3):
                        d.poke(0xE1E3 + 0x200 * i, 18, 2); d.poke(0xE1E8 + 0x200 * i, 18)
                    lift(d, here, x >> 4, y >> 4, n); used += 60
                    continue
                for _ in range(3):
                    d.run(2, b); d.tap('B', 40)
                d.sync()
            elif still > 10:
                d.run(40); d.sync()                      # knocked down, an ally or somebody in the way: it passes
            used += 40
        elif len(path) <= 16 and used <= budget and not slid:
            return 'there'


SPIRITS = ('Gnome', 'Undine', 'Salamando', 'Sylphid', 'Lumina', 'Shade', 'Luna', 'Dryad')
# the spells the lines name for an orb: who casts it (2 the sprite, 1 the girl), the spirit, its place in the ring
SPELLS = {'Earth Slide': (2, 0, 0), 'Freeze': (2, 1, 0), 'Fireball': (2, 2, 0), 'Exploder': (2, 2, 1), 'Air Blast': (2, 3, 0), 'Lucent Beam': (1, 4, 1)}
STYLES = ('A', 'RA', 'RRA', 'B', 'DA', 'LA', 'DDA', 'RB')      # how a scene is pressed through, one a visit


def held(d):
    """The kind of weapon in the leader's hand: what the game's events ask for (+$1E4) and what is swung (+$068), or -1 where the two
    differ (a poke the game hasn't taken up yet)."""
    b = 0xE000 + 0x200 * lead_k(d)
    return d.u8(b + 0x1E4) if d.u8(b + 0x1E4) == d.u8(b + 0x68) else -1


def arm(d, kind):
    """The leader's weapon (0 gloves, 1 sword, 2 axe, 3 spear, 4 whip ..), as if picked from the ring: the game loads it at the
    next door."""
    if held(d) != kind:
        b = 0xE000 + 0x200 * lead_k(d)
        d.poke(b + 0x1E3, 9 * kind, kind); d.poke(b + 0x1E8, 9 * kind)


# ------------------------------------------------------------------ the events, read ahead (hint.js evOps and play)
LEN = [1] * 0x10 + [2] * 0x20 + [3, 3, 3, 3, 3, 1, 3, 3, 2, 4, 4, 2, 2, 1, 1, 1, 5, 5, 3, 3, 1, 1, 1, 1, 4, 4, 4, 4, 4, 4, 4, 1]
OPS = {}


def script(ev):
    """An event's commands: [(command, the place of its operand, the answers a text offers)]."""
    if ev in OPS:
        return OPS[ev]
    base, i, out = 0x090000 if ev < 0x400 else 0x0A0000, ev & 0x3FF, []
    a = w16(base + 2 * i)
    end = w16(base + 2 * (i + 1)) if i < 0x3FF else a + 2
    while a < end:
        o = base + a
        op, n, k = rom[o], 0, 0
        if op >= 0x50:
            while True:
                c = rom[o + n]
                if c == 0x7D:
                    while rom[o + n] != 0x7E:
                        n += 1
                    n += 1
                elif c >= 0x50:
                    k += c == 0x5A
                    n += 2 if c in (0x57, 0x59, 0x5A, 0x5C) else 1
                else:
                    break
        elif op == 0x2D:
            n = 4 if rom[o + 1] in (5, 6) or 0x80 <= rom[o + 1] < 0x90 else 2
        else:
            n = LEN[op]
        out.append((op, o + 1, k)); a += n
    OPS[ev] = out
    return out


def runs(ev, fl):
    """Every way the event can go from these flags: [(the answers given, {flag: value}, the map it leads to or None)]."""
    out, seen, left = [], set(), [20000]

    def past(ops, i):
        z = ops[i][1] + 1 if i < len(ops) else 0
        while i < len(ops) and ops[i][1] - 1 < z:
            i += 1
        return i

    def go(e, i, ret, ch, to, said):
        while left[0] > 0:
            left[0] -= 1
            ops, jump = script(e), False
            if i >= len(ops) or not ops[i][0] or (ops[i][0] == 2 and not ret):
                return out.append((said, ch, to))
            op, a, q = ops[i]
            i += 1
            k = rom[a]
            if op == 2:
                (e, i), jump = ret, True
            elif op == 0x42:
                if not rom[a + 1] >> 4 <= ch.get(k, fl[k]) & 15 <= rom[a + 1] & 15:
                    i = past(ops, i)
            elif op in (0x38, 0x3B, 0x3C) or 0x49 <= op <= 0x4E:
                go(e, past(ops, i), ret, dict(ch), to, said)
            elif op in (0x29, 0x2A, 0x30):
                ch[k] = rom[a + 1] & 15 if op == 0x30 else (ch.get(k, fl[k]) + (1 if op == 0x29 else 15)) & 15
            elif 0x18 <= op < 0x1C:
                to = w16(0x083000 + 4 * ((op & 3) << 8 | k)) & 0x1FF
            elif op == 0x1D and 0x20 <= k < 0x40:                 # a cannon's flight: where it comes down
                x, y = rom[0x067C82 + 4 * k] >> 4, rom[0x067C83 + 4 * k] >> 4
                to = w16(0x067780 + 3 * (((y & 12) | x >> 2) * 16 + (y & 3) * 4 + (x & 3))) & 0x1FF
            elif 0x10 <= op < 0x18 or 0x20 <= op < 0x28:
                t = (op & 7) << 8 | k
                if op >= 0x20:
                    ret = (e, i)
                if t < 0x800:
                    e, i, jump = t, 0, True
            elif q:                                               # two bytes an answer, backing out first
                for n in range(q):
                    go(e, i, ret, dict(ch), to, said + (n,))
                    i = past(ops, i)
                said += (q,)
            if jump:
                key = (e, i, ret, to, said, tuple(sorted(ch.items())))
                if key in seen:
                    return
                seen.add(key)
    go(ev, 0, None, {}, None, ())
    return out


def reply(d, want):
    """A question's window is up ($A170 5A): its cursor ($A200) to the answer wanted, 1 the first, and B; 0 backs out by Y."""
    for _ in range(8):
        d.sync()
        if not want or d.u8(0xA200) == want - 1:
            break
        d.tap('R', 14)
    d.tap('B' if want else 'Y', 8)
    for _ in range(12):
        d.run(6); d.sync()
        if d.u8(0xA170) != 0x5A:
            break


def mash(d, style=0, limit=2400, plan=()):
    """Through a scene while the player has no control, the party kept alive. A question gets the plan's next answer (`runs`); without
    one, the first or the second by the style, the other after three (Luka asks again and again)."""
    used, i, plan, asked = 20, 0, list(plan), 0
    d.run(20)
    while used < limit:
        d.sync()
        if not busy(d):
            d.run(6); d.sync()                           # not only between two parts of it
            if not busy(d):
                return used
        heal(d)
        if d.u8(0xA170) == 0x5A and d.u8(0xD0):
            reply(d, plan.pop(0) if plan else 1 + (style + asked // 3) % 2)
            asked += 1; used += 60; i += 1
            continue
        for b in STYLES[(style if i < 60 else i // 20) % len(STYLES)]:
            d.tap(b, 8); used += 9
        if i % 8 == 7:
            d.tap('B' if i % 16 == 7 else 'T', 8)
        d.run(14); used += 14
        i += 1
    return used


# ------------------------------------------------------------------ helps
def words_of(m):
    """[(trigger value, the ROM place of its word)], the entry event's word left out."""
    head = rom[0x080000 + w16(0x087000 + 2 * m) + 3]
    a, tb = 0x080000 + w16(0x084000 + 2 * m), 0xC0 - (head & 3)
    n = (w16(0x084000 + 2 * (m + 1)) - w16(0x084000 + 2 * m)) // 2
    first = 1 if head & 4 else 0
    return [(tb + i - first, a + 2 * i) for i in range(first, n)] if 0 < n < 0x200 else []


def trigger_squares(d, m):
    """The live map's squares that start something: [(x, y, the ROM place of the word)]"""
    word, out = dict(words_of(m)), []
    for mw, mh, g, _ in Ground(d).L:
        out += [(x, y, word[g[y * 128 + x]]) for y in range(mh) for x in range(mw) if g[y * 128 + x] in word]
    return out


def set_party(d, px, py):
    for k in range(3):
        d.poke(0xE000 + 0x200 * k + 2, px & 255, px >> 8, py & 255, py >> 8)


def by_word(d, word, done):
    """A trigger word of our own on the map's trigger squares, and the party stood on the nearest one: the game itself then
    starts it. On a map with none a square under the leader is made one for the moment. True once done() says so."""
    m, k = d.u16(0xDC), lead_k(d)
    sq = trigger_squares(d, m)
    if not sq:
        return by_square(d, word, done)
    hx, hy = pos(d, k)
    sq.sort(key=lambda c: (c[0] * 16 + 8 - hx) ** 2 + (c[1] * 16 + 8 - hy) ** 2)
    places = sorted(set(c[2] for c in sq))
    for a in places:
        d.cmd('rompoke %x %02x %02x' % (a, word & 255, word >> 8))
    ok = False
    for x, y, _ in sq[:1] + sq[len(sq) // 2:len(sq) // 2 + 1]:
        for b in 'DULR':
            set_party(d, x * 16 + 8, y * 16 + 8)
            d.run(4, b); d.run(70); d.sync()
            ok = done()
            if ok:
                break
        if ok:
            break
    for a in places:
        d.cmd('rompoke %x %02x %02x' % (a, rom[a], rom[a + 1]))
    return ok


def by_square(d, word, done):
    """by_word where the map has no trigger square: the leader's own square gets the first trigger value, and that value our word."""
    m, k = d.u16(0xDC), lead_k(d)
    head = rom[0x080000 + w16(0x087000 + 2 * m) + 3]
    a, v = 0x080000 + w16(0x084000 + 2 * m) + (2 if head & 4 else 0), 0xC0 - (head & 3)
    x, y = pos(d, k)
    at = [0x10000 + d.u16(0xC8 + 2 * n) + (y >> 4) * 128 + (x >> 4) for n in (0, 1) if d.u16(0xC2 + 4 * n)]
    old = [d.u8(p) for p in at]
    d.cmd('rompoke %x %02x %02x' % (a, word & 255, word >> 8))
    for p in at:
        d.poke(p, v)
    ok = False
    for b in 'DULR':
        set_party(d, x, y)
        d.run(4, b); d.run(70); d.sync()
        ok = done()
        if ok:
            break
    d.cmd('rompoke %x %02x %02x' % (a, rom[a], rom[a + 1]))
    if d.u16(0xDC) == m:
        for p, o in zip(at, old):
            d.poke(p, o)
    return ok


def lift(d, m, tx, ty, layer=0, kind=0x80):
    """The party taken to square (tx, ty) of map m through a door record of our own, so the game itself sets the camera and the
    people. Gives the map reached."""
    here = d.u16(0xDC)
    n = 0x3F0
    d.cmd('rompoke %x %02x %02x %02x %02x' % (0x083000 + 4 * n, m & 255, tx << 1 | m >> 8 & 1, ty << 1 | layer, kind))
    x0 = pos(d, lead_k(d))
    by_word(d, 0x800 + n, lambda: d.u16(0xDC) != here or (here == m and d.u8(0xE6) != 0x0F))
    d.run(150); d.sync()
    d.cmd('rompoke %x %s' % (0x083000 + 4 * n, ' '.join('%02x' % v for v in rom[0x083000 + 4 * n:0x083000 + 4 * n + 4])))
    return d.u16(0xDC)


SAVE_STEPS = None


def save_steps():
    """Each save point's step, by loading it in a driver of its own."""
    global SAVE_STEPS
    if SAVE_STEPS is None:
        e = Drive()
        SAVE_STEPS = []
        for st, nt in ORDER:
            e.load(os.path.join(W, 'states', 'srm', st + '.st')); e.run(5); e.sync()
            s = HS.step_of(e.peek(0xCF00, 256), STEPS)
            SAVE_STEPS.append([st, s['n'] if s else 99, nt])
        e.close()
    return SAVE_STEPS


# the page's copy of the flags and of who stands on the map
SEEN = "[Array.from(__som.peek(0xCF00, 256)), [3,4,5,6,7,8,9,10,11,12,13,14].map(function (k) { return [__som.peek(0xE000 + k * 512, 1)[0], __som.peek(0xE180 + k * 512, 1)[0]]; })]"


# ------------------------------------------------------------------ the run
class Play:
    def __init__(s, srv, pg):
        s.srv, s.d, s.pg = srv, srv.d, pg
        s.cur, s.out, s.tries, s.last = None, {}, {}, None
        s.held = 0

    def help(s, what):
        s.cur['help'].append(what)
        note('  HELP', what)

    def hint(s):
        return s.pg.evaluate('__somHint.state()')

    def look(s, step):
        """The page's hint once it has caught up with the game: this step, this map, the leader's place, the squares read; the same twice."""
        h, t, was = None, time.time(), None
        while time.time() - t < 5:
            seen, h = s.pg.evaluate('[' + SEEN + ', __somHint.state()]')
            with s.srv.lock:
                here, p, sky = s.d.u16(0xDC), pos(s.d, lead_k(s.d)), s.d.u8(0x105) == 0x4B
                b = busy(s.d) and not sky
                now = [list(s.d.peek(0xCF00, 256)), [[s.d.u8(0xE000 + 0x200 * k), s.d.u8(0xE180 + 0x200 * k)] for k in range(3, 15)]]
            if b:
                return None
            if sky and h['step'] == step['n'] and h['sky'] and h['path'] and seen[0] == now[0]:
                return h
            # (while a door is being taken the page keeps its picture and its words, and what the hook works out isn't shown)
            if h['step'] == step['n'] and h['map'] == here and not h['wait'] and h['door'] != 'held' and h['lead'] == list(p) and h['path'] and seen == now:
                if h['aim'] or h['sky'] or (h['kinds'] and h['kinds'][0] == 'fly') or time.time() - t > 2.5:
                    now = json.dumps([h[k] for k in ('path', 'kinds', 'here', 'link', 'press')] + [h['aim'] and [h['aim']['x'], h['aim']['y']]])
                    if now == was:
                        return h
                    was = now
            s.pg.wait_for_timeout(120)
        return h

    def shown(s, secs=0.13):
        """The page gets to see the game as it stands (a scene, a load, control taken), as it would beside somebody playing. Lock held."""
        d = s.d
        for _ in range(15):                                  # a door at a map's edge changes the number half a second before the load
            if not d.u8(0xE1) or d.u8(0xE6) != 0x0F:
                break
            d.run(4); d.sync()
        s.srv.lock.release(); time.sleep(secs); s.srv.lock.acquire()

    def new_step(s, step, here, fl):
        if s.cur is not None:
            s.close()
        s.cur = {'n': step['n'], 'line': step['line'], 'from': mname(here), 'doors': [], 'did': [], 'help': [], 'turned': [], 'flags': []}
        s.t, s.tries, s.last, s.fl = time.time(), {}, None, fl
        note('== step %d (%s >= %s) "%s", from %s' % (step['n'], step['f'], step['v'], step['line'], mname(here)))
        with s.srv.lock:
            s.d.save(os.path.join(OUT, 'step%02d.st' % step['n']))
        if SHOTS:
            for name, js in (('a_first', '__somHint.forget(); __somHint.open()'), ('b_second', '__somHint.reveal()'),
                             ('c_map', "__som.set('overlay', null); __somHint.showMap(true); __som.set('tab', 'map')")):
                s.pg.evaluate(js); s.pg.wait_for_timeout(1200 if name == 'c_map' else 300)
                s.pg.screenshot(path=os.path.join(OUT, 'step%02d_%s.png' % (step['n'], name)))
        s.pg.evaluate("__som.set('overlay', null); __som.set('tab', 'map'); __somHint.showMap(true)")

    def close(s, stuck=False):
        s.cur['secs'], s.cur['stuck'] = round(time.time() - s.t, 1), stuck
        s.out[s.cur['n']] = s.cur
        json.dump(s.out, open(os.path.join(OUT, 'steps.json'), 'w'), indent=1)

    def run(s):
        d = s.d
        while True:
            if past_deadline():
                return note('== the time set (%s) is up' % UNTIL)
            with s.srv.lock:
                d.sync()
                if busy(d) and d.u8(0x105) != 0x4B:
                    s.shown()
                    mash(d)
                    s.held += 1
                    if s.held == 12 and s.cur:               # a scene that doesn't end: what it looks like, and its state
                        note('  a scene goes on and on on %s ($D0 %02X)' % (mname(d.u16(0xDC)), d.u8(0xD0)))
                        d.shot(os.path.join(OUT, 'held%02d.png' % s.cur['n'])); d.save(os.path.join(OUT, 'held%02d.st' % s.cur['n']))
                    if s.cur is None or time.time() - s.t < STEPTIME:
                        continue
                s.held = 0
                fl, here = d.peek(0xCF00, 256), d.u16(0xDC)
                if d.u16(0xCC6A) < 1000 and not d.u8(0xCC6C):
                    d.poke(0xCC6A, 0x88, 0x13)           # 5,000 GP: the bot sells nothing
            step = HS.step_of(fl, STEPS)
            if step is None or step['n'] > LAST:
                if s.cur is not None:
                    s.close()
                return note('== past step %d: done' % LAST if step else '== no step left: done')
            if s.cur is None or step['n'] != s.cur['n']:
                s.new_step(step, here, fl)
            for f in range(256):
                if fl[f] & 15 != s.fl[f] & 15:
                    s.cur['flags'].append('%02X %X>%X' % (f, s.fl[f] & 15, fl[f] & 15))
            s.fl = fl
            with s.srv.lock:                                 # the weapon the lines ask for: the axe for the plants, later the whip
                if fl[0x14] & 15 >= 6 and step['n'] < 18 or step['n'] >= 20:
                    arm(d, 4 if step['n'] >= 20 else 2)
            if time.time() - s.t > STEPTIME:
                nxt = [x for x in save_steps() if x[1] > step['n']]
                s.close(stuck=True)
                note('  STUCK on step %d%s' % (step['n'], ': jump to %s (%s), step %d' % (nxt[0][0], nxt[0][2], nxt[0][1]) if nxt else ''))
                if not nxt or nxt[0][1] > LAST:
                    return note('== stop')
                s.srv.load_state(nxt[0][0]); s.cur = None
                s.pg.wait_for_timeout(1200)
                continue
            with s.srv.lock:
                boss = [f for f in foes(d) if f['on'] and f['kind'] >= BOSS0]
                if boss:
                    (end_boss if s.cur.get('fights', 0) > 1 else end_fight)(d); mash(d)
            if boss:
                s.cur['fights'] = s.cur.get('fights', 0) + 1
                if s.cur['fights'] % 6:
                    continue
            h = s.look(step)
            if h is None:
                continue
            s.act(step, h, here, fl)

    # -------------------------------------------------------------- one move by the hint
    def act(s, step, h, here, fl):
        d, path = s.d, h['path']
        if not path:
            s.cur['did'].append('NO WAY on %s' % mname(here))
            note('  NO WAY from %s' % mname(here))
            with s.srv.lock:
                got = lift(d, h['goal']['to'][0], 16, 16)
            return s.help('no way from %s: taken to %s' % (mname(here), mname(got)))
        if s.last and s.last[0] == h['goal']['f'] and len(s.last[1]) > 1 and here == s.last[1][1] and path != s.last[1][1:]:
            s.cur['turned'].append('%s, then %s' % (s.last[1], path))
            note('  TURNED: the way was %s, now %s' % (s.last[1], path))
        s.last = (h['goal']['f'], path)
        if h['sky']:
            return s.land(h)
        if not h['here'] and h['kinds'][0] == 'fly':
            i = h['spot']['i']
            o = 0x067780 + 3 * i
            m, x, y = (255, 21, 50) if h['spot'].get('fort') else (w16(o) & 0x1FF, rom[o + 1] >> 1, rom[o + 2] >> 1)
            with s.srv.lock:
                got = lift(d, m, x, y, rom[o + 2] & 1)
            s.cur['doors'].append('Flammie to %s' % mname(got))
            note('  "%s" On Flammie to %s' % (h['words'], mname(got)))
            if got != m:
                s.help('the landing %d on %s not reached: on %s' % (i, mname(m), mname(got)))
            return
        aim = h['aim']
        key = json.dumps([here, h['here'], aim and aim['way'] and {k: v for k, v in aim['way'].items() if k in ('cell', 'rec', 'hit', 'back', 'link', 'foe')}])
        n = s.tries[key] = s.tries.get(key, 0) + 1
        if not aim:
            with s.srv.lock:
                d.run(60)
                f = foes(d)
            if n % 4 == 0:
                s.look_around(here)
            return note('  here, nothing to point at (monsters %s): %s' % ([x['kind'] for x in f], json.dumps({k: h.get(k) for k in ('map', 'lead', 'here', 'path', 'goal', 'kinds', 'link', 'spot', 'shut', 'press', 'regs', 'back', 'words')}))) if n == 1 else None
        way, sq = aim['way'], (aim['x'] >> 4, aim['y'] >> 4)
        plans = s.answer(h, here, way, fl)
        plan = plans[(n - 1) % len(plans)] if plans else ()
        with s.srv.lock:
            if n > 3:
                did = s.by_hand(step, h, here, way, n)
            elif 'foe' in way:
                did = s.beat()
            elif 'link' in way:
                did = s.over(way['link'], sq)
            elif way.get('cell') is not None or way.get('back'):
                did = s.step_on(sq, n)
            elif way.get('hit') is not None:
                did = s.strike(sq, n)
            else:
                did = s.meet(here, way, (aim['x'], aim['y'] + 8), n)
            d.sync()
            if busy(d):
                s.shown()
            mash(d, n - 1, plan=plan)
            got, f2 = d.u16(0xDC), d.peek(0xCF00, 256)
        moved = ['%02X %X>%X' % (i, fl[i] & 15, f2[i] & 15) for i in range(256) if fl[i] & 15 != f2[i] & 15]
        line = '"%s" %s at %s on %s%s%s' % (h['words'], did, sq, mname(here), '; now ' + mname(got) if got != here else '', '; ' + ', '.join(moved) if moved else '')
        (s.cur['doors'] if got != here else s.cur['did']).append(line)
        note('  ' + line)

    def answer(s, h, here, way, fl):
        """The answers the hint is after, where what stands there asks something, the shortest talk first: those that move the story on or
        lead to the next place."""
        ev = way.get('ev')
        if way.get('cell') is not None:
            ev = next((w16(a) for v, a in words_of(here) if v == way['cell']), None)
        elif way.get('rec') is not None:
            ev = w16(0x080000 + w16(0x087000 + 2 * here) + 8 + 8 * way['rec'] + 6) & 0xFFF
        if not ev or ev >= 0x800:
            return []
        f, nxt = h['goal']['f'], h['path'][1] if len(h['path']) > 1 else None
        good = [said for said, ch, to in runs(ev, fl) if ch.get(f, fl[f]) & 15 > fl[f] & 15 or (nxt is not None and to == nxt)]
        return sorted(set(good), key=lambda g: (len(g), g)) if all(good) else []       # no question on the way there: any will do

    def beat(s):
        """The monsters MAP points at before a way out counts: all of the room's."""
        for _ in range(8):
            if not end_fight(s.d, True):
                break
        return 'beat the monsters'

    def step_on(s, sq, n):
        """A door, a square with an event or a small room's way out: walked onto, else set down on it."""
        d, k = s.d, lead_k(s.d)
        near = [sq] + [(sq[0] + x, sq[1] + y) for x, y in DIR]
        r = walk(d, [sq]) or walk(d, near[1:])
        if r == 'there':
            x, y = pos(d, k)
            to = (sq[0] - (x >> 4), sq[1] - (y >> 4))
            here = d.u16(0xDC)
            for b in ([DIR[to]] if to in DIR else ['D', 'U', 'L', 'R']):
                for _ in range(13):
                    d.run(2, b); d.sync()
                    if busy(d) or d.u16(0xDC) != here:
                        break
                if busy(d):
                    s.shown()
                d.run(30); d.sync()
                if busy(d) or d.u16(0xDC) != here:
                    break
        elif not r:
            set_party(d, sq[0] * 16 + 8, sq[1] * 16 + 8)
            d.run(4, 'DULR'[n % 4]); d.run(60)
            s.help('set down on the square %s (%s)' % (sq, WHY[0]))
        return 'stepped on it' if r == 'left' else 'stepped on it (%s)' % (r or 'no way')

    def sides(s, sq, far=3):
        """The squares in line with this one that can be stood on, and the way to face from each: the nearest to it first."""
        gr, c = ground(s.d), []
        for r in range(1, far + 1):
            c += sorted((r, gr.dist[(sq[0] - x * r, sq[1] - y * r)], (sq[0] - x * r, sq[1] - y * r), b) for (x, y), b in DIR.items()
                        if (sq[0] - x * r, sq[1] - y * r) in gr.dist)
        return [e[2:] for e in c]

    def beside(s, sq, far=3):
        return (s.sides(sq, far) or [None])[0]

    def who(s, kind, at):
        """Where the person, thing or monster of this kind nearest to a place is now, or None."""
        d, c = s.d, []
        for k in range(3, 15):
            b = 0xE000 + 0x200 * k
            if d.u8(b) and d.u8(b + 0x180) == kind:
                x, y = d.u16(b + 2), d.u16(b + 4)
                c.append((abs(x - at[0]) + abs(y - at[1]), x, y))
        return min(c)[1:] if c else None

    def go_beside(s, sq, far=3):
        at = s.beside(sq, far)
        if at and walk(s.d, [at[0]]):
            return at[1]
        set_party(s.d, *((at[0][0] * 16 + 8, at[0][1] * 16 + 8) if at else (sq[0] * 16 + 8, sq[1] * 16 + 26)))
        s.d.run(4)
        s.help('set down beside %s (%s)' % (sq, WHY[0] if at else 'nowhere to stand in line with it'))
        return at[1] if at else 'U'

    def strike(s, sq, n):
        """What is struck: from two squares off, or the third straight below (a skull high on a wall); the whip only from the third
        (tests, Dec 26: every weapon at every one of them), so it is put away first."""
        if held(s.d) == 4:
            s.take(2)
        low, whip = (sq[0], sq[1] + 3), held(s.d) == 4
        third = [e for e in s.sides(sq, 3) if abs(e[0][0] - sq[0]) + abs(e[0][1] - sq[1]) == 3]
        if whip and third and walk(s.d, [third[0][0]]):
            b = third[0][1]
        else:
            b = 'U' if not s.beside(sq, 2) and low in ground(s.d).dist and walk(s.d, [low]) else s.go_beside(sq, 2)
        for _ in range(4):
            s.d.run(3, b); s.d.tap('B', 60)
        return 'struck it'

    def take(s, kind):
        """The three's weapons of this kind (2 axe, 4 whip), taken up through a door to the very place they stand on."""
        d = s.d
        x, y = pos(d, lead_k(d))
        for k in range(3):
            d.poke(0xE1E3 + 0x200 * k, 9 * kind, kind); d.poke(0xE1E8 + 0x200 * k, 9 * kind)
        lift(d, d.u16(0xDC), x >> 4, y >> 4, d.u8(0xE00B + 0x200 * lead_k(d)) >> 7)

    def over(s, link, sq):
        """A whip post: up to it with the whip in hand, then a swing toward the other one. A rope: stepped on. A spring: walked into."""
        d = s.d
        if link.get('spring'):
            dx, dy = ((0, 0), (0, -1), (1, 0), (-1, 0))[link['spring']]
            r = walk(d, [(sq[0] - dx, sq[1] - dy)])
            if not r:
                s.help('no way to the spring at %s (%s)' % (sq, WHY[0]))
            was = pos(d, lead_k(d))
            for _ in range(8):
                d.run(6, DIR[dx, dy]); d.sync()
                if busy(d):
                    break
            for _ in range(60):
                d.run(6); d.sync()
                if not busy(d):
                    break
            now = pos(d, lead_k(d))
            if abs(now[0] - was[0]) + abs(now[1] - was[1]) < 60:
                s.help('the spring at %s did nothing' % (sq,))
            return 'into the spring'
        if not link['whip']:
            return s.step_on(sq, 1) + ' (a rope)'
        m = d.u16(0xDC)
        posts = [(x, y) for x, y, a in trigger_squares(d, m) if w16(a) == 0x6D8]
        far = [p for p in posts if min(abs(p[0] - sq[0]), abs(p[1] - sq[1])) <= 1 and 4 <= max(abs(p[0] - sq[0]), abs(p[1] - sq[1])) <= 7]
        if far:
            q = min(far, key=lambda p: abs(p[0] - sq[0]) + abs(p[1] - sq[1]))
            dx, dy = (q[0] > sq[0]) - (q[0] < sq[0]), (q[1] > sq[1]) - (q[1] < sq[1])
            side = abs(q[0] - sq[0]) >= abs(q[1] - sq[1])
            gone = lambda: (pos(d, lead_k(d))[0] // 16 - sq[0]) * dx >= 3 if side else (pos(d, lead_k(d))[1] // 16 - sq[1]) * dy >= 3
            near = [(sq[0] - dx, sq[1])] if side else [(sq[0], sq[1] - dy)]
            if held(d) != 4:                                 # the whip from the ring, beside the post: a bush on the way wants the axe
                walk(d, near); s.take(4)
            if walk(d, [sq]) or walk(d, near):
                b = ('R' if dx > 0 else 'L') if side else ('D' if dy > 0 else 'U')
                for _ in range(3):
                    for _ in range(40):                          # the post's own event, then the crossing
                        d.run(6); d.sync()
                        if not busy(d):
                            break
                    if gone() or d.u16(0xDC) != m:
                        return 'over the whip post to %s' % (q,)
                    d.run(3, b); d.tap('B', 4)
                    for _ in range(50):
                        d.run(6); d.sync()
                        if gone() and not busy(d):
                            break
                if gone():
                    return 'over the whip post to %s' % (q,)
            set_party(d, (q[0] + (dx if abs(q[0] - sq[0]) >= abs(q[1] - sq[1]) else 0)) * 16 + 8, (q[1] + (dy if abs(q[1] - sq[1]) > abs(q[0] - sq[0]) else 0)) * 16 + 8)
            d.run(30)
            s.help('over the whip post %s to %s by hand (in hand: %d; %s)' % (sq, q, held(d), WHY[0]))
        return 'over a whip post'

    def meet(s, here, way, at, n):
        """A person, a thing or a monster of the map's list: by what they are and how their event starts."""
        d = s.d
        o = 0x080000 + w16(0x087000 + 2 * here) + 8 + 8 * way['rec']
        kind, how, sq = rom[o + 5], rom[o + 7] >> 4, (at[0] >> 4, at[1] >> 4)
        if kind < 0x80 and kind != 0x55:
            gr = ground(d)
            near = min(gr.dist, key=lambda c: (abs(c[0] - sq[0]) + abs(c[1] - sq[1]), gr.dist[c])) if gr.dist else None
            if near and abs(near[0] - sq[0]) + abs(near[1] - sq[1]) <= 9:
                walk(d, [near])
            else:
                s.go_beside(sq, 6)
            for _ in range(4):
                if not end_fight(d):
                    break
            return 'fought kind %d' % kind
        if kind == 0x55:
            return s.cast_at(at, s.last[0])
        if n > 1:
            end_fight(d, True)                           # the monsters of the room first, wherever they are
        tried = set()
        for go in range(8):                              # people wander: up to where they are by now, from each side once
            p = s.who(kind, at) or at
            sq = (p[0] >> 4, p[1] >> 4)
            c = s.sides(sq)
            c = [e for e in c if (e[0][0] - sq[0], e[0][1] - sq[1]) not in tried] or c[:1]
            if c:
                q, b = c[0]
                tried.add((q[0] - sq[0], q[1] - sq[1]))
                r = walk(d, [q])
                now = s.who(kind, p) or p
                if not r or not busy(d) and (now[0] >> 4, now[1] >> 4) != sq:
                    tried.discard((q[0] - sq[0], q[1] - sq[1])) if r else None
                    continue
            else:
                b = s.go_beside(sq)
            for push in (3, 12):                         # faced and spoken to; then up against them, which starts what a touch starts
                for press in ((b, push), ('B', 2)):
                    if not busy(d):
                        d.run(press[1], press[0]); d.run(26); d.sync()
            if busy(d) or d.u16(0xDC) != here:
                break
        return 'met %02X (start %d)%s' % (kind, how, '' if busy(d) else ', no scene')

    def cast_at(s, at, f=None):
        """A crystal orb: the spells of the spirits the hint names, else each spirit's in turn, through the game's own ring (TAP TO
        CAST), until a flag of the story moves; a wrong spirit's makes the orb say which one it wants."""
        d = s.d
        best = min(range(3, 15), key=lambda k: abs(d.u16(0xE002 + 0x200 * k) - at[0]) + abs(d.u16(0xE004 + 0x200 * k) - at[1]) + (0 if d.u8(0xE180 + 0x200 * k) == 0x55 else 9999))
        s.go_beside((at[0] >> 4, at[1] >> 4), 4)
        fl, here = d.peek(0xCF00, 256), d.u16(0xDC)
        told = [v for n, v in SPELLS.items() if n in s.cur['line']]
        named = [i for i, n in enumerate(SPIRITS) if n in s.cur['line']]
        cast = []
        for flag in ([None] if told else named + [i for i in range(8) if i not in named]):
            for k, flag, place in told if told else [(k, flag, p) for k, p in ((2, 0), (1, 1), (2, 1), (1, 0), (1, 2), (2, 2))]:
                for i in (1, 2):
                    d.poke(0xE186 + 0x200 * i, 99, 99)
                if d.cmd('cast %d %d %d %d' % (k, flag, place, 0xE000 + 0x200 * best), True) != '1':
                    continue
                for _ in range(80):
                    d.run(10)
                    if d.cmd('caststate', True).split()[0] != '1':
                        break
                for _ in range(40):                          # the orb's answer comes a while after the spell
                    d.run(10); d.sync()
                    if busy(d) or d.u16(0xDC) != here:
                        break
                now = d.peek(0xCF00, 256)
                cast.append('%d/%d/%d' % (k, flag, place))
                if d.u16(0xDC) != here or any(now[i] & 15 != fl[i] & 15 for i in list(range(0x70)) + list(range(0xE8, 0xEF)) + ([f] if f is not None else [])):
                    return "cast %s's magic at the orb (hero %d, spell %d)" % (SPIRITS[flag], k, place + 1)
                if busy(d):                                  # the wrong one: the orb's words
                    mash(d)
                    break
        return 'cast at the orb, no spell worked (%s)' % ' '.join(cast)

    def by_hand(s, step, h, here, way, n):
        """Three visits did nothing: the event itself started from a trigger square of the map; then the flag moved on by hand."""
        d = s.d
        ev = way.get('ev')
        word = None
        if way.get('cell') is not None:
            word = next((w16(a) for v, a in words_of(here) if v == way['cell']), None)
        elif way.get('rec') is not None:
            word = w16(0x080000 + w16(0x087000 + 2 * here) + 8 + 8 * way['rec'] + 6) & 0xFFF
        elif ev:
            word = ev
        f, v = h['goal']['f'], d.u8(0xCF00 + h['goal']['f']) & 15
        if word is not None and n < 7:
            fl = d.peek(0xCF00, 256)
            by_word(d, word, lambda: busy(d) or d.u16(0xDC) != here or d.peek(0xCF00, 256) != fl)
            s.help('%03X started by hand on %s' % (word, mname(here)))
            return 'started by hand'
        if h['here']:
            d.poke(0xCF00 + f, v + 1)
            s.help('flag %02X set to %X by hand on %s' % (f, v + 1, mname(here)))
            return 'set by hand'
        got = lift(d, h['path'][1], 16, 16)
        s.help('taken to %s by hand' % mname(got))
        return 'taken on by hand'

    def look_around(s, here):
        """Nothing to point at and nothing happens: the map's event squares one after another, as somebody looking round would."""
        d = s.d
        with s.srv.lock:
            sq = [c for c in trigger_squares(d, here) if w16(c[2]) < 0x800]
            seen = set()
            for x, y, a in sq:
                if a in seen or busy(d) or d.u16(0xDC) != here:
                    continue
                seen.add(a)
                s.step_on((x, y), 0); mash(d)
        s.help('looked around %s (%d event squares)' % (mname(here), len(seen)))

    def land(s, h):
        """On Flammie: to the landing the hint names, by memory (tests/hint_fly.py does it by the page's arrow)."""
        import math
        d, sp = s.d, h['spot']
        wrap = lambda v: (v + 2048) % 4096 - 2048
        with s.srv.lock:
            was = None
            for i in range(900):
                fx, fy = d.u16(0xFA) & 4095, d.u16(0xFC) & 4095
                if i % 40 == 39:                         # after the Tree Palace's seed and the Grand Palace the game shows the globe
                    if was == (fx, fy):                  # with the new place marked, until B
                        d.run(8, 'B'); d.run(240); d.sync()
                    was = (fx, fy)
                gx, gy = (d.u16(0x128) & 4095, d.u16(0x12A) & 4095) if sp.get('fort') else sp['at']
                dx, dy = wrap(gx - fx), wrap(gy - fy)
                r = math.hypot(dx, dy)
                if d.u8(0x105) != 0x4B:
                    break
                if r < (50 if sp.get('fort') else 14):       # (the Pure Land's ground is 54 px across)
                    if sp.get('fort'):
                        d.run(12, 'A')
                        continue
                    d.run(60)                            # let go, he hangs still; then B held till he is down
                    for _ in range(70):
                        d.run(10, 'B')
                        if d.u8(0x105) != 0x4B:
                            break
                    break
                off = (math.atan2(-dx, -dy) / (2 * math.pi) * 1024 - (d.u16(0xF6) & 1023) + 512) % 1024 - 512
                d.run(12 if r > 150 else 4 if r > 60 else 2, ('U' if abs(off) < 30 else 'L' if off > 0 else 'R') + ('A' if sp.get('fort') else ''))
                if r <= 150:
                    d.run(30)
            d.run(300); d.sync()
            got = d.u16(0xDC)
        s.cur['doors'].append('flown to %s' % mname(got))
        note('  "%s" flown to %s' % (h['words'], mname(got)))


def main():
    srv = pls.Server()
    with srv.browser([(640, 480)]) as pages:
        pg = pages[0][2]
        d = srv.d
        with srv.lock:
            d.opt('dual_allies', 'on')
            d.load(START if START.endswith('.st') else os.path.join(W, 'states', START + '.st') if '/' in START else os.path.join(W, 'states', 'srm', START + '.st'))
            d.run(30); d.sync()
            for kv in filter(None, opt('poke', '').split(',')):          # --poke 35=7,24=8: event flags set at the start (tests)
                f, v = kv.split('=')
                d.poke(0xCF00 + int(f, 16), int(v, 16))
        pg.wait_for_timeout(1500)
        pg.evaluate("__som.set('tab', 'map')")
        p = Play(srv, pg)
        try:
            p.run()
        finally:
            if p.cur is not None and p.cur['n'] not in p.out:
                p.close(stuck=True)
    for e in srv.close()[:20]:
        note('PAGE ERROR', e)
    for n, c in sorted(p.out.items()):
        note('step %2d: %s, %3.0f s, %d doors, %s%s' % (n, 'STUCK' if c['stuck'] else 'done', c['secs'], len(c['doors']), 'by the hint alone' if not c['help'] else 'helps: ' + '; '.join(c['help'])[:150],
                                                     ' TURNED %d' % len(c['turned']) if c['turned'] else ''))


if __name__ == '__main__':
    main()
