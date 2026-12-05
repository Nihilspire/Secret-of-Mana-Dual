#!/usr/bin/env python3
"""Render ROM (or any file) bytes as SNES tiles, for finding art. Game art: write to the Renders folder only.
    python3 tilesheet.py FILE OFFSET COUNT BPP OUT.png [cols=16] [scale=2] [pal=gray|cgram:DUMP:N]
"""
import sys, struct, zlib


def png(path, w, h, rgb):
    raw = b''.join(b'\x00' + bytes(rgb[y * w * 3:(y + 1) * w * 3]) for y in range(h))
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                           + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))


def tile(data, off, bpp):
    """8x8 indices for a planar SNES tile (2bpp: 16 bytes, 4bpp: 32 bytes, 8bpp: 64)."""
    px = [[0] * 8 for _ in range(8)]
    for y in range(8):
        for p in range(bpp):
            b = data[off + (p // 2) * 16 + y * 2 + (p & 1)] if off + (p // 2) * 16 + y * 2 + (p & 1) < len(data) else 0
            for x in range(8):
                if b >> (7 - x) & 1: px[y][x] |= 1 << p
    return px


def bgr555(c):
    return ((c & 31) * 255 // 31, (c >> 5 & 31) * 255 // 31, (c >> 10 & 31) * 255 // 31)


if __name__ == '__main__':
    f, off, n, bpp, out = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    kw = dict(a.split('=', 1) for a in sys.argv[6:])
    cols, scale = int(kw.get('cols', 16)), int(kw.get('scale', 2))
    data = open(f, 'rb').read()
    pal = None
    if kw.get('pal', 'gray').startswith('cgram:'):
        _, dump, k = kw['pal'].split(':')
        d = open(dump, 'rb').read()
        cg = d[0x32000:0x32200]
        base = int(k) * (1 << bpp)
        pal = [bgr555(cg[(base + i) * 2] | cg[(base + i) * 2 + 1] << 8) for i in range(1 << bpp)]
    if pal is None:
        m = (1 << bpp) - 1
        pal = [(i * 255 // m,) * 3 for i in range(1 << bpp)]
    rows = (n + cols - 1) // cols
    W, H = cols * 9 * scale, rows * 9 * scale
    rgb = bytearray([40, 0, 40] * W * H)
    step = 8 * bpp
    for t in range(n):
        px = tile(data, off + t * step, bpp)
        tx, ty = (t % cols) * 9, (t // cols) * 9
        for y in range(8):
            for x in range(8):
                c = pal[px[y][x]]
                for sy in range(scale):
                    for sx in range(scale):
                        o = (((ty + y) * scale + sy) * W + (tx + x) * scale + sx) * 3
                        rgb[o:o + 3] = bytes(c)
    png(out, W, H, rgb)
