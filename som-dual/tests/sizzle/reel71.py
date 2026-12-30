#!/usr/bin/env python3
"""reel71.py - the patch notes GIF of what is new since 0.65 (Dual 0.66-0.71 / Link 0.41-0.42), behind the tree opening as 0.60's.
    bash tests/sizzle/film71.sh KEY [KEY ...]       (from som-dual; one key after another, each once the PC has room)
    core:SCENE:old|new    a take of the game alone (core71.py)
    room                  the state the hint's takes start from
    hint_words, hint_old, hint_new    the hint's takes: the game and the page, the rig of reel60.py
    enc:CLIP              a clip encoded ahead of 'all'
    pic:CLIP              one frame of a clip, laid out, to SHEETS: a look before any encoding
    all                   the GIF: every clip at falling steps of colours and speed until the whole is under Discord's limit, one encode at a time
GRAPHICS' five effects are not in the GIF. pic:KEY still lays them out, from Renders/graphics-0.66, where the app's own GfxRenderer drew each off and on.
Two pictures of the game stand over each other in most clips: 0.65 (the build on GitHub) over 0.71, the same moment and buttons.
Everything filmed is game art: it stays on this PC (..\\..\\..\\Renders)."""
import json, os, shutil, subprocess, sys, time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))
import core71 as C  # noqa: E402

if sys.argv[1:2] == ['core']:
    sys.argv = [sys.argv[0]] + sys.argv[2:] + ['--sheet']
    C.setup()
    {'pickup': C.pickup, 'sky': C.sky, 'camera': C.camera, 'gather': C.gather}[sys.argv[1]](sys.argv[2])
    sys.exit(0)

os.environ['SOM_DRIVE'] = C.DRIVES['new']
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
import reel60 as X  # noqa: E402
from reel60 import R, R5, R7, R53, RH, GW, GH, LAV, GREEN, FPS  # noqa: E402

VER = '0.71'
OUT = os.path.join(R.PROJ, 'Renders', 'Patch notes GIF 0.71 2026-12-28')
RH.SHEETS = C.SHEETS
R.WORK = C.WORK
R.CLOCK0 = datetime(2026, 12, 28, 20, 30, 0)
R53.FULLS = os.path.join(R.WORK, 'fulls')
R.NATIVE = R.NATIVE.replace("'0.60'", "'%s'" % VER)
R.HOST = R.HOST.replace("'0.60'", "'%s'" % VER)
R7.VER = VER
R.ASSETS = os.path.join(R.WORK, 'assets071')                # the page as 0.71's source zip has it
NAME = "Secret of Mana Dual 0.71 - patch notes"
G66 = os.path.join(R.PROJ, 'Renders', 'graphics-0.66')

# ------------------------------------------------------------------ the hint's takes
# name: (the save, the flags of that moment, the door the party comes in by): two of tests/hint_rooms.py's rooms
ROOMS = {'ice': ('10_Kakkra_Desert_s3', [(0xCF26, 1), (0xCF56, 0), (0xCF55, 0)], 0x20A),         # the Ice Palace's first hall, its door shut
         'dark': ('11_Empire_s1', [(0xCF24, 0xA), (0xCF95, 0), (0xCF38, 0)], 0x271)}              # the Palace of Darkness: a switch no arrow of 0.65's led to
SWITCH = (25, 16)                                          # the Ice Palace's: it opens the door for good
room_at = lambda n: os.path.join(R.WORK, 'room_%s.st' % n)


@X.take('room')
def t_room():
    argv, sys.argv = sys.argv, ['hintplay.py', os.path.join(R.WORK, 'hintplay')]
    try:
        import hintplay as hp
    finally:
        sys.argv = argv
    d = hp.Drive(opts={'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on', 'bsnes_mode7_widescreen': '72px'}, savedir=os.path.join(R.WORK, 'room_save'))
    d.run(60)
    for name, (save, flags, door) in ROOMS.items():
        d.load(os.path.join(R.W, 'states', 'srm', save + '.st')); d.run(20)
        for a, v in flags: d.poke(a, v)
        b = hp.rom[0x083000 + 4 * door:0x083000 + 4 * door + 4]
        got = hp.lift(d, b[0] | (b[1] & 1) << 8, b[1] >> 1, b[2] >> 1, b[2] & 1, b[3])
        if hp.busy(d): hp.mash(d)
        hp.end_fight(d, True)
        for a, v in flags: d.poke(a, v)
        d.run(60); d.sync()
        d.save(room_at(name)); d.sync()
        print('RESULT room %s: map %d, the leader at %s' % (name, got, [v >> 4 for v in hp.pos(d, hp.lead_k(d))]), flush=True)
    d.close()


