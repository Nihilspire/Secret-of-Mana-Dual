#!/usr/bin/env python3
"""Shop states for tests/shopcheck.py and textfit.py (Dual 0.17 / Link 0.13), each with a shop's ring open:
  neko_buy_item   Neko's shop (shop 1, 11 items) to buy, Candy at the ring's top
  neko_buy_armor  the same, the Bandanna at the top
  neko_sell       his ring to sell
  todo_buy_item   Todo Village's shop (map 0x12A, shop 8, 9 items), Chocolate at the top
  todo_buy_armor  the same, the Chest Guard at the top
  (Dual 0.18) Watts's forge ($1847 = 3; RAM-MAP.md, "Watts's forge"), from 5_Gaias_Navel_s3 with tests/warp.py into
  the Dwarven Village's forge (map 0x126; the sword, spear and bow each have an orb waiting; 7504 GP):
  watts_menu      his ring as it opens: the Power Glove at the top, level 1, no orb
  watts_can       the Broad Sword, level 1 to 2 for 400 GP: he can forge it now
  watts_cannot    the Lode Axe, level 1, no orb
  watts_nogold    the gold poked to 300, the sword at the top: an orb waits, 400 GP short
  watts_max       the glove poked to level 8 (8 orbs found and used): forged as far as it goes
  watts_north     Northtown's forge (map 0x07E, from 11_Empire_s3): the Claymore, level 3 to 4 for 1600 GP; nothing poked
From 1_Potos_s3 (the save at Neko's) and 8_Matango_s1 (Todo's inn, then tests/warp.py into the shop). Each is checked
($7D, $1847, $19D3: RAM-MAP.md, "Shops") before it is saved. The timing matters: B while text still prints skips ahead.
    python3 tests/make_shop_states.py [OUTDIR] [watts]    (default ~/som-work/states/shop; watts: only Watts's)
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dualdrive import Drive, W  # noqa: E402
from warp import warp  # noqa: E402

ARGS = [a for a in sys.argv[1:] if a != 'watts']
OUT = ARGS[0] if ARGS else os.path.join(W, 'states', 'shop')
os.makedirs(OUT, exist_ok=True)
ROM = open(os.path.join(W, 'rom', 'som.sfc'), 'rb').read()


def go(d, steps):
    for s in steps:
        if s[0] == 'run':
            d.run(s[1])
        elif s[0] == 'hold':
            d.run(s[2], s[1])
        else:
            d.tap(s[1], s[2])
    d.sync()


def state(d):
    return dict(mode=d.u8(0x1847), ring=d.u8(0x7D), idx=d.u8(0x180A), n=d.u8(0x180B), shop=d.u8(0x1840), gid=d.u8(0x19D3))


# ------------------------------------------------------------------ Watts's forge (Dual 0.18)
PRICE = [ROM[0x18FCFB + 2 * i] | ROM[0x18FCFC + 2 * i] << 8 for i in range(9)]


def gold(d):
    g = d.peek(0xCC6A, 3)
    return g[0] | g[1] << 8 | g[2] << 16


def leader(d):
    b = d.u8(0xD9) & 7
    return 0xE000 + 0x200 * (0 if b & 1 else 1 if b & 2 else 2)


def walk(d, tx, ty):
    L = leader(d)
    for it in range(160):
        x, y = d.u16(L + 2), d.u16(L + 4)
        if abs(x - tx) > 1:
            d.run(1 if abs(x - tx) < 4 else 3, 'R' if tx > x else 'L')
        elif abs(y - ty) > 1:
            d.run(1 if abs(y - ty) < 4 else 3, 'D' if ty > y else 'U')
        else:
            break
    d.run(4); d.sync()


def talk_to_ring(d):
    """B to talk, then B through his lines until his ring is open."""
    d.tap('B', 12)
    for i in range(12):
        d.run(60); d.sync()
        if d.u8(0x7D) == 1 and d.u8(0x1847) == 3:
            break
        d.tap('B', 12)
    d.run(60); d.sync()


def dwarves(poke=None):
    """The Dwarven Village's forge (map 0x126) from 5_Gaias_Navel_s3: the leader (the girl) below Watts, facing up."""
    d = Drive()
    d.load(os.path.join(W, 'states', 'srm', '5_Gaias_Navel_s3.st')); d.run(5); d.sync()
    assert d.u16(0xDC) == 0x106
    assert warp(d, 0x126, verbose=False) == 0x126
    d.run(60); d.sync()
    d.run(40, 'D'); d.run(60, 'L'); d.run(40, 'D'); d.run(2); d.sync()
    walk(d, 148, 298)
    d.run(40, 'U'); d.run(2); d.sync()
    if poke:
        poke(d)
    talk_to_ring(d)
    return d


