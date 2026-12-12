#!/usr/bin/env python3
"""THE END on the Link page (Link 0.32 / Dual 0.44): the Dual Playbook's end report, fed the whole ending live.

The user, Dec 12, after a tester's "the ending card didn't trigger": "the ending card is a DUAL thing, with the gameplay
stats, data, and signable field". No build before had one (..\\som-link\\CLAUDE.md, "The end card").

The ending is reached as the Dec 2 playtest reached it: from 17_The_End_s3 (the Matango inn, map 0x112) with the
Fortress's counter 4E set to 8 (the Dark Lich beaten; the save has 4), the inn's exit triggers pointed at event 0x429
(the driver's `rompoke`, tests only): the Fortress's exterior, then the Mana Beast's room (0x0FD), where 4E is set to 8
again (as a real run has it there) and the fight is saved once (~/som-work/states/ending/beast.st). Then, live, under three pages (the Dual's mode: the Duo's lower screen 640 x 480, the
side panel 277 x 468, 16:9 at 1280 x 720), the beast's HP is set to 0 (the bot's swings never reach it) and the game plays
on by itself: his death (4E to 9), the flight over the world, the 17 maps of the montage and "The End", about 4x real time.
  1. No card in the fight; each page's card opens by itself after the beast's death, by the montage's first map at the
     latest, and stays open through it all (but where CLOSEd).
  2. The layout at each size: the signature field at least 200 x 80 CSS px; the date and time beside it on its row; the
     buttons under both; the numbers' window between the header and the field; all inside the screen.
  3. The card's numbers the game's (the driver's memory): each hero's name and level, the gold, the spirits, the weapon
     orbs, the forging, the weapon and magic skill; WEAPON SKILL and MAGIC tapped open their lists, each level the
     record's, and BACK.
  4. 640 x 480: CLOSE (a real click) holds it shut for the rest of the ending.
  5. 277 x 468, as the Dual on one screen (N.panelOn true): the panel asked open with the card; signed by real strokes,
     SAVE: kept (CARDS 1, the signed card in its view, BACK); once the game is reset (the inn's state loaded) it closes,
     and the panel is let go.
  6. 1280 x 720 with the playtest codes used (N.devUsed): the card says so; signed and not saved, it stays open after.
  7. After it, SETTINGS has END CARD on each page; on 640 x 480 it opens "The run so far." with the file's numbers.
  8. The Link's mode (no panel, no devUsed) at 640 x 480, from the montage's first map: the card opens, its layout.
  No page errors and no drawing errors throughout.
    python3 tests/endcard.py OUT [--remake]     (about 5 minutes; OUT gets pictures with the game's letters: ..\\Renders)
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from page_live_server import Server  # noqa: E402
from dualdrive import Drive, W  # noqa: E402
import warp  # noqa: E402

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
ST = os.path.join(W, 'states', 'ending')
os.makedirs(ST, exist_ok=True)
BEAST = os.path.join(ST, 'beast.st')
LASTMAP = os.path.join(ST, 'lastmap.st')     # the montage's last map (0x06B) as it starts, before "The End" (this test saves it)
INN = os.path.join(W, 'states', 'srm', '17_The_End_s3.st')
ENDING_MAPS = {0x065, 0x066, 0x067, 0x068, 0x069, 0x06A, 0x06B, 0x06C, 0x092, 0x093, 0x094, 0x095, 0x096, 0x097, 0x098,
               0x099, 0x0B4}
OPTS = {'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on'}
fails = []


def ok(c, what):
    print(('ok   ' if c else 'FAIL ') + what, flush=True)
    if not c:
        fails.append(what)


def monsters(d):
    return [k for k in range(3, 15) if d.u8(0xE000 + k * 0x200) and d.u16(0xE000 + k * 0x200 + 0x182) > 0]


def make_beast():
    d = Drive(opts=OPTS)
    d.load(INN); d.run(5)
    here = d.u16(0xDC)
    assert here == 0x112, 'not the Matango inn: %03x' % here
    d.poke(0xCF4E, 8)                   # the Dark Lich beaten (the save has 4): event 0x429 does nothing short of it
    tp, tn = warp.w16(0x084000 + 2 * here), warp.w16(0x084000 + 2 * (here + 1))
    for i in range((tn - tp) // 2):
        a = 0x080000 + tp + 2 * i
        if 0x800 <= warp.w16(a) < 0xC00:
            d.cmd('rompoke %x %02x %02x' % (a, 0x29, 0x04))           # event 0x429
    hp = warp.w16(0x087000 + 2 * here)
    tbase = 0xC0 - (warp.ROM[0x080000 + hp + 3] & 3)
    hx, hy = d.u16(0xE002), d.u16(0xE004)
    cells = []
    for n in (0, 1):
        base = 0x10000 + d.u16(0xC8 + 2 * n)
        mw, mh = d.u16(0xC0 + 4 * n) >> 4, d.u16(0xC2 + 4 * n) >> 4
        grid = d.peek(base, 128 * mh)
        cells += [(x, y) for y in range(mh) for x in range(mw) if grid[y * 128 + x] >= tbase]
    cx, cy = min(cells, key=lambda c: (c[0] * 16 + 8 - hx) ** 2 + (c[1] * 16 + 8 - hy) ** 2)
    for k in range(3):
        x, y = cx * 16 + 8, cy * 16 + 8
        d.poke(0xE000 + k * 0x200 + 2, x & 255, x >> 8, y & 255, y >> 8)
    d.run(4, 'D')
    for f in range(15000):
        d.run(1, 'B' if f % 30 == 15 and d.u8(0xD0) & 0x80 else '')
        if d.u16(0xDC) == 0xFD and not (d.u8(0xD9) & 0x80) and not d.u8(0xD0) and monsters(d):
            f4e = d.u8(0xCF4E)
            d.poke(0xCF4E, 8)                   # as a real run has it here: the beast's death raises it to 9
            d.run(60)
            print('the beast\'s room: 4E %d on arrival' % f4e)
            d.save(BEAST)
            print('made %s at frame %d (4E %d, monsters %s)' % (BEAST, f, d.u8(0xCF4E), monsters(d)))
            d.close()
            return True
    print('the fight never came: map %03x d9 %02x d0 %02x' % (d.u16(0xDC), d.u8(0xD9), d.u8(0xD0)))
    d.close()
    return False


def game_numbers(d):
    """The card's numbers from the driver's memory, as the game keeps them."""
    n = {'lv': [], 'joined': [], 'wl': [], 'ml': []}
    for k in range(3):
        b = 0xE000 + k * 0x200
        st = d.u8(b)
        n['joined'].append(bool(st & 1) or bool(st & 0x80))
        n['lv'].append(d.u8(b + 0x181) + 1)
        wl = d.peek(b + 0x1C0, 4)
        n['wl'].append([(wl[w >> 1] & 15) if w & 1 else (wl[w >> 1] >> 4) for w in range(8)])
        ml = d.peek(b + 0x1C4, 4)
        n['ml'].append([((ml[s >> 1] & 15) if s & 1 else (ml[s >> 1] >> 4)) if (k == 1 and s != 6) or (k == 2 and s != 7) else 0
                        for s in range(8)])
    g = d.peek(0xCC6A, 3)
    n['gold'] = g[0] | g[1] << 8 | g[2] << 16
    n['spirits'] = sum(1 for v in d.peek(0xCFA8, 8) if v)
    n['orbs'] = sum(min(8, v) for v in d.peek(0xCFB8, 8))
    n['forged'] = sum(min(8, v) for v in d.peek(0xCFB0, 8))
    return n


def same_numbers(a, b):
    return all(a.get(k) == b.get(k) for k in ('names', 'lv', 'exp', 'wl', 'ml', 'gold', 'orbs', 'forged', 'spirits'))


def click(pg, x, y):
    r = pg.evaluate("(function(){var r=document.getElementById('c').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
    e = pg.evaluate('__som.end()')
    pg.mouse.click(r[0] + x * r[2] / e['W'], r[1] + y * r[3] / e['H'])


def click_box(pg, b):
    click(pg, b[0] + b[2] / 2, b[1] + b[3] / 2)


def sign(pg):
    """Three strokes across the field with the mouse (pointer events), as a finger would."""
    r = pg.evaluate("(function(){var r=document.getElementById('c').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
    e = pg.evaluate('__som.end()')
    sx, sy, sw, sh = e['box']['sig']
    k = r[2] / e['W']
    def P(fx, fy):
        return r[0] + (sx + fx * sw) * k, r[1] + (sy + fy * sh) * k
    for stroke in ([(0.1, 0.7), (0.2, 0.3), (0.3, 0.7), (0.4, 0.3)], [(0.5, 0.6), (0.7, 0.4), (0.9, 0.6)], [(0.15, 0.85), (0.85, 0.85)]):
        x, y = P(*stroke[0]); pg.mouse.move(x, y); pg.mouse.down()
        for p in stroke[1:]:
            x, y = P(*p); pg.mouse.move(x, y, steps=6)
        pg.mouse.up()
    pg.wait_for_timeout(100)


def layout(pg, tag):
    e = pg.evaluate('__som.end()')
    b, css, Wp, Hp = e['box'], e['box']['css'], e['W'], e['H']
    vp = pg.evaluate("(function(){var r=document.getElementById('c').getBoundingClientRect();return [r.left,r.top,r.right,r.bottom,innerWidth,innerHeight]})()")
    sx, sy, sw, sh = b['sig']
    dx, dy, dw, dh = b['date']
    ok(sw * css >= 200 and sh * css >= 80, '%s: the signature field %d x %d CSS px (200 x 80 at least)' % (tag, sw * css, sh * css))
    ok(dx >= sx + sw and dy == sy and dh == sh and dx + dw <= Wp, '%s: the date and time beside the field, on its row (%s)' % (tag, b['dateLines']))
    btns = b['buttons']
    ok(all(v[1] >= sy + sh and v[0] >= 0 and v[0] + v[2] <= Wp and v[1] + v[3] <= Hp for v in btns.values()) and len(btns) >= 3,
       '%s: the buttons under the field, inside the screen (%s)' % (tag, sorted(btns)))
    fx, fy, fw, fh = b['frame']
    ok(b['head'][3] <= fy and fy + fh <= sy and fh >= 60, '%s: the numbers\' window between the header and the field (%d high)' % (tag, fh))
    ok(vp[0] >= 0 and vp[1] >= 0 and vp[2] <= vp[4] + 0.5 and vp[3] <= vp[5] + 0.5, '%s: the card inside the window, no scrolling' % tag)
    if b.get('tiles'):
        ok(all(t['box'][1] >= fy and t['box'][1] + 18 <= fy + fh for t in b['tiles']), '%s: every tile inside the window' % tag)
    return e


def numbers_match(e, n, tag):
    c = e['snap']
    ok(c and not c.get('partial'), '%s: the card\'s numbers read whole' % tag)
    if not c:
        return
    ok(c['lv'] == n['lv'] and c['gold'] == n['gold'] and c['spirits'] == n['spirits'] and c['orbs'] == n['orbs']
       and c['forged'] == n['forged'], '%s: levels %s gold %s spirits %s orbs %s forged %s, as the game has them (%s %s %s %s %s)' % (
           tag, c['lv'], c['gold'], c['spirits'], c['orbs'], c['forged'], n['lv'], n['gold'], n['spirits'], n['orbs'], n['forged']))
    ok(c['wl'] == n['wl'] and c['ml'] == n['ml'], '%s: every weapon and magic level the record\'s' % tag)
    ok(all(isinstance(s, str) and s for s in c['names']), '%s: the heroes\' names (%s)' % (tag, c['names']))


def lists(pg, tag, n):
    for which, key in (('weapons', 'wl'), ('magic', 'ml')):
        e = pg.evaluate('__som.end()')
        t = [x for x in e['box']['tiles'] if x['list'] == which]
        ok(len(t) == 1, '%s: the %s tile' % (tag, which))
        if not t:
            continue
        click_box(pg, t[0]['box']); pg.wait_for_timeout(150)
        e = pg.evaluate('__som.end()')
        rows = (e['box'].get('list') or {}).get('rows') or []
        heroes = [1, 2] if which == 'magic' else [0, 1, 2]
        want = [[n[key][k][i] if which != 'magic' or (k == 1 and i != 6) or (k == 2 and i != 7) else None for k in heroes] for i in range(8)]
        got = [r[1:] for r in rows]
        ok(e['list'] == which and got == want, '%s: %s\'s list, each level the record\'s (%s)' % (tag, which, got))
        pg.screenshot(path=os.path.join(OUT, '%s_list_%s.png' % (tag, which)))
        click_box(pg, e['box']['buttons']['back']); pg.wait_for_timeout(150)
        ok(pg.evaluate('__som.end().list') is None, '%s: BACK from %s\'s list' % (tag, which))


def drive(srv, frames, step=16, pause=0.04, log=None):
    """The game on by itself, about 4x real time; returns the map at the end."""
    for i in range(0, frames, step):
        with srv.lock:
            srv.d.run(step, 'B' if (i // step) % 3 == 0 else '')
        time.sleep(pause)
    with srv.lock:
        return srv.d.u16(0xDC)


if '--remake' in sys.argv or not os.path.exists(BEAST):
    if not make_beast():
        sys.exit(1)

# ---------------------------------------------------------------- the Dual's mode, the whole ending live
srv = Server(opts=OPTS)
try:
    with srv.browser([(640, 480), (277, 468), (1280, 720)]) as pages:
        A, B, C = pages[0][2], pages[1][2], pages[2][2]
        tags = {id(A): '640x480', id(B): '277x468', id(C): '1280x720'}
        # (each ends in null: Playwright calls a function the string's last expression gives)
        B.evaluate("window.__panel = []; Native.panelOn = function(){ return true; }; Native.panel = function(o){ window.__panel.push(o); }; null")
        C.evaluate("Native.devUsed = function(){ return true; }; null")
        with srv.lock:
            srv.d.load(BEAST); srv.loads += 1; srv.d.run(10)
            m, f4e = srv.d.u16(0xDC), srv.d.u8(0xCF4E)
        ok(m == 0xFD and f4e == 8, 'the Mana Beast\'s room, the fight on (map %03x, 4E %d)' % (m, f4e))
        A.wait_for_timeout(1500)
        for w, h, pg in pages:
            e = pg.evaluate('__som.end()')
            ok(not e['open'] and not e['now'], '%dx%d: no card in the fight' % (w, h))
        with srv.lock:
            for k in monsters(srv.d):
                srv.d.poke(0xE000 + k * 0x200 + 0x182, 0, 0)
        opened = {}
        snaps = {}
        closed_at = None
        signed_b = saved_b = signed_c = False
        n_end = None
        lastmap_saved = False
        seen_maps = []
        last_map_change, frames = 0, 0
        t0 = time.time()
        while frames < 40000:
            m = drive(srv, 240)
            frames += 240
            with srv.lock:
                f4e, ctl = srv.d.u8(0xCF4E) & 15, srv.d.u8(0xD9)
            if not seen_maps or seen_maps[-1] != m:
                seen_maps.append(m); last_map_change = frames
            if m == 0x06B and not lastmap_saved:
                with srv.lock:
                    srv.d.save(LASTMAP)
                lastmap_saved = True
            ending = m in ENDING_MAPS or (m == 0xFD and f4e >= 9) or (opened and m == 8)
            for w, h, pg in pages:
                tag = '%dx%d' % (w, h)
                e = pg.evaluate('__som.end()')
                if e['open'] and tag not in opened:
                    opened[tag] = (frames, m, f4e)
                    pg.wait_for_timeout(1200)                  # the once-a-second reads in: the numbers whole
                    e = layout(pg, tag)
                    with srv.lock:
                        n_end = game_numbers(srv.d)
                    numbers_match(e, n_end, tag)
                    snaps[tag] = e['snap']
                    ok('Mana Beast' in ' '.join(e['box']['lines']), '%s: the card says the Mana Beast is defeated' % tag)
                    ok(('Playtest codes were used.' in e['box']['lines']) == (pg is C), '%s: the playtest mark only where the codes were used' % tag)
                    pg.screenshot(path=os.path.join(OUT, '%s_opened.png' % tag))
                    if pg is B:
                        pan = pg.evaluate('window.__panel')
                        ok(pan == [True] and e['auto'], '277x468: the Dual\'s panel asked open with the card (%s, auto %s)' % (pan, e['auto']))
                    lists(pg, tag, n_end)
                if ending and tag in opened and not (pg is A and closed_at):
                    if not e['open']:
                        ok(False, '%s: the card open through the ending (shut at frame %d, map %03x)' % (tag, frames, m))
            # CLOSE on 640 x 480 once the montage is on
            if A and m in ENDING_MAPS and '640x480' in opened and not closed_at:
                click_box(A, A.evaluate('__som.end()')['box']['buttons']['close']); A.wait_for_timeout(200)
                closed_at = frames
                ok(not A.evaluate('__som.end().open'), '640x480: CLOSE shuts the card')
            elif closed_at and m in ENDING_MAPS and frames - closed_at >= 480 and frames - closed_at < 720:
                ok(not A.evaluate('__som.end().open') and A.evaluate('__som.end().shut'), '640x480: still shut 480 frames on (the latch)')
            # sign and save on the side panel, sign only on 16:9
            if m in ENDING_MAPS and '277x468' in opened and not signed_b:
                sign(B); signed_b = True
                e = B.evaluate('__som.end()')
                ok(e['strokes'] == 3 and e['points'] > 12, '277x468: three strokes in the field (%d points)' % e['points'])
                click_box(B, e['box']['buttons']['save']); B.wait_for_timeout(150)
                e = B.evaluate('__som.end()')
                ok(e['saved'] and e['hall'] == 1, '277x468: SAVE keeps the card (%d kept)' % e['hall'])
                B.screenshot(path=os.path.join(OUT, '277x468_saved.png'))
                ok(e['box']['buttons']['cards'][4], '277x468: CARDS answers once a card is kept')
                click_box(B, e['box']['buttons']['cards']); B.wait_for_timeout(150)
                e = B.evaluate('__som.end()')
                hall = B.evaluate('__som.endHall()')
                ok(e['view'] == 'hall' and e['box']['lines'][0] == 'SIGNED CARD 1 OF 1' and len(hall[0]['s']) == 3,
                   '277x468: the signed card in CARDS (%s)' % e['box']['lines'][:1])
                B.screenshot(path=os.path.join(OUT, '277x468_cards.png'))
                click_box(B, e['box']['buttons']['back']); B.wait_for_timeout(150)
                ok(B.evaluate('__som.end().view') == 'card', '277x468: BACK to the card')
                saved_b = True
            if m in ENDING_MAPS and '1280x720' in opened and not signed_c:
                sign(C); signed_c = True
                ok(C.evaluate('__som.end().strokes') == 3, '1280x720: signed, not saved')
            # "The End": the last map, held
            if m == 0x06B and frames - last_map_change > 3000:
                break
        print('maps: %s; opened %s; %.0f s' % (' '.join('%03x' % x for x in seen_maps), opened, time.time() - t0))
        ok(len(opened) == 3, 'every page\'s card opened by itself (%s)' % sorted(opened))
        for tag, (f, m, f4e) in opened.items():
            ok(m in ENDING_MAPS or (m == 0xFD and f4e >= 9) or m == 8, '%s: opened in the ending (map %03x, 4E %d)' % (tag, m, f4e))
        ok(seen_maps[-1] == 0x06B and len([x for x in seen_maps if x in ENDING_MAPS]) >= 17, 'the whole montage played to "The End" (%d of its maps)' % len(set(seen_maps) & ENDING_MAPS))
        for w, h, pg in pages:
            pg.screenshot(path=os.path.join(OUT, '%dx%d_the_end.png' % (w, h)))
        # "The End" has put code over the names, gold and flags by now: the cards keep what they took
        with srv.lock:
            wiped = max(srv.d.peek(0xCF00, 256)) > 15
        ok(wiped, '"The End" has put code over $CF00 (the case the card keeps its numbers for)')
        eC = C.evaluate('__som.end()')
        ok(eC['open'] and '1280x720' in snaps and same_numbers(eC['snap'], snaps['1280x720']),
           '1280x720: the card\'s numbers through "The End" the ones it opened with')
        tiles = [t['value'] for t in (eC['box'] or {}).get('tiles', [])]
        ok(tiles and '-' not in tiles, '1280x720: every tile has its number at "The End" (%s)' % tiles)
        # the game reset: the inn's state, the party the player's again
        with srv.lock:
            srv.d.load(INN); srv.loads += 1; srv.d.run(30)
        A.wait_for_timeout(2500)
        eA, eB, eC = (pg.evaluate('__som.end()') for pg in (A, B, C))
        ok(not eA['open'] and not eA['now'], '640x480: still shut after the ending')
        ok(not eB['open'] and B.evaluate('window.__panel') == [True, False], '277x468: the saved card goes with the ending, the panel let go (%s)' % B.evaluate('window.__panel'))
        ok(eC['open'] and eC['strokes'] == 3, '1280x720: signed and not saved, it stays after the ending')
        for w, h, pg in pages:
            pg.evaluate("__som.set('overlay', 'settings')"); pg.wait_for_timeout(150)
            labels = [x[4] for x in pg.evaluate('__som.hits()')]
            ok('END CARD' in labels, '%dx%d: SETTINGS has END CARD after the ending' % (w, h))
            if pg is A:
                pg.screenshot(path=os.path.join(OUT, '640x480_settings.png'))
                hb = [x for x in pg.evaluate('__som.hits()') if x[4] == 'END CARD'][0]
                click(pg, hb[0] + hb[2] / 2, hb[1] + hb[3] / 2); pg.wait_for_timeout(1300)
                e = pg.evaluate('__som.end()')
                with srv.lock:
                    n_inn = game_numbers(srv.d)
                ok(e['open'] and e['manual'] and 'The run so far.' in e['box']['lines'], '640x480: END CARD opens the file\'s card as it stands')
                numbers_match(e, n_inn, '640x480 END CARD')
                layout(pg, '640x480 END CARD')
                pg.screenshot(path=os.path.join(OUT, '640x480_endcard.png'))
                click_box(pg, e['box']['buttons']['close']); pg.wait_for_timeout(150)
                ok(not pg.evaluate('__som.end().open'), '640x480: CLOSE from END CARD')
            pg.evaluate("__som.set('overlay', null)")
        for w, h, pg in pages:
            info = pg.evaluate('__som.info()')
            ok(not info['drawErr'], '%dx%d: no drawing error (%s)' % (w, h, info['drawErr']))
finally:
    for e in srv.close():
        ok(False, 'dual: page error ' + e)

# ---------------------------------------------------------------- the Link's mode, from the montage's last map
srv = Server(link=True, opts=OPTS)
try:
    with srv.browser([(640, 480)]) as pages:
        pg = pages[0][2]
        with srv.lock:
            srv.d.load(LASTMAP); srv.d.run(10)
            n_last = game_numbers(srv.d)
        drive(srv, 240)
        pg.wait_for_timeout(1500)
        e = pg.evaluate('__som.end()')
        ok(e['open'] and not e['auto'], 'link: the card opens in the montage (no panel)')
        if e['open']:
            layout(pg, 'link 640x480')
            numbers_match(e, n_last, 'link')
            pg.screenshot(path=os.path.join(OUT, 'link_640x480.png'))
            first = e['snap']
            for i in range(12):                                # on into "The End", past its code over $CC00-$CFFF
                drive(srv, 240)
            with srv.lock:
                wiped = max(srv.d.peek(0xCF00, 256)) > 15
            pg.wait_for_timeout(1200)
            e = pg.evaluate('__som.end()')
            ok(wiped and e['open'] and same_numbers(e['snap'], first), 'link: "The End"\'s code over the flags (%s), the card\'s numbers kept' % wiped)
            # a card asked for now (SETTINGS' END CARD while "The End" holds): the last whole reading, not the code
            pg.evaluate('__som.endOpen(true)'); pg.wait_for_timeout(300)
            e = pg.evaluate('__som.end()')
            ok(e['snap'].get('kept') and same_numbers(e['snap'], first), 'link: END CARD at "The End" takes the kept numbers')
            pg.screenshot(path=os.path.join(OUT, 'link_640x480_kept.png'))
        info = pg.evaluate('__som.info()')
        ok(not info['drawErr'], 'link: no drawing error (%s)' % info['drawErr'])
finally:
    for e in srv.close():
        ok(False, 'link: page error ' + e)

print('ENDCARD', 'FAIL: %d' % len(fails) if fails else 'PASS')
sys.exit(1 if fails else 0)
