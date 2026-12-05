#!/usr/bin/env python3
"""Icon options for Secret of Mana Dual and Link. The user, Dec 3: "We need a different icon for Dual and Link. Render some
options based on the playbook". Each option is in the family's Pixel Icon Lab format (Dual Playbook 06, "Icons"): 54 x 54
cells (2 dp a cell), pixel art of something in the game kept near the middle (the mask's safe circle, 16.5 cells), DUAL or
LINK in 7-row letters across the lower part with a dark plate, a background of five bands between two colours (rings or
diagonals), the Dual and the Link alike but for the word. All drawn here by hand; no pixel comes from the ROM.

    py tools/icon/options.py OUTDIR            the sheet (OUTDIR/icon options.png) and each option's two Pixel Icon Lab
                                               projects (OUTDIR/<key>/som_dual.pixelicon.json, som_link...)
    py tools/icon/options.py --use KEY         writes KEY's projects over tools/icon/som_link.pixelicon.json here and
                                               ../som-dual/tools/icon/som_dual.pixelicon.json; then make_icon.py in each
"""
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_icon                                                          # noqa: E402  layer(), masked(), monochrome()
import draw_icon                                                          # noqa: E402  the Rabite, for the sheet

N = 54
K = '#181425'                                                              # outline and the letters' plate
GLYPH = draw_icon.GLYPH
TEXT_Y = draw_icon.TEXT_Y


def clamp(v):
    return 0.0 if v < 0 else 1.0 if v > 1 else v


def hexc(c):
    return '#%02x%02x%02x' % tuple(int(round(v)) for v in c)


def rgb(h):
    return tuple(int(h[k:k + 2], 16) for k in (1, 3, 5))


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return hexc([a[i] + (b[i] - a[i]) * t for i in range(3)])


def c8(v):
    return (v << 3) | (v >> 2)


def snes(c):                                                               # a 5-bit colour as the launcher's scene.js has it
    return '#%02x%02x%02x' % tuple(c8(v) for v in c)


