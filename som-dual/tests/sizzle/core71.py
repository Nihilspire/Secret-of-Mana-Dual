#!/usr/bin/env python3
"""core71.py SCENE old|new [--sheet]: the 0.71 GIF's scenes that need the game alone, no page: one core, no browser, about 400 MB.
    bash tests/sizzle/film71.sh core:pickup:old        (reel71.py hands 'core SCENE WHICH' on to here)
The same buttons from the same kept state on two cores: 0.65's driver (old, the build on GitHub) and 0.71's (new), both kept beside the takes
(WORK/drive065, WORK/drive071: 'setup'). WIDESCREEN at 72 a side, NO SLOWDOWN and ALLIES KEEP UP on, as the app has them.
Each take: WORK/<scene>_<which>/seg.mkv, the core's own picture, 800 x 224, 30 a second, lossless. With --sheet also a sheet of it in SHEETS.
    pickup   Flammie comes for the party (states/flammie/predrum.st, the Drum in hand)
    sky      a turn right and back in the late story's sky, the Mana Fortress in it (try_15 over the Pure Land; $E3 bit 6 puts it there, as skyobj.py)
    camera   CENTERED CAMERA on, nothing pressed: the allies fight on (states/scenes/drift_*.st)
    gather   a scene that gathers the party, an ally off the picture (states/scenes/gather_*.st)
Everything filmed is game art: it stays on this PC."""
import json, math, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(1, os.path.dirname(HERE))
W = os.environ.get('SOM_WORK', os.path.expanduser('~/som-work'))
WORK = os.path.join(W, 'sizzle71')
PROJ = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SHEETS = os.path.join(PROJ, 'Renders', 'sizzle-71 sheets')
HOST = os.path.expanduser('~/.cache/som-dual-build/out/host')
DRIVES = {'old': os.path.join(WORK, 'drive065'), 'new': os.path.join(WORK, 'drive071')}
ST = os.path.join(W, 'states')


def setup():
    """Both drivers kept with the takes, so another build while this films changes nothing."""
    os.makedirs(WORK, exist_ok=True)
    for a, b in (('drive065', 'old'), ('drive', 'new')):
        if not os.path.exists(DRIVES[b]):
            shutil.copy2(os.path.join(HOST, a), DRIVES[b])
        x = open(DRIVES[b], 'rb').read()
        print('RESULT %s: %d bytes, knows skyobj: %s' % (b, len(x), b'skyobj' in x))
        assert (b'skyobj' in x) == (b == 'new')


