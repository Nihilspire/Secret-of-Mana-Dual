#!/usr/bin/env python3
"""hint_rooms.py - the story hint's arrow in the rooms where the way on isn't what it looks like, in the running game. The party is set down
in each with the flags of that moment of the story, and the page has to say the step, the way and the spot that are right there:
  - the seven Mana Seeds' rooms after their seed: out by the door at the bottom (the last one's by the door behind the seed), not at the light
    beside the seed, whose square on the other layer has the door's value and does nothing; and no mark of MAP's there;
  - Matango's courtyard as Flammie lands there: on layer 2, by the landing's own record;
  - whip posts: the islands of the Ice Palace, the Underground Palace and the Grand Palace, over the right post and not back again;
  - the Underground Palace's doors that slide open, the Fire Palace's rope that goes on at the map's other end;
  - switches with a catch: the Ice Palace's first door, which one of its three switches shuts again, and the Grand Palace's gate, whose switch is on a
    ledge reached through a room behind it;
  - waterfalls, which can be gone down or across and not up, and the springs that throw the party over a gap;
  - the spring forest before and after the seasons, the Lost Continent before and after it has risen, houses that share a map;
  - the steps a replay never shows: the left cave for who reached Watts by the short way (15), the Ice Country for who left it halfway (40, 46).
    python3 tests/hint_rooms.py OUT [--link] [--page DIR] [--part I/N] [--only WORD] [--say]
--say: what the page answers, no verdict. OUT: pictures of MAP (game art: under ..\\Renders). About 3 seconds a room. Exit 1 on a failure.
"""
import os, sys, threading
HERE =os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
args = sys.argv[1:]


def opt(name, dflt=None): return args[args.index(name) + 1] if name in args else dflt


LINK, SAY, PAGE, ONLY = '--link' in args, '--say' in args, opt('--page'), opt('--only', '')
PART = tuple(map(int, opt('--part', '0/1').split('/')))
OUT = os.path.abspath(args[0])
os.makedirs(OUT, exist_ok=True)
sys.argv = ['hintplay.py', OUT]
import hintplay as hp  # noqa: E402
import page_live_server as pls  # noqa: E402

