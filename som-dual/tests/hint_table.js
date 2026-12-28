/* hint_table.js - the story hint's table (som-link/page/hints.js) and its route finder (hint.js, ways.js), with no game
 * running: the ROM's own events, flags and doors.
 *     node tests/hint_table.js [--rom PATH] [--story] [--points] [-v]        (all parts without one named)
 *   the table    the steps in order; the letters the game's font has; no line over 150; every map there, and named; and where a
 *                crystal orb moves the step on, the one spell it takes is in the line (its number in the event, its name in the ROM)
 *   --story      the whole story played through on the flags: from a new game, step after step, the page's own way to the
 *                step's goal is walked (each door's event and each map's entry event run; where a map's bridges, stairs and
 *                doors move with the flags, only the region the party is in now counts, and the switches the arrow names are
 *                pressed), and what the arrow points at there is run with the answer that moves the flag on. Each step has to
 *                come up, in order, once; each way has to be there and open; nothing may stick; and each place pointed at has
 *                to do something for the step; and every step of the table has to come up in one play or another
 *   --points     from the 55 save points (story_points.json): a step for each, and an open way to its goal
 * The ROM's text isn't printed. Exit 1 if anything failed.
 */
'use strict';
const fs = require('fs'), path = require('path'), os = require('os');
const args = process.argv.slice(2), opt = (n, d) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : d; };
const PAGE = opt('--page', path.join(__dirname, '..', '..', 'som-link', 'page'));
const W = path.join(os.homedir(), 'som-work'), only = ['--story', '--points', '--table'].filter(a => args.includes(a));
const want = n => !only.length || only.includes(n), V = args.includes('-v');
global.window = {};
['rom.js', 'maps.js', 'hints.js', 'ways.js', 'hint.js'].forEach(f => (0, eval)(fs.readFileSync(path.join(PAGE, f), 'utf8')));
const SOM = window.SOM, rom = new SOM.Rom(new Uint8Array(fs.readFileSync(opt('--rom', path.join(W, 'rom', 'som.sfc')))));
const hint = new SOM.Hint(rom), hx = v => v.toString(16).toUpperCase(), nm = m => m + ' ' + ((SOM.MAPS || {})[m] || '(no name)');
let fails = 0, n = 0, pressed = 0;
function check(ok, what, fl) { n++; if (!ok) { fails++; console.log('FAIL ' + what + (V && fl ? '\n     flags ' + shown(fl) : '')); } return ok; }
const shown = fl => Array.from(fl).map((v, i) => v ? hx(i) + '=' + hx(v & 15) : '').filter(Boolean).join(' ');

// ------------------------------------------------------------------ the table
/** The one spell an orb's event takes, by its name in the ROM's list, or null (any of the spirit's): the event calls 350-357, which
 *  count the spirit's own three from 1, and then asks for one number. */
