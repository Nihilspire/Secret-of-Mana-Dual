/* sprite.js - an actor's picture as the game draws it now (MAP's marks; a monster's, taken once for the fight card and LIVES
 * HERE), and the heroes' still pictures as the game's status screen draws them (PARTY, SKILL's heads: still(), below).
 * An actor record ($7E:E000 + 0x200 k) holds its sprite pieces: +$83 the count (low nibble), +$90 four bytes a piece:
 * dx, dy (signed, from the foot point less the body height), tile, attributes (bit 0 name table, bits 1-3 palette,
 * bit 6 mirror, bit 7 flip). Each piece is 16 x 16, four 8 x 8 tiles.
 *   - The heroes' tiles come from the ROM (their pools aren't compressed: boy and girl $D5, the sprite $D6), through the
 *     table the game keeps of the current pose ($7E:0C00 + 0x20 k: a pool offset per tile, four a piece). So it works in
 *     the Link too, where there's no video memory to read.
 *   - Everyone else's come from video memory (the Dual only): the sprite tiles at byte $C000 (OBSEL $63).
 *   - Colours: the sprite palette rows in the palette buffer ($7E:0600 + (128 + 16 p) * 2).
 * Checked against the game's frame (som-dual/tools/re): the heroes' ROM pictures equal their video-memory ones, and an
 * actor in the clear matches the screen pixel for pixel. From som-decomp's docs/graphics.md (sections 1-5).
 */
