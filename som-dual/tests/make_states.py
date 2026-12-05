#!/usr/bin/env python3
"""Makes the tests' states from the player's battery saves: each save in ~/som-work/saves/som-srm_*/ (tools/setup_work.sh
unpacks them) booted on the desktop driver, each of the file select's four slots loaded, and a bsnes-hd state saved as
~/som-work/states/srm/<save>_s<slot>.st, with index.json listing each one's map, place and the boy's level.
    python3 tests/make_states.py        (about a minute; 6 drivers at once)
Known: the file select's cursor moves miss once, so slot 2 comes out as slot 1 and slot 4 as slot 3. The tests use _s1 and
_s3 only. Snes9x states (the .zst in the jackie zips) don't load in bsnes-hd.
"""
import glob, json, os, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dualdrive import Drive, W  # noqa: E402

os.makedirs(os.path.join(W, 'states', 'srm'), exist_ok=True)


def boot(srm, slot):
    d = Drive(srm=srm, opts={'dual_wide': 'off', 'dual_oc': 'on'},
              savedir=os.path.join(W, 'dual', 's%d_%d' % (hash(srm) & 0xffff, slot)))
    d.run(1500); d.tap('T', 10)
    for _ in range(40):                     # the file select: mode 5, lit (the game's own text screen)
        d.run(30)
        p = d.ppu()
        if p[5] & 0x100 == 0 and (p[5] & 7) == 5 and (p[5] >> 4 & 15) == 15:
            break
    d.tap('D', 20); d.tap('B', 60)
    for _ in range(slot - 1):
        d.tap('D', 20)
    d.tap('B', 120); d.tap('B', 400)
    return d


def job(a):
    srm, slot = a
    name = os.path.basename(srm)[:-4]
    try:
        d = boot(srm, slot)
        m = d.u16(0xdc); x = d.u16(0x1c); y = d.u16(0x1e)
        st = os.path.join(W, 'states', 'srm', '%s_s%d.st' % (name.replace(' ', '_').replace("'", ''), slot))
        d.save(st)
        lv = d.peek(0xe181, 1)[0]
        d.close()
        return (name, slot, m, x, y, lv, st)
    except Exception as e:  # noqa: BLE001 - one bad save shouldn't stop the rest
        return (name, slot, -1, 0, 0, 0, str(e))


if __name__ == '__main__':
    srms = sorted(glob.glob(os.path.join(W, 'saves', 'som-srm_*', '*', '*.srm')))
    jobs = [(s, k) for s in srms for k in (1, 2, 3, 4)]
    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(job, jobs))
    json.dump(res, open(os.path.join(W, 'states', 'srm', 'index.json'), 'w'), indent=1)
    for r in res:
        print('%-28s s%d map %04x x %4d y %4d lv %2d' % r[:6])
