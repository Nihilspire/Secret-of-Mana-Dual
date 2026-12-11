/* menu.js - launcher and pause menu for Secret of Mana Dual. Talks to MainActivity.Host (window.Host).
 * Drawn at SNES scale with the Link page's own kit (../link/rom.js, kit.js), decoded from the player's ROM: the game's
 * letters (8 x 12, spaced 8 as the game spaces them), its text window in the player's own Window Edit style. Nothing from
 * the game ships. Before a ROM is picked, kit.js's plain stand-in draws the same screens in a system font.
 * Structure (pages, pad navigation, rebinding, the Konami code, the crash report, save states) from Soul Blazer Dual 0.11's
 * menu (River King Dual 0.17's). */
(function () {
  'use strict';
  var SOM = window.SOM;
  var H0 = window.Host || {   // browser preview stub
    info: function () { return JSON.stringify({ version: 'dev', mode: 'launcher', rom: { present: false }, auto: false, settings: {}, slots: [], screens: {} }); },
    rom: function () { return ''; }, binds: function () { return '[]'; }
  };
  var cv = document.getElementById('c'), ctx = cv.getContext('2d');
  var W = 256, H = 224, info = {}, page = 'main', sel = 0, scroll = 0, rows = [], tick = 0, toastMsg = '', toastT = 0;
  var thumbs = {}, binds = [], waiting = -1, confirm = null, shownRows = [0, 0];
  // the windows' theme follows the Link page's GREY WINDOWS setting (the same app's storage)
  try { var lp = JSON.parse(localStorage.getItem('soml.prefs') || '{}'); if (SOM.setTheme) SOM.setTheme(lp.grey === false ? 'blue' : 'grey'); } catch (e) {}
  var kit = new SOM.Plain(), kitFor = '';

  // ------------------------------------------------------------------ the look, from the player's ROM
  function loadKit() {
    var rom = info.rom || {};
    var key = rom.present && rom.ok ? rom.crc : '';
    if (key === kitFor) return;
    kitFor = key; kit = new SOM.Plain();
    if (!key) return;
    try {
      var parts = [], total = 0, off = 0;
      for (;;) { var b = SOM.b64(H0.rom(off, 0x40000) || ''); if (!b.length) break; parts.push(b); total += b.length; off += b.length; if (b.length < 0x40000) break; }
      var all = new Uint8Array(total), o = 0;
      parts.forEach(function (p) { all.set(p, o); o += p.length; });
      kit = new SOM.Kit(new SOM.Rom(all));
    } catch (e) { kit = new SOM.Plain(); }
  }
  // The game's letters, 8 pixels a letter as the game spaces them (so a word's width is its length x 8); 12 high
  function T(s, x, y, c) { kit.text(ctx, String(s), Math.round(x), Math.round(y), c || 'w', false); }
  function TC(s, x, y, c) { T(s, x - String(s).length * 4, y, c); }
  function TR(s, x, y, c) { T(s, x - String(s).length * 8, y, c); }
  function BIG(s, x, y, c) { kit.text(ctx, String(s), Math.round(x - String(s).length * 4), Math.round(y), c || 'w'); }
  function box(x, y, w, h) { kit.box(ctx, Math.round(x), Math.round(y), Math.round(w), Math.round(h)); }
  function cursor(x, y) {                      // a gold arrowhead beside the row
    ctx.fillStyle = kit.css.y;
    for (var i = 0; i < 5; i++) ctx.fillRect(Math.round(x) + i, Math.round(y) + 1 + i, 1, 10 - 2 * i);
  }

  function refreshInfo() {
    try { info = JSON.parse(H0.info()); } catch (e) { info = {}; }
    info.settings = info.settings || {};
    loadKit();
  }
  window.refresh = function () { refreshInfo(); if (page === 'ach') loadAch(); build(); draw(); };   // 0.33: the list read again
  window.show = function (mode) { hidden = false; refreshInfo(); page = 'main'; sel = 0; scroll = 0; confirm = null; thumbs = {}; stack = []; arm = null; stMsgUntil = 0; build(); draw(); };
  // the launcher's scene (scene.js) animates only while the menu can be seen: the app calls sleep() when it closes the menu
  var hidden = false;
  window.sleep = function () { hidden = true; };
  document.addEventListener('visibilitychange', function () { hidden = document.hidden; });
  function sceneOn() { return !!window.MScene && info.mode !== 'pause'; }
  window.toast = function (m) { toastMsg = m; toastT = tick + 40; draw(); };
  window.onRebind = function () { waiting = -1; loadBinds(); build(); draw(); };
  window.musicStop = window.musicStart = function () {};

  function resize() {
    var r = innerWidth / Math.max(1, innerHeight);
    if (r >= 1) { H = 224; W = Math.max(256, Math.round(224 * r)); } else { W = 256; H = Math.round(256 / r); }
    cv.width = W; cv.height = H; ctx.imageSmoothingEnabled = false;
    if (pv) { var dpr = window.devicePixelRatio || 1; pv.width = Math.max(1, Math.round(innerWidth * dpr)); pv.height = Math.max(1, Math.round(innerHeight * dpr)); }
    draw();
  }
  addEventListener('resize', resize);

  // ------------------------------------------------------------------ pages
  function set(k, v) { H0.set(k, String(v)); info.settings[k] = v; }
  function cycle(k, list, dir) {
    var i = list.indexOf(String(info.settings[k] == null ? list[0] : info.settings[k])); i = (i + (dir || 1) + list.length) % list.length; set(k, list[i]);
  }
  function onoff(v) { return v ? 'ON' : 'OFF'; }
  /** A slot's time, local, as the Dual Playbook has it: TODAY 14:05, YESTERDAY 9:12, NOV 3 14:05. Given a most letters
   *  (a card's room), YESTERDAY's 15 become the date's 12 at most: on the Duo's top screen YESTERDAY 23:59 ran out of the
   *  card (0.8). */
  var MON = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
  function slotTime(t, most) {
    if (!t) return 'EMPTY';
    var d = new Date(t), now = new Date(), hm = d.getHours() + ':' + (d.getMinutes() < 10 ? '0' : '') + d.getMinutes();
    var day = function (x) { return new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime(); };
    var dd = Math.round((day(now) - day(d)) / 864e5), date = MON[d.getMonth()] + ' ' + d.getDate() + ' ' + hm;
    var s = (dd === 0 ? 'TODAY' : dd === 1 ? 'YESTERDAY' : MON[d.getMonth()] + ' ' + d.getDate()) + ' ' + hm;
    return most && s.length > most ? date : s;
  }
  /** A value cut to n letters shows that it was: whole words where it can, then ... */
  function cut(v, n) {
    if (v.length <= n) return v;
    var s = v.substr(0, Math.max(1, n - 3)), sp = s.lastIndexOf(' ');
    if (sp > 0 && (s.length - sp) < 6) s = s.substr(0, sp);
    return s.replace(/ +$/, '') + '...';
  }

  function build() {
    var s = info.settings || {}, rom = info.rom || {};
    rows = [];
    var opt = function (label, value, fn) { rows.push({ label: label, value: value, fn: fn }); };
    var sub = function (label, p) { rows.push({ label: label, value: '', sub: true, fn: function () { go(p); } }); };
    var backRow = function () { rows.push({ label: 'BACK', fn: back }); };
    if (page === 'main') {
      if (info.mode === 'pause') {
        rows.push({ label: 'RESUME', fn: function () { H0.resume(); } });
        rows.push({ label: 'SAVE STATES', fn: function () { go('states'); } });
        if (raSet()) rows.push({ label: 'ACHIEVEMENTS', fn: openAch });     // 0.33: while a set is loaded
        if (!info.linkShown) rows.push({ label: 'LINK SCREEN', fn: function () { H0.showLink(true); } });
        rows.push({ label: 'SETTINGS', fn: function () { go('settings'); } });
        rows.push({ label: 'RESET', fn: function () { ask('RESET THE GAME?', function () { H0.reset(); }); } });
        rows.push({ label: 'QUIT TO TITLE', fn: function () { H0.quit(); } });
      } else {
        if (rom.ok && info.auto) rows.push({ label: 'CONTINUE', fn: function () { H0.start(true); } });
        if (rom.ok) rows.push({ label: info.auto ? 'START OVER' : 'START', fn: function () {
          if (info.auto) ask('START FROM THE TITLE?', function () { H0.start(false); }); else H0.start(false);
        } });
        if (rom.ok) rows.push({ label: 'LOAD STATE', fn: function () { go('states'); } });     // the same page, SAVE dim
        else rows.push({ label: 'PICK ROM', fn: function () { H0.pickRom(); } });
        rows.push({ label: 'SETTINGS', fn: function () { go('settings'); } });
        rows.push({ label: 'EXIT', fn: function () { H0.exit(); } });
      }
    } else if (page === 'states') {
      backRow();                                   // the cards are drawn by statesPage; BACK is the list's only row
    } else if (page === 'settings') {
      sub('DISPLAY', 'display');
      sub('SCREENS', 'screens');
      sub('CONTROLS', 'controls');
      sub('SOUND', 'sound');
      sub('GAMEPLAY', 'gameplay');
      sub('QUALITY OF LIFE', 'qol');
      if (info.ra) sub('RETROACHIEVEMENTS', 'ra');                       // 0.33
      sub('SYSTEM', 'system');
      backRow();
    } else if (page === 'ra') {
      // RETROACHIEVEMENTS (0.33, Portrait of Ruin Dual 0.28's page): softcore only, off at first. LOG IN opens the app's own
      // box for the name and password (the password never comes to this page); only the token RetroAchievements gives
      // back is kept. The lines under the rows say who is logged in, the set, and what is sent.
      var ra = info.ra || {};
      opt('RETROACHIEVEMENTS', onoff(ra.on), function () { H0.raOn(!ra.on); });
      if (ra.user) rows.push({ label: 'LOG OUT', fn: function () { H0.raLogout(); } });
      else rows.push({ label: ra.state === 'busy' ? 'LOGGING IN...' : 'LOG IN', fn: function () { if (ra.state !== 'busy') H0.raLogin(); } });
      if (raSet()) rows.push({ label: 'ACHIEVEMENTS', value: '', sub: true, fn: openAch });
      raLines().forEach(function (l) { rows.push({ head: l[0], note: true, c: l[1] }); });
      backRow();
    } else if (page === 'ach') {
      backRow();                                   // the list is drawn by achPage; BACK is the list's only row
    } else if (page === 'display') {
      opt('WIDESCREEN', onoff(s.wide !== false), function () { set('wide', !(s.wide !== false)); });
      opt('SHAPE', { square: 'SQUARE PIXELS', '4:3': 'TV 4:3', stretch: 'STRETCH' }[s.aspect] || 'SQUARE PIXELS', function (d) { cycle('aspect', ['square', '4:3', 'stretch'], d); });
      opt('INTEGER SCALE', onoff(s.integer), function () { set('integer', !s.integer); });
      opt('SHOW FPS', onoff(s.stats), function () { set('stats', !s.stats); });
      // 0.26, the user's words (the launcher's text pass, Dec 3); since 0.39 the shape is the one WIDESCREEN fits to this
      // screen (Java wideShape: 16:9 on the Duo, as the user wrote it; 3:2 on the Konkr Pocket Advance)
      var shape = s.wideShape === undefined ? '16:9' : s.wideShape;
      if (shape) {
        rows.push({ head: 'WIDESCREEN: ' + shape + ' FULL RENDERING', note: true });
        rows.push({ head: 'FITTED TO THIS SCREEN', note: true });
      } else {
        rows.push({ head: 'WIDESCREEN: NOT ON THIS SCREEN', note: true });
        rows.push({ head: 'IT IS NO WIDER THAN THE GAME', note: true });
      }
      rows.push({ head: 'THE TEXT STAYS SHARP', note: true });
      backRow();
    } else if (page === 'screens') {
      opt('LAYOUT', { second: 'SECOND SCREEN', single: 'ONE SCREEN' }[s.layout] || 'SECOND SCREEN', function (d) { cycle('layout', ['second', 'single'], d); });
      if (s.layout !== 'single') {
        opt('SPLIT', { auto: 'AUTO', off: 'OFF', lr: 'SIDE BY SIDE', tb: 'TOP AND BOTTOM' }[s.split] || 'AUTO', function (d) { cycle('split', ['auto', 'off', 'lr', 'tb'], d); });
        if (s.split === 'lr' || s.split === 'tb') opt('HINGE GAP', (s.gap || 0) + ' DP', function (d) { cycle('gap', ['0', '16', '26', '34', '40'], d); });
        opt('SWAP SCREENS', onoff(s.swap), function () { set('swap', !s.swap); });
        opt('LINK SIDE PANEL', onoff(s.side), function () { set('side', !s.side); });
        opt('SECOND DISPLAY', onoff(s.useExternal), function () { set('useExternal', !s.useExternal); });
      }
      backRow();
    } else if (page === 'controls') {
      opt('TOUCH PAD', String(s.touch || 'auto').toUpperCase(), function (d) { cycle('touch', ['auto', 'on', 'off'], d); });
      opt('PAD OPACITY', (s.padOpacity || 70) + '%', function (d) {
        var v = (s.padOpacity || 70) + 10 * (d || 1); if (v > 100) v = 20; if (v < 20) v = 100; set('padOpacity', v); });
      rows.push({ label: 'CONTROLLER BUTTONS', value: '', sub: true, fn: function () { loadBinds(); go('buttons'); } });
      backRow();
    } else if (page === 'sound') {
      opt('GAME SOUND', onoff(s.audio !== false), function () { set('audio', !(s.audio !== false)); });
      backRow();
    } else if (page === 'gameplay') {
      opt('NO SLOWDOWN', onoff(s.overclock !== false), function () { set('overclock', !(s.overclock !== false)); });
      opt('ALLIES KEEP UP', onoff(s.allies !== false), function () { set('allies', !(s.allies !== false)); });
      opt('SHOW MISSES', onoff(s.misses !== false), function () { set('misses', !(s.misses !== false)); });
      // ENEMY HP (0.43; the user: "Once hurt (Default), Always, Link Panel, and Off"; GameView, HpBars.java)
      opt('ENEMY HP', { hurt: 'ONCE HURT', always: 'ALWAYS', link: 'LINK PANEL', off: 'OFF' }[s.enemyHp] || 'ONCE HURT',
        function (d) { cycle('enemyHp', ['hurt', 'always', 'link', 'off'], d); });
      opt('REWIND', onoff(s.rewind !== false), function () { set('rewind', !(s.rewind !== false)); });
      rows.push({ head: 'NO SLOWDOWN: NO LAG WITH', note: true });
      rows.push({ head: 'MANY MONSTERS OR SPELLS', note: true });
      rows.push({ head: 'ALLIES KEEP UP: A STUCK ALLY', note: true });
      rows.push({ head: 'NO LONGER STOPS YOU, AND IS', note: true });
      rows.push({ head: 'BROUGHT OVER AFTER A SECOND', note: true });
      // 0.26, the user's words, wrapped to fit ("SHOW MISSES: MISS IS DISPLAYED OVER A" is 37 letters)
      rows.push({ head: 'SHOW MISSES: MISS IS', note: true });
      rows.push({ head: 'DISPLAYED OVER A MONSTER', note: true });
      rows.push({ head: 'WHEN A HIT DID NOTHING', note: true });
      rows.push({ head: 'ENEMY HP: BARS OVER MONSTERS,', note: true });
      rows.push({ head: 'BOSSES AT THE TOP RIGHT.', note: true });
      rows.push({ head: 'LINK PANEL: ON THE LINK', note: true });
      rows.push({ head: 'SCREEN\'S FIGHT CARD INSTEAD', note: true });
      // REWIND (0.23): its combo as CONTROLLER BUTTONS has it
      loadBinds();
      var rwb = binds.filter(function (b) { return b.name === 'REWIND'; })[0], rwk = rwb && rwb.keys.length ? rwb.keys[0] : '';
      rows.push({ head: rwk ? 'REWIND: HOLD ' + rwk + ' TO GO' : 'REWIND: SET ITS COMBO IN', note: true });
      rows.push({ head: rwk ? 'BACK. LET GO TO RESUME' : 'CONTROLS, CONTROLLER BUTTONS', note: true });
      if (s.devUnlock) sub('PLAYTEST CODES', 'dev');
      backRow();
    } else if (page === 'qol') {
      // QUALITY OF LIFE (0.25): changes to the game itself, each off by default (native/somqol.inc). The user: "Yes, build
      // all of them as options under Quality of life tab"
      opt('EARLY SWING DAMAGE', onoff(s.qolSwing), function () { set('qolSwing', !s.qolSwing); });
      opt('EARLY SWING AIM', onoff(s.qolAim), function () { set('qolAim', !s.qolAim); });
      opt('FAST RING MENU', onoff(s.qolRing), function () { set('qolRing', !s.qolRing); });
      opt('FAST CHESTS', onoff(s.qolChest), function () { set('qolChest', !s.qolChest); });
      rows.push({ head: 'EARLY SWING DAMAGE: A SWING', note: true });
      rows.push({ head: 'BEFORE 100% DOES TWICE ITS', note: true });   // 0.30: "TWICE THE DAMAGE IT DID"
      rows.push({ head: 'USUAL DAMAGE', note: true });
      rows.push({ head: 'EARLY SWING AIM: A SWING', note: true });
      rows.push({ head: 'BEFORE 100% HAS ACCURACY OF', note: true });
      rows.push({ head: 'ONE AT 100%', note: true });
      rows.push({ head: 'FAST RING MENU: THE RING', note: true });
      rows.push({ head: 'TURNS TWICE AS FAST, AND', note: true });
      rows.push({ head: 'OPENS AND CLOSES SOONER', note: true });
      rows.push({ head: 'FAST CHESTS: ANIMATION', note: true });
      rows.push({ head: 'IN UNDER A SECOND', note: true });
      backRow();
    } else if (page === 'system') {
      rows.push({ label: rom.present ? 'CHANGE ROM' : 'PICK ROM', value: '', sub: true, fn: function () { H0.pickRom(); } });
      opt('SKIP LAUNCHER', onoff(s.skipLauncher), function () { set('skipLauncher', !s.skipLauncher); });
      // IMPORT SAVE (0.31; the user: "Let's have an import save function in options where you can add an srm or sav file
      // from retroarch"): the launcher only, as a running game holds its battery save (MainActivity.pickSave, saveAsk below)
      if (info.mode !== 'pause') rows.push({ label: 'IMPORT SAVE', value: '', sub: true, fn: function () { if (H0.pickSave) H0.pickSave(); } });
      // the launcher's tour again (0.30), from the launcher only: it is about the launcher's rows
      if (info.mode !== 'pause') rows.push({ label: 'APP TOUR', value: '', sub: true, fn: function () { stack = []; page = 'main'; sel = 0; scroll = 0; tourAt = 0; } });
      if (info.mode !== 'pause') {
        rows.push({ head: 'IMPORT SAVE: PICK A .SRM OR', note: true });
        rows.push({ head: '.SAV FILE FROM RETROARCH,', note: true });
        rows.push({ head: 'THEN LOAD YOUR GAME AT THE', note: true });
        rows.push({ head: 'TITLE SCREEN', note: true });
      } else {
        rows.push({ head: 'IMPORT SAVE: QUIT TO TITLE,', note: true });
        rows.push({ head: 'THEN SETTINGS, SYSTEM', note: true });
      }
      rows.push({ head: 'SECRET OF MANA DUAL ' + (info.version || ''), note: true });
      rows.push({ head: 'EMULATION: BSNES HD, GPL 3', note: true });
      rows.push({ head: 'LICENCE: ASSETS/LICENSES', note: true });
      backRow();
    } else if (page === 'dev') {
      rows.push({ head: 'CHEATS FOR TESTING', note: true });
      opt('KEEP HP FULL', onoff(s.codeHp), function () { set('codeHp', !s.codeHp); });
      rows.push({ label: 'REFILL HP AND MP', value: 'GO', fn: function () { toast(H0.dev('hp')); } });
      rows.push({ label: '999999 GP', value: 'GO', fn: function () { toast(H0.dev('gp')); } });
      backRow();
    } else if (page === 'buttons') {
      binds.forEach(function (b, i) {
        if (b.head) rows.push({ head: b.head, note: true });     // COMBOS (0.23): the COMBO KEY, then a row a combo
        rows.push({ label: b.name, value: waiting === i ? 'PRESS A BUTTON' : (b.keys.length ? b.keys.join(' ') : 'NONE'), wait: waiting === i, fn: function () {
          waiting = i; H0.rebind(i); build();
        } });
      });
      if (binds.some(function (b) { return b.head; })) {
        rows.push({ head: 'HOLD THE COMBO KEY, THEN', note: true });
        rows.push({ head: 'PRESS THE OTHER SET KEY', note: true });
      }
      rows.push({ label: 'BACK TO DEFAULTS', fn: function () { H0.resetBinds(); loadBinds(); build(); toast('DEFAULTS RESTORED'); } });
      backRow();
    }
    var first = firstSelectable(); if (sel < first || sel >= rows.length || rows[sel].head) sel = first;
  }
  function loadBinds() { try { binds = JSON.parse(H0.binds()); } catch (e) { binds = []; } }

  // ------------------------------------------------------------------ RetroAchievements (0.33)
  function raSet() { var r = info.ra; return !!(r && r.on && r.game); }
  /** The RETROACHIEVEMENTS page's lines under its rows, [text, colour], 28 letters at most each: who's logged in, the
   *  set, what's sent. RetroAchievements' own words come in the game's letters (MainActivity.raJson, Ra.plain). */
  function raLines() {
    var r = info.ra || {}, up = function (s) { return String(s == null ? '' : s).toUpperCase(); }, l = [];
    var add = function (s, c, most) {                               // a cut one ends "..."
      var w = wrapWords(s, 28), m = most || 9;
      if (w.length > m) { w = w.slice(0, m); w[m - 1] = cut(w[m - 1] + ' ...', 28).replace(/ \.\.\.$/, '...'); }
      w.forEach(function (t) { l.push([t, c || 'l']); });              // 0.34: light, not grey, to be read
    };
    var said = function (e) { return up(e).replace(/[ .]+$/, ''); };   // RetroAchievements' own words
    if (r.user) { add('LOGGED IN AS ' + up(r.user), 'w', 2); add('SOFTCORE POINTS: ' + up(r.points), 'w'); }
    else if (r.state === 'busy') add('LOGGING IN' + (r.saved ? ' AS ' + up(r.saved) : '') + '...', 'l', 2);
    else if (r.state === 'failed') add('COULD NOT LOG IN: ' + said(r.err) + '.', 'r', 3);
    else if (r.err) add((/LOG IN AGAIN/.test(up(r.err)) ? '' : 'LOG IN AGAIN: ') + said(r.err) + '.', 'r', 3);   // as Ra.loginDone
    else add('NOT LOGGED IN', 'l');
    if (r.on) {
      if (r.game) add(up(r.game) + ': ' + r.unlocked + ' OF ' + r.total, 'y', 2);
      else if (r.loading) add('FETCHING THE ACHIEVEMENTS...', 'l');
      else if (r.noSet) add('NO SET FOR THIS ROM', 'r');
      else if (r.gameErr) add('COULD NOT GET THE ACHIEVEMENTS: ' + said(r.gameErr) + '. TRIED AGAIN WHEN YOU GO BACK TO THE GAME.', 'r', 4);
      add('YOUR NAME, THE GAME AND UNLOCKS GO TO RETROACHIEVEMENTS.ORG');
    } else add('OFF: NOTHING IS SENT TO RETROACHIEVEMENTS.ORG');
    return l;
  }
  // Ra.say's line: the page's own lines say the same while it's open, so a toast elsewhere. One that won't fit the
  // toast's 28 (RetroAchievements' own words after it) is shortened to its start: RETROACHIEVEMENTS' page has the rest
  window.say = function (m) {
    m = String(m || '');
    if (m.length > 28) m = /LOG IN AGAIN/.test(m) ? 'RETROACHIEVEMENTS: LOG IN' : m.indexOf(':') > 0 ? m.substr(0, m.indexOf(':')) : m;
    if (page !== 'ra') toast(cut(m, 28));
    refreshInfo(); build(); draw();
  };

  /* ACHIEVEMENTS (0.33, Portrait of Ruin Dual 0.29's page; its user: "We need a way to check the whole list of
   * achivements on device as well"): the loaded set's every achievement (Host.raList, Ra.achievementsJson), grouped as
   * rc_client groups it for a player, in a window that scrolls (pad or finger). From the pause menu and SETTINGS >
   * RETROACHIEVEMENTS while a set is loaded (the launcher's five rows fill a 224-high screen). Up and down move a row
   * (BACK after the last), left and right a group, B goes back. Each: the title (gold once unlocked) and its points, the
   * description, then when it was unlocked or how far along, its kind and how many players have it.
   * 0.34 (the user: "Needs to match PoR RA implmemnetation, with the Icons from RA, Hide amount of players unlocked
   * until it unlocks, etc. Make the text here easier to read as well"): RA's badge at each row's left (grey and dark
   * while locked, a gold edge once won) and the game's icon in the heading, as Portrait of Ruin Dual 0.29 has them;
   * "% OF PLAYERS HAVE IT" only once it's unlocked; the words in the game's letters at its own spacing (0.33 set them
   * tight), 14 px a line, the descriptions light rather than grey. */
  var ach = null, achSel = 0, achTop = 0, achWant = false, achLay = null, achView = null;
  var LH = 14, BADGE = 32;                      // a line's step; a badge's side in game pixels (RA's are 64)
  var BUCKETS = { 6: 'ACTIVE CHALLENGES', 5: 'RECENTLY UNLOCKED', 7: 'ALMOST THERE', 8: 'UNLOCKED, NOT SENT YET',
    1: 'LOCKED', 4: 'UNOFFICIAL', 3: 'NOT CHECKED BY THIS APP', 2: 'UNLOCKED' };
  function loadAch() {
    try { ach = H0.raList ? JSON.parse(H0.raList()) : null; } catch (e) { ach = null; }
    if (ach && !Array.isArray(ach.list)) ach = null;
    achLay = null;
  }
  function achN() { return ach ? ach.list.length : 0; }
  function openAch() { loadAch(); go('ach'); achSel = 0; achTop = 0; achWant = true; }
  /** The first row of each group. */
  function achGroups() {
    var g = [];
    if (ach) ach.list.forEach(function (a, i) { if (!i || a.b !== ach.list[i - 1].b) g.push(i); });
    return g;
  }
  function achPad(k) {
    var n = achN(), g = achGroups();
    if (k === 'back') { back(); return; }
    if (k === 'ok') { if (achSel >= n) back(); return; }
    if (k === 'up') achSel = (achSel + n) % (n + 1);
    else if (k === 'down') achSel = (achSel + 1) % (n + 1);
    else if (k === 'right') { var nx = g.filter(function (i) { return i > achSel; })[0]; achSel = nx === undefined ? n : nx; }
    else if (k === 'left') { var pv = g.filter(function (i) { return i < achSel; }); achSel = pv.length ? pv[pv.length - 1] : 0; }
    achWant = true;
  }
  /** Lines no wider than px in the game's letters (tight: set by their ink, as 0.33 had them), at most max, the last
   *  ending "..." where cut; a word too long for a line is cut. */
  function wrapFit(s, px, max, tight) {
    var out = [], line = '';
    String(s || '').split(' ').forEach(function (w) {
      if (!w) return;
      while (kit.width(w, tight) > px && w.length > 1) {
        if (line) { out.push(line); line = ''; }
        var k = w.length; while (k > 1 && kit.width(w.substr(0, k), tight) > px) k--;
        out.push(w.substr(0, k)); w = w.substr(k);
      }
      var t = line ? line + ' ' + w : w;
      if (kit.width(t, tight) <= px) line = t; else { out.push(line); line = w; }
    });
    if (line) out.push(line);
    if (max && out.length > max) {
      out = out.slice(0, max);
      var last = out[max - 1];
      while (last && kit.width(last + '...', tight) > px) last = last.substr(0, last.length - 1);
      out[max - 1] = last.replace(/ +$/, '') + '...';
    }
    return out;
  }
  /** An achievement's line under its description: when it was unlocked or how far along, its kind, and (0.34: only
   *  once it's unlocked, the user: "Hide amount of players unlocked until it unlocks") how many players have it. */
  function achStatus(a) {
    var s = [], won = a.time > 0;
    if (won) { var d = new Date(a.time * 1000); s.push('UNLOCKED ' + MON[d.getMonth()] + ' ' + d.getDate() + ' ' + d.getFullYear()); }
    else if (a.b === 3) s.push('THIS APP CAN\'T CHECK IT');
    else if (a.prog) s.push('PROGRESS ' + a.prog);
    else s.push('LOCKED');
    if (a.type === 1) s.push('MISSABLE');
    else if (a.type === 2) s.push('PROGRESSION');
    else if (a.type === 3) s.push('WIN CONDITION');
    if (won && a.rarity > 0) s.push((a.rarity >= 10 ? Math.round(a.rarity) : (+a.rarity).toFixed(1)) + '% OF PLAYERS HAVE IT');
    return s;
  }
  /** achStatus's parts, a line broken only between them where each fits (no "IT" left on a line of its own). */
  function wrapParts(parts, px, max) {
    var out = [], line = '';
    parts.forEach(function (p, k) {
      var piece = p + (k < parts.length - 1 ? ',' : ''), t = line ? line + ' ' + piece : piece;
      if (!line || kit.width(t) <= px) line = t; else { out.push(line); line = piece; }
    });
    if (line) out.push(line);
    var wide = out.some(function (l) { return kit.width(l) > px; });
    return wide || (max && out.length > max) ? wrapFit(parts.join(', '), px, max) : out;
  }
  /** Every row's place in the list (game pixels from its top), for a list iw wide: [kind, index, y, h, lines]. The
   *  text starts right of the badge (tx from the row's left); the points sit at the title's right, or where that
   *  would leave the title under 14 letters a line (a narrow screen), first on the status line. */
  function achLayout(iw) {
    if (achLay && achLay.iw === iw && achLay.ach === ach) return achLay;
    var rowsA = [], y = 0, count = {}, tx = BADGE + 2 + 8, tw = iw - tx - 4;   // 4: clear of the picked row's frame
    if (ach) ach.list.forEach(function (a) { count[a.b] = (count[a.b] || 0) + 1; });
    if (ach) ach.list.forEach(function (a, i) {
      if (!i || a.b !== ach.list[i - 1].b) { rowsA.push({ kind: 'head', i: i, y: y, h: 16, text: (BUCKETS[a.b] || 'OTHER') + ': ' + count[a.b] }); y += 16; }
      var pts = (+a.pts || 0) + (a.pts === 1 ? ' POINT' : ' POINTS'), pw = kit.width(pts), side = tw - pw - 8 >= 14 * 8;
      var parts = achStatus(a);
      if (!side) parts.unshift(pts);
      var title = wrapFit(a.title, side ? tw - pw - 8 : tw, 2), desc = wrapFit(a.desc, tw, 4), st = wrapParts(parts, tw, 4);   // 4: a 256-wide screen's, uncut
      var bar = a.prog && !(a.time > 0) ? 6 : 0;
      var h = Math.max(3 + BADGE + 2 + 3, 3 + LH * (title.length + desc.length + st.length) + bar + 2);
      rowsA.push({ kind: 'ach', i: i, y: y, h: h, title: title, desc: desc, st: st, pts: side ? pts : '', bar: bar, a: a });
      y += h + 3;
    });
    achLay = { iw: iw, ach: ach, rows: rowsA, total: y, tx: tx, tw: tw };
    return achLay;
  }
  /* RA's pictures (0.34): the kept files Ra.achievementsJson names (file:// URLs), loaded once each, drawn on their
   * own canvas over the menu at the screen's full resolution (#pics: the menu's canvas is 224 game pixels high, which
   * would leave a 64-pixel badge a blur of 32). Each is asked for with its place in game pixels; a picture not here
   * yet leaves its dark square. */
  var pv = document.getElementById('pics'), pctx = pv && pv.getContext ? pv.getContext('2d') : null, pics = [], picCache = {};
  function picImg(u) {
    // only the app's own kept pictures (file://); on a page the tests serve over HTTP, their made-up /ra-test/ ones
    if (!/^file:\/\/\//.test(u || '') && !(location.protocol === 'http:' && /^\/ra-test\/[\w-]+\.png$/.test(u || ''))) return null;
    var im = picCache[u];
    if (im !== undefined) return im || null;
    picCache[u] = false;
    var img = new Image();
    img.onload = function () { picCache[u] = img; draw(); };
    img.src = u;
    return null;
  }
  /** A picture's square in game pixels: a 1-px edge (gold when won) round a dark well, the picture over it. */
  function pic(u, x, y, s, won, grey, clip) {
    ctx.fillStyle = won ? kit.css.y : '#5a5a66'; ctx.fillRect(x, y, s + 2, s + 2);
    ctx.fillStyle = '#16161c'; ctx.fillRect(x + 1, y + 1, s, s);
    if (u) pics.push({ u: u, x: x + 1, y: y + 1, s: s, grey: !!grey, clip: clip || null, shown: !!picImg(u) });
  }
  function drawPics() {
    if (!pctx) return;
    pctx.setTransform(1, 0, 0, 1, 0, 0);
    pctx.clearRect(0, 0, pv.width, pv.height);
    if (!pics.length || crashLines() || confirm) return;
    var sx = pv.width / W, sy = pv.height / H, tb = toastT > tick ? [W / 2 - (toastMsg.length * 8 + 24) / 2, H - 46, toastMsg.length * 8 + 24, 24] : null;
    pctx.imageSmoothingEnabled = true;
    if ('imageSmoothingQuality' in pctx) pctx.imageSmoothingQuality = 'high';
    pics.forEach(function (p) {
      var im = picImg(p.u);
      if (!im) return;
      if (tb && p.x < tb[0] + tb[2] && p.x + p.s > tb[0] && p.y < tb[1] + tb[3] && p.y + p.s > tb[1]) return;   // under the toast
      pctx.save();
      if (p.clip) { pctx.beginPath(); pctx.rect(p.clip[0] * sx, p.clip[1] * sy, p.clip[2] * sx, p.clip[3] * sy); pctx.clip(); }
      var x = Math.round(p.x * sx), y = Math.round(p.y * sy), w = Math.round((p.x + p.s) * sx) - x, h = Math.round((p.y + p.s) * sy) - y;
      var canFilter = 'filter' in pctx;
      if (p.grey && canFilter) pctx.filter = 'grayscale(1) brightness(0.55)';
      pctx.drawImage(im, x, y, w, h);
      if (p.grey && !canFilter) { pctx.fillStyle = 'rgba(16,16,22,0.55)'; pctx.fillRect(x, y, w, h); }
      pctx.restore();
    });
  }
  function achPage() {
    var cx = W / 2, n = achN(), icon = ach && ach.icon ? ach.icon : '';
    var hx = icon ? Math.round(cx - 78) + 36 : Math.round(cx - 60);   // the heading, the game's icon at its left (0.34)
    if (icon) pic(icon, hx - 36, 2, 30, true, false, null);
    box(hx, 2, 120, 32);
    BIG('ACHIEVEMENTS', hx + 60, 9, 'w');
    var sum = ach ? ach.unlocked + '/' + ach.total + ' UNLOCKED, ' + ach.points + '/' + ach.pointsTotal + ' POINTS' : '';
    if (sum) {
      var tight = kit.width(sum) > W - 8;
      kit.text(ctx, sum, Math.round(cx - kit.width(sum, tight) / 2), 36, 'l', tight);
    }
    var backH = 24, backY = H - 4 - backH;
    var bw = Math.min(W - 8, 384), bx = Math.round(cx - bw / 2), by = 54, bh = backY - 3 - by;   // 54: the arrow off the line above
    box(bx, by, bw, bh);
    var vx = bx + 8, vy = by + 7, vw = bw - 16, vh = bh - 14, iw = vw - 12;
    achView = { x: vx, y: vy, w: vw, h: vh };
    if (!n) {
      wrapWords('NO ACHIEVEMENTS LOADED: START A GAME WITH RETROACHIEVEMENTS ON', Math.floor(vw / 8)).forEach(function (l, k) { TC(l, cx, vy + 4 + LH * k, 'l'); });
    } else {
      var lay = achLayout(iw);
      if (achWant && achSel < n) {                                   // the picked row (and its group's heading) in view
        var r0 = null, hd = null;
        lay.rows.forEach(function (r) { if (r.kind === 'ach' && r.i === achSel) r0 = r; if (r.kind === 'head' && r.i === achSel) hd = r; });
        if (r0) {
          var top = (hd || r0).y, bot = r0.y + r0.h;
          if (top < achTop) achTop = top;
          else if (bot > achTop + vh) achTop = Math.min(top, bot - vh);
        }
      }
      achWant = false;
      achTop = Math.max(0, Math.min(achTop, Math.max(0, lay.total - vh)));
      ctx.save(); ctx.beginPath(); ctx.rect(vx, vy, vw, vh); ctx.clip();
      lay.rows.forEach(function (r) {
        var y = vy + r.y - achTop;
        if (y + r.h < vy || y > vy + vh) return;
        if (r.kind === 'head') { T(r.text, vx + 2, y + 2, 'y'); return; }
        var a = r.a, on = r.i === achSel, won = a.time > 0, x = vx + 12, x0 = x + lay.tx;
        if (on) { ctx.strokeStyle = kit.css.y; ctx.lineWidth = 1; ctx.strokeRect(vx + 9.5, y + 0.5, vw - 11, r.h - 1); cursor(vx + 1, y + 4); }
        pic(a.badge, x + 2, y + 3, BADGE, won, !won, [vx, vy, vw, vh]);
        var yy = y + 3;
        r.title.forEach(function (l, k) { T(l, x0, yy, won ? 'y' : a.b === 3 ? 'g' : 'w'); if (!k && r.pts) T(r.pts, x0 + lay.tw - kit.width(r.pts), yy, 'l'); yy += LH; });
        r.desc.forEach(function (l) { T(l, x0, yy, a.b === 3 ? 'g' : 'l'); yy += LH; });
        r.st.forEach(function (l) { T(l, x0, yy, won ? 'n' : 'b'); yy += LH; });
        if (r.bar) {
          var pct = Math.max(0, Math.min(100, +a.pct || 0)), bw2 = lay.tw - 2;
          ctx.fillStyle = '#26262c'; ctx.fillRect(x0, yy, bw2, 4);
          ctx.fillStyle = kit.css.b; ctx.fillRect(x0, yy, Math.round(bw2 * pct / 100), 4);
        }
        (function (idx, ty, th) {
          var t0 = Math.max(vy, ty), t1 = Math.min(vy + vh, ty + th);
          if (t1 > t0) hit.push({ x: vx, y: t0, w: vw, h: t1 - t0, fn: function () { achSel = idx; }, label: 'ach ' + idx });
        })(r.i, y, r.h);
      });
      ctx.restore();
      if (achTop > 0) cursorUp(cx, by - 5);
      if (achTop < lay.total - vh) cursorDown(cx, by + bh + 1);
    }
    var bw3 = 96, bx3 = Math.round(cx - bw3 / 2), bon = achSel >= n;
    box(bx3, backY, bw3, backH);
    TC('BACK', cx, backY + 7, bon ? 'y' : 'w');
    if (bon) cursor(bx3 + 10, backY + 7);
    hit.push({ x: bx3, y: backY, w: bw3, h: backH, fn: function () { achSel = n; back(); }, label: 'BACK' });
  }
  function firstSelectable() { for (var i = 0; i < rows.length; i++) if (!rows[i].head) return i; return 0; }
  var stack = [];
  function go(p) {
    stack.push([page, sel]); page = p; sel = 0; scroll = 0; arm = null; stMsgUntil = 0;
    if (p === 'states') stSel = canSave() ? 0 : 1;              // on the launcher, the first LOAD
    refreshInfo(); build();
  }
  function back() {
    if (waiting >= 0) { waiting = -1; H0.cancelRebind(); build(); return; }
    if (confirm) { var c0 = confirm; confirm = null; if (c0.no) c0.no(); return; }
    arm = null;                                                  // BACK clears an armed SAVE or LOAD, and leaves
    if (!stack.length) { if (info.mode === 'pause') H0.resume(); return; }
    var s = stack.pop(); page = s[0]; sel = s[1]; refreshInfo(); build();
  }
  /** YES or NO, NO first. sub: a grey line under the question; no: what NO (or BACK) does besides closing it. */
  function ask(q, fn, sub, no) { confirm = { q: q, fn: fn, sel: 1, sub: sub || '', no: no || null }; }
  /** IMPORT SAVE (0.31): the app picked a file that is the game's save, and the app's own has a game in it: ask first.
   *  n: the picked file's games; own: the app's. */
  window.saveAsk = function (n, own) {
    refreshInfo(); build();
    ask('REPLACE YOUR SAVED GAMES?', function () { H0.importSave(true); },
      'THE FILE HAS ' + n + (n === 1 ? ' SAVED GAME' : ' SAVED GAMES'), function () { H0.importSave(false); });
    draw();
  };

  // ------------------------------------------------------------------ input
  // The Konami code on the launcher's main screen (up up down down left right left right B A) shows or hides the playtest
  // codes, off by default. Hidden, they are also switched off.
  var KONAMI = ['up', 'up', 'down', 'down', 'left', 'right', 'left', 'right', 'back', 'ok'], kon = 0;
  function konami(k) {
    if (page !== 'main' || info.mode === 'pause' || confirm) { kon = 0; return false; }
    if (k === KONAMI[kon]) kon++; else kon = k === 'up' ? (kon === 2 ? 2 : 1) : 0;
    if (kon < KONAMI.length) return false;
    kon = 0;
    var on = !(info.settings || {}).devUnlock;
    set('devUnlock', on);
    if (!on) set('codeHp', false);
    toast(on ? 'PLAYTEST CODES ON' : 'PLAYTEST CODES HIDDEN');
    return true;
  }
  window.pad = function (k) {
    if (crashLines()) { crashDismiss(); return; }
    if (tourOn() && !confirm) {                                      // the tour (0.30): A or right NEXT, B BACK or SKIP, left BACK
      if (k === 'ok' || k === 'right') tourStep(1);
      else if (k === 'back' || (k === 'left' && tourAt > 0)) tourStep(-1);
      refreshInfo(); build(); draw(); return;
    }
    if (konami(k)) { refreshInfo(); build(); draw(); return; }      // the final A doesn't also pick a row
    if (confirm) {
      if (k === 'left' || k === 'right' || k === 'up' || k === 'down') confirm.sel ^= 1;
      else if (k === 'ok') { var c = confirm; confirm = null; if (c.sel === 0) c.fn(); else if (c.no) c.no(); }
      else if (k === 'back') { var cb = confirm; confirm = null; if (cb.no) cb.no(); }
      draw(); return;
    }
    if (waiting >= 0) { if (k === 'back') back(); draw(); return; }
    if (page === 'states') {
      if (k === 'up' || k === 'down' || k === 'left' || k === 'right') stMove(k);
      else if (k === 'ok') { if (stSel === 8) back(); else stTap(stSel); }
      else if (k === 'back') back();
    } else if (page === 'ach') {
      achPad(k);
    } else if (k === 'up' || k === 'down') {
      var d = k === 'up' ? -1 : 1, i = sel;
      do { i = (i + d + rows.length) % rows.length; } while (rows[i].head && i !== sel);
      sel = i;
    } else if (k === 'ok') { var r = rows[sel]; if (r && r.fn) r.fn(1); }
    else if (k === 'left' || k === 'right') { var r2 = rows[sel]; if (r2 && r2.value && !r2.sub && r2.value !== 'GO' && r2.fn && page !== 'main') r2.fn(k === 'left' ? -1 : 1); }
    else if (k === 'back') back();
    refreshInfo(); build(); draw();
  };

  var hit = [];
  cv.addEventListener('pointerdown', function (e) {
    if (crashLines()) { crashDismiss(); return; }
    var x = e.clientX * W / innerWidth, y = e.clientY * H / innerHeight;
    for (var i = hit.length - 1; i >= 0; i--) {
      var b = hit[i];
      if (x >= b.x && x < b.x + b.w && y >= b.y && y < b.y + b.h) { b.fn(x - b.x < b.w / 3 ? -1 : 1); refreshInfo(); build(); draw(); return; }
    }
  });
  var startY = null;
  cv.addEventListener('touchstart', function (e) { startY = e.touches[0].clientY; }, { passive: true });
  cv.addEventListener('touchmove', function (e) {
    if (startY == null) return;
    var dy = (e.touches[0].clientY - startY) * H / innerHeight;
    if (page === 'ach') { if (Math.abs(dy) >= 1) { achTop -= dy; startY = e.touches[0].clientY; draw(); } return; }   // by the pixel
    if (Math.abs(dy) > 12) { scroll = Math.max(0, scroll - Math.sign(dy)); startY = e.touches[0].clientY; draw(); }
  }, { passive: true });

  // ------------------------------------------------------------------ drawing
  function draw() {
    hit = []; pics = [];
    ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);          // from black every time: the frame tiles are partly clear
    if (sceneOn()) MScene.draw(ctx, W, H, tick);                 // the launcher: dusk and the Mana Tree (scene.js, drawn here)
    else kit.backdrop(ctx, 0, 0, W, H);                          // the pause menu: the page kit's backdrop (grey since 0.5)
    var cx = W / 2, y = 20;
    if (page === 'main' && info.mode !== 'pause') {
      var rom = info.rom || {};
      box(cx - 76, y - 8, 152, 48);
      BIG('Secret of Mana', cx, y + 2, 'w');
      TC('DUAL', cx, y + 20, 'y');
      tourBox = { title: [cx - 76, y - 8, 152, 48], rom: null, rows: {} };
      if (!rom.present || !rom.ok) {
        var romLine = !rom.present ? 'PICK YOUR SECRET OF MANA ROM' : 'NOT SECRET OF MANA USA ' + (rom.crc || '').toUpperCase();
        if (romLine.length * 8 + 24 > W - 8) romLine = 'NOT SECRET OF MANA USA';   // 0.30: with the CRC it ran off a 256-wide screen
        // 24 and 7 down, as the buttons: the game's capitals are 9 px of ink, its frame 8 a side (22 put 3 rows on the frame, 0.8)
        box(cx - romLine.length * 4 - 12, y + 44, romLine.length * 8 + 24, 24);
        TC(romLine, cx, y + 51, rom.present ? 'r' : 'y');
        tourBox.rom = [cx - romLine.length * 4 - 12, y + 44, romLine.length * 8 + 24, 24];
      }
      y = Math.max(y + 70, H - 118);
    } else if (page === 'states') {                   // a lower title box: the cards' pictures get the room
      box(cx - 60, 2, 120, 32);                       // 32: the frame's edges clear of the big letters (0.3)
      BIG('SAVE STATES', cx, 9, 'w');
    } else if (page === 'ach') {                      // achPage draws its own title (0.33)
    } else {
      var head = { main: 'PAUSE', settings: 'SETTINGS', display: 'DISPLAY', screens: 'SCREENS',
                    controls: 'CONTROLS', buttons: 'CONTROLLER', sound: 'SOUND', gameplay: 'GAMEPLAY', qol: 'QUALITY OF LIFE', system: 'SYSTEM',
                    dev: 'PLAYTEST CODES', ra: 'RETROACHIEVEMENTS' }[page] || '';
      box(cx - head.length * 4 - 16, y - 8, head.length * 8 + 32, 30);
      BIG(head, cx, y, 'w');
      y += 30;
    }
    if (page === 'states') { statesPage(); finish(); return; }
    if (page === 'ach') { achPage(); finish(); return; }
    if (page === 'main') tourCursor();
    var centered = page === 'main', rowH = 14;
    var foot = page === 'main' && info.mode !== 'pause' ? 20 : 8;
    var maxRows = Math.max(1, Math.floor((H - y - foot - 16) / rowH));
    var visible = Math.min(rows.length, maxRows);
    var listW = centered ? Math.min(W - 32, 18 * 8 + 24) : Math.min(W - 16, 248);
    var fw = listW + 24, fh = visible * rowH + 16;
    var fx = Math.round(cx - fw / 2), fy = Math.round(y + Math.max(0, (H - foot - y - fh) / 2));
    box(fx, fy, fw, fh);
    y = fy + 8;
    if (sel < scroll) scroll = sel;
    if (sel >= scroll + visible) scroll = sel - visible + 1;
    scroll = Math.max(0, Math.min(scroll, Math.max(0, rows.length - visible)));
    shownRows = [scroll, visible];
    var x0 = Math.round(cx - listW / 2);
    for (var i = scroll; i < rows.length && i < scroll + visible; i++) {
      var r = rows[i], yy = y + (i - scroll) * rowH, on = i === sel;
      if (r.note) { TC(r.head, cx, yy + 1, r.c || 'g'); continue; }
      if (centered) {
        TC(r.label, cx, yy + 1, on ? 'y' : 'w');
        if (on) cursor(Math.round(cx - r.label.length * 4) - 12, yy + 1);
        if (page === 'main' && info.mode !== 'pause') tourBox.rows[r.label] = [Math.round(cx - r.label.length * 4) - 14, yy, r.label.length * 8 + 28, 14];
      } else {
        T(r.label, x0 + 10, yy + 1, on ? 'y' : 'w');
        if (on) cursor(x0, yy + 1);
        var v = r.sub ? '...' : r.value;
        if (v) {
          var maxc = Math.floor((listW - r.label.length * 8 - 26) / 8);
          v = cut(v, maxc);                                      // a button's keys, rebound past the room
          TR(v, x0 + listW, yy + 1, r.wait ? ((tick >> 3) % 2 ? 'r' : 'y') : on ? 'y' : 'l');
        }
      }
      (function (idx, rr) { hit.push({ x: x0 - 4, y: yy, w: listW + 8, h: rowH, fn: function (d) { sel = idx; if (rr.fn) rr.fn(d); } }); })(i, r);
    }
    if (scroll > 0) cursorUp(cx, fy - 6);
    if (scroll + visible < rows.length) cursorDown(cx, fy + fh + 2);
    finish();
  }
  function cursorUp(x, y) { ctx.fillStyle = kit.css.y; for (var i = 0; i < 4; i++) ctx.fillRect(x - i, y + i, 2 * i + 1, 1); }
  function cursorDown(x, y) { ctx.fillStyle = kit.css.y; for (var i = 0; i < 4; i++) ctx.fillRect(x - 3 + i, y + i, 7 - 2 * i, 1); }
  function finish() {
    var cx = W / 2;
    if (page === 'main' && info.mode !== 'pause') {
      var sc = info.screens || {};
      var ver = 'V' + (info.version || '');
      var how = { hinge: 'DUAL SCREEN', split: 'SPLIT', external: 'SECOND DISPLAY', side: 'SIDE PANEL', single: 'ONE SCREEN', panel: 'ONE SCREEN' }[sc.how] || '';
      box(4, H - 28, ver.length * 8 + 16, 26); T(ver, 12, H - 21, 'l');     // 26: the 12-px letters clear of the frame (0.3)
      if (how) { box(W - 4 - how.length * 8 - 16, H - 28, how.length * 8 + 16, 26); TR(how, W - 12, H - 21, 'l'); }
      tourBox.how = how ? [W - 4 - how.length * 8 - 16, H - 28, how.length * 8 + 16, 26] : null;
      if (tourAt < 0 && !tourAsked && !tourSeen() && !confirm && !crashLines()) { tourAsked = true; tourAt = 0; }
    }
    tourCard = null;
    if (tourOn() && !confirm) drawTour();
    if (confirm) drawConfirm();
    if (toastT > tick) {
      var tw = toastMsg.length * 8 + 24, tx = Math.round(cx - tw / 2);
      box(tx, H - 46, tw, 24);                                   // 24: the letters off the frame (22 put 2 rows on it, 0.8)
      TC(toastMsg, cx, H - 39, 'y');
    }
    var cl = crashLines();
    if (cl) drawCrash(cl);
    drawPics();                                                  // RA's pictures over it all, sharp (0.34)
  }

  // ------------------------------------------------------------------ the launcher's tour (0.30)
  /* The user (Dec 4): "In launcher for DUAL and in setup screen for LINK, we need an app tour like xenogears, that highlights
   * the areas and explains the function. If the rom is not loaded yet, have it state it needs the rom." As Xenogears Link's
   * (2.0.0.10): a card with SKIP (BACK after the first) and NEXT (DONE on the last), and a gold frame (#ffd23c, the
   * playbook's) round the part it talks about, the rest dimmed; the card goes where the framed part isn't, and the cursor
   * moves to a row the card is about. Pad: A or right NEXT, B BACK (SKIP on the first), left BACK. It shows once, the
   * first time the launcher does (localStorage somd.tour: the menu's settings are the Java's), and APP TOUR in SYSTEM
   * shows it again. The steps follow the launcher's rows: with no ROM (or the wrong one) the ROM's step says the Dual needs
   * it, and PICK ROM's that START and LOAD STATE come once it's picked. The Link's start screen has its own (app.js). */
  var tourAt = -1, tourAsked = false, tourBox = {}, tourCard = null, tourN = 0, TOUR_KEY = 'somd.tour';
  function tourSeen() { try { return localStorage.getItem(TOUR_KEY) === '1'; } catch (e) { return false; } }
  function tourOn() { return tourAt >= 0 && page === 'main' && info.mode !== 'pause' && !crashLines(); }
  function tourEnd() { tourAt = -1; try { localStorage.setItem(TOUR_KEY, '1'); } catch (e) {} sel = firstSelectable(); }
  function tourStep(d) {
    if (tourAt + d < 0) { tourEnd(); return; }
    if (tourAt + d >= tourN) { tourEnd(); return; }
    tourAt += d;
  }
  /** [title, words, the framed part or null]. A row's step is there when the row is (build()), its frame once drawn. */
  function tourSteps() {
    var b = tourBox, rw = b.rows || {}, rom = info.rom || {}, list = [], has = {};
    rows.forEach(function (r) { if (r.label) has[r.label] = true; });
    list.push(['WELCOME', 'Secret of Mana Dual plays the game with the Link screen beside it. The Link shows your party, a map, story hints and more. This tour covers the launcher.', null]);
    if (!rom.present) list.push(['NEEDS YOUR ROM', 'To play, the Dual needs your own copy of the USA Secret of Mana ROM. Nothing from the game comes with the app.', b.rom]);
    else if (!rom.ok) list.push(['NEEDS YOUR ROM', 'The file you picked isn\'t the USA Secret of Mana ROM, which the Dual needs. Pick the right one with PICK ROM.', b.rom]);
    else list.push(['YOUR ROM', 'Your ROM is ready. These menus and the Link screen take their letters and pictures from it.', b.title]);
    if (has.CONTINUE) list.push(['CONTINUE', 'This takes you back to where you left off. The app keeps your place each time you leave the game.', rw.CONTINUE]);
    if (has['START OVER']) list.push(['START OVER', 'This goes back to the game\'s title screen, where you can load a saved game or begin a new one. Your saves are kept.', rw['START OVER']]);
    if (has.START) list.push(['START', 'This starts the game at its title screen, where you can load a saved game or begin a new one.', rw.START]);
    if (has['LOAD STATE']) list.push(['LOAD STATE', 'This opens your four save state slots, each with a picture. During play, you save to them from the pause menu.', rw['LOAD STATE']]);
    if (has['PICK ROM']) list.push(['PICK ROM', 'Pick your ROM file here. The app keeps a copy, so you only do this once. START and LOAD STATE appear here once it\'s picked.', rw['PICK ROM']]);
    list.push(['SETTINGS', 'Here you can change the display, the screens, the controls, the sound and the gameplay. APP TOUR, under SYSTEM, shows this tour again.', rw.SETTINGS || null]);
    // 0.31: IMPORT SAVE, a step of its own on the same row (in SETTINGS' words the card grew past the row on 256 x 224)
    list.push(['IMPORT SAVE', 'To carry on a game from RetroArch, pick its .srm file with IMPORT SAVE, under SYSTEM in SETTINGS. Then load it at the title screen.', rw.SETTINGS || null]);
    if (b.how) list.push(['SCREENS', 'This shows how the app is using your screens. You can change that under SCREENS in SETTINGS.', b.how]);
    list.push(['IN PLAY', 'During play, press Back to open the pause menu, with save states, settings and more. In menus, the d-pad moves the cursor, A picks and B goes back.', null]);
    // Dual 0.31: the page's own tour (the user: "We need the tutorial to cover link screen functions as well"); the editing
    // pass after it: "It shows" read as the screen showing, and the wrong ROM's words as the Link's
    list.push(['THE LINK SCREEN', 'The Link screen has a tour of its own. It runs the first time you play, and TOUR in the Link\'s SETTINGS runs it again.', null]);
    return list;
  }
  /** The row the step is about gets the cursor (before the rows are drawn). */
  function tourCursor() {
    if (!tourOn()) return;
    var st = tourSteps()[Math.min(tourAt, tourSteps().length - 1)];
    var want = st[0] === 'IMPORT SAVE' ? 'SETTINGS' : st[0];        // IMPORT SAVE's step frames SETTINGS' row (0.31)
    for (var i = 0; i < rows.length; i++) if (rows[i].label === want) { sel = i; return; }
  }
  function wrapPx(s, px) {
    var out = [], line = '';
    String(s).split(' ').forEach(function (w) { var t = line ? line + ' ' + w : w; if (line && kit.width(t, true) > px) { out.push(line); line = w; } else line = t; });
    if (line) out.push(line);
    return out;
  }
  /** The card over the launcher: everything dimmed but the framed part, which gets the gold frame. Its full-screen catch-all
   *  goes in before its buttons (the porting log: added after, SKIP and NEXT never answered). */
  function drawTour() {
    var list = tourSteps(), i = Math.min(tourAt, list.length - 1), st = list[i], r = st[2], last = i === list.length - 1;
    tourN = list.length; tourAt = i;
    if (r) { var rx = Math.max(3, r[0]), ry = Math.max(3, r[1]); r = [rx, ry, Math.min(W - 3, r[0] + r[2]) - rx, Math.min(H - 3, r[1] + r[3]) - ry]; }   // the frame on the screen
    ctx.fillStyle = 'rgba(0,0,0,0.6)';
    if (r) {
      ctx.fillRect(0, 0, W, r[1] - 3); ctx.fillRect(0, r[1] + r[3] + 3, W, H - r[1] - r[3] - 3);
      ctx.fillRect(0, r[1] - 3, r[0] - 3, r[3] + 6); ctx.fillRect(r[0] + r[2] + 3, r[1] - 3, W - r[0] - r[2] - 3, r[3] + 6);
      ctx.strokeStyle = '#ffd23c'; ctx.lineWidth = 2; ctx.strokeRect(r[0] - 2, r[1] - 2, r[2] + 4, r[3] + 4);
    } else ctx.fillRect(0, 0, W, H);
    hit.push({ x: 0, y: 0, w: W, h: H, fn: function () {}, label: 'tour backdrop' });
    // the title 9 down and the buttons 7 off the bottom: at 7 and 5 the game's thick frame touched both
    var w = Math.min(W - 16, 320), x = Math.round((W - w) / 2), body = wrapPx(st[1], w - 20), ch = 59 + 13 * body.length, y;
    if (!r) y = Math.round((H - ch) / 2);
    else {                    // the bigger room, above the frame or below it (2 px from the screen's edge, 1 clear of the frame), the card in its middle
      var a0 = 2, a1 = r[1] - 4, b0 = r[1] + r[3] + 4, b1 = H - 2;
      y = a1 - a0 >= b1 - b0 ? a0 + Math.max(0, (a1 - a0 - ch) >> 1) : b0 + Math.max(0, (b1 - b0 - ch) >> 1);
    }
    ctx.fillStyle = SOM.themeName === 'blue' ? '#071030' : '#18181e'; ctx.fillRect(x + 2, y + 2, w - 4, ch - 4);   // the game's window is see-through
    box(x, y, w, ch);
    var n = (i + 1) + '/' + list.length;
    T(st[0], x + 10, y + 9, 'y');
    kit.text(ctx, n, Math.round(x + w - 10 - kit.width(n, true)), y + 9, 'g', true);
    body.forEach(function (l, k) { kit.text(ctx, l, x + 10, y + 25 + 13 * k, 'w', true); });
    var bw = (w - 18) >> 1, by = y + ch - 31, left = i ? 'BACK' : 'SKIP', right = last ? 'DONE' : 'NEXT';
    stButton(left, x + 7, by, bw, 24, false, false, false);
    stButton(right, x + w - 7 - bw, by, bw, 24, false, false, true);
    hit.push({ x: x + 7, y: by, w: bw, h: 24, fn: function () { tourStep(-1); }, label: left });
    hit.push({ x: x + w - 7 - bw, y: by, w: bw, h: 24, fn: function () { tourStep(1); }, label: right });
    tourCard = { step: i, of: list.length, title: st[0], text: st[1], lines: body, r: r, card: [x, y, w, ch],
      buttons: [[left, x + 7, by, bw, 24], [right, x + w - 7 - bw, by, bw, 24]] };
  }

  // THE LAST RUN STOPPED: what Android and the app's own handlers saw, on the next start, until a press. Made to be photographed.
  var crashShown = true;
  function crashLines() { return crashShown && info.crash && info.crash.length && info.mode === 'launcher' ? info.crash : null; }
  function crashDismiss() { crashShown = false; if (H0.crashSeen) H0.crashSeen(); draw(); }
  function drawCrash(lines) {
    var cols = Math.min(46, Math.floor(W / 8) - 2), wide = cols - 2, out = [];
    for (var k = 0; k < lines.length; k++) {
      var s = String(lines[k]).toUpperCase().replace(/[^A-Z0-9 .:\/%?!+=]/g, ' ');   // only what the HUD font has
      out.push({ t: s.substr(0, wide), head: k === 0 });
      for (s = s.substr(wide); s.length; s = s.substr(wide - 2)) out.push({ t: '  ' + s.substr(0, wide - 2) });
    }
    var n = Math.min(out.length, Math.floor((H - 48) / 12));
    var bw = cols * 8, bh = n * 12 + 44, x = Math.round(W / 2 - bw / 2), y = Math.max(0, Math.round(H / 2 - bh / 2));
    box(x, y, bw, bh);
    for (var i = 0; i < n; i++) T(out[i].t, x + 8, y + 9 + i * 12, out[i].head ? 'r' : 'w');
    TC(info.crashFile ? 'ALL OF IT: LAST CRASH.TXT' : '', W / 2, y + 13 + n * 12, 'g');
    TC('A PHOTO HELPS. PRESS A', W / 2, y + 27 + n * 12, 'y');
  }

  // ------------------------------------------------------------------ SAVE STATES (DUAL PLAYBOOK\12-save-states.md)
  // One page: four cards (2 x 2; one row on a pane over 3:1, one column on a portrait one), each with the slot's picture, SLOT n,
  // its time, and SAVE and LOAD. Tap again: SAVE on an empty slot saves at once; SAVE on a used slot and LOAD arm first (the
  // button turns the game's warning red and reads SURE?) and a second tap acts. One armed button at a time; BACK or 3 s
  // disarms. The line under the cards says what the second tap will do. No Yes/No boxes. Pad: the d-pad moves between the
  // eight buttons and BACK, A taps, B is BACK. On the launcher SAVE is dim and a load starts the game from that slot.
  var arm = null, stMsg = '', stMsgC = 'y', stMsgUntil = 0, stButtons = [], stBack = null, stSel = 0, stCards = [];
  var ARM_MS = 3000;
  function slotOf(n) { var s = info.slots || []; for (var i = 0; i < s.length; i++) if (s[i].n === n) return s[i]; return { n: n, time: 0 }; }
  function armedOn(n, act) { return !!(arm && arm.n === n && arm.act === act && arm.until > Date.now()); }
  function canSave() { return info.mode === 'pause'; }
  function slotThumbImg(sl) {
    if (!sl.time) return null;
    var k = sl.n + ':' + sl.time, im = thumbs[k];
    if (im !== undefined) return im;
    thumbs[k] = null;
    var url = H0.thumb ? H0.thumb(sl.n) : '';
    if (url) { var img = new Image(); img.onload = function () { thumbs[k] = img; draw(); }; img.src = url; }
    return null;
  }
  /** A tap on button i (0-7: slot (i >> 1) + 1, SAVE then LOAD), from a finger or A. */
  function stTap(i) {
    var n = (i >> 1) + 1, act = i & 1 ? 'load' : 'save', sl = slotOf(n), used = !!sl.time;
    stSel = i;
    if ((act === 'save' && !canSave()) || (act === 'load' && !used)) { arm = null; return; }      // dim: does nothing
    if ((act === 'load' || used) && !armedOn(n, act)) { arm = { n: n, act: act, until: Date.now() + ARM_MS }; stMsg = ''; return; }
    arm = null;
    if (act === 'save') {
      var ok = H0.save(n);
      refreshInfo(); build();
      stMsg = ok ? 'SAVED TO SLOT ' + n : 'SAVE FAILED'; stMsgC = ok ? 'y' : 'r'; stMsgUntil = Date.now() + 2500;
    } else if (!H0.load(n)) { stMsg = 'LOAD FAILED'; stMsgC = 'r'; stMsgUntil = Date.now() + 2500; }
    // a load closes the menu (the host), and the game says LOADED SLOT n
  }
  function stLine() {
    if (arm && arm.until > Date.now()) return [arm.act === 'save' ? 'TAP AGAIN TO SAVE OVER SLOT ' + arm.n + '.' : 'TAP AGAIN TO LOAD SLOT ' + arm.n + '.', 'r'];
    if (stMsgUntil > Date.now()) return [stMsg, stMsgC];
    return ['', 'w'];
  }
  function wrapWords(s, cols) {
    var out = [], line = '';
    String(s).split(' ').forEach(function (w) { if (line && (line + ' ' + w).length > cols) { out.push(line); line = w; } else line = line ? line + ' ' + w : w; });
    if (line) out.push(line);
    return out;
  }
  /** One card's picture: the whole frame in its own shape (16:9 with WIDESCREEN on, 8:7 off), fitted and centred; a dim EMPTY
   *  frame; or, for a save whose picture couldn't be made, the game's title logo dimmed. */
  function drawSlotPicture(sl, x, y, w, h) {
    ctx.fillStyle = '#000'; ctx.fillRect(x, y, w, h);
    var im = slotThumbImg(sl), lg = !im && sl.time && kit.logo ? kit.logo() : null, src = im || lg;
    if (src) {
      var a = src.width / src.height, dw = w, dh = Math.round(w / a);
      if (dh > h) { dh = h; dw = Math.round(h * a); }
      var r = [x + Math.round((w - dw) / 2), y + Math.round((h - dh) / 2), dw, dh];
      ctx.save(); if (!im) ctx.globalAlpha = 0.45;
      ctx.drawImage(src, r[0], r[1], r[2], r[3]);
      ctx.restore();
      return { kind: im ? 'picture' : 'logo', rect: r, src: [src.width, src.height] };
    }
    ctx.strokeStyle = 'rgba(160,160,180,0.35)'; ctx.lineWidth = 1; ctx.strokeRect(x + 0.5, y + 0.5, w - 1, h - 1);
    TC(sl.time ? '' : 'EMPTY', x + w / 2, y + h / 2 - 6, 'g');
    return { kind: sl.time ? 'waiting' : 'empty' };
  }
  /** A card's button: armed (the game's warning red, SURE?), dim (grey: does nothing), or plain; gold edge and letters where
   *  the cursor is. */
  function stButton(label, x, y, w, h, armed, dim, focus) {
    box(x, y, w, h);
    if (armed) { ctx.fillStyle = 'rgba(240,56,56,0.55)'; ctx.fillRect(x + 3, y + 3, w - 6, h - 6); }
    TC(label, x + w / 2, y + Math.round((h - 12) / 2) + 1, dim ? 'g' : armed ? 'w' : focus ? 'y' : 'w');
    if (focus) { ctx.strokeStyle = kit.css.y; ctx.lineWidth = 1; ctx.strokeRect(x + 1.5, y + 1.5, w - 3, h - 3); }
  }
  function statesPage() {
    if (arm && arm.until <= Date.now()) arm = null;
    // The game's letters are 12 px: a button is 24 high so the window frame's edges stay clear of them (Soul Blazer's 8-px
    // letters fitted 20; on the Duo the frame crossed these, 0.3)
    var backH = 24, lineH = 12, msgH = 2 * lineH, gap = 4;
    var top = 38, backY = H - 4 - backH, msgY = backY - 2 - msgH, bottom = msgY - 3;
    var cols = 2, rowsN = 2;
    if (W > 3 * H) { cols = 4; rowsN = 1; } else if (W < H) { cols = 1; rowsN = 4; }
    var aw = Math.min(W - 12, cols === 2 ? 420 : W - 12), ah = bottom - top;
    var cw = Math.floor((aw - gap * (cols - 1)) / cols), ch = Math.floor((ah - gap * (rowsN - 1)) / rowsN);
    var gx = Math.round((W - (cols * cw + gap * (cols - 1))) / 2);
    // The time is 12 letters at most where the card's room is short (slotTime): SEP 30 23:59. A line of n letters at x has its
    // last ink at x + 8 n - 1, and the card's frame takes 8 px a side
    var btnH = 24, oneLine = cw - 16 >= (6 + 1 + 12) * 8;               // SLOT n and SEP 30 23:59 side by side
    // A wide, low card (2 x 2 on a 16:9 screen): the picture on the left at the card's height, SLOT n, the time and the buttons
    // beside it. Stacked, the picture got 21 px of height there (0.3)
    // Each button holds SURE?: 38 px of ink, and the menu's frame (style 0) is 7 px a side. At 46 its S and ? sat on the frame (0.8)
    var side = cw >= 2.4 * ch, textW = 12 * 8, pairW = 2 * (5 * 8 + 12) + 4;
    stButtons = []; stCards = [];
    for (var i = 0; i < 4; i++) {
      var sl = slotOf(i + 1), x = gx + (i % cols) * (cw + gap), y = top + Math.floor(i / cols) * (ch + gap);
      box(x, y, cw, ch);
      var by = y + ch - 4 - btnH, px = x + 5, py = y + 5, pw, ph, bx0, bxw;
      if (side) {
        ph = ch - 10; pw = Math.round(ph * 16 / 9);
        var room = Math.min(cw - 18 - textW, cw - 16 - pairW);
        if (pw > room) { pw = room; ph = Math.round(pw * 9 / 16); }
        py = y + Math.round((ch - ph) / 2);
        bx0 = px + pw + 6; bxw = x + cw - 5 - bx0;
        T('SLOT ' + sl.n, bx0, y + 8, 'w');                            // 8: clear of the card's frame
        if (sl.time) T(slotTime(sl.time, Math.floor((x + cw - 7 - bx0) / 8)), bx0, y + 8 + lineH, 'l');
      } else {
        var infoY = by - 3 - (oneLine ? lineH : 2 * lineH);
        pw = cw - 10; ph = Math.max(8, infoY - 2 - py);
        bx0 = x + 6; bxw = cw - 12;
        T('SLOT ' + sl.n, x + 8, infoY, 'w');
        if (sl.time) {                                                  // EMPTY is in the frame
          if (oneLine) TR(slotTime(sl.time, Math.floor((cw - 16) / 8) - 7), x + cw - 7, infoY, 'l');
          else T(slotTime(sl.time, Math.floor((cw - 15) / 8)), x + 8, infoY + lineH, 'l');
        }
      }
      var drawn = drawSlotPicture(sl, px, py, pw, ph);
      stCards.push({ n: sl.n, x: x, y: y, w: cw, h: ch, pic: [px, py, pw, ph], drawn: drawn });
      var bw = Math.floor((bxw - 4) / 2);
      [['save', bx0], ['load', bx0 + bw + 4]].forEach(function (b, k) {
        var idx = i * 2 + k, act = b[0], dim = act === 'save' ? !canSave() : !sl.time, armed = armedOn(sl.n, act);
        stButtons.push({ i: idx, n: sl.n, act: act, x: b[1], y: by, w: bw, h: btnH, dim: dim, armed: armed });
        stButton(armed ? 'SURE?' : act === 'save' ? 'SAVE' : 'LOAD', b[1], by, bw, btnH, armed, dim, stSel === idx);
        hit.push({ x: b[1], y: by, w: bw, h: btnH, fn: function () { stTap(idx); } });
      });
    }
    var ln = stLine(), lines = wrapWords(ln[0], Math.floor((W - 16) / 8)).slice(0, 2);
    if (lines.length) {                                   // on a dark band: the backdrop is busy, and the HUD font's black edges show
      var lw = Math.max.apply(null, lines.map(function (l) { return l.length * 8; })) + 12;
      ctx.fillStyle = 'rgba(0,0,0,0.85)'; ctx.fillRect(Math.round(W / 2 - lw / 2), msgY - 2 + (lines.length === 1 ? 4 : 0), lw, lines.length * lineH + 3);
    }
    lines.forEach(function (l, k) { TC(l, W / 2, msgY + k * lineH + (lines.length === 1 ? 4 : 0), ln[1]); });
    var bw2 = 96, bx = Math.round(W / 2 - bw2 / 2), bon = stSel === 8;
    stBack = { x: bx, y: backY, w: bw2, h: backH };
    box(bx, backY, bw2, backH);
    TC('BACK', W / 2, backY + 7, bon ? 'y' : 'w');              // 7, as on the cards' buttons (6 put 2 rows on the frame, 0.8)
    if (bon) cursor(bx + 10, backY + 7);
    hit.push({ x: bx, y: backY, w: bw2, h: backH, fn: function () { stSel = 8; back(); } });
  }
  /** The d-pad on SAVE STATES: to the nearest button that way (any layout), BACK below the cards. */
  function stMove(k) {
    var all = stButtons.slice(); if (stBack) all.push({ i: 8, x: stBack.x, y: stBack.y, w: stBack.w, h: stBack.h });
    var cur = all.filter(function (b) { return b.i === stSel; })[0] || all[0];
    if (!cur) return;
    var cx = cur.x + cur.w / 2, cy = cur.y + cur.h / 2, best = null, bd = 1e9;
    all.forEach(function (b) {
      if (b.i === cur.i) return;
      var dx = b.x + b.w / 2 - cx, dy = b.y + b.h / 2 - cy;
      var fwd = k === 'left' ? -dx : k === 'right' ? dx : k === 'up' ? -dy : dy, side = k === 'left' || k === 'right' ? Math.abs(dy) : Math.abs(dx);
      if (fwd <= 1) return;
      var d = fwd + side * 2;
      if (d < bd) { bd = d; best = b; }
    });
    if (best) stSel = best.i;
  }

  function drawConfirm() {
    hit.push({ x: 0, y: 0, w: W, h: H, fn: function () {} });
    // a sub line (IMPORT SAVE, 0.31) under the question, grey, and the box 14 taller for it
    var sub = confirm.sub || '', dy = sub ? 14 : 0;
    var w = Math.min(W - 16, Math.max(Math.max(confirm.q.length, sub.length) * 8 + 32, 136)), h = 52 + dy;
    var x = Math.round((W - w) / 2), y = Math.round((H - h) / 2);
    ctx.fillStyle = 'rgba(0,0,0,0.5)'; ctx.fillRect(0, 0, W, H);
    // solid under the window: the game's window is see-through, and over the menu its rows showed between YES and NO (0.3)
    ctx.fillStyle = SOM.themeName === 'blue' ? '#071030' : '#18181e'; ctx.fillRect(x + 2, y + 2, w - 4, h - 4);
    box(x, y, w, h);
    var q = confirm.q; if (q.length * 8 > w - 16) q = q.substr(0, Math.floor((w - 16) / 8));
    TC(q, W / 2, y + 12, 'w');
    if (sub) TC(sub.length * 8 > w - 16 ? sub.substr(0, Math.floor((w - 16) / 8)) : sub, W / 2, y + 26, 'g');
    var yes = confirm.sel === 0;
    cursor(yes ? x + w / 2 - 56 : x + w / 2 + 8, y + 28 + dy);
    T('YES', x + w / 2 - 44, y + 28 + dy, yes ? 'y' : 'w');
    T('NO', x + w / 2 + 20, y + 28 + dy, !yes ? 'y' : 'w');
    hit.push({ x: x, y: y + 20 + dy, w: w / 2, h: 24, fn: function () { var c = confirm; confirm = null; c.fn(); } });
    hit.push({ x: x + w / 2, y: y + 20 + dy, w: w / 2, h: 24, fn: function () { var c = confirm; confirm = null; if (c.no) c.no(); } });
  }

  refreshInfo(); build(); resize();
  setInterval(function () {
    tick++;
    if (hidden && toastT < tick) return;
    if ((sceneOn() && tick % 2 === 0) || tick % 4 === 0 || toastT >= tick) draw();     // the scene at 10 a second
  }, 50);
  window.__menu = { info: function () { return info; }, page: function () { return page; }, rows: function () { return rows; }, go: go,
    view: function () { return shownRows; },
    states: function () { return { arm: arm && arm.until > Date.now() ? { n: arm.n, act: arm.act } : null, line: stLine()[0], sel: stSel, buttons: stButtons, back: stBack, cards: stCards, W: W, H: H }; },
    tap: function (i) { if (i === 8) back(); else stTap(i); draw(); }, select: function (i) { stSel = i; draw(); }, armMs: function (ms) { ARM_MS = ms; },
    // tests (0.30): the launcher's tour. tour() is the last draw's card (null when none showed) and its steps; tourGo(n) shows
    // step n (-1 none, without marking it seen); tourSeen() its mark
    tour: function () { return { card: tourCard, at: tourAt, steps: tourSteps(), box: tourBox, sel: sel, W: W, H: H }; },
    tourGo: function (n) { tourAt = n; tourAsked = true; draw(); }, tourSeen: tourSeen,
    // tests (0.33): ACHIEVEMENTS' list as loaded and laid out, the row picked, the scroll, the view's box
    ach: function () { return { list: ach, sel: achSel, top: achTop, lay: achLay, view: achView, W: W, H: H,
      pics: pics.map(function (p) { return { u: p.u, x: p.x, y: p.y, s: p.s, grey: p.grey, shown: !!picImg(p.u) }; }) }; },
    raLines: function () { return raLines(); },
    hits: function () { return hit.map(function (b) { return [b.x, b.y, b.w, b.h, b.label || '']; }); } };
})();
