#!/usr/bin/env python3
"""REWIND (Dual 0.23; native/somrewind.inc) on the desktop driver, as the app runs it. The user: "Build rewind and combo".
At each state, a bot plays F frames (directions, B and A in blocks, with gaps of no buttons) while the driver's memory
(WRAM, VRAM, battery RAM, CGRAM) and picture are kept frame by frame. Then:
  1. the same play with REWIND off gives the same memory every frame (taking the states changes nothing in the game);
  2. stepping back, each step's memory and picture are the original's one frame later wherever that frame had no
     buttons (a step loads the state before and runs one frame with none, as the app does);
  3. from a step back to such a frame, the rest of the play again gives the original's memory every frame (play goes
     on from a rewound point as if never rewound), and stepping back through it again still matches;
  4. stepping back past the first state stops at it (0), with every frame since the load held;
  5. a state load clears the history, and REWIND off frees it;
  6. no MISS is made by a step (in a fight), and a step drops an AI tap waiting and puts the hook's ROM bytes back;
  7. with a 4 MB budget the oldest go: the history stays under it;
  8. the cost: a state's size, the time to take one, the bytes a frame keeps, so how long 32 MB (the app's) holds; and the play's
     time with REWIND on against off.
    python3 tests/rewindcheck.py [--quick]
"""
import hashlib, os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dualdrive import Drive, W  # noqa: E402

QUICK = '--quick' in sys.argv
STATES = ['13_Lofty_Mountain_pt_2_s3', '15_Pure_Land_s1', '1_Potos_s3'][:2 if QUICK else 3]
F = 180 if QUICK else 300
APP = {'dual_wide': 'on', 'dual_oc': 'on', 'dual_allies': 'on'}
TMP = os.path.join(W, 'rwcheck')
os.makedirs(TMP, exist_ok=True)
DUMP, SHOT = os.path.join(TMP, 'm.bin'), os.path.join(TMP, 's.ppm')
PADS = ['U', 'D', 'L', 'R', 'UL', 'UR', 'DL', 'DR', 'B', 'A', 'RB', 'LB']
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def st(name):
    return os.path.join(W, 'states', 'srm', name + '.st')


def pads_for(seed, n):
    r = random.Random(seed)
    out = []
    while len(out) < n:
        b = '' if r.random() < 0.4 else r.choice(PADS)
        out += [b] * r.randint(2, 18)
    return out[:n]


def mhash(d):
    d.cmd('dump ' + DUMP); d.sync()
    return hashlib.md5(open(DUMP, 'rb').read()).hexdigest()


def shash(d):
    d.cmd('shot ' + SHOT); d.sync()
    return hashlib.md5(open(SHOT, 'rb').read()).hexdigest()


def info(d):
    return [int(x) for x in d.cmd('rwinfo', True).split()]


def rw(d, k=1):
    r, back = (int(x) for x in d.cmd('rw %d' % k, True).split())
    return r, back


def play(d, pads, pics=True):
    """Each frame's memory (and picture) after it."""
    m, s = [], []
    for p in pads:
        d.run(1, p)
        m.append(mhash(d))
        if pics:
            s.append(shash(d))
    return m, s


def start(name, rewind, warm=60):
    d = Drive(opts=dict(APP, dual_rewind='on' if rewind else 'off'))
    d.load(st(name)); d.run(warm)
    return d


