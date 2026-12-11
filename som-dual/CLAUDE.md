# Secret of Mana Dual: notes for the next session

Read these first, in order:
1. `..\Claude Handoff\WHERE WE LEFT OFF.md`
2. this file
3. `RAM-MAP.md`
4. the Link's `..\som-link\RAM-MAP.md`, which holds every game address

Background:
- The playbook: `..\..\..\..\DUAL PLAYBOOK\README.md` (the Claude folder's).
- The brief and the research behind it: `..\Secret of Mana - what a companion can fix.md`.

## What this is
**Secret of Mana Dual** is one Android APK.
- **The game screen:** Secret of Mana (USA), CRC32 `d0176b24`, headerless, 2 MiB HiROM. It runs on **bsnes-hd** (`DerKoun/bsnes-hd` @ `fc26b25`, GPLv3), linked in statically.
- **The Link screen:** Secret of Mana Link's own page (`..\som-link\page`), reading WRAM directly. In the Dual it also reads video memory, for MAP (the Link, since its 0.7, decodes the same tiles from the ROM instead).
- **Where the code comes from:**
  - Forked from **Soul Blazer Dual 0.11**: the host, menus, save states, build and zig toolchain. Soul Blazer's is from River King Dual 0.17.
  - This game's own: the core frontend (`somcore.cpp`, `somwide.inc`, `somfix.inc`), the ROM check, the menus' words, the fixes and the page's bridge.
- **Nothing from the game ships.** The player picks their ROM. The page, the menus and the touch pad's labels decode from it. `tools/romcheck_apk.py` checks every APK entry, the library included.
- **Why bsnes-hd:**
  - It is the most accurate SNES line, and the only one with widescreen built in.
  - It's heavier than snes9x. Soul Blazer Dual runs it at 60 fps on the Duo Lite with the line threads. This game hasn't been on a device yet.

## What it adds to the game (the frustrations it answers)
| Option (SETTINGS) | Default | What | Where |
|---|---|---|---|
| WIDESCREEN | on | The field goes on past each side of the game's 256, monsters too: since 0.39 as far as fills the game's view (`MainActivity.wideFit`, in steps of 8, at most 72): 72 on a 16:9 screen (the Duo, as 0.1-0.38 always were), 40 on a 3:2 one (the Konkr Pocket Advance, 960 x 640), 48 with TV 4:3 pixels on 16:9 (0.38 asked for 16:10, the same); none on a view no wider than the game. DISPLAY's note names the shape. The HUD and windows stay 4:3, the text stays sharp (hires), and the picture stops at the map's edge. Past a narrow room's edges its edge is carried on; the game select screen's leaves fill the width (0.2) | `native/somwide.inc`, `native/bsnes-dual.patch`, `docs/widescreen.md` |
| NO SLOWDOWN | on | The CPU at 200% (bsnes's overclock), in the field only since 0.3 (`ocField`: a map other than 0 and 8, a leader, the boy in the party, not Mode 7). At 200% the attract loop after the title breaks: garbage, then the boot again with wrong palettes | `somcore.cpp ocSync` |
| ALLIES KEEP UP | on | The game's tether, which stops the leader when an ally would leave the middle of the screen, is off. An ally the AI leaves off the picture for 60 frames is brought to the leader, and so is one outside the game's box when Y, X or Select is pressed | `native/somfix.inc` |
| SHOW MISSES (0.21) | on | "MISS" in the game's letters over a monster whose hit did nothing (a roll that missed, or a hit for 0), rising as the game's own numbers do: the game shows nothing then. The core looks after every frame (+`$059` taken with the HP unchanged, or the monster's dodge at +`$011`); the Java draws it on the picture where the monster stands. The Link page shows the same misses (`N.misses`). `..\som-link\RAM-MAP.md`, "A hit that does nothing". Since 0.43 placed by the picture's shift at a map's edge (`som_sprite_shift`; 0.21-0.42 put it up to 72 px beside the monster there), and over the monster's HP bar where one shows | `native/somfix.inc` (`missFrame`, `som_misses`), `GameView.drawMisses`, `MainActivity.overlay` |
| ENEMY HP (0.43, GAMEPLAY) | ONCE HURT | The user: "Yes, build A. For bosses, we can have the bar on top right. ... If floating HP bars are enabled, have the LINK screen hp bars hidden for enemies so should be : Once hurt (Default), Always, Link Panel, and Off. bar on top would ahve name , health bar and HP value, kind of how PoR does it" (style A of `..\Renders\hpbars-mock 2026-12-10`). **ONCE HURT:** a slim bar (16 x 2 in a dark frame, green, yellow under 1/2, red under 1/4) over a monster once its HP is below full; **ALWAYS:** over every monster; both hide the Link screen's fight card. **LINK PANEL:** no bars, the fight card as before. **OFF:** no enemy HP anywhere. **Bosses** (kinds 87-127, their minions too: Tropicallo's Bramblers, Wall Face's eyes) get a box each at the picture's top right, up to 3, as Portrait of Ruin Dual's: the name in gold, under it the bar with the HP in white (the HP just lost pale until it drains), DEFEATED in lavender at 0, then it fades; the OSD goes below them. **Where:** after every frame the core reads each monster slot (3-14: +$180 kind, +$182/+$184 HP, +$20/+$22 the feet, +$45 the height, +$83/+$90 the sprite pieces) and, since the picture is drawn from the OAM the game built a frame before, gives the bar for the records of the frame before; each monster's offset from its pieces to the OAM (5-11 by kind, -1 for Spider Legs) is learned from the OAM (8 frames the same), and the bar is held at its tallest pose for 1.5 s so it doesn't bob. The monsters' bars hide with the ring open (the bosses' boxes stay); both hide in scenes, dialogue and loads, a boss's box fading out and back. People, chests, orbs and freed slots get none | `native/somfix.inc` (`hpFrame`, `som_hp_bars`, `som_sprite_shift`), `HpBars.java`, `GameView` (`drawMonsterBars`, `drawBosses`), `RomGfx` (`textTight`, `enemyName`), `menu.js` GAMEPLAY, `LinkBridge.enemyHp`, the page's `fightOnPage`, `tests/hpcheck.py`, `tests/hppage.py`, `tests/hpbars/` |
| (always) The AI grid from the page (0.21) | — | A tap on a hero's small grid on PARTY (since 0.29; until 0.28 a tap anywhere on the column, which now opens their stats) opens their ACT. grid, big; a tap on a cell sets it in the game as the game's own ACT. screen does on leaving it (`$A257`, `$CC73`, `$CC7A` + k, then the game's `JSL $C1:0020`: the AI script starts again, the stats are worked out again). The core can't call the game's code, so for one pass of the field's main loop its `JSL $02:C786` (`$C0:B08C`) is pointed at a stub in bank `$C8`'s padding that makes the call, only at a safe frame end with the game in the player's hands; a tap in a scene or with the ring open waits. `..\som-link\RAM-MAP.md`, "The AI settings"; `RAM-MAP.md` | `native/somfix.inc` (`aiFrame`, `som_ai_set`), `LinkBridge.aiSet`, the page's `aiCard` |
| (always) TAP TO CAST (0.35) | — | CAST on the girl's and the sprite's PARTY columns: a spirit, a spell (its MP from the player's ROM; greyed when short), a target (a hero, a monster, ALL where the game offers it); the column says CASTING until the MP goes, or CAN'T CAST. The core makes the cast as player 1's presses through the game's own ring, a frame at a time, each checked against the ring in WRAM before the next (Y or X to open, X to the caster's ring, Down to magic, Left to the spirit, B, Left to the spell, B, Right until the hand is on the target, B); it gives up and closes the ring with Y on any surprise. Nothing in the game is changed: the game takes the MP and picks the targets. The player's own buttons wait while it presses (about 4 s; 3 s with FAST RING MENU); a load or a rewind ends it. Refused (CAN'T CAST) with the pause menu up, a cast being made, the ring open, a scene, a menu, Flammie, the cannon, the caster down, away or another player's. The Link can't press the game's buttons, so it has no CAST. `..\som-link\RAM-MAP.md`, "Casting by presses" | `native/somfix.inc` (`castFrame`, `som_cast_start`), `somcore.cpp som_run`, `LinkBridge.castSpell`/`castState`, the page's `castCard`, `tests/cast/` |
| (always) More controllers | — | A second and a third controller join with START, mid-game: a virtual Multitap in port 2 | `MainActivity.playerOf`, `Native.setPads`, `somcore.cpp inputState` |
| REWIND (0.23, GAMEPLAY) | on | Hold the REWIND combo (L3 and X) to go back a frame a refresh, silently; let go to play on. After every frame the core takes bsnes's own unsynchronized state (no run to a sync point; the threads' stacks as they stand, good only in this process) and keeps the newest whole and, for each older one, the bytes that differ XORed with the runs alike as lengths (about 3.6-3.8 KB a frame of a 454 KB state; 0.46 ms a frame on the PC), 32 MB (about 2.5 minutes). A step loads the one before and runs a frame with no buttons to draw it. A load, a reset and the option off clear it. While fast, a state every third frame. "REWIND and the combos" below | `native/somrewind.inc`, `bsnes-dual.patch` (`retro_dual_quick_size`/`_save`), `MainActivity.Emu.run`, `tests/rewindcheck.py` |
| QUALITY OF LIFE (0.25, its own page) | all off | Four changes to the game itself, each a few ROM bytes changed in memory (the user: "Yes, build all of them as options under Quality of life tab"; the research's 11, 15 and 16, checked first for feasibility). EARLY SWING DAMAGE: a swing before 100% loses one of its two cuts, the damage halving (`$C0:5383` LSR to NOPs), so it does twice what it did. EARLY SWING AIM: its accuracy isn't halved either (`$C0:50A0` BEQ to BRA), so early swings land as often as full ones. FAST RING MENU: the ring's turn and radius steps doubled (a turn about twice as fast; opening, changing rings and closing 7-10 frames sooner). FAST CHESTS: the lock-breaking animation's scripts end at once (183 frames to 43). The core changes the bytes after a frame only in the player's hands (a map, a leader, no event, the ring closed) with the CPU away from them; off puts the game's own back. `..\som-link\RAM-MAP.md`, "Changes tested for feasibility" | `native/somqol.inc`, `menu.js` page `qol`, `tests/qolcheck.py` |
| (always) Combos (0.23) | — | The user's: hold L3 (the COMBO KEY), then L1 saves slot 1, L2 loads slot 1, X rewinds (held), R1 turns fast-forward on or off (0.29; held until 0.28: the user, "make FF hotkey a toggle not hold", then "Button combo should toggle it as well, not require holding it"). The FAST key (R3) toggles it too, and the Link page's FF button, all one setting (`ffOn`, `toggleFast`, the OSD's FAST FORWARD / NORMAL SPEED); the page's FF lights while it is on. Each rebindable in CONTROLLER BUTTONS. L3 alone still opens the Link panel, on being let go with no combo made | `MainActivity.dispatchKeyEvent`, `toggleFast`, `Binds` (`hotkey`, `combo`), `menu.js` `buttons` |
| SAVE STATES | — | Four slots with pictures, quick (L2/R2) and auto. To `DUAL PLAYBOOK\12-save-states.md` | as Soul Blazer Dual 0.11 |
| RETROACHIEVEMENTS (0.33, its own page) | off | Softcore RetroAchievements with the player's own login (only the token RA gives back is kept), organized as Portrait of Ruin Dual 0.28/0.29's (the user: "Yes, build it", "Check PoR implementation for how to organize the RA support"). RA's set for this ROM is game 400 (85 and a Rare Drops subset of 78; the hash `10a894199a9adc50ff88815fd9853e19` linked). Unlock cards at the top of the game's picture in the game's letters (`Ra.plain`); ACHIEVEMENTS (the whole list) on the pause menu while a set is loaded; progress kept as `<state>.ra` beside each state, and put in when the set comes even if the state was loaded first (CONTINUE). The app's first permission, INTERNET. Since 0.34, as PoR Dual 0.29/0.30's (the user: "Needs to match PoR RA implmemnetation, with the Icons from RA, Hide amount of players unlocked until it unlocks, etc. Make the text here easier to read as well"): RA's badge pictures and the game's icon (from media.retroachievements.org, kept in `files/ra-badges`) on ACHIEVEMENTS and the cards; RA's "Warning: Unknown Emulator" entry left out of the list, the counts and the cards; a locked one's share of players hidden; the page's words at the game's own spacing. `docs/retroachievements.md` | `native/ra.c`, `rajni.c`, `rcheevos/`, `Ra.java`, `GameView.drawCard`, `MainActivity` (the RA section at its end), `menu.js` pages `ra` and `ach`, `tests/ra/` |

## Layout
| Path | What |
|---|---|
| `app/src/com/jack/somdual/` | The Java side. The host's classes are as Soul Blazer Dual's; `Sfc`, `RomGfx` and the multitap are this game's. See the class list below |
| `app/assets/menu/` | Launcher and pause menu (`menu.js`), drawn with the Link's `rom.js`, `kit.js` and, since Dec 3 (Link 0.18), its `scene.js` (`../link/scene.js`: the launcher's scene lives in the Link's page now, so the Link's start screen draws the same file) |
| `app/assets/link/` | **A copy** of the Link's page, rewritten by every build. Edit the page in `..\som-link\page` |
| `native/` | `somcore.cpp/.h` (the frontend over bsnes-hd's libretro API: options, frames, the line threads, the watch hooks, the battery save, reads); `somwide.inc` (widescreen); `somfix.inc` (ALLIES KEEP UP, SHOW MISSES, the AI grid, TAP TO CAST, ENEMY HP); `somqol.inc` (QUALITY OF LIFE, 0.25); `somrewind.inc` (REWIND, 0.23); `somjni.c` (JNI and the crash report); `drive.c` (the desktop driver); `Makefile`; `jni.map`; `bsnes-dual.patch`. Since 0.33 (in the Android build only): `ra.c`/`ra.h` (softcore RetroAchievements, PoR Dual's glue for the SNES), `rajni.c` (its JNI, `Native.ra*`) and `rcheevos/` (12.3.0, MIT) |
| `app/assets/licenses/` | (0.33) `CREDITS.md`, bsnes-hd's GPL-3.0 and rcheevos' MIT (`build_apk.sh` copies it from `native/rcheevos/LICENSE`) |
| `tools/` | `setup_toolchain.sh`, `setup_work.sh`, `build_native.sh`, `build_apk.sh`, `symcheck.py`, `romcheck_apk.py`, `make_source_zip.py`, `make_public_tree.sh` (Dec 5: the GitHub copy, <https://github.com/Nihilspire/Secret-of-Mana-Dual>, from both apps' source zips: `bash tools/make_public_tree.sh 0.37 0.28 ~/som-release/tree`; README.md is `RELEASE.md`, LICENSE GPL-3.0; it refuses keys, game files, binaries, pictures but the icons, paths on this PC, the e-mail and the devices' serials, which it blanks in the notes; v0.37, v0.38, v0.39 and v0.40 went up from it. Since v0.39 the serials, ids and names it blanks and refuses are in WSL `~/som-release/private.txt`, not in the script, which is public too. v0.37's and v0.38's copies held them, and their notes the Konkr's serial: GitHub's history was rewritten without them on Dec 8 (the user: "Scrub them"; the handoff note's Dec 8 20:00 entry). The repo was renamed Secret-of-Mana-Dual by Dec 6; the old name redirects), `apkinfo.sh`, `crtbegin_so.c`, `include/` (jni.h, android/log.h), `icon/`, `re/` (`dis65.py`, a 65816 disassembler for the ROM; `tilesheet.py`; `eventflags.py`, every event script decoded: which event changes which event flag, on which map; `story_steps.py`, the flags at the 55 points of the folder's two sets of saves in story order, and the step table's check; `story_order.py`, the 34 points' order; `hintroute.py`, the door graph and the routes the page's arrow follows, in Python. Both for the "where next" research in `..\som-link\STORY-FLAGS.md`; `bgtiles.py`, the field's BG tiles from the ROM as the Link's MAP decodes them, with `--check` against video memory: `..\som-link\RAM-MAP.md`, "The field's tiles") |
| `tests/` | `dualdrive.py` (Python handle on the driver), `make_states.py`, `make_opening_states.py`, `smoke.py`, `page_live.py`, `page_live_server.py` (its server, for other page tests), `hint_live.py`, `hintplay.py`, `mapcheck.py`, `look_live.py`, `menushots.py`, `textfit.py`, `scenecheck.py`, `widetwin.py`, `warp.py` (reach any map), `sides_mockups.py`, `sidescheck.py`, `torncheck.py`, `freezecheck.py`, `playtest.py`, `logocheck.py`, `make_shop_states.py`, `shopcheck.py`, `gamelink.py`, `foundcheck.py`, `misscheck.py`, `misspage.py`, `mapsteady.py`, `aicheck.py`, `aipage.py`, `aicompare.py`, `rewindcheck.py`, `exitpage.py`, `qolcheck.py`, `menurenders.py`, `markcheck.py`, `ralink.py`, `mapwidths.py`, `statspage.py`, `thorfit.py` (0.40), `rapics.py` (0.34: made-up PNGs standing in for RA's badges, for the menu tests and the mock), `hpcheck.py` and `hppage.py` (0.43); `java/RaBridge.java` (the Link's `RetroArch.java` driven from the tests, Dec 4); `hpbars/` (0.43: `HpBarsTest.java` and `hpbars.sh`, `HpBars.java` on the PC's JVM) |
| `docs/widescreen.md` | How the widescreen is built, and what was checked |
| `docs/retroachievements.md` | Softcore RetroAchievements: what 0.33 and 0.34 built and their tests, and before it the feasibility test (Dec 4): RA's set for this ROM (game 400, the hash linked), the prototype |
| `tests/ra/` | `ra.sh` builds `ratest` (its own driver: `ratest.c` + `native/ra.c` + rcheevos over the host build's `somcore.o` and `libbsnes.a`; the Makefile and `drive.c` untouched) and runs a made-up set against a mock server (`mock/`, never RA's); `racheck.py` checks it: the set by the ROM's hash, a bonus subset, softcore awards, progress with a state, REWIND, the cost; B (0.33) a state loaded before its set came (CONTINUE) and the ACHIEVEMENTS list; C (0.36) such a state saved at once, a failed fetch and the retry's unload (the waiting bytes written and kept; 0.35's `ra.c` fails it). About 30 s. `jvm/jvm.sh` (0.33, PoR's): the app's `Ra.java` and `Native.java` on the PC's JVM over `rajni.c` + `ra.c` + rcheevos (`testlib.c` for the core's memory), against `jvm/mockserver.py`, 106 checks in about 11 s (0.34: the pictures, served by the mock as made-up PNGs, and RA's warning entries) |

The Java classes in `app/src/com/jack/somdual/`:
- `MainActivity`: the lifecycle, the menus' `Host` bridge, the page's `LinkBridge` (= `window.Native`), the emulation thread, bindings, and the players.
- `Native`: JNI.
- `Sfc`: pad bits and addresses.
- `GameView`, `TouchPadView` (the SNES pad).
- `RomGfx`: the game's 8x12 font from the ROM, for the touch pad and the on-screen messages; since 0.43 tight text
  (`textTight`, each glyph's ink trimmed, 2 px apart, as the page's) and the enemies' names (`enemyName`, ROM
  `0x0AA1CA`).
- `HpBars` (0.43): ENEMY HP's rules and layout, plain Java (`tests/hpbars/` runs it on the PC): the setting's modes,
  when a monster's bar shows, its place and colour, MISS over it, the bosses' boxes and their animation (PoR Dual's
  BossBars).
- `Ra` (0.33): RetroAchievements (PoR Dual 0.29's): the login, the set at each game, the network, the events as cards
  and menu lines, the ACHIEVEMENTS list; `Ra.plain()` puts RA's text in the game's letters; since 0.34 RA's badge
  pictures and the game's icon (fetched, kept, given to the cards and the page). Plain Java, so `tests/ra/jvm` runs it
  on the PC.
- `DualLayout`, `PanelArrow`/`PanelGeom`, `FrameQueue`, `VSync`, `AudioOut`, `Crash`.

## Build and paths
Windows with WSL (Ubuntu, user `nihilspire`).
- Scripts have LF endings and run as `wsl -e bash '<path>/script.sh'`.
- The folder has spaces, so put WSL commands in script files.

**Where things live:**
- **Native builds:** `~/.cache/som-dual-build`, with `native` and `tools` symlinked back here.
- **Core:** `~/src/bsnes-hd-som`, this project's copy of bsnes-hd @ `fc26b25` with `native/bsnes-dual.patch`. The patch adds:
  - memory accessors for WRAM, VRAM, CGRAM, battery RAM, the ROM, the CPU's PC, BG registers, a line's BG state, the I/O registers and OAM;
  - read and write watch hooks (only in `DUAL_TRACE` host builds);
  - `dual_hx` (hires rows at full detail);
  - `dual_shift` (the picture moved at a map's edge);
  - `dual_bands` (the bands' tiles in and out around each batch of lines);
  - `dual_parallel` (the line threads).
- **Regenerate the patch after any change to the core:** `git -C ~/src/bsnes-hd-som diff > native/bsnes-dual.patch`.
- **The Makefile and patched files:** bsnes builds each folder as one file that includes the rest, so the Makefile names `ppu-fast/*.cpp` and `cpu/*.cpp` as those objects' inputs. Any other included file you patch needs the same.

**No NDK: zig.** The library is built with `python3 -m ziglang c++ -target aarch64-linux-android`, with `ZIG_LIBC` pointing at `out/zig/libc.txt`. That uses bionic headers from River King Dual's sysroot, its stub libraries, and our `tools/crtbegin_so.c`. It builds a **static libc++** (exceptions and RTTI, which nall needs). The library needs only `libc libm libdl liblog`, so `minSdkVersion` is 28.

```bash
bash tools/setup_toolchain.sh          # once (zig, the sysroot, the core checkout + patch)
bash tools/setup_work.sh               # once: ~/som-work (the ROM copy, the player's saves unpacked)
bash tools/build_native.sh host        # the desktop driver: ~/.cache/som-dual-build/out/host/drive
bash tools/build_apk.sh                # native + symbol check + APK + sign + romcheck -> ..\Secret of Mana Dual X.Y.apk
python3 tools/make_source_zip.py       # ..\Secret of Mana Dual X.Y source.zip (no key, no password, no ROM)
```
- **Versions:** `VERSION` in `MainActivity.java` is the one source of truth (manifest versionName; versionCode = major*1000+minor). The page's own version is the Link's, stamped into the copy.
- **Symbols:** `out/symbols/libsomdual-X.Y.debug.so`, one per version. Put a crash report's `lib+0x...` through `llvm-symbolizer --obj=...`.
- **Signing:**
  - The key is `tools/somdual.keystore`, with its password in `tools/somdual.keystore.pass`. Both were made by the first build on 2026-11-30.
  - Never print or write the password anywhere.
  - Back both up: a new key forces an uninstall, and that loses saves.

## Test material
`~/som-work` (shared with the Link):
- `rom/som.sfc`;
- `saves/` (the user's zips unpacked: 17 battery saves `som-srm_NN-Place`, 21 snes9x save zips `som-save-jackieNN`);
- `states/srm/*.st` (bsnes-hd states, one per battery save and file slot, made by `tests/make_states.py`; `index.json` lists their map, place and level). Only `_s1` and `_s3` are real slots, and they aren't the notes' slot order: `tools/re/story_steps.py` lists which note each one is. Don't re-run `make_states.py` before fixing its boot timing: it was written when NO SLOWDOWN ran at 200% through the title, and since 0.3 (field only) a copy of its steps with a longer boot still reached only one slot. The states on disk are 0.2's and good;
- `re/` (`eventflags.json`, `story_points.json`, `story_steps.txt` from the two `tools/re` story tools);
- `states/shop/*.st` (0.17, `tests/make_shop_states.py`): a shop's ring open, at Neko's (to buy, to sell) and Todo Village's; since 0.18 Watts's ring at the Dwarven Village (`watts_menu`, `_can`, `_cannot`, `_nogold`, `_max`) and Northtown (`watts_north`);
- `states/opening/*.st` (0.6, `tests/make_opening_states.py`): the story's opening before the first save, made from `1_Potos_s1` with flag `10` (and `0B`) put back and `warp.py` into the map: the river room at 0, the way to Potos and Potos at 3, the pit at 6, Potos at 9 and A. They have the later save's other flags, gold and levels. `page_live_server.load_state` looks here after `states/srm`. Since 0.7 also `bt_library_17-6` and `bt_flammie_24-6`, made the same way from later saves (steps 14 and 24);
- a few states made by hand: `potos_talk.st`, `select.st`, `ul_walk.st`, `gaia1.st`;
- `dumps/` (memory dumps from the RE).

About the states:
- **The file-slot states came out in pairs.** Slot 2 equals slot 1, and slot 4 equals slot 3: the file menu's cursor moves miss once. So the tests use `_s1` and `_s3`.
- Snes9x states (`.zst` in the jackie zips) don't load in bsnes-hd.

| Test (WSL, from this folder) | Checks |
|---|---|
| `python3 tests/smoke.py` | The battery save in and out byte for byte; a state round trip restores WRAM exactly; the picture 800 x 224 with WIDESCREEN (72 px a side, rows doubled), 512 x 224 without; (0.39) the width asked for in pixels as the app does (`40px` 672 x 224, `48px` 704, `72px` 800, and `16:9` still), the sprite patch following each; the sprite patch and the tether switched with their options, the ROM's own bytes back when off; a second player joins with START and the tether stays then |
| `python3 tests/page_live.py OUT [--link]` | The page against the driver's live memory, the Dual's bridge (or the Link's with `--link`): quiet before a game and at the title; party, gear, map, fight card in five places; at the Duo's lower screen (640 x 480), the Thor's (826 x 720) and a wide shape. Since 0.9 every tab, before a game too, must draw without an error the page caught and painted (`info().drawErr`) |
| `python3 tests/mapcheck.py [--link] [STATE ...]` | MAP against the game's own picture (0.5): at each test state the page's MAP window under the camera, pixel by pixel against the core's frame. Mean at least 90% (0.5: 96% over 31 states; 0.4's way 74%), none under 60%; a drifting blended layer left out by design (the Haunted Forest's mist) is reported and skipped. With `--link` (Link 0.7) the page runs with the Link's bridge, so its tiles come from the ROM (`rom.js bgTiles`): those are also checked against video memory, at most 8 tiles differing (Dec 2: 95.6% mean in both modes, state for state; at most 6 tiles) |
| `python3 tests/look_live.py OUT` | 0.5's looks: every hero's and on-card monster's picture (sprite.js) equals one drawn independently from the same memory; the chest card (a scene made to run and an item added); the logo cut from the title the way the Java does it, taken by the page and drawn on the quiet screen (since 0.17 only the fallback). Give OUT as a full path |
| `python3 tests/shopcheck.py OUT [--link] [--lag \| --java]` | (0.17; `--java` Dec 4: through the Link's own `RetroArch.java`) The shop card at the five shop states (`make_shop_states.py`): each ring turned all the way round with L, and after each turn the card is the one at the ring's top (`$19D3`), its name from the ROM's list, an item's carried count, a piece's values from the ROM's record and each hero's change against what they wear (or can't wear it, wears it now), the Neko line only at his shop to buy; every item seen, and to buy the shop's own list from the ROM; a sale's gold shows no FOUND; no card in the field with `$1847` left set, nor in the normal ring. Since 0.18: the card's ring icon is the game's (the pair at the ring's place, and pixel for pixel one of the ring's sprites, grey where the game greys it), and Watts's ring at four states (the weapon, the next level, the orbs, whether he can forge it now against the game's own no-orb mark, the price, who holds it; every weapon owned seen once), then a real forge (the sword for 400 GP: the card after it at the next level, no FOUND). At 640 x 480 and 277 x 468. `--lag`: the Link's reads as RetroArch gives them. OUT under `..\Renders` |
| `python3 tests/make_shop_states.py [OUT] [watts]` | (0.17) The shop states in `~/som-work/states/shop` (`page_live_server.load_state` looks there last): Neko's ring to buy (Candy, the Bandanna at the top) and to sell, from `1_Potos_s3`; Todo Village's to buy (Chocolate, the Chest Guard), from `8_Matango_s1` with `warp.py`. Since 0.18 Watts's six (`watts` alone makes only those): the Dwarven Village's forge (map `0x126`, from `5_Gaias_Navel_s3`) as his ring opens, at the sword (he can forge it), the axe (no orb), with the gold poked short, with the glove poked to level 8; Northtown's (map `0x07E`, from `11_Empire_s3`) at the Claymore. Each checked before it is saved and again loaded |
| `python3 tests/foundcheck.py OUT [--link] [--lag \| --java] [--page DIR] [--only N,...]` | (0.20; `--java` Dec 4: through the Link's own `RetroArch.java`, see `ralink.py`) The FOUND card: (1) the page's first look at an emptied bag, a field state loaded without telling it and a scene 0.2 s later, (2) a load to another place straight into a scene, (3) a load onto the same map straight into a scene after the bag was made smaller (the Dual's mode only: in the Link's it is noted, RetroArch saying nothing of a load), each 5 times: no FOUND; (4) an item and six pieces of equipment put in the bag in a scene: the card names each piece, its kind and icon, what it gives (its record) and who can wear it, and every card is over the dimmed tab (`info().chest`), while a scene with nothing found gives the quiet screen; (5) a find 1.5 s after a load shows; (6) the opening loaded after a first look at an emptied bag (the sizzle rig's clip 04 case): no FOUND; (7) after a first look at zeroed names, gold and sprite colours, another place loaded: whenever the page isn't quiet its gold, names and sprite colours are the new game's, and the quiet hold ends in time (the reel's clip 13: "0 GP" and black sprites after CONTINUE); (8) a load onto the same map with the party more than 8 tiles off, not announced, a scene 0.2 s later: no FOUND. `--page app/assets/link` runs the last build's page through the same cases (0.19's fails 1, 2, 3 and 6; the first 0.20 build's fails 7, and 8 with `--lag`). Pictures (game art) to OUT under `..\Renders` |
| `python3 tests/gamelink.py OUT STATE[:TURNS] ... [--link] [--right]` | (0.18) The game and the page in one picture, to hold the Link window against the game's own (the user: "check in game against link window portion"): each state loaded, the ring turned that many times one at a time, and at each turn the game's frame over the page's lower screen at 640 x 480, with the card's lines printed. OUT under `..\Renders` (game art) |
| `python3 tests/logocheck.py OUT` | (0.17) The quiet screen's logo built from the ROM (`rom.js unpack`, `titleLogo`), in the Dual's mode and the Link's, with no title shown: every pixel against the title screen's own frame (frame 720 from power-on), and none of the title's lit pixels outside it; then the quiet screen with it. OUT under `..\Renders` (game art) |
| `python3 tests/hint_live.py OUT [STATE ...]` | The story hint at OhNoMelon's 34 save points (`tools/re/story_order.py`): the page's step is the one `hints.js` gives for the game's flags; its route has the length `tools/re/hintroute.py` finds; the place name opens the hint's first page and SHOW THE HINT its second; MAP has an arrow wherever there's a route. Then the six opening states (0.6) and two between later saves (0.7), where on the step's own map the arrow's people must be exactly the ones whose event moves the story on now (the elder at flag `10` = 3, not the old man; the library's person at `17` = 6). Pictures at 640 x 480 and 1280 x 720; give OUT as a full path (the driver's working folder is elsewhere) |
| `python3 tests/hintplay.py OUT [--start S] [--last N] [--until HH:MM] [--steptime S] [--page DIR] [--poke F=V,...] [--gold N]` | (Dec 3) A bot that plays the story by the hint alone, as a player reads it: the page's step, the MAP route's doors, the arrow's people and spots; it answers questions (moving the cursor when the first answer loops). Its helps are logged (`notes.txt`): set down on a door it couldn't walk to, fights ended by hand (so no gold), HP kept full, warps where there's no way on foot, on a talk the party put on the person's floor level (+0B; Luka on the seed's dais and Matango's courtyard answer only there), and a jump to the next save past a step stuck longer than `--steptime`. Pictures of each step's hint and a state `stepNN.st` (`--start` takes one). `--page` plays a copy of the page (proposed steps). `..\Secret of Mana - hint playtest 2026-12-03.md`. OUT under `..\Renders` (game art) |
| `python3 tests/menushots.py OUT` | Launcher and pause menu, every page, at 960 x 540, 640 x 480 and 480 x 800; no script errors |
| `python3 tests/menurenders.py OUT` | (Dec 3) Every screen of the launcher and pause menu for editing its words (the user: "give me a render of every screen in launcher portion for text editing"), at the Duo's top screen's shape (the menu's 398 x 224 at 3x): each page at as few scroll places as show every row, the variants (no ROM, not this ROM, no game yet, SCREENS' layouts, REWIND unbound, the playtest codes), the questions, the toasts, SAVE STATES' messages, the crash report (sample lines). `OUT/index.md` lists each picture's words line by line with where each is written (`menu.js`, `Sfc.java`, `MainActivity.java` by line). A Host mock with the app's default settings and buttons. About 15 s. OUT under `..\Renders` (game art) |
| `python3 tests/textfit.py OUT [--only dual\|link\|menu]` | Text that doesn't fit, at the Retroid Pocket Duo's real sizes: the page on the lower screen (640 x 480 CSS at 2x), over the game on the top (832 x 468 at 2.31x) and as its side panel (277 x 468); the Link page on the lower screen; the menu on the top. Records every frame's drawing (each text's ink from the ROM's glyphs, windows, bars, clip areas) and fails text that is off the screen, cut by its clip, more than 1 px into its window's frame, into another window, a bar or other text, or shown only in part. Noted, not failed: ink 1 px into a frame, a name cut with `...`, and text a pop-up covers (`POPUPS`: a character's card, a chest's card, a toast, the crash report, a question). Scenes: eight saves, a poked worst case (the widest names, 999,999 GP, every orb waiting), the eight window styles, every status, the widest monster and boss names on the fight card, a chest's card for every find (since 0.20 every piece of equipment, by name), the shop card for every item in two shops' rings (0.17; once with the widest names) and every weapon in Watts's ring at two forges (0.18), the header at every named map, the hint at all 44 steps, settings, SAVE STATES, the Link's start screen and problems; the menu's every page, its questions, a toast, the crash report. About 15 minutes for all three; pictures of faults hold game art (OUT under `..\Renders`). The menu part loads the page's `rom.js` and `kit.js` from `app/assets/link`, which only a build refreshes: after a change to the page, build first. A run that checks no frames fails (Dec 2) |
| `python3 tests/scenecheck.py [OUT]` | The launcher's scene within a SNES's limits (the user: "Keep the art style within the SNES limits of pixels"): palettes of at most 15 colours, 5 bits a channel; at four sizes and five moments every pixel is a palette colour or one plus a light shaft's fixed colour, with no part of the canvas left undrawn; it moves; no script errors. OUT gets the scene alone at 3x (our own art) |
| `python3 tests/widetwin.py [FRAMES] [STATE ...]` | WIDESCREEN on vs off, both with NO SLOWDOWN, from six states with the same random input: all of WRAM compared every 30 frames, the OAM buffer and the direct page's scratch left out. See `docs/widescreen.md`, "What was checked": **it does not pass in three places** |
| `python3 tests/warp.py MAP ...` | Reaches any map (hex) from the Potos inn state: its exit doors pointed at a door into that map with the driver's `rompoke` (tests only), the party stood on an exit. `warp(drive, map)` for other tests |
| `python3 tests/sides_mockups.py` | The side-art mock-ups in `..\Renders\sides-0.1` (narrow rooms: 4 options; the game select screen: 2), from real frames |
| `python3 tests/torncheck.py [--link] [STATE]` | (0.11) MAP keeps the sword room's blended water layer while the test server answers every other poll with layer 2's camera 16 off (a read in the middle of a frame, as the Duo could make before 0.11), MAP built every 20 ms; then, with every poll off, the layer is left out (the mist rule) and comes back. With 0.10's rule 43 of 145 builds dropped it |
| `python3 tests/freezecheck.py [--link]` | (0.12) Still pictures off MAP: the boy's and the girl's still (`sprite.js still()`) equal the game's own status screen pixel for pixel (opened from the ring at `10_Kakkra_Desert_s1`); on PARTY and SKILL each hero's drawn picture and head stays the same over 12 steps of walking while the live pose changes (with `--link` too); the fight card's kinds each get one picture, and each stays the same at its place on the card while the monsters move. About 2 minutes |
| `python3 tests/playtest.py OUT [--frames N] [--states a,b] [--part I/N] [--lag] [--java] [--drop P] [--seed S] [--ws N]` | (`--ws N`, 0.39: WIDESCREEN at N game pixels a side, 40 for a 3:2 screen; the band edges are then at x N and 256 + N.) (0.13) A long headless play: a bot walks, swings, opens the ring and talks through each test state (all of them, or `--part`), WIDESCREEN on, with the Link page watching twice at the Duo's lower screen (the Link's mode and the Dual's). Every 20 frames: page errors, quiet while free, no fight card with a monster on the screen, no MAP after 3 s; every 60, the wide picture's black band columns and seams. `--lag`: the Link's reads as RetroArch gives them (`page_live_server.py /memlag`); `--java` (Dec 4): the Link's page reads through the Link's own `RetroArch.java` against the stand-in RetroArch (see `ralink.py`), the game at real time (STEP frames take STEP/60 s; `--lag` is ignored), so about 30 s a state at the default 1,800 frames; `--drop P` (Dec 4, with `--java`): the stand-in loses that share of its replies (0.05 = 5%), as a weak link would; `--seed`: another play from the same states. Each state's line and every game minute of `log.jsonl` (Dec 4) carry each page's JS heap and, with `--java`, the Java's resident memory, for a soak (`--states ONE --frames 72000`, 20 minutes; Chromium rounds the heap figure). In `--lag` (about 3x real time) a MAP shot within a second of a door, a load or a talk can show "Reading the map": the Link's wait, not a fault (`..\Secret of Mana - playtest 2026-12-04.md`). OUT under `..\Renders` (game art). Flags need eyes: a pillar or cliff edge at x 72 or 328, and inns' own black, are the game's. At 3,600 frames a state, two halves run in parallel (`--part 0/2`, `1/2`) take about 11 minutes each. Scenes the bot can't reach (the ending, bosses) are reached by pointing the Potos inn's exit at their event (`rompoke`; `..\Secret of Mana - playtest 2026-12-02.md`) |
| `python3 tests/misscheck.py [--quick]` | (0.21) SHOW MISSES against the game's own hit roll: the boy swings at monsters at Lofty Mountain from several starts while watches on the roll's code (`$C0:4FD0` a hit, `$C0:4FE0` a miss) and on the records say which hits missed and on whom. Most misses get an event within 30 frames (at least 75%), none where the hit took HP off, none with `dual_misses off`, none from loading states one after another. Needs the driver built with `DUAL_TRACE` (`build_native.sh host`). The full run takes about 1.5 minutes (Dec 3: 21 of 23 misses shown) |
| `python3 tests/hpcheck.py OUT [--quick]` | (0.43) ENEMY HP's core against the game (the driver's `hpbars`: "=state shift k,kind,hp,max,x,y,flags,off ..."): (1) at every test save with a monster near, each bar a live monster record with its kind and HP, x its feet less the picture's shift, the off it learned the one the OAM shows less its height (+$45), the bar never under the sprite's top; (2) the boy fighting at Lofty Mountain 2,000 frames: x the picture's every frame, the bar moving in 5 still frames where the sprite's top moved in 150, the off learned in 2,143 of 2,144 frames, the sprite never into the bar; (2b) every test save and ten field maps (`warp.py`) walked and swung at 600 frames each: 13 kinds, x always right, the bar never under or into the sprite, the off learned in 99%; (3) the state bits (the field, the ring, the game select screen, a talk); (4) four boss rooms (`warp.py`): Mantis Ant, Tropicallo with its Bramblers, Wall Face with its eyes, Spikey Tiger, flagged as bosses; (5) every boss name (87-127) whole on the box's first line (the widest, Chamber's Eye, 95 of 114 px), the bar 70 px beside 99999; (6) pictures of GameView's drawing in Python at 3x. Dec 10: 132 checks, 0 failed. About 8 minutes. OUT under `..\Renders` (game art) |
| `python3 tests/hppage.py OUT` | (0.43) ENEMY HP on the Link page: with `N.enemyHp` (the mock's `window.__enemyHp`) at Lofty Mountain, on PARTY and MAP at 640 x 480 and 277 x 468: the fight card drawn with LINK PANEL (`drawn().fightAt`), not with ONCE HURT, ALWAYS or OFF, and again back at LINK PANEL; SETTINGS without MONSTER HP CARDS; the tour's IN A FIGHT in each mode's words; the Link (no `enemyHp`): the card and its SETTINGS row as before. About 1 minute. OUT under `..\Renders` |
| `bash tests/hpbars/hpbars.sh` | (0.43) `HpBars.java` on the PC's JVM (`HpBarsTest.java`): the modes, when a bar shows, its place and colour, MISS over it, the bosses' boxes (place, rows, the OSD below them) and their animation (pop, fill, the trail draining, DEFEATED, the fades, the last 3 kept). 46 checks |
| `python3 tests/misspage.py [dual\|link\|ra\|java ...] [--frames N]` | (0.21; `java` Dec 4: through the Link's own `RetroArch.java`, as the Link 60%) MISS on the page, the game in real time (60 frames a second) under two pages at the Duo's lower screen, one on PARTY and one on MAP, the core's misses the truth: the Dual's mode takes them (`N.misses`, at least 90% reach the page), the Link's reads the dodge itself (at least 60%), with `ra` as RetroArch.java answers (a round late, the page's hot blocks every 66 ms, the rest every 300 ms: `page_live_server /memra`, `/hot`); in every mode at most 1 in 20 the core didn't have, MISS drawn only while one shows, on the fight card and on MAP, and in the Link the fight's monsters polled hot |
| `python3 tests/mapsteady.py [--link \| --java] [--page DIR]` | (0.21; `--java` Dec 4) MAP opens at 1/2x, the party at their pictures' own size at 1x and half at 1/2x; with the game running on its own at 60 frames a second, in a town and three fields at both zooms: no person drawn, no monster or chest flashing off and on, and in the Dual a monster with its kind's still drawn as that still, one size all the while |
| `python3 tests/exitpage.py [OUT] [--link \| --java]` | (0.24; `--java` Dec 4) MAP's place names only on a tap, by real taps at 640 x 480 and 277 x 468 at nine states (three have ways to other places: Potos's opening, the Upper Land, the Empire's inn): no name at 1/4x, 1/2x or 1x until a band is tapped; each band's tap box at least 16 px; a tap shows its name inside the screen, the zoom kept; again, or on the name, hides it; another band shows only its own; at 1/4x and 1x too; a tap off the bands changes the zoom; a drag from a band moves the map and opens nothing; another map drops the name. OUT under `..\Renders` (game art). The Empire's inn counts only through `maps.js`'s "Manadal" (QC 0.8's finding 14, open): with it spelled Mandala its door is in the same place. Since Dec 5 (Link 0.28's page) each state waits for the door hold, the quiet screen and "Reading the map" to end, until MAP is drawn again (`drawn().mapAt`): a state loaded onto another map with the game held holds the last picture up to 1.5 s, and `__som.exits()` gives the name as last drawn (`--java` failed 3 without it) |
| `python3 tests/ralink.py OUT [--quick]` | (Dec 4) **The Link end to end, its own Java:** the Link page, the Link app's `RetroArch.java` (compiled from `..\som-link\linkapp` and run unchanged by `tests/java/RaBridge.java`, which takes the page's calls as the app's bridge does) and, over UDP, a stand-in RetroArch (`page_live_server.FakeRetroArch`) answering from the driver's game at real time, in the Duo's RetroArch 1.22.2's replies (VERSION, GET_STATUS with the CRC, READ_CORE_RAM; READ_CORE_MEMORY refused as Snes9x does). (1) linking, the page in the field with the game's map; (2) eight saves played by a bot 20 s each: the page's gold, map and party HP always one the game had in the last 0.6 s, never quiet while free, the fight card with monsters on the screen; (3) a change to the gold within 1 s and to the leader's HP within 0.6 s, 20 times each; (4) the fight's records polled hot; (5) FAST_FORWARD reaches RetroArch; (6) RetroArch silent (the page waits within 3 s, back within 3 s), another game's CRC, no content; (7) READ_CORE_RAM refused: the Java switches to READ_CORE_MEMORY and back; (8) 5% of replies lost. Dec 4: 0 failed (774 play checks, 0 off; gold in 0.19-0.40 s, HP in 0.12-0.36 s; 231 blocks a second with 10 hot). About 4 minutes (`--quick` 3 saves, 10 s each). Needs `javac` in WSL. OUT under `..\Renders` |
| `python3 tests/markcheck.py OUT [--link] [--page DIR]` | (0.28) MAP's marks that weren't there, both seen on the Duo on 0.27: (1) the chest at Lofty Mountain (`~/som-work/states/qol/chest_lofty.st`) marked while it's there and not once opened and gone (its freed slot keeps `$EA` and its place), over 2.5 s of polls; (2) in the pit under Potos (`op_pit_10-6`, map 0x104) no way marked at the boss's record (its fall moves the party); (3) from the ROM, every record way has its object, monsters' records give ways (41) and people's too (22). `--page app/assets/link` runs the last build's page (0.27's fails 1 and 2). OUT under `..\Renders` |
| `python3 tests/mapwidths.py ["Map names.csv"]` | (Dec 4) The project's map name list (`..\som-link\tools\mapnames.py`) measured in the game's font as the page's header draws it, and its "header shows", "width" and "one line" columns filled in: one line where "Place: part" fits in 189 px beside "9,999 GP" on the Duo's lower screen (the page 299 wide), else two of 256. Prints the two-line names and any line cut even on its own. Takes the place of `textfit.py`'s header scenes for a names-only change |
| `python3 tests/aicheck.py` | (0.21) The AI grid from the page against the game: (1) the girl's ACT. screen driven by its own buttons (X, Up to the ring, ACT., the cursor, B, START) and, from the same state, `aiset 1 cell`, for four cells: the settings and all three heroes' stats (+`$184`-`$18C`) byte for byte the same; (2) 51 taps over every cell for the girl, the sprite and the leader: the settings, the stats changed by the ROM's table (none for the leader), the stub run once each (a read watch on `$C8:FF40`), the ROM back; (3) a talk holds a tap, a state load drops it, with the ring open it is made once the ring closes; (4) at Lofty Mountain, the bot fighting: her AI script reads her quarter, each time the tapped one, and she plays on. Needs the `DUAL_TRACE` driver. About 45 s |
| `python3 tests/aipage.py OUT` | (0.21) The Dual's grid card by real taps at 640 x 480 and 277 x 468: the column's tap opens it (cells 21-28 px), no weapons or how-to, a cell's tap calls `N.aiSet` once and is gold at once, the driver's memory has it 3 frames on, the card shows it from memory after the page reads it again, a tap off the grid closes it and sets nothing; the Link's card unchanged (no `N.aiSet`). OUT under `..\Renders` (game art) |
| `python3 tests/thorfit.py OUT [--page DIR] [--only dual\|link]` | (0.40; the user: "So on Ayn Thor bottom screen, the magic levels in SKILL tab don't show and you can't scroll down. Same with stats pop-up") SKILL and the stats card at the AYN Thor's lower screen (826 x 720: a 257 x 224 page), the Duo's (640 x 480) and the side panel (277 x 468), in both modes, at four saves (the Upper Land's header two lines at 257), each again with the door warning up (the girl poked to a snowman). Since 0.41 SKILL as Link 0.30 draws it (`..\som-link\CLAUDE.md`, SKILL's "Bars and tabs"): WEAPON and MAGIC tabs over one window on every screen (a 490-wide page too); no scroll but under the door warning; each window in the content, the faces as wide as on the Duo's, its first row 3 px or more under its faces, the 8 rows, each hero's level and % the record's (+`$1C0`/`$1D0`, +`$1C4`/`$1D8`), each bar that % full (full at 8), 10 long or more and inside, the % beside; real taps on each tab show its list, a tap on the window changes nothing; where it scrolls, a real drag to the window's foot, the scroll's tap box inside the view, PARTY's tab answering while scrolled, SKILL again at its top, the wheel; the stats card in two columns on all three, all ten stats and the experience, inside the view or scrolling to its foot; a tap closes it; no page errors or drawing errors. About 5 minutes. OUT under `..\Renders` (game art) |
| `python3 tests/statspage.py OUT [--page DIR]` | (0.29) PARTY's stats card and the AI grid's own tap, by real taps in the Dual's mode and the Link's, at 640 x 480, 277 x 468 and (since 0.40) 826 x 720, at four saves (Lofty Mountain's fight makes the columns compact): a tap on the column away from its grid opens the stats card and no AI card; its numbers are the record's as the game's STAT. screen reads it (`..\som-link\RAM-MAP.md`, "The status screen"), the next level's need from the ROM's table, every label and number drawn, the card inside the screen, two columns and the experience on the Duo's lower screen; a tap on the card closes it; the grid's tap box at least 20 x 20 and inside the column; a tap in its corner and one on the grid open the AI card (the Dual's grid, the Link's words) and no stats card; no page errors. About 3 minutes. OUT under `..\Renders` (game art) |
| `python3 tests/targets.py OUT [--page DIR] [--only dual\|link]` | (0.30) Every tap box the page draws (`__som.hits()`, each with its label), in both apps' modes at 640 x 480 and 277 x 468, at three saves, on PARTY, GEAR, SKILL, MAP at three zooms (LIVES HERE open, a way's name open), the stats and AI cards, the hint's two pages, SETTINGS, SAVE STATES where the bridge has it, the Link's start screen and its tour: for each box the largest square a finger reaches (later boxes win), in page px and dp. Fails under 44 dp on the lower screen (2.14 dp a page px), under 22 page px on the side panel (1.08 dp a page px: every 24-px button is 26 dp), or a box with no reachable part unless an open card covers it; notes under 48 dp. `OUT/targets.txt` has the table. About 3 minutes. OUT under `..\Renders` (game art) |
| `python3 tests/tourcheck.py OUT` | (0.30) The app tours, the launcher's (`menu.js`) and the Link's start screen's (the page's `app.js`), with mocks (no game), the menu loading the page's kit from `..\som-link\page`: at the Duo's top screen, 4:3, portrait, the Konkr's and 256 x 224 for the menu, the Duo's lower screen, its side panel and 256 x 224 for the Link; with no ROM, the wrong one and the right one (the launcher also with CONTINUE). It comes up by itself the first time and not after DONE (a reload); every step's card inside the screen and clear of the gold frame, the frame on the screen, each line inside the card; with no ROM a step says the app needs it; real taps through NEXT to DONE, BACK, SKIP; a tap on the framed row or button reaches nothing; the menu's pad (A and right NEXT, B BACK or SKIP, left on the first nothing), the cursor on the row a step is about, APP TOUR in SYSTEM (not in the pause menu's); the Link's TOUR; buttons at least 48 x 24; every word in the font's letters; no page errors. `OUT/words.txt` has every step's words. About 1 minute. OUT under `..\Renders` (the game's letters). Since 0.31 IN PLAY and THE LINK SCREEN may frame nothing (`NOFRAME`) |
| `python3 tests/saveimport.py` | (0.31) IMPORT SAVE off the device: `SaveImport.java` compiled with `javac` and run as it is, against the player's 40 battery saves (all taken, each with the games the game's own rule finds: 91) and made-up files: since 0.38 Snes9x's (0x60 where the game never wrote, a game in file 1, in file 3, none), a broken first copy (the second taken), both sums wrong, RetroArch's RZIP (one chunk, many, raw deflate; zstd and a cut one refused), padding of 0x00, 0xFF, 0x60 or noise taken by the first 8 KB; wrong files (the ROM, 8 KB of 0x00 and of 0xFF, noise, 4 KB, a 512-byte header). Then (0.38) the game's own verdict: the Snes9x files, the broken copies and every file in `~/som-work/import` (a tester's RetroArch Snes9x `.srm`, Dec 6, which 0.37 refuses; kept off the project) booted to the file select, where `$7E:A215` must give the import's games, and the Snes9x file's game 1 played into the field; then the core as `stateLoad` uses it on the driver: the imported save loaded with the game, a state from before (its own battery RAM back), `srmload` again: the imported file byte for byte, the game on in its room 300 frames, and the next write that file. The picker, the prefs and the files' moves are Android's: a device must show them. Under a minute |
| `python3 tests/runtour.py OUT [--only dual\|link]` | (0.31) The game screen's tour (`..\som-link\CLAUDE.md`, "The game screen's tour"), on the driver through `page_live_server.py` with `Server(tour=True)`, both modes, at the Duo's lower screen, the side panel and 256 x 224, at three saves (Upper Land first, with monsters near: no tour while the fight card is up). It comes up by itself on the calm field; every step's tab shown, card inside the screen and clear of the frame by 3, the frame on the screen, lines inside the card, the font's letters, buttons at least 48 x 24, a step that frames something does (the tab instead is noted), an ITEMS step exactly where GEAR draws the bag (none at 256 x 224: noted); where a fight kept it back, the walk by hand is forgotten (`runTourReset`) so the next save can show it coming up by itself; a real tap on the framed part reaches nothing; NEXT to DONE, BACK; DONE marks it seen and puts the tab back; no tour once seen; TOUR in SETTINGS from step 1; SKIP; Escape; the fight card's fills see-through. Pictures of each step and of the fight card on MAP and PARTY. `OUT/words.txt`. About 2 minutes a mode. OUT under `..\Renders` |
| `python3 tests/aicompare.py OUT` | (Dec 3) Renders only: the AI screens side by side, the Dual against the Link, at the same moment (the Pure Land save) at 640 x 480: PARTY, then each hero's card; `OUT/ai dual vs link.png` with a note on each. The user: "Make a render of the ai screen difference between DUAl and Link". OUT under `..\Renders` (game art) |
| `python3 tests/rewindcheck.py [--quick]` | (0.23) REWIND as the app runs it, at three states (a fight, the Pure Land, Potos), a bot playing 300 frames: the same memory every frame with REWIND on and off; each step back's memory and picture the original's one frame later wherever that frame had no buttons; back to such a frame, the rest of the play again the original's every frame, and stepping back through it again still matching (the history skips the frame a step drew); back past the first state it stops there with every frame since the load held; a load clears it, off frees it; 600 steps in a fight make no MISS; a step drops an AI tap waiting and puts the hook's ROM back; a 4 MB budget holds; and the cost (a state's bytes, the time to take one, the bytes a frame keeps, the play's time on against off). About 3 minutes |
| `python3 tests/qolcheck.py OUT [opts] [swing] [ring] [chest] [mkchest]` | (Dec 3; the user: "11, 15, 16 and 20 work on feasibility", then built in 0.25 as QUALITY OF LIFE) Game changes made by the core's options as the app sets them (`dual_qol_*`, `native/somqol.inc`; at feasibility, `rompoke`), the original bytes checked first, and played from the same state with the same presses with and without: **opts** (0.25), off by default, nothing changed at the title, all four made in the field, nothing changed with the ring open until it closes, off puts the game's bytes back, a state load keeps them; **swing** (11), the leader at a monster set beside it with the gauge set full or short at five saves, the second damage halving taken out (`$C0:5383`): every roll the same, an early hit twice the damage, a full gauge's the same; with the accuracy's halving skipped too (`$C0:50A0`), early swings that all missed at Lofty Mountain land; **ring** (15), the turn and radius steps doubled: each step in a slot of the same length, the picture and memory the same at its end, each animation sooner; **chest** (16), the lock-breaking scripts ended (from the side and from above): the same find, 2.3 s sooner; **mkchest** makes the chest's state (`~/som-work/states/qol`). Needs the `DUAL_TRACE` driver. About 1.5 minutes. `..\Secret of Mana - what a companion can fix.md`, "Feasibility checks"; `..\som-link\RAM-MAP.md`, "Changes tested for feasibility, not built". OUT under `..\Renders` (game art) |
| `python3 tests/sidescheck.py [--ws N] [MAP ...]` | The sides as built (0.2): in nine narrow places every side pixel is the edge carried on, also half way through a fade; WRAM and VRAM the same with the fill on and off; the game select screen's sides equal its backdrop decoded in Python; with `dual_edge`/`dual_leaves off` they're black. Since 0.15 the Lime Slime's room (a mode 7 room in `OWN_ROOMS`) is checked as drawn by the core (flag 8, nothing blacked or carried on), and Wall Face's room is the ninth narrow place. Since 0.39 `--ws N` runs it at N game pixels a side (default 72): a room as wide as the picture or wider isn't narrow there (at 40, the Matango shop, Tasnica's room and Wall Face's), and must show nothing past the map. Run widths one after another: they share `/tmp` names |
| `python3 tests/cast/castmatrix.py OUT [--rings off,on] [--sizes 640,277] [--only a,b] [--host core\|py]` | (Dec 4, TAP TO CAST; built into the Dual in 0.35) The page's cast cards against the game, on the sizzle rig (`tests/cast/castclip.py`: the game in the core, the page from `..\som-link\page` in the Dual's mode, real clicks on its tap boxes). Since 0.35 (`--host core`, the default) `N.castSpell` / `N.castState` are the core's own (the driver's `cast` and `caststate`), each tap's answer checked against the stand-in's refusals (a final check: no mismatch); `--host py` is the stand-in from before, which refuses as a real host should (the pause menu, a cast being made, the ring open, a scene, the caster down) and otherwise presses the game's ring a frame at a time, each press checked. 22 cases (23 since 0.36): casts at full MP, at exactly the cost, with the MP taken away after the tap, with one, two and seven spirits, Shade or Lumina alone (poked), Revivifier on a fallen hero, one monster and all, the whole party, a second tap while casting, a tap with the ring open; the page with no spirits (saves and poked), the girl away, 1 and 0 MP, MP or spirits taken away with a card open, the caster down, Revivifier with no one down; since 0.36 (`foes_gone`) the monsters gone after the target card showed them (their slots freed as the game frees a dead one's): none left on it, open or opened again, and a tap sends nothing (the 0.35 page fails it, as on the Duo). Each with FAST RING MENU off and on, at 640 x 480 and 277 x 468. Dec 4: 620 checks, 0 failed, about 3.5 minutes (the stand-in); 0.35, the core: 621 checks, 0 failed, 3 minutes (`..\Renders\cast-ui\matrix-core`). Also in `tests/cast`: `castclip.py heal\|attack` (the clips in `..\Renders\cast-ui`), `greycheck.py OUT` (the greyed spirits), `dryadcard.py`, `castui.py OUT STATE` (step pictures with tap markers). OUT under `..\Renders` (game art) |
| `python3 tests/cast/castcore.py` | (0.35) TAP TO CAST on the driver alone, as the app runs (REWIND on too): a cast made while the player holds Right and B (the boy doesn't move); the core's refusals (a cast being made, the ring open, `$D9` bit 7, the caster down, numbers out of range); the girl leading (SELECT), her ring opened with Y; the girl outside the game's box, brought over by ALLIES KEEP UP with the X held back two frames and still reaching the game; a state load and a rewind of 90 steps mid-cast (given up, no press after, no MP spent); giving up on a spirit not on the game's ring and on a target not in its list (the ring closed with Y, no MP spent). 47 checks, about 10 s. Nothing drawn |

Driver test commands added on Nov 30: `rompoke off v ...` (the ROM in memory) and `opt dual_frame off` (the core's picture unmasked). Dec 3 (0.23): `rw N` (N rewind steps as the app makes them: "=last back") and `rwinfo`; REWIND is off in the driver until `opt dual_rewind on` (the app turns it on from its setting). `watchlog` now takes the rest of the line as its path, as the other file commands do: a split path once overwrote a file in another project. Dec 3 (0.27): `view` (the last frame's drawn cameras less memory's per layer, the map they were kept for, each layer's ring against memory and whether the bands used the held copy; `som_wide_view`) and `linebg Y` (line Y's BG1 and BG2 scrolls as drawn; `som_line_bg`). Dec 4 (0.35): `cast k flag place rec` (TAP TO CAST: hero k, the spirit's flag, the spell's place, a record or -1 for All; "=1" taken) and `caststate` ("=state step frames casts why": 0 none, 1 being made, 2 made, 3 given up; the step is `somfix.inc`'s `CS_*`). Dec 10 (0.43): `hpbars` (ENEMY HP as `Native.hpBars` gives it: "=state shift k,kind,hp,max,x,y,flags,off ...", state bit 0 in the player's hands and bit 1 the ring open, flags bit 0 a boss and bit 1 placed).

`page_live_server.Server(java=True)` (Dec 4) is the Link's mode with the page's `Native.read`, `status`, `setHot`, `setCold`, `setPace` and `send` going through the Link's own `RetroArch.java` (`JavaLink`: compiled into a temp folder, run with `tests/java/RaBridge.java`) to a stand-in RetroArch on a free UDP port (`FakeRetroArch`: `status`, `mute`, `refuse` ('mem' by default, as Snes9x), `drop` (a share of replies lost), and counts of what it got). `ralink.py` and `playtest.py --java` use it.

- Pictures hold game art. They go only in `..\Renders\...`, never in chat or on a published page.
- The tests need Playwright's Chromium in WSL for the page and the menus.

## Architecture notes worth knowing before editing
- **The page is the Link's.**
  - `app.js` checks `window.Native.dual()`. In the Dual it skips the start screen and its settings rows, takes MAP's tiles from `Native.vram` (the Link decodes them from the ROM since its 0.7), and shows SAVE STATES under the gear.
  - `LinkBridge` answers the Link's calls: `read` (WRAM directly, in `RetroArch.read()`'s reply format), `vram` (base64), `status` (PLAYING, PAUSED or ""), `send('FAST_FORWARD')`, `rom`, `romInfo`, `pickRom`, and the slot calls. `setPace`, `setHot` and `setCold` do nothing.
  - `loads` (0.20): how many states have been loaded (CONTINUE's auto state, a slot, a quick load: every core load goes through `MainActivity.stateLoad`). The page takes FOUND's bag in play again after each, so a scene straight after a load doesn't list the whole bag. The Link has no such call: RetroArch says nothing of a load.
  - `misses` (0.21): the core's misses ("seq,k,kind,frames ago;..."), for MISS on the fight card and MAP. `aiSet(k, cell)` (0.21): a tap on the grid card, handed to the core (`som_ai_set`), which makes it at the next safe frame end; false before a game or on a ROM without the bytes it needs. The Link has neither.
  - `castSpell(k, flag, place, rec)` and `castState()` (0.35, TAP TO CAST): a tap on a spell's target, handed to the core (`som_cast_start`), which presses the game's ring from the next frame; false with the pause menu up or what the core refuses. `castState` is "busy", "made" or "failed" for the last cast taken ("" before any). The page shows CAST only where `N.castSpell` is, so only in the Dual.
- **Widescreen** is described in `docs/widescreen.md`. In short:
  - bsnes-hd at 1x with `wsMode all`; BG1 and BG2 wide, BG3 (HUD, windows) 4:3; sprites allowed in the bands, no sprite limit.
  - The game streams only its own 256 px, so `somwide.inc bandsIn` puts the bands' tiles into VRAM from the game's own maps in WRAM just before each batch of lines is drawn. `bandsOut` takes them out after, so the game and save states never see them.
  - **Near a map's edge** the picture is moved for the drawing (`dual_shift`).
  - **Where there's nothing to show** (0.2, the user's pick from `..\Renders\sides-0.1`):
    - **Past a narrow room's edge** (a map narrower than 400 px, never looping): `bandsIn` puts the map's edge column of metatiles there (`edgeOn`), so the PPU draws it with the room.
    - **On the game select screen** (mode 5, BG1 map `$4800`): `leavesDraw` draws BG1 into the sides from VRAM with the PPU's own light table (`dualLight`, added to the patch).
    - **Anything else off the field** (title, logo, a load's dark frames) is black.
    - **The opening's mode 7 flight (0.11):** `skyIn` fills the sky's columns the game hasn't written yet from half its map away, for the drawing only (they were black boxes).
    - **Test switches:** `dual_edge`, `dual_leaves`, `dual_sky`.
  - **Looping maps (0.11):** marked only after 4 frames running past the seam, and only at the width seen (`loopsAt`); one frame of a load had marked the opening's horizon as looping, leaving its left band empty.
  - **The sprite culls** (`CULL[]`) are rewritten between frames, and only on this ROM's bytes.
- **Hires text (`dual_hx`).** The game's dialogue, menus and HUD numbers are hires (mode 5 lines). bsnes-hd's HD renderer at 1x draws them at half detail ("T" became "'"). With `dual_hx` on (always, in the app) the core draws every output row at double width:
  - 800 x 224 in widescreen, 512 x 224 without.
  - Each pixel is doubled on non-hires lines; the two halves are kept on hires lines.
  - `video()` and `GameView` treat a picture of 512 or more as doubled (`curHx`).
- **ALLIES KEEP UP** (`somfix.inc`):
  - The ROM in memory gets `EA EA` at `$C0:D9E5` and `$C0:DA6B`, where the original has `64 1E` / `64 1F`: the two STZs that cancel the leader's step. This happens while the option is on and no person plays player 2's character (`$00DA`).
  - `alliesFrame` runs before every frame. It warps only when:
    - the game is in the player's hands: not `$D9` bit 7, a leader, map not 0, `$0105` not `0x4B` (Flammie), and not leader+`$0E` bit 7 (the cannon);
    - and the ally is in the party, not away, not down, and not played by a person (+`$2C`).
  - It copies X, Y and Z (+`$02`-`$05`, +`$0B`) from the leader.
  - When the warp comes from a menu press (Y, X or Select), that press is held back two frames.
  - `som_ally_warps()` counts the warps; the driver's `allies` command prints the count and the tether state.
- **More controllers:** the first controller used is player 1 (the menus and every hotkey). Each other controller becomes players 2 and 3, game buttons only.
  - On the first press from a second pad, `Native.setPads` switches port 2 to a multitap (`som_set_multitap`), and the game sees players 2 and 3 there. A player joins with START, as in the game.
  - A fourth pad plays as player 1.
- **REWIND and the combos (0.23):**
  - **The states:** bsnes's `serialize(false)`, as its own rewind and run-ahead use: no `runToSave` (which runs the
    emulation on to a sync point, so a state a frame would change the game), the CPU's, SMP's and PPU's thread stacks
    copied as they stand (libco's aarch64 and amd64 are `co_serializable`), good only in this process. `retro_serialize`
    (save slots) stays synchronized. `retro_unserialize` loads either.
  - **The history:** the newest state whole, then for each older one the XOR against the next with runs of 8 alike as
    lengths (`rwEncode`, `rwApply`), in a deque, the oldest dropped past `dual_rewind_mb` (32). `dual_rewind_every` 3
    while fast (the loop sets it), else 1.
  - **A step** (`som_rewind_step`): the state before loaded, then `wideAfterLoad`, `missReset`, `aiLoad` (as a load),
    and the frame that draws it runs with no buttons, without ALLIES KEEP UP's warp, and takes no state. So a step shows
    the moment one frame after the state it loaded, and the history skips the frame a step drew when play goes on.
  - **Cleared** by a load (`som_state_load`), a reset, a game loaded or unloaded, the option off (freed). Turning it off
    frees memory, so the app sets `dual_rewind` on the emulation thread (`applyCoreOptions`).
  - **The page:** `stateLoads` goes up as a rewind starts and as it ends (each a jump for the page: FOUND's bag taken
    again); not every step, which would hold the page quiet throughout.
  - **The combos (`dispatchKeyEvent`, before the menu's keys):** a key's up that began a combo ends it wherever focus is;
    the COMBO KEY's own job (a special: MENU, PANEL, SAVE, LOAD) is done on its release with no combo made, and one that
    is a game button goes to the game as ever; a combo's key does only its combo until let go; players 2 and 3 have none;
    `onPause` lets go of everything. `Binds` keeps `hotkey` and `combo` (keycode to `Sfc.C_*`), saved with the map under
    "hotkey" and "combo" (a 0.22 save has neither: the defaults).
- **NO SLOWDOWN** is bsnes's CPU overclock at 200% (`dual_oc`), on by default.
  - **Since 0.3, in the field only:** `ocSync` sets it once a frame from the game's state, and bsnes reads it once a frame.
  - **Why:** at 200% the attract loop after the title breaks. The game's code there leans on the SNES's real speed. Seen on the Retroid Pocket Duo, then reproduced on the PC with the overclock alone.
  - **Testing:** a test that compares with and without NO SLOWDOWN must pass through the title. The overclock's effect on the field (fights, events) hasn't been compared with 100% yet.
- **Line threads:** as Soul Blazer Dual 0.3.
  - The fast PPU's line batch goes to `dual_parallel`: up to 3 workers (`dual_threads`, "auto" = the fast cores less one) plus the emulation thread.
  - The workers keep to the cores above the slowest cluster.
  - `dual_bands` runs before and after each batch, on the emulation thread.
- **The watch hooks** (`DUAL_TRACE`, host builds only):
  - `drive.c`'s `watch r|w ADDR` and `watchlog` print every read or write of an address, with the CPU's PC.
  - With `tools/re/dis65.py` this is how the map engine, the culls and the tether were found.
  - Android builds are made without `DUAL_TRACE` (the Makefile adds it to host builds only), so the hooks aren't in the APK.
- **Battery save:**
  - The app's own file is `files/som.srm`. It is loaded after the game and written as `.tmp` + rename, only when it changed: every 600 frames, on pause and on quit.
  - bsnes-hd's own copy goes to `files/core/` and is cleared at every load.
  - **IMPORT SAVE (0.31; the user: "Let's have an import save function in options where you can add an srm or sav file
    from retroarch"):** SETTINGS > SYSTEM, on the launcher only (a running game holds the battery RAM and would write it
    over the file; in a game the page's note says to quit to the title first). Android's picker (`pickSave`, `PICK_SAVE`),
    then `SaveImport.why`. The game's four files are at 0x000-0xC00, with a second copy of all four at 0x1000. **Since
    0.38 a file counts as the game counts it** (`$C7:5C04`, `$5C3B`, `$5CDC`, and the game's own verdict at the file
    select, `$7E:A215`, two bits a file, agrees in every test): either copy with 0xC5 first, 0x3A at +0x2BB, and at +1-2
    the 16-bit sum of the 0x2B8 bytes from +3. A longer file is taken by its first 8 KB. RetroArch's SAVERAM COMPRESSION
    (RZIP version 1, zlib chunks) is opened; version 2 (zstd) gets TURN OFF SAVERAM COMPRESSION. **0.31-0.37 refused
    RetroArch's Snes9x saves:** they asked every 1 KB block to start 0xC5, 0xFF or 0x00, but Snes9x fills battery RAM with
    0x60 (`SNESGameFixes.SRAMInitialValue`) and the game writes only the files it saves, and never formats the rest (a
    tester's `.srm`, Dec 6: file 1, then 0x60; the 40 saves in `~/som-work/saves` all had 0xFF there). Words for a wrong
    file: NOT A SECRET OF MANA SAVE, NO SAVED GAMES IN THAT FILE (all one byte, or every block starting 0xC5, 0xFF, 0x00 or
    0x60), TURN OFF SAVERAM COMPRESSION, COULD NOT READ THAT FILE. Where the app's own save has a game in it the menu asks REPLACE YOUR
    SAVED GAMES? with THE FILE HAS n SAVED GAMES under it (`saveAsk`; `ask` takes a grey sub line and a NO action now).
    `importSave` writes the new file whole (`.tmp`, synced, renamed), keeping the old one as `files/som-before-import.srm`
    only where it had a game (one kept; there's no way back to it in the app yet), and sets pref `sramImportAt`.
    **States from before an import:** a bsnes state holds the battery RAM as it was, so CONTINUE (or a slot) from before
    would bring the old saves back and the next write would put them over the import. `stateLoad` loads the battery save
    from the file again after any state older than `sramImportAt`, writing it first if the game changed it. The launcher's
    tour has an IMPORT SAVE step on SETTINGS' row. Tests: `tests/saveimport.py`.
- **Save states:** as Soul Blazer Dual 0.11 (`DUAL PLAYBOOK\12-save-states.md`).
  - `states/slotN.st` and `slotN.png`, plus `auto.st` and `quick.st`.
  - A slot's picture is the frame at half width when it's hires-doubled, so a picture is game pixels.
  - The menu's `statesPage` and the page's `drawStates` must keep the same rules.
- **One core a process:** `Native.init` runs once, and every core call that runs the game is made on the emulation thread.
  The page's reads (`LinkBridge.read`, `io`, `vram`) come on the WebView's thread and, since 0.11, take `CORE`, which the
  emulation thread holds only while it runs frames: so they see memory as a whole frame left it. Before, a read in the
  middle of a frame could catch the game between its two layers' cameras, and MAP dropped the sword room's water.
- **Fonts:**
  - **The page and the menus:** the game's 8x12 dialogue font (ROM `0x12DC00`, 12 bytes a glyph, code - 0x80).
  - **The touch pad's labels:** the same font, in `RomGfx`.
  - The page's code table (`rom.js`) maps letters, digits and `. , / ' : - % ! & ?`. There's no `+`, and the font's `( )` aren't mapped. Keep the words to those.

## Standing rules
- Bump `VERSION` on every delivered build. Deliver `Secret of Mana Dual X.Y.apk` and `Secret of Mana Dual X.Y source.zip` to the project folder.
- Images with game art never go in chat or on a published page; renders go in `..\Renders`.
- Don't use tcrf.net or Data Crystal.
- No commits or pushes without the user's go-ahead (not a git repo).
- **The Link's page:**
  - Edit it in `..\som-link\page`. Say so when a change belongs to both apps, and bump the Link's `VERSION`.
  - Test it as the Dual runs it (`page_live.py`) and as the Link does (`--link`).
- **Test as the app runs:** NO SLOWDOWN on, WIDESCREEN on, ALLIES KEEP UP on (`widetwin.py` turns it off on purpose: it changes the game).
- **The sides' art:** what fills them when there's nothing to show is the user's pick from renders (the playbook's rule). Show renders first.
- **The quiet screen:** during scenes and dialogue the Link screen shows only the game's logo dimmed and FF (the family's rule; the logo from the ROM since 0.17). A shop's card shows over it. Since 0.20 a chest's FOUND card in the field shows over the tab the player was on, dimmed, with no logo (the user: "Let's not ahve it completely dim for chest. Just dim the active screen but don't put the logo there for chest"; `..\som-link\CLAUDE.md`, "The chest card").

## Device status
- **0.43 (2026-12-11): installed on the Konkr at 00:06, not started there yet** (`adb install -r`, the user: "Install
  on konkr"; over 0.39, data kept; versionCode 43, INTERNET granted, the installed APK's SHA-256 the build's). Before:
  the Konkr awake with Order of Ecclesia Dual in front (another project's; left as it was), no input for a minute, the
  SoM Dual not running; its 4 state files (`auto`, `quick`) backed up to `..\Device backups\Konkr states 2026-12-11
  0006` and byte for byte the same after. The Duo has 0.41. Not on GitHub. ENEMY HP (the features table): floating bars over the monsters, once hurt by default, and a
  box a boss at the top right as Portrait of Ruin Dual's, the Link screen's fight card only with LINK PANEL (the page,
  Link 0.31 with it); SHOW MISSES placed by the picture's shift at a map's edge. The user: "Yes, build A. For bosses, we
  can have the bar on top right. Achievement covering isn't an issue as an achievement would only pop once boss is
  defeated. If floating HP bars are enabled, have the LINK screen hp bars hidden for enemies so should be : Once hurt
  (Default), Always, Link Panel, and Off. bar on top would ahve name , health bar and HP value, kind of how PoR does
  it". Native (`somfix.inc` `hpFrame`, `som_hp_bars`, `som_sprite_shift`; `somcore.cpp`, `somjni.c`, `drive.c`'s
  `hpbars`), Java (`HpBars` new, `GameView`, `RomGfx`, `FrameQueue`, `Native`, `MainActivity`), the menu (GAMEPLAY's
  ENEMY HP and its notes), the page. 1,044,209 bytes, SHA-256 `96328e5e...` (versionCode 43, Link page 0.31), with its
  source zip. Checked on the PC (`..\Renders\hpbars-0.43`, `..\Renders\checks-0.43`, local, game art):
  `tests/hpcheck.py` (new, 132 checks: every test save and ten warped field maps against the OAM, 13 kinds; four boss
  rooms; the names), `tests/hppage.py` (new), `tests/hpbars/hpbars.sh` (new, 46), the Java compiled against
  android.jar, `page_live.py` both modes, `runtour.py`, `misspage.py` (dual, link), `misscheck.py --quick`, `smoke.py`,
  `menushots.py`, `targets.py`: all pass; symcheck (45 natives); the ROM check; the APK's page byte for byte the
  page's, `menu.js` its source. `textfit.py` not run (the user's standing word).
  - **Not tested anywhere:** `GameView`'s drawing itself (Android's Canvas; the tests draw the same layout in Python
    and run `HpBars` on the JVM).
  - **A device must show:** the bars over monsters in a real fight on the top screen (ONCE HURT, then ALWAYS), steady
    while they hop; a boss's box (Mantis Ant: the pit under Potos) filling, draining, DEFEATED, fading; ENEMY HP's four
    modes from the pause menu with the Link screen's card following; MISS beside the right monster in the Upper Land
    near the map's edge; the speed (a little more work a frame).
- **0.42 (2026-12-10): built, not on a device** (the user: "Yes build 0.42 and then check the flagged fights"; not
  installed without their word; the Duo has 0.41, the Konkr 0.39). **On GitHub as release v0.42 (Dec 10, Latest,
  with Link 0.30 again;** the user: "Github push the newest DUAL"; commit `0cb7c4d`, made from this folder's source
  zips by `make_public_tree.sh 0.42 0.30`; the four files downloaded back, hashes matching). WIDESCREEN's four faults from the boss audit
  (`docs/widescreen.md`, "The boss audit"), all in `native/somwide.inc`:
  1. the boss-part drawer's ninth x bit (`CULL_BYTES`: ASL to LSR at `$C2:2118` and `$C2:217B` with the culls; the
     tester's "clipping weird", 12 rooms);
  2. layer 2 wrapping at its own map's width unless narrow (the desert's cloud shadows; the Haunted Forest's mist);
  3. Vampire's room looping from its first frame (`LOOPS_KNOWN`);
  4. no band tiles for a layer whose ring disagrees with its map in more than half its tiles (the first Dark Lich).

  The Java, the menu and the Link page (0.30) are unchanged but for the version. 1,036,017 bytes, SHA-256
  `7334e9f1...` (versionCode 42), with its source zip. Checked on the PC: the smoke test (the drawer's bytes in and
  back out), `sidescheck.py --ws 72/40/48`, symcheck (43 natives) and the ROM check. A scan of all 68 test states
  showed where rules 2 and 4 act (2: only the Haunted Forest, its middle the same as 4:3's; 4: nowhere). The flagged
  boss rooms were run again at 72 and 40 a side: all four faults gone (finding 1 from 2,411 samples at 72 and 1,748
  at 40 to none), everything else as 0.41's (`docs/widescreen.md`, "The recheck on 0.42"). `torncheck.py` in both
  modes and `playtest.py` over all 68 states pass; the playtest on a 0.41 driver (`SOM_DRIVE`) matched 0.42's sample
  for sample in 64 states, the other 4 the Haunted Forest's mist (rule 2), with the same 50 places flagged black.
  - **A device must show:** a Mech Rider driving in from the right whole; the dragons' necks on their own side;
    the desert's and the Haunted Forest's sides; Vampire's room still on entry; the first Dark Lich's sides.
- **0.41 (2026-12-09): installed on the Retroid Pocket Duo at 19:47 over 0.39, not started there yet** (`adb install
  -r`, the user: "install over adb DUAL"; versionCode 41, INTERNET granted, the installed APK's SHA-256 the build's;
  data kept). Before: the Duo awake with 0.39 in front (put there Dec 7, not by this note's sessions), untouched for 2.5
  minutes; Home first, so its pause saved the `auto` state (19:47) and the battery save; the 14 state files backed up
  to `..\Device backups\Duo states 2026-12-09 1947` and byte for byte the same after. The Thor isn't on adb; the
  Konkr has 0.39. **On GitHub as release v0.41 (Dec 9, Latest, with Link 0.30;** the user: "yeah push"; commit
  `7cfaa70`, made from this folder's source zips by `make_public_tree.sh 0.41 0.30`; the four files downloaded back,
  hashes matching). The page only (Link 0.30 with it): SKILL's
  WEAPON and MAGIC as tabs across its top on every screen, one list at a time, each level with a bar and the % in light
  blue (the user's words in `..\som-link\CLAUDE.md`, SKILL's "Bars and tabs"). No Java, menu or core change but the
  version. 1,036,017 bytes, SHA-256 `cf57954a...` (versionCode 41, Link page 0.30), with its source zip. Checked on the
  PC: `tests/thorfit.py` (rewritten for the tabs; 1,276 checks in both modes), `page_live.py` both modes, `runtour.py`,
  `targets.py`, `freezecheck.py`, `statspage.py`: all pass (`..\Renders\checks-0.41`, local); symcheck (43 natives);
  the ROM check; the APK's page byte for byte the page's. `textfit.py` not run (the user's standing word).
  - **A device must show (the Thor and the Duo):** the WEAPON and MAGIC tabs by finger, each list whole with no scroll,
    the bars and the % readable on the real screen.
- **0.40 (2026-12-09): on GitHub as release v0.40 (Dec 9, Latest, with Link 0.29;** the user: "push to github"; commit
  `4b973d2`, made from this folder's source zips by `make_public_tree.sh 0.40 0.29`). **Built, not on a device** (the Thor isn't on adb; the Duo has 0.37, the Konkr 0.39; not installed
  without the user's word). The page only (Link 0.29 with it): SKILL and the stats card on the AYN Thor's lower screen
  (the user: "So on Ayn Thor bottom screen, the magic levels in SKILL tab don't show and you can't scroll down. Same
  with stats pop-up", then "Should be like this with two panels, just scrollable if it doesn't fit";
  `..\som-link\CLAUDE.md`, SKILL's "AYN Thor" line, "Scrolling views" and PARTY's stats card). No Java, menu or core
  change but the version. 1,036,017 bytes, SHA-256 `91167ac6...` (versionCode 40, Link page 0.29), with its source zip.
  Checked on the PC: `tests/thorfit.py` (new, 500 checks) and `statspage.py` (826 x 720 added, 442 checks) in both
  modes, `page_live.py` both modes, `runtour.py`, `targets.py`, `freezecheck.py`, `aipage.py`: all pass
  (`..\Renders\checks-0.40`, local); symcheck (43 natives); the ROM check; the APK's page byte for byte the page's.
  `textfit.py` not run (the user's standing word).
  - **A device must show (the Thor):** SKILL with both windows, dragged sideways by finger to the sprite's MAGIC column,
    the tabs still answering; a hero's stats card with Magic Def, Exp. and Next level.
- **0.39 (2026-12-06): on GitHub as release v0.39 (Dec 8, Latest until v0.40, with Link 0.28;** the user: "publish the newest apk
  to github"; commit `489af45`, `057716a` before the Dec 8 scrub). **Installed on the Konkr at 20:51 at the user's word** ("its connected"; over 0.28, data kept,
  the installed APK's SHA-256 matching, its states backed up first to `..\Device backups\Konkr states 2026-12-06 2051`
  and unchanged after). Started once there over adb: 60 FPS, no crash. The fit was not looked at, since someone was
  unlocking the Konkr by hand; nothing was pressed. The Duo has 0.37. WIDESCREEN fits the
  screen's shape (the user: 3:2 for the Konkr Pocket Advance, "Let's go ahead with an automatic"): `docs/widescreen.md`,
  "The width". The app asks the core for "Npx" (a new `bsnes-dual.patch` line in `libretro.cpp`), worked out from the
  game's view (`MainActivity.wideFit`, again on every resize): 72 on the Duo's 16:9 as before, 40 on the Konkr's 960 x
  640, 48 with TV 4:3 pixels (as 0.38's 16:10). `wsNow()` reads the PPU's own width (`dualWs`), the sprite patch is
  set again when the width changes (`cullW`), and a looping-art scene (the opening's tree, 336 px like a 3:2 picture)
  is never moved (the first build moved it 32 px). DISPLAY's note names the shape ("WIDESCREEN: 3:2 FULL RENDERING",
  "FITTED TO THIS SCREEN"; the user's own 16:9 line on the Duo). Checked on the PC: `smoke.py` (40, 48, 72 and
  `16:9`), `sidescheck.py --ws 72/40/48` all pass, the opening at 40 and 72 against 4:3 (the tree no longer moved;
  the log 95% as at 72, the known cliff columns), `playtest.py --ws 40` over all 68 test states (no errors; each of its 26 flagged
  state-maps is flagged at `--ws 72` too, the game's own dark surrounds and two edges seen by eye), `menushots.py` (DISPLAY
  at 960 x 640 with 3:2, 16:9, none and an old Host). Tests fixed on the way: `playtest.py`'s wide check took only
  pictures 700 wide or more as doubled; sidescheck's widths share `/tmp` names, so run them in turn.
- **0.38 (2026-12-06): built, not on a device** (the Duo has 0.37; not installed without the user's word). **On
  GitHub as release v0.38 (Latest), with Link 0.28** (the user: "Yes, release it"; commit `f628f87`, `4fb5cc1` before the Dec 8 scrub). The user: "On
  of the testers says his srm save doesn't import. It was built on snex9x core retroarch", then the tester's file. IMPORT
  SAVE takes a file as the game does (see "Battery save"): 0.37 refused the tester's `.srm` (NOT A SECRET OF MANA SAVE,
  file 1 then 0x60), 0.38 takes its game 1, as the game itself does at the file select. Also RetroArch's SAVERAM
  COMPRESSION files. Only `SaveImport.java` and the version: against 0.37 the manifest, `classes.dex` and the signature
  changed, the library and the page byte for byte 0.37's (Link page 0.28). 1,031,921 bytes, SHA-256 `e977df91...`
  (versionCode 38), with its source zip. Checked on the PC: `saveimport.py` (35 checks, 0 failed; 0.37's
  `SaveImport` refuses the tester's file and a made-up Snes9x one), symcheck (43), the ROM check.
  - **A device must show:** the tester's file (or any RetroArch Snes9x `.srm`) through Android's picker: IMPORTED 1
    SAVED GAME, and its game at the title's file select.
- **0.37 (2026-12-04): installed on the Retroid Pocket Duo at 22:17 over 0.36, not started there yet** (`adb install
  -r`, the user: "Yes, install it"). Before: the Duo asleep, untouched for 62 minutes, the Dual in the background (the
  home screen in front). The 0.36 state files were pulled first to `..\Device backups\Duo states 2026-12-04 2217`: the
  user played 0.36 until 21:01, with slot 1 and `auto.st` saved then, each with its `.ra`. After: versionCode 37,
  INTERNET granted, the installed APK's SHA-256 the build's, and all 14 state files byte for byte the backup's (slot 4
  still the cast save). Before that it was built and not on a device. The user, on
  0.36: "Exiting and entering an area causes the link screen to flash the dim for a second before fixing itself". The
  page (Link 0.28): a door no longer goes quiet. The page holds the picture it last drew in play until the load is over,
  then draws the new place as the party walks in. It goes quiet as before for a dialogue, a ring, or a door that runs
  into a scene (`..\som-link\CLAUDE.md`, "Doors"). Nothing native changed. 1,031,921 bytes, SHA-256 `847f9451...`
  (versionCode 37, Link page 0.28), with its source zip.
  - **Checked on the PC:**
    - `tests/doorcheck.py`, new, in the Dual's mode, the Link's and `--java`: six ways out and four held-still cases.
      The 0.36 page fails it at every door, quiet 0.01-0.03 s in.
    - `page_live.py` (both modes), `foundcheck.py` (all three; 7 now leaves out the held picture), `shopcheck.py`
      (both), `runtour.py`, `mapsteady.py` (Dual, `--java`), `freezecheck.py`, `cast/castmatrix.py` (641, 0 failed).
    - `playtest.py` (`--part 0/4`, and `--java --part 1/8`): 26 states, no quiet while free, no stale fight card, no
      missing MAP.
    - symcheck (43), the ROM check, the APK's page byte for byte the page's.
    - Not run: `textfit.py` (the user's standing word); its header wait now also waits out a held picture.
  - **A device must show:** walking through a door, in and out of a town, at an edge (the Upper Land): the Link screen
    keeps its picture and never dims, then shows the new place. Talking to someone or opening a shop still dims as before.
- **0.36 (2026-12-04): installed on the Retroid Pocket Duo at 19:34 over 0.35, not started there yet** (`adb install
  -r`, the user: "yes intall keep the cast save state loaded in slot 4 for testing on devikce4r"; versionCode 36,
  INTERNET granted, the installed APK's SHA-256 read back; data kept; the Duo dozing, the Dual not running, untouched
  for 27 minutes). **Slot 4 holds the cast save** (Lofty Mountain after the 19:00 casts, seven spirits; a PC copy in
  `..\Device backups\Duo cast save 2026-12-04`); the user's own slot 2 was put back from `..\Device backups\Duo states
  2026-12-04 1856`, where slot 4's old copy of their Dec 2 CONTINUE point is too. Before that: built, not on a device. The user:
  "Yes, fix both", for the two bugs the Duo found on 0.35 (below). The page (Link 0.27 with it): the cast's target card
  lists the last reading's monsters (`fight.now`), not the fight card's kept list; `runCalm` asks whether the fight card
  is up (`..\som-link\CLAUDE.md`, TAP TO CAST). Native: `ra.c`, as Portrait of Ruin Dual 0.31, writes the progress a
  loaded state left waiting while RA's set hasn't come, and keeps it through the retry's unload
  (`docs/retroachievements.md`, "0.36"). 1,031,921 bytes, SHA-256 `ea21da66...` (versionCode 36, Link page 0.27), with
  its source zip. Checked on the PC: `tests/cast/castmatrix.py` with the new `foes_gone` (641 checks, 0 failed; the 0.35
  page fails 6), `tests/ra/ra.sh` + `racheck.py` with the new C (0.35's `ra.c` fails 4 of 5), `tests/ra/jvm/jvm.sh`
  (106), `page_live.py` and `runtour.py` in both modes, symcheck (43 natives), the ROM check, the APK's page byte for
  byte the page's. Not run: `textfit.py` (the user's standing word).
  - **A device must show:** an attack spell by finger landing on a monster (slot 4 has the Lofty Mountain save), the
    target card dropping monsters as they die; CONTINUE then Home within seconds with RA on, `auto.st.ra` kept.
- **0.35 on the Duo, tried at 19:00 (the user: "Install Dual, and transfer over a save with spirits. Test on device"):**
  the folder's `13_Lofty_Mountain_pt_2_s3.st` pushed over `files/states/auto.st` and CONTINUE'd (the user's states
  backed up first to `..\Device backups\Duo states 2026-12-04 1856`; theirs put back after, the spirits save left in
  slot 2). Lower screen by `input -d 2 tap` (the screenshot's pixels), top screen recorded (`..\Renders\device-cast`,
  local). **Seen:** CAST on both columns, the cards (Dryad greyed), Cure Water on the boy made by touch: CASTING, the
  ring turning by itself to Undine and Cure Water, the game's cast, the MP 23 to 21. Earth Slide on a monster the
  target card listed: CAN'T CAST, no MP spent, the ring closed. **Two bugs (fixed in 0.36):**
  1. **The page's target card lists a stale monster** (`app.js castTargetCard` uses `fight.list`, which `foes()` empties
     only on a map change; the fight card checks `fight.until`, the target card doesn't; `runCalm` neither). The Duo's
     state replayed on the PC: the game's list `0000 0000 0000 FFFF`, the core's reason "the target not in the game's
     list". The core did right.
  2. **A state saved before RetroAchievements' set comes drops its `.ra`** (`ra.c som_ra_progress_size`/`_save` give
     nothing until the set is loaded, though `som_ra_progress_load` keeps the state's bytes pending; `somjni.c
     ra_progress_write` then removes the file). CONTINUE then Home 4 s later deleted the user's `auto.st.ra` (put back
     from the backup). Portrait of Ruin Dual 0.31's `ra.c` writes the pending bytes then: port that.
  - **Also seen:** Android's freezer kills the Dual in the background ("Unable to freeze binder", signal 9; its pause
    had saved). Started by `am start` while the Duo dozed, both screens came up once woken. `input keyevent 66` didn't
    choose CONTINUE; a tap on it did.
  - **Still for a device:** an attack spell landing, CAN'T CAST with the ring or pause menu open, the pad ignored
    during the presses (by hand), FAST RING MENU on.
- **0.35 (2026-12-04): installed on the Retroid Pocket Duo at 18:49 over 0.34** (`adb install
  -r`, the user: "Build it into the Dual and install on Retroid"; versionCode 35, INTERNET granted, the installed APK's
  SHA-256 `6e5f2e4a...` read back; data kept). The Duo was awake with 0.34 in front, untouched for 5 minutes: the Home
  key went first so its pause saved the `auto` state and the battery save. TAP TO CAST (the features table; the core's
  `somfix.inc`, `LinkBridge.castSpell`/`castState`) and the Link 0.26 page inside (the Shade fix, the cast cards' fixes).
  1,031,921 bytes, with its source zip. Checked on the PC: `tests/cast/castmatrix.py` against the core (621 checks),
  `tests/cast/castcore.py` (47), `smoke.py`, `rewindcheck.py`, `aicheck.py`, `page_live.py` in both modes, symcheck (43
  natives), the ROM check. Not run: `textfit.py` (the user's standing word).
  - **A device must show:** a cast by finger, the ring turning by itself on the top screen at real speed, CASTING and
    the MP going, CAN'T CAST on a refused tap, the pad ignored for the presses and back after.
- **0.34 (2026-12-04): installed on the Retroid Pocket Duo at 16:37 over 0.33, started there since** (`adb install
  -r`, the user: "Yes, install"; versionCode 34, INTERNET granted and the installed APK's SHA-256 read back; data kept;
  the Duo awake with Portrait of Ruin Dual in front, last touched about 30 minutes before, the SoM Dual not running;
  the Konkr has 0.28). The user, on 0.33: "Needs to match PoR RA implmemnetation, with the Icons from RA, Hide
  amount of players unlocked until it unlocks, etc. Make the text here easier to read as well" (the Duo showed PoR then,
  so "here" was taken as SoM's ACHIEVEMENTS page and cards). As Portrait of Ruin Dual 0.29/0.30: RA's badge pictures and
  the game's icon on ACHIEVEMENTS and the cards, RA's "Warning: Unknown Emulator" entry left out of the list, counts
  and cards; "% OF PLAYERS HAVE IT" only once unlocked; ACHIEVEMENTS' words at the game's own spacing, 14 px a line,
  descriptions light. `docs/retroachievements.md`, "0.34". Native (`ra.c`: the filter, the badge in events and the
  list), Java (`Ra.java`'s pictures section from PoR, `GameView`'s card with a picture, `MainActivity`), the menu
  (`menu.js`, `index.html`'s `#pics`). The core and the Link page unchanged (Link 0.25). 1,023,729 bytes, SHA-256
  `e176d81e...` (versionCode 34), with its source zip. Checked on the PC: `tests/ra/jvm/jvm.sh` (106 checks and the
  page's JSON), `tests/ra/ra.sh` + `racheck.py`, `menushots.py` (three sizes) and `menurenders.py` (93 pictures);
  symcheck (41 natives); the ROM check; no build path in the library; the APK's `menu.js` and `index.html` their
  source; INTERNET the only permission. Not run: `textfit.py` (the user's standing word), the page's and core's tests
  (neither changed).
  - **A device must show:** the badges on ACHIEVEMENTS sharp over the pixelated menu, in place as it scrolls (the
    WebView loading `file://` pictures into `#pics`); a card's badge over the game (`GameView`); RA's real media server
    answering; and everything on 0.33's list below.
  - **Not changed:** `CREDITS.md` says what goes to retroachievements.org and doesn't name the pictures' fetch from
    media.retroachievements.org (a plain GET with the app's User-Agent, no token): worth a line in the next build.
- **0.33 (2026-12-04): installed on the Retroid Pocket Duo at 15:57 over 0.31, not started there yet** (`adb install
  -r`, the user: "Yes, install"; versionCode 33, INTERNET granted and the installed APK's SHA-256 read back; data kept;
  the Duo dozing at its home screen, the Dual not running; the Konkr has 0.28). Softcore RetroAchievements (the user: "Yes, build it", then "Check PoR implementation for how to organize the
  RA support"): see "What it adds" and `docs/retroachievements.md`. Native (`ra.c`, `rajni.c`, rcheevos in the Android
  library; `somjni.c`'s calls and the `.ra` files beside states), Java (`Ra.java` new, `MainActivity`, `GameView`'s
  cards, `Native`), the manifest (INTERNET), the menu (RETROACHIEVEMENTS, ACHIEVEMENTS) and the licences. The core and
  the Link page unchanged (Link 0.25). 1,015,537 bytes, SHA-256 `6b773b13...` (versionCode 33), with its source zip
  (the APK built 15:51; the zip again after the notes, so it has them). Checked on the PC: `tests/ra/jvm/jvm.sh` (new, 81 checks), `tests/ra/ra.sh` with `racheck.py` (A and
  the new B), `menushots.py` and `menurenders.py` (with the RA pages, 93 pictures); symcheck (41 natives, newest API
  28); the ROM check; no build path in the library; the APK's `menu.js` its source; INTERNET and `rcheevos-MIT.txt` in
  the APK. Not run: the page's and core's tests (neither changed), `textfit.py` (the user's standing word).
  - **Made better on the way (the menu's words, `menu.js`):** RA's own error words were cut mid-sentence on the
    RETROACHIEVEMENTS page (now up to 3 lines, "..." where cut, no "LOG IN AGAIN: ... PLEASE LOG IN AGAIN"); a failed
    fetch says COULD NOT GET THE ACHIEVEMENTS and that it's tried again; a toast too long for its 28 letters shows its
    start; ACHIEVEMENTS' status lines break between their parts.
  - **A device must show, with the user's own RA account:** LOG IN (Android's dialog over the menu), the set and n OF
    85, an early real achievement's card over the game, CONTINUE mid-progress, an unlock in airplane mode, ACHIEVEMENTS
    by pad and finger, and the speed with RA on.
  - **The user's calls:** whether EARLY SWING DAMAGE / AIM (and the playtest codes) should warn or pause RA (softcore
    doesn't police them); badge pictures (PoR's next build adds them; in 0.34).
- **0.32 (2026-12-04): built, not on a device** (the Duo has 0.31, installed 14:23 and not started; the Konkr 0.28; not
  installed without the user's word). The page only (Link 0.25 with it; `..\som-link\CLAUDE.md`, 0.25): LIVES HERE's
  tab and card see-through as the fight card is, and the place name's framed "?" gone (the user: "The lives here and
  the corresponding list also needs the HP bar trasnparency. Remove the question mark with the box near the map anme,
  the tour explains it well enough without it"). `tests/sizzle/clips.py` finds the LIVES HERE tab by its tap box's
  label now (it watched for the old solid fill). No Java, menu or core change. 921,179 bytes, SHA-256 `fa59908e...`
  (versionCode 32, Link page 0.25), with its source zip (built 14:32, the zip again 14:59 with the test fix below).
  Checked on the PC: `runtour.py`, `tourcheck.py`, `targets.py`, `hint_live.py`, `statspage.py`, `aipage.py`,
  `misspage.py`, `page_live.py`, `freezecheck.py` and `exitpage.py` in both modes, and the smoke test, all 0 failed.
  **Fixed on the way:** `exitpage.py --link` failed once ("the name open on map 131 is gone on map 259") and passed
  twice more as it was: `__som.exits()` gives the map as it is now but the bands and the open name as last drawn, so
  a map change after that frame showed the last map's name. The test now judges the next frame (0 failed in both modes
  after). The APK's page byte for byte the page's; symcheck (27 natives); the ROM check. `textfit.py` not run (the user's standing word).
  - **A device must show:** LIVES HERE open over MAP, its names readable over bright ground; the gold place name with
    no box after it. Everything on 0.31's list still stands (0.31 hasn't been started on the Duo).
- **0.31 (2026-12-04): installed on the Retroid Pocket Duo at 14:23 over 0.30, not started there yet** (`adb install -r`,
  the user: "Install Dual on Retroid"; versionCode 31 and the installed APK's SHA-256 read back; data kept; the Konkr
  has 0.28). Before that: built, not on a device (the Duo had 0.30, the Konkr 0.28; not installed without the user's
  word). The user: "We need the tutorial to cover link screen functions as well, like showing where to tap fr hint, ai
  grid, stats, shop helper, items, etc", and "enemy health bars currently have black backgrounds. Let's make them
  somewhat transparent instead like how the ingame text boxes are handled, just a little darker so it can be clearly
  seen". The page (Link 0.24 with it; `..\som-link\CLAUDE.md`, "The game screen's tour" and "The fight card
  see-through"); the launcher's tour ends with THE LINK SCREEN, which points to it. Then the editing pass the user asked
  for ("After inital tour pass, do another editting one, checking for awkward english or confusing sentences") on the
  launcher's, the start screen's and the game screen's tours (listed in `..\som-link\CLAUDE.md`). And IMPORT SAVE (the
  user: "Let's have an import save function in options where you can add an srm or sav file from retroarch"; see
  "Battery save"): `SaveImport.java` (new), `MainActivity` (`pickSave`, `readSave`, `importSave`, `stateLoad`), the
  menu's SYSTEM page, `ask`'s sub line, the tour's IMPORT SAVE step. No core change.
  921,179 bytes, SHA-256 `fb767c19...` (versionCode 31, Link page 0.24), with its source zip (built 14:10). Checked on
  the PC: `saveimport.py` (new), `runtour.py` (new), `tourcheck.py`, `targets.py`, `menurenders.py` (70 pictures),
  `statspage.py`, `aipage.py`, `hint_live.py`, `misspage.py`, `page_live.py`, `freezecheck.py`, `exitpage.py`,
  `shopcheck.py` and `foundcheck.py` in both modes, and the smoke test, all 0 failed; symcheck (27 natives); the ROM
  check; the APK's page byte for byte the page's, `menu.js` its source, `SaveImport` in the dex. `textfit.py` not run
  (the user's standing word).
  - **A device must show:** the Link screen's tour on the first calm field after the update, by finger, on the lower
    screen and the side panel; TOUR in the Link screen's SETTINGS; the fight card over MAP in a real fight. IMPORT SAVE:
    Android's picker reaching RetroArch's `saves` folder; a RetroArch `.srm` taken and its games at the title's file
    select; CONTINUE after it keeping the imported saves; a wrong file refused.
- **0.30 (2026-12-04): installed on the Retroid Pocket Duo at 12:41 over 0.27, not started there yet** (`adb install
  -r`, the user: "Install DUAL on Retroid"; versionCode 30 and the installed APK's SHA-256 read back; data kept; the
  Konkr has 0.28). The user: "Let's do another cleanup pass. Check text for akward english, touch targets, and clarity of hints".
  The page (Link 0.23 with it; `..\som-link\CLAUDE.md`, "The cleanup pass") and two of the menu's notes:
  - **Menu (`menu.js`):** EARLY SWING DAMAGE's note says "DOES TWICE ITS USUAL DAMAGE" (it was "TWICE THE DAMAGE IT
    DID"); BACK TO DEFAULTS' toast says DEFAULTS RESTORED. The user's own edits of Dec 3 are as they were.
  - **Touch:** new `tests/targets.py`. On the page as 0.29 had it every tap a finger reaches was at least 48 dp on the
    Duo's lower screen but MAP's way bands (16 px, 34 dp; 17 dp on the side panel): their boxes are now at least 24 px
    (51 dp, 26 on the side panel), growing inward at the pane's edge, and the gear's tap fills the header's height to the
    screen's edge.
  - **The launcher's tour** (the user: "In launcher for DUAL and in setup screen for LINK, we need an app tour like
    xenogears, that highlights the areas and explains the function. If the rom is not loaded yet, have it state it needs
    the rom. After first draft, go through again and cehck for akward english or fragmentated sentences"): as Xenogears
    Link's (2.0.0.10), a card with SKIP (BACK after the first) and NEXT (DONE on the last), a gold frame (`#ffd23c`) round
    the row or box it explains, the rest dimmed, and the cursor on that row. Its steps follow the launcher's rows: WELCOME;
    the ROM (NEEDS YOUR ROM, framing PICK YOUR SECRET OF MANA ROM, with no ROM or the wrong one; else YOUR ROM, framing the
    title); CONTINUE, START OVER or START, LOAD STATE, or PICK ROM ("START and LOAD STATE appear here once it's picked");
    SETTINGS; the screens' box; IN PLAY (Back for the pause menu; the d-pad, A and B). It shows by itself the first time
    the launcher does (`localStorage` `somd.tour`: the menu's settings are the Java's), so also once after the update;
    APP TOUR in SYSTEM (the launcher's only) shows it again. Pad: A or right NEXT, B BACK (SKIP on the first), left BACK.
    `tests/tourcheck.py` (new); `menurenders.py` takes every step, with a game saved and with no ROM; `menushots.py`,
    `textfit.py` and the sizzle rig mark it seen. The Link's start screen has its own (`..\som-link\CLAUDE.md`, "The
    cleanup pass").
  - **Also:** the wrong ROM's line drops its CRC where it would run off a 256-wide screen (portrait, 4:3).
  - 912,987 bytes, SHA-256 `549c52dc7057b920...` (versionCode 30, Link page 0.23). Checked on the PC: `tourcheck.py`
    (0 failed), `targets.py`, `menushots.py`, `menurenders.py` (58 pictures), `exitpage.py` and `page_live.py` in both
    modes, and from the cleanup's run `statspage.py`, `aipage.py`, `hint_live.py`, `freezecheck.py`, `shopcheck.py`,
    `foundcheck.py`, the smoke test; symcheck (27 natives); the ROM check; the APK's page byte for byte the page's and
    `menu.js` its source. `textfit.py` not run (the user's standing word).
  - **A device must show:** the tour on the first start after the update, by pad and by finger, on both screen layouts;
    APP TOUR; the page's own (see `..\som-link\CLAUDE.md`, 0.23).
- **0.29 (2026-12-04): built, not on a device** (the Konkr has 0.28, the Duo 0.27; not installed without the user's
  word). The user, on 0.28: "When tapping a character card in PARTY tab let's have it display their stats (like
  Strenght, Agility, ETC) AI can be a small grid icon that you tap to set, which brings up the current ai card. Also
  make FF hotkey a toggle not hold", then "Button combo should toggle it as well, not require holding it". The Java and
  the page: the Link moves to 0.22 with it.
  - **Fast-forward toggled** (see "What it adds", Combos): the FAST key and the FAST combo each turn `ffOn` on and off
    (`toggleFast`, with the OSD), the Link page's FF the same; `comboFast` and the FAST key's held bit are gone. The page
    lights FF from `N.ff(3)`.
  - **PARTY's stats card and the AI grid's own tap** (`..\som-link\CLAUDE.md`, "PARTY's stats card";
    `..\som-link\RAM-MAP.md`, "The status screen").
  - 904,795 bytes, SHA-256 `71fb22502d9e3a86...` (versionCode 29, Link page 0.22). Checked on the PC: `statspage.py`
    (new, both modes, 0 failed), `aipage.py` (the grid's tap), `page_live.py` and `freezecheck.py` in both modes,
    `aicompare.py`; symcheck (27 natives); the ROM check; the APK's page byte for byte the page's, and `classes.dex` with
    `toggleFast` and no `comboFast`. Not run: `textfit.py` (the user's standing word).
  - **Not tested anywhere:** the keys themselves (Java's key handling; no Android on the PC).
  - **A device must show:** R3 and L3+R1 each toggling, the OSD, FF lit on the lower screen while on; the stats card and
    the grid's tap by finger.
- **0.28 (2026-12-04): installed on the Konkr at 02:14 at the user's word** ("Install Dual on the adb Konkr device, move
  rom as well"; ARBOR GT78-VN, `<serial>`, Android 12, one 960 x 640 screen): a first install, the installed
  APK's SHA-256 matching; the ROM in `/sdcard/ROMs/SNES/Secret of Mana (USA).sfc` (hash matching). Not started there
  (another session was testing its own app on it). Not on the Duo (it has 0.27). From the
  night's playtest (`..\Secret of Mana - playtest 2026-12-04.md`; the user: "Do a long playtest checking DUAL functions
  and link window info on the deivce until midnight, then swithc over to headless pc test until 4 a.m. ... Also map
  names need exported so I can edit them"). The Link page 0.21, so a page change: the Link moves to 0.21 with it.
  - **The lower-screen window comes down in the background (`MainActivity.onStop`, `dropPresentation`):** on the Duo the
    Dual's Presentation stayed up on the lower screen while the Dual was paused, and the Link app opened under it. Now
    `onStop` dismisses it and puts the page back in `linkPane`; `onResume` shows it again (`updatePresentation`). Only a
    device can show it.
  - **MAP (the page):** a slot the game has freed (+`$00` = 0) isn't drawn or counted. An opened chest's slot keeps
    species `$EA` and its place, and 0.27 drew a gold square there, seen on the Duo. A boss's map record (its death
    event moves the party) isn't drawn as a way out (a light blue square at its start tile, seen in the Mantis Ant's
    room). `..\som-link\CLAUDE.md`, MAP's marks.
  - **The map names** shortened (`..\som-link\page\maps.js`, from `..\Map names.csv`; `..\som-link\tools\mapnames.py`).
  - 904,795 bytes, SHA-256 `180bc861096f610a...` (versionCode 28, Link page 0.21). Checked on the PC: `markcheck.py`
    (new) in both modes (0.27's page fails it); the long plays (`playtest.py --lag` two seeds, `--java` two seeds);
    `ralink.py`; `page_live.py`, `exitpage.py`, `mapsteady.py` in both modes; `hint_live.py`, `foundcheck.py`,
    `misspage.py`, `freezecheck.py`, `shopcheck.py --link --lag`, `aipage.py`, `look_live.py`, `mapcheck.py --link`;
    symcheck (27 natives); the ROM check; the APK's page byte for byte the page's. Not run: `textfit.py` (the user's
    standing word; `tests/mapwidths.py` measured every map name in the header instead).
  - **A device must show:** the Link app on the lower screen with the Dual in the background; no gold square where a
    chest was opened; the new names.
- **0.27 (2026-12-03): installed on the Retroid Pocket Duo at 22:57 over 0.24, and played there for the night's
  playtest** (`adb install -r`, versionCode 27 and the installed APK's SHA-256 read back, data kept). The user, on
  0.26: "When a room changes, like the switches in water palace making the bridge, the wide rendering flickers a few
  seconds". Native only (`native/somwide.inc`; the Link page 0.20):
  - **The camera drawn (`viewFrame`, `viewD`):** both layers, x and y, from the scroll registers against their copies,
    within the ring. When the Water Palace's switch changes the room (map 0x8B), the game sweeps the cameras in memory
    down the room for 15 frames while the picture stays put, and the bands followed memory, then went black.
  - **The map held (`heldOrLive`, `HOLD` 8):** for the frame the game rebuilds the room's map in memory (the pillars
    gone for one frame), the bands come from the last copy that agreed with the ring.
  - `docs/widescreen.md`, section 1, "Which camera" and "A room the game is building". Driver commands `view` and
    `linebg Y` (tests).
  - 904,795 bytes, SHA-256 `059119e6...` (versionCode 27, Link page 0.20). Checked on the PC: the switch's event stepped
    a frame at a time on the driver (the sides hold, the 20th frame from the copy); smoke, `sidescheck.py`, `torncheck.py`
    in both modes, `mapcheck.py` (95.6%); symcheck; the ROM check.
  - **Seen on the Duo (Dec 3, 22:57-23:35):** 59.9 FPS at 60 Hz with 5.3 ms of emulation a frame, REWIND on (the first
    speed reading since 0.23); REWIND from its combo back to the oldest frame (NO FURTHER BACK); SAVE STATES from both
    screens; the Link window's gold, MAP, the hint, PARTY's HP and the fight card against the game; 0.26's words and
    QUALITY OF LIFE's page. The Water Palace wasn't reached there. Found: the phantom chest and the boss's way on MAP,
    and the Presentation over the Link app (fixed in 0.28).
- **0.26 (2026-12-03): built, not on a device** (the Duo has 0.24; not installed without the user's word). Only the
  menu's words (`menu.js`): the user edited `..\Renders\launcher text 2026-12-03\index.md` in place ("Check index"), and
  their seven edits were applied: DISPLAY's WIDESCREEN note ("16:9 FULL RENDERING", "THE TEXT STAYS SHARP"); SHOW
  MISSES' note (their 37-letter line wrapped to three rows, since a row holds about 31); REWIND's note ("LET GO TO
  RESUME") and the MORE CONTROLLERS note taken out; EARLY SWING AIM's and FAST CHESTS' notes; the COMBOS foot (two rows);
  SAVE STATES' load question (the "PLAY SINCE THEN IS LOST" part taken out). Their copy is kept beside the new index as
  `index, your edits of Dec 3.md`.
  - 900,699 bytes, SHA-256 `2ed9f16e...` (versionCode 26, Link page 0.20). Checked on the PC: `menurenders.py` again
    (44 pictures) and its index against the user's copy, words only: the same apart from the MISS note's wrap, the
    same lines in the other pictures that show them, and rows a scroll place now shows; `menushots.py` (the DISPLAY note,
    31 letters, fits inside the frame at 480 x 800 with about 3 px a side); symcheck (27 natives); the ROM check. Not
    run: `textfit.py` (the user's standing word).
  - **A device must show:** the new words on the Duo's top screen; and 0.25's list.
- **0.25 (2026-12-03): built, not on a device** (the Duo has 0.24; not installed without the user's word). The user, on
  the feasibility checks: "Yes, build all of them as options under Quality of life tab". SETTINGS has a new page,
  QUALITY OF LIFE, with four changes to the game, each off by default: EARLY SWING DAMAGE, EARLY SWING AIM, FAST RING
  MENU and FAST CHESTS (see "What it adds"). Native code (`native/somqol.inc`, new; `somcore.cpp`, `somcore.h`,
  `Makefile`), Java (`MainActivity`: `QOL_KEYS`, `QOL_OPTS`, the settings and `applyCoreOptions`) and the menu
  (`menu.js` page `qol`); the Link page unchanged (0.20).
  - 900,699 bytes (as 0.24: the central directory starts on a 4 KB page in both), SHA-256 `9826f604...` (versionCode
    25, Link page 0.20). Against 0.24 entry by entry: the manifest, `classes.dex`, `menu.js`, the library and the
    signature changed, nothing else.
  - Checked on the PC: `qolcheck.py` now through the core's options as the app sets them, 0 failed in 85 s (the same
    results as the feasibility run: 21 early hits doubled and full-gauge hits the same; 11 of 12 early misses at Lofty
    Mountain land with the aim; the ring's every step sooner with the same pictures and memory; chests 183 frames to
    43, the same find), and its new part `opts` (off by default; set at the title nothing changes; all four made in the
    field the first frame; with the ring open nothing changes until it closes; off puts the game's bytes back; a state
    load keeps them); smoke; `menushots.py` (QUALITY OF LIFE and its foot); symcheck (27 natives); the ROM check. Not
    run: `textfit.py` (the user: "Skip text fit checks"; the page's words were looked at in `Renders\menu-0.25`).
  - **A device must show:** the page on the Duo's top screen, and each option in play: an early swing's damage, the
    ring's turns, a chest.
  - Also made (no build): `tests/menurenders.py` and `..\Renders\launcher text 2026-12-03` (the user: "give me a render
    of every screen in launcher portion for text editing"): 44 pictures and `index.md`.
- **0.24 (2026-12-03): installed on the Retroid Pocket Duo at 20:09 over 0.22, not yet seen** (`adb install -r`, the user:
  "Install both"; versionCode 24 and the installed APK's SHA-256 read back; data kept; 0.22 was in the background,
  paused, its onPause having saved the auto slot and SRAM, with another project's app in front). Only the page
  (Link 0.20): MAP's place names show only for the way the player has tapped (the user: "hide location name on the mini
  map unless transition area is tapped"; `..\som-link\CLAUDE.md`, "Place names on a tap"). The core and the Java are
  0.23's (REWIND and the combos, still untested on a device).
  - 900,699 bytes (as 0.23: the central directory starts on a 4 KB page in both, and is the same size), SHA-256 `f8066537...` (versionCode 24, Link page 0.20).
    Checked on the PC: `exitpage.py` (new) in both modes, 0 failed (168 checks each; real taps at 640 x 480 and 277 x
    468; three of nine states have ways to other places); `page_live.py` both modes; `mapsteady.py` both modes; smoke; symcheck
    (27 natives); the ROM check; the APK's `assets/link/app.js` is the page's with VERSION 0.20. Not run: `textfit.py` (the
    user: "Skip text fit checks").
  - **A device must show:** a tap on a light blue band naming its place on the Duo's lower screen (the box is 16 page px,
    about 26 CSS px there), a second tap hiding it, and dragging from a band.
- **0.23 (2026-12-03): built, not on a device** (the Duo has 0.22; not installed without the user's word). The user: "Build
  rewind and combo. For combo keys, lets have these as default: L3+L1 - Save state 1, L3 + L2 - Load Save State 1, L3 + X
  - Rewind, L3+R1 - Fast Forward". Native code, Java and the menu; the Link page unchanged (0.19).
  - **REWIND** (see "What it adds" and "REWIND and the combos" below; GAMEPLAY's REWIND, on): `native/somrewind.inc`, two
    calls added to the core (`bsnes-dual.patch`: `retro_dual_quick_size`, `retro_dual_quick_save`), `Native.rewindStep`,
    `rewindInfo`, the emulation loop. 32 MB of history, about 2.5 minutes.
  - **The combos:** COMBOS in CONTROLLER BUTTONS (the COMBO KEY and the four, each rebindable); the face buttons named by
    position as the SNES's (B bottom, A right, Y left, X top) and the sticks' clicks L3 and R3, so "L3 & X" reads as the
    user said it (until 0.22 the list showed Android's names: the bottom button was "A").
  - 900,699 bytes, SHA-256 `141d123b...` (versionCode 23, Link page 0.19). Checked on the PC: `rewindcheck.py` (new; at
    three states, 0 failed: memory the same with REWIND on and off every frame; each step back's memory and picture the
    original's; play on from a step back the original's every frame; the oldest; a load clears; no MISS from 600 steps
    in a fight; an AI tap dropped and its ROM bytes back; a 4 MB budget; a state 454,264 bytes, 0.46-0.47 ms to take,
    3.5-3.7 KB kept a frame, 32 MB = 149-162 s), smoke, `menushots.py` (with the combos' and GAMEPLAY's foot, new) and
    `textfit.py --only menu` (52 frames, 0 faults; it now scrolls to the combos and GAMEPLAY's foot, and has FAST
    FORWARD's row waiting), symcheck (27 natives), the ROM check. Not run: the page's tests (the page is 0.22's) and the
    long play tests (with REWIND off, the driver's default, the core runs as 0.22's; on, `rewindcheck.py` 1 shows the game
    the same).
  - **Not tested anywhere:** the combo keys themselves (Java's key handling; no Android on the PC): L3 alone opening the
    Link panel on release, each combo, a combo's key let go first or last, the menu opening with keys held.
  - **A device must show:** the combos on the Duo's own buttons (that the top button is the one labelled X), rewinding at
    full speed (the PC's 0.46 ms a frame to take a state; SHOW FPS's EMU with REWIND on against off), the OSD's REWIND and
    NO FURTHER BACK, the Link page through a rewind, slot 1 by combo.
- **0.22 (2026-12-03): installed on the Retroid Pocket Duo at 16:27 over 0.21** (`adb install -r`, the user: "Install
  latest"; versionCode 22 and the installed APK's SHA-256 read back; data kept; neither app running). Not yet seen. Two changes:
  the launcher icon is the eight Mana Seeds in a ring (the user, from four options: "C, the Seeds"; drawn by hand in
  `..\som-link\tools\icon\options.py`, written with `--use seeds`, no pixel from the ROM; the Rabite before);
  and the launcher's scene loaded from the Link's page (`../link/scene.js`; it moved there so the Link's start screen,
  Link 0.18, draws the same file). The Link page 0.19. Against 0.21 entry by entry: the native library unchanged; the
  changes are the manifest, `classes.dex` (the version), the 25 icon PNGs, `assets/link/app.js` and `index.html`,
  `assets/menu/index.html`, and `scene.js` moved from `assets/menu` to `assets/link` (byte for byte the page's).
  892,507 bytes, SHA-256 `4e692c8c...`. Checked on the PC: the icons in the APK against `app/res` pixel for pixel; the
  launcher served from the APK's own assets loads the scene and it moves, no missing files or page errors;
  `scenecheck.py`; symcheck; the ROM check. Not run: the play tests (nothing they test changed).
  - **A device must show:** the new icon on the Duo's launcher, and the launcher's scene as before.
- **0.21 (2026-12-03): installed on the Retroid Pocket Duo at 13:51 over 0.16** (`adb install -r`, the user: "Install
  latest DUAL to adb"; versionCode 21 and the installed APK's SHA-256 read back; data kept; the Duo at its home screen,
  0.16 in the background). Not yet played. Four asks
  (the user's words in `..\Claude Handoff\WHERE WE LEFT OFF.md`'s top entry): the sizzle reel's "0 GP" and black heroes
  after CONTINUE; MAP's people and monsters flashing, the party's size at 1x and 1/2x by default; a MISS for a hit that
  does nothing, and the AI on PARTY; then, in the Dual only, the card as the grid itself, tap to set. Native code, Java
  and the page: the Link moves to 0.17 with it.
  - **SHOW MISSES** and **the AI grid from the page:** see "What it adds"; `..\som-link\RAM-MAP.md`, "A hit that does
    nothing" and "The AI settings"; `RAM-MAP.md` (the hook and the stub).
  - **The page:** MAP steady (people left off, a monster its kind's still, 1/2x first, the party full size at 1x), MISS
    on the fight card and MAP (stacked where two would overlap), PARTY's grid and its card, the page quiet after a load
    until its reads are fresh (`..\som-link\CLAUDE.md`).
  - 888,411 bytes, SHA-256 `86e47ee6...` (versionCode 21, Link page 0.17). Checked on the PC: `aicheck.py` (a tap
    against the game's own ACT. screen driven by its buttons: the settings and all three heroes' stats byte for byte the
    same; 51 taps over every cell; when a tap waits; the AI script reading the tapped quarter in a fight), `aipage.py`
    (the card by real taps at two sizes), `misscheck.py` (21 of 23 rolled misses shown, none on a monster hurt),
    `misspage.py` (the Dual's mode 14 of 14, the Link's and RetroArch's pace 10 of 14, none the core didn't have),
    `mapsteady.py` both modes, `foundcheck.py` (the Dual's mode, and the Link's with RetroArch's late reads),
    `shopcheck.py --link --lag`, `playtest.py --lag` (68 states, nothing wrong in the page), `page_live.py` both modes,
    `look_live.py`, `hint_live.py`, `menushots.py`, smoke, `freezecheck.py` and `torncheck.py` both modes, `mapcheck.py`
    both modes (95.6%), `textfit.py` (3,141 frames, 0 faults; its notes the 1-px grazes every window has and text
    under a card), symcheck (25 natives), the ROM check on both APKs.
  - **Test fixes on the way:** `textfit.py` no longer counts a bar drawn on a card over text the card hides (the grid
    card over PARTY's numbers); `misspage.py` holds each page's MISS against that page's own misses (MAP's page draws
    the fight card's too) with 0.1 s for the time worked out from "frames ago"; `aipage.py` takes the page errors before
    the driver closes.
  - **A device must show:** MISS over a monster on the top screen and on the lower screen in a real fight, and SHOW
    MISSES in the menu; MAP while walking; the grid card by touch on the lower screen (cells about 45-50 CSS px) and an
    ally fighting the new way; CONTINUE with no "0 GP".
- **0.20 (2026-12-03): built, not on a device** (the Duo has 0.16; not installed without the user's word). What the
  sizzle reel's filming found, fixed at the user's word ("Yes, fix both"), and then, on seeing the card: "Let's not ahve
  it completely dim for chest. Just dim the active screen but don't put the logo there for chest". A page change: the
  Link moves to 0.16 with it.
  - **FOUND after a load:** the bag in play only from a read made since the page's look at the game last jumped, and the
    Java counts state loads for it (`MainActivity.stateLoad`, `LinkBridge.loads()`); `..\som-link\CLAUDE.md`, "The chest
    card".
  - **FOUND names equipment:** its icon, name and kind, what it gives, who can wear it (it said "Armor").
  - **A find's card over the tab, dimmed, with no logo** (the quiet screen stays for shops and other scenes).
  - 876,123 bytes, SHA-256 `8688f658...` (versionCode 20, Link page 0.16). Checked on the PC: `foundcheck.py` (new) in
    the Dual's mode (26 checks, none failed), the Link's and the Link's with RetroArch's late reads (21 each, none failed;
    5 notes each: the same-map load RetroArch can't report), the 0.19 page failing it; the filmed chest replayed with the
    new page (the card says "Quill Cap", over the dimmed MAP tab); `shopcheck.py` in three modes (174 each),
    `page_live.py` in both modes, `look_live.py`, `hint_live.py`, `menushots.py`, `textfit.py` (3,121 frames, 0 faults,
    FOUND for every piece of equipment over the dimmed tab; its notes the 1-px grazes every window has and the tab's text
    under the card), the ROM check on both APKs; smoke on the first 0.20 build (the native code and Java are the same in
    this one: only the page changed after it).
  - **A device must show:** a chest's card over the dimmed tab on the lower screen, a piece of equipment named on it, and
    CONTINUE or a load straight into a scene with no FOUND.
- **0.19 (2026-12-03): built, not on a device** (the Duo has 0.16; not installed without the user's word). The user,
  after the hint playtest (`..\Secret of Mana - hint playtest 2026-12-03.md`): "Yes, build them". A page change, only
  `hints.js`: the Link moves to 0.15 with it.
  - **The story hint's table, 44 steps** (`..\som-link\STORY-FLAGS.md`, "The hint playtest"): Pandora's step names its
    throne room (the old 7, which never showed, folded in); Watts asks 100 GP; the dwarves' village is three steps (the
    stage, the chief, out to the cave); back at the Water Palace, two (its lower rooms, then the seed before Luka); the old
    "back to Matango" step, which never showed, named in the next line; clearer lines for seven short ones. The lost
    city's line was kept (a new one was withdrawn: the saves' notes use its "Mana Palace").
  - 876,123 bytes, SHA-256 `d37406e2...` (versionCode 19, Link page 0.15). Checked on the PC: `hint_live.py` (458 checks, none failed), `story_steps.py` (every save point agrees with its step, the steps in order), `textfit.py` (2,885 frames, 0 faults, the hint at all 44 steps; no notes beyond 0.18's but the 1-px grazes every window has), `page_live.py` in both modes, `look_live.py`, `menushots.py`, smoke, the ROM check on both APKs.
  - **A device must show:** the new lines as the story reaches them (Watts's gold, the village's three steps, the seed
    before Luka, Matango after the palace), and that they read clearly.
- **0.18 (2026-12-03): built, not on a device** (the Duo has 0.16; not installed without the user's word). The user, on
  0.17: "Search for icons for armor, and check Watt. Use save states or devs to warp there and check in game against link window portion". A page change: the Link moves to 0.14 with it.
  - **Ring icons** (`..\som-link\page\app.js ringIcon`; `..\som-link\RAM-MAP.md`, "Ring icons"): the shop card's
    equipment has its icon; grey where the game's ring greys a place.
  - **Watts's forge** (`drawShop`; `..\som-link\CLAUDE.md`, "The shop card"; `..\som-link\RAM-MAP.md`, "Watts's
    forge"). `tests/gamelink.py` (new), `tests/make_shop_states.py watts`, `tests/shopcheck.py` (Watts, a forge, the
    icons), `textfit.py`'s Watts scenes.
  - 876,123 bytes, SHA-256 `d55d3e30...` (versionCode 18, Link page 0.14). Checked on the PC: `shopcheck.py` in the Dual's mode, the Link's and the Link's with RetroArch's late reads (174 checks each, none failed: 2 shops' rings and Watts's at 4 states, each turned all the way round, a real forge, 2 sizes; every icon pixel for pixel against the ring's sprites), `gamelink.py` (the game's window against the card at every weapon of both forges), `logocheck.py`, `textfit.py` (2,877 frames, Watts's card at every weapon of both forges; its only notes the 1-px grazes every window has), `hint_live.py` (458 checks), smoke, `freezecheck.py` and `torncheck.py` in both modes, `page_live.py` in both modes, `look_live.py`, `menushots.py`, `sidescheck.py`, the ROM check on both APKs.
  - **A device must show:** Watts's card and the icons on the lower screen as his ring turns, and a forge; and 0.17's list.
- **0.17 (2026-12-03): built, not on a device** (the Duo has 0.16; not installed without the user's word). The user, on
  0.16: "Logo still isn't showing in dimmed scene. Also let's make a shop helper, that lists the item description when
  the item is highlighted in the shop. I noticed in Neko's shop the items aren't described". A page change: the Link
  moves to 0.13 with it.
  - **The logo from the ROM** (`..\som-link\page\rom.js` `unpack`, `titleLogo`): the title cut never came after
    CONTINUE, which skips the title. `tests/logocheck.py`; `..\som-link\RAM-MAP.md`, "The game's packed data, and the
    title logo". `MainActivity.titleLogo` stays as the fallback.
  - **The shop card** (`..\som-link\page\app.js drawShop`; `..\som-link\CLAUDE.md`, "The shop card";
    `..\som-link\RAM-MAP.md`, "Shops"). `tests/make_shop_states.py`, `tests/shopcheck.py`, `textfit.py`'s shops.
  - 876,123 bytes, SHA-256 `450450a8...` (versionCode 17, Link page 0.13). Checked on the PC: `shopcheck.py` in the Dual's mode, the Link's and the Link's with RetroArch's late reads (97 checks each, none failed: 2 shops, 31 ring places, 2 sizes), `logocheck.py` (both modes, 0 pixels differ), `textfit.py` (2,805 frames, the shop card at every item in both shops; its only notes the 1-px grazes every window has), `hint_live.py` (458 checks), smoke, `freezecheck.py` and `torncheck.py` in both modes, `page_live.py` in both modes, `look_live.py`, `menushots.py`, `sidescheck.py`, the ROM check on both APKs.
  - **A device must show:** the logo on the dim screen after CONTINUE; the card in a real shop as the ring turns.
- **0.16 (2026-12-02): built; installed on the Duo Dec 2 20:41 over 0.15 (data kept), the user testing it.** The user:
  "Show on map in the Hint tab only toggles on, never toggles off.", then "Show hint should also toggle. If people want
  to hide the hint and go back to just the 'story continues in'". A page change: the Link moves to 0.12 with it.
  - **The hint's second page** (`..\som-link\page\app.js drawHint`): HIDE THE HINT (back to the first page,
    `hintSeen` cleared, the way off MAP) and SHOW ON MAP / HIDE FROM MAP (pref `hintMap`, the step whose way MAP shows;
    `hintShown`). Reading the hint no longer turns the way on. Three buttons that don't fit a row go two over OK.
  - 867,931 bytes, SHA-256 `3352b853...` (versionCode 16, Link page 0.12). Checked on the PC: `hint_live.py` (458 checks, none failed), `textfit.py` (2,681 frames, the second page with HIDE FROM MAP at every state), smoke, `freezecheck.py` and `torncheck.py` in both modes, `page_live.py` in both modes, `look_live.py`, `menushots.py`, `sidescheck.py`, the ROM check on both APKs.
  - **A device must show:** the hint's buttons by touch on the lower screen, and the arrow coming and going on MAP.
- **0.15 (2026-12-02): built; installed on the Duo Dec 2 19:46 over 0.12 (data kept), not yet played.** The user:
  "check other boss fights as well. Also in opening scene when main character falls off log into waterfall, extend the
  log all the way tpo each screen edge. Also noticed in opening theres a pillar of black pixels in one of the cences
  with the tree". The Link page as 0.14's (Link 0.11). `docs/widescreen.md`, section 2 ("The log over the width"),
  "Looping maps", section 5 and "The boss rooms".
  - **The log (map 256):** it is BG3, which bsnes-hd keeps 4:3, under a window hiding BG1 over the game's 256 px.
    `somwide.inc logLines` marks the lines set up that way (`dual_wideline`, read by the patched `background.cpp`), and
    there BG3 is drawn over the width and the window stretched. Carried from frame to frame while the lines match: the
    map word turns to the next scene's 56 frames before the fade ends. `sides` flag 16; `dual_log off` (tests).
  - **The tree's pillar (map 179):** the game sets the map 1920 wide for a 336-px picture; the edge shift moved it 64 px
    and showed the empty map. `ART_LOOPS` draws it as a map looping at 336.
  - **The boss rooms:** all 39 reached from the ROM's map records and fought wide against 4:3. The Lime Slime's (0x1E9) and
    the Dread Slime's (0x1E8) are mode 7 over the HUD like the Mana Beast's and were wrong (wrong tiles or black in the
    sides): now in `OWN_ROOMS`. The others are mode 1 and right as they were. Four fights were seen only up to a party
    wipe (Frost Gigas, Gorgon Bull, Snow Dragon, the second Dark Lich).
  - 867,931 bytes, SHA-256 `833183b2...`. Checked on the PC: smoke, `sidescheck.py` (its Lime Slime place now checked
    as an own room), `torncheck.py`, `freezecheck.py`, `page_live.py`, `look_live.py`, `menushots.py`, `mapcheck.py`
    (95.6%), the ROM check.
  - **A device must show:** the log across the top screen through the fall, the tree's horizon without a pillar, a slime
    fight's sides.
- **0.14 (2026-12-02): built, not on a device** (the Duo has 0.12; not installed without the user's word). The user:
  "Could we potentially fix the end cutscene widescreen?" The Link page as 0.13's (Link 0.11).
  - **The Mana Beast room (map 0x0FD) drawn wide** (`somwide.inc roomKind`, `ROOM_OWN`): the fight is mode 7 on lines
    8-190 over the HUD's mode 1, and the core draws mode 7 wide by itself. While lines 64 and 112 are mode 7 there,
    nothing is put in the sides, moved or masked (`sides` flag 8). **Read a scene's modes per line** (`lineio Y`): the
    frame-end registers (`bg`, `ppu`, `dualIo`) give only the last line's (here the HUD's). `docs/widescreen.md`,
    section 5 and "The ending".
  - **Checked on the driver:** the fight played to its end, flag 8 from the first mode 7 frame to the montage, no side
    pixel with a colour missing from the game's own 256 px within 4 rows; a state saved in the room loads wide.
  - 867,931 bytes, SHA-256 `3cd8b1bf...`. Checked on the PC: smoke, `sidescheck.py`, `torncheck.py`, `freezecheck.py`,
    `page_live.py`, `look_live.py`, `menushots.py`, `mapcheck.py` (95.6%), the ROM check.
  - **A device must show:** the room's sky across the top screen.
- **0.13 (2026-12-02): built, not on a device** (the Duo has 0.12; not installed without the user's word). The user:
  "Check final cutscene as well. Someone online said camera hacks breaks it. If so let's force 4:3 witrh borders in
  tharoom. Also logo doesn't seem to be p[opping up on dim". The Link page as 0.12's (Link 0.11).
  - **The Mana Beast room (map 0x0FD) kept 4:3 with black sides** (then `keep43`; since 0.14 the room is drawn wide,
    `roomKind`; `docs/widescreen.md`, section 5 and "The ending").
  - **The logo cut (`MainActivity.titleLogo`):** without the map check, which failed on the app's random WRAM
    (`bsnes_entropy` Low: `$DC` isn't 0 at the title until a whole attract loop). The box is at most 50 high. **Test
    with the app's entropy:** `dualdrive.Drive` defaults to `bsnes_entropy None`, so a check that reads memory the
    game never cleared can pass on the PC and fail on the Duo.
  - **The playtest (`tests/playtest.py`, new):** 68 states, both page modes, the wide picture; then all 68 again with
    RetroArch's late reads (`--lag`) and another bot seed (`--seed`). Nothing wrong. The Mana Beast's fight played to
    its end (its HP set to 0) stays 4:3, and a state saved in the room loads with black sides.
    `..\Secret of Mana - playtest 2026-12-02.md`.
  - 867,931 bytes, SHA-256 `3497c67b...`. Checked on the PC: smoke, `torncheck.py`, `sidescheck.py`, `page_live.py`,
    `freezecheck.py`, `look_live.py`, `menushots.py`, `mapcheck.py` (95.6%), the ROM check.
  - **A device must show:** the logo on the dim screen once the title has shown, and the Mana Beast room's sides.
- **0.12 (2026-12-02): installed on the Retroid Pocket Duo over 0.10** (13:54, `adb install -r`, the user: "Install it";
  the installed APK's SHA-256 matches, the states kept; not yet played). The Link page
  0.11 only; native code and menus as 0.11. From the user's notes on 0.10/0.11: "Sprite on party screen should be frozen
  not moving with character. Same with enemies in list, hp bars enemy sprites, and the head in the skill panel", "Check
  the in-game stat menu. it has a frozen sprite there", "Heads are cut off, just shows the character's hair", and "The
  name's need moved down a few pixels as well as the sprites so they don't touch the borders. In grey mode, background
  should be a darker grey not black. Move orb message from party to gear tab".
  - **Still pictures off MAP:** the heroes as the game's status screen draws them (from the ROM; equal to it pixel for
    pixel), the monsters one picture a kind; SKILL's whole heads; PARTY's names and pictures off the frame; grey's dark
    grey backdrop; the orb message on GEAR. `..\som-link\CLAUDE.md`, "Sprites", PARTY, GEAR, SKILL, Theme.
  - **The name entry, measured on the Duo with 0.10** (the user: "Yes, measure it"): 59.8 FPS, 5.0 ms of emulation a
    frame, no dropped frames, about 70 ms from a key to the picture (the field about 90). On the driver the game ignores a
    second press within about 18 frames of a move unless held: likely the "lag", and the game's own (offered, not built).
  - 867,931 bytes, SHA-256 `009e3648...`. Checked on the PC: `freezecheck.py` both modes (new), `page_live.py` both
    modes, `look_live.py`, `torncheck.py` both modes, smoke, `menushots.py`, `textfit.py` (2,649 frames, 0 faults), the ROM check.
  - **A device must show:** the still heroes and whole heads on the lower screen, the monsters' pictures taken in a real
    fight (one a kind, facing down), GEAR's message and the bag three across, the grey backdrop; and 0.11's list.
- **0.11 (2026-12-02): built, not on a device** (not installed without the user's word; the Duo has 0.10, and at 11:55
  it was asleep with another project's app, `com.jack.porguide`, on top). From the user's
  notes on 0.10: "Opening cutscene has errors in widescreen. Name input seems laggy when starting a new game, and
  mini-map is still messed up in mana sword room. Missing trees and water is red".
  - **The opening:** looping maps marked only from 4 frames running at the width seen (`loopsAt`: the horizon map 179's
    left band was empty), and the flight's sky filled where the game hadn't written its columns (`skyIn`, `dual_sky`:
    black boxes). A cloud can still end straight at the game's own columns.
  - **The name entry:** `leavesDraw` a third of the time, the same pixels (0.25 to 0.08 ms a frame on the PC).
  - **MAP:** the bridge's `read`, `io` and `vram` take `CORE`, so they wait for the frame being run (a read between the
    game's two camera writes made MAP drop the sword room's water); the Link page 0.10 also ignores one stray poll.
  - 863,835 bytes (the same as 0.10: padding), SHA-256 `c0d93168...`; the library, `classes.dex`, the manifest and the
    page's `app.js` differ from 0.10's. Checked on the PC, all pass: smoke, `torncheck.py` both modes (new; 0.10's rule
    fails it, 43 of 145 builds), `sidescheck.py`, `page_live.py` both modes, `hint_live.py` (212), `look_live.py`,
    `menushots.py`, `scenecheck.py`, `mapcheck.py` both modes (95.6%), `textfit.py` (2,649 frames, 0 faults), the ROM
    check; the opening wide against 4:3 from NEW GAME (`docs/widescreen.md`, "The opening").
  - **A device must show:** the opening's look on the top screen; whether the name entry still feels slow (SHOW FPS:
    FPS and EMU while there; on the PC it answers in 1-2 frames); MAP in the sword's river room while walking.
- **0.10 (2026-12-02): installed on the Retroid Pocket Duo over 0.9** (10:27, `adb install -r`, the user: "install Dual
  0.10 now"; versionCode 10; SHA-256 `a50075fe...` matches; `auto`, `quick`, `slot1`, `slot2` states kept). Not started
  there yet. The Link page 0.9: LIVES HERE moved from PARTY to a tab at MAP's top left that pops out the list (the
  user: "Lives here should be like Xenogears, with a box tab on the mini-map, that pops out a card with the list";
  `..\som-link\CLAUDE.md`, MAP). Native code and menus as 0.9. A device must show: the tap on the tab, the card on the
  real screen, the pictures filling in as monsters are met.
- **0.9 (2026-12-02): installed on the Retroid Pocket Duo over 0.8** (10:03, `adb install -r`; versionCode 9; SHA-256
  `4767211d...` matches; `auto`, `quick`, `slot1`, `slot2` states kept). Not started there yet. The Link page 0.8: the QC
  pass's fixes 1, 2, 3, 4, 6, 8, 9 and 11 (`..\Secret of Mana - QC 0.8 clarity.md`): MAP's exits, place names, orbs
  and sprites (the party at half size, the user: "Shrink the player sprite on map"), the view under the fight card,
  LIVES HERE, the letter spacing, SKILL's faces, GEAR's wording, the hint's next place, and errors painted while drawing
  reported to the tests. Also Link 0.7's MAP code (1 KB reads). Native code and menus as 0.8. Checked on the PC: all the
  tests in the table (textfit 2,617 frames, mapcheck 95.6% both modes). A device must show: MAP's marks and the shrunk
  party while walking, LIVES HERE's pictures filling in, the faces and the letters on the real screen.
- **0.8 (2026-12-02): installed on the Retroid Pocket Duo over 0.7** (08:47, `adb install -r`; versionCode 8; SHA-256 matches; `auto`, `quick`, `slot1`, `slot2` states kept). Not started there yet. The user: "Check for text clipping in ui, using Retroid
  pocket specs for render size", then "the map tab seems missing. It should be MAP, PARTY, GEAR, SKILL, then FF". The
  Link page 0.6: text fitted to the game's 8-px frames and 12-row letters everywhere (`tests/textfit.py`, new); the tabs
  MAP, PARTY, GEAR, SKILL, FF (MAP was there, third; GEAR split into GEAR and SKILL); the fight card and the door warning
  in room of their own. The menus (`menu.js`) fitted the same way: the ROM line and the toast 24 high, SAVE STATES' cards
  (the time as a date where YESTERDAY doesn't fit, SURE? off the frame), rebound keys cut with `...`. Native code as 0.7.
  Checked on the PC:
  `textfit.py` all three parts (1,926 + 627 + 45 frames, no faults), smoke, `page_live.py` both modes, `hint_live.py`,
  `look_live.py`, `menushots.py`, `scenecheck.py`. A device must show: the lower screen's text as the PC drew it (the
  sizes are the Duo's, but the WebView's own scaling isn't), the fight card under PARTY in a real fight.
- **0.7 (2026-12-02): installed on the Retroid Pocket Duo over 0.4** (07:15, `adb install -r`; versionCode 7; SHA-256 matches; `auto`, `quick`, `slot1`, `slot2` states kept). Not started there yet. The Link page 0.5: the hint's steps 6-43 checked against where each flag
  is really written, 34 steps now 43 (`..\som-link\STORY-FLAGS.md`, "Steps 6-43"). Only `hints.js` changed in the page;
  native code as 0.6. Checked on the PC: four handoffs played on the driver (the library, the room past Matango's cave,
  the ruins' far end, the king), `hint_live.py` with two new states, `page_live.py` in both modes, `look_live.py`,
  `menushots.py`, `scenecheck.py`, `smoke.py`. Play must show: steps 20 (back to the Water Palace), 26 (the Ice
  Palace's boss) and 39 (Joch's test), and whether the new lines read right.
- **0.6 (2026-12-02): built, not on a device.** The Link page 0.4: the story hint's opening (steps 1-5, before the first
  save point: the sword, the elder outside his house, the pit, the elder's house, the old man on the south path) and the
  arrow's people chosen by `hint.js raises`. Nothing else changed from 0.5 (native code the same). Checked on the PC:
  `hint_live.py` with the opening states, `page_live.py` in both modes, `look_live.py`, `menushots.py`, `scenecheck.py`,
  `smoke.py`. A device or play must show: the opening's lines read right, the old man's question (which answer moves the
  story on), the arrow on the Duo while walking.
- **0.5 (2026-12-02): built, not on a device.** From the user's notes on 0.4:
  - **MAP composed as the PPU does:** order, priority and colour maths, from the new core call `lineIo` (bsnes-dual.patch `dualLineIo`, somjni `lineIo`, the bridge's `io(y)`).
  - **Grey windows**, a setting on the page that the menus follow.
  - **Sprites:** the heroes on PARTY (from the ROM), the monsters on the fight card (from video memory).
  - **The chest card,** with the item's ring icon from the ROM.
  - **The logo,** cut from the title screen by `Emu.titleLogo` into `files/logo.png`; the bridge's `logo()`.
  - **The launcher's scene** (`app/assets/menu/scene.js`, since Dec 3 `..\som-link\page\scene.js`; `closeMenu` calls the menu's `sleep()`). The second try: the first (a tree on a cliff at dusk) drew "Keep the art style within the SNES limits of pixels" and the box art, where "you can't really see the top of the tree". Now the trunk fills the middle and leaves the top of the screen, held to SNES palettes and colour maths (`tests/scenecheck.py`). The first try's renders are in `..\Renders\scene-0.5\first try`.
  - **A device must show:** the logo cut (Java only; the PC test runs the same cut in Python), the scene's speed and look on the Duo, MAP's look in play, the chest card in a real chest, the sprites while walking.
- **0.4 (2026-12-01): installed on the Retroid Pocket Duo over 0.3** (02:41, `adb install -r`; the same key; versionCode 4; SHA-256 matches; `slot1` and `auto` states kept). Not started there yet. The first story hints (the Link page 0.2: `hint.js`, `hints.js`). Checked on the PC: `hint_live.py` at 34 points, `page_live.py` in both modes. A device must show: the gold name and the pop-up on the Duo's lower screen, the arrow while walking (it should turn smoothly, not jump), and whether the lines read right in play.
- **0.3 (2026-11-30): installed on the Retroid Pocket Duo over 0.2** (the same key; the user's slot 1 kept; the APK's SHA-256 matches). This came out of the first device test. The user: "There was an errr on main menu and the save state shows a wide render bug".
  - **Found on the Duo:**
    - the attract loop broke after the title (the overclock);
    - black strips beside the intro's log (a full-width window stretched over the bands);
    - SAVE STATES with clipped labels and a 37 x 21 picture;
    - the START OVER question see-through.
  - **All fixed and seen right on the Duo.**
  - **Not seen there yet:** play in the field (speed, ALLIES KEEP UP, a second controller) and the Link page's SAVE STATES sheet. The page's sheet was checked on the PC only.
  - **Seen, not fixed:** started while the Duo slept (adb), the app missed the second display, and the lower screen stayed black until a restart. Only adb can start it that way.
  - **Testing tips:** adb `input keyevent` taps are shorter than a frame and the game often misses them; use `--longpress` for game buttons. Menu confirm is Enter (Android's BUTTON_A is the SNES B, back).
- **0.2 (2026-11-30): installed on the Retroid Pocket Duo (`<serial>`) at 21:28, a first install over adb.** The APK's SHA-256 matches the build, versionName 0.2. Not started there. The ROM was copied to `/sdcard/ROMs/SNES/Secret of Mana (USA).sfc` at the user's word (checksum matches); not yet picked in the app. The sides where the game has nothing to show (the edge carried on, the leaves carried on) and narrow rooms drawn once.
- **adb:** `C:\platform-tools\adb.exe -s <serial>`. The Duo's displays are `screencap -d <top display id>` (top) and `-d <bottom display id>` (bottom), from Soul Blazer's notes. Before any input, check `dumpsys power` lastUserActivityTime: the user and other sessions use this Duo.
- **0.1 (2026-11-30): built, not on a device.** Nothing has been seen on the Retroid Pocket Duo, the Duo Lite or the Thor.
- **Only a device can confirm:**
  1. **Speed:** bsnes-hd with WIDESCREEN and NO SLOWDOWN at 60 fps. Soul Blazer Dual needed the line threads for that on the Duo Lite, and this game's text doubles the picture's width.
  2. **The look:** the picture's shape with the doubled rows, and the text.
  3. **ALLIES KEEP UP in real play:** the warps where they should be, and none in a scene.
  4. **A second controller joining.**
  5. **Sound.**
  6. **The Link page on the lower screen.**

## Open issues / next steps
- **SHOW MISSES near a map's edge (found Dec 10, fixed in 0.43):** `GameView.drawMisses` placed MISS at `wide + x`, but
  sprites are drawn at `x - dual_shift[2]` (`somwide.inc` `drawS`), so where the picture is moved at a map's edge MISS
  was that far beside the monster (16 px in the Upper Land's save, up to the band's width). Now the core gives the
  frame's shift (`som_sprite_shift`, `Native.spriteShift`) and MISS takes it off; `tests/hpcheck.py` 2 checks it.
- **ENEMY HP (0.43), not seen on a device:** the bars' place and look on the real screens; the bosses' boxes over the
  game's own spell-name banner (seen in Wall Face's room on the PC: at 72 a side the box covers the banner's right end,
  only its frame; at 40 a side, or with no WIDESCREEN, it would reach the banner's text: a box could fade while the
  banner shows, if asked); two monsters close together have their bars overlap (the later drawn over).
- **The sides (0.2):** the user's words were "Let's try 2 for now", so it may change after they see it on a device.
  - **Outdoors** (Tasnica's outskirts), the edge carried on repeats the place's edge in visible stripes. A fade toward the screen's edge would soften that, if asked.
  - The other options' code is in `tests/sides_mockups.py`: black, the game window, leaves.
- **`widetwin.py`:** in three of six places, WRAM differs with WIDESCREEN on.
  - Two places differ only in the sprite builders' own counters.
  - The Haunted Forest drifts, because the extra sprite work moves the frame's timing (`docs/widescreen.md`).
  - Either prove the drift is harmless over a long play, or find a way to keep the frame's work the same.
- **ALLIES KEEP UP and a second human player:** the tether comes back (by design), but this hasn't been tried with two people.
- **Mode 7 (Flammie, some scenes):** the core's own widescreen is left alone there; not looked at closely.
- **Not built** (from the report; each changes the game or needs the user's word): faster magic levels, stacks of 7, show evades, the bug fixes, enemy weaknesses.
  - **Checked for feasibility on Dec 3** (`tests/qolcheck.py`; `..\Secret of Mana - what a companion can fix.md`,
    "Feasibility checks"): early swings (2 bytes, and 1 more for their accuracy), the ring's speed (6), chests (3): **built
    in 0.25 as QUALITY OF LIFE's four options, off by default** (`native/somqol.inc`). Seven bug fixes' sites were checked
    in the ROM, none tried in play: not built; each needs its bug reproduced first, and two (the confusion save,
    overcharge) need code hooks in free space.
- **Story hints (0.4), preliminary:** the lines are drafts; no arrow where the next place needs Flammie or the cannon (the door graph has no world map); a route can pass a door the story hasn't opened yet (the graph ignores flags); the arrow aims at a record's tile, not where its person stands now (0.7: the king, seven tiles off). `..\som-link\STORY-FLAGS.md`, "In the page" and "Steps 6-43".
