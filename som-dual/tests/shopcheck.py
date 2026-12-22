#!/usr/bin/env python3
"""The shop card (som-link/page/app.js drawShop; Dual 0.17, Link 0.13). The user, Dec 2, on Dual 0.16: "let's make a shop
helper, that lists the item description when the item is highlighted in the shop. I noticed in Neko's shop the items
aren't described".
At each shop state (~/som-work/states/shop, tests/make_shop_states.py: Neko's and Todo Village's rings to buy, Neko's to
sell), in the Dual's mode or the Link's (--link), at the Duo's lower screen (640 x 480) and the Dual's side panel (277 x 468):
  1. the ring turned all the way round with L: after each turn the card is the item at the ring's top ($19D3), its name as
     the ROM's list has it (0xA9E0E), an item's use and how many are carried, a piece of equipment's kind and what it gives
     from the ROM's record (0x103ED0 + 10 e), and for each of the party the change against what they wear (+$1E0 + slot), or
     that they can't wear it (the record's +5) or wear it now; the card's ring icon the pair the game's ring holds for that
     place ($1880 + 2 $180A) and, pixel for pixel, one of the ring's sprites as the game drew them (OAM, video memory,
     CGRAM; Dual 0.18); every item in the ring seen once, and to buy the shop's own list from the ROM (0x18FC32);
     Dual 0.18: Watts's forge too ($1847 = 3; watts_* states): the weapon at the top (9 kind + level) and its kind, the next
     level's name, the orbs found and used, whether he can forge it now (no orb, the price against the gold, or forged as
     far as it goes; the orb part also against the game's own mark, $18A0 + 2 place bit 14, which also draws the icon
     grey) and who holds it; every weapon owned seen once;
  2. gold coming in while the ring is open (a sale) shows no FOUND card;
  3. no card in the field with $1847 left at 1 (it stays after a shop), nor in the normal ring ($7D = 1, $1847 = 0);
  4. (run before 3) a real forge at Watts's (the sword, 400 GP): the card after it is the next level, and no FOUND card.
With --lag the page's reads come as RetroArch gives them, a poll late (the Link's real way; page_live_server /memlag).
With --java (Dec 4; implies --link) they come through the Link app's own RetroArch.java from the stand-in RetroArch.
Pictures (game art) to OUT under ..\\Renders.
    python3 tests/shopcheck.py OUT [--link] [--lag | --java]
"""
import base64, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import page_live_server as pls  # noqa: E402
from dualdrive import W  # noqa: E402

OUT = sys.argv[1]
JAVA = '--java' in sys.argv
LINK = '--link' in sys.argv or JAVA
MODE = 'Link' if LINK else 'Dual'
os.makedirs(OUT, exist_ok=True)
ROM = open(os.path.join(W, 'rom', 'som.sfc'), 'rb').read()
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def dec(b):
    s = ''
    for c in b:
        if c == 0x80: s += ' '
        elif 0x81 <= c <= 0x9A: s += chr(ord('a') + c - 0x81)
        elif 0x9B <= c <= 0xB4: s += chr(ord('A') + c - 0x9B)
        elif 0xB5 <= c <= 0xBE: s += chr(ord('0') + c - 0xB5)
        elif 0xBF <= c <= 0xCA: s += ".,/'\"\":-%!&?"[c - 0xBF]
        else: s += '?'
    return s


def names(o, n):
    out = []
    for i in range(n):
        e = ROM.index(b'\0', o)
        out.append(dec(ROM[o:e])); o = e + 1
    return out


NAMES = names(0xA9E0E, 75)                 # by the game's id - 0x48: the equipment (e 0-63), then the 11 items
WNAMES = names(0xA9ADB, 72)                # Watts's ring: by 9 kind + level (Dual 0.18)
KINDS = names(0x60E2, 8)                   # the weapon kinds, as the page's WEAPONS
PRICE = [ROM[0x18FCFB + 2 * i] | ROM[0x18FCFC + 2 * i] << 8 for i in range(9)]   # Watts's price by the level now


def rec(e):
    r = ROM[0x103ED0 + 10 * e:0x103ED0 + 10 * e + 10]
    return {'def': r[1], 'eva': r[2], 'mdef': r[3], 'who': r[5]}


