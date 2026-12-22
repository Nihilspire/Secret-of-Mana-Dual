#!/usr/bin/env python3
"""Signing the end card in the tests (Link 0.34 / Dual 0.52, TAP TO SIGN): the card's field or its button tapped, the field
as large as the screen, strokes by real pointer events. Used by endcard.py, cardsmall.py and endpads.py.

App stands in for the Dual's Java round a page whose mock Native logs its calls in window.__calls ('panel true',
'compact true', 'full true' ...): sync() does what MainActivity does with each (setPanel, setPanelCompact, setPanelFull,
openMenu, stepBack, DualLayout's rectangles), giving the page's window the size it would have and calling the page back
(onPanel, onPadShut). Sizes in device px, dpr the screen's density."""

STROKES = ([(0.1, 0.7), (0.2, 0.3), (0.3, 0.7), (0.4, 0.3)], [(0.5, 0.6), (0.7, 0.4), (0.9, 0.6)], [(0.15, 0.85), (0.85, 0.85)])


def panel_px(W, H):
    """PanelGeom.width: the slide-in panel, 4:3 at the screen's height, at most 3/4 of a wide screen, 7/8 of a tall one."""
    return min(round(H * 4 / 3), W * 3 // 4 if W > H else W * 7 // 8), H


def compact_px(W, H):
    """PanelGeom.compactW/H: the signed card's box."""
    ch = min(round(H * 0.3), round(W / 3 * 3 / 4))
    return round(ch * 4 / 3), ch


def css_rect(pg):
    return pg.evaluate("(function(){var r=document.getElementById('c').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")


def end(pg):
    return pg.evaluate('__som.end()')


def at(pg, x, y):
    """Page px to the window's CSS px."""
    r, e = css_rect(pg), end(pg)
    return r[0] + x * r[2] / e['W'], r[1] + y * r[3] / e['H']


def click_page(pg, x, y, wait=60):
    pg.mouse.click(*at(pg, x, y))
    pg.wait_for_timeout(wait)


def click_button(pg, name, wait=60):
    b = end(pg)['box']['buttons'][name]
    click_page(pg, b[0] + b[2] / 2, b[1] + b[3] / 2, wait)


def strokes(pg, what=STROKES, steps=6):
    """Strokes on the open field, given in shares of its box."""
    p = end(pg)['pad']
    x0, y0, w, h = p['box']
    for st in what:
        pg.mouse.move(*at(pg, x0 + st[0][0] * w, y0 + st[0][1] * h)); pg.mouse.down()
        for q in st[1:]:
            pg.mouse.move(*at(pg, x0 + q[0] * w, y0 + q[1] * h), steps=steps)
        pg.mouse.up()
    pg.wait_for_timeout(60)


def open_pad(pg, app=None):
    """SIGN or SIGN AGAIN (SAVE up: the field itself), and past the wait a double tap is dropped in."""
    b = end(pg)['box']['buttons']
    if 'sign' in b or 'again' in b:
        click_button(pg, 'sign' if 'sign' in b else 'again')
    else:
        s = end(pg)['box']['sig']
        click_page(pg, s[0] + s[2] / 2, s[1] + s[3] / 2)
    if app:
        app.sync()
    pg.wait_for_timeout(320)
    return end(pg)['view'] == 'pad'


def sign(pg, app=None, save=False, what=STROKES):
    """Signed on the open field; SAVE there, or BACK to the card with the ink unsaved."""
    if not open_pad(pg, app):
        return False
    strokes(pg, what)
    click_button(pg, 'save' if save else 'back')
    if app:
        app.sync()
    pg.wait_for_timeout(320)
    return True


class App:
    """MainActivity's side of the panel, the box and the field, in one layout: 'single' (the slide-in panel), 'second' (a
    second display), 'side', 'lr' / 'tb' (SPLIT), each with the window's size; gap: SPLIT's HINGE GAP in dp."""

    def __init__(self, pg, mode, win, dpr, gap=0):
        self.pg, self.mode, self.win, self.dpr, self.gap = pg, mode, win, dpr, gap
        self.open = self.compact = self.full = self.menu = False
        self.log, self.size = [], None
        self.fit()

    def rect(self):
        """DualLayout.computePanes: the Link pane's size in px."""
        W, H = self.win
        if self.mode == 'single':
            return (W, H) if self.full else compact_px(W, H) if self.compact else panel_px(W, H)
        if self.mode == 'second':
            return W, H
        if self.full and (self.mode == 'side' or not self.gap):
            return W, H
        if self.mode == 'side':
            return W - min(round(H * 1.36), W * 2 // 3), H
        g = round(self.gap * self.dpr)
        return ((W - g) // 2, H) if self.mode == 'lr' else (W, (H - g) // 2)

    def fit(self):
        s = self.rect()
        if s != self.size:
            self.size = s
            self.pg.set_viewport_size({'width': max(1, round(s[0] / self.dpr)), 'height': max(1, round(s[1] / self.dpr))})
            self.pg.wait_for_timeout(60)

    def visible(self):
        return self.open if self.mode == 'single' else True

    def set_panel(self, on):
        if self.mode != 'single' or (on and (self.menu or self.full)):
            return
        if not on and (self.compact or self.full):
            self.compact = self.full = False
        if self.open != on:
            self.open = on
            self.pg.evaluate('window.onPanel&&onPanel(%s)' % ('true' if on else 'false'))

    def drop_full(self):
        if self.full:
            self.full = False
            self.pg.evaluate('window.onPadShut&&onPadShut()')

    def sync(self):
        """Every call the page made since, done in turn as the UI thread would. Returns them."""
        new = self.pg.evaluate('window.__calls.splice(0)')
        for c in new:
            what, on = c.split(' ')
            on = on == 'true'
            if what == 'panel':
                self.set_panel(on)
            elif what == 'compact':
                if self.compact != on:
                    self.compact, self.full = on and self.mode == 'single', False
            elif what == 'full':
                if on and (self.menu or not self.visible()):
                    self.pg.evaluate('window.onPadShut&&onPadShut()')
                else:
                    self.full = on
        self.log += new
        self.fit()
        return new

    def step_back(self):
        """MainActivity.stepBack: Back or MENU. Returns the step it took."""
        if self.full:
            self.drop_full(); r = 'fold'
        elif self.open:
            self.set_panel(False); r = 'shut'
        else:
            self.open_menu(); r = 'menu'
        self.sync()
        return r

    def open_menu(self):
        self.set_panel(False); self.drop_full(); self.menu = True
        self.sync()
