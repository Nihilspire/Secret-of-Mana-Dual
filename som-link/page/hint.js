/* hint.js - "where next": the story step from the event flags, and the way there through the game's doors.
 * SOM.Hint(rom) works from the player's own ROM (nothing from the game ships); the steps are hints.js, the parts of the maps
 * ways.js.
 *   step(flags)            the first step of SOM.HINTS not done: flags = the 256 event flags at $7E:CF00 (low nibble counts)
 *   goal(step, flags)      what to do for it now: {f, to}: a switch or a scene on the way (its via), else the step itself
 *   way(o)                 the best way there from where the party stands: doors, the cannons, Flammie (see there)
 *   flood(map, ram, ..)    what the leader can walk to on this map, from the map in memory
 *   presses(map, flags)    what on a map moves its own bridges, stairs and doors now: a switch to step on or strike, an orb
 *   exits(map)             every way off a map, for MAP's marks: {to: [{cell: trigger value} | {x, y, obj}]}
 *   setters(map, f, flags) where on a map the flag is moved on now: people, trigger cells, switches in the walls
 *   raises(ev, f, flags)   whether an event run now would raise flag f
 *   leads(ev, flags)       where an event run now can take the party
 *   tbase(map)             the map's first trigger value: map cells from it up are triggers, in either layer
 * The formats are som-decomp's (docs/cutscene-engine.md) and this project's (RAM-MAP.md, "Door records", "Trigger lists",
 * "Where the party can walk"), checked in Python first: som-dual/tools/re/eventflags.py, hintroute.py.
 * Dual 0.67 / Link 0.41 (the hint audit): until then the way was the fewest doors from map to map, which could lead out of
 * a part of the map the party can't get to, and knew neither the cannons nor Flammie.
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

  /* Flags that say nothing about later: an area sets FD and FE as the party walks in (which region this is), FF is the
   * scenes' own counter. A check on one of them can go either way by the time the party is there. */
  var LOOSE = { 0xFD: 1, 0xFE: 1, 0xFF: 1 };
  // the event commands that skip the next one when what they ask isn't so: 42 a flag; the rest what the flags don't say (38 who
  // set the event off, 3B and 3C who is in the party, 49-4E somebody's record: a room's enemies all beaten)
  var IFS = { 0x38: 1, 0x3B: 1, 0x3C: 1, 0x42: 1, 0x49: 1, 0x4A: 1, 0x4B: 1, 0x4C: 1, 0x4D: 1, 0x4E: 1 };
  // the moves' costs: a door 1, a cannon 8, Flammie up and down 6; a way that isn't open now comes last
  var SHUT = 1000, CANNON = 8, SKY = 3, LINK = 0.1, PRESS = 0.3;

  /* The floor switches' flags in the big buildings (events 6F0 to 6F3): each building sets them again as the party walks in, so what
   * another map's stairs do with them can't be told from here. Every other flag a bridge or a rope hangs on lasts. */
  var FLOOR = { 0xA4: 1, 0xA5: 1, 0xA6: 1, 0xA7: 1 };

  function inRange(flags, c) { var v = flags[c[0]] & 15; return v >= c[1] && v <= c[2]; }
  function allIn(flags, row) { return row.c.every(function (c) { return inRange(flags, c); }); }
  function keys(o) { return Object.keys(o); }
  /** Flags changed on the way ({flag: value}): as a key (lasting: without the floor switches'), and the flags with them in. */
  function sig(ch, lasting) {
    return ch ? keys(ch).sort().map(function (f) { return lasting && FLOOR[f] ? '' : '/' + f + '=' + ch[f]; }).join('') : '';
  }
  function after(flags, ch) {
    if (!ch) return flags;
    var fl = new Uint8Array(256), k;
    for (k = 0; k < 256; k++) fl[k] = flags[k] & 15;
    for (k in ch) fl[k] = ch[k];
    return fl;
  }

  function Hint(rom) {
    function h(s) { return parseInt(s, 16); }
    /** A step's rows: [flag, lowest, highest, more flags so .., maps] -> {c: [[f, lo, hi], ..], to: maps}. */
    function rows(l) {
      return (l || []).map(function (r) {
        var o = { c: [], to: r[r.length - 1] };
        for (var i = 0; typeof r[i] === 'string'; i += 3) o.c.push([h(r[i]), h(r[i + 1]), h(r[i + 2])]);
        return o;
      });
    }
    this.rom = rom; this.d = rom.d;
    this.steps = (SOM.HINTS || []).map(function (s) {
      return { n: s.n, f: h(s.f), v: h(s.v), hi: s.hi ? h(s.hi) : 15, at: s.at, line: s.line, to: s.to, key: s.f + ':' + s.v,
        or: rows(s.or), need: rows(s['if']), via: rows(s.via) };
    });
    this.ops = {}; this.evInfo = {}; this.exitCache = {}; this.recCache = {}; this.trigCache = {}; this.wayCache = {}; this.regCache = {};
    this.epoch(new Uint8Array(256));
  }
  Hint.prototype.w = function (o) { return this.d[o] | this.d[o + 1] << 8; };

  // ------------------------------------------------------------------ the steps
  /** The first step not done: its flag short of v (or past hi), none of its `or` ranges true. One with an `if` is passed over
   *  until one of those is (the Ice Country, which can come before the Sandship or after it). */
  Hint.prototype.step = function (flags) {
    for (var i = 0; i < this.steps.length; i++) if (!this.done(this.steps[i], flags)) return this.steps[i];
    return null;
  };
  Hint.prototype.done = function (s, flags) {
    var v = flags[s.f] & 15;
    function on(r) { return allIn(flags, r); }
    return (v >= s.v && v <= s.hi) || s.or.some(on) || (s.need.length > 0 && !s.need.some(on));
  };
  /** What to do for a step now: the first of its `via` rows whose flag is in range (a switch to step on, a scene to see on the
   *  way), else its own flag on its own maps. */
  Hint.prototype.goal = function (s, flags) {
    for (var i = 0; i < s.via.length; i++) if (allIn(flags, s.via[i])) return { f: s.via[i].c[0][0], to: s.via[i].to, via: i };
    return { f: s.f, to: s.to, via: -1 };
  };

  // ------------------------------------------------------------------ the events
  Hint.prototype.opLen = function (o) {
    var d = this.d, op = d[o];
    if (op >= 0x50) return this.text(o)[0];
    if (op === 0x2D) { var a = d[o + 1]; return a === 5 || a === 6 || (a >= 0x80 && a < 0x90) ? 4 : 2; }
    return LEN[op];
  };
  /** A text command's length, and how many answers it offers (code 5A, one before each). */
  Hint.prototype.text = function (o) {
    var d = this.d, n = 0, k = 0;
    for (;;) {
      var c = d[o + n];
      if (c === 0x7D) { n++; while (d[o + n] !== 0x7E && o + n < d.length) n++; n++; }
      else if (c >= 0x50) { if (c === 0x5A) k++; n += (c === 0x57 || c === 0x59 || c === 0x5A || c === 0x5C) ? 2 : 1; }
      else return [n, k];
    }
  };
  /** An event's commands: [[op, operand offset, a question's answers]]: ids below 0x400 in bank $C9, the rest in $CA, by word
   *  tables. */
  Hint.prototype.evOps = function (ev) {
    if (this.ops[ev]) return this.ops[ev];
    var base = ev < 0x400 ? 0x090000 : 0x0A0000, i = ev & 0x3FF, p = this.w(base + 2 * i);
    var n = i < 0x3FF ? this.w(base + 2 * (i + 1)) : p + 2, out = [], a = p, guard = 0;
    while (a < n && guard++ < 4096) {
      var o = base + a, ln = this.opLen(o);
      out.push([this.d[o], o + 1, this.d[o] >= 0x50 ? this.text(o)[1] : 0]); a += ln;
    }
    this.ops[ev] = out;
    return out;
  };
  /** All an event could ever do, through its calls and jumps: the doors and landings it sends the party to (and their maps:
   *  the doors' only, for MAP's marks), the flags it writes. */
  Hint.prototype.ev = function (ev) {
    if (this.evInfo[ev]) return this.evInfo[ev];
    var info = { maps: {}, flags: {}, doors: {}, lands: {} }, seen = {}, self = this;
    this.evInfo[ev] = info;
    (function walk(e) {
      if (seen[e] || e >= 0x800) return;
      seen[e] = 1;
      self.evOps(e).forEach(function (c) {
        var op = c[0], a = c[1];
        if (op >= 0x18 && op < 0x1C) { var n = (op & 3) << 8 | self.d[a]; info.doors[n] = 1; info.maps[self.doorMap(n)] = 1; }
        else if (op === 0x1D && self.d[a] >= 0x20 && self.d[a] < 0x40) info.lands[self.flight(self.d[a])] = 1;
        else if ((op >= 0x10 && op < 0x18) || (op >= 0x20 && op < 0x28)) walk((op & 7) << 8 | self.d[a]);
        else if (op === 0x29 || op === 0x2A || op === 0x30) info.flags[self.d[a]] = 1;
      });
    })(ev);
    return info;
  };
  /** Runs an event as it would go now, from the flags given, as the game's interpreter does ($C1:E8D3): 00 ends it, in a call
   *  too; 02 comes back from the call (one deep: a second call forgets the first's place); a goto doesn't come back; a check that
   *  is false skips the next two bytes, with its own writes so far. After a question's text two bytes an answer, the way out
   *  first (two zeros: there is none): every one is tried. Gold asked for is taken to be there (0x37 sets flag 0F when it isn't).
   *  on('flag', f, value) hears of each write, on('end', null, flags changed, where to) of each way the event can end, where to
   *  being the last ['doors' | 'lands' | 'sky', number] on it; true from it stops the run, and is what play gives back. exact: the
   *  LOOSE flags are what they are (the table's test, which walks from map to map). */
  Hint.prototype.play = function (ev, flags, on, exact) {
    var self = this, d = this.d, left = 20000, seen = {};
    function copy(o) { var r = {}; for (var k in o) r[k] = o[k]; return r; }
    /** The command two bytes past the start of command i. */
    function past(ops, i) { var z = ops[i] ? ops[i][1] + 1 : 0; while (ops[i] && ops[i][1] - 1 < z) i++; return i; }
    /** From command i of event e; ret: [event, command] a 02 comes back to; ch: the flags changed; to: where it leads; who: which
     *  of the three may have set it off (a bit each). */
    function go(e, i, ret, ch, to, who) {
      for (;;) {
        var ops = self.evOps(e), c = ops[i];
        if (!left--) return false;
        if (!c || !c[0] || (c[0] === 2 && !ret)) return !!on('end', null, ch, to);
        i++;
        var op = c[0], a = c[1], k = d[a], jump = false;
        if (op === 2) { e = ret[0]; i = ret[1]; jump = true; }
        else if (op === 0x42 && (exact || !LOOSE[k] || k in ch)) {
          var v = (k in ch ? ch[k] : flags[k]) & 15;
          if (v < d[a + 1] >> 4 || v > (d[a + 1] & 15)) i = past(ops, i);
        } else if (op === 0x38 && k < 3) {           // was it hero k? One of them did
          if (!(who & 1 << k)) i = past(ops, i);
          else if (who !== 1 << k) {
            if (go(e, past(ops, i), ret, copy(ch), to, who & ~(1 << k))) return true;
            who = 1 << k;
          }
        } else if (IFS[op]) {                        // either way: first as if it were false
          if (go(e, past(ops, i), ret, copy(ch), to, who)) return true;
        } else if (op === 0x29 || op === 0x2A || op === 0x30) {
          var was = (k in ch ? ch[k] : flags[k]) & 15, nv = op === 0x30 ? d[a + 1] & 15 : (was + (op === 0x29 ? 1 : 15)) & 15;
          ch[k] = nv;
          if (on('flag', k, nv)) return true;
        } else if (op === 0x37) ch[0x0F] = 0;
        else if (op >= 0x18 && op < 0x1C) to = ['doors', (op & 3) << 8 | k];
        else if (op === 0x1D && k >= 0x20 && k < 0x40) to = ['lands', self.flight(k)];     // the cannons (1E gives a thing, 1F opens a ring)
        else if (op === 0x1C) { to = ['sky', k]; return !!on('end', null, ch, to); }     // up on Flammie: the event is over
        else if ((op >= 0x10 && op < 0x18) || (op >= 0x20 && op < 0x28)) {
          var t = (op & 7) << 8 | k;
          if (op >= 0x20) ret = [e, i];
          if (t < 0x800) { e = t; i = 0; jump = true; }
        } else if (c[2]) {                           // a question
          var n, z = i;
          for (n = 0; n < c[2]; n++, z = past(ops, z)) if (ops[z] && (ops[z][0] || (ops[z + 1] && ops[z + 1][0])) && go(e, z, ret, copy(ch), to, who)) return true;
          i = z;                                     // the last answer goes on here
        }
        if (jump) {
          var sig = e + '.' + i + '/' + ret + '|' + who + '|' + keys(ch).sort().map(function (f) { return f + '=' + ch[f]; }).join() + '|' + to;
          if (seen[sig]) return false;
          seen[sig] = 1;
        }
      }
    }
    return go(ev, 0, null, {}, null, 7);
  };
  /** Would the event, run now, raise flag f above its value in flags? (or, with any, give it another value at all) */
  Hint.prototype.raises = function (ev, f, flags, any) {
    var start = flags[f] & 15;
    return this.play(ev, flags, function (kind, k, v) { return kind === 'flag' && k === f && (any ? v !== start : v > start); });
  };
  /** Where an event, run now, can leave the party: {doors: {n: 1}, lands: {n: 1}}. ch: flags changed on the way there. */
  Hint.prototype.leads = function (ev, flags, ch) {
    this.epoch(flags);
    var memo = ev + sig(ch);
    if (this.leadMemo[memo]) return this.leadMemo[memo];
    var out = { doors: {}, lands: {}, sky: {} };
    this.play(ev, after(flags, ch), function (kind, k, v, to) { if (kind === 'end' && to) out[to[0]][to[1]] = 1; });
    return (this.leadMemo[memo] = out);
  };
  /** What was worked out from the flags holds while they do. */
  Hint.prototype.epoch = function (flags) {
    var k = this.flagsNow, same = !!k, i;
    for (i = 0; same && i < 256; i++) if (k[i] !== (flags[i] & 15)) same = false;
    if (same) return;
    k = this.flagsNow = new Uint8Array(256);
    for (i = 0; i < 256; i++) k[i] = flags[i] & 15;
    this.leadMemo = {}; this.edgeMemo = {}; this.setMemo = {}; this.pressMemo = {};
  };

  // ------------------------------------------------------------------ the maps
  Hint.prototype.doorMap = function (n) { return this.w(0x083000 + 4 * n) & 0x1FF; };
  /** The map of place n in the landing table (Flammie's landings and the cannons' alike). */
  Hint.prototype.landMap = function (n) { return this.w(0x067780 + 3 * n) & 0x1FF; };
  /** Where the cannons' flight n (command 1D) comes down, as a place in the landing table: $C6:7C80 has 4 bytes a flight, the world
   *  place it starts from and the one it ends at, x and y in 16ths of a cell; the table goes by quarters of the world, 16 cells each. */
  Hint.prototype.flight = function (n) {
    var x = this.d[0x067C82 + 4 * n] >> 4, y = this.d[0x067C83 + 4 * n] >> 4;
    return ((y & 12) | x >> 2) * 16 + (y & 3) * 4 + (x & 3);
  };
  Hint.prototype.header = function (m) { return 0x080000 + this.w(0x087000 + 2 * m); };
  Hint.prototype.tbase = function (m) { return 0xC0 - (this.d[this.header(m) + 3] & 3); };
  /** Flammie comes when the Drum is used here: header byte 4 bit 7, the game's own check ($C0:7291). */
  Hint.prototype.outside = function (m) { return !!(this.d[this.header(m) + 4] & 0x80); };
  /** The map's trigger words, the entry event's first where it has one (header byte 3 bit 2). */
  Hint.prototype.words = function (m) {
    var a = this.w(0x084000 + 2 * m), b = this.w(0x084000 + 2 * (m + 1)), out = [];
    if (b > a && b - a < 0x400) for (var k = a; k < b; k += 2) out.push(this.w(0x080000 + k));
    return out;
  };
  Hint.prototype.hasEntry = function (m) { return !!(this.d[this.header(m) + 3] & 4); };
  /** The event a map starts as the party walks in, or 0. */
  Hint.prototype.entry = function (m) { var w = this.hasEntry(m) ? (this.words(m)[0] || 0) & 0xFFF : 0; return w < 0x800 ? w : 0; };
  /** The map's trigger list: [[trigger value, word]]: after the entry event, a word per value. */
  Hint.prototype.triggers = function (m) {
    if (this.trigCache[m]) return this.trigCache[m];
    var first = this.hasEntry(m) ? 1 : 0, tb = this.tbase(m), out = [];
    this.words(m).forEach(function (w, i) { if (i >= first) out.push([tb + i - first, w]); });
    return (this.trigCache[m] = out);
  };
  /** The map's object records: people, chests, bosses, each with its flag range, tile, event and the way it faces (dir: 1 up, 2 right,
   *  3 left, 0 down). */
  Hint.prototype.records = function (m) {
    if (this.recCache[m]) return this.recCache[m];
    var hp = this.header(m) - 0x080000, end = this.w(0x087000 + 2 * (m + 1)), out = [];
    for (var k = hp + 8; k + 8 <= end && out.length < 64; k += 8) {
      var o = 0x080000 + k, d = this.d;
      out.push({ flag: d[o], lo: d[o + 1] >> 4, hi: d[o + 1] & 15, x: d[o + 2] & 0x7F, y: d[o + 3] & 0x7F, obj: d[o + 5], ev: (d[o + 6] | d[o + 7] << 8) & 0xFFF, dir: d[o + 4] >> 6 });
    }
    return (this.recCache[m] = out);
  };
  /** The story's switches in a map's walls (ways.js): [[x, y, event, the parts it can be struck from]]. */
  Hint.prototype.hits = function (m) { return (SOM.HITS && SOM.HITS[m]) || []; };
  /** The ways off a map: {to: [{cell: v} | {x, y, obj}]} (a trigger cell, or a record whose event moves the party: a
   *  person's talk, or a monster's fall, as every boss's: obj under 0x80). */
  Hint.prototype.exits = function (m) {
    if (this.exitCache[m]) return this.exitCache[m];
    var out = {}, self = this;
    function add(to, how) { if (to === m) return; (out[to] = out[to] || []).push(how); }
    this.triggers(m).forEach(function (t) {
      var x = t[1];
      if (x >= 0x800 && x < 0xC00) add(self.doorMap(x - 0x800), { cell: t[0] });
      else if (x < 0x800) keys(self.ev(x).maps).forEach(function (d) { add(+d, { cell: t[0] }); });
    });
    this.records(m).forEach(function (r) {
      if (r.ev && r.ev < 0x800) keys(self.ev(r.ev).maps).forEach(function (d) { add(+d, { x: r.x, y: r.y, obj: r.obj }); });
    });
    this.exitCache[m] = out;
    return out;
  };
  /** Everything on a map that can take the party somewhere (another part of it too): a door's cells, or the cells, people,
   *  switches and entry whose event does. */
  Hint.prototype.ways = function (m) {
    if (this.wayCache[m]) return this.wayCache[m];
    var self = this, out = [];
    function add(w, ev) {
      var e = self.ev(ev);
      if (keys(e.doors).length || keys(e.lands).length) { w.ev = ev; out.push(w); }
    }
    this.triggers(m).forEach(function (t) {
      if (t[1] >= 0x800 && t[1] < 0xC00) out.push({ cell: t[0], door: t[1] - 0x800 });
      else if (t[1] && t[1] < 0x800) add({ cell: t[0] }, t[1]);
    });
    this.records(m).forEach(function (r, i) { if (r.ev && r.ev < 0x800) add({ rec: i, x: r.x, y: r.y, obj: r.obj, r: r }, r.ev); });
    this.hits(m).forEach(function (h, i) { add({ hit: i, x: h[0], y: h[1] }, h[2]); });
    if (this.entry(m)) add({ entry: 1 }, this.entry(m));
    return (this.wayCache[m] = out);
  };
  Hint.prototype.here = function (r, flags) { return !!LOOSE[r.flag] || inRange(flags, [r.flag, r.lo, r.hi]); };
  /** On a map: the people there now, the trigger cells and the switches in the walls whose event run now would move flag f on
   *  (raises). If none would, those that would give it another value (the Water Seed: flag 90 goes from 2 to 1); if none of
   *  those either (a check this doesn't follow), every one present that writes the flag, as Link 0.3 did. */
  Hint.prototype.setters = function (m, f, flags) {
    this.epoch(flags);
    var self = this, now = [], other = [], any = [], memo = m + ':' + f;
    if (this.setMemo[memo]) return this.setMemo[memo];
    function add(ev, w) { if (self.ev(ev).flags[f]) (self.raises(ev, f, flags) ? now : self.raises(ev, f, flags, true) ? other : any).push(w); }
    this.records(m).forEach(function (r, i) { if (r.ev && r.ev < 0x800 && self.here(r, flags)) add(r.ev, { x: r.x, y: r.y, obj: r.obj, rec: i }); });
    this.triggers(m).forEach(function (t) { if (t[1] < 0x800) add(t[1], { cell: t[0] }); });
    this.hits(m).forEach(function (h, i) { add(h[2], { x: h[0], y: h[1], hit: i }); });
    return (this.setMemo[memo] = now.length ? now : other.length ? other : any);
  };

  /** The monsters that have to be beaten before a trigger square does what the story waits for: an event can ask about the record in
   *  slot i - 1 (the commands 49 to 4E, $C1:F1F1), as the Moogle Village's ways out do and the one after the shadows of the Test of
   *  Courage. Gives their slots (3 is the first after the party's). */
  Hint.prototype.guards = function (m, cell) {
    var self = this, d = this.d, out = [], seen = {}, t = this.triggers(m).filter(function (t) { return t[0] === cell && t[1] < 0x800; })[0];
    if (t) (function walk(e) {
      if (seen[e]) return;
      seen[e] = 1;
      self.evOps(e).forEach(function (c) {
        var i = d[c[1]];
        if (c[0] >= 0x49 && c[0] < 0x4F && i > 3 && i < 16 && out.indexOf(i - 1) < 0) out.push(i - 1);
        if (c[0] >= 0x10 && c[0] < 0x18) walk((c[0] & 7) << 8 | i);
      });
    })(t[1]);
    return out;
  };

  /** What a Crystal Orb waits for: { spirit, spell: its number, or -1 where any of the spirit's own three works (the Grand Palace's
   *  rooms) }, null where its event asks for none. The event calls one of 350 to 357 (23 5x), which turn the spirit's three into 1, 2
   *  or 3 in the flag 98 + x, anything else into 0, and then tests that flag (42 9x lh). The orb in the Fire Palace's lava basement asks
   *  twice; the first is the story's. */
  var ORB_ASKS = [['Gnome', 0x00], ['Undine', 0x06], ['Sylphid', 0x12], ['Salamando', 0x0C], ['Lumina', 0x28], ['Shade', 0x24], ['Luna', 0x18], ['Dryad', 0x1E]];
  Hint.prototype.orbAsks = function (m, rec) {
    var d = this.d, r = this.records(m)[rec], q = -1, v = -1;
    if (r) this.evOps(r.ev).forEach(function (c) {
      var a = c[1];
      if (q < 0 && c[0] === 0x23 && d[a] >= 0x50 && d[a] < 0x58) q = d[a] - 0x50;
      else if (q >= 0 && v < 0 && c[0] === 0x42 && d[a] === 0x98 + q) v = d[a + 1];
    });
    return q < 0 ? null : { spirit: ORB_ASKS[q][0], spell: v > 0 && v >> 4 === (v & 15) ? ORB_ASKS[q][1] + (v & 15) - 1 : -1 };
  };

  // ------------------------------------------------------------------ the parts of a map (ways.js)
  Hint.prototype.parts = function (m) { return (SOM.WAYS && SOM.WAYS[m]) || null; };
  /** The part of map m a door (col 0) or a landing (col 4) comes out in. */
  Hint.prototype.partOf = function (m, col, n) {
    var rows = this.parts(m);
    if (rows) for (var i = 0; i < rows.length; i++) if (rows[i][col].indexOf(n) >= 0) return i;
    return 0;
  };
  /** Whether part p of map m has a way or a setter in it. */
  Hint.prototype.holds = function (m, p, w) {
    var rows = this.parts(m);
    if (!rows || w.entry) return true;
    if (w.cell != null) return rows[p][1].indexOf(w.cell) >= 0;
    if (w.rec != null) return rows[p][2].indexOf(w.rec) >= 0;
    return this.hits(m)[w.hit].indexOf(p, 3) >= 0;
  };
  /** Whether part p of map m (any, with none named) has the squares that send the party back the way they came in: the way out of
   *  a house, a shop or a small room, which has no door record of its own. The game keeps the place they left ($C1:CBCF, the map at
   *  $7E:CE08) and puts it back when somebody steps on a square whose walk byte 1 has bit 4 ($C0:D688, $C0:BBD1). */
  Hint.prototype.backIn = function (m, p) { var l = SOM.BACKS && SOM.BACKS[m]; return !!l && (p == null || l.indexOf(p) >= 0); };
  /** The parts of map m from which something leads to door record n: where a way back through that door comes out. */
  Hint.prototype.doorParts = function (m, n) {
    var self = this, rows = this.parts(m), out = [];
    if (!rows) return [0];
    var ws = this.ways(m).filter(function (w) { return w.door === n || (w.ev && !w.entry && self.ev(w.ev).doors[n]); });
    rows.forEach(function (r, p) { if (ws.some(function (w) { return self.holds(m, p, w); })) out.push(p); });
    return out.length ? out : rows.map(function (r, p) { return p; });
  };
  /* The maps whose bridges, stairs and doors move with the flags (ways.js STATES): the Water Palace's hall, where the stairs come out
   * once somebody stands on the switch in the floor; the palaces' lit squares; the levers in Gaia's Navel. The parts above are such a
   * map's with everything out that ever is. Its state now says what is joined now, and what a switch would join. */
  Hint.prototype.states = function (m) { return (SOM.STATES && SOM.STATES[m]) || null; };
  /** The state of map m with these flags, ch changed: a 1 or a 0 for each of its conditions. */
  Hint.prototype.stateOf = function (m, flags, ch) {
    return this.states(m)[0].map(function (c) {
      var v = (ch && c[0] in ch ? ch[c[0]] : flags[c[0]]) & 15;
      return v >= c[1] && v <= c[2] ? 1 : 0;
    }).join('');
  };
  /** A state's regions in the form flood gives the live ones, with the doors that come out in each; null for a state the table
   *  hasn't. */
  Hint.prototype.stateRegs = function (m, s) {
    var memo = m + ':' + s, st = this.states(m), row = st && st[2][s];
    if (memo in this.regCache) return this.regCache[memo];
    function set(l) { var o = {}; l.forEach(function (k) { o[k] = 1; }); return o; }
    var out = row ? row[0].map(function (i) {
      var r = st[1][i];
      return { cells: set(r[0]), recs: set(r[1]), hits: set(r[2]), doors: r[3], back: r[4] ? [1] : [], lands: r[5] || [], stood: set(r[6] || []), links: [] };
    }) : null;
    if (out) out.falls = !!st[3];
    if (row && row[1]) row[1].forEach(function (l) {
      out[l[0]].links.push({ to: l[1], whip: !!(l[2] & 1) });
      if (!(l[2] & 2)) out[l[1]].links.push({ to: l[0], whip: !!(l[2] & 1) });
    });
    return (this.regCache[memo] = out);
  };
  /** Whether a way or a setter is in region g. */
  function inReg(g, w) { return !!(g.all || w.entry || (w.cell != null ? g.cells[w.cell] : w.rec != null ? g.recs[w.rec] != null : g.hits[w.hit] != null)); }
  /** Of a state's regions rs the one the party is in, by the region g they were in and w, the switch they have just set off: the one
   *  with that switch (or, where that is gone, the squares they set it off from), the most of what they had in reach, and the least
   *  besides. Where water falls one region can lie inside another, and at the switch they are in the smallest that has it. -1 for none. */
  Hint.prototype.mineOf = function (rs, g, w) {
    var b = -1, bn = 0;
    rs.forEach(function (r, i) {
      var at = w && (inReg(r, w) || r.stood[w.cell != null ? w.cell : w.hit]), n = 0, more = 0;
      ['cells', 'recs', 'hits'].forEach(function (l) { keys(r[l]).forEach(function (k) { if (g[l][k] != null) n++; else more++; }); });
      if (!at && !n) return;
      n = at && rs.falls ? 2000 - n - more : (at ? 1000 : 0) + n - more / 1000;
      if (n > bn) { bn = n; b = i; }
    });
    return b;
  };
  /** Whether the state of map m can be told from anywhere: its bridges and ropes hang on flags that last. */
  Hint.prototype.firm = function (m) { var st = this.states(m); return !!st && !st[0].some(function (c) { return FLOOR[c[0]]; }); };
  /** The flags such maps hang on that no step of the story is about: a lever, or an orb, on one map that opens the way on another
   *  (the rope up to the Dwarf Village comes down by the lever in Gaia's Navel). */
  Hint.prototype.bars = function () {
    if (this.barMemo) return this.barMemo;
    var self = this, out = {}, m;
    for (m in SOM.STATES || {}) if (this.firm(m)) this.states(m)[0].forEach(function (c) { out[c[0]] = 1; });
    this.steps.forEach(function (s) { delete out[s.f]; s.via.forEach(function (v) { delete out[v.c[0][0]]; }); });
    return (self.barMemo = out);
  };
  /** What on map m would put it in another state, or move a bridge or a rope on another map, set off now, with the flags ch changed
   *  already: [{w: the cell, person, thing or switch; ch: all the flags changed after it; state}]. Not what takes the party off
   *  the map: that is a way of its own. */
  Hint.prototype.presses = function (m, flags, ch) {
    this.epoch(flags);
    var self = this, st = this.states(m), bars = this.bars(), memo = m + sig(ch), out = [];
    if (this.pressMemo[memo]) return this.pressMemo[memo];
    var fl = after(flags, ch), now = st ? this.stateOf(m, flags, ch) : '';
    function add(w, ev) {
      var e = self.ev(ev).flags, seen = {};
      if (!(st && st[0].some(function (c) { return e[c[0]]; })) && !keys(e).some(function (f) { return bars[f]; })) return;
      self.play(ev, fl, function (kind, k, c, to) {
        if (kind !== 'end' || to) return;
        var all = {}, f, s = '', far = '';
        for (f in ch) all[f] = ch[f];
        for (f in c) if (!LOOSE[f]) all[f] = c[f];
        for (f in c) if (bars[f] && c[f] !== (fl[f] & 15)) far += f + '=' + c[f] + ' ';
        if (st) { s = self.stateOf(m, flags, all); if (!st[2][s]) return; }
        if ((s === now && !far) || seen[s + far]) return;
        seen[s + far] = 1; out.push({ w: w, ch: all, state: s });
      });
    }
    this.triggers(m).forEach(function (t) { if (t[1] && t[1] < 0x800) add({ cell: t[0] }, t[1]); });
    this.records(m).forEach(function (r, i) { if (r.ev && r.ev < 0x800 && self.here(r, fl)) add({ rec: i, x: r.x, y: r.y, obj: r.obj }, r.ev); });
    this.hits(m).forEach(function (h, i) { add({ hit: i, x: h[0], y: h[1] }, h[2]); });
    return (this.pressMemo[memo] = out);
  };
  /** The flags changed (on top of ch) once the party has walked into map m, where its entry event moves what its state hangs on: one
   *  set for each state that can come of it. */
  Hint.prototype.entered = function (m, flags, ch) {
    var self = this, en = this.entry(m), st = this.states(m), out = [], seen = {}, memo = 'in' + m + sig(ch);
    if (!en || !st || !st[0].some(function (c) { return self.ev(en).flags[c[0]]; })) return [ch];
    if (this.pressMemo[memo]) return this.pressMemo[memo];
    this.play(en, after(flags, ch), function (kind, k, c, to) {
      if (kind !== 'end' || to) return;
      var all = {}, f, s;
      for (f in ch) all[f] = ch[f];
      for (f in c) if (!LOOSE[f]) all[f] = c[f];
      s = self.stateOf(m, flags, all);
      if (!seen[s]) { seen[s] = 1; out.push(all); }
    });
    return (this.pressMemo[memo] = out.length ? out : [ch]);
  };

  /* What the leader can walk to on the map in memory: a list of regions, the leader's own first, then those a whip post, a rope or a
   * spring leads on to: {cells: {value: [[x, y, steps]]}, recs: {index: steps}, hits: {index: steps}, back: [[x, y, steps]] (the way
   * back, above), links: [{to: region, x, y, steps, whip, spring: the way it throws, as a record's dir}]}. ram is the page's copy ($7E at 0,
   * $7F at 0x10000), px, py the leader's place (+$02, +$04), bits its +$0B, fog a room walked on layer 2 alone.
   * The game's rule ($C0:D74F-$D88C, $01:BBE3): a square's metatile has 4 walk bytes ($7F:B800, layer 2's at $7F:BC00). Byte
   * 0's low 3 bits: 3 a wall, 1 or 2 a floor's level (the other level is stopped), 0 either, 4 to 7 the level stays; bit 3 puts
   * the walker on the other layer, once, until a square without it. Byte 2 $14 to $17 is a slanting wall, open at two edges; $38 to
   * $3F a current as strong as a waterfall's ($C0:D3DD: 3 or 4 px a frame), which nobody walks against, out of a square of it or into
   * one: down it, or across, a square on with it at each step, but where the way it runs is shut. On the few maps in ways.js' OVER a
   * walk goes on over the map's edge, as the game's own does.
   * What a weapon clears away (a wall with byte 1 = 0 and byte 2 not) counts as open. A trigger square works only on the layer the
   * walker is on as they step onto it: beside each Mana Seed the other layer has one of the way out's, which does nothing. Nobody
   * gets past the ones that shut the way on as they are stepped on (ways.js: the Ice Palace's hall). */
  var N = 128 * 128, sq = null, qu = null;
  var SLANT = [15, 15, 15, 15, 1 | 8, 2 | 4, 1 | 4, 2 | 8];              // by byte 2's low 3 bits: 1 right, 2 left, 4 down, 8 up
  var RUN = [3, 2, 1, 0];                                                // by its low 2 bits, the way the current runs, as spread counts the four ways: 0 right, 1 left, 2 down, 3 up
  // a spring (event 6F9): from its own square, the one it is walked into from, and the one it throws the party onto; by its record's dir
  var SPRING = [null, [0, 1, 0, -5], [-1, 0, 4, 0], [1, 0, -5, 0]];
  Hint.prototype.flood = function (m, ram, px, py, bits, fog) {
    var self = this, L = [], x, y, k, t, fl = ram.subarray(0xCF00, 0xD000), now = this.states(m), shuts, over = !!(window.SOM.OVER || {})[m];
    now = now && now[2][this.stateOf(m, fl)]; shuts = (now && now[2]) || [];
    function u16(a) { return ram[a] | ram[a + 1] << 8; }
    for (k = 0; k < 2; k++) {
      var w = u16(0xC0 + 4 * k) >> 4, h = u16(0xC2 + 4 * k) >> 4, at = 0x1B800 + 0x400 * k, b = new Uint8Array(256), e = new Uint8Array(256), o = new Uint8Array(256), c = new Int8Array(256);
      if (w > 128 || h > 128 || (fog && !k)) w = h = 0;
      for (t = 0; t < 256; t++) {
        var a = ram[at + 4 * t], a2 = ram[at + 4 * t + 2];
        b[t] = (a & 7) === 3 && !ram[at + 4 * t + 1] && a2 ? a & 0xF8 : a;
        c[t] = (a & 7) !== 3 && a2 >> 4 === 3 && a2 & 8 ? RUN[a2 & 3] : -1;                // the way a strong current there runs
        e[t] = c[t] >= 0 ? 15 - (1 << c[t]) : (a & 7) !== 3 && !(a & 8) && a2 >> 4 === 1 ? SLANT[a2 & 7] : 15;   // the edges it can be walked onto by
        o[t] = c[t] >= 0 ? 15 - (1 << (c[t] ^ 1)) : e[t];                                  // and off
      }
      L.push({ w: w, h: h, g: 0x10000 + u16(0xC8 + 2 * k), b: b, e: e, o: o, c: c });
    }
    if (!L[0].h && !L[1].h) return null;
    function byteAt(n, i, j) { var l = L[n]; return i >= 0 && j >= 0 && i < l.w && j < l.h ? l.b[ram[l.g + j * 128 + i]] : 3; }
    /** One step from a square, e the way: true and where it ends in `to` (layer, x, y, b3, level, the layer it comes from), or false. */
    var to = [0, 0, 0, 0, 0, 0];
    function step(l, i, j, b3, lv, e) {
      var q = L[l], v, tt;
      if (!(q.o[ram[q.g + j * 128 + i]] >> e & 1)) return false;
      i += e === 0 ? 1 : e === 1 ? -1 : 0; j += e === 2 ? 1 : e === 3 ? -1 : 0;
      if (over) { i = (i + q.w) % q.w; j = (j + q.h) % q.h; }
      v = byteAt(l, i, j); tt = v & 7;
      if (tt === 3 || (lv && (tt === 1 || tt === 2) && tt !== lv) || !(q.e[ram[q.g + j * 128 + i]] >> (e ^ 1) & 1)) return false;
      to[0] = v & 8 && !b3 ? 1 - l : l; to[1] = i; to[2] = j; to[3] = v & 8 ? 1 : 0; to[4] = v & 8 ? 0 : tt < 3 ? tt : lv; to[5] = l;
      return true;
    }
    function currentAt(n, i, j) { var l = L[n]; return l.c[ram[l.g + j * 128 + i]]; }
    if (!sq) { sq = new Uint8Array(N * 12); qu = new Int32Array(N * 12); }
    /** The steps to each square from the starts [[layer, x, y, level]], 0xFFFF where there's no way; .on, the same by the layer they are read on;
     *  .off, on a map walked over the edge of: the square (+ 1) the way there leaves the map by. */
    function spread(from) {
      var dist = new Uint16Array(N), on = dist.on = [new Uint16Array(N), new Uint16Array(N)], qh = 0, qt = 0, n = 0;
      var off = dist.off = over ? new Uint16Array(N) : null;
      dist.fill(0xFFFF); on[0].fill(0xFFFF); on[1].fill(0xFFFF); sq.fill(0);
      function push(l, i, j, b3, lv, d, was) {      // was: the layer they come from, read first; then their own
        var p = j * 128 + i, s = ((l * 2 + b3) * 3 + lv) * N + p;
        if (on[was][p] === 0xFFFF) on[was][p] = d;
        if (sq[s]) return;
        sq[s] = 1; qu[qt++] = s;
        if (dist[p] === 0xFFFF) { dist[p] = d; n++; }
        if (on[l][p] === 0xFFFF) on[l][p] = d;
      }
      from.forEach(function (f) { var v = byteAt(f[0], f[1], f[2]); if ((v & 7) !== 3) push(f[0], f[1], f[2], v & 8 ? 1 : 0, v & 8 ? 0 : (v & 7) > 2 ? f[3] || 0 : v & 7, 0, f[0]); });
      var end = qt, d = 1;                          // breadth first: `end` is where this many steps' squares stop
      while (qh < qt) {
        if (qh === end) { end = qt; d++; }
        var s = qu[qh++], p = s % N, st = (s - p) / N, lv = st % 3, b3 = ((st - lv) / 3) & 1, l = st >= 6 ? 1 : 0, i = p & 127, j = p >> 7;
        var c = ram[L[l].g + p], run = L[l].c[c], free = run >= 0 && step(l, i, j, b3, lv, run);        // free: the water takes them on
        if (shuts.length && dist[p] && shuts.indexOf(c) >= 0) continue;
        for (var e = 0; e < 4; e++) {
          if (!step(l, i, j, b3, lv, e)) continue;
          if (free && e !== run && currentAt(to[0], to[1], to[2]) === run && !step(to[0], to[1], to[2], to[3], to[4], run)) continue;
          if (off && dist[to[2] * 128 + to[1]] === 0xFFFF) off[to[2] * 128 + to[1]] = off[p] || (Math.abs(to[1] - i) + Math.abs(to[2] - j) > 1 ? p + 1 : 0);
          push(to[0], to[1], to[2], to[3], to[4], d, to[5]);
        }
      }
      return n ? dist : null;
    }
    function near(dist, i, j, r) {
      var best = 0xFFFF;
      for (var dy = -r; dy <= r; dy++) for (var dx = -r; dx <= r; dx++) {
        if (Math.abs(dx) + Math.abs(dy) > r || i + dx < 0 || j + dy < 0 || i + dx > 127 || j + dy > 127) continue;
        best = Math.min(best, dist[(j + dy) * 128 + i + dx]);
      }
      return best;
    }
    // the trigger cells, the whip posts and the ropes' two ends
    var tb = this.tbase(m), word = {}, cells = [], posts = [], up = [], down = [], backs = [];
    this.triggers(m).forEach(function (c) { word[c[0]] = c[1]; });
    for (k = 0; k < 2; k++) for (y = 0; y < L[k].h; y++) for (x = 0; x < L[k].w; x++) {
      var v = ram[L[k].g + y * 128 + x];
      if (ram[0x1B801 + 0x400 * k + 4 * v] & 16) backs.push([x, y, k]);
      if (v < tb) continue;
      cells.push([v, x, y, k]);
      (word[v] === 0x6D8 ? posts : word[v] === 0x780 ? up : word[v] === 0x781 ? down : []).push([x, y, k]);
    }
    var springs = this.records(m).filter(function (r) { return r.ev === 0x6F9 && SPRING[r.dir] && self.here(r, fl); });
    /** Whether the whip finds something to catch, swung from post p toward post q: 3 or 4 squares straight on stands a square whose event is
     *  6F8. Nearly always there; the one for the Grand Palace's right crossing rises only with the seventh orb. */
    function grips(p, q) {
      var l = L[p[2]], dx = q[0] - p[0], dy = q[1] - p[1], sx = Math.abs(dx) > Math.abs(dy) ? dx > 0 ? 1 : -1 : 0, sy = sx ? 0 : dy > 0 ? 1 : -1;
      return [3, 4].some(function (n) {
        var i = p[0] + n * sx, j = p[1] + n * sy, a = 0x1B800 + 0x400 * p[2] + 4 * ram[l.g + j * 128 + i];
        return i >= 0 && j >= 0 && i < l.w && j < l.h && ram[a + 2] === 0xF8 && ram[a + 3] === 0x6F;
      });
    }
    /* Where the posts, ropes and springs in reach lead: [[from, to, whip, reach, spring, lift]], from and to [x, y, layer]: all keep the party on
     * the layer they are on. A swing takes them 5 squares along the row or the column they stand in, past the other post or up to it:
     * 4 to 7 squares off that way and at most one aside, the nearest (a landing between two gaps can have the next gap's post beside
     * it). A rope leads to its other end in the same columns; one that runs out at the map's top goes on at the bottom. A spring
     * throws whoever walks into it from its one side, and nothing leads back; so does a lift (ways.js LIFTS). */
    function jumps(dist) {
      var out = [];
      function each(list, others, far, whip, r) {        // far: how far from p to q, 0 where p doesn't lead there
        list.forEach(function (p) {
          if (near(dist.on[p[2]], p[0], p[1], r) === 0xFFFF) return;
          var best = null, bd = 1e9;
          others.forEach(function (q) { var d = q[2] === p[2] ? far(p, q, Math.abs(p[0] - q[0]), Math.abs(p[1] - q[1])) : 0; if (d && d < bd) { bd = d; best = q; } });
          if (best && (!whip || grips(p, best))) out.push([p, best, whip, r]);
        });
      }
      function climb(way) { return function (p, q, dx) { var h = L[p[2]].h; return dx <= 1 ? ((q[1] - p[1]) * way + h) % h : 0; }; }
      each(posts, posts, function (p, q, dx, dy) { var o = Math.max(dx, dy); return Math.min(dx, dy) <= 1 && o >= 4 && o <= 7 ? dx + dy : 0; }, true, 1);
      each(up, down, climb(-1), false, 1);
      each(down, up, climb(1), false, 1);
      ((window.SOM.LIFTS || {})[m] || []).forEach(function (t) {
        cells.forEach(function (c) { if (c[0] === t[0] && dist.on[c[3]][c[2] * 128 + c[1]] < 0xFFFF) out.push([[c[1], c[2], c[3]], [t[1], t[2], c[3]], false, 1, 0, 1]); });
      });
      springs.forEach(function (r) {
        var s = SPRING[r.dir];
        for (var n = 0; n < 2; n++) if (near(dist.on[n], r.x + s[0], r.y + s[1], 0) < 0xFFFF) out.push([[r.x, r.y, n], [r.x + s[2], r.y + s[3], n], false, 1, r.dir]);
      });
      return out;
    }
    /** Whether a switch is in the wall there now: one that was struck can be floor since. */
    function struck(i, j) { return L.some(function (l, n) { var a = 0x1B800 + 0x400 * n + 4 * ram[l.g + j * 128 + i]; return i < l.w && j < l.h && (ram[a] & 7) === 3 && ram[a + 2] >> 4 === 15; }); }
    // the leader's square; the feet can be 8 px into a wall's top, or on the edge of a door
    var sx = px >> 4, sy = py >> 4, ln = bits >> 7 & 1, dist0 = null;
    [ln, 1 - ln].some(function (n) {
      return [[0, 0], [0, 1], [0, -1], [1, 0], [-1, 0], [0, 2]].some(function (o) {
        if ((byteAt(n, sx + o[0], sy + o[1]) & 7) === 3) return false;
        dist0 = spread([[n, sx + o[0], sy + o[1], bits & 3]]);      // on a bridge: the level they came with
        return !!dist0;
      });
    });
    if (!dist0) return null;
    var regs = [], dists = [dist0];
    for (var i = 0; i < dists.length; i++) {
      var ds = dists[i], reg = { cells: {}, recs: {}, hits: {}, back: [], links: [], dist: ds };
      backs.forEach(function (c) { var d = ds.on[c[2]][c[1] * 128 + c[0]]; if (d < 0xFFFF) reg.back.push([c[0], c[1], d]); });
      cells.forEach(function (c) { var d = ds.on[c[3]][c[2] * 128 + c[1]]; if (d < 0xFFFF) (reg.cells[c[0]] = reg.cells[c[0]] || []).push([c[1], c[2], d]); });
      this.records(m).forEach(function (r, q) { var d = near(ds, r.x, r.y, 3); if (d < 0xFFFF) reg.recs[q] = d; });
      this.hits(m).forEach(function (c, q) {        // from two squares off, or the third below: the skulls in Gaia's Navel, high up
        var d = Math.min(near(ds, c[0], c[1], 2), near(ds, c[0], c[1] + 3, 0)); if (d < 0xFFFF && struck(c[0], c[1])) reg.hits[q] = d;
      });
      jumps(ds).forEach(function (j) {
        var to = -1, p = j[0], q = j[1];
        for (var r = 0; to < 0 && r <= j[3]; r++) {        // the ground at the far end: its own square first, then those round it
          for (var z = 0; to < 0 && z < dists.length; z++) if (near(dists[z].on[q[2]], q[0], q[1], r) < 0xFFFF) to = z;
          for (var e = 0; to < 0 && dists.length < 12 && e < (r ? 4 * r : 1); e++) {
            var t = e % (r || 1), o = [[r - t, t], [-t, r - t], [t - r, -t], [t, t - r]][r ? e / r | 0 : 0], nd = spread([[q[2], q[0] + o[0], q[1] + o[1]]]);
            if (nd) { dists.push(nd); to = dists.length - 1; }
          }
        }
        if (to < 0 || to === i) return;
        var l = { to: to, x: p[0], y: p[1], steps: near(ds, p[0], p[1], 2), whip: j[2], spring: j[4] || 0, lift: j[5] || 0 }, old = null;
        if (ds.off && (y = ds.off[p[1] * 128 + p[0]])) l.off = [(y - 1) & 127, (y - 1) >> 7];
        reg.links.forEach(function (o) { if (o.to === to && o.whip === l.whip) old = o; });
        if (!old) reg.links.push(l); else if (l.steps < old.steps) { old.x = l.x; old.y = l.y; old.steps = l.steps; old.off = l.off; }
      });
      regs.push(reg);
    }
    return regs;
  };

  // ------------------------------------------------------------------ the way there
  /** The moves from a part of a map now: [{m, p, cost, kind: 'door' | 'cannon', w: the way, door: its record}]. One that isn't open
   *  now (nobody there, a check that says no) costs SHUT more, so it is taken only where nothing else gets there. */
  Hint.prototype.edges = function (m, has, flags, live, ch) {
    var self = this, out = [], fl = after(flags, ch);
    function door(n, w, c) { var t = self.doorMap(n); out.push({ m: t, p: self.partOf(t, 0, n), cost: c, kind: 'door', w: w, door: n }); }
    function land(n, w, c) { var t = self.landMap(n); out.push({ m: t, p: self.partOf(t, 4, n), cost: c, kind: 'cannon', w: w, land: n }); }
    this.ways(m).forEach(function (w) {
      if (!has(w)) return;
      if (w.door != null) { door(w.door, w, 1); return; }
      var e = self.ev(w.ev), now = self.leads(w.ev, flags, ch), shut = w.r && !self.here(w.r, fl) ? SHUT : 0, k;
      if (w.entry) { if (!live) for (k in now.doors) door(+k, w, 0.5); return; }        // it takes the party on as they walk in
      for (k in e.doors) door(+k, w, 1 + (now.doors[k] ? shut : SHUT));
      for (k in e.lands) land(+k, w, CANNON + (now.lands[k] ? shut : SHUT));
    });
    return out;
  };
  /* The best way to a goal. o: { map; regs: flood's regions, null while they aren't known (then everything on the map counts
   * as in reach); sky: on Flammie now; to: the goal's maps; f: its flag; flags; whip, drum: whether the party has them;
   * spots: where Flammie can land now, [{i: the landing record, map}]; back: {map, door}: the map the party came from, and the
   * door record that took them here }.
   * Gives null, or { maps: [map, .., the goal's]; kinds: how each is reached, ['door' | 'cannon' | 'fly']; at: true where the
   * goal is in reach here; ways: what to walk to first: the ways off to the next map, or here what moves the flag on; link: the
   * whip post or rope to take before that; press: the ways are switches that open the way on this map; spot: the landing, where
   * Flammie is the next move; shut: some of it isn't open now; guess: nothing led on from the regions in reach, so this is as if all of
   * the map were; cost; next: the map the first of them goes to (maps[1], or a room
   * the party is only taken through) }. */
  Hint.prototype.way = function (o) {
    var self = this, r = null;
    function go(regs, loose) {
      if (r && !r.shut) return;
      var o2 = {}, a; for (var k in o) o2[k] = o[k];
      o2.regs = regs; o2.loose = loose; a = self.find(o2);
      if (a) { a.loose = loose; a.guess = !!o.regs && !regs; }
      if (a && (!r || !a.shut)) r = a;
    }
    go(o.regs, false); go(o.regs, true);
    if (o.regs && !o.sky) go(null, true);            // the party is shut in, or the flood is wrong: as if all were in reach
    return r;
  };
  /* The search. Its nodes: the regions in reach now ('L', live); the regions of a map in a state (the party's own map, and any whose state
   * can be told: firm); else the parts of a map with everything out that ever is (loose: of every other map); Flammie's back.
   * With each the flags the switches on the way there have changed. */
  Hint.prototype.find = function (o) {
    this.epoch(o.flags);
    var self = this, flags = o.flags, regs = o.regs || [{ all: true, links: [] }], tset = {}, best = {}, open = [], done = {}, end = null;
    var st = o.regs && !o.sky ? this.states(o.map) : null, state = st ? this.stateOf(o.map, flags) : '';
    if (st && !st[2][state]) st = null;
    /** The way back out of the room the party is in, as edges gives the others: only the game's own memory knows where to. */
    function backs(g) {
      if (!o.back || !(g.all ? self.backIn(o.map) : (g.back || []).length)) return [];
      return self.doorParts(o.back.map, o.back.door).map(function (p) { return { m: o.back.map, p: p, cost: 1, kind: 'door', w: { back: 1 } }; });
    }
    /** The same for a room on the way there that something was set off in, by node n: back to where the route went in. (The Grand Palace's
     *  seventh orb stands in one.) Without that, in and out again is no way on. */
    function backOut(n) {
      var q = n, m;
      if (!n.k || n.m < 0 || !self.backIn(n.m, n.g ? null : n.p) || (n.g && !n.g.all && !(n.g.back || []).length)) return [];
      while (q.prev && q.e && (q.e.kind === 'link' || q.e.kind === 'press')) q = q.prev;
      if (!q.prev || q.prev.m < 0 || q.k === n.k || q.e.door == null || (q.e.w && q.e.w.entry)) return [];
      m = q.prev.m;
      return self.doorParts(m, q.e.door).map(function (p) { return { m: m, p: p, cost: 1, kind: 'door', w: { back: 1 }, from: q.e.door }; });
    }
    // the goal: what moves the flag on there, and the parts that hold it; every part where walking in does it, or nothing says which
    var aims = {};
    o.to.forEach(function (m) {
      var ss = self.setters(m, o.f, flags), rows = self.parts(m), n = rows ? rows.length : 1, p, any = false;
      if (self.entry(m) && self.raises(self.entry(m), o.f, flags)) ss = [];
      aims[m] = ss;
      for (p = 0; p < n; p++) if (ss.some(function (s) { return self.holds(m, p, s); })) { tset[m + ':' + p] = 1; any = true; }
      if (!any) for (p = 0; p < n; p++) tset[m + ':' + p] = 1;
    });
    var on = o.to.indexOf(o.map) >= 0 && !o.sky, mine = on ? this.setters(o.map, o.f, flags) : [];
    if (on) aims[o.map] = mine;
    function there(n) {
      if (!n.g) return !!tset[n.m + ':' + n.p];
      var ss = aims[n.m];
      return !!ss && (!ss.length || ss.some(function (s) { return inReg(n.g, s); }));
    }
    /** A node: {m, p: the part or region, s: the state, live, g: the region, ch, k: switches so far, cost, prev, e: the move there}. */
    function name(n) { return (n.m < 0 ? 'sky' : n.live ? 'L' + n.p : n.s != null ? n.m + '@' + n.s + '.' + n.p : n.m + ':' + n.p) + sig(n.ch, true); }
    function push(n) {
      n.key = name(n);
      if (done[n.key] || (best[n.key] && best[n.key].cost <= n.cost)) return;
      open.push(best[n.key] = n);
    }
    function step(n, m, p, cost, e, more) {
      var x = { m: m, p: p, s: null, live: false, g: null, ch: n && n.ch, k: n ? n.k : 0, cost: (n ? n.cost : 0) + cost, prev: n, e: e };
      for (var k in more) x[k] = more[k];
      push(x);
    }
    /** Where e, a door, a landing or the way back from node n, comes out on map e.m: the regions in the state the map is in then; the
     *  part where that can't be told. */
    function outs(n, e) {
      var t = e.m, own = t === o.map && st, l = [], ws = null;
      if (e.w && e.w.back) { var by = e.from != null ? e.from : o.back.door; ws = self.ways(t).filter(function (w) { return w.door === by || (w.ev && !w.entry && self.ev(w.ev).doors[by]); }); }
      if (own || (!o.loose && self.firm(t))) (own && !self.firm(t) ? [n.ch] : self.entered(t, flags, n.ch)).forEach(function (ch) {
        var s = self.stateOf(t, flags, ch);
        (self.stateRegs(t, s) || []).forEach(function (g, i) {
          if (e.door != null ? g.doors.indexOf(e.door) >= 0 : e.land != null ? g.lands.indexOf(e.land) >= 0 : ws && ws.some(function (w) { return inReg(g, w); }))
            l.push({ m: t, p: i, s: s, g: g, ch: ch });
        });
      });
      return l.length ? l : [{ m: t, p: e.p, s: null, g: null, ch: n.ch }];
    }
    function into(n, e, cost) { outs(n, e).forEach(function (x) { step(n, x.m, x.p, cost, e, x); }); }
    if (o.sky) step(null, -1, 0, 0, null); else step(null, o.map, 0, 0, null, { live: true, g: regs[0] });
    // out by a door and in again to where they stand is no way on: all that's there is in reach already
    if (o.regs && !o.sky) {
      if (st) done[o.map + '@' + state + '.' + this.mineOf(this.stateRegs(o.map, state), regs[0])] = 1;
      else if (!this.states(o.map)) {
        var pr = this.parts(o.map), pn = 0, pb = pr ? -1 : 0;          // (the least besides: mineOf)
        if (pr) pr.forEach(function (row, p) {
          var n = row[1].filter(function (c) { return regs[0].cells[c]; }).length + row[2].filter(function (r) { return regs[0].recs[r] != null; }).length;
          n -= n && (row[1].length + row[2].length - n) / 1000;
          if (n > pn) { pn = n; pb = p; }
        });
        if (pb >= 0) done[o.map + ':' + pb] = 1;
      }
    }
    var left = 6000;                                  // (the longest search of the whole story takes a tenth of it)
    while (open.length && left--) {
      var bi = 0, i;
      for (i = 1; i < open.length; i++) if (open[i].cost < open[bi].cost) bi = i;
      var n = open[bi]; open[bi] = open[open.length - 1]; open.pop();
      if (done[n.key]) continue;
      done[n.key] = 1;
      if (n.m < 0) {
        (o.spots || []).forEach(function (s) { into(n, { kind: 'fly', m: s.map, p: self.partOf(s.map, 4, s.i), land: s.i, spot: s }, SKY); });
        continue;
      }
      if (there(n)) { end = n; break; }
      var g = n.g, own = n.m === o.map, turns = n.k < 6 && !(g && g.all) && (own ? !!g : !o.loose);
      if (g) {
        g.links.forEach(function (l) {
          var e = { kind: 'link', link: l };
          step(n, n.m, l.to, LINK + (l.whip && !o.whip ? SHUT : 0), e, n.live ? { live: true, g: regs[l.to] } : { s: n.s, g: self.stateRegs(n.m, n.s)[l.to] });
        });
      } else {
        var row = (this.parts(n.m) || [])[n.p];
        if (row) {
          row[3].forEach(function (p) { step(n, n.m, p, LINK + (o.whip ? 0 : SHUT), { kind: 'link' }); });
          row[5].forEach(function (p) { step(n, n.m, p, LINK, { kind: 'link' }); });
        }
      }
      // the switches in reach: the map's own regions after one, or the same ones where it moves something on another map
      if (turns) this.presses(n.m, flags, n.ch).forEach(function (q) {
        if (!(g ? inReg(g, q.w) : self.holds(n.m, n.p, q.w))) return;
        var e = { kind: 'press', w: q.w }, x = { ch: q.ch, k: n.k + 1 }, rs, i;
        if (g && self.states(n.m) && q.state !== self.stateOf(n.m, flags, n.ch)) {
          if (n.live && !st) return;
          rs = self.stateRegs(n.m, q.state); i = self.mineOf(rs, g, q.w);
          if (i < 0) return;
          x.s = q.state; x.g = rs[i]; step(n, n.m, i, PRESS, e, x);
        } else { x.s = n.s; x.live = n.live; x.g = g; step(n, n.m, n.p, PRESS, e, x); }
      });
      var inside = own || !!n.e && (n.e.kind === 'link' || n.e.kind === 'press'), memo = n.key + (inside ? '|' : '') + sig(n.ch), ed = this.edgeMemo[memo];
      if (g && g.all || n.live || !ed) {
        ed = this.edges(n.m, g ? function (w) { return inReg(g, w); } : function (w) { return self.holds(n.m, n.p, w); }, flags, inside && !!g, n.ch);
        if (own && g) ed = ed.concat(backs(g));
        if (!n.live) this.edgeMemo[memo] = ed;
      }
      if (!own) ed = ed.concat(backOut(n));
      n.edges = ed;
      ed.forEach(function (e) { into(n, e, e.cost); });
      if (o.drum && this.outside(n.m)) step(n, -1, 0, SKY, { kind: 'sky' });
    }
    if (!end) return null;
    var chain = [end];
    while (chain[0].prev) chain.unshift(chain[0].prev);
    var r = { maps: o.sky ? [] : [o.map], kinds: [], at: false, ways: [], link: null, press: false, spot: null, shut: end.cost >= SHUT, cost: end.cost, next: null };
    chain.forEach(function (c) {
      if (!c.e || c.e.kind === 'link' || c.e.kind === 'sky' || c.e.kind === 'press') return;
      if (r.next == null) r.next = c.m;
      if (c.e.w && c.e.w.entry) r.maps[r.maps.length - 1] = c.m;      // taken on as they walk in: one door, not two
      else { r.maps.push(c.m); r.kinds.push(c.e.kind); }
    });
    r.at = !o.sky && !r.kinds.length;
    // the first move: over a post, or a switch, or up on Flammie, or by a door; from the regions behind posts, the first post
    var one = chain[1];
    if (one && one.e.kind === 'link') r.link = one.e.link;
    else if (one && one.e.kind === 'press') {
      r.press = true;
      this.presses(o.map, flags).forEach(function (q) {
        if (!inReg(regs[0], q.w) || sig(q.ch, true) !== sig(one.ch, true)) return;
        if (one.live || (q.state === one.s && self.mineOf(self.stateRegs(o.map, q.state), regs[0], q.w) === one.p)) r.ways.push(q.w);
      });
    } else if (one && (one.e.kind === 'sky' || one.e.kind === 'fly')) r.spot = (one.e.spot || (chain[2] && chain[2].e.spot)) || null;
    else if (one) chain[0].edges.forEach(function (e) {
      if (e.w === one.e.w || (e.cost <= one.e.cost + 0.001 && outs(chain[0], e).some(function (x) { return name(x) === one.key; }))) r.ways.push(e.w);
    });
    else r.ways = mine.filter(function (s) { return inReg(regs[end.p], s); });
    r.reg = regs[0].all ? null : regs[0];
    return r;
  };
  SOM.Hint = Hint;
})();
