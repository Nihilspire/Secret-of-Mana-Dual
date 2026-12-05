#!/usr/bin/env python3
"""THE OLD ICON, the Rabite (Link 0.1-0.18, Dual 0.1-0.21). Since Dec 3 both apps have the eight Mana Seeds, the user's
pick ("C, the Seeds") from options.py's sheet: `py tools/icon/options.py --use seeds` writes their projects. Running this
script puts the Rabite back over them. options.py borrows its letters and its lettering from here.

Draws the Secret of Mana Link and Dual launcher icons as Pixel Icon Lab projects (54x54 cells, one cell = 2 dp), in the
family's format (Tomb Raider's, Shantae's, Soul Blazer's): pixel art of something in the game, a banded background, DUAL or
LINK lettering. Framework from Soul Blazer Link's draw_icon.py.

The art is drawn here by hand: a Rabite, the game's first and best-known monster, under a soft halo in the Mana Tree's
greens. No pixel comes from the ROM.

    python3 tools/icon/draw_icon.py        writes tools/icon/som_link.pixelicon.json here and
                                           som_dual.pixelicon.json in ../../../som-dual/tools/icon
Then `python3 tools/icon/make_icon.py` in each project turns its json into the APK's mipmaps. Editing the json in Pixel Icon
Lab works too: make_icon.py reads whatever the json holds.
"""
import json
import os

N = 54
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = {'link': os.path.join(HERE, 'som_link.pixelicon.json'),
       'dual': os.path.join(HERE, '..', '..', '..', 'som-dual', 'tools', 'icon', 'som_dual.pixelicon.json')}

PAL = {
    'k': '#181425',                                                        # outline
    'y': '#fee761', 'g': '#feae34', 'o': '#c26a2e',                        # the Rabite's yellow, shaded
    'p': '#f6757a', 'P': '#b55088',                                        # inner ears, mouth
    'w': '#ffffff', 'c': '#c0cbdc',                                        # eye light, teeth
    'T': '#ffffff', 't': '#d3dcea',                                        # lettering
}
BANDS = ['#9fe08a', '#63c74d', '#3e8948', '#265c42', '#193c3e']            # background, centre out: the Mana Tree's greens
RADII = [9.5, 14.5, 20.5, 27.5]
CENTRE = (27.0, 17.0)

RABITE = [                                                                 # 24 wide
    '......kk........kk......',
    '.....kyyk......kyyk.....',
    '.....kypk......kpyk.....',
    '.....kypk......kpyk.....',
    '.....kypk......kpyk.....',
    '.....kyyk......kyyk.....',
    '......kyyk....kyyk......',
    '.......kyykkkkyyk.......',
    '.....kkyyyyyyyyyykk.....',
    '....kyyyyyyyyyyyyyyk....',
    '...kyyyyyyyyyyyyyyyyk...',
    '..kyyyykwyyyyyykwyyyyk..',
    '..kyyyykkyyyyyykkyyyyk..',
    '..kyyyykkyyyyyykkyyyyk..',
    '..kgyyyyyyyykyyyyyyygk..',
    '..kgyyyyyPPPPPPyyyyygk..',
    '..kggyyyyPcPPcPyyyyggk..',
    '...kggyyyyPPPPyyyyggk...',
    '....kggggyyyyyyggggk....',
    '.....kkoggggggggokk.....',
    '.......kkkkkkkkkk.......',
]

GLYPH = {                                                                  # bold, 7 high
    'D': ['1111.', '11.11', '11.11', '11.11', '11.11', '11.11', '1111.'],
    'U': ['11.11', '11.11', '11.11', '11.11', '11.11', '11111', '.111.'],
    'A': ['.111.', '11111', '11.11', '11.11', '11111', '11.11', '11.11'],
    'L': ['11...', '11...', '11...', '11...', '11...', '11111', '11111'],
    'I': ['1111', '.11.', '.11.', '.11.', '.11.', '.11.', '1111'],
    'N': ['11..11', '111.11', '111111', '111111', '11.111', '11..11', '11..11'],
    'K': ['11.11', '11.11', '1111.', '111..', '1111.', '11.11', '11.11'],
}
TEXT_Y = 33


def put(g, art, x0, y0):
    for y, row in enumerate(art):
        for x, c in enumerate(row):
            if c not in '. ' and 0 <= x0 + x < N and 0 <= y0 + y < N:
                g[y0 + y][x0 + x] = PAL[c]


def lettering(g, word, centre=27):
    w = sum(len(GLYPH[c][0]) for c in word) + len(word) - 1
    x = centre - w // 2
    cells = set()
    for c in word:
        for j, row in enumerate(GLYPH[c]):
            for i, v in enumerate(row):
                if v == '1':
                    cells.add((x + i, TEXT_Y + j))
        x += len(GLYPH[c][0]) + 1
    ring = {(a + dx, b + dy) for (a, b) in cells for dx in (-1, 0, 1) for dy in (-1, 0, 1, 2) if dy < 2 or dx == 0} - cells
    x0, x1, y0, y1 = min(a for a, _ in ring) - 1, max(a for a, _ in ring) + 1, TEXT_Y - 2, TEXT_Y + 10
    out, todo = set(), [(x0, y0)]                                           # what the ring doesn't enclose; the rest is a hole
    while todo:
        c = todo.pop()
        if c in out or c in ring or c in cells or not (x0 <= c[0] <= x1 and y0 <= c[1] <= y1):
            continue
        out.add(c)
        todo += [(c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)]
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if (x, y) not in out and (x, y) not in cells:
                g[y][x] = PAL['k']
    for (a, b) in cells:
        g[b][a] = PAL['t'] if b >= TEXT_Y + 5 else PAL['T']


def foreground(word):
    g = [[None] * N for _ in range(N)]
    put(g, RABITE, 27 - 12, 11)                                            # inside the mask's safe circle (16.5 of the middle)
    lettering(g, word)
    return g


def background():
    g = [[BANDS[-1]] * N for _ in range(N)]
    for y in range(N):
        for x in range(N):
            r = ((x + 0.5 - CENTRE[0]) ** 2 + (y + 0.5 - CENTRE[1]) ** 2) ** 0.5
            g[y][x] = next((BANDS[k] for k, q in enumerate(RADII) if r < q), BANDS[-1])
    return g


def layer(g):
    pal = []
    d = []
    for row in g:
        for c in row:
            if c is None:
                d.append(0)
                continue
            if c not in pal:
                pal.append(c)
            d.append(pal.index(c) + 1)
    return {'pal': pal, 'd': d}


def project(kind):
    word = kind.upper()
    used = []
    for c in list(dict.fromkeys(PAL.values())) + BANDS:
        if c not in used:
            used.append(c)
    return {'app': 'pixel-icon-lab', 'v': 1, 'n': N, 'fg': layer(foreground(word)), 'bg': layer(background()),
            'primary': '#ffffff', 'secondary': '#181425', 'palette': 'endesga', 'monoMode': 'light', 'custom': used,
            'recent': used[:8], 'mask': 'circle', 'grid': True, 'guides': True, 'name': 'som_' + kind,
            'label': 'Secret of Mana ' + kind.capitalize(), 'dimOther': False}


if __name__ == '__main__':
    for k, row in enumerate(RABITE):
        assert len(row) == 24, (k, row, len(row))
    for kind, path in OUT.items():
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(project(kind), f, separators=(',', ':'))
        print(os.path.abspath(path))
