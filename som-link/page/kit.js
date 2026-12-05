/* kit.js - Secret of Mana's look, drawn from the player's ROM (rom.js): the game's letters, its text window (the player's
 * own Window Edit style: frame and see-through dither), the HUD's digits, and bars in the HUD's colours.
 * Coordinates are game pixels: the page draws at the game's own scale, and the canvas is scaled up by CSS.
 * Colours by letter, as the family's pages have them: w white, y gold, g grey, r red, n green, b blue, o orange.
 */
(function () {
  'use strict';
  var SOM = window.SOM;
  var CSS = { w: '#f8f8f8', y: '#f8d048', g: '#9c9ca4', r: '#f86858', n: '#88e070', b: '#88b8f8', o: '#f8a040', k: '#101014', l: '#d0d0d8' };
  /* The windows' colours. GREY (the default since 0.5, the user's word: "The blue is too harsh, let's theme it more like
   * Chrono Trigger DS with grey"): a cool grey fill on a dark grey backdrop (0.11; 0.5-0.10's went to near black: the user,
   * Dec 2, "In grey mode, background should be a darker grey not black"); BLUE: 0.4's, the game's own window blue. The
   * frame's shape is still the player's Window Edit style; only its middle tone follows the theme. */
  /* foe, boss (Link 0.24 / Dual 0.31): the fight card's windows, the theme's own a step darker and see-through as the
   * game's windows are (the user: "enemy health bars currently have black backgrounds. Let's make them somewhat transparent
   * instead like how the ingame text boxes are handled, just a little darker so it can be clearly seen"); until then they
   * were near-opaque fills, rgba(36,36,42,0.97) and the boss's rgba(96,16,24,0.97), and MAP didn't show through. */
  var THEMES = {
    grey: { top: 'rgba(92,92,104,0.92)', bot: 'rgba(40,40,48,0.92)', bdTop: '#36363e', bdBot: '#26262c', mid: [136, 136, 148], plain: 'rgba(60,60,70,0.9)', well: '#3a3a42',
      foe: ['rgba(62,62,72,0.76)', 'rgba(24,24,30,0.76)'], boss: ['rgba(116,28,38,0.78)', 'rgba(54,10,16,0.78)'] },
    blue: { top: 'rgba(32,64,176,0.88)', bot: 'rgba(8,24,96,0.88)', bdTop: '#0c1c58', bdBot: '#040a24', mid: [120, 128, 168], plain: 'rgba(16,40,120,0.85)', well: '#3a3a52',
      foe: ['rgba(20,40,124,0.76)', 'rgba(4,12,56,0.76)'], boss: ['rgba(116,28,38,0.78)', 'rgba(54,10,16,0.78)'] }
  };
  var theme = THEMES.grey;
  SOM.setTheme = function (name) { theme = THEMES[name] || THEMES.grey; SOM.themeName = THEMES[name] ? name : 'grey'; };
  /** A theme's named fill ('foe', 'boss'): [top, bottom], for box()'s fill. */
  SOM.themeFill = function (k) { return theme[k]; };
  SOM.themeName = 'grey';

  /** The drawn stand-in, before a ROM is read: system letters at the game's size, a plain box. */
  function Plain() { this.css = CSS; }
  Plain.prototype.text = function (g, s, x, y, c) {
    g.fillStyle = CSS[c] || c || CSS.w; g.font = '10px monospace'; g.textBaseline = 'top';
    g.fillText(String(s), x, y);
    return String(s).length * 7;
  };
  Plain.prototype.width = function (s) { return String(s).length * 7; };
  Plain.prototype.box = function (g, x, y, w, h) {
    g.fillStyle = theme.plain; g.fillRect(x, y, w, h);
    g.strokeStyle = '#d8d8e0'; g.lineWidth = 1; g.strokeRect(x + 1.5, y + 1.5, w - 3, h - 3);
  };
  Plain.prototype.backdrop = function (g, x, y, w, h) { g.fillStyle = theme.bdBot; g.fillRect(x, y, w, h); };
  Plain.prototype.logo = function () { return null; };
  Plain.prototype.digits = function (g, s, x, y) { return this.text(g, s, x, y, 'w'); };
  SOM.Plain = Plain;

  function canvas(w, h) { var c = document.createElement('canvas'); c.width = w; c.height = h; return c; }

  /** The kit: everything the page draws with, built once from the ROM. */
  function Kit(rom) {
    this.rom = rom; this.css = CSS;
    this.glyphs = {};            // colour -> canvas with every glyph 0x80-0xFF in a row (8 x 12 each)
    // each glyph's ink columns, for the tight spacing: left (first column with ink) and adv (one past the last)
    this.adv = new Uint8Array(256); this.left = new Uint8Array(256);
    for (var c = 0x80; c < 0x100; c++) {
      var gl = rom.glyph(c), right = 0, left = 8;
      for (var y = 0; y < 12; y++) for (var x = 0; x < 8; x++) if (gl[y] >> (7 - x) & 1) { right = Math.max(right, x + 1); left = Math.min(left, x); }
      this.adv[c] = right; this.left[c] = left < right ? left : 0;
    }
    this.adv[0x80] = 4;
    this.style = -1; this.frame = null;
    this.hud = null;
  }
  Kit.prototype.glyphSheet = function (color) {
    var key = color, sh = this.glyphs[key];
    if (sh) return sh;
    sh = canvas(128 * 8, 12);
    var g = sh.getContext('2d'), img = g.createImageData(128 * 8, 12), col = hex(CSS[color] || color), sh2 = shade(col);
    for (var c = 0; c < 128; c++) {
      var gl = this.rom.glyph(0x80 + c);
      for (var y = 0; y < 12; y++) for (var x = 0; x < 8; x++) {
        if (!(gl[y] >> (7 - x) & 1)) continue;
        var o = (y * 128 * 8 + c * 8 + x) * 4;
        // the game's letters are lit on top, a touch darker below (its text tiles shade the lower rows)
        var cc = y >= 6 && y < 9 ? sh2 : col;
        img.data[o] = cc[0]; img.data[o + 1] = cc[1]; img.data[o + 2] = cc[2]; img.data[o + 3] = 255;
      }
    }
    g.putImageData(img, 0, 0);
    return (this.glyphs[key] = sh);
  };
  /** Where a letter goes: [the glyph's x from the pen, the pen's step]. Not tight: 8 a letter, as the game spaces them.
   *  Tight: by each letter's ink, both sides trimmed, its ink one past the pen and two clear of the next letter's; a space
   *  4 (a gap of 6 between words). 0.8 trimmed the right side only, so a narrow letter kept its gap on the left and split
   *  its word ("L INA", "Temp le") while a 3-px space ran words together ("firstroom"). A string's ink still runs from
   *  x + 1 to x + width - 2. */
  Kit.prototype.step = function (code, tight) {
    if (!tight) return [0, 8];
    if (code === 0x80 || code < 0) return [0, 4];
    return [1 - this.left[code], this.adv[code] - this.left[code] + 2];
  };
  /** Draws s at (x, y) in the game's letters (tight: by each letter's ink). Returns the width drawn. Letters the font
   *  hasn't are left as a gap. */
  Kit.prototype.text = function (g, s, x, y, color, tight) {
    s = String(s);
    var sh = this.glyphSheet(color || 'w'), cx = x | 0;
    for (var i = 0; i < s.length; i++) {
      var code = SOM.code(s[i]);
      if (code < 0) code = 0x80;
      var st = this.step(code, tight);
      if (code !== 0x80) g.drawImage(sh, (code - 0x80) * 8, 0, 8, 12, cx + st[0], y | 0, 8, 12);
      cx += st[1];
    }
    return cx - x;
  };
  Kit.prototype.width = function (s, tight) {
    s = String(s);
    if (!tight) return s.length * 8;
    var n = 0;
    for (var i = 0; i < s.length; i++) n += this.step(SOM.code(s[i]), true)[1];
    return n;
  };

  /** The text window: the player's Window Edit style ($7E:A24E picks the frame tiles at $D2:D080 + 128 n), lit as the
   *  game lights it. Its inside is the game's see-through dither over a dark blue. */
  Kit.prototype.setStyle = function (n) {
    n = n & 7;
    if (n === this.style && this.frame && this.frameTheme === theme) return;
    this.style = n; this.frameTheme = theme;
    var base = 0x12D080 + n * 128, r = this.rom, pal = [null, [24, 24, 32], theme.mid, [240, 240, 248]];
    var t = canvas(32, 8), g = t.getContext('2d'), img = g.createImageData(32, 8);
    [0, 1, 2, 3].forEach(function (k) {                 // corner, top edge, bottom edge, side
      var px = r.tile2(base + k * 16);
      for (var i = 0; i < 64; i++) {
        var p = pal[px[i]]; if (!p) continue;
        var o = ((i >> 3) * 32 + k * 8 + (i & 7)) * 4;
        img.data[o] = p[0]; img.data[o + 1] = p[1]; img.data[o + 2] = p[2]; img.data[o + 3] = 255;
      }
    });
    g.putImageData(img, 0, 0);
    this.frame = t;
  };
  Kit.prototype.box = function (g, x, y, w, h, fill) {
    if (!this.frame || this.frameTheme !== theme) this.setStyle(this.style < 0 ? 0 : this.style);
    x |= 0; y |= 0; w |= 0; h |= 0;
    var grd = g.createLinearGradient(0, y, 0, y + h), two = Array.isArray(fill);   // fill: one colour, or [top, bottom]
    grd.addColorStop(0, two ? fill[0] : fill || theme.top); grd.addColorStop(1, two ? fill[1] : fill || theme.bot);
    g.fillStyle = grd; g.fillRect(x + 3, y + 3, w - 6, h - 6);
    var f = this.frame;
    // corners (the tile is the top-left one; the others are it flipped), edges stretched along their length
    g.save();
    g.drawImage(f, 0, 0, 8, 8, x, y, 8, 8);
    g.translate(x + w, y); g.scale(-1, 1); g.drawImage(f, 0, 0, 8, 8, 0, 0, 8, 8); g.restore();
    g.save(); g.translate(x, y + h); g.scale(1, -1); g.drawImage(f, 0, 0, 8, 8, 0, 0, 8, 8); g.restore();
    g.save(); g.translate(x + w, y + h); g.scale(-1, -1); g.drawImage(f, 0, 0, 8, 8, 0, 0, 8, 8); g.restore();
    for (var xx = x + 8; xx < x + w - 8; xx += 8) {
      var ww = Math.min(8, x + w - 8 - xx);
      g.drawImage(f, 8, 0, ww, 8, xx, y, ww, 8);
      g.save(); g.translate(0, y + h); g.scale(1, -1); g.drawImage(f, 8, 0, ww, 8, xx, 0, ww, 8); g.restore();
    }
    for (var yy = y + 8; yy < y + h - 8; yy += 8) {
      var hh = Math.min(8, y + h - 8 - yy);
      g.drawImage(f, 24, 0, 8, hh, x, yy, 8, hh);
      g.save(); g.translate(x + w, 0); g.scale(-1, 1); g.drawImage(f, 24, 0, 8, hh, 0, yy, 8, hh); g.restore();
    }
  };
  /** The page's backdrop: the window colour, darker, as the game's menus sit on it. */
  Kit.prototype.backdrop = function (g, x, y, w, h) {
    var grd = g.createLinearGradient(0, y, 0, y + h);
    grd.addColorStop(0, theme.bdTop); grd.addColorStop(1, theme.bdBot);
    g.fillStyle = grd; g.fillRect(x, y, w, h);
  };
  /** The HUD's digits (2bpp at 0x127F80: 0-9 then '/'), in the HUD's cream and orange. */
  Kit.prototype.digits = function (g, s, x, y) {
    if (!this.hud) {
      var c = canvas(11 * 8, 8), gg = c.getContext('2d'), img = gg.createImageData(88, 8), pal = [null, [16, 16, 16], [224, 152, 0], [248, 240, 224]];
      for (var d = 0; d < 11; d++) {
        var px = this.rom.tile2(0x127F80 + d * 16);
        for (var i = 0; i < 64; i++) {
          var p = pal[px[i]]; if (!p) continue;
          var o = ((i >> 3) * 88 + d * 8 + (i & 7)) * 4;
          img.data[o] = p[0]; img.data[o + 1] = p[1]; img.data[o + 2] = p[2]; img.data[o + 3] = 255;
        }
      }
      gg.putImageData(img, 0, 0);
      this.hud = c;
    }
    s = String(s); var cx = x | 0;
    for (var i2 = 0; i2 < s.length; i2++) {
      var k = s[i2] === '/' ? 10 : s.charCodeAt(i2) - 48;
      if (k >= 0 && k <= 10) g.drawImage(this.hud, k * 8, 0, 8, 8, cx, y | 0, 8, 8);
      cx += 7;
    }
    return cx - x;
  };
  /** A bar in the HUD's style: a dark well, the fill, a lighter top line. */
  Kit.prototype.bar = function (g, x, y, w, h, frac, col, trail) {
    x |= 0; y |= 0;
    g.fillStyle = '#080810'; g.fillRect(x, y, w, h);
    g.fillStyle = theme.well; g.fillRect(x, y, w, 1); g.fillRect(x, y + h - 1, w, 1);
    var fw = Math.max(0, Math.min(w - 2, Math.round((w - 2) * frac)));
    if (trail != null && trail > frac) { g.fillStyle = 'rgba(248,240,224,0.5)'; g.fillRect(x + 1, y + 1, Math.round((w - 2) * Math.min(1, trail)), h - 2); }
    g.fillStyle = col; g.fillRect(x + 1, y + 1, fw, h - 2);
    g.fillStyle = 'rgba(255,255,255,0.35)'; if (fw > 0) g.fillRect(x + 1, y + 1, fw, 1);
  };
  // the stand-in draws bars too (Link 0.23 / Dual 0.30): PARTY and MAP threw "kit.bar is not a function" when the game ran
  // with no ROM read (the Link's START without one; found by the romhack check, romhacks\SoMPlus 2.1 compatibility.md)
  Plain.prototype.bar = Kit.prototype.bar;
  // the quiet screen's logo: from the ROM (rom.js titleLogo, Link 0.13 / Dual 0.17), else the Dual's cut from the title
  Kit.prototype.logo = function () { return (this.rom && this.rom.titleLogo && this.rom.titleLogo()) || this.logoImg || null; };
  SOM.Kit = Kit;

  function hex(c) {
    if (Array.isArray(c)) return c;
    var m = /^#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(c);
    return m ? [parseInt(m[1], 16), parseInt(m[2], 16), parseInt(m[3], 16)] : [248, 248, 248];
  }
  function shade(c) { return [Math.round(c[0] * 0.78), Math.round(c[1] * 0.78), Math.round(c[2] * 0.82)]; }
})();
