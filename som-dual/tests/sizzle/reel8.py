#!/usr/bin/env python3
"""reel8.py - the eighth sizzle reel (Dual 0.37): GIFs of softcore RetroAchievements (0.33, 0.34), which reel 7 left out.
The user: "There's no sizzle of achivements in DUAL", then "You film using fake achievements based on the real ones, like
what we did for Wario and PoR sizzle. The RA webpage is in your folder for the icons and text", and "Gif only".
    python3 tests/sizzle/reel8.py KEY [KEY ...]      (from som-dual; KEY a key of CLIPS, or all; or probe)

As Wario Land 2 Dual's reel of Dec 4 made its RA GIFs:
  - RA's real set for this ROM (game 400, the core set of 85) is read from the page the user saved in the project folder,
    `Secret of Mana (SNES_Super Famicom) · RetroAchievements.html`: only its game part (props.game: the set's titles,
    descriptions, points, kinds, unlock rates, badges, the game's icon), never its account or player parts.
  - Badges from that page's folder: it has RA's colour picture for two of the 85 (the first two) and RA's grey "_lock"
    picture for the rest, with the game's icon in colour. The app greys a locked badge itself (grayscale, brightness
    0.55), so the grey ones are lifted to full range first (RA's are darkened, their brightest about 200), standing in
    for the colour pictures the app would be given. Nothing was fetched and no account was used.
  - Made up: which achievements are unlocked, when, and the unlock shown. Nothing is sent anywhere.
  - The cards over the game are GameView.drawCard's (0.34) drawn here in Python, as reel2.py draws GameView's MISS and
    OSD: the game's letters from the ROM (RomGfx.text), 248 game pixels wide at most at the picture's top, the badge 32
    game pixels at the left, a heading in lavender (one line), the title in gold (two), the description in white (four),
    4.5 s each; their words as Ra.event and Ra.loadDone give them, through Ra.plain and GameView.wrapCols. The ACHIEVEMENTS
    page is the app's own menu.js, given the list as Ra.achievementsJson gives it (Host.raList) and the badges over
    HTTP at /ra-test/ (the test route menu.js takes on a page served over http:).
The rig is reel7.py's Rig7 (0.37's strings, the GIF under 9.5 MB for Discord).
Everything filmed is game art: it stays on this PC (..\\..\\..\\Renders)."""
import base64, io, json, os, re, sys, time, unicodedata, urllib.parse
from datetime import datetime, timedelta

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rig as R  # noqa: E402
import reel5 as R5  # noqa: E402
import reel7 as R7  # noqa: E402   (0.37's strings and Rig7; sets R.WORK and R5's OUT, set again below)
from rig import W  # noqa: E402
from clips import ev, Fighter  # noqa: E402
from reel2 import text_on, jround  # noqa: E402
from reel7 import Rig7  # noqa: E402

OUT8 = os.path.join(R.PROJ, 'Renders', 'Sizzle reel 8 GIFs 2026-12-05')
SHEETS8 = os.path.join(R.PROJ, 'Renders', 'sizzle-8 sheets')
R.WORK = os.path.join(W, 'sizzle8')
R5.OUT5, R5.SHEETS5 = OUT8, SHEETS8
R.CLOCK0 = datetime(2026, 12, 5, 14, 20, 0)        # the pages' clock: the unlocks' dates are read against it
PAGE = os.path.join(R.PROJ, 'Secret of Mana (SNES_Super Famicom) · RetroAchievements.html')
FILES = PAGE[:-5] + '_files'
BADGES = os.path.join(R.WORK, 'ra-badges')

# Host.raList (Ra.achievementsJson, 0.33) for the ACHIEVEMENTS page; Host.raOn / raLogin / raLogout do nothing here
R.HOST = R.HOST.replace("crashSeen: function(){},",
                        "crashSeen: function(){}, raList: function(){ return get('/ralist'); }, raOn: function(){}, "
                        "raLogin: function(){}, raLogout: function(){},")
assert 'raList' in R.HOST

LAVENDER = np.array([0xC8, 0xC8, 0xE0], np.uint16)  # RomGfx.lavender, gold, white
GOLD = np.array([0xF8, 0xD0, 0x48], np.uint16)
WHITE = np.array([0xF8, 0xF8, 0xF8], np.uint16)
CARD_FILMS = 135                                     # GameView.CARD_MS, 4.5 s
TYPES = {'missable': 1, 'progression': 2, 'win_condition': 3}   # Ra.T_*; none = 0 (standard)