class Film:
    def __init__(self, scene, which, **opts):
        os.environ['SOM_DRIVE'] = DRIVES[which]
        import dualdrive as D
        assert D.DRIVE == DRIVES[which]
        self.name = '%s_%s' % (scene, which)
        self.dir = os.path.join(WORK, self.name)
        shutil.rmtree(self.dir, ignore_errors=True); os.makedirs(self.dir)
        o = {'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on', 'bsnes_mode7_widescreen': '72px'}
        self.d = D.Drive(opts=dict(o, **opts), savedir=os.path.join(self.dir, 'save'))
        self.d.run(60)
        self.p, self.n, self.sheet, self.ppm = None, 0, [], os.path.join(self.dir, 'shot.ppm')

    def names(self):
        """Neutral names (the manual's) over the kept states' own."""
        d = self.d; nm = d.peek(0xCC00, 36)
        for k, s in enumerate(['Randi', 'Primm', 'Popoi']):
            if nm[12 * k] != 0xFF:
                d.poke(0xCC00 + 12 * k, *([0x9B + ord(c) - 65 if c.isupper() else 0x81 + ord(c) - 97 for c in s] + [0] * (12 - len(s))))

    def heal(self):
        for k in range(3):
            b = 0xE000 + 0x200 * k
            if self.d.u8(b) & 1:
                m = self.d.u16(b + 0x184)
                if 0 < m < 10000:
                    self.d.poke(b + 0x182, m & 255, m >> 8)

    def shot(self):
        import numpy as np
        self.d.cmd('shot ' + self.ppm); self.d.sync()
        b = open(self.ppm, 'rb').read().split(b'\n', 3); w, h = map(int, b[1].split())
        assert (w, h) == (800, 224), (w, h)
        x = b[3][:w * h * 3]
        if self.p is None:
            self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-threads', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '800x224', '-r', '30', '-i', '-',
                                       '-c:v', 'libx264rgb', '-qp', '0', '-preset', 'ultrafast', os.path.join(self.dir, 'seg.mkv')], stdin=subprocess.PIPE)
        self.p.stdin.write(x)
        if '--sheet' in sys.argv and self.n % 10 == 0:
            self.sheet.append((self.n, np.frombuffer(x, np.uint8).reshape(224, 800, 3)[:, ::2].copy()))
        self.n += 1

    def take(self, frames, keys=lambda f: '', each=None):
        """frames of the game, every second one a picture."""
        for f in range(0, frames, 2):
            if each:
                each(f)
            self.d.run(2, keys(f)); self.shot()

    def end(self, **more):
        self.p.stdin.close(); self.p.wait(); self.d.close()
        if self.sheet:
            from PIL import Image, ImageDraw
            os.makedirs(SHEETS, exist_ok=True)
            S = Image.new('RGB', (4 * 404, (len(self.sheet) + 3) // 4 * 228), (60, 60, 60))
            for i, (n, a) in enumerate(self.sheet):
                im = Image.fromarray(a); ImageDraw.Draw(im).text((4, 4), '%.1f s' % (n / 30.0), fill=(255, 255, 0)); S.paste(im, (i % 4 * 404, i // 4 * 228))
            S.save(os.path.join(SHEETS, self.name + '.png'))
        print('RESULT %s: %d pictures, %.1f s %s' % (self.name, self.n, self.n / 30.0, json.dumps(more)), flush=True)


def pickup(which):
    f = Film('pickup', which); d = f.d
    d.load(os.path.join(ST, 'flammie', 'predrum.st')); d.run(2, 'B'); d.run(28); d.run(2, 'B'); d.run(250)
    f.take(190)
    f.end()


def sky(which):
    f = Film('sky', which); d = f.d
    d.load(os.path.join(ST, 'flammie', 'try_15_Pure_Land_s1.st')); d.run(2); d.poke(0xE3, d.u8(0xE3) & 0x3F | 0x40); d.run(4)
    far = int(os.environ.get('FAR', 260))                      # the Fortress so far ahead of him
    t = d.u16(0xF6) * 2 * math.pi / 1024; X = int(d.u16(0xFA) - math.sin(t) * far) & 4095; Y = int(d.u16(0xFC) - math.cos(t) * far) & 4095
    d.poke(0x128, X & 255, X >> 8); d.poke(0x12A, Y & 255, Y >> 8); d.run(2)
    f.take(300, lambda n: 'R' if n < 110 else 'L' if n < 300 else '')
    f.end()


def camera(which):
    name = os.environ.get('DRIFT', 'drift_palace'); f = Film('camera', which, dual_qol_camera='on'); d = f.d
    d.load(os.path.join(ST, 'scenes', name + '.st')); d.run(2); f.names(); log = []

    def each(n):
        f.heal()
        if n % 60 == 0:
            k = {1: 0, 2: 1, 4: 2}.get(d.u8(0xD9) & 7, 0); log.append((n, d.u16(0xAA), d.u16(0xE022 + 512 * k)))
    f.take(int(os.environ.get('N', 960)), each=each)
    f.end(state=name, camera_and_leader=log)


def gather(which):
    name = os.environ.get('GATHER', 'gather_ally_above'); f = Film('gather', which, dual_qol_camera='on'); d = f.d
    d.load(os.path.join(ST, 'scenes', name + '.st')); d.run(2); f.names(); log = []

    def each(n):
        if n % 30 == 0:
            log.append((n, '%02x' % d.u8(0xD0), '%02x' % d.u8(0x4E), '%03x' % d.u16(0xDC)))
    walk = os.environ.get('WALK', 'U')                         # held from where 0.71 gives the party back
    f.take(int(os.environ.get('N', 330)), lambda n: walk if n >= 176 else '', each)
    f.end(state=name, event=log)


if __name__ == '__main__':
    if sys.argv[1] == 'setup':
        setup()
    else:
        {'pickup': pickup, 'sky': sky, 'camera': camera, 'gather': gather}[sys.argv[1]](sys.argv[2])
