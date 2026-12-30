# Secret of Mana Dual 0.72

**Secret of Mana (USA)** on one screen and **Secret of Mana Link** on the other, in one Android app.
- **The game** runs on **bsnes-hd** (DerKoun/bsnes-hd @ `fc26b25`, GPLv3; its licence is in `app/assets/licenses`), with its widescreen mode made to work for this game.
- **The second screen** is Secret of Mana Link's own page, reading the game's memory directly.
- **RetroAchievements** (0.33, softcore only, off until you turn it on and log in) through **rcheevos** 12.3.0 (MIT), with RA's badge pictures since 0.34; credits in `app/assets/licenses/CREDITS.md`.
- **The fixes** answer what players find most frustrating about the game (`..\Secret of Mana - what a companion can fix.md`).

**Nothing from the game ships in the APK.** You pick your own Secret of Mana (USA) file once, and the app keeps a copy. The Link page, the menus and the touch pad decode their art from it: the game's font, its window frames in the style you picked in the game, and its maps. The build checks this (`tools/romcheck_apk.py`).

## What it changes in the game
These are on by default and can be switched off in SETTINGS. QUALITY OF LIFE's nine and CHARGE METER are off until switched on.

| Setting | What it does |
|---|---|
| **WIDESCREEN** (DISPLAY) | The field goes on past both sides on a 16:9 screen, monsters and people too. The HUD and the windows stay in the middle, and the game's text stays sharp. Near a map's end the picture stops where the map does. In a room narrower than the wide picture, the room's own surround carries on past its edges; on the game select screen, its leafy backdrop fills the width. The title stays on black. The last fight's sky and the two slime bosses' rooms fill the width too, and so does the log in the opening |
| **NO SLOWDOWN** (GAMEPLAY) | The SNES's CPU at 200% in the field, so a crowd of monsters or a spell doesn't slow the game. The title, its attract loop, the select screens and Flammie's flight run at the SNES's own speed |
| **ALLIES KEEP UP** (GAMEPLAY) | An ally caught on a tree or a ledge no longer stops you at the screen's edge. One that has been off the picture for a second is brought to you, and so is one you're about to open a ring menu on or switch to. Never during a scene, a menu, a door, on Flammie or in the cannon; never an ally who is down or played by a person |
| **More controllers** (always) | A second and a third controller can join at any time with START, as the Multitap did. With a second player, the game's own rule about staying on one screen is back: its camera follows player 1 |
| **REWIND** (GAMEPLAY, since 0.23) | Hold L3 and X to go back in time, a frame at a time, silently; let go to play on from there. It goes back through what was played since the last load, about two and a half minutes. Going back past a save in the game takes that save back too, as loading an older state does |
| **EARLY SWING DAMAGE** (QUALITY OF LIFE, since 0.25, off) | A swing before the gauge reaches 100% does twice the damage it did. The game cuts an early swing's damage twice, halving it and then scaling it by the gauge; this takes out the halving, a known bug. A swing at 100% is the same |
| **EARLY SWING AIM** (QUALITY OF LIFE, since 0.25, off) | An early swing aims as well as one at 100%. The game also halves an early swing's accuracy, so where monsters dodge well early swings all miss. A rebalance, so an option of its own |
| **FAST RING MENU** (QUALITY OF LIFE, since 0.25, off) | The ring menu turns about twice as fast, and opens, changes rings and closes sooner. The short pauses around those stay |
| **FAST CHESTS** (QUALITY OF LIFE, since 0.25, off) | A chest's lock breaks in under a second (it took three). The message saying what was found is the game's own and stays |
| **MP ON LEVEL UP** (QUALITY OF LIFE, since 0.54, off) | A level gained fills MP too. The game fills only HP |
| **EQUAL MAGIC EXP** (QUALITY OF LIFE, since 0.54, off) | A spell gains full experience where weapons are put away (towns and the like). The game gives half there |
| **FREE RUNNING** (QUALITY OF LIFE, since 0.54, off) | Running costs no stamina while no monster is near. With one near it costs what it did |
| **BUG FIXES** (QUALITY OF LIFE, since 0.54, off) | Eight bugs of the original: the game freezing for good when a spell is sent off in the last second before the scene that follows a boss's fall (0.72); damage on its way lost by using an item; the Magic Rope always used by the boy; confusion kept in a save; the ring menu reversed while confused; a charge kept across a weapon change; a boss's death that could wait forever; a whip routine that copied a byte too many |
| **CHARGE METER** (GAMEPLAY, since 0.56, off) | A slim bar over your character: grey while the weapon gets ready after a swing, blue while it charges with the level beside it, gold at the weapon's highest level. Over each character a person plays |
| **CENTERED CAMERA** (QUALITY OF LIFE, since 0.55, off) | The map scrolls up and down sooner, so walking down shows 90 pixels ahead, not 50. Boss rooms, scenes and two-player games keep the game's own camera |

**GRAPHICS** (since 0.59, three more since 0.61, five more since 0.66, all off) changes only the picture. With all of it off the picture is drawn as before:

| Setting | What it does |
|---|---|
| **SUN RAYS** | Soft shafts of light across the field outdoors, none in caves and rooms |
| **DAPPLED SUNLIGHT** (0.66) | Soft patches of sun and leaf shade on the ground in the woods |
| **CLOUD SHADE** (0.61) | The shade of clouds drifts over open land |
| **WEATHER** (0.61) | Snow, blowing sand, petals and falling leaves in the places that have them. Now and then it rains outdoors (a chance of 1 in 16 at each new place), until you go indoors; never in the desert or the snow |
| **HEAT HAZE** (0.66) | In the desert the far ground shimmers; people, monsters and the HUD stay still |
| **AMBIENT PARTICLES** (0.66) | A few small lights float in magical places, and pollen in the woods |
| **WATER EFFECTS** (0.66) | Still water glints, and rings spread where you wade |
| **SHADOWS** (0.61) | Heroes, people and monsters cast a shadow on the ground |
| **GLOW** | Magic, fire and other bright things shine a little |
| **MAGIC LIGHTING** (0.66) | A spell lights the ground and everyone near it, in its own color |
| **DEPTH BLUR** | The field's top and bottom edges go a little soft (much less since 0.66) |
| **LAYER DEPTH** | Soft shade under treetops and roofs and round characters |
| **COLOR AND VIGNETTE** | Richer colors, darker corners |
| **SCREEN LOOK** | LCD GRID, CRT CURVED or CRT FLAT, on the game, the Link screen and the menus |