def shop_ids(n):
    """The ids shop n sells, from its list in the ROM (codes in bank $D8, FF ends; the game's $D0:D45D turns a code to an id)."""
    p = ROM[0x18FC32 + 2 * n] | ROM[0x18FC33 + 2 * n] << 8
    out, o = [], 0x180000 + p
    while ROM[o] != 0xFF and len(out) < 12:
        c = ROM[o]; out.append(c - 0x33 if c < 0xBA else c - 0x32); o += 1
    return out


def gold(d):
    g = d.peek(0xCC6A, 3)
    return g[0] | g[1] << 8 | g[2] << 16


def watts_ring(d):
    """The weapons Watts's ring holds: each kind owned ($CC54 + w not FF) at its level (the low six bits)."""
    return [9 * w + (v & 0x3F) for w, v in enumerate(d.peek(0xCC54, 8)) if v != 0xFF]


def expect(d, gid, mode=1):
    """What the card must say for id gid, from the ROM and the game's memory alone."""
    if mode == 3:                          # Watts's forge: 9 kind + level; the game's own checks in its order ($C0:7B95)
        w, lv = divmod(gid, 9)
        used, got, g = d.u8(0xCFB0 + w), d.u8(0xCFB8 + w), gold(d)
        forge = 'best' if lv >= 8 or used >= 8 else 'orb' if used >= got else 'gold' if g < PRICE[lv] else 'can'
        return {'name': WNAMES[gid], 'kind': KINDS[w], 'next': 'Level %d: %s' % (lv + 1, WNAMES[gid + 1]) if lv < 8 else None,
                'orbs': 'Orbs for it: %d found, %d used.' % (got, used), 'forge': forge, 'price': PRICE[lv] if lv < 8 else None,
                'holder': d.u8(0xCC54 + w) >> 6, 'gold': g, 'got': got}
    if gid >= 0x88:
        n, have = gid - 0x88, 0
        for v in d.peek(0xCC48, 12):
            if v != 0xFF and v & 31 == n:
                have += v >> 5
        return {'name': NAMES[gid - 0x48], 'have': have}
    e = gid - 0x48
    slot = 0 if e < 21 else 1 if e < 42 else 2
    r, table = rec(e), []
    for k in range(3):
        b = 0xE000 + k * 0x200
        st = d.u8(b)
        if not (st & 1 or st & 0x80):
            continue
        worn = d.u8(b + 0x1E0 + slot)
        was = rec(worn) if worn % 21 and worn // 21 == slot else {'def': 0, 'eva': 0, 'mdef': 0}
        can = bool(r['who'] & (0x80 >> k))
        note = "can't wear it" if not can else 'wears it now' if worn == e else ''
        table.append({'k': k, 'worn': worn, 'note': note,
                      'd': None if note else [r['def'] - was['def'], r['eva'] - was['eva'], r['mdef'] - was['mdef']]})
    return {'name': NAMES[e], 'kind': ['Helmet', 'Armor', 'Armlet'][slot],
            'gives': [r['def'], r['eva'], r['mdef']], 'table': table}


def tile4(vr, a):
    t = vr[a:a + 32]
    return [(t[2 * y] >> (7 - x) & 1) | (t[2 * y + 1] >> (7 - x) & 1) << 1 | (t[16 + 2 * y] >> (7 - x) & 1) << 2 |
            (t[17 + 2 * y] >> (7 - x) & 1) << 3 for y in range(8) for x in range(8)]