(function () {
  'use strict';
  var SOM = window.SOM = window.SOM || {};

  function Sprites(romBytes) { this.d = romBytes; this.cache = {}; }
  /** The 8 x 8 tile at off of src as colour indices. */
  function tile(src, off, out, ox, oy, stride, hf, vf) {
    for (var y = 0; y < 8; y++) {
      var ry = vf ? 7 - y : y, a = src[off + ry * 2], b = src[off + ry * 2 + 1], c = src[off + 16 + ry * 2], e = src[off + 17 + ry * 2];
      for (var x = 0; x < 8; x++) {
        var bit = hf ? x : 7 - x, k = (a >> bit & 1) | (b >> bit & 1) << 1 | (c >> bit & 1) << 2 | (e >> bit & 1) << 3;
        if (k) out[(oy + y) * stride + ox + x] = k;
      }
    }
  }
  /** Actor k's picture: { cvs, w, h, fx, fy } (fx, fy: the foot point in it), or null (no pieces, or no tiles to read).
   *  ram: the page's WRAM copy; vram: video memory from byte $C000 (0x4000 bytes), or null. */
  Sprites.prototype.actor = function (ram, k, vram) {
    var b = 0xE000 + k * 0x200, n = ram[b + 0x83] & 15, hero = k < 3;
    if (!n || n > 15 || (!hero && !vram)) return null;
    var ps = [], key = k + ':';
    for (var i = 0; i < n; i++) {
      var o = b + 0x90 + 4 * i, dx = ram[o] > 127 ? ram[o] - 256 : ram[o], dy = ram[o + 1] > 127 ? ram[o + 1] - 256 : ram[o + 1];
      var p = { dx: dx, dy: dy, t: ram[o + 2] | (ram[o + 3] & 1) << 8, at: ram[o + 3], src: [] };
      for (var j = 0; j < 4; j++) {
        if (hero) { var w = ram[0x0C00 + 0x20 * k + 2 * (4 * i + j)] | ram[0x0C00 + 0x20 * k + 2 * (4 * i + j) + 1] << 8; p.src.push((k === 2 ? 0x160000 : 0x150000) + w); }
        else p.src.push(((p.t + (j & 1) + (j & 2 ? 16 : 0)) & 0x1FF) * 32);     // vram starts at byte $C000: tile n at 32 n
      }
      ps.push(p); key += dx + ',' + dy + ',' + p.at + ',' + p.src.join('.') + ';';
    }
    var x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    ps.forEach(function (q) { x0 = Math.min(x0, q.dx); y0 = Math.min(y0, q.dy); x1 = Math.max(x1, q.dx + 16); y1 = Math.max(y1, q.dy + 16); });
    var W = x1 - x0, H = y1 - y0;
    if (W <= 0 || H <= 0 || W > 128 || H > 128) return null;
    var pals = {};
    ps.forEach(function (q) { pals[(q.at >> 1) & 7] = 1; });
    Object.keys(pals).forEach(function (pp) { for (var c = 0; c < 16; c++) key += ram[0x600 + (128 + 16 * pp + c) * 2] + '.' + ram[0x601 + (128 + 16 * pp + c) * 2] + ','; });
    if (!hero) key += 'v' + (vram ? vram.length : 0) + ':' + ps.map(function (q) { var s = 0; q.src.forEach(function (a) { for (var z = 0; z < 32; z += 4) s = (s * 31 + vram[a + z]) | 0; }); return s; }).join(',');
    var hit = this.cache[k];
    if (hit && hit.key === key) return hit.img;
    var ci = new Uint8Array(W * H), pa = new Uint8Array(W * H), self = this;
    ps.forEach(function (q) {
      var hf = q.at & 0x40, vf = q.at & 0x80, tmp = new Uint8Array(256);
      for (var j = 0; j < 4; j++) {
        var src = hero ? self.d : vram, off = q.src[j];
        if (off < 0 || off + 32 > src.length) continue;
        tile(src, off, tmp, (j & 1) * 8, (j & 2) * 4, 16, false, false);
      }
      for (var y = 0; y < 16; y++) for (var x = 0; x < 16; x++) {
        var v = tmp[(vf ? 15 - y : y) * 16 + (hf ? 15 - x : x)];
        if (!v) continue;
        var X = q.dx - x0 + x, Y = q.dy - y0 + y;
        ci[Y * W + X] = v; pa[Y * W + X] = (q.at >> 1) & 7;
      }
    });
    var cvs = document.createElement('canvas'); cvs.width = W; cvs.height = H;
    var g = cvs.getContext('2d'), img = g.createImageData(W, H), px = img.data, any = false;
    for (var m = 0; m < W * H; m++) {
      if (!ci[m]) continue;
      var a2 = 0x600 + (128 + 16 * pa[m] + ci[m]) * 2, v2 = ram[a2] | ram[a2 + 1] << 8;
      px[m * 4] = (v2 & 31) << 3 | (v2 & 31) >> 2; px[m * 4 + 1] = (v2 >> 5 & 31) << 3 | (v2 >> 5 & 31) >> 2;
      px[m * 4 + 2] = (v2 >> 10 & 31) << 3 | (v2 >> 10 & 31) >> 2; px[m * 4 + 3] = 255; any = true;
    }
    g.putImageData(img, 0, 0);
    var res = any ? { cvs: cvs, w: W, h: H, fx: -x0, fy: -y0 } : null;
    this.cache[k] = { key: key, img: res };
    return res;
  };
  /* The heroes as the game's own status screen draws them, standing still facing down (the user, Dec 2: "Sprite on party
   * screen should be frozen not moving with character", then "Check the in-game stat menu. it has a frozen sprite there").
   * Found on the driver (som-dual's driver, the status screen opened from the ring): its sprites are each pool's first frame,
   * read from the ROM at a fixed place, never the pose now:
   *   - the boy: 0x150000-0x1500FF, eight tiles, 2 across and 4 down;
   *   - the girl: 0x158000-0x1580BF, six tiles: her head's two rows each a tile and the same tile mirrored, then four;
   *   - the sprite: 0x160000-0x1600BF, the same frame his field record holds standing facing down (4 across and 3 down, the
   *     right half the left mirrored; the status screen showing him wasn't reached).
   * Their colours 1-15 are in the ROM at 0x81F00 + 30 k (equal to each hero's row of the palette buffer at six save points
   * and in the opening, whichever row the game gives them). So the picture never changes, and the Link has it too.
   * head: the face's box in the picture, [x, w, h], top down to the chin's outline (SKILL's column heads). Read from the
   * tiles (som-dual's driver, Dec 2): the boy's eyes are rows 12-13 and his chin row 15, ink x 0-14; the girl's mouth row 15
   * and chin row 16, x 0-15; the sprite's chin row 15, x 6-25 (his pigtails). 0.9-0.10 took the top 12 rows of ink, 16
   * wide: the user, Dec 2: "Heads are cut off, just shows the character's hair". */
  var STILL_PAL = 0x81F00;
  var STILLS = [
    { pool: 0x150000, head: [0, 15, 16], rows: [[[0x00, 0], [0x20, 0]], [[0x40, 0], [0x60, 0]], [[0x80, 0], [0xA0, 0]], [[0xC0, 0], [0xE0, 0]]] },
    { pool: 0x158000, head: [0, 16, 17], rows: [[[0x00, 0], [0x00, 1]], [[0x20, 0], [0x20, 1]], [[0x40, 0], [0x60, 0]], [[0x80, 0], [0xA0, 0]]] },
    { pool: 0x160000, head: [6, 20, 16], rows: [[[0x00, 0], [0x20, 0], [0x20, 1], [0x00, 1]], [[0x40, 0], [0x60, 0], [0x60, 1], [0x40, 1]],
      [[0x80, 0], [0xA0, 0], [0xA0, 1], [0x80, 1]]] }
  ];
  /** The tallest head (SKILL's head row). */
  Sprites.HEAD_H = 17;
  /** Hero k's still picture: { cvs, w, h, fx, fy, head: { x, w, h } } (the foot point at the bottom middle), or null. Made once. */
  Sprites.prototype.still = function (k) {
    this.stills = this.stills || [];
    if (this.stills[k] !== undefined) return this.stills[k];
    var s = STILLS[k], d = this.d;
    if (!s || s.pool + 0x100 > d.length || STILL_PAL + 90 > d.length) return (this.stills[k] = null);
    var W = s.rows[0].length * 8, H = s.rows.length * 8, cvs = document.createElement('canvas');
    cvs.width = W; cvs.height = H;
    var g = cvs.getContext('2d'), img = g.createImageData(W, H), px = img.data, t = new Uint8Array(64);
    s.rows.forEach(function (row, ry) {
      row.forEach(function (cell, rx) {
        t.fill(0);
        tile(d, s.pool + cell[0], t, 0, 0, 8, !!cell[1], false);
        for (var i = 0; i < 64; i++) {
          if (!t[i]) continue;
          var a = STILL_PAL + 30 * k + (t[i] - 1) * 2, v = d[a] | d[a + 1] << 8, m = ((ry * 8 + (i >> 3)) * W + rx * 8 + (i & 7)) * 4;
          px[m] = (v & 31) << 3 | (v & 31) >> 2; px[m + 1] = (v >> 5 & 31) << 3 | (v >> 5 & 31) >> 2;
          px[m + 2] = (v >> 10 & 31) << 3 | (v >> 10 & 31) >> 2; px[m + 3] = 255;
        }
      });
    });
    g.putImageData(img, 0, 0);
    return (this.stills[k] = { cvs: cvs, w: W, h: H, fx: W >> 1, fy: H, head: { x: s.head[0], w: s.head[1], h: s.head[2] } });
  };
  SOM.Sprites = Sprites;
})();
