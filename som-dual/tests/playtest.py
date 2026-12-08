#!/usr/bin/env python3
"""playtest.py: a long headless play on the desktop driver, WIDESCREEN on, with the Link page watching in both modes.
    python3 tests/playtest.py OUT [--frames N] [--states a,b,...] [--part I/N] [--lag] [--java] [--seed S] [--ws N]
--ws N (0.39): WIDESCREEN at N game pixels a side (default 72, 16:9; 40 is a 3:2 screen's).
--lag: the Link page's reads come back as RetroArch gives them (a block one poll late, dropped after 3 s unasked).
--java (Dec 4): the Link page's reads go through the Link app's own RetroArch.java (compiled from som-link/linkapp) to a
stand-in RetroArch over UDP (page_live_server.FakeRetroArch), with the game at real time; 1800 frames take 30 s a state.
--seed: a word added to each state's name to seed the bot, for a different play from the same states.
--drop P (Dec 4, with --java): the stand-in RetroArch loses that share of its replies (0.05 = 5%), as a weak link would.
The test states are played in order (by default all of them in states/srm, or every Nth from the Ith with --part).
Each state runs N frames (default 1800, 30 s of game time), driven by a bot:
  - it walks one way for a while, and turns when it is stuck;
  - it swings at monsters near the leader;
  - it opens and closes the ring now and then;
  - it talks its way out of dialogue, and loads the state again if the party falls.
The Link page watches it twice, on the lower screen (640 x 480): once as the Link runs it (RetroArch's reads, MAP from
the ROM) and once as the Dual does (video memory). Both start on MAP, and every 300 frames they turn to the next tab.
It checks:
  - every 20 frames, the pages: script errors, a draw error, quiet while the party can move (not counting the page's
    wait for fresh reads after a load, info().stale, up to 2 s: Dual 0.20 / Link 0.16), no fight card while a monster
    with HP is on the screen, and no MAP picture after the field has shown 3 s;
  - every 60 frames, the wide picture: band columns black while the game's screen beside them isn't, and a seam at the band's edge
    (the step across x 72 or 328 against the steps beside it; at --ws N, x N or 256 + N).
Output in OUT:
  - log.jsonl (a line a check), notes.txt (what was flagged, by state), summary.json;
  - pictures (game art, local only): the wide picture every 300 frames and at each flag, and the pages at each tab.
"""
import json, os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import page_live_server as pls  # noqa: E402
from dualdrive import W, read_ppm  # noqa: E402

a = sys.argv[1:]
OUT = a[0]
FR = int(a[a.index('--frames') + 1]) if '--frames' in a else 1800
SEED = a[a.index('--seed') + 1] if '--seed' in a else ''
STEP = 20
names = sorted(f[:-3] for f in os.listdir(os.path.join(W, 'states', 'srm')) if f.endswith('.st'))
names.sort(key=lambda s: (int(s.split('_')[0]), s))
if '--states' in a:
    names = a[a.index('--states') + 1].split(',')
if '--part' in a:
    i, n = map(int, a[a.index('--part') + 1].split('/'))
    names = names[i::n]
os.makedirs(OUT, exist_ok=True)
PIC = os.path.join(OUT, 'pics'); os.makedirs(PIC, exist_ok=True)
LOG = open(os.path.join(OUT, 'log.jsonl'), 'a')
NOTES = open(os.path.join(OUT, 'notes.txt'), 'a')
TABS = ['map', 'party', 'gear', 'skill']

JAVA = '--java' in a   # (Dec 4) the Link page through the Link app's own RetroArch.java and a stand-in RetroArch over
                       # UDP (page_live_server java=True), the game at real time (60 frames a second) so its pace is the app's
OPTS = {'dual_wide': 'on', 'dual_oc': 'on', 'dual_allies': 'on'}
if '--ws' in a:        # (0.39) WIDESCREEN fitted to another screen: N game pixels a side (40 on 3:2), as the app asks for it
    OPTS['bsnes_mode7_widescreen'] = a[a.index('--ws') + 1] + 'px'
