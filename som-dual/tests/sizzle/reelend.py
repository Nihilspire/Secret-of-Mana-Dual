#!/usr/bin/env python3
"""reelend.py - a sizzle GIF of the end card (Dual 0.44 / Link 0.32). The user: "sizzle gif of ending card. Sign it
randi".
    python3 tests/sizzle/reelend.py [probe | take | gif | still]     (from som-dual; none = take, then gif)
(still: the Link screen alone at 2560 x 1440, the card signed and SAVEd; the user, Dec 15: "Make a single screen png
image at 1440p".)

The rig is reelhp.py's RigHP (reel9's Rig9: the game in the core, the 0.44 build's Link page on the lower screen, and
over the game what 0.44's GameView draws there: the Mana Beast's box at the top right, ENEMY HP at its default ONCE
HURT) with 0.44's version strings, and no setting box at the top left.

The take: the Mana Beast's room as endcard.py saves it (~/som-work/states/ending/beast.st: from 17_The_End_s3, the
inn's exits pointed at event 0x429, the Fortress's counter 4E at 8 as a real run has it there). The beast's HP is set to
0 (as endcard.py does) and the game plays on by itself: his death, 4E to 9, and the Link screen becomes the run's card.
Then a finger signs "Randi" in the field, SAVE (the field's frame turns gold), CARDS (the signed card), and BACK.
The probe finds the film frame the card opens at; the take starts its film PRE frames before it (the game and the
page run the same each time from the same state).
Everything filmed is game art: it stays on this PC (..\\..\\..\\Renders)."""
import json, math, os, shutil, subprocess, sys, time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))
import reelhp as RH  # noqa: E402   (reel9's rig and 0.43's drawing over the game)
import rig as R  # noqa: E402
import reel5 as R5  # noqa: E402
import reel7 as R7  # noqa: E402
from rig import W  # noqa: E402

VER = '0.44'
OUT = os.path.join(R.PROJ, 'Renders', 'Sizzle end card 2026-12-12')
RH.SHEETS = os.path.join(R.PROJ, 'Renders', 'sizzle-end sheets')
GIF_NAME = 'Secret of Mana Dual 0.44 - End card signed Randi'
R.WORK = os.path.join(W, 'sizzleend')
R.CLOCK0 = datetime(2026, 12, 12, 20, 30, 0)
R.NATIVE = R.NATIVE.replace("'0.43'", "'%s'" % VER)
R.HOST = R.HOST.replace("'0.43'", "'%s'" % VER)
assert "'0.44'" in R.NATIVE and "'0.44'" in R.HOST and 'N.enemyHp' in R.NATIVE
R7.VER = VER
RH.draw_option = lambda P, value: None            # no setting box: this reel isn't about ENEMY HP
BEAST = os.path.join(W, 'states', 'ending', 'beast.st')
NAME = 'End card signed Randi'
PROBE_JSON = os.path.join(R.WORK, 'probe.json')
GIF_W = 800
TRIES = [(15, 256), (12, 256), (12, 128), (10, 128), (10, 96), (8, 96), (8, 64)]


def monsters(r):
    with r.lock:
        return [k for k in range(3, 15) if r.d.u8(0xE000 + k * 0x200) and r.d.u16(0xE000 + k * 0x200 + 0x182) > 0]


def beast_rig(name):
    """The Mana Beast's room, the party named as the manual names them, the page settled on PARTY with the game held."""
    r = RH.RigHP(name, hp='hurt', state=BEAST, prefs={'tab': 'party'})
    r.names(); r.heal(True)
    RH.settle(r, 45)
    with r.lock:
        r.events.append('map %03x, 4E %d, monsters %s' % (r.d.u16(0xDC), r.d.u8(0xCF4E), monsters(r)))
    return r


def kill(r):
    with r.lock:
        for k in monsters(r):
            r.d.poke(0xE000 + k * 0x200 + 0x182, 0, 0)
            r.events.append('monster k %d (kind %d) HP set to 0 at film %d' % (k, r.d.u8(0xE000 + k * 0x200 + 0x180), r.film))


