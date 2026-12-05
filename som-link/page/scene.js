/* The launcher's backdrop: the Dual's launcher (Dual 0.5, its menu loads it as ../link/scene.js) and, since Link 0.18, the
 * Link's start screen (the user: "Link also needs the themed launcher like dual has with the pixel tree"). One file for both:
 * it lives in the Link's page, and the Dual's build copies the page in. The user asked for "a pixel art scene for the launcher, like how Wario, Shantae, and
 * Castlevania have. Make it themed like Secret of Mana, so probably a giant tree like the boxart and promo arts". Of the
 * first try they said "Keep the art style within the SNES limits of pixels", and of the box art, "you can't really see the
 * top of the tree". So this is the giant tree's mossy trunk, filling the middle and running out of the top, under hanging
 * leaves. Its roots are in a pool, jungle is on either side, and light falls through the canopy. It is our own pixel art,
 * drawn here; nothing comes from the game.
 * Within what a SNES could show:
 *   - 224 lines (the menu's canvas), no smoothing;
 *   - 15-bit colour (5 bits a channel). Each layer and sprite set uses one palette of at most 15 colours and a clear one,
 *     7 palettes in all (PALS);
 *   - the light shafts are colour maths: a fixed colour added to the layers beneath, in windows set line by line;
 *   - the pool's reflection ripples by a per-line scroll (as HDMA does), cycled through 8 steps;
 *   - the motes, dust, falling leaves and butterflies are small sprites; the near leaves are a layer in front of them.
 * tests/scenecheck.py checks the colours: every pixel is a palette colour, or one plus a shaft's fixed colour.
 *   MScene.draw(ctx, W, H, t)   t: the menu's tick (20 a second; the menu draws the scene 10 times a second). The layers
 *   are built once per size. MScene.limits() gives the palettes and the shafts' colours, for the test. */
