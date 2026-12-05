#!/usr/bin/env python3
"""Turns this project's Pixel Icon Lab json (tools/icon/*.pixelicon.json, 54x54 cells) into the APK's icon mipmaps, as Pixel
Icon Lab's own export does: adaptive background, foreground and themed (monochrome) layers, the plain and round PNGs, and a
512 px picture beside the json. The same file sits in som-link and som-dual. Needs Pillow.

    python3 tools/icon/make_icon.py                         this project's json into its res folder
    python3 tools/icon/make_icon.py JSON RES [NAME]         any project into any res folder, NAME instead of ic_launcher

Drawn by hand in som-link/tools/icon/draw_icon.py (which writes the json); no pixel comes from the ROM. To change the
icon by hand, open the json in Pixel Icon Lab, save it over, and run this.
"""
import glob
import json
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
DENS = {'mdpi': 1, 'hdpi': 1.5, 'xhdpi': 2, 'xxhdpi': 3, 'xxxhdpi': 4}
DARK = 76.5                                                                # monochrome keeps every cell lighter than this


def rgb(h):
    return tuple(int(h[k:k + 2], 16) for k in (1, 3, 5))


def layer(j, name):
    n, pal, d = j['n'], [rgb(c) + (255,) for c in j[name]['pal']], j[name]['d']
    assert len(d) == n * n, (name, len(d))
    im = Image.new('RGBA', (n, n), (0, 0, 0, 0))
    for k, v in enumerate(d):
        if v:
            im.putpixel((k % n, k // n), pal[v - 1])
    return im


def monochrome(fg):
    im = Image.new('RGBA', fg.size, (0, 0, 0, 0))
    for y in range(fg.height):
        for x in range(fg.width):
            r, g, b, a = fg.getpixel((x, y))
            if a and 0.299 * r + 0.587 * g + 0.114 * b > DARK:
                im.putpixel((x, y), (255, 255, 255, 255))
    return im


def masked(square, size, kind):
    """The visible middle (72 of 108 dp) at size px, in a rounded square or a circle."""
    im = square.resize((size, size), Image.NEAREST)
    k = 8
    m = Image.new('L', (size * k, size * k), 0)
    box = [0, 0, size * k - 1, size * k - 1]
    if kind == 'round':
        ImageDraw.Draw(m).ellipse(box, fill=255)
    else:
        ImageDraw.Draw(m).rounded_rectangle(box, size * k * 0.2, fill=255)
    out = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    out.paste(im, (0, 0), m.resize((size, size), Image.BOX))
    return out


def export(path, res, name='ic_launcher'):
    j = json.load(open(path, encoding='utf-8'))
    n = j['n']
    bg, fg = layer(j, 'bg'), layer(j, 'fg')
    mono = monochrome(fg)
    both = Image.alpha_composite(bg, fg)
    edge = n // 6
    square = both.crop((edge, edge, n - edge, n - edge))
    for dens, s in DENS.items():
        out = os.path.join(res, 'mipmap-' + dens)
        os.makedirs(out, exist_ok=True)
        a, b = int(108 * s), int(48 * s)
        assert a % n == 0, 'a cell is not a whole number of pixels at ' + dens
        for part, im in (('_background', bg), ('_foreground', fg), ('_monochrome', mono)):
            im.resize((a, a), Image.NEAREST).save(os.path.join(out, name + part + '.png'), optimize=True)
        masked(square, b, 'square').save(os.path.join(out, name + '.png'), optimize=True)
        masked(square, b, 'round').save(os.path.join(out, name + '_round.png'), optimize=True)
    out = os.path.join(res, 'mipmap-anydpi-v26')
    os.makedirs(out, exist_ok=True)
    for nm in (name, name + '_round'):
        with open(os.path.join(out, nm + '.xml'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('<?xml version="1.0" encoding="utf-8"?>\n'
                    '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
                    + ''.join('    <%s android:drawable="@mipmap/%s_%s"/>\n' % (p, name, p) for p in ('background', 'foreground', 'monochrome'))
                    + '</adaptive-icon>\n')
    return square


if __name__ == '__main__':
    if len(sys.argv) > 2:
        export(*sys.argv[1:4])
    else:
        src = glob.glob(os.path.join(HERE, '*.pixelicon.json'))
        assert len(src) == 1, src
        root = os.path.join(HERE, '..', '..')
        res = next(p for p in (os.path.join(root, 'linkapp', 'res'), os.path.join(root, 'app', 'res')) if os.path.isdir(p))
        square = export(src[0], res)
        square.resize((512, 512), Image.NEAREST).save(src[0].replace('.pixelicon.json', '-512.png'), optimize=True)
        print('icons written to', os.path.abspath(res))