# ------------------------------------------------------------------ RA's set, from the saved page
def raset():
    """The game's title, its icon's file name and the core set's achievements in RA's display order, from the saved
    page's game part (props.game) only."""
    src = open(PAGE, encoding='utf-8', errors='replace').read()
    page = json.loads(re.search(r'<script[^>]*data-page="app"[^>]*>(.*?)</script>', src, re.S).group(1))
    g = page['props']['game']
    core = [s for s in g['gameAchievementSets'] if s.get('type') == 'core'][0]['achievementSet']
    achs = sorted(core['achievements'], key=lambda a: a.get('orderColumn', 0))
    return g['title'], os.path.basename(g['badgeUrl']), achs


def badges(icon, achs):
    """The pictures the menu and the cards are given, in BADGES: RA's colour badge where the page's folder has it, else
    its grey one lifted to full range (see the top); the game's icon as i_<name>. Returns the ids with a colour badge."""
    os.makedirs(BADGES, exist_ok=True)
    have = set(os.listdir(FILES))
    colour = set()
    for a in achs:
        name = os.path.basename(a['badgeUnlockedUrl'])
        if name in have:
            Image.open(os.path.join(FILES, name)).convert('RGB').save(os.path.join(BADGES, name))
            colour.add(a['id'])
        elif name[:-4] + '_lock.png' in have:
            g = np.asarray(Image.open(os.path.join(FILES, name[:-4] + '_lock.png')).convert('RGB')).astype(np.float32)
            hi = max(1.0, float(np.percentile(g, 99.5)))
            Image.fromarray(np.clip(g * 255.0 / hi, 0, 255).astype(np.uint8)).save(os.path.join(BADGES, name))
    Image.open(os.path.join(FILES, icon)).convert('RGB').save(os.path.join(BADGES, 'i_' + icon))
    return colour


def plain(s):
    """Ra.plain: RetroAchievements' text in the game's letters."""
    t = unicodedata.normalize('NFD', s or '')
    o = []
    for i, c in enumerate(t):
        if unicodedata.category(c) == 'Mn':
            continue
        if 'a' <= c <= 'z' or 'A' <= c <= 'Z' or '0' <= c <= '9' or c in ".,/':-%!&?\" ":
            o.append(c)
            continue
        if c in '‘’`´':
            o.append("'")
        elif c in '“”':
            o.append('"')
        elif c in '–—−_=':
            o.append('-')
        elif c == ';':
            o.append(',')
        elif c in '([{':
            o.append('- ')
        elif c == '…':
            o.append('...')
        elif c == '+':
            if 0 < i < len(t) - 1 and t[i - 1].isalnum() and t[i + 1].isalnum():
                o.append(' & ')
        elif c in '\t\n\r ':
            o.append(' ')
    return re.sub(' +', ' ', ''.join(o)).replace(' ,', ',').replace(' .', '.').strip()


def wrap_cols(s, n, mx):
    """GameView.wrapCols: words to lines of at most n letters (a longer word cut), at most mx lines, the last ending
    "..." where cut."""
    out, line = [], ''
    for w in s.strip().split(' '):
        if not w:
            continue
        while len(w) > n:
            if line:
                out.append(line)
                line = ''
            out.append(w[:n])
            w = w[n:]
        t = w if not line else line + ' ' + w
        if len(t) <= n:
            line = t
            continue
        out.append(line)
        line = w
    if line:
        out.append(line)
    if len(out) > mx:
        cut = out[:mx]
        last = cut[mx - 1]
        if len(last) + 3 > n:
            last = last[:max(0, n - 3)].strip()
        cut[mx - 1] = last + '...'
        return cut
    return out


