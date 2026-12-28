"""page_live_server.py - som-link/page in headless Chromium against the Dual's own core, for tests (as page_live.py does it):
a small local server for the page's files, /mem answered by the desktop driver's `mem` and /vram by its video memory, and
window.Native in the Dual's bridge shape (or the Link's with link=True).
    srv = Server(); with srv.browser([(640, 480)]) as pages: flags, map = srv.load_state('1_Potos_s1'); ...; errs = srv.close()
"""
import base64, contextlib, http.server, os, random, socket, subprocess, tempfile, threading, time, urllib.parse
from playwright.sync_api import sync_playwright
from dualdrive import Drive, W

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, '..', '..', 'som-link', 'page')
LINK_RA = os.path.join(HERE, '..', '..', 'som-link', 'linkapp', 'src', 'com', 'jack', 'somlink', 'RetroArch.java')

# (Dec 4) java=True: the Link page's calls go through the Link app's own RetroArch.java (tests/java/RaBridge.java), which
# talks UDP to FakeRetroArch below, as the app talks to RetroArch on the device
JAVA_MOCK = """
(function(){
  function get(u){ var x = new XMLHttpRequest(); x.open('GET', u, false); x.send(); return x.responseText; }
  var e = encodeURIComponent;
  Native.read = function(s){ return get('/memjava?s=' + e(s)); };
  Native.status = function(){ return get('/javastatus'); };
  Native.setHot = function(s){ window.__hot = s; get('/javahot?s=' + e(s)); };
  Native.setCold = function(s){ get('/javacold?s=' + e(s)); };
  Native.setPace = function(h, f){ get('/javapace?s=' + h + '%20' + f); };
  Native.send = function(c){ window.__sent = (window.__sent || []).concat([c]); get('/javasend?s=' + e(c)); };
})();
"""


class FakeRetroArch:
    """RetroArch's network commands as the Link meets them on the device (RetroArch 1.22 with Snes9x; the Link's
    RetroArch.java notes): UDP, each command answered on its own datagram, from the game as the last frame left it (the
    test server's lock, so never in the middle of a frame):
      READ_CORE_RAM <hex addr> <n>  ->  "READ_CORE_RAM <addr> XX XX ..." (RetroAchievements' addresses: WRAM from 0)
      READ_CORE_MEMORY <addr> <n>   ->  "READ_CORE_MEMORY <addr> -1 no memory map defined" (the current Snes9x's refusal)
      GET_STATUS -> "GET_STATUS " + status;   VERSION -> "1.22.2";   anything else kept in got (FAST_FORWARD, ...)
    For tests: status, mute (no replies: RetroArch closed), refuse ('mem' as Snes9x, 'ram' as snes9x2010: which read is
    refused), drop (a share of replies lost), reads (blocks answered)."""

    def __init__(self, srv):
        self.srv = srv
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(('127.0.0.1', 0))
        self.sock.settimeout(0.2)
        self.port = self.sock.getsockname()[1]
        self.status = 'PLAYING super_nes,Secret of Mana (USA),crc32=d0176b24'
        self.mute, self.refuse, self.drop = False, 'mem', 0.0
        self.got, self.reads, self.rnd, self.run = [], 0, random.Random(1), True
        threading.Thread(target=self.loop, daemon=True).start()

    def loop(self):
        while self.run:
            try:
                data, addr = self.sock.recvfrom(65536)
            except socket.timeout:
                continue
            except OSError:
                break
            for line in data.decode('ascii', 'replace').splitlines():
                r = self.answer(line.strip())
                if r is None or self.mute or (self.drop and self.rnd.random() < self.drop):
                    continue
                try:
                    self.sock.sendto(r.encode('ascii'), addr)
                except OSError:
                    pass

    def answer(self, c):
        f = c.split()
        if not f:
            return None
        if f[0] in ('READ_CORE_RAM', 'READ_CORE_MEMORY') and len(f) >= 3:
            kind = 'ram' if f[0] == 'READ_CORE_RAM' else 'mem'
            if kind == self.refuse:
                return '%s %s -1 no memory map defined' % (f[0], f[1])
            a, n = int(f[1], 16) - (0x7E0000 if kind == 'mem' else 0), int(f[2])
            if a < 0 or n <= 0 or a + n > 0x20000:
                return '%s %s -1' % (f[0], f[1])
            with self.srv.lock:
                h = self.srv.d.mem('%x:%d' % (a, n))
            self.reads += 1
            return '%s %s %s' % (f[0], f[1], ' '.join(h[i:i + 2].upper() for i in range(0, len(h), 2)))
        if f[0] == 'GET_STATUS':
            return 'GET_STATUS ' + self.status
        if f[0] == 'VERSION':
            return '1.22.2'
        self.got.append(c)
        return None

    def close(self):
        self.run = False
        self.sock.close()


