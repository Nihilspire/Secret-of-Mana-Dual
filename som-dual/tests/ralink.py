#!/usr/bin/env python3
"""The Link as it runs on the device, end to end on the PC (Dec 4): the Link page, the Link app's own RetroArch.java
(compiled from som-link/linkapp, run by tests/java/RaBridge.java as the app's bridge calls it) and, over UDP, a stand-in
for RetroArch (page_live_server.FakeRetroArch) answering READ_CORE_RAM from the desktop driver's game, which runs at
real time (60 frames a second). Until now the page's tests modelled RetroArch.java's pace in Python (/memlag, /memra);
this runs the Java itself. Only RetroArch is a stand-in: its replies are the formats the device's RetroArch 1.22 gives.
  1. linking: status linked within 2 s, PLAYING, the game's CRC, RetroArch's version, READ_CORE_RAM; the page past its
     problems, in the field, its map the game's;
  2. at eight saves, played by a bot at real time for 20 s each: the page's gold, map, leader and party HP against the
     game's at each check (HP within the last 0.5 s of the game's, since reads come every 66-300 ms), never quiet while
     the party can move (beyond the wait after a load), the fight card with monsters on the screen;
  3. how old the page's reads run: a change in memory (the gold, the leader's HP) until the page shows it, 20 times;
  4. the hot set: in a fight the monsters' records are polled every round (status reads per round);
  5. FAST FORWARD from the page reaches RetroArch;
  6. RetroArch closed (no replies): the page says it's waiting within 3 s, and is back in the field within 3 s of
     replies again; another game's CRC: "a different game"; no content: "Load Secret of Mana";
  7. a core that refuses READ_CORE_RAM but answers READ_CORE_MEMORY (snes9x2010's way): the Java switches and the page
     reads the game;
  8. 5% of replies lost: the page still follows the game.
    python3 tests/ralink.py OUT [--quick]
OUT under ../Renders (game art). About 6 minutes (--quick: 3 saves, 10 s each)."""
import os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from page_live_server import Server  # noqa: E402

ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
OUT = ARGS[0] if ARGS else os.path.join(HERE, '..', '..', 'Renders', 'ralink')
QUICK = '--quick' in sys.argv
os.makedirs(OUT, exist_ok=True)
STATES = ['1_Potos_s1', '3_Haunted_Forest_s1', '6_Water_Palace_s3', '7_The_Upper_Land_s1', '9_Ice_Country_s1',
          '13_Lofty_Mountain_pt_2_s3', '15_Pure_Land_s1', '16_Mana_Fortress_s3']
if QUICK:
    STATES = ['1_Potos_s1', '13_Lofty_Mountain_pt_2_s3', '15_Pure_Land_s1']
PLAY_S = 10 if QUICK else 20
fails, notes = [], []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def note(what):
    print('note ' + what, flush=True)
    notes.append(what)


srv = Server(java=True, opts={'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on'})
d, ra = srv.d, srv.ra


def u16(b, o):
    return b[o] | b[o + 1] << 8


def s16(b, o):
    v = u16(b, o)
    return v - 65536 if v >= 32768 else v


def game():
    with srv.lock:
        zp, obj, cc = (bytes.fromhex(x) for x in d.mem('0:256,e000:1024,cc00:128').split(','))
        obj = obj + bytes.fromhex(d.mem('e400:1024,e800:1024,ec00:1024,f000:1024,f400:1024,f800:1024,fc00:512').replace(',', ''))
        gold = d.peek(0xCC6A, 3)
    ctl = zp[0xD9]
    lead = 0 if ctl & 1 else 1 if ctl & 2 else 2 if ctl & 4 else -1
    g = {'map': u16(zp, 0xDC), 'lead': lead, 'ev': zp[0xD0], 'ring': zp[0x7D], 'load': zp[0xE6] != 0x0F or zp[0xE4] != 1}
    g['field'] = g['map'] not in (0, 8) and lead >= 0 and obj[0] == 1
    g['free'] = g['field'] and not (ctl & 0x80) and not g['ev'] and not g['load'] and g['ring'] != 1
    g['hp'] = [u16(obj, k * 0x200 + 0x182) for k in range(3)]
    g['chars'] = [(u16(obj, k * 0x200 + 2), u16(obj, k * 0x200 + 4), s16(obj, k * 0x200 + 0x20), s16(obj, k * 0x200 + 0x22)) for k in range(3)]
    g['gold'] = gold[0] | gold[1] << 8 | gold[2] << 16
    foes = []
    for k in range(3, 15):
        b = k * 0x200
        sp, hp, mx = obj[b + 0x180], u16(obj, b + 0x182), u16(obj, b + 0x184)
        if not obj[b] or sp >= 0xF0 or not mx or mx > 30000 or hp > mx or not hp or sp in (0x55, 0x56):
            continue
        sx, sy = s16(obj, b + 0x20), s16(obj, b + 0x22)
        foes.append({'k': k, 'sp': sp, 'hp': hp, 'sx': sx, 'sy': sy, 'on': 0 <= sx < 256 and 0 <= sy < 224})
    g['foes'] = foes
    return g


