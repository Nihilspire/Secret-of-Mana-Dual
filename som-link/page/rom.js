/* rom.js - Secret of Mana (USA) read from the player's own ROM, on the device. Nothing from the game ships.
 * Every offset here is a file offset in the headerless 2 MB HiROM (CRC32 d0176b24); how each was found is in RAM-MAP.md.
 *   font       8 x 12 one-bit glyphs at 0x12DC00 + (code - 0x80) * 12 (capitals rows 0-8, descenders 9-11), by the game's own text codes: the dialogue and menu
 *              letters, drawn in the game's hires (each glyph cell is 8 hires columns, 4 game pixels)
 *   HUD tiles  2bpp at 0x127F00 + n * 16: tiles 8-17 the HUD's digits 0-9, 18 '/', then the window's pieces
 *   frame      2bpp 0x12E180 + n * 16: the text window's corner, edges (BG3 tiles 0x110-0x113 in a conversation)
 *   names      zero-ended lists in the text code: equipment 0xA9E0E, items 0xAA0EB, enemies 0xAA1CA, bosses after them,
 *              places on Flammie's map 0xAB3AC
 *   BG tiles   a place's tiles as the game loads them into video memory (bgTiles), and its animated tiles as they stand
 *              (animate), for the Link's MAP
 */
