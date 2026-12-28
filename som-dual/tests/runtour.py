#!/usr/bin/env python3
"""The game screen's tour (Link 0.24 / Dual 0.31), which shows what opens at a tap there: the hint, the AI grid, the stats,
the shop card, the items. On the Dual's driver through
page_live_server (the page as the Dual runs it, and as the Link), at the Duo's lower screen (640 x 480), its side panel
(277 x 468) and 256 x 224 (768 x 672), at three saves:
  - it comes up by itself, from its first step, once the field is calm (no fight card), on a page that hasn't seen it;
  - every step: its tab shown; the card inside the screen and clear of the gold frame by 3; the frame inside the screen;
    each line inside the card; only the font's letters; SKIP or BACK and NEXT or DONE at least 48 x 24; a step that
    frames something frames it (its own part, or its tab where the card can't sit clear of the part: noted);
  - a real tap on the framed part does nothing under the tour: no stats or AI card, no way's name, no hint, the step and
    the tab as they were;
  - NEXT through to DONE, BACK from the last; DONE marks it seen and puts the player's tab back; a reload: no tour;
    TOUR in SETTINGS shows it from its first step; SKIP and Escape end it;
  - the fight card's window see-through (kit.js THEMES foe and boss, alpha under 0.9);
  - no page errors, and frame() never painted one.
OUT/words.txt has every step's words; OUT gets a picture of every step (the game's art: keep OUT under ..\\Renders).
    python3 tests/runtour.py OUT [--only dual|link]
"""
import json, os, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from page_live_server import Server  # noqa: E402

a = sys.argv[1:]
ONLY = a[a.index('--only') + 1] if '--only' in a else None
OUT = [x for i, x in enumerate(a) if not x.startswith('--') and (i == 0 or a[i - 1] != '--only')]
OUT = OUT[0] if OUT else os.path.join(HERE, '..', '..', 'Renders', 'checks-0.31', 'runtour')
os.makedirs(OUT, exist_ok=True)
OPTS = {'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on'}
STATES = ['7_The_Upper_Land_s3', '1_Potos_s1', '13_Lofty_Mountain_pt_2_s3']
SIZES = [(640, 480), (277, 468), (768, 672)]
CHARSET = re.compile(r"^[A-Za-z0-9 .,/':%!&?-]*$")
TAPS = ('name', 'band', 'lives', 'hero', 'ai', 'bag', 'orbs', 'ff', 'gear')     # framed parts a tap would act on
fails, notes, words = [], [], {}


def fail(m):
    fails.append(m)
    print('FAIL', m, flush=True)


def ok(m):
    print('ok  ', m, flush=True)


def inside(r, W, H):
    return r[0] >= 0 and r[1] >= 0 and r[0] + r[2] <= W and r[1] + r[3] <= H


def apart(p, q, pad):
    return p[0] + p[2] <= q[0] - pad or q[0] + q[2] <= p[0] - pad or p[1] + p[3] <= q[1] - pad or q[1] + q[3] <= p[1] - pad


class P:
    def __init__(self, pg):
        self.pg = pg

    def js(self, s):
        return self.pg.evaluate(s)

    def t(self):
        return self.js('__som.runTour()')

    def wait(self, ms=140):
        self.pg.wait_for_timeout(ms)

    def tap(self, x, y):
        r = self.js("(function () { var r = document.getElementById('c').getBoundingClientRect(), i = __som.info(); return [r.left, r.top, r.width, r.height, i.W, i.H]; })()")
        self.pg.mouse.click(r[0] + x * r[2] / r[4], r[1] + y * r[3] / r[5])
        self.wait()

    def hit(self, label):
        for h in self.js('__som.hits()'):
            if h[4] == label:
                return h[:4]
        return None

    def press(self, label):
        b = self.hit(label)
        if not b:
            return False
        self.tap(b[0] + b[2] / 2, b[1] + b[3] / 2)
        return True


