#!/usr/bin/env python3
"""MAP's people and monsters, and its zoom (Link page 0.17 / Dual 0.21). The user, on Dual 0.16: "NPC and enemies sprites
flash in and out on mini-map. Either have static npcs or don't display them. For enemies we need a fix. Retrun player
sprite to normal size in x1 map. have 1/2x zoom the default".
  1. A page that has just opened shows MAP at 1/2x: the party drawn at half its pictures' size; at 1x at their own size.
  2. With the game running on its own (a thread at 60 frames a second, as on a device, not stepped between the page's
     reads), at 1x and 1/2x, in a town and three fields, every 40 ms for 6 s (drawn().map, what MAP drew last):
     - no person is drawn (+$180 $80 and up, but a dropped chest's $EA);
     - no monster or chest goes from the map and comes back within half a second with the same value (a flash);
     - in the Dual, a monster whose kind has its still picture is drawn as that still, the same size all the while.
     The town and fields must have put people and monsters near the screen, or the check proves nothing.
--java (Dec 4; implies --link): the page's reads through the Link app's own RetroArch.java from the stand-in RetroArch.
    python3 tests/mapsteady.py [--link | --java] [--page DIR]
"""
import os, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import page_live_server as pls  # noqa: E402

JAVA = '--java' in sys.argv
LINK = '--link' in sys.argv or JAVA
PAGE = sys.argv[sys.argv.index('--page') + 1] if '--page' in sys.argv else None
DROP_CHEST = 0xEA
STATES = ['op_potos_10-3', '7_The_Upper_Land_s3', '3_Haunted_Forest_s3', '13_Lofty_Mountain_pt_2_s3']
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


