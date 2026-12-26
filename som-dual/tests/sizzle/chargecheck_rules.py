#!/usr/bin/env python3
"""CHARGE METER's rules (ChargeMeter.java's) for the films: the numbers and the looks as ../chargecheck.py has them, which can't
be imported (it reads its command line and runs)."""
DARK, EMPTY, GREY, BLUE, GOLD, WHITE = (16, 16, 24), (52, 52, 68), (200, 204, 216), (88, 184, 255), (255, 208, 64), (255, 255, 255)
DIGIT = [0, 0b010110010010111, 0b111001111100111, 0b111001111001111, 0b101101111001001, 0b111100111001111, 0b111100111101111, 0b111001010010010, 0b111101111101111]
COLOR = {'grey': GREY, 'blue': BLUE, 'gold': GOLD}


def meters(d):
    """state, shift, {k: (gauge, most, count, level, highest, x, top)}"""
    p = d.cmd('charge', True).split()
    return int(p[0]), int(p[1]), {int(q.split(',')[0]): tuple(int(v) for v in q.split(',')[1:]) for q in p[2:]}


def look(state, m):
    """ChargeMeter.set: (color name, fill, level, left, top) or None."""
    g, most, n, lev, mx, x, top = m
    if not state & 1 or state & 2:
        return None
    if g > 0:
        c, f = 'grey', round(16 * max(0, most - g) / max(most, g))
    else:
        if mx <= 0 or (lev <= 0 and n <= 1):
            return None
        c, f = ('gold', 16) if lev >= mx else ('blue', min(16, int(16 * n / 44 + 0.5)))
    lev = max(0, min(8, lev))
    return c, f, lev, x - 9 + (3 if lev else 0), max(2, top - 6)


def draw(P, v, band):
    """GameView.drawCharge on a reelhp.Pic: the frame, the bar, the level's digit with its dark edge."""
    c, f, lev, left, top = v
    left += band
    P.box(left, top, left + 18, top + 4, DARK)
    P.box(left + 1, top + 1, left + 17, top + 3, EMPTY)
    P.box(left + 1, top + 1, left + 1 + f, top + 3, COLOR[c])
    ink = lambda x, y: lev and 0 <= x < 3 and 0 <= y < 5 and DIGIT[lev] >> (14 - y * 3 - x) & 1
    for y in range(-1, 6):
        for x in range(-1, 4):
            X, Y = left - 4 + x, top - 1 + y
            if ink(x, y):
                P.box(X, Y, X + 1, Y + 1, GOLD if c == 'gold' else WHITE)
            elif any(ink(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)):
                P.box(X, Y, X + 1, Y + 1, DARK)