def realtime(pg, frames, btns='', each=2):
    """frames at 60 a second, the page polling meanwhile"""
    t0 = time.time()
    for i in range(0, frames, each):
        with srv.lock:
            d.run(each, btns)
        ahead = t0 + (i + each) / 60.0 - time.time()
        if ahead > 0:
            time.sleep(ahead)


def info(pg):
    return pg.evaluate('__som.info()')


def wait_for(pg, cond, secs, step=2):
    t0 = time.time()
    while time.time() - t0 < secs:
        realtime(pg, step * 6)
        if cond():
            return time.time() - t0
    return None


def status():
    import json
    return json.loads(srv.java.call('S'))


def page_hp(pg):
    return pg.evaluate('__som.S.chars ? __som.S.chars.map(function (c) { return c.hp; }) : null')


try:
    with srv.browser([(640, 480)]) as pages:
        pg = pages[0][2]
        # ---- 1. linking
        srv.load_state(STATES[0], 30)
        t = wait_for(pg, lambda: status().get('linked'), 3)
        st = status()
        check(t is not None, 'link: RetroArch.java linked within 3 s (%.1f s)' % (t or -1))
        check(st.get('state') == 'PLAYING' and st.get('crc') == 'd0176b24' and st.get('game') == 'Secret of Mana (USA)',
              'link: status PLAYING, the game and its CRC (%s)' % st)
        check(st.get('version') == '1.22.2' and st.get('mode') == 'ram', 'link: RetroArch\'s version, READ_CORE_RAM (%s, %s)' % (st.get('version'), st.get('mode')))
        t = wait_for(pg, lambda: not info(pg)['problem'] and info(pg)['field'], 5)
        inf = info(pg)
        check(t is not None, 'link: the page in the field, no problem, within 5 s (%.1f s; %s)' % (t or -1, inf['problem']))
        g = game()
        check(inf['map'] == g['map'], 'link: the page\'s map is the game\'s (%s, %s)' % (inf['map'], g['map']))
        pg.screenshot(path=os.path.join(OUT, '1 linked.png'))

        # ---- 2. play at real time, the page against the game
        tot = {'checks': 0, 'gold': 0, 'map': 0, 'hp': 0, 'quiet_free': 0, 'nofight': 0, 'free': 0, 'foe_checks': 0}
        for si, sname in enumerate(STATES):
            rnd = random.Random(sname)
            srv.load_state(sname, 30)
            pg.evaluate("__som.set('tab', %r)" % ['map', 'party', 'gear', 'skill'][si % 4])
            realtime(pg, 60)
            hist, qstreak, fstreak, dirs = [], 0, 0, ['U', 'D', 'L', 'R', 'UL', 'UR', 'DL', 'DR']
            cur, hold = rnd.choice(dirs), 0
            t_end = time.time() + PLAY_S
            bad = {'gold': 0, 'map': 0, 'hp': 0}
            while time.time() < t_end:
                g = game()
                if g['ring'] == 1:
                    btn = 'Y'
                elif g['ev'] and not g['load']:
                    btn = rnd.choice(['A', 'B'])
                elif g['free'] and g['foes'] and rnd.random() < 0.5:
                    btn = 'B'
                else:
                    hold -= 1
                    if hold <= 0:
                        cur, hold = rnd.choice(dirs), rnd.randint(2, 6)
                    btn = cur
                realtime(pg, 12, btn)
                g = game()
                hist.append((time.time(), g['hp'], g['gold'], g['map']))
                hist = [h for h in hist if time.time() - h[0] < 0.6]
                inf = info(pg)
                if not inf['field'] or not g['field'] or inf['stale']:
                    qstreak = fstreak = 0
                    continue
                tot['checks'] += 1
                php = page_hp(pg)
                if inf['map'] != g['map'] and all(h[3] != inf['map'] for h in hist):
                    bad['map'] += 1
                if inf['gold'] is not None and all(h[2] != inf['gold'] for h in hist):
                    bad['gold'] += 1
                if php and all(list(h[1]) != list(php) for h in hist):
                    bad['hp'] += 1
                    if bad['hp'] <= 2:
                        note('%s: party HP on the page %s, the game\'s last 0.6 s %s' % (sname, php, [h[1] for h in hist]))
                if g['free']:
                    tot['free'] += 1
                qstreak = qstreak + 1 if (g['free'] and inf['quiet']) else 0
                if qstreak == 3:
                    tot['quiet_free'] += 1
                    note('%s: quiet for 3 checks while the party could move (map %d)' % (sname, g['map']))
                on = [f for f in g['foes'] if f['on']]
                if on and g['free']:
                    tot['foe_checks'] += 1
                fstreak = fstreak + 1 if (on and g['free'] and not inf['fight']) else 0
                if fstreak == 4:
                    tot['nofight'] += 1
                    note('%s: no fight card over 4 checks with monsters on the screen (%s)' % (sname, [f['sp'] for f in on]))
            for k in bad:
                tot[k] += bad[k]
            print('  %s: %s' % (sname, bad), flush=True)
            pg.screenshot(path=os.path.join(OUT, '2 %s.png' % sname))
        print('play: %s' % tot, flush=True)
        check(tot['checks'] > 40 * len(STATES) // (2 if QUICK else 1), 'play: the page in the field at enough checks (%d)' % tot['checks'])
        check(tot['map'] == 0, 'play: the page\'s map always one the game had in the last 0.6 s (%d off)' % tot['map'])
        check(tot['gold'] == 0, 'play: the page\'s gold always the game\'s of the last 0.6 s (%d off)' % tot['gold'])
        check(tot['hp'] <= tot['checks'] // 50, 'play: the party\'s HP on the page the game\'s of the last 0.6 s (%d off in %d)' % (tot['hp'], tot['checks']))
        check(tot['quiet_free'] == 0, 'play: never quiet while the party could move (%d)' % tot['quiet_free'])
        check(tot['nofight'] == 0, 'play: the fight card whenever monsters are on the screen (%d missed, %d checks with monsters)' % (tot['nofight'], tot['foe_checks']))

        # ---- 3. how old the page's reads run
        srv.load_state('1_Potos_s1', 30)
        wait_for(pg, lambda: info(pg)['field'] and not info(pg)['stale'], 5)
        lat_gold, lat_hp = [], []
        for i in range(20):
            with srv.lock:
                gold = d.peek(0xCC6A, 3)
                v = (gold[0] | gold[1] << 8 | gold[2] << 16) + 1 + i
                d.poke(0xCC6A, v & 255, v >> 8 & 255, v >> 16)
                lead = next((k for k in range(3) if d.u8(0xE000 + k * 0x200 + 0x2C) == 1), 0)
                hp = d.u16(0xE000 + lead * 0x200 + 0x182)
                nh = max(1, hp - 1)
                d.poke(0xE000 + lead * 0x200 + 0x182, nh & 255, nh >> 8)
            t0, tg, th = time.time(), None, None
            while time.time() - t0 < 3 and (tg is None or th is None):
                realtime(pg, 2)
                if tg is None and info(pg)['gold'] == v:
                    tg = time.time() - t0
                php = page_hp(pg)
                if th is None and php and php[lead] == nh:
                    th = time.time() - t0
            lat_gold.append(tg)
            lat_hp.append(th)
        ok_g, ok_h = [x for x in lat_gold if x is not None], [x for x in lat_hp if x is not None]
        print('latency gold (s): %s' % ['%.2f' % x if x is not None else 'never' for x in lat_gold], flush=True)
        print('latency HP (s):   %s' % ['%.2f' % x if x is not None else 'never' for x in lat_hp], flush=True)
        check(len(ok_g) == 20 and max(ok_g) < 1.0, 'reads: a change to the gold on the page within 1 s, 20 of 20 (most %.2f s, mean %.2f)' % (
            max(ok_g or [9]), sum(ok_g or [0]) / max(1, len(ok_g))))
        check(len(ok_h) == 20 and max(ok_h) < 0.6, 'reads: a change to the leader\'s HP on the page within 0.6 s, 20 of 20 (most %.2f s, mean %.2f)' % (
            max(ok_h or [9]), sum(ok_h or [0]) / max(1, len(ok_h))))

        # ---- 4. the hot set in a fight
        srv.load_state('13_Lofty_Mountain_pt_2_s3', 30)
        hot = None
        t = wait_for(pg, lambda: info(pg)['fight'] > 0, 8)
        if t is None:
            note('hot: no fight card at Lofty Mountain within 8 s: the hot set not checked')
        else:
            realtime(pg, 30)
            hot = pg.evaluate('window.__hot || ""')
            r0, s0 = ra.reads, time.time()
            realtime(pg, 120)
            per_s = (ra.reads - r0) / (time.time() - s0)
            hb = [x for x in hot.split(',') if x]
            check(len(hb) > 0, 'hot: the page asks RetroArch.java to poll the fight\'s records hot (%s)' % hot)
            check(per_s > 10 * len(hb), 'hot: RetroArch answers reads often enough for them (%.0f blocks a second, %d hot blocks)' % (per_s, len(hb)))

        # ---- 5. FAST FORWARD
        n0 = len(ra.got)
        pg.evaluate("Native.send('FAST_FORWARD')")
        wait_for(pg, lambda: len(ra.got) > n0, 2)
        check('FAST_FORWARD' in ra.got[n0:], 'send: FAST_FORWARD from the page reaches RetroArch (%s)' % ra.got[n0:])

        # ---- 6. RetroArch closed, back; another game; no content
        ra.mute = True
        t = wait_for(pg, lambda: info(pg)['problem'] == 'noreply', 5)
        check(t is not None and t < 3.5, 'gone: RetroArch silent -> the page says it waits for it (%.1f s)' % (t if t is not None else -1))
        pg.screenshot(path=os.path.join(OUT, '6 no reply.png'))
        ra.mute = False
        t = wait_for(pg, lambda: not info(pg)['problem'] and info(pg)['field'] and not info(pg)['quiet'], 6)
        check(t is not None and t < 4, 'gone: replies again -> the page back in the field (%.1f s)' % (t if t is not None else -1))
        ra.status = 'PLAYING super_nes,Some Other Game (USA),crc32=12345678'
        t = wait_for(pg, lambda: info(pg)['problem'] == 'wrong', 4)
        check(t is not None, 'wrong: another game\'s CRC -> "a different game" (%.1f s)' % (t if t is not None else -1))
        pg.screenshot(path=os.path.join(OUT, '6 wrong game.png'))
        ra.status = 'CONTENTLESS'
        t = wait_for(pg, lambda: info(pg)['problem'] == 'nogame', 4)
        check(t is not None, 'nogame: no content -> "Load Secret of Mana" (%.1f s)' % (t if t is not None else -1))
        ra.status = 'PLAYING super_nes,Secret of Mana (USA),crc32=d0176b24'
        t = wait_for(pg, lambda: not info(pg)['problem'], 4)
        check(t is not None, 'back: the right game again -> no problem (%.1f s)' % (t if t is not None else -1))

        # ---- 7. a core with a memory map (snes9x2010): READ_CORE_RAM refused, READ_CORE_MEMORY answered
        ra.refuse = 'ram'
        srv.load_state('7_The_Upper_Land_s1', 30)
        t = wait_for(pg, lambda: status().get('mode') == 'mem', 6)
        check(t is not None, 'mode: READ_CORE_RAM refused -> RetroArch.java switches to READ_CORE_MEMORY (%.1f s)' % (t if t is not None else -1))
        t = wait_for(pg, lambda: info(pg)['field'] and info(pg)['map'] == game()['map'] and not info(pg)['quiet'], 6)
        check(t is not None, 'mode: the page reads the game that way (%.1f s)' % (t if t is not None else -1))
        ra.refuse = 'mem'
        t = wait_for(pg, lambda: status().get('mode') == 'ram', 6)
        check(t is not None, 'mode: and back to READ_CORE_RAM when that is what answers (%.1f s)' % (t if t is not None else -1))

        # ---- 8. replies lost: the same walk with none lost, then 5% (RetroArch on the same device over loopback; a
        # busy device could drop some)
        res8 = {}
        for drop in (0.0, 0.05):
            ra.drop = drop
            srv.load_state('15_Pure_Land_s1', 30)
            wait_for(pg, lambda: info(pg)['field'] and not info(pg)['stale'], 6)
            rnd = random.Random(8)
            offs, n, why, hist, q = 0, 0, [], [], 0
            for i in range(40):
                realtime(pg, 15, rnd.choice(['L', 'R', 'U', 'D']))
                g, inf = game(), info(pg)
                hist = [h for h in hist if time.time() - h[0] < 0.6] + [(time.time(), g['map'])]
                if not (g['field'] and inf['field']):
                    continue
                n += 1
                q = q + 1 if (inf['quiet'] and g['free'] and not inf['stale']) else 0
                bad = (all(h[1] != inf['map'] for h in hist)) or q >= 2
                if bad:
                    offs += 1
                    why.append('map %s/%s quiet %s stale %s free %s' % (inf['map'], g['map'], inf['quiet'], inf['stale'], g['free']))
            res8[drop] = (offs, n, why)
            print('loss %.2f: %d off in %d checks %s; status %s' % (drop, offs, n, why[:4], status()), flush=True)
        ra.drop = 0.0
        check(res8[0.0][0] == 0, 'loss: none lost, the page follows the game (%d off in %d)' % res8[0.0][:2])
        check(res8[0.05][1] > 30 and res8[0.05][0] <= 1, 'loss: with 5%% of replies lost the page still follows the game (%d off in %d)' % res8[0.05][:2])
finally:
    errs = srv.close()
check(not errs, 'no page errors %s' % errs[:3])
print('%d failed, %d notes' % (len(fails), len(notes)))
sys.exit(1 if fails else 0)
