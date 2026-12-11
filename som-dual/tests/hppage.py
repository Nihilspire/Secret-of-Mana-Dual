#!/usr/bin/env python3
"""ENEMY HP on the Link page (Dual 0.43 / Link 0.31; the user: "If floating HP bars are enabled, have the LINK screen hp
bars hidden for enemies so should be : Once hurt (Default), Always, Link Panel, and Off"). The page asks the Dual's
LinkBridge.enemyHp() at every poll; page_live_server's mock answers window.__enemyHp. At Lofty Mountain (monsters on the
screen), at the Duo's lower screen and the side panel, on PARTY and MAP:
  - LINK PANEL: the fight card drawn, as before;
  - ONCE HURT, ALWAYS (the bars over the monsters on the game screen) and OFF: no fight card, the page drawing on;
  - back to LINK PANEL: the card again;
  - SETTINGS has no MONSTER HP CARDS row (the pause menu's ENEMY HP says it);
  - the game screen's tour's IN A FIGHT step in each mode's words;
  - the Link (no enemyHp): the card, and its MONSTER HP CARDS row, as before.
    python3 tests/hppage.py OUT            (OUT holds game art: keep it under ..\\Renders)
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from page_live_server import Server  # noqa: E402

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
STATE = '13_Lofty_Mountain_pt_2_s3'
fails = []


def ok(c, what):
    print(('ok   ' if c else 'FAIL ') + what, flush=True)
    if not c:
        fails.append(what)


def card_drawn(pg, since):
    """Whether the fight card was drawn after `since` (the page's clock, ms)."""
    return pg.evaluate('__som.drawn().fightAt') > since


def labels(pg):
    return [h[4] if isinstance(h, list) else h.get('label') for h in pg.evaluate('__som.hits()')]


def fight_words(pg):
    steps = pg.evaluate('__som.runTour().steps')
    s = [x for x in steps if x[0] == 'IN A FIGHT']
    return s[0][1] if s else ''


def dual():
    srv = Server(enemy_hp='hurt')
    try:
        with srv.browser([(640, 480), (277, 468)]) as pages:
            srv.load_state(STATE)
            for w, h, pg in pages:
                tag = '%dx%d' % (w, h)
                for tab in ('party', 'map'):
                    pg.evaluate("__som.set('overlay', null); __som.set('tab', '%s')" % tab)
                    for mode in ('link', 'hurt', 'always', 'off', 'link'):
                        pg.evaluate("window.__enemyHp = '%s'" % mode)
                        pg.wait_for_timeout(400)                    # a poll or more: the page has the mode
                        t0 = pg.evaluate('Date.now()')
                        pg.wait_for_timeout(700)
                        info = pg.evaluate('__som.info()')
                        drawn = card_drawn(pg, t0)
                        ok(info['fight'] > 0, '%s %s %s: the page knows the monsters (%d)' % (tag, tab, mode, info['fight']))
                        if mode == 'link':
                            ok(drawn, '%s %s LINK PANEL: the fight card drawn' % (tag, tab))
                        else:
                            ok(not drawn, '%s %s %s: no fight card' % (tag, tab, mode))
                        ok(not info['drawErr'], '%s %s %s: drawn without an error (%s)' % (tag, tab, mode, info['drawErr']))
                        ok(info['field'] and not info['quiet'], '%s %s %s: the page shows the field' % (tag, tab, mode))
                        pg.screenshot(path=os.path.join(OUT, 'dual_%s_%s_%s.png' % (tag, tab, mode)))
                    # the tour's words in each mode
                    if tab == 'party':
                        words = {}
                        for mode in ('link', 'hurt', 'always', 'off'):
                            pg.evaluate("window.__enemyHp = '%s'" % mode)
                            pg.wait_for_timeout(300)
                            words[mode] = fight_words(pg)
                        ok('list the monsters' in words['link'], '%s: the tour says PARTY and MAP list them (LINK PANEL)' % tag)
                        ok('bar over each monster' in words['hurt'] and words['hurt'] == words['always'],
                           '%s: the tour says a bar over each monster (ONCE HURT, ALWAYS)' % tag)
                        ok('set ENEMY HP' in words['off'], '%s: the tour says where to turn them on (OFF)' % tag)
                        pg.evaluate("window.__enemyHp = 'hurt'")
                # SETTINGS: no MONSTER HP CARDS row in the Dual
                pg.evaluate("__som.set('tab', 'party'); __som.set('overlay', 'settings')")
                pg.wait_for_timeout(300)
                ls = labels(pg)
                ok(not any(l and 'MONSTER HP' in l for l in ls), '%s: SETTINGS has no MONSTER HP CARDS row (%s)' % (tag, ls))
                pg.screenshot(path=os.path.join(OUT, 'dual_%s_settings.png' % tag))
                pg.evaluate("__som.set('overlay', null)")
    finally:
        for e in srv.close():
            ok(False, 'dual: page error ' + e)


def link():
    srv = Server(link=True)
    try:
        with srv.browser([(640, 480)]) as pages:
            srv.load_state(STATE)
            w, h, pg = pages[0]
            pg.wait_for_timeout(1500)
            for tab in ('party', 'map'):
                pg.evaluate("__som.set('tab', '%s')" % tab)
                pg.wait_for_timeout(300)
                t0 = pg.evaluate('Date.now()')
                pg.wait_for_timeout(600)
                ok(card_drawn(pg, t0), 'link %s: the fight card drawn (no ENEMY HP)' % tab)
            ok('list the monsters' in fight_words(pg), 'link: the tour\'s IN A FIGHT as before')
            pg.evaluate("__som.set('tab', 'party'); __som.set('overlay', 'settings')")
            pg.wait_for_timeout(300)
            ls = labels(pg)
            ok(any(l and 'MONSTER HP' in l for l in ls), 'link: SETTINGS keeps MONSTER HP CARDS')
            pg.screenshot(path=os.path.join(OUT, 'link_settings.png'))
    finally:
        for e in srv.close():
            ok(False, 'link: page error ' + e)


dual()
link()
print('HPPAGE', 'FAIL: %d' % len(fails) if fails else 'PASS')
sys.exit(1 if fails else 0)
