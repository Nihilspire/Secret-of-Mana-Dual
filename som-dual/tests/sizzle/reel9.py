#!/usr/bin/env python3
"""reel9.py - the ninth sizzle reel (Dual 0.42 / Link 0.30): the app's functions, each a GIF and a PNG still, and one MP4
of them all (montage9.py). The user: "Let's make new sizzle reel of the functions of the app. Include png and gif, no mp4
file, except for the combination reel, that can be mp4".
    python3 tests/sizzle/reel9.py KEY [KEY ...]      (from som-dual; KEY a key of CLIPS, or all; or probe_boss)

The rig is reel8.py's Rig8 (RA's cards and list, TAP TO CAST, REWIND, QUALITY OF LIFE, the layouts) with:
  - 0.42's version strings (the Link page is the 0.42 build's copy, 0.30);
  - the recording lossless at 1000 wide (half the frame), and from it:
      - the GIF at 800 wide, under 9.5 MB for Discord (reel5.py's tries);
      - a PNG still at the frame's full size (2000 x 2240), at one of the sheet's 12 moments (STILL, else the 8th);
      - piece.mkv (x264) in the clip's work folder, for montage9.py's combined reel: no MP4 per clip.
  - the clip's name from this reel's list whatever name the staging gives its rig (NOW).
Most clips are earlier reels' staging, run again on this rig: each module's rig class (clips.Rig, reel2.Rig2 ... reel8.Rig8)
is pointed at Rig9 for the run, so their warps, bots and taps are as filmed before and the page is 0.42's. New here: the
0.42 widescreen fix in a boss fight (a Mech Rider driving in from the right whole) and SKILL's WEAPON and MAGIC tabs (0.41).
Everything filmed is game art: it stays on this PC (..\\..\\..\\Renders)."""
import json, os, shutil, subprocess, sys, time
from datetime import datetime

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rig as R  # noqa: E402
import reel8 as R8  # noqa: E402   (imports reel7, reel5 ... clips, each setting R.WORK and its outputs: set again below)
import clips as C  # noqa: E402
import reel2 as R2  # noqa: E402
import reel3 as R3  # noqa: E402
import reel4 as R4  # noqa: E402
import reel5 as R5  # noqa: E402
import reel7 as R7  # noqa: E402
from rig import W  # noqa: E402
from clips import ev, Fighter  # noqa: E402
from reel8 import Rig8, BossFighter, foes_log  # noqa: E402
from warp import warp  # noqa: E402

OUT9 = os.path.join(R.PROJ, 'Renders', 'Sizzle reel 9 2026-12-10')
SHEETS9 = os.path.join(R.PROJ, 'Renders', 'sizzle-9 sheets')
R.WORK = os.path.join(W, 'sizzle9')
R5.OUT5, R5.SHEETS5 = OUT9, SHEETS9               # not used by Rig9.end; set so nothing lands in reel 8's folder
R.CLOCK0 = datetime(2026, 12, 10, 14, 20, 0)
R2.GIF_W = 1000                                    # Rig2.rec's lossless recording: half the frame, for the combined reel
GIF_OUT_W = 800                                    # the GIFs as every reel since 2
VER = '0.42'

R.NATIVE = R.NATIVE.replace("'0.37'", "'%s'" % VER)
R.HOST = R.HOST.replace("'0.37'", "'%s'" % VER)
assert "'0.42'" in R.NATIVE and "'0.42'" in R.HOST and "'0.37'" not in R.NATIVE
R7.VER = VER                                       # Rig7._answer's /menuinfo version

NOW = {'name': None}                               # the reel-9 name of the clip being filmed
STILL = {}                                         # key -> the sheet moment (0-11) taken as the PNG still; default 7
PRINT = ('MAP CHANGED', 'server ', 'no ', 'qol', 'rewind', 'NO FURTHER', 'band', 'zoom', 'lives', 'menu set', 'chest',
         'film ', 'ally', 'warped', 'cast', 'NO BOX', 'tour', 'door', 'QUIET', 'ff ', 'stats', 'ai ', 'party', 'aiset',
         'preset', 'showLink', 'overlay', 'layout', 'screens', 'SPLIT', 'card ', 'boss', 'ach', 'tap on', 'skill', 'hint',
         'still', 'quick', 'window', 'miss')


class Tee:
    """proc.stdin for the recording: every frame to ffmpeg, and the sheet's moments also saved at full size."""

    def __init__(self, r, f):
        self.r, self.f = r, f

    def write(self, b):
        r = self.r
        if r.rec_n in r.sheet_at:
            Image.frombuffer('RGB', (R.FW, R.FH), b, 'raw', 'RGB', 0, 1).save(
                os.path.join(r.dir, 'full_%04d.png' % r.rec_n), compress_level=1)
        return self.f.write(b)

    def close(self):
        if not self.f.closed:
            self.f.close()

    @property
    def closed(self):
        return self.f.closed