def walk(p, tag):
    """Every step from the first by NEXT, each checked; then BACK from the last and NEXT again. Returns the steps."""
    t = p.t()
    if not t['card'] or t['at'] != 0:
        fail('%s: the tour isn\'t at its first step (%s)' % (tag, t['at']))
        return []
    steps, W, H = t['steps'], t['W'], t['H']
    for i, st in enumerate(steps):
        p.wait(120)
        t = p.t()
        for _ in range(28):                     # with other tests running the page can be some frames behind the tap: 3 s at most
            if t['card'] and t['card']['step'] == i: break
            p.wait(100)
            t = p.t()
        c = t['card']
        if not c or c['step'] != i:
            fail('%s: step %d not shown (%s)' % (tag, i + 1, c and c['step']))
            return steps
        title, want, r = c['title'], st[3], c['r']
        s = '%s step %d %s' % (tag, i + 1, title)
        p.pg.screenshot(path=os.path.join(OUT, '%s_%02d.png' % (tag.replace(' ', '_'), i + 1)))
        if st[2] and t['tab'] != st[2]:
            fail('%s: the tab is %s, not %s' % (s, t['tab'], st[2]))
        if not inside(c['card'], W, H):
            fail('%s: the card %s is off the %dx%d screen' % (s, c['card'], W, H))
        if want and not r:
            fail('%s: frames nothing (wants %s)' % (s, want))
        if r:
            if not inside([r[0] - 3, r[1] - 3, r[2] + 6, r[3] + 6], W, H):
                fail('%s: the frame %s is off the screen' % (s, r))
            if not apart(c['card'], r, 3):
                fail('%s: the card %s covers the framed part %s' % (s, c['card'], r))
            if c.get('fb'):
                notes.append('%s: framed %s (no room clear of %s)' % (s, st[4], want))
        for ln in c['lines']:
            w = p.js('__som.tw(%s)' % json.dumps(ln))
            if w > c['card'][2] - 20:
                fail('%s: the line "%s" is %d px, the card has %d' % (s, ln, w, c['card'][2] - 20))
        for x in (title, c['text']):
            if not CHARSET.match(x):
                fail('%s: a letter the font hasn\'t: %r' % (s, x))
        for lab in ('BACK' if i else 'SKIP', 'DONE' if i == len(steps) - 1 else 'NEXT'):
            b = p.hit(lab)
            if not b:
                fail('%s: no %s' % (s, lab))
            elif b[3] < 24 or b[2] < 48:
                fail('%s: %s is %dx%d' % (s, lab, b[2], b[3]))
        # a real tap on the framed part: nothing under the tour answers
        if r and want in TAPS + tuple('tab:' + k for k in ('map', 'party', 'gear', 'skill')):
            before = p.js("[__som.runTour().tab, __som.info().tab, __somHint.state().overlay, __som.stats().sel, __som.exits() && __som.exits().open]")
            p.tap(r[0] + r[2] / 2, r[1] + r[3] / 2)
            t2 = p.t()
            after = p.js("[__som.runTour().tab, __som.info().tab, __somHint.state().overlay, __som.stats().sel, __som.exits() && __som.exits().open]")
            if not t2['card'] or t2['at'] != i:
                fail('%s: a tap on the framed part changed the step (to %s)' % (s, t2['at']))
            if after != before:
                fail('%s: a tap on the framed part reached it (%s -> %s)' % (s, before, after))
        if i < len(steps) - 1 and not p.press('NEXT'):
            fail('%s: NEXT not tapped' % s)
    if len(steps) > 1:
        p.press('BACK')
        if p.t()['at'] != len(steps) - 2:
            fail('%s: BACK from the last step went to %s' % (tag, p.t()['at']))
        p.press('NEXT')
    return steps


