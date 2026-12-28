#!/usr/bin/env python3
"""SCREEN LOOK is one shader in two places: GfxRenderer.java's SCREEN (the game's picture) and screen.js's BODY (the two
pages). This holds them equal, character for character, and the page's copy in the app equal to the Link's.
And GRAPHICS' switches (0.66): the menu's rows, the settings they are kept in and the renderer's bits stand in three files; each row must
switch its own effect, a setting mean what it always has, and every bit be one of its own.
    python3 tests/gfx/screen_same.py"""
import ast, os, re, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
j = open(os.path.join(R, 'app/src/com/jack/somdual/GfxRenderer.java'), encoding='utf8').read()
s = open(os.path.join(R, '../som-link/page/screen.js'), encoding='utf8').read()
a = j[j.index('static final String SCREEN ='):]; a = a[:a.index(';\n\n')]
A = ''.join(ast.literal_eval(x) for x in re.findall(r'"(?:[^"\\]|\\.)*"', a))
b = s[s.index('var BODY = ['):]; b = b[:b.index("].join('')")]
B = ''.join(ast.literal_eval(x) for x in re.findall(r"'(?:[^'\\]|\\.)*'", b))
ok = A == B and len(A) > 1000 and 'gl_FragColor' in A
print('SCREEN LOOK: Java %d characters, page %d: %s' % (len(A), len(B), 'the same' if ok else 'NOT THE SAME'))
c = os.path.join(R, 'app/assets/link/screen.js')
if os.path.exists(c):
    same = open(c, encoding='utf8').read() == s; ok = ok and same; print("the app's copy of the page's file:", 'the same' if same else 'OLD: build first')
WANT = {'gfxRays': ('SUN RAYS', 'RAYS', 1), 'gfxGlow': ('GLOW', 'GLOW', 2), 'gfxBlur': ('DEPTH BLUR', 'BLUR', 4), 'gfxDepth': ('LAYER DEPTH', 'DEPTH', 8),
        'gfxColor': ('COLOR AND VIGNETTE', 'COLOR', 16), 'gfxShadow': ('SHADOWS', 'SHADOW', 32), 'gfxCloud': ('CLOUD SHADE', 'CLOUD', 64), 'gfxWeather': ('WEATHER', 'WEATHER', 128),
        'gfxWater': ('WATER EFFECTS', 'WATER', 256), 'gfxParticles': ('AMBIENT PARTICLES', 'MOTES', 512), 'gfxMagic': ('MAGIC LIGHTING', 'SPELL', 1024),
        'gfxHeat': ('HEAT HAZE', 'HEAT', 2048), 'gfxDapple': ('DAPPLED SUNLIGHT', 'DAPPLE', 4096)}
m = open(os.path.join(R, 'app/src/com/jack/somdual/MainActivity.java'), encoding='utf8').read(); u = open(os.path.join(R, 'app/assets/menu/menu.js'), encoding='utf8').read()
part = lambda t, a, z: t[t.index(a):].split(z)[0]
keys = re.findall(r'"(gfx\w+)"', part(m, 'GFX_KEYS = {', '}')); names = re.findall(r'GfxRenderer\.(\w+)', part(m, 'GFX_BITS = {', '}'))
bits = {k: int(v) for k, v in re.findall(r'\b([A-Z]+) = (\d+)', part(j, 'static final int RAYS', ';'))}; rows = {k: n for n, k in re.findall(r"\bfx\('([A-Z ]+)', '(gfx\w+)'", u)}
has = {k: (rows.get(k), n, bits.get(n)) for k, n in zip(keys, names)}
same = len(keys) == len(names) == len(WANT) and has == WANT and set(rows) == set(WANT) and sum(bits[n] for n in names) == 8191; ok = ok and same
print("GRAPHICS' %d switches, the menu, the settings and the renderer: %s" % (len(keys), 'agree' if same else 'DIFFER %s' % [(k, has.get(k), WANT.get(k), rows.get(k)) for k in sorted(set(has) | set(WANT) | set(rows)) if has.get(k) != WANT.get(k)]))
sys.exit(0 if ok else 1)