#!/usr/bin/env python3
"""The game's screen and the Link page side by side, for looking at both at the same moment (Dual 0.18: the user, "check in
game against link window portion"). For each spec the state is loaded, then L is tapped that many times one at a time
(a shop's or Watts's ring), and after each a picture: the game's frame (columns halved where the rows are hires-doubled,
then 2x) over the page at the Duo's lower screen (640 x 480), in the Dual's mode or the Link's (--link). The page's
__som.shop() is printed beside each, so a card's words can be read against the game's window.
Pictures hold game art: OUT under ..\\Renders.
    python3 tests/gamelink.py OUT STATE[:TURNS] ... [--link] [--right]     (--right: R instead of L)
"""
import io, json, os, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import page_live_server as pls  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith('--')]
OUT, SPECS = args[0], args[1:]
LINK = '--link' in sys.argv
KEY = 'R' if '--right' in sys.argv else 'L'
os.makedirs(OUT, exist_ok=True)


def frame(d, tmp):
    w, h, px = d.shot_ppm(tmp)
    im = Image.frombytes('RGB', (w, h), bytes(px))
    if w >= 512:                                   # hires-doubled rows: back to game pixels
        im = im.resize((w // 2, h), Image.NEAREST)
    return im.resize((im.width * 2, im.height * 2), Image.NEAREST)


srv = pls.Server(link=LINK)
with srv.browser([(640, 480)]) as pages:
    pg = pages[0][2]
    for spec in SPECS:
        name, _, turns = spec.partition(':')
        srv.load_state(name)
        pg.wait_for_timeout(1500)
        for i in range(int(turns or 0) + 1):
            with srv.lock:
                game = frame(srv.d, '/tmp/gamelink.ppm')
                top = srv.d.u8(0x19D3)
            page = Image.open(io.BytesIO(pg.screenshot())).convert('RGB')
            out = Image.new('RGB', (max(game.width, page.width), game.height + 8 + page.height), (40, 40, 48))
            out.paste(game, ((out.width - game.width) // 2, 0))
            out.paste(page, ((out.width - page.width) // 2, game.height + 8))
            fn = os.path.join(OUT, '%s_%s_%02d.png' % ('link' if LINK else 'dual', name, i))
            out.save(fn)
            sh = pg.evaluate('__som.shop ? __som.shop() : null')
            print('%s %d $19D3=%02X card: %s' % (name, i, top, json.dumps(sh and sh['drawn'] and sh['drawn']['said'])), flush=True)
            if i < int(turns or 0):
                with srv.lock:
                    srv.d.tap(KEY, 40)
                    srv.d.sync()
                pg.wait_for_timeout(600)
errs = srv.close()
for e in errs:
    print('ERROR', e)
print('GAMELINK done,', len(errs), 'page errors')