def northtown():
    """Northtown's forge (map 0x07E) from 11_Empire_s3 (its inn): warp.py's third door puts the party in the stair room east
    of the forge; then to x 926 y 180, facing right (Watts at 948, 180)."""
    d = Drive()
    d.load(os.path.join(W, 'states', 'srm', '11_Empire_s3.st')); d.run(5); d.sync()
    assert warp(d, 0x7E, 3, verbose=False) == 0x7E
    d.run(60); d.sync()
    d.run(30, 'D'); d.run(100, 'L'); d.run(30, 'U'); d.run(2); d.sync()
    walk(d, 926, 180)
    d.run(6, 'R'); d.run(10); d.sync()
    talk_to_ring(d)
    return d


def watts_save(d, name, gid, can, orb):
    """Checked before it is saved, and again loaded in a fresh driver: his ring open, the weapon at the top, the game's
    no-orb mark ($18A0 + 2 place bit 14) and the forge's checks (orbs, then the price against the gold)."""
    def facts(e):
        w, lv = divmod(e.u8(0x19D3), 9)
        used, found = e.u8(0xCFB0 + w), e.u8(0xCFB8 + w)
        orb_ok = used < 8 and used < found
        f = dict(ring=e.u8(0x7D), mode=e.u8(0x1847), keeper=e.u8(0x185B), gid=e.u8(0x19D3), kind=e.u8(0x1843), lv=e.u8(0x1842),
                 own=e.u8(0xCC54 + w), marked=bool(e.u16(0x18A0 + 2 * e.u8(0x180A)) & 0x4000), orb_ok=orb_ok,
                 can=orb_ok and PRICE[lv] != 0xFFFF and gold(e) >= PRICE[lv], quiet=bool(e.u8(0xD9) & 0x80 and e.u8(0xD0)))
        ok = (f['ring'] == 1 and f['mode'] == 3 and f['keeper'] == 0x9C and f['gid'] == gid and f['kind'] == w and
              f['lv'] == lv == f['own'] & 0x3F and f['marked'] == (not orb) and f['orb_ok'] == orb and f['can'] == can and f['quiet'])
        assert ok, (name, f)
        return f
    f = facts(d)
    fn = os.path.join(OUT, name + '.st')
    d.save(fn)
    e = Drive(); e.load(fn); e.run(30); e.sync(); facts(e); e.close()
    print('watts', name, f)


def make_watts():
    d = dwarves()
    watts_save(d, 'watts_menu', 0x01, False, False)
    d.tap('L', 40); d.run(20); d.sync()
    watts_save(d, 'watts_can', 0x0A, True, True)
    d.tap('L', 40); d.run(20); d.sync()
    watts_save(d, 'watts_cannot', 0x13, False, False)
    d.close()
    d = dwarves(lambda d: d.poke(0xCC6A, 300 & 255, 300 >> 8, 0))
    d.tap('L', 40); d.run(20); d.sync()
    watts_save(d, 'watts_nogold', 0x0A, False, True)
    d.close()
    d = dwarves(lambda d: (d.poke(0xCC54, (d.u8(0xCC54) & 0xC0) | 8), d.poke(0xCFB0, 8), d.poke(0xCFB8, 8)))
    watts_save(d, 'watts_max', 0x08, False, False)
    d.close()
    d = northtown()
    d.tap('L', 40); d.run(20); d.sync()
    watts_save(d, 'watts_north', 0x0C, True, True)
    d.close()


