/* app.js - Secret of Mana Link: the second screen for Secret of Mana (USA), in RetroArch (snes9x) or in Secret of Mana Dual.
 * One canvas at the game's scale. Reads the game through window.Native (Android: MainActivity.Bridge; the Dual: its
 * LinkBridge; tests: a mock), addresses as RetroAchievements numbers them ($000000-$01FFFF = WRAM $7E0000-$7FFFFF).
 * See RAM-MAP.md. What it adds to the game, from what players find hardest (Secret of Mana - what a companion can fix.md):
 *   PARTY  each character's MP (the HUD shows only HP), level, and who is left behind or down
 *   GEAR   weapon levels against the orbs found and forged (what Watts can forge now), magic levels and how far to the
 *          next, for each spirit you have
 *   MAP    the place you're in as the game draws it, with the party and the monsters on it (the Dual's tiles from video
 *          memory, the Link's from the player's ROM)
 *   and, when a fight is on, the monsters' and bosses' HP, which the game never shows.
 * The tabs share the bottom up to FF; the gear at the header's right end opens the settings. Where the story goes next
 * (hint.js, hints.js): the place's name in the header turns gold, and a tap opens the STORY HINT (Xenogears Link's way: the
 * place first, the hint itself one more tap away); once it has been read, MAP's arrow points from the leader along the way.
 */
(function () {
  'use strict';
  var SOM = window.SOM, VERSION = '0.42';
  var N = window.Native || null;
  // In Secret of Mana Dual (window.Native from its own bridge, with dual()): the game is in the same app, so no start screen
  // or RetroArch steps, and the Dual's words where the game isn't running. Without dual() this is the Link.
  var DUAL = !!(N && N.dual && N.dual());
  var cv = document.getElementById('c'), g = cv.getContext('2d');
  var W = 256, H = 224;
  var kit = new SOM.Plain(), rom = null, names = null, hint = null, sprites = null, sprVram = null, sprVramAt = 0;
  var prefs = {}; try { prefs = JSON.parse(localStorage.getItem('soml.prefs') || '{}'); } catch (e) { prefs = {}; }
  function pref(k, d) { return k in prefs ? prefs[k] : d; }
  function setPref(k, v) { prefs[k] = v; try { localStorage.setItem('soml.prefs', JSON.stringify(prefs)); } catch (e) {} }
  if (SOM.setTheme) SOM.setTheme(pref('grey', true) ? 'grey' : 'blue');     // the windows: grey (Chrono Trigger DS's way), or 0.4's blue
  var screen = !DUAL && pref('showStart', true) ? 'start' : 'run', tab = pref('tab', 'party'), overlay = null, dev = false, devTaps = 0;
  var romMsg = '', hangMsg = '';
  // ENEMY HP (Dual 0.43): a monster's HP shows in one place at a time, so where the bars are over the game, this screen's
  // card is left out. The Dual says where the monsters' HP shows (N.enemyHp:
  // 'hurt' or 'always', over the game; 'link', on this screen's fight card, as before; 'off', nowhere). The fight card is
  // drawn only with 'link'. The Link (no N.enemyHp) has no bars over RetroArch's picture, so it keeps its card.
  // There, ENEMY HP (the pause menu's GAMEPLAY) takes the place of this page's MONSTER HP CARDS, which isn't shown.
  var hpWhere = 'link', HP_HOST = !!(N && N.enemyHp);
  // SCREEN LOOK (Dual 0.59, SETTINGS > GRAPHICS; screen.js): the Dual gives this page the look its game has. The Link has no
  // N.screen, so nothing is ever laid over its page.
  var LOOK = window.SomScreen && N && N.screen ? window.SomScreen : null;
  if (LOOK) { try { LOOK.set(N.screen()); } catch (e) {} window.onScreen = function (k) { LOOK.set(k); }; }
  function fightOnPage() { return HP_HOST ? hpWhere === 'link' : pref('fight', true); }

  // ------------------------------------------------------------------ layout
  function fitCanvas() {
    var a = window.innerWidth / Math.max(1, window.innerHeight);
    if (a >= 1) { H = 224; W = Math.max(256, Math.round(224 * a)); } else { W = 256; H = Math.round(256 / a); }
    cv.width = W; cv.height = H;
    g.imageSmoothingEnabled = false;
  }
  window.addEventListener('resize', fitCanvas);
  fitCanvas();

  // ------------------------------------------------------------------ the ROM, read once from the app's own copy
  var WEAPONS = ['Gloves', 'Sword', 'Axe', 'Spear', 'Whip', 'Arrow', 'Boomerang', 'Javelin'];
  var SPIRITS = ['Gnome', 'Undine', 'Salamando', 'Sylphid', 'Luna', 'Dryad', 'Shade', 'Lumina'];
  var SPIRIT_FLAG = [0, 1, 2, 3, 6, 7, 5, 4];   // spirit s's flag at $CFA8 + SPIRIT_FLAG[s] (S.spirit)
  var SPELLS = null;                             // the game's 42 spell names (0xA98E1; spellIndex), for TAP TO CAST
  function loadRom() {
    if (!N || !N.romInfo) return false;
    var info = null; try { info = JSON.parse(N.romInfo() || 'null'); } catch (e) { info = null; }
    if (!info) { romMsg = ''; return false; }
    if (!info.ok) { romMsg = 'That file is not the USA Secret of Mana.'; return false; }
    try {
      var parts = [], total = 0, off = 0;
      for (;;) { var b = SOM.b64(N.rom(off, 0x40000) || ''); if (!b.length) break; parts.push(b); total += b.length; off += b.length; if (b.length < 0x40000) break; }
      var all = new Uint8Array(total), o = 0;
      parts.forEach(function (p) { all.set(p, o); o += p.length; });
      if (!SOM.looksRight(all)) { romMsg = 'That file is not the USA Secret of Mana.'; return false; }
      rom = new SOM.Rom(all);
      kit = new SOM.Kit(rom);
      names = rom.names();
      // the game's own words for the weapon kinds and the spirits (0x60E2: "Gloves", "Sword" ... "Javelin")
      WEAPONS = rom.list(0x60E2, 8);
      // in the ROM in capitals ("CURE WATER"): as the spirits' names, "Cure Water"
      SPELLS = rom.list(0xA98E1, 42).map(function (s) { return String(s).toLowerCase().replace(/(^|\s)([a-z])/g, function (m, a, b) { return a + b.toUpperCase(); }); });
      castData = null;                           // TAP TO CAST's costs, read again from this ROM (castInfo)
      hint =SOM.Hint && SOM.HINTS ? new SOM.Hint(rom) : null;
      sprites = SOM.Sprites ? new SOM.Sprites(rom.d) : null;
      romMsg = '';
      return true;
    } catch (e) { romMsg = 'Could not read the ROM: ' + e.message; rom = null; kit = new SOM.Plain(); return false; }
  }
  window.onRomPicked = function (msg) { romMsg = msg || ''; if (!msg) loadRom(); };

  // ------------------------------------------------------------------ the game's memory
  var RAM = new Uint8Array(0x20400), fresh = new Float64Array(0x204);   // per 256-byte page: when last read
  var S = { ok: false };
  if (N && N.setHot) N.setHot('a0,e000,e200,e400');
  if (N && N.setPace) N.setPace(66, 300);
  /** Reads the blocks into RAM; returns which came back (a page's time in fresh[] can't say: another block can share it). */
  function read(blocks) {
    if (!N || !N.read) return [];
    var spec = blocks.map(function (b) { return b[0].toString(16) + ':' + b[1]; }).join(','), got = (N.read(spec) || '').split(','), now = Date.now(), ok = [];
    for (var i = 0; i < blocks.length; i++) {
      var h = got[i]; if (!h || h.length < blocks[i][1] * 2) { ok.push(false); continue; }
      var a = blocks[i][0];
      for (var j = 0; j < blocks[i][1]; j++) RAM[a + j] = parseInt(h.substr(j * 2, 2), 16);
      for (var p = a >> 8; p <= (a + blocks[i][1] - 1) >> 8; p++) fresh[p] = now;
      ok.push(true);
    }
    return ok;
  }
  function isFresh(a, ms) { return Date.now() - fresh[a >> 8] < (ms || 3000); }
  function u8(a) { return RAM[a]; }
  function u16(a) { return RAM[a] | RAM[a + 1] << 8; }
  function s16(a) { var v = u16(a); return v > 0x7FFF ? v - 0x10000 : v; }

  var status = {}, statusAt = 0;
  function raStatus() {
    if (!N || !N.status) return { linked: false };
    if (Date.now() - statusAt > 300) { try { status = JSON.parse(N.status()); } catch (e) { status = { linked: false }; } statusAt = Date.now(); }
    return status;
  }
  /** What stops the link: '' when Secret of Mana can be read. */
  function problem() {
    var s = raStatus();
    if (!N) return 'nobridge';
    if (!s.linked) return 'noreply';
    if (s.state !== 'PLAYING' && s.state !== 'PAUSED') return 'nogame';
    if (s.crc && s.crc !== 'd0176b24') return 'wrong';
    if (s.memErr && !isFresh(0xA0)) return 'nomem';
    return '';
  }

  /* What is read: the map, who has control ($00D0-$00FF); each character's record (+$000-$03F: place, screen place, who
   * plays it; +$180-$1DF: level, HP, MP, weapon and magic levels and their progress); the objects after them (monsters,
   * bosses: +$180 the species, +$182 HP, +$184 its most); the names, gold, the event flags ($CF00: the story, orbs,
   * spirits); the window style; the palette buffer. RetroArch's reads stop at 1024 bytes a block. */
  var lastCold = 0, lastObjs = 0, loadAt = 0, logoTry = 0, lockAt = 0, lockFl = null;     // lockAt, lockFl: when a scene took the control last, and the story's flags then
  /* The once-a-second blocks (the names and gold, the event flags, the window style, the palette buffer) and when a whole
   * set of them last came back in one read (coldAt). Dual 0.20 / Link 0.16 (the sizzle reel's filming: "0 GP" and black
   * heroes and monsters on MAP for up to a second after CONTINUE): they were a second old at most, so right after a load
   * the page drew the last game's gold and colours (in the rig, zeros). Now, once the page's look at the game jumps
   * (lookAt), they're read at every poll until a whole set has come back since (coldNow; the Link 0.7 s after, as MAP
   * waits, RetroArch.java answering from a cache it fills about every 300 ms), and until then the page stays quiet
   * (staleNow, at most 3 s) and takes no monster's picture (noteMet: it's kept for good). Not quiet for a jump the game
   * then loads through (loadSeen: a door): the names, gold and flags don't change there, the load is quiet anyway, and
   * the Link's 0.7 s could outlast a short door's (52 frames seen) and blank the page while the party walks. */
  // $CC00 is 128 bytes since 0.21 / Link 0.17 (112 before): the AI settings at $CC73-$CC7F (PARTY's AI grid). The flags with
  // the page before them since 0.67 / Link 0.41: $CE08, the map that a small room's way out goes back to (hintWay)
  var COLD = [[0xCC00, 128], [0xCE00, 512], [0xA24E, 4], [0x600, 512]], coldAt = 0, loadSeen = false;
  function coldNow() { return coldAt > lookAt + (DUAL ? 0 : 700); }
  function staleNow() { return !!(S.ok && S.field && !coldNow() && !loadSeen && Date.now() - lookAt < 3000); }
  /** The quiet screen's logo: the Dual cuts it from the player's own title screen (N.logo(), a data URL once it has it). */
  function wantLogo() {
    if (!rom || !N || !N.logo || kit.logoImg || Date.now() - logoTry < 3000) return;
    logoTry = Date.now();
    var u = ''; try { u = N.logo() || ''; } catch (e) { u = ''; }
    if (u) { var im = new Image(); im.onload = function () { kit.logoImg = im; }; im.src = u; }
  }
  function poll() {
    if (!N) return;
    wantLogo();
    castPoll();
    if (N.enemyHp) { try { hpWhere = String(N.enemyHp() || 'link'); } catch (e) { hpWhere = 'link'; } }
    if (N.beat) N.beat(screen + ':' + tab);
    // each character's +$180 to +$1E2: 0.13 reads 3 more, the equipment worn (+$1E0 helmet, +$1E1 armor, +$1E2 armlet)
    var want = [[0x70, 16], [0xA0, 96], [0x100, 16], [0xE000, 64], [0xE180, 99], [0xE200, 64], [0xE380, 99], [0xE400, 64], [0xE580, 99]];
    // a ring open ($7D): the shop's state ($1800-$185F) and the item at the ring's top ($19D0-$19DF), every poll (shopNow)
    if (u8(0x7D) === 1) want.push([0x1800, 0x60], [0x19D0, 16]);
    // on Flammie: where the Mana Fortress flies ($0128, $012A, while $8C is 0), for the hint's mark on the world (worldPane)
    var fortI = S.flammie ? want.push([0x80, 16], [0x128, 4]) - 1 : -1;
    var now = Date.now();
    // the once-a-second blocks before the faster ones that overlap them (the bag, the orbs), so the newer bytes are the
    // ones kept: RetroArch answers a block a round late, so a block asked once a second can answer a second old (0.14:
    // Watts's card showed the last place's orbs in shopcheck.py --lag)
    // (and at every poll until a whole set has come back since the look last jumped: coldNow)
    var cold = now - lastCold > 1000 || !coldNow(), c0 = want.length;
    if (cold) { lastCold = now; want.push.apply(want, COLD); }
    // MISS in the Link (missWatch): while the fight card is up, its monsters' records at every poll, and RetroArch.java
    // polls them with the party's (hot) rather than every 300 ms: a dodge lasts 15-26 frames
    var hotK = !N.misses && fight.list.length && now <= fight.until ? fight.list.map(function (f) { return f.k; }) : [];
    var hotS = hotK.map(function (k) { var hb = 0xE000 + k * 0x200; return hb.toString(16) + ',' + (hb + 0x180).toString(16); }).join(',');
    if (hotS !== missHot && N.setHot) { missHot = hotS; N.setHot('a0,e000,e200,e400' + (hotS ? ',' + hotS : '')); }
    if (now - lastObjs <= 150) hotK.forEach(function (k) { var hb = 0xE000 + k * 0x200; want.push([hb, 64], [hb + 0x180, 8]); });
    // (at once after a load too: what was read during it is the last place's; objNow)
    if (now - lastObjs > 150 || (!S.loading && lastObjs <= loadAt)) {
      lastObjs = now;
      for (var a = 0xE600; a < 0xFE00; a += 0x200) { want.push([a, 64], [a + 0x180, 8]); if (DUAL) want.push([a + 0x80, 0x50]); }
      // the heroes' sprite pieces and the tile table of their poses (sprite.js), in both apps; monsters' in the Dual only
      want.push([0x0C00, 0x60], [0xE080, 0x50], [0xE280, 0x50], [0xE480, 0x50]);
      // the bag, the gold and the orbs at this pace too, in a scene and in play: a chest's contents show while it opens,
      // and the bag in play is never more than this old when a scene starts (bagWatch; until 0.19 / Link 0.15 only in a
      // scene, so the bag in play could be a second old); at Watts's the orbs used ($CFB0, 0.14) and the gold change with
      // a forge (drawShop)
      if (S.field || S.locked) want.push([0xCC24, 0x49], [0xCFB0, 16]);
    }
    var got = read(want);
    S.fort = fortI >= 0 && got[fortI - 1] && got[fortI] && u8(0xE3) & 0x40 && !u8(0x8C) ? [u16(0x128) & 4095, u16(0x12A) & 4095] : null;
    if (cold && COLD.every(function (b, i) { return got[c0 + i]; })) coldAt = Date.now();
    S.ok = isFresh(0xA0) && isFresh(0xE000) && !problem();
    if (!S.ok) { wasField = false; if (endTest !== null) endWatch(); return; }   // endTest: tests (endpads.py), with no game
    l2Watch();
    S.map = u16(0xDC); S.ctl = u8(0xD9); S.ctl2 = u8(0xDA); S.flammie = u8(0x105) === 0x4B;
    // On the field: a map with a character in it whom a player moves. The title (map 0) and its file select, and the
    // intro's black screens, are not; a scene that takes control away (bit 7) keeps the field but quiets the page.
    S.leader = S.ctl & 1 ? 0 : S.ctl & 2 ? 1 : S.ctl & 4 ? 2 : -1;
    S.field = S.map !== 0 && S.map !== 8 && S.leader >= 0 && u8(0xE000) === 1;
    // the game's own state (som-decomp's companion map): the event machine runs ($D0: dialogue 81-86, a warp 1), a map is
    // loading ($E4 / $E6), a ring menu is open ($7D)
    S.event = u8(0xD0) !== 0;
    // ($E4 is 4 all the while the party flies on Flammie: until Dual 0.53 / Link 0.35 that read as a load, the logo over it)
    S.loading = u8(0xE6) !== 0x0F || (u8(0xE4) !== 1 && !(S.flammie && u8(0xE4) === 4));
    if (S.loading) { ground = groundAsk = null; loadAt = Date.now(); }   // the map in memory is changing: the hint's way reads it again after (hintGround)
    S.ring = u8(0x7D) === 1;
    S.locked = !!(S.ctl & 0x80) || S.event || S.loading;
    // a scene over, or a switch stepped on (its event takes the control for 0.7 s, and the stairs come out half way through):
    // the flags are read again at the next poll, not up to a second later, and the hint's way reads the map again. The Link has
    // that 0.7 s later: until then what was read since a door's load holds, or from before a scene that changed no flag
    // (ground.keep), or MAP's arrow would go away after each of them
    if (!wasLocked && S.locked) { lockAt = Date.now(); lockFl = hint && hint.flagsNow; }
    if (wasLocked && !S.locked) {
      var door = loadAt >= lockAt;
      lastCold = 0;
      if (ground) { ground.old = true; ground.keep = door || lockFl; }
      if (groundAsk) { if (door) groundAsk.old = true; else groundAsk = null; }
    }
    // The page's look at the game jumps: its first look, a game started, the field back (a file loaded from the game's
    // own menu), another map reached outside a scene, the whole party moved far at once outside a scene (partyJumped),
    // a state loaded (the Dual counts its loads: N.loads). What was read before then can be another game's, so the bag
    // in play (bagWatch) and the once-a-second blocks (coldNow) are read again, the objects at once. A door counts too:
    // the game writes the new map 2 frames before its loading flags (Dec 3, on the driver), and its load, 50-85 frames
    // held, outlasts the reads
    var loads = N.loads ? N.loads() : 0;
    if (loads !== seenLoads || (S.field && !wasField) || (S.field && S.map !== wasMap && !wasLocked) || (S.field && S.map === wasMap && !S.locked && !wasLocked && partyJumped())) {
      lookAt = Date.now(); bagBase = null; lastObjs = 0; loadSeen = false; ground = groundAsk = null;
    }
    if (S.loading) loadSeen = true;                           // a load since the jump: a door's (staleNow)
    doorWatch(loads);
    seenLoads = loads; wasField = S.field; wasMap = S.map; wasLocked = S.locked;
    wasPos = [0, 1, 2].map(function (k) { return [u16(0xE002 + k * 0x200), u16(0xE004 + k * 0x200)]; });
    shopNow();
    S.chars = [0, 1, 2].map(function (k) {
      var b = 0xE000 + k * 0x200, st = u8(b);
      var nm = SOM.decode(RAM.subarray(0xCC00 + k * 12, 0xCC00 + k * 12 + 12));
      return {
        k: k, joined: !!(st & 1) && !(st & 0x80), away: !!(st & 0x80), name: nm,
        lv: u8(b + 0x181) + 1, hp: u16(b + 0x182), hpMax: u16(b + 0x184), mp: u8(b + 0x186), mpMax: u8(b + 0x187),
        x: u16(b + 2), y: u16(b + 4), sx: s16(b + 0x20), sy: s16(b + 0x22), player: u8(b + 0x2C),
        status: u16(b + 0x190),
        // the game's STAT. screen (Link 0.22; RAM-MAP.md, "The status screen"): Strength, Agility, Constitution,
        // Intelligence, Wisdom; Attack, Hit %, Defense, Evade %, Magic Def (Defense and Magic Def 16 bits, as the screen's
        // code reads them: 536 and 518 at the Pure Land); the experience (24 bits)
        stats: [0x188, 0x189, 0x18A, 0x18B, 0x18C, 0x198, 0x197, -0x1A5, 0x1A4, -0x1A8].map(function (o) { return o < 0 ? u16(b - o) : u8(b + o); }),
        exp: u16(b + 0x18D) | u8(b + 0x18F) << 16,
        wlv: function (w) { var v = u8(b + 0x1C0 + (w >> 1)); return w & 1 ? v & 15 : v >> 4; },
        wexp: function (w) { return u8(b + 0x1D0 + w); },
        mlv: function (s) { var v = u8(b + 0x1C4 + (s >> 1)); return s & 1 ? v & 15 : v >> 4; },
        mexp: function (s) { return u8(b + 0x1D8 + s); }
      };
    });
    S.gold = u8(0xCC6A) | u8(0xCC6B) << 8 | u8(0xCC6C) << 16;
    S.orbsForged = function (w) { return u8(0xCFB0 + w); };
    S.orbsFound = function (w) { return u8(0xCFB8 + w); };
    S.weapon = function (w) { return u8(0xCC54 + w) !== 0xFF; };            // had, whoever holds it (RAM-MAP.md, "Watts's forge")
    // whether the party has spirit s (SPIRITS' order, the magic levels'). The flags at $CFA8 are in another order: Gnome,
    // Undine, Salamando, Sylphid, Lumina, Shade, Luna, Dryad (each named by the game's ring window on the driver, Dec 4:
    // RAM-MAP.md, "Casting by presses"). Until Link 0.26 / Dual 0.35 this read $CFA8 + s, so SKILL's MAGIC rows showed
    // the wrong spirit as had for the last four (at the Empire, Dryad for Shade) until the party had all eight
    S.spirit = function (s) { return u8(0xCFA8 + SPIRIT_FLAG[s]) !== 0; };
    // consumables: 12 bytes at $CC48, FF empty, else (count << 5) | item (0 Candy ... 10 Barrel)
    S.items = [];
    for (var ii = 0; ii < 12; ii++) { var v = u8(0xCC48 + ii); if (v !== 0xFF) S.items.push({ id: v & 31, n: v >> 5 }); }
    if (rom && isFresh(0xA24E)) kit.setStyle(u8(0xA24E));
    // the story's step: the first in hints.js whose event flag hasn't reached its value (STORY-FLAGS.md)
    S.flags = RAM.subarray(0xCF00, 0xD000);
    S.step = hint && isFresh(0xCF00) && S.field ? hint.step(S.flags) : null;
    if (!DUAL && hintOn() && !S.loading && !S.flammie) hintGround(true);   // the Link's reads take a second: ready before the hint opens
    bagWatch();
    foes();
    missWatch();
    endWatch();
  }

  // ------------------------------------------------------------------ what a chest gave
  /* A chest opens in an event (som-decomp: event 1F 0C, contents gold, an item or a weapon's orb), so the page would only
   * dim. Instead: the bag as it was in play is kept, and while a scene holds the party, anything gained shows on a card with
   * what it does (our words). Gold spent at the same time means a shop, not a find. */
  var ITEM_NOTE = ['Restores 100 HP.', 'Restores 250 HP.', 'Restores all HP.', 'Restores 50 MP.', 'Cures poison and other ailments.',
    'Brings a fallen ally back to life.', 'Takes you back to a dungeon\'s entrance.', 'Calls Flammie.', 'Turns you into a Moogle, or back.',
    'Shrinks you, or brings you back to size.', 'Hides you in a barrel.'];
  /** How many of an item you have, against the 4 you can carry (Link 0.23 / Dual 0.30: "You carry 1 of 4." read as the
   *  first of four pieces). */
  function carryLine(have) { return have >= 4 ? 'You have 4, the most you can carry.' : have ? 'You have ' + have + '. You can carry 4.' : 'You have none.'; }
  var bagBase = null, found = null, foundDrawn = null, iconCache = {};
  // when the page's look at the game last jumped (poll), and what it saw the poll before
  var lookAt = 0, seenLoads = -1, wasField = false, wasMap = -1, wasLocked = false, wasPos = null;
  /** Every hero in the party (joined, not away) more than 8 tiles from where the last poll saw them, on the same map, the
   *  game free both times: a state loaded onto the same map, which RetroArch doesn't tell the Link of. Walking moves about
   *  3 px a frame at most; ALLIES KEEP UP and the game move one ally, not the party; Flammie's map loops, so not there. */
  function partyJumped() {
    if (!wasPos || S.flammie) return false;
    var n = 0;
    for (var k = 0; k < 3; k++) {
      var b = 0xE000 + k * 0x200, st = u8(b);
      if (!(st & 1) || (st & 0x80)) continue;
      if (Math.abs(u16(b + 2) - wasPos[k][0]) <= 128 && Math.abs(u16(b + 4) - wasPos[k][1]) <= 128) return false;
      n++;
    }
    return n > 0;
  }
  /* Doors (Dual 0.37 / Link 0.28): the page keeps its picture through one. Until Dual 0.36 each turned it dim for about
   * a second, as a scene does. On the driver (Dec 4, 18 ways out; ..\som-dual\tests\doorcheck.py) a door
   * takes the game 1-3 s:
   *   - the new map is written 2 frames before the screen starts to fade ($E6 counting down, 56 frames);
   *   - the load (13 frames, $E6 bit 7) moves the party to the new place;
   *   - the screen fades in with control taken ($D9 bit 7, $D0 = 1);
   *   - control comes back up to 87 frames after that, the party walking in.
   * A way out at a map's edge takes control first ($D0 = 1, the party walking off): the map changes 7 frames later and
   * the fade begins about 0.4 s in. One that is a door record alone, with no event, changes the map at once, takes no
   * control, and fades 31-43 frames later (Dec 26): there $E1 says that a door is being taken (not 0 from the frame after,
   * until the party has walked in). Until Dual 0.66 / Link 0.40 the page let go of those after 0.1 s: MAP marked the old
   * place's ground with the new place's ways out for half a second, and the Link went quiet for a second and a half.
   * Until Dual 0.36 the page went quiet for all of a door. Now, from the first sign of one in play (the map changed, a
   * load began, or $D0 = 1; no ring open, no state loaded), the page holds the picture it last drew in play (heldCv)
   * until the load is over: what it reads meanwhile is half the new place's (its map with the old place's spots, the
   * objects cleared, the Dual's video memory being written). Then it draws the new place while the party walks in. It
   * goes quiet as before when the door runs into a scene (a dialogue: $D0 above 1; control still taken 3 s after the
   * load), or when it was no door: a ring opened; the map changed with the game free, $E1 0 and no load 0.25 s on (a
   * test's poke; the Link: a state loaded in RetroArch); no load 1.5 s on; 6 s at most. */
  var door = null, heldCv = document.createElement('canvas'), heldG = heldCv.getContext('2d'), heldAt = 0, doorDrawn = '';
  function doorWatch(loads) {
    var now = Date.now(), ev = u8(0xD0);
    if (S.field && wasField && !wasLocked && !S.ring && loads === seenLoads && ev <= 1 && (S.loading || S.map !== wasMap || ev === 1) &&
        !(door && !door.gone && !door.loaded))                     // (the load of a door being taken already is that door's)
      door = { at: now, loaded: false, off: 0, gone: false };
    if (!door) return;
    if (S.loading) door.loaded = true;
    else if (door.loaded && !door.off) door.off = now;             // the load is over: the new place from here
    if (!S.field || loads !== seenLoads || (!S.locked && !staleNow() && (door.loaded || !u8(0xE1)))) door = null;   // the party's back in hand
  }
  /** What a door shows now: 'held' (the picture from before it), 'live' (the new place as the party walks in) or '' (no
   *  door, or no longer one: the page's own rules, quiet in a scene). */
  function doorPhase() {
    if (!door || door.gone || !S.ok || !S.field) return '';
    var now = Date.now(), t = now - door.at;
    if (u8(0xD0) > 1 || S.ring || t > 6000 || (!door.loaded && (t > 1500 || (t > 250 && !S.locked && !u8(0xE1)))) || (door.off && now - door.off > 3000)) {
      door.gone = true;
      return '';
    }
    if (door.off) return 'live';
    return heldAt >= door.at - 500 && heldCv.width === W && heldCv.height === H ? 'held' : '';
  }
  /** A ring icon (16 x 16) from the ROM, as the game's rings draw them (Link 0.14 / Dual 0.18; RAM-MAP.md, "Ring icons"):
   *  icon k's four 8 x 8 tiles at 0x128400 + 96 k (top left, top right, bottom left, bottom right), three bytes a row; a
   *  pixel's three bits give code 7 clear, codes 1-5 the five colours of palette p at 0x12C900 + 10 p. Which icon and
   *  palette a thing has: a byte pair in the table at 0x18FD60 (the game's $D0:CF87 reads it for a shop's ring):
   *  equipment e at 0x18FE72 + 2 e, weapon kind w at forge level L at 0x18FDE2 + 2 (9 w + L), item n at 0x18FEF0 + 2 n
   *  (157 + n and 133 + n; the Barrel's 167, 149). Each equals the ring's sprite in video memory and CGRAM, pixel for
   *  pixel: every item (0.3), every piece of equipment and every weapon at every level (Dec 3, on the driver).
   *  grey: as the ring draws a place whose word ($18A0 + 2 place) has bit 14 set (at Watts's, no orb to forge it with):
   *  the five colours from the grey ramp at 0x10CBCC instead (the game's $D0:CBB0). */
  function ringIcon(k, p, grey) {
    if (!rom) return null;
    var key = k + ':' + p + (grey ? ':g' : '');
    if (iconCache[key]) return iconCache[key];
    var d = rom.d, cvs = document.createElement('canvas'); cvs.width = 16; cvs.height = 16;
    var g2 = cvs.getContext('2d'), img = g2.createImageData(16, 16), px = img.data, cb = grey ? 0x10CBCC : 0x12C900 + 10 * p;
    for (var q = 0; q < 4; q++) {
      var off = 0x128400 + 96 * k + 24 * q;
      for (var y = 0; y < 8; y++) for (var x = 0; x < 8; x++) {
        var bit = 7 - x, code = (d[off + 3 * y] >> bit & 1) | (d[off + 3 * y + 1] >> bit & 1) << 1 | (d[off + 3 * y + 2] >> bit & 1) << 2;
        if (code < 1 || code > 5) continue;
        var v = d[cb + 2 * (code - 1)] | d[cb + 2 * (code - 1) + 1] << 8, o = (((q >> 1) * 8 + y) * 16 + (q & 1) * 8 + x) * 4;
        px[o] = (v & 31) << 3 | (v & 31) >> 2; px[o + 1] = (v >> 5 & 31) << 3 | (v >> 5 & 31) >> 2; px[o + 2] = (v >> 10 & 31) << 3 | (v >> 10 & 31) >> 2; px[o + 3] = 255;
      }
    }
    g2.putImageData(img, 0, 0);
    return (iconCache[key] = cvs);
  }
  function iconAt(o, grey) { return rom ? ringIcon(rom.d[o], rom.d[o + 1], grey) : null; }
  /** Item n's icon (0-10), equipment e's (1-62), weapon kind w's at forge level L (0-8). */
  function itemIcon(n) { return n >= 0 && n <= 10 ? iconAt(0x18FEF0 + 2 * n) : null; }
  function gearIcon(e) { return e > 0 && e < 63 && e % 21 ? iconAt(0x18FE72 + 2 * e) : null; }
  function weaponIcon(w, L, grey) { return w >= 0 && w < 8 ? iconAt(0x18FDE2 + 2 * (9 * w + Math.max(0, Math.min(8, L || 0))), grey) : null; }
  function bagNow() {
    var it = {}, i;
    for (i = 0; i < 12; i++) { var v = u8(0xCC48 + i); if (v !== 0xFF) it[v & 31] = (it[v & 31] || 0) + (v >> 5); }
    var orbs = [], wpn = [];
    for (i = 0; i < 8; i++) { orbs.push(u8(0xCFB8 + i)); wpn.push(u8(0xCC54 + i) !== 0xFF); }
    // the equipment carried, counted by piece (Dual 0.20 / Link 0.16, so FOUND names it: it said "Armor" for a Quill
    // Cap): 12 bytes each for the helmets ($CC24), the armor ($CC30) and the armlets ($CC3C), each e (1-62) with who
    // wears it in bits 6-7 (1 the boy, 2 the girl, 3 the sprite); FF none; the twelfth FE at every state seen, an end
    // (RAM-MAP.md, "Shops")
    var gear = {};
    for (i = 0; i < 36; i++) {
      var b = u8(0xCC24 + i), e = b & 0x3F;
      if (b !== 0xFF && !(b === 0xFE && i % 12 === 11) && e > 0 && e < 63 && e % 21) gear[e] = (gear[e] || 0) + 1;
    }
    return { it: it, orbs: orbs, wpn: wpn, gear: gear, gold: u8(0xCC6A) | u8(0xCC6B) << 8 | u8(0xCC6C) << 16 };
  }
  function bagWatch() {
    if (!S.field || !isFresh(0xCC48) || !isFresh(0xCFB8)) return;
    var now = bagNow(), since = lookAt + (DUAL ? 0 : 700);
    // The bag in play only from a read made since the page's look at this game began (poll: lookAt). Dual 0.20 / Link
    // 0.16: the bag was read once a second, so for up to a second after a load or CONTINUE the page held the last game's
    // (or, at its first look, zeros) as the bag in play, and a scene then listed the whole bag as FOUND. The Link's reads
    // come from RetroArch.java's cache, refreshed about every 300 ms: 0.7 s, as MAP waits.
    var current = fresh[0xCC] > since && fresh[0xCF] > since;
    // a ring, or a shop's ring closed in the last 3 s: nothing is found there, and a sale's gold isn't a find (0.13: a
    // shop is quiet, so a sale's gold read as a chest's)
    if (S.ring || Date.now() - shopSeen < 3000 || !S.locked) { bagBase = current ? now : null; return; }
    if (!bagBase) return;                                   // a scene with no bag in play known: nothing is called found
    var gains = [], i;
    if (now.gold < bagBase.gold) { bagBase = now; return; }                      // a purchase, not a find
    for (var id in now.it) if ((now.it[id] || 0) > (bagBase.it[id] || 0)) gains.push({ kind: 'item', id: +id, n: now.it[id] - (bagBase.it[id] || 0), have: now.it[id] });
    for (i = 0; i < 8; i++) if (now.orbs[i] > bagBase.orbs[i]) gains.push({ kind: 'orb', w: i, have: now.orbs[i] });
    for (i = 0; i < 8; i++) if (now.wpn[i] && !bagBase.wpn[i]) gains.push({ kind: 'weapon', w: i });
    for (var e in now.gear) if (now.gear[e] > (bagBase.gear[e] || 0)) gains.push({ kind: 'gear', e: +e });
    if (now.gold > bagBase.gold) gains.push({ kind: 'gold', n: now.gold - bagBase.gold });
    if (gains.length) { found = { gains: gains, until: Date.now() + 4000 }; bagBase = now; }
  }
  /** The card: FOUND, each thing's name in the game's letters and what it does. */
  function drawFound() {
    if (!found || Date.now() > found.until) { found = null; return; }
    var w = Math.min(W - 16, 300), x = (W - w) / 2 | 0, lines = [['FOUND', 'y']];
    found.gains.forEach(function (gn) {
      if (gn.kind === 'item') {
        var nm = names ? names.items[gn.id] || '?' : '?';
        lines.push([nm + (gn.n > 1 ? ' x' + gn.n : ''), 'w', itemIcon(gn.id)]);
        wrap(ITEM_NOTE[gn.id] || '', w - 24, true).forEach(function (l) { lines.push([l, 'l']); });
        lines.push([carryLine(gn.have), 'g']);
      } else if (gn.kind === 'orb') {
        lines.push([WEAPONS[gn.w] + '\'s Orb', 'w']);
        wrap('Take it to Watts to forge the ' + WEAPONS[gn.w] + ' one level higher.', w - 24, true).forEach(function (l) { lines.push([l, 'l']); });
      } else if (gn.kind === 'weapon') {
        lines.push([WEAPONS[gn.w], 'w']);
        wrap('A new kind of weapon: equip it from the ring menu.', w - 24, true).forEach(function (l) { lines.push([l, 'l']); });
      } else if (gn.kind === 'gear') {
        // a piece of equipment (Dual 0.20 / Link 0.16; until then only "Armor"): its ring icon, name and kind as the shop
        // card has them, what it gives (the ROM's record) and who in the party can wear it
        var slot = gn.e < 21 ? 0 : gn.e < 42 ? 1 : 2, kind = GEAR_KIND[slot], kw = TW(kind, true), st = rom ? rom.gearStats(gn.e) : null;
        lines.push([fit(names ? names.gear[gn.e] || '?' : '?', w - 24 - kw - 30), 'w', gearIcon(gn.e), kind]);
        if (st) {
          wrap('Gives ' + st.def + ' defense, ' + st.eva + '% evade, ' + st.mdef + ' magic defense.', w - 24, true).forEach(function (l) { lines.push([l, 'l']); });
          var party = (S.chars || []).filter(function (c) { return c.joined || c.away; });
          var can = party.filter(function (c) { return st.who & (0x80 >> c.k); }).map(function (c) { return c.name || '?'; });
          var who = !party.length ? '' : !can.length ? 'No one in the party can wear it.' : can.length === party.length && party.length > 1 ?
            'Everyone in the party can wear it.' : can.length === 1 ? can[0] + ' can wear it.' : can.slice(0, -1).join(', ') + ' and ' + can[can.length - 1] + ' can wear it.';
          if (who) wrap(who, w - 24, true).forEach(function (l) { lines.push([l, 'g']); });
        }
      } else if (gn.kind === 'gold') {
        lines.push([fmt(gn.n) + ' GP', 'y']);
      }
    });
    // an item's line is a row of its own: the ring icon (16 x 16, from the ROM) with the name beside it. The first line 8
    // down and 7 under the last: the frame is 8 px and the letters 12 rows (0.6: FOUND and the last line crossed it)
    var h = 8, ys = [];
    lines.forEach(function (l) { ys.push(h); h += l[2] ? 20 : 13; });
    h += 7;
    var y = Math.max(32, (H - h) / 2 | 0);
    g.fillStyle = '#18181e'; g.fillRect(x + 2, y + 2, w - 4, h - 4);     // solid: the quiet screen's logo showed through
    kit.box(g, x, y, w, h);
    lines.forEach(function (l, i) {
      if (l[2]) { g.drawImage(l[2], x + 12, y + ys[i] + 1); T(l[0], x + 34, y + ys[i] + 4, l[1], true); }
      else T(l[0], x + 12, y + ys[i], l[1], true);
      if (l[2] && l[3]) T(l[3], x + w - 12 - TW(l[3], true), y + ys[i] + 4, 'g', true);     // equipment's kind, as the shop card's
    });
    foundDrawn = lines.map(function (l) { return [l[0], l[3] || '', !!l[2]]; });     // tests: text, kind, with an icon
  }

  // ------------------------------------------------------------------ the shop card (0.13)
  /* The shop card: what the thing at the top of a shop's ring is and does. The game's shops don't say it (Neko's neither).
   * A shop is a ring of up to 12 icons; the game names the one
   * at the top and its price, nothing more. While a shop's ring is open (the page is quiet then: $D9 bit 7) a card over the
   * quiet screen tells what that one is: an item's use (our words, FOUND's) and how many you carry; a piece of equipment's
   * defense, evade and magic defense (the ROM's record), and for each of the party what wearing it would change against
   * what they wear now, or that they can't wear it. RAM-MAP.md, "Shops". */
  var shopSeen = 0, shopDrawn = null, GEAR_KIND = ['Helmet', 'Armor', 'Armlet'];
  /** S.shop: null, or { sell, id, neko } while a shop's ring is open. $7D = 1 (a ring) and $1847 1 (buy) or 2 (sell): $1847
   *  is 0 in the normal ring and stays set in the field after a shop. $19D3: the game's id of the item at the ring's top,
   *  0x48 + e for equipment (e 1-20 helmets, 22-41 armor, 43-62 armlets), 0x88 + n for item n. $185B: the shopkeeper,
   *  0x99 Neko, whose prices are doubled. */
  function shopNow() {
    S.shop = null;
    if (!S.ring || !isFresh(0x1800, 1000) || !isFresh(0x19D0, 1000)) return;
    var mode = u8(0x1847), id = u8(0x19D3);
    if (mode !== 1 && mode !== 2 && mode !== 3) return;
    shopSeen = Date.now();
    // mode 3 is Watts's forge (0.14): the same ring, his weapons, $19D3 = 9 kind + level (RAM-MAP.md, "Watts's forge")
    if (mode === 3) { if (id < 72) S.shop = { watts: true, id: id, w: id / 9 | 0, lv: id % 9 }; }
    else if ((id >= 0x48 && id < 0x87 && (id - 0x48) % 21) || (id >= 0x88 && id <= 0x92)) S.shop = { sell: mode === 2, id: id, neko: u8(0x185B) === 0x99 };
    found = null;                                            // a chest's card from before the shop: the shop's card instead
  }
  /** A small arrow (5 x 7) for a change: up in gold, down in red, as the letters' colours. */
  function arrow(x, y, up) {
    g.fillStyle = up ? '#f8d048' : '#f86858';
    var rows = up ? [[2, 1], [1, 3], [0, 5], [2, 1], [2, 1], [2, 1], [2, 1]] : [[2, 1], [2, 1], [2, 1], [2, 1], [0, 5], [1, 3], [2, 1]];
    rows.forEach(function (r, i) { g.fillRect(x + r[0], y + i, r[1], 1); });
  }
  function drawShop() {
    var sh = S.shop;
    if (!sh || !rom || !names) { shopDrawn = null; return; }
    var w = Math.min(W - 16, 300), x = (W - w) / 2 | 0, inner = w - 24, rows = [], said = [], table = [];
    function line(s, c) { said.push(s); rows.push([13, function (y) { T(s, x + 12, y, c, true); }]); }
    function lines(s, c) { wrap(s, inner, true).forEach(function (l) { line(l, c); }); }
    var forge = null, grey = false;
    if (sh.watts) {
      // Watts's forge (0.14), a ring like a shop's: the weapon at the ring's top with its icon at its level, the next
      // level's name and icon, the orbs found and used for its kind, and whether he can forge it now, by the game's own
      // checks in its order ($C0:7B95): 8 times at most, an orb used for each (not more than found), then the price
      // (0x18FCFB + 2 level: 200 to 25000 GP; the gold is checked only after "Okay?", so the game's window doesn't say)
      var wk = sh.w, lv = sh.lv, kn = WEAPONS[wk] || '', knw = TW(kn, true), wn = fit(names.weapons[sh.id] || '?', inner - knw - 30);
      var used = S.orbsForged(wk), got = S.orbsFound(wk), price = lv < 8 ? rom.d[0x18FCFB + 2 * lv] | rom.d[0x18FCFC + 2 * lv] << 8 : 0;
      var holder = u8(0xCC54 + wk) >> 6, who = holder && S.chars ? S.chars[holder - 1] : null;
      // grey, as his ring draws a weapon with no orb to forge it with (the game's mark, $18A0 bit 14: used < 8 and < found)
      grey = !(used < 8 && used < got);
      said.push(wn, kn);
      rows.push([20, function (y) {
        var ic = weaponIcon(wk, lv, grey); if (ic) g.drawImage(ic, x + 12, y + 1);
        T(wn, x + 34, y + 4, 'w', true); T(kn, x + w - 12 - knw, y + 4, 'g', true);
      }]);
      if (lv < 8) {
        var nx = fit('Level ' + (lv + 1) + ': ' + (names.weapons[sh.id + 1] || '?'), inner - 22);
        said.push(nx);
        rows.push([20, function (y) { var ic = weaponIcon(wk, lv + 1); if (ic) g.drawImage(ic, x + 12, y + 1); T(nx, x + 34, y + 4, 'l', true); }]);
      }
      lines('Orbs for it: ' + got + ' found, ' + used + ' used.', 'l');
      forge = lv >= 8 || used >= 8 ? 'best' : used >= got ? 'orb' : S.gold < price ? 'gold' : 'can';
      if (forge === 'best') lines('Forged as far as it goes.', 'g');
      else if (forge === 'orb') lines(got ? 'He needs another orb for it.' : 'He needs an orb for it.', 'g');
      else if (forge === 'gold') lines('He asks ' + fmt(price) + ' GP. You have ' + fmt(S.gold) + '.', 'r');
      else lines('He can forge it now for ' + fmt(price) + ' GP.', 'y');
      if (who && who.name) lines(who.name + ' holds it.', 'g');
    } else if (sh.id >= 0x88) {
      // an item: its icon and name, what it does, how many you carry
      var n = sh.id - 0x88, have = 0, nm = fit(names.items[n] || '?', inner - 22);
      (S.items || []).forEach(function (it) { if (it.id === n) have += it.n; });
      said.push(nm);
      rows.push([20, function (y) { var ic = itemIcon(n); if (ic) g.drawImage(ic, x + 12, y + 1); T(nm, x + 34, y + 4, 'w', true); }]);
      wrap(ITEM_NOTE[n] || '', inner, true).forEach(function (l) { line(l, 'l'); });
      line(carryLine(have), 'g');
    } else {
      // equipment: its name and kind; a table: what it gives (defense, evade, magic defense), then a row for each of the
      // party (0.13's first look wrapped these values in a sentence, a word to its last line)
      var e = sh.id - 0x48, slot = e < 21 ? 0 : e < 42 ? 1 : 2, st = rom.gearStats(e), kind = GEAR_KIND[slot], kw = TW(kind, true);
      // its ring icon beside the name, as an item's (0.14: the ROM has one for each piece of equipment)
      var gn = fit(names.gear[e] || '?', inner - kw - 30), gives = [String(st.def), st.eva + '%', String(st.mdef)];
      said.push(gn, kind);
      rows.push([20, function (y) {
        var ic = gearIcon(e); if (ic) g.drawImage(ic, x + 12, y + 1);
        T(gn, x + 34, y + 4, 'w', true); T(kind, x + w - 12 - kw, y + 4, 'g', true);
      }]);
      var party = (S.chars || []).filter(function (c) { return c.joined || c.away; });
      // columns: the names, then the values; under each hero, what wearing it changes against what they wear now (+$1E0 +
      // slot; 0, 21 or 42 is nothing): an arrow and the amount, gold up and red down, grey 0
      var heads = ['Def', 'Evade', 'M.Def'], nw = TW('Gives', true);
      party.forEach(function (c) { nw = Math.max(nw, TW(c.name || '?', true)); });
      nw = Math.min(nw, inner * 0.36 | 0);
      var cx0 = x + 12 + nw + 6, cw = (inner - nw - 6) / 3;
      said.push.apply(said, heads); said.push('Gives'); said.push.apply(said, gives);
      rows.push([13, function (y) { heads.forEach(function (hd, i) { T(hd, cx0 + cw * i + (cw - TW(hd, true)) / 2, y, 'g', true); }); }]);
      rows.push([13, function (y) {
        T('Gives', x + 12, y, 'g', true);
        gives.forEach(function (s, i) { T(s, cx0 + cw * i + (cw - TW(s, true)) / 2, y, 'l', true); });
      }]);
      if (party.length) {
        rows.push([4, function () {}]);
        party.forEach(function (c) {
          var worn = u8(0xE000 + c.k * 0x200 + 0x1E0 + slot), can = !!(st.who & (0x80 >> c.k)), pn = fit(c.name || '?', nw);
          var was = worn % 21 && (worn / 21 | 0) === slot ? rom.gearStats(worn) : { def: 0, eva: 0, mdef: 0 };
          var note = !can ? 'can\'t wear it' : worn === e ? 'wears it now' : '';
          said.push(pn); if (note) said.push(note);
          table.push({ k: c.k, worn: worn, note: note, d: note ? null : [st.def - was.def, st.eva - was.eva, st.mdef - was.mdef] });
          rows.push([13, function (y) {
            T(pn, x + 12, y, can ? 'w' : 'g', true);
            if (note) { T(note, cx0 + (cw - TW(heads[0], true)) / 2, y, 'g', true); return; }
            [st.def - was.def, st.eva - was.eva, st.mdef - was.mdef].forEach(function (d, i) {
              var s = String(Math.abs(d)) + (i === 1 && d ? '%' : ''), tw = TW(s, true) + (d ? 7 : 0), cx = cx0 + cw * i + (cw - tw) / 2 | 0;
              if (d) arrow(cx, y + 1, d > 0);
              T(s, cx + (d ? 7 : 0), y, d > 0 ? 'y' : d < 0 ? 'r' : 'g', true);
            });
          }]);
        });
      }
    }
    // Neko's prices are the usual ones doubled (the game's $C0:7CE5 for his species, $185B = 0x99), to buy only
    if (sh.neko && !sh.sell) { rows.push([4, function () {}]); wrap('Neko charges double.', inner, true).forEach(function (l) { line(l, 'g'); }); }
    var h = 8; rows.forEach(function (r) { h += r[0]; }); h += 7;
    var y = Math.max(32, (H - h) / 2 | 0), yy = y + 8;
    g.fillStyle = '#18181e'; g.fillRect(x + 2, y + 2, w - 4, h - 4);     // solid, as FOUND's: the logo shows through otherwise
    kit.box(g, x, y, w, h);
    rows.forEach(function (r) { r[1](yy); yy += r[0]; });
    // the ring icon's pair (tile, palette) the card drew, for the tests to hold against the game's ring slot
    var io = sh.watts ? 0x18FDE2 + 2 * sh.id : sh.id >= 0x88 ? 0x18FEF0 + 2 * (sh.id - 0x88) : 0x18FE72 + 2 * (sh.id - 0x48);
    shopDrawn = { id: sh.id, sell: sh.sell, watts: !!sh.watts, box: [x, y, w, h], said: said, table: table,
      gives: !sh.watts && sh.id < 0x88 ? [st.def, st.eva, st.mdef] : null, icon: [rom.d[io], rom.d[io + 1]], grey: grey,
      forge: forge, price: sh.watts && sh.lv < 8 ? price : null };
  }

  // ------------------------------------------------------------------ monsters and bosses
  /** The objects after the party ($7E:E600 on, $200 apart): the ones alive with HP. Species past "Treasure Chest" in the
   *  game's list are its bosses. Kept 2 s after the last is seen, so a card doesn't flicker; beaten stays beaten. `list` is
   *  that kept list (emptied only by another map: read it with `until`); `now` is the last reading's alone, for what a tap
   *  acts on (TAP TO CAST's targets: the Duo, Dual 0.35, offered a monster the allies had killed, and the core refused). */
  var fight = { list: [], now: [], until: 0, boss: null };
  function foes() {
    var list = [], now = Date.now();
    for (var k = S.flammie ? 15 : 3; k < 15; k++) {          // (in flight the records are the place's he left)
      var b = 0xE000 + k * 0x200;
      if (!isFresh(b + 0x180, 1000) || !u8(b)) continue;     // +$00 0: a slot the game has freed (0.21)
      var sp = u8(b + 0x180), hp = u16(b + 0x182), mx = u16(b + 0x184);
      if (sp >= 0xF0 || !mx || mx > 30000 || hp > mx) continue;
      var sx = s16(b + 0x20), sy = s16(b + 0x22);
      if (sx < -96 || sx > 352 || sy < -32 || sy > 256) continue;          // not on (or near) the screen
      var nm = names ? (sp < names.enemies.length ? names.enemies[sp] : names.afterEnemies[sp - names.enemies.length] || '') : '';
      if (nm === 'Crystal Orb' || nm === 'Treasure Chest' || nm === '?' || nm === '') continue;
      var boss = !!names && sp >= names.enemies.length + 3;
      list.push({ k: k, sp: sp, name: nm, hp: hp, max: mx, boss: boss, x: u16(b + 2), y: u16(b + 4) });
    }
    if (fight.map !== S.map) { fight.list = []; fight.boss = null; fight.until = 0; fight.map = S.map; }
    fight.now = list;
    if (list.length) { fight.list = list; fight.until = now + 2000; }
    list.forEach(noteMet);                     // LIVES HERE: met; the Dual keeps one picture a kind (the fight card's too)
    var boss = list.filter(function (f) { return f.boss; })[0];
    if (boss) {
      if (!fight.boss || fight.boss.sp !== boss.sp) fight.boss = { sp: boss.sp, name: boss.name, max: boss.max, hp: boss.hp, trail: boss.hp };
      fight.boss.hp = Math.min(fight.boss.hp, boss.hp) === boss.hp ? boss.hp : boss.hp;
      fight.boss.max = boss.max;
    } else if (fight.boss && now > fight.until) fight.boss = null;
    if (fight.boss) fight.boss.trail += (fight.boss.hp - fight.boss.trail) * 0.15;
  }

  // ------------------------------------------------------------------ MISS (Dual 0.21 / Link 0.17)
  /* MISS: a blow that lands on a monster can still do nothing, because the game rolls dice for it behind the scenes, and
   * many players take that for a fault. When the game's hit roll fails ($C0:505B) it shows
   * nothing at all. The Dual's core sees each one the frame it happens (native/somfix.inc, N.misses(): "seq,k,sp,ago;...",
   * ago in frames) and draws MISS on the game's own screen too. The Link reads the monster's reaction: +$011 goes to
   * $8C-$8F (it dodges) on a miss and stays 15-26 frames, where a hit leaves 00, 04, 80, 88 or 89 (RAM-MAP.md, "A hit that
   * does nothing"); so while the fight card is up its monsters are read at every poll, polled hot by RetroArch.java (poll).
   * A MISS shows for MISS_MS on the fight card's row and over the monster on MAP. */
  var MISS_MS = 1000, missAt = {}, missSeq = -1, missAct = {}, missHp = {}, missMap = -1, missLook = 0, missHot = '';
  function dodging(a) { return a >= 0x8C && a <= 0x8F; }
  function missWatch() {
    var now = Date.now();
    if (S.map !== missMap || lookAt !== missLook) { missAt = {}; missAct = {}; missHp = {}; missMap = S.map; missLook = lookAt; }
    if (N.misses) {
      var s = ''; try { s = N.misses() || ''; } catch (e) { s = ''; }
      var top = missSeq;
      s.split(';').forEach(function (t) {
        var p = t.split(',').map(Number);
        if (p.length < 4 || p.some(isNaN)) return;
        var at = now - p[3] * 1000 / 60, m = missAt[p[1]];
        if (p[0] > missSeq && (!m || m.at < at)) missAt[p[1]] = { at: at, sp: p[2], seq: p[0] };
        if (p[0] > top) top = p[0];
      });
      missSeq = top;
      return;
    }
    for (var k = 3; k < 15; k++) {
      var b = 0xE000 + k * 0x200;
      if (!isFresh(b, 1000) || !isFresh(b + 0x180, 1000)) { missAct[k] = null; continue; }
      var sp = u8(b + 0x180), hp = u16(b + 0x182), mx = u16(b + 0x184), act = u8(b + 0x11);
      var ok = sp < 0x80 && mx && mx <= 30000 && hp && hp <= mx;
      if (ok && missAct[k] != null && dodging(act) && !dodging(missAct[k]) && hp === missHp[k]) missAt[k] = { at: now, sp: sp };
      missAct[k] = ok ? act : null; missHp[k] = hp;
    }
  }
  /** How far through its time monster k's MISS is (0-1), or -1 when none shows. */
  function missAge(k, sp) {
    var m = missAt[k]; if (!m || m.sp !== sp) return -1;
    var a = (Date.now() - m.at) / MISS_MS;
    return a >= 0 && a < 1 ? a : -1;
  }

  // ------------------------------------------------------------------ input
  var hits = [], down = null, drag = null, follow = true, dragAt = 0, sel = null;
  // label: what the tap is, for the tests' list of every tap box (__som.hits, tests/targets.py, Link 0.23 / Dual 0.30)
  function hit(x, y, w, h, fn, dragFn, label) { hits.push({ x: x, y: y, w: w, h: h, fn: fn, drag: dragFn, label: label }); }
  function pos(e) {
    var r = cv.getBoundingClientRect(), x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
    if (LOOK) { var q = LOOK.from(x, y); x = q[0]; y = q[1]; }      // a curved CRT shows the page bent: the point under the finger
    return [x * W, y * H];
  }
  function find(p) { for (var i = hits.length - 1; i >= 0; i--) { var h = hits[i]; if (p[0] >= h.x && p[0] < h.x + h.w && p[1] >= h.y && p[1] < h.y + h.h) return h; } return null; }
  /* Signing (Link 0.34 / Dual 0.52; the Dual Playbook's "Tap to sign"): one pointer draws, the first down (signing: its id),
   * and nothing else on the glass does anything until it lifts (a resting palm). For PAD_WAIT after the end card's parts
   * trade places (end.padAt) a press is dropped whole, its lift too: the second half of a double tap would land on what
   * came up under the finger. press: a box whose job is done as the finger lifts, even if it moved (the card's field). */
  var PAD_WAIT = 250, signing = null;
  var touchAt = 0;                                            // the last press, lift or wheel (skillIds)
  cv.addEventListener('pointerdown', function (e) {
    touchAt = Date.now();
    if (signing !== null) return;
    if (end.open && Date.now() - end.padAt < PAD_WAIT) { down = null; return; }
    var p = pos(e); down = { p: p, h: find(p), moved: 0, last: p, id: e.pointerId };
    if (down.h && down.h.sig) { signing = e.pointerId; try { cv.setPointerCapture(e.pointerId); } catch (x) {} }
    if (down.h && down.h.start) down.h.start(p);
  });
  cv.addEventListener('pointermove', function (e) {
    if (!down || e.pointerId !== down.id) return; var p = pos(e), dx = p[0] - down.last[0], dy = p[1] - down.last[1];
    down.moved += Math.abs(dx) + Math.abs(dy); down.last = p;
    if ((down.moved > 4 || (down.h && down.h.sig)) && down.h && down.h.drag) down.h.drag(dx, dy, p);
  });
  cv.addEventListener('pointerup', function (e) {
    touchAt = Date.now();
    if (e.pointerId === signing) signing = null;
    if (!down || e.pointerId !== down.id) return;
    var d = down; down = null;
    if (d.h && d.h.press) d.h.press(d.p); else if (d.moved <= 6 && d.h && d.h.fn) d.h.fn(d.p);
  });
  cv.addEventListener('pointercancel', function (e) {
    if (e.pointerId === signing) signing = null;
    if (down && e.pointerId === down.id) down = null;
  });
  document.addEventListener('contextmenu', function (e) { e.preventDefault(); });

  // ------------------------------------------------------------------ drawing helpers
  function T(s, x, y, c, tight) { return kit.text(g, s, x | 0, y | 0, c, tight); }
  function TW(s, tight) { return kit.width(s, tight); }
  function button(label, x, y, w, h, fn, lit) {
    kit.box(g, x, y, w, h);
    if (lit) { g.fillStyle = 'rgba(248,208,72,0.25)'; g.fillRect(x + 3, y + 3, w - 6, h - 6); }
    var lw = TW(label, true);
    T(label, x + (w - lw) / 2, y + (h - 12) / 2 + 1, lit ? 'y' : 'w', true);
    hit(x, y, w, h, fn, null, label);
  }
  /* A scrolling view (Link 0.29 / Dual 0.40), for what a small screen can't hold: on the AYN Thor's lower one SKILL's magic
   * and the last rows of the stats card were out of reach. draw() draws cw x ch of content from x0, y0 as if the view
   * were that big; the view shows w x h of it, dragged by finger (and turned by a mouse's wheel). The taps draw() makes
   * move with it and are cut to the view (Portrait of Ruin Dual's lesson: a whole box past the view takes taps from the
   * tabs), and dragging on one scrolls. A view not drawn the frame before starts at its top left; gold marks 2 px thick
   * in dark tracks at its right and bottom edges say where it is. Returns { ox, oy, drag } (drag null where it all fits). */
  var scrolls = {}, frameNo = 0;
  function scrollBox(key, x0, y0, w, h, cw, ch, draw) {
    var mx = Math.max(0, Math.ceil(cw - w)), my = Math.max(0, Math.ceil(ch - h));
    var s = scrolls[key];
    if (!s || s.seen < frameNo - 1) s = scrolls[key] = { ox: 0, oy: 0 };
    s.seen = frameNo;
    s.ox = Math.max(0, Math.min(mx, Math.round(s.ox))); s.oy = Math.max(0, Math.min(my, Math.round(s.oy)));
    if (!mx && !my) { draw(); return { ox: 0, oy: 0, drag: null }; }
    var fx = s.ox, fy = s.oy;                                 // this frame's offset (a drag moves s on)
    function drag(dx, dy) { s.ox = Math.max(0, Math.min(mx, s.ox - dx)); s.oy = Math.max(0, Math.min(my, s.oy - dy)); }
    hit(x0, y0, w, h, null, drag, key + ' scroll');           // under the content's own taps
    var n0 = hits.length;
    g.save(); g.beginPath(); g.rect(x0, y0, w, h); g.clip(); g.translate(-fx, -fy);
    try { draw(); } finally { g.restore(); }
    for (var i = n0; i < hits.length; i++) {
      var b = hits[i], l = Math.max(x0, b.x - fx), t = Math.max(y0, b.y - fy);
      var r = Math.min(x0 + w, b.x - fx + b.w), d = Math.min(y0 + h, b.y - fy + b.h);
      b.x = l; b.y = t; b.w = Math.max(0, r - l); b.h = Math.max(0, d - t);
      if (!b.drag) b.drag = drag;
    }
    for (var j = hits.length - 1; j >= n0; j--) if (!hits[j].w || !hits[j].h) hits.splice(j, 1);   // wholly out of the view
    g.fillStyle = 'rgba(0,0,0,0.5)';
    if (my) g.fillRect(x0 + w - 3, y0 + 2, 3, h - 4);
    if (mx) g.fillRect(x0 + 2, y0 + h - 3, w - 4 - (my ? 3 : 0), 3);
    g.fillStyle = kit.css.y;
    if (my) { var th = Math.max(8, Math.round((h - 4) * h / ch)); g.fillRect(x0 + w - 2, y0 + 2 + Math.round((h - 4 - th) * fy / my), 2, th); }
    if (mx) { var tw = Math.max(8, Math.round((w - 4 - (my ? 3 : 0)) * w / cw)); g.fillRect(x0 + 2 + Math.round((w - 4 - (my ? 3 : 0) - tw) * fx / mx), y0 + h - 2, tw, 2); }
    drawnLog.scrolls[key] = { view: [x0, y0, w, h], size: [cw, ch], at: [fx, fy], max: [mx, my], drag: drag };
    return { ox: fx, oy: fy, drag: drag };
  }
  cv.addEventListener('wheel', function (e) {
    var p = pos(e), k = W / cv.getBoundingClientRect().width;
    Object.keys(drawnLog.scrolls).forEach(function (key) {
      var v = drawnLog.scrolls[key], b = v.view;
      if (p[0] < b[0] || p[0] >= b[0] + b[2] || p[1] < b[1] || p[1] >= b[1] + b[3]) return;
      var dx = e.deltaX, dy = e.deltaY;
      if (!v.max[1] || e.shiftKey) { dx = dx || dy; dy = 0; }  // a view that scrolls only across takes the wheel across
      v.drag(-dx * k, -dy * k); touchAt = Date.now(); e.preventDefault();
    });
  }, { passive: false });
  /** Settings: a gear at the right end of the header, on every tab and on the quiet screen, as the family's other Links have
   *  it. Drawn by hand, 13 x 13 pixels (Soul Blazer Link's). */
  var GEAR_PX = (function () {
    var rows = ['.....XXX.....', '.XX..XXX..XX.', '.XXXXXXXXXXX.', '..XXXXXXXXX..', '..XXX...XXX..', 'XXXX.....XXXX', 'XXXX.....XXXX',
      'XXXX.....XXXX', '..XXX...XXX..', '..XXXXXXXXX..', '.XXXXXXXXXXX.', '.XX..XXX..XX.', '.....XXX.....'], m = [];
    rows.forEach(function (r, y) { for (var x = 0; x < r.length; x++) if (r[x] === 'X') m.push([x, y]); });
    return m;
  })();
  var GEAR_W = 24;
  function gearBtn() {
    var x = W - GEAR_W - 3, y = 3, open = overlay === 'settings' || overlay === 'states';
    kit.box(g, x, y, GEAR_W, 24);
    if (open) { g.fillStyle = 'rgba(248,208,72,0.25)'; g.fillRect(x + 3, y + 3, GEAR_W - 6, 18); }
    g.fillStyle = kit.css[open ? 'y' : 'w'];
    GEAR_PX.forEach(function (p) { g.fillRect(x + 5 + p[0], y + 5 + p[1], 1, 1); });
    // its tap: the header's height and to the screen's edge (0.23: the box alone was 26 dp on the side panel)
    hit(x - 2, 0, W - x + 2, 30, function () { overlay = open ? null : 'settings'; }, null, 'gear');
  }
  /** A setting's row: its name, and ON / OFF, or vals [on's word, off's word] for a choice of two (WINDOWS: GREY or BLUE,
   *  Link 0.23 / Dual 0.30: "GREY WINDOWS: OFF" didn't say what OFF gives), both gold then: neither is "off". */
  function toggle(label, on, x, y, w, fn, vals) {
    kit.box(g, x, y, w, 24);                              // 24, the capitals 7 down: at 22 and 5 the frame crossed them (0.6)
    var v = vals ? vals[on ? 0 : 1] : on ? 'ON' : 'OFF', vw = vals ? Math.max(TW(vals[0], true), TW(vals[1], true)) : TW('OFF', true);
    T(fit(label, w - 26 - vw), x + 10, y + 7, 'w', true);
    T(v, x + w - 10 - TW(v, true), y + 7, vals || on ? 'y' : 'g', true);
    hit(x, y, w, 24, fn, null, label);
  }
  function wrap(s, px, tight) {
    var out = [], line = '';
    String(s).split(' ').forEach(function (w) {
      var t = (line ? line + ' ' : '') + w;
      if (TW(t, tight) > px && line) { out.push(line); line = w; } else line = t;
      while (line.length > 1 && TW(line, tight) > px) {          // a word wider than the line (a class name): cut it
        var k = line.length - 1;
        while (k > 1 && TW(line.slice(0, k), tight) > px) k--;
        out.push(line.slice(0, k)); line = line.slice(k);
      }
    });
    if (line) out.push(line);
    return out;
  }
  /** Text from outside the page (Android's words) in the game's letters: what the font has no glyph for left out. */
  function letters(s) { return String(s).replace(/[^A-Za-z0-9 .,\/':%!&?-]/g, ''); }
  /* Text in a window, at the Retroid Pocket Duo's sizes (tests/textfit.py, 0.6): the game's letters are 12 rows with the
   * descenders (capitals 9) and its window frames 8 px a side in every Window Edit style. So a window's first line is 7 down,
   * a line every 13, and the window 14 + 13 n high; a one-line button or row is 24 high, its capitals 7 down. Narrower, the
   * frame's lines crossed the letters (the settings' rows, the header's second line, GEAR's heads). */
  /** s cut to px wide with ... at the end (a name or line with no room left), else s. */
  function ell(s, px) {
    s = String(s);
    while (s.length > 1 && TW(s + '...', true) > px) s = s.slice(0, -1);
    return s.replace(/[ ,:]+$/, '') + '...';
  }
  function fit(s, px) { return TW(s, true) <= px ? String(s) : ell(s, px); }
  /** Lines in a window from y: each wrapped to px, at most n lines (the last cut with ... when there's more). */
  function lines13(list, px, n) {
    var out = [];
    list.forEach(function (l) { wrap(l[0], px, true).forEach(function (t) { out.push([t, l[1]]); }); });
    if (n != null && out.length > n) { out = out.slice(0, Math.max(0, n)); if (out.length) out[out.length - 1] = [ell(out[out.length - 1][0], px), out[out.length - 1][1]]; }
    return out;
  }
  function fmt(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
  function hpColor(f) { return f > 0.5 ? '#58d850' : f > 0.25 ? '#f8d030' : '#f84830'; }
  /** The map's name, from the RetroAchievements notes' list (maps.js), split at its first dash: place, then the part. */
  function mapName(id) {
    var n = (SOM.MAPS && SOM.MAPS[id]) || '';
    var i = n.indexOf('-');
    return i > 0 ? [n.slice(0, i), n.slice(i + 1)] : [n, ''];
  }

  // ------------------------------------------------------------------ start screen (the Link only)
  var startPrompt = { noreply: 'Waiting for RetroArch...', nogame: 'RetroArch answers. Load Secret of Mana.', wrong: 'RetroArch is running a different game.',
    nomem: 'RetroArch answers, but memory reads fail: use the Snes9x core.', nobridge: 'Open this page in the Secret of Mana Link app.' };
  /** The Link's first screen: the steps (or why the last run stopped), the ROM's state and the three buttons, laid out so
   *  they fit the Duo's lower screen (0.6: the last run's line was drawn under the buttons, off the screen). Since 0.18 it
   *  matches the Dual's launcher: the Mana Tree behind it (scene.js, the
   *  same file), with the Dual's title window; the steps, the ROM's line (now in the steps' window: bare text didn't read
   *  on the scene) and the buttons sit low, so the tree shows between the title and them where the screen is tall. */
  var sceneT0 = Date.now();
  function drawStart() {
    // the scene's tick runs 20 a second and changes at 10, as on the Dual's launcher
    if (window.MScene) MScene.draw(g, W, H, Math.floor((Date.now() - sceneT0) / 100) * 2);
    else kit.backdrop(g, 0, 0, W, H);
    var w = Math.min(W - 16, 300), x = (W - w) / 2 | 0, cx = W / 2 | 0, top = 6, ver = 'LINK  v' + VERSION;
    kit.box(g, cx - 76, top, 152, 40);                     // the Dual's title window: 152 wide, the name in the game's letters
    T('Secret of Mana', cx - 56, top + 7, 'w');
    T(ver, cx - (TW(ver, true) >> 1), top + 20, 'y', true);
    var steps = ['1  In RetroArch Nightly: Settings, Network, Network Commands ON.', '2  Load the USA Secret of Mana with the Snes9x core.',
      '3  Pick the same ROM here, once: the Link reads its names and pictures.', '4  Press START.'];
    var p = problem(), msg = romMsg || (rom ? (p ? startPrompt[p] || '' : 'Linked.') : 'No ROM picked yet.');
    // the ROM's line goes in the steps' window, under them (a window of its own cost step 4 on a 224-high screen)
    var ml = wrap(msg, w - 20, true).slice(0, 2), btnY = H - 4 - 24;
    var most = Math.max(1, Math.floor((btnY - 4 - (top + 44) - 14) / 13) - ml.length);
    var ls = hangMsg ? lines13([['Last run stopped: ' + letters(hangMsg), 'r']], w - 20, most)
      : lines13(steps.map(function (s) { return [s, 'w']; }), w - 20, most);
    var bh = 14 + 13 * (ls.length + ml.length), y = btnY - 4 - bh;
    kit.box(g, x, y, w, bh);
    ls.forEach(function (l, i) { T(l[0], x + 10, y + 7 + 13 * i, l[1], true); });
    ml.forEach(function (l, i) { T(l, x + 10, y + 7 + 13 * (ls.length + i), romMsg ? 'r' : p ? 'l' : 'n', true); });   // light grey: grey didn't read in a window
    // 0.23: the middle button says when it shows ("SHOW: ON" didn't say what it showed), and takes the room its words need:
    // PICK ROM and START a quarter each, or their words and 16 if more; the toggle the rest (102 px on a 256-wide screen,
    // AT START: OFF 92)
    var b1 = Math.max(TW('PICK ROM', true) + 16, (w - 8) / 4 | 0), b3 = Math.max(TW('START', true) + 16, (w - 8) / 4 | 0), b2 = w - 8 - b1 - b3;
    button('PICK ROM', x, btnY, b1, 24, function () { if (N && N.pickRom) N.pickRom(); });
    button(pref('showStart', true) ? 'AT START: ON' : 'AT START: OFF', x + b1 + 4, btnY, b2, 24, function () { setPref('showStart', !pref('showStart', true)); });
    button('START', x + b1 + b2 + 8, btnY, b3, 24, function () { screen = 'run'; });
    // TOUR (0.23) at the top right, where the game screen has its gear
    var tw = TW('TOUR', true) + 16;
    button('TOUR', W - 3 - tw, 3, tw, 24, function () { tourAt = 0; });
    // the tour frames steps 1-2 and 3-4 apart: on a 224-high screen the four together left the card no room above them
    var n12 = hangMsg ? ls.length : Math.min(ls.length, wrap(steps[0], w - 20, true).length + wrap(steps[1], w - 20, true).length);
    startBox = { title: [cx - 76, top, 152, 40], steps: [x + 4, y + 4, w - 8, 13 * ls.length + 3],
      steps12: [x + 4, y + 4, w - 8, 13 * n12 + 3], steps34: n12 < ls.length ? [x + 4, y + 4 + 13 * n12, w - 8, 13 * (ls.length - n12) + 3] : null,
      msg: [x + 4, y + 4 + 13 * ls.length, w - 8, 13 * ml.length + 3], pick: [x, btnY, b1, 24], at: [x + b1 + 4, btnY, b2, 24],
      start: [x + b1 + b2 + 8, btnY, b3, 24], tour: [W - 3 - tw, 3, tw, 24] };
    if (tourAt < 0 && !tourAsked && !pref('tourDone', false)) { tourAsked = true; tourAt = 0; }
  }

  // ------------------------------------------------------------------ the start screen's tour (Link 0.23)
  /* The start screen's tour, for someone who opens the app for the first time: it goes round the parts of the screen, says
   * what each one is for, and that the app can't do without the ROM while none is picked. As Xenogears Link's
   * (2.0.0.10): a card with SKIP (BACK after the first) and NEXT (DONE on the last), and a gold frame (#ffd23c, the
   * playbook's) round the part it talks about, the rest dimmed; the card goes where the framed part isn't. It shows once,
   * the first time this screen does (pref tourDone); TOUR shows it again. The steps follow what the screen shows: with no
   * ROM picked, the ROM's steps say the Link needs it. The Dual's launcher has its own tour (som-dual menu.js). */
  var tourAt = -1, tourAsked = false, startBox = {}, tourBtns = [], tourCard = null;
  function tourSteps() {
    var b = startBox, list = [], noRom = !rom && !romMsg;
    list.push(['WELCOME', 'The Link shows your game as you play it in RetroArch: your party, a map, story hints and more. This tour covers the start screen.', null]);
    if (hangMsg) list.push(['LAST RUN', 'This says why the Link stopped last time. Press START to try again.', b.steps]);
    else {
      // two lines at most on a 256-wide screen: with three the card had no room under steps 1-2 on a 224-high one
      list.push(['IN RETROARCH', 'Do steps 1 and 2 in RetroArch. Step 1 is only needed once.', b.steps12]);
      if (b.steps34) list.push(['IN THE LINK', 'Do steps 3 and 4 here, in the Link. Step 3 is only needed once.', b.steps34]);
    }
    list.push(noRom ? ['NEEDS YOUR ROM', 'The Link needs your own copy of the USA Secret of Mana ROM. The names, the map and the pictures all come from it.', b.msg]
      : romMsg ? ['NEEDS YOUR ROM', 'The file you picked isn\'t the USA Secret of Mana ROM, which the Link needs. Pick the right one with PICK ROM.', b.msg]
      : ['STATUS', 'This line says whether the Link is connected to RetroArch and the game. If not, it says what to fix.', b.msg]);
    list.push(['PICK ROM', rom ? 'Your ROM is already picked, and the app keeps a copy. Use this only to pick a different file.'
      : 'Pick the same ROM file that RetroArch plays. The app keeps a copy, so you only do this once.', b.pick]);
    list.push(['AT START', 'This sets whether this screen shows when the app opens. You can always come back to it with START SCREEN in SETTINGS.', b.at]);
    list.push(['START', rom ? 'This opens the game screen, with PARTY, MAP, GEAR and SKILL. If the game isn\'t running yet, it waits for RetroArch.'
      : 'This opens the game screen. Pick your ROM first, or the game screen can\'t show the map or the pictures.', b.start]);
    // Link 0.24's editing pass: "This shows this tour", and "shows" for both the button and the game screen's tour
    list.push(['TOUR', 'Use this to see the tour again. The game screen has a tour of its own, which runs the first time you play.', b.tour]);
    return list;
  }
  function tourEnd() { tourAt = -1; setPref('tourDone', true); }
  /** The tour over the start screen: everything dimmed but the framed part, which gets the gold frame, then the card. */
  function drawTour() {
    var list = tourSteps(), i = Math.min(tourAt, list.length - 1), st = list[i], last = i === list.length - 1;
    var r = tourClamp(st[2]), p = tourPlace(r, st[1]);
    tourBtns = [i ? 'BACK' : 'SKIP', last ? 'DONE' : 'NEXT'];
    tourCard = tourPaint(st[0], st[1], i, list.length, r, p, i ? function () { tourAt = i - 1; } : tourEnd, last ? tourEnd : function () { tourAt = i + 1; });
  }
  /** A framed part on the screen: 3 px inside its edges, where the gold frame (2 px outside it) still shows. */
  function tourClamp(r) {
    if (!r) return null;
    var rx = Math.max(3, r[0]), ry = Math.max(3, r[1]);
    return [rx, ry, Math.min(W - 3, r[0] + r[2]) - rx, Math.min(H - 3, r[1] + r[3]) - ry];
  }
  /** Where a tour's card goes, its words wrapped to it: in the middle with no frame; else in the middle of the bigger room
   *  above the frame or below it (2 px from the screen's edge, 1 clear of the frame); else (Link 0.24: a hero's column on a
   *  224-high screen leaves neither room for a card) beside it, in the wider side, at least 118 wide (its buttons 50: GEAR's
   *  table on the Duo's lower screen leaves 119). clear: false when none of those fits, and the card is then in the
   *  bigger room above or below, over part of the frame. */
  function tourPlace(r, text) {
    // the title 9 down and the buttons 7 off the bottom: at 7 and 5 the game's thick frame touched both
    var w = Math.min(W - 16, 280), x = (W - w) / 2 | 0, body = wrap(text, w - 20, true), ch = 59 + 13 * body.length;
    if (!r) return { x: x, y: (H - ch) / 2 | 0, w: w, ch: ch, body: body, clear: true };
    var a0 = 2, a1 = r[1] - 4, b0 = r[1] + r[3] + 4, b1 = H - 2, up = a1 - a0 >= b1 - b0;
    var y = up ? a0 + Math.max(0, (a1 - a0 - ch) >> 1) : b0 + Math.max(0, (b1 - b0 - ch) >> 1);
    if ((up ? a1 - a0 : b1 - b0) >= ch) return { x: x, y: y, w: w, ch: ch, body: body, clear: true };
    var l0 = 2, l1 = r[0] - 4, r0 = r[0] + r[2] + 4, r1 = W - 2, s = l1 - l0 >= r1 - r0 ? [l0, l1] : [r0, r1], sw = Math.min(280, s[1] - s[0]);
    if (sw >= 118) {
      var sb = wrap(text, sw - 20, true), sh = 59 + 13 * sb.length;
      if (sh <= H - 4) return { x: s[0] + ((s[1] - s[0] - sw) >> 1), y: Math.max(2, Math.min(H - 2 - sh, (r[1] + (r[3] >> 1) - (sh >> 1)))), w: sw, ch: sh, body: sb, clear: true };
    }
    return { x: x, y: y, w: w, ch: ch, body: body, clear: false };
  }
  /** Draws a tour's step: the dim and the gold frame round r, a full-screen catch-all (before the buttons: the porting log,
   *  added after, SKIP and NEXT never answered), then the card at p with the title, the count, the words and its two
   *  buttons. Returns what the tests read (tour(), runTour()). */
  function tourPaint(title, text, i, n, r, p, back, next) {
    g.fillStyle = 'rgba(0,0,0,0.6)';
    if (r) {
      g.fillRect(0, 0, W, r[1] - 3); g.fillRect(0, r[1] + r[3] + 3, W, H - r[1] - r[3] - 3);
      g.fillRect(0, r[1] - 3, r[0] - 3, r[3] + 6); g.fillRect(r[0] + r[2] + 3, r[1] - 3, W - r[0] - r[2] - 3, r[3] + 6);
      g.strokeStyle = '#ffd23c'; g.lineWidth = 2; g.strokeRect(r[0] - 2, r[1] - 2, r[2] + 4, r[3] + 4);
    } else g.fillRect(0, 0, W, H);
    hit(0, 0, W, H, function () {}, null, 'tour backdrop');
    g.fillStyle = '#0c0c14'; g.fillRect(p.x + 3, p.y + 3, p.w - 6, p.ch - 6);   // solid under the window: the game's is see-through
    kit.box(g, p.x, p.y, p.w, p.ch);
    var cnt = (i + 1) + '/' + n, last = i === n - 1, bw = (p.w - 18) >> 1, by = p.y + p.ch - 31;
    T(fit(title, p.w - 30 - TW(cnt, true)), p.x + 10, p.y + 9, 'y', true);
    T(cnt, p.x + p.w - 10 - TW(cnt, true), p.y + 9, 'g', true);
    p.body.forEach(function (l, k) { T(l, p.x + 10, p.y + 25 + 13 * k, 'w', true); });
    button(i ? 'BACK' : 'SKIP', p.x + 7, by, bw, 24, back);
    button(last ? 'DONE' : 'NEXT', p.x + p.w - 7 - bw, by, bw, 24, next, true);
    return { step: i, of: n, title: title, text: text, lines: p.body, r: r, card: [p.x, p.y, p.w, p.ch] };
  }

  // ------------------------------------------------------------------ the game screen's tour (Link 0.24 / Dual 0.31)
  /* The game screen's tour: much there opens at a tap and doesn't look it, so this shows where to tap and what comes up.
   * It is the start screen's (and the Dual launcher's) tour, on the game screen: the tabs
   * change as it goes, and the frame goes round the thing to tap (the place's name, a way out, LIVES HERE, a hero, the AI
   * grid, ITEMS, FF, the gear) or the tab; the cards that come by themselves (a fight, a shop, a find) are told without a
   * frame. It shows once by itself (pref runTourDone), the first time the field is calm (no fight card, no ring open, no
   * find or shop card), in both apps; TOUR in SETTINGS shows it again. While the game is in a scene it waits, as the
   * screen's parts aren't drawn. The tab the player was on comes back at its end. */
  var runAt = -1, runAsked = false, runFrom = null, runBox = { tabs: {} }, runCard = null, runFull = false;
  function runOn() { return screen === 'run' && runAt >= 0 && !overlay; }
  function runStart() { runFrom = tab; runAt = 0; sel = null; livesOpen = false; exitOpen = null; }
  function runEnd() { if (runFrom) tab = runFrom; runFrom = null; runAt = -1; setPref('runTourDone', true); }
  function runCalm() {        // no fight card up (Link 0.27: the kept list alone held the tour back for the rest of the map)
    var now = Date.now();
    return !!(S.field && !S.flammie && !S.ring && !S.shop && !(fight.list.length && now <= fight.until) && !(found && now <= found.until));
  }
  /** The heroes the tour points at: the leader's column for the stats, an ally's grid for the AI (it plays them). */
  function runHero(ai) {
    var cs = (S.chars || []).filter(function (c) { return c.joined; });
    if (ai) { var al = cs.filter(function (c) { return c.k !== S.leader && aiOf(c.k); })[0]; return al || cs.filter(function (c) { return aiOf(c.k); })[0] || null; }
    return cs.filter(function (c) { return c.k === S.leader; })[0] || cs[0] || null;
  }
  /** The steps, from what the screen has: { t: title, s: words, tab: the tab it shows (null: as it is), r: what it frames,
   *  fb: what it frames where the card can't sit clear of r (the tab) }. */
  function runSteps() {
    var list = [], ally = runHero(true);
    // the words' second pass, and what it mended: "This screen ... This tour" said twice, "is how the AI
    // plays" for "shows how", "a card here" with nothing framed to be "here", WAYS OUT's "the name" of nothing named.
    // The third, for what could still be misread:
    // "zoom in or out" for a tap that goes round three zooms; "as the game's status screen shows them"; "open
    // the grid" from a grid; "counts the orbs, and how many Watts has forged"; "what armor would change" (read as "which
    // armor"); MISS "when a hit does nothing" for what the game hides; "the gear" beside the GEAR tab (now "this button")
    list.push({ t: DUAL ? 'THE LINK SCREEN' : 'THE GAME SCREEN', s: 'This screen keeps up with your game as you play. Here is what each part does, and where to tap.' });
    list.push({ t: 'STORY HINT', r: 'name', s: pref('hint', true)
      ? 'When the place name is gold, a story hint is ready. Tap the name to read where to go next.'
      : 'Story hints are off. Turn on STORY HINTS in SETTINGS, and the place name will turn gold when a hint is ready.' });
    if (mapOk()) {
      list.push({ t: 'MAP', tab: 'map', r: 'tab:map', s: 'MAP shows where you are, with your party on it. Drag it to look around, and tap it to change the zoom.' });
      if (DUAL) list.push({ t: 'MAP BUTTONS', tab: 'map', r: 'tools', fb: 'tab:map', s: (W < 290 ? 'Tools opens MAP\'s buttons. ' : '')
        + 'Follow brings MAP back to your party after you drag it. Zoom changes how much it shows. Exits, where there are ways to other places, names them all at once.' });
      list.push({ t: 'WAYS OUT', tab: 'map', r: 'band', fb: 'tab:map', s: 'Light blue bands on MAP are ways out. Tap one to show the name of the place it leads to, and tap it again to hide it.' });
      if (livesHere().length) list.push({ t: 'LIVES HERE', tab: 'map', r: 'lives', fb: 'tab:map', s: 'Tap this for a list of the monsters that live here. The ones you have already met are shown bright.' });
    }
    list.push({ t: 'STATS', tab: 'party', r: 'hero', fb: 'tab:party', s: 'On PARTY, tap a hero to see their stats, laid out like the game\'s status screen. Tap again to close them.' });
    if (ally) list.push({ t: 'AI', tab: 'party', r: 'ai', fb: 'tab:party', s: AI_SET
      ? 'This small grid shows how the AI plays this hero. Tap it for a bigger grid, then tap a square there to change the setting.'
      : 'This small grid shows how the AI plays this hero. Tap it to read the setting in words and see how to change it in the game.' });
    // TAP TO CAST (proposed): only where the host has it (CAST) and someone can cast
    if (CAST && S.chars && S.chars.some(canCast)) list.push({ t: 'CAST', tab: 'party', r: 'cast', fb: 'tab:party',
      s: 'Tap CAST to cast a spell. Pick a spirit, a spell and who it is for, and the hero casts it in the game.' });
    if (nextShows(runBox.pane)) list.push({ t: 'NEXT SKILL', tab: 'party', r: 'next', fb: 'tab:party',
      s: 'NEXT SKILL shows the levels your party is closest to gaining. Tap SKILL there to see the rest.' });
    list.push({ t: 'WEAPON ORBS', tab: 'gear', r: 'orbs', fb: 'tab:gear', s: 'For each weapon, GEAR shows how many orbs you have found and how many times Watts has forged it. A gold name means he can forge it now.' });
    if (DUAL && runBox.pane) { var gp = gearPlan.apply(null, runBox.pane).ready; if (gp && gp.btn) list.push({ t: 'READY FIRST', tab: 'gear', r: 'ready', fb: 'tab:gear',
      s: 'Tap Ready first to move the weapons Watts can forge now to the top of the list. Tap it again for the usual order.' }); }
    // ITEMS where GEAR draws it: on a 256-wide pane (the Thor's lower screen) the bag has no room, and the step told of a
    // window that wasn't there
    if (bagShows(runBox.pane)) list.push({ t: 'ITEMS', tab: 'gear', r: 'bag', fb: 'tab:gear', s: 'ITEMS lists the items you carry. You can carry up to four of each.' });
    list.push({ t: 'SKILL', tab: 'skill', r: 'tab:skill', s: 'SKILL shows the heroes\' weapon and magic levels, with a bar and a % for how close each is to the next. '
      + (DUAL ? 'The closest are listed first, in green from 80%. ' : '') + 'Tap WEAPON or MAGIC at the top to switch lists.' });
    // Dual 0.43: where ENEMY HP has put the monsters' HP
    list.push({ t: 'IN A FIGHT', tab: 'party', s: fightOnPage()
      ? 'In a fight, PARTY and MAP list the monsters near you, with their HP. MISS appears when a hit misses, which the game doesn\'t show.'
      : hpWhere === 'off'
        ? 'MISS appears over a monster when a hit misses, which the game doesn\'t show. To see the monsters\' HP, set ENEMY HP in the pause menu\'s GAMEPLAY settings.'
        : 'In a fight, a bar over each monster on the game screen shows its HP, and a boss\'s shows at the top right. ENEMY HP in the pause menu\'s GAMEPLAY settings can show them here instead.' });
    list.push({ t: 'IN A SHOP', s: 'In a shop, a card on this screen says what the item at the top of the ring does. For armor, it shows how each hero\'s stats would change.' });
    list.push({ t: 'FOUND', s: 'When you open a chest, a card on this screen says what you found and what it does.' });
    list.push({ t: 'FF', r: 'ff', s: 'FF fast-forwards the game. Tap it again for normal speed.' });
    list.push({ t: 'SETTINGS', r: 'gear', s: DUAL ? 'This button opens SETTINGS, which has SAVE STATES and options such as story hints. TOUR there shows this tour again.'
      : 'This button opens SETTINGS, which has options such as story hints and a way back to the start screen. TOUR there shows this tour again.' });
    return list;
  }
  /** A step's frame as drawn this frame (runBox, drawnLog), or null. */
  function runRect(k) {
    if (!k) return null;
    if (k.indexOf('tab:') === 0) return runBox.tabs[k.slice(4)] || null;
    var h = k === 'hero' ? runHero(false) : k === 'ai' ? runHero(true) : null;
    if (k === 'hero') return h && drawnLog.cols[h.k] ? drawnLog.cols[h.k].slice(0, 4) : null;
    if (k === 'ai') return h && drawnLog.aiHit[h.k] ? drawnLog.aiHit[h.k].slice(0, 4) : null;
    if (k === 'band') return runBox.bands && runBox.bands.length ? runBox.bands[0] : null;
    return runBox[k] || null;
  }
  /** Before the screen is drawn: the step's tab, and no card of the player's over it. */
  function runPrep() {
    var st = runSteps()[runAt];
    if (st && st.tab && (st.tab !== 'map' || mapOk())) tab = st.tab;
    sel = null; livesOpen = false;
  }
  function drawRunTour() {
    var list = runSteps(), i = Math.min(runAt, list.length - 1), st = list[i], last = i === list.length - 1;
    var r = tourClamp(runRect(st.r)), p = tourPlace(r, st.s), fb = false;
    if ((!r || !p.clear) && st.fb && runRect(st.fb)) { r = tourClamp(runRect(st.fb)); p = tourPlace(r, st.s); fb = true; }
    runCard = tourPaint(st.t, st.s, i, list.length, r, p, i ? function () { runAt = i - 1; } : runEnd, last ? runEnd : function () { runAt = i + 1; });
    runCard.tab = tab; runCard.fb = fb; runCard.want = st.r || null;
  }

  // ------------------------------------------------------------------ PARTY
  /** Each character: name and level; HP small (the game's HUD has it), MP as a bar (it hasn't); who plays it; and the
   *  trouble the game doesn't spell out: an ally left behind off the screen (the game stops the leader for it), or down. */
  /** The characters, and under them the fight card in a fight (else the next spell level). Returns the room left at the
   *  pane's bottom for the fight card's window (0.6: the card was laid over the columns and the summary, over their numbers).
   *  In a fight on a low pane the columns go compact (no picture, the name and level on one line) so every monster fits. */
  function partyPane(x0, y0, w, h) {
    var cs = (S.chars || []).filter(function (c) { return c.joined; });
    if (!cs.length) { T(S.ok ? 'No one has joined yet.' : 'Waiting for the game', x0 + 10, y0 + 10, 'g', true); return h - 30; }
    var cols = w >= 290 ? 3 : 1, gap = 3, fl = fightLayout(), room;
    if (cols === 3) {
      // the full columns, else compact ones (67 high): the first where every monster shows with its picture, else every
      // monster, else as many as fit under compact ones
      var cw = Math.floor((w - 8 - gap * 2) / 3), cands = [[Math.min(h - 8, 104), false], [67, true]];
      var pick = function (ok) { for (var i = 0; i < 2; i++) { var l = fightLayout(h - cands[i][0] - 12); if (l && ok(l)) return cands[i]; } return null; };
      var cc = !fl ? cands[0] : pick(function (l) { return l.n === fl.n && l.rh === fl.rh; }) || pick(function (l) { return l.n === fl.n; }) || cands[1];
      var ch = cc[0], compact = cc[1];
      cs.forEach(function (c, i) { charCol(c, x0 + 4 + i * (cw + gap), y0 + 4, cw, ch, compact); });
      room = h - ch - 12;
      if (!fl && room >= 27) gearSummary(x0 + 4, y0 + ch + 8, w - 8, room);
    } else {
      var rh = Math.max(50, Math.min(Math.floor((h - 8 - gap * 2 - (fl ? fl.h + 4 : 0)) / 3), 54));
      cs.forEach(function (c, i) { charRow(c, x0 + 4, y0 + 4 + i * (rh + gap), w - 8, rh); });
      var used = cs.length * (rh + gap);
      room = h - used - 8;
      if (!fl && room >= 27) gearSummary(x0 + 4, y0 + 4 + used, w - 8, room);
    }
    return room;
  }
  /** The status word (+$190, som-decomp's rom-combat notes), named as the game's own messages name them. */
  var STATUS = [[0x0020, 'Frostied', 'r'], [0x0040, 'Petrified', 'r'], [0x1000, 'Moogled', 'o'], [0x0200, 'Pygmized', 'o'],
    [0x0080, 'Confused', 'o'], [0x0010, 'Asleep', 'o'], [0x0400, 'Barreled', 'o'], [0x0800, 'Transformed', 'o'],
    [0x0100, 'Spaced out', 'o'], [0x2000, 'Poisoned', 'n'], [0x4000, 'Engulfed', 'r'], [0x0004, 'Slowed', 'g']];
  function statusOf(c) {
    for (var i = 0; i < STATUS.length; i++) if (c.status & STATUS[i][0]) return STATUS[i];
    return null;
  }
  /** Someone frostied or petrified: a door now can lose them for good (the "snowman abduction" bug, the frustration list). */
  function doorRisk() {
    if (!S.chars) return null;
    for (var i = 0; i < 3; i++) { var c = S.chars[i]; if (c.joined && c.hp && (c.status & 0x0060)) return c; }
    return null;
  }
  /** What the game leaves unsaid about a character: down, under a status, left behind off the screen (the game stops the
   *  leader for it), played by a second or third player, or leading. */
  function charNote(c) {
    if (!c.hp) return ['DOWN', 'r'];
    var st = statusOf(c);
    if (st) return [st[1].toUpperCase(), st[2]];
    var cn = castNoteOf(c);                                                   // TAP TO CAST: what the host made of the tap
    if (cn) return cn;
    if (c.k !== S.leader && c.player === 0 && (c.sx < -16 || c.sx > 272 || c.sy < -16 || c.sy > 232)) return ['LEFT BEHIND', 'o'];
    if (c.player > 1) return ['PLAYER ' + (c.player === 2 ? 2 : 3), 'n'];
    if (c.k === S.leader) return ['LEADS', 'y'];
    return ['', 'w'];
  }
  // ------------------------------------------------------------------ still pictures (0.11)
  /* Pictures that stand still (Dual 0.11). Up to 0.10 PARTY's, the fight card's, LIVES HERE's and SKILL's moved as the
   * figures in the field did; the game's own status screen has a still one of each hero, and so has the page now.
   * MAP keeps the live pictures (it is the field); everywhere else a picture never moves:
   *   - a hero (PARTY, SKILL's heads): as the game's status screen draws them, from the ROM alone (sprite.js still()).
   *   - a monster or a boss (the fight card, LIVES HERE): one picture a kind (pics, noteMet), taken once it has been on the
   *     screen a second and faces down (the record's +$10: 1 facing down, 0 up, 2 to a side, bit 7 the left; the driver,
   *     Dec 2: the heroes' and monsters' alike), or after 4 s whichever way it faces. The card shows none before that. */
  function heroStillPic(k) { return sprites ? sprites.still(k) : null; }
  // tests (__som.drawn): where each still was drawn last; since 0.21 / Link 0.17 each MISS (the last frame's) and the AI
  // grids (each column's chip, the card's)
  var drawnLog = { party: {}, face: {}, foes: [], map: [], mapAt: 0, mapParty: {}, miss: [], ai: {}, aiCard: null, exits: null,
    aiHit: {}, statsCard: null, cols: {},     // aiHit, statsCard, cols (each hero's column or row): Link 0.22 / Dual 0.29
    castTags: {}, castHit: {}, cast: null,    // TAP TO CAST (proposed): each CAST as drawn, its tap box, the card
    scrolls: {}, skill: null,                 // each scrolling view drawn (scrollBox), SKILL's layout (Link 0.29 / Dual 0.40)
    fightAt: 0 };                             // the fight card's last drawing (Link 0.31 / Dual 0.43)
  /** The hero's still picture, feet at the cell's bottom middle, as the game's status screen shows them. */
  function heroPic(c, x, y, w, h) {
    var im = heroStillPic(c.k);
    drawnLog.party[c.k] = im ? [x, y, w, h] : null;
    if (!im) return;
    g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip();
    g.drawImage(im.cvs, x + Math.round((w - im.w) / 2), y + h - im.h);
    g.restore();
  }
  /** The first row of a sprite picture with ink in it (kept on the picture). */
  function inkTop(im) {
    if (im.inkTop == null) {
      var d = im.cvs.getContext('2d').getImageData(0, 0, im.w, im.h).data, t = 0;
      while (t < im.h) { var any = false; for (var xx = 0; xx < im.w; xx++) if (d[(t * im.w + xx) * 4 + 3]) { any = true; break; } if (any) break; t++; }
      im.inkTop = t;
    }
    return im.inkTop;
  }
  /* SKILL's column heads (0.9: the initials Z, L and I read as letters, the I as a 1) are the heroes' faces: since 0.11 each
   * still picture's head box (sprite.js STILLS head), top down to the chin, its full width. 0.9-0.10 took the top 12 rows,
   * 16 wide, and ended above the eyes, so that only the hair showed (the boy's eyes are rows 12-13). The
   * head row is HEAD_H (17) high where the ROM is read, so the table's rows start 5 lower. */
  var HEAD_H = SOM.Sprites ? SOM.Sprites.HEAD_H : 17;
  /** The hero's head box from their still picture, or null (before the ROM is read). */
  function faceOf(c) { var im = c && c.joined ? heroStillPic(c.k) : null; return im && im.head ? im : null; }
  /** Hero c's face, w wide (its head's middle w columns: narrower only where the heads can't all fit), its top left at x, y. */
  function heroFace(c, im, x, y, w) {
    var hd = im.head, sx = hd.x + ((hd.w - w) >> 1);
    drawnLog.face[c.k] = [x, y, w, hd.h];
    g.drawImage(im.cvs, sx, 0, w, hd.h, x, y, w, hd.h);
  }
  /** A table's column heads at hy: the faces where the ROM is read, each centred over its column (5 past cx, as the
   *  numbers under it), moved apart to a 1-px gap and kept within xl to xr, narrowed alike only where they can't all fit;
   *  else the name, or its first letter where the name won't fit. list: { c, i, cx, room }. */
  function colHeads(list, xl, xr, hy) {
    var fs = [];
    list.forEach(function (o) { if (o.c) drawnLog.face[o.c.k] = null; var im = faceOf(o.c); if (im) fs.push({ o: o, im: im, w: im.head.w }); });
    var room = xr - xl - (fs.length - 1);
    for (var guard = 0; fs.length && guard < 40; guard++) {
      var tot = fs.reduce(function (a, f) { return a + f.w; }, 0);
      if (tot <= room) break;
      var wid = fs.reduce(function (a, f) { return f.w > a.w ? f : a; });
      wid.w -= 2;
    }
    var prev = xl - 1;
    fs.forEach(function (f) { f.x = Math.max(f.o.cx + 5 - (f.w >> 1), prev + 1); prev = f.x + f.w; });
    var lim = xr;
    for (var j = fs.length - 1; j >= 0; j--) { if (fs[j].x + fs[j].w > lim) fs[j].x = lim - fs[j].w; lim = fs[j].x - 1; }
    list.forEach(function (o) {
      var f = fs.filter(function (q) { return q.o === o; })[0];
      if (f) { heroFace(o.c, f.im, f.x, hy, f.w); return; }
      var nm = o.c && o.c.name ? o.c.name : ['Boy', 'Girl', 'Sprite'][o.i];
      T(TW(nm, true) <= o.room ? nm : nm.charAt(0), o.cx, hy, o.c && o.c.joined ? 'l' : 'g', true);
    });
  }
  /** A character as a column (three across): the hero's sprite with the name and level beside it, HP and MP each a bar
   *  with the numbers under it, the note. */
  /* A note's ink is TW - 2 wide from x + 1; in a column's 8-px frame it has w - 14. TRANSFORMED is wider than the Duo's
   * columns (95), so there it's CHANGED. */
  function noteFit(s, px) { return TW(s, true) <= px ? s : s === 'TRANSFORMED' && TW('CHANGED', true) <= px ? 'CHANGED' : fit(s, px); }
  /* 0.11: everything 3 px lower than 0.10 (the name 11 down, the picture 9), so the name and the picture clear the frame's
   * drawn edge (7 deep), which both ran into before.
   * The compact column (67 high, no picture) has no row to spare: a taller one left a three-monster
   * fight card on the Duo's lower screen without its pictures (freezecheck). There the name is 2 lower (9 down) and HP and
   * its bar 1, the lines' ink still apart. */
  var COL_DN = 3;
  // ------------------------------------------------------------------ AI (Dual 0.21 / Link 0.17)
  /* The AI's settings, on PARTY: how each hero is set can be seen at any time, without a way through the game's rings, and
   * the card that a tap opens tells how to change it.
   * The game's ACT. screen (in each hero's ring menu, on the ring with EQUIP) sets how that
   * hero acts while the AI plays them: a cell on a 4 x 4 grid ($CC7A + k, 0-15 row by row: across from Attack to Guard,
   * down from Approach to Keep Away) and how far they charge a weapon before a swing ($CC7D + k, 0 none). RAM-MAP.md, "The
   * AI settings". Each column on PARTY (and each row on a narrow pane) has that grid in small, laid out as the game's,
   * the set cell gold; a tap on the column opens its card, which says it in words and how to change it in the game. */
  var AI_COL = ['Attacks hard', 'Mostly attacks', 'Mostly guards', 'Guards'];
  var AI_ROW = ['goes right in', 'stays close', 'keeps back', 'keeps well away'];
  function aiOf(k) {
    if (!isFresh(0xCC00, 3000)) return null;
    var cell = u8(0xCC7A + k), lv = u8(0xCC7D + k), t = aiTap[k];
    // the Dual: a cell tapped on the card shows at once, until memory read since the tap has it (or 4 s: the core holds a
    // tap made in a scene or with the ring menu open until the game is back in the player's hands)
    if (t) {
      if ((cell === t.cell && fresh[0xCC] > t.at) || Date.now() - t.at > 4000) delete aiTap[k];
      else cell = t.cell;
    }
    return cell < 16 && lv <= 8 ? { cell: cell, col: cell & 3, row: cell >> 2, lv: lv } : null;
  }
  /* The Dual's card is the grid itself, tapped to set (Dual 0.21), without the lines on weapons and magic: the app that
   * runs the game can change the setting on the spot. N.aiSet: the core makes the
   * tap as the game's ACT. screen makes a change when it is left, the settings and then the game's own call that starts the
   * hero's AI again (..\som-dual\native\somfix.inc; RAM-MAP.md, "The AI settings"). The Link can't write to the game, so
   * its card says how to reach the screen. */
  var AI_SET = !!(DUAL && N.aiSet), aiTap = {};
  function aiSetTap(k, cell) {
    var ok = false;
    try { ok = !!N.aiSet(k, cell); } catch (e) { ok = false; }
    if (ok) aiTap[k] = { cell: cell, at: Date.now() };
    return ok;
  }
  /** The grid at x, y with c-px cells 1 px apart in a dark well (a bar, so textfit.py sees it), the set cell gold; its side. */
  function aiGrid(ai, x, y, c) {
    var n = 4 * c + 5;
    kit.bar(g, x, y, n, n, 0, '#000');
    for (var r = 0; r < 4; r++) for (var q = 0; q < 4; q++) {
      g.fillStyle = r === ai.row && q === ai.col ? kit.css.y : '#4c4c5a';
      g.fillRect(x + 1 + q * (c + 1), y + 1 + r * (c + 1), c, c);
    }
    return n;
  }
  // aiGrid's side with 2-px cells: 3-px ones (17) touched a two-digit level on the Duo's 95-px columns
  var AI_CHIP = 13;
  function aiChip(c, x, y) {
    var ai = aiOf(c.k);
    if (!ai) return;
    aiGrid(ai, x, y, 2);
    drawnLog.ai[c.k] = [x, y, AI_CHIP, AI_CHIP, ai.cell];
  }
  /* The grid's own tap (Link 0.22 / Dual 0.29) opens the AI card, so that a tap anywhere else on the column is free for the
   * hero's stats:
   * a box round the grid drawn this frame, 5-6 px past it and on to the column's right edge (right), made after
   * the column's own tap so it is found first (hits are searched from the last). The column's tap opens the stats. */
  function aiHit(c, right) {
    var a = drawnLog.ai[c.k];
    if (!a) return;
    var bx = a[0] - 6, by = a[1] - 5, bw = right - bx, bh = AI_CHIP + 10;
    hit(bx, by, bw, bh, function () { sel = { kind: 'ai', k: c.k }; });
    hits[hits.length - 1].tag = 'ai';
    drawnLog.aiHit[c.k] = [bx, by, bw, bh];
  }
  // ------------------------------------------------------------------ TAP TO CAST (proposed, Dec 4: no host has it yet)
  /* CAST: a spell cast by taps on this screen, with no ring to go through by hand.
   * The Dual's core can make the ring menu's own presses, each checked against the ring's state before the
   * next (RAM-MAP.md, "Casting by presses"): the caster's ring, the magic ring, the spirit, the spell, the target. On the
   * page: CAST on the girl's and the sprite's columns opens a card with the spirits they can call on and the chosen
   * spirit's three spells with their MP; a spell opens its targets (the party, or the monsters near, and ALL where the
   * game offers it); a target hands the cast to the host (N.castSpell) and the column says CASTING. Shown only where the
   * host has N.castSpell: the Dual since 0.35 (its core makes the presses, somfix.inc), not the Link, which can't press
   * the game's buttons. Each spell's MP cost and targets come from the
   * player's ROM (castInfo; RAM-MAP.md, "The spells' records"), so a hack's own costs are the ones shown. */
  var CAST = !!(DUAL && N && N.castSpell), castData = null, castSpirit = {}, castNow = null;
  /* Each hero's last cast (castBy[k], so a refused tap for one doesn't take the other's CASTING away) and the one the host
   * is making (castPending). A host with N.castState() ('busy' while it presses the ring, then 'made' or 'failed', of
   * the cast it last took) lets the column say CASTING until the spell lands (the caster's MP taken, about 2 s after the
   * last press) or CAN'T CAST when the host gave up (the MP gone before it got there, no target left); without it,
   * CASTING for 5 s. Found by castmatrix.py (Dec 4): the host gave up and the column still said CASTING. */
  var castBy = {}, castPending = null;
  function castPoll() {
    var cn = castPending;
    if (!cn) return;
    var st = '';
    try { st = N.castState ? String(N.castState() || '') : ''; } catch (e) { st = ''; }
    if (st === 'made' || st === 'failed') { cn.res = st; cn.end = Date.now(); castPending = null; }
    else if (!N.castState || Date.now() - cn.at > 20000) { cn.res = 'made'; cn.end = 0; castPending = null; }   // no word: let it go
  }
  function castNoteOf(c) {
    var cn = castBy[c.k];
    if (!cn) return null;
    var now = Date.now();
    if (!cn.ok) return now - cn.at < 3000 ? ['CAN\'T CAST', 'r'] : null;
    if (!cn.res) return ['CASTING', 'b'];
    if (cn.res === 'failed') return now - cn.end < 3000 ? ['CAN\'T CAST', 'r'] : null;
    if (!N.castState) return now - cn.at < 5000 ? ['CASTING', 'b'] : null;                   // no word from the host
    return c.mp >= cn.mp && now - cn.end < 4000 ? ['CASTING', 'b'] : null;                  // made: until the MP goes
  }
  /** The spell table, from the ROM's 64-byte spell records in bank $D0 (record n at 0x102AC0 + 64 n, n the spell's
   *  index in the names' list, spellIndex): the MP cost at +$1F, which the game takes at $C8:E714; who it's for at +$18,
   *  bit 7 the monsters (else the party), bit 0 ALL offered, bit 6 not on the ring (Mana Magic, 32 and 35: Dryad's ring
   *  held two spells at the save with Dryad); +$1E bit 7 only the fallen (Revivifier, 33, alone of the 42: the game's
   *  list for it was empty with no one down). { cost: [42], tgt: [42: 'h' the party and ALL, 'H' one hero only, 'm' the
   *  monsters and ALL, 'M' one monster only], hide: [42], down: [42] }; null before the ROM is read. */
  function castInfo() {
    if (castData === null && rom && rom.d && rom.d.length >= 0x102AC0 + 64 * 42) {
      var cost = [], tgt = [], hide = [], down = [];
      for (var n = 0; n < 42; n++) {
        var f = rom.d[0x102AD8 + 64 * n];
        cost.push(rom.d[0x102ADF + 64 * n]);
        tgt.push(f & 0x80 ? (f & 1 ? 'm' : 'M') : (f & 1 ? 'h' : 'H'));
        hide.push(!!(f & 0x40));
        down.push(!!(rom.d[0x102ADE + 64 * n] & 0x80));
      }
      castData = { cost: cost, tgt: tgt, hide: hide, down: down };
    }
    return castData;
  }
  /** Spell i (0-2) of spirit s (SPIRITS' order) for hero k (1 the girl, 2 the sprite), as its index in the ROM's list at
   *  0xA98E1: each of the first six spirits has the sprite's three, then the girl's; then Shade's three (the sprite's) and
   *  Lumina's (the girl's). The magic ring lists a hero's three in that order. */
  function spellIndex(k, s, i) { return s < 6 ? 6 * s + (k === 1 ? 3 : 0) + i : (s === 6 ? 36 : 39) + i; }
  /** The spirits hero k can call on: the party has them, and the girl has no Shade, the sprite no Lumina. every: also
   *  the ones not found yet (the card lists those too, in grey). */
  function castSpirits(k, every) {
    var out = [];
    for (var s = 0; s < 8; s++) if ((every || S.spirit(s)) && !(k === 1 && s === 6) && !(k === 2 && s === 7)) out.push(s);
    return out;
  }
  function canCast(c) { return CAST && !!c && (c.k === 1 || c.k === 2) && c.joined && c.mpMax > 0 && !!castInfo() && castSpirits(c.k).length > 0; }
  /** CAST on a column or row: the word in gold on a lit strip, its right end at rx, and its tap box (box: x, y, w, h), made
   *  after the column's own tap so it is found first. Grey and no tap while the hero is down. */
  function castTag(c, rx, ty, box) {
    if (!canCast(c)) return;
    var tw = TW('CAST', true), x = rx - tw, up = c.hp > 0;
    g.fillStyle = up ? 'rgba(248,208,72,0.22)' : 'rgba(128,128,128,0.18)';
    g.fillRect(x - 4, ty - 2, tw + 7, 14);
    T('CAST', x, ty, up ? 'y' : 'g', true);
    drawnLog.castTags[c.k] = [x - 4, ty - 2, tw + 7, 14];
    if (!up) return;
    hit(box[0], box[1], box[2], box[3], function () { sel = { kind: 'cast', k: c.k }; }, null, 'cast ' + c.k);
    drawnLog.castHit[c.k] = box.slice();
    if (!runBox.cast) runBox.cast = box.slice();
  }
  /** The MP's words on a column or row: with CAST beside them the figures alone, blue under the blue bar as HP's are under
   *  theirs ("MP 23/42" and CAST don't both fit a 95-px column); else "MP 23/42". */
  function mpWords(c) { return (canCast(c) ? '' : 'MP ') + c.mp + '/' + c.mpMax; }
  /** Hands the cast to the host: hero k, the spirit's flag (the magic ring's icon is 0x96 + it), the spell's place on its
   *  ring (0-2), the target's record (0xE000 + 0x200 n), or -1 for ALL. */
  function castGo(k, s, i, rec) {
    var ok = false, c = S.chars && S.chars[k];
    try { ok = !!N.castSpell(k, SPIRIT_FLAG[s], i, rec); } catch (e) { ok = false; }
    if (ok && castPending) { castPending.res = 'made'; castPending.end = Date.now(); }    // the host took a new one: the last is over
    castNow = castBy[k] = { k: k, s: s, i: i, rec: rec, ok: ok, at: Date.now(), mp: c ? c.mp : 0, res: null, end: 0 };
    if (ok) castPending = castNow;
    sel = null;
  }
  var HP_C = DUAL ? 'w' : 'g';                                // HP's numbers: white in the Dual since 0.53, grey before
  function charCol(c, x, y, w, h, compact) {
    kit.box(g, x, y, w, h);
    drawnLog.cols[c.k] = [x, y, w, h, compact ? 'compact' : 'full'];
    var sp = 32, lead = c.k === S.leader, bw = w - 16, tx = x + 8, nm = c.name || ['Boy', 'Girl', 'Sprite'][c.k], ty;
    var hf = c.hpMax ? c.hp / c.hpMax : 0, n = charNote(c), yd = y + COL_DN;
    if (compact) {        // a fight on a low pane: the name and level on a line, HP over its bar, MP in words, the note
      var lv = 'LV' + c.lv, lw = TW(lv, true);
      T(fit(nm, w - 22 - lw), tx, y + 9, lead ? 'y' : 'w', true);
      T(lv, x + w - 8 - lw, y + 9, 'l', true);
      T(c.hp + '/' + c.hpMax, tx, y + 21, hf <= 0.25 ? 'r' : HP_C, true);
      // the AI grid right of the HP, the bar short of it (0.21: a fight is when the AI matters most)
      var cg = aiOf(c.k) ? AI_CHIP + 4 : 0;
      kit.bar(g, tx, y + 31, bw - cg, 5, hf, hpColor(hf));
      if (cg) aiChip(c, x + w - 8 - AI_CHIP, y + 21);
      if (c.mpMax) T(mpWords(c), tx, y + 37, c.mp === 0 ? 'r' : 'b', true);
      if (n[0]) T(noteFit(n[0], w - 14), x + 7, y + h - 17, n[1], true);
      hit(x, y, w, h, function () { sel = { kind: 'char', k: c.k }; }, null, 'hero ' + c.k);
      castTag(c, x + w - 10, y + 37, [x + 2, y + 34, w - 4, h - 36]);    // TAP TO CAST: on the MP line, right
      aiHit(c, x + w);
      return;
    } else {
      heroPic(c, x + 6, yd + 6, sp, sp);
      var nx = x + 8 + sp;
      T(fit(nm, w - 47), nx, yd + 8, lead ? 'y' : 'w', true);
      T('LV' + c.lv, nx, yd + 21, 'l', true);
      aiChip(c, x + w - 8 - AI_CHIP, yd + 21);        // the AI grid at the level's height, right (0.21)
      ty = yd + 41;
    }
    kit.bar(g, tx, ty, bw, 5, hf, hpColor(hf)); ty += 7;
    T(c.hp + '/' + c.hpMax, tx, ty, hf <= 0.25 ? 'r' : HP_C, true); ty += 13;
    if (c.mpMax) {
      kit.bar(g, tx, ty, bw, 5, c.mp / c.mpMax, '#5890f8'); ty += 7;
      T(mpWords(c), tx, ty, c.mp === 0 ? 'r' : 'b', true);
    }
    if (n[0]) T(noteFit(n[0], w - 14), x + 7, y + h - 18, n[1], true);
    hit(x, y, w, h, function () { sel = { kind: 'char', k: c.k }; }, null, 'hero ' + c.k);
    castTag(c, x + w - 10, ty, [x + 2, ty - 10, w - 4, 25]);         // TAP TO CAST: on the MP line, right; the bar and line
    aiHit(c, x + w);
  }
  /** A character as a row (narrow screens): the sprite at the left; name and level, then HP and MP bars side by side with
   *  their numbers. */
  function charRow(c, x, y, w, h) {
    kit.box(g, x, y, w, h);
    drawnLog.cols[c.k] = [x, y, w, h, 'row'];
    var sp = Math.min(32, h - 10), x0 = x, w0 = w;
    heroPic(c, x + 6, y + Math.max(9, Math.round((h - sp) / 2)), sp, sp);
    var tx = x + 10 + sp, ty = y + 8 + COL_DN, lead = c.k === S.leader, n = charNote(c);
    w -= tx - x - 8; x = tx - 8;
    var lv = 'LV ' + c.lv, lw = TW(lv, true), lvx = x + w - 8 - lw;
    var nm = fit(c.name || ['Boy', 'Girl', 'Sprite'][c.k], lvx - 8 - tx), nw = TW(nm, true);
    T(nm, tx, ty, lead ? 'y' : 'w', true);
    T(lv, lvx, ty, 'l', true);
    if (n[0]) {                                       // between the name and the level (0.6: a long one ran over the name)
      var nroom = lvx - 8 - (tx + nw + 8), nt = noteFit(n[0], nroom);
      if (TW(nt, true) <= nroom) T(nt, lvx - 8 - TW(nt, true), ty, n[1], true);
    }
    ty += 15;
    // the AI grid at the right of the bars, which make room for it (0.21)
    var aw = aiOf(c.k) ? AI_CHIP + 5 : 0;
    if (aw) aiChip(c, x + w - 8 - AI_CHIP, ty - 1);
    var half = c.mpMax ? Math.floor((w - 20 - aw) / 2) : w - 16 - aw, hf = c.hpMax ? c.hp / c.hpMax : 0;
    kit.bar(g, tx, ty, half, 5, hf, hpColor(hf));
    T(c.hp + '/' + c.hpMax, tx, ty + 7, hf <= 0.25 ? 'r' : HP_C, true);
    if (c.mpMax) {
      var mx = tx + half + 4;
      kit.bar(g, mx, ty, half, 5, c.mp / c.mpMax, '#5890f8');
      T(mpWords(c), mx, ty + 7, c.mp === 0 ? 'r' : 'b', true);
    }
    hit(x0, y, w0, h, function () { sel = { kind: 'char', k: c.k }; }, null, 'hero ' + c.k);
    if (c.mpMax) castTag(c, mx + half - 3, ty + 7, [mx - 2, ty - 3, half + 4, 24]);   // TAP TO CAST: the MP half's right
    aiHit(c, x0 + w0);
  }
  // ------------------------------------------------------------------ WHAT LIVES HERE (0.9)
  /* The playbook's encounter table (05; the DexNav's "what lives here"): the monsters the map object records place in every
   * map of this place (by maps.js's names; +5 the species, the same as the live actor's +$180, checked at 4 save points),
   * this map's first. Built from the tables, never from sightings. Ones the player hasn't met yet are dimmed: met is any
   * monster that has shown on the fight card. The Dual keeps each one's picture once it has been on the screen a second
   * (localStorage, made on the player's device from their own copy, like the quiet screen's logo). No bosses. */
  var livesKey = '', lives = [], met = pref('met', {}), pics = {}, metAt = {}, picFoot = {};   // picFoot: 0.21, for MAP
  (function () {
    var all = {}; try { all = JSON.parse(localStorage.getItem('soml.pics') || '{}'); } catch (e) { all = {}; }
    try { picFoot = JSON.parse(localStorage.getItem('soml.picFoot') || '{}') || {}; } catch (e) { picFoot = {}; }
    Object.keys(all).forEach(function (sp) { var im = new Image(); im.onload = function () { pics[sp] = im; }; im.src = all[sp]; });
  })();
  /* 0.11: the picture is the fight card's too (bosses' as well, kept in the same store: LIVES HERE lists no bosses), and is
   * taken facing down where it can be, then kept (before, the card drew each frame's pose). */
  function noteMet(f) {
    if (!names) return;
    if (!f.boss && f.sp < names.enemies.length && !met[f.sp]) { met[f.sp] = 1; setPref('met', met); }
    if (!DUAL || pics[f.sp]) return;
    var now = Date.now(), ma = metAt[f.sp];
    if (!ma || now - ma.last > 500) ma = metAt[f.sp] = { first: now, last: now };
    ma.last = now;
    // on the screen a second without a break (its tiles have settled) and facing down, or 4 s whichever way it faces
    if (now - ma.first < ((u8(0xE000 + f.k * 0x200 + 0x10) & 0x7F) === 1 ? 1000 : 4000)) return;
    if (!coldNow()) return;                    // its colours read since the look last jumped (Dual 0.20: kept black for good)
    var im = foePic(f.k);
    if (!im) return;
    pics[f.sp] = im.cvs; picFoot[f.sp] = [im.fx, im.fy];
    try { var all = JSON.parse(localStorage.getItem('soml.pics') || '{}'); all[f.sp] = im.cvs.toDataURL(); localStorage.setItem('soml.pics', JSON.stringify(all)); localStorage.setItem('soml.picFoot', JSON.stringify(picFoot)); } catch (e) {}
  }
  function livesHere() {
    if (!hint || !names || !S.ok) return [];
    var place = mapName(S.map)[0], key = S.map + ':' + place;
    if (key === livesKey) return lives;
    livesKey = key;
    var maps = [S.map], seen = {}, out = [], nE = names.enemies.length;
    if (place && SOM.MAPS) Object.keys(SOM.MAPS).forEach(function (id) { id = +id; if (id !== S.map && mapName(id)[0] === place) maps.push(id); });
    maps.forEach(function (m, mi) {
      hint.records(m).forEach(function (r) {
        if (r.obj >= nE || seen[r.obj] || !names.enemies[r.obj]) return;
        var v = S.flags ? S.flags[r.flag] & 15 : 0;
        if (r.lo > v || v > r.hi) return;
        seen[r.obj] = 1; out.push({ sp: r.obj, here: mi === 0, name: names.enemies[r.obj] });
      });
    });
    lives = out;
    return out;
  }
  /* 0.10: on MAP, Xenogears Link's way, beside the place it tells of:
   * a small window at the map's left edge with a monster's picture and how many kinds live
   * here; a tap opens the list beside it, and a tap on either closes it. 0.9 had it under PARTY. */
  /* Its tab and card are see-through as the fight card is, the theme's 'foe' fill (Link 0.25 / Dual 0.32), so the map
   * shows under them. Until then both were solid #24242a. */
  var livesOpen = false, LIVES_TAB_H = 27;
  function livesFill() { return (SOM.themeFill && SOM.themeFill('foe')) || 'rgba(36,36,42,0.76)'; }
  function livesTabW() { return 7 + 20 + 3 + TW(String(livesHere().length), true) + 9; }
  /** The tab: the first monster here whose picture the Dual has (a met one first), shrunk to 20 x 17, else a red monster
   *  drawn in the game's pixels; the count beside it, gold while the card is open. */
  function livesTab(x, y) {
    var L = livesHere(), w = livesTabW(), p = null;
    if (DUAL) L.forEach(function (m) { if (pics[m.sp] && (!p || (met[m.sp] && !p.met))) p = { im: pics[m.sp], met: met[m.sp] }; });
    kit.box(g, x, y, w, LIVES_TAB_H, livesFill());
    var ix = x + 7, iy = y + 5;
    if (p) {
      var s = Math.min(1, 20 / p.im.width, 17 / p.im.height), iw = Math.round(p.im.width * s), ih = Math.round(p.im.height * s);
      g.save(); g.imageSmoothingEnabled = s < 1; g.drawImage(p.im, ix + ((20 - iw) >> 1), iy + ((17 - ih) >> 1), iw, ih); g.restore();
    } else {
      // a monster's head, 12 x 10: red with a dark edge, two eyes, legs
      var ax = ix + 4, ay = iy + 3;
      g.fillStyle = '#100808'; g.fillRect(ax + 1, ay - 1, 10, 9); g.fillRect(ax, ay, 12, 7); g.fillRect(ax + 1, ay + 7, 3, 4); g.fillRect(ax + 8, ay + 7, 3, 4);
      g.fillStyle = '#f85040'; g.fillRect(ax + 2, ay, 8, 7); g.fillRect(ax + 1, ay + 1, 10, 5); g.fillRect(ax + 2, ay + 7, 1, 3); g.fillRect(ax + 9, ay + 7, 1, 3);
      g.fillStyle = '#100808'; g.fillRect(ax + 3, ay + 2, 2, 2); g.fillRect(ax + 7, ay + 2, 2, 2);
    }
    T(String(L.length), x + 30, y + 7, livesOpen ? 'y' : 'w', true);
  }
  /** The card's width for the list: the widest name (and the pictures' column where there are any), within maxW. */
  function livesCardW(maxW, hMax) {
    var lr = livesRows(hMax), nw = TW('LIVES HERE', true);
    lr.L.forEach(function (m) { nw = Math.max(nw, TW(m.name, true)); });
    if (lr.n < lr.L.length) nw = Math.max(nw, TW('and ' + (lr.L.length - lr.n + 1) + ' more', true));
    return Math.min(maxW, 18 + (lr.anyPic ? 36 : 0) + nw);
  }
  /** The card: LIVES HERE, each monster a row, its picture where it has one (the Dual), met ones bright and the rest dim;
   *  what won't fit, "and N more". Returns the window's height (0: no room). */
  /** The card's rows: 26 high with the pictures where every monster fits so, else 13 high, names only (in a fight there's
   *  little room under the fight card). */
  function livesRows(hMax) {
    var L = livesHere(), anyPic = DUAL && L.some(function (m) { return pics[m.sp]; });
    if (anyPic && Math.floor((hMax - 28) / 26) < L.length) anyPic = false;
    var rh = anyPic ? 26 : 13, pad = anyPic ? 8 : 7, n = Math.min(L.length, Math.floor((hMax - 20 - pad) / rh));
    return { L: L, anyPic: anyPic, rh: rh, n: n, h: n < 1 ? 0 : 20 + n * rh + pad };
  }
  function livesCard(x, y, w, hMax) {
    var lr = livesRows(hMax), L = lr.L, anyPic = lr.anyPic, rh = lr.rh, n = lr.n;
    if (!L.length || n < 1) return 0;
    var cut = n < L.length, bh = lr.h;
    kit.box(g, x, y, w, bh, livesFill());
    T('LIVES HERE', x + 9, y + 7, 'y', true);
    for (var i = 0; i < n; i++) {
      var m = L[i], ry = y + 20 + i * rh, tx = x + 9 + (anyPic ? 36 : 0), ty = ry + (anyPic ? 7 : 0);
      if (cut && i === n - 1) { T('and ' + (L.length - i) + ' more', tx, ty, 'g', true); break; }
      var p = anyPic ? pics[m.sp] : null;
      if (p) {
        g.save(); g.beginPath(); g.rect(x + 7, ry, 32, 26); g.clip();
        if (!met[m.sp]) g.globalAlpha = 0.3;
        g.drawImage(p, x + 7 + Math.round((32 - p.width) / 2), ry + Math.round((26 - p.height) / 2));
        g.restore();
      }
      T(fit(m.name, x + w - 9 - tx), tx, ty, met[m.sp] ? 'w' : 'g', true);
    }
    return bh;
  }
  /** Under the cards: the next magic level that's close. Returns its window's height (0: none). (0.11: what Watts can forge
   *  went to GEAR, orbNote, to the weapons it is about.) */
  function gearSummary(x, y, w, h) {
    if (DUAL) { var nh = nextSkill(x, y, w, h); if (nh) return nh; }
    var lines = [], px = w - 18;
    var best = null;
    S.chars.forEach(function (c) {
      if (!c.joined || !c.mpMax) return;
      for (var s = 0; s < 8; s++) if (S.spirit(s) && c.mlv(s) < 8) { var e = c.mexp(s); if (!best || e > best.e) best = { c: c, s: s, e: e }; }
    });
    if (best) lines.push([best.c.name + "'s " + SPIRITS[best.s] + ' is ' + best.e + '% to level ' + (best.c.mlv(best.s) + 1) + '.', 'l']);
    if (!lines.length) return 0;
    var ls = lines13(lines, px, Math.max(1, Math.floor((h - 14) / 13)));
    kit.box(g, x, y, w, 14 + ls.length * 13);
    ls.forEach(function (l, i) { T(l[0], x + 9, y + 7 + i * 13, l[1], true); });
    return 14 + ls.length * 13;
  }

  /* NEXT SKILL (Dual 0.53): under PARTY's cards, the two levels the party
   * is closest to gaining, weapons and magic together: whose, which, a bar and % of the way, the level it reaches. SKILL
   * opens the list the first one is on. The Link keeps the line above ("X's Luna is 99% to level 1."), and so does the Dual
   * where nothing has begun or there's no room for a row (27-39 high). */
  /** How far hero c is to the next level of weapon kind r (or spirit r, mag), 0-99; -1 where it can't grow now: not in the
   *  party, not theirs or not found yet, at 8, or at the cap the forging sets. */
  function skillGain(mag, r, c) {
    if (!c || !c.joined) return -1;
    if (mag) return !c.k || !c.mpMax || castSpirits(c.k).indexOf(r) < 0 || c.mlv(r) >= 8 ? -1 : c.mexp(r);
    var lv = c.wlv(r);
    return !S.weapon(r) || lv >= 8 || lv >= S.orbsForged(r) + 1 ? -1 : c.wexp(r);
  }
  var NEAR = 80;                                              // this near to a level or nearer: green
  function nextSkills() {
    var L = [];
    (S.chars || []).forEach(function (c) {
      for (var i = 0; i < 16; i++) {
        var mag = i > 7, r = i & 7, e = skillGain(mag, r, c);
        if (e > 0) L.push({ c: c, mag: mag, r: r, e: e, lv: (mag ? c.mlv(r) : c.wlv(r)) + 1, n: L.length });
      }
    });
    return L.sort(function (a, b) { return b.e - a.e || a.n - b.n; });
  }
  /** Draws it in h at most and returns its height (0: nothing to show, or no room for a row); measure: draws nothing. The
   *  button beside the rows, or on a narrow pane on the title's line, where the rows need the whole width. */
  function nextSkill(x, y, w, h, measure) {
    var L = nextSkills().slice(0, 2), low = w < 282, n = Math.min(L.length, Math.floor((low ? h - 36 : h - 27) / 13));
    if (n < 1) return 0;
    var bh = low ? 36 + 13 * n : 27 + 13 * n;
    if (measure) return bh;
    L = L.slice(0, n);
    var bw = TW('SKILL', true) + 18, bx = x + w - 6 - bw, by = low ? y + 4 : y + ((bh - 24) >> 1);
    kit.box(g, x, y, w, bh);
    T('NEXT SKILL', x + 9, low ? y + 11 : y + 7, 'y', true);
    var x1 = x + 9, xr = low ? x + w - 9 : bx - 6, wid = function (f) { return Math.max.apply(null, L.map(function (o) { return TW(f(o), true); })); };
    var who = function (o) { return o.c.name || ['Boy', 'Girl', 'Sprite'][o.c.k]; }, what = function (o) { return (o.mag ? SPIRITS : WEAPONS)[o.r]; };
    var lvl = function (o) { return 'Lv ' + o.lv; }, pw = TW('99%', true), aw = wid(who), sw = wid(what), lw = wid(lvl);
    var bar = xr - x1 - aw - 6 - sw - 6 - 4 - pw - 7 - lw, ga = 6;   // the bar takes what the words leave
    if (bar < 10) { sw = Math.min(sw, sw + bar + 4); bar = 0; }  // too little for one: none, and a long name cut if need be
    else if (bar >= 52) { ga = 12; bar -= 12; }
    var log = { box: [x, y, w, bh], btn: [bx, by, bw, 24], rows: [] };
    L.forEach(function (o, i) {
      var ry = y + (low ? 30 : 20) + 13 * i, near = o.e >= NEAR, px = x1 + aw + ga, tx = px + sw + ga;
      T(who(o), x1, ry, 'w', true);
      T(fit(what(o), sw), px, ry, 'w', true);
      if (bar) { kit.bar(g, tx, ry + 2, bar, 7, o.e / 100, near ? kit.css.n : kit.css.b); tx += bar + 4; }
      T(o.e + '%', tx, ry, near ? 'n' : 'b', true);
      T(lvl(o), xr - lw, ry, 'w', true);
      log.rows.push({ k: o.c.k, mag: o.mag, id: o.r, exp: o.e, lv: o.lv, name: what(o), bar: bar, right: tx + pw });
    });
    kit.box(g, bx, by, bw, 24);
    T('SKILL', bx + 9, by + 7, 'y', true);
    var first = L[0];
    hit(bx, by, bw, 24, function () { skillTab = first.mag ? 'magic' : 'weapons'; tab = 'skill'; setPref('tab', tab); sel = null; }, null, 'next skill');
    drawnLog.next = log; runBox.next = log.box;
    return bh;
  }
  /** Whether PARTY has room for it out of a fight (the tour's step). */
  function nextShows(pane) {
    if (!DUAL || !pane || !S.chars) return false;
    var w = pane[2], h = pane[3], n = S.chars.filter(function (c) { return c.joined; }).length;
    var room = w >= 290 ? h - Math.min(h - 8, 104) - 12 : h - n * (Math.max(50, Math.min(Math.floor((h - 14) / 3), 54)) + 3) - 8;
    return nextSkill(0, 0, w - 8, room, true) > 0;
  }

  // ------------------------------------------------------------------ GEAR and SKILL (0.6: GEAR was both, and its bag had no room)
  /* A table's window: its heads 8 down, eight rows from 20 (+ extra: SKILL's faces) at rowH (12-15), 40 + extra + 7 rowH
   * high: the last row's descenders clear of the frame. */
  function tableRowH(h, boxes, extra) { return Math.max(12, Math.min(15, Math.floor((h - 8 - 4 * (boxes - 1) - (40 + (extra || 0)) * boxes) / (7 * boxes)))); }
  /** GEAR: Watts's side of the weapons, each kind forged so far and the orbs found (gold where he can forge now: a weapon
   *  skill can reach one level past its forging), and the bag. */
  /* 0.9: the table says what it counts (WEAPON ORBS; 0.8's WEAPON, FORGED, FOUND never said orbs), and when a name is gold a
   * line under the bag says why. 0.11: that line is the one about orbs that PARTY used to have, now under the table it
   * belongs to: "Watts can forge: " and the kinds, in gold as their names in the table; the key alone where they don't all
   * fit; "No orbs waiting for Watts." when none are. Its own window at the pane's foot, the pane's width: the table and the
   * bag take the room left (on the Duo's lower screen the bag's column had none under it). */
  var GOLD_KEY = 'Gold names: Watts can forge them now.';     // 0.23: "Gold:" read as the money
  /** The orb message's forms, longest first, as lines at w wide (each a form whose every line fits): [{ lines, c }]. */
  function orbForms(w) {
    var forge = [];
    for (var wi = 0; wi < 8; wi++) if (S.orbsFound(wi) > S.orbsForged(wi)) forge.push(WEAPONS[wi]);
    var tries = forge.length ? ['Watts can forge: ' + forge.join(', '), GOLD_KEY] : ['No orbs waiting for Watts.'];
    return tries.map(function (s) { return { lines: wrap(s, w - 18, true), c: forge.length ? 'y' : 'g' }; })
      .filter(function (f) { return f.lines.every(function (l) { return TW(l, true) <= w - 18; }); });
  }
  /** GEAR's layout, drawing nothing: the table's columns and window, the orb message's place, and the bag's room (the game
   *  screen's tour asks it whether the bag shows: on a 256-wide pane, the Thor's lower screen, it has no room). */
  /* GEAR's Ready first and Watts's line (Dual 0.53). While Watts can forge something: a button under
   * ITEMS puts those weapons at the top of the table (kept: pref 'gearReady'), and the line at the pane's foot counts them
   * and the orbs waiting ("Watts   2 upgrades ready   3 orbs": a weapon with two orbs over is one upgrade and two orbs).
   * With none, the line says so as before and there's no button. The Link keeps "Watts can forge: ...". */
  function readyOrbs() {
    var n = 0, o = 0;
    for (var i = 0; i < 8; i++) { var d = S.orbsFound(i) - S.orbsForged(i); if (d > 0) { n++; o += d; } }
    return { n: n, orbs: o };
  }
  /** The weapon kinds in the order GEAR lists them. */
  function gearIds() {
    var ids = [0, 1, 2, 3, 4, 5, 6, 7], can = function (i) { return S.orbsFound(i) > S.orbsForged(i); };
    return DUAL && pref('gearReady', false) ? ids.filter(can).concat(ids.filter(function (i) { return !can(i); })) : ids;
  }
  /** Watts's line, longest first: [[words, colour], ...] each. */
  function footForms(R) {
    var o = [R.orbs + (R.orbs === 1 ? ' orb' : ' orbs'), 'w'], up = R.n + (R.n === 1 ? ' upgrade ready' : ' upgrades ready');
    return [[['Watts', 'y'], [up, 'n'], o], [['Watts', 'y'], [R.n + ' ready', 'n'], o], [[R.n + ' ready', 'n'], o]];
  }
  function footW(f) { return f.reduce(function (a, p) { return a + TW(p[0], true); }, 0) + 10 * (f.length - 1) + 18; }
  /** GEAR's layout while something is ready: the first of these that fits with the bag as it would be: the button under the
   *  bag and the line across the foot; the button at the line's end; the line under the table alone; the button alone; the
   *  table and the bag alone. L: gearPlan's columns. */
  function readyPlan(L, x0, y0, w, h, side) {
    var R = readyOrbs(), forms = footForms(R), btn = 'Ready first', bbw = TW(btn, true) + 18, yEnd = y0 + h - 2, FH = 27, BH = 24, W8 = w - 8;
    var bx = side ? L.x + L.ww + 4 : L.x, bw = side ? x0 + w - 4 - bx : W8, base = null;
    function plan(place, f, gap) {
      var foot = !!f, end = place === 'end', own = place === 'bag' || place === 'under' || place === 'button';   // the button's own row
      var below = (foot ? FH + gap : 0) + (own && !side ? BH + gap : 0);
      var rowH = tableRowH(side ? h - (foot ? FH + gap : 0) : h - below - 60, 1), boxH = 40 + 7 * rowH, by = side ? L.y : L.y + boxH + gap;
      var bMax = side ? yEnd - by - (foot && place !== 'under' ? FH + gap : 0) - (own ? BH + gap : 0) : yEnd - by - below;
      var bh = bagBox(0, 0, bw, bMax, true), col = by + (bh ? bh + gap : 0), P = { rowH: rowH, boxH: boxH, by: by, bMax: bMax, bh: bh, btn: null, foot: null, form: f };
      if (own) { if (side && bbw - 9 > bw) return null; P.btn = [bx, col, bw, BH]; col += BH + gap; }
      var fy = side && place === 'under' ? L.y + boxH + gap : side ? Math.max(L.y + boxH + gap, col) : col;
      if (foot) {
        P.foot = [L.x, fy, side && place === 'under' ? L.ww : end ? W8 - bbw - 4 : W8, FH];
        if (footW(f) > P.foot[2]) return null;
        if (end) P.btn = [L.x + W8 - bbw, fy, bbw, FH];
      }
      var last = Math.max(L.y + boxH, P.btn ? P.btn[1] + P.btn[3] : 0, P.foot ? fy + FH : 0, bh ? by + bh : 0);
      if (base && (last > yEnd || (base.bh && !bh))) return null;      // never at the cost of the bag's window
      return P;
    }
    base = plan('none', null, 4);
    var P2 = null, go = function (place, fs, gap) { fs.forEach(function (f) { P2 = P2 || plan(place, f, gap); }); };
    go('bag', forms.slice(0, 1), 4); go('bag', forms.slice(0, 1), 3); go('end', forms, 4); go('bag', forms, 3);
    if (side) go('under', forms, 4);
    go('button', [null], 4); go('none', forms, 4);
    return { bx: bx, bw: bw, P: P2 || base };
  }
  function gearPlan(x0, y0, w, h) {
    var x = x0 + 4, y = y0 + 4, nx = x + 8, fw = TW('FORGED', true), ow = TW('FOUND', true), hd = 'WEAPON ORBS';
    // 0.11: the columns 5 and 4 apart (7 and 6), so on the Duo's lower screen the bag beside has three icons across and the
    // orb message room under both
    var fx = nx + Math.max.apply(null, WEAPONS.map(function (n) { return TW(n, true); }).concat([TW(hd, true)])) + 5, ox = fx + fw + 4, need = ox + ow + 7 - x;
    // the bag beside the weapons, two icons across at least (0.9: the wider heading; under the table on the Duo's lower
    // screen there's no room for it at all)
    var side = w - 8 - need - 4 >= 16 + 2 * 25, ww = side ? need : w - 8, yEnd = y0 + h - 2;
    if (DUAL && readyOrbs().n) {                       // Ready first and Watts's line (0.53)
      var R1 = { x: x, y: y, nx: nx, fw: fw, ow: ow, hd: hd, fx: fx, ox: ox, ww: ww }, rp = readyPlan(R1, x0, y0, w, h, side);
      R1.P = rp.P; R1.ready = rp.P; R1.bx = rp.bx; R1.by = rp.P.by; R1.bw = rp.bw; R1.bMax = rp.P.bMax;
      return R1;
    }
    /* The orb message's place, the first of these that fits whole with the table (rows 12 at least) and the bag as they'd
     * be drawn: the whole message under both at the pane's width, the key alone there; then (the bag beside) under the
     * table at its width, the message, the key. None fits: the table and the bag as 0.10 drew them, no message. The
     * message never costs the bag its window (it did at first, on the Duo's lower screen). */
    var bw0 = side ? w - 8 - need - 4 : w - 8;
    function plan(f, under) {
      var oh = f ? 18 + 13 * f.lines.length : 0, rowH = tableRowH(side ? h - oh : h - oh - 60, 1), boxH = 40 + 7 * rowH;
      var by = side ? y : y + boxH + 4, bMax = side ? h - 8 - (under ? 0 : oh) : yEnd - oh - by;
      var bh = bagBox(0, 0, bw0, bMax, true);
      var oy = (side ? y + (under ? boxH : Math.max(boxH, bh)) : by + (bh ? bh : -4)) + 4;
      if (f && (y + boxH > yEnd || oy + oh - 4 > yEnd || (base.bh && !bh))) return null;
      return { f: f, under: under, oh: oh, rowH: rowH, boxH: boxH, oy: oy, bh: bh };
    }
    var base = { bh: 0 };
    base = plan(null, false);
    var P = null;
    orbForms(w - 8).forEach(function (f) { P = P || plan(f, false); });
    if (side) orbForms(ww).forEach(function (f) { P = P || plan(f, true); });
    P = P || base;
    var bx = side ? x + ww + 4 : x, by = side ? y : y + P.boxH + 4, bw = side ? x0 + w - 4 - bx : w - 8;
    return { x: x, y: y, nx: nx, fw: fw, ow: ow, hd: hd, fx: fx, ox: ox, ww: ww, P: P, bx: bx, by: by, bw: bw,
      bMax: side ? h - 8 - (P.under ? 0 : P.oh) : yEnd - P.oh - by };
  }
  /** Whether GEAR has room for the bag on this pane (the tour's ITEMS step). */
  function bagShows(pane) { if (!pane) return true; var L = gearPlan.apply(null, pane); return bagBox(0, 0, L.bw, L.bMax, true) > 0; }
  function gearPane(x0, y0, w, h) {
    var L = gearPlan(x0, y0, w, h), x = L.x, y = L.y, nx = L.nx, fw = L.fw, ow = L.ow, hd = L.hd, fx = L.fx, ox = L.ox, ww = L.ww, P = L.P;
    var rowH = P.rowH, boxH = P.boxH, oh = P.oh, under = P.under, on = P.f;
    kit.box(g, x, y, ww, boxH);
    T(hd, nx, y + 8, 'y', true); T('FORGED', fx, y + 8, 'l', true); T('FOUND', ox, y + 8, 'l', true);
    var ids = gearIds(), glog = drawnLog.gear = { order: ids, rows: [], rowH: rowH, top: y + 20, btn: null, foot: null, words: null };
    ids.forEach(function (wi, r) {                            // r the row, wi the weapon kind (its own numbers whatever the row)
      var ry = y + 20 + r * rowH, found = S.orbsFound(wi), forged = S.orbsForged(wi), can = found > forged;
      T(WEAPONS[wi], nx, ry, can ? 'y' : 'w', true);
      T(String(forged), fx + ((fw - TW(String(forged), true)) >> 1), ry, 'w', true);
      T(String(found), ox + ((ow - TW(String(found), true)) >> 1), ry, can ? 'y' : 'g', true);
      glog.rows.push({ id: wi, name: WEAPONS[wi], forged: forged, found: found, can: can });
    });
    var bx = L.bx, by = L.by, bw = L.bw;
    var bagH = bagBox(bx, by, bw, L.bMax);
    runBox.orbs = [x, y, ww, boxH]; runBox.bag = bagH ? [bx, by, bw, bagH] : null;   // the game screen's tour
    if (L.ready) {
      var rd = pref('gearReady', false);
      if (P.btn) {
        button('Ready first', P.btn[0], P.btn[1], P.btn[2], P.btn[3], function () { setPref('gearReady', !rd); }, rd);
        glog.btn = runBox.ready = P.btn;
      }
      if (P.foot) {                                           // Watts at the left, the orbs at the right, the upgrades between
        var F = P.foot, ps = P.form, last = ps.length - 1, x9 = F[0] + 9, xe = F[0] + F[2] - 9;
        kit.box(g, F[0], F[1], F[2], F[3]);
        var wl = TW(ps[0][0], true), wr = TW(ps[last][0], true);
        T(ps[0][0], x9, F[1] + 7, ps[0][1], true); T(ps[last][0], xe - wr, F[1] + 7, ps[last][1], true);
        if (last > 1) { var wm = TW(ps[1][0], true), mid = Math.round(F[0] + (F[2] - wm) / 2); T(ps[1][0], Math.max(x9 + wl + 10, Math.min(mid, xe - wr - 10 - wm)), F[1] + 7, ps[1][1], true); }
        glog.foot = F; glog.words = ps.map(function (p) { return p[0]; });
      }
      return;
    }
    if (!on) return;
    glog.words = on.lines;
    kit.box(g, x, P.oy, under ? ww : w - 8, oh - 4);
    on.lines.forEach(function (l, j) { T(l, x + 9, P.oy + 7 + j * 13, on.c, true); });
  }
  /** The bag: each item and how many (the game holds four of each), by name where every name fits, else as the ring shows
   *  them, each item's icon (from the ROM) and its count. Returns the window's height (0: no room); measure: draw nothing. */
  function bagBox(x, y, w, hMax, measure) {
    var its = S.items || [], nm2 = names ? names.items : [], inner = w - 16;
    var txt = its.map(function (it) { return (nm2[it.id] || '?') + ' ' + it.n; });
    // 25 a pitch, but the last needs no gap after it (0.11: 24 = the icon, 1, the count)
    var per = Math.max(1, Math.floor((inner + 1) / 25)), rows = Math.max(1, Math.ceil(its.length / per));
    var asText = txt.every(function (s) { return TW(s, true) <= inner; }) && 27 + 13 * Math.max(1, its.length) <= hMax;
    var bh = asText || !its.length ? 27 + 13 * Math.max(1, its.length) : 26 + 20 * rows;
    if (bh > hMax || inner < 25) return 0;
    if (measure) return bh;
    kit.box(g, x, y, w, bh);
    T('ITEMS', x + 8, y + 8, 'y', true);
    if (!its.length) { T('None.', x + 8, y + 20, 'g', true); return bh; }
    its.forEach(function (it, i) {
      if (asText) { T(txt[i], x + 8, y + 20 + i * 13, 'l', true); return; }
      var cx = x + 8 + (i % per) * 25, cy = y + 20 + Math.floor(i / per) * 20, ic = itemIcon(it.id);
      if (ic) g.drawImage(ic, cx, cy);
      T(String(it.n), cx + 17, cy + 4, 'l', true);
    });
    return bh;
  }
  /** SKILL: each character's level with each kind of weapon and how far to the next, and the girl's and the sprite's with
   *  each spirit. A weapon level at its cap (one past the forging) can't grow until Watts forges: gold when he can now,
   *  grey when not yet. */
  /* SKILL's layout (Link 0.30 / Dual 0.41): WEAPON and MAGIC are tabs at its top, as Xenogears does for its bigger
   * menus, one list at a time on every screen. A list that is whole in sight is worth more than two that must be scrolled,
   * and the AYN Thor's lower screen, the smallest, is what it is measured by.
   * It fits
   * whole there and on the Duo's at rows of 13 (12 under a two-line header:
   * the pane 158, the window 134); where even that doesn't fit (the door warning's strip) it scrolls under the tabs.
   * Each list has every weapon kind (or spirit) and, for each hero, the level, a bar of the way to the next and the % in
   * light blue. The bars tell at a glance who is nearly there, as Xenogears' list of deathblows does, and the colour and
   * a gap keep a level and the % beside it from reading as one number.
   * Until 0.29 both windows were tables (the level, and the % only where there was room);
   * 0.29 put them side by side, scrolling across on the Thor; builds of 0.30 on the way stacked them scrolling down with
   * a tap opening a card of bars, then had tabs only where both didn't fit (the side panel showed both). */
  var skillTab = 'weapons';                   // the tab shown
  var SKILL_TAB_H = 24, SKILL_TAB_IN = 5;     // each tab a button; the window over its foot
  function skillPane(x0, y0, w, h) {
    // the two tabs across the window's whole width, 2 apart, each name in its middle: easy to hit, and in line with the
    // list under them (a build before had them 72 wide at the left)
    var ex = skillEx(), ty = y0 + 2, tabs = {}, tw0 = Math.floor((w - 10) / 2);
    [['weapons', 'WEAPON'], ['magic', 'MAGIC']].forEach(function (t, i) {
      var tx = x0 + 4 + i * (tw0 + 2), tw = i ? w - 8 - tw0 - 2 : tw0, on = skillTab === t[0];
      kit.box(g, tx, ty, tw, SKILL_TAB_H);
      if (on) { g.fillStyle = 'rgba(248,208,72,0.25)'; g.fillRect(tx + 3, ty + 3, tw - 6, SKILL_TAB_H - 9); }
      T(t[1], tx + Math.round((tw - TW(t[1], true)) / 2), ty + 6, on ? 'y' : 'g', true);
      hit(tx, ty, tw, SKILL_TAB_H, function () { skillTab = t[0]; }, null, 'skill tab ' + t[0]);
      tabs[t[0]] = [tx, ty, tw, SKILL_TAB_H];
    });
    var faces = {}; [0, 1, 2].forEach(function (k) { faces[k] = drawnLog.face[k]; });
    var vy = ty + SKILL_TAB_H - SKILL_TAB_IN, vh = y0 + h - vy, wins = {};
    var rowH = tableRowH(vh + 4, 1, ex), ch = Math.max(vh, skillBoxH(rowH, ex) + 2);
    var s = scrollBox('skill', x0, vy, w, vh, w, ch, function () { wins[skillTab] = skillWin(skillTab, x0 + 4, vy, w - 8, rowH); });
    // where they are on the screen (the tests' windows, bars and faces)
    Object.keys(wins).forEach(function (k) {
      var b = wins[k]; b.box[0] -= s.ox; b.box[1] -= s.oy; b.rowTop -= s.oy;
      b.rows.forEach(function (r) { r.cells.forEach(function (c) { c.bar[0] -= s.ox; c.bar[1] -= s.oy; }); });
    });
    [0, 1, 2].forEach(function (k) { var f = drawnLog.face[k]; if (f && f !== faces[k]) { f[0] -= s.ox; f[1] -= s.oy; } });
    runBox.weapons = wins.weapons ? wins.weapons.box : null; runBox.magic = wins.magic ? wins.magic.box : null;
    drawnLog.skill = { tab: skillTab, tabs: tabs, view: [x0, vy, w, vh], pane: [x0, y0, w, h],
                       cw: w, ch: ch, at: [s.ox, s.oy], rowH: rowH, wins: wins };
  }
  /** The rows' room under the faces: HEAD_H rows from 10 down where the ROM is read, and 3 more before the first row (Link
   *  0.30 / Dual 0.41: without those the first row sat right under the chins). */
  function skillEx() { return sprites ? HEAD_H + 5 - 12 : 0; }
  /** A SKILL window's height at rows of rowH: the faces' band (20 + ex), 7 rows apart and the last, its frame's foot. */
  function skillBoxH(rowH, ex) { return 40 + ex + 7 * rowH; }
  function skillDigW() { var m = 0; for (var d = 0; d <= 8; d++) m = Math.max(m, TW(String(d), true)); return m; }
  /* A hero's cell: the level, 2, the bar, 2, the % (left-aligned, so it sits with its own bar), and 6 at least after
   * "99%" before the next hero's level (a build with 3 and the % right-aligned read the % with the next level; then a
   * shade on every other hero's column, which the wider gap made needless). The % goes only
   * beside a bar SKILL_MIN_BAR long or more (none at 8, the top). On the Thor's WEAPON the bars are 12, on the side
   * panel's 11. */
  var SKILL_MIN_BAR = 8, SKILL_CELL_GAP = 6;
  /** Draws one SKILL window, WEAPON or MAGIC ('weapons', 'magic'), w wide at x, y with rows of rowH (its tab names it). A
   *  level at the forging's cap can't grow until Watts forges: gold when he can now, grey when not yet, its bar the
   *  same; a level of 8 is the top, its bar full and green (the number green for a spirit). Says where it drew: { box,
   *  pct, rows: [{ name, cells: [{ k, lv, exp, frac, col, bar }] }], rowTop, rowH, cellW }. */
  /* The rows' order (Dual 0.53): the skill someone is closest to a level in first (skillGain, the best
   * of the party), then down; then the ones no one can raise now, and the ones not found yet last; alike ones in the game's order, which the Link keeps. The
   * order holds while a finger is down and 1.5 s after a touch or a wheel's turn, so no row moves under it; a list just
   * opened takes it fresh. A row's own number (r) goes with it everywhere. */
  var skillOrd = {};
  function skillIds(which) {
    var mag = which === 'magic', ids = [0, 1, 2, 3, 4, 5, 6, 7], o = skillOrd[which];
    if (!DUAL) return ids;
    if (o && o.seen >= frameNo - 1 && (down || Date.now() - touchAt < 1500)) { o.seen = frameNo; return o.ids; }
    var best = ids.map(function (r) { return !(mag ? S.spirit(r) : S.weapon(r)) ? -2 : Math.max.apply(null, S.chars.map(function (c) { return skillGain(mag, r, c); })); });
    ids.sort(function (a, b) { return best[b] - best[a] || a - b; });
    skillOrd[which] = { ids: ids, seen: frameNo };
    return ids;
  }
  function skillWin(which, x, y, w, rowH) {
    var mag = which === 'magic', cs = S.chars, ks = mag ? [1, 2] : [0, 1, 2], names = mag ? SPIRITS : WEAPONS;
    // the heads (colHeads): HEAD_H rows from 10 down where the ROM is read (2 past the titles, clear of the frame's drawn
    // edge), else a line of 12 from 8; then the rows (skillEx)
    var ex = skillEx(), hy0 = sprites ? 10 : 8, boxH = skillBoxH(rowH, ex), digW = skillDigW(), pw = TW('99%', true);
    var nx = x + 8, lx = nx + Math.max.apply(null, names.map(function (n) { return TW(n, true); })) + 6;
    var cellW = Math.floor((x + w - 8 + SKILL_CELL_GAP - lx) / ks.length);   // the last cell's gap is the frame's
    var barW = cellW - digW - 2 - 2 - pw - SKILL_CELL_GAP, pct = barW >= SKILL_MIN_BAR;
    if (!pct) barW = Math.max(4, cellW - digW - 2 - SKILL_CELL_GAP);
    kit.box(g, x, y, w, boxH);
    // each face over the middle of its hero's cell
    colHeads(ks.map(function (k, i) { return { c: cs[k], i: k, cx: lx + i * cellW + Math.floor((cellW - SKILL_CELL_GAP) / 2) - 5, room: Math.floor(cellW / 2) }; }),
      lx - 3, x + w - 8, y + hy0);
    var rows = [], maxIn = DUAL && pct && TW('MAX', true) <= pw + 2;
    skillIds(which).forEach(function (r, at) {
      var n = names[r], ry = y + 20 + ex + at * rowH, row = { name: n, id: r, cells: [] };
      var forged = mag ? 0 : S.orbsForged(r), can = !mag && S.orbsFound(r) > forged, have = !mag || S.spirit(r);
      T(n, nx, ry, mag ? (have ? 'w' : 'g') : (can ? 'y' : 'w'), true);
      rows.push(row);
      if (!have) return;
      ks.forEach(function (k, i) {
        var c = cs[k], cx = lx + i * cellW; if (!c || !c.joined) return;
        // the girl has no Shade and the sprite no Lumina (the game's own split)
        if (mag && ((k === 1 && r === 6) || (k === 2 && r === 7))) { T('-', cx + 2, ry, 'g', true); return; }
        var lv = mag ? c.mlv(r) : c.wlv(r), e = mag ? c.mexp(r) : c.wexp(r), top = lv >= 8, capped = !mag && lv >= forged + 1;
        var col = top && (mag || DUAL) ? 'n' : capped ? (can ? 'y' : 'g') : 'w', near = DUAL && skillGain(mag, r, c) >= NEAR;
        var bcol = top || near ? kit.css.n : capped ? (can ? kit.css.y : kit.css.g) : kit.css.b, frac = top ? 1 : e / 100;
        T(String(lv), cx, ry, col, true);
        var bx = cx + digW + 2;
        kit.bar(g, bx, ry + 2, barW, 7, frac, bcol);
        if (pct && !top) T(e + '%', bx + barW + 2, ry, near ? 'n' : DUAL && !e ? 'g' : 'b', true);
        if (top && maxIn) T('MAX', bx + barW + 2, ry, 'n', true);
        row.cells.push({ k: k, lv: lv, exp: e, frac: frac, col: bcol, bar: [bx, ry + 2, barW, 7], near: near, max: top && maxIn });
      });
    });
    return { box: [x, y, w, boxH], pct: pct, rows: rows, rowTop: y + 20 + ex, rowH: rowH, cellW: cellW };
  }

  // ------------------------------------------------------------------ MAP (the place with the game's own tiles)
  /** The place as the game draws it: its two layers' maps ($7F:0000, $7F:4000 + ($C8), ($CA), 128 bytes a row), their 16 x 16
   *  metatiles ($7F:C000, $7F:C800), the tiles and the palette buffer ($7E:0600). The tiles: in the Dual from video memory; in
   *  the Link (0.7: RetroArch reads WRAM only) from the player's ROM as the game loads them (rom.js bgTiles), with the animated
   *  tiles as they stand (rom.js animate). Built once a map (and every 5 s); the party and the monsters are drawn over it as
   *  they move. */
  // MAP opens at 1/2x (Dual 0.21 / Link 0.17), and a tap goes on round the zooms (0.5, 0.25, 1)
  var mapArt = null, mapAsk = null, mapWait = false, cam = { x: 0, y: 0, z: 0.5 }, ZOOMS = [1, 0.5, 0.25];
  function mapOk() { return DUAL ? !!(N && N.vram) : !!rom; }
  /** The Link: every page of a WRAM block read in the last 0.7 s. */
  function have(a, n) { var now = Date.now(); for (var p = a >> 8; p <= (a + n - 1) >> 8; p++) if (now - fresh[p] > 700) return false; return true; }
  /* Layer 2 apart from layer 1 (Link 0.10): its camera ($AC/$AE) off layer 1's ($A8/$AA) in two polls running, and with it
   * again after two more; one poll's difference is ignored. The Dual 0.10 could read the game in the middle of a frame,
   * between its writes of the two cameras ($00:DC2F, $00:DCB5), and MAP then dropped the sword room's water as a drifting
   * mist, the trees' tops with it, leaving the red riverbed under it.
   * The Dual's reads now wait for the frame to end; this keeps one stray read from doing it again. */
  var l2Apart = false, l2Run = 0;
  function l2Watch() {
    var off = u16(0xAC) !== u16(0xA8) || u16(0xAE) !== u16(0xAA);
    if (off === l2Apart) { l2Run = 0; return; }
    if (++l2Run >= 2) { l2Apart = off; l2Run = 0; }
  }
  /* The fog rooms (Dual 0.60 / Link 0.38), where MAP jumped about under the party; first seen in Pandora Ruins 1B:
   * layer 1 is drifting fog there and the room the party walks is layer 2. Built in
   * layer 1's coordinates, as everywhere else, the room stood somewhere else under the party at each rebuild. So here the map
   * is layer 2's, at its own size, without the fog (as the Haunted Forest's mist). The list is the Dual's core's (somwide.inc
   * FOG_ROOMS: the maps whose header byte 4 ends in 0x28): Pandora Ruins' lower floors, Northtown Ruins, Vampire's room. */
  var FOG_ROOMS = [0x0A2, 0x0A3, 0x0A4, 0x0A7, 0x191, 0x192, 0x193, 0x194, 0x195];
  function fogRoom() { var w = u16(0xC0); return (w === 1920 && FOG_ROOMS.indexOf(S.map) >= 0) || (w === 480 && S.map === 0x198); }
  function buildMap() {
    var mapKey =S.map + ':' + u16(0xC0) + 'x' + u16(0xC2);
    if (mapArt && mapArt.key === mapKey && Date.now() - mapArt.at < 5000 && mapArt.apart === l2Apart) return mapArt;
    // the map bytes, the metatiles and the palette: from WRAM, through the same reads; the rows are 128 bytes apart, so whole
    // 1 KB blocks (RetroArch's most) of them
    var mw = u16(0xC0) >> 4, mh = u16(0xC2) >> 4, mw2 = u16(0xC4) >> 4, mh2 = u16(0xC6) >> 4, fog = fogRoom();
    if (fog && (!mw2 || !mh2 || mw2 > 128 || mh2 > 128)) return null;
    if (!mw || !mh || mw > 128 || mh > 128) return null;
    var blocks = [];
    function rows(base, n) { for (var o = 0; o < n * 128; o += 1024) blocks.push([0x10000 + base + o, Math.min(1024, n * 128 - o)]); }
    rows(u16(0xC8), mh);
    if (mw2 <= 128) rows(u16(0xCA), mh2);
    for (var d = 0; d < 0x1000; d += 1024) blocks.push([0x1C000 + d, 1024]);
    blocks.push([0x600, 256]);           // the palette with the map: the once-a-second read can still hold the last place's
    if (!DUAL) blocks = blocks.concat([[0x20, 4]], SOM.ANIM_TABLES);
    for (var i = 0; i < blocks.length; i += 40) read(blocks.slice(i, i + 40));
    var vram;
    if (DUAL) { vram = SOM.b64(N.vram(0, 0x8000) || ''); if (vram.length < 0x8000) return null; }
    else {
      /* RetroArch reads what was asked for a round later (RetroArch.java: about every 300 ms, kept 3 s), so the Link builds
       * from blocks it has asked for over 0.7 s and has had since: not the last place's, still in RetroArch's cache. */
      var anim = SOM.animReads(RAM); if (anim.length) read(anim);
      if (!mapAsk || mapAsk.key !== mapKey) mapAsk = { key: mapKey, at: Date.now() };
      if (Date.now() - mapAsk.at < 700 || !blocks.every(function (b) { return have(b[0], b[1]); })) {
        mapWait = true;
        return mapArt && mapArt.key === mapKey ? mapArt : null;
      }
      mapAsk = null; mapWait = false;
      vram = SOM.animate(rom.bgTiles(S.map).slice(), RAM, rom.d, have);
    }
    var pal = new Int32Array(128 * 3);
    for (var c = 0; c < 128; c++) { var v = u16(0x600 + c * 2); pal[c * 3] = (v & 31) << 3; pal[c * 3 + 1] = (v >> 5 & 31) << 3; pal[c * 3 + 2] = (v >> 10 & 31) << 3; }
    var Wp = (fog ? mw2 : mw) * 16, Hp = (fog ? mh2 : mh) * 16, cvs = document.createElement('canvas'); cvs.width = Wp; cvs.height = Hp;
    var cg = cvs.getContext('2d'), img = cg.createImageData(Wp, Hp), px = img.data;
    /* A layer as colour index (ci) and attributes (at: palette << 1 | priority) per map pixel, in layer 1's coordinates;
     * layer 2 sits at its own camera ($AC/$AE) against layer 1's ($A8/$AA). */
    function layer(base, defs, lw, lh, dx, dy) {
      var ci = new Uint8Array(Wp * Hp), at = new Uint8Array(Wp * Hp);
      if (!lw || !lh || lw > 128) return { ci: ci, at: at };
      var x0 = Math.floor(dx / 8) * 8, y0 = Math.floor(dy / 8) * 8;
      for (var sy = y0; sy < dy + Hp; sy += 8) for (var sx = x0; sx < dx + Wp; sx += 8) {
        var mx = ((sx >> 4) % lw + lw) % lw, my = ((sy >> 4) % lh + lh) % lh, t = RAM[0x10000 + base + my * 128 + mx];
        var q = ((sx >> 3) & 1) | ((sy >> 3) & 1) << 1, wd = RAM[defs + t * 8 + q * 2] | RAM[defs + t * 8 + q * 2 + 1] << 8;
        var to = (wd & 0x3FF) * 32, hf = wd & 0x4000, vf = wd & 0x8000, attr = ((wd >> 10) & 7) << 1 | (wd >> 13 & 1);
        for (var yy = 0; yy < 8; yy++) {
          var Y = sy + yy - dy; if (Y < 0 || Y >= Hp) continue;
          var ry = vf ? 7 - yy : yy, a = vram[to + ry * 2], b = vram[to + ry * 2 + 1], c2 = vram[to + 16 + ry * 2], e = vram[to + 17 + ry * 2];
          for (var xx = 0; xx < 8; xx++) {
            var X = sx + xx - dx; if (X < 0 || X >= Wp) continue;
            var bit = hf ? xx : 7 - xx, k = (a >> bit & 1) | (b >> bit & 1) << 1 | (c2 >> bit & 1) << 2 | (e >> bit & 1) << 3;
            if (k) { ci[Y * Wp + X] = k; at[Y * Wp + X] = attr; }
          }
        }
      }
      return { ci: ci, at: at };
    }
    /* Composed as the PPU does (mode 1): front to back BG1 high, BG2 high, BG1 low, BG2 low, on the main screen (TM) and the
     * sub screen (TS), then the colour maths (CGWSEL, CGADSUB) of a line of the field (the Dual's io(); the Link: the game's
     * own copies at $21 TM, $22 TS, $23 CGADSUB, with CGWSEL 2 and no fixed colour, equal to io() at all 41 test states).
     * Checked against the game's own picture at 34 save points: 94% of pixels agree on average, against 74% for
     * 0.4's way (layer 2 only when it scrolled with layer 1, drawn over layer 1). A blended layer 2 that drifts against
     * layer 1 (the Haunted Forest's mist) is left out: it isn't the ground, and it would shift between rebuilds. Apart or
     * not is l2Watch's word, from the polls, not this one read's (0.10). */
    var io = null;
    if (DUAL) { try { io = N.io ? (N.io(100) || '').split(' ').map(Number) : null; } catch (e) { io = null; } }
    else { io = [u8(0x21), u8(0x22), 2, u8(0x23), 0]; if (!(io[0] & 3)) io = null; }
    if (!io || io.length < 5 || io.some(isNaN)) io = [3, 0, 0, 0, 0];
    var tm = io[0], ts = io[1], cgw = io[2], cga = io[3], fx = io[4];
    var dx = l2Apart && !fog ? u16(0xAC) - u16(0xA8) : 0, dy = l2Apart && !fog ? u16(0xAE) - u16(0xAA) : 0;
    if (fog) { tm = 2; cga = 0; }                          // the room alone, as it looks where the fog isn't
    var L1 = layer(u16(0xC8), 0x1C000, fog ? 0 : mw, mh, 0, 0);
    var L2 = fog || (pref('upper', true) && !((cga & 2) && l2Apart)) ? layer(u16(0xCA), 0x1C800, mw2, mh2, dx, dy) : null;
    var fixR = (fx & 31) << 3, fixG = (fx >> 5 & 31) << 3, fixB = (fx >> 10 & 31) << 3, rgb = [0, 0, 0];
    /** The screen's front pixel among the layers in mask: rgb set, returns 0 (BG1), 1 (BG2) or 5 (the backdrop). */
    function front(i, mask) {
      var c1 = mask & 1 ? L1.ci[i] : 0, a1 = L1.at[i], c2 = L2 && mask & 2 ? L2.ci[i] : 0, a2 = L2 ? L2.at[i] : 0, src = 5, k = 0;
      if (c1 && a1 & 1) { src = 0; k = (a1 >> 1) * 16 + c1; } else if (c2 && a2 & 1) { src = 1; k = (a2 >> 1) * 16 + c2; }
      else if (c1) { src = 0; k = (a1 >> 1) * 16 + c1; } else if (c2) { src = 1; k = (a2 >> 1) * 16 + c2; }
      rgb[0] = pal[k * 3]; rgb[1] = pal[k * 3 + 1]; rgb[2] = pal[k * 3 + 2];
      return src;
    }
    for (var i = 0, o = 0; i < Wp * Hp; i++, o += 4) {
      var ms = front(i, tm), r = rgb[0], gg = rgb[1], bb = rgb[2];
      if ((ms === 0 && cga & 1) || (ms === 1 && cga & 2) || (ms === 5 && cga & 32)) {     // CGADSUB as io() packs it: bit 5 the backdrop
        var sr = fixR, sg = fixG, sb = fixB, layerSub = false;
        if (cgw & 2) { var ss = front(i, ts); if (ss !== 5) { sr = rgb[0]; sg = rgb[1]; sb = rgb[2]; layerSub = true; } }
        if (cga & 128) { r -= sr; gg -= sg; bb -= sb; } else { r += sr; gg += sg; bb += sb; }
        if (cga & 64 && (layerSub || !(cgw & 2))) { r >>= 1; gg >>= 1; bb >>= 1; }
        r = r < 0 ? 0 : r > 248 ? 248 : r; gg = gg < 0 ? 0 : gg > 248 ? 248 : gg; bb = bb < 0 ? 0 : bb > 248 ? 248 : bb;
      }
      px[o] = r | r >> 5; px[o + 1] = gg | gg >> 5; px[o + 2] = bb | bb >> 5; px[o + 3] = 255;
    }
    cg.putImageData(img, 0, 0);
    // a new place is built again a second later (its tiles and colours can still be arriving), then every 5 s
    var isNew = !mapArt || mapArt.key !== mapKey;
    mapArt = { key: mapKey, at: Date.now() - (isNew ? 4000 : 0), cvs: cvs, W: Wp, H: Hp, io: io.join(' '), l2: !!L2, apart: l2Apart };
    return mapArt;
  }
  // ------------------------------------------------------------------ MAP's marks (0.9)
  /* The playbook's markers and exits (05, "Map markers and exits"; 0.8 marked only the party, the monsters and the hint's
   * spot). All from the game's own data, so they stay true:
   *   - every way off the map: the trigger cells of its doors and of the events that move the party, and the people whose
   *     talk does (hint.js exits), each a light blue square; where a way leads to another place, its name once per group
   *     (since Dual 0.24 / Link 0.20 shown only once its band is tapped: exitOpen);
   *   - the Crystal Orbs the map's object records hold now (their flag in range);
   *   - everyone on and near the screen as the game draws them: the heroes from the ROM, the rest (the Dual) from video
   *     memory, 14 px over their position as the game puts their pieces (OAM against +$20/+$22 at 7 save points; a hopping
   *     monster sits 4 higher). The Link, with no video memory, marks a monster red, a chest gold and an orb blue.
   * There are no chests in the records: every chest in this game is a monster's drop, so a chest shows while it's down. */
  var EXIT_C = '#68d8f8', mapCover = 0, marksKey = '', marks = null;
  /* Dual 0.24 / Link 0.20, so that MAP isn't covered with names: the place a way
   * leads to is named only once its band is tapped, one at a time, at any zoom; a tap on the band or its name again hides
   * it, as does leaving the map. Each band's tap area is at least EXIT_HIT px a side (a door is 4 px at 1/4x). 24 since
   * Link 0.23 / Dual 0.30 (tests/targets.py): 16 was 34 dp on the Duo's lower screen and 17 on the side panel; 24 is 51 and
   * 26, the page's buttons' size. */
  var exitOpen = null, EXIT_HIT = 24;
  /* A monster's dropped chest is its own slot: +$180 $FA as it falls, then $EA (Dec 3, found filming the sizzle reel's
   * clip 21). No map's object records place $EA, so it is no one else. */
  var DROP_CHEST = 0xEA;
  function orbSp() { return names ? names.enemies.length + 1 : 0x55; }
  function chestSp() { return names ? names.enemies.length + 2 : 0x56; }
  function mapMarks() {
    var key = S.map + ':' + (mapArt ? mapArt.at : 0);
    if (key === marksKey && marks) return marks;
    marksKey = key; marks = { cells: [], set: {}, labels: [], orbs: [] };
    if (!hint) return marks;
    var cells = mapCells(), ex = hint.exits(S.map), here = mapName(S.map)[0], orb = orbSp();
    Object.keys(ex).forEach(function (to) {
      var pts = [];
      ex[to].forEach(function (wy) {
        if (wy.cell != null) (cells[wy.cell] || []).forEach(function (p) { pts.push(p); });
        // (Dual 0.28 / Link 0.21) not a monster's record: its event is its fall (every boss's moves the party on), and
        // 0.27 marked a light blue square where the boss starts, in the middle of its room (seen on the Duo, the Mantis
        // Ant's). A person whose talk moves the party, and a Crystal Orb, are still ways
        else if (wy.obj == null || wy.obj >= 0x80 || wy.obj === orb) pts.push([wy.x * 16 + 8, wy.y * 16 + 8]);
      });
      if (!pts.length) return;
      pts.forEach(function (p) { var k = p[0] + ',' + p[1]; if (!marks.set[k]) { marks.set[k] = 1; marks.cells.push(p); } });
      var place = mapName(+to)[0];
      if (!place || place === here) return;
      var groups = [];                                  // cells within 24 px of one another
      pts.forEach(function (p) {
        var gp = null;
        for (var i = 0; i < groups.length && !gp; i++) if (groups[i].some(function (q) { return Math.abs(q[0] - p[0]) <= 24 && Math.abs(q[1] - p[1]) <= 24; })) gp = groups[i];
        if (gp) gp.push(p); else groups.push([p]);
      });
      groups.forEach(function (gp) {
        var cx = 0, cy = 0, x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
        gp.forEach(function (q) { cx += q[0]; cy += q[1]; x0 = Math.min(x0, q[0]); x1 = Math.max(x1, q[0]); y0 = Math.min(y0, q[1]); y1 = Math.max(y1, q[1]); });
        marks.labels.push({ x: cx / gp.length, y: cy / gp.length, x0: x0 - 8, x1: x1 + 8, y0: y0 - 8, y1: y1 + 8, s: place,
          key: to + '@' + x0 + ',' + y0 });
      });
    });
    hint.records(S.map).forEach(function (r) {
      var v = S.flags ? S.flags[r.flag] & 15 : 0;
      if (r.obj === orb && r.lo <= v && v <= r.hi) marks.orbs.push([r.x * 16 + 8, r.y * 16 + 8]);
    });
    return marks;
  }
  function leaderMark(x, y) {                       // a gold point over the leader's head, tip down at (x, y)
    g.fillStyle = '#000'; g.beginPath(); g.moveTo(x - 5, y - 6); g.lineTo(x + 6, y - 6); g.lineTo(x + 0.5, y + 1); g.closePath(); g.fill();
    g.fillStyle = kit.css.y; g.beginPath(); g.moveTo(x - 3, y - 5); g.lineTo(x + 4, y - 5); g.lineTo(x + 0.5, y - 1); g.closePath(); g.fill();
  }
  /* MAP's buttons (Dual 0.53): at its top right under the fight card, Follow (gold while MAP keeps to
   * the party; a drag lets go of it, a tap takes it up again, as MAP's own tab tapped twice does), Zoom (as a tap on the map)
   * and Exits (names every way out at once; kept: pref 'mapExits', off at first; not there on a map with no way to another
   * place). See-through as LIVES HERE is. On a narrow pane, or one too low under the fight card, they fold into one, Tools,
   * which opens them in a row beside it. The Link has none. */
  var toolsOpen = false, TOOL_H = 24;
  function mapTools(x0, y0, w, h, ways) {
    if (!DUAL) return null;
    var y = y0 + mapCover + 2, xr = x0 + w - 3, on = follow && !drag, all = pref('mapExits', false);
    if (y + TOOL_H > y0 + h - 2) return null;
    var L = [['Follow', on, function () { follow = true; drag = null; }, 'w'],
      ['Zoom', false, function () { zoomNext(); }, 'w']];
    if (ways) L.push(['Exits', all, function () { setPref('mapExits', !all); exitOpen = null; }, 'b']);
    var wid = function (s) { return TW(s, true) + 14; }, btns = [], bw = Math.max.apply(null, L.map(function (b) { return wid(b[0]); }));
    var fold = w < 290 || y + L.length * (TOOL_H + 1) - 1 > y0 + h - 2;
    if (!fold) L.forEach(function (b, i) { btns.push({ s: b[0], r: [xr - bw, y + i * (TOOL_H + 1), bw, TOOL_H], on: b[1], fn: b[2], c: b[3] }); });
    else {
      var x = xr - wid('Tools');
      btns.push({ s: 'Tools', r: [x, y, wid('Tools'), TOOL_H], on: toolsOpen, fn: function () { toolsOpen = !toolsOpen; }, c: 'w' });
      if (toolsOpen) for (var i = L.length - 1; i >= 0; i--) { x -= wid(L[i][0]) - 3; btns.push({ s: L[i][0], r: [x, y, wid(L[i][0]) - 4, TOOL_H], on: L[i][1], fn: L[i][2], c: L[i][3] }); }
    }
    var l = Math.min.apply(null, btns.map(function (b) { return b.r[0]; })), d = Math.max.apply(null, btns.map(function (b) { return b.r[1] + b.r[3]; }));
    return { fold: fold, btns: btns, box: [l, y, xr - l, d - y] };
  }
  function zoomNext() {
    if (onWorld()) { wcam.z = WZOOMS[(WZOOMS.indexOf(wcam.z) + 1) % WZOOMS.length]; return; }
    var i = ZOOMS.indexOf(cam.z); cam.z = ZOOMS[(i + 1) % ZOOMS.length];
  }
  // ------------------------------------------------------------------ MAP on Flammie
  /* The world map (Dual 0.54 / Link 0.36; the research's 22): in flight MAP is the world, from the
   * ROM (rom.js worldArt), with Flammie at the middle pointing the way he flies, the places he can land at by name and, at
   * the foot, where B would land him now. A place shows once the story lets him land there (worldLand). He flies at $FA/$FC
   * (0-4095), heading $F6 (0-1023, 0 north, more is to the left); the world goes round both ways. Tap and drag as MAP. */
  var WZOOMS = [0.25, 0.125, 0.0625], wcam = { x: 0, y: 0, z: 0.125 }, wPlaces = null, wPlacesKey = -1;
  /** The landing places now, one a name and stretch of cells: { s: name, x, y: the middle of its ground }. */
  function worldPlaces(story) {
    var key = story & 0xC0;
    if (wPlacesKey === key && wPlaces) return wPlaces;
    var cells = rom.landSpots(story).filter(function (c) { return mapName(c.map)[0]; })
      .map(function (c) { return { s: mapName(c.map)[0], cx: c.cx, cy: c.cy, n: c.n, x: c.x * c.n, y: c.y * c.n }; });
    wPlaces = []; wPlacesKey = key;
    while (cells.length) {
      var gp = [cells.shift()];
      for (var i = 0; i < gp.length; i++) cells = cells.filter(function (c) {
        if (c.s !== gp[i].s || Math.abs(c.cx - gp[i].cx) > 1 || Math.abs(c.cy - gp[i].cy) > 1) return true;
        gp.push(c); return false;
      });
      var N0 = 0, X = 0, Y = 0; gp.forEach(function (c) { N0 += c.n; X += c.x; Y += c.y; });
      wPlaces.push({ s: gp[0].s, x: X / N0, y: Y / N0 });
    }
    return wPlaces;
  }
  function worldPane(x0, y0, w, h) {
    var story = u8(0xE3), fx = u16(0xFA) & 4095, fy = u16(0xFC) & 4095, hd = (u16(0xF6) & 1023) / 1024 * 2 * Math.PI;
    var z = wcam.z, art = rom.worldArt(!!(story & 0x40))[WZOOMS.indexOf(z)], size = 4096 * z;
    if (!follow && Date.now() - dragAt > 4000) { follow = true; drag = null; }
    if (follow && !drag) { wcam.x = fx; wcam.y = fy; }
    g.save(); g.beginPath(); g.rect(x0, y0, w, h); g.clip();
    g.imageSmoothingEnabled = false;
    var mod = function (v) { return ((v % size) + size) % size; };
    var ox = Math.round(x0 + w / 2 - mod(wcam.x * z)), oy = Math.round(y0 + h / 2 - mod(wcam.y * z));
    for (var ay = oy - size * Math.ceil((oy - y0) / size); ay < y0 + h; ay += size)
      for (var ax = ox - size * Math.ceil((ox - x0) / size); ax < x0 + w; ax += size) g.drawImage(art, ax, ay);
    /** A world px on the pane: of its places round the world, the one nearest the pane's middle. */
    function at(v, c, mid) { var q = mod((v - c) * z); return Math.round(mid + (q > size / 2 ? q - size : q)); }
    var mx = at(fx, wcam.x, x0 + w / 2), my = at(fy, wcam.y, y0 + h / 2), tools = mapTools(x0, y0, w, h, false);
    var to = rom.worldLand(fx, fy, story), place = to >= 0 ? mapName(to)[0] : '', line = to < 0 ? 'No landing here' : place ? 'Land here: ' + place : 'Land here';
    var lw = TW(line, true) + 14, lr = [Math.round(x0 + (w - lw) / 2), y0 + h - 25, lw, 22];
    /* The hint's way, while its SHOW ON MAP is on (Dual 0.67 / Link 0.41): where to land for the story, outlined in green with
     * its name first, a green arrow off Flammie the short way round to it, and the line at the foot green once B lands there.
     * The Mana Fortress is where it flies now. */
    var way = hintShown() ? hintWay() : null, sp = way && way.spot, goal = null;
    if (sp) {
      var part = function (s) { return hint.partOf(s.map, 4, s.i); }, cell = ((fy >> 8 & 12) | fx >> 10 & 3) * 16 + (fy >> 8 & 3) * 4 + (fx >> 8 & 3);
      // a place can have several landings: any that leaves the party in the same part of it serves, the nearest is shown
      (sp.fort ? S.fort ? [{ at: S.fort, i: -1 }] : [] : rom.landSpots(story).filter(function (s) { return s.map === sp.map && part(s) === part(sp); })).forEach(function (s) {
        var dx = ((s.at[0] - fx + 6144) & 4095) - 2048, dy = ((s.at[1] - fy + 6144) & 4095) - 2048, here = to >= 0 && cell === s.i;
        if (goal && (goal.under || (!here && Math.hypot(dx, dy) >= Math.hypot(goal.dx, goal.dy)))) return;
        goal = { s: mapName(sp.map)[0], map: sp.map, x: at(s.at[0], wcam.x, x0 + w / 2), y: at(s.at[1], wcam.y, y0 + h / 2), dx: dx, dy: dy, under: here };
      });
    }
    // the places: a light blue mark each, its name beside it where there's room, those nearest Flammie first
    var keep = [lr, [mx - 9, my - 9, 19, 19]], named = [];
    if (tools) tools.btns.forEach(function (b) { keep.push(b.r); });
    var ps = worldPlaces(story).map(function (p) { return { s: p.s, x: at(p.x, wcam.x, x0 + w / 2), y: at(p.y, wcam.y, y0 + h / 2) }; })
      .filter(function (p) { return p.x > x0 + 3 && p.x < x0 + w - 3 && p.y > y0 + 3 && p.y < y0 + h - 3; });
    ps.forEach(function (p) {
      g.fillStyle = '#000'; g.fillRect(p.x - 3, p.y - 3, 7, 7);
      g.fillStyle = EXIT_C; g.fillRect(p.x - 2, p.y - 2, 5, 5);
      keep.push([p.x - 3, p.y - 3, 7, 7]);
    });
    ps.sort(function (a, b) { return Math.hypot(a.x - mx, a.y - my) - Math.hypot(b.x - mx, b.y - my); });
    var gin = goal && goal.x > x0 + 6 && goal.x < x0 + w - 6 && goal.y > y0 + 6 && goal.y < y0 + h - 6, marks = ps;
    if (gin) {
      [['#000', 3], [kit.css.n, 1]].forEach(function (c) { g.strokeStyle = c[0]; g.lineWidth = c[1]; g.strokeRect(goal.x - 5.5, goal.y - 5.5, 12, 12); });
      keep.push([goal.x - 7, goal.y - 7, 15, 15]);
      marks = [goal].concat(ps.filter(function (p) { return p.s !== goal.s; }));
    }
    marks.forEach(function (p) {
      var bw = TW(p.s, true) + 4, bh = 15;
      var o = p === goal ? 4 : 0;                       // clear of the green outline
      [[p.x - bw / 2, p.y + 5 + o], [p.x - bw / 2, p.y - bh - 4 - o], [p.x + 6 + o, p.y - 7], [p.x - bw - 5 - o, p.y - 7]].some(function (t) {
        var X = Math.round(Math.max(x0 + 2, Math.min(t[0], x0 + w - 2 - bw))), Y = Math.round(t[1]);
        if (Y < y0 + 2 || Y + bh > y0 + h - 2) return false;
        if (keep.some(function (q) { return X < q[0] + q[2] + 1 && q[0] < X + bw + 1 && Y < q[1] + q[3] + 1 && q[1] < Y + bh + 1; })) return false;
        keep.push([X, Y, bw, bh]); named.push({ s: p.s, r: [X, Y, bw, bh], goal: p === goal });
        return true;
      });
    });
    named.forEach(function (n) {
      g.fillStyle = 'rgba(0,0,0,0.6)'; g.fillRect(n.r[0], n.r[1], n.r[2], n.r[3]);
      T(n.s, n.r[0] + 2, n.r[1] + 1, n.goal ? 'n' : 'w', true);
    });
    if (goal && Math.hypot(goal.dx, goal.dy) * z > 20) greenArrow(mx, my, goal.dx, goal.dy);
    // Flammie: a gold arrowhead the way he flies
    var tri = function (s) {
      g.beginPath();
      [[0, -s], [s * 0.72, s * 0.8], [0, s * 0.35], [-s * 0.72, s * 0.8]].forEach(function (p, i) {
        var X = mx + 0.5 + p[0] * Math.cos(-hd) - p[1] * Math.sin(-hd), Y = my + 0.5 + p[0] * Math.sin(-hd) + p[1] * Math.cos(-hd);
        if (i) g.lineTo(X, Y); else g.moveTo(X, Y);
      });
      g.closePath(); g.fill();
    };
    g.fillStyle = '#000'; tri(11);
    g.fillStyle = kit.css.y; tri(8);
    kit.box(g, lr[0], lr[1], lr[2], lr[3], livesFill());
    T(line, lr[0] + 7, lr[1] + 6, goal && goal.under ? 'n' : to >= 0 ? 'w' : 'g', true);
    if (tools) tools.btns.forEach(function (b) {
      var r = b.r;
      kit.box(g, r[0], r[1], r[2], r[3], livesFill());
      if (b.on) { g.fillStyle = 'rgba(248,208,72,0.25)'; g.fillRect(r[0] + 3, r[1] + 3, r[2] - 6, r[3] - 6); }
      T(b.s, r[0] + (r[2] - TW(b.s, true)) / 2, r[1] + 7, b.on ? 'y' : b.c, true);
    });
    g.restore();
    if (tools) tools.btns.forEach(function (b) { hit(b.r[0], b.r[1], b.r[2], b.r[3], b.fn, null, 'map ' + b.s); });
    drawnLog.tools = tools ? { fold: tools.fold, open: toolsOpen, box: tools.box, btns: tools.btns.map(function (b) { return { s: b.s, r: b.r, on: b.on }; }), side: 0 } : null;
    runBox.tools = tools ? tools.box : null;
    drawnLog.world = { x: fx, y: fy, at: [mx, my], heading: u16(0xF6) & 1023, z: z, to: to, line: line, marks: ps, names: named, goal: goal, cam: [wcam.x, wcam.y], pane: [x0, y0, w, h], box: lr, dark: !!(story & 0x40), story: story };
    hits.unshift({ x: x0, y: y0, w: w, h: h, fn: zoomNext, tag: 'zoom', drag: function (dx, dy) {
      follow = false; drag = true; dragAt = Date.now();
      wcam.x = (wcam.x - dx / wcam.z + 4096) % 4096; wcam.y = (wcam.y - dy / wcam.z + 4096) % 4096;
    } });
  }
  /** The hint's arrow, off (x, y) on the screen the way of (dx, dy): MAP's off the leader, the world's off Flammie. */
  function greenArrow(x, y, dx, dy) {
    var dl = Math.sqrt(dx * dx + dy * dy), ux = dx / dl, uy = dy / dl;
    function tri(s, back, tip) {
      g.beginPath();
      g.moveTo(x + ux * tip, y + uy * tip);
      g.lineTo(x + ux * back - uy * s, y + uy * back + ux * s);
      g.lineTo(x + ux * back + uy * s, y + uy * back - ux * s);
      g.closePath(); g.fill();
    }
    g.fillStyle = '#000'; tri(8, 6, 24);
    g.fillStyle = kit.css.n; tri(6, 7.5, 21.5);
  }
  function onWorld() { return !!(S.ok && S.flammie && rom && rom.worldArt); }
  function mapPane(x0, y0, w, h) {
    drawnLog.world = null; aimDrawn = null;
    if (onWorld()) { drawnLog.exits = null; drawnLog.map = []; runBox.bands = null; runBox.lives = null; worldPane(x0, y0, w, h); return; }
    g.save(); g.beginPath(); g.rect(x0, y0, w, h); g.clip();
    g.fillStyle = '#000'; g.fillRect(x0, y0, w, h);
    var art = S.ok && S.field ? buildMap() : null;
    if (!art) { T(!S.ok ? 'Waiting for the game' : mapWait && S.field ? 'Reading the map' : 'No map here', x0 + 10, y0 + h / 2 - 6, 'g', true); g.restore(); return; }
    // the view is the pane under the fight card while one shows (eased in and out), so the leader is never under the card,
    // even at the map's top edge
    cam.cov = (cam.cov || 0) + (mapCover - (cam.cov || 0)) * 0.25;
    if (Math.abs(cam.cov - mapCover) < 0.5) cam.cov = mapCover;
    var vt = y0 + cam.cov, vhp = h - cam.cov;
    var lead = S.chars[S.leader] || S.chars[0], z = cam.z, vw = w / z, vh = vhp / z, px = lead.x, py = lead.y - 8;
    if (follow && !drag) {
      var dx = px - cam.x, dy = py - cam.y, mx = vw * 0.2, my = vh * 0.2;
      if (Math.abs(dx) > art.W / 2) cam.x = px; else if (Math.abs(dx) > mx) cam.x += (dx - Math.sign(dx) * mx) * 0.25;
      if (Math.abs(dy) > art.H / 2) cam.y = py; else if (Math.abs(dy) > my) cam.y += (dy - Math.sign(dy) * my) * 0.25;
    } else if (Date.now() - dragAt > 4000) { follow = true; drag = null; }
    cam.x = Math.max(Math.min(vw / 2, art.W / 2), Math.min(cam.x, Math.max(art.W - vw / 2, art.W / 2)));
    cam.y = Math.max(Math.min(vh / 2, art.H / 2), Math.min(cam.y, Math.max(art.H - vh / 2, art.H / 2)));
    var mk = mapMarks(), tools = mapTools(x0, y0, w, h, mk.labels.length > 0);
    // the leader never under the buttons: at a map's right edge the view goes on past it as far as it takes (eased)
    var side = 0;
    if (tools && follow && !drag) {
      var tb = tools.box, lx0 = x0 + w / 2 + (px - cam.x) * z, ly0 = vt + vhp / 2 + (lead.y - cam.y) * z;
      if (ly0 - 48 * z < tb[1] + tb[3] + 2 && ly0 + 4 * z > tb[1]) side = Math.min(tb[2] + 40, Math.max(0, lx0 + 18 * z + 2 - tb[0]));
    }
    cam.side = (cam.side || 0) + (side - (cam.side || 0)) * 0.25;
    if (Math.abs(cam.side - side) < 0.5) cam.side = side;
    var ox = Math.round(x0 + w / 2 - cam.x * z - cam.side), oy = Math.round(vt + vhp / 2 - cam.y * z);
    g.imageSmoothingEnabled = false;
    g.drawImage(art.cvs, ox, oy, art.W * z, art.H * z);
    function sx(v) { return Math.round(ox + v * z); }
    function sy(v) { return Math.round(oy + v * z); }
    // the ways off: each trigger cell filled light blue, edged where it has no neighbour (a strip reads as one band)
    var c16 = 16 * z;
    drawnLog.mapWays = mk.cells.map(function (p) { return [p[0], p[1]]; });   // tests: the ways' cells (map px, middles)
    g.fillStyle = 'rgba(104,216,248,0.30)';
    mk.cells.forEach(function (p) { g.fillRect(sx(p[0] - 8), sy(p[1] - 8), Math.round(c16), Math.round(c16)); });
    g.fillStyle = EXIT_C;
    mk.cells.forEach(function (p) {
      var L = sx(p[0] - 8), Tp = sy(p[1] - 8), R = sx(p[0] + 8) - 1, B = sy(p[1] + 8) - 1;
      if (!mk.set[(p[0] - 16) + ',' + p[1]]) g.fillRect(L, Tp, 1, B - Tp + 1);
      if (!mk.set[(p[0] + 16) + ',' + p[1]]) g.fillRect(R, Tp, 1, B - Tp + 1);
      if (!mk.set[p[0] + ',' + (p[1] - 16)]) g.fillRect(L, Tp, R - L + 1, 1);
      if (!mk.set[p[0] + ',' + (p[1] + 16)]) g.fillRect(L, B, R - L + 1, 1);
    });
    // the party's sprites at the map's own size (Dual 0.21 / Link 0.17; until Dual 0.20 / Link 0.16 they were
    // drawn at half size at most, too small beside a map at 1x)
    var ps = z;
    // LIVES HERE's tab at the left edge under the fight card, and its card beside it while open (drawn last, over the rest)
    var lv = null;
    if (livesHere().length) {
      var ltx = x0 + 2, lty = y0 + mapCover + 2, ltw = livesTabW();
      if (lty + LIVES_TAB_H <= y0 + h - 2) {
        lv = { x: ltx, y: lty, w: ltw };
        if (livesOpen) {
          var lcx = ltx + ltw + 2, lhm = y0 + h - 2 - lty, lcw = livesCardW(x0 + w - 2 - lcx, lhm), lch = livesRows(lhm).h;
          if (lch && lcw >= 60) lv.card = [lcx, lty, lcw, lch];
          // the list over the buttons: they wait until it's shut (0.53)
          if (lv.card && tools && lcx + lcw + 1 > tools.box[0] && lty + lch > tools.box[1]) tools = null;
        }
      }
    }
    // where the tapped way leads (exitOpen), placed now and drawn over the rest below: the name on a dark strip beside its
    // band (out from the map's middle, so the band stays in sight; on it where there's no room), whole inside the pane,
    // clear of the fight card and LIVES HERE, and of the party where it can be (else over them). Until Dual 0.23 / Link 0.19
    // every band's name showed from the middle zoom in, each clear of the others.
    if (exitOpen && exitOpen.map !== S.map) exitOpen = null;
    var exitLb = exitOpen ? mk.labels.filter(function (lb) { return lb.key === exitOpen.key; })[0] : null, exitBox = null;
    var allExits = !!tools && pref('mapExits', false), exitAll = [];   // Exits (0.53): every way in sight named
    if (exitLb || allExits) {
      var keep = [], put = S.chars.filter(function (c) { return c.joined; }).map(function (c) { return [Math.round(sx(c.x) - 18 * ps), Math.round(sy(c.y) - 48 * ps), Math.round(36 * ps), Math.round(52 * ps)]; });
      if (lv) { keep.push([lv.x, lv.y, lv.w, LIVES_TAB_H]); if (lv.card) keep.push(lv.card); }
      if (tools) tools.btns.forEach(function (b) { keep.push(b.r); });
      if (exitLb) exitBox = placeName(exitLb, true);
      if (allExits) {
        var named = exitBox ? [exitLb] : [];
        if (exitBox) keep.push(exitBox);
        mk.labels.forEach(function (lb) {
          if (lb === exitLb || sx(lb.x1) <= x0 || sx(lb.x0) >= x0 + w || sy(lb.y1) <= y0 + mapCover || sy(lb.y0) >= y0 + h) return;
          // ways to one place side by side: one name for them (the Sandship's prow has two to the desert)
          if (named.some(function (o) { return o.s === lb.s && Math.abs(sx(o.x) - sx(lb.x)) + Math.abs(sy(o.y) - sy(lb.y)) < 60; })) return;
          var r = placeName(lb, false);
          if (r) { named.push(lb); keep.push(r); exitAll.push({ key: lb.key, s: lb.s, r: r }); }
        });
      }
    }
    /* Where a way's name goes: beside its band, clear of keep and (where it can be) the party. One tapped (must) goes over the
     * party where there's no other place; of all of them at once (Exits) one with no clear place is left out, its band still
     * there to tap, and each keeps the side it had while that's clear, so none hops as the party walks by. */
    function placeName(lb, must) {
      var tw = TW(lb.s, true), bw = tw + 4, bh = 15, cx = sx(lb.x), cy = sy(lb.y);
      var below = [cx - bw / 2, sy(lb.y1) + 1], above = [cx - bw / 2, sy(lb.y0) - bh - 1];
      var right = [sx(lb.x1) + 2, cy - bh / 2], left = [sx(lb.x0) - bw - 2, cy - bh / 2];
      var tall = lb.y1 - lb.y0 > lb.x1 - lb.x0, low = lb.y > art.H / 2, west = lb.x < art.W / 2;
      var tries = tall ? (west ? [right, left, below, above] : [left, right, below, above]) : (low ? [below, above] : [above, below]).concat(west ? [right, left] : [left, right]);
      tries.push([cx - bw / 2, cy - 7]);
      var sides = [right, left, below, above, tries[4]], tb = tools && tools.box;
      // a way under MAP's buttons, its name with no room beside it (the Sandship's prow under the open Tools row, on the
      // Thor's lower screen): just under them, or to their left
      if (tb && sx(lb.x1) > tb[0] - 4 && sx(lb.x0) < tb[0] + tb[2] + 4 && sy(lb.y0) < tb[1] + tb[3] + 4 && sy(lb.y1) > tb[1] - 4) {
        sides.push([cx - bw / 2, tb[1] + tb[3] + 2], [tb[0] - bw - 3, cy - bh / 2]);
        tries.push(sides[5], sides[6]);
      }
      if (!must && sides[lb.at]) tries.unshift(sides[lb.at]);
      for (var pass = 0; pass < (must ? 2 : 1); pass++) {
        var avoid = pass ? keep : keep.concat(put);
        for (var i = 0; i < tries.length; i++) {
          var ax = Math.round(tries[i][0]), ay = Math.round(tries[i][1]);
          if (tries[i] !== right && tries[i] !== left) ax = Math.max(x0 + 2, Math.min(ax, x0 + w - 2 - bw));   // over or under: slid into the pane
          if (ax < x0 + 2 || ax + bw > x0 + w - 2 || ay < y0 + mapCover + 2 || ay + bh > y0 + h - 2) continue;
          if (avoid.some(function (q) { return ax < q[0] + q[2] + 2 && q[0] < ax + bw + 2 && ay < q[1] + q[3] + 2 && q[1] < ay + bh + 2; })) continue;
          if (!must) lb.at = sides.indexOf(tries[i]);
          return [ax, ay, bw, bh];
        }
      }
      return null;
    }
    // the Crystal Orbs the records hold now: a light blue diamond (the Dual draws the orb itself over it when it's near)
    mk.orbs.forEach(function (p) {
      var ox2 = sx(p[0]), oy2 = sy(p[1]);
      g.fillStyle = '#000'; g.beginPath(); g.moveTo(ox2, oy2 - 6); g.lineTo(ox2 + 6, oy2); g.lineTo(ox2, oy2 + 6); g.lineTo(ox2 - 6, oy2); g.closePath(); g.fill();
      g.fillStyle = EXIT_C; g.beginPath(); g.moveTo(ox2, oy2 - 4); g.lineTo(ox2 + 4, oy2); g.lineTo(ox2, oy2 + 4); g.lineTo(ox2 - 4, oy2); g.closePath(); g.fill();
    });
    // everyone else near the screen (Dual 0.21 / Link 0.17): a monster as its kind's still picture, the one the fight card and LIVES HERE
    // show (the Dual; at the farthest zoom they'd be specks), else a red mark (a boss bigger); a chest gold (a dropped one
    // too), an orb blue. People aren't drawn. Until Dual 0.20 / Link 0.16 the Dual's MAP drew every one in the pose
    // of the moment, built from its pieces and from video memory read at another moment, so they came and went;
    // people now as in the Link.
    // An empty slot reads as species 0 at 0,0; a monster needs its HP as the fight card does
    var orb = orbSp(), chest = chestSp(), showPics = z >= 0.5, mapFoes = [];
    /* An actor's picture at s screen px a picture px, with the spot the game puts at its position (the point (fx, fy), 14 px
     * over it) at (x, y) on the map, so it shrinks toward the actor's feet. Returns its top on the screen. */
    function spr(im, x, y, s) {
      var L = Math.round(sx(x) - im.fx * s), Tp = Math.round(sy(y) - (im.fy + 14) * s);
      if (s === 1) { g.drawImage(im.cvs, L, Tp); return Tp; }
      g.imageSmoothingEnabled = true;
      g.drawImage(im.cvs, L, Tp, Math.round(im.w * s), Math.round(im.h * s));
      g.imageSmoothingEnabled = false;
      return Tp;
    }
    for (var k = 3; k < 15; k++) {
      var ab = 0xE000 + k * 0x200;
      // +$00 is 0 once the game frees a slot (Dual 0.28 / Link 0.21): an opened chest's keeps $EA and its place, and
      // 0.27 drew a gold square there (seen on the Duo, beside the party)
      if (!isFresh(ab + 0x180, 1000) || !u8(ab)) continue;
      var sp = u8(ab + 0x180), ssx = s16(ab + 0x20), ssy = s16(ab + 0x22), ax = u16(ab + 2), ay = u16(ab + 4);
      if (sp >= 0xF0 || !(ax || ay) || ssx < -96 || ssx > 352 || ssy < -32 || ssy > 256) continue;
      if (sp < 0x80 && sp !== chest && sp !== orb) { var hp = u16(ab + 0x182), hx = u16(ab + 0x184); if (!hp || !hx || hx > 30000 || hp > hx) continue; }
      var thing = sp === chest || sp === DROP_CHEST ? 'chest' : sp === orb ? 'orb' : sp < 0x80 ? 'foe' : null;
      if (!thing) continue;                          // a person
      var still = thing === 'foe' && showPics ? foeStill(sp) : null;
      if (still) {
        // its foot point as in the pose it was taken from (picFoot), else 2 px under its position, as most monsters' are
        var sf = picFoot[sp], sim = { cvs: still, w: still.width, h: still.height, fx: sf ? sf[0] : still.width >> 1, fy: sf ? sf[1] : still.height - 16 };
        var stp = spr(sim, ax, ay, z);
        mapFoes.push({ k: k, sp: sp, how: 'still', r: [Math.round(sx(ax) - sim.fx * z), stp, Math.round(sim.w * z), Math.round(sim.h * z)] });
        continue;
      }
      var col = thing === 'chest' ? kit.css.y : thing === 'orb' ? EXIT_C : '#f85040';
      var big = names && sp >= names.enemies.length + 3 && sp < 0x80, s = big ? 5 : 3, mx2 = sx(ax), my2 = sy(ay - 8);
      g.fillStyle = '#000'; g.fillRect(mx2 - s - 1, my2 - s - 1, s * 2 + 3, s * 2 + 3);
      g.fillStyle = col; g.fillRect(mx2 - s, my2 - s, s * 2 + 1, s * 2 + 1);
      mapFoes.push({ k: k, sp: sp, how: thing, r: [mx2 - s - 1, my2 - s - 1, s * 2 + 3, s * 2 + 3] });
    }
    drawnLog.map = mapFoes; drawnLog.mapAt = Date.now();
    // where the story goes on, while the hint's SHOW ON MAP is on: the spot outlined in green, and an arrow off the leader
    var aim = hintShown() ? hintAim(lead) : null;
    aimDrawn = aim;
    if (aim) {
      var tx = sx(aim.x), ty = sy(aim.y), r16 = Math.max(4, Math.round(8 * z));
      g.strokeStyle = '#000'; g.lineWidth = 3; g.strokeRect(tx - r16 + 0.5, ty - r16 + 0.5, r16 * 2 - 1, r16 * 2 - 1);
      g.strokeStyle = kit.css.n; g.lineWidth = 1; g.strokeRect(tx - r16 + 0.5, ty - r16 + 0.5, r16 * 2 - 1, r16 * 2 - 1);
    }
    // the party as the game draws them (their tiles from the ROM, so the Link too), the leader last and marked with a gold
    // point over the head; where a pose isn't read yet, 0.8's square (the leader gold)
    S.chars.filter(function (c) { return c.joined; }).sort(function (a, b) { return (a.k === S.leader) - (b.k === S.leader); }).forEach(function (c) {
      var cx = sx(c.x), lead2 = c.k === S.leader, im2 = sprites && showPics ? sprites.actor(RAM, c.k, null) : null;
      if (im2) {
        var top = spr(im2, c.x, c.y, ps);
        drawnLog.mapParty[c.k] = [Math.round(sx(c.x) - im2.fx * ps), top, Math.round(im2.w * ps), Math.round(im2.h * ps), im2.w, im2.h];
        if (lead2) leaderMark(cx, Math.round(top + inkTop(im2) * ps) - 2);
        return;
      }
      var cy = sy(c.y - 4);
      g.fillStyle = '#000'; g.fillRect(cx - 4, cy - 4, 9, 9);
      g.fillStyle = lead2 ? kit.css.y : !c.hp ? kit.css.r : kit.css.w; g.fillRect(cx - 3, cy - 3, 7, 7);
      g.fillStyle = '#000'; g.fillRect(cx - 1, cy - 1, 3, 3);
    });
    // MISS over a monster whose hit did nothing (missWatch), rising 6 px over its time as the game's numbers rise, on a dark
    // strip so it reads over any map. Monsters close together that both missed: each later MISS goes up over the ones
    // already there, not on them (textfit's three monsters on one spot drew three MISSes as one)
    var missRs = [];
    mapFoes.forEach(function (f) {
      var a = missAge(f.k, f.sp); if (a < 0) return;
      var mw = TW('MISS', true), mx3 = Math.round(f.r[0] + f.r[2] / 2 - mw / 2), my3 = Math.round(f.r[1] - 13 - 6 * a);
      var hits = function () { return missRs.some(function (q) { return mx3 - 2 < q[2] && q[0] < mx3 + mw + 2 && my3 - 1 < q[3] && q[1] < my3 + 12; }); };
      for (var up = 0; up < 4 && hits(); up++) my3 -= 13;
      missRs.push([mx3 - 2, my3 - 1, mx3 + mw + 2, my3 + 12]);
      g.fillStyle = 'rgba(0,0,0,0.6)'; g.fillRect(mx3 - 2, my3 - 1, mw + 4, 13);
      missLabel(f.k, f.sp, 'map', mx3, my3);
    });
    if (aim) {
      var dx = aim.x - lead.x, dy = aim.y - (lead.y - 4);
      if (Math.sqrt(dx * dx + dy * dy) * z > 12) greenArrow(sx(lead.x), sy(lead.y - 4), dx, dy);
    }
    // the tapped way's place name (and with Exits on, the others'), over the party and the monsters
    (exitBox ? [{ s: exitLb.s, r: exitBox }] : []).concat(exitAll).forEach(function (n) {
      g.fillStyle = 'rgba(0,0,0,0.78)'; g.fillRect(n.r[0], n.r[1], n.r[2], n.r[3]);
      g.fillStyle = EXIT_C; g.fillRect(n.r[0], n.r[1] + n.r[3] - 1, n.r[2], 1);
      T(n.s, n.r[0] + 2, n.r[1] + 1, 'w', true);
    });
    if (tools) tools.btns.forEach(function (b) {
      var r = b.r;
      kit.box(g, r[0], r[1], r[2], r[3], livesFill());
      if (b.on) { g.fillStyle = 'rgba(248,208,72,0.25)'; g.fillRect(r[0] + 3, r[1] + 3, r[2] - 6, r[3] - 6); }
      T(b.s, r[0] + (r[2] - TW(b.s, true)) / 2, r[1] + 7, b.on ? 'y' : b.c, true);
    });
    if (lv) {
      livesTab(lv.x, lv.y);
      if (lv.card) livesCard(lv.card[0], lv.card[1], lv.card[2], y0 + h - 2 - lv.card[1]);
    }
    g.restore();
    var mapDrag = function (dx, dy) { follow = false; drag = true; dragAt = Date.now(); cam.x -= dx / cam.z; cam.y -= dy / cam.z; };
    // each way to another place: a tap shows its name, and again hides it (over the map's own tap; the map drags from it
    // too). Its band's box, at least EXIT_HIT a side, inside the pane under the fight card
    var bands = [];
    exitAll.forEach(function (n) { hit(n.r[0], n.r[1], n.r[2], n.r[3], function () {}, mapDrag, 'exit name'); });   // under the bands' own
    mk.labels.forEach(function (lb) {
      var L = sx(lb.x0), R = sx(lb.x1), Tp = sy(lb.y0), B = sy(lb.y1), mx = (L + R) / 2, my = (Tp + B) / 2;
      var hw = Math.max(R - L, EXIT_HIT) / 2, hh = Math.max(B - Tp, EXIT_HIT) / 2;
      var hx0 = Math.round(Math.max(x0, mx - hw)), hy0 = Math.round(Math.max(y0 + mapCover, my - hh));
      var hx1 = Math.round(Math.min(x0 + w, mx + hw)), hy1 = Math.round(Math.min(y0 + h, my + hh));
      if (hx1 <= hx0 || hy1 <= hy0) return;
      // at the pane's edge the box grows inward, not cut short (tests/targets.py: a way at the side panel's right edge was 16)
      if (hx1 - hx0 < EXIT_HIT) { if (hx0 === Math.round(x0)) hx1 = Math.round(Math.min(x0 + w, x0 + EXIT_HIT)); else hx0 = Math.round(Math.max(x0, x0 + w - EXIT_HIT)); }
      if (hy1 - hy0 < EXIT_HIT) { if (hy0 === Math.round(y0 + mapCover)) hy1 = Math.round(Math.min(y0 + h, y0 + mapCover + EXIT_HIT)); else hy0 = Math.round(Math.max(y0 + mapCover, y0 + h - EXIT_HIT)); }
      // one under MAP's buttons (their taps win): its box goes out from under them, below or to the left, whichever is the
      // shorter way, until a finger has EXIT_HIT of it (Dual 0.53, tests/targets.py: the Upper Land's east way under Exits)
      var tb = tools && tools.box;
      if (tb && hx1 > tb[0] && hx0 < tb[0] + tb[2] && hy0 < tb[1] + tb[3] && hy1 > tb[1]) {
        var dn = tb[1] + tb[3], needD = Math.max(0, EXIT_HIT - (hy1 - dn)), needL = Math.max(0, EXIT_HIT - (tb[0] - hx0));
        if (dn + EXIT_HIT > y0 + h) needD = 1e9;
        if (tb[0] - EXIT_HIT < x0) needL = 1e9;
        if (needD && needL && Math.min(needD, needL) < 1e9) {
          if (needD <= needL) { hy0 = dn; hy1 = Math.max(hy1, dn + EXIT_HIT); } else { hx1 = tb[0]; hx0 = Math.min(hx0, tb[0] - EXIT_HIT); }
        }
      }
      bands.push({ key: lb.key, s: lb.s, r: [hx0, hy0, hx1 - hx0, hy1 - hy0] });
      hit(hx0, hy0, hx1 - hx0, hy1 - hy0, function () { exitTap(lb.key); }, mapDrag);
      hits[hits.length - 1].band = lb.key;
    });
    if (exitBox) { hit(exitBox[0], exitBox[1], exitBox[2], exitBox[3], function () { exitOpen = null; }, mapDrag); hits[hits.length - 1].tag = 'name'; }
    drawnLog.exits = { open: exitOpen ? exitOpen.key : null, bands: bands, name: exitBox ? { key: exitLb.key, s: exitLb.s, r: exitBox } : null, all: exitAll };
    runBox.bands = bands.map(function (b) { return b.r; }); runBox.lives = lv ? [lv.x, lv.y, lv.w, LIVES_TAB_H] : null;   // the game screen's tour
    if (lv) {                                         // over the map's own tap and drag (hits are searched from the last)
      hit(lv.x, lv.y, lv.w, LIVES_TAB_H, function () { livesOpen = !livesOpen; }, null, 'lives tab');
      if (lv.card) hit(lv.card[0], lv.card[1], lv.card[2], lv.card[3], function () { livesOpen = false; }, null, 'lives card');
    }
    // MAP's buttons over everything on it; no drag from them
    if (tools) tools.btns.forEach(function (b) { hit(b.r[0], b.r[1], b.r[2], b.r[3], b.fn, null, 'map ' + b.s); });
    drawnLog.tools = tools ? { fold: tools.fold, open: toolsOpen, box: tools.box, btns: tools.btns.map(function (b) { return { s: b.s, r: b.r, on: b.on }; }), side: cam.side } : null;
    runBox.tools = tools ? tools.box : null;
    hits.unshift({ x: x0, y: y0, w: w, h: h, fn: zoomNext, drag: mapDrag, tag: 'zoom' });
  }
  function exitTap(key) { exitOpen = exitOpen && exitOpen.map === S.map && exitOpen.key === key ? null : { map: S.map, key: key }; }

  // ------------------------------------------------------------------ the fight card
  /** Only while a fight is on (the playbook: an event gets a pop-up, not a tab): a boss's name and HP bar, big; the other
   *  monsters near the screen as thin bars. It leaves 2 s after the last monster. */
  /** A monster's picture (sprite.js, its pieces with the tiles from video memory: the Dual only), the video memory read
   *  at most every 150 ms while the card shows. */
  function foePic(k) {
    if (!sprites || !DUAL || !N || !N.vram) return null;
    if (Date.now() - sprVramAt > 150) { var v = SOM.b64(N.vram(0xC000, 0x4000) || ''); sprVram = v.length === 0x4000 ? v : null; sprVramAt = Date.now(); }
    return sprVram ? sprites.actor(RAM, k, sprVram) : null;
  }
  /** MISS at x, y (a fight card's row, the boss's card, over a monster on MAP), in light blue: the game has no MISS of its
   *  own to match. Logged for the tests (__som.drawn().miss). */
  function missLabel(k, sp, where, x, y) {
    T('MISS', x, y, 'b', true);
    drawnLog.miss.push({ k: k, sp: sp, where: where, r: [x, y, TW('MISS', true), 12] });
  }
  /** A kind's still picture (noteMet: a canvas, or an image kept from an earlier run), or null: the card's pictures (0.11). */
  function foeStill(sp) { return DUAL ? pics[sp] || null : null; }
  function drawPic(im, x, y, w, h) {
    if (!im) return;
    g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip();
    g.drawImage(im, x + Math.round((w - im.width) / 2), y + Math.round((h - im.height) / 2));
    g.restore();
  }
  /** The fight card's rows: in the Dual each monster with its picture (26 px a row), else the name and a thin bar. */
  function fightRowH() { return DUAL && sprites ? 26 : 16; }
  /** The card's shape in maxH (its window's height at most): a boss's 40; else up to three rows, with pictures where they fit,
   *  else without, else fewer rows (the most hurt first). Null when there's no fight or no room. */
  function fightLayout(maxH) {
    if (!fightOnPage() || !fight.list.length || Date.now() > fight.until) return null;
    if (maxH == null) maxH = 1e9;
    if (fight.boss) return maxH >= 40 ? { boss: true, n: 1, h: 40 } : null;
    function hh(rh, n) { return (rh > 16 ? 12 : 16) + n * rh; }
    for (var n = Math.min(3, fight.list.length); n >= 1; n--) {
      if (hh(fightRowH(), n) <= maxH) return { n: n, rh: fightRowH(), h: hh(fightRowH(), n) };
      if (hh(16, n) <= maxH) return { n: n, rh: 16, h: hh(16, n) };
    }
    return null;
  }
  function fightHeight(maxH) { var l = fightLayout(maxH); return l ? l.h + 4 : 0; }
  /* Rows of names and HP: 8 down from the window's top (0.6: at 6 the frame crossed them), each name cut to leave its HP room. */
  function fightCard(x0, y0, w, maxH) {
    var L = fightLayout(maxH);
    if (!L) return 0;
    drawnLog.fightAt = Date.now();             // tests (Dual 0.43, ENEMY HP): when the fight card was last drawn
    var y = y0 + 2, x = x0 + 4, cw = w - 8;
    if (L.boss) {
      var b = fight.boss, f = b.max ? b.hp / b.max : 0, bim = foeStill(b.sp), bo = bim ? 40 : 0;
      drawnLog.foes = [{ sp: b.sp, r: bim ? [x + 5, y + 4, 32, 32] : null }];
      kit.box(g, x, y, cw, 40, (SOM.themeFill && SOM.themeFill('boss')) || 'rgba(96,16,24,0.97)');   // see-through (kit.js THEMES: 0.24 / 0.31)
      if (bim) drawPic(bim, x + 5, y + 4, 32, 32);
      var t = b.hp + '/' + b.max, tw = TW(t, true);
      var bk = fight.list.filter(function (m) { return m.boss && m.sp === b.sp; })[0], bmw = bk && missAge(bk.k, b.sp) >= 0 ? TW('MISS', true) + 6 : 0;
      T(fit(b.name, cw - 9 - tw - 8 - (9 + bo) - bmw), x + 9 + bo, y + 8, 'w', true);
      T(t, x + cw - 9 - tw, y + 8, f < 0.25 ? 'r' : 'l', true);
      if (bmw) missLabel(bk.k, b.sp, 'boss', x + cw - 9 - tw - bmw, y + 8);
      kit.bar(g, x + 9 + bo, y + 23, cw - 18 - bo, 9, f, hpColor(f), b.trail / (b.max || 1));
      return 44;
    }
    var shown = fight.list.slice().sort(function (a, b) { return a.hp / a.max - b.hp / b.max; }).slice(0, L.n);
    var rh = L.rh, h = L.h;
    kit.box(g, x, y, cw, h, (SOM.themeFill && SOM.themeFill('foe')) || 'rgba(36,36,42,0.97)');   // see-through (kit.js THEMES: 0.24 / 0.31)
    drawnLog.foes = [];
    shown.forEach(function (m, i) {
      var ry = y + 6 + i * rh, f = m.hp / m.max, im = rh > 16 ? foeStill(m.sp) : null, ox = rh > 16 ? 34 : 0;
      drawnLog.foes.push({ sp: m.sp, r: im ? [x + 6, ry - 1, 32, 26] : null });
      if (im) drawPic(im, x + 6, ry - 1, 32, 26);
      var ty = ry + (rh > 16 ? 3 : 2);
      var t = String(m.hp), tw = TW(t, true), mw = missAge(m.k, m.sp) >= 0 ? TW('MISS', true) + 6 : 0;
      T(fit(m.name, cw - 9 - tw - 8 - (9 + ox) - mw), x + 9 + ox, ty, 'w', true);
      T(t, x + cw - 9 - tw, ty, f < 0.25 ? 'r' : 'l', true);
      if (mw) missLabel(m.k, m.sp, 'card', x + cw - 9 - tw - mw, ty);    // before the HP, the name cut for it if need be
      kit.bar(g, x + 9 + ox, ty + 12, cw - 18 - ox, 3, f, hpColor(f));
    });
    return h + 4;
  }

  // ------------------------------------------------------------------ selection card (a tapped character)
  /* Since 0.21 / Link 0.17 it leads with the hero's AI (aiOf): what the setting does in words beside the game's grid, drawn
   * bigger, then how to reach the game's ACT. screen to change it (the game's own buttons: X the top one, Y the left).
   * Then the weapons and the magic where the pane has room for them; SKILL shows them all. */
  /* The Dual's card (0.21): the game's ACT. grid, big, its four words around it where the game puts them, the hero's cell
   * gold; a tap on a cell sets it. Over it the hero's name, under it the setting in words (and for the hero you play, or
   * another player plays, that it waits). A tap anywhere else closes it. */
  function aiCard(c, x0, y0, w, h) {
    var nm = c.name || ['Boy', 'Girl', 'Sprite'][c.k], ai = aiOf(c.k), bx = x0 + 4, bw = w - 8;
    var LW = TW('ATTACK', true), RW = TW('GUARD', true), AW = TW('APPROACH', true), title = nm + '\'s AI', tw = TW(title, true);
    var note = c.player > 1 ? 'Player ' + c.player + ' plays ' + nm + ' now.' : c.k === S.leader ? 'For when someone else leads.' : '';
    var words = ai ? wrap(AI_COL[ai.col] + ', ' + AI_ROW[ai.row] + '.', bw - 18, true) : ['Waiting for the game'];
    var out = words.map(function (t) { return [t, 'w']; });
    if (note) out.push([note, 'g']);
    // the grid's side: what the pane leaves under the title row, the words and KEEP AWAY, and between ATTACK and GUARD
    function sideFor(extra) {
      var fixedH = 7 + 12 + extra + 2 + 2 + 12 + 4 + 13 * out.length + 6;
      return { fixedH: fixedH, cs: Math.max(6, Math.min(28, Math.floor((Math.min(h - 8 - fixedH, bw - 18 - LW - RW - 12) - 5) / 4))) };
    }
    var s = sideFor(0), G = 4 * s.cs + 5, gx = bx + Math.round((bw - G) / 2), ax = gx + Math.round((G - AW) / 2);
    var ownRow = bx + 9 + tw + 16 > ax;                   // the title doesn't fit well left of APPROACH: a row of its own
    if (ownRow) { s = sideFor(13); G = 4 * s.cs + 5; gx = bx + Math.round((bw - G) / 2); ax = gx + Math.round((G - AW) / 2); }
    var cs = s.cs, ch = s.fixedH + G, y = y0 + h - ch - 4, ty = y + 7, ay = ty + (ownRow ? 13 : 0), gy = ay + 12 + 2;
    g.fillStyle = '#0c0c14'; g.fillRect(bx + 3, y + 3, bw - 6, ch - 6);   // the window's own see-through colours over dark, not
    kit.box(g, bx, y, bw, ch);                                              // over the columns: the grid reads on its own
    hit(x0, y0, w, h, function () { sel = null; }, null, 'ai card');   // off the grid: closes the card (the cells' hits come after: first)
    T(fit(title, ownRow ? bw - 18 : ax - bx - 17), bx + 9, ty, 'y', true);
    T('APPROACH', ax, ay, 'w', true);
    T('KEEP AWAY', gx + Math.round((G - TW('KEEP AWAY', true)) / 2), gy + G + 2, 'w', true);
    T('ATTACK', gx - 6 - LW, gy + Math.round(G / 2) - 6, 'w', true);
    T('GUARD', gx + G + 6, gy + Math.round(G / 2) - 6, 'w', true);
    kit.bar(g, gx, gy, G, G, 0, '#000');
    var cells = [];
    for (var r = 0; r < 4; r++) for (var q = 0; q < 4; q++) {
      var cell = r * 4 + q, cx = gx + 1 + q * (cs + 1), cy = gy + 1 + r * (cs + 1);
      g.fillStyle = ai && cell === ai.cell ? kit.css.y : (r + q) & 1 ? '#5a5a6e' : '#46465a';   // the game's checks, in greys
      g.fillRect(cx, cy, cs, cs);
      cells.push([cx, cy, cs, cs, cell]);
      if (ai) hit(cx, cy, cs + 1, cs + 1, (function (k, v) { return function () { aiSetTap(k, v); }; })(c.k, cell), null, 'ai cell ' + cell);
    }
    var wy = gy + G + 2 + 12 + 4;
    out.forEach(function (l, i) { T(l[0], bx + 9, wy + i * 13, l[1], true); });
    drawnLog.aiCard = { k: c.k, lines: [title, 'APPROACH', 'ATTACK', 'GUARD', 'KEEP AWAY'].concat(out.map(function (l) { return l[0]; })),
      grid: ai ? [gx, gy, G, G, ai.cell] : null, cells: cells, set: true };
  }
  /* The hero's stats (Link 0.22 / Dual 0.29), on a card that a tap on a hero's column opens:
   * what the game's STAT. screen shows, from the hero's record as the game keeps
   * it (RAM-MAP.md, "The status screen"): the five stats beside Attack, Hit %, Defense, Evade %, Magic Def, two columns
   * where they fit (one where not), then the experience and what the next level still needs (the ROM's table). Until 0.28,
   * where the pane was short, the experience went first, then the lowest rows. Over a dark fill, so it reads on its own; a
   * tap closes it. */
  /* Link 0.29 / Dual 0.40, for the AYN Thor's lower screen (257 wide), which cut the card off: the stats in two
   * columns wherever the stats fit so, the experience then a row each where its pair doesn't fit beside (until 0.28 the
   * card went to one column for "Next level 123,456" alone, and on the Thor's 170-high pane lost both experience rows and
   * Magic Def); nothing is cut now: where the card is still taller than the pane it fills it and scrolls (scrollBox). */
  var STAT_NAMES = ['Strength', 'Agility', 'Constitution', 'Intelligence', 'Wisdom', 'Attack', 'Hit %', 'Defense', 'Evade %', 'Magic Def'];
  function statsCard(c, x0, y0, w, h) {
    var nm = c.name || ['Boy', 'Girl', 'Sprite'][c.k], bx = x0 + 4, bw = w - 8, inner = bw - 18, gap = 12;
    var next = rom && c.lv < 99 ? rom.expFor(c.lv + 1) : null;
    var stats = STAT_NAMES.map(function (s, i) { return [s, String(c.stats[i])]; });
    var foot = [['Exp.', fmt(c.exp)]];
    if (next != null) foot.push(['Next level', fmt(Math.max(0, next - c.exp))]);
    function wid(p) { return TW(p[0], true) + 8 + TW(p[1], true); }
    function fits(l) { return 2 * Math.max.apply(null, l.map(wid)) + gap <= inner; }
    var two = fits(stats), footTwo = two && fits(foot);
    // the rows: a row is [left pair, right pair or null]
    var rows = two ? [0, 1, 2, 3, 4].map(function (i) { return [stats[i], stats[i + 5]]; }) : stats.map(function (p) { return [p, null]; });
    rows = rows.concat(footTwo ? [[foot[0], foot[1] || null]] : foot.map(function (p) { return [p, null]; }));
    var ch = 14 + 13 * (1 + rows.length), colW = two ? Math.floor((inner - gap) / 2) : inner, lines = [];
    var tall = ch + 8 > h, y = tall ? y0 + 4 : y0 + h - ch - 4;
    function draw() {
      g.fillStyle = '#0c0c14'; g.fillRect(bx + 3, y + 3, bw - 6, ch - 6);
      kit.box(g, bx, y, bw, ch);
      var lvs = 'Level ' + c.lv, lw = TW(lvs, true), tn = fit(nm, inner - lw - 8);
      T(tn, bx + 9, y + 7, 'y', true);
      T(lvs, bx + 9 + inner - lw, y + 7, 'l', true);
      lines.push(tn, lvs);
      function pair(p, x, ty, cw) {
        var vw = TW(p[1], true), lab = fit(p[0], cw - vw - 8);
        T(lab, x, ty, 'l', true);
        T(p[1], x + cw - vw, ty, 'w', true);
        lines.push(lab, p[1]);
      }
      rows.forEach(function (r, i) {
        var ty = y + 7 + 13 * (i + 1);
        pair(r[0], bx + 9, ty, r[1] ? colW : inner);         // a row alone takes the card's width
        if (r[1]) pair(r[1], bx + 9 + colW + gap, ty, colW);
      });
    }
    var s = tall ? scrollBox('stats', x0, y0, w, h, w, ch + 8, draw) : (draw(), { ox: 0, oy: 0, drag: null });
    drawnLog.statsCard = { k: c.k, lines: lines, two: two, footTwo: footTwo, rows: rows.length, box: [bx - s.ox, y - s.oy, bw, ch],
      view: [x0, y0, w, h], at: [s.ox, s.oy], scroll: !!s.drag,
      values: { stats: c.stats.slice(), exp: c.exp, next: next != null ? next - c.exp : null } };
    hit(x0, y0, w, h, function () { sel = null; }, s.drag, 'stats card');   // a tap closes it, a drag scrolls it
  }
  /** TAP TO CAST's first card (sel.kind 'cast'): "LINA's MAGIC" and the MP, her seven spirits as buttons, always in the
   *  same places (each its name's width, in rows filling the card; the ones not found yet grey and doing nothing; the
   *  chosen one lit, kept per hero), then the chosen spirit's spells (Mana Magic left out),
   *  each with its MP cost: grey with the cost red where the MP is short. Bottom-anchored over a dark fill as the stats
   *  card; a tap off the buttons closes it. */
  function castCard(c, x0, y0, w, h) {
    var info = castInfo(), list = castSpirits(c.k), nm = c.name || ['Boy', 'Girl', 'Sprite'][c.k];
    var bx = x0 + 4, bw = w - 8, lx = bx + 6, lw = bw - 12, GAP = 3;
    var s = castSpirit[c.k]; if (list.indexOf(s) < 0) s = castSpirit[c.k] = list[0];
    // all seven in their places, the ones not found yet grey: in the fewest rows that hold them, split so the rows are as
    // even as can be (the widest as narrow, then the narrowest as wide, as it can be): no spirit alone on a row stretched
    // across the card, as Shade was on the side panel
    var items = castSpirits(c.k, true).map(function (sp) { return { s: sp, need: TW(SPIRITS[sp], true) + 18, has: list.indexOf(sp) >= 0 }; });
    var n = items.length, best = null;
    var rowW = function (i, j) { var t = GAP * (j - i - 1); for (var q = i; q < j; q++) t += items[q].need; return t; };
    var split = function (start, left, cuts) {
      if (left === 1) {
        var cs = cuts.concat([n]), mx = 0, mn = Infinity, prev = 0;
        for (var q = 0; q < cs.length; q++) { var rw = rowW(prev, cs[q]); if (rw > lw) return; mx = Math.max(mx, rw); mn = Math.min(mn, rw); prev = cs[q]; }
        if (!best || mx < best.mx || (mx === best.mx && mn > best.mn)) best = { mx: mx, mn: mn, cuts: cs };
        return;
      }
      for (var cut = start + 1; cut <= n - left + 1; cut++) split(cut, left - 1, cuts.concat([cut]));
    };
    for (var R = 1; R <= n && !best; R++) split(0, R, []);
    var rows = [], from = 0;
    (best ? best.cuts : items.map(function (it, q) { return q + 1; })).forEach(function (cut) { rows.push(items.slice(from, cut)); from = cut; });
    var places = [0, 1, 2].filter(function (i) { return !(info.hide && info.hide[spellIndex(c.k, s, i)]); });   // on the ring
    var nb = rows.length + places.length, BH = Math.max(20, Math.min(24, Math.floor((h - 8 - 22 - 4 - 6 - GAP * nb) / nb)));
    var ch = 22 + nb * (BH + GAP) + 4 + 6, y = Math.max(y0 + 2, y0 + h - ch - 4);
    g.fillStyle = '#0c0c14'; g.fillRect(bx + 3, y + 3, bw - 6, ch - 6);
    kit.box(g, bx, y, bw, ch);
    hit(x0, y0, w, h, function () { sel = null; }, null, 'cast card');      // off the buttons: closes it (theirs come after)
    var title = nm + '\'s MAGIC', mp = 'MP ' + c.mp + '/' + c.mpMax, mw = TW(mp, true), tt = fit(title, bw - 18 - mw - 8);
    T(tt, bx + 9, y + 7, 'y', true);
    T(mp, bx + bw - 9 - mw, y + 7, c.mp === 0 ? 'r' : 'b', true);
    var by = y + 22, log = { kind: 'cast', k: c.k, s: s, box: [bx, y, bw, ch], lines: [tt, mp], spirits: [], spells: [] };
    rows.forEach(function (r) {
      var tot = r.reduce(function (a, b) { return a + b.need; }, 0) + GAP * (r.length - 1), extra = lw - tot, x = lx;
      r.forEach(function (b, j) {
        var w2 = b.need + Math.floor(extra / r.length) + (j < extra % r.length ? 1 : 0);
        if (b.has) {
          button(SPIRITS[b.s], x, by, w2, BH, function () { castSpirit[c.k] = b.s; }, b.s === s);
          hits[hits.length - 1].label = 'spirit ' + SPIRITS[b.s];
        } else {                                           // not found yet: grey, and a tap does nothing (the card stays)
          kit.box(g, x, by, w2, BH);
          g.fillStyle = 'rgba(0,0,0,0.35)'; g.fillRect(x + 3, by + 3, w2 - 6, BH - 6);
          T(SPIRITS[b.s], x + (w2 - TW(SPIRITS[b.s], true)) / 2, by + (BH - 12) / 2 + 1, 'g', true);
          hit(x, by, w2, BH, function () {}, null, 'spirit ' + SPIRITS[b.s] + ' none');
        }
        log.spirits.push([SPIRITS[b.s], x, by, w2, BH, b.s === s, b.has]);
        x += w2 + GAP;
      });
      by += BH + GAP;
    });
    by += 4;
    places.forEach(function (i) {
      var ix = spellIndex(c.k, s, i), name = SPELLS && SPELLS[ix] ? SPELLS[ix] : 'Spell ' + (i + 1), cost = info.cost ? info.cost[ix] : null;
      var ok = cost != null && c.mp >= cost, cs = (cost != null ? cost : '?') + ' MP', cw = TW(cs, true);
      kit.box(g, lx, by, lw, BH);
      var ty = by + Math.round((BH - 12) / 2) + 1, nt = fit(name, lw - 18 - cw - 8);
      T(nt, lx + 9, ty, ok ? 'w' : 'g', true);
      T(cs, lx + lw - 9 - cw, ty, ok ? 'b' : 'r', true);
      hit(lx, by, lw, BH, ok ? function () { sel = { kind: 'castTarget', k: c.k, s: s, i: i, ix: ix }; } : function () {}, null, 'spell ' + i + (ok ? '' : ' short'));
      log.spells.push([nt, cs, lx, by, lw, BH, ok]);
      by += BH + GAP;
    });
    drawnLog.cast = log;
  }
  /** TAP TO CAST's second card (sel.kind 'castTarget'): the spell and its cost, then who it can go to as the game's own
   *  target list has them: the party with their HP, or the monsters near with theirs (the last reading's, `fight.now`;
   *  not the fight card's kept list, which can hold a monster gone since: Link 0.27 / Dual 0.36), and ALL where
   *  the game offers it (two columns where one doesn't fit); BACK to the spells. A tap hands the cast to the host. */
  function castTargetCard(c, x0, y0, w, h) {
    var info = castInfo(), ix = sel.ix, kind = (info.tgt && info.tgt[ix]) || 'm', foes = kind === 'm' || kind === 'M';
    var all = kind === 'm' || kind === 'h', s = sel.s, i = sel.i, fallen = !!(info.down && info.down[ix]);
    var name = SPELLS && SPELLS[ix] ? SPELLS[ix] : 'Spell ' + (i + 1), cost = info.cost ? info.cost[ix] : null;
    // the MP gone below the cost with the targets open (a hit, another cast): back to the spells, where it shows short
    // (castmatrix.py, Dec 4: a tap here still sent the cast, and the host pressed the ring for nothing)
    if (cost != null && c.mp < cost) { sel = { kind: 'cast', k: c.k }; castCard(c, x0, y0, w, h); return; }
    var opts = [];
    if (foes) fight.now.forEach(function (m) { if (m.hp > 0) opts.push({ t: m.name, v: String(m.hp), f: m.max ? m.hp / m.max : 0, rec: 0xE000 + m.k * 0x200 }); });
    else S.chars.forEach(function (o) { if (o.joined && (!fallen || o.hp === 0)) opts.push({ t: o.name || ['Boy', 'Girl', 'Sprite'][o.k], v: o.hp + '/' + o.hpMax, f: o.hpMax ? o.hp / o.hpMax : 0, rec: 0xE000 + o.k * 0x200 }); });
    if (all && opts.length > 1) opts.push({ t: foes ? 'ALL THE MONSTERS' : 'THE WHOLE PARTY', v: '', rec: -1, all: true });
    var bx = x0 + 4, bw = w - 8, lx = bx + 6, lw = bw - 12, GAP = 3, BH = 24;
    var maxRows = Math.max(1, Math.floor((h - 8 - 22 - 4 - 6 - (BH + GAP)) / (BH + GAP)));
    var cols = opts.length > maxRows && lw >= 220 ? 2 : 1, nr = Math.min(maxRows, Math.ceil(opts.length / cols)) || 1;
    var ch = 22 + nr * (BH + GAP) + 4 + (BH + GAP) + 6, y = Math.max(y0 + 2, y0 + h - ch - 4), cwid = cols === 2 ? Math.floor((lw - GAP) / 2) : lw;
    g.fillStyle = '#0c0c14'; g.fillRect(bx + 3, y + 3, bw - 6, ch - 6);
    kit.box(g, bx, y, bw, ch);
    hit(x0, y0, w, h, function () { sel = null; }, null, 'cast target card');
    var cs = (cost != null ? cost : '?') + ' MP', cw = TW(cs, true), tt = fit(name + ' on:', bw - 18 - cw - 8);
    T(tt, bx + 9, y + 7, 'y', true);
    T(cs, bx + bw - 9 - cw, y + 7, 'b', true);
    var log = { kind: 'castTarget', k: c.k, ix: ix, box: [bx, y, bw, ch], lines: [tt, cs], opts: [] }, by = y + 22;
    if (!opts.length) T(foes ? 'No monsters near.' : fallen ? 'No one is down.' : 'No one to cast it on.', lx + 3, by + 6, 'g', true);
    opts.slice(0, nr * cols).forEach(function (o, j) {
      var col = j % cols, row = Math.floor(j / cols), x = lx + col * (cwid + GAP), yy = by + row * (BH + GAP);   // row by row
      kit.box(g, x, yy, cwid, BH);
      var ty = yy + Math.round((BH - 12) / 2) + 1, vw = o.v ? TW(o.v, true) : 0, nt = fit(o.t, cwid - 18 - (vw ? vw + 8 : 0));
      T(nt, x + 9, ty, o.all ? 'y' : 'w', true);
      if (vw) T(o.v, x + cwid - 9 - vw, ty, o.f <= 0.25 ? 'r' : 'l', true);
      hit(x, yy, cwid, BH, function () {                                 // the MP read again at the tap itself
        var cc = S.chars && S.chars[c.k];
        if (cost != null && cc && cc.mp < cost) { sel = { kind: 'cast', k: c.k }; return; }
        castGo(c.k, s, i, o.rec);
      }, null, 'target ' + (o.all ? 'all' : o.t));
      log.opts.push([nt, o.v, x, yy, cwid, BH, o.rec]);
    });
    var bky = by + nr * (BH + GAP) + 4, bkw = TW('BACK', true) + 36;
    button('BACK', lx, bky, bkw, BH, function () { sel = { kind: 'cast', k: c.k }; });
    log.back = [lx, bky, bkw, BH];
    drawnLog.cast = log;
  }
  /* sel: { kind: 'char', k } the stats (a tap on the column), { kind: 'ai', k } the AI card (a tap on its grid; Link 0.22 /
   * Dual 0.29: before, the column's tap opened the AI card). */
  function selCard(x0, y0, w, h) {
    if (sel && (sel.kind === 'cast' || sel.kind === 'castTarget')) {      // TAP TO CAST (proposed)
      var cc = S.chars[sel.k];
      if (!canCast(cc) || !cc.hp) { sel = null; return; }
      if (sel.kind === 'cast') castCard(cc, x0, y0, w, h); else castTargetCard(cc, x0, y0, w, h);
      return;
    }
    if (!sel || (sel.kind !== 'char' && sel.kind !== 'ai')) return;
    var c = S.chars[sel.k]; if (!c) { sel = null; return; }
    if (sel.kind === 'char') { statsCard(c, x0, y0, w, h); return; }
    if (AI_SET) { aiCard(c, x0, y0, w, h); return; }
    var nm = c.name || ['Boy', 'Girl', 'Sprite'][c.k], ai = aiOf(c.k), GC = 5, GN = 4 * GC + 5, tw0 = w - 34, parts = [];
    // each part wrapped; where they don't all fit, the lowest keep goes first (the note on who plays, then the how-to).
    // Link 0.23 / Dual 0.30 (the cleanup pass): an AI card, as the Dual's is, titled "LINA's AI"; the weapons and the magic,
    // which SKILL has in full, are no longer at its foot (the QC pass's 12: a wall of text, "Axe 0 at 0%" included)
    function add(s, col, px, keep, isAi) { parts.push({ out: wrap(s, px, true).map(function (t) { return [t, col]; }), keep: keep, ai: !!isAi }); }
    add(nm + '\'s AI', 'y', tw0, 3);
    if (ai) {
      add(AI_COL[ai.col] + ', ' + AI_ROW[ai.row] + '.', 'w', tw0 - GN - 8, 3, true);
      add(ai.lv ? 'Charges to level ' + ai.lv + ' before a swing.' : 'Swings at a full gauge.', 'w', tw0 - GN - 8, 3);
      if (c.player > 1) add('Player ' + c.player + ' plays ' + nm + ', so the AI waits.', 'g', tw0, 1);
      else if (c.k === S.leader) add('You play ' + nm + ' now. This is for when someone else leads.', 'g', tw0, 1);
      add(c.k === S.leader || c.player > 1
        ? 'To change it: press Y, the left button, for your ring menu. Press Up to reach the ring with EQUIP, then pick ACT.'
        : 'To change it: press X, the top button, for an ally\'s ring menu, and X again for the next ally. Press Up to reach the ring with EQUIP, then pick ACT.', 'b', tw0, 2);
    } else add('Waiting for the game', 'g', tw0, 3);
    var maxN = Math.max(1, Math.floor((h - 8 - 14) / 13));
    function count() { return parts.reduce(function (a, p) { return a + p.out.length; }, 0); }
    while (count() > maxN) {
      var low = null;
      parts.forEach(function (p) { if (p.keep < 3 && (!low || p.keep <= low.keep)) low = p; });
      if (!low) break;
      parts.splice(parts.indexOf(low), 1);
    }
    var out = [], aiAt = -1;
    parts.forEach(function (p) { if (p.ai) aiAt = out.length; out.push.apply(out, p.out); });
    out = out.slice(0, maxN);
    var ch = 14 + out.length * 13, y = y0 + h - ch - 4;
    g.fillStyle = '#0c0c14'; g.fillRect(x0 + 7, y + 3, w - 14, ch - 6);   // over dark, as the stats card (0.23: the fight card's
    kit.box(g, x0 + 4, y, w - 8, ch);                                      // names showed through its blue words)
    out.forEach(function (l, i) { T(l[0], x0 + 13, y + 7 + i * 13, l[1], true); });
    var grid = null;
    if (ai && aiAt >= 0 && aiAt + 2 <= out.length) {          // beside the two AI lines, at the window's right
      grid = [x0 + w - 13 - GN, y + 7 + aiAt * 13, GN, GN, ai.cell];
      aiGrid(ai, grid[0], grid[1], GC);
    }
    drawnLog.aiCard = { k: c.k, lines: out.map(function (l) { return l[0]; }), grid: grid };
    hit(x0, y0, w, h, function () { sel = null; }, null, 'ai card');
  }

  // ------------------------------------------------------------------ STORY HINT (hint.js, hints.js, ways.js)
  /** Xenogears Link's way: the place's name in the header is gold while there's a hint, and a tap opens it. First only where
   *  the story goes on and whether you're there (SHOW THE HINT for more, against spoilers); then what to do, how far, and,
   *  SHOW ON MAP. Once read, the hint opens at its second page; MAP's arrow shows the way while SHOW ON MAP is on. Both
   *  toggle since Link 0.12 / Dual 0.16 (HIDE THE HINT, HIDE FROM MAP). */
  var hintLevel = 0, hintBtns = [], hintRects = [], aimDrawn = null;
  function hintOn() { return !!(pref('hint', true) && S.ok && S.field && S.step); }
  /** MAP's way is a toggle of its own (Link 0.12, Dual 0.16):
   *  pref `hintMap` is the step whose way MAP shows. SHOW ON MAP turns it on and opens MAP, HIDE FROM MAP
   *  turns it off. Before, reading the hint turned it on and nothing turned it off; SHOW ON MAP only opened MAP. Both prefs
   *  hold the step's key, its flag and value (0.67 / Link 0.41): its number moves whenever the table gets a step more. */
  function hintShown() { return hintOn() && pref('hintMap', 0) === S.step.key; }
  var hintRaw = null;                                   // the pop-up's words as last worked out: {key: the step's, level: its page, raw}
  function openHint() { hintLevel = pref('hintSeen', 0) === (S.step && S.step.key) ? 1 : 0; overlay = 'hint'; }

  /* The way on (Dual 0.67 / Link 0.41, the hint audit): hint.js way, from what the leader can really walk to. Until 0.66 the
   * arrow took the fewest doors from map to map, which could send the player to a door on the far side of a wall, and it knew
   * neither the cannons nor Flammie: for 12 of the 44 steps there was no way at all.
   * hintGround reads the map in memory for it (both layers' squares, and how each kind is walked: $7F:B800, $7F:BC00), again
   * every GROUND_MS, once a flag has changed and after every scene (a door opens, a bridge comes up; ground.old, poll): the Dual
   * at once, the Link as buildMap waits. Never while a map loads: what's in memory then is half the last one's. Gives when it was
   * read, 0 while it hasn't been. ahead: read once a map only, so that it's there when it's asked for (poll). Until it is, the
   * hint says "Reading the map." and MAP has no arrow (hintWait); after 3 s the way goes without it, as if all the map were in
   * reach. */
  var GROUND_MS = DUAL ? 4000 : 10000, ground = null, groundAsk = null, regsNow = null, wayMemo = null;
  function hintGround(ahead) {
    if (S.loading) return 0;
    var key = S.map + ':' + u16(0xC0) + 'x' + u16(0xC2), now = Date.now();
    hint.epoch(S.flags);
    var fl = hint.flagsNow, same = !!ground && ground.key === key, mine = same && !ground.old, again = false;
    if (mine && ground.fl === fl && (ahead || now - ground.at < GROUND_MS)) return ground.at;
    var blocks = [[0x1B800, 1024], [0x1BC00, 1024]];
    [[0xC8, 0xC2], [0xCA, 0xC6]].forEach(function (l) {
      var n = (u16(l[1]) >> 4) * 128;
      if (n <= 0x4000) for (var o = 0; o < n; o += 1024) blocks.push([0x10000 + u16(l[0]) + o, Math.min(1024, n - o)]);
    });
    read(blocks);
    if (!DUAL) {
      if (!groundAsk || groundAsk.key !== key || groundAsk.fl !== fl) groundAsk = { key: key, fl: fl, at: now };
      if (now - groundAsk.at < 700 || !blocks.every(function (b) { return have(b[0], b[1]); })) return mine || (same && (ground.keep === true || ground.keep === fl)) ? ground.at : 0;
      again = !!groundAsk.old;      // asked for while the party still walked in: once more behind it
      groundAsk = null;
    }
    ground = { key: key, fl: fl, at: now, old: again, keep: again };
    return now;
  }
  function hintWait() { return !DUAL && !S.flammie && !hintGround() && !!groundAsk && Date.now() - groundAsk.at < 3000; }
  /** What the leader can walk to (hint.js flood), worked out again as they come to another square, twice a second at most. */
  function hintRegs() {
    var at = hintGround(), lead = S.chars[S.leader], now = Date.now();
    if (!at || !lead) return (regsNow = null);
    var lv = u8(0xE00B + S.leader * 0x200), sq = [S.leader, lead.x >> 4, lead.y >> 4, lv & 0x83].join();
    if (regsNow && regsNow.ground === at && (regsNow.sq === sq || now - regsNow.at < 500)) return regsNow.regs;
    regsNow = { ground: at, sq: sq, at: now, regs: hint.flood(S.map, RAM, lead.x, lead.y, lv, fogRoom()) };
    return regsNow.regs;
  }
  /** The way on now, as hint.js way gives it, or null. In flight it starts in the sky. */
  function hintWay() {
    if (!hint || !S.step || !S.chars) return null;
    var regs = S.flammie ? null : hintRegs(), story = u8(0xE3), gl = hint.goal(S.step, S.flags);
    hint.epoch(S.flags);
    var o = { map: S.map, regs: regs, sky: S.flammie, to: gl.to, f: gl.f, flags: S.flags, whip: S.weapon(4),
      drum: S.items.some(function (t) { return t.id === 7; }), back: { map: u16(0xCE08) & 0x1FF, door: u16(0x10E) & 0x3FF } };
    var key = [S.step.key, gl.via, o.map, o.sky, o.whip, o.drum, o.back.map, o.back.door, story & 0xC0].join();
    if (wayMemo && wayMemo.key === key && wayMemo.fl === hint.flagsNow && wayMemo.regs === regs) return wayMemo.way;
    o.spots = rom.landSpots(story);
    if (story & 0x40) o.spots = o.spots.concat({ i: 10, map: 255, fort: true });    // the Mana Fortress: flown into, not landed at
    wayMemo = { key: key, fl: hint.flagsNow, regs: regs, way: hint.way(o) };
    return wayMemo.way;
  }
  /** Whether an actor's record in the page's memory is this place's: read since the last load (the Link: and its answer asked for
   *  since), and at most a second old. */
  function objNow(b) { return isFresh(b + 0x180, 1000) && fresh[(b + 0x180) >> 8] > Math.max(loadAt, lookAt) + (DUAL ? 0 : 700); }
  /** Where a person of the map's list stands now, in map pixels: the actor of their kind nearest the list's square (they walk
   *  about, and a king's scene leaves him seven squares from it), or that square. */
  function personAt(p) {
    var x = p.x * 16 + 8, y = p.y * 16 + 8, best = [x, y], bd = 1e12;
    for (var k = 3; k < 15; k++) {
      var b = 0xE000 + k * 0x200, ax = u16(b + 2), ay = u16(b + 4), d = Math.hypot(ax - x, ay - y);
      if (d < bd && (ax || ay) && u8(b) && u8(b + 0x180) === p.obj && objNow(b)) { bd = d; best = [ax, ay - 8]; }
    }
    return best;
  }
  /** The nearest monster still to be beaten before the way w moves the story on (hint.js guards), or null. */
  function guardUp(w, lead) {
    var best = null, bd = 1e12;
    if (w && w.cell != null) hint.guards(S.map, w.cell).forEach(function (k) {
      var b = 0xE000 + k * 0x200, x = u16(b + 2), y = u16(b + 4), d = Math.hypot(x - lead.x, y - lead.y);
      if (u8(b) && u8(b + 0x180) < 0x80 && u16(b + 0x182) && objNow(b) && d < bd) { bd = d; best = { x: x, y: y - 8, foe: k }; }
    });
    return best;
  }
  /** The trigger cells of the map now, by value: [[x, y] map pixels of each cell's middle], from both layers' maps. */
  var cellsKey = '', cellsBy = {};
  function mapCells() {
    var key = S.map + ':' + (mapArt ? mapArt.at : 0);
    if (key === cellsKey) return cellsBy;
    cellsKey = key; cellsBy = {};
    var tb = hint.tbase(S.map), dead = {};
    ((SOM.DEAD || {})[S.map] || []).forEach(function (p) { dead[p[1] * 128 + p[0]] = 1; });       // on the layer nobody walks on there
    (fogRoom() ? [[0xCA, 0xC4]] : [[0xC8, 0xC0], [0xCA, 0xC4]]).forEach(function (L) {       // the fog has no ways out
      var base = 0x10000 + u16(L[0]), mw = u16(L[1]) >> 4, mh = u16(L[1] + 2) >> 4;
      if (!mw || !mh || mw > 128 || mh > 128) return;
      for (var y = 0; y < mh; y++) for (var x = 0; x < mw; x++) {
        var v = RAM[base + y * 128 + x];
        if (v >= tb && !dead[y * 128 + x]) (cellsBy[v] = cellsBy[v] || []).push([x * 16 + 8, y * 16 + 8]);
      }
    });
    return cellsBy;
  }
  /** Where the arrow points, in map pixels: where the goal is in reach here, the person, square or switch that moves the story
   *  on (or first a monster to be beaten for it); else the nearest way off towards it (a door's squares, a person who takes you, a small room's way out); before either,
   *  the whip post or the rope on the way. The nearest by the steps to walk there. Null with none on foot (Flammie is next).
   *  way: which of them it is, for the tests. */
  function hintAim(lead) {
    var r = S.flammie || hintWait() ? null : hintWay(), q = r && r.reg, best = null, bd = 1e12;
    if (!r) return null;
    var up = r.at && !r.link && !r.press ? guardUp(r.ways[0], lead) : null;
    if (up) return { x: up.x, y: up.y, here: true, doors: 0, way: { foe: up.foe } };
    function at(x, y, steps, w) { var d = q ? steps : Math.hypot(x - lead.x, y - lead.y); if (d < bd) { bd = d; best = [x, y, w]; } }
    function sq(p, w) { at(p[0] * 16 + 8, p[1] * 16 + 8, p[2], w); }
    if (r.link) sq((r.link.off || [r.link.x, r.link.y]).concat(0), { link: r.link });       // off: the way there leaves the map by its edge first
    r.ways.forEach(function (w) {
      if (w.back) { if (q) q.back.forEach(function (p) { sq(p, w); }); }
      else if (w.cell != null) { if (q) (q.cells[w.cell] || []).forEach(function (p) { sq(p, w); }); else (mapCells()[w.cell] || []).forEach(function (p) { at(p[0], p[1], 0, w); }); }
      else if (w.rec != null) { var p = personAt(w); at(p[0], p[1], q ? q.recs[w.rec] : 0, w); }
      else if (w.hit != null) sq([w.x, w.y, q ? q.hits[w.hit] : 0], w);
    });
    return best ? { x: best[0], y: best[1], here: r.at, doors: r.kinds.length, way: best[2] } : null;
  }
  function cap(s) { return s ? s.charAt(0).toUpperCase() + s.slice(1) : s; }
  /** A map's place in a sentence. "Forest" and "Cannon" are several places (maps.js): on foot "the forest" and "a cannon"; where one
   *  is flown to, the cannon's own place ("Cannon-near Matango": Matango), and which forest. (0.67 / Link 0.41) */
  function placeWords(m, landing) {
    var n = mapName(m);
    if (n[0] === 'Forest') return 'the forest' + (landing && n[1] ? ' ' + n[1].replace(/^(\S+) to /, 'between $1 and ').replace(/^to /, 'near ') : '');
    if (n[0] === 'Cannon') return landing && n[1] ? n[1].replace(/^near /, '') : 'a cannon';
    return n[0];
  }
  /** A cannon's flight is called what its man calls it, where the map it comes down on has another name: he offers the Ice
   *  Country, and the party lands in Todo Village. */
  var FLOWN = { 19: 'Water Palace', 228: 'Ice Country' };
  /** The way on, for the hint's second page: the next place it enters and how many doors to it ("Next: Gaia's Navel, 3 doors
   *  away."); 0.9: "17 doors from here" told the player little, a door being every room on the way. By cannon or on Flammie
   *  where it goes so (0.67 / Link 0.41); where it stays in this place, the doors to its end. */
  function wayOn(r) {
    var here = mapName(S.map)[0], n = r.kinds.length;
    if (S.flammie) return 'Next landing: ' + placeWords(r.maps[0], true) + '.';
    for (var i = 0; i < n; i++) {
      var by = r.kinds[i], p = placeWords(r.maps[i + 1], by === 'fly' || by === 'cannon');
      if (by === 'cannon') return 'Next: ' + (FLOWN[r.maps[i + 1]] || p) + ', by cannon.';
      if (by === 'fly') return i ? 'Next: outside, then ' + p + ' on Flammie.' : 'Next: ' + p + ', on Flammie.';
      if (p && mapName(r.maps[i + 1])[0] !== here) return 'Next: ' + p + ', ' + (i ? i + 1 + ' doors' : '1 door') + ' away.';
    }
    return 'You are ' + (n === 1 ? '1 door' : n + ' doors') + ' away.';
  }
  /** What MAP's mark is, after that: the way to walk, or, where it has to be opened first (hint.js press) or goes over a gap by
   *  the whip or a spring, how to. (What the whip takes hold of is a post, a rock or a gem, by the place; a spring is yellow, and smiles.) */
  function wayMark(r) {
    var w = (r.press && r.ways[0]) || {};
    if (r.link && r.link.whip) return 'With the whip in hand, stand on the spot MAP marks and strike across the gap.';
    if (r.link && r.link.spring) return 'Walk ' + ['', 'up', 'right', 'left'][r.link.spring] + ' into the yellow spring MAP marks.';
    if (r.link && r.link.lift) return 'Step on the spot MAP marks to ride down.';
    if (r.link && r.link.off) return 'Walk on over the edge at the spot MAP marks.';
    if (w.hit != null) return 'Strike the spot MAP marks to open the way.';
    if (w.cell != null) return 'Step on the spot MAP marks to open the way.';
    if (w.obj === 0x55) {
      var q = hint.orbAsks(S.map, w.rec);
      return 'Cast ' + (!q ? 'magic' : q.spell >= 0 && SPELLS ? SPELLS[q.spell] : q.spirit + '\'s magic') + ' on the orb MAP marks to open the way.';
    }
    return w.obj >= 0x57 && w.obj < 0x80 ? 'Beat the monster MAP marks to open the way.' : 'MAP shows the way.';
  }
  function drawHint() {
    if (!hintOn()) { overlay = null; return; }
    var st = S.step, wait = hintWait(), r = wait ? null : hintWay(), here = !!r && r.at;
    // the right place by the maps' names (maps.js: "Potos-inn" and "Potos-elder's house" are both Potos), or as the first page
    // names it; "Forest" and "Cannon" are several places
    var pl = S.flammie ? '' : mapName(S.map)[0];
    var area = !here && !!pl && pl !== 'Forest' && pl !== 'Cannon' && (st.at.indexOf(pl) >= 0 ||
      st.to.concat(hint.goal(st, S.flags).to).some(function (m) { return mapName(m)[0] === pl; }));
    g.fillStyle = 'rgba(0,0,0,0.7)'; g.fillRect(0, 0, W, H);
    hit(0, 0, W, H, function () { overlay = null; }, null, 'hint backdrop');
    var w = Math.min(W - 16, 300), x = (W - w) / 2 | 0, lines = [];
    lines.push(['STORY HINT', 'y']);
    var raw = [];                                     // every line wrapped to the window (0.6: a long place ran past it)
    // (0.67 / Link 0.41) a door until its load is over: the words from before it, as MAP keeps its picture
    if (doorDrawn === 'held' && hintRaw && hintRaw.key === st.key && hintRaw.level === hintLevel) raw = hintRaw.raw;
    else if (!hintLevel) {
      // (0.67 / Link 0.41: was THE STORY GOES ON IN, which "The cannon near Potos." didn't follow)
      raw.push(['WHERE THE STORY GOES ON', 'b']);
      raw.push([cap(st.at) + '.', 'w']);
      // 0.23: "Not where you are now." and "You are in this area." said less than these
      raw.push([here ? 'You are here.' : area ? 'You are in the right area.' : 'You are not there yet.', here || area ? 'n' : 'o']);
    } else {
      raw.push([st.line, 'w']);
      var marks = !!r && mapOk() && hintShown();
      if (here) raw.push(['You are here.' + (marks && (r.press || r.link) ? ' ' + wayMark(r) : ''), 'n']);
      else if (r && r.guess) raw.push(['The way on isn\'t clear from here.' + (marks ? ' MAP shows the likely way.' : ''), 'g']);
      else if (r) raw.push([wayOn(r) + (marks && (r.link || r.ways.length || (S.flammie && r.spot)) ? ' ' + wayMark(r) : ''), 'n']);
      else raw.push([wait ? 'Reading the map.' : 'You can\'t walk there from here.', 'g']);
    }
    hintRaw = { key: st.key, level: hintLevel, raw: raw };
    // Both toggle (Link 0.12, Dual 0.16), for a player who would rather know no more than where the story goes on:
    // HIDE THE HINT goes back to the first page, which the hint then opens at, and
    // takes the way off MAP too (it would give the place away). SHOW ON MAP / HIDE FROM MAP: see hintShown.
    var btns = hintLevel
      ? [['HIDE THE HINT', function () { hintLevel = 0; setPref('hintSeen', 0); setPref('hintMap', 0); }]].concat(mapOk() ? [hintShown()
        ? ['HIDE FROM MAP', function () { setPref('hintMap', 0); overlay = null; }]
        : ['SHOW ON MAP', function () { setPref('hintMap', st.key); overlay = null; tab = 'map'; setPref('tab', tab); follow = true; drag = null; }]] : [])
      : [['SHOW THE HINT', function () { hintLevel = 1; setPref('hintSeen', st.key); }]];
    btns.push(['OK', function () { overlay = null; }]);
    // one row where every label fits its share with the frame clear (16), else the toggles in a row and OK under them (the
    // second page's three on the Duo's lower screen)
    var bh = 24, one = Math.floor((w - 14 - (btns.length - 1) * 4) / btns.length);
    var rows = btns.every(function (b) { return TW(b[0], true) + 16 <= one; }) ? 1 : 2;
    lines = lines.concat(lines13(raw, w - 20, Math.floor((H - 8 - 46 - (rows - 1) * (bh + 4)) / 13) - 1));
    var h = 12 + lines.length * 13 + 6 + rows * (bh + 4), y = Math.max(4, (H - h) / 2 | 0);
    kit.box(g, x, y, w, h);
    hit(x, y, w, h, function () {}, null, 'hint window');
    lines.forEach(function (l, i) { T(l[0], x + 10, y + 7 + i * 13, l[1], true); });
    drawnLog.hint = lines.map(function (l) { return l[0]; });
    hintBtns = []; hintRects = [];
    var put = function (b, bx, by, bw, lit) { button(b[0], bx, by, bw, bh, b[1], lit); hintBtns.push(b[0]); hintRects.push([bx, by, bw, bh]); };
    if (rows === 1) btns.forEach(function (b, i) { put(b, x + 7 + i * (one + 4), y + h - bh - 5, one, i === btns.length - 1); });
    else {
      var top = btns.slice(0, -1), tw = Math.floor((w - 14 - (top.length - 1) * 4) / top.length);
      top.forEach(function (b, i) { put(b, x + 7 + i * (tw + 4), y + h - 2 * bh - 9, tw, false); });
      put(btns[btns.length - 1], x + 7, y + h - bh - 5, w - 14, true);
    }
  }

  // ------------------------------------------------------------------ settings
  function drawSettings() {
    kit.backdrop(g, 0, 0, W, H);
    var w = Math.min(W - 16, 280), x = (W - w) / 2 | 0, y = 6;
    // TOUR (Link 0.24 / Dual 0.31): the game screen's tour again, beside the title and clear of the gear (the title's
    // window reached under the gear before)
    var tw = TW('TOUR', true) + 16, tx = Math.min(x + w, W - GEAR_W - 3 - 4) - tw;
    // END CARD (Link 0.32 / Dual 0.44): after an ending, the card again with the file's numbers as they stand, and from
    // it the signed cards (the playbook: "A card the player missed should come back")
    var ew = ended() ? TW('END CARD', true) + 16 : 0, ex = tx - (ew ? ew + 4 : 0);
    kit.box(g, x, y, ex - 4 - x, 26); T('SETTINGS', x + 12, y + 7, 'y');
    if (ew) button('END CARD', ex, y, ew, 26, function () { overlay = null; if (!reopenEnd(false)) openEnd(true); });
    button('TOUR', tx, y, tw, 26, function () { overlay = null; screen = 'run'; runAsked = true; runStart(); });
    y += 30;
    // MAP: UPPER LAYER keeps its name (0.23): layer 2 is the treetops in the field but the floor and walls in some rooms
    // (Potos's inn), so no plainer name is true everywhere
    [['fight', 'MONSTER HP CARDS', true], ['hint', 'STORY HINTS', true], ['grey', 'WINDOWS', true, ['GREY', 'BLUE']], ['upper', 'MAP: UPPER LAYER', true]].concat(DUAL ? [] : [['showStart', 'SHOW START SCREEN', true]]).forEach(function (r) {
      if (r[0] === 'upper' && !mapOk()) return;
      if (r[0] === 'fight' && HP_HOST) return;              // Dual 0.43: the pause menu's ENEMY HP says where HP shows
      var on = pref(r[0], r[2]);
      toggle(r[1], on, x, y, w, function () {
        setPref(r[0], !pref(r[0], r[2])); mapArt = null;
        if (r[0] === 'grey' && SOM.setTheme) SOM.setTheme(pref('grey', true) ? 'grey' : 'blue');
      }, r[3]); y += 27;
    });
    var tail = (DUAL ? [] : [['START SCREEN', function () { overlay = null; screen = 'start'; }]])
      .concat(statesOn() ? [['SAVE STATES', function () { openStates(); }]] : []), back = function () { overlay = null; };
    // BACK beside the last button where a row each would run the version off the screen (the Link's five toggles since its
    // MAP, on a 224-high screen: 0.7)
    var pair = tail.length && y + tail.length * 27 + 30 + 22 > H;
    tail.forEach(function (b, i) { if (pair && i === tail.length - 1) return; button(b[0], x, y, w, 24, b[1]); y += 27; });
    if (pair) {
      var hw = (w - 4) >> 1, lb = tail[tail.length - 1];
      button(lb[0], x, y, hw, 24, lb[1]); button('BACK', x + hw + 4, y, w - hw - 4, 24, back);
    } else button('BACK', x, y, w, 24, back);
    y += 30;
    // the version: 26 high, 7 down (its descenders clear of the frame); on a 224-high screen it ends a pixel from the bottom
    kit.box(g, x, y - 4, w, dev ? 52 : 26);
    T(fit(DUAL ? 'Secret of Mana Dual ' + (N.version ? N.version() : '') : 'Secret of Mana Link ' + VERSION + (N && N.version ? ' / app ' + N.version() : ''), w - 17), x + 8, y + 3, 'g', true);
    hit(x, y - 4, w, 26, function () { if (++devTaps >= 5) { dev = !dev; devTaps = 0; } }, null, 'version');
    if (dev) {
      var s = raStatus();
      y += 16;
      ['mode ' + (s.mode || '?') + ' rounds ' + (s.rounds || 0), 'map ' + (S.map != null ? S.map.toString(16) : '?') + ' ctl ' + (S.ctl != null ? S.ctl.toString(16) : '?') + ' at ' + (S.chars ? S.chars[0].x + ',' + S.chars[0].y : '')].forEach(function (l) { T(l, x + 6, y, 'g', true); y += 12; });
    }
    gearBtn();
  }

  // ------------------------------------------------------------------ SAVE STATES (Secret of Mana Dual only)
  /** The Dual Playbook's save states (DUAL PLAYBOOK\12-save-states.md), as Soul Blazer Link's page has them: the pause menu's
   *  four slots and files (window.Native slots, saveSlot, loadSlot, thumb), as cards with the slot's picture, SLOT n, its
   *  time, and SAVE and LOAD. Tap again: SAVE on an empty slot saves at once; SAVE on a used slot and LOAD arm first (red,
   *  SURE?) and a second tap acts; BACK or 3 s disarms; the line under the cards says what the second tap will do. A load
   *  closes the sheet. With no game running SAVE is dim and a load starts the game from that slot. */
  var stSlots = [], stSlotsAt = 0, stArm = null, stMsg = '', stMsgC = 'y', stMsgUntil = 0, stSel = 0, stBtns = [], stBack = null, stCards = [], stThumbs = {};
  var ST_ARM_MS = 3000, ST_MON = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
  function statesOn() { return !!(DUAL && N && N.slots && N.saveSlot && N.loadSlot); }
  function stPlaying() { return !!(N && N.playing ? N.playing() : S.ok); }
  function stRefresh() { try { stSlots = JSON.parse(N.slots() || '[]'); } catch (e) { stSlots = []; } stSlotsAt = Date.now(); }
  function stSlot(n) { for (var i = 0; i < stSlots.length; i++) if (stSlots[i].n === n) return stSlots[i]; return { n: n, time: 0 }; }
  function openStates() { overlay = 'states'; stArm = null; stMsgUntil = 0; stRefresh(); stSel = stPlaying() ? 0 : 1; }
  function stArmed(n, act) { return !!(stArm && stArm.n === n && stArm.act === act && stArm.until > Date.now()); }
  /** A slot's time; wider than px (the lower screen's list), YESTERDAY as its date, as the menu's slotTime does. */
  function stTime(t, px) {
    if (!t) return 'EMPTY';
    var d = new Date(t), now = new Date(), hm = d.getHours() + ':' + (d.getMinutes() < 10 ? '0' : '') + d.getMinutes();
    var day = function (x) { return new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime(); };
    var dd = Math.round((day(now) - day(d)) / 864e5), date = ST_MON[d.getMonth()] + ' ' + d.getDate() + ' ' + hm;
    var s = (dd === 0 ? 'TODAY' : dd === 1 ? 'YESTERDAY' : ST_MON[d.getMonth()] + ' ' + d.getDate()) + ' ' + hm;
    return px && TW(s, true) > px ? date : s;
  }
  function stThumb(sl) {
    if (!sl.time) return null;
    var k = sl.n + ':' + sl.time, im = stThumbs[k];
    if (im !== undefined) return im;
    stThumbs[k] = null;
    var url = N.thumb ? N.thumb(sl.n) : '';
    if (url) { var img = new Image(); img.onload = function () { stThumbs[k] = img; }; img.src = url; }
    return null;
  }
  function stTap(i) {
    if (i === 8) { stArm = null; overlay = 'settings'; return; }
    var n = (i >> 1) + 1, act = i & 1 ? 'load' : 'save', used = !!stSlot(n).time;
    stSel = i;
    if ((act === 'save' && !stPlaying()) || (act === 'load' && !used)) { stArm = null; return; }
    if ((act === 'load' || used) && !stArmed(n, act)) { stArm = { n: n, act: act, until: Date.now() + ST_ARM_MS }; stMsgUntil = 0; return; }
    stArm = null;
    if (act === 'save') {
      var ok = N.saveSlot(n);
      stRefresh();
      stMsg = ok ? 'SAVED TO SLOT ' + n : 'SAVE FAILED'; stMsgC = ok ? 'y' : 'r'; stMsgUntil = Date.now() + 2500;
    } else if (N.loadSlot(n)) { overlay = null; follow = true; mapArt = null; }
    else { stMsg = 'LOAD FAILED'; stMsgC = 'r'; stMsgUntil = Date.now() + 2500; }
  }
  function stLine() {
    if (stArm && stArm.until > Date.now()) return [stArm.act === 'save' ? 'Tap again to save over slot ' + stArm.n + '.' : 'Tap again to load slot ' + stArm.n + '. Play since then is lost.', 'r'];
    if (stMsgUntil > Date.now()) return [stMsg, stMsgC];
    return ['', 'w'];
  }
  function drawStates() {
    if (stArm && stArm.until <= Date.now()) stArm = null;
    if (Date.now() - stSlotsAt > 1000) stRefresh();
    kit.backdrop(g, 0, 0, W, H);
    var tw = 128, tx = (W - tw) / 2 | 0;
    kit.box(g, tx, 2, tw, 24); T('SAVE STATES', tx + 14, 9, 'y', true);
    // 24-px buttons: the window frame's edges clear of the 12-px letters (18 crossed them on the Retroid Pocket Duo, Dual 0.3)
    var cols = 2, rowsN = 2, list = false;
    if (W > 3 * H) { cols = 4; rowsN = 1; } else if (W < H) { cols = 1; rowsN = 4; }
    else if (W < 1.6 * H) { cols = 1; rowsN = 4; list = true; }         // 4:3 (the Duo's lower screen): a row a slot
    // the list's rows 36 high, SLOT n and its time 12 apart inside the 8-px frames (0.6: at 32 the frame crossed both lines)
    var backH = 24, lineH = 12, gap = list ? 2 : 4, top = 29, backY = H - 2 - backH, msgY = backY - 3 - (list ? 1 : 2) * lineH, bottom = msgY - 3;
    var aw = W - 12, ah = bottom - top;
    var cw = Math.floor((aw - gap * (cols - 1)) / cols), ch = Math.floor((ah - gap * (rowsN - 1)) / rowsN);
    var gx = Math.round((W - (cols * cw + gap * (cols - 1))) / 2), btnH = 24, oneLine = cw - 12 >= TW('SLOT 4  YESTERDAY 23:59', true);
    // a wide, low card: the picture on the left, SLOT n, the time and the buttons beside it (stacked, the picture had 8 px of
    // height on the Duo's lower screen)
    var side = cw >= 1.8 * ch, textW = Math.max(TW('YESTERDAY 23:59', true), 2 * TW('SURE?', true) + 22) + 4;
    var playing = stPlaying();
    stBtns = []; stCards = [];
    for (var i = 0; i < 4; i++) {
      var sl = stSlot(i + 1), x = gx + (i % cols) * (cw + gap), y = top + Math.floor(i / cols) * (ch + gap);
      kit.box(g, x, y, cw, ch);
      var by = y + ch - 5 - btnH, infoY, px = x + 6, py = y + 6, pw, ph, bx0, bxw, tx0;
      if (list) {                                          // picture, SLOT n over its time, SAVE and LOAD at the right end
        ph = Math.max(12, ch - 8); pw = Math.round(ph * 16 / 9); py = y + 4;
        bxw = 2 * (TW('SURE?', true) + 12) + 4; bx0 = x + cw - 6 - bxw; by = y + Math.round((ch - btnH) / 2);
        tx0 = px + pw + 6; infoY = y + Math.round((ch - (sl.time ? 2 : 1) * lineH) / 2) + 1;
      } else if (side) {
        ph = ch - 12; pw = Math.round(ph * 16 / 9);
        if (cw - 18 - pw < textW) { pw = Math.max(16, cw - 18 - textW); ph = Math.round(pw * 9 / 16); }
        py = y + Math.round((ch - ph) / 2);
        bx0 = tx0 = px + pw + 6; bxw = x + cw - 6 - bx0; infoY = y + 8;      // 8: clear of the card's frame
      } else {
        infoY = by - 2 - (oneLine ? lineH : 2 * lineH); pw = cw - 12; ph = Math.max(8, infoY - 2 - py);
        bx0 = x + 7; bxw = cw - 14; tx0 = x + 7;
      }
      g.fillStyle = '#000'; g.fillRect(px, py, pw, ph);
      var im = stThumb(sl), lg = !im && sl.time && kit.logo ? kit.logo() : null, src = im || lg, drawn = { kind: sl.time ? 'waiting' : 'empty' };
      if (src) {
        var a = src.width / src.height, dw = pw, dh = Math.round(pw / a);
        if (dh > ph) { dh = ph; dw = Math.round(ph * a); }
        var r = [px + Math.round((pw - dw) / 2), py + Math.round((ph - dh) / 2), dw, dh];
        g.save(); if (!im) g.globalAlpha = 0.45;
        g.drawImage(src, r[0], r[1], r[2], r[3]);
        g.restore();
        drawn = { kind: im ? 'picture' : 'logo', rect: r, src: [src.width, src.height] };
      } else if (!sl.time) {
        g.strokeStyle = 'rgba(160,160,180,0.35)'; g.lineWidth = 1; g.strokeRect(px + 0.5, py + 0.5, pw - 1, ph - 1);
        T('EMPTY', px + (pw - TW('EMPTY', true)) / 2, py + ph / 2 - 6, 'g', true);
      }
      stCards.push({ n: sl.n, x: x, y: y, w: cw, h: ch, pic: [px, py, pw, ph], drawn: drawn });
      T('SLOT ' + sl.n, tx0, infoY, 'w', true);
      var when = sl.time ? stTime(sl.time, list ? bx0 - 6 - tx0 : side ? bxw : 0) : '';
      if (oneLine && !side && !list) T(when, x + cw - 7 - TW(when, true), infoY, 'l', true); else T(when, tx0, infoY + lineH, 'l', true);
      var bw = Math.floor((bxw - 4) / 2);
      [['save', bx0], ['load', bx0 + bw + 4]].forEach(function (b, k) {
        var idx = i * 2 + k, act = b[0], dim = act === 'save' ? !playing : !sl.time, armed = stArmed(sl.n, act), focus = stSel === idx;
        var label = armed ? 'SURE?' : act === 'save' ? 'SAVE' : 'LOAD';
        kit.box(g, b[1], by, bw, btnH);
        if (armed) { g.fillStyle = 'rgba(240,56,56,0.55)'; g.fillRect(b[1] + 3, by + 3, bw - 6, btnH - 6); }
        T(label, b[1] + (bw - TW(label, true)) / 2, by + (btnH - 12) / 2 + 1, dim ? 'g' : armed ? 'w' : focus ? 'y' : 'w', true);
        if (focus) { g.strokeStyle = kit.css.y; g.lineWidth = 1; g.strokeRect(b[1] + 1.5, by + 1.5, bw - 3, btnH - 3); }
        stBtns.push({ i: idx, n: sl.n, act: act, x: b[1], y: by, w: bw, h: btnH, dim: dim, armed: armed });
        hit(b[1], by, bw, btnH, function () { stTap(idx); }, null, 'slot ' + sl.n + ' ' + act);
      });
    }
    var ln = stLine(), ls = ln[0] ? wrap(ln[0], W - 20, true).slice(0, 2) : [], mo = list ? 0 : 6;     // one line in the list's room
    if (list && ls.length > 1) ls = wrap(ln[0].split('. ')[0].replace(/\.?$/, '.'), W - 20, true).slice(0, 1);   // one line here
    if (ls.length) {
      var lw = Math.max.apply(null, ls.map(function (l) { return TW(l, true); })) + 12;
      g.fillStyle = 'rgba(0,0,0,0.85)'; g.fillRect((W - lw) / 2 | 0, msgY - 2 + (ls.length === 1 ? mo : 0), lw, ls.length * lineH + 3);
    }
    ls.forEach(function (l, k) { T(l, (W - TW(l, true)) / 2, msgY + k * lineH + (ls.length === 1 ? mo : 0), ln[1], true); });
    var bw2 = 96, bx = (W - bw2) / 2 | 0;
    stBack = { x: bx, y: backY, w: bw2, h: backH };
    button('BACK', bx, backY, bw2, backH, function () { stTap(8); }, stSel === 8);
    gearBtn();
  }
  function stMove(k) {
    var all = stBtns.slice(); if (stBack) all.push({ i: 8, x: stBack.x, y: stBack.y, w: stBack.w, h: stBack.h });
    var cur = all.filter(function (b) { return b.i === stSel; })[0] || all[0];
    if (!cur) return;
    var cx = cur.x + cur.w / 2, cy = cur.y + cur.h / 2, best = null, bd = 1e9;
    all.forEach(function (b) {
      if (b.i === cur.i) return;
      var dx = b.x + b.w / 2 - cx, dy = b.y + b.h / 2 - cy;
      var fwd = k === 'left' ? -dx : k === 'right' ? dx : k === 'up' ? -dy : dy, side = k === 'left' || k === 'right' ? Math.abs(dy) : Math.abs(dx);
      if (fwd <= 1) return;
      if (fwd + side * 2 < bd) { bd = fwd + side * 2; best = b; }
    });
    if (best) stSel = best.i;
  }

  // ------------------------------------------------------------------ THE END (Link 0.32 / Dual 0.44)
  /* The Dual Playbook's end report (05-standard-features.md, "End report"): the run's numbers on a card, to sign and to
   * keep, as the other Duals have it; builds before Link 0.32 / Dual 0.44 had none.
   * As Portrait of Ruin Dual 0.16's: through the ending the screen becomes the run's card, the game's own
   * numbers (each hero's level, the spirits, the weapon orbs, the gold, the weapon and magic skill, each a tap away as a
   * list), a field to sign with a finger and the date and time beside it. SAVE keeps a signed card (localStorage
   * soml.hall, newest first, 30 at most); CLOSE holds the card shut until this ending is over; CARDS shows the signed
   * ones (the Link; the Dual's are in its menus, SIGNED CARDS). After an ending, SETTINGS' END CARD brings the card back
   * with the file's numbers as they stand. The game keeps no play time (only a frame count since power-on, never saved),
   * so the card has none.
   * When the ending is on: no flag of the game's lasts through it (the Fortress's counter 4E goes to 9 at the Mana Beast's
   * death and is changed again by the credits), so it is where the game is. The Mana Beast's room once 4E is 9 (the flight
   * over the world); the montage's 17 maps (no door in any map's triggers leads to them: only its events do, Dec 12);
   * "The End", which holds on the last of them (0x06B) until the game is reset. Between the flight and the montage the
   * game shows map 8 (its black screens) about 5 s, so the ending counts as on for 20 s after it was last seen, unless
   * the party is back in the player's hands. tests/endcard.py plays the whole ending to a live page. */
  var ENDING_MAPS = [0x065, 0x066, 0x067, 0x068, 0x069, 0x06A, 0x06B, 0x06C, 0x092, 0x093, 0x094, 0x095, 0x096, 0x097, 0x098,
    0x099, 0x0B4];
  var BEAST_ROOM = 0x0FD, END_HOLD_MS = 20000, HALL_MAX = 30, endSeen = 0;
  var WEAPON_MAX = 3 * 8 * 8, MAGIC_MAX = 2 * 7 * 8;     // every hero's 8 weapons to 8; the girl's and the sprite's 7 spirits to 8
  /** Whether hero k uses spirit s: the girl has no Shade (6), the sprite no Lumina (7), the boy none. */
  function usesSpirit(k, s) { return k === 1 ? s !== 6 : k === 2 ? s !== 7 : false; }
  var endTest = null;                                          // tests (endpads.py): the ending on or off by hand
  function endingNow() {
    if (endTest !== null) return endTest;
    if (!S.ok) return false;
    var on = ENDING_MAPS.indexOf(S.map) >= 0 || (S.map === BEAST_ROOM && isFresh(0xCF00) && (u8(0xCF4E) & 15) >= 9);
    if (on) { endSeen = Date.now(); return true; }
    return !!endSeen && Date.now() - endSeen < END_HOLD_MS && !(S.field && !S.locked);
  }
  /** The run's numbers as the game has them now, or null where they can't be read whole: the once-a-second blocks (names,
   *  flags) not back yet, or not the game's. Once "The End" is up the game puts code over $CC00-$CFFF (the names, the
   *  gold, the bag, the flags, the orbs; seen on the driver Dec 12, about 16 s into it), as the title has there: every
   *  flag a 4-bit value and every orb count 8 at most in all 118 play states, never so then. */
  function liveNumbers() {
    // coldNow: the names' and flags' own blocks back since the page's look last jumped (the bag's read alone marks their
    // pages fresh: in the Link's mode a card opened at the first look took zeros for the names and the spirits); the
    // field: a map with a leader (at power-on memory is zeros, which pass the flags' rule)
    if (!(S.ok && S.chars && S.field && isFresh(0xCC00) && isFresh(0xCF00) && coldNow())) return null;
    for (var i = 0; i < 256; i++) if (u8(0xCF00 + i) > 15) return null;
    for (var o = 0; o < 16; o++) if (u8(0xCFB0 + o) > 8) return null;
    var n = {
      names: S.chars.map(function (h) { return h.name; }),
      joined: S.chars.map(function (h) { return !!(h.joined || h.away); }),
      lv: S.chars.map(function (h) { return h.lv; }),
      exp: S.chars.map(function (h) { return h.exp; }),
      wl: S.chars.map(function (h) { var a = []; for (var w = 0; w < 8; w++) a.push(h.wlv(w)); return a; }),
      ml: S.chars.map(function (h, k) { var a = []; for (var s = 0; s < 8; s++) a.push(usesSpirit(k, s) ? h.mlv(s) : 0); return a; }),
      gold: S.gold, orbs: 0, forged: 0, spirits: 0
    };
    for (var w = 0; w < 8; w++) { n.orbs += S.orbsFound(w); n.forged += S.orbsForged(w); }
    for (var s = 0; s < 8; s++) if (S.spirit(s)) n.spirits++;
    return n;
  }
  /** The run's numbers for a card: as they are now, else the last whole reading (kept: once "The End" has put code over
   *  them, and for SETTINGS' END CARD while it holds). partial: none yet: read again at the next poll. */
  var endBase = null, endBaseAt = 0;
  function snapshot() {
    var c = { at: Date.now(), v: VERSION, ending: endingNow() }, n = liveNumbers();
    if (n) { endBase = n; endBaseAt = Date.now(); } else if (endBase) { n = endBase; c.kept = true; }
    c.partial = !n;
    if (n) Object.keys(n).forEach(function (k) { c[k] = n[k]; });
    try { c.dev = !!(N && N.devUsed && N.devUsed()); } catch (e) { c.dev = false; }
    return c;
  }
  function skillSums(c) {
    var w = 0, m = 0;
    (c.wl || []).forEach(function (a) { a.forEach(function (v) { w += Math.min(8, v); }); });
    (c.ml || []).forEach(function (a, k) { a.forEach(function (v, s) { if (usesSpirit(k, s)) m += Math.min(8, v); }); });
    return { w: w, m: m };
  }
  /* TAP TO SIGN (Link 0.34 / Dual 0.52; the Dual Playbook's standard of 2026-12-19, Portrait of Ruin Dual 0.54-0.59's):
   * the card's field is a button. A tap on it, a stroke begun on it or SIGN
   * opens the field as large as the screen the page is on (view 'pad': drawPad), as the finger lifts. SAVE keeps the card;
   * the button then reads SIGN AGAIN, and signing again replaces that card. BACK folds the field with the ink kept, unsaved.
   * In the Dual N.panelFull has the app give the page the whole of its screen (the panel, the side panel), and the app
   * folds it (window.onPadShut) for Back, MENU and a change of SCREENS. The ink is kept in shares of the field's shorter
   * side (an entry's u: 1) and drawn fitted wherever it shows (drawInk); cards signed before 0.34 were in shares of the
   * card's own field, about 3.8 times as wide as high (INK_OLD).
   * full: the app was asked for the whole screen. padAt: when the card's parts last traded places (PAD_WAIT). */
  var INK_OLD = 3.8;
  var end = { open: false, manual: false, auto: false, shut: false, inEnd: false, snap: null, sig: [], saved: false,
              view: 'card', list: null, hallAt: 0, msg: '', box: null, full: false, padAt: 0, pad: null,
              compact: false, small: null };                        // the signed card small on one screen (Link 0.33 / Dual 0.48)
  function loadHall() { try { return JSON.parse(localStorage.getItem('soml.hall') || '[]') || []; } catch (e) { return []; } }
  function keepHall(hall) { localStorage.setItem('soml.hall', JSON.stringify(hall.slice(0, HALL_MAX))); }
  function ended() { var e = false; try { e = localStorage.getItem('soml.ended') === '1'; } catch (x) {} return e || loadHall().length > 0; }
  /** One screen with the Link page as its panel (the Dual): the card slides it in, and SAVE shrinks it. */
  function onPanelScreen() { return !!(N && N.panel && N.panelOn && N.panelOn()); }
  /** The app keeps the signed cards for its own menus (SIGNED CARDS): the card needs no CARDS button. */
  function menuCards() { return !!(N && N.saveCards); }
  function unsaved() { return end.sig.length > 0 && !end.saved; }
  function openEnd(manual) {
    end.snap = snapshot(); end.sig = []; end.saved = false; end.open = true; end.manual = !!manual;
    end.view = 'card'; end.list = null; end.msg = ''; overlay = null; sel = null;
    // the Dual on one screen: the panel slides in by itself for the ending's card, and out with it
    end.auto = !manual && onPanelScreen();
    if (end.auto) N.panel(true);
  }
  /** A card CLOSEd (or shut with the panel) while its ending still runs, back as it was: its numbers, its ink, saved or
   *  not. The panel opened again brings it (onPanel), and SETTINGS' END CARD. */
  function reopenEnd(auto) {
    if (end.open || !end.inEnd || !end.shut || !end.snap) return false;
    end.open = true; end.shut = false; end.manual = false; end.auto = !!auto;
    end.view = 'card'; end.list = null; end.msg = ''; overlay = null; sel = null;
    return true;
  }
  /** fromApp: the app has the panel going already, and needn't be asked. */
  function closeEnd(shut, fromApp) {
    if (fromApp) end.compact = end.full = false;
    else if (end.auto && onPanelScreen()) { end.compact = end.full = false; N.panel(false); }   // the app lets the box and the field go as it shuts
    else { setCompact(false); setFull(false); }
    end.open = false; end.view = 'card'; end.list = null; end.auto = false;
    if (shut && end.inEnd) end.shut = true;
  }
  /** Each poll: open at the ending, hold a CLOSE until it's over, and after it let an unsigned or saved card go. */
  function endWatch() {
    if (Date.now() - endBaseAt > 1000) { var nb = liveNumbers(); if (nb) { endBase = nb; endBaseAt = Date.now(); } }
    var now = endingNow();
    if (now && !end.inEnd) {
      end.inEnd = true; end.shut = false;
      try { localStorage.setItem('soml.ended', '1'); } catch (e) {}
      // a card opened from SETTINGS gives way to the ending's, unless it is being signed
      if (end.open && end.manual && end.view !== 'pad' && !unsaved()) closeEnd(false);
    }
    // a card with no numbers yet, or with kept ones, takes the game's as soon as they can be read (not once saved)
    if (end.open && end.snap && (end.snap.partial || end.snap.kept) && !end.saved) {
      var c = snapshot();
      if (end.snap.partial || (!c.partial && !c.kept)) { c.ending = end.snap.ending; c.at = end.snap.at; end.snap = c; }
    }
    if (now && !end.open && !end.shut) openEnd(false);
    if (!now && end.inEnd) {
      end.inEnd = false; end.shut = false;
      // never the field from under the finger, nor ink that isn't saved
      if (end.open && !end.manual && end.view === 'card' && !unsaved()) closeEnd(false);
    }
  }
  /** Keeps the signed card; signed again, the same card (its time) takes the old one's place. */
  function saveEnd() {
    if (!end.sig.length) return;
    var at = end.snap.at, hall = loadHall().filter(function (h) { return !(h && h.c && h.c.at === at); });
    hall.unshift({ c: end.snap, u: 1, s: end.sig.map(function (st) { return st.map(function (p) { return [+p[0].toFixed(4), +p[1].toFixed(4)]; }); }) });
    try { keepHall(hall); end.saved = true; end.msg = ''; } catch (e) { end.msg = 'Could not keep it.'; }
    if (!end.saved) return;
    sendCards();
    end.view = 'card';
    if (N && N.panelCompact && onPanelScreen()) { end.full = false; setCompact(true); }   // one screen: straight to the small box, out of the ending's way
    else setFull(false);
  }
  /** The parts are trading places: a press under way is let go, and none is taken for PAD_WAIT. */
  function swapped() { end.padAt = Date.now(); down = null; signing = null; }
  /* SINGLE SCREEN (Link 0.33 / Dual 0.48; the Dual Playbook's "Single screen: the end card shrinks after it's signed", as
   * Wario Land 2 Dual 0.22's): SAVE on one screen shrinks the panel to a small 4:3 box at the right edge (N.panelCompact;
   * the Dual's PanelGeom.compactW/H, 3/10 of the screen's height, the arrow beside it) with only the time, the date and
   * the signature, as large as the box allows, so the ending plays on round it. The game keeps no play time (only a frame
   * count from power-on), so the time is the card's own, as its date column shows it. A tap anywhere on the box brings
   * the whole card back, saved; SAVE again (after SIGN AGAIN) shrinks it again. Shutting the panel while it's small (the
   * arrow, LINK PANEL, Back, the pause menu: MainActivity.setPanel) shuts the card, held shut for the rest of this ending
   * as CLOSE holds it, until the panel is opened again (onPanel). Where the panel isn't the screen's (SCREENS changed
   * since) the card shows whole. */
  function setCompact(on) {
    on = !!on;
    if (end.compact === on) return;
    end.compact = on; swapped();
    if (N && N.panelCompact) N.panelCompact(on);
  }
  function setFull(on) {
    on = !!on;
    if (end.full === on) return;
    end.full = on; swapped();
    if (N && N.panelFull) N.panelFull(on);
  }
  function openPad() { end.view = 'pad'; end.list = null; end.msg = ''; setFull(true); }
  function foldPad() { end.view = 'card'; end.msg = ''; setFull(false); }
  /** The app folded the field (Back, MENU, the screens changed, or it couldn't open it): the card again, the ink kept. */
  window.onPadShut = function () { if (end.full || end.view === 'pad') swapped(); end.full = false; if (end.view === 'pad') end.view = 'card'; };
  /** The app's panel opened or shut (one screen). Opened during the ending: a card shut before comes back. Shut: the field
   *  folds with its ink, and a small card is shut with it. */
  window.onPanel = function (open) {
    swapped(); end.full = false;
    if (end.view === 'pad') end.view = 'card';
    if (open) { end.compact = false; reopenEnd(true); }          // the panel always opens whole
    else if (end.compact) closeEnd(true, true);
  };
  function endSmallNow() { return end.compact && end.view === 'card' && onPanelScreen(); }
  /** An entry's strokes in shares of one length both ways: since 0.34 as kept, before that its y over the old field's shape. */
  function inkOf(entry) {
    var s = (entry && entry.s) || [];
    return entry && entry.u ? s : s.map(function (st) { return st.map(function (p) { return [p[0], p[1] / INK_OLD]; }); });
  }
  /** The ink alone, as large as it fits in the box, centred, its shape kept; a dot or a short dash isn't blown up (1.6 times
   *  the box's width a unit at most). lw: the line's width. Gives the ink's box as drawn. */
  function drawInk(strokes, x, y, w, h, lw) {
    var x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, m = 4;
    strokes.forEach(function (st) { st.forEach(function (p) { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }); });
    if (x1 < x0) return null;
    var k = Math.min((w - 2 * m) / Math.max(0.004, x1 - x0), (h - 2 * m) / Math.max(0.004, y1 - y0), (w - 2 * m) * 1.6);
    var ox = x + w / 2 - k * (x0 + x1) / 2, oy = y + h / 2 - k * (y0 + y1) / 2;
    g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip();
    inkPath(strokes, ox, oy, k, lw);
    g.restore();
    return [ox + k * x0, oy + k * y0, k * (x1 - x0), k * (y1 - y0)];
  }
  function inkPath(strokes, ox, oy, k, lw) {
    g.strokeStyle = '#f8f8f8'; g.lineWidth = lw; g.lineCap = 'round'; g.lineJoin = 'round';
    strokes.forEach(function (st) {
      if (!st.length) return;
      g.beginPath();
      st.forEach(function (p, i) { if (i) g.lineTo(ox + k * p[0], oy + k * p[1]); else g.moveTo(ox + k * p[0], oy + k * p[1]); });
      if (st.length === 1) g.lineTo(ox + k * st[0][0] + 0.5, oy + k * st[0][1]);
      g.stroke();
    });
  }
  /** The field as large as the screen: the gold frame, a faint line to sign on with an X at its start, the words until the
   *  first stroke; CLEAR, BACK and SAVE under it, 48 dp high unless that is over about a sixth of the page. */
  function drawPad() {
    kit.backdrop(g, 0, 0, W, H);
    runFull = false;
    end.box = { buttons: {}, tiles: [], lines: [] };
    var r = cv.getBoundingClientRect(), css = r.width ? r.width / W : 1;
    var btnH = Math.max(24, Math.min(Math.ceil(48 / css), Math.floor(H * 0.16))), by = H - btnH;
    var x = 2, y = 2, w = W - 4, h = by - 3 - y, u = Math.min(w, h), ly = y + Math.round(h * 0.7);
    g.fillStyle = 'rgba(8,8,16,0.88)'; g.fillRect(x, y, w, h);
    g.strokeStyle = kit.css.y; g.lineWidth = 2; g.strokeRect(x + 1, y + 1, w - 2, h - 2);
    g.fillStyle = 'rgba(156,156,164,0.35)'; g.fillRect(x + 28, ly, w - 40, 1);
    T('X', x + 14, ly - 10, 'g', true);
    if (end.msg) { T(end.msg, x + (w - TW(end.msg, true)) / 2, y + 10, 'r', true); end.box.lines.push(end.msg); }
    else if (!end.sig.length) {
      [['SIGN YOUR CARD', 'y'], [fit('Write anywhere in the box.', w - 20), 'g']].forEach(function (l, i) {
        T(l[0], x + (w - TW(l[0], true)) / 2, y + Math.round(h * 0.34) - 14 + 16 * i, l[1], true); end.box.lines.push(l[0]);
      });
    }
    g.save(); g.beginPath(); g.rect(x + 2, y + 2, w - 4, h - 4); g.clip();
    inkPath(end.sig, x, y, u, Math.max(1.5, 4 / css));           // the pen about 4 dp
    g.restore();
    end.pad = { box: [x, y, w, h], unit: u, line: ly, css: css, W: W, H: H };
    var at = function (p) { return [Math.max(0, Math.min(w, p[0] - x)) / u, Math.max(0, Math.min(h, p[1] - y)) / u]; };
    hits.push({ x: x, y: y, w: w, h: h, sig: true, label: 'signature',
      start: function (p) { end.saved = false; end.msg = ''; end.sig.push([at(p)]); },
      drag: function (dx, dy, p) {
        if (!end.sig.length) return;
        var st = end.sig[end.sig.length - 1], q = st[st.length - 1], a = at(p);
        if ((Math.abs(a[0] - q[0]) + Math.abs(a[1] - q[1])) * u >= 0.75) st.push(a);
      } });
    endRow([['CLEAR', function () { end.sig = []; end.msg = ''; end.saved = false; }, !end.sig.length, 'clear'],
            ['BACK', foldPad, false, 'back'],
            ['SAVE', saveEnd, !unsaved(), 'save']], by, btnH);
  }
  /** The card's (or the field's) buttons, across the page. */
  function endRow(bl, by, btnH) {
    var gap = 3, bw = Math.floor((W - 4 - gap * (bl.length - 1)) / bl.length);
    bl.forEach(function (bt, i) {
      var x = 2 + i * (bw + gap), w = i === bl.length - 1 ? W - 2 - x : bw;
      endButton(bt[0], x, by, w, btnH, bt[1], bt[2], bt[3]);
    });
  }
  /* SIGNED CARDS in the Dual's menus (0.52): the page gives the app every signed card, ready to draw (the tiles' words and
   * shares, the two lists, the ink in one length both ways), as it starts and after each SAVE. The app adds to what it has
   * and draws them (menu.js, page 'cards'); a card deleted there is dropped here too (window.dropCard, or at the next start
   * N.goneCards). */
  function cardView(entry) {
    var c = entry.c || {}, t = endTileList(c), names = c.names || [], who = ['Boy', 'Girl', 'Sprite'];
    var list = function (mag) {
      var heroes = mag ? [1, 2] : [0, 1, 2];
      return { n: mag ? 'Magic' : 'Weapons', h: heroes.map(function (k) { return names[k] || who[k]; }),
               r: (mag ? SPIRITS : WEAPONS).slice(0, 8).map(function (l, i) { return [l].concat(heroes.map(function (k) { return skillOf(c, mag, k, i); })); }) };
    };
    return { at: c.at, v: c.v || '', end: !!c.ending, dev: !!c.dev,
             tiles: t.tiles.concat(t.more).map(function (a) { return [a[0], a[1], a[2] < 0 ? -1 : +a[2].toFixed(4)]; }),
             lists: t.has ? [list(false), list(true)] : [],
             s: inkOf(entry).map(function (st) { return st.map(function (p) { return [+p[0].toFixed(4), +p[1].toFixed(4)]; }); }) };
  }
  function sendCards() {
    if (!menuCards()) return;
    var read = function (f) { try { return JSON.parse((N[f] && N[f]()) || '[]') || []; } catch (e) { return []; } };
    try {
      var gone = read('goneCards'), hall = loadHall(), seen = {}, all = [];
      var left = hall.filter(function (h) { return h && h.c && gone.indexOf(h.c.at) < 0; });
      if (left.length !== hall.length) keepHall(left);
      left.map(cardView).concat(read('signedCards')).forEach(function (v) {
        if (v && v.at && !seen[v.at] && gone.indexOf(v.at) < 0) { seen[v.at] = 1; all.push(v); }
      });
      all.sort(function (a, b) { return b.at - a.at; });
      N.saveCards(JSON.stringify(all.slice(0, HALL_MAX)));
    } catch (e) { S.err = String(e); }
  }
  /** The app deleted the signed card made at `at`: out of the page's own too, and one still up would be a new card. */
  window.dropCard = function (at) {
    try { keepHall(loadHall().filter(function (h) { return !(h && h.c && h.c.at === at); })); } catch (e) {}
    if (end.snap && end.snap.at === at) { end.snap.at = at + 1; end.saved = false; }
  };
  /** Text k times its size (k a whole number: the game's letters stay sharp). */
  function bigText(s, x, y, col, k) { g.save(); g.translate(x | 0, y | 0); g.scale(k, k); T(s, 0, 0, col, true); g.restore(); }
  function drawEndSmall() {
    kit.backdrop(g, 0, 0, W, H);
    runFull = false;
    var c = end.snap || {}, dt = endDate(c.at), date = dt.y + '.' + dt.md;
    kit.box(g, 0, 0, W, H);
    // the time as large as fits (6x at most), the date under it (3x at most), the signature in what's left (40 at least)
    var tw = Math.max(1, TW(dt.hm, true)), dw = Math.max(1, TW(date, true)), room = W - 24;
    var ts = Math.max(1, Math.min(6, Math.floor(room / tw))), ds = Math.max(1, Math.min(3, Math.floor(room / dw)));
    while (ts > 1 && 10 + 12 * ts + 4 + 12 * ds + 6 + 40 + 12 > H) ts--;
    while (ds > 1 && 10 + 12 * ts + 4 + 12 * ds + 6 + 40 + 12 > H) ds--;
    var ty = 10, dy = ty + 12 * ts + 4, top = dy + 12 * ds + 6;
    bigText(dt.hm, (W - tw * ts) / 2, ty, 'w', ts);
    bigText(date, (W - dw * ds) / 2, dy, 'l', ds);
    // the signature alone, as large as fits in the rest, its line thick enough to stay whole on a box shown smaller than
    // the page
    var sx = 12, sy = top, sw = W - 24, sh = Math.max(20, H - 12 - top);
    g.fillStyle = 'rgba(248,208,72,0.35)'; g.fillRect(sx + 4, sy + sh - 2, sw - 8, 1);   // the line signed on
    var ink = drawInk(end.sig, sx, sy, sw, sh - 3, 3);
    end.small = { time: [Math.round((W - tw * ts) / 2), ty, tw * ts, 12 * ts, ts, dt.hm], date: [Math.round((W - dw * ds) / 2), dy, dw * ds, 12 * ds, ds, date],
                  sig: [sx, sy, sw, sh], ink: ink, W: W, H: H };
    hit(0, 0, W, H, function () { setCompact(false); }, null, 'end small');   // the whole box: the card back
  }
  /** A button of the card's row: dim, and taking no tap, while it has nothing to do. */
  function endButton(label, x, y, w, h, fn, off, name) {
    if (off) {
      g.save(); g.globalAlpha = 0.5; kit.box(g, x, y, w, h); g.restore();
      T(label, x + (w - TW(label, true)) / 2, y + (h - 12) / 2 + 1, 'g', true);
      hit(x, y, w, h, null, null, name + ' (off)');
    } else button(label, x, y, w, h, fn);
    end.box.buttons[name] = [x, y, w, h, !off];
  }
  function endDate(at) {
    var d = new Date(at || Date.now()), p = function (n) { return ('0' + n).slice(-2); };
    return { y: String(d.getFullYear()), md: p(d.getMonth() + 1) + '.' + p(d.getDate()), hm: p(d.getHours()) + ':' + p(d.getMinutes()) };
  }
  function drawEnd() {
    kit.backdrop(g, 0, 0, W, H);
    runFull = false;                                          // the game screen's tour waits behind the card
    var hall = loadHall(), viewing = end.view === 'hall' && hall.length > 0;
    if (end.view === 'hall' && !hall.length) end.view = 'card';
    if (viewing) end.hallAt = Math.max(0, Math.min(end.hallAt, hall.length - 1));
    var entry = viewing ? hall[end.hallAt] : null, c = viewing ? entry.c || {} : end.snap || {};
    var strokes = viewing ? inkOf(entry) : end.sig;
    end.box = { buttons: {}, tiles: [], lines: [] };
    // the header: THE END (or which signed card it is), what the card is, and a mark where playtest codes were used
    var title = viewing ? 'SIGNED CARD ' + (end.hallAt + 1) + ' OF ' + hall.length : 'THE END';
    var err = !viewing && end.msg, head = err || (c.ending ? 'The Mana Beast is defeated.' : 'The run so far.');
    var tW = TW(title, true), hW = TW(head, true), one = 9 + tW + 14 + hW + 9 <= W;
    var rows = [[title, 'y']];
    if (!one) rows.push([fit(head, W - 18), err ? 'r' : 'w']);
    if (c.dev) rows.push([fit('Playtest codes were used.', W - 18), 'r']);
    var headH = rows.length === 1 ? 30 : 18 + 12 * rows.length;
    kit.box(g, 0, 0, W, headH);
    rows.forEach(function (r, i) { T(r[0], 9, (rows.length === 1 ? 9 : 8) + 12 * i, r[1], true); end.box.lines.push(r[0]); });
    if (one) { T(head, W - 9 - hW, rows.length === 1 ? 9 : 8, err ? 'r' : 'w', true); end.box.lines.push(head); }
    end.box.head = [0, 0, W, headH];
    // the bottom: the signature field with the date and time beside it, the buttons under both
    var btnH = 24, by = H - btnH;
    var sigH = H < 280 ? 56 : Math.max(60, Math.min(84, Math.floor(H * 0.25))), sy = by - 3 - sigH;
    var dt = endDate(c.at), r = cv.getBoundingClientRect(), css = r.width ? r.width / W : 1;
    var wide = Math.max(TW(dt.y + '.' + dt.md, true), TW(dt.hm, true)) + 20;
    var narrow = Math.max(TW(dt.y, true), TW(dt.md, true), TW(dt.hm, true)) + 20;
    // the date on two lines where the field keeps 210 CSS px across beside it; else on three (a 256-wide page: the side
    // panel, a tall phone), so the field stays a finger's width
    var dl = (W - 4 - wide - 3) * css >= 210 ? [dt.y + '.' + dt.md, dt.hm] : [dt.y, dt.md, dt.hm];
    var dateW = dl.length === 2 ? wide : narrow, sx = 2, sw = W - 4 - dateW - 3, dx = sx + sw + 3;
    // the field: the signature as it was kept, fitted; empty, the words to tap it. Nothing is drawn on it here: a tap, or a
    // stroke begun on it, opens the field as large as the screen (openPad)
    g.fillStyle = 'rgba(8,8,16,0.88)'; g.fillRect(sx, sy, sw, sigH);
    g.strokeStyle = end.saved || viewing || !strokes.length ? kit.css.y : kit.css.g; g.lineWidth = 1; g.strokeRect(sx + 0.5, sy + 0.5, sw - 1, sigH - 1);
    g.fillStyle = 'rgba(156,156,164,0.3)'; g.fillRect(sx + 8, sy + sigH - 12, sw - 16, 1);     // the line signed on
    end.box.ink = drawInk(strokes, sx + 2, sy + 2, sw - 4, sigH - 4, 2);
    if (!strokes.length) {
      var hint = fit(viewing ? 'Not signed.' : 'TAP TO SIGN', sw - 12);
      T(hint, sx + (sw - TW(hint, true)) / 2, sy + (sigH - 12) / 2 - 2, viewing ? 'g' : 'y', true);
      end.box.hint = hint;
    }
    kit.box(g, dx, sy, dateW, sigH);
    var dy = sy + Math.round((sigH - (12 + 13 * (dl.length - 1))) / 2);
    dl.forEach(function (l, i) { T(l, dx + (dateW - TW(l, true)) / 2, dy + 13 * i, i === dl.length - 1 ? 'l' : 'w', true); });
    end.box.sig = [sx, sy, sw, sigH]; end.box.date = [dx, sy, dateW, sigH]; end.box.dateLines = dl; end.box.css = css;
    if (!viewing) hits.push({ x: sx, y: sy, w: sw, h: sigH, press: openPad, label: 'sign here' });
    // between the header and the field: the numbers (or a list), in a window
    var fy = headH + 2, fh = sy - 3 - fy;
    kit.box(g, 2, fy, W - 4, fh);
    var b = { x: 12, y: fy + 8, w: W - 24, h: fh - 15 };
    end.box.frame = [2, fy, W - 4, fh];
    if (end.list) endList(b, c, end.list); else endTiles(b, c);
    // the buttons
    var bl = viewing ? [['PREV', function () { end.hallAt = Math.max(0, end.hallAt - 1); end.list = null; }, end.hallAt === 0, 'prev'],
                        ['BACK', function () { if (end.list) end.list = null; else { end.view = 'card'; if (!end.snap) closeEnd(false); } }, false, 'back'],
                        ['NEXT', function () { end.hallAt = Math.min(hall.length - 1, end.hallAt + 1); end.list = null; }, end.hallAt >= hall.length - 1, 'next']]
                     : [end.saved ? ['SIGN AGAIN', openPad, false, 'again'] : end.sig.length ? ['SAVE', saveEnd, false, 'save'] : ['SIGN', openPad, false, 'sign']]
                       .concat(end.list ? [['BACK', function () { end.list = null; }, false, 'back']] : menuCards() ? []
                               : [[W < 300 ? 'CARDS' : 'CARDS ' + hall.length, function () { end.view = 'hall'; end.hallAt = 0; end.list = null; }, !hall.length, 'cards']],
                               [['CLOSE', function () { closeEnd(true); }, false, 'close']]);
    endRow(bl, by, btnH);
  }
  /** Hero k's level with weapon kind (or spirit) i on a card, 0-8; null where the hero can't have it. */
  function skillOf(c, mag, k, i) {
    if (!c.names || (mag && !usesSpirit(k, i))) return null;
    var v = ((mag ? c.ml : c.wl) || [])[k];
    return v ? Math.min(8, v[i] || 0) : null;
  }
  /** A card's tiles: [name, number, share of the whole or -1, its list]; more: the ones shown where there's room. */
  function endTileList(c) {
    var sums = skillSums(c), tiles = [], names = c.names || [];
    for (var k = 0; k < 3; k++) {
      var on = !!(c.joined && c.joined[k] && c.lv);
      tiles.push([names[k] || ['Boy', 'Girl', 'Sprite'][k], on ? 'Lv ' + c.lv[k] : '-', on ? c.lv[k] / 99 : -1]);
    }
    var has = c.names != null;
    tiles.push(['Spirits', has ? (c.spirits || 0) + '/8' : '-', has ? (c.spirits || 0) / 8 : -1]);
    tiles.push(['Weapon orbs', has ? (c.orbs || 0) + '/64' : '-', has ? (c.orbs || 0) / 64 : -1]);
    tiles.push(['Gold', has ? fmt(c.gold || 0) : '-', -1]);
    tiles.push(['Weapon skill', has ? Math.floor(sums.w * 100 / WEAPON_MAX) + '%' : '-', has ? sums.w / WEAPON_MAX : -1, 'weapons']);
    tiles.push(['Magic', has ? Math.floor(sums.m * 100 / MAGIC_MAX) + '%' : '-', has ? sums.m / MAGIC_MAX : -1, 'magic']);
    return { has: has, tiles: tiles,
             more: [['Forged', has ? (c.forged || 0) + '/64' : '-', has ? (c.forged || 0) / 64 : -1],
                    ['Party exp', has && c.exp ? fmt(c.exp.reduce(function (a, v) { return a + v; }, 0)) : '-', -1]] };
  }
  /** The card's tiles: two across, each a name, its number and (where it has a whole) a bar. WEAPON SKILL and MAGIC open
   *  their lists (the playbook's "one overall percentage, each level a tap away"). */
  function endTiles(b, c) {
    var t = endTileList(c), has = t.has, tiles = t.tiles, more = t.more;
    // one column where the window is narrow and tall enough for every tile (the side panel), so each name is whole;
    // else two, with FORGED and PARTY EXP where five rows fit
    var gap = 12, minH = 20, one = b.w < 300 && b.h >= (tiles.length + more.length) * 22;
    var cols = one ? 1 : 2, cw = one ? b.w : Math.floor((b.w - gap) / cols);
    if (one || b.h >= 5 * minH + 4) tiles = tiles.concat(more);
    var rowsN = Math.ceil(tiles.length / cols), rh = Math.max(minH, Math.min(30, Math.floor(b.h / rowsN)));
    var top = b.y + Math.max(0, Math.floor((b.h - rowsN * rh) / 2));
    tiles.forEach(function (t, i) {
      var x = b.x + (i % cols) * (cw + gap), y = top + Math.floor(i / cols) * rh, full = t[2] >= 1;
      if (t[3] && has) {                                       // a list a tap away: a faint gold frame round the tile
        g.strokeStyle = 'rgba(248,208,72,0.55)'; g.lineWidth = 1; g.strokeRect(x - 3.5, y - 2.5, cw + 7, rh - 1);
        hit(x - 4, y - 3, cw + 8, rh, function () { end.list = t[3]; }, null, 'end ' + t[3]);
      }
      var vw = TW(t[1], true);
      T(fit(t[0], cw - vw - 6), x, y, 'l', true);
      T(t[1], x + cw - vw, y, full ? 'y' : 'w', true);
      if (t[2] >= 0) kit.bar(g, x, y + 13, cw, 5, t[2], full ? kit.css.y : '#88b8f8');
      end.box.tiles.push({ name: t[0], value: t[1], frac: t[2], box: [x, y, cw, rh], list: t[3] || null });
    });
  }
  /** A tile's list: each weapon (or spirit) down, each hero across, the level and a bar of it to 8. Scrolls where the
   *  window is too short (the Duo's lower screen: 9 rows of 13 in a window 90 high). */
  function endList(b, c, which) {
    var mag = which === 'magic', heroes = mag ? [1, 2] : [0, 1, 2], names = c.names || ['', '', ''];
    var rowsN = 8, lineH = 13, ch = 13 + rowsN * lineH;
    var labs = mag ? SPIRITS : WEAPONS, lw = 0;
    labs.forEach(function (l) { lw = Math.max(lw, TW(l, true)); });
    lw = Math.min(lw + 8, Math.floor(b.w * 0.42));
    var colW = Math.floor((b.w - lw) / heroes.length);
    end.box.list = { which: which, rows: [] };
    scrollBox('end list', b.x, b.y - 2, b.w, b.h + 4, b.w, ch + 2, function () {
      var y = b.y;
      T(mag ? 'MAGIC' : 'WEAPONS', b.x, y, 'y', true);
      heroes.forEach(function (k, j) { var n = fit(names[k] || ['Boy', 'Girl', 'Sprite'][k], colW - 4); T(n, b.x + lw + j * colW, y, 'l', true); });
      for (var i = 0; i < rowsN; i++) {
        var ry = y + 13 + i * lineH, row = [labs[i]];
        T(fit(labs[i], lw - 6), b.x, ry, 'w', true);
        heroes.forEach(function (k, j) {
          var x = b.x + lw + j * colW, lv = skillOf(c, mag, k, i);
          row.push(lv);
          if (lv == null) { T('-', x, ry, 'g', true); return; }
          T(String(lv), x, ry, lv >= 8 ? 'y' : 'w', true);
          kit.bar(g, x + 10, ry + 4, Math.max(6, colW - 16), 4, lv / 8, lv >= 8 ? kit.css.y : '#88b8f8');
        });
        end.box.list.rows.push(row);
      }
    });
  }

  // ------------------------------------------------------------------ main screen
  var ff = false, chestDim = false;      // chestDim: the last frame was a find's card over the dimmed tab (tests: info().chest)
  /** Quiet (the playbook's quiet screen): off the field (the title, its file select, a scene before the field) and in the Dual
   *  before a game runs, and while a scene holds the party: the game's name in its own letters, dimmed, on the backdrop, and
   *  only FF. The logo: the title's own, built from the ROM (rom.js titleLogo, Link 0.13 / Dual 0.17), so it's there
   *  without the title having shown; the game's name in its letters only before a ROM is read. */
  function quietNow() { return !!(rom && (S.ok ? (!S.field || (S.locked || staleNow()) && !doorPhase()) : DUAL)); }
  function drawQuiet(bare) {
    kit.backdrop(g, 0, 0, W, H);
    g.fillStyle = 'rgba(0,0,0,0.45)'; g.fillRect(0, 0, W, H);
    if (bare) return;                                        // a card over it (FOUND, the shop's): the logo's edges showed past it
    var lg = kit.logo();
    g.save(); g.globalAlpha = 0.5;
    if (lg) {
      var s = Math.max(1, Math.min(3, Math.floor(Math.min((W - 24) / lg.width, (H - 24) / lg.height))));
      g.drawImage(lg, (W - lg.width * s) / 2 | 0, (H - lg.height * s) / 2 | 0, lg.width * s, lg.height * s);
    } else {
      var t = 'Secret of Mana', tw = TW(t, true);
      g.translate(W / 2 | 0, H / 2 | 0); g.scale(2, 2);
      T(t, -tw / 2, -6, 'w', true);
    }
    g.restore();
  }
  function drawRun() {
    var tabH = 24;
    runFull = false; runBox = { tabs: {} };                  // the game screen's tour: where each part is, this frame
    // a door until its load is over (doorPhase): the picture from before it over the tabs' strip, the tabs as ever
    doorDrawn = doorPhase();
    if (doorDrawn === 'held') {
      chestDim = false; shopDrawn = null;
      kit.backdrop(g, 0, 0, W, H);
      g.drawImage(heldCv, 0, 0, W, H - tabH, 0, 0, W, H - tabH);
      drawTabs(tabH);
      return;
    }
    // A find in a scene in the field (Dual 0.20 / Link 0.16) is most often a chest, and over in a moment: too short for the
    // whole screen to go quiet. So the tab stays as it is, dimmed above the tabs, with FOUND
    // over it, and no logo. A shop's card and every other scene keep the quiet screen.
    var chest = quietNow() && S.ok && S.field && !!(found && Date.now() <= found.until) && !(S.shop && names);
    chestDim = chest;
    if (quietNow() && !chest) { drawQuiet(!!(S.shop && names) || !!(found && Date.now() <= found.until)); drawShop(); drawFound(); ffTab(tabH); return; }
    shopDrawn = null;
    kit.backdrop(g, 0, 0, W, H);
    // header: where you are, and your gold; the gear at its right end. One line where it fits; else the place over its part
    // (or a long message over two lines), the window 42 high to hold them (0.6: in 30 the frame crossed both lines)
    var right = W - GEAR_W - 6, gp = S.ok ? fmt(S.gold) + ' GP' : '';
    var gpW = TW(gp, true);
    var nm = S.ok ? mapName(S.map) : [problem() && !DUAL ? startPrompt[problem()] || '' : DUAL ? 'Start the game' : '', ''];
    if (S.ok && S.flammie) nm = ['On Flammie', ''];
    // a story hint: the name gold. Link 0.23 / Dual 0.30 put a framed "?" after it (the QC pass's 10: gold alone didn't say
    // it opens anything); Link 0.25 / Dual 0.32 took it out (a box too many by the name, now that
    // the game screen's tour shows the name and says to tap it)
    var room = right - 14 - gpW - 10, room2 = right - 13;            // the first line beside the gold, the second under it
    var top = nm[0], sub = nm[1], one = top + (sub ? ': ' + sub : ''), hc = hintOn() ? 'y' : 'w';  // gold: a story hint, tap for it
    var hl = TW(one, true) <= room ? [one] : sub ? [top, sub] : wrap(top, room, true);
    if (hl.length > 2) hl = [hl[0], hl.slice(1).join(' ')];
    // the gold beside the line it leaves room for: the second when the place's name fits only on a line of its own (the
    // side panel: "Scorpion Army's Ship" was cut beside 999,999 GP)
    var gl = hl.length > 1 && TW(hl[0], true) > room && TW(hl[1], true) <= room ? 1 : 0;
    var headH = hl.length > 1 ? 42 : 30;
    kit.box(g, 0, 0, W, headH);
    gearBtn();
    if (gp) T(gp, right - 4 - gpW, hl.length === 1 ? 9 : gl ? 20 : 8, 'y', true);
    var r0 = hl.length === 1 || !gl ? room : room2, l0 = fit(hl[0], r0);
    if (hl.length === 1) T(l0, 9, 9, hc, true);
    else { T(l0, 9, 8, hc, true); T(fit(hl[1], gl ? room : room2), 9, 20, sub ? 'l' : hc, true); }
    // the tour's frame for the place's name: its line (or lines), inside the header's frame
    runBox.name = [5, 4, Math.max(TW(l0, true), hl.length > 1 ? TW(fit(hl[1], gl ? room : room2), true) : 0) + 8, headH - 8];
    runBox.gear = [W - GEAR_W - 3, 3, GEAR_W, 24];
    // the hint's tap: the whole header up to the gear (0.23; until 0.22 it stopped short of the GP, and on a two-line header
    // short of the first line's end)
    if (hintOn()) hit(0, 0, right + 1, headH, openHint, null, 'hint name');
    // the door warning: a strip of its own over the tabs, the panes above it (0.6: it was laid over their last lines). One line
    // where the short form fits and the whole doesn't.
    var risk = S.ok && S.field ? doorRisk() : null, wls = [];
    if (risk) {
      // 0.23: the short form keeps the reason (QC 13: "Cure LINA before a door." read as an order with none)
      wls = wrap('Cure ' + risk.name + ' before you take a door, or the game may lose them.', W - 24, true);
      var wshort = wrap('Cure ' + risk.name + ' first: a door can lose them.', W - 24, true);
      if (wshort.length < wls.length) wls = wshort;
    }
    var warnH = wls.length ? 14 + 13 * wls.length + 4 : 0;
    var pane = [0, headH, W, H - headH - tabH - warnH], tables = tab === 'gear' || tab === 'skill', onMap = tab === 'map' && mapOk(), spare = null;
    runBox.pane = pane;
    // nothing read from a game yet (the Link with RetroArch up and no game): the panes have nothing to show (0.8: PARTY,
    // GEAR and SKILL each failed on the missing party; the header says what to do)
    if (!S.ok || !S.chars) {
      T(S.chars ? 'Waiting for the game' : 'No game yet', 10, headH + 10, 'g', true);
      drawTabs(tabH);
      return;
    }
    mapCover = onMap ? fightHeight(pane[3] - 8) : 0;    // the fight card's room at MAP's top: no place names under it
    if (onMap) mapPane.apply(null, pane);
    else if (tab === 'gear') gearPane.apply(null, pane);
    else if (tab === 'skill') skillPane.apply(null, pane);
    else spare = partyPane.apply(null, pane);
    // the fight card: over MAP at its top; on PARTY in the room under the characters (the most hurt first if not all fit)
    var fh = tables ? 0 : onMap ? fightCard(pane[0], pane[1], pane[2], pane[3] - 8)
      : fightCard(pane[0], pane[1] + pane[3] - spare - 6, pane[2], spare);         // its window 4 under the columns
    if (wls.length) {
      var ry0 = H - tabH - warnH + 2, bh = warnH - 4;
      kit.box(g, 4, ry0, W - 8, bh, 'rgba(120,24,24,0.92)');
      wls.forEach(function (l, i) { T(l, 12, ry0 + 7 + i * 13, 'w', true); });
    }
    if (!tables) selCard.apply(null, pane);
    // a find in a scene: the screen steps back under the card (the header, the pane and the door warning; the tabs and FF
    // as they are), as the quiet screen's dim
    if (chest) { g.fillStyle = 'rgba(0,0,0,0.45)'; g.fillRect(0, 0, W, H - tabH); }
    drawFound();                                       // a find stays a few seconds after the chest's scene ends
    // the party's menus and the pause hold the game: the page steps back with it
    if (!chest && S.ok && S.field && (S.ring || raStatus().state === 'PAUSED')) { g.fillStyle = 'rgba(0,0,0,0.45)'; g.fillRect(pane[0], pane[1], pane[2], pane[3]); }
    drawTabs(tabH);
    // the whole game screen is up: its tour can frame its parts (not as the party walks in from a door: it waits, as quiet)
    runFull = !chest && !!S.field && !doorDrawn;
    // the picture a door holds: the last drawn in play, nothing over its pane
    if (runFull && !S.locked && !staleNow() && !S.ring && raStatus().state !== 'PAUSED') {
      if (heldCv.width !== W || heldCv.height !== H) { heldCv.width = W; heldCv.height = H; }
      heldG.drawImage(cv, 0, 0); heldAt = Date.now();
    }
    (void fh);
  }
  // the Dual's FF lit as the game runs (Dual 0.29: its FAST key and combo toggle the same fast-forward; N.ff(3) only reads it)
  function ffTab(tabH) { if (N && N.ff) ff = !!N.ff(3); runBox.ff = [W - 34, H - tabH, 32, tabH]; button('FF', W - 34, H - tabH, 32, tabH, function () { ff = N && N.ff ? N.ff(2) : !ff; if (N && N.send && !N.ff) N.send('FAST_FORWARD'); }, ff); }
  /** The tabs share the whole bottom up to FF (the family's layout): MAP, PARTY, GEAR, SKILL, then FF (since 0.6;
   *  Grandia Link's order). MAP in the Link since 0.7, once the ROM is read. */
  function drawTabs(tabH) {
    var ty = H - tabH, tabs = (mapOk() ? [['MAP', 'map']] : []).concat([['PARTY', 'party'], ['GEAR', 'gear'], ['SKILL', 'skill']]), end = W - 34 - 2;
    var tw = Math.floor((end - 2 - (tabs.length - 1) * 2) / tabs.length);
    tabs.forEach(function (t, i) {
      var x = 2 + i * (tw + 2), w = i === tabs.length - 1 ? end - x : tw;
      runBox.tabs[t[1]] = [x, ty, w, tabH];
      button(t[0], x, ty, w, tabH, function () { if (t[1] === 'map' && tab === 'map') { follow = true; drag = null; } tab = t[1]; setPref('tab', tab); sel = null; }, tab === t[1]);
    });
    ffTab(tabH);
  }

  // ------------------------------------------------------------------ loop
  /* A drawing error is painted over the screen's top line, and kept for the tests (__som.info().drawErr): a page that catches
   * its own errors never raises one to Playwright (0.8: the Link's no-game screen had failed since 0.5, every test passing). */
  var lastDraw = 0, drawErr = null;
  function frame(t) {
    requestAnimationFrame(frame);
    if (t - lastDraw < 30) return;
    lastDraw = t;
    hits = []; drawnLog.miss = []; drawnLog.ai = {}; drawnLog.aiCard = null; drawnLog.aiHit = {}; drawnLog.statsCard = null; drawnLog.cols = {};
    drawnLog.castTags = {}; drawnLog.castHit = {}; drawnLog.cast = null; drawnLog.scrolls = {}; drawnLog.skill = null; drawnLog.tools = null; drawnLog.next = null; drawnLog.gear = null; frameNo++;
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.imageSmoothingEnabled = false;
    g.fillStyle = '#000'; g.fillRect(0, 0, W, H);           // every frame from black: nothing left from the last screen
    try {
      if (runOn()) runPrep();
      if (end.open) { if (endSmallNow()) drawEndSmall(); else if (end.view === 'pad') drawPad(); else drawEnd(); }   // THE END (Link 0.32 / Dual 0.44): the whole screen; small once signed on one screen (0.33)
      else if (screen === 'start') drawStart(); else drawRun();
      if (overlay === 'settings') { hits = []; drawSettings(); }
      else if (overlay === 'states' && statesOn()) { hits = []; drawStates(); }
      else if (overlay === 'hint') { hits = []; drawHint(); }
      tourCard = null; runCard = null;
      if (screen === 'start' && !end.open && !overlay && tourAt >= 0) { hits = []; drawTour(); }
      // the game screen's tour: by itself the first time the field is calm (drawn from the next frame, on its first step's
      // tab); while the screen isn't whole (a scene) it waits
      if (screen === 'run' && !overlay && runAt < 0 && !runAsked && runFull && runCalm() && !pref('runTourDone', false)) { runAsked = true; runStart(); }
      else if (runOn() && runFull) { hits = []; drawRunTour(); }
    } catch (e) {
      drawErr = String(e && e.message || e) + (e && e.stack ? ' | ' + String(e.stack).split('\n').slice(1, 3).join(' ').replace(/\s+/g, ' ') : '');
      g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1;
      g.fillStyle = '#000'; g.fillRect(0, 0, W, 12); g.fillStyle = '#f44'; g.font = '8px monospace'; g.fillText(String(e && e.message || e).slice(0, 60), 2, 9);
    }
    if (LOOK) LOOK.show(cv);
  }
  if (N && N.lastHang) { try { hangMsg = N.lastHang() || ''; } catch (e) {} }
  loadRom();
  sendCards();                                                 // the Dual's SIGNED CARDS: the page's own, and what the app deleted
  setInterval(function () { try { poll(); } catch (e) { S.err = String(e); } }, 66);
  requestAnimationFrame(frame);
  window.addEventListener('keydown', function (e) {
    if (overlay === 'states') {
      var k = { ArrowUp: 'up', ArrowDown: 'down', ArrowLeft: 'left', ArrowRight: 'right' }[e.key];
      if (k) { stMove(k); return; }
      if (e.key === 'Enter' || e.key === ' ') { stTap(stSel); return; }
      if (e.key === 'Escape' || e.key === 'Backspace') { stTap(8); return; }
    }
    if ((e.key === 'Escape' || e.key === 'Backspace') && end.open && !overlay) {   // the card: a list or the signed cards back
      if (end.view === 'pad') foldPad(); else if (end.list) end.list = null; else if (end.view === 'hall') end.view = 'card';
      return;
    }
    if ((e.key === 'Escape' || e.key === 'Backspace') && tourAt >= 0 && screen === 'start') { tourEnd(); return; }
    if ((e.key === 'Escape' || e.key === 'Backspace') && runOn()) { runEnd(); return; }
    if (e.key === 'Escape' || e.key === 'Backspace') { if (overlay) overlay = null; else if (sel) sel = null; }
  });

  // test hooks
  window.__somStates = { open: function () { openStates(); }, tap: function (i) { stTap(i); }, move: function (k) { stMove(k); }, select: function (i) { stSel = i; }, armMs: function (ms) { ST_ARM_MS = ms; },
    state: function () { return { on: statesOn(), overlay: overlay, arm: stArm && stArm.until > Date.now() ? { n: stArm.n, act: stArm.act } : null, line: stLine()[0], sel: stSel, buttons: stBtns, back: stBack, cards: stCards, W: W, H: H }; } };
  window.__somHint = {
    open: function () { if (hintOn()) openHint(); return overlay === 'hint'; }, reveal: function () { if (S.step) { hintLevel = 1; setPref('hintSeen', S.step.key); } },
    forget: function () { setPref('hintSeen', 0); setPref('hintMap', 0); hintLevel = 0; },
    showMap: function (on) { if (S.step) setPref('hintMap', on ? S.step.key : 0); },
    where: function (name) {                                // a hint button's middle in the window's pixels, for a real tap
      var i = hintBtns.indexOf(name), r = cv.getBoundingClientRect();
      if (i < 0 || overlay !== 'hint') return null;
      var b = hintRects[i];
      return { x: r.left + (b[0] + b[2] / 2) * r.width / W, y: r.top + (b[1] + b[3] / 2) * r.height / H };
    },
    state: function () {
      var st = S.step, r = st && S.ok && !hintWait() ? hintWay() : null, lead = S.chars && (S.chars[S.leader] || S.chars[0]);
      var aim = st && lead && tab === 'map' && mapArt ? hintAim(lead) : null, gl = st ? hint.goal(st, S.flags) : null;
      return { on: hintOn(), step: st ? st.n : null, key: st ? st.key : null, at: st ? st.at : null, map: S.map, path: r ? r.maps : null, overlay: overlay, level: hintLevel, buttons: hintBtns,
        shown: hintShown(), seen: pref('hintSeen', 0), aim: aim, drawn: tab === 'map' ? aimDrawn : null, tab: tab, lead: lead ? [lead.x, lead.y] : null,
        goal: gl, sky: !!S.flammie, kinds: r ? r.kinds : null, here: !!r && r.at, off: r ? r.ways : null, link: r ? r.link : null, spot: r ? r.spot : null, shut: !!r && r.shut,
        cost: r ? r.cost : null, regs: r && r.reg ? Object.keys(r.reg.cells).length : -1, back: [u16(0xCE08), u16(0x10E)], words: r ? r.at ? 'You are here.' : wayOn(r) : null, press: !!r && r.press, mark: r ? wayMark(r) : null,
        wait: hintWait(), door: doorPhase(), lines: overlay === 'hint' ? drawnLog.hint : null,                     // the pop-up's lines as last drawn, wrapped
        ways: r && r.at ? hint.setters(S.map, gl.f, S.flags) : null };
    } };
  window.__som = { S: S, fight: fight, set: function (k, v) { if (k === 'tab') tab = v; else if (k === 'screen') screen = v; else if (k === 'overlay') overlay = v; else if (k === 'zoom') cam.z = v; else if (k === 'sel') sel = v; else if (k === 'skillTab') skillTab = v; else if (k === 'lives') livesOpen = !!v; else if (k === 'remap') mapArt = null;
      else if (k === 'miss') missAt[v[0]] = { at: Date.now(), sp: v[1] }; else if (k === 'missMs') MISS_MS = v;   // tests (0.21)
      else if (k === 'ending') endTest = v;                                                                         // tests (0.34)
      else if (k === 'exit') exitOpen = v == null ? null : { map: S.map, key: v };                                    // tests (Dual 0.24)
      else if (k === 'tools') toolsOpen = !!v; else if (k === 'pref') setPref(v[0], v[1]);                            // tests (Dual 0.53)
      else if (k === 'castNow') { castNow = v; castBy = {}; castPending = null; } },  // tests: TAP TO CAST's last cast (proposed)
    exits: function () {                                    // tests (Dual 0.24): each band's tap box, the one open, its name as drawn
      var e = drawnLog.exits; return e ? { open: e.open, bands: e.bands, name: e.name, z: cam.z, map: S.map } : null;
    },
    hitAt: function (x, y) { var h = find([x, y]); return h ? h.band || h.tag || (h.fn ? 'other' : 'none') : null; },   // which tap is at page px (x, y)
    layout: function () {                                   // tests (Dual 0.53, layoutpage.py): MAP's buttons, NEXT SKILL, GEAR's list
      return { tools: drawnLog.tools, next: drawnLog.next, gear: drawnLog.gear, exits: drawnLog.exits && tab === 'map' ? drawnLog.exits.all : null,
        follow: follow && !drag, z: cam.z, tab: tab, skillTab: skillTab, prefs: { exits: pref('mapExits', false), ready: pref('gearReady', false) }, W: W, H: H };
    },
    world: function () { return tab === 'map' && drawnLog.world ? drawnLog.world : null; },   // tests (Dual 0.54, worldpage.py)
    box: function (k) { return runBox[k] || null; },         // tests (Dual 0.53): a part's box, as the tour frames it
    hits: function () {                                     // tests (Link 0.23 / Dual 0.30): every tap box of the last frame, in
      return hits.map(function (h, i) { return [h.x, h.y, h.w, h.h, h.label || h.tag || (h.band ? 'way ' + h.band : h.fn ? 'other' : 'none'), i]; });   // search order's reverse
    },
    misses: function () {                                   // tests: each monster's last MISS (0.21), and where they come from
      var out = {}; Object.keys(missAt).forEach(function (k) { out[k] = { sp: missAt[k].sp, ago: Date.now() - missAt[k].at, seq: missAt[k].seq }; });
      return { at: out, seq: missSeq, src: N && N.misses ? 'core' : 'dodge', hot: missHot };
    },
    ai: function () {                                       // tests: each hero's AI setting as read, and the grids drawn (0.21)
      return { set: [0, 1, 2].map(aiOf), raw: Array.prototype.slice.call(RAM.subarray(0xCC73, 0xCC80)), chips: drawnLog.ai, card: drawnLog.aiCard, tapped: aiTap, canSet: AI_SET,
        hits: drawnLog.aiHit };                             // each grid's tap box (Link 0.22)
    },
    stats: function () { return { card: drawnLog.statsCard, sel: sel, cols: drawnLog.cols }; },   // tests (Link 0.22): the stats card as drawn
    scroll: function () {                                   // tests (Link 0.29 / Dual 0.40, thorfit.py): each scrolling view of the
      var v = {};                                           // last frame, SKILL's layout, the faces as drawn
      Object.keys(drawnLog.scrolls).forEach(function (k) { var s = drawnLog.scrolls[k]; v[k] = { view: s.view, size: s.size, at: s.at, max: s.max }; });
      return { views: v, skill: drawnLog.skill, sel: sel, face: drawnLog.face, tab: tab, W: W, H: H, pane: runBox.pane };
    },
    cast: function () {                                     // TAP TO CAST (proposed): on or not, each CAST, its tap, the card, the last
      return { on: CAST, info: castData, tags: drawnLog.castTags, hits: drawnLog.castHit, card: drawnLog.cast, sel: sel, now: castNow, by: castBy,
        spirits: S.chars ? [1, 2].map(function (k) { return castSpirits(k).map(function (s) { return SPIRITS[s]; }); }) : null,
        party: S.chars ? S.chars.map(function (c) { return [c.k, !!c.joined, c.hp, c.hpMax, c.mp, c.mpMax, charNote(c)[0], canCast(c)]; }) : null };
    },
    sprite: function (k) {                                  // tests: actor k's picture as the page draws it, RGBA as base64
      var im = k < 3 ? (sprites ? sprites.actor(RAM, k, null) : null) : foePic(k);
      if (!im) return null;
      var d = im.cvs.getContext('2d').getImageData(0, 0, im.w, im.h).data, s = '';
      for (var i = 0; i < d.length; i++) s += String.fromCharCode(d[i]);
      return { w: im.w, h: im.h, fx: im.fx, fy: im.fy, rgba: btoa(s) };
    },
    still: function (k) {                                   // tests: a still picture (0.11), RGBA as base64: hero k (0-2),
      var im = k < 3 ? heroStillPic(k) : null, c = k < 3 ? (im && im.cvs) : foeStill(k - 3);   // or kind k - 3's
      if (!c) return null;
      var cv2 = document.createElement('canvas'); cv2.width = c.width; cv2.height = c.height;
      var g2 = cv2.getContext('2d'); g2.drawImage(c, 0, 0);
      var d = g2.getImageData(0, 0, c.width, c.height).data, s = '';
      for (var i = 0; i < d.length; i++) s += String.fromCharCode(d[i]);
      return { w: c.width, h: c.height, rgba: btoa(s) };
    },
    drawn: function () { return drawnLog; },
    // tests (Link 0.32 / Dual 0.44, tests/endcard.py): the end card's state, its layout as drawn last, the signed cards
    end: function () {
      return { open: end.open, manual: end.manual, auto: end.auto, shut: end.shut, inEnd: end.inEnd, now: endingNow(), view: end.view,
        list: end.list, hallAt: end.hallAt, saved: end.saved, msg: end.msg, strokes: end.sig.length,
        points: end.sig.reduce(function (a, s) { return a + s.length; }, 0), snap: end.snap, box: end.box, hall: loadHall().length,
        ended: ended(), W: W, H: H,
        compact: end.compact, smallNow: end.open && endSmallNow(), small: end.small,   // (Link 0.33)
        full: end.full, pad: end.view === 'pad' ? end.pad : null, sig: end.sig, waiting: Date.now() - end.padAt < PAD_WAIT, signing: signing, menuCards: menuCards() };   // (Link 0.34)
    },
    endOpen: function (manual) { openEnd(manual !== false); }, endBack: function () { return reopenEnd(false); },
    endHall: function () { return loadHall(); },
    endReset: function () { try { localStorage.removeItem('soml.hall'); localStorage.removeItem('soml.ended'); } catch (e) {} closeEnd(false); end.shut = false; end.inEnd = false; endSeen = 0; },
    kinds: function () { return Object.keys(pics).map(Number); },
    found: function () { return found ? found.gains : null; },
    foundCard: function () { return found ? foundDrawn : null; },   // tests: the FOUND card's lines as drawn last (0.20)
    peek: function (a, n) { return Array.prototype.slice.call(RAM.subarray(a, a + n)); },  // tests: the page's copy of memory (0.20)
    shop: function () { return { now: S.shop, drawn: shopDrawn }; },   // tests: the shop's item now, and the card as drawn (0.13)
    icon: function (k, p, grey) {                            // tests: ring icon k in palette p (or grey) as the page draws it (0.14)
      var c = ringIcon(k, p, !!grey); if (!c) return null;
      var d = c.getContext('2d').getImageData(0, 0, 16, 16).data, s = '';
      for (var i = 0; i < d.length; i++) s += String.fromCharCode(d[i]);
      return btoa(s);
    },
    actors: function () {                                   // tests: the objects 3-14 as MAP reads them
      var out = [];
      for (var k = 3; k < 15; k++) {
        var ab = 0xE000 + k * 0x200, im = foePic(k);
        out.push({ k: k, fresh: isFresh(ab + 0x180, 1000), sp: u8(ab + 0x180), x: u16(ab + 2), y: u16(ab + 4), sx: s16(ab + 0x20), sy: s16(ab + 0x22),
          pic: im ? [im.w, im.h, im.fx, im.fy] : null });
      }
      return out;
    },
    logo: function () { var l = kit.logo(); return l ? [l.width, l.height, l === kit.logoImg ? 'cut' : 'rom'] : null; },
    logoPixels: function () {                                // tests: the quiet screen's logo, RGBA as base64, and where
      var l = kit.logo(); if (!l) return null;               // it sits on the title's 16 x 6 tiles (rom.js titleLogo)
      var c = l.getContext ? l : null;
      if (!c) { c = document.createElement('canvas'); c.width = l.width; c.height = l.height; c.getContext('2d').drawImage(l, 0, 0); }
      var d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data, s = '';
      for (var i = 0; i < d.length; i++) s += String.fromCharCode(d[i]);
      return { w: c.width, h: c.height, ox: l.ox || 0, oy: l.oy || 0, src: l === kit.logoImg ? 'cut' : 'rom', rgba: btoa(s) };
    },
    mapPixels: function (x, y, w, h) {                     // tests: a window of MAP's picture, RGB, as base64
      if (!mapArt) return null;
      var d = mapArt.cvs.getContext('2d').getImageData(x, y, w, h).data, s = '';
      for (var i = 0; i < d.length; i += 4) s += String.fromCharCode(d[i], d[i + 1], d[i + 2]);
      return { W: mapArt.W, H: mapArt.H, io: mapArt.io, l2: mapArt.l2, rgb: btoa(s) };
    },
    tiles: function () {                                   // tests: the Link's tiles for this place now (rom.js), as base64
      if (!rom || !S.ok) return null;
      read(SOM.ANIM_TABLES); read(SOM.animReads(RAM));
      var v = SOM.animate(rom.bgTiles(S.map).slice(), RAM, rom.d, null), s = '';
      for (var i = 0; i < v.length; i++) s += String.fromCharCode(v[i]);
      return btoa(s);
    },
    poll: poll, loadRom: loadRom, info: function () { return { W: W, H: H, rom: !!rom, problem: problem(), err: S.err, field: S.field, quiet: quietNow(), chest: chestDim, door: doorPhase(), doorDrawn: doorDrawn, heldAt: heldAt, stale: staleNow(), cold: coldNow(), lookAt: lookAt, gold: S.ok ? S.gold : null, map: S.map, hits: hits.length, tab: tab, fight: fight.list.length, boss: fight.boss ? fight.boss.name : null, drawErr: drawErr }; },
    tw: function (s) { return TW(s, true); },               // tests (Link 0.23 / Dual 0.30): a line's width in the letters
    // tests (Link 0.23): the start screen's tour. tour() is the last frame's card (null when none showed), its step list and
    // the screen's boxes; tourGo(n) shows step n (-1 none, without marking it seen), tourSeen() its pref
    tour: function () { return { card: tourCard, at: tourAt, steps: tourSteps().map(function (s) { return [s[0], s[1], s[2]]; }), box: startBox, W: W, H: H }; },
    tourGo: function (n) { tourAt = n; }, tourSeen: function () { return pref('tourDone', false); },
    // tests (Link 0.24 / Dual 0.31): the game screen's tour, as tour(): runTourGo(n) shows step n from wherever the player
    // was (-1 ends it without marking it seen, the tab put back), runTourSeen() its pref
    runTour: function () { return { card: runCard, at: runAt, steps: runSteps().map(function (s) { return [s.t, s.s, s.tab || null, s.r || null, s.fb || null]; }), box: runBox, full: runFull, calm: runCalm(), tab: tab, from: runFrom, W: W, H: H, bag: bagShows(runBox.pane) }; },
    runTourGo: function (n) { if (n < 0) { if (runFrom) tab = runFrom; runFrom = null; runAt = -1; } else { if (runAt < 0) runStart(); runAt = n; } runAsked = true; },
    runTourSeen: function () { return pref('runTourDone', false); },
    // tests: as a page that has never shown it (runtour.py: a test that walked it by hand where a fight kept it from coming
    // up by itself marked it seen, so it couldn't come up by itself at the next save)
    runTourReset: function () { delete prefs.runTourDone; try { localStorage.setItem('soml.prefs', JSON.stringify(prefs)); } catch (e) {} runAsked = false; },
    clearErr: function () { drawErr = null; } };
})();
