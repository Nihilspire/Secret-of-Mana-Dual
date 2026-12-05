#!/usr/bin/env python3
"""The AI screens side by side, the Dual against the Link (the user, Dec 3: "Make a render of the ai screen difference
between DUAl and Link"). The same moment of the game (the Pure Land save, the three heroes) in both modes of the page, at
the Duo's lower screen (640 x 480): PARTY with each column's small grid, then each hero's AI card. The Dual's card is the
grid itself, a tap on a cell sets it in the game; the Link's is the setting in words and how to change it in the game's
ACT. screen (RetroArch can't call the game's code). Renders only, no checks (tests/aipage.py checks the cards).
Pictures hold the game's letters, frames and sprites: they stay local, under ..\\Renders.
    python3 tests/aicompare.py OUTDIR      OUTDIR/ai dual vs link.png, and each shot on its own
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from page_live_server import Server  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
OPTS = {'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on'}
ST = '15_Pure_Land_s1'
VIEW = (640, 480)
ROWS = [('party', 'PARTY: each hero\'s column, the AI grid in small (their cell gold)', None)] + \
       [('card%d' % k, 'A tap on %s column: the AI card' % who, k) for k, who in ((0, 'the leader\'s'), (1, 'the girl\'s'), (2, 'the sprite\'s'))]


def shoot(link):
    tag = 'link' if link else 'dual'
    srv = Server(link=link, opts=OPTS)
    shots = {}
    with srv.browser([VIEW]) as pages:
        srv.load_state(ST)
        time.sleep(1.5)
        for w, h, pg in pages:
            for key, _, k in ROWS:
                pg.evaluate("__som.set('overlay', null); __som.set('tab', 'party'); __som.set('sel', %s)"
                            % ('null' if k is None else "{kind: 'ai', k: %d}" % k))   # Dual 0.29: the AI card's own kind
                pg.wait_for_timeout(700)
                path = os.path.join(OUT, '%s_%s.png' % (tag, key))
                pg.screenshot(path=path)
                shots[key] = path
        errs = list(srv.errors)
    srv.close()
    print(tag, 'page errors:', errs[:3])
    return shots


def font(size, bold=False):
    for name in (('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'), ('arialbd.ttf' if bold else 'arial.ttf')):
        for d in ('/usr/share/fonts/truetype/dejavu', '/mnt/c/Windows/Fonts', ''):
            try:
                return ImageFont.truetype(os.path.join(d, name) if d else name, size)
            except OSError:
                pass
    return ImageFont.load_default()


dual, link = shoot(False), shoot(True)
F, FB, FH = font(17), font(19, True), font(28, True)
PAD, LAB, W, H = 24, 34, VIEW[0], VIEW[1]
COLS = [('DUAL', dual, '#f8d048', 'The card is the grid, big. A tap on a cell sets it in the game at once, as the game\'s own '
         'ACT. screen does on leaving it. No weapons or how-to.'),
        ('LINK', link, '#88b8f8', 'The card says the setting in words, the charge and who plays the hero, and how to change '
         'it in the game\'s ACT. screen, with the weapons where there\'s room. RetroArch can\'t call the game\'s code, so '
         'the Link can\'t set it.')]


def wrap(text, f, width):
    out, line = [], ''
    for word in text.split():
        t = (line + ' ' + word).strip()
        if f.getlength(t) <= width:
            line = t
        else:
            out.append(line)
            line = word
    return out + [line]


notes = [wrap(c[3], F, W) for c in COLS]
top = 52 + 36 + 22 * max(len(n) for n in notes) + 12
sheet = Image.new('RGB', (PAD * 3 + W * 2, top + len(ROWS) * (H + LAB + PAD) + 10), '#1e1e24')
d = ImageDraw.Draw(sheet)
d.text((PAD, 14), 'Secret of Mana: the AI screens, Dual against Link (the same moment of the game, the Duo\'s lower screen, 640 x 480)',
       fill='#ffffff', font=FB)
for i, (name, _, col, _) in enumerate(COLS):
    x = PAD + i * (W + PAD)
    d.text((x, 50), name, fill=col, font=FH)
    for j, line in enumerate(notes[i]):
        d.text((x, 88 + 22 * j), line, fill=col, font=F)
y = top
for key, label, _ in ROWS:
    y += 6
    d.text((PAD, y), label + (' (the same in both)' if key == 'party' else ''), fill='#c8c8d0', font=F)
    y += LAB - 6
    for i, (name, shots, col, _) in enumerate(COLS):
        x = PAD + i * (W + PAD)
        sheet.paste(Image.open(shots[key]).convert('RGB'), (x, y))
        d.rectangle([x - 2, y - 2, x + W + 1, y + H + 1], outline=col, width=2)
    y += H + PAD
path = os.path.join(OUT, 'ai dual vs link.png')
sheet.save(path, optimize=True)
print(path)