srv = pls.Server(link=True, opts=OPTS, java=JAVA)
d = srv.d
DROP = float(a[a.index('--drop') + 1]) if '--drop' in a else 0.0
if DROP:
    assert JAVA, '--drop needs --java'
    srv.ra.drop = DROP
DUAL_MOCK =pls.MOCK % (srv.mock.split("var ROM = '")[1].split("'")[0], 'false')
if '--lag' in a and not JAVA:     # the Link page through RetroArch's way: a block a poll late, kept 3 s (page_live_server /memlag)
    srv.mock = srv.mock.replace("get('/mem?s='", "get('/memlag?s='")
    assert '/memlag' in srv.mock


def note(st, what):
    line = '%s: %s' % (st, what)
    print(line, flush=True)
    NOTES.write(line + '\n'); NOTES.flush()


def u16(b, o):
    return b[o] | b[o + 1] << 8


def s16(b, o):
    v = u16(b, o)
    return v - 65536 if v >= 32768 else v


def ram():
    """$00-$FF, $E000-$FDFF (the party and the objects) and $CC00 (the names), as the bot needs them."""
    with srv.lock:                          # the pages read the driver from the server's threads: one at a time
        blocks = d.mem('0:256,' + ','.join('%x:1024' % x for x in range(0xE000, 0xFE00, 1024)))
    p = [bytes.fromhex(x) for x in blocks.split(',')]
    return p[0], b''.join(p[1:])


def game(zp, obj):
    ctl = zp[0xD9]
    lead = 0 if ctl & 1 else 1 if ctl & 2 else 2 if ctl & 4 else -1
    g = {'map': u16(zp, 0xDC), 'ctl': ctl, 'lead': lead, 'ev': zp[0xD0], 'ring': zp[0x7D],
         'load': zp[0xE6] != 0x0F or zp[0xE4] != 1}
    g['field'] = g['map'] not in (0, 8) and lead >= 0 and obj[0] == 1
    g['locked'] = bool(ctl & 0x80) or g['ev'] != 0 or g['load']
    g['chars'] = []
    for k in range(3):
        b = k * 0x200
        g['chars'].append({'st': obj[b], 'x': u16(obj, b + 2), 'y': u16(obj, b + 4), 'sx': s16(obj, b + 0x20),
                           'sy': s16(obj, b + 0x22), 'hp': u16(obj, b + 0x182), 'max': u16(obj, b + 0x184)})
    foes = []
    for k in range(3, 15):
        b = k * 0x200
        sp, hp, mx = obj[b + 0x180], u16(obj, b + 0x182), u16(obj, b + 0x184)
        if sp >= 0xF0 or not mx or mx > 30000 or hp > mx or not hp:
            continue
        sx, sy = s16(obj, b + 0x20), s16(obj, b + 0x22)
        foes.append({'k': k, 'sp': sp, 'hp': hp, 'sx': sx, 'sy': sy, 'on': 0 <= sx < 256 and 0 <= sy < 224})
    g['foes'] = foes
    return g


def wide_check(path):
    """The wide picture's band columns and band edges. Returns (picture rows as RGB, black band columns beside a lit
    game column, the seams) with the seam as (x, the step across, the mean step beside)."""
    w, h, px = read_ppm(path)
    sq = 2 if w >= 512 else 1               # the core doubles every row (dual_hx): 800 at 16:9, 672 at 3:2 (0.39; was >= 700)
    W2 = w // sq

    def at(x, y):
        i = (y * w + x * sq) * 3
        return px[i], px[i + 1], px[i + 2]

    rows = range(8, 192)                    # under the top HUD line, over the bottom HUD
    def colblack(x):
        return sum(1 for y in rows if max(at(x, y)) < 12) / len(rows)

    band = (W2 - 256) // 2
    black = []
    if band > 0:
        for side, xs, ref in (('left', range(0, band), band), ('right', range(W2 - band, W2), W2 - band - 1)):
            rb = colblack(ref)
            n = sum(1 for x in xs if colblack(x) > 0.9)
            if n and rb < 0.5:
                black.append((side, n))
    seams = []
    if band > 0:
        def step(x0, x1):
            return sum(sum(abs(p - q) for p, q in zip(at(x0, y), at(x1, y))) for y in rows) / len(rows)
        for e in (band, W2 - band):
            across = step(e - 1, e)
            beside = (step(e - 3, e - 2) + step(e - 2, e - 1) + step(e, e + 1) + step(e + 1, e + 2)) / 4
            seams.append((e, round(across, 1), round(beside, 1)))
    return (w, h), black, seams


