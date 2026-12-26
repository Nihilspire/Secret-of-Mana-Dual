#!/usr/bin/env python3
"""CHARGE METER, mock-ups only (Dec 23, nothing built): the user: "See if Duel could draw a small charge meter over the character
sprite as a toggle. For the charge meter, give me a few designs to pick from".
    python3 tests/chargemock.py OUT        (under ..\\Renders: real frames, game art; OUT/no game art has none)
A real charge at Lofty Mountain (the boy, B held), the numbers read from his record: +$1ED the gauge a swing empties (0 = 100%),
+$1A the count to the next level (0-44, about 1.5 s), +$1B the level, +$19C the highest the weapon goes to ($C0:B354; an AI hero's
is $CC7D + k). Placed as ENEMY HP places a monster's bar: the record of the frame before, the feet less the picture's shift, the
sprite's top 28 above them (a hero's pieces lie 13 above where the record says, all the poses standing 16 high).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from dualdrive import Drive, W  # noqa: E402

OUT = os.path.abspath(sys.argv[1])
NOART = os.path.join(OUT, 'no game art')
os.makedirs(NOART, exist_ok=True)
DARK, EMPTY, GREY, BLUE, GOLD, WHITE = (16, 16, 24), (52, 52, 68), (200, 204, 216), (88, 184, 255), (255, 208, 64), (255, 255, 255)
NUM = {1: ('010', '110', '010', '010', '111'), 2: ('111', '001', '111', '100', '111'), 3: ('111', '001', '111', '001', '111'), 4: ('101', '101', '111', '001', '001'),
       5: ('111', '100', '111', '001', '111'), 6: ('111', '100', '111', '101', '111'), 7: ('111', '001', '010', '010', '010'), 8: ('111', '101', '111', '101', '111')}
NAMES = [('A', 'Slim bar'), ('B', 'Bar and level'), ('C', 'Dots'), ('D', 'Dial')]


def rect(im, x, y, w, h, c):
    for j in range(h):
        for i in range(w):
            if 0 <= x + i < im.width and 0 <= y + j < im.height:
                im.putpixel((x + i, y + j), c)


def num(im, x, y, n, c):
    for j in range(-1, 6):
        for i in range(-1, 4):
            near = any(0 <= j + b < 5 and 0 <= i + a < 3 and NUM[n][j + b][i + a] == '1' for a in (-1, 0, 1) for b in (-1, 0, 1))
            on = 0 <= j < 5 and 0 <= i < 3 and NUM[n][j][i] == '1'
            if near:
                rect(im, x + i, y + j, 1, 1, c if on else DARK)


def bar(im, x, y, w, part, c):
    rect(im, x, y, w + 2, 4, DARK)
    rect(im, x + 1, y + 1, w, 2, EMPTY)
    n = round(w * part)
    rect(im, x + 1, y + 1, n, 2, c)


def draw(im, d, cx, top, s):
    """Design d over a hero: cx the middle, top the sprite's first row; s = (gauge 0-1, level, part of the next, max)."""
    ready, lev, part, mx = s
    full = lev >= mx and part >= 1
    wait = ready < 1
    p = ready if wait else 1 if full else part
    c = GREY if wait else GOLD if full else BLUE
    if d == 'A':
        bar(im, cx - 9, top - 6, 16, p, c)
    elif d == 'B':
        bar(im, cx - 9 + (3 if lev else 0), top - 6, 16, p, c)
        if lev:
            num(im, cx - 10, top - 7, lev, GOLD if full else WHITE)
    elif d == 'C':
        if wait:
            bar(im, cx - 9, top - 6, 16, p, c)
            return
        w = 3 * mx + 1
        x = cx - w // 2
        rect(im, x, top - 6, w, 5, DARK)
        for i in range(mx):
            rect(im, x + 1 + 3 * i, top - 5, 2, 3, EMPTY)
            if i < lev or full:
                rect(im, x + 1 + 3 * i, top - 5, 2, 3, GOLD if full else BLUE)
            elif i == lev:
                h = int(3 * part + 0.34)
                rect(im, x + 1 + 3 * i, top - 5 + 3 - h, 2, h, WHITE)
    elif d == 'D':
        import math
        x0, y0 = cx - 6, top - 14
        for j in range(13):
            for i in range(13):
                r = math.hypot(i - 6, j - 6)
                if r > 6.4:
                    continue
                a = (math.atan2(i - 6, -(j - 6)) / (2 * math.pi)) % 1
                rect(im, x0 + i, y0 + j, 1, 1, DARK if r > 5.5 or r < 3.6 else c if a < p or p >= 1 else EMPTY)
        if lev:
            num(im, x0 + 5, y0 + 4, lev, GOLD if full else WHITE)


