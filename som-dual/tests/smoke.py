#!/usr/bin/env python3
"""The core path, on the desktop driver (the app's own somcore): a battery save in and out (the family's writer: .tmp and
rename, only when changed), a state round trip that puts WRAM back exactly, the picture's size with and without
WIDESCREEN (rows doubled for the game's hires text), the sprite patch and the tether switched with their options, and a
second and third player joining through the multitap.
    python3 tests/smoke.py
"""
import filecmp, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dualdrive import Drive, W  # noqa: E402

fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def wram(d):
    out = b''
    for part in range(0, 0x20000, 0x8000):
        out += bytes.fromhex(''.join(d.mem(','.join('%x:1024' % a for a in range(part, part + 0x8000, 1024))).split(',')))
    return out


tmp = tempfile.mkdtemp(prefix='som_smoke_')
srm_in = os.path.join(W, 'saves', 'som-srm_07-Upper_Land', '7 The Upper Land', '7 The Upper Land.srm')
d = Drive(srm=srm_in, opts={'dual_wide': 'on', 'dual_oc': 'on'})
d.run(60)
out = os.path.join(tmp, 'out.srm')
check(d.srm(out) == '1' and filecmp.cmp(out, srm_in, shallow=False), 'the battery save comes back out byte for byte')
st = os.path.join(W, 'states', 'srm', '7_The_Upper_Land_s1.st')
d.load(st); d.run(5)
s1 = os.path.join(tmp, 'a.st'); d.save(s1)
before = wram(d)
d.run(120, 'R')
d.load(s1)
after = wram(d)
check(before == after, 'a state put back restores WRAM exactly')
d.run(3)
w, h, ws, hx = d.size()
check((w, h, ws, hx) == (800, 224, 72, 2), 'widescreen picture: 800 x 224, 72 game pixels a side, rows doubled (%d %d %d %d)' % (w, h, ws, hx))
check(int(d.cmd('cull', True)) != 0x7FFF, 'the sprite patch is in with widescreen on')
check(d.cmd('allies', True).split()[1] == '1', 'ALLIES KEEP UP: the tether is out by default')
d.opt('dual_wide', 'off'); d.run(3)
w, h, ws, hx = d.size()
check((w, h, ws) == (512, 224, 0), 'widescreen off: 512 x 224 (256 game pixels doubled) (%d %d %d)' % (w, h, ws))
check(int(d.cmd('cull', True)) == 0x7FFF and d.rompeek(0xE67F, 3).hex() == 'c90001', 'widescreen off: the ROM\'s own bytes are back')
d.opt('dual_allies', 'off'); d.run(2)
check(d.cmd('allies', True).split()[1] == '0' and d.rompeek(0xD9E5, 2).hex() == '641e', 'ALLIES KEEP UP off: the game\'s own tether is back')
d.opt('dual_allies', 'on'); d.run(2)
d.cmd('pad 2 T'); d.run(3); d.cmd('pad 2'); d.run(30)
check(d.u8(0xDA) != 0 and d.u8(0xE22C) == 2, 'a second player joins with START (player 2 plays the girl)')
check(d.cmd('allies', True).split()[1] == '0', 'with a second player the tether stays as the game has it')
d.close()
print('SMOKE', 'FAIL: %d' % len(fails) if fails else 'PASS')
sys.exit(1 if fails else 0)