class JavaLink:
    """The Link app's RetroArch.java, compiled from its source and run through tests/java/RaBridge.java."""

    def __init__(self, port):
        self.dir = tempfile.mkdtemp(prefix='rabridge')
        subprocess.check_call(['javac', '-nowarn', '-d', self.dir, LINK_RA, os.path.join(HERE, 'java', 'RaBridge.java')])
        self.p = subprocess.Popen(['java', '-cp', self.dir, 'RaBridge', str(port)], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, text=True, bufsize=1)
        self.lock = threading.Lock()

    def call(self, line):
        with self.lock:
            self.p.stdin.write(line.replace('\n', ' ') + '\n')
            self.p.stdin.flush()
            return self.p.stdout.readline().rstrip('\n')

    def close(self):
        try:
            self.call('Q')
            self.p.wait(3)
        except Exception:
            self.p.kill()

MOCK = """
(function(){
  var ROM = '%s', LINK = %s;
  function bytes(b){ var s = atob(b), u = new Uint8Array(s.length); for (var i=0;i<s.length;i++) u[i]=s.charCodeAt(i); return u; }
  var rom = bytes(ROM);
  function b64(u){ var s=''; for (var i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); return btoa(s); }
  function get(url){ var x = new XMLHttpRequest(); x.open('GET', url, false); x.send(); return x.responseText; }
  window.__started = true;
  try { localStorage.clear(); } catch (e) {}
  // the game screen's tour (Link 0.24 / Dual 0.31) seen, or it covers every test's screen; Server(tour=True) unsees it
  try { localStorage.setItem('soml.prefs', '{"runTourDone":true}'); } catch (e) {}
  window.Native = {
    version: function(){ return 'test'; }, beat: function(){}, lastHang: function(){ return ''; },
    romInfo: function(){ return JSON.stringify({name:'som.sfc', crc:'d0176b24', ok:true}); },
    rom: function(off,len){ return off >= rom.length ? '' : b64(rom.subarray(off, Math.min(rom.length, off+len))); },
    status: function(){ return JSON.stringify({linked:true, state: window.__started ? 'PLAYING' : '', crc:'d0176b24', mode: LINK ? 'ram' : 'dual', age:0, rounds:0, reads:0, memErr:''}); },
    read: function(spec){ return get('/mem?s=' + encodeURIComponent(spec)); },
    setHot: function(){}, setPace: function(){}, setCold: function(){}, send: function(c){ window.__sent=(window.__sent||[]).concat([c]); },
    pickRom: function(){}
  };
  if (!LINK) {
    Native.dual = function(){ return true; };
    Native.vram = function(o, n){ return get('/vram?o=' + o + '&n=' + n); };
    Native.io = function(y){ return get('/io?y=' + y); };
    Native.logo = function(){ return get('/logo'); };
    Native.ff = function(){ return false; }; Native.panelOn = function(){ return false; };
    Native.loads = function(){ return +get('/loads'); };    // 0.20: every state load counted, as MainActivity.stateLoad
    Native.misses = function(){ return get('/misses'); };   // 0.21: the core's misses, as LinkBridge.misses()
    Native.aiSet = function(k, c){ window.__aiSets = (window.__aiSets || []).concat([[k, c]]); return get('/aiset?k=' + k + '&c=' + c) === '1'; };   // 0.21: a cell tapped on the AI card
  }
})();
"""