class Rig71(X.Rig60):
    """The page's own picture kept too, dot for dot (WORK/<take>/page.mkv, 300 x 224), for the clip that shows two pages."""
    page_out, leg = None, 0

    def _canvas(self, pg):
        c = super()._canvas(pg)
        if self.recording and pg is self.link:
            if self.page_out is None:
                self.page_out = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-threads', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '300x224', '-r', '30', '-i', '-', '-c:v', 'libx264rgb',
                                                  '-qp', '0', '-preset', 'ultrafast', os.path.join(self.dir, 'page.mkv')], stdin=subprocess.PIPE)
            p = np.zeros((224, 300, 3), np.uint8); p[:, :min(300, c.shape[1])] = c[:224, :300]
            self.page_out.stdin.write(p.tobytes())
        return c

    def end(self):
        got = super().end()
        if self.page_out:
            self.page_out.stdin.close(); self.page_out.wait()
        return got


def bare(r):
    """Nobody in the hall but the party: the monsters, and the chest in the way, which a walk up the middle would push along."""
    with r.lock:
        for m in range(3, 15):
            if r.d.u8(0xE000 + m * 0x200):
                r.d.poke(0xE002 + m * 0x200, 0, 0x7F, 0, 0x7F)


def hall(name, room):
    r = Rig71(name, state=room_at(room), prefs={'tab': 'map'})
    bare(r); X.ready(r, film=60)
    return r


def to_switch(r, log):
    """Up the hall, right, up the passage at its end (the gates are shut for good) and left to the switch: the buttons a person would hold."""
    b = 0xE000 + 512 * X.lead(r)
    x, y = r.u16(b + 2), r.u16(b + 4)
    log.append((r.rec_n, x >> 4, y >> 4, r.u8(0xCF55)))
    legs = (('U', y <= 26 * 16 + 8), ('R', x >= 502), ('U', y <= SWITCH[1] * 16 + 8), ('L', x <= SWITCH[0] * 16 + 8))
    while r.leg < 4 and legs[r.leg][1]:
        r.leg += 1
    return legs[r.leg][0] if r.leg < 4 else ''


def arrows(name, which):
    """MAP with the way on it, the whole walk: 0.65's page or 0.71's, the same game under both."""
    if which == 'old':
        R.ASSETS = os.path.join(R.WORK, 'assets065')
    r = hall(name, 'dark')
    r.js('__somHint.showMap(true)'); r.warm(45)
    log, aims = [], []

    def fn(i):
        X.keep(r); bare(r)
        if i % 15 == 0:
            a = r.js('__somHint.state()'); a = a.get('aim')
            aims.append((i, a and [int(a['x']) >> 4, int(a['y']) >> 4]))
        b = 0xE000 + 512 * X.lead(r); x, y = r.u16(b + 2), r.u16(b + 4)
        log.append((i, x >> 4, y >> 4, r.u8(0xCF38)))
        return '' if i < 36 or r.u8(0xCF38) else 'U' if y > 246 else 'L' if x > 271 else 'U'          # up, left, up: the switch at 16, 15
    X.shoot(r, 6.0, [], fn)
    print('RESULT %s: (picture, x, y, flag 38) %s\n   arrow at %s' % (name, log[::12], aims), flush=True)
    r.close()


@X.take('hint_old')
def t_hint_old():
    arrows('hint_old', 'old')


@X.take('hint_new')
def t_hint_new():
    arrows('hint_new', 'new')