def ra_list(title, icon, achs, unlocked):
    """Host.raList as Ra.achievementsJson gives it for a made-up player: unlocked = {id: (unix time, recent)}. The
    buckets in rc_client's order for a player (recently unlocked, locked, unlocked), each in RA's display order."""
    rows = []
    for a in achs:
        t, recent = unlocked.get(a['id'], (0, False))
        rows.append({'b': (5 if recent else 2) if t else 1, 'id': a['id'], 'pts': a['points'], 'title': plain(a['title']),
                     'desc': plain(a['description']), 'prog': '', 'pct': 0.0, 'time': t,
                     'type': TYPES.get(a.get('type') or '', 0), 'rarity': round(100.0 * (a.get('unlockPercentage') or 0), 2),
                     'badge': '/ra-test/' + os.path.basename(a['badgeUnlockedUrl'])})
    order = {5: 0, 1: 1, 2: 2}
    rows.sort(key=lambda r: order[r['b']])
    return {'title': plain(title), 'icon': '/ra-test/i_' + icon, 'unlocked': len(unlocked), 'total': len(achs),
            'points': sum(a['points'] for a in achs if a['id'] in unlocked), 'pointsTotal': sum(a['points'] for a in achs),
            'unsupported': 0, 'list': rows}


# ------------------------------------------------------------------ the rig
class Rig8(Rig7):
    PATHS = Rig7.PATHS + ('/ralist',)

    def __init__(self, name, state=None, ra=None, **kw):
        self.ra = ra                                 # Host.raList's answer (a dict), or None
        self.ra_info = None                          # Host.info's "ra" (MainActivity.raJson)
        self.cards, self.card, self.card_until, self.card_frames = [], None, -1, 0
        self._dst = None
        super().__init__(name, state=state, **kw)

    def _serve(self):
        """The rig's server, and /ra-test/NAME.png from BADGES (the route menu.js takes for its pictures over http:)."""
        super()._serve()
        H = self.http.RequestHandlerClass
        old = H.translate_path

        def translate_path(h, path):
            p = urllib.parse.unquote(urllib.parse.urlparse(path).path)
            if p.startswith('/ra-test/'):
                return os.path.join(BADGES, os.path.basename(p))
            return old(h, path)
        H.translate_path = translate_path

    def _answer(self, p, q):
        if p == '/ralist':
            return json.dumps(self.ra) if self.ra else 'null'
        r = super()._answer(p, q)
        if p == '/menuinfo' and self.ra_info:
            j = json.loads(r)
            j['ra'] = self.ra_info
            r = json.dumps(j)
        return r

    # -------------------------------------------------------------- GameView's cards
    def show_card(self, head, title, desc, image):
        """GameView.showCard: queued, at most 8."""
        if len(self.cards) < 8:
            self.cards.append((plain(head), plain(title), plain(desc), image))
            self.events.append('card queued "%s" / "%s" at film %d' % (head, title, self.film))

    def _canvas(self, pg):
        """The menu's picture with its RA pictures: menu.js draws the badges on their own canvas (#pics, at the screen's
        full resolution) over the menu's 224-high one; the base rig takes only the latter."""
        c = super()._canvas(pg)
        if pg is not self.menu:
            return c
        u = pg.evaluate("(function(){ var p = document.getElementById('pics'); return p && p.width ? p.toDataURL() : ''; })()")
        if not u:
            return c
        p = Image.open(io.BytesIO(base64.b64decode(u.split(',', 1)[1]))).convert('RGBA')
        if not p.getbbox():
            return c
        if not getattr(self, '_pics_seen', False):
            self._pics_seen = True
            self.events.append('ach pictures drawn: menu canvas %dx%d, #pics %dx%d, at film %d' % (c.shape[1], c.shape[0], p.size[0], p.size[1], self.film))
        base = Image.fromarray(c).resize(p.size, Image.NEAREST).convert('RGBA')
        return np.asarray(Image.alpha_composite(base, p).convert('RGB'))

    def _game_into(self, pane, ox, oy, Wp, Hp):
        d = super()._game_into(pane, ox, oy, Wp, Hp)
        self._dst = (ox + d[0], oy + d[1], ox + d[2], oy + d[3])
        return d

    def _osd(self, top, ox, Wp, dst_top):
        super()._osd(top, ox, Wp, dst_top)
        self._card(top)

    def _card(self, top):
        """GameView.drawCard, after the OSD."""
        if self.card is None or self.film >= self.card_until:
            self.card = self.cards.pop(0) if self.cards else None
            if self.card is None:
                return
            self.card_until = self.film + CARD_FILMS
            self.events.append('card up "%s" at film %d' % (self.card[1], self.film))
        if self._dst is None:
            return
        self.card_frames += 1
        draw_card(top, self._dst, self.card)

    def end(self):
        got = super().end()
        print('    card frames %d' % self.card_frames, flush=True)
        for e in self.events:
            if e.startswith(('card ', 'menu ', 'boss', 'ach')):
                print('   ', e, flush=True)
        return got


