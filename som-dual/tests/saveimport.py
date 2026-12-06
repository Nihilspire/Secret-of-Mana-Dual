#!/usr/bin/env python3
"""IMPORT SAVE (0.31; the user: "Let's have an import save function in options where you can add an srm or sav file from
retroarch"), the parts that run off the device:
  - SaveImport.java (the app's check, compiled here with javac and run as it is) against the player's 40 battery saves
    (every one taken, with the games the game's own rule finds: `good` below, read from `$C7:5C04`, `$5C3B`, `$5CDC`) and
    made-up files: (0.38) Snes9x's, battery RAM 0x60 where the game never wrote (a tester's RetroArch .srm, which 0.31
    refused), with a game in file 1, in file 3, and none; a file whose first copy is broken (the game takes the second);
    both copies' sums wrong; padded to 32 KB with 0x60 or noise (taken by the first 8 KB); RetroArch's SAVERAM
    COMPRESSION (RZIP, version 1: one chunk, many, raw deflate) taken, version 2 (zstd) and a cut one refused; and wrong
    files: the ROM, 8 KB of 0x00 and of 0xFF (no games), noise, cut to 4 KB, with a 512-byte header;
  - (0.38) the game's own verdict: each Snes9x file, the broken copies, and any player's file in ~/som-work/import (the
    tester's, kept off the project) booted on the driver to the file select, where the game's check (`$7E:A215`, two
    bits a file) must give the games SaveImport gives; and file 1 of the Snes9x file played into the field;
  - the core as MainActivity.stateLoad uses it after an import: a save loaded with the game (the imported one), a state
    from before it loaded (the state's battery RAM comes back, the old saves), the file loaded again: battery RAM is the
    imported file byte for byte, the game runs on in its room, and the next write (somcore's .tmp and rename) is that file.
    python3 tests/saveimport.py
"""
import glob, os, random, shutil, subprocess, sys, tempfile, zlib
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


def good(b, at):
    """One copy of a file as the game takes it: 0xC5 first, 0x3A at 0x2BB, at 1-2 the sum of the 0x2B8 bytes from 3."""
    return (b[at] == 0xC5 and b[at + 0x2BB] == 0x3A
            and (sum(b[at + 3:at + 3 + 0x2B8]) & 0xFFFF) == (b[at + 1] | b[at + 2] << 8))


def marks(b):
    return ','.join(str(k + 1) for k in range(4) if good(b, k * 0x400) or good(b, 0x1000 + k * 0x400))


def snes9x(src, slot):
    """src's file 1 as Snes9x leaves a new save there: battery RAM 0x60 but that file's two copies and the last byte."""
    b = bytearray(b'\x60' * 0x2000)
    for c in (0, 0x1000):
        b[c + (slot - 1) * 0x400:c + (slot - 1) * 0x400 + 0x2BC] = src[c:c + 0x2BC]
    b[0x1FFF] = slot - 1
    return bytes(b)


def rzip(b, chunk=128 * 1024, raw=False, version=1):
    """RetroArch's SAVERAM COMPRESSION (libretro-common rzip_stream.c): the header, then each chunk's u32 length and
    its zlib stream (raw=True: raw deflate)."""
    out = b'#RZIPv' + bytes([version]) + b'#' + chunk.to_bytes(4, 'little') + len(b).to_bytes(8, 'little')
    for i in range(0, len(b), chunk):
        if raw:
            z = zlib.compressobj(6, zlib.DEFLATED, -15)
            c = z.compress(b[i:i + chunk]) + z.flush()
        else:
            c = zlib.compress(b[i:i + chunk], 6)
        out += len(c).to_bytes(4, 'little') + c
    return out