@X.take('hint_words')
def t_hint_words():
    """The place's name tapped, SHOW THE HINT, SHOW ON MAP, and on by the arrow."""
    r = hall('hint_words', 'ice')
    log = []

    def btn(s):
        return lambda r: r.events.append('hint button %s: %s' % (s, r.hint_tap(s)))

    def fn(i):
        X.keep(r); bare(r)
        return to_switch(r, log) if i >= 168 else ''
    X.shoot(r, 8.0, [(0.5, X.R53.lab('hint name')), (1.9, btn('SHOW THE HINT')), (2.4, lambda r: r.events.append('words: %s' % r.js("__som.drawn().hint"))), (4.7, btn('SHOW ON MAP'))], fn)
    r.close()


# ------------------------------------------------------------------ the clips
PW, PH = 768, 392                                          # a picture of two: all 400 game pixels across, 204 of the 224 down
UP, LOW, MID = 36, 508, 468                                # their tops, and the title's middle between them
SHOWN = (PH - 430) // 2                                     # (a whole picture is 430 high at this size)


def fx(clip, on, a, b, cut=38):
    """An effect's clip: its first look is OFF, look number on is the effect alone."""
    f = os.path.join(G66, clip + '.mp4')
    return dict(src=[f, f], look=(0, on), a=a, b=b, cut=cut)


def two(scene, a, b, cut=38, slow=1.0, low=False):
    return dict(low=low, src=[os.path.join(R.WORK, scene + w, 'seg.mkv') for w in ('_old', '_new')], look=None, a=a, b=b, cut=cut, slow=slow)


VS = (('BEFORE', 'v0.65', LAV), ('NOW', 'v' + VER, GREEN))
SW = lambda s: ((s, 'OFF', LAV), (s, 'ON', GREEN))
# key: (title, the two pictures, their boxes).  cut: how many of the 38 rows left out are the top's
PAIRS = {
    'water': ('Water effects', fx('water', 1, 2.0, 4.6), SW('WATER EFFECTS')),
    'motes': ('Ambient particles', fx('particles', 1, 1.0, 3.6), SW('AMBIENT PARTICLES')),
    'magic': ('Magic lighting', fx('magic', 2, 0.4, 3.0), SW('MAGIC LIGHTING')),
    'heat': ('Heat haze', fx('heat', 1, 1.0, 3.6), SW('HEAT HAZE')),
    'dapple': ('Dappled sunlight', fx('dapple', 1, 2.0, 4.6), SW('DAPPLED SUNLIGHT')),
    'pickup': ('Fixed: Flammie cut off', two('pickup', 0.45, 1.65, 10, slow=2.0), VS),
    'sky': ('Fixed: sky cut off', two('sky', 1.9, 4.5, 0, low=True), VS),
    'gather': ('Fixed: scenes that froze', two('gather', 1.8, 4.7, 22), VS),
    'camera': ('Fixed: drifting camera', two('camera', 12.4, 15.4, 22), VS),
}
ORDER = ['words', 'arrows', 'camera', 'gather', 'pickup', 'sky']      # the hint and the fixes; GRAPHICS' five (0.66) are laid out above (pic:KEY) but not in the GIF
STEPS = [(FPS, 255, 20), (FPS, 160, 30), (FPS, 128, 50), (10, 128, 50), (10, 96, 70), (10, 80, 100), (8, 96, 80), (8, 80, 110), (8, 64, 150)]


def base_png():
    """The rig's own backdrop, flat, at the GIF's size, a dark rim round where each picture goes."""
    import reel2
    fn = os.path.join(R.WORK, 'gif', 'base.png')
    if os.path.exists(fn):
        return fn
    im = Image.fromarray(np.asarray(reel2.flat_backdrop('second'))).resize((GW, 896), Image.BOX)
    a = np.asarray(im)
    col = a[448 + 24, 40]
    pic = np.zeros((GH, GW, 3), np.uint8); pic[:] = col
    for y in (UP, LOW):
        pic[y - 5:y + PH + 5, 16 - 5:16 + PW + 5] = (0x08, 0x08, 0x0C)
    Image.fromarray(pic).save(fn)
    return fn


