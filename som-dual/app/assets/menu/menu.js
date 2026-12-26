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
    if (window.SomScreen) SomScreen.set(info.settings.gfxCant ? 'off' : info.settings.screen || 'off');   // GRAPHICS' SCREEN LOOK (0.59)
    loadKit();
  }
  window.refresh = function () { refreshInfo(); if (page === 'ach') loadAch(); if (page === 'cards') loadCards(); build(); draw(); };   // 0.33: the list read again
  window.show = function (mode) {
    hidden = false; refreshInfo(); page = 'main'; sel = 0; scroll = 0; confirm = null; thumbs = {}; stack = []; arm = null; stMsgUntil = 0;
    armed = null; bMsgUntil = 0;
    if (waiting >= 0) { waiting = -1; if (H0.cancelRebind) H0.cancelRebind(); }
    build(); sel = firstLive(); draw();
  };
  // the launcher's scene (scene.js) animates only while the menu can be seen: the app calls sleep() when it closes the menu
  var hidden = false;
  window.sleep = function () { hidden = true; };
  document.addEventListener('visibilitychange', function () { hidden = document.hidden; });
  function sceneOn() { return !!window.MScene && info.mode !== 'pause'; }
  window.toast = function (m) { toastMsg = m; toastT = tick + 40; draw(); };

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

  /* The rows of each page (0.45, Portrait of Ruin Dual 0.35's standard layout, Dual Playbook 05 "Launcher and pause"; the
   * user: "Let's match menu layout to match PoR more"). A row is a button: label (and value: "NAME: VALUE"), sub (opens a
   * page), tip (its note, shown under the column while it has the cursor), dim (does nothing yet), ask (asks first: the
   * button turns red and reads SURE?, the line says what a second press does). {head, note: true} is one of the page's
   * own notes, shown under the column when the row with the cursor has no tip; {head} alone (CONTROLLER BUTTONS' COMBOS)
   * heads a column. Until 0.44: a list in one window, the launcher's version and screens in plates at the corners, the
   * notes as rows under the list, and YES / NO boxes for START OVER and RESET. */
  function build() {
    var s = info.settings || {}, rom = info.rom || {};
    rows = [];
    var opt = function (label, value, fn, tip) { rows.push({ label: label, value: value, fn: fn, tip: tip || '' }); };
    var sub = function (label, p, value) { rows.push({ label: label, value: value || '', sub: true, fn: function () { go(p); } }); };
    var backRow = function () { rows.push({ label: 'BACK', fn: back }); };
    if (page === 'main') {
      // the standard's rows (Portrait of Ruin Dual 0.35); RESET kept, asking first as the disc Duals' does
      if (info.mode === 'pause') {
        rows.push({ label: 'RESUME', fn: function () { H0.resume(); } });
        if (!info.linkShown) rows.push({ label: 'LINK SCREEN', fn: function () { H0.showLink(true); } });
        rows.push({ label: 'SAVE STATES', fn: function () { go('states'); } });
        if (raSet()) rows.push({ label: 'ACHIEVEMENTS', fn: openAch });     // 0.33: while a set is loaded
        if (info.cards > 0) rows.push({ label: 'SIGNED CARDS', fn: openCards });     // 0.52: once there is one
        rows.push({ label: 'SETTINGS', fn: function () { go('settings'); } });
        rows.push({ label: 'RESET', ask: 'PRESS AGAIN TO RESET THE GAME', fn: function () { H0.reset(); } });
        rows.push({ label: 'QUIT TO TITLE', fn: function () { H0.quit(); } });
      } else {
        // START GAME and SAVE STATES are there dimmed until there's a ROM (0.30-0.44: PICK ROM in their place); START
        // GAME asks first where CONTINUE could pick up (0.30-0.44: START OVER and its question)
        if (rom.ok && info.auto) rows.push({ label: 'CONTINUE', fn: function () { H0.start(true); } });
        rows.push({ label: 'START GAME', dim: !rom.ok, ask: rom.ok && info.auto ? 'PRESS AGAIN TO START FROM THE TITLE' : '',
          fn: function () { H0.start(false); } });
        rows.push({ label: 'SAVE STATES', dim: !rom.ok, fn: function () { go('states'); } });     // SAVE dim there
        if (raSet()) rows.push({ label: 'ACHIEVEMENTS', fn: openAch });
        // SAVE FILE (0.51; the user: "Look at PoR for layout: We need a export save option"): the game's own save, on a
        // page of its own beside CHANGE ROM (the launcher's other file picker), as Portrait of Ruin Dual 0.37 has it
        if (H0.pickSave) rows.push({ label: 'SAVE FILE', fn: function () { go('save'); } });
        rows.push({ label: rom.present ? 'CHANGE ROM' : 'PICK ROM', fn: function () { H0.pickRom(); } });
        rows.push({ label: 'SETTINGS', fn: function () { go('settings'); } });
        rows.push({ label: 'EXIT', fn: function () { H0.exit(); } });
      }
    } else if (page === 'states') {
      backRow();                                   // the cards are drawn by statesPage; BACK is the list's only row
    } else if (page === 'settings') {
      // 0.45: CONTROLLER BUTTONS and RETROACHIEVEMENTS (with its ON or OFF) open their own pages from here, as the
      // standard has them; GAME SOUND is here (it was SOUND's only row)
      sub('DISPLAY', 'display');
      sub('GRAPHICS', 'graphics');
      sub('SCREENS', 'screens');
      sub('CONTROLS', 'controls');
      sub('CONTROLLER BUTTONS', 'buttons');
      opt('GAME SOUND', onoff(s.audio !== false), function () { set('audio', !(s.audio !== false)); });
      sub('GAMEPLAY', 'gameplay');
      sub('QUALITY OF LIFE', 'qol');
      if (info.ra) sub('RETROACHIEVEMENTS', 'ra', onoff((info.ra || {}).on));       // 0.33
      // SIGNED CARDS (0.52): here on the launcher (its first page is full), on the first page in the pause menu, as Portrait
      // of Ruin Dual 0.58 has it; only once there is one
      if (info.cards > 0 && info.mode !== 'pause') rows.push({ label: 'SIGNED CARDS', sub: true, fn: openCards });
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
    } else if (page === 'cards') {
      backRow();                                   // the card is drawn by cardsPage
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
    } else if (page === 'graphics') {
      // GRAPHICS (0.59; the user: "Let's add some graphcial options, in the vein of hd-2d effects and other post processing,
      // light sun rays and depth. All should be a togglable under graphics"): each its own switch, all off at first
      // (GfxRenderer.java); SCREEN LOOK is the family's row, on both screens (../link/screen.js). Dimmed where they can't run
      var cant = s.gfxCant ? (/ANDROID/.test(s.gfxCant) ? 'THESE NEED ANDROID 10 OR NEWER' : 'THIS DEVICE COULD NOT RUN THEM. RESTART THE APP TO TRY AGAIN') : '';
      var fx = function (label, key, tip) { opt(label, onoff(s[key] && !cant), function () { set(key, !s[key]); }, cant || tip); };
      fx('SUN RAYS', 'gfxRays', 'SOFT LIGHT FALLS ACROSS THE FIELD OUTDOORS');
      // the three of 0.61 (the user: "Build 0.61 with the fixes, shadows, clouds and weather. Rain can be a low random chance")
      fx('CLOUD SHADE', 'gfxCloud', 'THE SHADE OF CLOUDS DRIFTS OVER THE LAND');
      fx('WEATHER', 'gfxWeather', 'SNOW, SAND, PETALS OR LEAVES IN THEIR PLACES. NOW AND THEN, RAIN');
      fx('SHADOWS', 'gfxShadow', 'EVERYONE CASTS A SHADOW ON THE GROUND');
      fx('GLOW', 'gfxGlow', 'MAGIC, FIRE AND OTHER BRIGHT THINGS SHINE');
      fx('DEPTH BLUR', 'gfxBlur', 'THE TOP AND BOTTOM OF THE FIELD GO SOFT, LIKE A MINIATURE');
      fx('LAYER DEPTH', 'gfxDepth', 'SOFT SHADE UNDER TREES AND ROOFS AND ROUND CHARACTERS');
      fx('COLOR AND VIGNETTE', 'gfxColor', 'RICHER COLORS AND DARKER CORNERS');
      opt('SCREEN LOOK', cant ? 'OFF' : { lcd: 'LCD GRID', crt: 'CRT CURVED', crtflat: 'CRT FLAT' }[s.screen] || 'OFF',
        function (d) { cycle('screen', ['off', 'lcd', 'crt', 'crtflat'], d); }, cant || 'THE GAME AND THE LINK SCREEN LOOK LIKE AN OLD LCD OR TV');
      if (cant) rows.forEach(function (r) { r.dim = true; });
      backRow();
    } else if (page === 'screens') {
      opt('LAYOUT', { second: 'SECOND SCREEN', single: 'ONE SCREEN' }[s.layout] || 'SECOND SCREEN', function (d) { cycle('layout', ['second', 'single'], d); });
      if (s.layout !== 'single') {
        opt('SPLIT', { auto: 'AUTO', off: 'OFF', lr: 'SIDE BY SIDE', tb: 'TOP AND BOTTOM' }[s.split] || 'AUTO', function (d) { cycle('split', ['auto', 'off', 'lr', 'tb'], d); });
        if (s.split === 'lr' || s.split === 'tb') opt('HINGE GAP', (s.gap || 0) + ' DP', function (d) { cycle('gap', ['0', '16', '26', '34', '40'], d); });
        opt('LINK SIDE PANEL', onoff(s.side), function () { set('side', !s.side); });
        opt('SECOND DISPLAY', onoff(s.useExternal), function () { set('useExternal', !s.useExternal); });
        // 0.47: only where there are two places to swap (Dual Playbook porting log, Dec 15: 0.1-0.46 showed it always, and
        // with a second display it did nothing). Last, so the cursor stays on SIDE PANEL or SECOND DISPLAY when a press of
        // either brings it or takes it away (the Java side reads the screens again after the layout: screensChanged).
        var scr = (info.screens || {}).how;
        if (scr === 'hinge' || scr === 'split' || scr === 'side' || scr === 'external')
          opt('SWAP SCREENS', onoff(s.swap), function () { set('swap', !s.swap); }, 'THE GAME AND LINK TRADE SCREENS');
      }
      backRow();
    } else if (page === 'controls') {
      opt('TOUCH PAD', String(s.touch || 'auto').toUpperCase(), function (d) { cycle('touch', ['auto', 'on', 'off'], d); });
      opt('PAD OPACITY', (s.padOpacity || 70) + '%', function (d) {
        var v = (s.padOpacity || 70) + 10 * (d || 1); if (v > 100) v = 20; if (v < 20) v = 100; set('padOpacity', v); });
      sub('CONTROLLER BUTTONS', 'buttons');                 // also on SETTINGS since 0.45
      backRow();
    } else if (page === 'gameplay') {
      // 0.45: each setting's note under the column while it has the cursor (0.26-0.44: all of them under the list; the
      // words are the user's of Dec 3, less the setting's name in front)
      opt('NO SLOWDOWN', onoff(s.overclock !== false), function () { set('overclock', !(s.overclock !== false)); },
        'NO LAG WITH MANY MONSTERS OR SPELLS');
      opt('ALLIES KEEP UP', onoff(s.allies !== false), function () { set('allies', !(s.allies !== false)); },
        'A STUCK ALLY NO LONGER STOPS YOU, AND IS BROUGHT OVER AFTER A SECOND');
      opt('SHOW MISSES', onoff(s.misses !== false), function () { set('misses', !(s.misses !== false)); },
        'MISS IS DISPLAYED OVER A MONSTER WHEN A HIT DID NOTHING');
      // ENEMY HP (0.43; the user: "Once hurt (Default), Always, Link Panel, and Off"; GameView, HpBars.java)
      opt('ENEMY HP', { hurt: 'ONCE HURT', always: 'ALWAYS', link: 'LINK PANEL', off: 'OFF' }[s.enemyHp] || 'ONCE HURT',
        function (d) { cycle('enemyHp', ['hurt', 'always', 'link', 'off'], d); },
        'BARS OVER MONSTERS, BOSSES AT THE TOP RIGHT. LINK PANEL: ON THE LINK SCREEN\'S FIGHT CARD INSTEAD');
      // CHARGE METER (0.56; the user: "Build B for now"; GameView, ChargeMeter.java)
      opt('CHARGE METER', onoff(s.chargeMeter), function () { set('chargeMeter', !s.chargeMeter); },
        'A BAR OVER YOUR HERO SHOWS THE WEAPON\'S CHARGE AND ITS LEVEL');
      // REWIND (0.23): its combo as CONTROLLER BUTTONS has it
      loadBinds();
      var rwb = binds.filter(function (b) { return b.name === 'REWIND'; })[0], rwk = rwb && rwb.keys.length ? rwb.keys[0] : '';
      opt('REWIND', onoff(s.rewind !== false), function () { set('rewind', !(s.rewind !== false)); },
        rwk && rwk.charAt(0) !== '&' ? 'HOLD ' + rwk + ' TO GO BACK. LET GO TO RESUME'
          : rwk ? 'SET A COMBO KEY IN SETTINGS, CONTROLLER BUTTONS' : 'SET ITS COMBO IN SETTINGS, CONTROLLER BUTTONS');
      if (s.devUnlock) sub('PLAYTEST CODES', 'dev');
      backRow();
    } else if (page === 'qol') {
      // QUALITY OF LIFE (0.25): changes to the game itself, each off by default (native/somqol.inc). The user: "Yes, build
      // all of them as options under Quality of life tab"
      opt('EARLY SWING DAMAGE', onoff(s.qolSwing), function () { set('qolSwing', !s.qolSwing); },
        'A SWING BEFORE 100% DOES TWICE ITS USUAL DAMAGE');                  // 0.30: "TWICE THE DAMAGE IT DID"
      opt('EARLY SWING AIM', onoff(s.qolAim), function () { set('qolAim', !s.qolAim); },
        'A SWING BEFORE 100% HAS ACCURACY OF ONE AT 100%');
      opt('FAST RING MENU', onoff(s.qolRing), function () { set('qolRing', !s.qolRing); },
        'THE RING TURNS TWICE AS FAST, AND OPENS AND CLOSES SOONER');
      opt('FAST CHESTS', onoff(s.qolChest), function () { set('qolChest', !s.qolChest); }, 'ANIMATION IN UNDER A SECOND');
      // 0.54, the user: "have mp restored on level up QoL toggle", "MP gain is the same if weapon is out or not",
      // "unlimited stamina out of combat QoL toggle", "Fix 20" (the original game's bugs)
      opt('MP ON LEVEL UP', onoff(s.qolMp), function () { set('qolMp', !s.qolMp); }, 'A LEVEL UP FILLS MP AS WELL AS HP');
      opt('EQUAL MAGIC EXP', onoff(s.qolMagic), function () { set('qolMagic', !s.qolMagic); },
        'SPELLS GAIN FULL EXPERIENCE WHERE WEAPONS ARE PUT AWAY, NOT HALF');
      opt('FREE RUNNING', onoff(s.qolRun), function () { set('qolRun', !s.qolRun); },
        'RUNNING COSTS NO STAMINA WITH NO MONSTERS NEAR');
      opt('BUG FIXES', onoff(s.qolFix), function () { set('qolFix', !s.qolFix); },
        'FIXES BUGS OF THE ORIGINAL GAME, SUCH AS CONFUSION KEPT IN A SAVE');
      // 0.55, the user on the camera research: "Add it. Test all boss rooms"
      opt('CENTERED CAMERA', onoff(s.qolCamera), function () { set('qolCamera', !s.qolCamera); },
        'SCROLLS SOONER UP AND DOWN, BUT NOT IN A BOSS ROOM');
      backRow();
    } else if (page === 'system') {
      rows.push({ label: rom.present ? 'CHANGE ROM' : 'PICK ROM', value: '', sub: true, fn: function () { H0.pickRom(); } });
      opt('SKIP LAUNCHER', onoff(s.skipLauncher), function () { set('skipLauncher', !s.skipLauncher); });
      // IMPORT SAVE was here (0.31-0.50); since 0.51 it is on the launcher's SAVE FILE page, with EXPORT
      // the launcher's tour again (0.30), from the launcher only: it is about the launcher's rows
      if (info.mode !== 'pause') rows.push({ label: 'APP TOUR', value: '', sub: true, fn: function () { stack = []; page = 'main'; sel = 0; scroll = 0; tourAt = 0; } });
      if (info.mode === 'pause') rows.push({ head: 'IMPORT OR EXPORT A SAVE: QUIT TO TITLE, THEN SAVE FILE', note: true });
      rows.push({ head: 'SECRET OF MANA DUAL ' + (info.version || ''), note: true });
      rows.push({ head: 'EMULATION: BSNES HD, GPL 3', note: true });
      rows.push({ head: 'LICENCE: ASSETS/LICENSES', note: true });
      backRow();
    } else if (page === 'save') {
      // SAVE FILE (0.51, Portrait of Ruin Dual 0.37's page): the game's battery save (its four files), not the app's save
      // states. IMPORT (0.31-0.50 IMPORT SAVE in SYSTEM; the user: "Let's have an import save function in options where you
      // can add an srm or sav file from retroarch") opens Android's picker, and asks first where the Dual's own save has a
      // game in it (MainActivity.pickSave, saveAsk below). EXPORT (MainActivity.makeSave) writes the save as it is, the
      // game's 8 KB, which is RetroArch's .srm; dim with no game in it. The launcher only: a running game holds the battery
      // RAM. The line under the column says what the save in use holds (saveLine).
      var ns = info.saves || 0;
      rows.push({ label: 'IMPORT SAVE FILE', fn: function () { if (H0.pickSave) H0.pickSave(); },
        tip: 'PICK A .SRM OR .SAV FILE FROM RETROARCH, THEN LOAD YOUR GAME AT THE TITLE SCREEN' });
      rows.push({ label: 'EXPORT SAVE FILE', dim: !ns || !H0.exportSave, fn: function () { H0.exportSave(); },
        tip: ns ? 'WRITES YOUR SAVED GAMES TO A .SRM FILE FOR RETROARCH OR ANOTHER EMULATOR' : 'NOTHING TO EXPORT UNTIL THE GAME HAS BEEN SAVED' });
      backRow();
    } else if (page === 'dev') {
      rows.push({ head: 'CHEATS FOR TESTING', note: true });
      opt('KEEP HP FULL', onoff(s.codeHp), function () { set('codeHp', !s.codeHp); });
      rows.push({ label: 'REFILL HP AND MP', value: 'GO', fn: function () { toast(H0.dev('hp')); } });
      rows.push({ label: '999999 GP', value: 'GO', fn: function () { toast(H0.dev('gp')); } });
      // 0.49 (the user: "ADD an exp and item drop chance multiplier to dev codes"): changes to the game the core makes
      // (native/somdev.inc); OFF is the game's own
      opt('EXP MULTIPLIER', { '1': 'OFF', '2': '2X', '4': '4X', '8': '8X' }[s.codeExp] || 'OFF',
        function (d) { cycle('codeExp', ['1', '2', '4', '8'], d); }, 'EACH KILL GIVES EVERY HERO THIS MANY TIMES ITS EXPERIENCE');
      opt('DROP MULTIPLIER', { '1': 'OFF', '2': '2X', '4': '4X', '8': '8X', all: 'ALWAYS' }[s.codeDrop] || 'OFF',
        function (d) { cycle('codeDrop', ['1', '2', '4', '8', 'all'], d); },
        'EACH MONSTER\'S CHANCE OF DROPPING A CHEST, TIMES THIS. ALWAYS: EVERY MONSTER THAT CAN DROP ONE DOES');
      backRow();
    } else if (page === 'buttons') {
      // 0.45 (the standard's page): two columns of functions and the COMBOS column beside them where they fit, BACK TO
      // DEFAULTS and BACK side by side under them; each row its keys, the controller's first, then a keyboard's in grey
      binds.forEach(function (b, i) {
        if (b.head) rows.push({ head: b.head });                // COMBOS (0.23): heads its column
        rows.push({ label: b.name, keys: b.keys || [], pad: b.pad == null ? (b.keys || []).length : b.pad, bind: i,
          wait: waiting === i, fn: function () { startWait(i); } });
      });
      rows.push({ label: 'BACK TO DEFAULTS', tail: true, fn: function () {
        H0.resetBinds(); loadBinds(); build(); bindMsg('DEFAULTS RESTORED', 'y'); } });
      rows.push({ label: 'BACK', tail: true, fn: back });
    }
    var first = firstSelectable(); if (sel < first || sel >= rows.length || rows[sel].head) sel = first;
  }
  function loadBinds() { try { binds = JSON.parse(H0.binds()); } catch (e) { binds = []; } }
  /* CONTROLLER BUTTONS' wait (0.45; the user: "For controls, make it so if no option is selected after 4 seconds, it
   * nulls. That way if someone doesn't want a hotkey or combo it can be blank"): a row picked waits for its new key; with
   * none pressed in WAIT_MS the row is left with none (Host.clearBind: NONE, or a combo with no key; the COMBO KEY
   * cleared turns the combos off). Back cancels. The app answers onRebind(i, res): 1 a key taken, -1 Back (nothing
   * changed), -2 the COMBO KEY pressed for a combo (refused: a combo is two keys), -3 cleared. */
  var WAIT_MS = 4000, waitUntil = 0, bMsg = '', bMsgC = 'y', bMsgUntil = 0;
  function startWait(i) {
    waiting = i; waitUntil = Date.now() + WAIT_MS; bMsgUntil = 0;
    H0.rebind(i); build();
  }
  function waitTick() {
    if (waiting < 0 || Date.now() < waitUntil) return;
    var i = waiting;
    waiting = -1;
    if (H0.clearBind) H0.clearBind(i);                    // the app clears it and answers onRebind(i, -3)
    else { H0.cancelRebind(); bindMsg('NOT CHANGED', 'g'); }
    build(); draw();
  }
  function bindMsg(m, c) { bMsg = m; bMsgC = c || 'y'; bMsgUntil = Date.now() + 3000; }
  function keysText(b) { return b && b.keys && b.keys.length ? b.keys.join(' / ') : 'NONE'; }
  window.onRebind = function (i, res) {
    waiting = -1; loadBinds(); build();
    var b = binds[i], nm = b ? b.name : '';
    if (res === -1) bindMsg('NOT CHANGED', 'g');
    else if (res === -2) bindMsg('NOT CHANGED: THAT IS THE COMBO KEY', 'r');
    else if (res === -3) bindMsg(nm + ': NONE', 'y');
    else bindMsg(nm + ': ' + keysText(b), 'y');
    draw();
  };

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
      if (p.ink) { drawInk(pctx, p.ink, p.x * sx, p.y * sy, p.w * sx, p.h * sy, Math.max(2, 1.1 * sy)); return; }   // a signature (0.52)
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
  // ------------------------------------------------------------------ SIGNED CARDS (0.52)
  /* The end cards signed on the Link screen, in the launcher's SETTINGS and on the pause menu (the Dual Playbook's "Signed
   * cards get no tab", Portrait of Ruin Dual 0.54 and 0.58's; the user: "Add the new END CARD things to this"). The Link
   * page hands the app each card ready to draw (Host.cards: {at, v, end, dev, tiles [[name, number, share]], lists
   * [{n, h heroes, r [[name, levels...]]}], s the ink's strokes in one length both ways}), newest first. Up and down go
   * between the card's window, DELETE and BACK; left and right to a newer or an older card; A on the window goes round its
   * numbers, weapon levels and magic levels. DELETE asks first (SURE?, 3 s), and a press within 350 ms of the first isn't
   * its answer. The signature is drawn on #pics, at the screen's own resolution. */
  var cards = [], cardAt = 0, cardShow = 0, cardSel = 0, cardArm = null, cardMsg = ['', 'y', 0], cardDrawn = null;
  var CARD_DOUBLE = 350;
  function loadCards() {
    var was = cards[cardAt] ? cards[cardAt].at : 0, k = -1;
    try { cards = (JSON.parse(H0.cards() || '[]') || []).filter(function (c) { return c && c.at; }); } catch (e) { cards = []; }
    cards.forEach(function (c, i) { if (c.at === was) k = i; });
    cardAt = k >= 0 ? k : Math.max(0, Math.min(cardAt, cards.length - 1));
  }
  function openCards() { cards = []; cardAt = 0; cardShow = 0; cardSel = 0; cardArm = null; cardMsg = ['', 'y', 0]; loadCards(); go('cards'); }
  function cardArmed() { return !!(cardArm && cardArm.until > Date.now() && cards[cardAt] && cardArm.at === cards[cardAt].at); }
  function cardStep(d) {
    var i = Math.max(0, Math.min(cards.length - 1, cardAt + d));
    if (i !== cardAt) { cardAt = i; cardArm = null; cardMsg[2] = 0; }
  }
  function cardPress(i) {
    cardSel = i;
    if (i === 0) { var c = cards[cardAt]; if (c) cardShow = (cardShow + 1) % (1 + (c.lists || []).length); return; }
    if (i === 2) { cardArm = null; back(); return; }
    if (!cards.length) return;
    var now = Date.now(), at = cards[cardAt].at;
    if (!cardArmed()) { cardArm = { at: at, since: now, until: now + ARMED_MS }; return; }
    if (now - cardArm.since < CARD_DOUBLE) return;
    cardArm = null;
    if (!H0.dropCard(String(at))) { cardMsg = ['COULD NOT DELETE IT', 'r', now + 3000]; return; }
    cards.splice(cardAt, 1);
    cardAt = Math.max(0, Math.min(cardAt, cards.length - 1));
    if (cards.length) cardMsg = ['CARD DELETED', 'y', now + 3000];
    else { back(); window.toast('CARD DELETED'); }
  }
  function cardPad(k) {
    if (k === 'up' || k === 'down') { cardArm = null; cardSel = (cardSel + (k === 'up' ? 2 : 1)) % 3; }
    else if (k === 'left' || k === 'right') cardStep(k === 'left' ? -1 : 1);
    else if (k === 'ok') cardPress(cardSel);
    else if (k === 'back') { if (cardArmed()) cardArm = null; else back(); }
  }
  /** A signature in a box: as large as fits, centred, its shape kept (the Link page's drawInk). */
  function drawInk(c2, strokes, x, y, w, h, lw) {
    var x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, m = 2 * lw;
    strokes.forEach(function (st) { st.forEach(function (p) { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }); });
    if (x1 < x0) return;
    var k = Math.min((w - 2 * m) / Math.max(0.004, x1 - x0), (h - 2 * m) / Math.max(0.004, y1 - y0), (w - 2 * m) * 1.6);
    var ox = x + w / 2 - k * (x0 + x1) / 2, oy = y + h / 2 - k * (y0 + y1) / 2;
    c2.save(); c2.beginPath(); c2.rect(x, y, w, h); c2.clip();
    c2.strokeStyle = '#f8f8f8'; c2.lineWidth = lw; c2.lineCap = 'round'; c2.lineJoin = 'round';
    strokes.forEach(function (st) {
      if (!st.length) return;
      c2.beginPath();
      st.forEach(function (p, i) { if (i) c2.lineTo(ox + k * p[0], oy + k * p[1]); else c2.moveTo(ox + k * p[0], oy + k * p[1]); });
      if (st.length === 1) c2.lineTo(ox + k * st[0][0] + 0.5, oy + k * st[0][1]);
      c2.stroke();
    });
    c2.restore();
  }
  function cardsPage() {
    var n = cards.length, c = cards[cardAt], cx = W / 2, w = Math.min(W - 8, 420), x0 = Math.round(cx - w / 2), tall = Math.max(0, H - 224);
    var winH = 118 + Math.min(52, tall >> 2), sigH = 39 + Math.min(60, tall >> 2);
    var y0 = 2 + Math.max(0, (H - 222 - (winH - 118) - (sigH - 39)) >> 1), wy = y0 + 26, sy = wy + winH + 2, ly = sy + sigH + 2, by = ly + 14;
    var title = n ? 'SIGNED CARD ' + (cardAt + 1) + ' OF ' + n : 'SIGNED CARDS', hw = title.length * 8 + 32;
    box(cx - hw / 2, y0, hw, 24); TC(title, cx, y0 + 7, 'w');
    cardDrawn = { title: title, words: [], boxes: {}, W: W, H: H };
    var say = function (s2, x, y, col, right) { if (right) TTR(s2, x, y, col); else TT(s2, x, y, col); cardDrawn.words.push([s2, right ? x - TW(s2) : x, y, TW(s2)]); };
    var press = function (name, x, y, bw, bh, fn) { cardDrawn.boxes[name] = [x, y, bw, bh]; if (fn) hit.push({ x: x, y: y, w: bw, h: bh, label: name, fn: fn }); };
    box(x0, wy, w, winH);
    if (cardSel === 0 && n) { ctx.strokeStyle = kit.css.y; ctx.lineWidth = 1; ctx.strokeRect(x0 + 0.5, wy + 0.5, w - 1, winH - 1); }
    press('card', x0, wy, w, winH, n ? function () { cardPress(0); } : null);
    var ix = x0 + 12, iw = w - 24, y = wy + 9, foot = wy + winH - 8;
    if (c) {
      var d = new Date(c.at), p2 = function (v) { return ('0' + v).slice(-2); };
      var when = MON[d.getMonth()] + ' ' + d.getDate() + ' ' + d.getFullYear() + ' ' + p2(d.getHours()) + ':' + p2(d.getMinutes());
      var head = c.end ? 'THE MANA BEAST IS DEFEATED' : 'THE RUN SO FAR', one = TW(head) + 12 + TW(when) <= iw;
      say(head, ix, y, 'y'); if (!one) y += 12;
      if (one) say(when, ix + iw, y, 'w', true); else say(when, ix, y, 'w');
      y += 12;
      if (c.dev) { say('PLAYTEST CODES WERE USED', ix, y, 'r'); y += 12; }
      y += 3;
      var L = cardShow > 0 ? (c.lists || [])[cardShow - 1] : null;
      if (L) cardList(L, ix, y, iw, foot - y, say); else cardTiles(c.tiles || [], ix, y, iw, foot - y, say);
    } else TTC('NO SIGNED CARDS', cx, wy + winH / 2 - 6, 'g');
    // the signature, DELETE beside it
    var dw = 66, sw = w - dw - 6;
    ctx.fillStyle = '#0c0c14'; ctx.fillRect(x0, sy, sw, sigH);
    ctx.strokeStyle = kit.css.y; ctx.lineWidth = 1; ctx.strokeRect(x0 + 0.5, sy + 0.5, sw - 1, sigH - 1);
    ctx.fillStyle = 'rgba(156,156,164,0.3)'; ctx.fillRect(x0 + 8, sy + sigH - 9, sw - 16, 1);
    cardDrawn.boxes.sign = [x0, sy, sw, sigH];
    if (c && (c.s || []).length) {
      var b = { ink: c.s, x: x0 + 3, y: sy + 3, w: sw - 6, h: sigH - 6 };
      if (pctx) pics.push(b); else drawInk(ctx, b.ink, b.x, b.y, b.w, b.h, 1.2);
    } else if (c) TTC('NOT SIGNED', x0 + sw / 2, sy + sigH / 2 - 6, 'g');
    var dx = x0 + w - dw, dy = sy + ((sigH - BTN_H) >> 1);
    drawButton(dx, dy, dw, { label: 'DELETE' }, cardSel === 1, !n ? 'dim' : cardArmed() ? 'armed' : '');
    press('DELETE', dx, sy, dw, sigH, n ? function () { cardPress(1); } : null);
    // the line: what a press does, or did
    var next = c ? (cardShow + 1) % (1 + (c.lists || []).length) : 0;
    var line = cardArmed() ? ['PRESS AGAIN TO DELETE THIS CARD', 'y'] : cardMsg[2] > Date.now() ? cardMsg
      : cardSel === 1 ? ['THIS DELETES THE CARD FOR GOOD', 'l']
      : cardSel === 0 && c && (c.lists || []).length ? ['PRESS A FOR THE ' + ['NUMBERS', 'WEAPON LEVELS', 'MAGIC LEVELS'][next], 'l']
      : n > 1 ? ['LEFT AND RIGHT SHOW ANOTHER CARD', 'l'] : ['', 'l'];
    cardDrawn.line = line[0];
    if (line[0]) { var lt = fitT(line[0], w); TTS(lt, Math.round(cx - TW(lt) / 2), ly, line[1]); }
    // NEWER, BACK, OLDER (BACK alone with one card)
    var bw = Math.min(96, Math.floor((w - 12) / 3)), bx = Math.round(cx - bw / 2);
    drawButton(bx, by, bw, { label: 'BACK' }, cardSel === 2, '');
    press('BACK', bx, by - 1, bw, BTN_H + 4, function () { cardPress(2); });
    if (n > 1) {
      drawButton(bx - bw - 6, by, bw, { label: 'NEWER' }, false, cardAt > 0 ? '' : 'dim');
      press('NEWER', bx - bw - 6, by - 1, bw, BTN_H + 4, function () { cardStep(-1); });
      drawButton(bx + bw + 6, by, bw, { label: 'OLDER' }, false, cardAt < n - 1 ? '' : 'dim');
      press('OLDER', bx + bw + 6, by - 1, bw, BTN_H + 4, function () { cardStep(1); });
    }
  }
  var CARD_SHORT = { 'WEAPON ORBS': 'ORBS', 'WEAPON SKILL': 'WEAPONS', 'PARTY EXP': 'EXP' };
  /** A card's numbers: name and number, across as many columns as fit (a long name's short form where it doesn't fit); a
   *  bar under each where the rows have room. */
  function cardTiles(tiles, x, y, w, h, say) {
    var cols = w >= 330 ? 3 : 2, gap = 14, cw = Math.floor((w - (cols - 1) * gap) / cols), rowsN = Math.max(1, Math.ceil(tiles.length / cols));
    var rh = Math.min(20, Math.floor(h / rowsN)), bars = rh >= 17;
    y += Math.max(0, Math.floor((h - rowsN * rh) / 2));
    tiles.forEach(function (t, i) {
      var tx = x + (i % cols) * (cw + gap), ty = y + Math.floor(i / cols) * rh, name = i < 3 ? t[0] : String(t[0]).toUpperCase(), v = String(t[1]).toUpperCase();
      if (TW(name) > cw - TW(v) - 6) name = CARD_SHORT[name] || name;
      say(fitT(name, cw - TW(v) - 6), tx, ty, 'l'); say(v, tx + cw, ty, t[2] >= 1 ? 'y' : 'w', true);
      if (bars && t[2] >= 0 && kit.bar) kit.bar(ctx, tx, ty + 13, cw, 3, t[2], t[2] >= 1 ? kit.css.y : '#88b8f8');
    });
  }
  /** A card's weapon or magic levels: its eight rows in two halves side by side, or in one where the window is tall; each
   *  hero's column headed by the name, or its first letter where that is wider than the column. */
  function cardList(L, x, y, w, h, say) {
    var half = h < 13 + 8 * 12, cols = half ? 2 : 1, gap = 14, cw = Math.floor((w - (cols - 1) * gap) / cols), per = half ? 4 : 8;
    var rh = Math.min(16, Math.floor((h - 13) / per)), lw = 0, title = String(L.n).toUpperCase();
    L.r.forEach(function (r) { lw = Math.max(lw, TW(String(r[0]).toUpperCase())); });
    lw = Math.max(lw, TW(title)) + 6;
    var vw = Math.floor((cw - lw) / Math.max(1, L.h.length));
    for (var c2 = 0; c2 < cols; c2++) {
      var bx = x + c2 * (cw + gap);
      if (!c2) say(title, bx, y, 'y');
      L.h.forEach(function (nm, j) { say(TW(nm) <= vw - 3 ? nm : nm.charAt(0), bx + lw + j * vw, y, 'l'); });
      for (var k = 0; k < per; k++) {
        var r = L.r[c2 * per + k];
        if (!r) continue;
        var ty = y + 13 + k * rh;
        say(String(r[0]).toUpperCase(), bx, ty, 'w');
        for (var j = 1; j < r.length; j++) say(r[j] == null ? '-' : String(r[j]), bx + lw + (j - 1) * vw, ty, r[j] == null ? 'g' : r[j] >= 8 ? 'y' : 'w');
      }
    }
  }

  function firstSelectable() { for (var i = 0; i < rows.length; i++) if (!rows[i].head) return i; return 0; }
  /** Where a page opens (0.45): its first row that does something (PICK ROM before a ROM, not the dimmed START GAME);
   *  the dimmed ones stay reachable by the pad (Fire Emblem Dual's lesson). */
  function firstLive() { for (var i = 0; i < rows.length; i++) if (!rows[i].head && !rows[i].dim) return i; return firstSelectable(); }
  var stack = [];
  function go(p) {
    stack.push([page, sel]); page = p; sel = 0; scroll = 0; arm = null; stMsgUntil = 0; armed = null; bMsgUntil = 0;
    if (p === 'states') stSel = canSave() ? 0 : 1;              // on the launcher, the first LOAD
    if (p === 'buttons') loadBinds();
    refreshInfo(); build();
  }
  function back() {
    if (waiting >= 0) { waiting = -1; H0.cancelRebind(); bindMsg('NOT CHANGED', 'g'); build(); return; }
    if (confirm) { var c0 = confirm; confirm = null; if (c0.no) c0.no(); return; }
    if (armed) { armed = null; return; }                         // BACK lets go of a SURE? first (0.45)
    arm = null;                                                  // BACK clears an armed SAVE or LOAD, and leaves
    if (!stack.length) { if (info.mode === 'pause') H0.resume(); return; }
    var s = stack.pop(); page = s[0]; sel = s[1]; refreshInfo(); build();
    sel = Math.min(sel, rows.length - 1);                        // SIGNED CARDS gone with its last card (0.52)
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
    if (!on) { set('codeHp', false); set('codeExp', '1'); set('codeDrop', '1'); }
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
    } else if (page === 'cards') {
      cardPad(k);
    } else if (k === 'up' || k === 'down') {
      armed = null;                                                // a move lets go of a SURE? (0.45)
      var d = k === 'up' ? -1 : 1, i = sel;
      do { i = (i + d + rows.length) % rows.length; } while (rows[i].head && i !== sel);
      sel = i;
    } else if (k === 'ok') pick(rows[sel], 1);
    else if (k === 'left' || k === 'right') {
      // 0.45: across the columns where there are some (CONTROLLER BUTTONS), else a setting's value back or on
      armed = null;
      var dd = k === 'left' ? -1 : 1, r2 = rows[sel];
      if (!sideways(dd) && r2 && r2.value && !r2.sub && r2.value !== 'GO' && r2.fn && page !== 'main') r2.fn(dd);
    }
    else if (k === 'back') back();
    refreshInfo(); build(); draw();
  };
  /** A row picked (A, or a tap: d -1 on its left third). Dim rows do nothing; a row that asks first turns red and reads
   *  SURE? (3 s), and a second press does it (Dual Playbook 05, "Asking first"). */
  var armed = null, ARMED_MS = 3000;
  function pick(r, d) {
    if (!r || r.head) return;
    if (r.dim) { armed = null; return; }
    if (r.ask && !(armed && armed.label === r.label && armed.until > Date.now())) {
      armed = { label: r.label, line: r.ask, until: Date.now() + ARMED_MS };
      return;
    }
    armed = null;
    if (r.fn) r.fn(d);
  }

  var hit = [];
  cv.addEventListener('pointerdown', function (e) {
    if (crashLines()) { crashDismiss(); return; }
    var at = window.SomScreen ? SomScreen.from(e.clientX / innerWidth, e.clientY / innerHeight) : [e.clientX / innerWidth, e.clientY / innerHeight];
    var x = at[0] * W, y = at[1] * H;                               // on a curved CRT, the point under the finger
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
    var cx = W / 2;
    if (page === 'states') {                          // a lower title box: the cards' pictures get the room
      box(cx - 60, 2, 120, 32);                       // 32: the frame's edges clear of the big letters (0.3)
      BIG('SAVE STATES', cx, 9, 'w');
      statesPage(); finish(); return;
    }
    if (page === 'ach') { achPage(); finish(); return; }   // achPage draws its own title (0.33)
    if (page === 'cards') { cardsPage(); finish(); return; }
    if (armed && armed.until <= Date.now()) armed = null;   // 3 s and a SURE? lets go by itself
    columnPage();
    finish();
  }

  // ------------------------------------------------------------------ the standard layout (0.45)
  /* Dual Playbook 05 "Launcher and pause": Portrait of Ruin Dual 0.35's layout, on the user's "This should be the standard
   * layout of the menu options" (Dec 9), here on "Let's match menu layout to match PoR more" (Dec 13). Every page but SAVE
   * STATES and ACHIEVEMENTS is one centred column of buttons, all the same width: above it the game's title with DUAL
   * under it (the launcher and the pause menu) or the page's name; under it a line (which ROM is in, what a second press
   * does, the note of the row with the cursor or the page's own notes); at the screen's foot the version, the core and its
   * licence, and the screens. In this game's look: its letters (tight, as the Link page sets them), its gold cursor, and
   * buttons in its windows' colours (the theme's fill, a lit edge; gold round the cursor's, red with SURE? when a press
   * asks first). A page fits in steps (Fire Emblem Dual 0.54's, from Xenogears Dual's): one column, rows 17 then 16 apart;
   * then more columns (down past a column's foot goes on at the next one's top, a heading starts a column); last one
   * column that scrolls. */
  var BTN_H = 15, BTN_TY = 2, LINE_H = 12, FOOT_H = 13, COLGAP = 6, TITLE_W = 152, TITLE_H = 48, HEAD_H = 24;
  var PAGE_TITLE = { settings: 'SETTINGS', display: 'DISPLAY', graphics: 'GRAPHICS', screens: 'SCREENS', controls: 'CONTROLS', buttons: 'CONTROLLER BUTTONS',
                     gameplay: 'GAMEPLAY', qol: 'QUALITY OF LIFE', system: 'SYSTEM', dev: 'PLAYTEST CODES', ra: 'RETROACHIEVEMENTS',
                     save: 'SAVE FILE' };
  var HOW = { hinge: 'DUAL SCREEN', split: 'SPLIT', external: 'SECOND DISPLAY', side: 'SIDE PANEL', single: 'ONE SCREEN', panel: 'ONE SCREEN' };
  var LAUNCH_LABELS = ['CONTINUE', 'START GAME', 'SAVE STATES', 'ACHIEVEMENTS', 'SIGNED CARDS', 'SAVE FILE', 'CHANGE ROM', 'PICK ROM', 'SETTINGS', 'EXIT',
                       'RESUME', 'LINK SCREEN', 'RESET', 'QUIT TO TITLE'];
  var lastPlan = null;
  // tight letters, as the Link page sets them (each letter by its ink; Plain's stand-in letters before a ROM)
  function TW(s) { return kit.width(String(s), true); }
  function TT(s, x, y, c) { kit.text(ctx, String(s), Math.round(x), Math.round(y), c || 'w', true); }
  function TTC(s, cx, y, c) { TT(s, cx - TW(s) / 2, y, c); }
  function TTR(s, rx, y, c) { TT(s, rx - TW(s), y, c); }
  // the lines under the column and the foot are on the scene or the backdrop, not in a window: a dark shadow under them
  function TTS(s, x, y, c) { TT(s, x + 1, y + 1, 'k'); TT(s, x, y, c); }
  /** A key's short form where buttons are narrow (lvl 1: the d-pad's on its own row just D-PAD; 2: a combo's key alone,
   *  "& R1"), the same on every row of the page (keyLvl, set by the plan). */
  var keyLvl = 0;
  function shortKey(label, k, lvl) {
    if (lvl == null) lvl = 2;
    var m = /^D-PAD (UP|DOWN|LEFT|RIGHT)$/.exec(k);
    if (lvl >= 1 && m && m[1] === label) return 'D-PAD';
    if (lvl >= 2 && / & /.test(k)) return '& ' + k.split(' & ').pop();
    return k;
  }
  /** CONTROLLER BUTTONS' grid (0.45, the standard's page): the functions in two columns and the COMBOS column beside
   *  them, BACK TO DEFAULTS and BACK at its foot (a 224-high screen has no room for a row of them under nine rows). Each
   *  column as wide as its rows need, keys at their full names where all fit, else short (shortKey); the room left
   *  shared out. Null where it doesn't fit: then one column that scrolls. */
  function gridPlan(items, top, lines) {
    var hi = -1, n = items.length, tl = 0;
    items.forEach(function (r, k) { if (r.head && hi < 0) hi = k; if (r.tail) tl++; });
    if (hi < 1) return null;
    var room = H - FOOT_H - 2 - 3 - lines * LINE_H - top, half = Math.ceil(hi / 2);
    var groups = [[], [], []];
    for (var k = 0; k < n; k++) groups[k < half ? 0 : k < hi ? 1 : 2].push(k);
    var need = function (r, lvl) {
      if (r.head) return TW(r.head) + 4;
      if (!r.keys) return TW(r.label) + 12;
      return TW(r.label) + 14 + TW(shortKey(r.label, r.keys[0] || 'NONE', lvl));
    };
    var avail = W - 16;                                  // the cursor's room at the left, centred
    for (var lvl = 0; lvl < 3; lvl++) {
      var ws = groups.map(function (g) { return g.reduce(function (m, k) { return Math.max(m, need(items[k], lvl)); }, 0); });
      var total = ws[0] + ws[1] + ws[2] + 2 * COLGAP;
      if (total > avail) continue;
      var extra = Math.min(48, Math.floor((avail - total) / 3));
      ws = ws.map(function (w) { return (w + extra) & ~1; });
      total = ws[0] + ws[1] + ws[2] + 2 * COLGAP;
      for (var p = BTN_H + 2; p >= BTN_H + 1; p--) for (var gap = 1; gap >= 0; gap--) {
        var deep = Math.max(groups[0].length, groups[1].length, groups[2].length + gap);
        if (deep * p - (p - BTN_H) > room) continue;
        var x0 = (W - total) >> 1, xs = [x0, x0 + ws[0] + COLGAP, x0 + ws[0] + ws[1] + 2 * COLGAP], boxes = [];
        groups.forEach(function (g, c) {
          g.forEach(function (k, j) {
            var row = c === 2 && items[k].tail ? deep - (n - k) : j;          // the tail at the column's foot
            boxes[k] = [xs[c], top + row * p, ws[c], BTN_H];
          });
        });
        return { cols: 3, pitch: p, boxes: boxes, first: 0, visible: n, scroll: false, lineY: top + deep * p - (p - BTN_H) + 3,
                 x0: x0, blockW: total, top: top, lvl: lvl };
      }
    }
    return null;
  }
  function fitT(s, px) {
    s = String(s);
    if (TW(s) <= px) return s;
    while (s.length > 1 && TW(s + '...') > px) s = s.slice(0, -1);
    return s.replace(/[ ,.:;\/&-]+$/, '') + '...';
  }
  function wrapT(s, px) {
    var out = [], line = '';
    String(s).split(' ').forEach(function (w) { var t = line ? line + ' ' + w : w; if (line && TW(t) > px) { out.push(line); line = w; } else line = t; });
    if (line) out.push(line);
    return out;
  }
  /** What a setting's button shows after its name ("NAME: VALUE"); none for a page, an action or GO. */
  function shownValue(r) { return r.value && r.value !== 'GO' ? String(r.value) : ''; }
  function valueInk(v) { return v === 'OFF' ? 'g' : v === 'ON' ? 'n' : 'b'; }
  function buttonW(r) {
    if (r.head) return TW(r.head);
    if (r.keys) {                                                 // CONTROLLER BUTTONS: room for its first key beside its name
      var k0 = r.keys[0] || 'NONE';
      return TW(r.label) + 8 + TW(/ & /.test(k0) ? '& ' + k0.split(' & ').pop() : k0);
    }
    var v = shownValue(r);                                        // a switch: room for either word, so a press moves nothing (0.61)
    return TW(r.label) + (v ? TW(': ') + (v === 'ON' || v === 'OFF' ? Math.max(TW('ON'), TW('OFF')) : TW(v)) : 0);
  }
  /** Where a page's buttons go. items: the rows drawn as buttons or headings, in order (tail: the last ones, which sit in
   *  a row of their own under the columns where there are columns); labW the widest button's words; top the first row's
   *  y; lines the lines held under the column; most the columns allowed. Each item's box, and the line's y. */
  function plan(items, labW, top, lines, most, tail) {
    if (page === 'buttons') { var gp = gridPlan(items, top, lines); if (gp) return gp; }
    var n = items.length, footY = H - FOOT_H - 2, room = footY - (lines ? 3 + lines * LINE_H : 0) - top;   // 0.52: no gap for no lines (SETTINGS' 11 rows)
    var one = Math.min(W - 16, Math.max(page === 'buttons' ? 232 : 144, labW + 20)) & ~1;
    function flow(cols, per, body, inl) {            // each item's column and row; null if they need more than cols
      var at = [], c = 0, r = 0, deep = 0;
      for (var i = 0; i < body; i++) {
        if (r >= per || (cols > 1 && items[i].head && r > 0)) { c++; r = 0; }
        at.push([c, r]); r++; deep = Math.max(deep, r);
      }
      if (c >= cols) return null;
      if (inl && cols > 1) {                         // the tail at the foot of the last column, a row clear where it can be
        deep = per;
        for (var k = 0; k < inl; k++) { var a = at[body - inl + k]; a[1] = Math.max(a[1], per - inl + k); }
      }
      return { at: at, cols: c + 1, deep: deep };
    }
    for (var c = 1; c <= most; c++) for (var p = BTN_H + 2; p >= BTN_H + 1; p--) for (var tv = 0; tv < (c > 1 && tail ? 2 : 1); tv++) {
      var colW = c === 1 ? one : Math.min(page === 'buttons' ? 180 : one, Math.floor((W - 12 - (c - 1) * COLGAP) / c)) & ~1;
      if (c > 1 && colW < labW + (page === 'buttons' ? 6 : 12)) continue;
      // CONTROLLER BUTTONS: its BACK TO DEFAULTS and BACK at the COMBOS column's foot where there's room there (a 224-high
      // screen has no room for a row of them under nine rows), else in a row of their own under the columns
      var tl = c > 1 && tail && tv === 1 ? tail : 0, inl = c > 1 && tail && tv === 0 ? tail : 0;
      var body = n - tl, extra = tl ? p + 2 : 0;
      var fit = Math.floor((room - extra + p - BTN_H) / p);
      for (var per = Math.ceil(body / c); per <= fit; per++) {
        var f = flow(c, per, body, inl);
        if (!f) continue;
        var blockW = f.cols * colW + (f.cols - 1) * COLGAP, x0 = (W - blockW) >> 1, boxes = [];
        for (var i = 0; i < body; i++) boxes.push([x0 + f.at[i][0] * (colW + COLGAP), top + f.at[i][1] * p, colW, BTN_H]);
        var end = top + f.deep * p - (p - BTN_H);
        if (tl) {                                    // the tail's row, centred under the columns
          var tw = Math.min(colW, Math.max(96, labW + 16)), tx = (W - (tl * tw + (tl - 1) * COLGAP)) >> 1, ty = end + 4;
          for (var k = 0; k < tl; k++) boxes.push([tx + k * (tw + COLGAP), ty, tw, BTN_H]);
          end = ty + BTN_H;
        }
        return { cols: f.cols, pitch: p, boxes: boxes, first: 0, visible: n, scroll: false, lineY: end + 3, x0: x0, blockW: blockW, top: top };
      }
    }
    // 0.59: one column with its buttons touching, before one that scrolls (SETTINGS' 12 rows with a signed card, where the
    // screen has no width for two columns)
    var up = Math.max(0, n * BTN_H - room);          // moved up under the title by what it lacks, 5 of the 7 px there at most
    if (up <= 5) {
      top -= up;
      return { cols: 1, pitch: BTN_H, boxes: items.map(function (r, i) { return [(W - one) >> 1, top + i * BTN_H, one, BTN_H]; }), first: 0, visible: n,
               scroll: false, lineY: top + n * BTN_H + 3, x0: (W - one) >> 1, blockW: one, top: top };
    }
    // one column that scrolls, with room at its right for the arrows
    var vis = Math.max(1, Math.floor((room + 16 - BTN_H) / 16)), cw = Math.min(one, W - 24) & ~1, cx0 = (W - cw) >> 1;
    if (sel >= 0) {
      var k0 = items.indexOf(rows[sel]);
      if (k0 >= 0 && k0 < scroll) scroll = k0;
      if (k0 >= scroll + vis) scroll = k0 - vis + 1;
    }
    scroll = Math.max(0, Math.min(scroll, Math.max(0, n - vis)));
    var bx = [];
    for (var j = 0; j < n; j++) bx.push(j < scroll || j >= scroll + vis ? null : [cx0, top + (j - scroll) * 16, cw, BTN_H]);
    return { cols: 1, pitch: 16, boxes: bx, first: scroll, visible: Math.min(vis, n), scroll: true,
             lineY: top + Math.min(vis, n) * 16 - 1 + 3, x0: cx0, blockW: cw, top: top };
  }
  /** One button in the game's window colours: a dark rim (gold round the cursor's), a lit inner edge, the theme's fill;
   *  red with SURE? when it asks first; grey words when dim. */
  function drawButton(x, y, w, r, on, state) {
    var h = BTN_H, mid = SOM.themeFill('mid') || [136, 136, 148];
    ctx.fillStyle = on ? kit.css.y : '#101014'; ctx.fillRect(x, y, w, h);
    var g = ctx.createLinearGradient(0, y + 1, 0, y + h - 1);
    if (state === 'armed') { g.addColorStop(0, 'rgb(176,40,40)'); g.addColorStop(1, 'rgb(96,16,16)'); }
    else if (state === 'dim') { g.addColorStop(0, 'rgb(54,54,62)'); g.addColorStop(1, 'rgb(30,30,36)'); }
    else { g.addColorStop(0, SOM.themeFill('top')); g.addColorStop(1, SOM.themeFill('bot')); }
    ctx.fillStyle = g; ctx.fillRect(x + 1, y + 1, w - 2, h - 2);
    ctx.fillStyle = state === 'dim' ? 'rgba(' + mid.join(',') + ',0.35)' : 'rgba(' + mid.join(',') + ',0.9)';
    ctx.fillRect(x + 1, y + 1, w - 2, 1); ctx.fillRect(x + 1, y + 1, 1, h - 2);
    if (on && state !== 'armed') { ctx.fillStyle = 'rgba(248,208,72,0.18)'; ctx.fillRect(x + 2, y + 2, w - 3, h - 3); }
    var ty = y + BTN_TY;
    if (state === 'armed') { TTC('SURE?', x + w / 2, ty, 'w'); return; }
    var ink = state === 'dim' ? 'g' : on ? 'y' : 'w';
    if (r.keys) {                                     // CONTROLLER BUTTONS: the function at the left, its keys at the right
      TT(r.label, x + 5, ty, ink);
      var room = w - 14 - TW(r.label);
      if (r.wait) { TTR(fitT('PRESS A BUTTON', room), x + w - 5, ty, (tick >> 3) & 1 ? 'r' : 'y'); return; }
      if (!r.keys.length) { TTR('NONE', x + w - 5, ty, 'g'); return; }
      var parts = r.keys.map(function (k, i) { return [shortKey(r.label, k, keyLvl), i < r.pad ? (on ? 'y' : 'w') : 'g']; });
      var tw = function (ps) { return ps.reduce(function (a, p, i) { return a + TW(p[0]) + (i ? TW(' / ') : 0); }, 0); };
      if (tw(parts) > room && r.pad > 0) parts = parts.slice(0, r.pad);          // a keyboard's keys go first
      if (tw(parts) > room) parts = parts.slice(0, 1);
      if (tw(parts) > room) parts = [[shortKey(r.label, parts[0][0]), parts[0][1]]];   // D-PAD, or a combo's key alone
      if (tw(parts) > room) parts = [[fitT(parts[0][0], room), parts[0][1]]];
      var px = x + w - 5 - tw(parts);
      parts.forEach(function (p, i) { if (i) { TT(' / ', px, ty, 'g'); px += TW(' / '); } TT(p[0], px, ty, p[1]); px += TW(p[0]); });
      return;
    }
    var v = shownValue(r);
    if (!v) { TTC(fitT(r.label, w - 10), x + w / 2, ty, ink); return; }
    var lab = r.label + ': ', vv = fitT(v, w - 10 - TW(lab)), tx = Math.round(x + (w - TW(lab) - TW(vv)) / 2);
    TT(lab, tx, ty, ink);
    TT(vv, tx + TW(lab), ty, state === 'dim' ? 'g' : valueInk(vv));
  }
  /** "V0.45 - BSNES HD, GPL 3 - DUAL SCREEN", shorter where the screen is narrow. */
  function footText() {
    var how = HOW[(info.screens || {}).how] || '', v = 'V' + (info.version || '');
    var tries = [[v, 'BSNES HD CORE, GPL 3', how], [v, 'BSNES HD, GPL 3', how], [v, 'BSNES HD', how], [v, how], [v]];
    for (var t = 0; t < tries.length; t++) {
      var s = tries[t].filter(function (p) { return p; }).join(' - ');
      if (TW(s) <= W - 8) return s;
    }
    return v;
  }
  /** The lines under the column, [text, colour]: which ROM is in (the launcher), RetroAchievements' (its page), CONTROLLER
   *  BUTTONS' (what to do, what the last press did), else the tip of the row with the cursor, or the page's own notes. */
  function columnLines(lineW) {
    var rom = info.rom || {}, out = [], r = rows[sel];
    if (page === 'main' && info.mode !== 'pause') {
      var bad = 'NOT SECRET OF MANA USA ' + (rom.crc || '').toUpperCase();
      if (TW(bad) > lineW) bad = 'NOT SECRET OF MANA USA';                       // 0.30: the CRC ran off a 256-wide screen
      out.push(!rom.present ? ['PICK YOUR SECRET OF MANA ROM', 'y'] : !rom.ok ? [bad, 'r'] : ['ROM: SECRET OF MANA, USA', 'l']);
    } else if (page === 'buttons') {
      // two lines (a 224-high screen has room for no more under nine rows): what to do, or what the last press did; then
      // the row's own note. Waiting: which press, then the countdown
      var w0 = arguments.length > 1 ? arguments[1] : waiting, b = binds[w0], hkAt = -1;
      binds.forEach(function (x, i) { if (x.head && hkAt < 0) hkAt = i; });
      var onCombo = arguments.length > 2 ? arguments[2] : !!(r && r.keys && hkAt >= 0 && r.bind >= hkAt);
      if (w0 >= 0 && b) {
        var hk = hkAt >= 0 && binds[hkAt].keys.length ? binds[hkAt].keys[0] : '';
        out.push([w0 === hkAt ? 'PRESS THE NEW COMBO KEY'
          : hkAt >= 0 && w0 > hkAt ? 'PRESS THE KEY TO GO WITH ' + (hk || 'THE COMBO KEY') + ' FOR ' + b.name
          : 'PRESS THE NEW BUTTON FOR ' + b.name, 'y']);
        var left = Math.max(1, Math.min(Math.ceil(WAIT_MS / 1000), Math.ceil((waitUntil - Date.now()) / 1000)));
        out.push(['NO PRESS IN ' + left + (left === 1 ? ' SECOND' : ' SECONDS') + ' CLEARS IT. BACK CANCELS', 'l']);
      } else {
        out.push(bMsgUntil > Date.now() ? [bMsg, bMsgC] : ['PICK ONE, THEN PRESS ITS NEW BUTTON', 'l']);
        // the user's words of Dec 3 for the combos; the grey keys explained (the user, Dec 13: "explain the Z Y that shows
        // after like A and B on controls")
        var noHot = hkAt >= 0 && !binds[hkAt].keys.length;
        out.push(onCombo && noHot ? ['NO COMBO KEY: THE COMBOS ARE OFF', 'y']
          : onCombo ? ['HOLD THE COMBO KEY, THEN PRESS THE OTHER KEY', 'g']
          : ['GREY KEYS ARE A KEYBOARD\'S. ONE IN USE SWAPS', 'g']);
      }
    } else {
      if (page === 'save') out.push(saveLine());                 // 0.51: the save in use first, whichever row has the cursor
      if (r && r.tip) out.push([r.tip, 'l']);
      else rows.forEach(function (x) { if (x.note) out.push([x.head, x.c || 'g']); });
    }
    var lines = [];
    out.forEach(function (l) { wrapT(l[0], lineW).forEach(function (t) { lines.push([t, l[1]]); }); });
    return lines;
  }
  /** SAVE FILE's first line (0.51), as Portrait of Ruin Dual's IN USE: which of the game's four files hold a game (Host's
   *  saveFiles, bit 0 the first). No time, as PoR's has: the app writes the battery file at every pause and quit. */
  function saveLine() {
    var m = info.saveFiles || 0, f = [];
    for (var i = 0; i < 4; i++) if (m & (1 << i)) f.push(String(i + 1));
    if (!f.length) return info.saves ? ['IN USE: ' + info.saves + ' SAVED GAMES', 'w'] : ['IN USE: NO SAVED GAMES YET', 'y'];
    if (f.length === 1) return ['IN USE: A SAVED GAME IN FILE ' + f[0], 'w'];
    return ['IN USE: SAVED GAMES IN FILES ' + f.slice(0, -1).join(', ') + ' AND ' + f[f.length - 1], 'w'];
  }
  /** The most lines a page may want under its column (so its buttons stay put as the cursor moves). */
  function linesHeld(lineW) {
    var most = 0, keep = sel;
    if (page === 'buttons') {                     // idle on either kind of row, and waiting for each row
      most = Math.max(columnLines(lineW, -1, false).length, columnLines(lineW, -1, true).length);
      binds.forEach(function (b, i) { most = Math.max(most, columnLines(lineW, i, false).length); });
      return most;
    }
    if (page === 'main' && info.mode !== 'pause') return 1;
    rows.forEach(function (r, i) { if (r.tip) { sel = i; most = Math.max(most, columnLines(lineW).length); } });
    sel = keep;
    var notes = 0; rows.forEach(function (x) { if (x.note) notes += wrapT(x.head, lineW).length; });
    return Math.max(most, notes, rows.some(function (x) { return x.ask; }) ? 1 : 0);
  }
  function columnPage() {
    var main = page === 'main', launcher = main && info.mode !== 'pause', cx = W / 2, idx = [], labW = 0;
    var lineW = Math.min(W - 12, 340);
    rows.forEach(function (r, i) { if (!r.note) { idx.push(i); labW = Math.max(labW, buttonW(r)); } });
    if (main) LAUNCH_LABELS.forEach(function (s) { labW = Math.max(labW, TW(s)); });   // the same width as rows come and go
    var items = idx.map(function (i) { return rows[i]; }), tail = rows.filter(function (r) { return r.tail; }).length;
    var held = linesHeld(lineW), headH = main ? TITLE_H : HEAD_H;
    if (launcher) tourCursor();                                   // the row a tour step is about gets the cursor (0.30)
    // the plan, then the whole block lowered by up to a quarter of the room it leaves (16 at most)
    var P = plan(items, labW, 4 + headH + 5, held, page === 'buttons' ? 3 : 2, tail);
    var spare = H - FOOT_H - 2 - (P.lineY + held * LINE_H), dy = Math.max(0, Math.min(16, spare >> 2));
    if (dy) { P = plan(items, labW, 4 + dy + headH + 5, held, page === 'buttons' ? 3 : 2, tail); }
    var headY = 4 + dy;
    keyLvl = P.lvl || 0;
    if (launcher && tourOn()) {                                   // the tour's card beside the row it frames
      var tsh = tourShift(items, P);
      if (tsh) P.boxes = P.boxes.map(function (b) { return b && [b[0], b[1] + tsh, b[2], b[3]]; });
    }
    // the header
    if (main) {
      box(cx - TITLE_W / 2, headY, TITLE_W, TITLE_H);
      BIG('Secret of Mana', cx, headY + 10, 'w');
      TC('DUAL', cx, headY + 28, 'y');
      if (launcher) tourBox = { title: [cx - TITLE_W / 2, headY, TITLE_W, TITLE_H], rom: null, rows: {}, how: null };
    } else {
      var head = PAGE_TITLE[page] || '', hw = head.length * 8 + 32;
      box(cx - hw / 2, headY, hw, HEAD_H);
      TC(head, cx, headY + 7, 'w');
    }
    // the buttons
    items.forEach(function (r, k) {
      var b = P.boxes[k], i = idx[k];
      if (!b) return;
      if (r.head) { var hx = Math.round(b[0] + (b[2] - TW(r.head)) / 2); TTS(r.head, hx, b[1] + BTN_TY, 'y'); return; }   // a column's heading
      var on = i === sel, st = r.dim ? 'dim' : armed && armed.label === r.label ? 'armed' : '';
      drawButton(b[0], b[1], b[2], r, on, st);
      if (on) cursor(b[0] - 7, b[1] + BTN_TY);
      if (launcher) tourBox.rows[r.label] = [b[0] - 8, b[1], b[2] + 8, BTN_H];
      (function (ii, rr) { hit.push({ x: b[0], y: b[1] - 1, w: b[2], h: BTN_H + 2, label: rr.label,
        fn: function (d) {
          if (waiting >= 0 && waiting !== rr.bind) { waiting = -1; H0.cancelRebind(); }   // another row tapped while one waits
          sel = ii; pick(rr, d); } }); })(i, r);
    });
    if (P.scroll) {                                               // more above or below: arrows at the column's right
      if (P.first > 0) cursorUp(P.x0 + P.blockW + 5, P.top);
      if (P.first + P.visible < items.length) cursorDown(P.x0 + P.blockW + 5, P.top + (P.visible - 1) * 16 + 8);
    }
    shownRows = [P.first, P.visible, items.length];
    // the lines, centred; what a second press does takes the first
    var lines = columnLines(lineW);
    if (armed) lines = [[armed.line, 'y']].concat(launcher ? [] : lines.slice(1));
    if (lines.length > held) {                                   // cut, with "..." on the last that shows
      lines = lines.slice(0, Math.max(1, held));
      var last = lines[lines.length - 1];
      lines[lines.length - 1] = [fitT(last[0] + ' ...', lineW).replace(/ \.\.\.$/, '...'), last[1]];
    }
    var drawn = [];
    lines.forEach(function (l, k) {
      if (!l[0]) return;
      var s = fitT(l[0], lineW), w = TW(s), x = Math.round(cx - w / 2), y = P.lineY + k * LINE_H;
      TTS(s, x, y, l[1]);
      drawn.push([s, x, y, w]);
    });
    // the foot
    var ft = footText(), fw = TW(ft), fx = Math.round(cx - fw / 2), fy = H - FOOT_H;
    TTS(ft, fx, fy, 'g');
    lastPlan = { P: P, idx: idx, lines: drawn, foot: [fx, fy, fw] };
    if (launcher) {
      var d0 = drawn[0];
      tourBox.rom = d0 && !armed ? [d0[1] - 2, d0[2] - 1, d0[3] + 4, LINE_H + 1] : null;
      var how = HOW[(info.screens || {}).how] || '';
      tourBox.how = how ? [fx + fw - TW(how) - 2, fy - 1, TW(how) + 4, FOOT_H] : null;
      if (tourAt < 0 && !tourAsked && !tourSeen() && !confirm && !crashLines()) { tourAsked = true; tourAt = 0; }
    }
  }
  /** While a tour step frames one of the launcher's rows: how far to move the column (down gives the card room above the
   *  row, up below it) where the card fits neither way, as little as will do; 0 where it fits. The column stands in the
   *  middle of the screen since 0.45 (0.30-0.44 it stood low, and the cards went over it). drawTour's card: 59 + 13 a
   *  line high, 2 off the screen's edge and 4 off the frame. */
  function tourShift(items, P) {
    var list = tourSteps(), st = list[Math.min(tourAt, list.length - 1)];
    if (!st) return 0;
    var want = st[0], k = -1;
    items.forEach(function (r, i) { if (r.label === want) k = i; });
    if (k < 0 || !P.boxes[k]) return 0;
    var w = Math.min(W - 16, 320), ch = 59 + 13 * wrapPx(st[1], w - 20).length, y = P.boxes[k][1];
    var above = y - 6, below = H - 6 - y - BTN_H;
    if (above >= ch || below >= ch) return 0;
    var down = ch - above, up = ch - below;
    var canDown = y + down + BTN_H + 3 <= H - 3, canUp = y - up - 3 >= 3;
    if (canDown && (!canUp || down <= up)) return down;
    return canUp ? -up : 0;
  }
  /** Left or right where there are columns (or the tail's row): to the nearest button that way, on about the same row.
   *  False where there's none, so a setting's value moves instead. */
  function sideways(d) {
    if (!lastPlan) return false;
    var P = lastPlan.P, idx = lastPlan.idx, k = idx.indexOf(sel), cur = P.boxes[k];
    if (!cur) return false;
    var best = -1, bs = 1e9;
    for (var j = 0; j < idx.length; j++) {
      var b = P.boxes[j];
      if (!b || j === k || rows[idx[j]].head) continue;
      var dx = (b[0] + b[2] / 2) - (cur[0] + cur[2] / 2), dyy = Math.abs((b[1] + b[3] / 2) - (cur[1] + cur[3] / 2));
      if (dx * d <= 4) continue;
      var sc = dyy * 4 + Math.abs(dx);
      if (sc < bs) { bs = sc; best = j; }
    }
    if (best < 0) return false;
    sel = idx[best];
    return true;
  }
  function cursorUp(x, y) { ctx.fillStyle = kit.css.y; for (var i = 0; i < 4; i++) ctx.fillRect(x - i, y + i, 2 * i + 1, 1); }
  function cursorDown(x, y) { ctx.fillStyle = kit.css.y; for (var i = 0; i < 4; i++) ctx.fillRect(x - 3 + i, y + i, 7 - 2 * i, 1); }
  function finish() {
    var cx = W / 2;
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
    if (window.SomScreen) SomScreen.show(cv, pics.length > 0);   // SCREEN LOOK (0.59); no curve under those pictures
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
    // 0.45, the standard's rows: START GAME (asking first where CONTINUE could pick up; 0.30-0.44 START OVER, or START),
    // SAVE STATES (0.30-0.44 LOAD STATE) and CHANGE ROM are there before a ROM too, START GAME and SAVE STATES dimmed
    if (has.CONTINUE) list.push(['CONTINUE', 'This takes you back to where you left off. The app keeps your place each time you leave the game.', rw.CONTINUE]);
    if (rom.ok && has.CONTINUE) list.push(['START GAME', 'This goes back to the game\'s title screen, where you can load a saved game or begin a new one. Your saves are kept.', rw['START GAME']]);
    else if (rom.ok) list.push(['START GAME', 'This starts the game at its title screen, where you can load a saved game or begin a new one.', rw['START GAME']]);
    if (rom.ok) list.push(['SAVE STATES', 'This opens your four save state slots, each with a picture. During play, you save to them from the pause menu.', rw['SAVE STATES']]);
    // 0.51: SAVE FILE, on its own row (0.31-0.50: IMPORT SAVE, a step on SETTINGS' row, the row under SYSTEM)
    if (has['SAVE FILE']) list.push(['SAVE FILE', 'IMPORT SAVE FILE brings in saved games from a RetroArch .srm file. EXPORT SAVE FILE writes yours out for RetroArch or another emulator.', rw['SAVE FILE']]);
    if (has['PICK ROM']) list.push(['PICK ROM', 'Pick your ROM file here. The app keeps a copy, so you only do this once. START GAME and SAVE STATES work once it\'s picked.', rw['PICK ROM']]);
    else if (has['CHANGE ROM'] && !rom.ok) list.push(['CHANGE ROM', 'Pick the right ROM file here. The app keeps a copy. START GAME and SAVE STATES work once it\'s picked.', rw['CHANGE ROM']]);
    list.push(['SETTINGS', 'Here you can change the display, the graphics, the screens, the controls, the sound and the gameplay. APP TOUR, under SYSTEM, shows this tour again.', rw.SETTINGS || null]);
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
    for (var i = 0; i < rows.length; i++) if (rows[i].label === st[0]) { sel = i; return; }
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
    waitTick();                                                   // CONTROLLER BUTTONS' 4 s (0.45)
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
    // tests (0.52): SIGNED CARDS as drawn last (its words and boxes), the card, the window's side, the focus, DELETE's question
    cards: function () { return { n: cards.length, at: cardAt, show: cardShow, sel: cardSel, armed: cardArmed(), drawn: cardDrawn, card: cards[cardAt] || null,
      ink: pics.filter(function (p) { return p.ink; }).map(function (p) { return [p.x, p.y, p.w, p.h]; }) }; },
    hits: function () { return hit.map(function (b) { return [b.x, b.y, b.w, b.h, b.label || '']; }); },
    // tests (0.45): the standard layout as last drawn (each button's box and label, the lines under the column, the foot),
    // the press that asks first, CONTROLLER BUTTONS' wait (the row waiting, ms left) and its line
    layout: function () {
      if (!lastPlan) return null;
      var P = lastPlan.P;
      return { cols: P.cols, pitch: P.pitch, scroll: P.scroll, W: W, H: H,
        buttons: lastPlan.idx.map(function (i, k) { var r = rows[i]; return { i: i, label: r.label || r.head || '', head: !!r.head,
          box: P.boxes[k], sel: i === sel, dim: !!r.dim, keys: r.keys || null }; }),
        lines: lastPlan.lines.map(function (l) { return { text: l[0], x: l[1], y: l[2], w: l[3] }; }), foot: footText(), footBox: lastPlan.foot };
    },
    tw: function (s) { return TW(s); }, bw: function () { return rows.map(function (r) { return r.note ? null : [r.label || r.head, buttonW(r)]; }); },
    armed: function () { return armed ? { label: armed.label, line: armed.line } : null; },
    waiting: function () { return { i: waiting, left: waiting >= 0 ? waitUntil - Date.now() : 0, msg: bMsgUntil > Date.now() ? bMsg : '' }; },
    waitMs: function (ms) { WAIT_MS = ms; },
    pick: function (label) { for (var i = 0; i < rows.length; i++) if (rows[i].label === label) { sel = i; pick(rows[i], 1); refreshInfo(); build(); draw(); return true; } return false; } };
})();