# ------------------------------------------------------------------ the signature
# "Randi" written as a hand signs it, in the field's own 0-1 space (x across, y down; the line to sign on is at about
# 0.79). Each stroke a list of points the pen passes through; Catmull-Rom between them; the pen at an even pace.
STROKES = [
    # R's stem, down
    [(0.075, 0.16), (0.072, 0.40), (0.066, 0.62), (0.060, 0.80)],
    # R's bowl and leg, then on into a, n, d and i without lifting
    [(0.080, 0.20), (0.140, 0.10), (0.205, 0.14), (0.215, 0.28), (0.170, 0.40), (0.100, 0.45), (0.088, 0.44),
     (0.140, 0.52), (0.185, 0.66), (0.225, 0.78), (0.270, 0.76),
     (0.335, 0.54), (0.300, 0.50), (0.272, 0.60), (0.282, 0.76), (0.318, 0.72), (0.343, 0.54), (0.344, 0.70), (0.372, 0.79),
     (0.405, 0.66), (0.412, 0.52), (0.418, 0.64), (0.455, 0.52), (0.490, 0.56), (0.495, 0.74), (0.525, 0.79),
     (0.598, 0.56), (0.562, 0.51), (0.532, 0.61), (0.542, 0.76), (0.580, 0.73), (0.618, 0.46), (0.640, 0.14), (0.628, 0.40),
     (0.625, 0.70), (0.655, 0.79),
     (0.700, 0.58), (0.704, 0.74), (0.735, 0.79), (0.800, 0.70), (0.860, 0.62)],
    # i's dot
    [(0.712, 0.38), (0.722, 0.36)],
    # a flourish under it all
    [(0.060, 0.90), (0.300, 0.86), (0.600, 0.85), (0.900, 0.80)],
]


def catmull(pts, per=12):
    """Catmull-Rom through pts, per points a span."""
    if len(pts) < 3:
        return [pts[0]] + [(pts[0][0] + (pts[-1][0] - pts[0][0]) * i / per, pts[0][1] + (pts[-1][1] - pts[0][1]) * i / per) for i in range(1, per + 1)]
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = [pts[0]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for j in range(1, per + 1):
            t = j / float(per)
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[c]) + (-p0[c] + p2[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t2
                                    + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * t3) for c in (0, 1)))
    return out


def even(path, sw, sh, step):
    """The path's points at an even pace: one every step page px along it (the field sw x sh page px)."""
    out, carry = [path[0]], 0.0
    for a, b in zip(path, path[1:]):
        dx, dy = (b[0] - a[0]) * sw, (b[1] - a[1]) * sh
        d = math.hypot(dx, dy)
        pos = step - carry
        while pos <= d:
            t = pos / d
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            pos += step
        carry = d - (pos - step)
    if out[-1] != path[-1]:
        out.append(path[-1])
    return out


def sign(r, at, step=3.2, lift=4):
    """The strokes as a finger's gestures in the field from film frame at: one move a film frame, a few frames between
    strokes. Returns the film frame after the last."""
    e = r.js('__som.end()')
    sx, sy, sw, sh = e['box']['sig']
    f = at
    for st in STROKES:
        pts = even(catmull(st), sw, sh, step)
        x, y = sx + pts[0][0] * sw, sy + pts[0][1] * sh
        r.gest.append((f, 'down', x, y))
        for p in pts[1:]:
            f += 1
            r.gest.append((f, 'move', sx + p[0] * sw, sy + p[1] * sh))
        f += 1
        r.gest.append((f, 'up', sx + pts[-1][0] * sw, sy + pts[-1][1] * sh))
        f += lift
    return f


def tap_button(r, name, at):
    """A tap on one of the card's buttons at its middle, at film frame at (its box read then)."""
    def go(rr):
        b = rr.js('__som.end()')['box']['buttons'].get(name)
        if not b:
            rr.events.append('no %s button at film %d' % (name, rr.film))
            return
        rr.tap(b[0] + b[2] / 2.0, b[1] + b[3] / 2.0)
        rr.events.append('%s tapped at film %d' % (name.upper(), rr.film))
    r.at(at, go)


