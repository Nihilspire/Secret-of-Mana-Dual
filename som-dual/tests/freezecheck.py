#!/usr/bin/env python3
"""The still pictures (Link page 0.11; the user, Dec 2: "Sprite on party screen should be frozen not moving with character.
Same with enemies in list, hp bars enemy sprites, and the head in the skill panel", and "Check the in-game stat menu. it has
a frozen sprite there"):
  1. The heroes' still pictures (sprite.js still(), from the ROM alone) equal the game's own status screen, pixel for pixel,
     for the boy and the girl (the status screen opened from the ring on the driver; the sprite's wasn't reached).
  2. PARTY and SKILL: while the party walks (the live pictures change), the canvas where the page drew each hero's picture and
     head stays the same, pixel for pixel. With --link too (the Link's bridge: the heroes' tiles from the ROM there as well).
  3. The fight card (the Dual): each kind's picture is taken once (after 1 s facing down, else 4 s), and while the monsters
     move the card's pictures stay the same; LIVES HERE uses the same store.
    python3 tests/freezecheck.py [--link]
"""
import base64, hashlib, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import page_live_server as pls  # noqa: E402
from dualdrive import Drive, W  # noqa: E402

LINK = '--link' in sys.argv
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def status_corner(seq):
    """The status screen opened from 10_Kakkra_Desert_s1 by seq: the frame's pixels at x 16-31, y 32-63 (game pixels; the
    sprite's OAM y is 33, and the driver's frame row is OAM y - 1: found by trying offsets, all 408 / 382 inked pixels agree
    there and only there)."""
    d = Drive(opts={'dual_oc': 'on', 'dual_hx': 'on', 'dual_wide': 'off'}, savedir=os.path.join(W, 'dual', 'freeze'))
    d.load(os.path.join(W, 'states', 'srm', '10_Kakkra_Desert_s1.st')); d.run(5)
    for b in seq.split():
        d.run(4, b); d.run(40)
    d.sync()
    w, h, px = d.shot_ppm(os.path.join(W, 'dual', 'freeze', 'f.ppm'))
    chars = [e[3] for e in d.oam() if e[0] in (16, 24) and e[1] == 33]
    d.close()
    sq = 2 if w >= 512 else 1
    return [[px[((32 + y) * w + (16 + x) * sq) * 3:((32 + y) * w + (16 + x) * sq) * 3 + 3] for x in range(16)] for y in range(32)], chars


def rgba(o):
    return base64.b64decode(o['rgba'])