class Rig9(Rig8):
    def __init__(self, name, state=None, **kw):
        self.src_name = name
        if NOW['name'] and name != 'probe':
            name = NOW['name']
        super().__init__(name, state=state, **kw)

    def rec(self, *a, **kw):
        super().rec(*a, **kw)
        self.proc.stdin = Tee(self, self.proc.stdin)

    def end(self):
        if self.left() > 0:
            self.until_end()
        self.recording = False
        self.proc.stdin.close()
        self.proc.wait()
        got = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', self.tmp]))
        want = self.rec_n / 30.0
        if abs(got - want) > 0.1:
            raise RuntimeError('%s came out %.2f s, want %.2f' % (self.name, got, want))
        # the GIF, 800 wide, under the limit
        pal = os.path.join(self.dir, 'pal.png')
        gif = os.path.join(self.dir, 'clip.gif')
        sc = 'scale=%d:-2:flags=area' % GIF_OUT_W
        for fps, cols in R5.TRIES:
            subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', self.tmp, '-vf',
                                   'fps=%d,%s,palettegen=stats_mode=full:max_colors=%d' % (fps, sc, cols), pal])
            subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', self.tmp, '-i', pal, '-lavfi',
                                   '[0:v]fps=%d,%s[x];[x][1:v]paletteuse=dither=none:diff_mode=rectangle' % (fps, sc), '-loop', '0', gif])
            size = os.path.getsize(gif)
            print('    GIF at %d fps, %d colours: %.1f MB' % (fps, cols, size / 1048576.0), flush=True)
            if size <= R5.MAX_BYTES:
                break
        gs = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', gif]))
        os.makedirs(OUT9, exist_ok=True)
        shutil.copy(gif, os.path.join(OUT9, self.name + '.gif'))
        # the piece for the combined reel (kept in the work folder, not a deliverable)
        subprocess.check_call(['nice', '-n', '19', 'ffmpeg', '-v', 'error', '-y', '-i', self.tmp, '-c:v', 'libx264', '-preset', 'medium',
                               '-crf', '14', '-pix_fmt', 'yuv420p', '-r', '30', os.path.join(self.dir, 'piece.mkv')])
        # the still
        fulls = sorted(f for f in os.listdir(self.dir) if f.startswith('full_'))
        pick = STILL.get(NOW.get('key'), 7)
        still = None
        if fulls:
            still = fulls[min(pick, len(fulls) - 1)]
            Image.open(os.path.join(self.dir, still)).save(os.path.join(OUT9, self.name + '.png'), optimize=True)
            self.events.append('still %s (moment %d of %d)' % (still, pick, len(fulls)))
        # the sheet
        os.makedirs(SHEETS9, exist_ok=True)
        sh = sorted(f for f in os.listdir(self.dir) if f.startswith('sheet_'))
        if sh:
            ims = [Image.open(os.path.join(self.dir, f)) for f in sh]
            w, h = ims[0].size
            across = 4
            S = Image.new('RGB', (across * w, ((len(ims) + across - 1) // across) * h))
            for i, im in enumerate(ims):
                S.paste(im, ((i % across) * w, (i // across) * h))
            S.save(os.path.join(SHEETS9, self.name + ' sheet.png'))
        print('%s: %.2f s film, GIF %.2f s %.1f MB (%d fps, %d colours), events %d, page errors %d, top MISS frames %d, '
              'map changes %d, rewind steps %d, card frames %d' % (
                  self.name, got, gs, os.path.getsize(gif) / 1048576.0, fps, cols, len(self.events), len(self.errors),
                  self.top_misses, self.map_changes, self.rw_steps, self.card_frames), flush=True)
        for e in self.events:
            if e.startswith(PRINT):
                print('   ', e, flush=True)
        for e in self.errors[:5]:
            print('   page error:', e, flush=True)
        json.dump({'name': self.name, 'staged_as': self.src_name, 'seconds': got, 'gif_seconds': gs, 'gif_fps': fps,
                   'gif_colours': cols, 'still': still, 'events': self.events, 'errors': self.errors,
                   'game_frames': self.frame, 'rewind_steps': self.rw_steps},
                  open(os.path.join(self.dir, 'log.json'), 'w'), indent=1)
        os.remove(self.tmp)
        return got


# every earlier reel's rig class, pointed at Rig9 (their warps and clips look the name up when they run)
for mod, attr in ((C, 'Rig'), (R2, 'Rig2'), (R3, 'Rig3'), (R4, 'Rig4'), (R5, 'Rig5'), (R7, 'Rig7'), (R8, 'Rig8')):
    setattr(mod, attr, Rig9)

film = R4.film


# ------------------------------------------------------------------ helpers
def boss_records(m):
    """Map m's object records whose object is a boss (species 0x57-0x7F; som-link/RAM-MAP.md, "Object records")."""
    rom = R.ROM
    hdr = 0x080000 + (rom[0x087000 + 2 * m] | rom[0x087001 + 2 * m] << 8)
    nxt = 0x080000 + (rom[0x087002 + 2 * m] | rom[0x087003 + 2 * m] << 8)
    end = nxt if hdr < nxt <= hdr + 8 + 8 * 48 else hdr + 8 + 8 * 48
    out = []
    for a in range(hdr + 8, end, 8):
        b = rom[a:a + 8]
        if 0x57 <= b[5] <= 0x7F:
            out.append({'flag': b[0], 'lo': b[1] >> 4, 'hi': b[1] & 15, 'x': b[2] & 0x7F, 'y': b[3] & 0x7F, 'sp': b[5],
                        'ev': b[6] | b[7] << 8})
    return out


def boss_room(name, m, prefs=None, **kw):
    """A Rig9 in boss room m, warped from 16_Mana_Fortress_s1 with the boss's record's flag set inside its range."""
    recs = boss_records(m)
    r = Rig9(name, state='16_Mana_Fortress_s1', prefs=prefs, **kw)
    r.warm(45)
    with r.lock:
        for b in recs:
            cur = r.d.u8(0xCF00 + b['flag'])
            r.d.poke(0xCF00 + b['flag'], (cur & 0xF0) | b['lo'])
        got = warp(r.d, m, verbose=False)
        r.frame += 300
    r.events.append('warped to %03x (asked %03x); boss records %s' % (got, m, recs))
    r.names()
    r.heal(True)
    return r, recs


# ================================================================== the clips
CLIPS = {}
ORDER = []


def clip(key, name, src=None):
    def deco(fn):
        CLIPS[key] = (name, fn)
        ORDER.append(key)
        return fn
    if src is not None:                            # an earlier reel's clip: (module, its key)
        mod, k = src
        CLIPS[key] = (name, lambda: mod.CLIPS[k][1]())
        ORDER.append(key)
        return None
    return deco


MECH = 0x154                                       # the Kakkara Desert's Mech Rider (docs/widescreen.md, "The boss audit")


@clip('bosswide', '01 Boss fights drawn whole in widescreen')
def c_bosswide():
    """0.42's fix: the Mech Rider driving in from the right side whole (0.41 drew him as a broken copy in the middle).
    The desert room with its record's flag set, the party fighting, the boss's HP kept up so the fight lasts."""
    r, recs = boss_room(CLIPS['bosswide'][0], MECH, prefs={'tab': 'map'})
    sp = recs[0]['sp'] if recs else None
    r.warm(BOSS_WARM)
    bot = BossFighter(r, sp, walk=('R',), every=30) if sp is not None else Fighter(r, walk=('R',), every=30)

    def fn(i):
        if i % 10 == 0:
            r.heal(True)
        if i % 30 == 0:
            r.events.append('boss at film %d: %s' % (r.film, foes_log(r)))
        return bot(i) if i >= BOSS_IDLE else ''
    film(r, fn, 9.5)


# from probe_boss (Dec 10): with the party idle 150 film frames after the warp, the next 285 have him driving in from the
# left, out through the right side (sx 254-422 at 210-270), back in from the right and out to the left (-206 by 360)
BOSS_WARM, BOSS_IDLE = 150, 0


clip('wide', '02 Widescreen or the original 4x3 picture', (R3, 'wide'))  # reel 3's: on, then OFF in DISPLAY
clip('map', '03 Live MAP with ways out named on a tap', (R5, 'map'))
clip('lives', '04 LIVES HERE monster list', (R7, 'lives'))
clip('doors', '05 Doors keep the Link screen picture', (R7, 'doors'))
clip('boss', '06 Monster HP cards and the boss bar', (R2, 'boss'))
clip('miss', '07 MISS when a hit does nothing', (R2, 'miss'))
clip('stats', '08 Hero stats card on PARTY', (R7, 'stats'))
clip('ai', '09 AI grid set from the Link screen', (R2, 'ai_keep'))
clip('cast', '10 Tap to cast from the Link screen', (R7, 'heal'))


@clip('skill', '11 SKILL with WEAPON and MAGIC tabs and GEAR')
def c_skill():
    """GEAR (Watts's orbs, the bag), then SKILL: WEAPON's list with each hero's level, bar and %, then MAGIC's (0.41). At
    the Pure Land with the whole party and the spirits, walking about."""
    r = Rig9(CLIPS['skill'][0], state='15_Pure_Land_s1', prefs={'tab': 'gear'})
    r.names(); r.heal(True)
    r.warm(45)
    r.rec(12.5)

    def tap(lab, fallback=None):
        def f(r):
            if not r.tap_label(lab) and fallback:
                C.tab(r, fallback, 0)
        return f
    ev(r, 3.4, tap('SKILL', 'skill'))
    ev(r, 7.6, tap('skill tab magic'))
    ev(r, 3.6, lambda r: r.events.append('skill %s' % json.dumps((r.js('__som.drawn().skill') or {}).get('tab'))))
    ev(r, 8.2, lambda r: r.events.append('skill %s' % json.dumps((r.js('__som.drawn().skill') or {}).get('tab'))))
    walk = C.presses({0.8: 'D', 3.0: 'R', 6.4: 'L', 8.6: 'D', 10.6: 'R'}, hold=30)
    film(r, lambda i: walk(i) or '', 12.5)


clip('hint', '12 Story hint pop-up', (C, 'hint'))
clip('arrow', '13 Story hint arrow on MAP', (C, 'arrow'))
clip('shop', '14 Shop card with item notes', (C, 'shop'))
clip('watts', '15 Watts forge card', (C, 'watts'))
clip('chest', '16 FOUND card for a chest', (R5, 'chest'))
clip('allies', '17 Allies keep up', (R5, 'allies'))
clip('qol', '18 Quality of life fast ring menu', (R5, 'qol_ring'))
clip('rewind', '19 Rewind', (R5, 'rewind'))
clip('ff', '20 Fast forward', (R7, 'ff'))
clip('states', '21 Save states in the pause menu', (C, 'menustates'))
clip('apptour', '22 App tour in the launcher', (R7, 'apptour'))
clip('linktour', '23 Link screen tour', (R7, 'linktour'))
clip('one', '24 One screen with the sliding Link panel', (R3, 'one'))
clip('side', '25 Link side panel', (R4, 'ai_side'))
clip('split', '26 Split screen', (R4, 'split_lr'))
clip('swap', '27 Swap screens and the hinge gap', (R4, 'swap_gap'))
clip('raunlock', '28 RetroAchievements unlock card', (R8, 'unlock'))
clip('ralist', '29 RetroAchievements list', (R8, 'list'))


# ------------------------------------------------------------------ probes
def probe_boss(maps=(MECH,), frames=900):
    """Each boss room: its records, then the room reached and played with the party idle then fighting; the boss's place
    logged and the core's picture saved every 30 film frames (WORK/probe_boss, game art)."""
    out = os.path.join(R.WORK, 'probe_boss')
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    for m in maps:
        recs = boss_records(m)
        print('PROBE map %03x records %s' % (m, recs), flush=True)
        r, _ = boss_room('probe', m, prefs={'tab': 'map'})
        sp = recs[0]['sp'] if recs else None
        bot = BossFighter(r, sp, walk=('R',), every=30) if sp is not None else Fighter(r, walk=('R',), every=30)
        for i in range(frames):
            r.step(bot(i) if i >= 150 else '')
            if i % 10 == 0:
                r.heal(True)
            if i % 30 == 0:
                print('PROBE %03x %4d: %s' % (m, i, foes_log(r)), flush=True)
                Image.fromarray(r.top).save(os.path.join(out, '%03x_%04d.png' % (m, i)))
        r.close()


def restill(picks):
    """KEY=N ...: the PNG still of clip KEY taken again from the sheet's moment N (0-11), from the full-size frames the
    filming kept in the work folder."""
    for p in picks:
        k, n = p.split('=')
        name = CLIPS[k][0]
        d = os.path.join(R.WORK, name.replace(' ', '_'))
        fulls = sorted(f for f in os.listdir(d) if f.startswith('full_'))
        f = fulls[min(int(n), len(fulls) - 1)]
        Image.open(os.path.join(d, f)).save(os.path.join(OUT9, name + '.png'), optimize=True)
        lj = os.path.join(d, 'log.json')
        j = json.load(open(lj))
        j['still'] = f
        json.dump(j, open(lj, 'w'), indent=1)
        print('%s: still %s (moment %s)' % (name, f, n), flush=True)


if __name__ == '__main__':
    if sys.argv[1:2] == ['restill']:
        restill(sys.argv[2:])
        sys.exit(0)
    if sys.argv[1:2] == ['probe_boss']:
        probe_boss(tuple(int(x, 16) for x in sys.argv[2:]) or (MECH,))
        sys.exit(0)
    keys = sys.argv[1:] or ['skill']
    if keys == ['all']:
        keys = list(ORDER)
    for k in keys:
        t0 = time.time()
        name, fn = CLIPS[k]
        NOW['name'], NOW['key'] = name, k
        print('=== %s' % name, flush=True)
        try:
            fn()
        except Exception as e:                        # noqa: BLE001
            import traceback
            traceback.print_exc()
            print('%s FAILED: %s' % (name, e), flush=True)
        print('%s took %.0f s' % (name, time.time() - t0), flush=True)
        NOW['name'] = None