(function () {
  var PALS = {
    back:  [[1, 4, 5], [2, 6, 7], [3, 9, 8], [5, 12, 9], [8, 15, 9], [12, 19, 10], [18, 23, 12], [24, 27, 16], [30, 30, 22]],
    tree:  [[3, 3, 3], [5, 5, 4], [7, 8, 5], [10, 11, 7], [13, 14, 9], [17, 18, 11], [21, 22, 14],       // the bark
            [4, 7, 3], [6, 10, 3], [9, 14, 4], [13, 18, 5], [18, 22, 7], [24, 26, 10]],               // the moss
    water: [[1, 4, 6], [2, 6, 9], [4, 9, 12], [6, 13, 15], [9, 17, 18], [14, 22, 21], [21, 27, 25], [28, 31, 28]],
    front: [[1, 2, 2], [1, 4, 2], [3, 7, 3], [5, 10, 4], [8, 14, 5], [12, 18, 6], [17, 23, 8],
            [26, 6, 7], [31, 13, 10], [31, 22, 14], [30, 27, 10]],                                    // the flowers
    motes: [[10, 22, 18], [18, 31, 24], [27, 31, 28], [31, 31, 31]],
    leaf:  [[14, 18, 5], [22, 18, 5], [27, 23, 8]],
    fly:   [[3, 4, 8], [6, 14, 28], [14, 24, 31], [28, 30, 31]]
  };
  var ADD = [[3, 3, 1], [5, 5, 2]];                    // the shafts' fixed colours: the outer window, the inner
  var RGB = [[0, 0, 0]], CSS = [''], LUM = [0], P = {};   // index -> 5-bit colour; 0 is clear
  function c8(v) { return (v << 3) | (v >> 2); }
  Object.keys(PALS).forEach(function (k) {
    P[k] = PALS[k].map(function (c) {
      RGB.push(c); CSS.push('rgb(' + c8(c[0]) + ',' + c8(c[1]) + ',' + c8(c[2]) + ')');
      LUM.push((0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]) / 31);
      return RGB.length - 1;
    });
  });
  P.bark = P.tree.slice(0, 7); P.moss = P.tree.slice(7); P.leaves = P.front.slice(0, 7); P.flower = P.front.slice(7);

  var seed = 1;
  function rnd() { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; }
  function hash(x, y, s) {
    var h = (Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263) + Math.imul(s | 0, 1442695041)) | 0;
    h = Math.imul(h ^ (h >>> 13), 1274126177); h ^= h >>> 16; return (h >>> 0) / 4294967296;
  }
  function noise(x, y, s) {
    var xi = Math.floor(x), yi = Math.floor(y), u = x - xi, v = y - yi;
    u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v);
    var a = hash(xi, yi, s), b = hash(xi + 1, yi, s), c = hash(xi, yi + 1, s), d = hash(xi + 1, yi + 1, s);
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
  }
  function fbm(x, y, s) { return 0.5 * noise(x, y, s) + 0.3 * noise(x * 2.03, y * 2.03, s + 1) + 0.2 * noise(x * 4.1, y * 4.1, s + 2); }
  function clamp(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
  var BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
  // a shade 0..1 to a ramp's colour, dithered only close to a step: a checker where two colours meet, as SNES art has it
  function shade(ramp, b, x, y) {
    var i = Math.floor(clamp(b) * (ramp.length - 1) + 0.5 + (BAYER[(y & 3) * 4 + (x & 3)] / 16 - 0.47) * 0.6);
    return ramp[i < 0 ? 0 : i >= ramp.length ? ramp.length - 1 : i];
  }
  function flat(ramp, b) { return ramp[Math.round(clamp(b) * (ramp.length - 1))]; }

  var S = null;                                      // the layers built for one size
  function build(W, H) {
    var gy = H - 30, tc = Math.round(W * 0.5), Wt = Math.max(104, Math.min(176, Math.round(W * 0.44)));
    var back = new Uint8Array(W * H), tree = new Uint8Array(W * H), front = new Uint8Array(W * H);
    function put(L, x, y, i) { x = Math.round(x); y = Math.round(y); if (x >= 0 && y >= 0 && x < W && y < H) L[y * W + x] = i; }
    // a leaf from (x0, y0), n long at angle a, w wide; its side toward the light lit, a midrib and veins on big ones
    function leaf(L, ramp, x0, y0, n, w, a, b, dith) {
      var ca = Math.cos(a), sa = Math.sin(a), l1 = 0.6 * sa - 0.8 * ca;
      var xa = Math.floor(Math.min(x0, x0 + ca * n) - w), xb = Math.ceil(Math.max(x0, x0 + ca * n) + w);
      var ya = Math.floor(Math.min(y0, y0 + sa * n) - w), yb = Math.ceil(Math.max(y0, y0 + sa * n) + w);
      for (var y = ya; y <= yb; y++) for (var x = xa; x <= xb; x++) {
        var dx = x - x0, dy = y - y0, t = dx * ca + dy * sa, s = -dx * sa + dy * ca;
        if (t < 0 || t > n) continue;
        var hw = w / 2 * Math.pow(Math.sin(Math.PI * Math.min(1, t / n * 0.92 + 0.08)), 0.75);
        if (Math.abs(s) > hw) continue;
        var v = b + 0.16 * (s > 0 ? l1 : -l1);
        if (w > 7 && Math.abs(s) < 0.7) v += 0.12;                                  // the midrib
        else if (w > 7 && (t + Math.abs(s) * 1.3) % 7 < 1) v -= 0.1;               // veins
        put(L, x, y, dith ? shade(ramp, v, x, y) : flat(ramp, v));
      }
    }
    // a mass of leaves: a dark core, then leaves over it, the shaded ones first and the lit ones (up and left) on top
    function cluster(L, ramp, cx, cy, r, base) {
      for (var y = Math.floor(cy - r); y <= cy + r; y++) for (var x = Math.floor(cx - r); x <= cx + r; x++) {
        var dx = (x - cx) / (r * 0.78), dy = (y - cy) / (r * 0.66);
        if (dx * dx + dy * dy <= 1) put(L, x, y, shade(ramp, base - 0.14 - 0.08 * dy, x, y));
      }
      var lv = [], n = Math.round(r * r / 5);
      for (var k = 0; k < n; k++) {
        var a = rnd() * Math.PI * 2, d = Math.sqrt(rnd()) * r, x0 = cx + Math.cos(a) * d, y0 = cy + Math.sin(a) * d * 0.75;
        lv.push([x0, y0, base + 0.24 * -((x0 - cx) * 0.6 + (y0 - cy) * 0.8) / r + 0.08 * (rnd() - 0.5), rnd() * Math.PI * 2, 4 + rnd() * 4]);
      }
      lv.sort(function (p, q) { return p[2] - q[2]; });
      lv.forEach(function (v) { leaf(L, ramp, v[0], v[1], v[4], v[4] * 0.6, v[3], v[2], false); });
    }
    // a root or a bough: discs along a curve, each lit from the upper left, grooves along it, moss on top where it lies
    function tube(L, x0, y0, x1, y1, x2, y2, r0, r1, sd) {
      var n = Math.ceil(Math.hypot(x1 - x0, y1 - y0) + Math.hypot(x2 - x1, y2 - y1));
      for (var s = 0; s <= n; s++) {
        var t = s / n, cx = (1 - t) * (1 - t) * x0 + 2 * t * (1 - t) * x1 + t * t * x2, cy = (1 - t) * (1 - t) * y0 + 2 * t * (1 - t) * y1 + t * t * y2;
        var tx = 2 * (1 - t) * (x1 - x0) + 2 * t * (x2 - x1), ty = 2 * (1 - t) * (y1 - y0) + 2 * t * (y2 - y1), tl = Math.hypot(tx, ty) || 1;
        var r = r0 + (r1 - r0) * Math.pow(t, 0.7);
        for (var dy = -Math.ceil(r); dy <= r; dy++) for (var dx = -Math.ceil(r); dx <= r; dx++) {
          if (dx * dx + dy * dy > r * r) continue;
          var X = Math.round(cx + dx), Y = Math.round(cy + dy), nx = dx / r, ny = dy / r, perp = (dx * -ty + dy * tx) / tl / r;
          var g = Math.sin(perp * 7 + sd);                                             // the grooves along it
          var b = 0.08 + 0.66 * clamp(-0.45 * nx - 0.8 * ny + 0.25) + 0.1 * g + 0.08 * (noise(X * 0.3, Y * 0.3, sd) - 0.5);
          if (Y >= gy) b *= 0.6;                                                       // wet, in the pool
          var moss = ny < -0.2 && g > -0.4 && fbm(X * 0.08, Y * 0.08, sd + 3) > 0.45 && Y < gy;
          put(L, X, Y, g < -0.8 ? shade(P.bark, b * 0.4, X, Y) : moss ? shade(P.moss, b * 0.95, X, Y) : shade(P.bark, b, X, Y));
        }
      }
    }

    // ---- the far layer: light through the canopy, brightest high up and to the left, dim toward the forest floor
    var lx = tc - W * 0.2;
    function far(x, y) { var g = Math.exp(-((x - lx) * (x - lx) + (y + 10) * (y + 10) * 2.5) / (2 * 110 * 110)); return 0.42 - 0.36 * y / gy + 0.55 * g; }
    for (var y = 0; y < H; y++) for (var x = 0; x < W; x++) back[y * W + x] = shade(P.back, far(x, y), x, y);
    seed = 5;                                                                          // far trunks, paler the farther
    for (var k = 0; k < 14; k++) {
      var fx = rnd() * W, fw = 3 + rnd() * 10, near = rnd();
      if (Math.abs(fx - tc) < Wt * 0.45) continue;
      for (y = 0; y < gy; y++) {
        var cx = fx + 4 * Math.sin(y * 0.015 + k), ww = fw * (1 + 1.2 * Math.exp((y - gy) / 12));
        for (x = Math.ceil(cx - ww / 2); x <= cx + ww / 2; x++)
          put(back, x, y, shade(P.back, 0.34 - 0.24 * near - 0.12 * y / gy + 0.16 * clamp(-(x - cx) / (ww / 2 + 0.01)), x, y));
      }
    }
    [0.8, 0.66, 0.52].forEach(function (f, di) {                                       // leaves at three depths, thickest high up
      seed = 9 + di;
      var n = Math.round(W * H / (1900 - di * 450));
      for (var k2 = 0; k2 < n; k2++) {
        var bx = rnd() * W, by = Math.pow(rnd(), 1.5) * gy * 0.85, r = 6 + rnd() * 9;
        cluster(back, P.back, bx, by, r, far(bx, by) * f - 0.04 * di);
      }
    });
    seed = 15;                                                                         // undergrowth along the far bank
    for (var u2 = -8; u2 < W + 8; u2 += 9 + rnd() * 8) cluster(back, P.back, u2, gy - 8 - rnd() * 10, 8 + rnd() * 6, 0.16);

    // ---- the tree: a trunk wider than the menu, flaring to its roots, twisted ridges of bark under moss
    function half(y) { return Wt / 2 * (1 + 0.95 * Math.exp((y - gy) / 22) + 0.25 * Math.exp(-y / 30)); }
    function mid(y) { return tc + 5 * Math.sin(y * 0.017 + 1) + 2 * Math.sin(y * 0.047); }
    // two great boughs leaving the trunk high up, off into the leaves
    [-1, 1].forEach(function (s) {
      var y0 = 46, x0 = mid(y0) + s * half(y0) * 0.45;
      tube(tree, x0, y0, x0 + s * 50, y0 - 26, x0 + s * (90 + W * 0.08), -30, 15, 10, 40 + s);
    });
    // the roots first, so they grow out from behind the trunk's flare: buttresses arching out and down into the pool,
    // the far ones first
    var roots = [];
    seed = 31;
    for (k = 0; k < 4; k++) [-1, 1].forEach(function (s) {
      var y0 = gy - 70 + 15 * k + 6 * rnd(), x0 = mid(y0) + s * (half(y0) - 16);
      var x2 = x0 + s * (48 + 20 * k + 14 * rnd()), y2 = gy + 2 + 6 * k + 4 * rnd();
      roots.push([x0, y0, x0 + s * (30 + 14 * k), y0 + 4 + 2 * k, x2, y2, 14 - 1.6 * k + 3 * rnd(), 2.5, 50 + k * 3 + s]);
    });
    roots.sort(function (p, q) { return p[5] - q[5]; });
    roots.forEach(function (r) { tube(tree, r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8]); });
    for (y = 0; y < gy + 5; y++) {
      var m = mid(y), h = half(y);
      var xl = m - h - 16 * (fbm(y * 0.035, 0.5, 21) - 0.5), xr = m + h + 16 * (fbm(y * 0.035, 7.5, 22) - 0.5);
      var c = (xl + xr) / 2, hh = (xr - xl) / 2;
      var depth = Math.min(1, (y + 10) / 80) * (1 - 0.45 * Math.exp((y - gy) / 30));    // the canopy's shade high up, the base's low down
      for (x = Math.ceil(xl); x <= xr; x++) {
        var uu = Math.max(-1, Math.min(1, (x - c) / hh));
        var lit = clamp(-0.5 * uu + 0.7 * Math.sqrt(1 - uu * uu));                         // a round trunk, lit from the upper left
        // the bark's folds: long ridges twisting up the trunk, closer toward its edges; a fold's left face catches the light
        var phi = Math.asin(uu) * 13 + y * 0.022 + 2.2 * fbm(x * 0.03, y * 0.006, 23) * Math.PI, q = Math.sin(phi);
        var b = (0.06 + 0.72 * lit) * (0.5 + 0.5 * depth) + 0.16 * Math.cos(phi) + 0.06 * q + 0.1 * (noise(x * 0.4, y * 0.1, 24) - 0.5);
        var i;
        if (q < -0.78) i = shade(P.bark, b * 0.35, x, y);                                   // a crevice
        else if (fbm(x * 0.07, y * 0.018, 31) + 0.18 * lit + 0.22 * q > 0.78) i = shade(P.moss, b * 0.95, x, y);   // moss along the folds
        else i = shade(P.bark, b, x, y);
        put(tree, x, y, i);
      }
    }
    seed = 91;                                                                         // moss and stones along its foot, at the water
    for (x = tc - half(gy) * 1.1; x < tc + half(gy) * 1.1; x += 10 + rnd() * 22) if (rnd() < 0.7) cluster(tree, P.moss, x, gy + 1 + rnd() * 3, 3 + rnd() * 4, 0.22 + 0.25 * rnd());
    // the banks either side of the pool: moss on top, dark earth beneath
    for (x = 0; x < W; x++) {
      var e2 = Math.min(x, W - 1 - x), wb = W * 0.2;
      if (e2 > wb) continue;
      var top = gy - 8 + Math.round(30 * Math.pow(e2 / wb, 2.2)) + Math.round(1.5 * Math.sin(x * 0.4));
      for (y = Math.max(0, top); y < H; y++) {
        var dd = y - top;
        put(tree, x, y, dd < 2 ? shade(P.moss, 0.62 - 0.2 * dd, x, y) : dd < 4 ? shade(P.moss, 0.3, x, y) : shade(P.bark, 0.18 - 0.1 * Math.min(1, dd / 20) + 0.12 * (noise(x * 0.3, y * 0.3, 60) - 0.5), x, y));
      }
    }

    // ---- the near leaves: the canopy hanging over the top, vines, broad leaves and ferns in the bottom corners
    function corner(x) { return Math.pow(Math.abs(2 * x / W - 1), 3); }
    seed = 71;
    for (x = -10; x < W + 10; x += 9 + rnd() * 7) {
      var cy2 = -6 + rnd() * 10 + corner(x) * 34, r2 = 10 + rnd() * 7 + corner(x) * 10;
      for (y = 0; y < cy2; y++) for (var xx = Math.floor(x - r2); xx <= x + r2; xx++) put(front, xx, y, shade(P.leaves, 0.1, xx, y));
      cluster(front, P.leaves, x, cy2, r2, 0.36 + 0.1 * rnd());
    }
    seed = 81;
    for (k = 0; k < 9; k++) {                                                          // vines down from the canopy
      var vx = W * (0.08 + 0.84 * rnd()), vlen = 30 + rnd() * 60, v0 = 10 + corner(vx) * 30;
      for (y = Math.round(v0); y < v0 + vlen; y++) {
        var vxx = vx + 2 * Math.sin(y * 0.07 + k * 2);
        put(front, vxx, y, P.leaves[2]);
        if ((y + k) % 6 === 0) leaf(front, P.leaves, vxx, y, 4 + rnd() * 2, 3, Math.PI / 2 + ((y >> 1) % 2 ? 0.8 : -0.8), 0.5, false);
      }
      if (k % 3 === 0) flower(vx + 2 * Math.sin((v0 + vlen) * 0.07 + k * 2), v0 + vlen + 2);
    }
    function flower(x, y) {
      [[0, -1], [-1, 0], [1, 0], [0, 1]].forEach(function (d) { put(front, x + d[0], y + d[1], P.flower[1]); });
      put(front, x + 1, y + 1, P.flower[0]); put(front, x, y, P.flower[3]); put(front, x - 1, y - 1, P.flower[2]);
    }
    function frond(x0, y0, x1, y1, x2, y2, len, b) {                                  // a fern: a stem and leaflets along it
      var n = Math.ceil(Math.hypot(x1 - x0, y1 - y0) + Math.hypot(x2 - x1, y2 - y1));
      for (var s = 0; s <= n; s++) {
        var t = s / n, px = (1 - t) * (1 - t) * x0 + 2 * t * (1 - t) * x1 + t * t * x2, py = (1 - t) * (1 - t) * y0 + 2 * t * (1 - t) * y1 + t * t * y2;
        var tx = 2 * (1 - t) * (x1 - x0) + 2 * t * (x2 - x1), ty = 2 * (1 - t) * (y1 - y0) + 2 * t * (y2 - y1), a = Math.atan2(ty, tx);
        put(front, px, py, flat(P.leaves, b - 0.1));
        if (s % 3 === 0 && t > 0.08) {
          var ll = len * (1 - t * 0.8);
          leaf(front, P.leaves, px, py, ll, Math.max(2, ll * 0.32), a - 1.0, b, false);
          leaf(front, P.leaves, px, py, ll, Math.max(2, ll * 0.32), a + 1.0, b - 0.06, false);
        }
      }
    }
    [[-0.35, 70, 26, 0.36], [-0.8, 84, 30, 0.46], [-1.25, 74, 26, 0.4], [-0.05, 56, 20, 0.3]].forEach(function (l, j) {   // broad leaves, bottom left
      leaf(front, P.leaves, -12 + j * 7, H + 6, l[1], l[2], l[0], l[3], true);
    });
    flower(Math.round(W * 0.04) + 28, H - 46); flower(Math.round(W * 0.04) + 40, H - 34);
    frond(W + 4, H + 2, W - 30, H - 70, W - 90, H - 62, 12, 0.46);                    // ferns, bottom right
    frond(W + 4, H + 4, W - 20, H - 40, W - 70, H - 20, 10, 0.4);
    frond(W - 10, H + 4, W - 16, H - 60, W - 44, H - 92, 11, 0.5);
    frond(-4, H - 2, 30, H - 52, 74, H - 44, 9, 0.36);                                  // and one bottom left

    // ---- put the layers together: the far layer, the tree, then the shafts' colour maths over both
    var comp = new Int32Array(W * H);
    for (var p = 0; p < W * H; p++) { var ci = RGB[tree[p] || back[p]]; comp[p] = ci[0] << 10 | ci[1] << 5 | ci[2]; }
    var shafts = [[0.06, 9], [0.3, 16], [0.56, 8], [0.74, 12]];
    function span(sh, y) { var x0 = W * sh[0] - 30 + y * 0.42, w = sh[1] + y * 0.05; return [x0, x0 + w]; }
    shafts.forEach(function (sh) {
      for (var y = 0; y < gy; y++) {
        var sp = span(sh, y), w = sp[1] - sp[0];
        for (var x = Math.ceil(sp[0]); x < sp[1]; x++) {
          if (x < 0 || x >= W) continue;
          var inner = x >= sp[0] + w * 0.3 && x < sp[1] - w * 0.3, a = ADD[inner ? 1 : 0], v = comp[y * W + x];
          comp[y * W + x] = Math.min(31, (v >> 10) + a[0]) << 10 | Math.min(31, (v >> 5 & 31) + a[1]) << 5 | Math.min(31, (v & 31) + a[2]);
        }
      }
    });
    // ---- the pool: the scene above mirrored, darker with depth, rippled by a per-line scroll; 8 steps of it
    var wh = H - gy, waters = [];
    for (var ph = 0; ph < 8; ph++) {
      var wc = document.createElement('canvas'); wc.width = W; wc.height = wh;
      var wx = wc.getContext('2d'), wd = wx.createImageData(W, wh);
      for (y = gy; y < H; y++) {
        var dpt = (y - gy) / wh, off = Math.round(1.6 * Math.sin(y * 0.9 + ph * Math.PI / 4) * (0.4 + dpt)), my = gy - 1 - (y - gy) * 2;
        for (x = 0; x < W; x++) {
          if (tree[y * W + x]) continue;
          var sx = Math.max(0, Math.min(W - 1, x + off)), v2 = comp[Math.max(0, my) * W + sx];
          var lum = (0.3 * (v2 >> 10) + 0.59 * (v2 >> 5 & 31) + 0.11 * (v2 & 31)) / 31;
          var wi = flat(P.water, 0.06 + 0.8 * lum * (1 - 0.45 * dpt));
          if ((y === gy && lum > 0.3) || ((x * 7 + y * 13 + ph * 5) % 41 === 0 && lum > 0.5)) wi = P.water[Math.min(7, P.water.indexOf(wi) + 2)];   // glints
          var cc = RGB[wi], o = ((y - gy) * W + x) * 4;
          wd.data[o] = c8(cc[0]); wd.data[o + 1] = c8(cc[1]); wd.data[o + 2] = c8(cc[2]); wd.data[o + 3] = 255;
        }
      }
      wx.putImageData(wd, 0, 0); waters.push(wc);
    }
    function canvasOf(get) {
      var cv = document.createElement('canvas'); cv.width = W; cv.height = H;
      var x2 = cv.getContext('2d'), d = x2.createImageData(W, H);
      for (var p2 = 0; p2 < W * H; p2++) { var c3 = get(p2); if (!c3) continue; d.data[p2 * 4] = c8(c3[0]); d.data[p2 * 4 + 1] = c8(c3[1]); d.data[p2 * 4 + 2] = c8(c3[2]); d.data[p2 * 4 + 3] = 255; }
      x2.putImageData(d, 0, 0); return cv;
    }
    return { W: W, H: H, gy: gy, tc: tc, Wt: Wt, shafts: shafts, span: span, waters: waters,
             base: canvasOf(function (p3) { var v3 = comp[p3]; return [v3 >> 10, v3 >> 5 & 31, v3 & 31]; }),
             front: canvasOf(function (p3) { return front[p3] ? RGB[front[p3]] : null; }) };
  }

  function dot(ctx, i, x, y) { ctx.fillStyle = CSS[i]; ctx.fillRect(Math.round(x), Math.round(y), 1, 1); }
  window.MScene = {
    limits: function () { return { pals: PALS, adds: ADD }; },
    draw: function (ctx, W, H, t) {
      if (!S || S.W !== W || S.H !== H) S = build(W, H);
      ctx.drawImage(S.base, 0, 0);
      ctx.drawImage(S.waters[(t >> 2) & 7], 0, S.gy);
      var M = P.motes;
      // dust drifting down in the shafts, there only while in the light
      S.shafts.forEach(function (sh, k) {
        for (var j = 0; j < 4; j++) {
          var y = 8 + ((t * 0.3 + k * 53 + j * 71) % (S.gy - 16)), sp = S.span(sh, y), x = sp[0] + ((j * 0.37 + k * 0.21) % 1) * (sp[1] - sp[0]) + Math.sin(t * 0.06 + j) * 2;
          if (x >= sp[0] && x < sp[1] && (t + j * 7 + k * 3) % 36 < 26) dot(ctx, M[2], x, y);
        }
      });
      // mana motes rising up the trunk from the pool, twinkling
      for (var p = 0; p < 16; p++) {
        seed = 101 + p * 13;
        var life = 140 + Math.floor(rnd() * 90), f = ((t + Math.floor(rnd() * life)) % life) / life;
        var px = Math.round(S.tc + (rnd() - 0.5) * S.Wt * 1.8 + Math.sin(t * 0.05 + p) * 4), py = Math.round(S.gy - 4 - rnd() * 8 - f * S.gy * 0.85);
        var tw = (t + p * 7) % 24 < 4;
        if (f < 0.1 || f > 0.9) dot(ctx, M[0], px, py);
        else if (p % 3 === 0) { dot(ctx, M[1], px - 1, py); dot(ctx, M[1], px + 1, py); dot(ctx, M[1], px, py - 1); dot(ctx, M[1], px, py + 1); dot(ctx, tw ? M[3] : M[2], px, py); }
        else dot(ctx, tw ? M[3] : M[1], px, py);
      }
      // leaves falling from the canopy, turning over as they go
      var L = P.leaf;
      for (var k = 0; k < 3; k++) {
        seed = 300 + k * 17;
        var span = H + 30, fy = (t * 0.22 + rnd() * span) % span - 10, fx = rnd() * W + Math.sin(t * 0.05 + k * 2) * 10;
        if ((t >> 3) % 2) { dot(ctx, L[2], fx, fy); dot(ctx, L[1], fx + 1, fy); dot(ctx, L[0], fx + 2, fy + 1); }
        else { dot(ctx, L[2], fx, fy); dot(ctx, L[1], fx, fy + 1); dot(ctx, L[0], fx + 1, fy + 2); }
      }
      // two butterflies over the near leaves, wings beating
      var F = P.fly;
      for (var b = 0; b < 2; b++) {
        var bx = Math.round(W * (b ? 0.88 : 0.1) + 22 * Math.sin(t * 0.013 + b * 3) + 7 * Math.sin(t * 0.051 + b)), by = Math.round(S.gy - 34 + 12 * Math.sin(t * 0.021 + b * 2) + 3 * Math.sin(t * 0.09));
        dot(ctx, F[0], bx, by); dot(ctx, F[0], bx, by + 1);
        if (((t >> 1) + b) % 2) { ctx.fillStyle = CSS[F[1]]; ctx.fillRect(bx - 2, by - 1, 2, 2); ctx.fillRect(bx + 1, by - 1, 2, 2); dot(ctx, F[2], bx - 2, by - 1); dot(ctx, F[2], bx + 2, by - 1); dot(ctx, F[3], bx - 1, by + 1); dot(ctx, F[3], bx + 1, by + 1); }
        else { dot(ctx, F[1], bx - 1, by - 1); dot(ctx, F[1], bx + 1, by - 1); dot(ctx, F[2], bx - 1, by - 2); dot(ctx, F[2], bx + 1, by - 2); }
      }
      ctx.drawImage(S.front, 0, 0);
    }
  };
})();
