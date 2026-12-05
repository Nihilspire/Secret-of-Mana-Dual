#!/usr/bin/env python3
"""IMPORT SAVE (0.31; the user: "Let's have an import save function in options where you can add an srm or sav file from
retroarch"), the parts that run off the device:
  - SaveImport.java (the app's check, compiled here with javac and run as it is) against the player's 40 battery saves
    (RetroArch's Snes9x and ZSNES alike: every one taken, its games as its 0xC5 marks say) and wrong files: the ROM, 8 KB
    of 0x00 and of 0xFF (no games), noise, a save with one block's mark changed, cut to 4 KB, padded to 32 KB with 0x00
    (taken) and with noise (refused), with a 512-byte header;
  - the core as MainActivity.stateLoad uses it after an import: a save loaded with the game (the imported one), a state
    from before it loaded (the state's battery RAM comes back, the old saves), the file loaded again: battery RAM is the
    imported file byte for byte, the game runs on in its room, and the next write (somcore's .tmp and rename) is that file.
    python3 tests/saveimport.py
"""
import glob, os, random, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dualdrive import Drive, W  # noqa: E402

SRC = os.path.join(HERE, '..', 'app', 'src', 'com', 'jack', 'somdual', 'SaveImport.java')
fails = []


def fail(m):
    fails.append(m)
    print('FAIL', m, flush=True)


def ok(m):
    print('ok  ', m, flush=True)


def marks(b):
    return ','.join(str(k + 1) for k in range(4) if b[k * 0x400] == 0xC5 or b[0x1000 + k * 0x400] == 0xC5)


tmp = tempfile.mkdtemp(prefix='somimport')
try:
    # ---- the check, as the app runs it
    cls = os.path.join(tmp, 'cls')
    os.makedirs(cls)
    r = subprocess.run(['javac', '-d', cls, SRC], capture_output=True, text=True)
    if r.returncode:
        fail('javac: %s' % r.stderr.strip()[:400])
        raise SystemExit(1)
    saves = sorted(glob.glob(os.path.join(W, 'saves', '**', '*.srm'), recursive=True))
    if len(saves) < 40:
        fail('only %d of the player\'s saves found under %s' % (len(saves), os.path.join(W, 'saves')))
    good = random.Random(7)
    base = open(saves[0], 'rb').read()
    bad = {
        'rom.sfc': (open(os.path.join(W, 'rom', 'som.sfc'), 'rb').read(), 'no NOT A SECRET OF MANA SAVE'),
        'zeros.srm': (bytes(0x2000), 'no NO SAVED GAMES IN THAT FILE'),
        'ones.srm': (b'\xff' * 0x2000, 'no NO SAVED GAMES IN THAT FILE'),
        'noise.sav': (bytes(good.randrange(256) for _ in range(0x2000)), 'no NOT A SECRET OF MANA SAVE'),
        'badmark.srm': (base[:0x400] + b'\x12' + base[0x401:], 'no NOT A SECRET OF MANA SAVE'),
        'short.srm': (base[:0x1000], 'no NOT A SECRET OF MANA SAVE'),
        'pad00.sav': (base + bytes(0x6000), 'ok ' + marks(base)),
        'padff.sav': (base + b'\xff' * 0x6000, 'ok ' + marks(base)),
        'padnoise.sav': (base + bytes(good.randrange(256) for _ in range(0x6000)), 'no NOT A SECRET OF MANA SAVE'),
        'header.srm': (bytes(0x200) + base, 'no NOT A SECRET OF MANA SAVE'),
    }
    bdir = os.path.join(tmp, 'bad')
    os.makedirs(bdir)
    for n, (b, _) in bad.items():
        open(os.path.join(bdir, n), 'wb').write(b)
    files = saves + [os.path.join(bdir, n) for n in bad]
    r = subprocess.run(['java', '-cp', cls, 'com.jack.somdual.SaveImport'] + files, capture_output=True, text=True)
    got = {}
    for line in r.stdout.splitlines():
        v, size, f = line.split('\t')
        got[f] = v
    taken = 0
    for f in saves:
        b = open(f, 'rb').read()
        want = 'ok ' + marks(b)
        if got.get(f) != want:
            fail('%s: %s, wanted %s' % (os.path.relpath(f, W), got.get(f), want))
        else:
            taken += 1
    ok('%d of %d of the player\'s saves taken, each with its games (%d games in all)' % (
        taken, len(saves), sum(len(marks(open(f, 'rb').read()).split(',')) for f in saves)))
    for n, (b, want) in bad.items():
        g = got.get(os.path.join(bdir, n))
        if g != want:
            fail('%s: %s, wanted %s' % (n, g, want))
        else:
            ok('%s: %s' % (n, g))

    # ---- the core: an older state after an import
    by = {os.path.basename(f): f for f in saves}
    imported, old = by.get('17 The End.srm'), by.get('1 Potos.srm')
    st = os.path.join(W, 'states', 'srm', '1_Potos_s1.st')           # made from 1 Potos.srm (make_states.py)
    if not (imported and old and os.path.exists(st)):
        fail('the saves or the state for the core check are missing')
        raise SystemExit(1)
    want, oldb = open(imported, 'rb').read(), open(old, 'rb').read()
    d = Drive(srm=imported, savedir=os.path.join(tmp, 'drive'))
    try:
        sram = lambda: d.dump(os.path.join(tmp, 'dump.bin'))[0x30000:0x32000]   # noqa: E731
        d.run(30)
        if sram() != want:
            fail('the battery RAM after the game loaded isn\'t the imported file')
        else:
            ok('the game loaded with the imported save')
        d.load(st); d.run(2)
        m0 = d.u16(0xdc)
        s1 = sram()
        if s1 == want:
            fail('the old state didn\'t bring its own battery RAM back (the import\'s problem isn\'t there to fix?)')
        else:
            ok('the state from before the import brought the old saves back (%s, its save\'s %s)' % (
                'the same bytes' if s1 == oldb else 'not byte for byte', marks(oldb)))
        r = d.cmd('srmload ' + imported, True)
        s2 = sram()
        if r != '0' or s2 != want:
            fail('srmload after the state: reply %s, battery RAM the imported file: %s' % (r, s2 == want))
        else:
            ok('loaded again after the state: the battery RAM is the imported file byte for byte')
        d.run(300)
        m1 = d.u16(0xdc)
        if m1 != m0:
            fail('the game left its room after the battery save was loaded again (map %04x, was %04x)' % (m1, m0))
        else:
            ok('the game ran on 300 frames in its room (map %04x)' % m1)
        out = os.path.join(tmp, 'out.srm')
        r = d.srm(out)
        if r != '1' or open(out, 'rb').read() != want:
            fail('the next write: reply %s, the imported file: %s' % (r, os.path.exists(out) and open(out, 'rb').read() == want))
        else:
            ok('the next write is the imported file byte for byte')
    finally:
        d.close()
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print('SAVEIMPORT', 'FAIL: %d' % len(fails) if fails else 'PASS')
sys.exit(1 if fails else 0)
