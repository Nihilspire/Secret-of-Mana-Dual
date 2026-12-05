#!/usr/bin/env python3
"""TAP TO CAST on film: the sizzle rig (the game in the Dual's core on the desktop driver, the page in headless Chromium,
in lockstep, put together as the Duo shows them) with the page as it stands in som-link/page (not the last build's copy),
in the Dual's mode, and a host for N.castSpell: a tap on a target queues the cast, and the game's own ring is driven press
by press, each checked against the ring's state before the next (RAM-MAP.md, "Casting by presses"; cast12.py's loop).
The fingers are real taps on the page's tap boxes (__som.hits), found by their labels.
    castclip.py [heal|both]      heal: the girl's Cure Water on the hurt boy; both: then the sprite on the monsters
Game art: the clip and its sheet stay in Renders (local)."""
import json, os, sys, time
SZ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'sizzle')    # som-dual/tests/sizzle
sys.path.insert(0, SZ)
import http.server, threading, urllib.parse, base64  # noqa: E402
import rig as R  # noqa: E402

PROJ = R.PROJ
CASTDIR = os.path.join(PROJ, 'Renders', 'cast-ui')
MODE = (sys.argv[1:] or ['heal'])[0]
STATE = os.environ.get('CAST_STATE', '13_Lofty_Mountain_pt_2_s3')
SUFFIX = os.environ.get('CAST_SUFFIX', '')

# the bridge as the Dual's LinkBridge would have it, plus the cast
R.NATIVE = R.NATIVE.replace(
    "    N.thumb = function(n){ return get('/thumb?n=' + n); };",
    "    N.thumb = function(n){ return get('/thumb?n=' + n); };\n"
    "    N.castSpell = function(k, f, i, r){ return get('/castspell?k=' + k + '&f=' + f + '&i=' + i + '&r=' + r) === '1'; };\n"
    "    N.castState = function(){ return get('/caststate'); };")
assert 'N.castSpell' in R.NATIVE


def cast_gen(r, owner, flag, place, rec):
    """The host's side of a cast, one game frame a step: yields the buttons for the next frame."""
    d, log = r.d, r.events.append
    want = 0xFFFF if rec < 0 else rec

    def rest():
        b = d.peek(0x1800, 0x20)
        return d.u8(0x7D) == 1 and b[0x12] == 0 and b[0x06] == 0 and b[0x1E] == 0x24

    def press(b):
        for _ in range(2):
            yield b
        for _ in range(4):
            yield ''
        q = 0
        for _ in range(120):
            yield ''
            q = q + 1 if rest() else 0
            if q >= 3:
                return True
        return False

    def give_up(why):
        log('cast: STOP %s at film %d' % (why, r.film))
        for _ in range(3):
            if not d.u8(0x7D):
                break
            yield from press('Y')
        r.cast_result = 'failed'

    r.cast_result = 'busy'
    t0 = r.film
    lead = [d.u8(0xE000 + k * 0x200 + 0x2C) for k in range(3)].index(1)
    yield from press('Y' if lead == owner else 'X')
    for _ in range(3):
        if d.u8(0x1808) == owner:
            break
        yield from press('X')
    if d.u8(0x1808) != owner:
        yield from give_up('not the caster\'s ring'); return
    for _ in range(4):
        if d.u8(0x1809) == 1:
            break
        yield from press('D')
    if d.u8(0x1809) != 1:
        yield from give_up('no magic ring'); return
    icons = [d.u8(0x1881 + 2 * p) for p in range(d.u8(0x180B))]
    if 0x96 + flag not in icons:
        yield from give_up('no spirit %d' % flag); return
    p = icons.index(0x96 + flag)
    for _ in range(len(icons) + 1):
        if d.u8(0x180A) == p:
            break
        yield from press('L')
    yield from press('B')
    # the spell ring: its icons aren't the spirits' any more (Dryad's holds two: Mana Magic isn't on it; castmatrix.py
    # found the check for three failing there)
    n2 = d.u8(0x180B)
    icons2 = [d.u8(0x1881 + 2 * q) for q in range(n2)]
    if icons2 == icons or not 1 <= n2 <= 3:
        yield from give_up('no spell ring (%d: %s)' % (n2, ' '.join('%02x' % c for c in icons2))); return
    if place >= n2:
        yield from give_up('no place %d on a ring of %d' % (place, n2)); return
    for _ in range(4):
        if d.u8(0x180A) == place:
            break
        yield from press('L')
    for _ in range(2):
        yield 'B'
    for _ in range(24):
        yield ''
    lst, j = [], 0x12
    while j <= 0x2E:                       # records, a place left empty (0: a monster gone), then $FFFF for All
        w = d.u16(0x1800 + j)
        j += 2
        if w == 0:
            continue
        if not (0xE000 <= w <= 0xFFFF):
            break
        lst.append(w)
        if w == 0xFFFF:
            break
    log('cast: the game\'s target list %s (raw %s), hand %02x' % (' '.join('%04x' % w for w in lst), d.peek(0x1812, 16).hex(), d.u8(0x1822)))
    if want not in lst:
        yield from give_up('target %04x not in the list' % want); return
    for _ in range(len(lst) + 2):
        if d.u16(0x1800 + d.u8(0x1822)) == want:
            break
        for _ in range(2):
            yield 'R'
        for _ in range(12):
            yield ''
    for _ in range(2):
        yield 'B'
    r.cast_result = 'made'
    log('cast: made, owner %d flag %d place %d target %04x, film %d to %d (%d game frames)' % (
        owner, flag, place, want, t0, r.film, 2 * (r.film - t0)))