function spell(ev) {
  const FIRST = [0, 6, 0x12, 0x0C, 0x28, 0x24, 0x18, 0x1E], d = rom.d, o = hint.evOps(ev);
  if (!o[0] || o[0][0] !== 0x23 || d[o[0][1]] < 0x50 || d[o[0][1]] > 0x57) return null;
  const who = d[o[0][1]] - 0x50, ask = o.find(c => c[0] === 0x42 && d[c[1]] === 0x98 + who);      // the spirit's count, flag 98 on
  const v = ask ? d[ask[1] + 1] : 0, id = FIRST[who] + (v & 15) - 1;
  if (!v || v >> 4 !== (v & 15)) return null;
  let p = 0x0A98E1, t = '';
  for (let k = 0; k < id; k++) { while (d[p]) p++; p++; }
  for (; d[p]; p++) t += d[p] === 0x80 ? ' ' : String.fromCharCode(97 + d[p] - 0x9B);
  return t;
}
if (want('--table')) {
  let last = 0, orbs = 0;
  hint.steps.forEach((s, i) => {
    const w = 'step ' + s.n + ': ';
    check(s.n === ++last, w + 'numbered ' + s.n + ' after ' + (last - 1));
    [s.at, s.line].forEach(t => check(/^[A-Za-z0-9 .,/':%!&?-]+$/.test(t), w + 'a letter the font has not: ' + t));
    check(/[.!?]$/.test(s.line), w + 'no full stop'); check(s.line.length <= 150, w + s.line.length + ' letters');
    check(!/ {2}/.test(s.line), w + 'two spaces');
    s.to.concat(...s.via.map(v => v.to)).forEach(m => check((SOM.MAPS || {})[m], w + 'map ' + m + ' has no name'));
    s.to.map(m => [m, s.f, 0, s.v - 1]).concat(...s.via.map(v => v.to.map(m => [m].concat(v.c[0])))).forEach(([m, f, lo, hi]) => hint.records(m).forEach(r => {
      const now = r.flag !== f || (r.lo <= hi && r.hi >= lo), sp = r.obj === 0x55 && now && hint.ev(r.ev).flags[f] && spell(r.ev);
      if (sp) { orbs++; if (V) console.log('   step ' + s.n + ': ' + sp + ' on ' + nm(m)); check(s.line.toLowerCase().indexOf(sp) >= 0, w + 'the orb on ' + nm(m) + ' takes ' + sp + ', and the line has it not'); }
    }));
  });
  console.log('   ' + orbs + ' orbs of the steps take one spell each');
}

// ------------------------------------------------------------------ playing it on the flags
/** The page's live regions, from the parts of ways.js: the party in part p of map m. */
function regsOf(m, p) {
  const rows = hint.parts(m), all = { cells: {}, recs: {}, hits: {}, links: [], back: hint.backIn(m) ? [[0, 0, 1]] : [] };
  if (!rows) {
    hint.triggers(m).forEach(t => { all.cells[t[0]] = [[0, 0, 1]]; }); hint.records(m).forEach((r, i) => { all.recs[i] = 1; });
    hint.hits(m).forEach((h, i) => { all.hits[i] = 1; });
    return [all];
  }
  const order = [p].concat(rows.map((r, i) => i).filter(i => i !== p)), at = {}; order.forEach((q, i) => { at[q] = i; });
  return order.map(q => {
    const g = { cells: {}, recs: {}, hits: {}, links: [], back: hint.backIn(m, q) ? [[0, 0, 1]] : [] }, r = rows[q];
    r[1].forEach(c => { g.cells[c] = [[0, 0, 1]]; }); r[2].forEach(c => { g.recs[c] = 1; });
    hint.hits(m).forEach((h, i) => { if (h.indexOf(q, 3) >= 0) g.hits[i] = 1; });
    r[3].forEach(o => g.links.push({ to: at[o], whip: true, x: 0, y: 0, steps: 1 })); r[5].forEach(o => g.links.push({ to: at[o], whip: false, x: 0, y: 0, steps: 1 }));
    return g;
  });
}
const LISTS = ['cells', 'recs', 'hits'], alike = (a, b) => LISTS.reduce((c, l) => c + Object.keys(a[l]).filter(k => b[l][k] != null).length, 0);
const holds = (g, w) => (w.cell != null ? g.cells[w.cell] : w.rec != null ? g.recs[w.rec] : g.hits[w.hit]) != null;
/** The regions the page would see from where the party is, their own first. On a map with states (ways.js STATES) that is the region of
 *  the state the flags give that the last thing done is in: me.by = {door}, {w: what was pressed or spoken to}, or nothing (a landing,
 *  a post crossed: the region most like me.reg or the map's part). */
function live(me, fl) {
  const m = me.map, rs = hint.states(m) && hint.stateRegs(m, hint.stateOf(m, fl));
  if (!rs) return regsOf(m, me.p);
  const by = me.by || {}, was = me.reg || regsOf(m, me.p)[0];
  let best = -1, bn = -1;
  rs.forEach((g, i) => {
    const n = alike(was, g) + (g === me.reg ? 0.5 : 0) + (by.door != null && g.doors.indexOf(by.door) >= 0 ? 1000 : 0) + (by.w && holds(g, by.w) ? 1000 : 0);
    if (n > bn) { bn = n; best = i; }
  });
  me.reg = rs[best]; me.lost = (by.door != null || by.w) && bn < 1000;      // the table has no region for it: a door that only a scene uses
  const order = [best].concat(rs.map((g, i) => i).filter(i => i !== best));
  const out = order.map(i => Object.assign({}, rs[i], { links: rs[i].links.map(l => ({ to: order.indexOf(l.to), whip: l.whip, x: 0, y: 0, steps: 1 })), of: rs[i] }));
  const rows = hint.parts(m);                       // the part as well: a way back through a door is told by it
  if (rows) { let pn = -1; rows.forEach((r, p) => { const n = r[1].filter(c => me.reg.cells[c]).length + r[2].filter(c => me.reg.recs[c]).length; if (n > pn) { pn = n; me.p = p; } }); }
  return out;
}
function spots(story) {
  const out = (rom.landSpots ? rom.landSpots(story) : []).map(s => ({ i: s.i, map: s.map }));
  if (story & 0x40) out.push({ i: 10, map: 255, fort: true });
  return out;
}
/** Every end an event has from these flags: [{ch, to}]. */
function ends(ev, fl) { const out = []; hint.play(ev, fl, (k, a, ch, to) => { if (k === 'end') out.push({ ch: Object.assign({}, ch), to }); return out.length > 200; }, true); return out; }
function put(fl, ch) { for (const k in ch) fl[k] = ch[k]; }

const ever = {};        // the steps the page showed in one play or another
/** The story from a new game, or from `from` ({fl, me}); pick(fl): the step to follow where the player goes their own way (the page's
 *  own must have a way all the while); last: stop once that step is done; snaps: gets the state at each step's first showing. */
function story({ name = 'the story', from = null, pick = null, last = 0, snaps = null } = {}) {
  const fl = from ? Uint8Array.from(from.fl) : new Uint8Array(256), loud = V && (!opt('--run') || name.indexOf(opt('--run')) >= 0);
  const me = from ? JSON.parse(JSON.stringify(from.me)) : { map: 128, p: 0, sky: false, whip: false, drum: false, e3: 0 };
  let cur = null, goal = '', tries = 0, lives = null, shown = [], opens = [], way = { maps: [], f: 0 };
  const say = s => { if (loud) console.log('      ' + s); };
  /** The party set down by a door, a landing or (back: true) the way they came in; the map's entry event runs, and may take them on. */
  function arrive(to, depth) {
    me.sky = to[0] === 'sky';
    if (me.sky) return;                             // up on Flammie (the castle's roof): the way is a landing
    if (to[0] === 'doors') me.back = { map: me.map, p: me.p, reg: me.reg, door: to[1] };       // the game keeps the place left
    if (to[0] === 'back') { me.map = me.back.map; me.p = me.back.p; me.reg = me.back.reg; me.by = null; }
    else {
      me.map = to[0] === 'doors' ? hint.doorMap(to[1]) : hint.landMap(to[1]);
      me.p = hint.partOf(me.map, to[0] === 'doors' ? 0 : 4, to[1]);
      me.reg = null; me.by = to[0] === 'doors' ? { door: to[1] } : null;
    }
    const en = hint.entry(me.map);
    if (!en || depth > 6) return;
    const e = ends(en, fl); if (!e.length) return;
    // where a scene asks something, the answer that moves the goal's flag on, or leads on along the way; else the end that changes most
    const on = x => x.to && x.to[0] === 'doors' && way.maps.indexOf(hint.doorMap(x.to[1])) >= 1, up = x => (x.ch[way.f] & 15) > (fl[way.f] & 15);
    const b = e.find(up) || e.find(on) || e.reduce((a, c) => Object.keys(c.ch).length > Object.keys(a.ch).length ? c : a);
    put(fl, b.ch);
    if (b.to) { say('entry of ' + nm(me.map) + ' takes the party on'); arrive(b.to, (depth || 0) + 1); }
  }
  const fail = turn => ({ shown, turn, opens });
  for (let turn = 0; turn < 900; turn++) {
    const own = hint.step(fl), s = pick ? pick(fl) : own;
    if (own) ever[own.n] = 1;
    if (!s || (last && s.n > last)) return { done: true, shown, turn, opens, fl, me };
    if (!cur || cur.n !== s.n) {
      // the Ice Country's first step is in the table twice, before the Sandship and after it: the same step either way
      check(pick || !cur || s.n > cur.n || s.key === cur.key, name + ': step ' + s.n + ' after step ' + (cur || {}).n);
      cur = s; shown.push(s.n);
      if (snaps) snaps[s.n] = { fl: Uint8Array.from(fl), me: JSON.parse(JSON.stringify(me)) };
    }
    const look = q => { const z = hint.goal(q, fl); return hint.way({ map: me.map, regs: me.sky ? null : (lives = live(me, fl)), sky: me.sky, to: z.to, f: z.f, flags: fl, whip: me.whip, drum: me.drum, spots: spots(me.e3), back: me.back }); };
    if (own && own !== s) check(!!look(own), name + ': the page says step ' + own.n + ' on the way to ' + s.n + ', and has no way there from ' + nm(me.map));
    const g = hint.goal(s, fl), at = s.n + ' ' + g.f + ' ' + fl[g.f];
    if (at !== goal) { goal = at; tries = 0; }
    if (++tries > 40) { check(false, name + ' sticks at step ' + s.n + ' (' + s.line + ') on ' + nm(me.map) + ' part ' + me.p + ', flag ' + hx(g.f) + ' = ' + hx(fl[g.f] & 15)); return fail(turn); }
    const r = look(s);
    if (!check(!!r, name + ', step ' + s.n + ': no way from ' + nm(me.map) + ' to ' + g.to.map(nm), fl)) return fail(turn);
    way = { maps: r.maps, f: g.f };
    if (r.shut && opens.indexOf(s.n) < 0) opens.push(s.n);      // a door further on isn't open yet: a scene on the walk has to do it (below)
    say('step ' + s.n + ' goal ' + hx(g.f) + '=' + hx(fl[g.f] & 15) + ' way ' + r.maps.join('>') + (r.kinds.some(k => k !== 'door') ? ' ' + r.kinds.join() : ''));
    if (r.press) {                                  // a switch that opens the way on this map: pressed, and the map is in another state
      const w = r.ways[0], state = x => (hint.states(me.map) ? hint.stateOf(me.map, x) : ''), now = state(fl);
      if (!check(!!w, name + ', step ' + s.n + ': a switch to press on ' + nm(me.map) + ', and none named', fl)) return fail(turn);
      const ev = w.cell != null ? hint.triggers(me.map).find(t => t[0] === w.cell)[1] : w.rec != null ? hint.records(me.map)[w.rec].ev : hint.hits(me.map)[w.hit][2];
      const all = ends(ev, fl).filter(x => !x.to), e = all.find(x => { const f2 = Uint8Array.from(fl); put(f2, x.ch); return state(f2) !== now; }) ||
        all.find(x => Object.keys(x.ch).some(k => hint.bars()[k] && (x.ch[k] & 15) !== (fl[k] & 15)));      // or it moves a bridge or a rope on another map
      say('  a switch: ' + JSON.stringify(w) + ' event ' + hx(ev));
      if (!check(!!e, name + ', step ' + s.n + ': the switch named on ' + nm(me.map) + ' changes nothing', fl)) return fail(turn);
      put(fl, e.ch); me.by = { w }; pressed++;
    } else if (r.at && !r.link) {                   // run what the arrow points at, with the answer that moves the flag on
      const was = fl[g.f] & 15;
      say('  there: ' + r.ways.map(w => w.cell != null ? 'cell ' + hx(w.cell) : w.rec != null ? 'person ' + w.rec + ' obj ' + hx(w.obj) + ' at ' + w.x + ',' + w.y : 'struck ' + JSON.stringify(hint.hits(me.map)[w.hit].slice(0, 2))).join('; '));
      let hit = null, evs = r.ways.map(w => w.cell != null ? (hint.triggers(me.map).find(t => t[0] === w.cell) || [])[1] : w.rec != null ? hint.records(me.map)[w.rec].ev : hint.hits(me.map)[w.hit][2]);
      let used = 0;
      const idle = evs.filter(ev => !ends(ev, fl).some(e => g.f in e.ch && (e.ch[g.f] & 15) !== was));
      check(!idle.length || (idle.length === evs.length && idle.every(ev => ends(ev, fl).some(e => Object.keys(e.ch).length))), name + ', step ' + s.n + ': ' + idle.length + ' of the ' + evs.length +
        ' places pointed at on ' + nm(me.map) + ' do nothing for ' + hx(g.f) + ' = ' + hx(was) + ' (events ' + idle.map(hx).join() + ')', fl);
      evs.some((ev, i) => { hit = ends(ev, fl).find(e => (e.ch[g.f] & 15) > was) || null; used = i; return !!hit; });
      if (!hit) { const e = evs.map(ev => ends(ev, fl).find(x => g.f in x.ch)).find(Boolean); hit = e || null; }
      // one of several: the fall of each only counts up, and the last one's does it (the three in the Ice Palace)
      if (!hit) { const e = evs.map(ev => ends(ev, fl).find(x => Object.keys(x.ch).length)).find(Boolean); hit = e || null; }
      if (!check(!!hit, name + ', step ' + s.n + ': nothing to do on ' + nm(me.map) + ' for ' + hx(g.f) + ' = ' + hx(was) + ' (' + r.ways.length + ' places pointed at)', fl)) return fail(turn);
      put(fl, hit.ch);
      if (hit.to) arrive(hit.to, 0); else me.by = { w: r.ways[used] };
    } else {                                        // one move of the way: the event of the door taken runs too
      if (r.link) { check(!r.link.whip || me.whip, name + ', step ' + s.n + ': a whip post without the whip'); }
      const next = r.next, w = r.ways[0];
      if (r.spot) arrive(['lands', r.spot.i], 0);
      else if (r.link) {                            // over the post: the regions from regsOf are the parts in order
        if (lives[0].of) { me.reg = lives[r.link.to].of; me.by = null; }
        else { const rows = hint.parts(me.map), order = [me.p].concat(rows.map((x, i) => i).filter(i => i !== me.p)); me.p = order[r.link.to]; }
      } else if (w.back) {
        check(next === me.back.map && hint.doorParts(me.back.map, me.back.door).indexOf(me.back.p) >= 0, name + ', step ' + s.n + ': the way back from ' + nm(me.map) + ' is not to ' + nm(next));
        arrive(['back'], 0);
      } else if (w.door != null) arrive(['doors', w.door], 0);
      else {
        const e = ends(w.ev, fl).find(x => x.to && (x.to[0] === 'doors' ? hint.doorMap(x.to[1]) : hint.landMap(x.to[1])) === next);
        if (!check(!!e, name + ', step ' + s.n + ': the way to ' + nm(next) + ' does not open', fl)) return fail(turn);
        put(fl, e.ch); arrive(e.to, 0);
      }
    }
    // what the flags don't say: the whip from Elinee's chests, the Drum from Truffle, the world's two changes
    if ((fl[0xD9] & 15) >= 2) me.whip = true;
    if ((fl[0x35] & 15) >= 8) me.drum = true;
    // (the game's own code writes flag 02 with them, $C0:8CB5: 2 once the continent is up, 1 once the Fortress flies)
    if ((fl[0x41] & 15) >= 1) { me.e3 |= 0x80; fl[0x02] = 2; }
    if ((fl[0x44] & 15) >= 9) { me.e3 |= 0x40; fl[0x02] = 1; }
  }
  check(false, name + ': 900 moves and not at its end, step ' + cur.n);
  return fail(900);
}
if (want('--story')) {
  const snaps = {}, r = story({ snaps });
  console.log('the story: ' + r.shown.length + ' steps came up in ' + r.turn + ' moves' + (r.done ? ', to its end' : ''));
  const keys = hint.steps.filter(s => r.shown.indexOf(s.n) >= 0).map(s => s.key);
  const miss = hint.steps.filter(s => r.shown.indexOf(s.n) < 0 && keys.indexOf(s.key) < 0 && s.n <= Math.max(...r.shown)).map(s => s.n);
  console.log('   switches pressed on the way: ' + pressed);
  console.log('   passed over: ' + (miss.join(' ') || 'none') + '; a door opened by a scene on the walk: ' + ((r.opens || []).join(' ') || 'none'));
  // the ways a player can go off that road, each from the state it leaves it at
  const at = (k, flags, me) => { const c = { fl: Uint8Array.from(snaps[k].fl), me: Object.assign(JSON.parse(JSON.stringify(snaps[k].me)), me || {}) }; put(c.fl, flags || {}); return c; };
  const runs = (l) => { let a = l.slice(0, 1), o = []; l.slice(1).concat(null).forEach(x => { if (x === a[a.length - 1] + 1) a.push(x); else { o.push(a.length > 2 ? a[0] + '-' + a[a.length - 1] : a.join(' ')); a = [x]; } }); return o.join(' '); };
  const tell = (name, q) => { console.log('   ' + name + ': steps ' + runs(q.shown) + ' in ' + q.turn + ' moves' + (q.done ? '' : ', NOT DONE')); return q; };
  const byN = k => hint.steps.find(s => s.n === k);
  if (snaps[16]) {
    const q = tell('the short way to the Dwarf Village and never into the cave on the left', story({ name: 'the short way', from: at(16, { 0x11: 0xB, 0xD7: 0 }) }));
    check(q.shown[0] === 15, 'the short way: the first step is ' + q.shown[0] + ', not 15'); check(q.done, 'the short way: not to the end');
  }
  if (snaps[41]) {
    const q = tell('the Ice Country before the desert', story({ name: 'the Ice Country first', from: at(41, { 0xFE: 0xD }, { map: 228, p: 0, back: null }), last: 51 }));
    check(q.shown.join().indexOf('39,40,41') === 0 && q.shown.indexOf(46) < 0, 'the Ice Country first: the steps are ' + q.shown.join(' '));
  }
  // with Flammie: Mandala's palace, Gold City, the Moon Palace and Tasnica in every order. (Elsewhere the game keeps its own order:
  // Phanna goes to the ruins only once the party has Gnome, and Jehk has nothing to say before the three seeds and Tasnica.)
  const perms = l => l.length < 2 ? [l] : l.flatMap((x, i) => perms(l.filter((y, j) => j !== i)).map(p => [x].concat(p)));
  const free = (name, k, chains, after) => {
    if (!snaps[k]) return;
    const all = perms(chains), seen = {};
    let bad = 0;
    all.forEach(o => {
      const q = story({ name: name + ' ' + o.map(c => c[0]).join(), from: at(k), pick: fl => o.flat().map(byN).find(s => !hint.done(s, fl)) || null });
      if (!q.done) bad++; else { const next = hint.step(q.fl); check(next && next.n === after, name + ' ' + o.map(c => c[0]).join() + ': then step ' + (next || {}).n + ', not ' + after); }
      seen[q.shown.join()] = 1;
    });
    console.log('   ' + name + ': ' + all.length + ' orders, ' + (bad ? bad + ' NOT DONE' : 'each to its end, then step ' + after));
  };
  free('with Flammie', 64, [[64], [65, 66, 67], [68, 69], [70, 71]], 72);
  const never = hint.steps.filter(s => !ever[s.n]).map(s => s.n);
  console.log('   steps that came up in one play or another: ' + Object.keys(ever).length + ' of ' + hint.steps.length);
  check(!never.length, 'no play brings up step ' + never.join(', '));
}

// ------------------------------------------------------------------ the save points
if (want('--points')) {
  const P = JSON.parse(fs.readFileSync(path.join(W, 're', 'story_points.json'), 'utf8'));
  let last = 0;
  P.forEach((p, i) => {
    const raw = p.flags, fl = Uint8Array.from(typeof raw === 'string' ? Buffer.from(raw, 'hex') : raw), s = hint.step(fl), m = p.map;
    if (!s) { console.log('  ' + i + ' no step (' + (p.note || '') + ')'); return; }
    const g = hint.goal(s, fl), whip = (fl[0xD9] & 15) >= 2, drum = (fl[0x35] & 15) >= 8;
    const e3 = p.e3 != null ? p.e3 : ((fl[0x41] & 15) >= 1 ? 0x80 : 0) | ((fl[0x44] & 15) >= 9 ? 0x40 : 0);
    const r = m ? hint.way({ map: m, regs: null, to: g.to, f: g.f, flags: fl, whip, drum, spots: spots(e3) }) : null;
    check(!m || (r && !r.shut), 'point ' + i + ', step ' + s.n + ': ' + (r ? 'a way that is not open ' + r.maps.map(nm).join(' > ') : 'no way') + ' from ' + nm(m));
    console.log('  ' + String(i).padStart(2) + ' ' + nm(m).padEnd(32).slice(0, 32) + ' step ' + String(s.n).padStart(2) + ' ' + (r ? (r.kinds.length + ' to go' + (r.kinds.some(k => k !== 'door') ? ' (' + r.kinds.filter(k => k !== 'door').join() + ')' : '')).padEnd(18) + nm(r.maps[r.maps.length - 1]) : ''));
  });
}
console.log(n + ' checks, ' + fails + ' failed');
process.exit(fails ? 1 : 0);