def moments():
    """[(caption, picture at game pixels, x, top, state)]"""
    d = Drive(opts={'dual_oc': 'on', 'dual_allies': 'on', 'dual_wide': 'on', 'bsnes_mode7_widescreen': '72px', 'dual_threads': '0'}, savedir=os.path.join(W, 'chg', 'mock'))
    out = []
    for mx, plan in ((None, [('Getting ready', lambda s: 0 < s[0] < 0.51 and s[0] > 0.45), ('Charging to level 1', lambda s: s[0] >= 1 and s[1] == 0 and s[2] > 0.6),
                             ('Level 2, going to 3', lambda s: s[1] == 2 and s[2] > 0.4), ('Full (level 4)', lambda s: s[1] == 4)]),
                     (8, [('Level 5 of 8', lambda s: s[1] == 5 and s[2] > 0.5), ('Full (level 8)', lambda s: s[1] == 8)])):
        d.load(os.path.join(W, 'states', 'srm', '13_Lofty_Mountain_pt_2_s3.st'))
        d.run(60)
        prev, low = None, 1
        for f in range(1500):
            if mx:
                d.poke(0xE19C, mx)
            for q in range(3):
                d.poke(0xE182 + q * 512, 0xE7, 3)
            d.run(1, 'B')
            r = d.peek(0xE000, 512)
            low = max(low, r[0x1ED])
            m = r[0x19C]
            s = (1 - r[0x1ED] / low if r[0x1ED] else 1, r[0x1B], r[0x1A] / 44, m)
            if f > 30 and prev and plan and plan[0][1](s):
                cap = plan.pop(0)[0]
                h = d.cmd('hpbars', True).split()
                fn = os.path.join(W, 'chg', 'm.ppm')
                pw, ph, px = d.shot_ppm(fn)
                im = Image.frombytes('RGB', (pw, ph), bytes(px)).resize((400, 224), Image.NEAREST)
                sx, sy = prev[0x20] | prev[0x21] << 8, prev[0x22] | prev[0x23] << 8
                x = 72 + sx - int(h[1])
                out.append((cap, im, x, sy - prev[0x45] - 28, s))
                print(cap, 'frame', f, 'state', [round(v, 2) for v in s], 'at', x, sy)
            prev = r
            if not plan:
                break
        assert not plan, plan
    d.close()
    return out


def figure():
    """A plain stand-in, ours: no game art."""
    im = Image.new('RGB', (72, 60), (70, 96, 84))
    g = ImageDraw.Draw(im)
    g.ellipse((27, 50, 44, 55), fill=(52, 74, 64))
    g.rounded_rectangle((30, 40, 41, 52), 3, fill=(120, 132, 148))
    g.ellipse((28, 26, 43, 41), fill=(168, 178, 192))
    return im, 36, 26


F = lambda n: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', n) if os.path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf') else ImageFont.load_default(n)


def sheet(M, fn, crop):
    K, LW, TH, G = 4, 190, 40, 8
    cw, ch = 72 * K, 60 * K
    im = Image.new('RGB', (LW + len(M) * (cw + G), TH + len(NAMES) * (ch + G)), (24, 24, 30))
    g = ImageDraw.Draw(im)
    for i, m in enumerate(M):
        g.text((LW + i * (cw + G) + 4, 10), m[0], font=F(19), fill=(230, 230, 236))
    for j, (d, nm) in enumerate(NAMES):
        y = TH + j * (ch + G)
        g.text((14, y + 70), d, font=F(52), fill=GOLD)
        g.text((14, y + 134), nm, font=F(19), fill=(230, 230, 236))
        for i, (cap, pic, x, top, s) in enumerate(M):
            p = pic.copy()
            draw(p, d, x, top, s)
            if crop:
                p = p.crop((x - 36, top - 26, x + 36, top + 34))
            im.paste(p.resize((cw, ch), Image.NEAREST), (LW + i * (cw + G), y))
    im.save(fn)


if __name__ == '__main__':
    M = moments()
    sheet(M, os.path.join(OUT, 'charge meter - designs A to D.png'), True)
    for d, nm in NAMES:
        p = M[2][1].copy()
        draw(p, d, M[2][2], M[2][3], M[2][4])
        p.resize((1200, 672), Image.NEAREST).save(os.path.join(OUT, 'whole picture %s %s.png' % (d, nm)))
    f, x, t = figure()
    sheet([(c, f, x, t, s) for c, _, _, _, s in M], os.path.join(NOART, 'charge meter designs, no game art.png'), False)