def run(link):
    mode = 'link' if link else 'dual'
    print('--- the %s' % ('Link' if link else 'Dual'), flush=True)
    srv = Server(link=link, opts=OPTS, tour=True)
    with srv.browser(SIZES) as pages:
        auto = {}
        for si, st in enumerate(STATES):
            srv.load_state(st)
            time.sleep(2.0)
            for w, h, pg in pages:
                p = P(pg)
                tag = '%s %s %dx%d' % (mode, st, w, h)
                p.wait(300)
                t = p.t()
                info = p.js('__som.info()')
                # by itself: on the first calm field, once
                if (w, h) not in auto:
                    if t['card']:
                        auto[(w, h)] = st
                        ok('%s: the tour came up by itself (fight card %d)' % (tag, info['fight']))
                        if info['fight']:
                            notes.append('%s: up by itself with %d monsters on the card (they came after it began?)' % (tag, info['fight']))
                    elif info['fight']:
                        ok('%s: no tour while the fight card is up (%d)' % (tag, info['fight']))
                    elif si:
                        fail('%s: the tour didn\'t come up by itself (calm %s, full %s, field %s)' % (tag, t['calm'], t['full'], info['field']))
                if not t['card']:
                    p.js("__som.set('tab', 'party'); __som.runTourGo(0)")
                    p.wait(200)
                from_tab = p.t()['from']
                steps = walk(p, tag)
                if not steps:
                    continue
                words[json.dumps([s[:2] for s in steps])] = (tag, steps)
                names = [s[0] for s in steps]
                for need in ('STORY HINT', 'STATS', 'ITEMS', 'IN A SHOP', 'FOUND', 'SETTINGS'):
                    if need not in names and (need != 'ITEMS' or p.t()['bag']):
                        fail('%s: no %s step' % (tag, need))
                # ITEMS only where GEAR draws the bag (none on a 256-wide pane: the Thor's lower screen)
                if ('ITEMS' in names) != p.t()['bag']:
                    fail('%s: an ITEMS step %s, GEAR\'s bag %s' % (tag, 'ITEMS' in names, p.t()['bag']))
                elif 'ITEMS' not in names:
                    notes.append('%s: no ITEMS step (GEAR has no room for the bag here)' % tag)
                if p.js('__som.info().fight') == 0 and info['field'] and 'AI' not in names:
                    notes.append('%s: no AI step (no ally\'s grid read)' % tag)
                p.press('DONE')
                t = p.t()
                if t['card'] or not p.js('__som.runTourSeen()'):
                    fail('%s: DONE didn\'t end the tour or mark it seen' % tag)
                if t['tab'] != from_tab:
                    fail('%s: the tab after DONE is %s, the player had %s' % (tag, t['tab'], from_tab))
                # TOUR in SETTINGS, then SKIP; then Escape
                p.js("__som.set('overlay', 'settings')"); p.wait()
                if not p.press('TOUR'):
                    fail('%s: no TOUR in SETTINGS' % tag)
                p.wait(200)
                t = p.t()
                if not t['card'] or t['at'] != 0:
                    fail('%s: TOUR in SETTINGS didn\'t show the tour from its first step (%s)' % (tag, t['at']))
                p.press('SKIP')
                if p.t()['card']:
                    fail('%s: SKIP didn\'t end the tour' % tag)
                p.js('__som.runTourGo(3)'); p.wait(200)
                pg.keyboard.press('Escape'); p.wait()
                if p.t()['card']:
                    fail('%s: Escape didn\'t end the tour' % tag)
                # the fight card, see-through, where there is one (pictures to look at)
                if p.js('__som.info().fight'):
                    for tb in ('map', 'party'):
                        p.js("__som.set('tab', '%s')" % tb); p.wait(600)
                        pg.screenshot(path=os.path.join(OUT, ('%s_fight_%s.png' % (tag, tb)).replace(' ', '_')))
                e = p.js('__som.info().drawErr')
                if e:
                    fail('%s: the page painted an error: %s' % (tag, e))
                    p.js('__som.clearErr()')
                # not up by itself yet (a fight kept it back): walking it by hand marked it seen, so forget that for the
                # next save to show it coming up by itself
                if (w, h) not in auto:
                    p.js('__som.runTourReset()')
        fills = pages[0][2].evaluate("[SOM.themeFill('foe'), SOM.themeFill('boss')]")
        alphas = [float(c.rsplit(',', 1)[1].rstrip(')')) for pair in fills for c in pair]
        if max(alphas) >= 0.9:
            fail('the %s: the fight card\'s fill isn\'t see-through: %s' % (mode, fills))
        else:
            ok('the %s: the fight card\'s fill see-through (alpha %.2f-%.2f)' % (mode, min(alphas), max(alphas)))
        errs = list(srv.errors)
    srv.close()
    if errs:
        fail('the %s: page errors %s' % (mode, errs[:3]))


def reload_check(link):
    """A page whose prefs say the tour is done, in the calm field: no tour."""
    mode = 'link' if link else 'dual'
    srv = Server(link=link, opts=OPTS)          # MOCK marks it seen, as a player's kept prefs would
    with srv.browser([(640, 480)]) as pages:
        srv.load_state('1_Potos_s1')
        time.sleep(2.0)
        pg = pages[0][2]
        pg.wait_for_timeout(400)
        t = pg.evaluate('__som.runTour()')
        if t['card']:
            fail('the %s: the tour came up with runTourDone set' % mode)
        else:
            ok('the %s: no tour once seen (calm %s, full %s)' % (mode, t['calm'], t['full']))
    srv.close()


for link in ((False,) if ONLY == 'dual' else (True,) if ONLY == 'link' else (False, True)):
    run(link)
    reload_check(link)
with open(os.path.join(OUT, 'words.txt'), 'w') as f:
    for key, (tag, steps) in words.items():
        f.write('== %s\n' % tag)
        for i, s in enumerate(steps):
            f.write('%d %s%s: %s\n' % (i + 1, s[0], ' [%s]' % s[2] if s[2] else '', s[1]))
        f.write('\n')
for n in notes:
    print('note', n)
print('%d step lists written to %s' % (len(words), os.path.join(OUT, 'words.txt')))
print('RUNTOUR', 'FAIL: %d' % len(fails) if fails else 'PASS')
sys.exit(1 if fails else 0)