The HUD, the windows and their text stay sharp under all but SCREEN LOOK. It needs Android 10 or newer. How it's built: `docs/graphics.md`.

## Screens
| Screen | What's on it |
|---|---|
| Game | Secret of Mana, widescreen. Square pixels, TV 4:3 or stretch; integer scale |
| Link | Secret of Mana Link's page, as in the Link app, plus MAP and SAVE STATES:<br>- **MAP:** the place you're in, drawn from the game's own tiles. The ways off are light blue: tap one to name the place it leads to (tap it again to hide the name); Crystal Orbs are blue diamonds; the party, the monsters and the people are drawn as the game draws them, the leader with a gold point over the head. Drag it; tap it to change the zoom. With the story hint's SHOW ON MAP on, a green arrow points from the leader along the way, and the spot is outlined. The small window at its top left shows a monster and how many kinds live here; tap it for LIVES HERE, a card with their pictures and names, the ones you've met bright<br>- **PARTY:** each hero standing still, as the game's status screen shows them, HP and MP for all three (the game's HUD shows only HP), level, status, and who is down, left behind, played by player 2 or 3, or leading. Under them: the spell closest to its next level<br>- **GEAR:** WEAPON ORBS, Watts's side: each weapon kind forged so far and the orbs found for it, what Watts can forge now, and the items you carry<br>- **SKILL:** each character's level with each kind of weapon, and each spell's level, under the heroes' faces<br>- **STORY HINT:** while there's a hint, the place's name at the top is gold. Tap it: first where the story goes on and whether you're there, then (SHOW THE HINT) what to do and the next place on the way. Both toggle: HIDE THE HINT goes back to the first page, and SHOW ON MAP turns the arrow on MAP on (HIDE FROM MAP, off)<br>- **When monsters are about:** a card with each kind's picture (taken once) and HP, and a big bar for a boss<br>- **When a chest opens:** what was in it, and what it does<br>- **In a shop:** what the thing at the top of the ring does, or what a helmet, armor or armlet gives and would change for each of the party<br>- **During scenes and dialogue:** the screen goes quiet, with the game's own title logo dimmed (built from your ROM). The tabs share the bottom, with FF at its right end; the gear at the top right opens the settings and SAVE STATES |
| Launcher, pause menu | The launcher over a drawn scene, in SNES pixels and colours: the giant Mana Tree's mossy trunk running out of the top, light through the leaves, mana motes rising from its pool (since 0.5). CONTINUE / START, LOAD STATE, SETTINGS, PICK ROM, EXIT. In play: RESUME, SAVE STATES, LINK SCREEN, SETTINGS, RESET, QUIT TO TITLE. Drawn in the game's own font and window style |
| SAVE STATES | The Dual Playbook's page (`DUAL PLAYBOOK\12-save-states.md`), the same in the pause menu, on the launcher and on the Link page. Four cards with the slot's picture, when it was saved, and SAVE and LOAD; tap again to confirm |

On the Retroid Pocket Duo and the AYN Thor, the Link page goes on the lower screen. On one screen it can sit beside the game, over it, or slide in from the side (SETTINGS > SCREENS > LAYOUT: ONE SCREEN).

## Controls
- **By position:** the pad's bottom face button is the SNES's **B**, right **A**, left **Y**, top **X**. L1/R1 are L/R; then Select and Start.
- **Quick save and load:** L2 saves and R2 loads, with a message. They use their own hidden state, never one of the four slots, and they never ask.
- **Hotkeys:**
  - The left stick's click (L3) opens the Link panel on one screen, when it is let go with no combo made.
  - The right stick's click (R3) turns fast-forward on and off (since 0.29; while held before).
  - The Mode/Home button opens the menu. SELECT + START together also opens it.
- **Combos (since 0.23):** hold L3, the COMBO KEY, then press:
  - **L1:** save to slot 1 (SAVE STATES' first card, saved over without asking).
  - **L2:** load slot 1.
  - **X:** rewind, while held.
  - **R1:** fast-forward on and off (since 0.29).
  - While L3 is held these keys do only their combo, until each is let go.
- **Players 2 and 3:** their controllers are the game's buttons only. The menus, hotkeys and combos stay with player 1's controller.
- **Rebinding:** everything can be changed in SETTINGS > CONTROLLER BUTTONS (or SETTINGS > CONTROLS > CONTROLLER BUTTONS), the COMBO KEY and each combo's key too. Since 0.45 a row left 4 seconds with no press is cleared (NONE), so a hotkey or combo can have no key; a cleared COMBO KEY turns the combos off. Since 0.23 the list names the pad's face buttons by position, as the SNES's (the bottom one B, the right A, the left Y, the top X), and the sticks' clicks L3 and R3.
- **Touch:** a touch pad shows when no controller is in use.

## Settings
- **DISPLAY:** WIDESCREEN, SHAPE, INTEGER SCALE, SHOW FPS.
- **GRAPHICS (0.59):** SUN RAYS, DAPPLED SUNLIGHT, CLOUD SHADE, WEATHER, HEAT HAZE, AMBIENT PARTICLES, WATER EFFECTS, SHADOWS, GLOW, MAGIC LIGHTING, DEPTH BLUR, LAYER DEPTH, COLOR AND VIGNETTE, SCREEN LOOK. All off by default.
- **SCREENS:** LAYOUT, SPLIT, HINGE GAP, LINK SIDE PANEL, SECOND DISPLAY, SWAP SCREENS. Since 0.47 SWAP SCREENS shows only where there are two places to swap (a hinge, a SPLIT, the side panel, a second display); with a second display it puts the game there and the Link screen on the main one, the menus staying on the main one.
- **CONTROLS:** TOUCH PAD, PAD OPACITY, CONTROLLER BUTTONS.
- **SOUND:** GAME SOUND.
- **GAMEPLAY:** NO SLOWDOWN, ALLIES KEEP UP, SHOW MISSES, ENEMY HP, CHARGE METER (0.56, off), REWIND.
- **QUALITY OF LIFE (0.25):** EARLY SWING DAMAGE, EARLY SWING AIM, FAST RING MENU, FAST CHESTS; since 0.54 MP ON LEVEL UP, EQUAL MAGIC EXP, FREE RUNNING, BUG FIXES; since 0.55 CENTERED CAMERA. Changes to the game itself, all off by default.
- **SIGNED CARDS (0.52, also in the pause menu):** the end cards you signed and kept, once there's one: the numbers, the weapon and magic levels, the signature; DELETE asks first.
- **SYSTEM:** CHANGE ROM, SKIP LAUNCHER.
- **SAVE FILE (0.51, a row on the launcher):** IMPORT SAVE FILE and EXPORT SAVE FILE (the battery save as an `.srm`).
- **Playtest codes:** the Konami code on the launcher unlocks them (KEEP HP FULL, REFILL HP AND MP, 999999 GP), under GAMEPLAY. Off by default.

## 0.72
- **The three in the Mana Tree's last scene stand there in their own colors.** The game draws them pale there, blended with what is behind them as the beams of light are later; GLOW put a white ring round each; and a wide
  screen had a plain strip down its left side. Now they are drawn solid until the white flash, as they are everywhere else, the ring is gone and the picture goes on to the edge (`native/somwide.inc`, `treeSolid` and
  `ART_LOOPS`; `native/somgfx.inc`, `folk`; `docs/graphics.md` and `docs/widescreen.md`, "0.72"; `tests/treecheck.py`).
- **BUG FIXES ends a freeze of the original game.** A spell sent off in the last second before the scene that follows a boss's fall hung the game for good: the scene waited for a spell that could no longer begin. With the
  option on (QUALITY OF LIFE; off by default) the scene lets go of it and goes on, and no MP is taken. A game that hangs already comes free too when the option is turned on, and so does a save state made in it
  (`native/somqol.inc`, `QOL_WAIT`; `tests/qolfix.py hold`, in every boss's room).

## 0.71
- **The compass and the Mana Fortress are whole in flight.** On a wide screen the compass over the sky and, late in the story, the Fortress were cut off at the old screen's edges and gone beyond them. The game
  drops every piece of the two outside its own 256 pixels; the sides now show them where the game's own numbers put them (`native/somwide.inc`, `skyObjsIn`; `docs/widescreen.md`, "What hangs in that sky";
  `tests/skyobj.py`).
- **The story hint, put right after the story was played through by its lines and MAP's arrow alone.** The arrow led wrong in six steps; the Grand Palace's fourth floor has a step of its own now (87 in all); eight
  lines say what was missing. Where there is no sure way, the hint says so. All of it is on the Link page, which is Secret of Mana Link 0.42's (`..\som-link\README.md`).

## 0.70
- **The sky is whole in flight.** On a wide screen the clouds were cut off straight at the old screen's edge while you turned on Flammie, and in the opening's flight over the land. The game writes its
  sky a column at a time, only as far as its own 256 pixels see; the sides now take theirs from the same place in your ROM (`native/somwide.inc`, `skyIn`; `docs/widescreen.md`, "The sky in flight";
  `tests/skycheck.py`).

## 0.69
- **Flammie is whole in the wide picture** where he picks the party up and sets it down. He came in and went out at the old screen's edges, cut off straight, with the field going on
  beside him. The game draws him on the text's layer and only inside its own 256 pixels, so he is now drawn from the game's own tables instead (`native/somwide.inc`, `flamIn`; `docs/widescreen.md`,
  "Flammie over the field"; `tests/flammiecheck.py`).

## 0.68
Two options put right, both found by playing the story through. Neither could happen with the option off.
- **CENTERED CAMERA** follows only the character you play. An ally's steps moved the picture too, so while you stood or fought it could leave you behind above its edge; a scene that
  gathers the party then never ended (`native/somqol.inc`; `tests/gathercheck.py`).
- **ALLIES KEEP UP** no longer lets an ally above or left of the picture stop such a scene. A scene that hangs so is ended after two seconds whatever the options are, so a save state made in
  one comes free too (`native/somfix.inc`, `gatherFrame`).

## 0.67
The story hint gone over from start to end. All of it is on the Link page, which is Secret of Mana Link 0.41's; the game, the
picture and the menus are as in 0.66.
- **STORY HINT has 86 steps, where it had 44.** The new ones are things the story needs that no hint named: the Magic Rope, the
  Crystal Orbs that take one spell and no other, the Fire Seed before the cannon to the Empire, the number for the guard there,
  the key to Gold City's tower, the fight at Tasnica, the Grand Palace's orbs and switches, the last battle. Two parts of the
  story were in the wrong order. Nearly every line is written again, to say where to go and what to do there
  (`..\som-link\STORY-FLAGS.md`, "The hint audit"; `tests/hint_table.js`).
- **MAP's arrow leads only where the party can walk:** past switches, whip posts, ropes, falls and springs, by cannon and on
  Flammie, and the hint says in words what MAP marks. Before, there was no way at all at 12 of the 44 steps, and at many others
  it led to shut doors (`tools/re/ways/`; `tests/hint_flood.py`, `tests/hint_rooms.py`, `tests/hint_fly.py`).
- **Place names:** 28 put right, 16 added.
- **A door at a map's edge:** MAP and the arrow are right at once. Until 0.66 they were wrong for half a second or more there
  (`tests/doorcheck.py`).

## 0.66
- **GRAPHICS, five more switches,** all off by default: DAPPLED SUNLIGHT, HEAT HAZE, AMBIENT PARTICLES, WATER EFFECTS and MAGIC
  LIGHTING (the table above). The core now also marks still water and says where a spell's sprites are and which spell it is
  (`native/somgfx.inc`); the rest is `GfxRenderer.java` and `GfxMaps.java`. `docs/graphics.md`, "0.66"; `tests/gfx/effectlook.py`,
  `tests/gfx/LightTest.java`.
- **DEPTH BLUR is much lighter:** only towards the top and bottom edges, half as strong, people sharper.

## 0.65
Since 0.53; 0.54 to 0.64 weren't released on their own.
- **GRAPHICS:** nine switches for the picture, all off by default (the table above). The core says what each pixel is
  (`native/somgfx.inc`), and a thread of its own draws the picture with OpenGL ES 2 (`Gfx.java`, `GfxRenderer.java`,
  `GfxMaps.java`, `GfxWeather.java`; the Link page's look is its `screen.js`). `docs/graphics.md`; `tests/gfx/`.
- **QUALITY OF LIFE, five more:** MP ON LEVEL UP, EQUAL MAGIC EXP, FREE RUNNING, BUG FIXES and CENTERED CAMERA
  (`native/somqol.inc`; `tests/qolfix.py`, `tests/camcheck.py`).
- **CHARGE METER** (`native/somfix.inc`, `chargeFrame`; `ChargeMeter.java`; `tests/chargecheck.py`).
- **The world from Flammie on MAP,** with where you would land (the page's `worldPane`; `tests/worldpage.py`).
- **WIDESCREEN holds still at a room's edge.** The picture jumped where the camera ran past the end of a room and the room
  was taken for a looping map, and it slid with the fog in nine rooms (`native/somwide.inc`; `docs/widescreen.md`,
  "Looping maps"; `tests/edgewalk.py`).
- **MAP holds still in the fog rooms** (`tests/fogcheck.py`).

## 0.53
- **TAP TO CAST casts the spell you tapped.** The game opens a spirit's ring at the spell last at its top, and 0.35-0.52
  took that place for the first spell, so the second and later casts from one spirit were often another of its three. The
  core now works the place out from where the ring opens, and reads the spell at the top before it presses B
  (`native/somfix.inc`, `CS_CHECK`; `tests/cast/castrepeat.py`). A cast right after another ring no longer says CAN'T CAST,
  and one tapped while the caster is still busy (an earlier spell, a hit) waits for them.
- **A new layout on the Link page's four tabs** (the Dual only):
  - **MAP:** Follow, Zoom and Exits at the top right (Exits names every way out in sight); on a narrow page they are under
    one Tools button. The leader is never drawn under them.
  - **PARTY:** NEXT SKILL, the two weapon or magic levels closest to going up, each with its bar; SKILL opens that list.
  - **GEAR:** Ready first puts the weapons Watts can forge at the top; the line at the foot counts the upgrades and orbs.
  - **SKILL:** the closest to a level first, in green from 80%, MAX at level 8.
  - `tests/layoutpage.py`.

## 0.52
- **TAP TO SIGN:** the end card's field opens over the whole screen the Link page is on, in every SCREENS layout, with the
  game running on under it (`MainActivity.setPanelFull`, `DualLayout`, `LinkBridge.panelFull`, the page's `drawPad`;
  `tests/endpads.py`).
- **SIGNED CARDS** in the launcher's SETTINGS and the pause menu (`menu.js` page `cards`, `files/cards.json`;
  `tests/cardsmenu.py`). Cards signed before 0.52 are there too, once the Link page has started once.
- **Back and MENU go one step a press in play:** the field folds, the Link panel shuts, then the pause menu opens. Until
  0.51 MENU opened the pause menu over an open panel at once.

## 0.48
- **The end card small on one screen:** once the signed card is SAVEd with the Link panel over the game, the panel
  shrinks to a 4:3 box at the right edge (3/10 of the height) with the time, the date and the signature; a tap brings
  the whole card back, and shutting the panel shuts the card (`PanelGeom.compactW/H`, `MainActivity.setPanelCompact`,
  `LinkBridge.panelCompact`, the page's `drawEndSmall`; `tests/cardsmall.py`).
- **A bug check of 0.47's source (OpenAI Codex's), brought in:** files written whole and swapped in at once
  (`SaveManager`), a game start that fails leaving the launcher up with the reason, held controls let go on pause, the
  menu and an unplugged controller (`ControllerState`), jobs for the emulation thread that time out never running late
  (`EmuJob`), SPLIT and the hinge keeping both panes on the main screen with a second display. Ours on top: a battery
  file damaged outside the app is set aside as `som-damaged.srm` instead of blocking every way into the game.
  `docs/maintenance-048.md` has what changed and its checks.

## Build
In WSL, from this folder: `bash tools/setup_toolchain.sh` once, then `bash tools/build_apk.sh`. It writes `..\Secret of Mana Dual X.Y.apk`.
- **The native library is built fresh** (0.48 added a JNI call, `restoreState`): a library from 0.47 or before won't
  do. `build_native.sh` refuses a cached build whose `native` folder isn't this checkout's (run `setup_toolchain.sh`
  from this folder to point it here). Without `..\som-link` beside this folder the build takes the Link page already in
  `app/assets/link`.
- **No Gradle, no NDK:** Java with javac and dx, and the native library with zig (static libc++). See `CLAUDE.md`.
- **Source zip:** `python3 tools/make_source_zip.py`.
- **Signing:**
  - The key is `tools/somdual.keystore`, with its password in its `.pass` file. Both stay out of source zips.
  - **Keep them:** a new key forces an uninstall, and that loses saves.

## Test
All of these run on this PC, with no device. `CLAUDE.md` has the table.
- `tests/smoke.py`
- `tests/page_live.py` (also with `--link`)
- `tests/hint_live.py`
- `tests/menushots.py`
- `tests/textfit.py` (text that doesn't fit, at the Retroid Pocket Duo's sizes)
- `tests/torncheck.py` (MAP through a stray read)
- `tests/freezecheck.py` (also with `--link`: the still pictures)
- `tests/logocheck.py` (the quiet screen's logo against the title screen)
- `tests/shopcheck.py` (also with `--link`, `--lag`: the shop card, Watts's forge too; its states from `tests/make_shop_states.py`)
- `tests/gamelink.py` (the game's frame over the Link screen, to hold one against the other)
- `tests/endcard.py`, `tests/endpads.py`, `tests/cardsmall.py`, `tests/cardsmenu.py` (the end card, signing it, the small box, SIGNED CARDS)
- `tests/layoutpage.py` (MAP's buttons, NEXT SKILL, Ready first and SKILL's order by real taps at four sizes, and none of it in the Link)
- `tests/cast/castmatrix.py`, `tests/cast/castcore.py`, `tests/cast/castrepeat.py` (TAP TO CAST; the last casts one after another with no reload and checks which spell was cast)
- `tests/qolfix.py`, `tests/camcheck.py` (QUALITY OF LIFE's five of 0.54 and 0.55, and 0.72's freeze after a boss), `tests/chargecheck.py` (CHARGE METER)
- `tests/flammiecheck.py` (Flammie at a pickup and a landing in the wide picture), `tests/skycheck.py` (the sky in flight), `tests/skyobj.py` (the compass and the Mana Fortress in it), `tests/treecheck.py` (the Mana Tree's last scene), `tests/gathercheck.py` (the party in one place: scenes that gather it, the camera while allies fight)
- `tests/edgewalk.py` (WIDESCREEN at the maps' edges), `tests/fogcheck.py` (MAP in the fog rooms), `tests/worldpage.py` (the world from Flammie)
- `tests/gfx/` (GRAPHICS; `docs/graphics.md`, "Tests")
- `tests/widetwin.py`
- `tests/playtest.py` (a bot plays every test state with the Link page beside it in both modes; `--lag` reads as RetroArch answers)

The states the tests use are made from the player's battery saves by `tests/make_states.py`, and the story's opening from the first of them by `tests/make_opening_states.py`. Pictures go to `..\Renders\...`.

## Changes

### 0.18 (2026-12-03)
The shop card, finished: equipment has its icon, and Watts's forge has a card. A change to the Link page, so Secret of Mana Link moves to 0.14 with it.
- **The shop card shows a helmet's, armor's or armlet's icon** beside its name, as the ring draws it (items had theirs already). The icons come from your ROM, through the same table the game's rings use.
- **Watts's forge has a card too.** While his ring is open, for the weapon at its top:
  - its name, kind and icon (grey where the ring greys it, when there's no orb to forge it with);
  - the next level's name and icon, "Level 4: EXCALIBUR";
  - the orbs found and used for that kind;
  - whether he can forge it now: "He can forge it now, for 1,600 GP.", or that you're short of gold ("He asks 400 GP: you have 300.", which the game only says after "Okay?"), or that he needs an orb, or that it's forged as far as it goes;
  - who holds it.
- Checked on the PC against the game itself: his ring at the Dwarven Village and at Northtown, reached with save states and the test warp, the game's window above the Link screen at every weapon; and a real forge, after which the card moves on to the next level.
### 0.17 (2026-12-03)
The logo on the quiet screen, and a card for shops. A change to the Link page, so Secret of Mana Link moves to 0.13 with it.
- **The quiet screen's logo is built from your ROM.** Until now it was cut from the title screen the first time the title showed, and CONTINUE skips the title, so it never came. Now it's there from the start, in the Link app too. On the PC it equals the title screen's logo pixel for pixel.
- **The shop card.** While a shop's ring is open, the Link screen shows a card for the thing at the top of the ring:
  - **an item:** its icon, what it does, and how many you carry (of 4);
  - **a helmet, armor or armlet:** its defense, evade and magic defense, and for each of the party what wearing it would change against what they wear now (gold up, red down), or that they can't wear it, or wear it now;
  - **at Neko's:** that he charges double.
- **Selling no longer shows a FOUND card for the gold.**
- Checked on the PC: every item in Neko's and Todo Village's rings, to buy and to sell, in both apps' modes, and as RetroArch answers the Link.

### 0.16 (2026-12-02)
The story hint can be put away again. A change to the Link page, so Secret of Mana Link moves to 0.12 with it.
- **The story hint's buttons toggle.** On the hint's second page:
  - **HIDE THE HINT** goes back to the first page, which says only where the story goes on, and the hint opens there next time. It takes the way off MAP too, since the arrow would give the place away.
  - **SHOW ON MAP** turns the way on MAP on and opens MAP. While it's on, the button reads **HIDE FROM MAP** and turns it off.
- **Reading the hint no longer puts the arrow on MAP by itself;** SHOW ON MAP does. Before, reading turned it on, nothing turned it off, and SHOW ON MAP only opened MAP.
- Where three buttons don't fit in a row (the Duo's lower screen), the two toggles share a row with OK under them.

### 0.15 (2026-12-02)
Two faults in the opening's wide picture, and a look at every boss's room. The Link page is as 0.14's (Link 0.11).
- **The log in the opening reaches both screen edges**, through the talk, the fall and the fade. The game draws the log on its third layer, the one the widescreen keeps 4:3 for the HUD and windows, and hides the waterfall beside it with a window; on those lines the Dual now draws that layer over the whole width and stretches the window with it.
- **No black pillar beside the Mana Tree.** The game makes that scene's map far wider than its picture, so the Dual moved the picture to keep it on the map and the right side showed the empty map. The scene's picture repeats, so it's now drawn as a scene that wraps round: not moved, its clouds and mountains carrying on into both sides.
- **The two slime bosses' rooms are widescreen.** Like the last fight, the slime is drawn on the rotating layer; the Dual took the rooms for ordinary maps and filled the sides with the wrong tiles, or masked them black. Now the room's backdrop and crystals fill the width.
- **Every other boss room checked:** all 39 boss rooms reached and fought on the PC, wide beside 4:3. The others are ordinary maps and were right as they were (`docs/widescreen.md`, "The boss rooms").

### 0.14 (2026-12-02)
The end of the game, wide. The Link page is as 0.13's (Link 0.11).
- **The last fight is widescreen now, not 4:3.** The beast and its purple sky are drawn on the SNES's rotating layer (mode 7), which the emulator already draws wider than the screen. The black beside it came from the Dual: it took the room for an ordinary map, filled the sides from the wrong map (0.12) and then masked them (0.13). Now the sky carries on across the width, and the beast's wingtips, which the 4:3 screen cuts, show whole.

### 0.13 (2026-12-02)
The last fight, the ending, and the logo on the dim screen. The Link page is as 0.12's (Link 0.11).
- **The last fight's room is 4:3 with black sides** (drawn wide again in 0.14). Wide, its purple sky stopped at the game's own width with black beside it. The rest of the ending (the journey over the world and "The End") is right wide.
- **The game's logo on the dim screen:** the app never cut it from the title screen on a device, because a check it made held only when the console's memory started at zero, and the app starts it random as a real SNES does. Now it's cut the first time the title shows, about a second in.
- **A long playtest on the PC:** a bot played every test state with the Link page beside it, as the Dual and as the Link (also with RetroArch's late reads). Nothing wrong was found in either; the write-up is `..\Secret of Mana - playtest 2026-12-02.md`.

### 0.12 (2026-12-02)
Off MAP, every picture stands still. In the Link page only; the native code and the menus are as 0.11.
- **PARTY's heroes and SKILL's heads stand still,** as the game's own status screen draws them, read from your ROM: the boy and the girl match that screen pixel for pixel. The sprite's status screen wasn't reached, so his is his standing pose facing down, the first in his set.
- **The fight card's monsters and LIVES HERE's** use one picture a kind, taken once the monster has been on the screen a second facing down (or after 4 seconds facing any way), and kept. The card shows a monster's picture only once it's taken.
- Only MAP still shows everyone as they move.
- **SKILL's heads are whole** (before, little but the hair was in sight): each hero's head down to the chin, the sprite's pigtails too, clear of the window's edge.
- **PARTY's names and pictures sit a few pixels lower,** clear of the window's edge.
- **Grey windows sit on a dark grey,** not near black; the menus follow it.
- **What Watts can forge moved from PARTY to GEAR,** where the weapons are: "Watts can forge: Sword, Boomerang" at GEAR's foot, in gold like those weapons' names; "No orbs waiting for Watts." when there are none. On the lower screen the bag beside the table now shows three icons across to make room.
- **The name entry, measured on the Duo with 0.10:** 59.8 frames a second, 5 ms of the 16.6 a frame takes, none dropped, about 70 ms from a press to the picture (the field: 90). The game itself ignores a second press that comes within about a third of a second of the cursor's last move, unless the button is held. That is likely the lag; changing it would change the game.
- The same page is in Secret of Mana Link 0.11.

### 0.11 (2026-12-02)
Two scenes of the opening, the name entry, and MAP in the sword's river room.
- **The opening in widescreen:** the horizon with the Mana Tree has its sky on the left too (it was taken for a looping map from one frame of its load, so its left band was empty). In the flight over the land that follows, the sky beside the game's picture no longer has black boxes where the game hadn't drawn its columns yet. A cloud can still end in a straight edge there.
- **The name entry:** the leaves beside it (the same backdrop as the game select screen) are drawn three times faster, the same picture. On the PC the name entry answers a press in 1-2 frames; whether this was the lag on the Duo is for SHOW FPS to say.
- **MAP in the sword's river room:** the page's reads of the game now wait for the frame being run. A read in the middle of a frame could catch the game between moving its two layers, and MAP then left out the water layer: the red riverbed and the missing trees. The page also ignores a single stray reading now (Link 0.10).
- The same page is in Secret of Mana Link 0.10.

### 0.10 (2026-12-02)
In the Link page only; the native code and the menus are as 0.9.
- **LIVES HERE moved from PARTY to MAP,** as Xenogears Link does it: a small window at MAP's top left with the first monster's picture and how many kinds live here (under the fight card in a fight). Tap it and a card opens beside it: each monster's picture (once it has been on screen a second) and name, the ones you've met bright. Where they don't all fit with pictures (a fight, a short screen), names only. Tap again to close it.
- PARTY's summary is back to Watts's line and the next spell.
- The same page is in Secret of Mana Link 0.9.

### 0.9 (2026-12-02)
From a QC pass against the DS and 3DS second-screen research (`..\Secret of Mana - QC 0.8 clarity.md`): its findings 1, 2, 3, 4, 6, 8, 9 and 11. All in the Link page; the native code is as 0.8.
- **MAP's marks:** every way off filled light blue, and the place it leads to named beside it while you've tapped it (0.24; until 0.23 every name showed from the middle zoom in); the Crystal Orbs the game places there now; the party, the monsters and the people drawn as the game draws them, scaled with the zoom (the party at half size), the leader with a gold point over the head. In a fight, MAP shows the part under the fight card, so the leader is never hidden by it.
- **LIVES HERE** on PARTY: the monsters of the place you're in, the ones you've met bright. On the side panel a box of their own, with each one's picture once it has been on screen a second; on the lower screen one line.
- **Letters:** words no longer split ("Chob in Hood") or run together ("firstroom").
- **SKILL's columns** are headed by the heroes' faces, not Z, L and I.
- **GEAR** says WEAPON ORBS, and a line under the bag says what gold means. The bag stays beside the table.
- **The hint** names the next place on the way ("Next: Elinee's Castle, 4 doors away."), not only how many doors.
- **The Link page's MAP code from Link 0.7** (1 KB map reads), and the settings labels fitted.
- The same page is in Secret of Mana Link 0.8.

### 0.8 (2026-12-02)
A pass over every window at the Retroid Pocket Duo's real sizes, for words that don't fit, and the tabs in a new order.
- **Text that didn't fit, found at the Retroid Pocket Duo's real sizes and fixed** (the Link page on the lower screen, over the game and as the side panel; the menus on the top screen). The game's window frames are 8 px a side and its letters 12 rows, and many windows were drawn too low for them:
  - the header's two lines (a long place name), the settings' rows, the version line, GEAR's tables, the chest card's first and last lines, the fight card's rows and the door warning had the frame through their letters;
  - a chest's "A new kind of weapon..." line ran off the screen;
  - a character's card wrote "(40%)" in a font with no brackets;
  - the fight card and the door warning were drawn over PARTY's last lines and numbers;
  - TRANSFORMED was wider than a character's column (it says CHANGED there);
  - SAVE STATES on the lower screen had the frame through SLOT n and its time;
  - in the menus on the top screen: the ROM line and the toast had the frame through their letters, a save state card's YESTERDAY 23:59 ran out of it (it gives the date there), SURE? sat on its button's frame, and a rebound button's keys were cut with no sign of it (they end in `...` now).
- **The tabs are MAP, PARTY, GEAR, SKILL, then FF.** MAP was there but third; GEAR, with the weapons, the spells and the bag in one tab, had no room left for the bag, so it is two tabs now: GEAR (what Watts has forged and the orbs found, and the bag by name or as the ring's icons) and SKILL (each character's weapon levels and spell levels).
- **In a fight,** the fight card sits under the party; where its monsters' pictures don't fit under the full columns, the columns go compact.
- **Checked on the PC:** `tests/textfit.py` (new) passes in all three parts: 1,926 frames of the page, 627 of the Link's own, 45 of the menus, each with every window, bar and string checked against the ROM's glyphs. Also the tests below. **Not on a device.**
- The same page is in Secret of Mana Link 0.6.

### 0.7 (2026-12-02)
The rest of the story hint's steps gone over, as 0.6 did with the opening's.
- **The story hint's steps after the opening, checked against the game's events:** where each step's flag really reaches its value, and what the player has to do on the way. 34 steps are now 43:
  - Watts first, then the caves past the dwarves' village, then the axe;
  - the castle, then its library;
  - the ruins, then the king;
  - back to the Water Palace before the cannon;
  - the cave past Matango in two steps;
  - each Mana Seed room with a step of its own;
  - finding Joch, then his test.
  
  The Pure Land's step and the Ice Palace's now point at the room where their flag is really set. `..\som-link\STORY-FLAGS.md`, "Steps 6-43".
- **Checked on the PC:**
  - every step against the decode;
  - four of the new handoffs played on the desktop driver: the library, the cave past Matango, the ruins' far end, the king;
  - `hint_live.py` with two new states between saves, where the arrow must point at exactly the right person.
  
  **Not on a device.** The Water Palace's return, the Ice Palace's boss and Joch's test weren't reached on the driver.
- The same page is in Secret of Mana Link 0.5.

### 0.6 (2026-12-02)
The story hint began too late: several things come before the talk with the elder, and that talk doesn't set the flag its first step waited for.
- **Five steps for the opening,** before the first save point: the sword in the river, home to Potos and the elder outside his house, the monster in the pit, the elder's house, and the old man on the path south. The first step had been "speak to the elder": shown from a new game on, and still after his talk, which sets the flag one short of done. 34 steps in all (`..\som-link\STORY-FLAGS.md`, "The opening").
- **MAP's arrow on the step's own map** points only at whoever would move the story on now, with the game's own flag checks in their events followed. With the sword in Potos it could point at the old man, who only matters after the elder's talk.
- **Checked on the PC:** `hint_live.py` at the 34 save points and six new opening states (`tests/make_opening_states.py`), the arrow's people checked exactly; `page_live.py` in both modes. **Not on a device.**
- The same page is in Secret of Mana Link 0.4.

### 0.5 (2026-12-02)
MAP drawn as the game draws it, grey windows, and pictures of the heroes, the monsters and what a chest holds.
- **MAP drawn as the game draws it.** 0.4 put the upper layer over the lower one, and only when both scrolled together. So the room's surround showed pink or orange, the Sandship's deck and the forest's tree tops were missing, and hidden tiles showed through.
  - **Now:** both layers in the console's order (front to back BG1 high, BG2 high, BG1 low, BG2 low), each at its own camera. They're blended with the console's colour maths, read from a line of the field (a new core call, `lineIo`).
  - **Mist:** a blended layer that drifts against the ground (the Haunted Forest's mist) is left out.
  - **Palette:** read with the map, so a new place no longer takes the last one's colours.
  - **Checked** against the game's own picture at 31 save points (`tests/mapcheck.py`): 96% of pixels agree, against 74% before.
- **Grey windows,** Chrono Trigger DS's way. The frame's shape is still your Window Edit style. SETTINGS on the Link page has GREY WINDOWS to go back to blue, and the menus follow it.
- **PARTY shows each hero as the game draws them,** in their current pose, from the ROM.
- **The fight card shows each monster's sprite,** from the game's video memory.
- **A chest's contents:** while a chest opens (a scene), the lower screen shows FOUND with the item, its ring icon and what it does, how many you carry, or the weapon's orb, or the gold. Buying in a shop doesn't count. The icons are decoded from your ROM: 0x12BEE0, three bytes a row, colours at 0x12CE32, found by opening the ring in the emulator and matching what it put in video memory.
- **The launcher's scene** (the playbook's pixel-scene backdrop: other Duals have one of their own game there too). It is the Mana Tree, which on the game's cover is too big to fit in the picture. A first try had the whole tree on a cliff at dusk; it looked small, and it went past what a SNES could draw.
  - **What it shows:** the giant tree's mossy trunk fills the middle and runs out of the top under hanging leaves. Buttress roots arch into a pool, with jungle on both sides and ferns and broad leaves in the near corners.
  - **What moves:** light falls through the canopy in shafts with dust drifting in them. The pool ripples, mana motes rise up the trunk, leaves fall and two butterflies flit.
  - **Within a SNES's limits:**
    - 224 lines and 15-bit colour;
    - seven palettes of at most 15 colours (80-odd colours on screen);
    - the shafts are colour maths (a fixed colour added in windows set line by line);
    - the pool's ripple is a per-line scroll, as HDMA does;
    - the small moving things are sprites.
  - **Checked by `tests/scenecheck.py`:** every pixel is a palette colour, or one plus a shaft's colour.
  - **Our own art:** drawn in code (`app/assets/menu/scene.js`), nothing from the game. It sleeps while the menu is hidden.
- **The dimmed screen has the game's own logo:** cut once from your title screen and kept in the app's files.
- **Checked on the PC:** `look_live.py` (every hero's and monster's picture equals one drawn independently; the chest card; the logo), `mapcheck.py`, `hint_live.py`, `page_live.py` in both modes, `menushots.py`, `smoke.py`. The logo cut runs in the app's Java (the test runs the same cut in Python): **only a device shows it.**

### 0.4 (2026-12-01)
The first story hints, Xenogears Link's way: a tap on the place's name at the top opens the hint, and an arrow beside the leader on MAP points the way.
- **STORY HINT:** 30 steps, each done when an event flag reaches its value (`..\som-link\STORY-FLAGS.md`). While a step is open, the place's name at the top of the Link page is gold; a tap shows where the story goes on and whether you're there, and SHOW THE HINT shows what to do and how far. The words are ours, and drafts until checked in play.
- **The arrow on MAP:** once the hint has been read, a green arrow off the leader points the way: to the door on the shortest route through the game's doors to the step's place (worked out from your ROM), or on the place itself to the person or spot that moves the story on. Where the next place is reached by Flammie or the cannon there's no arrow, and the hint says it's not on foot from here.
- **STORY HINTS** in the Link page's settings turns both off.
- **Checked on the PC:** at 34 save points, the step agrees with each save's note, the route with the Python check, and the arrow is there wherever a route is (`tests/hint_live.py`). The page tests pass in both apps' modes. **Not on a device.**
- **The Link page is Secret of Mana Link 0.2's**, which also has the SAVE STATES sheet's new layout.

### 0.3 (2026-11-30)
Fixes from the first device test: the title left idle, and the wide picture in the intro.
- **The title broke after about 20 seconds idle.** The game's attract loop showed a screen of garbage, then started its boot again with the palettes wrong.
  - **The cause:** NO SLOWDOWN. With only the 200% CPU overclock on, it happens on the PC too; with it off, never.
  - **The fix:** the overclock is now on only in the field: a map, a character the player leads, the boy in the party, not Mode 7. The title, the attract loop, the select screens and Flammie's flight run at the SNES's own speed. Slowdown happens in fights, in the field, so nothing is lost there.
- **Black strips across the sides in the intro.** On the log where Elliott and Timothy hide (seen in a save state made there), black bands ran across both sides.
  - **The cause:** on those lines the game hides the waterfall layer under a window as wide as its screen. bsnes-hd's widescreen stretched that window over the sides too, and with nothing else on those lines, the sides went black.
  - **The fix:** in the field, a layer's window that covers the game's whole width now keeps that width (`bsnes-dual.patch`, `window.cpp`). The cliffs carry on beside the log.
- **The launcher's question box was see-through.** START OVER asks "START FROM THE TITLE?", and the menu's CONTINUE showed through between YES and NO. The box is now solid.
- **SAVE STATES, in the pause menu and on the launcher:**
  - **Clipped labels:** the window frame crossed the buttons' labels. The buttons were 20 px for Soul Blazer's 8-px letters, and this game's are 12 px. Buttons are now 24 px, and the title and the launcher's corner boxes are taller.
  - **Tiny pictures:** stacked in a 2 x 2 card, the slot's picture got 21 px of height. A wide card now has the picture on the left at the card's height, with SLOT n, the time and the buttons beside it: about 80 x 45 against 37 x 21.
  - **The same on the Link page's sheet** (Dual only): on the lower screen's 4:3 page, one row a slot.
- **Test status:**
  - **On the PC:**
    - that save state has no black on the log's rows (0 of 6,912 side pixels);
    - the attract loop is clean past the title, at 100% there and 200% in the field;
    - smoke, sides, page (as the Dual and as the Link) and menus pass;
    - widetwin is as in 0.2 (the same rows).
  - **On the Retroid Pocket Duo:**
    - the title left idle goes back to the Squaresoft logo and the boot screen with the right colours, no garbage;
    - slot 1 there loads with the cliffs beside the log;
    - the question box is solid;
    - SAVE STATES shows the big picture with clean labels.

### 0.2 (2026-11-30)
The sides where the game has nothing to show, by the second of the ways tried in renders (`..\Renders\sides-0.1`).
- **Narrow rooms: the edge carried on.**
  - **Where:** 105 of the game's 493 maps are narrower than the wide picture, such as castle and palace rooms, boss rooms, Tasnica and the cannon scenes. Past their edges, the sides now carry on the map's last column of tiles, so a room's own dark surround simply goes on.
  - **How:** the tiles are put in for the drawing only, like the rest of the bands, so the core draws them with the room: they fade, and change with the palette, as the game does.
  - **Outdoors** (Tasnica's outskirts), the edge of the place repeats.
  - 0.1 left these sides black.
- **The game select screen: the leaves carried on.** bsnes-hd doesn't widen this hires screen. Its leafy backdrop is now drawn on across the sides from the game's video memory, with the core's own colours, so it joins the middle exactly.
- **Fixed: copies of a room at the far edges.**
  - In rooms only 256 px wide, the game's camera rests just across the map's seam. 0.1 then drew the room wrapped, with copies of its walls at the far edges.
  - Rooms narrower than the wide picture are now drawn once.
- **Test status:**
  - **New `tests/sidescheck.py` passes:**
    - in nine narrow places, every side pixel is the room's edge carried on, none black;
    - in seven of them, the same halfway through the fade on the way out;
    - WRAM and video memory are byte-for-byte the same with the fill on and off after a walk;
    - on the game select screen, all 64,512 side pixels equal the backdrop decoded independently.
  - Smoke, page and widetwin: see below.
  - **Not on a device.**

### 0.1 (2026-11-30)
The first build, forked from Soul Blazer Dual 0.11 (host, menus, save states, build).
- **WIDESCREEN** for this game:
  - **Where the bands come from:** the game draws only its own 256 px of the field, so the bands are filled from the game's own maps in memory, just for the drawing.
  - **The picture's edges:** it stops at a map's edge; looping maps (the forests) wrap as the game draws them.
  - **Sprites:** monsters, people and a boss's parts are drawn in the bands, through the game's sprite tests widened for the drawing only.
  - **Text and the HUD:** the HUD's portraits stay put, and windows and text stay 4:3.
  - **The core patch:** the game's hires text came out at half detail in bsnes-hd's widescreen renderer, so the core now draws every line at double width.
- **NO SLOWDOWN**, **ALLIES KEEP UP**, and **players 2 and 3** joining with START (a virtual Multitap).
- **The Link page** with MAP (from the game's video memory) and SAVE STATES.
- **The look:** launcher and pause menu in the game's own font and window frames (the style picked in the game's Window Edit), and the touch pad's labels in the game's font.
- **The icon:** a Rabite in the Mana Tree's greens, with DUAL. Hand-drawn; editable in Pixel Icon Lab (`tools/icon`).
- **Test status:**
  - **Passing:** smoke (10 checks); the page against live memory at three screen shapes, in six places as the Dual and three as the Link; the menus at three shapes; the symbol check; and no ROM pieces in the APK.
  - **`widetwin.py` does not pass:** with WIDESCREEN on, the game's memory stays equal in three places of six. Two differ only in the sprite builders' own counters. In the Haunted Forest the frame's timing drifts, because there is more sprite work (`docs/widescreen.md`).
  - **Not on a device.**
