/* hint.js - "where next": the story step from the event flags, and the way there through the game's doors.
 * SOM.Hint(rom) works from the player's own ROM (nothing from the game ships); the steps are hints.js.
 *   step(flags)            the first step of SOM.HINTS not done: flags = the 256 event flags at $7E:CF00 (low nibble counts)
 *   route(map, targets)    the fewest doors from a map to any target map: [map, ..., target], or null (Flammie, the cannon)
 *   exitsTo(map, next)     how to leave a map for the next one: [{cell: trigger value} | {x, y} (a person, tiles)]
 *   setters(map, f, flags) where on a map the step's flag is moved on now: people present ({x, y} tiles) and trigger cells
 *   raises(ev, f, flags)   whether an event run now would raise flag f (its IFs on the flags followed)
 *   tbase(map)             the map's first trigger value: map cells from it up are triggers, in either layer
 * The formats are som-decomp's (docs/cutscene-engine.md) and this project's (RAM-MAP.md, "Door records", "Trigger lists"),
 * checked in Python first: som-dual/tools/re/eventflags.py, hintroute.py.
 */
(function () {
  'use strict';
  var SOM = window.SOM = window.SOM || {};

  // the event commands' lengths (the text rule apart): som-decomp's table, checked by decoding every event to its end
  var LEN = new Uint8Array(0x50);
  (function () {
    var i;
    for (i = 0; i < 0x50; i++) LEN[i] = 1;
    for (i = 0x10; i < 0x30; i++) LEN[i] = 2;
    [0x30, 0x31, 0x32, 0x33, 0x34, 0x36, 0x37, 0x42, 0x43].forEach(function (o) { LEN[o] = 3; });
    [0x38, 0x3B, 0x3C].forEach(function (o) { LEN[o] = 2; });
    [0x39, 0x3A, 0x48, 0x49, 0x4A, 0x4B, 0x4C, 0x4D, 0x4E].forEach(function (o) { LEN[o] = 4; });
    [0x35, 0x3D, 0x3E, 0x3F, 0x44, 0x45, 0x46, 0x47, 0x4F].forEach(function (o) { LEN[o] = 1; });
    LEN[0x40] = 5; LEN[0x41] = 5;
  })();

  function Hint(rom) {
    this.d = rom.d;
    this.steps = (SOM.HINTS || []).map(function (s) { return { n: s.n, f: parseInt(s.f, 16), v: parseInt(s.v, 16), at: s.at, line: s.line, to: s.to }; });
    this.ops = {}; this.evInfo = {}; this.exitCache = {}; this.routeCache = {};
  }
  Hint.prototype.w = function (o) { return this.d[o] | this.d[o + 1] << 8; };
  Hint.prototype.step = function (flags) {
    for (var i = 0; i < this.steps.length; i++) { var s = this.steps[i]; if ((flags[s.f] & 15) < s.v) return s; }
    return null;
  };
  Hint.prototype.opLen = function (o) {
    var d = this.d, op = d[o];
    if (op >= 0x50) {
      var n = 0;
      for (;;) {
        var c = d[o + n];
        if (c === 0x7D) { n++; while (d[o + n] !== 0x7E && o + n < d.length) n++; n++; }
        else if (c >= 0x50) n += (c === 0x57 || c === 0x59 || c === 0x5A || c === 0x5C) ? 2 : 1;
        else return n;
      }
    }
    if (op === 0x2D) { var a = d[o + 1]; return a === 5 || a === 6 || (a >= 0x80 && a < 0x90) ? 4 : 2; }
    return LEN[op];
  };
  /** An event's commands: [[op, operand offset]]: ids below 0x400 in bank $C9, the rest in $CA, by word tables. */
  Hint.prototype.evOps = function (ev) {
    if (this.ops[ev]) return this.ops[ev];
    var base = ev < 0x400 ? 0x090000 : 0x0A0000, i = ev & 0x3FF, p = this.w(base + 2 * i);
    var n = i < 0x3FF ? this.w(base + 2 * (i + 1)) : p + 2, out = [], a = p, guard = 0;
    while (a < n && guard++ < 4096) { var o = base + a, ln = this.opLen(o); out.push([this.d[o], o + 1]); a += ln; }
    this.ops[ev] = out;
    return out;
  };
  /** What an event can do, through its calls and jumps: the maps it sends the party to, the flags it writes. */
  Hint.prototype.ev = function (ev) {
    if (this.evInfo[ev]) return this.evInfo[ev];
    var info = { maps: {}, flags: {} }, seen = {}, self = this;
    this.evInfo[ev] = info;
    (function walk(e) {
      if (seen[e] || e >= 0x800) return;
      seen[e] = 1;
      self.evOps(e).forEach(function (c) {
        var op = c[0], a = c[1];
        if (op >= 0x18 && op < 0x1C) info.maps[self.doorMap((op & 3) << 8 | self.d[a])] = 1;
        else if ((op >= 0x10 && op < 0x18) || (op >= 0x20 && op < 0x28)) walk((op & 7) << 8 | self.d[a]);
        else if (op === 0x29 || op === 0x2A || op === 0x30) info.flags[self.d[a]] = 1;
      });
    })(ev);
    return info;
  };
  Hint.prototype.doorMap = function (n) { return this.w(0x083000 + 4 * n) & 0x1FF; };
  Hint.prototype.header = function (m) { return 0x080000 + this.w(0x087000 + 2 * m); };
  Hint.prototype.tbase = function (m) { return 0xC0 - (this.d[this.header(m) + 3] & 3); };
  /** The map's trigger list: [[trigger value, word]]: after the entry event (header byte 3 bit 2), a word per value. */
  Hint.prototype.triggers = function (m) {
    var a = this.w(0x084000 + 2 * m), b = this.w(0x084000 + 2 * (m + 1));
    if (!(b > a && b - a < 0x400)) return [];
    var first = this.d[this.header(m) + 3] & 4 ? 1 : 0, tb = this.tbase(m), out = [];
    for (var k = a, i = 0; k < b; k += 2, i++) if (i >= first) out.push([tb + i - first, this.w(0x080000 + k)]);
    return out;
  };
  /** The map's object records: people, chests, bosses, each with its flag range, tile and event. */
  Hint.prototype.records = function (m) {
    var hp = this.header(m) - 0x080000, end = this.w(0x087000 + 2 * (m + 1)), out = [];
    for (var k = hp + 8; k + 8 <= end && out.length < 64; k += 8) {
      var o = 0x080000 + k, d = this.d;
      out.push({ flag: d[o], lo: d[o + 1] >> 4, hi: d[o + 1] & 15, x: d[o + 2] & 0x7F, y: d[o + 3] & 0x7F, obj: d[o + 5], ev: (d[o + 6] | d[o + 7] << 8) & 0xFFF });
    }
    return out;
  };
  /** The ways off a map: {to: [{cell: v} | {x, y, obj}]} (a trigger cell, or a record whose event moves the party: a
   *  person's talk, or a monster's fall, as every boss's: obj under 0x80). */
  Hint.prototype.exits = function (m) {
    if (this.exitCache[m]) return this.exitCache[m];
    var out = {}, self = this;
    function add(to, how) { if (to === m) return; (out[to] = out[to] || []).push(how); }
    this.triggers(m).forEach(function (t) {
      var x = t[1];
      if (x >= 0x800 && x < 0xC00) add(self.doorMap(x - 0x800), { cell: t[0] });
      else if (x < 0x800) Object.keys(self.ev(x).maps).forEach(function (d) { add(+d, { cell: t[0] }); });
    });
    this.records(m).forEach(function (r) {
      if (r.ev && r.ev < 0x800) Object.keys(self.ev(r.ev).maps).forEach(function (d) { add(+d, { x: r.x, y: r.y, obj: r.obj }); });
    });
    this.exitCache[m] = out;
    return out;
  };
  Hint.prototype.route = function (src, targets) {
    var key = src + '>' + targets.join(',');
    if (key in this.routeCache) return this.routeCache[key];
    var tset = {}, prev = {}, q = [src], r = null;
    targets.forEach(function (t) { tset[t] = 1; });
    if (tset[src]) r = [src];
    prev[src] = -1;
    for (var qi = 0; !r && qi < q.length && qi < 600; qi++) {
      var m = q[qi], ex = this.exits(m);
      for (var d in ex) {
        d = +d;
        if (d in prev) continue;
        prev[d] = m;
        if (tset[d]) { r = [d]; while (prev[r[0]] !== -1) r.unshift(prev[r[0]]); break; }
        q.push(d);
      }
    }
    this.routeCache[key] = r;
    return r;
  };
  Hint.prototype.exitsTo = function (m, next) { return this.exits(m)[next] || []; };
  /** Would the event, run now, raise flag f above its value in flags? Its IFs on the flags (0x42 f lo|hi) are checked as the
   *  event goes, with its own writes so far (a false IF skips the next command); command 00 and goto 000 end it; a call runs
   *  and comes back. The scan goes on past a goto too: a question's answers are a row of gotos (Potos's old man, 11A: one
   *  of three leads to 10 = B), so each is a way the event can go. Without this, everyone present who ever writes the flag
   *  counted: in Potos at 10 = 3 the arrow could point at the old man (who only moves it at A) instead of the elder. */
  Hint.prototype.raises = function (ev, f, flags) {
    var self = this, d = this.d, start = flags[f] & 15, seen = {};
    function run(e, fl, depth) {
      if (e >= 0x800 || depth > 16 || seen[e]) return false;
      seen[e] = 1;
      var ops = self.evOps(e), skip = false;
      for (var i = 0; i < ops.length; i++) {
        var op = ops[i][0], a = ops[i][1];
        if (skip) { skip = false; continue; }
        if (op === 0x42) { var v = fl[d[a]] & 15; skip = v < d[a + 1] >> 4 || v > (d[a + 1] & 15); continue; }
        if (op === 0) return false;
        if (op === 0x29 || op === 0x2A || op === 0x30) {
          var k = d[a], nv = op === 0x30 ? d[a + 1] & 15 : ((fl[k] & 15) + (op === 0x29 ? 1 : 15)) & 15;
          if (k === f && nv > start) return true;
          fl = Array.prototype.slice.call(fl);
          fl[k] = (fl[k] & 0xF0) | nv;
        } else if ((op >= 0x10 && op < 0x18) || (op >= 0x20 && op < 0x28)) {
          var t = (op & 7) << 8 | d[a];
          if (t === 0) { if (op < 0x18) return false; continue; }
          if (run(t, fl, depth + 1)) return true;
        }
      }
      return false;
    }
    return run(ev, flags, 0);
  };
  /** On the step's own map: the people there now, and the trigger cells, whose event run now would move the step's flag on
   *  (raises). If none would (a guard this doesn't follow), every one present that writes the flag, as Link 0.3 did. */
  Hint.prototype.setters = function (m, f, flags) {
    var self = this, now = [], any = [];
    this.records(m).forEach(function (r) {
      if (!r.ev || r.ev >= 0x800 || !self.ev(r.ev).flags[f]) return;
      var v = flags[r.flag] & 15;
      if (r.lo > v || v > r.hi) return;
      (self.raises(r.ev, f, flags) ? now : any).push({ x: r.x, y: r.y });
    });
    this.triggers(m).forEach(function (t) {
      if (t[1] < 0x800 && self.ev(t[1]).flags[f]) (self.raises(t[1], f, flags) ? now : any).push({ cell: t[0] });
    });
    return now.length ? now : any;
  };
  SOM.Hint = Hint;
})();