class CastRig(R.Rig):
    cast = None
    cast_result = ''          # N.castState: 'busy' while the presses are made, then 'made' or 'failed'

    def _serve(self):
        rig = self

        class H(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *a, **k):
                super().__init__(*a, directory=R.ASSETS, **k)

            def log_message(self, *a):
                pass

            def translate_path(self, path):
                p = urllib.parse.urlparse(path).path
                if p.startswith('/linkapp/'):
                    return os.path.join(R.LINKPAGE, urllib.parse.unquote(p[len('/linkapp/'):]))
                return super().translate_path(path)

            def reply(self, body):
                if isinstance(body, str):
                    body = body.encode()
                self.send_response(200); self.send_header('Content-Type', 'text/plain'); self.send_header('Content-Length', str(len(body)))
                self.end_headers(); self.wfile.write(body)

            def do_GET(self):
                u = urllib.parse.urlparse(self.path)
                q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
                p = u.path
                try:
                    if p == '/rom':
                        o, n = int(q['o']), int(q['n'])
                        return self.reply(base64.b64encode(R.ROM[o:o + n]) if o < len(R.ROM) else b'')
                    if p in ('/mem', '/vram', '/io', '/slots', '/save', '/load', '/thumb', '/menuinfo', '/set', '/start', '/resume', '/menu', '/castspell', '/caststate'):
                        with rig.lock:
                            return self.reply(rig._answer(p, q))
                except Exception as e:                    # noqa: BLE001
                    rig.events.append('server %s: %s' % (p, e))
                    return self.reply(b'')
                return super().do_GET()

        self.http = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.port = self.http.server_address[1]

    def _answer(self, p, q):
        if p == '/caststate':
            return self.cast_result
        if p == '/castspell':
            k, f, i, r = int(q['k']), int(q['f']), int(q['i']), int(q['r'])
            if not self.started or self.menu_open or self.cast is not None:
                self.events.append('castSpell %d %d %d %d refused at film %d' % (k, f, i, r, self.film))
                return '0'
            self.cast = cast_gen(self, k, f, i, r)
            self.events.append('castSpell %d %d %d %d at film %d' % (k, f, i, r, self.film))
            return '1'
        return super()._answer(p, q)

    def _browse(self, prefs, pics):
        """As Rig's, but the page from som-link/page (served at /linkapp/) in the Dual's mode."""
        from playwright.sync_api import sync_playwright
        from datetime import timedelta
        self.pw = sync_playwright().start()
        self.br = self.pw.chromium.launch()
        self.errors = []
        self.link = self.br.new_page(viewport={'width': 640, 'height': 480}, device_scale_factor=2)
        self.link.on('pageerror', lambda e: self.errors.append('link: %s' % e))
        self.link.on('console', lambda m: self.errors.append('link console: %s' % m.text) if m.type == 'error' else None)
        self.link.clock.install(time=R.CLOCK0)
        prefs = dict({'runTourDone': True}, **prefs)
        self.link.add_init_script(R.NATIVE % {'status': self._status(), 'link': 'false', 'prefs': json.dumps(prefs), 'pics': json.dumps(pics)})
        self.link.goto('http://127.0.0.1:%d/linkapp/index.html' % self.port)
        self.link.clock.pause_at(R.CLOCK0 + timedelta(seconds=1))
        self.menu = None
        self._carry = {'link': 0.0, 'menu': 0.0}
        self._done = {'link': 0, 'menu': 0}
        self._status_dirty = False
        self._last_status = self._status()

    def step(self, btn='', pads=None, n=2):
        """Rig.step, but while a cast is being made the game runs a frame at a time, its buttons the cast's."""
        if self.cast is None:
            return super().step(btn, pads, n)
        for fn in self.at_fns.pop(self.film, []):
            fn(self)
        if self.gest:
            self._gestures()
        with self.lock:
            for _ in range(n):
                b = btn
                if self.cast is not None:
                    try:
                        b = next(self.cast)
                    except StopIteration:
                        self.cast = None
                self.d.run(1, b)
                self.frame += 1
            self.d.cmd('shot ' + self.ppm); self.d.sync()
            self.top = self._read_ppm()
        self._tick('link', self.link)
        if self.recording:
            self._compose()
            self.rec_n += 1
        self.film += 1

    # ---------------------------------------------------------------- fingers on tap boxes by label
    def box(self, label):
        """The middle of the largest part of label's tap box that a finger reaches (later boxes win), canvas px."""
        hs = self.js('__som.hits()')
        mine = [h for h in hs if h[4] == label]
        if not mine:
            return None
        x, y, w, h = mine[-1][:4]
        top = mine[-1][5]
        best = None
        for gy in range(int(y) + 2, int(y + h) - 1, 2):
            for gx in range(int(x) + 2, int(x + w) - 1, 2):
                over = [o for o in hs if o[5] > top and o[0] <= gx < o[0] + o[2] and o[1] <= gy < o[1] + o[3] and o[4] not in ('none',)]
                if over:
                    continue
                dd = (gx - (x + w / 2)) ** 2 + (gy - (y + h / 2)) ** 2
                if best is None or dd < best[0]:
                    best = (dd, gx, gy)
        return (best[1], best[2]) if best else None

    def tap_label(self, label):
        p = self.box(label)
        if not p:
            self.events.append('NO BOX %s at film %d' % (label, self.film))
            print('no tap box', label, 'labels now:', sorted(set(h[4] for h in self.js('__som.hits()'))), flush=True)
            return False
        self.tap(*p)
        return True