(function () {
  'use strict';
  var SOM = window.SOM = window.SOM || {};

  SOM.b64 = function (s) {
    var T = SOM._b64t;
    if (!T) { T = SOM._b64t = new Int16Array(256).fill(-1); var a = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'; for (var i = 0; i < 64; i++) T[a.charCodeAt(i)] = i; }
    var n = s.length; while (n && s[n - 1] === '=') n--;
    var out = new Uint8Array((n * 3) >> 2), o = 0, acc = 0, bits = 0;
    for (var j = 0; j < n; j++) {
      var v = T[s.charCodeAt(j)]; if (v < 0) continue;
      acc = (acc << 6) | v; bits += 6;
      if (bits >= 8) { bits -= 8; out[o++] = (acc >> bits) & 255; }
    }
    return o === out.length ? out : out.subarray(0, o);
  };

  /** The game's text code: a-z 0x81-0x9A, A-Z 0x9B-0xB4, 0-9 0xB5-0xBE, then . , / ' " " : - % ! & ? (0xBF on). */
  var PUNCT = '.,/\'“”:-%!&?';
  SOM.decode = function (bytes) {
    var s = '';
    for (var i = 0; i < bytes.length; i++) {
      var c = bytes[i];
      if (c === 0) break;
      if (c === 0x80) s += ' ';
      else if (c >= 0x81 && c <= 0x9A) s += String.fromCharCode(97 + c - 0x81);
      else if (c >= 0x9B && c <= 0xB4) s += String.fromCharCode(65 + c - 0x9B);
      else if (c >= 0xB5 && c <= 0xBE) s += String.fromCharCode(48 + c - 0xB5);
      else if (c >= 0xBF && c < 0xBF + PUNCT.length) s += PUNCT[c - 0xBF];
      else if (c === 0xFF) break;
    }
    return s;
  };
  /** A character's code for drawing it with the game's font, or -1. */
  SOM.code = function (ch) {
    var k = ch.charCodeAt(0);
    if (ch === ' ') return 0x80;
    if (k >= 97 && k <= 122) return 0x81 + k - 97;
    if (k >= 65 && k <= 90) return 0x9B + k - 65;
    if (k >= 48 && k <= 57) return 0xB5 + k - 48;
    var p = PUNCT.indexOf(ch); if (p >= 0) return 0xBF + p;
    if (ch === '"') return 0xC3;
    return -1;
  };

  function Rom(d) { this.d = d; }
  Rom.prototype.u8 = function (o) { return this.d[o]; };
  Rom.prototype.u16 = function (o) { return this.d[o] | this.d[o + 1] << 8; };
  /** Zero-ended strings from off, n of them. */
  Rom.prototype.list = function (off, n) {
    var out = [], o = off;
    for (var i = 0; i < n; i++) {
      var e = o; while (e < this.d.length && this.d[e] !== 0) e++;
      out.push(SOM.decode(this.d.subarray(o, e)));
      o = e + 1;
    }
    return out;
  };
  /** 8 x 12 glyph rows (one byte a row, bit 7 the left column) for a text code. */
  Rom.prototype.glyph = function (code) {
    var o = 0x12DC00 + (code - 0x80) * 12;
    return this.d.subarray(o, o + 12);
  };
  /** A 2bpp tile's 64 colour indices. */
  Rom.prototype.tile2 = function (off) {
    var px = new Uint8Array(64), d = this.d;
    for (var y = 0; y < 8; y++) {
      var a = d[off + y * 2], b = d[off + y * 2 + 1];
      for (var x = 0; x < 8; x++) px[y * 8 + x] = (a >> (7 - x) & 1) | (b >> (7 - x) & 1) << 1;
    }
    return px;
  };
  /** A 4bpp tile's 64 colour indices. */
  Rom.prototype.tile4 = function (off) {
    var px = new Uint8Array(64), d = this.d;
    for (var y = 0; y < 8; y++) {
      var a = d[off + y * 2], b = d[off + y * 2 + 1], c = d[off + 16 + y * 2], e = d[off + 17 + y * 2];
      for (var x = 0; x < 8; x++) px[y * 8 + x] = (a >> (7 - x) & 1) | (b >> (7 - x) & 1) << 1 | (c >> (7 - x) & 1) << 2 | (e >> (7 - x) & 1) << 3;
    }
    return px;
  };
  /** The names the page shows, all from the game's own lists. */
  Rom.prototype.names = function () {
    if (this._names) return this._names;
    var n = {
      // the equipment, by its index e (0-63): Bare Head, the 20 helmets (1-20), a stand-in, the 20 armours (22-41), a
      // stand-in, the 20 armlets (43-62), an empty one. The game's ids 0x48 + e; the items follow as 0x88 on (0.13: this
      // list was read from 0xA9E0C, two bytes early, and unused until the shop card)
      gear: this.list(0xA9E0E, 64),
      // the weapons by the forge's id, 9 kind + level (72; Watts's ring shows them, 0.14): the list runs on into gear's
      weapons: this.list(0xA9ADB, 72),
      items: this.list(0xAA0EB, 11),
      enemies: this.list(0xAA1CA, 84),
      places: this.list(0xAB3AC, 33)
    };
    // the bosses follow the enemies' list, after a one-letter stand-in and "Crystal Orb", "Treasure Chest"
    var o = 0xAA1CA + byteLen(this, 0xAA1CA, 84);
    n.afterEnemies = this.list(o, 40);
    return (this._names = n);
  };
  /** A piece of equipment's record, by its index e (0-63; the shop card, 0.13): 10 bytes at 0x103ED0 + 10 e, +1 defense,
   *  +2 evade %, +3 magic defense, +5 who can wear it (bit 7 the boy, 6 the girl, 5 the sprite; the game's $C0:7A02). Each
   *  value is what wearing it adds to the status screen's (checked on the driver: the Bandanna, the Overalls, the
   *  Wristband; who can wear it against the shop's own marks for nine pieces). RAM-MAP.md, "Shops". */
  Rom.prototype.gearStats = function (e) {
    var o = 0x103ED0 + 10 * e, d = this.d;
    return { def: d[o + 1], eva: d[o + 2], mdef: d[o + 3], who: d[o + 5] };
  };
  /** The experience a hero needs in all to reach level lv (2-99), as the STAT. screen's "For next level" counts it: the
   *  table at 0x104B58, 3 bytes a level from level 2 (RAM-MAP.md, "The status screen"). Null past 99. */
  Rom.prototype.expFor = function (lv) {
    if (lv < 2 || lv > 99) return null;
    var o = 0x104B58 + 3 * (lv - 2), d = this.d;
    return d[o] | d[o + 1] << 8 | d[o + 2] << 16;
  };
  function byteLen(r, off, n) { var o = off; for (var i = 0; i < n; i++) { while (r.d[o] !== 0) o++; o++; } return o - off; }

  /** A place's BG tiles: video memory's first 0x8000 bytes (BG1 and BG2's 4bpp tiles, 0-$37F) as the game loads them at the
   *  map's start, for the Link's MAP (the Dual reads them from video memory). Cached per graphics set. From the game's code
   *  ($C0:C45E, $C1:F403; RAM-MAP.md, "The field's tiles"), checked against video memory at 41 test states:
   *    the set     the map header's byte 0 (a pointer at 0x087000 + 2 map, bank $C8)
   *    $C1:F5CE    8 x 128 bytes to word $3600 from $DC:((b & 0x3F) * 2 | 0x80) << 8, b the bytes at 0x080441 + 2 tbl, tbl the
   *                byte at 0x080400 + the set (the whole byte: the animated strip's first frames)
   *    $C1:F413    then from word 0, the set's records (0x0CE27E + 2 (set & 0x3F), bank $CC, to the next set's): a word and a
   *                count - 1; the word's top 3 bits the kind, its low 13 the first tile in that kind's pool (0x0CE270, 3 bytes
   *                each): 0-3 2bpp tiles (16 bytes) with planes 2 and 3 filled (bit 14, bit 13); 4-5 3bpp (24 bytes) with plane
   *                3 filled (bit 13); 6 4bpp, 32 bytes; 7 4bpp in pairs, 64 bytes. A read past the ROM's end wraps (the
   *                banks mirror). */
  Rom.prototype.bgTiles = function (map) {
    var d = this.d, M = 0x1FFFFF, hdr = 0x080000 + this.u16(0x087000 + 2 * map), set = d[hdr];
    var cache = this._bg || (this._bg = {});
    if (cache[set]) return cache[set];
    var v = new Uint8Array(0x8000), k;
    var x = d[0x080400 + set] * 2;
    for (k = 0; k < 8; k++) {
      var src = 0x1C0000 + (((d[0x080441 + x + k] & 0x3F) * 2 | 0x80) << 8);
      v.set(d.subarray(src, src + 0x80), 0x6C00 + k * 0x80);
    }
    var s = set & 0x3F, p = 0x0C0000 + this.u16(0x0CE27E + 2 * s), len = (this.u16(0x0CE280 + 2 * s) - this.u16(0x0CE27E + 2 * s)) & 0xFFFF;
    var o = 0;
    function put(b) { if (o < 0x8000) v[o] = b; o++; }
    function pool(X) { return { a: d[0x0CE270 + X] | d[0x0CE271 + X] << 8, bank: (d[0x0CE272 + X] | 0xC0) & 0xFF }; }
    for (var y = 0; y < len; y += 3) {
      var w = this.u16(p + y), n = d[p + y + 2] + 1, kind = w >> 8 & 0xE0, idx = w & 0x1FFF, pl, i, r, at;
      if (kind < 0x80) {                                 // 2bpp: the address's carry is lost in the game's sum ($C1:F52F PHP/PLP)
        pl = pool(0);
        var off = idx << 4, lo = (off + pl.a) & 0xFFFF, bank = (pl.bank + (off >> 16)) & 0xFF;
        var f2 = kind & 0x40 ? 0xFF : 0, f3 = kind & 0x20 ? 0xFF : 0;
        for (i = 0; i < n; i++) {
          for (r = 0; r < 16; r++) { put(d[((bank - 0xC0) << 16 | lo) & M]); if (++lo > 0xFFFF) { lo = 0; bank++; } }
          for (r = 0; r < 8; r++) { put(f2); put(f3); }
        }
      } else if (kind < 0xC0) {                          // 3bpp
        pl = pool(3); at = ((pl.bank - 0xC0) << 16) + pl.a + idx * 24;
        var g3 = kind & 0x20 ? 0xFF : 0;
        for (i = 0; i < n; i++) {
          for (r = 0; r < 16; r++) put(d[at++ & M]);
          for (r = 0; r < 8; r++) { put(d[at++ & M]); put(g3); }
        }
      } else {                                           // 4bpp by DMA
        var unit = kind === 0xC0 ? 32 : 64;
        pl = pool(kind === 0xC0 ? 6 : 9); at = ((pl.bank - 0xC0) << 16) + pl.a + idx * unit;
        for (i = 0; i < n * unit; i++) put(d[at++ & M]);
      }
    }
    return (cache[set] = v);
  };
  /** WRAM blocks the animated tiles need ([address, length], RetroAchievements numbers), read after the slot tables:
   *  each tile slot's frame now and its first frame (a fallback while the frame now hasn't been read). */
  SOM.ANIM_TABLES = [[0x90, 16], [0x18000, 64], [0x18200, 256]];
  SOM.animReads = function (ram) {
    var out = [];
    for (var i = 0; i < (ram[0x9A] & 15); i++) {
      var e = 0x18200 + 16 * i, t = ram[e + 1], n = animLen(t), base = ram[e + 2] | ram[e + 3] << 8;
      if (!n) continue;
      out.push([0x10000 + ((base + (ram[e + 4] | ram[e + 5] << 8)) & 0xFFFF), n], [0x10000 + base, n]);
    }
    return out;
  };
  function animLen(t) { return t === 2 || t === 3 || t === 0xA || t === 0xB || t === 0xD ? 0 : t === 0 || t === 1 || t === 6 || t === 7 ? 0x20 : 0x40; }
  /** The animated tiles as the game shows them now, over a copy of bgTiles: the strip's slots ($7F:8000, 8 bytes each, moved on
   *  by $C1:B052 and copied from $DC by the NMI at $C0:C304, while $90 bit 6 is set) and the tile slots ($7F:8200, 16 bytes
   *  each, the first ($9A & 15); moved on by $C1:BFE0 and copied from bank $7F by $C0:C337). have(a, n): whether a WRAM block
   *  has been read lately; a tile slot whose frame now hasn't been falls back to its first frame. */
  SOM.animate = function (v, ram, romd, have) {
    var k, e;
    if (ram[0x90] & 0x40) {
      for (k = 0; k < 8; k++) {
        e = 0x18000 + 8 * k;
        if (!(ram[e + 3] & 0x80)) continue;
        var base = ram[e + 2] | ram[e + 3] << 8, dest = (ram[e + 4] | ram[e + 5] << 8) * 2 & 0xFFFF;
        var ph = (ram[e] & 0xC0) === 0x40 ? [0, 1, 2, 3, 2, 1][(ram[e + 1] + 5) % 6] * 0x80 : ram[e + 6] | ram[e + 7] << 8;
        var src = 0x1C0000 + ((base + ph) & 0xFFFF);
        if (dest + 0x80 <= 0x8000) v.set(romd.subarray(src, src + 0x80), dest);
      }
    }
    for (k = 0; k < (ram[0x9A] & 15); k++) {
      e = 0x18200 + 16 * k;
      var n = animLen(ram[e + 1]); if (!n) continue;
      var b2 = ram[e + 2] | ram[e + 3] << 8, at = 0x10000 + ((b2 + (ram[e + 4] | ram[e + 5] << 8)) & 0xFFFF), to = (ram[e + 6] | ram[e + 7] << 8) * 2 & 0xFFFF;
      if (have && !have(at, n)) at = 0x10000 + b2;
      if (have && !have(at, n)) continue;
      if (to + n <= 0x8000 && at + n <= ram.length) v.set(ram.subarray(at, at + n), to);
    }
    return v;
  };
  /** The game's own decompressor ($C1:4C40), as the game runs it (Link 0.13, Dual 0.17). A block: h0 (0-5), a byte, the
   *  size (big-endian), then control bytes. Under 0x80: copy it + 1 bytes from the stream. Else a copy from what is already
   *  out: the distance (((c & 0x7F) & (0x1F >> h0)) << 8 | the next byte) + 1, the length ((c & 0x7F) >> (5 - h0)) + 3,
   *  byte by byte as the game's MVN does. (h0 picks the mask and is added to a branch in the code the routine copies to
   *  the direct page, skipping that many of its five shifts.) Found from the boot, which unpacks five blocks ($C7:7C00,
   *  $C7:B480, $DC:F240, $DC:E800, $C7:C1C0); each equals what the game leaves in WRAM. off: a file offset. Null where the
   *  block doesn't read as one. */
  Rom.prototype.unpack = function (off) {
    var d = this.d, h0 = d[off], size = d[off + 2] << 8 | d[off + 3];
    if (h0 > 5 || !size) return null;
    var out = new Uint8Array(size), n = 0, x = off + 4, m = 0x1F >> h0, sh = 5 - h0;
    while (n < size) {
      if (x >= d.length) return null;
      var c = d[x++];
      if (c < 0x80) {
        for (var k = 0; k <= c && n < size; k++) out[n++] = d[x++];
      } else {
        var dist = (((c & 0x7F) & m) << 8 | d[x++]) + 1, len = ((c & 0x7F) >> sh) + 3;
        if (dist > n) return null;
        for (var j = 0; j < len && n < size; j++) { out[n] = out[n - dist]; n++; }
      }
    }
    return out;
  };
  /** The title's logo (Link 0.13, Dual 0.17), for the quiet screen. Until then the Dual cut it from
   *  the title screen, which CONTINUE never shows, and the Link had none. From the ROM alone: the tiles unpacked from
   *  $DC:E800 (4bpp; the title loads them to VRAM 0), the colours from $C7:B480's block at 0x11E (the logo uses 8-14),
   *  laid out as the title's BG2 map has them, 16 x 6 tiles from column 8, row 7 (0x60 blank). Equal, pixel for pixel, to
   *  the title's own picture. A canvas cut to the logo's ink and 2 px round it, colour 0 clear; null without a canvas. */
  var LOGO_GRID = [];
  (function () {
    for (var r = 0; r < 5; r++) for (var c = 0; c < 16; c++) LOGO_GRID.push(r * 16 + c);
    for (var k = 20; k < 25; k++) LOGO_GRID[k] = 0x60;            // the second row's middle is blank: its tiles sit under
    LOGO_GRID.push(0x60, 0x60, 0x60, 0x60, 0x14, 0x15, 0x60, 0x60, 0x16, 0x17, 0x60, 0x60, 0x60, 0x60, 0x60, 0x60);
  })();
  Rom.prototype.titleLogo = function () {
    if (this.logoCvs !== undefined) return this.logoCvs;
    this.logoCvs = null;
    if (typeof document === 'undefined') return null;
    var t = this.unpack(0x1CE800), cb = this.unpack(0x07B480);
    if (!t || t.length < 0xC00 || !cb || cb.length < 0x13E) return null;
    var W = 128, H = 48, idx = new Uint8Array(W * H), x0 = W, y0 = H, x1 = -1, y1 = -1;
    for (var i = 0; i < 96; i++) {
      var tl = LOGO_GRID[i], gx = (i & 15) * 8, gy = (i >> 4) * 8, o = tl * 32;
      for (var y = 0; y < 8; y++) {
        var a = t[o + 2 * y], b = t[o + 2 * y + 1], c2 = t[o + 16 + 2 * y], e = t[o + 17 + 2 * y];
        for (var x = 0; x < 8; x++) {
          var s = 7 - x, v = (a >> s & 1) | (b >> s & 1) << 1 | (c2 >> s & 1) << 2 | (e >> s & 1) << 3;
          if (!v) continue;
          var px = gx + x, py = gy + y;
          idx[py * W + px] = v;
          if (px < x0) x0 = px; if (px > x1) x1 = px; if (py < y0) y0 = py; if (py > y1) y1 = py;
        }
      }
    }
    if (x1 < 0) return null;
    x0 = Math.max(0, x0 - 2); y0 = Math.max(0, y0 - 2); x1 = Math.min(W - 1, x1 + 2); y1 = Math.min(H - 1, y1 + 2);
    var cw = x1 - x0 + 1, ch = y1 - y0 + 1, cvs = document.createElement('canvas'); cvs.width = cw; cvs.height = ch;
    cvs.ox = x0; cvs.oy = y0;                                     // where the cut sits on the 128 x 48 (tests)
    var g = cvs.getContext('2d'), img = g.createImageData(cw, ch), p = img.data;
    for (var yy = 0; yy < ch; yy++) for (var xx = 0; xx < cw; xx++) {
      var ci = idx[(y0 + yy) * W + x0 + xx]; if (!ci) continue;
      var col = cb[0x11E + 2 * ci] | cb[0x11F + 2 * ci] << 8, q = (yy * cw + xx) * 4;
      p[q] = (col & 31) << 3 | (col & 31) >> 2; p[q + 1] = (col >> 5 & 31) << 3 | (col >> 5 & 31) >> 2;
      p[q + 2] = (col >> 10 & 31) << 3 | (col >> 10 & 31) >> 2; p[q + 3] = 255;
    }
    g.putImageData(img, 0, 0);
    return (this.logoCvs = cvs);
  };
  /* Flammie's world (Dual 0.54 / Link 0.36), all from the ROM; ..\RAM-MAP.md, "The world from Flammie":
   *   the world        512 x 512 tiles of 8 px: $C6:8000 a pointer a row (16 bits; bank $C6, $C7 from where they first
   *                    drop), a row's bytes under 0xC0 a tile, else (b & 0x3F) + 1 of the next byte
   *   the tiles        $C6:0000, 32 bytes each, a nibble a pixel, the low one first; each tile's palette row a nibble at
   *                    $C6:7D80
   *   the colours      $C6:7E00, 15 a row (colour 0 left out); $C6:4840 once the story has changed the world ($E3 bit 6)
   *   the landings     by 1024-px quarter: $C6:7600, 24 bytes, a bit a tile, clear where Flammie can land; tiles 0xA0-0xAE
   *                    wait for the story ($E3 bit 7), 0xAF too (bit 6): $C0:8197. By 256-px cell: $C6:7780, 3 bytes, the map in 9 bits
   *                    (and the square on it: byte 1 >> 1, byte 2 >> 1) */
  Rom.prototype.worldTiles = function () {
    if (this._wt) return this._wt;
    var d = this.d, o = new Uint8Array(512 * 512), bank = 0, last = 0;
    for (var r = 0; r < 512; r++) {
      var p = this.u16(0x68000 + 2 * r), at = r * 512, end = at + 512;
      if (p < last) bank = 0x10000;
      last = p;
      for (var x = 0x60000 + bank + p; at < end;) {
        var c = d[x++], n = 1;
        if (c >= 0xC0) { n = (c & 63) + 1; c = d[x++]; }
        for (; n && at < end; n--) o[at++] = c;
      }
    }
    return (this._wt = o);
  };
  /** The map Flammie lands on from world px (x, y), or -1; story is $E3. */
  Rom.prototype.worldLand = function (x, y, story) {
    var d = this.d, t = this.worldTiles()[(y >> 3 & 511) * 512 + (x >> 3 & 511)], cx = x >> 8 & 15, cy = y >> 8 & 15, q = (cy & 12) | cx >> 2;
    if (d[0x67600 + q * 24 + (t >> 3)] >> (t & 7) & 1) return -1;
    if (t >= 0xA0 && t <= 0xAF && !(story & (t === 0xAF ? 0x40 : 0x80))) return -1;
    return this.u16(0x67780 + 3 * (q * 16 + (cy & 3) * 4 + (cx & 3))) & 0x1FF;
  };
  /** Where Flammie can land now, a row for each 256-px cell of the world with ground for it: {i: its place in the landing table, map,
   *  x, y: the middle of that ground, at: [x, y] the tile of it with the most ground round it (28 px each way), of those the nearest
   *  that middle, n: how many tiles of it, cx, cy: the cell}. */
  Rom.prototype.landSpots = function (story) {
    var key = story & 0xC0, kept = this._ls || (this._ls = {}), out = [];
    if (kept[key]) return kept[key];
    for (var cy = 0; cy < 16; cy++) for (var cx = 0; cx < 16; cx++) {
      var on = [], m = -1, sx = 0, sy = 0, sum = new Uint16Array(33 * 33);         // sum: how much ground up to a tile
      for (var ty = 0; ty < 32; ty++) for (var tx = 0; tx < 32; tx++) {
        var x = cx * 256 + tx * 8 + 4, y = cy * 256 + ty * 8 + 4, id = this.worldLand(x, y, key);
        if (id >= 0) { on.push([x, y, tx, ty]); sx += x; sy += y; m = id; }
        sum[ty * 33 + tx + 34] = sum[ty * 33 + tx + 33] + sum[ty * 33 + tx + 1] - sum[ty * 33 + tx] + (id >= 0 ? 1 : 0);
      }
      if (!on.length) continue;
      sx /= on.length; sy /= on.length;
      on.forEach(function (p) {
        var l = Math.max(0, p[2] - 3), r = Math.min(32, p[2] + 4), a = Math.max(0, p[3] - 3) * 33, b = Math.min(32, p[3] + 4) * 33;
        p[4] = sum[b + r] - sum[b + l] - sum[a + r] + sum[a + l]; p[5] = Math.hypot(p[0] - sx, p[1] - sy);
      });
      var at = on.reduce(function (a, b) { return b[4] > a[4] || (b[4] === a[4] && b[5] < a[5]) ? b : a; });
      out.push({ i: ((cy & 12) | cx >> 2) * 16 + (cy & 3) * 4 + (cx & 3), map: m, x: sx, y: sy, at: [at[0], at[1]], n: on.length, cx: cx, cy: cy });
    }
    return (kept[key] = out);
  };
  /** The world as canvases of 1024, 512 and 256 px, each px the mean of its 4, 8 or 16 world px; dark: $E3 bit 6. */
  Rom.prototype.worldArt = function (dark) {
    var kept = this._wa || (this._wa = {}), key = dark ? 1 : 0;
    if (kept[key]) return kept[key];
    var d = this.d, w = this.worldTiles(), col = dark ? 0x64840 : 0x67E00, mean = new Uint8Array(256 * 12), t, q, i;
    for (t = 0; t < 256; t++) {
      var row = d[0x67D80 + (t >> 1)] >> (t & 1 ? 4 : 0) & 15;
      for (q = 0; q < 4; q++) {
        var s = [0, 0, 0];
        for (i = 0; i < 16; i++) {
          var px = (q & 1) * 4 + (i & 3), py = (q >> 1) * 4 + (i >> 2), k = d[0x60000 + t * 32 + py * 4 + (px >> 1)] >> (px & 1 ? 4 : 0) & 15;
          var v = k ? this.u16(col + row * 30 + (k - 1) * 2) : 0;
          s[0] += (v & 31) << 3 | (v & 31) >> 2; s[1] += (v >> 5 & 31) << 3 | (v >> 5 & 31) >> 2; s[2] += (v >> 10 & 31) << 3 | (v >> 10 & 31) >> 2;
        }
        for (i = 0; i < 3; i++) mean[t * 12 + q * 3 + i] = s[i] >> 4;
      }
    }
    var out = [], n = 1024, cur = new Uint8ClampedArray(n * n * 4);
    for (var y = 0; y < n; y++) for (var x = 0; x < n; x++) {
      var m = w[(y >> 1) * 512 + (x >> 1)] * 12 + ((y & 1) * 2 + (x & 1)) * 3, o = (y * n + x) * 4;
      cur[o] = mean[m]; cur[o + 1] = mean[m + 1]; cur[o + 2] = mean[m + 2]; cur[o + 3] = 255;
    }
    for (; n >= 256; n >>= 1) {
      var c = document.createElement('canvas'); c.width = c.height = n;
      var g = c.getContext('2d'), im = g.createImageData(n, n); im.data.set(cur); g.putImageData(im, 0, 0); out.push(c);
      var h = n >> 1, nx = new Uint8ClampedArray(h * h * 4);
      for (y = 0; y < h; y++) for (x = 0; x < h; x++) for (i = 0; i < 4; i++) {
        var a = (y * 2 * n + x * 2) * 4 + i;
        nx[(y * h + x) * 4 + i] = (cur[a] + cur[a + 4] + cur[a + n * 4] + cur[a + n * 4 + 4]) >> 2;
      }
      cur = nx;
    }
    return (kept[key] = out);
  };
  SOM.Rom = Rom;

  /** Is this the ROM the page is for? (The app checks the CRC; this is the page's own quick check.) */
  SOM.looksRight = function (d) {
    if (!d || d.length !== 0x200000) return false;
    var t = SOM.decode(d.subarray(0xAA1CA, 0xAA1D2));
    return t === 'Rabite';
  };
})();