DOWN = [(x, y) for x in (13, 14, 15) for y in (30, 31)]          # the door at the foot of a seed's room
ORBS = 'E8=%d,E9=%d,EA=%d,EB=%d,EC=%d,ED=%d'
SEEDS = '20=3,21=%d,54=0'
# (what, the save, the flags, where: a map's square (map, x, y), a door's record or a landing of Flammie's ('land', n); a pair: from the
#  first by the second, for rooms that lead back to where one came from. The step, the way's first maps, the arrow's squares, squares MAP must not mark;
#  and the pop-up's words for the way, where they matter: a cannon's flight is called what its man calls it)
ROOMS = [
    ('seed: the Underground Palace', '4_Elinees_castle_s1', 'A9=2,A8=2,18=8,12=6', (276, 14, 20), 23, [276], DOWN, [(16, 16)]),
    ('seed: the Wind Palace', '7_The_Upper_Land_s3', '20=3,21=5', (273, 14, 20), 34, [273], DOWN, [(16, 16)]),
    ('seed: the Fire Palace', '10_Kakkra_Desert_s3', '2B=5,2C=3,93=1', (349, 14, 20), 52, [349], DOWN, [(16, 16)]),
    ('seed: the Palace of Darkness', '11_Empire_s1', '38=5,95=1', (375, 14, 20), 66, [375], DOWN, [(16, 16)]),
    ('seed: the Golden Tower', '11_Empire_s1', '38=5,95=1,30=3,37=7,94=1', (120, 14, 20), 68, [120], DOWN, [(16, 16)]),
    ('seed: the Moon Palace', '12_Lofty_Mountain_s1', '3B=2,96=1', (351, 14, 20), 70, [351], DOWN, [(16, 16)]),
    ('seed: the Tree Palace, after the monster', '14_Mana_Palace_s3', 'E8=1,E9=1,EA=1,EB=1,EC=1,ED=1,48=3,49=3,44=3', (431, 14, 20), 84, [431, 418], [(13, 8), (14, 8), (15, 8)], [(16, 16), (15, 16)]),
    ('land: Matango, off Flammie', '11_Empire_s1', '24=9,95=0,38=0', ('land', 0x92), 63, [224], [], []),
    ('posts: the Ice Palace, the near side', '10_Kakkra_Desert_s3', '26=1,56=5', 0x2C4, 40, [362, 365], [(10, 10)], []),
    ('posts: the Ice Palace, on the island', '10_Kakkra_Desert_s3', '26=1,56=5', (362, 15, 11), 40, [362, 365], [(16, 10)], []),
    ('posts: the Ice Palace, the far side', '10_Kakkra_Desert_s3', '26=1,56=5', (362, 22, 13), 40, [362, 365], [(15, 17)], []),
    ('posts: the Ice Palace, the island, going back', '10_Kakkra_Desert_s3', '26=1,56=2', (362, 15, 11), 40, [362, 360], [(14, 11)], []),
    ('switch: the Ice Palace, the right one of three', '10_Kakkra_Desert_s3', '26=1,56=0,55=0', 0x20A, 40, [352, 353], [(25, 16)], []),
    ('switch: the Ice Palace, on the one that shuts the door again', '10_Kakkra_Desert_s3', '26=1,56=0,55=1', (352, 19, 24), 40, [352, 353], [(25, 16)], []),
    ('switch: the Ice Palace, the door open for good', '10_Kakkra_Desert_s3', '26=1,56=0,55=2', (352, 25, 16), 40, [352, 353], [(19, 11), (20, 11)], []),
    ('doors: the Underground Palace, by the entry', '4_Elinees_castle_s1', '18=2', 0x131, 22, [313], [(37, 37), (40, 37)], []),
    ('doors: the Underground Palace, the middle', '4_Elinees_castle_s1', '18=2', (313, 24, 20), 22, [313], [(28, 35), (29, 35)], []),
    ('posts: the Underground Palace, before the gap', '4_Elinees_castle_s1', '18=2', (313, 22, 39), 22, [313, 269], [(17, 37)], []),
    ('posts: the Underground Palace, past the gap', '4_Elinees_castle_s1', '18=2', (313, 11, 37), 22, [313, 269], [(12, 10), (13, 10)], []),
    ('posts: the Grand Palace, from the entry', '14_Mana_Palace_s3', ORBS % (1, 1, 0, 0, 0, 0), 0x3D0, 80, [414, 423], [(23, 22)], []),
    ('posts: the Grand Palace, on the island', '14_Mana_Palace_s3', ORBS % (1, 1, 0, 0, 0, 0), (414, 22, 28), 80, [414, 423], [(21, 27)], []),
    ('posts: the Grand Palace, on the right', '14_Mana_Palace_s3', ORBS % (1, 1, 0, 0, 0, 0), (414, 36, 26), 80, [414, 423], [(32, 21), (33, 21)], []),
    ('ropes: the Grand Palace, down on the right', '14_Mana_Palace_s3', ORBS % (1, 1, 0, 1, 0, 0), (414, 36, 26), 80, [414, 422], [(32, 32), (33, 32)], []),
    ('ropes: the Grand Palace, up on the left', '14_Mana_Palace_s3', ORBS % (1, 1, 0, 1, 0, 0), 0x3DB, 80, [414, 422], [(12, 47), (13, 47)], []),
    ('ropes: the Grand Palace, on the left', '14_Mana_Palace_s3', ORBS % (1, 1, 0, 1, 0, 0), (414, 17, 28), 80, [414, 422], [(12, 21), (13, 21)], []),
    ("ropes: the Fire Palace's hidden chest", '10_Kakkra_Desert_s3', '2C=1,2B=1', (345, 20, 36), 49, [345, 346], [(20, 39), (21, 39)], []),
    ("ropes: Gaia's Navel, up to the first skull", '3_Haunted_Forest_s3', 'D7=0,60=0', 0x48, 9, [285, 289], [(13, 43), (14, 43)], []),
    ("switch: Gaia's Navel, the first skull", '3_Haunted_Forest_s3', 'D7=0,60=0', (285, 14, 12), 9, [285, 289], [(14, 4)], []),
    ("ropes: Gaia's Navel, down after it", '3_Haunted_Forest_s3', 'D7=0,60=1', 0x48, 9, [285, 289], [(27, 61), (28, 61)], []),
    ("ropes: Gaia's Navel, down to the river", '3_Haunted_Forest_s3', 'D7=1,60=1', 0x4E, 10, [286], [(20, 27), (21, 27)], []),
    ("switch: Gaia's Navel, the second skull", '3_Haunted_Forest_s3', 'D7=1,60=1', (286, 22, 43), 10, [286], [(45, 28)], []),
    ('ropes: under the Dwarf Village', '3_Haunted_Forest_s3', 'D7=1,60=4', 0xF2, 10, [287, 294], [(24, 59), (25, 59)], []),
    ('switch: the red circle', '3_Haunted_Forest_s1', '5F=0,5E=0', 0xAA, 16, [30], [(16, 32)], []),
    ('switch: the plants', '3_Haunted_Forest_s1', '5F=3,5E=0', (29, 14, 23), 17, [29], [(14, 18), (15, 18)], []),
    ("switch: the orb in the Fire Palace's basement", '10_Kakkra_Desert_s3', '2C=0,2B=0', 0x24F, 47, [348], [(18, 13), (18, 14)], []),
    ("switch: the orb on the Fire Palace's second floor", '10_Kakkra_Desert_s3', '2C=1,2B=0', 0x257, 48, [345], [(3, 11), (3, 12)], []),
    ('switch: the Fire Palace, between the fires', '10_Kakkra_Desert_s3', '2C=1,2B=1', 0x1FD, 49, [327], [(12, 15)], []),
    ('switch: the torch room', '10_Kakkra_Desert_s3', '2C=1,2B=2', (240, 16, 27), 49, [240], [(16, 23)], []),
    ("switch: the torch room's orb", '10_Kakkra_Desert_s3', '2C=1,2B=3', (240, 16, 27), 50, [240], [], []),
    ('switch: the cells', '11_Empire_s3', '32=3,34=4,35=0', (380, 22, 23), 59, [380], [(22, 20)], []),
    ('switch: the assembly hall', '11_Empire_s3', '32=3,34=4,35=1', (386, 14, 14), 60, [386], [(14, 10)], []),
    ('switch: the top floor', '11_Empire_s3', '32=3,34=4,35=2', (390, 16, 20), 61, [390], [(16, 15)], []),
    ('switch: the Palace of Darkness, the first', '11_Empire_s1', '24=A,95=0,38=0', 0x271, 64, [370], [(16, 15)], []),
    ('switch: the Palace of Darkness, over the posts', '11_Empire_s1', '24=A,95=0,38=1', 0x275, 64, [370], [(12, 11)], []),
    ('switch: the Palace of Darkness, below', '11_Empire_s1', '24=A,95=0,38=2', (374, 16, 24), 64, [374], [(16, 31)], []),
    ('switch: the Test of Courage', '12_Lofty_Mountain_s1', '3B=2,96=1,3C=6,3F=4', 0x35, 73, [17, 72], [(64, 39)], []),
    ('switch: the tunnels, the first', '13_Lofty_Mountain_pt_2_s1', '41=1,02=2,47=0,40=0', (433, 40, 42), 75, [433], [(44, 38)], []),
    ('switch: the tunnels, the second', '13_Lofty_Mountain_pt_2_s1', '41=1,02=2,47=0,40=1', (433, 40, 42), 75, [433], [(21, 43)], []),
    ('switch: the Grand Palace, below the gate', '14_Mana_Palace_s3', (ORBS % (1, 1, 1, 1, 1, 1)) + ',48=0,49=0', 0x3DA, 81, [415, 416, 415], [(30, 25), (31, 25)], []),
    ('switch: the Grand Palace, behind the gate', '14_Mana_Palace_s3', (ORBS % (1, 1, 1, 1, 1, 1)) + ',48=0,49=0', 0x3ED, 81, [416, 415], [(17, 31), (18, 31)], []),
    ('switch: the Grand Palace, left of the gate', '14_Mana_Palace_s3', (ORBS % (1, 1, 1, 1, 1, 1)) + ',48=0,49=0', 0x3EA, 81, [415], [(21, 24)], []),
    ('switch: the Grand Palace, the first of four', '14_Mana_Palace_s3', (ORBS % (1, 1, 1, 1, 1, 1)) + ',48=1,49=1', 0x3F4, 81, [417], [(14, 12)], []),
    ("switch: the Empire's cellar", '11_Empire_s3', '32=3,34=4,35=1', 0x349, 60, [378], [], []),
    ('falls: the Fire Palace, by its front door', '10_Kakkra_Desert_s3', '2C=0,2B=0', 0x242, 47, [326, 328, 348], [(9, 19), (10, 19)], []),
    ('falls: the Fire Palace, over the fall', '10_Kakkra_Desert_s3', '2C=1,2B=0', 0x24A, 48, [326, 329, 345], [(15, 6), (16, 6)], []),
    ('springs: the tunnels', '13_Lofty_Mountain_pt_2_s1', '41=1,02=2,47=0,40=0', 0x309, 75, [432, 433], [(10, 20)], []),
    ('springs: the tunnels, past it', '13_Lofty_Mountain_pt_2_s1', '41=1,02=2,47=0,40=0', 0x30C, 75, [432, 433], [(10, 12), (11, 12)], []),
    ('falls: the hall in the tunnels, by its door', '13_Lofty_Mountain_pt_2_s1', '41=1,02=2,47=0,40=0', 0x30B, 75, [433], [(44, 38)], []),
    ('falls: the hall in the tunnels, both switches struck', '13_Lofty_Mountain_pt_2_s1', '41=1,02=2,47=0,40=2', 0x30B, 75, [433, 434], [(13, 17), (14, 17)], []),
    ('falls: the lost city, the way in', '13_Lofty_Mountain_pt_2_s1', '41=1,02=2,47=0,40=4,42=0', 0x3B0, 76, [42, 42], [], []),
    ('falls: the lost city, the lamps lit', '13_Lofty_Mountain_pt_2_s1', '41=1,02=2,47=0,40=4,42=4,43=4', 0x3B9, 78, [43, 42], [], []),
    ('falls: the lost city, the switch in the north', '13_Lofty_Mountain_pt_2_s1', '41=1,02=2,47=0,40=4,42=4,43=4', 0x3BB, 78, [42], [(47, 17)], []),
    ('falls: the lost city, below that switch', '13_Lofty_Mountain_pt_2_s1', '41=1,02=2,47=0,40=4,42=4,43=4', 0x3B7, 78, [42, 43, 42], [], []),
    ("springs: the castle's cellar, from the right", '11_Empire_s3', '32=3,34=4,35=1', 0x346, 60, [378], [], []),
    ("springs: the castle's cellar, from the left", '11_Empire_s3', '32=3,34=4,35=1', 0x349, 60, [378], [], []),
    ('state: the spring forest, before the seasons', '7_The_Upper_Land_s3', SEEDS % 1, (52, 30, 44), 32, [52], [(42, 41), (42, 42)], []),
    ('state: the spring forest, after the seasons', '7_The_Upper_Land_s3', SEEDS % 2, (52, 30, 44), 33, [52, 56, 60], [(30, 18), (31, 18), (32, 18), (33, 18)], []),
    ('state: the Lost Continent risen', '13_Lofty_Mountain_pt_2_s1', '41=1,02=2,47=0,40=0', (195, 32, 48), 75, [195, 432], [(3, 83), (4, 83)], []),
    ('state: the Lost Continent, to the Grand Palace', '14_Mana_Palace_s3', '02=2,47=3', (195, 32, 48), 80, [195, 412], [(31, 91), (32, 91)], []),
    ("back: the short way, from Watts' shop", '3_Haunted_Forest_s3', '04=3,0E=1,14=7,15=5,11=B,D7=1,5F=0', (294, 16, 24), 15, [294, 288, 73, 25, 284], [], []),
    ("back: the short way, outside Gaia's Navel", '3_Haunted_Forest_s3', '04=3,0E=1,14=7,15=5,11=B,D7=1,5F=0', (25, 48, 52), 15, [25, 284], [(45, 45), (46, 45)], []),
    ("back: Kakkara, the Ice Country's stove not yet", '10_Kakkra_Desert_s3', '28=E,AA=0,26=0,27=0,2C=0,FE=0', (157, 8, 17), 46, [157, 228], [], [], 'Next: Ice Country, by cannon.'),
    ("back: Kakkara, the Ice Palace not yet", '10_Kakkra_Desert_s3', '28=E,AA=2,26=0,27=0,56=0,2C=0,FE=0', (157, 8, 17), 40, [157, 228], [], [], 'Next: Ice Country, by cannon.'),
    ('cannon: from Kakkara to the Empire', '10_Kakkra_Desert_s3', '2B=5,2C=3,93=1', (157, 8, 17), 52, [157, 155], [], [], 'Next: Empire, by cannon.'),
    ('cannon: from Matango to the Ice Country', '10_Kakkra_Desert_s3', '28=E,AA=0,26=0,27=0,2C=0,FE=0', (158, 8, 17), 46, [158, 228], [], [], 'Next: Ice Country, by cannon.'),
    ("back: the Ice Country, from the cannon", '10_Kakkra_Desert_s3', '28=E,AA=2,26=0,27=0,56=0,2C=0,FE=D', (156, 8, 17), 40, [156], [], []),
    ('houses: Pandora, the first floor', '4_Elinees_castle_s1', '', 0x6B, 21, [263, 144], [(17, 17), (18, 17)], []),
    ('houses: Pandora, upstairs', '4_Elinees_castle_s1', '', 0x71, 21, [263, 263], [(47, 6)], []),
    ('houses: Kippo, the shop', '4_Elinees_castle_s1', '', ((168, 27, 25), 0x61), 21, [280, 168], [], []),
    ('houses: Kippo, the house', '4_Elinees_castle_s1', '', 0x62, 21, [280, 168], [(33, 19), (34, 19)], []),
    ('houses: Kippo, upstairs', '4_Elinees_castle_s1', '', 0x7A, 21, [280, 280], [(54, 8)], []),
    ('houses: Kippo, the other house', '4_Elinees_castle_s1', '', ((168, 27, 25), 0x64), 21, [280, 168], [], []),
    ("houses: the elder's in Potos", '1_Potos_s3', '', 0x5A, 6, [258, 131], [(51, 18), (52, 18)], []),
    ("houses: the elder's in Potos, the other room", '1_Potos_s3', '', 0x66, 6, [258, 258], [(48, 29)], []),
]


