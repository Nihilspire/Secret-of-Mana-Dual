#!/usr/bin/env python3
"""Test states for the story's opening, before the folder's first save point (OhNoMelon's first save is in the Potos inn
at flag 10 = 9, after the pit's monster). From that save, flag 10 (and 0B, which the elder's scene and the monster set) is
put back to an earlier value, and warp.py takes the party into the map where that value is met. The people and triggers
there load for the flags, as the game does on any arrival. For tests/hint_live.py (steps 1-5 of som-link/page/hints.js).
Since 0.7 the same way two states between later saves (bt_*): steps 15 and 26 (14 and 24 before Link 0.15), whose handoffs were played on the driver
(som-link/STORY-FLAGS.md, "Steps 6-43").
    python3 tests/make_opening_states.py         -> ~/som-work/states/opening/*.st (and index.json)
What each is, and the values: som-dual/tools/re/eventflags.py and som-link/STORY-FLAGS.md (flag 10's row).
Not the game's own path there: a state made this way has the later save's other flags, gold and levels."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dualdrive import Drive, W  # noqa: E402
from warp import warp  # noqa: E402

OUT = os.path.join(W, 'states', 'opening')
# name, the save it's made from, map, flags put back {flag: value}, what it is
CASES = [
    ('op_river_10-0', '1_Potos_s1', 0x80, {0x10: 0x0, 0x0B: 0}, 'the river room before the sword (step 1)'),
    ('op_way_10-3', '1_Potos_s1', 0x82, {0x10: 0x3, 0x0B: 0}, 'the way into Potos with the sword (step 2)'),
    ('op_potos_10-3', '1_Potos_s1', 0x83, {0x10: 0x3, 0x0B: 0}, 'Potos with the sword, the elder outside his house (step 2)'),
    ('op_pit_10-6', '1_Potos_s1', 0x104, {0x10: 0x6, 0x0B: 1}, 'the pit under Potos (step 3)'),
    ('op_potos_10-9', '1_Potos_s1', 0x83, {0x10: 0x9, 0x0B: 2}, 'Potos after the pit (step 4)'),
    ('op_potos_10-A', '1_Potos_s1', 0x83, {0x10: 0xA, 0x0B: 2}, "Potos after the elder's talk (step 5)"),
    # later, between other saves (Link 0.5): two of the handoffs played on the driver
    ('bt_library_17-6', '4_Elinees_castle_s3', 0x132, {0x17: 0x6}, "Elinee's castle's library after its boss (step 15)"),
    ('bt_flammie_24-6', '7_The_Upper_Land_s1', 0x86, {0x24: 0x6}, 'the cave past Matango, after its boss (step 26)'),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    index = {}
    for name, base, m, pokes, what in CASES:
        d = Drive(opts={'dual_wide': 'on', 'dual_oc': 'on'})
        d.load(os.path.join(W, 'states', 'srm', base + '.st')); d.run(5)
        for f, v in pokes.items():
            d.poke(0xCF00 + f, (d.u8(0xCF00 + f) & 0xF0) | v)
        warp(d, m, verbose=False)
        d.run(60)
        here, busy = d.u16(0xDC) & 0x1FF, d.u8(0xD0)
        vals = {f: d.u8(0xCF00 + f) & 15 for f in pokes}
        ok = here == m and vals == pokes
        print('%-16s map %3d (want %3d) flags %s (want %s) event %02X  %s%s' % (
            name, here, m, vals, pokes, busy, what, '' if ok else '  <- NOT AS WANTED'))
        if ok:
            d.save(os.path.join(OUT, name + '.st'))
            index[name] = {'from': base, 'map': here, 'flags': {'%02X' % f: v for f, v in vals.items()}, 'what': what}
        d.close()
    json.dump(index, open(os.path.join(OUT, 'index.json'), 'w'), indent=1)
    print('wrote %d of %d to %s' % (len(index), len(CASES), OUT))
    return 0 if len(index) == len(CASES) else 1


if __name__ == '__main__':
    sys.exit(main())
