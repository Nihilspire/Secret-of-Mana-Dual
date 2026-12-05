#!/usr/bin/env python3
"""The page's Dryad card at the save with Dryad, the girl and the sprite, by real taps: two spells each (Mana Magic not
on the ring), Revivifier's targets only the fallen ("No one is down." with nobody down, then the boy at 0 HP)."""
import base64, io, json, os, sys
sys.argv = [sys.argv[0], 'heal']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import castclip as C  # noqa: E402
from PIL import Image  # noqa: E402

OUT = os.path.join(C.CASTDIR, 'checks')
os.makedirs(OUT, exist_ok=True)
r = C.CastRig('dryadcard', state='13_Lofty_Mountain_pt_2_s2')
r.names(); r.heal(mp=True)
r.warm(75); r.set('tab', 'party'); r.warm(20)
fails = []


def shot(name):
    u = r.js("document.getElementById('c').toDataURL()")
    Image.open(io.BytesIO(base64.b64decode(u.split(',', 1)[1]))).save(os.path.join(OUT, name + '.png'))


def card():
    return r.js('__som.cast().card')


for k, want in ((1, ['Revivifier', 'Wall']), (2, ['Sleep Flower', 'Burst'])):
    r.set('sel', {'kind': 'cast', 'k': k}); r.warm(2)
    r.tap_label('spirit Dryad'); r.warm(3)
    c = card()
    got = [s[0] for s in c['spells']] if c else None
    print('hero', k, 'spells', got, flush=True)
    if got != want:
        fails.append('hero %d spells %s, want %s' % (k, got, want))
    shot('dryad_%d' % k)
    r.tap_label('spell 0'); r.warm(3)
    c = card()
    print('   target card', c and c.get('lines'), c and [o for o in c.get('opts', [])], flush=True)
    shot('dryad_%d_target' % k)
    if k == 1:
        hits = [h[4] for h in r.js('__som.hits()')]
        if any(h.startswith('target ') for h in hits):
            fails.append('Revivifier offered a target with no one down: %s' % [h for h in hits if h.startswith('target')])
        r.poke(0xE000 + 0x182, 0, 0); r.warm(40)
        r.set('sel', {'kind': 'cast', 'k': 1}); r.warm(2); r.tap_label('spirit Dryad'); r.warm(3); r.tap_label('spell 0'); r.warm(3)
        hits = [h[4] for h in r.js('__som.hits()') if h[4].startswith('target')]
        print('   the boy down: targets', hits, flush=True)
        shot('dryad_1_target_boy_down')
        if hits != ['target Randi']:
            fails.append('Revivifier with the boy down offers %s' % hits)
    r.set('sel', None); r.warm(2)
print('page errors', r.errors[:3], flush=True)
fails += ['page error %s' % e for e in r.errors]
r.close()
print('failed', len(fails), fails, flush=True)