def place(p):
    """(map, x, y, layer, how the party walks in) of a square, a door's record or a landing."""
    if isinstance(p, int): a, k = 0x083000 + 4 * p, hp.rom[0x083000 + 4 * p + 3]
    elif p[0] == 'land': a, k = 0x067780 + 3 * p[1], 0x80
    else: return p + (0, 0x80)
    b = hp.rom[a:a + 3]
    return b[0] | (b[1] & 1) << 8, b[1] >> 1, b[2] >> 1, b[2] & 1, k


def main():
    srv = pls.Server(link=LINK, page=PAGE) if PAGE else pls.Server(link=LINK)
    d, fails, n = srv.d, [], 0
    srv.lock, raw = threading.RLock(), d.cmd          # the page reads the game while this drives it: one at a time

    def cmd(line, reply=False):
        with srv.lock: return raw(line, reply)
    d.cmd = cmd
    todo = [r for r in ROOMS if ONLY in r[0]][PART[0]::PART[1]]
    with srv.browser([(640, 480)]) as pages:
        pg = pages[0][2]
        for what, state, flags, where, step, path, aim, dead, *words in todo:
            first, where = where if isinstance(where, tuple) and isinstance(where[0], tuple) else (None, where)
            m, x, y, layer, kind = place(where)
            srv.load_state(state)
            poke = [(0xCF00 + int(f, 16), int(v, 16)) for f, v in (kv.split('=') for kv in flags.split(',') if kv)]
            for a, v in poke: d.poke(a, v)
            if first: hp.lift(d, *place(first))
            got = hp.lift(d, m, x, y, layer, kind)
            if hp.busy(d): hp.mash(d)
            hp.end_fight(d, True)
            for a, v in poke: d.poke(a, v)
            d.run(20); d.sync()
            pg.evaluate("__som.set('overlay', null); __som.set('tab', 'map'); __somHint.showMap(true)")
            pg.wait_for_timeout(1500)
            for _ in range(40):
                s = pg.evaluate('__somHint.state()')
                if not s.get('wait') and s.get('regs', 0) >= 0 and s['map'] == d.u16(0xDC): break
                pg.wait_for_timeout(100)
            pg.wait_for_timeout(500)
            s = pg.evaluate('__somHint.state()')
            marks = pg.evaluate('(__som.drawn().mapWays || [])')
            marks = sorted({(int(a[0]) >> 4, int(a[1]) >> 4) for a in marks})
            pg.screenshot(path=os.path.join(OUT, 'hint room %s.png' % what.replace(':', '').replace(',', '')))
            at = s['aim'] and (int(s['aim']['x']) >> 4, int(s['aim']['y']) >> 4)
            line = '%s: on %d at %s, step %s, way %s %s, arrow at %s, "%s %s"' % (what, d.u16(0xDC), [v >> 4 for v in hp.pos(d, hp.lead_k(d))], s['step'], (s['path'] or [])[:5], (s.get('kinds') or [])[:2], at, s.get('words'), s.get('mark') or '')
            if SAY: print(line, '| marks', marks[:14], flush=True); continue
            bad = []
            if got != m or d.u16(0xDC) != m: bad.append('the party is on %d' % d.u16(0xDC))
            if s['step'] != step: bad.append('step %d wanted' % step)
            if (s['path'] or [])[:len(path)] != path: bad.append('the way %s wanted' % path)
            if aim and at not in aim: bad.append('the arrow at one of %s wanted' % aim[:4])
            if words and s.get('words') != words[0]: bad.append('"%s" wanted' % words[0])
            hit = [p for p in dead if p in marks]
            if hit: bad.append('MAP marks %s' % hit)
            n += 1
            print(('FAIL ' if bad else 'ok   ') + line + (': ' + '; '.join(bad) if bad else ''), flush=True)
            if bad: fails.append(what)
    errs = srv.close()
    for e in errs: print('ERROR', e)
    print('%d rooms, %d failed, %d errors' % (n, len(fails), len(errs)))
    sys.exit(1 if fails or errs else 0)


main()
