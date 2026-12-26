#!/usr/bin/env python3
"""SCREEN LOOK is one shader in two places: GfxRenderer.java's SCREEN (the game's picture) and screen.js's BODY (the two
pages). This holds them equal, character for character, and the page's copy in the app equal to the Link's.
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
sys.exit(0 if ok else 1)