for si, name in enumerate(STATES):
    print('--', name, flush=True)
    pads = pads_for(si + 1, F)
    WARM = 60
    d = start(name, True, WARM)
    mA, sA = play(d, pads)
    o = Drive(opts=dict(APP, dual_rewind='off'))
    o.load(st(name)); o.run(WARM)
    mB, _ = play(o, pads, pics=False)
    o.close()
    same = sum(1 for a, b in zip(mA, mB) if a == b)
    check(same == F, '%s 1: REWIND on and off, the same memory every frame (%d of %d)' % (name, same, F))
    i0 = info(d)
    check(i0[0] == WARM + F, '%s: every frame since the load held (%d states, %d expected)' % (name, i0[0], WARM + F))

    # 2. step back over the whole play
    checked = mem_ok = pic_ok = 0
    for j in range(1, F):
        r, _ = rw(d)
        if r != 1:
            check(False, '%s 2: step %d returned %d' % (name, j, r)); break
        t = F - j          # this step loaded the state after frame t-1 (1-based t) and ran one frame: frame t's moment
        if pads[t] == '':
            checked += 1
            mem_ok += mhash(d) == mA[t]
            pic_ok += shash(d) == sA[t]
    check(checked > 20 and mem_ok == checked, '%s 2: each step back, memory as the original (%d of %d frames with no buttons)' % (name, mem_ok, checked))
    check(checked > 20 and pic_ok == checked, '%s 2: each step back, the picture as the original (%d of %d)' % (name, pic_ok, checked))
    d.close()

    # 3. play on from a step back, then step back through it again
    d = start(name, True, WARM)
    play(d, pads, pics=False)
    zeros = [t for t in range(F // 3, F - 5) if pads[t] == '']
    t0 = zeros[len(zeros) // 2]
    r, back = rw(d, F - t0)                        # now at frame t0's moment (no buttons in it)
    ok_at = mhash(d) == mA[t0]
    mC, _ = play(d, pads[t0 + 1:], pics=False)
    same = sum(1 for a, b in zip(mC, mA[t0 + 1:]) if a == b)
    check(ok_at and same == len(mC), '%s 3: back %d frames to %d, then the rest of the play as the original (%d of %d)' % (name, back, t0, same, len(mC)))
    again = good = 0
    for j in range(1, F - 10):
        r, _ = rw(d)
        # the frame a step back drew isn't kept (no state is taken after it), so the history skips frame t0 + 1 there
        t = F - j if j < F - 1 - t0 else F - j - 1
        if r == 1 and pads[t] == '':
            again += 1
            good += mhash(d) == mA[t]
    check(again > 20 and good == again, '%s 3: stepping back through it again, memory as the original (%d of %d)' % (name, good, again))

    # 4. past the first state
    held = info(d)[0]
    n1 = 0
    while True:
        r, back = rw(d, 50)
        n1 += back
        if r != 1:
            break
    check(r == 0 and n1 == held - 1, '%s 4: back to the first state and stopped there (%d steps, %d held, then %d)' % (name, n1, held, r))
    r, back = rw(d, 3)
    check(r == 0 and back == 0, '%s 4: at the first state a step stays there (%d %d)' % (name, r, back))
    m0 = d.u16(0xDC)
    d.run(120)
    check(d.u16(0xDC) == m0 and info(d)[0] == 121, '%s 4: play goes on from it (map %x, %d states)' % (name, d.u16(0xDC), info(d)[0]))

    # 5. a load clears, off frees
    d.load(st(name))
    a = info(d)
    d.run(1)
    b = info(d)
    r, back = rw(d)
    check(a[0] == 0 and b[0] == 1 and r == 0, '%s 5: a load clears the history (%d, then %d, step %d)' % (name, a[0], b[0], r))
    d.run(30)
    d.opt('dual_rewind', 'off')
    c = info(d)
    r, back = rw(d)
    check(c[0] == 0 and c[2] == 0 and r == -1, '%s 5: REWIND off frees it (%d states, size %d, step %d)' % (name, c[0], c[2], r))
    d.close()

# 6. a fight: no MISS from a step; an AI tap waiting is dropped and the hook's ROM bytes come back
d = start(STATES[0], True, 30)
rom0 = d.rompeek(0xB08C, 4)
pads = pads_for(99, 1500)
for i in range(0, len(pads), 50):
    d.run(50, pads[i])
ev = d.cmd('misses 100000', True).split()
seq0 = max([int(e.split(',')[0]) for e in ev] or [0])
r, back = rw(d, 600)
ev2 = d.cmd('misses 100000', True).split()
seq1 = max([int(e.split(',')[0]) for e in ev2] or [0])
check(back == 600 and seq1 == seq0, '6: 600 steps back in a fight make no MISS (%d made before; newest %d, then %d)' % (len(ev), seq0, seq1))
d.run(30)
d.cmd('aiset 1 5', True)
a = d.cmd('ai', True)
r, back = rw(d)
b = d.cmd('ai', True).split()
check(b[3] == '-1' and d.rompeek(0xB08C, 4) == rom0, '6: a step drops an AI tap waiting (%s, then %s) and the ROM is as it was' % (a, ' '.join(b)))
d.cmd('aiset 1 5', True)
d.run(1)
a = d.cmd('ai', True)
r, back = rw(d)
d.run(2)
b = d.cmd('ai', True).split()
check(d.rompeek(0xB08C, 4) == rom0 and b[0] == '-1', '6: with the hook in (%s), a step puts the ROM back (%s)' % (a, ' '.join(b)))
d.close()

# 7. the budget
d = start(STATES[0], True, 10)
d.opt('dual_rewind_mb', '4')
for i, p in enumerate(pads_for(7, 3000 if not QUICK else 1500)):
    if i % 10 == 0:
        d.run(10, p)
i7 = info(d)
check(i7[1] <= 4096 and i7[0] < (3000 if not QUICK else 1500), '7: a 4 MB budget: %d KB held, %d states' % (i7[1], i7[0]))
d.close()

# 8. the cost
print('-- cost', flush=True)
N = 1200 if QUICK else 3600
for name in STATES:
    secs = {}
    for on in (True, False):
        d = start(name, on, 10)
        pads = pads_for(5, N)
        t0 = time.time()
        for i in range(0, N, 10):
            d.run(10, pads[i])
        d.sync()
        secs[on] = time.time() - t0
        if on:
            i8 = info(d)
        d.close()
    per = i8[5] or 1
    print('     %s: a state %d bytes; taking one %d us (mean of the last 60); %d bytes kept a frame, so 32 MB holds %.0f s; '
          '%d frames %.2f s on, %.2f s off (%.2f ms a frame more)' % (
              name, i8[2], i8[4], per, (32 << 20) / per / 60.0, N, secs[True], secs[False], (secs[True] - secs[False]) * 1000 / N), flush=True)

print('\n%d failed' % len(fails))
for f in fails:
    print('  ' + f)
sys.exit(1 if fails else 0)
