#!/usr/bin/env python3
"""The places SHADOWS' tests play in, made once into ~/som-work/states/shadows. The game's own load sets the party down by the square asked
for (warp.py's way, the door record's arrival square changed; the door's kind moves them on a few squares).
  place(name)  (0.64, feetcheck.py) from a save with three heroes: merchants who dance on the spot, open ground to walk and run on each way,
               and doors of every kind; the party is put on the square once they are in the player's hands
  foe(kind)    (0.65, foecheck.py) one monster of that kind (0-83) beside the party on a sunny field, whose own list of people and monsters
               is another for the moment it is read (the ROM in memory)
  boss(map)    (0.65, foecheck.py) in a boss's room (camcheck.py's 39), the boss there and the player's hands free
  fallen(map)  (0.72, qolfix.py) the same rooms with three heroes, at the moment the boss's HP is 0
    from shadowstates import place, PLACES        python3 tests/gfx/shadowstates.py [--again]        place()'s, about 20 s; the others as asked for"""
import concurrent.futures as cf, os, shutil, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
import dualdrive  # noqa: E402
from warp import warp, ROM, w16  # noqa: E402
S = os.path.expanduser('~/som-work/states/'); FROM = S + 'srm/5_Gaias_Navel_s3.st'; OUT = S + 'shadows/'
# name: map, the square, the layer they walk on (None: as they come), the button from there
PLACES = {
    'spin_059': (0x059, (29, 37), None, ''), 'spin_103': (0x103, (20, 15), None, ''), 'spin_07e': (0x07E, (24, 16), None, ''),
    'open_U': (0x010, (51, 15), None, 'U'), 'open_D': (0x010, (51, 26), None, 'D'), 'open_L': (0x010, (33, 53), None, 'L'), 'open_R': (0x010, (20, 53), None, 'R'),
    # into a wall: a house whose door opens, one with a floor drawn over it, one on a ledge (they stop in the doorway), one in a castle on layer 2, a cave's mouth
    'in_083': (0x083, (36, 24), 0, 'U'), 'in_071': (0x071, (15, 29), 0, 'U'), 'in_14c': (0x14C, (12, 13), 0, 'U'), 'in_0a7': (0x0A7, (27, 46), 1, 'U'), 'in_19d': (0x19D, (9, 22), 0, 'U'),
    # a way out where everybody stays in sight: a house's foot, a field's edge, a field's edge with no dark
    'out_102': (0x102, (52, 13), 1, 'D'), 'out_056': (0x056, (11, 28), 0, 'L'), 'out_05e': (0x05E, (43, 28), 0, 'L'),
}
FIELD, CELL = 0x017, (48, 78)                                                # where foe()'s monsters come to


def drive():
    t = tempfile.mkdtemp(prefix='shst'); d = dualdrive.Drive(opts={'dual_wide': 'on', 'bsnes_mode7_widescreen': '72px', 'dual_oc': 'on', 'dual_allies': 'on', 'dual_gfx': 'on'}, savedir=t); d.t = t; d.run(2); return d


def heal(d):
    for k in range(3): d.poke(0xE182 + 512 * k, 0xE7, 3, 0xE7, 3)            # nobody falls to a monster on the way


def hands(d, m, most=60):
    """On until the party is in the player's hands on map m; False if it never is"""
    calm = 0
    for _ in range(most):
        heal(d); d.run(10); z = d.peek(0xA0, 0x48); held = z[0x39] & 0x80 or not z[0x39] & 7 or z[0x30] or z[0x44:0x48] != b'\x01\x01\x0f\x0f'
        calm = 0 if held or d.u16(0xDC) & 0x1FF != m else calm + 1
        if calm > 2: return True
    return False


def make(fn, get, again):
    """The state's file, made by get(a driver) if it isn't there."""
    fn = OUT + fn + '.st'
    if os.path.exists(fn) and not again: return fn
    os.makedirs(OUT, exist_ok=True); d = drive()
    try: get(d); d.save(fn + '.new'); os.replace(fn + '.new', fn)
    finally: d.close(); shutil.rmtree(d.t, True)
    return fn


def place(name, again=False):
    m, cell, layer, _ = PLACES[name]

    def get(d):
        d.load(FROM); d.run(5); got = warp(d, m, settle=60, verbose=False, cell=cell)
        if not hands(d, m): raise RuntimeError('%s: reached %03x, never in the player\'s hands' % (name, got & 0xFFF))
        x, y = cell[0] * 16 + 8, cell[1] * 16
        for k in range(3):
            d.poke(0xE002 + 512 * k, x & 255, x >> 8, y & 255, y >> 8)
            if layer is not None: d.poke(0xE00B + 512 * k, d.u8(0xE00B + 512 * k) & 0x7F | layer << 7)
        d.run(30)                                                            # the camera comes along
        heal(d)
    return make(name, get, again)