# ------------------------------------------------------------------ probe and take
def probe():
    r = beast_rig('probe_end')
    e = r.js('__som.end()')
    print('PROBE before: open %s now %s W %s H %s' % (e['open'], e['now'], e.get('W'), e.get('H')), flush=True)
    kill(r)
    f0 = r.film
    opened = None
    last = None
    for i in range(2400):
        r.step()
        with r.lock:
            m, f4e, d9 = r.d.u16(0xDC), r.d.u8(0xCF4E), r.d.u8(0xD9)
        e = r.js('__som.end()')
        cur = (m, f4e & 15, d9 & 0x80, e['open'], e['now'])
        if cur != last:
            print('PROBE film %4d (+%4d): map %03x 4E %d d9 %02x open %s now %s %s' % (r.film, r.film - f0, m, f4e, d9, e['open'], e['now'], RH.foes(r)), flush=True)
            last = cur
        if e['open'] and opened is None:
            opened = r.film
            print('PROBE opened at film %d (+%d): box %s snap %s' % (r.film, r.film - f0, json.dumps(e['box']), json.dumps(e.get('snap'))[:400]), flush=True)
        if opened is not None and r.film - opened > 240:
            break
    print('PROBE page errors %s' % r.errors[:5], flush=True)
    os.makedirs(R.WORK, exist_ok=True)
    json.dump({'f0': f0, 'opened': opened, 'sig': r.js('__som.end()')['box']['sig']}, open(PROBE_JSON, 'w'))
    r.close()


def sign_frames(box, step=3.2, lift=4):
    """The film frames sign() takes for a field box (sx, sy, sw, sh)."""
    sw, sh = box[2], box[3]
    return sum(len(even(catmull(st), sw, sh, step)) + lift for st in STROKES)


PRE = 75            # film frames before the card opens (2.5 s of the beast's death)
SETTLE = 40         # after it opens, before the finger comes down
HOLD_SAVED = 40
HOLD_CARDS = 60
HOLD_END = 45


def take():
    pj = json.load(open(PROBE_JSON))
    r = beast_rig(NAME)
    kill(r)
    k0 = r.film
    start = k0 + (pj['opened'] - pj['f0']) - PRE
    while r.film < start:
        r.warm(1)
    opened = None
    plan = {}

    def fn(i):
        nonlocal opened
        if opened is None and r.js('__som.end().open'):
            opened = r.film
            r.events.append('the card opened at film %d (%d into the take)' % (r.film, i))
            s = sign(r, r.film + SETTLE)
            tap_button(r, 'save', s + 12)
            tap_button(r, 'cards', s + 12 + HOLD_SAVED)
            tap_button(r, 'back', s + 12 + HOLD_SAVED + HOLD_CARDS)
            plan['end'] = s + 12 + HOLD_SAVED + HOLD_CARDS + HOLD_END
            plan['seconds'] = (plan['end'] - r.film) / 30.0 + i / 30.0
            r.events.append('plan: signed by film %d, the take %.1f s' % (s, plan['seconds']))
        return ''

    # the length: the probe's open, then the plan (the same frames each time from the same state)
    n = PRE + SETTLE + sign_frames(pj['sig']) + 12 + HOLD_SAVED + HOLD_CARDS + HOLD_END
    r.rec(n / 30.0, sheet=16)
    while r.left():
        r.step(fn(r.rec_n))
    if plan.get('end') != r.film:
        r.events.append('the plan ended at film %s, the take at %d' % (plan.get('end'), r.film))
    e = r.js('__som.end()')
    r.events.append('at the end: open %s view %s saved %s strokes %d hall %d' % (e['open'], e['view'], e['saved'], e.get('strokes', -1), e.get('hall', -1)))
    r.end()
    r.close()


STILL_W, STILL_H = 2560, 1440
STILL = os.path.join(OUT, GIF_NAME + ' (one screen, 2560x1440).png')
HAND = 204.0        # the field's width on the Duo's lower screen, where STROKES were drawn (page px)