def draw_card(top, dst, card):
    """GameView.drawCard for one card on the top screen's picture dst = (left, top, right, bottom)."""
    head_s, title_s, desc_s, image = card
    l, t, r_, b = dst
    px = (b - t) / 224.0
    w = min((r_ - l) - 16 * px, 248 * px)
    pad = 8 * px
    img = None
    if image:
        try:
            img = Image.open(image).convert('RGB')
        except OSError:
            img = None
    im = 32 * px if img is not None else 0
    gap = 7 * px if img is not None else 0
    cols = max(8, int((w - 2 * pad - im - gap) / (8 * px)))
    head, title, desc = wrap_cols(head_s, cols, 1), wrap_cols(title_s, cols, 2), wrap_cols(desc_s, cols, 4)
    th = (len(head) + len(title) + len(desc)) * 13 * px - px
    h = 2 * pad + max(th, im)
    left, tp = (l + r_) / 2.0 - w / 2.0, t + 8 * px
    x0, y0, x1, y1 = jround(left), jround(tp), jround(left + w), jround(tp + h)
    a = 0xE8 / 255.0                                  # fill 0xE8101018
    reg = top[y0:y1, x0:x1].astype(np.float32)
    top[y0:y1, x0:x1] = (reg * (1 - a) + np.array([0x10, 0x10, 0x18], np.float32) * a + 0.5).astype(np.uint8)
    e = max(1, jround(px))                            # the gold edge, max(1, px) wide, inside the fill's bounds
    for ys, xs in ((slice(y0, y0 + e), slice(x0, x1)), (slice(y1 - e, y1), slice(x0, x1)),
                   (slice(y0, y1), slice(x0, x0 + e)), (slice(y0, y1), slice(x1 - e, x1))):
        top[ys, xs] = GOLD.astype(np.uint8)
    if img is not None:                               # the picture filtered (bilinear) into its square
        ix0, iy0, ix1, iy1 = jround(left + pad), jround(tp + pad), jround(left + pad + im), jround(tp + pad + im)
        top[iy0:iy1, ix0:ix1] = np.asarray(img.resize((ix1 - ix0, iy1 - iy0), Image.BILINEAR))
    x, y = left + pad + im + gap, tp + pad
    for s, c in [(s, LAVENDER) for s in head] + [(s, GOLD) for s in title] + [(s, WHITE) for s in desc]:
        text_on(top, s, x, y, px, c)
        y += 13 * px


# ------------------------------------------------------------------ helpers
film = R7.film


def ra_info(game, unlocked, total):
    """MainActivity.raJson for a player logged in with the set loaded."""
    return {'on': True, 'user': '', 'points': '', 'saved': '', 'state': 'in', 'err': '', 'game': plain(game),
            'unlocked': str(unlocked), 'total': str(total), 'loading': False, 'noSet': False, 'gameErr': ''}


def set_card(r, title, icon, unlocked, total):
    """Ra.loadDone's card: the set loaded."""
    r.show_card('RETROACHIEVEMENTS: SOFTCORE', title, '%d of %d achievements unlocked.' % (unlocked, total),
                os.path.join(BADGES, 'i_' + icon))


def unlock_card(r, a):
    """Ra.event's EV_TRIGGERED card."""
    p = a['points']
    r.show_card('ACHIEVEMENT UNLOCKED: %d %s' % (p, 'POINT' if p == 1 else 'POINTS'), a['title'], a['description'],
                os.path.join(BADGES, os.path.basename(a['badgeUnlockedUrl'])))


def by_title(achs, t):
    return [a for a in achs if a['title'] == t][0]


# ================================================================== the clips
CLIPS = {}


def clip(key, name):
    def deco(fn):
        CLIPS[key] = (name, fn)
        return fn
    return deco


def foes_log(r):
    g = r.game()
    return 'map %03x ev %02x ctl %02x lead %d at %d,%d hp %d; foes %s' % (
        g['map'], g['ev'], g['ctl'], g['lead'], g['chars'][0]['x'], g['chars'][0]['y'], g['chars'][0]['hp'],
        [(f['k'], hex(f['sp']), f['hp'], f['max'], f['x'], f['y'], f['sx'], f['sy']) for f in g['foes']])


