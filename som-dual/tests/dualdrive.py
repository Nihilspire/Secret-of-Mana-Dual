#!/usr/bin/env python3
"""Python handle on the Dual's desktop driver (native/drive.c: the app's own somcore with bsnes-hd).

    from dualdrive import Drive
    d = Drive(srm='~/som-work/saves/.../x.srm', opts={'dual_wide': 'on'})
    d.boot_file(1); d.shot('x.png'); d.peek(0xdc, 2); d.mem('dc:2'); d.close()
Env: SOM_WORK (~/som-work), SOM_DRIVE (~/.cache/som-dual-build/out/host/drive).
"""
import os, subprocess, struct, zlib

W = os.environ.get('SOM_WORK', os.path.expanduser('~/som-work'))
DRIVE = os.environ.get('SOM_DRIVE', os.path.expanduser('~/.cache/som-dual-build/out/host/drive'))
ROM = os.path.join(W, 'rom/som.sfc')


def write_png(path, w, h, rgb):
    raw = b''.join(b'\x00' + rgb[y * w * 3:(y + 1) * w * 3] for y in range(h))
    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                           + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))


def read_ppm(path):
    b = open(path, 'rb').read()
    p = b.split(b'\n', 3)
    w, h = map(int, p[1].split())
    return w, h, p[3][:w * h * 3]


def ppm_to_png(ppm, png, scale=1, squash=1):
    """squash=2 halves the width (a hires-doubled picture back to game pixels, for looking at)."""
    w, h, px = read_ppm(ppm)
    if squash > 1:
        nw = w // squash
        px = b''.join(px[(y * w + x * squash) * 3:(y * w + x * squash) * 3 + 3] for y in range(h) for x in range(nw))
        w = nw
    if scale > 1:
        rows = []
        for y in range(h):
            r = b''.join(px[(y * w + x) * 3:(y * w + x) * 3 + 3] * scale for x in range(w))
            rows += [r] * scale
        px = b''.join(rows); w *= scale; h *= scale
    write_png(png, w, h, px)


class Drive:
    def __init__(self, srm=None, rom=ROM, opts=None, savedir=None):
        env = dict(os.environ)
        o = {'bsnes_entropy': 'None'}          # tests are repeatable: RAM starts the same each run
        o.update(opts or {})
        env['SOM_OPTS'] = ';'.join('%s=%s' % kv for kv in o.items())
        sd = savedir or os.path.join(W, 'dual', 'save')
        os.makedirs(sd, exist_ok=True)
        env['SOM_SAVEDIR'] = sd
        args = [DRIVE, rom] + ([os.path.expanduser(srm)] if srm else [])
        self.p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  text=True, bufsize=1, env=env, cwd=sd)

    def cmd(self, line, reply=False):
        self.p.stdin.write(line + '\n')
        self.p.stdin.flush()
        if reply:
            while True:
                l = self.p.stdout.readline()
                if not l:
                    raise RuntimeError('drive ended')
                if l.startswith('='):
                    return l[1:].strip()
        return None

    def sync(self):
        return self.cmd('frame', True)

    def run(self, n, btns=''):
        self.cmd('run %d %s' % (n, btns))

    def tap(self, b, after=8):
        self.cmd('tap %s %d' % (b, after))

    def peek(self, a, n=1):
        return bytes.fromhex(self.cmd('peek %x %d' % (a, n), True))

    def poke(self, a, *v):
        self.cmd('poke %x %s' % (a, ' '.join('%x' % x for x in v)))

    def u8(self, a):
        return self.peek(a, 1)[0]

    def u16(self, a):
        b = self.peek(a, 2)
        return b[0] | b[1] << 8

    def mem(self, spec):
        return self.cmd('mem ' + spec, True)

    def opt(self, k, v):
        self.cmd('opt %s %s' % (k, v))

    def size(self):
        return [int(x) for x in self.cmd('size', True).split()]

    def bg(self, n):
        return [int(x) for x in self.cmd('bg %d' % n, True).split()]

    def ppu(self):
        return [int(x) for x in self.cmd('ppu', True).split()]

    def line(self, y):
        return [int(x) for x in self.cmd('line %d' % y, True).split()]

    def oam(self):
        r = []
        for e in self.cmd('oam', True).split():
            r.append([int(x) for x in e.split(',')])
        return r

    def rompeek(self, off, n=1):
        return bytes.fromhex(self.cmd('rompeek %x %d' % (off, n), True))

    def pc(self):
        return int(self.cmd('pc', True), 16)

    def shot(self, png, scale=1, squash=1):
        tmp = png + '.ppm'
        self.cmd('shot ' + tmp)
        self.sync()
        ppm_to_png(tmp, png, scale, squash)
        os.remove(tmp)

    def shot_ppm(self, ppm):
        self.cmd('shot ' + ppm)
        self.sync()
        return read_ppm(ppm)

    def dump(self, fn):
        self.cmd('dump ' + fn)
        self.sync()
        return open(fn, 'rb').read()

    def save(self, fn):
        self.cmd('save ' + fn)
        self.sync()

    def load(self, fn):
        r = self.cmd('load ' + fn)
        self.sync()
        return r

    def srm(self, fn):
        return self.cmd('srm ' + fn, True)

    def close(self):
        try:
            self.cmd('quit')
            self.p.wait(10)
        except Exception:
            self.p.kill()