def still():
    """One screen at 1440p (the user: "Make a single screen png image at 1440p"): the Link screen alone, as the page
    lays the card out on a 16:9 screen (398 x 224 page px), signed "Randi" and SAVEd. The page at 1280 x 720 CSS px on a
    2x screen, so the shot is 2560 x 1440 as a 1440p screen shows the canvas (pixelated, about 6.4 screen px a page
    px). The hand is the GIF's, at the Duo's field's width: this field is wider, and the strokes in its own 0-1 would be
    drawn out sideways."""
    r = beast_rig('End card still')
    r.link.set_viewport_size({'width': STILL_W // 2, 'height': STILL_H // 2})
    r.warm(10)
    kill(r)
    for _ in range(2400):
        r.warm(1)
        if r.js('__som.end().open'):
            break
    r.warm(45)
    e = r.js('__som.end()')
    print('STILL card open %s at film %d, page %sx%s, field %s, date %s' % (e['open'], r.film, e['W'], e['H'], e['box']['sig'],
                                                                            e['box']['dateLines']), flush=True)
    sx, sy, sw, sh = e['box']['sig']
    b = r.link.evaluate("(function(){var b=document.getElementById('c').getBoundingClientRect();return [b.left,b.top,b.width,b.height];})()")
    k = b[2] / e['W']
    off = sx + max(0.0, sw - HAND) * 0.3
    m = r.link.mouse
    for st in STROKES:
        pts = even(catmull(st), HAND, sh, 1.2)
        P = [(b[0] + (off + p[0] * HAND) * k, b[1] + (sy + p[1] * sh) * k) for p in pts]
        m.move(*P[0]); m.down()
        for q in P[1:]:
            m.move(*q)
        m.up()
        r.warm(2)
    r.warm(10)
    s = r.js('__som.end()')['box']['buttons']['save']
    m.click(b[0] + (s[0] + s[2] / 2.0) * k, b[1] + (s[1] + s[3] / 2.0) * k)
    m.move(1, 1)
    r.warm(20)
    e = r.js('__som.end()')
    print('STILL after SAVE: saved %s strokes %s points %s hall %s view %s lines %s' % (e['saved'], e.get('strokes'), e.get('points'),
                                                                                        e.get('hall'), e['view'], e['box']['lines']), flush=True)
    os.makedirs(OUT, exist_ok=True)
    r.link.screenshot(path=STILL)
    from PIL import Image
    print('STILL %s: %s, %d bytes; page errors %s' % (os.path.basename(STILL), Image.open(STILL).size, os.path.getsize(STILL), r.errors[:5]), flush=True)
    r.close()


def make_gif():
    seg = os.path.join(R.WORK, NAME.replace(' ', '_'), 'seg.mkv')
    pal, gif = os.path.join(R.WORK, 'pal.png'), os.path.join(R.WORK, 'end.gif')
    sc = 'scale=%d:-2:flags=area' % GIF_W
    best = None
    for fps, cols in TRIES:
        subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', seg, '-vf',
                               'fps=%d,%s,palettegen=stats_mode=full:max_colors=%d' % (fps, sc, cols), pal])
        subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', seg, '-i', pal, '-lavfi',
                               '[0:v]fps=%d,%s[x];[x][1:v]paletteuse=dither=none:diff_mode=rectangle' % (fps, sc), '-loop', '0', gif])
        size = os.path.getsize(gif)
        print('    GIF at %d fps, %d colours: %.1f MB' % (fps, cols, size / 1048576.0), flush=True)
        best = (fps, cols, size)
        if size <= R5.MAX_BYTES:
            break
    gs = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', gif]))
    os.makedirs(OUT, exist_ok=True)
    shutil.copy(gif, os.path.join(OUT, GIF_NAME + '.gif'))
    print('%s.gif: %.2f s, %d fps, %d colours, %.1f MB%s' % (GIF_NAME, gs, best[0], best[1], best[2] / 1048576.0,
                                                             '' if best[2] <= R5.MAX_BYTES else ' (OVER the limit)'), flush=True)
    json.dump({'seconds': gs, 'fps': best[0], 'colours': best[1], 'bytes': best[2]}, open(os.path.join(R.WORK, 'gif.json'), 'w'), indent=1)


if __name__ == '__main__':
    for k in sys.argv[1:] or ['take', 'gif']:
        t0 = time.time()
        {'probe': probe, 'take': take, 'gif': make_gif, 'still': still}[k]()
        print('%s took %.0f s' % (k, time.time() - t0), flush=True)