def hero(r, k):
    b = r.peek(0xE000 + 0x200 * k, 0x188)
    return R.u16(b, 0x182), R.u16(b, 0x184), b[0x186], b[0x187]


def main():
    t = time.time()
    name = ('Tap to cast - Cure Water' if MODE == 'heal' else 'Tap to cast - Earth Slide on all') + SUFFIX
    r = CastRig(name.replace(' - ', '_').replace(' ', '_'), state=STATE)
    r.name = name
    R.OUT = CASTDIR
    R.SHEETS = CASTDIR
    r.names()
    r.heal(mp=True)
    hp, mx, mp, mpx = hero(r, 0)
    if MODE == 'heal':
        r.poke(0xE000 + 0x182, (mx * 3 // 10) & 255, (mx * 3 // 10) >> 8)   # the boy hurt, a third of his HP
    r.warm(75)
    r.set('tab', 'party')
    r.warm(30)
    on = r.js('__som.cast()')
    print('cast on', on['on'], 'tags', on['tags'], 'costs', (on['info'] or {}).get('cost'), flush=True)
    if not on['on'] or '1' not in (on['tags'] or {}):
        print('STOP: no CAST on the girl', flush=True); r.close(); sys.exit(1)
    b0, g0, s0 = hero(r, 0), hero(r, 1), hero(r, 2)
    foes0 = r.js('__som.fight ? JSON.stringify(__som.fight.list.map(function (m) { return [m.name, m.hp]; })) : ""')
    r.rec(15.0)
    if MODE == 'heal':
        script = [(18, 'cast 1'), (42, 'spirit Undine'), (66, 'spell 2'), (92, 'target Randi')]
    else:
        script = [(18, 'cast 2'), (42, 'spirit Gnome'), (66, 'spell 0'), (92, 'target all')]
    i = 0
    seen = {}
    hp_at = []
    while r.left() > 0:
        f = r.rec_n
        if i < len(script) and f == script[i][0]:
            r.tap_label(script[i][1])
            i += 1
        if f in (40, 64, 90):
            seen[f] = r.js('__som.cast().card')
        if f % 15 == 0:
            hp_at.append((f, hero(r, 0)[0]))
        r.step()
    b1, g1, s1 = hero(r, 0), hero(r, 1), hero(r, 2)
    print('boy HP %d -> %d of %d; girl MP %d -> %d; sprite MP %d -> %d' % (b0[0], b1[0], b0[1], g0[2], g1[2], s0[2], s1[2]), flush=True)
    print('boy HP by film frame', hp_at, flush=True)
    print('monsters before', foes0, 'after', r.js('__som.fight ? JSON.stringify(__som.fight.list.map(function (m) { return [m.name, m.hp]; })) : ""'), flush=True)
    print('page cast now', r.js('__som.cast().now'), flush=True)
    for k in sorted(seen, key=str):
        c = seen[k]
        print('card at', k, c and {kk: c[kk] for kk in ('kind', 'lines') if kk in c}, flush=True)
    r.end()
    for e in r.events:
        if not e.startswith('tap '):
            print('  event:', e, flush=True)
    r.close()
    print('took %.0f s' % (time.time() - t), flush=True)


if __name__ == '__main__':
    main()