def boot_select(srm, savedir):
    """The game booted with srm to its file select (make_states.py's steps); the Drive and the game's own verdict on its
    four files ($7E:A215: two bits a file, both set where neither copy is good)."""
    d = Drive(srm=srm, opts={'dual_wide': 'off', 'dual_oc': 'on'}, savedir=savedir)
    d.run(1500); d.tap('T', 10)
    for _ in range(40):
        d.run(30)
        p = d.ppu()
        if p[5] & 0x100 == 0 and (p[5] & 7) == 5 and (p[5] >> 4 & 15) == 15:
            break
    d.run(30)
    v = d.u8(0xA215)
    return d, ','.join(str(k + 1) for k in range(4) if (v >> 2 * k) & 3 != 3)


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
    rnd = random.Random(7)
    base = open(saves[0], 'rb').read()                                  # file 1 only
    four = open([f for f in saves if os.path.basename(f) == '8 Matango.srm'][0], 'rb').read()   # all four
    s9x1, s9x3 = snes9x(base, 1), snes9x(base, 3)
    first_bad = bytearray(four); first_bad[0x400] = 0x12                # file 2's first copy: the game takes the second
    sums_bad = bytearray(four); sums_bad[0xD00] ^= 1; sums_bad[0x1D00] ^= 1    # file 4: neither copy's sum right
    both_bad = bytearray(base); both_bad[0] = 0x12; both_bad[0x1000] = 0x12
    no_save = 'no NOT A SECRET OF MANA SAVE'
    bad = {
        'snes9x1.srm': (s9x1, 'ok 1'),
        'snes9x3.srm': (s9x3, 'ok 3'),
        'snes9x-none.srm': (b'\x60' * 0x2000, 'no NO SAVED GAMES IN THAT FILE'),
        'firstcopy.srm': (bytes(first_bad), 'ok 1,2,3,4'),
        'sums.srm': (bytes(sums_bad), 'ok 1,2,3'),
        'bothmarks.srm': (bytes(both_bad), 'no '),
        'rzip.srm': (rzip(four), 'ok 1,2,3,4'),
        'rzip-chunks.srm': (rzip(s9x3, chunk=0x700), 'ok 3'),
        'rzip-raw.srm': (rzip(base, raw=True), 'ok ' + marks(base)),
        'rzip-zstd.srm': (rzip(four, version=2), 'no TURN OFF SAVERAM COMPRESSION'),
        'rzip-cut.srm': (rzip(four)[:200], no_save),
        'rom.sfc': (open(os.path.join(W, 'rom', 'som.sfc'), 'rb').read(), no_save),
        'zeros.srm': (bytes(0x2000), 'no NO SAVED GAMES IN THAT FILE'),
        'ones.srm': (b'\xff' * 0x2000, 'no NO SAVED GAMES IN THAT FILE'),
        'noise.sav': (bytes(rnd.randrange(256) for _ in range(0x2000)), no_save),
        'short.srm': (base[:0x1000], no_save),
        'pad00.sav': (base + bytes(0x6000), 'ok ' + marks(base)),
        'padff.sav': (base + b'\xff' * 0x6000, 'ok ' + marks(base)),
        'pad60.srm': (s9x1 + b'\x60' * 0x6000, 'ok 1'),
        'padnoise.sav': (base + bytes(rnd.randrange(256) for _ in range(0x6000)), 'ok ' + marks(base)),
        'header.srm': (bytes(0x200) + base, 'no '),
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
        if g is None or not (g == want or (want.endswith(' ') and g.startswith(want))):
            fail('%s: %s, wanted %s' % (n, g, want))
        else:
            ok('%s: %s' % (n, g))

    # ---- (0.38) the game's own verdict at its file select, against SaveImport's
    theirs = sorted(glob.glob(os.path.join(W, 'import', '*')))
    r = subprocess.run(['java', '-cp', cls, 'com.jack.somdual.SaveImport'] + theirs, capture_output=True, text=True)
    for line in r.stdout.splitlines():
        v, size, f = line.split('\t')
        got[f] = v
    for n in ['snes9x1.srm', 'snes9x3.srm', 'snes9x-none.srm', 'firstcopy.srm', 'sums.srm'] + theirs:
        f = n if os.path.isabs(n) else os.path.join(bdir, n)
        g = got.get(f, '')
        if g.startswith('no ') and not open(f, 'rb').read().startswith(b'#RZIP'):
            g = 'ok '                                   # refused: the game must find no file in it either
        d, game = boot_select(f, os.path.join(tmp, 'sel'))
        mine = g[3:] if g.startswith('ok ') else '?'
        if game != mine:
            fail('%s: the game at its file select takes files %r, the import %r' % (os.path.basename(f), game, mine))
        else:
            ok('%s: the game at its file select takes files %r, as the import does' % (os.path.basename(f), game or '-'))
        if n == 'snes9x1.srm':
            d.tap('D', 20); d.tap('B', 60); d.tap('B', 120); d.tap('B', 400); d.run(300)
            m = d.u16(0xDC)
            if m in (0, 8):
                fail('snes9x1.srm: file 1 didn\'t load into the field (map %04x)' % m)
            else:
                ok('snes9x1.srm: file 1 loaded into the field (map %04x)' % m)
        d.close()
    if not theirs:
        ok('(no player\'s file in %s to boot)' % os.path.join(W, 'import'))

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