class Server:
    def __init__(self, link=False, opts=None, page=None, java=False, tour=False, enemy_hp=None):
        self.link = link or java
        self.tour = tour          # the game screen's tour left unseen (tests/runtour.py), else marked seen by MOCK
        self.page = page or PAGE  # another copy of the page (tests/foundcheck.py runs the last build's against its cases)
        self.ra = self.java = None
        self.loads = 0            # the Dual's LinkBridge.loads(): every load_state counts (0.20)
        self.d = Drive(opts=opts or {'dual_oc': 'on', 'dual_wide': 'on'})
        self.lock = threading.Lock()
        self.errors = []
        self.torn = []           # per hot poll from now on: True = answer it with $AE 16 off (tests/torncheck.py)
        self.lagCache = {}       # /memlag: block -> (asked at, its data then): RetroArch's one-round-late answers (playtest.py)
        # /memra (0.21, misspage.py): RetroArch.java's pace as well as its lateness: a block is answered from the cache, and
        # read from the game again once it is older than 66 ms if it is in the page's hot set (/hot, from N.setHot), else
        # 300 ms (fullMs); one older than 3 s comes back empty (FRESH_MS)
        self.raCache = {}
        self.raHot = set()
        self.logo = ''
        rom = open(os.path.join(W, 'rom', 'som.sfc'), 'rb').read()
        self.mock = MOCK % (base64.b64encode(rom).decode(), 'true' if self.link else 'false')
        if enemy_hp:              # Dual 0.43: LinkBridge.enemyHp(), ENEMY HP's setting; a test changes window.__enemyHp
            self.mock += "\nwindow.__enemyHp = '%s'; window.Native.enemyHp = function(){ return window.__enemyHp; };\n" % enemy_hp
        if java:
            self.ra = FakeRetroArch(self)
            self.java = JavaLink(self.ra.port)
            self.mock += JAVA_MOCK
        srv = self

        class H(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *a, **k):
                super().__init__(*a, directory=srv.page, **k)

            def log_message(self, *a):
                pass

            def do_GET(self):
                u = urllib.parse.urlparse(self.path)
                if srv.java and u.path in ('/memjava', '/javastatus', '/javahot', '/javacold', '/javapace', '/javasend'):
                    # the Link's bridge: straight to RetroArch.java, which answers from its cache (no lock: the stand-in
                    # RetroArch takes the server's lock as it answers the Java's reads)
                    s = urllib.parse.parse_qs(u.query).get('s', [''])[0]
                    cmd = {'/memjava': 'R ', '/javastatus': 'S', '/javahot': 'H ', '/javacold': 'C ', '/javapace': 'P ',
                           '/javasend': 'X '}[u.path]
                    body = srv.java.call(cmd + s if cmd.endswith(' ') else cmd).encode()
                    self.send_response(200); self.send_header('Content-Type', 'text/plain'); self.end_headers(); self.wfile.write(body)
                    return
                if u.path in ('/logo', '/loads', '/misses', '/aiset'):   # the Dual's N.logo() (a data URL once the title's logo
                    # is cut; tests set it), N.loads(), N.misses() (0.21: the driver's `misses 180` as LinkBridge.misses()
                    # gives them, "seq,k,sp,ago;...") and N.aiSet(k, cell) (0.21: the driver's `aiset`, made at a frame end)
                    if u.path == '/misses':
                        with srv.lock:
                            body = ';'.join(srv.d.cmd('misses 180', True).split())
                    elif u.path == '/aiset':
                        q = urllib.parse.parse_qs(u.query)
                        with srv.lock:
                            body = srv.d.cmd('aiset %d %d' % (int(q['k'][0]), int(q['c'][0])), True).strip()
                    else:
                        body = srv.logo if u.path == '/logo' else str(srv.loads)
                    self.send_response(200); self.send_header('Content-Type', 'text/plain'); self.end_headers(); self.wfile.write(body.encode())
                    return
                if u.path in ('/mem', '/vram', '/io', '/memlag', '/memra', '/hot'):
                    q = urllib.parse.parse_qs(u.query)
                    with srv.lock:
                        spec = q.get('s', [''])[0]
                        if u.path == '/hot':
                            srv.raHot = set('%x' % int(x, 16) for x in spec.split(',') if x.strip())
                            body = b''
                        elif u.path == '/memra':
                            now, out, due = time.time(), [], []
                            for blk in spec.split(','):
                                c = srv.raCache.get(blk)
                                out.append(c[0] if c and now - c[1] < 3.0 else '')
                                every = 0.066 if '%x' % int(blk.split(':')[0], 16) in srv.raHot else 0.3
                                if not c or now - c[1] >= every:
                                    due.append(blk)
                            if due:
                                for blk, data in zip(due, srv.d.mem(','.join(due)).split(',')):
                                    srv.raCache[blk] = (data, now)
                            body = ','.join(out).encode()
                        elif u.path == '/memlag':
                            # RetroArch's way (the Link's RetroArch.java): a block is answered from a cache the page's
                            # earlier asks filled, so a block not asked before comes back empty this poll and as it
                            # stood at this ask from the next poll on; one not asked for 3 s drops out
                            now, out = time.time(), []
                            fresh = srv.d.mem(spec).split(',')
                            for blk, data in zip(spec.split(','), fresh):
                                c = srv.lagCache.get(blk)
                                out.append(c[1] if c and now - c[0] < 3.0 else '')
                                srv.lagCache[blk] = (now, data)
                            body = ','.join(out).encode()
                        elif u.path == '/mem' and srv.torn and 'a0:96' in spec.split(','):
                            # tests/torncheck.py: this poll's answer with layer 2's camera ($AE) 16 off, as a read in the
                            # middle of a frame once caught it on the Duo (Dual 0.10); the game's memory is put back after
                            if srv.torn.pop(0):
                                was = srv.d.peek(0xAE, 2); v = (was[0] | was[1] << 8) + 16
                                srv.d.poke(0xAE, v & 255, v >> 8 & 255)
                                body = srv.d.mem(spec).encode()
                                srv.d.poke(0xAE, was[0], was[1])
                            else:
                                body = srv.d.mem(spec).encode()
                        elif u.path == '/mem':
                            body = srv.d.mem(spec).encode()
                        elif u.path == '/io':
                            body = srv.d.cmd('lineio %d' % int(q.get('y', ['100'])[0]), True).encode()
                        else:
                            off, n = int(q.get('o', ['0'])[0]), int(q.get('n', ['0'])[0])
                            # its own file a server: until Dec 22 one name for all, so tests side by side read each other's.
                            # Gone as soon as it's read: /tmp is memory in WSL, and every test's last one stayed there
                            tmp = '/tmp/som_hint_dump_%d_%d.bin' % (os.getpid(), srv.port)
                            dump = srv.d.dump(tmp)
                            os.unlink(tmp)
                            body = base64.b64encode(dump[0x20000 + off:0x20000 + off + n])
                    self.send_response(200); self.send_header('Content-Type', 'text/plain'); self.end_headers(); self.wfile.write(body)
                    return
                # the page's own files whole, each length checked against the disk: under load (13 servers at once, Dec 22) a
                # script read from the Windows drive once came short (ERR_CONTENT_LENGTH_MISMATCH) and the page ran without it
                fn = os.path.join(srv.page, urllib.parse.unquote(u.path).lstrip('/') or 'index.html')
                if os.path.isfile(fn) and os.path.realpath(fn).startswith(os.path.realpath(srv.page) + os.sep):
                    for _ in range(5):
                        with open(fn, 'rb') as f:
                            body = f.read()
                        if len(body) == os.path.getsize(fn):
                            break
                        time.sleep(0.05)
                    self.send_response(200); self.send_header('Content-Type', self.guess_type(fn)); self.send_header('Content-Length', str(len(body)))
                    self.end_headers(); self.wfile.write(body)
                    return
                return super().do_GET()

        self.http = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.port = self.http.server_address[1]

    @contextlib.contextmanager
    def browser(self, sizes):
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            pages = []
            for (w, h) in sizes:
                pg = br.new_page(viewport={'width': w, 'height': h}, device_scale_factor=1)
                pg.on('pageerror', lambda e, w=w, h=h: self.errors.append('%dx%d %s' % (w, h, e)))
                pg.on('console', lambda m, w=w, h=h: self.errors.append('%dx%d console %s' % (w, h, m.text)) if m.type == 'error' else None)
                pg.add_init_script(self.mock)
                if self.tour:
                    pg.add_init_script("try { localStorage.setItem('soml.prefs', '{}'); } catch (e) {}")
                pg.goto('http://127.0.0.1:%d/index.html' % self.port)
                if self.link:
                    pg.evaluate("__som.set('screen', 'run')")
                pages.append((w, h, pg))
            pages[0][2].wait_for_timeout(800)
            try:
                yield pages
            finally:
                br.close()

    def load_state(self, name, frames=30):
        """Loads a test state (states/srm, else states/opening: tests/make_opening_states.py, else states/shop:
        tests/make_shop_states.py); returns (the 256 event flags, the map)."""
        with self.lock:
            for sub in ('srm', 'opening', 'shop', 'fog'):
                fn = os.path.join(W, 'states', sub, name + '.st')
                if os.path.exists(fn):
                    break
            self.d.load(fn)
            self.loads += 1
            self.d.run(frames)
            return self.d.peek(0xCF00, 256), self.d.u16(0xDC)

    def close(self):
        if self.java:
            self.java.close()
        if self.ra:
            self.ra.close()
        self.d.close()
        self.http.shutdown()
        return self.errors
