#!/usr/bin/env python3
"""The FOUND card (Dual 0.20 / Link 0.16), the page against the desktop driver:
  1. The page's first look: the page starts at Potos in play with the bag emptied (as the sizzle rig's first read was
     zeros), then another place is loaded without telling the page (as the rig did, and as RetroArch does) and a scene
     starts 0.2 s later: no FOUND. Until 0.19 the bag the page held from before the load was the bag in play for up to a
     second, and FOUND listed the whole bag. (A first look at the game select screen didn't show it: the game is held
     there, and 0.19 read the bag every 150 ms while it was.)
  2. A load to another place with a scene from its first frame (CONTINUE, a slot): no FOUND.
  3. A load to the same place straight into a scene (a quick load), after the bag in play was made smaller: no FOUND in
     the Dual's mode (the bridge counts loads, N.loads). In the Link's it is noted, not failed: RetroArch says nothing of a
     load, and the page can't tell one onto the same map from play.
  4. Real finds still show: an item, then a helmet, an armor and an armlet (one every hero can wear, one only one can)
     put in the bag during a scene. A piece's card: its ring icon, its name and kind (the ROM's), "Gives D defense, E%
     evade, M magic defense." (its record) and who in the party can wear it.
  5. A find 1.5 s after a load to another place shows.
  6. The opening from NEW GAME's first frame (the afterstart state), loaded without telling the page after its first
     look as in 1, played 20 s at about the game's speed (the field from frame 420, in a scene): no FOUND (the sizzle
     rig's clip 04 showed FOUND: Armor over the opening's text this way, the boy's Overalls).
  7. Nothing from before a load is drawn (the sizzle reel's clip 13: "0 GP" and black heroes and monsters on MAP for up to
     a second after CONTINUE): the page's first look at Potos with the names, the gold and the sprite colours zeroed (as
     the rig's first read was), then another place loaded (counted in the Dual's mode, as CONTINUE is; not in the Link's).
     Sampled every few ms for 3 s: whenever the page isn't quiet, its gold, names and sprite colours ($0700-$07FF) are
     the ones it settles on; and it leaves the quiet screen in time (the hold has an end).
  8. A load onto the same map with the party somewhere else (more than 8 tiles off), not announced in either mode, a
     scene 0.2 s later, after the bag in play was made smaller: no FOUND (app.js partyJumped; 3 is the same load with the
     party where it stood, which the Link can't tell from play).
1-3, 7 and 8 are tried 5 times each. --page DIR runs another copy of the page (the last build's is ../app/assets/link) through the
same cases, to see them fail there. --lag: the Link's reads as RetroArch gives them (page_live_server /memlag). --java
(Dec 4; implies --link): through the Link app's own RetroArch.java against the stand-in RetroArch (page_live_server
java=True), whose cache outlives a page reload as it does in the app.
Pictures of the cards (game art) to OUT, under ..\\Renders.
    python3 tests/foundcheck.py OUT [--link] [--lag | --java] [--page DIR] [--only 1,2,...]
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import page_live_server as pls  # noqa: E402
from dualdrive import W  # noqa: E402

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
JAVA = '--java' in sys.argv
LINK = '--link' in sys.argv or JAVA
SLOW = JAVA or '--lag' in sys.argv          # reads as RetroArch gives them: modelled (--lag) or RetroArch.java's own
PAGE = sys.argv[sys.argv.index('--page') + 1] if '--page' in sys.argv else None
ONLY = [int(x) for x in sys.argv[sys.argv.index('--only') + 1].split(',')] if '--only' in sys.argv else [1, 2, 3, 4, 5, 6, 7, 8]
MODE = ('link' if LINK else 'dual') + (' java' if JAVA else ' lag' if '--lag' in sys.argv else '') + (' page %s' % PAGE if PAGE else '')
rom = open(os.path.join(W, 'rom', 'som.sfc'), 'rb').read()
fails, notes = [], []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def note(what):
    print('NOTE ' + what, flush=True)
    notes.append(what)


def dec(bs):
    return ''.join(chr(97 + c - 0x81) if 0x81 <= c <= 0x9A else chr(65 + c - 0x9B) if 0x9B <= c <= 0xB4 else
                   chr(48 + c - 0xB5) if 0xB5 <= c <= 0xBE else ".,/'\"\":-%!&?"[c - 0xBF] if 0xBF <= c <= 0xCA else ' '
                   for c in bs)


def rom_names(o, n):
    out = []
    for i in range(n):
        e = rom.index(b'\0', o)
        out.append(dec(rom[o:e]))
        o = e + 1
    return out


GEAR = rom_names(0xA9E0E, 64)
ITEMS = rom_names(0xAA0EB, 11)
KIND = ['Helmet', 'Armor', 'Armlet']


def stats(e):
    o = 0x103ED0 + 10 * e
    return rom[o + 1], rom[o + 2], rom[o + 3], rom[o + 5]


def find_state(name):
    for sub in ('srm', 'opening', 'shop', 'newgame', 'logo', '.'):
        fn = os.path.join(W, 'states', sub, name + '.st')
        if os.path.exists(fn):
            return fn
    raise SystemExit('no state ' + name)


srv = pls.Server(link=LINK, java=JAVA, page=PAGE, opts={'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on'})
if '--lag' in sys.argv and not JAVA:
    srv.mock = srv.mock.replace("get('/mem?s='", "get('/memlag?s='")
    assert '/memlag' in srv.mock


def poke(a, *v):
    with srv.lock:
        srv.d.poke(a, *v)


def watch(pg, secs, what):
    """FOUND over secs seconds, sampled every 0.1 s: the first gains seen, or None."""
    end = time.time() + secs
    while time.time() < end:
        fd = pg.evaluate('__som.found()')
        if fd:
            return fd
        time.sleep(0.1)
    return None


def gone(pg):
    """Until the last FOUND card has gone (it stays 4 s), so the next find's card is the one read."""
    end = time.time() + 6
    while time.time() < end and pg.evaluate('__som.found()'):
        time.sleep(0.1)