srv = pls.Server(link=LINK, java=JAVA, opts={'dual_wide': 'on', 'dual_oc': 'on', 'dual_allies': 'on'}, page=PAGE)
with srv.browser([(640, 480)]) as pages:
    pg = pages[0][2]

    # 1. the zoom MAP opens at, and the party's size at 1/2x and 1x (nothing set: the page as it opens)
    srv.load_state('7_The_Upper_Land_s3')
    pg.evaluate("__som.set('overlay', null); __som.set('tab', 'map')")
    pg.wait_for_timeout(1500)
    for _ in range(10):                   # RetroArch.java's pace (--java): the quiet after the load, then the map's wait
        if len([v for v in (pg.evaluate('__som.drawn().mapParty') or {}).values() if v]) == 3:
            break
        pg.wait_for_timeout(250)
    for z in (0.5, 1):
        if z == 1:
            pg.evaluate("__som.set('zoom', 1)"); pg.wait_for_timeout(400)
        mp = pg.evaluate('__som.drawn().mapParty') or {}
        got = {k: v for k, v in mp.items() if v}
        # as the page's Math.round (Python's round takes 8.5 to 8: the girl's picture is 17 wide)
        check(len(got) == 3 and all(v[2] == int(v[4] * z + 0.5) and v[3] == int(v[5] * z + 0.5) for v in got.values()),
              'MAP %s: the party drawn at %s their pictures\' size (%s)' % ('as it opens' if z == 0.5 else 'at 1x', 'half' if z == 0.5 else 'the whole of', got))

    # 2. the game running on its own
    people_near = foes_drawn = 0
    for st in STATES:
        for z in (1, 0.5):
            srv.load_state(st)
            pg.evaluate("__som.set('overlay', null); __som.set('tab', 'map'); __som.set('zoom', %s)" % z)
            pg.wait_for_timeout(2500 if JAVA else 1200)
            stop = [False]
            walk = 'R' * 20 + 'D' * 20 + 'L' * 20 + 'U' * 20

            def game():
                i = 0
                while not stop[0]:
                    t0 = time.time()
                    with srv.lock:
                        srv.d.run(1, walk[(i // 3) % len(walk)])
                    i += 1
                    time.sleep(max(0, 1 / 60.0 - (time.time() - t0)))
            th = threading.Thread(target=game)
            th.start()
            seq, people, sizes, notstill, samples, quiet = {}, set(), {}, [], 0, 0
            prev = None                   # the sample before: its page time and the kinds with a still then
            t_end = time.time() + 6
            try:
                while time.time() < t_end:
                    r = pg.evaluate("(function(){var d=__som.drawn();return {map:d.map||[],at:d.mapAt,now:Date.now(),acts:__som.actors(),kinds:__som.kinds(),"
                                    "quiet:__som.info().quiet};})()")
                    t = time.time()
                    samples += 1
                    if r['quiet']:
                        quiet += 1
                    else:
                        drawn = {e['k']: e for e in r['map']}
                        for a in r['acts']:
                            if 0x80 <= a['sp'] < 0xF0 and a['sp'] != DROP_CHEST and (a['x'] or a['y']) and -96 <= a['sx'] <= 352 and -32 <= a['sy'] <= 256:
                                people.add((a['k'], a['sp']))
                        for e in r['map']:
                            if e['sp'] >= 0x80 and e['sp'] != DROP_CHEST:
                                fails.append('%s at %sx: a person drawn (actor %d, $%02X)' % (st, z, e['k'], e['sp']))
                            # a kind whose still was there before this MAP frame was drawn (a still taken by the poll
                            # between MAP's last frame and this sample shows from the next frame)
                            if not LINK and e['how'] != 'still' and prev and e['sp'] in prev[1] and r['at'] > prev[0]:
                                notstill.append((e['k'], e['sp'], e['how']))
                            if e['how'] == 'still':
                                sizes.setdefault((e['k'], e['sp']), set()).add((e['r'][2], e['r'][3]))
                        for k in range(3, 15):
                            e = drawn.get(k)
                            seq.setdefault(k, []).append((t, e['sp'] if e else None))
                    prev = (r['now'], set(r['kinds']))
                    pg.wait_for_timeout(40)
            finally:
                stop[0] = True
                th.join()
            flashes = []
            for k, s in seq.items():
                for i in range(1, len(s) - 1):
                    if s[i][1] is None and s[i - 1][1] is not None:
                        j = i
                        while j < len(s) and s[j][1] is None:
                            j += 1
                        if j < len(s) and s[j][1] == s[i - 1][1] and s[j][0] - s[i - 1][0] <= 0.5:
                            flashes.append((k, '%02X' % s[i - 1][1], round(s[j][0] - s[i - 1][0], 2)))
            kinds_drawn = sorted(set('%02X' % v for s in seq.values() for _, v in s if v is not None))
            foes_drawn += len(kinds_drawn)
            people_near += len(people)
            check(not flashes, '%s at %sx: nothing drawn goes and comes back (%d samples, %d quiet; drawn %s; flashes %s)' % (st, z, samples, quiet, kinds_drawn, flashes[:6]))
            check(not any(e.startswith('%s at %sx: a person' % (st, z)) for e in fails),
                  '%s at %sx: no person drawn (near the screen: %s)' % (st, z, sorted('%d:$%02X' % p for p in people)))
            if not LINK:
                check(not notstill, '%s at %sx: every monster whose kind has its still is drawn as the still (%s)' % (st, z, notstill[:6]))
                check(all(len(v) == 1 for v in sizes.values()), '%s at %sx: each still the same size all the while (%s)' % (st, z, {('%d:$%02X' % k): sorted(v) for k, v in sizes.items()}))
    check(people_near > 0, 'people were near the screen somewhere (%d), so "no person drawn" was tested' % people_near)
    check(foes_drawn > 0, 'monsters were drawn somewhere (%d kinds over the runs)' % foes_drawn)
errs = srv.close()
for e in errs:
    print('ERROR', e); fails.append(e)
fails = list(dict.fromkeys(fails))
print('MAPSTEADY', 'FAIL: %d' % len(fails) if fails else 'PASS')
sys.exit(1 if fails else 0)
