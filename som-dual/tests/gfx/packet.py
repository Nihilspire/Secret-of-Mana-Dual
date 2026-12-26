"""The core's packet (native/somgfx.inc) read back in Python, and the sprites it was made from: what feetcheck.py and foecheck.py share."""
import os, tempfile
import numpy as np
s8 = lambda v: int(v) - 256 if v > 127 else int(v)
def s16(m, a): return int.from_bytes(bytes(m[a:a + 2]), 'little', signed=True)


def sprites(d):
    """The sprite table the picture was drawn from: (x, its line + 1, the size bit, the character, the base size) each"""
    return [tuple(map(int, s.split(','))) for s in d.cmd('oam', True).split()]


def spots(h):
    """How each foot's shadow lies, as the renderer takes it: [(record, x, y, the soft spot's middle from there, half its width, how much of a
    shadow, 0 to 7, in the air: no long shadow (0.65))]. Before 0.64 the packet had only the reach: its middle, always all of it, and no word of
    whose it is."""
    who = [k for k in range(15) if int(h[3]) >> 8 >> k & 1]; R = []
    for i, v in enumerate(map(int, h[11:26])):
        if not v: continue
        x, y, lo, hi = (v & 2047) - 512, (v >> 11 & 1023) - 256, (v >> 21 & 31) * 2, (v >> 26 & 31) * 2; j = 26 + i // 5 * 2
        m = (int(h[j]) & 0xFFFFFFFF | (int(h[j + 1]) & 0xFFFFFFFF) << 32) >> i % 5 * 12
        R.append((who[i], x, y, (m & 31) * 2 - 32, (m >> 5 & 15) * 2 + 4, m >> 9 & 7, v < 0) if who else (None, x, y, (hi - lo) / 2, min(30, max(8, (lo + hi) / 2)), 7, False))
    return R


def oval(m, q):
    """Does the game draw its own oval on the ground under this record: $C0:E760's rule. Bosses never have the bit and draw one of their own;
    from the moment somebody dies it is off."""
    return bool(m[q + 0x74] & 0x80 and not m[q + 0x0F] and not m[q + 0x0E] & 0x80)


def tile(v, ch, at):
    """The opaque pixels of a 16 x 16 piece, by its character and attributes, from video memory (the sprites' tiles are at $C000)"""
    a = np.zeros((16, 16), bool)
    for y in (0, 1):
        for x in (0, 1):
            t = 0xC000 + 32 * ((at & 1) << 8 | ch + 16 * y & 0xF0 | ch + x & 15); b = np.frombuffer(v[t:t + 32], np.uint8).reshape(2, 8, 2)
            a[8 * y:8 * y + 8, 8 * x:8 * x + 8] = np.unpackbits((b[0, :, 0] | b[0, :, 1] | b[1, :, 0] | b[1, :, 1])[:, None], axis=1)
    a = a[::-1] if at & 0x80 else a
    return a[:, ::-1] if at & 0x40 else a


def own(m, v, w, left, O):
    """{record: which of the picture's pixels its pieces are on}: its place, its height and its pieces, the figure's (+$90) and what it carries
    (+$D0) unless that is on its way through the air, in the sprites' own graphics; only pieces the sprite table O has there. left: where the
    game's x 0 is on the picture"""
    R = {}
    for k in range(15):
        q = 512 * k
        if not m[q] or m[q] & 0x80 or not m[q + 0x83] & 15: continue
        x, y, a = s16(m, q + 0x20) + left, s16(m, q + 0x22) - s16(m, q + 0x45) - (m[q + 0x74] & 127), np.zeros((224, w), bool)
        for p in [q + 0x90 + 4 * i for i in range(m[q + 0x83] & 15)] + [q + 0xD0 + 4 * i for i in range(m[q + 0x84] & 15)]:
            X, Y = x + s8(m[p]), y + s8(m[p + 1])
            if not any(o[3] & 255 == m[p + 2] and abs((o[0] + left - X + 256) % 512 - 256) <= 2 and abs(s8((Y + 1 - o[1]) & 255)) <= 2 for o in O): continue
            j, i = np.nonzero(tile(v, m[p + 2], m[p + 3])); j, i = j + Y, i + X; ok = (j >= 0) & (j < 224) & (i >= 0) & (i < w); a[j[ok], i[ok]] = True
        R[k] = a
    return R


class Play:
    """A saved place on the desktop driver, a frame at a time, as the app runs it."""
    def __init__(self, state, **opts):
        import dualdrive
        self.t = tempfile.mkdtemp(prefix='feet'); self.st = state
        self.d = dualdrive.Drive(opts=dict({'dual_wide': 'on', 'bsnes_mode7_widescreen': '72px', 'dual_oc': 'on', 'dual_allies': 'on', 'dual_gfx': 'on', 'dual_rewind': 'on'}, **opts), savedir=self.t); self.d.run(2); self.again()

    def again(self): self.d.load(self.st); self.d.run(2)

    def packet(self):
        """The packet of the picture as it stands: its ints, its bytes a pixel, the picture's shift at a map's edge"""
        g = os.path.join(self.t, 'g'); self.d.cmd('gfx ' + g, True)
        with open(g, 'rb') as f: h = np.frombuffer(f.read(128), np.int32); w = int(h[1]); c = np.frombuffer(f.read(w * 224), np.uint8).reshape(224, w)
        return h, c, int(self.d.cmd('hpbars', True).split()[1])

    def vram(self): return self.d.dump(os.path.join(self.t, 'm'))[0x20000:0x30000]