def mem_now(pages):
    """Each page's JS heap in use (MB), and with --java RetroArch.java's resident memory (MB)."""
    m = {nm: round(pg.evaluate('performance.memory ? performance.memory.usedJSHeapSize : 0') / 1e6, 1) for nm, pg in pages.items()}
    if srv.java:
        try:
            for ln in open('/proc/%d/status' % srv.java.p.pid):
                if ln.startswith('VmRSS:'):
                    m['java'] = round(int(ln.split()[1]) / 1024.0, 1)
        except OSError:
            pass
    return m


def save_wide(path_ppm, png):
    from dualdrive import ppm_to_png
    w, h, _ = read_ppm(path_ppm)
    ppm_to_png(path_ppm, png, 1, 2 if w >= 700 else 1)


summary = {}
t_start = time.time()
with srv.browser([(640, 480)]) as pages:
    link = pages[0][2]
    dual = link.context.browser.new_page(viewport={'width': 640, 'height': 480}, device_scale_factor=1)
    dual.on('pageerror', lambda e: srv.errors.append('dual %s' % e))
    dual.on('console', lambda m: srv.errors.append('dual console %s' % m.text) if m.type == 'error' else None)
    dual.add_init_script(DUAL_MOCK)
    dual.goto('http://127.0.0.1:%d/index.html' % srv.port)
    link.wait_for_timeout(800)
    P = {'link': link, 'dual': dual}
    for st in names:
        t0 = time.time()
        srv.errors[:] = []
        rnd = random.Random(st + SEED)
        srv.load_state(st)
        for pg in P.values():
            pg.evaluate("__som.set('overlay', null); __som.set('tab', 'map'); __som.clearErr()")
        S = {'frames': 0, 'maps': set(), 'field': 0, 'quiet_free': {'link': 0, 'dual': 0}, 'nofight': {'link': 0, 'dual': 0},
             'nomap': {'link': 0, 'dual': 0}, 'drawErr': {}, 'black': 0, 'seam': 0, 'reloads': 0, 'swings': 0,
             'rings': 0, 'talks': 0, 'wide_shots': 0, 'fight_samples': 0}
        dirs = ['U', 'D', 'L', 'R', 'UL', 'UR', 'DL', 'DR']
        cur, hold, last_pos, stuck = rnd.choice(dirs), 0, None, 0
        field_since, foe_streak = {}, {'link': 0, 'dual': 0}
        quiet_streak = {'link': 0, 'dual': 0}
        tab_i = 0
        f = 0
        t_step = time.time()
        while f < FR:
            if JAVA:                              # real time: STEP frames take STEP / 60 s
                time.sleep(max(0, t_step + STEP / 60.0 - time.time()))
                t_step = time.time()
            zp, obj = ram()
            g = game(zp, obj)
            # --- the bot's move for the next STEP frames
            btn, how = cur, 'walk'
            if g['ring'] == 1:
                btn, how = 'Y', 'close ring'          # X opens the ring, Y backs out of it (B doesn't)
            elif g['ev'] and not g['load']:
                btn, how = ('A' if (f // STEP) % 2 else 'B'), 'talk'
                S['talks'] += 1
            elif g['field'] and not g['locked']:
                lc = g['chars'][g['lead']]
                near = [x for x in g['foes'] if abs(x['sx'] - lc['sx']) < 40 and abs(x['sy'] - lc['sy']) < 40]
                if near and rnd.random() < 0.7:
                    fo = near[0]
                    dx, dy = fo['sx'] - lc['sx'], fo['sy'] - lc['sy']
                    face = ('L' if dx < 0 else 'R') if abs(dx) > abs(dy) else ('U' if dy < 0 else 'D')
                    with srv.lock:
                        d.run(4, face)
                        d.tap('B', 12)
                    S['swings'] += 1
                    btn, how = '', 'swing'
                elif rnd.random() < 0.02:
                    with srv.lock:
                        d.tap('X', 30)
                    S['rings'] += 1
                    btn, how = '', 'ring'
                else:
                    pos = (lc['x'], lc['y'])
                    stuck = stuck + 1 if pos == last_pos else 0
                    last_pos = pos
                    hold -= 1
                    if hold <= 0 or stuck >= 2:
                        cur, hold, stuck = rnd.choice(dirs), rnd.randint(2, 9), 0
                    btn = cur
            if not g['field'] and g['map'] == 0 and f > 120:
                srv.load_state(st)                     # the party fell (the title): play on from the state
                S['reloads'] += 1
                f += STEP
                continue
            with srv.lock:
                if how in ('walk', 'close ring', 'talk'):
                    if how == 'walk':
                        d.run(STEP, btn)
                    else:
                        d.tap(btn, STEP - 2)
                else:
                    d.run(max(1, STEP - 18))
            f += STEP
            S['frames'] = f
            link.wait_for_timeout(20 if JAVA else 90)
            # --- the checks
            zp, obj = ram()
            g = game(zp, obj)
            S['maps'].add(g['map'])
            free = g['field'] and not g['locked'] and g['ring'] != 1
            if free:
                S['field'] += 1
            lc = g['chars'][g['lead']] if g['lead'] >= 0 else g['chars'][0]
            rec = {'st': st, 'f': f, 'map': g['map'], 'free': free, 'lead': g['lead'], 'foes_on': sum(1 for x in g['foes'] if x['on']),
                   'hp': [c['hp'] for c in g['chars']], 'xy': [lc['x'], lc['y']], 'ring': g['ring'], 'ev': g['ev']}
            for nm, pg in P.items():
                inf = pg.evaluate('__som.info()')
                rec[nm] = {'quiet': inf['quiet'], 'fight': inf['fight'], 'tab': inf['tab'], 'err': inf['err'], 'field': inf['field']}
                if inf['drawErr']:
                    S['drawErr'][nm] = inf['drawErr']
                    note(st, '%s draw error at frame %d: %s' % (nm, f, inf['drawErr']))
                    pg.screenshot(path=os.path.join(PIC, '%s_f%05d_%s_drawerr.png' % (st, f, nm)))
                    pg.evaluate('__som.clearErr()')
                # quiet while the party can move, three checks running (a page reads a beat behind). Not while the page
                # waits for its once-a-second blocks after a load (Dual 0.20 / Link 0.16, info().stale: about 0.1 s in
                # the Dual, 0.8 s in the Link, which this game, run several times faster than real time, spans a few
                # checks), unless that wait runs past 2 s (it ends at 3 s at most)
                waiting = bool(inf.get('stale')) and pg.evaluate('Date.now()') - (inf.get('lookAt') or 0) < 2000
                quiet_streak[nm] = quiet_streak[nm] + 1 if (free and inf['quiet'] and not waiting) else 0
                if quiet_streak[nm] == 3:
                    S['quiet_free'][nm] += 1
                    note(st, '%s quiet for 3 checks while the party could move (frame %d, map %d)' % (nm, f, g['map']))
                    pg.screenshot(path=os.path.join(PIC, '%s_f%05d_%s_quiet.png' % (st, f, nm)))
                on = [x for x in g['foes'] if x['on']]
                foe_streak[nm] = foe_streak[nm] + 1 if (free and on and not inf['fight']) else 0
                if on and free:
                    S['fight_samples'] += 1 if nm == 'link' else 0
                if foe_streak[nm] == 4:
                    S['nofight'][nm] += 1
                    note(st, '%s: no fight card over 4 checks with %d monsters with HP on the screen (kinds %s, frame %d, map %d)'
                         % (nm, len(on), sorted({x['sp'] for x in on}), f, g['map']))
                    pg.screenshot(path=os.path.join(PIC, '%s_f%05d_%s_nofight.png' % (st, f, nm)))
                # MAP: a picture once the field has shown 3 s on the MAP tab
                if free and inf['tab'] == 'map':
                    field_since.setdefault(nm, time.time())
                    if time.time() - field_since[nm] > 3 and not pg.evaluate('!!__som.mapPixels(0, 0, 1, 1)'):
                        S['nomap'][nm] += 1
                        if S['nomap'][nm] in (1, 10, 50):
                            note(st, '%s: no MAP picture after 3 s on the field (frame %d, map %d, %d checks so far)' % (nm, f, g['map'], S['nomap'][nm]))
                            pg.screenshot(path=os.path.join(PIC, '%s_f%05d_%s_nomap.png' % (st, f, nm)))
                else:
                    field_since.pop(nm, None)
            # the wide picture: every 60 frames checked, every 300 kept
            if f % 60 == 0:
                tmp = '/tmp/playtest_%d.ppm' % os.getpid()
                with srv.lock:
                    d.cmd('shot ' + tmp); d.sync()
                size, black, seams = wide_check(tmp)
                rec['wide'] = {'size': size, 'black': black, 'seams': seams}
                S['wide_shots'] += 1
                bad_seam = [s for s in seams if s[1] > 3 * max(s[2], 8) and s[1] > 60]
                flag = (free and black) or bad_seam
                if free and black:
                    S['black'] += 1
                if bad_seam:
                    S['seam'] += 1
                if flag and (S['black'] + S['seam']) <= 12:
                    note(st, 'wide: %s%s at frame %d, map %d, free %s' % ('black band columns %s ' % black if black else '',
                                                                          'seam %s' % bad_seam if bad_seam else '', f, g['map'], free))
                    save_wide(tmp, os.path.join(PIC, '%s_f%05d_wide_flag.png' % (st, f)))
                elif f % 300 == 0:
                    save_wide(tmp, os.path.join(PIC, '%s_f%05d_wide.png' % (st, f)))
            # (Dec 4) every minute of game: each page's JS heap in use, and with --java RetroArch.java's resident memory, so
            # a long play shows any growth (a soak: one state, --frames 72000)
            if f % 3600 == 0:
                rec['heap'] = mem_now(P)
            # the tabs in turn, each page pictured at each
            if f % 300 == 0:
                for nm, pg in P.items():
                    pg.screenshot(path=os.path.join(PIC, '%s_f%05d_%s_%s.png' % (st, f, nm, TABS[tab_i])))
                tab_i = (tab_i + 1) % 4
                for pg in P.values():
                    pg.evaluate("__som.set('tab', '%s')" % TABS[tab_i])
            LOG.write(json.dumps(rec) + '\n')
        errs = list(srv.errors)
        for e in errs[:5]:
            note(st, 'page error: %s' % e[:300])
        S['errors'] = len(errs)
        S['maps'] = sorted(S['maps'])
        S['secs'] = round(time.time() - t0, 1)
        S['heap'] = mem_now(P)
        summary[st] = S
        print('== %s: %d frames in %.0f s, maps %s, field %d checks, swings %d, rings %d, talks %d, reloads %d, errors %d, '
              'quiet-free %s, no-fight %s, no-map %s, black %d, seam %d, memory MB %s' % (
                  st, S['frames'], S['secs'], S['maps'], S['field'], S['swings'], S['rings'], S['talks'], S['reloads'],
                  S['errors'], S['quiet_free'], S['nofight'], S['nomap'], S['black'], S['seam'], S['heap']), flush=True)
        json.dump(summary, open(os.path.join(OUT, 'summary.json'), 'w'), indent=1)
srv.close()
print('PLAYTEST DONE: %d states, %.0f min' % (len(summary), (time.time() - t_start) / 60))