srv = pls.Server(link=LINK, opts={'dual_wide': 'on', 'dual_oc': 'on', 'dual_allies': 'on'})
with srv.browser([(640, 480)]) as pages:
    pg = pages[0][2]
    srv.load_state('15_Pure_Land_s1')
    pg.wait_for_timeout(1500)

    # 1. the status screen
    if not LINK:
        for k, seq in ((0, 'X Y D L L B'), (1, 'X D L L B')):
            fr, chars = status_corner(seq)
            st = pg.evaluate('__som.still(%d)' % k)
            if not st or st['w'] != 16 or st['h'] != 32:
                check(False, 'hero %d: a 16 x 32 still picture (%s)' % (k, st and (st['w'], st['h']))); continue
            b = rgba(st); same = ink = 0
            for y in range(32):
                for x in range(16):
                    i = (y * 16 + x) * 4
                    if b[i + 3] == 0: continue
                    ink += 1
                    same += all(b[i + c] >> 3 == fr[y][x][c] >> 3 for c in range(3))
            check(ink > 200 and same == ink, 'hero %d: the still picture equals the status screen\'s (sprite tiles %s): %d of %d inked pixels' % (k, chars, same, ink))

    # 2. PARTY and SKILL while the party walks
    # The walk never goes left of the start: a door one step left of it leads to map 229 (the page goes quiet there).
    for tab, key in (('party', 'party'), ('skill', 'face')):
        srv.load_state('15_Pure_Land_s1')
        pg.evaluate("__som.set('overlay', null); __som.set('tab', '%s')" % tab)
        pg.wait_for_timeout(800)
        canv, live, states = {}, {}, set()
        for step, dirn in enumerate('UURRDDRRUULL'):
            with srv.lock:
                srv.d.run(6, dirn)
            pg.wait_for_timeout(250)
            inf = pg.evaluate('__som.info()')
            states.add((inf['map'], inf['quiet'], inf['tab']))
            dr = pg.evaluate('__som.drawn()')[key]
            for k in ('0', '1', '2'):
                r = dr.get(k)
                if not r: canv.setdefault(k, set()).add('none'); continue
                px = pg.evaluate("(function(r){var d=document.getElementById('c').getContext('2d').getImageData(r[0],r[1],r[2],r[3]).data,s='';"
                                 "for(var i=0;i<d.length;i++)s+=String.fromCharCode(d[i]);return btoa(s);})(%s)" % r)
                canv.setdefault(k, set()).add(hashlib.md5(px.encode()).hexdigest())
                sp = pg.evaluate('__som.sprite(%s)' % k)
                live.setdefault(k, set()).add(hashlib.md5(sp['rgba'].encode()).hexdigest() if sp else 'none')
        for k in ('0', '1', '2'):
            check(canv.get(k) and 'none' not in canv[k] and len(canv[k]) == 1,
                  '%s: hero %s drawn the same over 12 steps of walking (%d pictures; the live one went through %d)' % (tab.upper(), k, len(canv.get(k, ())), len(live.get(k, ()))))
        check(len(live.get('0', ())) > 1, '%s: the leader\'s live picture changed meanwhile (the test can see a moving one)' % tab.upper())
        check(len(states) == 1 and not list(states)[0][1], '%s: one map, never quiet, the same tab all the walk (%s)' % (tab.upper(), sorted(states)))
        if key == 'face':
            # the whole head down to the chin, its full width, at the Duo's lower screen (the user, Dec 2: "Heads are cut off,
            # just shows the character's hair"; 0.9-0.10 drew 12 rows, 16 wide)
            dr = pg.evaluate('__som.drawn()')['face']
            for k, (hw, hh) in (('0', (15, 16)), ('1', (16, 17)), ('2', (20, 16))):
                r = dr.get(k)
                check(bool(r) and r[2] == hw and r[3] == hh, 'SKILL: hero %s\'s whole head, %d x %d (%s)' % (k, hw, hh, r))
            rs = sorted(dr[k] for k in ('0', '1', '2') if dr.get(k))
            check(all(rs[i][1] != rs[i + 1][1] or rs[i][0] + rs[i][2] < rs[i + 1][0] for i in range(len(rs) - 1)),
                  'SKILL: the heads in a row don\'t touch (%s)' % rs)

    # 3. the fight card
    if not LINK:
        srv.load_state('13_Lofty_Mountain_pt_2_s3')
        pg.evaluate("__som.set('overlay', null); __som.set('tab', 'party')")
        for i in range(30):                                # 4.5 s: every kind is taken by then, facing down or not
            with srv.lock:
                srv.d.run(2)
            pg.wait_for_timeout(150)
        kinds = pg.evaluate('__som.kinds()')
        onCard = [m['sp'] for m in pg.evaluate('__som.fight.list.map(function(m){return {sp:m.sp}})')]
        check(bool(onCard) and all(sp in kinds for sp in onCard), 'the fight card\'s kinds %s each have a picture (%s)' % (onCard, kinds))
        # Keyed by the kind, its row's place and the card's row count: a monster leaving moves the rows and shortens the
        # card (its frame then crosses the last row's picture area), which is a new place, not a moving picture.
        seen, live = {}, {}
        for step in range(12):
            with srv.lock:
                srv.d.run(5)
            pg.wait_for_timeout(250)
            fs = pg.evaluate('__som.drawn()').get('foes', [])
            for f in fs:
                if not f['r']: seen.setdefault((f['sp'], None, len(fs)), []).append('none'); continue
                px = pg.evaluate("(function(r){var d=document.getElementById('c').getContext('2d').getImageData(r[0],r[1],r[2],r[3]).data,s='';"
                                 "for(var i=0;i<d.length;i++)s+=String.fromCharCode(d[i]);return btoa(s);})(%s)" % f['r'])
                seen.setdefault((f['sp'], tuple(f['r']), len(fs)), []).append(hashlib.md5(px.encode()).hexdigest())
            for m in pg.evaluate('__som.fight.list.map(function(m){return {k:m.k}})'):
                sp = pg.evaluate('__som.sprite(%d)' % m['k'])
                live.setdefault(m['k'], set()).add(hashlib.md5(sp['rgba'].encode()).hexdigest() if sp else 'none')
        check(bool(seen), 'the fight card drew pictures (%s)' % sorted(set(k[0] for k in seen)))
        check(max([len(v) for v in seen.values()] or [0]) >= 6, 'the fight card: a row stood 6 steps or more (%s)' % sorted(len(v) for v in seen.values()))
        for (sp, r, n), hs in sorted(seen.items(), key=str):
            check('none' not in hs and len(set(hs)) == 1, 'the fight card: kind %d at %s (%d rows) drawn the same at all %d steps there (%d pictures)' % (sp, r and list(r), n, len(hs), len(set(hs))))
        check(any(len(v) > 1 for v in live.values()), 'the monsters\' live pictures changed meanwhile (%s)' % {k: len(v) for k, v in live.items()})
        pg.screenshot(path=os.path.join(W, 'dual', 'freeze', 'card.png'))
errs = srv.close()
for e in errs:
    print('ERROR', e); fails.append(e)
print('FREEZE', 'FAIL: %d' % len(fails) if fails else 'PASS')
sys.exit(1 if fails else 0)