def ring_sprites(d):
    """The ring's icons as the game draws them now: each 16 x 16 sprite of the OAM buffer ($0800, high table $0A00) with
    priority 3 and palette 4-7, rebuilt from video memory (sprite tiles at byte $C000, name table 1 $2000 on) and CGRAM, as
    RGBA with clear pixels 0."""
    b = d.dump('/tmp/shopcheck_%d.dump' % os.getpid())
    wr, vr, cg = b[:0x20000], b[0x20000:0x30000], b[0x32000:0x32200]
    out = []
    for i in range(128):
        x, y, t, a = wr[0x800 + 4 * i:0x804 + 4 * i]
        if y >= 224 or (a & 0x30) != 0x30 or (a >> 1 & 7) < 4:
            continue
        pal, img = a >> 1 & 7, bytearray(1024)
        for ty in range(2):
            for tx in range(2):
                c = (((t >> 4) + ty) & 15) << 4 | ((t & 15) + tx) & 15
                px = tile4(vr, 0xC000 + (0x2000 if a & 1 else 0) + 32 * c)
                for yy in range(8):
                    for xx in range(8):
                        v = px[8 * yy + xx]
                        if not v:
                            continue
                        X, Y = 8 * tx + xx, 8 * ty + yy
                        if a & 0x40: X = 15 - X
                        if a & 0x80: Y = 15 - Y
                        ci = 128 + 16 * pal + v
                        cv = cg[2 * ci] | cg[2 * ci + 1] << 8
                        r, g, bl = cv & 31, cv >> 5 & 31, cv >> 10 & 31
                        img[(Y * 16 + X) * 4:(Y * 16 + X) * 4 + 4] = bytes((r << 3 | r >> 2, g << 3 | g >> 2, bl << 3 | bl >> 2, 255))
        out.append(bytes(img))
    return out


def card_ok(pages, d, tag):
    with srv.lock:                         # not while the pages are asked: their reads wait for the lock
        gid, mode = d.u8(0x19D3), d.u8(0x1847)
        ex = expect(d, gid, mode)
        cur = d.u8(0x180A)
        # at Watts's too the place is $180A: a forge builds his ring again from the weapon forged ($182E, the kind it
        # starts at), so the places' words move round with it (Dec 3, on the driver)
        # the game's mark on the place ($18A0 + 2 place bit 14): drawn grey (the game's $D0:CBB0); at Watts's, no orb
        no_orb = bool(d.u16(0x18A0 + 2 * cur) & 0x4000)
        slot = tuple(d.peek(0x1880 + 2 * cur, 2))          # the game's (icon, palette) for the ring's place now
        sprites = ring_sprites(d)
    for w, h, pg in pages:
        s = pg.evaluate('__som.shop()')
        dr, now = s['drawn'], s['now']
        quiet = pg.evaluate('__som.info().quiet')
        if not (now and dr and now['id'] == gid and dr['id'] == gid and quiet):
            check(False, '%s %s %dx%d: the card is the ring\'s %02X (now %s, drawn %s, quiet %s)' % (MODE, tag, w, h, gid, now, dr and dr['id'], quiet))
            continue
        said = dr['said']
        joined = ' '.join(said)
        if mode == 3:
            # Watts (Dual 0.18 / Link 0.14): the weapon and its kind, the next level's name, the orbs, whether he can forge
            # it now (the page's reading against the game's own no-orb mark too) and at what price, who holds it
            sent = {'best': 'Forged as far as it goes.', 'orb': 'He needs %s orb for it.' % ('another' if ex['got'] else 'an'),
                    'gold': 'He asks %s GP. You have %s.' % ('{:,}'.format(ex['price'] or 0), '{:,}'.format(ex['gold'])),
                    'can': 'He can forge it now for %s GP.' % '{:,}'.format(ex['price'] or 0)}[ex['forge']]   # 0.30's words
            nxt = ex['next'] is None or (len(said) > 2 and (said[2] == ex['next'] or said[2].endswith('...') and ex['next'].startswith(said[2][:-3])))
            name_ok = said[0] == ex['name'] or said[0].endswith('...') and ex['name'].startswith(said[0][:-3])
            orb_ok = (ex['forge'] in ('gold', 'can')) == (not no_orb) or ex['forge'] == 'best'
            holds = any(s.endswith(' holds it.') for s in said)
            ok = (name_ok and said[1] == ex['kind'] and nxt and ex['orbs'] in joined and sent in joined and orb_ok and
                  dr.get('forge') == ex['forge'] and dr.get('price') == ex['price'] and holds == (ex['holder'] in (1, 2, 3)))
            why = 'name %r %r, next %r, %s %s (%s%s), price %s, %s' % (
                said[0], said[1], said[2] if ex['next'] else None, ex['orbs'], sent, dr.get('forge'),
                '' if orb_ok else ', NOT the game\'s no-orb mark %s' % no_orb, dr.get('price'),
                'a holder' if holds else 'no holder')
        elif gid >= 0x88:
            # 0.30's words (0.29: "You carry 1 of 4.", which read as the first of four pieces)
            carry = 'You have 4, the most you can carry.' if ex['have'] >= 4 else 'You have %d. You can carry 4.' % ex['have'] if ex['have'] else 'You have none.'
            ok = said[0] == ex['name'] and carry in said and len(said) >= 3
            why = 'name %r, carry %r' % (said[0], carry)
        else:
            g = ex['gives']
            shown = 'Gives %d %d%% %d' % tuple(g)
            ok = said[0] == ex['name'] and said[1] == ex['kind'] and dr['gives'] == g and shown in joined and dr['table'] == ex['table']
            why = 'name %r %r, %s%s, party %s' % (said[0], said[1], shown, '' if dr['gives'] == g and shown in joined else ' NOT %s' % dr['gives'],
                                                  ex['table'] if dr['table'] == ex['table'] else '%s, not %s' % (dr['table'], ex['table']))
        # the card's icon (Dual 0.18 / Link 0.14): the pair the game's ring holds for its place now ($1880 + 2 $180A), and
        # its pixels one of the ring's sprites as the game drew them (the same at every size: checked on the first)
        # (Dual 0.18) grey where the game's ring draws the place grey
        icon, grey = tuple(dr.get('icon') or ()), bool(dr.get('grey'))
        if icon != slot or grey != no_orb:
            ok, why = False, why + ', the icon %s%s, the game\'s ring has %s%s' % (icon, ' grey' if grey else '', slot, ' grey' if no_orb else '')
        elif pg is pages[0][2]:
            rgba = base64.b64decode(pg.evaluate('__som.icon(%d, %d, %s)' % (icon + ('true' if grey else 'false',))))
            if rgba not in sprites:
                ok, why = False, why + ', the icon %s%s is not one the game drew (%d ring sprites)' % (icon, ' grey' if grey else '', len(sprites))
            else:
                why += ', the icon %d/%d%s as the game draws it' % (icon + (' grey' if grey else '',))
        neko = tag.startswith('neko_buy')                  # Neko doubles his prices, to buy (the game's $C0:7CE5)
        if neko != ('Neko charges double.' in said):
            ok, why = False, why + ', the Neko line %s' % ('missing' if neko else 'where it is not his shop or a sale')
        x, y, cw, ch = dr['box']
        inside = x >= 0 and y >= 0 and x + cw <= pg.evaluate('__som.info().W') and y + ch <= pg.evaluate('__som.info().H') - 24
        check(ok and inside, '%s %s %dx%d: %02X %s (%s)%s' % (MODE, tag, w, h, gid, ex['name'], why, '' if inside else ', off the screen: %s' % dr['box']))
    return gid