def title_png(key, title, mid):
    pic = np.zeros((GH, GW, 4), np.uint8)
    k = 3
    R53.lettering(title, k, pic, (GW - len(title) * 8 * k) // 2, mid - 6 * k - 1)
    fn = os.path.join(R.WORK, 'gif', 'title_%s.png' % key)
    Image.fromarray(pic).save(fn)
    return fn


def pair_graph(key, fps):
    """ffmpeg's inputs and filter for two pictures over each other."""
    title, p, boxes = PAIRS[key]
    src = ['-loop', '1', '-r', str(fps), '-i', base_png()]
    f = []
    for i, s in enumerate(p['src']):
        src += ['-ss', '%.3f' % p['a'], '-t', '%.3f' % (p['b'] - p['a']), '-i', s]
        one = 'crop=1200:672:0:%d,scale=768:430:flags=area' % (672 * p['look'][i]) if p['look'] else 'scale=1600:896:flags=neighbor,scale=768:430:flags=area'
        f.append('[%d:v]setpts=%.3f*(PTS-STARTPTS),fps=%s,%s,crop=%d:%d:0:%d[p%d];' % (i + 1, p.get('slow', 1.0), fps, one, PW, PH, p['cut'], i))
    f.append('[0:v][p0]overlay=16:%d:shortest=1[a];[a][p1]overlay=16:%d:shortest=1[b];' % (UP, LOW))
    src += ['-i', title_png(key, title, MID)]
    f.append('[b][3:v]overlay=0:0:format=rgb[c0]')
    for i, (head, value, col) in enumerate(boxes):
        src += ['-i', X.box_png(key, i, head, value, col, 0, (UP, LOW)[i] + (PH - 64 if p.get('low') else 8) - 24)]   # low: the sky's own corner stays clear
        f.append(';[c%d][%d:v]overlay=0:0:format=rgb[c%d]' % (i, 4 + i, i + 1))
    return src, ''.join(f), '[c2]', 6


# the hint: the words' take whole, as the app's two screens; the arrows' two pages side by side under the one game
WORDS = ('hint_words', 0.2, 7.0)
ARROWS = (0.3, 4.7)
AW, AH, AX, AY = 380, 340, (16, 404), 524                  # each page's MAP: 190 x 170 of its own dots, twice the size


def arrows_base():
    fn = os.path.join(R.WORK, 'gif', 'base_arrows.png')
    a = np.asarray(Image.open(base_png())).copy()
    a[:] = a[2, 2]
    for x, y, w, h in ((16, 16, PW, 432), (AX[0], AY, AW, AH), (AX[1], AY, AW, AH)):
        a[y - 4:y + h + 4, x - 4:x + w + 4] = (0x08, 0x08, 0x0C)
    Image.fromarray(a).save(fn)
    return fn


def arrows_graph(fps):
    a, b = ARROWS
    src = ['-loop', '1', '-r', str(fps), '-i', arrows_base()]
    for v in ('hint_new/seg.mkv', 'hint_old/page.mkv', 'hint_new/page.mkv'):
        src += ['-ss', '%.3f' % a, '-t', '%.3f' % (b - a), '-i', os.path.join(R.WORK, v)]
    f = '[1:v]setpts=PTS-STARTPTS,fps=%s,crop=%d:432:16:16[g];' % (fps, PW)
    for i in (0, 1):
        f += '[%d:v]setpts=PTS-STARTPTS,fps=%s,crop=%d:%d:54:30,scale=%d:%d:flags=neighbor[p%d];' % (i + 2, fps, AW // 2, AH // 2, AW, AH, i)
    f += '[0:v][g]overlay=16:16:shortest=1[a];[a][p0]overlay=%d:%d:shortest=1[b];[b][p1]overlay=%d:%d:shortest=1[c];' % (AX[0], AY, AX[1], AY)
    src += ['-i', title_png('arrows', 'Fixed: missing hint arrows', 484)]
    f += '[c][4:v]overlay=0:0:format=rgb[c0]'
    for i, (head, value, col) in enumerate(VS):
        src += ['-i', X.box_png('arrows', i, head, value, col, AX[i] - 16, AY + 8 - 24)]
        f += ';[c%d][%d:v]overlay=0:0:format=rgb[c%d]' % (i, 5 + i, i + 1)
    return src, f, '[c2]', 7


def words_graph(fps):
    X.CLIPS['words'] = ('', 'Clearer story hints', [WORDS], [])
    return X.graph('words', fps)


def plan_for(key, fps):
    return words_graph(fps) if key == 'words' else arrows_graph(fps) if key == 'arrows' else pair_graph(key, fps)


def seconds(key):
    if key in PAIRS:
        p = PAIRS[key][1]
        return (p['b'] - p['a']) * p.get('slow', 1.0)
    return WORDS[2] - WORDS[1] if key == 'words' else ARROWS[1] - ARROWS[0]


def pic(key):
    """The middle frame of a clip, laid out."""
    os.makedirs(os.path.join(R.WORK, 'gif'), exist_ok=True); os.makedirs(C.SHEETS, exist_ok=True)
    src, f, last, _ = plan_for(key, FPS)
    n = int(seconds(key) * FPS * float(os.environ.get('AT', 0.5)))
    out = os.path.join(C.SHEETS, 'clip %s.png' % key)
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-threads', '1'] + src + ['-filter_complex', f + ";%sselect='eq(n,%d)'[z]" % (last, n), '-map', '[z]', '-frames:v', '1', out])
    print('RESULT pic %s: frame %d' % (key, n))


# ------------------------------------------------------------------ the GIF
def small(key, step):
    fps, cols, lossy = STEPS[step]
    d = os.path.join(R.WORK, 'all'); os.makedirs(d, exist_ok=True)
    pal, raw, out = (os.path.join(d, '%s_%d%s' % (key, step, e)) for e in ('_pal.png', '_raw.gif', '.gif'))
    q = ['ffmpeg', '-v', 'error', '-y', '-threads', '1']
    if key == 'open':
        src, f, last, n = ['-loop', '1', '-r', '10', '-t', str(R53.OPEN_S), '-i', os.path.join(R.WORK, 'open.png')], '[0:v]null[o]', '[o]', 1
        cols, lossy = 255, 20
    else:
        src, f, last, n = plan_for(key, fps)
    mark = json.dumps([src, f, STEPS[step], [os.path.getmtime(v) for v in src if v.endswith(('.mkv', '.mp4'))]])
    if os.path.exists(out) and os.path.exists(out + '.key') and open(out + '.key').read() == mark:
        return out                                        # made before, from the same cut of the same take
    subprocess.check_call(q + src + ['-filter_complex', f + ';%spalettegen=stats_mode=full:max_colors=%d' % (last, cols), pal])
    subprocess.check_call(q + src + ['-i', pal, '-filter_complex', f + ';%s[%d:v]paletteuse=dither=none:diff_mode=rectangle' % (last, n), '-loop', '0', raw])
    subprocess.check_call(['gifsicle', '--no-warnings', '-O3', '--lossy=%d' % lossy, raw, '-o', out])
    os.remove(raw)
    open(out + '.key', 'w').write(mark)
    return out


def opening():
    os.makedirs(os.path.join(R.WORK, 'gif'), exist_ok=True); os.makedirs(R53.FULLS, exist_ok=True)
    R53.TITLES['open'] = 'DUAL v' + VER
    if not os.path.exists(os.path.join(R.WORK, 'open.png')):
        R53.opening()


def join(files, out):
    """The clips one after another, their frames as they are: gifsicle packs a joined GIF again without the lossy steps, 8% larger."""
    body = b''
    for fn in files:
        g = open(fn, 'rb').read()
        w, bits, p = g[6:10], g[10], 13
        table = g[13:13 + (3 << (bits & 7) + 1)] if bits & 0x80 else b''
        p += len(table)
        while g[p] != 0x3B:
            a = p
            if g[p] == 0x21:                              # an extension: only a frame's own time and see-through colour stay
                keep, p = g[p + 1] == 0xF9, p + 2
            else:                                         # a frame: with the clip's colours where it has none of its own
                keep, own, p = True, g[p + 9], p + 10
                if own & 0x80:
                    p += 3 << (own & 7) + 1
                else:
                    body += g[a:a + 9] + bytes([own & 0x40 | 0x80 | bits & 7]) + table
                    a = p
                p += 1
            while g[p]:
                p += g[p] + 1
            p += 1
            if keep:
                body += g[a:p]
    with open(out, 'wb') as o:
        o.write(b'GIF89a' + w + bytes([0x70, 0, 0]) + b'\x21\xFF\x0BNETSCAPE2.0\x03\x01\x00\x00\x00' + body + b'\x3B')


def same(files, out):
    """Every frame of the GIF against the clip it came from; how many differ, in picture or in time."""
    im, n, bad = Image.open(out), 0, 0
    for fn in files:
        c = Image.open(fn)
        for i in range(c.n_frames):
            c.seek(i); im.seek(n); n += 1
            bad += c.info.get('duration') != im.info.get('duration') or not np.array_equal(np.asarray(c.convert('RGB')), np.asarray(im.convert('RGB')))
    return n, im.n_frames, bad


def make_all():
    """The opening (DUAL v0.71, Patch Notes) and the clips. The clip that saves the most goes a step down until the whole is under the limit."""
    os.makedirs(os.path.join(R.WORK, 'gif'), exist_ok=True); os.makedirs(OUT, exist_ok=True)
    opening()
    size = lambda c, k: os.path.getsize(small(c, k))
    at, final, first = {c: 0 for c in ORDER}, os.path.join(R.WORK, 'all', 'all.gif'), small('open', 0)
    while True:
        total = sum(size(c, at[c]) for c in ORDER) + os.path.getsize(first)
        left = [c for c in ORDER if at[c] < len(STEPS) - 1]
        if total <= R5.MAX_BYTES - 100000 or not left:       # (the frames' own colours are 60 to 100 KB more)
            break
        c = max(left, key=lambda c: (size(c, at[c]) - size(c, at[c] + 1)) / (at[c] + 1.0))
        at[c] += 1
        print('    %.2f MB: %s to step %d' % (total / 1048576.0, c, at[c]), flush=True)
    files = [first] + [small(c, at[c]) for c in ORDER]
    join(files, final)
    print('    frames in the clips, in the GIF, different: %d, %d, %d' % same(files, final), flush=True)
    im = Image.open(final); ms = 0
    for i in range(im.n_frames):
        im.seek(i); ms += im.info.get('duration', 0)
    for c in ORDER:
        print('    %-7s %s fps, %d colours, lossy %d: %.2f MB' % ((c,) + STEPS[at[c]] + (size(c, at[c]) / 1048576.0,)))
    n = os.path.getsize(final)
    shutil.copy(final, os.path.join(OUT, NAME + '.gif'))
    print('GIF %s.gif: %d x %d, %d frames, %.1f s, %d bytes%s' % (NAME, im.size[0], im.size[1], im.n_frames, ms / 1000.0, n, '' if n <= 10000000 else ' (OVER the limit)'), flush=True)


if __name__ == '__main__':
    a, bad = sys.argv[1:], 0
    while a:
        k, t0 = a.pop(0), time.time()
        try:
            if k == 'pic':
                pic(a.pop(0))
            elif k == 'enc':                              # a clip at its first steps, ahead of 'all': two of these may run side by side
                c = a.pop(0)
                if c == 'open': opening()
                for st in range(1 if c == 'open' else int(os.environ.get('UPTO', 2))):
                    print('    %s step %d: %.2f MB' % (c, st, os.path.getsize(small(c, st)) / 1048576.0), flush=True)
            elif k == 'all':
                make_all()
            else:
                X.TAKES[k]()
        except Exception as e:                            # noqa: BLE001
            import traceback
            traceback.print_exc(); bad = 1
            print('%s FAILED: %s' % (k, e), flush=True)
        print('%s took %.0f s' % (k, time.time() - t0), flush=True)
    sys.exit(bad)
