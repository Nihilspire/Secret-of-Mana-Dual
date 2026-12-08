#!/usr/bin/env python3
"""Secret of Mana Dual: mock-ups of what fills the wide picture's sides where the game has nothing to show, painted into
real frames from the desktop driver (the app's own core), for the user to pick from. Nothing here is in the app.
Where (Nov 30): 105 of the game's 493 maps are narrower than the wide picture's 400 px (castle and palace rooms, boss
rooms, Tasnica, the cannon scenes), and the game select screen (mode 5 hires, which bsnes-hd doesn't widen).
Options for a room narrower than the wide picture:
  1 BLACK                as 0.1 has it
  2 THE EDGE CARRIED ON  the map's edge column repeated outward (a room's own dark surround, or the edge of a place)
  3 GAME WINDOW          each side a window in the style picked in the game's Window Edit ($7E:A24E; frame tiles from the ROM)
  4 LEAVES               the game select screen's leafy backdrop, dimmed, with the window's edge against the picture
and for the game select screen: BLACK (0.1) or THE LEAVES CARRIED ON (its own backdrop, BG1, drawn on from video memory).
    python3 tests/sides_mockups.py         (about 2 minutes) -> ..\\Renders\\sides-0.1\\   (game art: keep it local)
Needs the driver built with `rompoke` and `opt dual_frame` (2026-11-30) and the 1_Potos_s1 state (tests/make_states.py).
"""
import os, sys, zlib, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dualdrive import Drive, W, read_ppm  # noqa: E402
from warp import ROM, warp  # noqa: E402

OUT = os.path.join(HERE, '..', '..', 'Renders', 'sides-0.1')
DIM_ART = 0.60                                    # the window and the leaves, against the game's full light
WIN_TOP, WIN_BOT = (28, 56, 155), (7, 21, 84)     # the game's window blue over black (kit.js: 0.88 of 32,64,176 -> 8,24,96)
FRAME_PAL = [None, (24, 24, 40), (120, 128, 168), (240, 240, 248)]


# ------------------------------------------------------------------ pictures: rows of RGB tuples, 800 x 224 (the app's output)
class Pic:
    def __init__(self, w, h, px=None):
        self.w, self.h = w, h
        self.px = px if px is not None else [[(0, 0, 0)] * w for _ in range(h)]

    @staticmethod
    def from_ppm(path):
        w, h, b = read_ppm(path)
        return Pic(w, h, [[(b[(y * w + x) * 3], b[(y * w + x) * 3 + 1], b[(y * w + x) * 3 + 2]) for x in range(w)] for y in range(h)])

    def copy(self):
        return Pic(self.w, self.h, [r[:] for r in self.px])

    def save(self, path, sy=2):
        raw = bytearray()
        for row in self.px:
            line = b'\x00' + bytes(v for p in row for v in p)
            for _ in range(sy):
                raw += line

        def chunk(t, d):
            return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
        open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', self.w, self.h * sy, 8, 2, 0, 0, 0))
                               + chunk(b'IDAT', zlib.compress(bytes(raw), 6)) + chunk(b'IEND', b''))


def grab(d, tag):
    """The last frame, the sides as masked (masked, left, right, field) and each row's light (0 blank .. 1)."""
    tmp = '/tmp/som_sides_%s.ppm' % tag
    d.cmd('shot ' + tmp)
    d.sync()
    p = Pic.from_ppm(tmp)
    os.remove(tmp)
    s = [int(x) for x in d.cmd('sides', True).split()]
    light = []
    for y in range(p.h):                                   # 224-line mode: row y is line y + 1
        v = int(d.cmd('line %d' % (y + 1), True).split()[9])
        light.append(0.0 if v & 16 else (v & 15) / 15.0)
    return p, s, light


def scale(c, f):
    return (int(c[0] * f + 0.5), int(c[1] * f + 0.5), int(c[2] * f + 0.5))


# ------------------------------------------------------------------ the game's window (kit.js setStyle/box), in game pixels
def tile2(off):
    return [[(ROM[off + y * 2] >> (7 - x) & 1) | (ROM[off + y * 2 + 1] >> (7 - x) & 1) << 1 for x in range(8)] for y in range(8)]