srv = pls.Server(link=LINK, java=JAVA)
if JAVA:
    MODE += ' java'
elif '--lag' in sys.argv:    # the Link page through RetroArch's way: a block a poll late, kept 3 s (page_live_server /memlag)
    srv.mock = srv.mock.replace("get('/mem?s='", "get('/memlag?s='")
    assert '/memlag' in srv.mock
    MODE += ' lag'
with srv.browser([(640, 480), (277, 468)]) as pages:
    pg = pages[0][2]
    for name in ('neko_buy_item', 'neko_buy_armor', 'neko_sell', 'todo_buy_item', 'todo_buy_armor',
                 'watts_menu', 'watts_nogold', 'watts_max', 'watts_north'):
        srv.load_state(name)
        pg.wait_for_timeout(1500)
        d = srv.d
        with srv.lock:
            mode, n, shop, ring = d.u8(0x1847), d.u8(0x180B), d.u8(0x1840), d.u8(0x7D)
            want = shop_ids(shop) if mode == 1 else watts_ring(d) if mode == 3 else None
        check(ring == 1 and mode in ((3,) if name.startswith('watts') else (1, 2)),
              '%s %s: a shop\'s ring is open ($7D %d, $1847 %d, %d items)' % (MODE, name, ring, mode, n))
        # 1. round the ring
        seen = []
        for i in range(n):
            gid = card_ok(pages, d, '%s %d' % (name, i))
            seen.append(gid)
            if i in (0, 1) or mode == 3 or gid < 0x88 and i % 3 == 0:
                for w, h, p in pages:
                    p.screenshot(path=os.path.join(OUT, '%s_%s_%02x_%dx%d.png' % (MODE.lower(), name, gid, w, h)))
            with srv.lock:
                d.tap('L', 40)
                d.sync()
            pg.wait_for_timeout(500)
        check(len(set(seen)) == n and (want is None or sorted(seen) == sorted(want)),
              '%s %s: every item in the ring seen once (%d of %d%s)' % (
                  MODE, name, len(set(seen)), n, '' if want is None else
                  ', %s: %s' % ('the weapons owned' if mode == 3 else 'the ROM\'s list for shop %d' % shop,
                                'the same' if sorted(seen) == sorted(want) else want)))
        # 2. a sale's gold: no FOUND card
        if name == 'neko_sell':
            with srv.lock:
                g0 = d.peek(0xCC6A, 3)
                v = (g0[0] | g0[1] << 8 | g0[2] << 16) + 100
                d.poke(0xCC6A, v & 255, v >> 8 & 255, v >> 16 & 255)
            pg.wait_for_timeout(1600)
            fd = [p.evaluate('__som.found()') for w, h, p in pages]
            check(not any(fd), '%s %s: 100 GP coming in with the ring open shows no FOUND card (%s)' % (MODE, name, fd))
            with srv.lock:
                d.poke(0xCC6A, *g0)
    # 4. a forge at Watts's (Dual 0.18): the sword from level 1 to 2 for 400 GP (B, "Okay?" B, his line B, as a player
    # would); no card while his line shows, no FOUND card for it, and after it the card is the sword at level 2
    srv.load_state('watts_can')
    pg.wait_for_timeout(1500)
    d = srv.d
    card_ok(pages, d, 'watts_can before')
    with srv.lock:
        g0, u0, top0 = gold(d), d.u8(0xCFB1), d.u8(0x19D3)
    notes = []
    for step in range(3):
        with srv.lock:
            d.tap('B', 12)
            d.run(60)
            d.sync()
            st = (d.u8(0x7D), d.u8(0x1847), d.u8(0x19D3))
        pg.wait_for_timeout(700)
        s = [p.evaluate('__som.shop()') for w, h, p in pages]
        fd = [p.evaluate('__som.found()') for w, h, p in pages]
        notes.append((st, [bool(x['drawn']) for x in s], any(fd)))
    with srv.lock:
        g1, u1, top1 = gold(d), d.u8(0xCFB1), d.u8(0x19D3)
    pg.wait_for_timeout(800)
    check(top0 == 0x0A and top1 == 0x0B and u1 == u0 + 1 and g1 == g0 - PRICE[1] and not any(n[2] for n in notes),
          '%s watts forge: the sword %02X to %02X, orbs used %d to %d, %d GP to %d, no FOUND (steps %s)' % (
              MODE, top0, top1, u0, u1, g0, g1, notes))
    card_ok(pages, d, 'watts_can after the forge')
    for w, h, p in pages:
        p.screenshot(path=os.path.join(OUT, '%s_watts_forged_%dx%d.png' % (MODE.lower(), w, h)))
    # 3. no card outside a shop's ring
    srv.load_state('1_Potos_s1')
    pg.wait_for_timeout(1200)
    for tag, pk in (('the field, $1847 left at 1', [(0x1847, 1)]), ('the normal ring', [(0x7D, 1), (0x1847, 0)])):
        with srv.lock:
            was = [(a, srv.d.u8(a)) for a, v in pk]
            for a, v in pk:
                srv.d.poke(a, v)
        pg.wait_for_timeout(900)
        got = [p.evaluate('__som.shop()') for w, h, p in pages]
        check(all(not s['now'] and not s['drawn'] for s in got), '%s: no card in %s (%s)' % (MODE, tag, got))
        with srv.lock:
            for a, v in was:
                srv.d.poke(a, v)
errs = srv.close()
for e in errs:
    print('ERROR', e)
    fails.append(e)
print('SHOP', 'FAIL: %d' % len(fails) if fails else 'PASS')
sys.exit(1 if fails else 0)