class Art:
    def __init__(self):
        self.g = [[None] * N for _ in range(N)]

    def px(self, x, y, c):
        if c and 0 <= x < N and 0 <= y < N:
            self.g[y][x] = c

    def get(self, x, y):
        return self.g[y][x] if 0 <= x < N and 0 <= y < N else None

    def disc(self, cx, cy, r, col):
        """Cells whose middles are within r of (cx, cy); col(dx, dy) gives each one's colour (dx, dy over r)."""
        for y in range(int(cy - r) - 1, int(cy + r) + 2):
            for x in range(int(cx - r) - 1, int(cx + r) + 2):
                dx, dy = x + 0.5 - cx, y + 0.5 - cy
                if dx * dx + dy * dy < r * r:
                    self.px(x, y, col(dx / r, dy / r))

    def outline(self, c=K):
        add = [(x, y) for y in range(N) for x in range(N) if self.g[y][x] is None
               and any(self.get(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        for x, y in add:
            self.g[y][x] = c

    def star(self, x, y, mid, arm, big=False):
        """A sparkle: a cell and its four neighbours (two cells out when big)."""
        self.px(x, y, mid)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            self.px(x + dx, y + dy, arm)
            if big:
                self.px(x + 2 * dx, y + 2 * dy, arm)


def ramp(cols, v):
    return cols[int(round(clamp(v) * (len(cols) - 1)))]


def lettering(g, word, plate=K, top='#ffffff', low='#d3dcea'):
    """DUAL or LINK as draw_icon.py letters it: bold 7-row letters on a dark plate that follows their shape."""
    w = sum(len(GLYPH[c][0]) for c in word) + len(word) - 1
    x = 27 - w // 2
    cells = set()
    for c in word:
        for j, row in enumerate(GLYPH[c]):
            for i, v in enumerate(row):
                if v == '1':
                    cells.add((x + i, TEXT_Y + j))
        x += len(GLYPH[c][0]) + 1
    ring = {(a + dx, b + dy) for (a, b) in cells for dx in (-1, 0, 1) for dy in (-1, 0, 1, 2) if dy < 2 or dx == 0} - cells
    x0, x1, y0, y1 = min(a for a, _ in ring) - 1, max(a for a, _ in ring) + 1, TEXT_Y - 2, TEXT_Y + 10
    out, todo = set(), [(x0, y0)]
    while todo:
        c = todo.pop()
        if c in out or c in ring or c in cells or not (x0 <= c[0] <= x1 and y0 <= c[1] <= y1):
            continue
        out.add(c)
        todo += [(c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)]
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if (x, y) not in out and (x, y) not in cells:
                g[y][x] = plate
    for (a, b) in cells:
        g[b][a] = low if b >= TEXT_Y + 5 else top


def radial(bands, centre, radii=(9.5, 14.5, 20.5, 27.5)):
    return [[next((bands[k] for k, q in enumerate(radii)
                   if math.hypot(x + 0.5 - centre[0], y + 0.5 - centre[1]) < q), bands[-1]) for x in range(N)] for y in range(N)]


def diagonal(bands):
    """Five bands across from the upper left (bands[0]) to the lower right, as light falls in the launcher's scene."""
    return [[bands[min(4, int((x + y + 1) / (2 * N) * 5 + 0.0))] for x in range(N)] for y in range(N)]


# ------------------------------------------------------------------ the options
def sword():
    """The Mana Sword standing in a mossy stone, sparkling, on a sky-blue glow."""
    a = Art()
    Y, y, o, O = '#fee761', '#feae34', '#c26a2e', '#733e39'
    W, s, m, d, D = '#ffffff', '#c0cbdc', '#8b9bb4', '#5a6988', '#3a4466'
    r, R = '#e43b44', '#a22633'
    b, B = '#b86f50', '#733e39'
    g, G = '#63c74d', '#3e8948'
    gem = ['#2ce8f5', '#0099db', '#124e89']
    for x, c in ((26, Y), (27, y)):
        a.px(x, 10, c)
    for row, cols in ((11, (y, W, r, o)), (12, (y, r, R, o))):              # the pommel and its red stone
        for i, c in enumerate(cols):
            a.px(25 + i, row, c)
    a.px(26, 13, y); a.px(27, 13, o)
    for row in (14, 15, 16):                                               # the grip, wrapped
        a.px(26, row, b if row % 2 == 0 else B); a.px(27, row, B if row % 2 == 0 else b)
    a.px(19, 16, Y); a.px(34, 16, y)                                       # the guard, its tips turned up
    for x in range(19, 35):
        a.px(x, 17, Y if x < 27 else y)
        a.px(x, 18, y if x < 27 else o)
    a.px(26, 17, gem[0]); a.px(27, 17, gem[1]); a.px(26, 18, gem[1]); a.px(27, 18, gem[2])
    for row in range(19, 28):                                              # the blade
        for i, c in enumerate((W, s, m, d)):
            a.px(25 + i, row, c)
    span = {26: (22, 31), 27: (20, 33), 28: (19, 34), 29: (18, 35), 30: (18, 35), 31: (17, 36)}
    for row, (lo, hi) in span.items():                                     # the stone, the blade going into it
        for x in range(lo, hi + 1):
            if row == 26 and 25 <= x <= 28:
                continue
            above = span.get(row - 1)
            topmost = row == 26 or not (above[0] <= x <= above[1]) or (row == 27 and 25 <= x <= 28)
            if topmost:
                a.px(x, row, g if x < 27 else G)
            else:
                t = (x - lo) / (hi - lo)
                a.px(x, row, ramp([D, d, m, s], 0.9 - 0.75 * t - 0.08 * (row - 28)))
    for x, row in ((23, 29), (24, 30), (31, 28), (32, 29)):                # cracks
        a.px(x, row, D)
    a.px(20, 28, G); a.px(33, 28, G)
    a.outline()
    a.star(20, 21, W, Y)
    a.star(35, 13, W, Y)
    a.px(34, 23, W); a.px(21, 13, W)
    return a.g, radial(['#c8f4ff', '#7fd3f5', '#3a9ad9', '#25609e', '#1b3666'], (27.0, 19.0))


def tree():
    """The Mana Tree whole: a lobed crown over a short trunk and roots, against a sunset, mana motes about it."""
    a = Art()
    greens = ['#193c3e', '#265c42', '#3e8948', '#63c74d', '#a8e07a']
    bark = ['#3e2731', '#733e39', '#b86f50', '#e4a672']
    rows = {r: (25, 28) for r in range(20, 27)}
    rows.update({27: (24, 29), 28: (24, 29), 29: (23, 30), 30: (22, 31), 31: (20, 33)})
    for row, (lo, hi) in rows.items():
        for x in range(lo, hi + 1):
            a.px(x, row, ramp(bark, 0.9 - 0.85 * (x - lo) / max(1, hi - lo)))
    a.px(21, 30, bark[2]); a.px(32, 30, bark[1])                           # roots
    a.px(27, 29, bark[0]); a.px(26, 30, bark[1])

    def lobe(cx, cy, r):
        def col(dx, dy):
            v = 0.5 + 0.42 * (-0.6 * dx - 0.8 * dy)
            if dx * dx + dy * dy > (1 - 1.2 / r) ** 2 and 0.6 * dx + 0.8 * dy > 0.1:
                v -= 0.3                                                   # each lobe's lower right in shadow
            return ramp(greens, v)
        a.disc(cx, cy, r, col)
    for cx, cy, r in ((27.0, 21.5, 6.5), (20.0, 21.0, 5.0), (34.0, 21.0, 5.0), (22.0, 15.5, 4.6), (32.0, 15.5, 4.6),
                      (27.0, 14.5, 5.0)):
        lobe(cx, cy, r)
    a.outline()
    a.star(15, 16, '#ffffff', '#fee761')
    a.star(39, 22, '#ffffff', '#fee761')
    a.px(13, 24, '#fee761'); a.px(40, 14, '#fee761'); a.px(38, 28, '#ffffff')
    return a.g, radial(['#fff0a8', '#ffc966', '#f58b57', '#c0506a', '#5b2f63'], (27.0, 18.0))


def seeds():
    """The eight Mana Seeds in a ring (the ring menu's shape), joined by a gold line, a sparkle in the middle."""
    a = Art()
    C, R = (27.0, 21.0), 8.0
    for y in range(N):                                                     # the ring line
        for x in range(N):
            dist = math.hypot(x + 0.5 - C[0], y + 0.5 - C[1])
            if abs(dist - R) < 0.55:
                a.px(x, y, '#fee761' if (y + 0.5) < C[1] else '#feae34')
    cols = ['#fee761', '#e43b44', '#e4a672', '#63c74d', '#0099db', '#b55088', '#2ce8f5', '#e8ecf4']
    for k, base in enumerate(cols):
        ang = math.radians(-90 + 45 * k)
        ox, oy = C[0] + R * math.cos(ang), C[1] + R * math.sin(ang)
        light, dark = mix(base, '#ffffff', 0.5), mix(base, K, 0.5)

        def col(dx, dy, light=light, dark=dark, base=base):
            v = -0.6 * dx - 0.8 * dy
            return light if v > 0.35 else base if v > -0.35 else dark
        a.disc(round(ox * 2) / 2, round(oy * 2) / 2, 2.6, col)
        gx, gy = int(math.floor(round(ox * 2) / 2 - 1.0)), int(math.floor(round(oy * 2) / 2 - 1.0))
        a.px(gx, gy, '#ffffff')                                            # each seed's glint
    a.outline()
    for x in (26, 27):                                                     # the sparkle in the middle
        for y in (20, 21):
            a.px(x, y, '#ffffff')
        a.px(x, 18, '#fee761'); a.px(x, 19, '#fff3b0'); a.px(x, 22, '#fff3b0'); a.px(x, 23, '#fee761')
    for y in (20, 21):
        a.px(24, y, '#fee761'); a.px(25, y, '#fff3b0'); a.px(28, y, '#fff3b0'); a.px(29, y, '#fee761')
    return a.g, radial(['#4a3f7a', '#3a3266', '#2c2552', '#221c42', '#1a1530'], C)


def trunk():
    """The launcher's own picture in small: the giant tree's mossy trunk rising out of the leaves, roots spread, mana motes
    rising beside it; in the launcher scene's own SNES colours (app/assets/menu/scene.js), light falling from the upper
    left in five diagonal bands."""
    a = Art()
    bark = [snes(c) for c in ([3, 3, 3], [5, 5, 4], [7, 8, 5], [10, 11, 7], [13, 14, 9], [17, 18, 11], [21, 22, 14])]
    moss = [snes(c) for c in ([4, 7, 3], [6, 10, 3], [9, 14, 4], [13, 18, 5], [18, 22, 7], [24, 26, 10])]
    leaves = [snes(c) for c in ([1, 4, 2], [3, 7, 3], [5, 10, 4], [8, 14, 5], [12, 18, 6], [17, 23, 8])]
    motes = [snes(c) for c in ([10, 22, 18], [18, 31, 24], [27, 31, 28], [31, 31, 31])]
    span = {r: (21, 32) for r in range(10, 26)}
    span.update({26: (20, 33), 27: (19, 34), 28: (18, 35), 29: (17, 36), 30: (15, 38), 31: (14, 39)})
    for row, (lo, hi) in span.items():
        for x in range(lo, hi + 1):
            u = (x + 0.5 - (lo + hi + 1) / 2) / ((hi - lo + 1) / 2)
            u = max(-0.999, min(0.999, u))
            lit = clamp(-0.5 * u + 0.7 * math.sqrt(1 - u * u))
            phi = math.asin(u) * 4.2 + row * 0.33
            q = math.sin(phi)
            v = 0.12 + 0.72 * lit + 0.1 * math.cos(phi)
            if row >= 29:
                v *= 0.8
            if q < -0.72:
                c = ramp(bark, v * 0.4)                                    # a crevice
            elif q > 0.45 and row < 28 and (x * 3 + row * 5) % 7 < 4:
                c = ramp(moss, v)                                          # moss along the folds
            else:
                c = ramp(bark, v)
            a.px(x, row, c)
    for x in range(16, 38):                                                # the leaves the trunk rises out of, hanging over its top
        depth = 3 + 2.2 * math.cos((x + 0.5 - 27) / 11 * math.pi / 2) + ((x * 5) % 3) - 1
        for row in range(9, int(9 + depth) + 1):
            if math.hypot(x + 0.5 - 27, row + 0.5 - 27) > 18.2:
                continue
            v = 0.7 - 0.12 * (row - 9) - 0.25 * (x + 0.5 - 27) / 11 + (0.08 if (x + row) % 2 else 0)
            a.px(x, row, ramp(leaves, v))
    a.outline(K)
    a.star(17, 21, motes[3], motes[1])
    a.star(37, 17, motes[3], motes[1])
    a.px(38, 25, motes[2]); a.px(16, 15, motes[2]); a.px(15, 27, motes[0]); a.px(39, 22, motes[0])
    return a.g, diagonal([snes(c) for c in ([18, 23, 12], [12, 19, 10], [8, 15, 9], [5, 12, 9], [3, 9, 8])])


def rabite():
    """Today's icon (draw_icon.py), for the sheet."""
    j = draw_icon.project('dual')
    return None, j


OPTIONS = [('sword', 'A  The Mana Sword', sword), ('tree', 'B  The Mana Tree', tree),
           ('seeds', 'C  The eight Mana Seeds', seeds), ('trunk', 'D  The launcher\'s trunk', trunk)]


def layer(g):
    pal, d = [], []
    for row in g:
        for c in row:
            if c is None:
                d.append(0)
                continue
            if c not in pal:
                pal.append(c)
            d.append(pal.index(c) + 1)
    return {'pal': pal, 'd': d}


def project(fn, kind):
    fg, bg = fn()
    fg = [row[:] for row in fg]
    lettering(fg, kind.upper())
    used = []
    for g in (fg, bg):
        for row in g:
            for c in row:
                if c and c not in used:
                    used.append(c)
    return {'app': 'pixel-icon-lab', 'v': 1, 'n': N, 'fg': layer(fg), 'bg': layer(bg), 'primary': '#ffffff',
            'secondary': K, 'palette': 'endesga', 'monoMode': 'light', 'custom': used[:32], 'recent': used[:8],
            'mask': 'circle', 'grid': True, 'guides': True, 'name': 'som_' + kind,
            'label': 'Secret of Mana ' + kind.capitalize(), 'dimOther': False}


def pictures(j):
    """From a project: the visible square (36 cells), and the monochrome layer's visible square."""
    bg, fg = make_icon.layer(j, 'bg'), make_icon.layer(j, 'fg')
    e = N // 6
    sq = Image.alpha_composite(bg, fg).crop((e, e, N - e, N - e))
    mono = make_icon.monochrome(fg).crop((e, e, N - e, N - e))
    return sq, mono


def outside_safe(j):
    """Art cells (not the letters) farther than 16.5 cells from the middle, for the sheet's note."""
    fg = make_icon.layer(j, 'fg')
    n = 0
    for y in range(N):
        for x in range(N):
            if fg.getpixel((x, y))[3] and math.hypot(x + 0.5 - 27, y + 0.5 - 27) > 16.5:
                n += 1
    return n


def sheet(out):
    try:
        font, small = ImageFont.truetype('arialbd.ttf', 22), ImageFont.truetype('arial.ttf', 15)
    except OSError:
        font = small = ImageFont.load_default()
    rows = [(k, label, fn) for k, label, fn in OPTIONS] + [('rabite', 'Now: the Rabite', None)]
    BIG, ROWH, LW = 216, 262, 300
    cols = ['DUAL', 'LINK', 'DUAL, round', 'actual size', 'themed']
    W = LW + 3 * (BIG + 24) + 200 + 150
    im = Image.new('RGB', (W, 40 + ROWH * len(rows)), '#26262e')
    dr = ImageDraw.Draw(im)
    xs = [LW, LW + BIG + 24, LW + 2 * (BIG + 24), LW + 3 * (BIG + 24), LW + 3 * (BIG + 24) + 200]
    for x, c in zip(xs, cols):
        dr.text((x, 10), c, fill='#9aa0b4', font=small)
    for i, (key, label, fn) in enumerate(rows):
        y0 = 40 + i * ROWH
        if fn:
            jd, jl = project(fn, 'dual'), project(fn, 'link')
            os.makedirs(os.path.join(out, key), exist_ok=True)
            for kind, j in (('dual', jd), ('link', jl)):
                with open(os.path.join(out, key, 'som_%s.pixelicon.json' % kind), 'w', encoding='utf-8', newline='\n') as f:
                    json.dump(j, f, separators=(',', ':'))
        else:
            jd, jl = draw_icon.project('dual'), draw_icon.project('link')
        sd, md = pictures(jd)
        sl, _ = pictures(jl)
        dr.text((16, y0 + 70), label, fill='#ffffff', font=font)
        note = '%d art cells past the safe circle' % outside_safe(jd)
        dr.text((16, y0 + 102), note, fill='#9aa0b4', font=small)
        im.paste(make_icon.masked(sd, BIG, 'square'), (xs[0], y0), make_icon.masked(sd, BIG, 'square'))
        im.paste(make_icon.masked(sl, BIG, 'square'), (xs[1], y0), make_icon.masked(sl, BIG, 'square'))
        im.paste(make_icon.masked(sd, BIG, 'round'), (xs[2], y0), make_icon.masked(sd, BIG, 'round'))
        for k, size in enumerate((48, 72)):                                # mdpi and xhdpi-ish, as a launcher shows it
            p = make_icon.masked(sd, size, 'square')
            im.paste(p, (xs[3] + k * 64, y0 + 60 + (72 - size)), p)
            p = make_icon.masked(sl, size, 'square')
            im.paste(p, (xs[3] + k * 64, y0 + 150 + (72 - size)), p)
        th = Image.new('RGBA', md.size, (60, 70, 110, 255))
        th.alpha_composite(md)
        p = make_icon.masked(th, 108, 'round')
        im.paste(p, (xs[4], y0 + 50), p)
    path = os.path.join(out, 'icon options.png')
    im.save(path, optimize=True)
    return path


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == '--use':
        fn = dict((k, f) for k, _, f in OPTIONS)[sys.argv[2]]
        for kind, path in draw_icon.OUT.items():
            with open(path, 'w', encoding='utf-8', newline='\n') as f:
                json.dump(project(fn, kind), f, separators=(',', ':'))
            print(os.path.abspath(path))
    else:
        assert len(sys.argv) > 1, __doc__
        print(sheet(sys.argv[1]))
