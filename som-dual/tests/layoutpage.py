#!/usr/bin/env python3
"""The Dual's layout of Dec 22 (Dual 0.53, `Claude Handoff\\DUAL LINK handoff.md` and its picture, without its AI and HINT
buttons: the small grid and the place's name are what is tapped for those), by real taps at page
pixels at the Duo's lower screen (640 x 480), the side panel (277 x 468), the Thor's lower screen (826 x 720) and 16:9 (1280 x
720), one size a process, side by side:
  MAP    1. Follow, Zoom and Exits at the top right (Tools on a page under 290 wide or where they don't fit), each 21 high or
            more, whole in the pane, apart from each other, LIVES HERE and the fight card, a finger's tap there theirs; Exits
            only where a way leads to another place;
         2. a drag puts Follow out, its tap lights it again at once; Zoom's tap goes round 1/2, 1/4, 1;
         3. Exits' tap names the ways in sight, each name in the pane and clear of the others, the buttons, LIVES HERE and the
            party; again, none; a band's own tap still names it with Exits off;
         4. the leader at the map's top right corner (poked) and at the save's own spot: never under a button;
  PARTY  5. NEXT SKILL's rows are the two best of every hero's weapons and magic that can still grow (from memory: owned, under
            8, under the forging's cap, the girl no Shade, the sprite no Lumina), in order; its SKILL opens the first's list; a
            poked tie keeps the game's order; nothing begun: no window but the pane still drawn;
  GEAR   6. Ready first's tap puts the forgeable weapons first and back again, each row its own weapon's numbers; the line's
            counts (several orbs over for one weapon: one upgrade, that many orbs; one of each: no s); none ready: no button and
            "No orbs waiting for Watts."; the table, ITEMS, the button and the line apart and in the pane;
  SKILL  7. the rows in order of the closest level, then the ones no one can raise, then the ones not found; each its own
            weapon's; the order kept under a finger and taken after it lifts; a level of 8 says MAX;
  the header has no Hint and no AI button (the place's name is the hint's tap), and no page or drawing errors;
  --link: the Link has none of it (no buttons, the old orders, "Watts can forge: ...").
Pictures (game art) to OUT under ..\\Renders. About 5 minutes, three parts at a time (JOBS).
    python3 tests/layoutpage.py OUT [--part WxH [--third 0-2] | --part link]
"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
A = sys.argv[1:]
PART = A[A.index('--part') + 1] if '--part' in A else None
OUT = A[0] if A and not A[0].startswith('--') else os.path.join(HERE, '..', '..', 'Renders', 'checks-0.53', 'layoutpage')
os.makedirs(OUT, exist_ok=True)
SIZES = ['640x480', '277x468', '826x720', '1280x720']
STATES = ['15_Pure_Land_s1', '7_The_Upper_Land_s3', 'op_potos_10-3', '9_Ice_Country_s1', '11_Empire_s1', '1_Potos_s1', '13_Lofty_Mountain_pt_2_s3']
WEAPONS = ['Gloves', 'Sword', 'Axe', 'Spear', 'Whip', 'Arrow', 'Boomerang', 'Javelin']
FLAG = [0, 1, 2, 3, 6, 7, 5, 4]                                   # a spirit's flag by the levels' order (app.js SPIRIT_FLAG)

if not PART:
    from concurrent.futures import ThreadPoolExecutor
    def part(job):                                                          # a third of the saves a process
        s, i = job; name = '%s.%d' % (s, i)
        with open(os.path.join(OUT, name + '.log'), 'w') as log:
            return name, subprocess.call([sys.executable, os.path.abspath(__file__), OUT, '--part', s] + (['--third', str(i)] if s != 'link' else []),
                                         stdout=log, stderr=subprocess.STDOUT)
    jobs, bad = [(s, i) for s in SIZES for i in range(3)] + [('link', 0)], 0
    with ThreadPoolExecutor(int(os.environ.get('JOBS', '3'))) as pool:      # a browser and a core each, 800 MB: all 13 at once can stall the PC
        for s, rc in pool.map(part, jobs):
            L = open(os.path.join(OUT, s + '.log')).read().splitlines()
            f = [x for x in L if x.startswith('FAIL')]
            print('%-10s %s' % (s, L[-1] if L else 'no output'), flush=True)
            for x in f[:12]: print('   ' + x[:400])
            if rc and not f: print('   ' + '\n   '.join(L[-6:]))
            bad += bool(rc)
    print('layoutpage: %d parts failed' % bad)
    sys.exit(bad > 0)

from page_live_server import Server  # noqa: E402
LINK = PART == 'link'
if '--third' in A: STATES = STATES[int(A[A.index('--third') + 1])::3]
W0, H0 = (640, 480) if LINK else map(int, PART.split('x'))
fails, n_ok = [], 0


def check(ok, what):
    global n_ok
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if ok: n_ok += 1
    else:
        fails.append(what)
        try: print('     lately: ' + recent()[:3000], flush=True)
        except Exception: pass


def inside(b, v): return b[0] >= v[0] and b[1] >= v[1] and b[0] + b[2] <= v[0] + v[2] and b[1] + b[3] <= v[1] + v[3]
def meet(a, b): return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]
def mid(r): return r[0] + r[2] / 2.0, r[1] + r[3] / 2.0


srv = Server(link=LINK, opts={'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on'})
with srv.browser([(W0, H0)]) as pages:
    _, _, pg = pages[0]
    J = lambda s: pg.evaluate(s)
    L = lambda: J('__som.layout()')
    # what the page did lately, printed with a failure: each change of its state and taps as drawn, and each press and lift
    J("""(function () { var last = '', log = window.__log = [], put = function (s) { log.push(Math.round(performance.now()) + ' ' + s); if (log.length > 60) log.shift(); };
      ['pointerdown', 'pointerup', 'pointercancel'].forEach(function (n) { document.addEventListener(n, function (e) { put(n + ' ' + Math.round(e.clientX) + ',' + Math.round(e.clientY)); }, true); });
      (function f() { var i = __som.info(), t = __som.layout().tools, s = [i.door, i.doorDrawn, i.quiet, i.stale, i.drawErr].map(function (x) { return x ? 1 : 0; }).join('') + ' ' + (t ? t.btns.length : '-') + ' '
        + __som.hits().map(function (h) { return h[4]; }).join('/'); if (s !== last) { put(s); last = s; } requestAnimationFrame(f); })(); })()""")
    recent = lambda: J("Math.round(performance.now()) + ' now | ' + window.__log.slice(-14).join(' | ')")

    def win(x, y):
        r = J("(function () { var r = document.getElementById('c').getBoundingClientRect(), i = __som.info(); return [r.left, r.top, r.width, r.height, i.W, i.H]; })()")
        return r[0] + x * r[2] / r[4], r[1] + y * r[3] / r[5]

    def tap(b):
        pg.mouse.click(*win(*mid(b))); pg.wait_for_timeout(140); frames()

    def frames():
        """Two more of the page's frames drawn (a machine busy with other tests draws late)."""
        J('new Promise(function (r) { requestAnimationFrame(function () { requestAnimationFrame(function () { setTimeout(r, 40); }); }); })')

    def reads(a, n):
        """Until the page has the game's bytes at a as they stand (its reads come once a second at the slowest), and drew them."""
        for _ in range(40):
            if list(J('Array.prototype.slice.call(__som.peek(%d, %d))' % (a, n))) == peek(a, n): break
            pg.wait_for_timeout(100)
        pg.wait_for_timeout(120); frames()

    def show(tab, ms=260):
        J("__som.set('sel', null); __som.set('tab', %r)" % tab); pg.wait_for_timeout(ms); frames()

    def peek(a, n=1):
        with srv.lock: return list(srv.d.peek(a, n))

    def poke(a, *v):
        with srv.lock: srv.d.poke(a, *v)

    def gains():
        """What can still grow, from the game's memory: [(exp, char, mag, id)] in the game's order, and each row's best."""
        forged, had = peek(0xCFB0, 8), [x != 0xFF for x in peek(0xCC54, 8)]
        sp = [peek(0xCFA8 + f)[0] > 0 for f in FLAG]
        joined = J('__som.S.chars.map(function (c) { return !!c.joined; })')
        out, best = [], {(m, r): (-1 if (sp[r] if m else had[r]) else -2) for m in (0, 1) for r in range(8)}
        for k in range(3):
            if not joined[k]: continue
            b = 0xE000 + 0x200 * k
            wl, we, ml, me = peek(b + 0x1C0, 4), peek(b + 0x1D0, 8), peek(b + 0x1C4, 4), peek(b + 0x1D8, 8)
            for m in (0, 1):
                for r in range(8):
                    lv = (ml if m else wl)[r >> 1]; lv = lv & 15 if r & 1 else lv >> 4
                    if m: ok = k and sp[r] and (k, r) not in ((1, 6), (2, 7)) and lv < 8
                    else: ok = had[r] and lv < 8 and lv < forged[r] + 1
                    if not ok: continue
                    e = (me if m else we)[r]
                    out.append((e, k, bool(m), r)); best[(m, r)] = max(best[(m, r)], e)
        return out, best

    def order(m, best): return sorted(range(8), key=lambda r: (-best[(m, r)], r))

    for st in STATES:
        _, mp = srv.load_state(st); pg.wait_for_timeout(1300)
        calm = 0                                  # on this save's map and drawing it, four looks running: a busy machine's page
        for _ in range(60):                       # notices the load late, and goes quiet then
            calm = calm + 1 if J('(function () { var i = __som.info(); return !(i.door || i.doorDrawn || i.quiet || i.stale) && __som.S.map === %d; })()' % mp) else 0
            if calm == 4: break
            pg.wait_for_timeout(120)
        t = '%s %s' % (PART, st)
        J("__som.set('pref', ['mapExits', false]); __som.set('pref', ['gearReady', false]); __som.set('tools', false); __som.set('lives', false); __som.set('exit', null); __som.set('zoom', 0.5)")
        pane = J('__som.scroll()')['pane']
        # ---- MAP
        show('map', 500)
        l = L(); T = l['tools']
        if LINK:
            check(T is None and not l['exits'], '%s: no buttons on MAP' % t)
        else:
            pane = J('__som.scroll()')['pane']
            bands = (J('__som.exits()') or {'bands': []})['bands']
            hits = J('__som.hits()')

            def boxes(T, what):
                rs = [b['r'] for b in T['btns']]
                lives = [h[:4] for h in J('__som.hits()') if h[4] in ('lives tab', 'lives card')]
                bad = [b['s'] for b in T['btns'] if not inside(b['r'], pane) or b['r'][3] < 21 or b['r'][2] < 36]
                bad += [b['s'] + ' over' for i, b in enumerate(T['btns']) if any(meet(b['r'], q) for q in rs[i + 1:] + lives)]
                got = [(b['s'], J('__som.hitAt(%r, %r)' % mid(b['r']))) for b in T['btns']]
                bad += ['%s taps %s' % g for g in got if g[1] != 'other']
                if bad: bad.append(J('(function () { var i = __som.info(); return JSON.stringify([i.door, i.doorDrawn, i.quiet, i.stale, i.lookAt && Date.now() - i.lookAt, Date.now() - __som.drawn().mapAt, __som.hits().map(function (h) { return h[4]; })]); })()'))
                check(not bad, '%s: %s: %s whole, apart and tappable %s' % (t, what, [b['s'] for b in T['btns']], bad))
            check(T is not None, '%s: MAP has its buttons' % t)
            if not T: continue
            boxes(T, 'MAP')
            W = l['W']
            if W < 290: check(T['fold'] and [b['s'] for b in T['btns']] == ['Tools'], '%s: folded into Tools on a page %d wide' % (t, W))
            pg.screenshot(path=os.path.join(OUT, '%s_%s_map.png' % (PART, st)))
            if T['fold']:
                tap(T['btns'][0]['r']); T = L()['tools']; boxes(T, 'Tools open')
                check(len(T['btns']) >= 3, '%s: a tap on Tools opens them' % t)
                if len(T['btns']) < 3: continue
            by = lambda n: next((b for b in L()['tools']['btns'] if b['s'] == n), None)
            check(by('Follow')['on'] and by('Zoom') is not None, '%s: Follow lit, Zoom there' % t)
            # a drag puts Follow out; a tap takes it up
            cx, cy = pane[0] + pane[2] * 0.4, pane[1] + pane[3] * 0.85
            x, y = win(cx, cy); pg.mouse.move(x, y); pg.mouse.down()
            for i in range(8): pg.mouse.move(x - 6 * i, y - 5 * i); pg.wait_for_timeout(16)
            pg.mouse.up(); pg.wait_for_timeout(120)
            off = by('Follow')['on']; tap(by('Follow')['r'])
            check(not off and by('Follow')['on'] and L()['follow'], '%s: Follow out after a drag, lit again by a tap' % t)
            zs = []
            for _ in range(3): tap(by('Zoom')['r']); zs.append(L()['z'])
            check(zs == [0.25, 1, 0.5], '%s: Zoom goes round %s' % (t, zs))
            for z in (0.5, 1, 0.25):
                J("__som.set('zoom', %r)" % z); pg.wait_for_timeout(450)
                bands = (J('__som.exits()') or {'bands': []})['bands']; e = by('Exits')
                if z == 0.5: named = J('__som.exits()') is not None and e is not None
                if not e:
                    check(not bands, '%s: no Exits at %sx, and no way to another place' % (t, z)); continue
                check(not L()['exits'], '%s at %sx: no names with Exits off' % (t, z))
                # a way never lost under the buttons: a 22 px square of its box answers to it (or to a way beside it)
                lost = J("""(function () { return (__som.exits() || { bands: [] }).bands.filter(function (b) { var r = b.r, x, y, i, j;
                  if (r[2] < 22 || r[3] < 22) return false;
                  for (y = r[1]; y + 22 <= r[1] + r[3]; y += 2) for (x = r[0]; x + 22 <= r[0] + r[2]; x += 2) { var ok = true;
                    for (i = 0; ok && i <= 21; i += 7) for (j = 0; ok && j <= 21; j += 7) { var t = __som.hitAt(x + i + 0.5, y + j + 0.5); if (t === 'other' || t === 'zoom' || t === 'none') ok = false; }
                    if (ok) return false; }
                  return true; }).map(function (b) { return [b.s, b.r]; }); })()""")
                check(not lost, '%s at %sx: every way has room for a finger clear of the buttons %s' % (t, z, lost))
                tap(e['r']); pg.wait_for_timeout(120)
                l = L(); N = l['exits'] or []; T = l['tools']
                party = [q[:4] for q in J('__som.drawn().mapParty').values() if q] if z >= 0.5 else []
                rs = [n['r'] for n in N] + [b['r'] for b in T['btns']] + [h[:4] for h in J('__som.hits()') if h[4] == 'lives tab']
                bad = [n['s'] for i, n in enumerate(N) if not inside(n['r'], pane) or any(meet(n['r'], q) for q in rs[:i] + rs[i + 1:])]
                own = [b for b in bands if not any(meet(b['r'], x['r']) for x in T['btns'])]
                check(by('Exits')['on'] and not bad and set(n['s'] for n in N) <= set(b['s'] for b in bands) and (N or not own),
                      '%s at %sx: Exits names %s of the ways %s, clear of each other and the buttons %s' % (t, z, [n['s'] for n in N], [b['s'] for b in bands], bad))
                if z == 0.5: pg.screenshot(path=os.path.join(OUT, '%s_%s_exits.png' % (PART, st)))
                tap(by('Exits')['r'])
                check(not by('Exits')['on'] and not L()['exits'], '%s at %sx: again, none' % (t, z))
                free = [b for b in bands if J('__som.hitAt(%r, %r)' % mid(b['r'])) == b['key']]
                if free:
                    tap(free[0]['r']); n = J('__som.exits()')['name']
                    check(bool(n) and n['s'] == free[0]['s'], '%s at %sx: a way\'s own tap names it, Exits off' % (t, z))
                    J("__som.set('exit', null)")
            # the leader under no button: here, and poked to the map's top right corner
            lead = J('__som.S.leader'); b = 0xE000 + 0x200 * lead; was = peek(b + 2, 4)
            mw, mh = peek(0xC0, 2), None; right = (mw[0] | mw[1] << 8) - 24
            for where in ('here', 'top right'):
                if where != 'here': poke(b + 2, right & 255, right >> 8, 40, 0)
                for z in (0.5, 1):
                    J("__som.set('zoom', %r)" % z); pg.wait_for_timeout(1500 if where != 'here' else 900)
                    p = J('__som.drawn().mapParty[%d]' % lead); T = L()['tools']
                    if not p or not T: continue
                    # his feet and body (a pose's box has clear sides)
                    body = [p[0] + p[2] * 0.25, p[1] + p[3] * 0.2, p[2] * 0.5, p[3] * 0.7]
                    check(not any(meet(body, q['r']) for q in T['btns']), '%s: the leader %s at %sx clear of the buttons (the view %d past the edge)' % (t, where, z, T['side']))
                    if where != 'here' and z == 0.5: pg.screenshot(path=os.path.join(OUT, '%s_%s_corner.png' % (PART, st)))
            poke(b + 2, *was); J("__som.set('tools', false); __som.set('zoom', 0.5)")
        # ---- PARTY
        out, best = gains()
        top2 = sorted([o for o in out if o[0] > 0], key=lambda o: -o[0])[:2]
        show('party'); l = L(); n = l['next']
        fight = J('Date.now() - __som.drawn().fightAt < 400')
        if LINK: check(n is None, '%s: no NEXT SKILL' % t)
        elif n:
            got = [(r['exp'], r['k'], r['mag'], r['id']) for r in n['rows']]
            check(got == top2[:len(got)] and got, '%s: NEXT SKILL %s, the closest in memory %s' % (t, got, top2))
            check(inside(n['box'], pane) and inside(n['btn'], n['box']) and all(r['right'] <= n['box'][0] + n['box'][2] for r in n['rows']), '%s: NEXT SKILL whole in the pane' % t)
            pg.screenshot(path=os.path.join(OUT, '%s_%s_party.png' % (PART, st)))
            tap(n['btn']); l = L()
            check(l['tab'] == 'skill' and l['skillTab'] == ('magic' if got[0][2] else 'weapons'), '%s: its SKILL opens %s (the tab %s, the first row %s)' % (t, l['skillTab'], l['tab'], got[0]))
            # a tie: the game's order (the hero, then weapons before magic)
            c0 = [o for o in out if o[1] == got[0][1] and not o[2]][:2]
            if len(c0) == 2:
                b = 0xE000 + 0x200 * c0[0][1] + 0x1D0; keep = [peek(b + o[3])[0] for o in c0]
                for o in c0: poke(b + o[3], 99)
                out2 = [o for o in gains()[0] if o[0] > 0]; want = sorted(out2, key=lambda o: -o[0])[:2]
                show('party', 1400); n = L()['next']
                check(n and [(r['exp'], r['k'], r['mag'], r['id']) for r in n['rows']] == want[:len(n['rows'])], '%s: a tie in the game\'s order %s' % (t, want))
                for o, v in zip(c0, keep): poke(b + o[3], v)
        else: check(fight or not top2 or W0 == 826, '%s: no NEXT SKILL (%s)' % (t, 'a fight' if fight else 'nothing begun' if not top2 else 'no room under three rows'))
        # ---- GEAR
        was = peek(0xCFB0, 16)
        for case in ('here', 'one', 'spare', 'none'):
            fo, fd = was[:8], was[8:]
            if case == 'one': fd = [f + (i == 6 and f < 8) for i, f in enumerate(fo)]
            elif case == 'spare': fo = [min(f, 5) for f in fo]; fd = [f + {2: 3, 7: 1}.get(i, 0) for i, f in enumerate(fo)]
            elif case == 'none': fd = fo[:]
            poke(0xCFB0, *(fo + fd)); show('gear', 200); reads(0xCFB0, 16)
            can = [i for i in range(8) if fd[i] > fo[i]]; G = L()['gear']; words = G['words']
            say = '%s: GEAR %s' % (t, case)
            rows = lambda G: all(r['forged'] == fo[r['id']] and r['found'] == fd[r['id']] and r['name'] == WEAPONS[r['id']] and r['can'] == (r['id'] in can) for r in G['rows'])
            check(G['order'] == list(range(8)) and rows(G), '%s: the game\'s order, each its own numbers' % say)
            if LINK:
                check(G['btn'] is None and (words is None or ' '.join(words).startswith('Watts can forge' if can else 'No orbs') or 'Gold names' in ' '.join(words)), '%s: the Link\'s own line %s' % (say, words)); continue
            orbs = sum(fd[i] - fo[i] for i in can)
            if not can:
                check(G['btn'] is None and (words is None or ' '.join(words) == 'No orbs waiting for Watts.'), '%s: no button, %s' % (say, words)); continue
            hits = {h[4]: h[:4] for h in J('__som.hits()')}
            two = J('__som.info().H') - pane[1] - pane[3]          # (the tabs' strip)
            s1 = '' if len(can) == 1 else 's'; s2 = '' if orbs == 1 else 's'
            forms = [['Watts', '%d upgrade%s ready' % (len(can), s1), '%d orb%s' % (orbs, s2)], ['Watts', '%d ready' % len(can), '%d orb%s' % (orbs, s2)], ['%d ready' % len(can), '%d orb%s' % (orbs, s2)]]
            check(words in forms or (words is None and pane[3] < 165), '%s: the line %s' % (say, words))
            if not G['btn']: check(pane[3] < 165, '%s: no room for the button only on a low pane (%d)' % (say, pane[3])); continue
            parts = [J('__som.box("orbs")'), J('__som.box("bag")'), G['btn'], G['foot']]; parts = [p for p in parts if p]
            check(all(inside(p, pane) for p in parts) and not any(meet(p, q) for i, p in enumerate(parts) for q in parts[i + 1:]), '%s: the table, ITEMS, the button and the line in the pane and apart %s' % (say, parts))
            tap(G['btn']); G2 = L()['gear']
            check(G2['order'] == can + [i for i in range(8) if i not in can] and rows(G2), '%s: Ready first %s' % (say, [WEAPONS[i] for i in G2['order']]))
            if case in ('here', 'spare'): pg.screenshot(path=os.path.join(OUT, '%s_%s_gear_%s.png' % (PART, st, case)))
            tap(G2['btn']); check(L()['gear']['order'] == list(range(8)), '%s: again, the game\'s order' % say)
        poke(0xCFB0, *was); reads(0xCFB0, 16)
        # ---- SKILL
        for which, m in (('weapons', 0), ('magic', 1)):
            J("__som.set('tab', 'party')"); pg.wait_for_timeout(1700)
            J("__som.set('skillTab', %r)" % which); show('skill', 300)
            best = gains()[1]; R = J('__som.drawn().skill.wins')[which]['rows']; ids = [r['id'] for r in R]
            want = list(range(8)) if LINK else order(m, best)
            check(ids == want and (m or [r['name'] for r in R] == [WEAPONS[i] for i in ids]), '%s: SKILL %s in order %s %s' % (t, which, [r['name'] for r in R], [best[(m, i)] for i in ids]))
            if not LINK:
                cells = [c for r in R for c in r['cells']]
                check(all(bool(c['max']) == (c['lv'] >= 8) for c in cells), '%s: SKILL %s: MAX at 8 alone' % (t, which))
                pg.screenshot(path=os.path.join(OUT, '%s_%s_skill_%s.png' % (PART, st, which)))
        if not LINK and best:
            # the order under a finger: the last raisable weapon poked to 99% while the glass is held
            J("__som.set('tab', 'party')"); pg.wait_for_timeout(1700); J("__som.set('skillTab', 'weapons')"); show('skill', 300)
            out, best = gains(); ids = [r['id'] for r in J('__som.drawn().skill.wins').get('weapons')['rows']]
            can = [(ids.index(o[3]), o) for o in out if not o[2]]
            if can and max(can)[0] > 0:
                o = max(can)[1]; b = 0xE000 + 0x200 * o[1] + 0x1D0 + o[3]; v = peek(b)[0]
                x, y = win(pane[0] + pane[2] / 2, pane[1] + pane[3] * 0.6)
                pg.mouse.move(x, y); pg.mouse.down(); poke(b, 99); pg.wait_for_timeout(700)
                held = [r['id'] for r in J('__som.drawn().skill.wins').get('weapons')['rows']]
                pg.mouse.up(); pg.wait_for_timeout(700)
                soon = [r['id'] for r in J('__som.drawn().skill.wins').get('weapons')['rows']]
                pg.wait_for_timeout(1500); after = [r['id'] for r in J('__som.drawn().skill.wins').get('weapons')['rows']]
                check(held == ids and soon == ids and after == order(0, gains()[1]) and after != ids, '%s: SKILL held still under a finger, then %s first' % (t, WEAPONS[after[0]]))
                poke(b, v)
        # ---- the header
        lab = [h[4] for h in J('__som.hits()')]
        check(not any(x in ('Hint', 'AI', 'HINT') for x in lab), '%s: no Hint and no AI button' % t)
        e = J('__som.info().drawErr'); check(not e, '%s: no drawing error %s' % (t, e or ''))
check(not srv.errors, 'no page errors %s' % srv.errors[:3])
srv.close()
print('%s: %d ok, %d failed' % (PART, n_ok, len(fails)))
sys.exit(len(fails) > 0)
