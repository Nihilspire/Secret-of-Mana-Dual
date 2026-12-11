#!/usr/bin/env python3
"""montage9.py - the ninth reel's one MP4: every clip reel9.py filmed (its piece.mkv, 1000 x 1120, in the work folder),
in the reel's order, each named in the hinge between the two screens, with a title card first. The user: "no mp4 file,
except for the combination reel, that can be mp4".
    python3 tests/sizzle/montage9.py [OUT.mp4]      (from som-dual)
The title card is our own words on the rig's backdrop (no game art); the clips are game art: the MP4 stays on this PC."""
import glob, json, os, subprocess, sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rig as R  # noqa: E402

WORK9 = os.path.join(R.W, 'sizzle9')
OUT9 = os.path.join(R.PROJ, 'Renders', 'Sizzle reel 9 2026-12-10')
MW, MH = 1000, 1120                                   # the pieces: the 2000 x 2240 frame at half
S = MW / float(R.FW)
HINGE_Y0 = int((R.M + R.TH + R.RIM) * S) + 2          # the gap between the screens' rims, at half
HINGE_Y1 = int((R.LY - R.RIM) * S) - 2
GOLD, GREY, WHITE = (248, 208, 72), (168, 184, 180), (240, 240, 236)
FADE = 0.3
TITLE_S = 3.5


def font(size, bold=True):
    for f in (('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),
              '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default(size=size)


def caption(text, n, total, path):
    """A transparent 1000 x 1120 picture with the clip's name in the hinge: its number grey, the name gold."""
    im = Image.new('RGBA', (MW, MH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    h = HINGE_Y1 - HINGE_Y0
    f1, f2 = font(int(h * 0.62)), font(int(h * 0.42), bold=False)
    num = '%d / %d' % (n, total)
    w1 = d.textlength(text, font=f1)
    wn = d.textlength(num, font=f2)
    y = HINGE_Y0 + h / 2.0
    d.text(((MW - w1) / 2.0, y), text, font=f1, fill=GOLD + (255,), anchor='lm')
    d.text((MW - 24 - wn, y), num, font=f2, fill=GREY + (255,), anchor='lm')
    im.save(path)


def title_card(path):
    """The opening card: the rig's backdrop (rig.backdrop, its two screens dark) with our own words."""
    bg = Image.fromarray(R.backdrop()).resize((MW, MH), Image.LANCZOS)
    d = ImageDraw.Draw(bg)
    top_mid = (R.M + R.TH / 2.0) * S
    low_mid = (R.LY + R.BH / 2.0) * S
    for txt, sz, col, y in (('Secret of Mana Dual 0.42', 54, GOLD, top_mid - 40), ('with Secret of Mana Link 0.30', 30, WHITE, top_mid + 28),
                            ('What the app does', 40, WHITE, low_mid - 20), ('the game screen above, the Link screen below', 22, GREY, low_mid + 30)):
        f = font(sz, bold=sz >= 40)
        d.text((MW / 2.0, y), txt, font=f, fill=col, anchor='mm')
    bg.save(path)


def dur(p):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]))


ENC = ['-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', '30', '-g', '60', '-an']


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(OUT9, 'Secret of Mana Dual 0.42 - every function.mp4')
    tmp = os.path.join(WORK9, '_montage')
    os.makedirs(tmp, exist_ok=True)
    pieces = []
    for p in sorted(glob.glob(os.path.join(WORK9, '*', 'piece.mkv'))):
        lj = os.path.join(os.path.dirname(p), 'log.json')
        name = json.load(open(lj))['name'] if os.path.exists(lj) else os.path.basename(os.path.dirname(p)).replace('_', ' ')
        if not name[:2].isdigit():
            continue
        pieces.append((name, p))
    if not pieces:
        sys.exit('no pieces in ' + WORK9)
    segs = []
    tc = os.path.join(tmp, 'title.png')
    title_card(tc)
    seg = os.path.join(tmp, 'seg_00.mkv')
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-t', str(TITLE_S), '-i', tc, '-vf',
                           'fade=t=in:st=0:d=0.5,fade=t=out:st=%.2f:d=0.5' % (TITLE_S - 0.5)] + ENC + [seg])
    segs.append(seg)
    total = len(pieces)
    for i, (name, p) in enumerate(pieces, 1):
        text = name[3:] if name[2] == ' ' else name
        cp = os.path.join(tmp, 'cap_%02d.png' % i)
        caption(text, i, total, cp)
        d = dur(p)
        seg = os.path.join(tmp, 'seg_%02d.mkv' % i)
        subprocess.check_call(['nice', '-n', '19', 'ffmpeg', '-v', 'error', '-y', '-i', p, '-i', cp, '-filter_complex',
                               '[0:v][1:v]overlay=0:0,fade=t=in:st=0:d=%.2f,fade=t=out:st=%.2f:d=%.2f' % (FADE, d - FADE, FADE)]
                              + ENC + [seg])
        segs.append(seg)
        print('%2d/%d %s: %.2f s' % (i, total, name, d), flush=True)
    lst = os.path.join(tmp, 'list.txt')
    with open(lst, 'w') as f:
        for s in segs:
            f.write("file '%s'\n" % s.replace("'", "'\\''"))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', out])
    print('%s: %d clips, %.1f s, %.1f MB' % (out, total, dur(out), os.path.getsize(out) / 1048576.0), flush=True)
    # a contact picture of the captions' frames (one a clip, 1 s in), to check them by eye
    sheet = os.path.join(R.PROJ, 'Renders', 'sizzle-9 sheets', 'montage captions sheet.png')
    os.makedirs(os.path.dirname(sheet), exist_ok=True)
    ims = []
    for k, s in enumerate(segs[:]):
        fp = os.path.join(tmp, 'cf_%02d.png' % k)
        subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-ss', '1.2', '-i', s, '-frames:v', '1', '-vf', 'scale=250:-2', fp])
        ims.append(Image.open(fp))
    across = 6
    w, h = ims[0].size
    sh = Image.new('RGB', (across * w, ((len(ims) + across - 1) // across) * h))
    for k, im in enumerate(ims):
        sh.paste(im, ((k % across) * w, (k // across) * h))
    sh.save(sheet)


if __name__ == '__main__':
    main()
