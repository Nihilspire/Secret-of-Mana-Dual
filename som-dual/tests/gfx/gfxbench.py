#!/usr/bin/env python3
"""GRAPHICS (0.59) on the PC: the app's own GfxRenderer.java, its GL calls written by a stand-in GLES20 (mkstub.py, from
Aria of Sorrow Dual's bench) and run again in Chromium's WebGL (replay.html).
    from gfxbench import Bench; b = Bench(1920, 1080); shots = b.run([(name, fx, screen, settle, [files]), ...])   {name: HxWx3 array}
Frames: the driver's "gfx FILE" with dual_gfx on (gfxframes.py makes ~/som-work/gfx/pk)."""
import atexit, base64, io, os, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(HERE, '..', '..', 'app', 'src', 'com', 'jack', 'somdual')
RAYS, GLOW, BLUR, DEPTH, COLOR, SHADOW, CLOUD, WEATHER, WATER, MOTES, SPELL, HEAT, DAPPLE = [1 << i for i in range(13)]
RAIN = 65536        # not an effect: GfxRun's own, "it rains where it can" (1024 until 0.65, AMBIENT PARTICLES' bit now)


class Bench:
    def __init__(self, w=1920, h=1080):
        self.w, self.h = w, h
        self.t = tempfile.mkdtemp(prefix='gfxbench'); atexit.register(shutil.rmtree, self.t, True); src = os.path.join(self.t, 'src')
        subprocess.check_call([sys.executable, os.path.join(HERE, 'mkstub.py'), src])
        subprocess.check_call(['javac', '-nowarn', '-d', os.path.join(self.t, 'out'), os.path.join(src, 'android/opengl/GLES20.java'), os.path.join(APP, 'GfxRenderer.java'),
                               os.path.join(APP, 'GfxMaps.java'), os.path.join(APP, 'GfxWeather.java'), os.path.join(HERE, 'GfxRun.java')])

    def run(self, jobs, errs=None):
        from playwright.sync_api import sync_playwright
        log = os.path.join(self.t, 'gl.jsonl')
        args = ['%s:%d:%d:%s:%s' % (n, fx, sc, st, ','.join(fs)) for n, fx, sc, st, fs in jobs]
        self.live = subprocess.check_output(['java', '-cp', os.path.join(self.t, 'out'), 'com.jack.somdual.GfxRun', log, '%dx%d' % (self.w, self.h)] + args, text=True).strip()
        shots = {}
        with sync_playwright() as p:
            b = p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
            pg = b.new_page(viewport={'width': 400, 'height': 300}); pg.goto('file://' + os.path.join(HERE, 'replay.html'))
            assert pg.evaluate('([w,h]) => init(w,h)', [self.w, self.h]), 'no WebGL'
            buf, n = [], 0
            def flush():
                nonlocal buf, n
                if buf:
                    s = pg.evaluate('l => feed(l)', buf); buf, n = [], 0
                    if s: shots[s] = np.array(Image.open(io.BytesIO(base64.b64decode(pg.evaluate('grab()')))).convert('RGB'))
            for l in open(log):
                buf.append(l); n += len(l)
                if l.startswith('["SHOT"') or n > 8000000: flush()
            flush()
            e = pg.evaluate('errs'); missing = pg.evaluate('Object.keys(U)'); self.samplers = pg.evaluate('samplers()'); b.close()
        self.missing = missing
        if e and errs is None: raise RuntimeError('GL: ' + '\n'.join(e[:6]))
        if errs is not None: errs += e
        os.remove(log)
        return shots