if 'watts' in sys.argv[1:]:
    make_watts()
    print('ok', sorted(x for x in os.listdir(OUT) if x.startswith('watts')))
    sys.exit(0)


# Neko's: up to him, through his words to the buy/sell question
OPEN = ([('run', 30), ('hold', 'U', 20), ('run', 20)] + [('tap', 'B', 12), ('run', 80)] * 4 + [('run', 30), ('tap', 'R', 12), ('run', 40)]
        + [('tap', 'B', 12), ('run', 80)] * 2 + [('run', 30)])
d = Drive()
d.load(os.path.join(W, 'states', 'srm', '1_Potos_s3.st'))
go(d, OPEN)
prompt = os.path.join(OUT, '_neko_prompt.st')
d.save(prompt)
go(d, [('tap', 'B', 12), ('run', 140)])
for f in range(30):                                   # the ring opens, Candy at its top
    if d.u8(0x7D) == 1 and d.u8(0x19D3) == 0x88:
        break
    d.run(10); d.sync()
d.run(30); d.sync()
s = state(d); print('neko buy', s)
assert s['mode'] == 1 and s['ring'] == 1 and s['idx'] == 0 and s['gid'] == 0x88 and s['n'] == 11 and s['shop'] == 1
d.save(os.path.join(OUT, 'neko_buy_item.st'))
go(d, [('tap', 'R', 40)] * 4 + [('run', 30)])
s = state(d); print('neko armor', s)
assert s['mode'] == 1 and s['ring'] == 1 and s['idx'] == 7 and s['gid'] == 0x49
d.save(os.path.join(OUT, 'neko_buy_armor.st'))
d.close()
d = Drive()
d.load(prompt); d.sync()
go(d, [('tap', 'R', 40), ('tap', 'B', 80), ('run', 30)])
s = state(d); print('neko sell', s)
assert s['mode'] == 2 and s['ring'] == 1 and s['gid'] == 0x88
d.save(os.path.join(OUT, 'neko_sell.st'))
d.close()
os.remove(prompt)

# Todo Village's: from the inn into the shop (map 0x12A), to the counter at x 164, y 490, and talk
d = Drive()
d.load(os.path.join(W, 'states', 'srm', '8_Matango_s1.st')); d.run(5); d.sync()
print('reached %x' % warp(d, 0x12A, 3, verbose=False)); d.run(60); d.sync()
for it in range(80):
    x, y = d.u16(0xE002), d.u16(0xE004)
    if abs(x - 164) > 1:
        d.run(1 if abs(x - 164) < 4 else 3, 'R' if 164 > x else 'L')
    elif abs(y - 490) > 1:
        d.run(1 if abs(y - 490) < 4 else 3, 'D' if 490 > y else 'U')
    else:
        break
d.run(10); d.sync()
d.run(8, 'U'); d.run(12)
for k in range(3):
    d.tap('B', 12); d.run(80)
d.run(30); d.sync()
s = state(d); print('todo buy', s)
assert s['mode'] == 1 and s['ring'] == 1 and s['gid'] == 0x89 and s['shop'] == 8
d.save(os.path.join(OUT, 'todo_buy_item.st'))
for i in range(6):
    d.tap('L', 40)
d.run(30); d.sync()
s = state(d); print('todo armor', s)
assert s['gid'] == 0x65
d.save(os.path.join(OUT, 'todo_buy_armor.st'))
d.close()
make_watts()
print('ok', sorted(os.listdir(OUT)))