def folk(d, m, L):
    """Map m's list of people and monsters, in the ROM in memory: only these (kind, x, y), there from the story's start; None: its own again"""
    a, b = w16(0x087000 + 2 * m), w16(0x087000 + 2 * (m + 1)); o = 0x080000 + a + 8
    for i in range((b - a - 8) // 8):
        r = bytearray(ROM[o + 8 * i:o + 8 * i + 8])
        if L is not None: r[0], r[1] = 0, 0x0F if i < len(L) else 0xF0
        if L is not None and i < len(L): r[2], r[3], r[5] = r[2] & 128 | L[i][1], r[3] & 128 | L[i][2], L[i][0]
        d.cmd('rompoke %x %s' % (o + 8 * i, ' '.join('%02x' % v for v in r)))


def there(d, kinds):
    """The records in use of these kinds that have something to draw, on the picture"""
    m = d.peek(0xE000, 0x1E00); at = lambda q: int.from_bytes(m[q:q + 2], 'little', signed=True)
    return [k for k in range(3, 15) if m[512 * k] and not m[512 * k] & 0x80 and m[512 * k + 0x180] in kinds and (m[512 * k + 0x83] & 15 or m[512 * k + 0x180] > 86) and -60 <= at(512 * k + 0x20) <= 316 and 0 <= at(512 * k + 0x22) <= 230]


def foe(kind, again=False):
    def get(d):
        for dx, dy in ((0, 0), (0, -2), (2, 1)):
            d.load(FROM); d.run(5); folk(d, FIELD, [(kind, CELL[0] + 7 + dx, CELL[1] - 1 + dy)]); warp(d, FIELD, settle=60, verbose=False, cell=CELL); ok = hands(d, FIELD, 30); folk(d, FIELD, None)
            for _ in range(10 * ok):
                if there(d, (kind,)): return
                heal(d); d.run(5)
        raise RuntimeError('kind %d never came' % kind)
    return make('foe_%02d' % kind, get, again)


def boss(m, again=False):
    import camcheck as CC
    if m == 0xFD: return S + 'ending/beast.st'                               # the Mana Beast's, no door leads to it: endcard.py's

    def get(d):
        d.load(S + 'srm/1_Potos_s1.st'); d.run(5); name, flag, val = CC.rooms()[m]
        if val is not None: d.poke(0xCF00 + flag, val)
        for q, v in CC.MORE.get(m, ()): d.poke(0xCF00 + q, v)
        warp(d, m, settle=0, verbose=False, cell=CC.UP.get(m))
        for i in range(520):
            if i % 2 == 0: heal(d)
            d.run(2, 'B' if i % 4 == 0 else ''); d.run(3); z = d.peek(0, 0x110)          # through what is said there
            if i > 5 and not z[0xD9] & 0x80 and z[0xD9] & 7 and not z[0xD0] and not z[0x7D] and there(d, range(87, 128)): return
        if not there(d, range(87, 128)): raise RuntimeError('%03x: %s never met' % (m, name))
    return make('boss_%03x' % m, get, again)


def fallen(m, again=False):
    import camcheck as CC

    def get(d):
        d.load(FROM); d.run(5); name, flag, val = CC.rooms()[m]; calm = 0; met = False
        if val is not None: d.poke(0xCF00 + flag, val)
        for q, v in CC.MORE.get(m, ()): d.poke(0xCF00 + q, v)
        warp(d, m, settle=0, verbose=False, cell=CC.UP.get(m))
        for i in range(900):
            if i % 2 == 0: heal(d)
            d.run(2, 'B' if i % 4 == 0 and not calm else ''); d.run(3); z = d.peek(0, 0x110); met |= bool(there(d, range(87, 128)))
            calm = calm + 1 if met and not z[0xD9] & 0x80 and z[0xD9] & 7 and not z[0xD0] and not z[0x7D] else 0
            if calm > 24: break                                              # two seconds in the player's hands: the opening scene is over
        foes = lambda e: [512 * k for k in range(3, 15) if e[512 * k] and 87 <= e[512 * k + 0x180] < 128]
        for i in range(400):
            heal(d); q = foes(d.peek(0xE000, 0x1E00))
            for b in q: d.poke(0xE182 + b, 0, 0)
            d.run(1)
            if not q or i > 2 and not any(d.u16(0xE182 + b) for b in q): break
        if calm < 25 or i > 398: raise RuntimeError('%03x: %s never met or never felled' % (m, name))
        d.poke(0xE386, 40, 40)                                               # the girl's MP
    return make('fallen_%03x' % m, get, again)


if __name__ == '__main__':
    t0 = time.time()
    with cf.ThreadPoolExecutor(4) as ex: print(len(list(ex.map(lambda n: place(n, '--again' in sys.argv), PLACES))), 'places in', OUT, '%.0f s' % (time.time() - t0))