class BossFighter(Fighter):
    """Fighter on one monster kind that never gives up on it (a boss loses no HP while it's out of reach)."""

    def __init__(self, r, sp, **kw):
        kw.setdefault('reach', (40, 34))
        kw.setdefault('swing', 16)
        kw.setdefault('near', 400)
        super().__init__(r, target=lambda f: f['sp'] == sp, **kw)

    def __call__(self, i):
        self.skip.clear()
        self.aim = None
        return super().__call__(i)


VOICES, HERO = 'Voices in My Head', 'Born to Be a Hero'   # the two the page's folder has colour badges for
MANTIS, MANTIS_HP = 0x57, 12                               # the Mantis Ant's kind; its HP poked before 01: one swing (15-19)


def setup():
    title, icon, achs = raset()
    colour = badges(icon, achs)
    for t in (VOICES, HERO):
        assert by_title(achs, t)['id'] in colour, t
    return title, icon, achs


def unlocks(achs, hero=True):
    """The made-up player's unlocks: the sword (Dec 2), and the Mantis Ant a few minutes before the clock (recent)."""
    u = {by_title(achs, VOICES)['id']: (int(datetime(2026, 12, 2, 21, 14).timestamp()), False)}
    if hero:
        u[by_title(achs, HERO)['id']] = (int(R.CLOCK0.timestamp()) - 240, True)
    return u


def ach_log(r, what):
    a = r.menu_cmd('(function(){ var a = __menu.ach(); return { page: __menu.page(), sel: a.sel, top: a.top, pics: a.pics.length, '
                   'shown: a.pics.filter(function (p) { return p.shown; }).length }; })()') or {}
    r.events.append('ach %s: page %s sel %s top %s pictures %s/%s at film %d' % (
        what, a.get('page'), a.get('sel'), a.get('top'), a.get('shown'), a.get('pics'), r.film))


@clip('unlock', '01 RetroAchievements - the set loads, then an unlock')
def c_unlock():
    """The launcher with a game saved in the pit under Potos (the opening's op_pit_10-6, the Mantis Ant's room). A on
    CONTINUE: the game goes on, and 0.8 s later RA's set card (Ra.loadDone: the game's icon, "1 of 85 achievements
    unlocked."). The boy fights the Mantis Ant (its HP set low before the clip: the end of the fight, its bar near empty
    on the Link screen's fight card); one swing finishes it, and as its scene starts, the unlock card for "Born to Be a
    Hero" (2 points, its badge)."""
    name = CLIPS['unlock'][0]
    title, icon, achs = setup()
    hero_a = by_title(achs, HERO)
    r = Rig8(name, state='op_pit_10-6', prefs={'tab': 'map'}, menu=True, started=False,
             ra=ra_list(title, icon, achs, unlocks(achs, hero=False)))
    r.ra_info = ra_info(title, 1, len(achs))
    r.names()
    r.want_menu()
    r.warm(20)
    boss = [f for f in r.game()['foes'] if f['sp'] == MANTIS]
    if not boss:                                      # its record not up yet: a few more game frames before the launcher
        r.run(60)
        boss = [f for f in r.game()['foes'] if f['sp'] == MANTIS]
    boss = boss[0]
    r.poke(0xE000 + 0x200 * boss['k'] + 0x182, MANTIS_HP, 0)
    r.events.append('boss k %d HP %d/%d set to %d' % (boss['k'], boss['hp'], boss['max'], MANTIS_HP))
    st = {'start': None, 'dead': None, 'card': False}

    def started(r):
        st['start'] = r.film
        r.events.append('menu CONTINUE at film %d' % r.film)
        r.at(r.film + 24, lambda r: set_card(r, title, icon, 1, len(achs)))
    r.on_start = started
    bot = BossFighter(r, MANTIS, walk=('U',), every=30, heal=False)
    seconds = float(os.environ.get('UNLOCK_SECONDS', '13.0'))
    r.rec(seconds)
    ev(r, 1.2, lambda r: r.pad('ok'))

    def fn(i):
        if st['start'] is None:
            return ''
        g = r.game()
        if st['dead'] is None and not any(f['sp'] == MANTIS for f in g['foes']):
            st['dead'] = r.film
            r.events.append('boss gone at film %d (boy %d HP)' % (r.film, g['chars'][0]['hp']))
        if st['dead'] is not None and not st['card'] and r.film - st['dead'] >= 30:   # made up: a second after the kill
            st['card'] = True
            unlock_card(r, hero_a)
            r.ra_info = ra_info(title, 2, len(achs))
            r.events.append('boss unlock at film %d (ev %02x)' % (r.film, g['ev']))
        return bot(i) if st['dead'] is None else ''
    film(r, fn, seconds)


