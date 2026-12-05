"""Made-up badges for the menu tests (0.34): 64 x 64 PNGs, never RetroAchievements' own pictures. Each is two colours
from its name, a frame and a diamond, so a sharp drawing can be told from a blurred one in the renders."""
import struct
import zlib


def made_up_png(seed):
    h = zlib.crc32(seed.encode())
    a = ((h >> 16) & 255, (h >> 8) & 255, h & 255)
    b = tuple(255 - c for c in a)
    rows = []
    for y in range(64):
        row = bytearray(b'\x00')
        for x in range(64):
            edge = x < 4 or y < 4 or x > 59 or y > 59
            diamond = abs(x - 31.5) + abs(y - 31.5) < 20
            row += bytes(b if edge or diamond else a)
        rows.append(bytes(row))
    chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 64, 64, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(b''.join(rows))) + chunk(b'IEND', b''))
