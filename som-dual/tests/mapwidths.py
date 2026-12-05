#!/usr/bin/env python3
"""The map names in the project's "Map names.csv" (som-link/tools/mapnames.py) measured in the game's own font, as the
Link page's header draws them, and the list's "header shows", "width" and "one line" columns filled in.

The header (app.js, "the header") puts "Place: part" on one line where it fits beside the gold, else the place and the
part on two lines (42 high). On the Duo's lower screen the page is 299 wide: the room beside "9,999 GP" is 189 px,
beside "99,999 GP" 181; a line of its own has 256. The Dual's side panel (256 wide) has 146 beside "9,999 GP".

  python3 som-dual/tests/mapwidths.py ["Map names.csv"]     (WSL; the page's kit from the ROM, as page_live.py)
Prints the names that take two lines beside 9,999 GP and any line cut even on its own."""
import csv, io, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from page_live_server import Server  # noqa: E402

PROJ = os.path.normpath(os.path.join(HERE, '..', '..'))
LIST = sys.argv[1] if len(sys.argv) > 1 else os.path.join(PROJ, 'Map names.csv')
W = 299                                  # the page on the Duo's lower screen (640 x 480 -> 224 high)
RIGHT = W - 24 - 6                       # GEAR_W, then 6
ROOM2 = RIGHT - 13                       # a line of its own


def one(s):
    i = s.find('-')
    return s if i <= 0 else s[:i] + ': ' + s[i + 1:]


raw = open(LIST, 'rb').read()
try:
    text = raw.decode('utf-8-sig')
except UnicodeDecodeError:
    text = raw.decode('cp1252')
first = text.split('\n', 1)[0]
delim = ';' if first.count(';') > first.count(',') else ','
rows = list(csv.reader(io.StringIO(text), delimiter=delim))
head = [h.strip().lower() for h in rows[0]]
col = {k: next(i for i, h in enumerate(head) if h.startswith(k)) for k in ('id', 'name', 'header', 'width', 'one line')}
strings = set()
for r in rows[1:]:
    if len(r) > col['name'] and r[col['name']].strip():
        s = r[col['name']].strip()
        i = s.find('-')
        strings.update([one(s)] + ([s[:i], s[i + 1:]] if i > 0 else [s]))

JS = r"""
(function (list) {
  var parts = [], off = 0;
  for (;;) { var b = SOM.b64(Native.rom(off, 0x40000) || ''); if (!b.length) break; parts.push(b); off += b.length; if (b.length < 0x40000) break; }
  var all = new Uint8Array(off), o = 0; parts.forEach(function (p) { all.set(p, o); o += p.length; });
  var k = new SOM.Kit(new SOM.Rom(all)), out = { w: {}, gold: k.width('9,999 GP', true) };
  list.forEach(function (s) { out.w[s] = k.width(s, true); });
  return out;
})
"""
srv = Server(link=False)
try:
    with srv.browser([(640, 480)]) as pages:
        res = pages[0][2].evaluate(JS + '(%s)' % json.dumps(sorted(strings)))
finally:
    srv.close()
room = RIGHT - 14 - res['gold'] - 10
two, cut = [], []
for r in rows[1:]:
    if len(r) <= col['name'] or not r[col['name']].strip():
        continue
    r += [''] * (len(head) - len(r))
    s = r[col['name']].strip()
    w = res['w'][one(s)]
    r[col['header']], r[col['width']], r[col['one line']] = one(s), str(w), 'yes' if w <= room else 'no'
    if w > room:
        two.append((r[col['id']], w, one(s)))
        i = s.find('-')
        for part in ([s[:i], s[i + 1:]] if i > 0 else [s]):
            if res['w'][part] > ROOM2:
                cut.append((r[col['id']], res['w'][part], part))
with open(LIST, 'w', encoding='utf-8-sig', newline='') as f:
    csv.writer(f).writerows(rows)
print('room beside 9,999 GP: %d px; %d names take two lines, %d lines cut' % (room, len(two), len(cut)))
for t in two:
    print('two lines  %s %4d  %s' % t)
for t in cut:
    print('CUT        %s %4d  %s' % t)
print('wrote', LIST)