@clip('list', '02 RetroAchievements - every achievement with its badge')
def c_list():
    """Potos (1_Potos_s1), back in the village after the pit: the pause menu opened, the cursor down to ACHIEVEMENTS (under
    SAVE STATES while a set is loaded), A. The page: 2/85 unlocked; RECENTLY UNLOCKED (Born to Be a Hero, gold, its
    colour badge), then LOCKED, stepped down a row at a time with RA's badges greyed, then right to the next group,
    UNLOCKED (Voices in My Head, Dec 2), right to BACK, A back to the pause menu."""
    name = CLIPS['list'][0]
    title, icon, achs = setup()
    r = Rig8(name, state='1_Potos_s1', prefs={'tab': 'map'}, ra=ra_list(title, icon, achs, unlocks(achs)))
    r.ra_info = ra_info(title, 2, len(achs))
    r.names()
    r.want_menu()
    r.warm(60)
    seconds = float(os.environ.get('LIST_SECONDS', '15.0'))
    r.rec(seconds)
    ev(r, 0.8, lambda r: (r.open_menu(), r.events.append('menu opened at film %d' % r.film)))
    ev(r, 1.7, lambda r: r.pad('down'))
    ev(r, 2.3, lambda r: r.pad('down'))
    ev(r, 3.0, lambda r: (r.pad('ok'), ach_log(r, 'opened')))
    for k in range(11):
        ev(r, 4.6 + 0.5 * k, lambda r: (r.pad('down'), ach_log(r, 'down')))
    ev(r, 10.4, lambda r: (r.pad('right'), ach_log(r, 'right')))
    ev(r, 12.4, lambda r: (r.pad('right'), ach_log(r, 'right')))
    ev(r, 13.4, lambda r: (r.pad('ok'), r.events.append('menu back at film %d' % r.film)))
    film(r, lambda i: '', seconds)


def probe():
    """The set (from the page), the badges, and the pit under Potos (op_pit_10-6): the Mantis Ant's record and what follows
    its death when the boy fights it with its HP set low."""
    title, icon, achs = raset()
    colour = badges(icon, achs)
    print('PROBE set: %s, %d achievements, %d points; colour badges: %s' % (
        title, len(achs), sum(a['points'] for a in achs), [a['title'] for a in achs if a['id'] in colour]), flush=True)
    print('PROBE glyphs: lower %s, digits %s, punct %s' % (all(c in R.GLYPHS for c in 'abcxyz'), all(c in R.GLYPHS for c in '0123456789'),
                                                           ''.join(c for c in ".,/':-%!&?\"" if c in R.GLYPHS)), flush=True)
    r = Rig8('probe', state='op_pit_10-6', prefs={'tab': 'map'})
    r.names()
    r.warm(30)
    print('PROBE pit:', foes_log(r), flush=True)
    boss = max(r.game()['foes'], key=lambda f: f['max'], default=None)
    if boss:
        r.poke(0xE000 + 0x200 * boss['k'] + 0x182, 40, 0)
        print('PROBE boss k %d sp %s hp %d/%d set to 40' % (boss['k'], hex(boss['sp']), boss['hp'], boss['max']), flush=True)
    bot = BossFighter(r, 0x57, walk=('U',), every=30)
    last = None
    for i in range(900):
        r.step(bot(i))
        g = r.game()
        key = (g['map'], g['ev'], g['ctl'] & 0x80, len(g['foes']), tuple(f['hp'] for f in g['foes']))
        if key != last or i % 60 == 0:
            print('PROBE %4d film: %s' % (i, foes_log(r)), flush=True)
            last = key
        if i % 150 == 0:
            r.heal(True)
    r.close()


if __name__ == '__main__':
    if sys.argv[1:] == ['probe']:
        probe()
        sys.exit(0)
    keys = sys.argv[1:] or ['test']
    if keys == ['all']:
        keys = [k for k in CLIPS if k != 'test']
    for k in keys:
        t0 = time.time()
        name, fn = CLIPS[k]
        try:
            fn()
        except Exception as e:                        # noqa: BLE001
            import traceback
            traceback.print_exc()
            print('%s FAILED: %s' % (name, e), flush=True)
        print('%s took %.0f s' % (name, time.time() - t0), flush=True)