def frame_tiles(style):
    base = 0x12D080 + (style & 7) * 128
    return [tile2(base + k * 16) for k in range(4)]    # corner, top edge, bottom edge, side


def window_game(w, h, style):
    t = frame_tiles(style)
    out = [[None] * w for _ in range(h)]
    for y in range(3, h - 3):
        f = y / max(1, h - 1)
        c = tuple(int(WIN_TOP[i] + (WIN_BOT[i] - WIN_TOP[i]) * f) for i in range(3))
        for x in range(3, w - 3):
            out[y][x] = c

    def put(tile, x0, y0, fx=False, fy=False, wmax=8, hmax=8):
        for yy in range(hmax):
            for xx in range(wmax):
                v = tile[7 - yy if fy else yy][7 - xx if fx else xx]
                if v and 0 <= x0 + xx < w and 0 <= y0 + yy < h:
                    out[y0 + yy][x0 + xx] = FRAME_PAL[v]
    put(t[0], 0, 0); put(t[0], w - 8, 0, fx=True); put(t[0], 0, h - 8, fy=True); put(t[0], w - 8, h - 8, fx=True, fy=True)
    for x in range(8, w - 8, 8):
        put(t[1], x, 0, wmax=min(8, w - 8 - x)); put(t[1], x, h - 8, fy=True, wmax=min(8, w - 8 - x))
    for y in range(8, h - 8, 8):
        put(t[3], 0, y, hmax=min(8, h - 8 - y)); put(t[3], w - 8, y, fx=True, hmax=min(8, h - 8 - y))
    return out


# ------------------------------------------------------------------ the options, painted into the masked columns (game px ml, mr)
def opt_black(p, s, light, ctx):
    return p.copy()


def opt_edge(p, s, light, ctx):
    """The map's edge column (16 game px) repeated outward: the map clamped at its edge."""
    q = p.copy()
    ml, mr = s[1], s[2]
    e0 = (72 - ctx['cam']) * 2                         # world 0 in the picture (output px), and the map's far edge
    e1 = e0 + ctx['mapw'] * 2
    for y in range(p.h):
        row = q.px[y]
        for x in range(ml * 2):
            row[x] = p.px[y][e0 + ((x - e0) % 32)]
        for x in range(p.w - mr * 2, p.w):
            row[x] = p.px[y][e1 - 32 + ((x - e1) % 32)]
    return q


def paint_window(q, x0g, wg, light, style):
    win = window_game(wg, q.h, style)
    for y in range(q.h):
        f = DIM_ART * light[y]
        for xg in range(wg):
            c = win[y][xg]
            if c is not None:
                c = scale(c, f)
                q.px[y][(x0g + xg) * 2] = q.px[y][(x0g + xg) * 2 + 1] = c


