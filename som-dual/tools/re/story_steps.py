#!/usr/bin/env python3
"""story_steps.py - the event flags along the story, from the saves in the project folder, and where each step's flags change.

    python3 tools/re/story_steps.py            (needs tools/re/eventflags.py's output and the states of tests/make_states.py)

Two sets of saves (see "Secret of Mana - Game Saves.html" in the project folder):
  - OhNoMelon's 17 battery saves: the 34 test states made from them (`_s1` and `_s3`: make_states.py reaches only those
    slots), put in story order by matching them to the saves' own notes by their gold;
  - Jackie's 21 ZSNES states (som-save-jackieNN/*.zst, not the God Mode copies): WRAM read straight from the file.
Prints:
  1. every story flag that changes, its value at each of OhNoMelon's points;
  2. for each step from one point to the next, the flags that changed and the maps whose events change them
     (eventflags.json). A "where next" line names those maps;
  3. the "where next" line of the page's step table (som-link/page/hints.js) at every point of both sets, beside its note.
     Exits 1 if the step ever goes back along either set.
Writes ~/som-work/re/story_points.json ({set, state, note, map, flags hex}) for the page's own tests.
"""
import glob
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tests'))
from dualdrive import Drive, W  # noqa: E402

MAPS = {}
for m in re.finditer(r'0x([0-9a-fA-F]+):\s*"([^"]*)"',
                     open(os.path.join(HERE, '..', '..', '..', 'som-link', 'page', 'maps.js')).read()):
    MAPS[int(m.group(1), 16)] = m.group(2)

sys.path.insert(0, HERE)
from story_order import ORDER  # noqa: E402  (OhNoMelon's 34 points in story order)
STORY = [0x02, 0x04, 0x0D, 0x0E] + list(range(0x10, 0x62)) + list(range(0x90, 0x98)) + list(range(0xA8, 0xB0)) + \
    list(range(0xE8, 0xEF))

# Jackie's states, titled as on the saves page
JACKIE = ['Potos Village', "Gaia's Navel", 'Haunted Forest', 'Dwarf Village (the Underground Palace quest)',
          'Pandora Ruins', 'Moogle Village (the Wind Palace quest)', 'Matango', 'Todo Village (the Ice Palace quest)',
          'Kakkara (the Fire Palace quest)', 'Southtown', 'Northtown', 'Mandala (the Palace of Darkness quest)',
          'Gold City (the Light Palace quest)', 'To Tasnica', 'Lofty Mountains (prove your courage)', 'To Tree Palace',
          'To Grand Palace', 'To Pure Land', 'To Mana Fortress', 'To Final Battles', 'Ending']

d = Drive(opts={'dual_wide': 'off'})
pts = []
for name, note in ORDER:
    d.load(os.path.join(W, 'states', 'srm', name + '.st'))
    d.run(2)
    pts.append({'set': 'OhNoMelon', 'state': name, 'note': note, 'map': d.u16(0xDC),
                'flags': d.peek(0xCF00, 256).hex()})
d.close()
jpts = []
for i, title in enumerate(JACKIE, 1):
    zs = [z for z in glob.glob(os.path.join(W, 'saves', 'som-save-jackie%02d' % i, '*.zs*')) if 'God' not in z]
    if not zs:
        continue
    b = open(zs[0], 'rb').read()
    if not b.startswith(b'ZSNES Save State File V143'):
        continue
    ram = b[0xC13:0xC13 + 0x20000]                       # ZSNES v143: WRAM at 0xC13
    jpts.append({'set': 'Jackie', 'state': os.path.basename(zs[0]), 'note': '%d %s' % (i, title),
                 'map': ram[0xDC] | ram[0xDD] << 8, 'flags': ram[0xCF00:0xCF00 + 256].hex()})
os.makedirs(os.path.join(W, 're'), exist_ok=True)
json.dump(pts + jpts, open(os.path.join(W, 're', 'story_points.json'), 'w'), indent=0)
F = [bytes.fromhex(p['flags']) for p in pts]

print('flag  ' + ''.join('%-2d' % (i + 1) for i in range(len(pts))))
for f in STORY:
    vals = [x[f] for x in F]
    if len(set(vals)) > 1:
        print('%02X    %s' % (f, ''.join('%X ' % (v & 15) for v in vals)))
for i, p in enumerate(pts):
    print('%2d %s' % (i + 1, p['note']))

ef = os.path.join(W, 're', 'eventflags.json')
if not os.path.exists(ef):
    print('\n(run tools/re/eventflags.py for the maps of each step)')
writes = {int(k, 16): v for k, v in json.load(open(ef))['writes'].items()} if os.path.exists(ef) else None
for i in range(len(pts) - 1 if writes else 0):
    a, b = F[i], F[i + 1]
    print('\n%s  ->  %s' % (pts[i]['note'], pts[i + 1]['note']))
    for f in STORY:
        if a[f] == b[f]:
            continue
        maps = set()
        for ev, kind, v, m, g in writes.get(f, []):
            if (kind == 'set' and v is not None and a[f] < v <= b[f]) or \
               (kind == 'inc' and a[f] < b[f] and (g is None or g[1] <= a[f] <= g[2])):
                maps.add(m)
        print('  %02X %X->%X  %s' % (f, a[f], b[f], '; '.join('%s (%d)' % (MAPS.get(m, '?'), m) for m in sorted(maps)[:6])
                                     or '(no event found: a boss death, tile code, or a value set back)'))

# the step table (page/hints.js) at every point: the first step not done gives the line
hj = open(os.path.join(HERE, '..', '..', '..', 'som-link', 'page', 'hints.js')).read()      # the page's own steps
steps = [(s['n'], int(s['f'], 16), int(s['v'], 16), s['line']) for s in json.loads(re.search(r'/\*JSON\*/(.*?)/\*END\*/', hj, re.S).group(1))]
back = 0
for group in (pts, jpts):
    print('\n%s: the line at each point (%d steps in the table)' % (group[0]['set'] if group else '-', len(steps)))
    last = 0
    for p in group:
        fl = bytes.fromhex(p['flags'])
        cur = next((s for s in steps if (fl[s[1]] & 15) < s[2]), None)
        n = cur[0] if cur else len(steps) + 1
        went_back = n < last
        back += went_back
        last = n
        print('  %-58s | %2s %s%s' % (p['note'][:58], cur[0] if cur else '-', cur[3] if cur else '(no line)',
                                      '   <- WENT BACK' if went_back else ''))
sys.exit(1 if back else 0)