def short(fd):
    return None if not fd else '%d gains: %s' % (len(fd), ', '.join(g['kind'] + ('' if 'e' not in g else ' %d' % g['e']) for g in fd[:6]))


with srv.browser([(640, 480)]) as pages:
    pg = pages[0][2]
    pg.evaluate("__som.set('tab', 'party')")

    def first_look():
        """The page's first look at a game in the field, free, its bag empty (as the rig's first read was zeros): Potos
        loaded without telling the page, the bag emptied, the page started again; 1.2 s for its first reads."""
        with srv.lock:
            srv.d.load(find_state('1_Potos_s3'))
            srv.d.run(2)
            srv.d.poke(0xCC24, *([0xFF] * 36 + [0xFF] * 12 + [0xFF] * 8))       # the gear, the items, the weapons
            srv.d.poke(0xCC6A, 0, 0, 0)
        pg.reload()
        if LINK:
            pg.evaluate("__som.set('screen', 'run')")
        pg.evaluate("__som.set('tab', 'party')")
        time.sleep(1.2)

    # 1. the page's first look
    if 1 in ONLY:
        for t in range(5):
            first_look()
            with srv.lock:
                srv.d.load(find_state('7_The_Upper_Land_s3'))                   # not counted: as RetroArch, as the rig
                srv.d.run(2)
            time.sleep(0.2)
            poke(0xD0, 0x81)
            fd = watch(pg, 2.5, 'first look')
            poke(0xD0, 0)
            check(not fd, '%s 1.%d first look at Potos (bag empty), another place loaded unannounced, a scene 0.2 s later: no FOUND (%s)' % (
                MODE, t + 1, short(fd)))
            time.sleep(0.3)

    # 2. a load to another place with a scene from its first frame
    if 2 in ONLY:
        for t in range(5):
            srv.load_state('1_Potos_s3')
            time.sleep(2.0)
            with srv.lock:
                srv.d.load(find_state('16_Mana_Fortress_s1'))
                srv.loads += 1
                srv.d.run(2)
                srv.d.poke(0xD0, 0x81)
            fd = watch(pg, 2.5, 'load to another place')
            poke(0xD0, 0)
            check(not fd, '%s 2.%d Potos, then a load to the Mana Fortress straight into a scene: no FOUND (%s)' % (MODE, t + 1, short(fd)))
            time.sleep(0.3)

    # 3. a quick load on the same map straight into a scene, the bag in play made smaller first (items used, say)
    if 3 in ONLY:
        st = '7_The_Upper_Land_s3'
        for t in range(5):
            srv.load_state(st)
            time.sleep(0.5)
            poke(0xCC48, *([0xFF] * 12))
            time.sleep(1.5)
            with srv.lock:
                srv.d.load(find_state(st))
                srv.loads += 1
                srv.d.run(2)
                srv.d.poke(0xD0, 0x81)
            fd = watch(pg, 2.5, 'quick load')
            poke(0xD0, 0)
            what = '%s 3.%d the same map, the items used, then a load straight into a scene: no FOUND (%s)' % (MODE, t + 1, short(fd))
            if LINK and PAGE is None and fd:
                note(what + ': RetroArch says nothing of a load')
            else:
                check(not fd, what)
            time.sleep(0.3)

    # 4. real finds still show, and a piece of equipment is named
    if 4 in ONLY:
        srv.load_state('7_The_Upper_Land_s3')
        time.sleep(1.5)
        # the party as the page has it (joined or away) and their names: who can wear a piece is checked from the ROM here
        party = [(c[0], c[1]) for c in pg.evaluate("__som.S.chars.map(function (c) { return [c.k, c.name, c.joined || c.away]; })") if c[2]]
        print('party', party, flush=True)
        # the item: one Midge Mallet in a free record (look_live's way)
        gone(pg)
        with srv.lock:
            bag = srv.d.peek(0xCC48, 12)
            slot = next((i for i in range(12) if bag[i] == 0xFF), None)
            val = (1 << 5) | 9 if slot is not None else None
            if slot is None:
                slot = next(i for i in range(12) if bag[i] >> 5 < 4)
                val = bag[slot] + 0x20
            srv.d.poke(0xD0, 0x81)
        time.sleep(0.6)
        poke(0xCC48 + slot, val)
        fd = watch(pg, 1.5, 'item')
        check(bool(fd) and len(fd) == 1 and fd[0]['kind'] == 'item' and fd[0]['id'] == val & 31,
              '%s 4 an item put in the bag during a scene: FOUND %s (%s)' % (MODE, ITEMS[val & 31], short(fd)))
        time.sleep(0.3)                                    # a frame drawn since: info().chest is the last frame's
        inf = pg.evaluate('__som.info()')
        check(bool(inf.get('quiet')) and inf.get('chest') is True,
              '%s 4 the item\'s card in the scene is over the tab, dimmed, with no logo (quiet %s, chest %s)' % (MODE, inf.get('quiet'), inf.get('chest')))
        poke(0xD0, 0)
        poke(0xCC48 + slot, bag[slot])
        time.sleep(1.0)
        # a scene with nothing found: the quiet screen as before
        gone(pg)
        poke(0xD0, 0x81)
        time.sleep(0.6)
        inf = pg.evaluate('__som.info()')
        check(bool(inf.get('quiet')) and inf.get('chest') is False,
              '%s 4 a scene with nothing found: the quiet screen (quiet %s, chest %s)' % (MODE, inf.get('quiet'), inf.get('chest')))
        poke(0xD0, 0)
        time.sleep(0.5)
        # a piece of each kind: one every hero in the party can wear, and one only one of them can
        picks = []
        for kind in range(3):
            es = [e for e in range(21 * kind + 1, 21 * kind + 21)]
            allw = [e for e in es if all(stats(e)[3] & (0x80 >> k) for k, _ in party)]
            onew = [e for e in es if sum(1 for k, _ in party if stats(e)[3] & (0x80 >> k)) == 1]
            picks += [e for e in (allw[:1] + onew[:1])]
        for e in picks:
            kind = 0 if e < 21 else 1 if e < 42 else 2
            gone(pg)
            with srv.lock:
                lst = srv.d.peek(0xCC24 + 12 * kind, 12)
                free = next(i for i in range(11) if lst[i] == 0xFF)
                srv.d.poke(0xD0, 0x81)
            time.sleep(0.6)
            poke(0xCC24 + 12 * kind + free, e)
            fd = watch(pg, 1.5, 'gear')
            time.sleep(0.3)
            card = pg.evaluate('__som.foundCard()')
            inf = pg.evaluate('__som.info()')
            d_, ev, md, who = stats(e)
            can = [n for k, n in party if who & (0x80 >> k)]
            if not can:
                wl = 'No one in the party can wear it.'
            elif len(can) == len(party) and len(party) > 1:
                wl = 'Everyone in the party can wear it.'          # 0.30's words (0.29: "All of the party")
            elif len(can) == 1:
                wl = can[0] + ' can wear it.'
            else:
                wl = ', '.join(can[:-1]) + ' and ' + can[-1] + ' can wear it.'
            want_gives = 'Gives %d defense, %d%% evade, %d magic defense.' % (d_, ev, md)
            text = ' '.join(l[0] for l in (card or [])[2:])
            row = card[1] if card and len(card) > 1 else None
            parts = {'one gain, this piece': bool(fd) and len(fd) == 1 and fd[0].get('kind') == 'gear' and fd[0].get('e') == e,
                     'name': bool(row) and row[0] == GEAR[e], 'kind': bool(row) and row[1] == KIND[kind],
                     'icon': bool(row) and row[2], 'gives': want_gives in text, 'who': wl in text,
                     # the user (Dec 3): the tab dimmed under the card in the scene, not the quiet screen and its logo
                     'over the dimmed tab': bool(inf.get('quiet')) and inf.get('chest') is True}
            bad = [k for k, v in parts.items() if not v]
            check(not bad, '%s 4 %s (e %d) put in the bag during a scene: FOUND names it, %s, %s %s%s' % (
                MODE, GEAR[e], e, KIND[kind], want_gives, wl, ' (wrong: %s; gains %s, card %s)' % (bad, fd, card) if bad else ''))
            pg.screenshot(path=os.path.join(OUT, 'found_%s_%02d.png' % (MODE.replace(' ', '_').replace('/', '_'), e)))
            poke(0xD0, 0)
            poke(0xCC24 + 12 * kind + free, 0xFF)
            time.sleep(1.0)

    # 5. a find 1.5 s after a load to another place
    if 5 in ONLY:
        srv.load_state('1_Potos_s3')
        time.sleep(1.5)
        srv.load_state('16_Mana_Fortress_s1')
        time.sleep(1.5)
        gone(pg)
        with srv.lock:
            lst = srv.d.peek(0xCC24, 12)
            free = next(i for i in range(11) if lst[i] == 0xFF)
            srv.d.poke(0xD0, 0x81)
        time.sleep(0.6)
        poke(0xCC24 + free, 5)
        fd = watch(pg, 1.5, 'after a load')
        check(bool(fd) and len(fd) == 1 and fd[0]['kind'] == 'gear' and fd[0]['e'] == 5,
              '%s 5 a helmet found 1.5 s after a load to another place: FOUND %s (%s)' % (MODE, GEAR[5], short(fd)))
        poke(0xD0, 0)
        poke(0xCC24 + free, 0xFF)
        time.sleep(0.5)

    # 6. the opening from NEW GAME's first frame, at about the game's speed: the page's first look at the game select
    # screen with the bag emptied, then the opening loaded without telling the page (the sizzle rig's clip 04 showed
    # FOUND: Armor over the opening's text this way: the boy's Overalls)
    if 6 in ONLY:
        first_look()
        with srv.lock:
            srv.d.load(find_state('afterstart'))
            srv.d.run(1)
        seen, bags, t0, frames = None, 0, time.time(), 0
        with srv.lock:
            last = srv.d.peek(0xCC24, 0x49)
        while frames < 1200:                               # the field from frame 420 (map 0B0, a scene)
            with srv.lock:
                srv.d.run(4)
                frames += 4
                now = srv.d.peek(0xCC24, 0x49)
            if now != last:
                bags += 1
                last = now
            wait = t0 + frames / 60.0 - time.time()
            if wait > 0:
                time.sleep(wait)
            if frames % 24 == 0 and not seen:
                seen = pg.evaluate('__som.found()')
                if seen:
                    seen = (frames, seen)
        check(not seen, '%s 6 the opening from its first frame, %d frames, the bag changed %d times: no FOUND (%s)' % (
            MODE, frames, bags, seen and (seen[0], short(seen[1]))))

    # 7. nothing from before a load drawn: the gold, the names, the sprite colours
    SNAP = ("(function () { var i = __som.info(), S = __som.S; return { quiet: i.quiet, field: i.field, stale: i.stale, map: i.map,"
            " held: i.door === 'held' || i.doorDrawn === 'held',"
            " gold: S.ok ? S.gold : null, names: S.chars ? S.chars.map(function (c) { return c.name; }).join('/') : null,"
            " pal: __som.peek ? __som.peek(0x700, 256).join(',') : null, t: Date.now() }; })()")
    HOLD = 0.6 if not LINK else 2.0 if SLOW else 1.6    # the most the page may stay quiet after the load
    if 7 in ONLY:
        for t in range(5):
            with srv.lock:
                srv.d.load(find_state('1_Potos_s3'))
                srv.d.run(2)
                srv.d.poke(0xCC00, *([0] * 36))                     # the names
                srv.d.poke(0xCC6A, 0, 0, 0)                         # the gold
                srv.d.poke(0x700, *([0] * 256))                     # the sprite rows of the palette buffer
            pg.reload()
            if LINK:
                pg.evaluate("__som.set('screen', 'run')")
            pg.evaluate("__som.set('tab', 'map')")
            time.sleep(1.2 + 0.2 * t)                              # the once-a-second read at another phase each time
            with srv.lock:
                srv.d.load(find_state('7_The_Upper_Land_s3'))
                if not LINK:
                    srv.loads += 1                                  # CONTINUE: the Dual's bridge counts it
                srv.d.run(2)
                free = (srv.d.u8(0xD9) & 0x80) == 0 and srv.d.u8(0xD0) == 0
            t0, samples = time.time(), []
            while time.time() - t0 < 3.0:
                s = pg.evaluate(SNAP)
                s['at'] = time.time() - t0
                samples.append(s)
                time.sleep(0.005)
            last = samples[-1]
            # drawn by the page once it has seen the new place (before that it draws Potos as it read it, zeroes and all).
            # Not the picture held as for a door (Link 0.28: the Link isn't told of the load, so the map changed with the
            # game free holds the last picture drawn, Potos's, at most 0.25 s): nothing is drawn from the reads then
            drawn = [s for s in samples if not s['quiet'] and not s['held'] and s['field'] and s['map'] == last['map']]
            wrong = [(round(s['at'], 2), k) for s in drawn for k in ('gold', 'names', 'pal') if s[k] != last[k]]
            first = drawn[0]['at'] if drawn else None
            check(free and drawn and not wrong and first is not None and first <= HOLD and not last['stale'],
                  '%s 7.%d a first look at zeroed names, gold and sprite colours, then another place loaded%s: drawn from %s s '
                  '(at most %.1f), %d samples drawn, none with the last game\'s gold, names or colours (%s; gold %s, names %s)' % (
                      MODE, t + 1, '' if LINK else ' (counted)', first and round(first, 2), HOLD, len(drawn),
                      wrong[:4] or 'none wrong', last['gold'], last['names']))

    # 8. a load onto the same map with the party elsewhere, not announced, a scene 0.2 s after, the bag in play smaller
    if 8 in ONLY:
        st = '7_The_Upper_Land_s3'
        for t in range(5):
            srv.load_state(st)
            time.sleep(0.5)
            with srv.lock:
                mp = srv.d.u16(0xDC)
                xs = [srv.d.u16(0xE002 + k * 0x200) for k in range(3)]
                dx = 200 if min(xs) < 400 else -200
                for k in range(3):
                    srv.d.poke(0xE002 + k * 0x200, (xs[k] + dx) & 255, (xs[k] + dx) >> 8)
                srv.d.run(2)
            time.sleep(1.0)
            poke(0xCC48, *([0xFF] * 12))                            # the items used: the bag in play without them
            time.sleep(1.5)
            with srv.lock:
                moved = srv.d.u16(0xDC) == mp and all(abs(srv.d.u16(0xE002 + k * 0x200) - xs[k]) > 128
                                                      for k in range(3) if srv.d.u8(0xE000 + k * 0x200) & 1)
                srv.d.load(find_state(st))                          # not counted, in either mode: as RetroArch
                srv.d.run(2)
            time.sleep(0.2)
            poke(0xD0, 0x81)
            fd = watch(pg, 2.5, 'same map, elsewhere')
            poke(0xD0, 0)
            check(moved and not fd, '%s 8.%d the party moved off %d px on the same map, the items used, then a load (not '
                  'announced) and a scene 0.2 s later: no FOUND (%s%s)' % (MODE, t + 1, abs(dx), short(fd), '' if moved else '; the party didn\'t stay moved'))
            time.sleep(0.3)

errs = srv.close()
check(not errs, '%s no page errors (%s)' % (MODE, errs[:3]))
print('%s: %d checks failed, %d notes' % (MODE, len(fails), len(notes)))
sys.exit(1 if fails else 0)