def opt_window(p, s, light, ctx):
    q = p.copy()
    ml, mr = s[1], s[2]
    if ml >= 16:
        paint_window(q, 0, ml, light, ctx['style'])
    if mr >= 16:
        paint_window(q, p.w // 2 - mr, mr, light, ctx['style'])
    return q


def opt_leaves(p, s, light, ctx):
    q = p.copy()
    ml, mr = s[1], s[2]
    leaves, edge = ctx['leaves'], frame_tiles(ctx['style'])[3]
    for y in range(p.h):
        f = DIM_ART * light[y]
        for x in list(range(ml * 2)) + list(range(p.w - mr * 2, p.w)):
            q.px[y][x] = scale(leaves.px[y][x], f)
        fe = min(1.0, 0.85 * light[y])
        for k, (xg0, flip) in enumerate(((ml - 8, False), (p.w // 2 - mr, True))):
            if (k == 0 and ml < 8) or (k == 1 and mr < 8):
                continue
            row = edge[y % 8]
            for xx in range(8):
                v = row[7 - xx if flip else xx]
                if v:
                    q.px[y][(xg0 + xx) * 2] = q.px[y][(xg0 + xx) * 2 + 1] = scale(FRAME_PAL[v], fe)
    return q


OPTIONS = [('1  Black', opt_black), ('2  The edge carried on', opt_edge), ('3  Game window', opt_window), ('4  Leaves', opt_leaves)]


# ------------------------------------------------------------------ the game select screen's backdrop (mode 5 BG1) from video memory
def cg(dump, i):
    v = dump[0x32000 + 2 * i] | dump[0x32001 + 2 * i] << 8
    r, g, b = v & 31, v >> 5 & 31, v >> 10 & 31
    return (r << 3 | r >> 2, g << 3 | g >> 2, b << 3 | b >> 2)


def bg1_layer(dump, screen_w, chars_w):
    """The layer, 512 x 256 hires pixels: 4bpp, a 16 x 8 tile is characters n and n + 1 (colour 0 = None)."""
    vr = dump[0x20000:0x30000]

    def word(a):
        a &= 0x7FFF
        return vr[2 * a] | vr[2 * a + 1] << 8
    out = [[None] * 512 for _ in range(256)]
    for ty in range(32):
        for tx in range(32):
            e = word(screen_w + ty * 32 + tx)
            ch, pal, hf, vf = e & 0x3FF, e >> 10 & 7, e >> 14 & 1, e >> 15 & 1
            for half in (0, 1):
                base = chars_w + (ch + (half ^ hf)) * 16
                for row in range(8):
                    r = 7 - row if vf else row
                    p0, p1 = word(base + r), word(base + 8 + r)
                    for col in range(8):
                        bit = col if hf else 7 - col
                        v = (p0 >> bit & 1) | (p0 >> (8 + bit) & 1) << 1 | (p1 >> bit & 1) << 2 | (p1 >> (8 + bit) & 1) << 3
                        if v:
                            out[ty * 8 + row][tx * 16 + half * 8 + col] = cg(dump, pal * 16 + v)
    return out


def layer_wide(layer, hofs, vofs, back, ws=72):
    """800 x 224 output (with ws game pixels a side: (256 + 2 ws) x 2; 0.39), the game's middle at 144..655; hires, so the
    scroll counts twice (checked: 84% of the middle's pixels equal to the game's picture, the rest under its windows)."""
    W2 = (256 + 2 * ws) * 2
    p = Pic(W2, 224)
    for y in range(224):
        src = layer[(y + 1 + vofs) & 255]
        p.px[y] = [src[(X - 2 * ws + hofs * 2) & 511] or back for X in range(W2)]
    return p


def game_select():
    d = Drive(opts={'dual_wide': 'on', 'dual_oc': 'on'})
    d.run(1500); d.tap('T', 10)
    for _ in range(40):
        d.run(30)
        q = d.ppu()
        if q[5] & 0x100 == 0 and (q[5] & 7) == 5 and (q[5] >> 4 & 15) == 15:
            break
    d.run(30)
    sel, s, light = grab(d, 'sel')
    dump = d.dump('/tmp/som_sel.bin')
    b1 = d.bg(0)                                       # tiledata, screen (VRAM words), size, tile size, hofs, vofs, mode
    d.close()
    leaves = layer_wide(bg1_layer(dump, b1[1], b1[0]), b1[4], b1[5], cg(dump, 0))
    wide = sel.copy()
    for y in range(224):
        wide.px[y][0:144] = leaves.px[y][0:144]
        wide.px[y][656:800] = leaves.px[y][656:800]
    return sel, wide, leaves


# ------------------------------------------------------------------ labels in the game's own font (0x12DC00, 8 x 12, hires)
def code(ch):
    k = ord(ch)
    if ch == ' ':
        return 0x80
    if 97 <= k <= 122:
        return 0x81 + k - 97
    if 65 <= k <= 90:
        return 0x9B + k - 65
    if 48 <= k <= 57:
        return 0xB5 + k - 48
    p = ".,/'“”:-%!&?".find(ch)
    return 0xBF + p if p >= 0 else -1


def text(sheet, s, x, y, col=(248, 248, 248), sy=2):
    for ch in s:
        c = code(ch)
        if c < 0:
            x += 6
            continue
        g = ROM[0x12DC00 + (c - 0x80) * 12:0x12DC00 + (c - 0x80) * 12 + 12]
        right = max([cx for r in g for cx in range(8) if r >> (7 - cx) & 1] or [2])
        for gy in range(12):
            for gx in range(8):
                if g[gy] >> (7 - gx) & 1:
                    for k in range(sy):
                        for (dx, dy, cc) in ((1, 1, (16, 16, 24)), (0, 0, col)):
                            yy, xx = y + gy * sy + k + dy, x + gx + dx
                            if 0 <= yy < sheet.h and 0 <= xx < sheet.w:
                                sheet.px[yy][xx] = cc
        x += right + 2 if c != 0x80 else 6
    return x


def blit(sheet, pic, x0, y0, sy=2):
    for y in range(pic.h):
        for k in range(sy):
            if 0 <= y0 + y * sy + k < sheet.h:
                sheet.px[y0 + y * sy + k][x0:x0 + pic.w] = pic.px[y]


def sheet_for(title, note, pics):
    gap, lab, top = 16, 34, 64
    rows = (len(pics) + 1) // 2
    w = 2 * 800 + 3 * gap
    h = top + rows * (lab + 448 + gap) + gap
    sh = Pic(w, h, [[(12, 14, 30)] * w for _ in range(h)])
    text(sh, title, gap, 10, (248, 216, 96))
    text(sh, note, gap, 36, (200, 204, 224), sy=1)
    for i, (label, pic) in enumerate(pics):
        x, y = gap + (i % 2) * (800 + gap), top + (i // 2) * (lab + 448 + gap)
        text(sh, label, x, y + 4)
        blit(sh, pic, x, y + lab)
    return sh


ROOMS = [(0x157, "Elinee's castle, a small room", '256 px wide: 72 px each side past the room'),
         (0x164, 'Ice Palace, the glove orb room', '256 px wide'),
         (0x174, 'Palace of Darkness', '320 px wide: the room sits in grey'),
         (0x11a, 'Matango, the item shop', '336 px wide: the room sits in black'),
         (0x018, 'Tasnica, outside', '320 px wide, out of doors: the edge carried on repeats it')]


def main():
    os.makedirs(OUT, exist_ok=True)
    sel, wide, leaves = game_select()
    sheet_for('The game select screen', "Black as in 0.1, or the game's own leafy backdrop carried on across the sides",
              [('1  Black', sel), ('2  The leaves carried on', wide)]).save(os.path.join(OUT, '0 The game select screen.png'), sy=1)
    overview = []
    for m, name, note in ROOMS:
        d = Drive(opts={'dual_wide': 'on', 'dual_oc': 'on'})
        d.load(os.path.join(W, 'states', 'srm', '1_Potos_s1.st')); d.run(5)
        style = d.u8(0xA24E) & 7
        got = warp(d, m, verbose=False)
        if got != m:
            print('could not reach %03x (%d)' % (m, got)); d.close(); continue
        p, s, light = grab(d, 'room')
        wi = [int(x) for x in d.cmd('wideinfo', True).split()]
        ctx = {'style': style, 'leaves': leaves, 'cam': wi[4] + wi[5], 'mapw': d.u16(0xC0)}
        d.close()
        pics = [(label, fn(p, s, light, ctx)) for label, fn in OPTIONS]
        name_f = '%d %s.png' % (len(overview) + 1, name.replace(',', '').replace("'", ''))
        sheet_for(name, note + '  (window style %d)' % (style + 1), pics).save(os.path.join(OUT, name_f), sy=1)
        overview.append((name, [pp for _, pp in pics]))
        print('%03x %-32s sides %s -> %s' % (m, name, s, name_f))
    gap, lab = 10, 30
    w = 4 * 400 + 5 * gap
    h = 56 + len(overview) * (lab + 224 + gap) + gap
    ov = Pic(w, h, [[(12, 14, 30)] * w for _ in range(h)])
    text(ov, 'Secret of Mana Dual: the sides where a room ends', gap, 8, (248, 216, 96))
    for i, (label, _) in enumerate(OPTIONS):
        text(ov, label, gap + i * (400 + gap), 34, (248, 248, 248), sy=1)
    for r, (name, pics) in enumerate(overview):
        y = 56 + r * (lab + 224 + gap)
        text(ov, name, gap, y + 4, (200, 204, 224), sy=1)
        for i, pic in enumerate(pics):
            blit(ov, Pic(400, 224, [row[0::2] for row in pic.px]), gap + i * (400 + gap), y + lab, sy=1)
    ov.save(os.path.join(OUT, 'Overview - the sides where a room ends.png'), sy=1)
    print('done:', os.path.abspath(OUT))


if __name__ == '__main__':
    main()
