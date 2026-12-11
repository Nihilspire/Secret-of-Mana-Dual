# Secret of Mana Link: notes for the next session

Read these first, in order:
1. `..\Claude Handoff\WHERE WE LEFT OFF.md`
2. this file
3. `RAM-MAP.md` (every address, and how each was established)
4. `STORY-FLAGS.md` (the event flags along the story; research for the "where next" line)

Background:
- The playbook: `..\..\..\..\DUAL PLAYBOOK\README.md` (the Claude folder's).
- The research: `..\Secret of Mana - what a companion can fix.md`.

## What this is
**Secret of Mana Link** is an Android app for the second screen. It reads Secret of Mana (USA) running in RetroArch's Snes9x core on the same device, over RetroArch's network commands (UDP 55355, `READ_CORE_RAM` with RetroAchievements addresses). There's no emulator inside.
- **The page:** one canvas page in `page/`, shared with **Secret of Mana Dual**, which copies it in at every build and answers the same `window.Native` calls from its own core.
  - In the Dual the page also gets `dual()` and `vram()`: SAVE STATES, and MAP's tiles from video memory. The Link's MAP
    (0.7) decodes the tiles from the player's ROM instead.
  - A change to the page is a change to both apps: bump this app's `VERSION` and rebuild both.
- **Structure:** from Soul Blazer Link 0.12: the freeze report, focus and the RetroArch transport (River King Link 0.9's).
- **Nothing from the game ships.** The player picks their own ROM once and the app keeps a copy. The page decodes the font, the window frames and the HUD's digits from it, and the names of items, weapons, enemies and bosses. `tools/romcheck_apk.py` checks the APK.

## Layout
| Path | What |
|---|---|
| `page/index.html` | The canvas and the scripts' order |
| `page/rom.js` | `SOM.b64`, the game's text code (`SOM.decode`, `SOM.code`), `SOM.Rom` (glyphs, 2bpp/4bpp tiles, zero-ended name lists, `names()`, `bgTiles(map)`: a place's BG tiles as the game loads them), `SOM.animate` / `SOM.animReads` / `SOM.ANIM_TABLES` (the animated tiles from WRAM), `SOM.looksRight` |
| `page/kit.js` | `SOM.Kit`: the game's look from the ROM. Glyph sheets per colour, the window frame in the player's style (`setStyle`), boxes, bars, the HUD's digits. `SOM.Plain` is the fallback before a ROM |
| `page/maps.js` | `SOM.MAPS`: map id to name (377 names), begun from the RetroAchievements notes and shortened on Dec 4 (Link 0.21: 161 names, so 373 fit the header's line beside the gold on the Duo). **Written by `tools/mapnames.py apply` from `..\Map names.csv`:** edit the list, not this file. A name is "Place-part": the page splits it at the first dash, and maps with the same place are one place to it (MAP's names for the ways out, LIVES HERE, the hint's "Next:"). "Manadal" (0x155) is kept: `exitpage.py`'s Empire inn counts on it (QC finding 14) |
| `page/hints.js` | `SOM.HINTS`: the 44 story steps (flag, value, where, the line, the target maps), as plain JSON between markers so the Python tools read the same table. 1-5 are the opening, before the first save point (0.4); 0.5 checked 6-43 against the events, split seven and added one (`STORY-FLAGS.md`, "Steps 6-43"); 0.15 took the hint playtest's table (`STORY-FLAGS.md`, "The hint playtest") |
| `page/hint.js` | `SOM.Hint`: the step from the flags; the door graph from the ROM (trigger lists, door records, people who move you); the route by the fewest doors; where on a map to point |
| `page/sprite.js` | `SOM.Sprites`: an actor's picture as the game draws it now (`actor()`: the record's pieces at +$83/+$90; heroes' tiles from the ROM pools through $0C00, others' from the Dual's video memory), and the heroes' still pictures as the game's status screen draws them (`still()`, 0.11: from the ROM alone) |
| `page/scene.js` | `MScene`: the launcher's scene, the Mana Tree's trunk (our own pixel art, SNES palettes and colour maths). One file for both apps since 0.18: the Link's start screen draws it, and the Dual's launcher loads it as `../link/scene.js` (its build copies the page in). `..\som-dual\tests\scenecheck.py` holds it to a SNES's limits |
| `page/app.js` | The page: polling, state, PARTY / GEAR / MAP, the fight card, the door warning, settings, SAVE STATES (Dual), the quiet screen, the start screen (Link) |
| `linkapp/` | The Android host: `MainActivity` (WebView, the `Bridge` = `window.Native`, ROM pick and CRC check, freeze report), `RetroArch` (the UDP transport), manifest, icons |
| `tools/` | `build_apk.sh`, `romcheck_apk.py`, `make_source_zip.py`, `mapnames.py` (Dec 4: `export`, `check` and `apply` between `page/maps.js` and `..\Map names.csv`; it checks the font's letters, the ids, duplicates, the "Place-part" form and lists places with one map; it reads Excel's cp1252 and `;` lists; `..\som-dual\tests\mapwidths.py` measures the names), `icon/` (since Dec 3 both apps' icon is `options.py`'s eight Mana Seeds, `--use seeds`; `draw_icon.py` draws the old one, the Rabite, and its letters; `make_icon.py` makes the mipmaps; `options.py` (Dec 3) draws other icons in the same format, a sheet of them, and `--use KEY` writes one over both apps' projects) |

## Build
In WSL, from this folder:
```bash
bash tools/build_apk.sh            # -> ..\Secret of Mana Link X.Y.apk (stamps VERSION into page/app.js and the manifest)
python3 tools/make_source_zip.py   # -> ..\Secret of Mana Link X.Y source.zip
```
- `VERSION` in `linkapp/src/com/jack/somlink/MainActivity.java` is the one source of truth.
- **Signing:**
  - The key is `tools/somlink.keystore`, with its password in `tools/somlink.keystore.pass`. Both were made by the first build on 2026-11-30.
  - Never print or write the password anywhere.
  - Back both up: a new key forces an uninstall.

## Tests
The page is tested from the Dual's folder, on the Dual's desktop driver (bsnes-hd), with the Link's bridge:
- `python3 ../som-dual/tests/page_live.py OUT --link`: no `dual()`, no `vram()`.
- The same without `--link`: as the Dual runs it.

Neither is RetroArch. Since Dec 4 the app's own transport runs in the tests too:
- **`python3 ../som-dual/tests/ralink.py OUT`:** the page through this app's `RetroArch.java`, unchanged (driven by
  `../som-dual/tests/java/RaBridge.java` as `MainActivity.Bridge` calls it), over UDP to a stand-in RetroArch that
  answers from the Dual's driver at real time in the replies the Duo's RetroArch 1.22.2 gives. Linking, play at eight
  saves, how soon changes reach the page, the hot set, FAST_FORWARD, RetroArch gone and back, another game, no content,
  the read mode switching, lost replies. Dec 4: 0 failed.
- **`python3 ../som-dual/tests/playtest.py OUT --java [--drop P]`:** the long play with the page reading through it at
  real time; `--drop 0.05` loses 5% of the stand-in's replies.
- **On the Duo (Dec 3):** Link 0.20 linked to RetroArch (Snes9x, the game loaded) and showed the quiet screen with the
  logo at the title and attract. The game wasn't played under RetroArch (adb can't drive its controls well).
- `READ_CORE_RAM` with RetroAchievements addresses is the call that works there. The current Snes9x refuses `READ_CORE_MEMORY`.
- **Known (Dec 4):** each round waits up to 300 ms for all its replies, so one lost UDP reply stalls it: at 5% lost the
  oldest block the page held was 222 ms old (52 with none lost), and the page still followed the game. It shows after a
  door or a load: the quiet screen can outlast the scene, never more than a third of a second with none lost, up to
  1.3 s at 10-20% lost (`playtest.py --java --drop`; the table in `..\Secret of Mana - playtest 2026-12-04.md`). The app
  talks to RetroArch on 127.0.0.1, where loss should be rare. Not changed.

## How the page works
- **Polling:** every 66 ms the page reads `$0070` (16 bytes), `$00A0` (96), `$0100` (16), and the three characters' `+$000` (64) and `+$180` (99 since 0.13; 96 before); while a ring is open also `$1800` (96) and `$19D0` (16), for the shop card.
  - Every 150 ms: the objects `$E600-$FDFF` (64 + 8 bytes each); in the field and while a scene holds the party, also the
    bag and the gold (`$CC24`, 73) and the orbs used and found (`$CFB0`, 16; 0.14, for Watts's card: until 0.13 only
    `$CFB8`, 8). Until 0.15 only in a scene, so FOUND's bag in play could be a second old (0.16).
  - **Order (0.14):** the once-a-second blocks come first in a poll's list, so a faster block that overlaps one is the one
    kept. Through RetroArch a block asked once a second answers up to a second old, and coming last it overwrote the newer
    bytes (`shopcheck.py --lag` caught Watts's card with the last place's orbs).
  - Every second: `$CC00` (128 since 0.17, with the AI settings; 112 before), the event flags `$CF00` (256: the story, spirits, orbs), `$A24E` (4) and the palette buffer `$0600` (512).
  - **In a fight (0.17, the Link only):** the fight card's monsters' records (64 bytes, and 8 at +`$180`) at every poll,
    and in `N.setHot` with the party's, so RetroArch.java polls them every round (MISS: their dodge lasts 15-26 frames).
  - **After the look jumps (0.17; the sizzle reel's clip 13: "0 GP" and black heroes and monsters on MAP for up to a
    second after CONTINUE):** those once-a-second blocks held the names, the window style, the event flags and the
    palette buffer's sprite rows (`$0700-$07FF`; MAP reads only `$0600`, 256, with the map), and the gold until the bag's
    150 ms read began. So right after a load, CONTINUE or the page's first look, the page drew the last game's (in the
    rig, zeros) for up to a second. Now, once the page's look at the game jumps (`lookAt`, see "The chest card"):
    - they're read at every poll until a whole set has come back in one read since (`coldAt`, `coldNow`; `read()` says
      which blocks came back, since the bag's read marks pages `$CC` and `$CF` fresh too), the Link's 0.7 s after the
      jump, as MAP waits, RetroArch.java answering from a cache it fills about every 300 ms;
    - the objects are read at the next poll (`lastObjs` reset);
    - until then the page stays quiet (`staleNow`, at most 3 s, so a block that never comes back can't hold it), and
      `noteMet` takes no monster's picture (a picture is kept for good, so a black one would stay).
    - The hold is about 0.1 s in the Dual and 0.8 s in the Link (`..\som-dual\tests\foundcheck.py` 7: whenever the page
      isn't quiet after a load, its gold, names and sprite colours are the new game's).
    - **Not for a door** (`loadSeen`: a jump the game then loads through): a door counts as a jump (below), but its
      names, gold and flags don't change, its load is quiet anyway, and the Link's 0.7 s could outlast a short door's load
      (52 frames seen) and blank the page while the party walks on. Its reads are still taken again at once.
    - `..\som-dual\tests\playtest.py` doesn't count this wait as "quiet while the party could move" (up to 2 s): it runs
      the game several times faster than real time, so the Link's 0.8 s spans a few of its checks.
    - `..\som-dual\tests\textfit.py`'s header scenes poke the map with the game free, which the page takes as a jump
      with no load. So the test waits until `info().stale` is false (at most 5 s) before each. Without that wait, the
      header was dropped in 263 scenes, most of them in the Link's mode.
  - RetroArch's reads stop at 1024 bytes a block.
- **State:**
  - **The field:** a map other than 0 and 8, a leader, and the boy in the party.
  - **Quiet** (game name dimmed, FF only): no game, the title, or when the game holds control (`$D9` bit 7), an event runs (`$D0`) or a map loads (`$E4`/`$E6`); since 0.16 also after the look jumps, until the once-a-second blocks are read again (`staleNow`, above). **Not for a door since 0.28** (below).
  - **Doors (0.28 / Dual 0.37; the user, on Dual 0.36: "Exiting and entering an area causes the link screen to flash
    the dim for a second before fixing itself"):**
    - **What the game does (the driver, Dec 4, 18 ways out):**
      - the new map is written 2 frames before the fade begins (`$E6` counting down, 56 frames);
      - the load (13 frames, `$E6` bit 7) moves the party;
      - the fade-in runs with control taken (`$D9` bit 7, `$D0` = 1);
      - control comes back 0-87 frames later as the party walks in;
      - 0.9-2.9 s in all;
      - an edge way out (the Upper Land) takes control first (`$D0` = 1), and the fade starts about 0.4 s later.
    - **What the page shows:**
      - **Until 0.27:** quiet for all of it.
      - **Held (`doorPhase`):** from the first sign in play (the map changed, a load, or `$D0` = 1; no ring, no state
        loaded), the page draws the picture it last drew in play (`heldCv`, copied at the end of every calm
        `drawRun`) above live tabs. This lasts until the load is over, because the reads meanwhile are half the new
        place's.
      - **Live:** after the load, the page draws the new place while the party walks in. The tour waits, as it does
        in a scene.
    - **When it goes quiet as before:**
      - a dialogue (`$D0` above 1) or a ring;
      - no load 1.5 s after the sign, or 0.25 s with the game free (a bare map change: a test's poke, or a state
        loaded in RetroArch);
      - control still taken 3 s after the load;
      - 6 s in all.
    - `info()` has `door`, `doorDrawn` and `heldAt`; `..\som-dual\tests\doorcheck.py` checks it in all three modes. The 0.27
      page fails it at every door: quiet 0.01-0.03 s after the sign.
- **The tabs (0.6, the user's order):** MAP, PARTY, GEAR, SKILL, then FF. MAP in the Link since 0.7, once the ROM is read.
- **PARTY's stats card (0.22, both apps; the user, on Dual 0.28: "When tapping a character card in PARTY tab let's have
  it display their stats (like Strenght, Agility, ETC) AI can be a small grid icon that you tap to set, which brings up
  the current ai card"):** a tap on a hero's column (or row) opens their stats as the game's STAT. screen shows them:
  the name and level, Strength, Agility, Constitution, Intelligence, Wisdom beside Attack, Hit %, Defense, Evade %, Magic
  Def, then Exp. and Next level (the ROM's table less the experience; none at 99). **Since 0.29** the ten stats are in two
  columns wherever they fit so (every screen 250 page px wide or more: the Duo's lower screen, its side panel, the AYN
  Thor's lower screen), and Exp. and Next level beside each other where that pair fits too, else a row each; nothing is
  cut, and a card still taller than its pane fills it and scrolls (`scrollBox`, below). Until 0.28 the card went to one
  column for a long "Next level" figure alone, and on a short pane dropped the experience rows, then the lowest rows:
  on the Thor (a 257 x 224 page) Magic Def and both experience rows were gone. It is bottom-anchored over a dark fill, as the Dual's AI card; a tap anywhere closes it
  (`statsCard`, `sel.kind` `'char'`; `RAM-MAP.md`, "The status screen"). **The AI card now opens from the small grid
  alone** (`aiHit`: a box round it, 27 x 23 on a full column, to the column's right edge, tagged `'ai'`; `sel.kind` `'ai'`).
  Tests: `__som.stats()` (`card`: lines, values, box, two, rows; `cols`: each hero's column), `__som.ai().hits`,
  `__som.set('sel', {kind: 'ai' | 'char', k})`; `..\som-dual\tests\statspage.py`.
- **The cleanup pass (0.23, both apps; the user: "Let's do another cleanup pass. Check text for akward english, touch
  targets, and clarity of hints"):**
  - **The hint:** `hints.js`'s lines said as what to do (36 of 44: "Go to the Grand Palace." for "The Grand Palace."),
    places and order as they were, no `f`, `v` or `to` changed; "the Lofty Mountains" for 39-40. The first page says
    "You are in the right area." and "You are not there yet." (were "You are in this area.", "Not where you are now."), the
    second "N doors away." inside the place (was "from here") and "You can't walk there from here." (was "Not on foot
    from here."). **The header's mark** (the QC pass's 10; gone in 0.25): while there's a hint a framed gold "?"
    followed the place's name (`hintMark`, `HINT_MARK_W` 15), only where the line had room for it (beside 355 of the 377
    names in `Map names.csv` at 9,999 GP; taking its room from the names put 54 on two lines). 0.25 took it out (the
    user: "Remove the question mark with the box near the map anme, the tour explains it well enough without it"): the
    gold name alone marks a hint, and the game screen's tour frames the name and says to tap it. The hint's tap is the
    whole header up to the gear.
  - **Words:** FOUND and the shop's "You have 2. You can carry 4." (was "You carry 2 of 4.", the QC pass's 17), "the most
    you can carry", "You have none."; "Take it to Watts to forge the Sword one level higher."; "equip it from the ring
    menu"; "Everyone in the party can wear it."; Watts's "He asks 1,000 GP. You have 500." and "He can forge it now for
    ..."; the item notes ("Cures poison and other ailments.", "Brings a fallen ally back to life.", "Turns you into a
    Moogle, or back.", "Shrinks you, or brings you back to size."); GEAR's key "Gold names: Watts can forge them now."
    ("Gold:" read as the money); the door warning "Cure LINA before you take a door, or the game may lose them." and its
    short form "Cure LINA first: a door can lose them." (the QC pass's 13: the short form had no reason); the Dual's AI
    card "For when someone else leads.".
  - **The Link's AI card** is an AI card as the Dual's: "LINA's AI", the setting, the charge ("Swings at a full gauge."),
    who plays, the how-to ("To change it: press X, the top button, for an ally's ring menu, and X again for the next
    ally. ..."), over a dark fill (the fight card's names showed through). The weapons and magic are gone from its foot
    (SKILL has them; the QC pass's 12).
  - **SETTINGS:** WINDOWS GREY or BLUE (was GREY WINDOWS ON or OFF; `toggle`'s `vals`, both gold); MAP: UPPER LAYER keeps
    its name: layer 2 is the treetops in the field but the floor and walls in some rooms (Potos's inn), so no plainer name
    is true everywhere (pictures, game art, local: `..\Renders\checks-0.30\upper`). **The start screen:** AT START: ON or
    OFF (was SHOW: ON, which didn't say what it showed), PICK ROM and START narrower to give it room; step 3 "Pick the
    same ROM here, once: the Link reads its names and pictures." The "reads fail" prompt says "memory reads fail".
  - **Touch** (`..\som-dual\tests\targets.py`, new): on the page as 0.22 had it every tap a finger reaches was at least
    48 dp on the Duo's lower screen (2.14 dp a page px) but MAP's way bands (`EXIT_HIT` 16: 34 dp, 17 on the side panel at
    1.08 dp a page px); `EXIT_HIT` is now 24 (51 dp, 26), and at the pane's edge a band's box grows inward instead of
    being cut (a way at the side panel's right edge was 16). The gear's tap fills the header's height to the screen's edge
    (30 x 30 at least). On the side panel every 24-px button is 26 dp: past WCAG's 24, short of Android's 48; the page's
    pixels set that.
  - **The start screen's tour** (the user: "In launcher for DUAL and in setup screen for LINK, we need an app tour like
    xenogears, that highlights the areas and explains the function. If the rom is not loaded yet, have it state it needs
    the rom. After first draft, go through again and cehck for akward english or fragmentated sentences"): as Xenogears
    Link's (2.0.0.10), a card with SKIP (BACK after the first) and NEXT (DONE on the last) and a gold frame (`#ffd23c`)
    round the part it explains, the rest dimmed; the card takes the bigger room above or below it. Eight steps
    (`tourSteps`): WELCOME; steps 1-2 (IN RETROARCH) and 3-4 (IN THE LINK) framed apart, since the four together left
    the card no room on a 224-high screen; the ROM's line (NEEDS YOUR ROM with none or the wrong file, else STATUS);
    PICK ROM; AT START; START (with no ROM: "Pick your ROM first, or the game screen can't show the map or the
    pictures."); TOUR, a new button at the top right that shows it again. It shows by itself the first time the start
    screen does (pref `tourDone`; so also once after the update from 0.22, whose prefs don't have it). `drawTour` resets `hits` and puts its full-screen catch-all in before its buttons.
    The Dual's launcher has its own (`..\som-dual\app\assets\menu\menu.js`, the same way). Tests: `__som.tour()`,
    `__som.tourGo(n)`, `__som.tourSeen()`; `..\som-dual\tests\tourcheck.py`.
  - **Fixed on the way:** `SOM.Plain` has `bar` (`kit.js`): PARTY and MAP threw "kit.bar is not a function" when the
    game ran before a ROM was read (the Link's START without one), found by the romhack check
    (`..\romhacks\SoMPlus 2.1 compatibility.md`).
  - Tests: `__som.hits()` (every tap box of the last frame: x, y, w, h, its label, its order), `__som.tw(s)`,
    `__som.drawn().hintMark` (until 0.24); each `hit()` takes a label.
- **The game screen's tour (0.24, both apps; the user: "We need the tutorial to cover link screen functions as well,
  like showing where to tap fr hint, ai grid, stats, shop helper, items, etc"):** the start screen's tour on the game
  screen (`runSteps`, `drawRunTour`; the drawing and the card's place shared with it: `tourClamp`, `tourPlace`,
  `tourPaint`). The tabs change as it goes (`runPrep`), and the frame goes round the thing to tap: the place's name
  (STORY HINT), MAP's tab, a way's band (WAYS OUT), LIVES HERE's tab, the leader's column (STATS), an ally's AI grid
  (AI: the Dual's words say a tap on a square sets it, the Link's that its card says how), GEAR's table (WEAPON ORBS)
  and ITEMS (only where GEAR draws the bag: `bagShows`, from `gearPlan`, GEAR's layout drawing nothing; a 256-wide pane,
  the Thor's lower screen, has no room for it, before the tour too), SKILL's tab, FF and the gear (SETTINGS); IN A
  FIGHT, IN A SHOP and FOUND are told without a frame. Where
  the card can't sit clear of the part (above, below, or since 0.24 beside it, 118 wide at least) it frames the step's
  tab instead (`fb`); a way inside the same place has no tap box, so WAYS OUT frames MAP's tab there. It shows once by
  itself (pref `runTourDone`), the first time the field is calm (`runCalm`: no fight card, no ring, no shop or FOUND
  card), and waits through a scene (`runFull`: the screen's parts drawn this frame); TOUR beside SETTINGS' title shows
  it again; the tab the player had comes back at the end; Escape (Back) ends it. Where each part is: `runBox`, filled as
  the screen is drawn. The start screen's TOUR step and the Dual launcher's last step (THE LINK SCREEN) point to it.
  Tests: `__som.runTour()`, `runTourGo(n)`, `runTourSeen()`, `runTourReset()` (as never seen); `..\som-dual\tests\
  runtour.py`. The tests' mocks mark it seen (`page_live_server.py`'s MOCK, `page_live.py`, the sizzle rig), or it would
  cover every test's screen; `Server(tour=True)` leaves it unseen. **The editing pass** (the user: "After inital tour
  pass, do another editting one, checking for awkward english or confusing sentences"), on all three tours: "zoom in or
  out" for a tap that goes round three zooms; "as the game's status screen shows them"; "open the grid" said of a grid;
  "counts the orbs, and how many Watts has forged"; "what armor would change" (read as "which armor"); MISS "when a hit
  does nothing" (now: a miss the game doesn't show); "the gear" next to the GEAR tab (now "this button"); "This shows
  this tour"; "It shows the first time" (read as the screen showing); "has reached RetroArch"; the Dual's wrong-ROM step
  now as the Link's.
- **The fight card see-through (0.24, both apps; the user: "enemy health bars currently have black backgrounds. Let's
  make them somewhat transparent instead like how the ingame text boxes are handled, just a little darker so it can be
  clearly seen"):** its windows were near-opaque, `rgba(36,36,42,0.97)` and the boss's `rgba(96,16,24,0.97)`; now the
  theme's `foe` and `boss` fills (`kit.js` THEMES, `SOM.themeFill`), a step darker than the windows and at 0.76-0.78,
  so MAP shows through over the map's top. `kit.box` takes `[top, bottom]` as its fill. The bars' own dark wells are
  as they were.
- **FF in the Dual (0.22):** lit from `N.ff(3)` at every drawing, since the Dual's FAST key and combo toggle the same
  fast-forward (Dual 0.29). The Link's FF still says only what its own taps did (RetroArch keeps its own).
- **PARTY:** three columns on a wide pane (rows on a narrow one). Each has HP and MP with bars, the level, and a note: DOWN, a status, LEFT BEHIND (an AI ally off the screen), PLAYER 2/3, or LEADS. Under them: the spell closest to its next level (what Watts can forge was here until 0.10; since 0.11 it is on GEAR). 0.11: each column's name and picture 3 px lower (the name 11 down, the picture 9), clear of the frame's drawn edge, which is 7 deep (the user: "The name's need moved down a few pixels as well as the sprites so they don't touch the borders"). The compact column stays 67 high (70 left a three-monster fight card on the Duo's lower screen without its pictures): its name 2 lower (9 down), HP and its bar 1. (LIVES HERE was here in 0.8 only; since 0.9 it is a tab on MAP.) In a fight the fight card takes that room, under the columns; where the monsters (with their pictures, in the Dual) don't all fit under the full columns, the columns go compact (67 high: no hero picture, the name and level on a line, MP in words).
- **GEAR (0.6):** Watts's side: each weapon kind forged so far and its orbs found (`$CFB8`, forged `$CFB0`; gold where he can forge now). The bag beside it or under it: by name where every name fits, else the ring's icons with counts. 0.9: headed WEAPON ORBS, and "Gold: Watts can forge it now." under the bag while a name is gold; the bag stays beside the table at two icons across. 0.11 (the user: "Move orb message from party to gear tab"): PARTY's orb message is GEAR's foot, "Watts can forge: Sword, Boomerang" in gold (the key alone where the kinds don't fit, "No orbs waiting for Watts." in grey when none are), in its own window. `orbForms` gives the message's forms that fit, longest first; `plan` lays out each in turn, the pane's width under the table and the bag first, then under the table alone (the bag beside), and takes the first where the table (rows 12 at least), the bag and the message all fit; it never costs the bag its window. None fits: GEAR as 0.10 drew it, no message. The table's columns are 5 and 4 apart (7 and 6) and an icon's last gap isn't counted, so on the Duo's lower screen the bag has three icons across and the message fits.
- **SKILL (0.6):** each character's level with each weapon kind (with the % to the next where there's room; gold or grey at the cap the forging sets), and the girl's and the sprite's level with each spirit found. 0.9: the columns are headed by the heroes' faces, the name or its letter before the ROM is read. 0.11 (the user: "Heads are cut off, just shows the character's hair"): each still picture's whole head down to the chin and its full width (`sprite.js` STILLS `head`: the boy 15 x 16, the girl 16 x 17, the sprite 20 x 16 with his pigtails), 10 down so it clears the frame's drawn edge; the head row is 17 high, so the rows start 7 lower than 0.10's. `colHeads` centres each over its column and moves them apart to a 1-px gap, narrowing them alike only where they can't all fit (not at the Duo's sizes). **The spirits had (fixed Dec 4, in
  Link 0.26 / Dual 0.35):** `S.spirit(s)` reads `$CFA8 + SPIRIT_FLAG[s]`: the flags are Gnome, Undine,
  Salamando, Sylphid, Lumina, Shade, Luna, Dryad, not the levels' order, so until then the MAGIC rows for Luna, Dryad,
  Shade and Lumina (and PARTY's "closest to its next level" line) took the wrong spirit as had until the party had all
  eight; at the Empire, Dryad had and Shade not (`RAM-MAP.md`, "Casting by presses").
  - **The AYN Thor's lower screen (0.29; the user: "So on Ayn Thor bottom screen, the magic levels in SKILL tab don't
    show and you can't scroll down. Same with stats pop-up", then, with a picture of the Duo's SKILL: "Should be like
    this with two panels, just scrollable if it doesn't fit"):** the Thor's lower screen is a 257 x 224 page (826 x 720
    CSS in the tests), its pane 170 high (158 with a two-line header, 114-139 with the door warning). Until 0.28 a pane
    under 270 wide always put MAGIC under WEAPON, two 131-152-px windows, so MAGIC was drawn under the tabs, with no way
    to reach it. Now: side by side from 270 wide as before (the Duo's lower screen, 299); under that, one over the other
    where both fit down at rows of 12 (the side panel, 379 high); else side by side at the width every face needs whole
    (`skillNeedW`: 298 with the three heroes, 290 with the boy alone), the pane scrolling across (41 px on the Thor),
    and down too where it is shorter than the windows (139 at rows of 12). `drawnLog.skill`, `__som.scroll()`.
  - **Bars and tabs (0.30 / Dual 0.41).** The user, asked when the % to the next level shows (on the Duo it never did:
    a window 143 wide, the % needing 213): "Do it stacked with a vertical scroll. Would that be better to see the
    percentage?", then "Make it if WEAPON or MAGIC card is tapped, it pops up all of them with little progress bars
    kinda of like deathblows in Xenogeras", "Text needs moved dwn 3 pixels from face sprite", "the Level numeral needs to
    be more distinct. Maybe a different color of the percentage not as close", "Maybe instead of vertical scroll we do
    tabs on the top like Xenogears does for some of its bigger tabs. As long as one card fits completely on a thor
    screen with the upper tabs that switch between WEAPON or MAGIC", "Don't shade alt hero columns", and "So SKILL
    would get WEAPON AND MAGIC tab on top and you select with one". So:
    - **Each window (`skillWin`)** lists every weapon kind (or spirit) and, per hero, the level (white; gold or grey
      at the forging's cap; a spirit's 8 green), a bar of the way to the next (`kit.bar`, 7 high: light blue, gold or
      grey at the cap, green and full at 8) and the % in light blue (`'b'`) 2 px after the bar, then at least 6 px
      (`SKILL_CELL_GAP`) before the next hero's level. The % goes only beside a bar `SKILL_MIN_BAR` (8) long or more:
      on the Thor's WEAPON the bars are 12, on the side panel's 11, the Duo's 26, MAGIC's 40 and more. Each face is
      centred over its hero's cell; the first row is 3 px further under the faces than in 0.29 (`skillEx`).
    - **The layout (`skillPane`):** WEAPON and MAGIC are tabs at the pane's top on every screen (`skillTab`), one list
      at a time: each tab half the window's width, 2 apart, 24 high, its name in its middle, lit as a tab button is
      (the user: "Weapon and magic tab should stretch the whole width, with the text inside centered align"; a build
      before had them 72 wide at the left), the window over their foot by 5. It fits whole on the Duo's
      lower screen, the Thor's, 256 x 224 and a 490-wide page at rows of 13 (12 under a two-line header: the pane 158,
      the window 134), and the side panel at rows of 15. With the door warning's strip the window scrolls under the
      tabs (`scrollBox`).
    - **Built and dropped on the way:** the stacked windows scrolling down (with the % in the table); a card of bars
      opened by a tap on a window (the windows show the bars now, so it went); tabs only where both lists didn't fit,
      both shown on the side panel; the % right-aligned with 3 px before the next level (it read with the next hero's
      level), and a shade on every other hero's column.
    - **Light blue on the windows** (the user: "Cehck readibility of the light blue when its on the blue window color
      option"): sampled from the canvas behind each % (`skillshot.py`, scratch), WCAG's ratio for `#88b8f8` is 5.3-7.6
      on the blue windows and 4.0-6.6 on the grey (white: 10.2-14.7 and 7.7-12.7); the letters' shaded rows 6-8 are
      3.4-4.9 and 2.6-4.3. So it reads better on blue than on grey; not changed.
    - Tests: `drawnLog.skill` (`tab`, `tabs`, `wins`: the window's box, rows and cells with their bars),
      `__som.set('skillTab', 'magic')`; `..\som-dual\tests\thorfit.py`.
- **Scrolling views (0.29, `scrollBox`):** the page's first drag-scrolled content outside MAP: SKILL and the stats card
  where they don't fit (SKILL, since 0.30, only under the door warning's strip: its tabs fit it elsewhere). `draw()` draws the whole content as if the view were that big, translated and clipped to the
  view; a finger's drag moves it (a tap still taps), a mouse's wheel turns it (across where it scrolls only across). The
  taps `draw()` makes move with it and are cut to the view (Portrait of Ruin Dual's lesson: a whole box past the view
  takes taps from the tabs), and dragging on one scrolls; under them a tap box over the view (`'skill scroll'`) holds the
  drag. A view not drawn the frame before starts at its top left, so SKILL opens at its left again after another tab.
  Gold marks 2 px thick in dark tracks at the view's right and bottom edges say where it is. `drawnLog.scrolls`;
  `..\som-dual\tests\thorfit.py`.
- **Letters (0.9, `kit.js step`):** tight text trims each glyph's empty columns on both sides with a 2 px gap, and a space is 4 px (0.8 trimmed the right only: "Chob in Hood", "firstroom").
- **Text in windows (0.6, `../som-dual/tests/textfit.py`):** the game's letters are 12 rows (capitals 9) and its window frames 8 px a side, so a window's first line is 7-8 down, a line every 13, the window 14 + 13 n high; buttons and one-line rows 24 high. A name with no room is cut with `...` (`fit`). The header goes to two lines (42 high) when the place doesn't fit beside the gold. The door warning has its own strip over the tabs.
- **MAP:** built from WRAM (both layers' maps and metatiles, read as whole 1 KB blocks since 0.7), the tiles, and the palette buffer (read with the map since 0.3: the once-a-second read held the last place's colours).
  - **The tiles:** the Dual's from video memory. **The Link's (0.7)** from the player's ROM as the game loads them
    (`rom.js bgTiles`: the map header's graphics set, `$C1:F5CE` and `$C1:F413`'s records; `RAM-MAP.md`, "The field's
    tiles"), cached per set, with the animated tiles as they stand from WRAM (`rom.js animate`: the strip's slots at
    `$7F:8000`, frames from the ROM; the tile slots at `$7F:8200`, frames from bank `$7F`, or their first frame while the
    frame now hasn't been read).
  - **The Link's reads:** RetroArch answers what was asked a round later (about 300 ms) and keeps it 3 s, so a build waits
    until its blocks have been asked for over 0.7 s and read in the last 0.7 s (not the last place's, still in RetroArch's
    cache). Meanwhile MAP says "Reading the map", or keeps the same place's last picture.
  - **Composition (0.3), as the PPU does it:**
    - layer `$C8` is BG1 and `$CA` is BG2, each at its own camera (`$A8/$AA`, `$AC/$AE`);
    - front to back BG1 high, BG2 high, BG1 low, BG2 low;
    - main and sub screens and colour maths: the Dual's `io(100)` (TM TS CGWSEL CGADSUB fixed); the Link's from the game's
      own copies at `$21` (TM), `$22` (TS), `$23` (CGADSUB), with CGWSEL 2 and the fixed colour 0 (equal to `io(100)` at all
      41 test states); an empty sub-screen pixel is the fixed colour;
    - a blended BG2 that drifts against BG1 (the Haunted Forest's mist) is left out. **0.10 (`l2Watch`):** layer 2
      counts as apart only when two polls running find its camera off layer 1's, and as with it again after two more;
      one poll's difference is ignored. The Dual 0.10 could read in the middle of a frame, between the game's writes of
      the two cameras, and MAP then left out the sword room's water (the user: "mini-map is still messed up in mana
      sword room. Missing trees and water is red"). A build is made again when the decision changes.
      `..\som-dual\tests\torncheck.py` serves a stray camera every other poll.
  - **Checked against the game's picture:** 95.6% agree on average over 31 states, the Dual and the Link alike, state for
    state (`..\som-dual\tests\mapcheck.py`, with `--link` for the Link: it also checks the page's tiles against video
    memory, at most 8 differing).
  - **Rebuilt** on a new place (again a second later) and every 5 s. Drag it, and tap to change the zoom (off the ways to
    other places: a tap there names the place, below).
  - **Marks (0.9):** every way off (`hint.exits`) filled light blue, edged where the band ends; the Crystal Orbs the
    records hold now as blue diamonds; the party as the game draws them, 14 px over their position (`RAM-MAP.md`), the
    leader with a gold point over the head.
    - **A record's way (0.21):** `hint.exits` gives each record way its object (`{x, y, obj}`). MAP draws one only for a
      person or object (obj `>= 0x80`) or the Crystal Orb, not for a monster: every boss's record has an event (its
      fall) that moves the party, and 0.20 drew a light blue square at the boss's start tile (seen on the Duo in the
      Mantis Ant's room). The hint's route still counts a monster's fall as a way. In the ROM 41 record ways are
      monsters' and 22 people's. `drawn().mapWays` (tests).
    - **A freed slot (0.21):** an actor slot with +`$00` = 0 has been freed by the game and isn't drawn on MAP or counted
      on the fight card. An opened chest's slot keeps species `$EA` and its place, and 0.20 drew a gold square there
      (seen on the Duo, beside the party after a load). A scan of every test state, walked about with swings, found no slot
      the page would show with +`$00` = 0 but opened chests.
      `..\som-dual\tests\markcheck.py [--link]`.
  - **Place names on a tap (0.20; the user: "hide location name on the mini map unless transition area is tapped"):** a
    way to another place (its cells within 24 px of one another, one per group) has a tap box over its band, at least 16
    px a side (`EXIT_HIT`; a door is 4 px at 1/4x), inside the pane under the fight card. A tap shows that one name
    (`exitOpen`), at any zoom; a tap on the band or on the name again hides it, another band's tap shows only its own, and
    another map drops it. The map drags from a band as from anywhere, and a tap off the bands changes the zoom as before.
    The name is placed as 0.9-0.19 placed every name (beside the band, out from the map's middle, inside the pane, clear
    of the fight card and LIVES HERE), clear of the party where it can be, else over them, and drawn over the party and the
    monsters. A way within the same place (a house's door in a town) has no name and no tap box. 0.9-0.19 named every way
    from zoom 1/2 in. Tests: `__som.exits()` (the bands' tap boxes, the open one, the name as drawn, the zoom),
    `__som.hitAt(x, y)` (a band's key, `name`, `zoom` or `other`), `__som.set('exit', key)`;
    `..\som-dual\tests\exitpage.py [--link]`.
  - **People and monsters (0.17; the user, on Dual 0.16: "NPC and enemies sprites flash in and out on mini-map. Either
    have static npcs or don't display them. For enemies we need a fix"):** people aren't drawn. A monster is its kind's
    still picture (the fight card's and LIVES HERE's, `pics`), at its feet as the pose it was taken from stood
    (`picFoot`, kept with the pictures as `soml.picFoot`), in the Dual once taken; else (the Link, or not taken yet) a red
    mark, a boss bigger; a chest gold (a dropped one, species `$EA`, too), an orb blue. 0.9-0.16 drew each one's pose of
    the moment from its pieces, with the tiles from video memory read at another moment: a pose whose tiles had gone drew
    as nothing. `..\som-dual\tests\mapsteady.py [--link]`.
  - **Zoom (0.17; the user: "Retrun player sprite to normal size in x1 map. have 1/2x zoom the default"):** MAP opens at
    1/2x; a tap goes on 1/2x, 1/4x, 1x. The party is drawn at the map's own size, at 1x their pictures' own (0.8-0.16: half
    size at most, `PARTY_Z`, after "Shrink the player sprite on map"). At zoom 0.25, squares.
  - **MISS (0.17):** over a monster whose hit did nothing, rising; see "MISS" below.
  - **The camera (0.9):** while the fight card covers MAP's top, the view is the pane under it (`cam.cov`, eased), so the
    leader is never under the card, even at a map's top edge.
  - **LIVES HERE (0.9, Xenogears Link's way; the user: "Lives here should be like Xenogears, with a box tab on the
    mini-map, that pops out a card with the list"):** a small window at MAP's top left (under the fight card in a
    fight), 27 high: the first monster's picture (a met one first; the Link, or before any is met: a small red monster)
    and how many kinds live here. A tap opens the card beside it, a tap on the card (or the tab) closes it.
    - **Who:** the monsters this map's records hold now (then the place's other maps; bosses left out), met ones bright
      and the rest dim (pref `met`).
    - **The card:** LIVES HERE in gold, then a row each. The tab and the card are see-through as the fight card is, in
      the theme's `foe` fill (`livesFill()`, Link 0.25 / Dual 0.32; the user: "The lives here and the corresponding list
      also needs the HP bar trasnparency"); until then both were opaque (`LIVES_FILL` `#24242a`) because the theme's
      lighter window fill showed MAP's marks through too much. In the Dual, rows 26 high with the monster's picture once it has been taken (`soml.pics`; since 0.11
      facing down where it can be, and the fight card's too; dimmed while not met); where not every row fits that way (a fight, a short pane), names only, 13 a row; what
      still doesn't fit ends "and N more".
    - **Tests:** `__som.set('lives', true)` opens it; `textfit.py` checks it at every state ("map lives").
- **Sprites (0.3, `sprite.js`):**
  - **Where they come from:** an actor's pieces at +$83 (count) / +$90 (dx, dy, tile, attr), 16 x 16 each.
  - **Heroes:** tiles from the ROM pools (boy and girl `0x150000`, the sprite `0x160000`) through the pose table at `$0C00 + 0x20 k`. Read in both apps.
  - **Monsters:** tiles from video memory at byte `$C000` (Dual only).
  - **Colours:** the sprite rows of the palette buffer.
  - **Only MAP draws the pose now (0.11).** The user, Dec 2, on Dual 0.10: "Sprite on party screen should be frozen not
    moving with character. Same with enemies in list, hp bars enemy sprites, and the head in the skill panel", then
    "Check the in-game stat menu. it has a frozen sprite there". So:
    - **Heroes (PARTY, SKILL's heads): `still(k)`,** as the game's own status screen draws them: each pool's first frame
      at a fixed place in the ROM, coloured from the ROM at `0x81F00 + 30 k` (`RAM-MAP.md`, "The heroes' still
      pictures"). The boy's and the girl's equal the status screen pixel for pixel (`freezecheck.py`); the sprite's
      status screen wasn't reached, so his is his first frame, the field's standing-facing-down pose. The same in both
      apps, made once.
    - **Monsters and bosses (the fight card, LIVES HERE): one picture a kind** (`pics`, `noteMet`), taken when the
      monster has been on the screen a second and faces down (the record's +$10 = 1), or after 4 s facing any way, and
      kept (`soml.pics`, with 0.9's pictures). The card shows no picture before then. Dual only (video memory).
    - **Tests:** `__som.still(k)` (k < 3 a hero's still, else kind k - 3's picture), `__som.drawn()` (where each still
      was drawn last), `__som.kinds()`; `..\som-dual\tests\freezecheck.py [--link]`.
- **The chest card (0.3):**
  - **When:** while a scene holds the party (`$D0`), the bag is compared with the bag in play. Any gain (an item, an orb, a weapon, a piece of equipment, gold) shows on a FOUND card, unless gold fell, which means a shop.
  - **The bag in play (0.16; found filming the sizzle reel):** taken only from a read made since the page's look at the
    game last jumped (`lookAt`). A scene with no bag in play known finds nothing. Until 0.15 the bag was read once a
    second, so for up to a second after a load or CONTINUE (or the page's first look) the bag in play was the last
    game's, and a scene then listed the whole bag.
    - **What counts as a jump (`poll`):** the page's first look; a game started, or the field back; another map reached
      while the poll before wasn't held (a state loaded elsewhere; also every door: the game writes the new map 2 frames
      before its loading flags, seen on the driver, and the load that follows outlasts the reads); the whole party more
      than 8 tiles from the last poll on the same map with the game free both times (`partyJumped`: a state loaded onto
      the same map somewhere else, which RetroArch doesn't report; a bot's walks, swings and hero changes at every test
      state, ALLIES KEEP UP on and off, 45,600 polls, never tripped it); a state loaded in the Dual (`N.loads()`,
      counted by `MainActivity.stateLoad`).
    - The Link waits 0.7 s more, as MAP does, for RetroArch's cache.
    - **Not covered:** in the Link, a RetroArch state load onto the same map with the party within 8 tiles of where it
      stood, straight into a scene (RetroArch says nothing of a load); `..\som-dual\tests\foundcheck.py` 3 notes it in
      the Link's mode, and 8 checks a load with the party elsewhere.
  - **Where it shows (0.16):** over the tab the player was on, dimmed above the tabs (`drawRun`'s `chest`), with no
    logo; the tabs stay bright. Until 0.15 it showed over the quiet screen. A shop's card and every other scene keep
    the quiet screen. `info().chest` says which; `..\som-dual\tests\foundcheck.py` checks both.
  - **Equipment (0.16):** counted by piece (`$CC24`/`$CC30`/`$CC3C`, e in bits 0-5, `RAM-MAP.md`, "Shops"), so the card
    names it: its ring icon, name and kind (as the shop card's), "Gives 3 defense, 5% evade, 2 magic defense." from its
    record, and who of the party can wear it. Until 0.15 the card said only "Armor" (the game's own banner: "Quill Cap!").
  - **Item icons:** from the ROM. Tiles at `0x12BEE0 + 96 id`, three bytes a row, code 7 clear; colours at `0x12CE32 + 10 set`, where set is the id, but 16 for the Barrel. Since 0.14 through the ring's own pair table (the same pictures; "Ring icons", `RAM-MAP.md`).
- **The shop card (0.13; the user, on Dual 0.16: "let's make a shop helper, that lists the item description when the
  item is highlighted in the shop. I noticed in Neko's shop the items aren't described"):** a shop is a ring, and the
  game names the one at its top and its price only. While a shop's ring is open (`$7D` = 1 and `$1847` 1 or 2, or 3 at
  Watts's since 0.14;
  `RAM-MAP.md`, "Shops") the quiet screen shows a card for the one at the top (`$19D3`), without the logo:
  - **an item:** its ring icon and name, what it does (`ITEM_NOTE`, our words, as FOUND's), and how many you carry of 4;
  - **equipment:** its name and kind (Helmet, Armor, Armlet), a table of what it gives (Def, Evade, M.Def, from the
    ROM's record `0x103ED0 + 10 e`), and a row for each of the party: what wearing it would change against what they wear
    now (an arrow and the amount, gold up, red down, grey 0), or "can't wear it", or "wears it now";
  - **at Neko's, to buy:** "Neko charges double." (the game doubles his prices).
  - **Ring icons (0.14; the user, Dec 3: "Search for icons for armor"):** every card has the thing's ring icon beside its
    name, from the ROM as the ring draws it (`ringIcon`: tiles `0x128400 + 96 k`, colours `0x12C900 + 10 p`, the pair
    from the table at `0x18FD60`; `RAM-MAP.md`, "Ring icons"). FOUND's item icons come from the same table.
  - **Watts's forge (0.14; the user: "check Watt"):** his ring is the same code (`$1847` = 3; `RAM-MAP.md`, "Watts's
    forge"). The card: the weapon at the top (its name from `0xA9ADB`, its kind, its icon, grey as the ring draws it
    when there's no orb), the next level's name and icon ("Level 4: EXCALIBUR"), "Orbs for it: N found, N used.", then
    whether he can forge it now, by the game's checks in its order: "He can forge it now, for 1,600 GP." (gold), "He
    asks 400 GP: you have 300." (red: the game says so only after "Okay?"), "He needs another orb for it." ("an orb"
    when none was found) or "Forged as far as it goes."; and who holds it. Checked against his window at two forges
    (`..\som-dual\tests\gamelink.py`: the game's frame over the page) and through a real forge (`shopcheck.py`).
  - **Reads:** `$1800` (96) and `$19D0` (16) at every poll while `$7D` = 1; each character's +`$180` read is 99 bytes
    (the worn equipment at +`$1E0`-`$1E2`).
  - **FOUND:** not in a ring, nor for 3 s after a shop's (a sale's gold read as a find, the page being quiet there).
  - **Tests:** `__som.shop()` (the item now, and the card as drawn), `__som.icon(k, p, grey)` (a ring icon's RGBA);
    `..\som-dual\tests\shopcheck.py [--link] [--lag]`, `textfit.py` ("shop ..." scenes), `gamelink.py` (the game and the
    page in one picture); the states from `..\som-dual\tests\make_shop_states.py` (Watts's too since 0.14; `watts` makes
    only those).
- **Theme (0.3):** `kit.js` THEMES grey (default) and blue; the GREY WINDOWS setting; the Dual's menus follow it. 0.11: grey's backdrop is a dark grey, `#36363e` to `#26262c` (it went to near black, `#0c0c10`; the user: "In grey mode, background should be a darker grey not black").
- **The quiet screen's logo (0.13, both apps; the user, on Dual 0.16: "Logo still isn't showing in dimmed scene"):**
  built from the ROM (`rom.js unpack` and `titleLogo`; `RAM-MAP.md`, "The game's packed data, and the title logo"), so
  it is there from the first frame, without the title having shown. 0.3-0.12 had it in the Dual only, cut from the title
  screen (`files/logo.png`, `N.logo()`), which the launcher's CONTINUE skips; that cut is now the fallback.
  `..\som-dual\tests\logocheck.py` checks it pixel by pixel against the title, in both modes.
- **Settings (0.7):** with MAP the Link has five toggles (MAP: UPPER LAYER joined them); where a row each would run the
  version off a 224-high screen, BACK sits beside the last button (START SCREEN). The Dual's sheet is as before.
- **The fight card:** monsters on or near the screen with HP, a big bar for a boss. It's kept 2 s after the last is seen, and cleared on a map change. In the Dual each row has its kind's still picture (0.11; before, the pose now).
  - **Where the host draws HP itself (0.31 / Dual 0.43; the user: "If floating HP bars are enabled, have the LINK
    screen hp bars hidden for enemies so should be : Once hurt (Default), Always, Link Panel, and Off"):** the Dual's
    pause menu has ENEMY HP, and `N.enemyHp()` gives it ('hurt', 'always', 'link' or 'off'), asked at every poll
    (`hpWhere`). Where the bridge has it (`HP_HOST`), the card shows only with 'link' (`fightOnPage`): ONCE HURT and
    ALWAYS draw bars over the monsters on the game screen and a box for each boss, OFF shows none. SETTINGS' MONSTER HP
    CARDS row is left out there (the pause menu says it), and the tour's IN A FIGHT says where HP shows in each case.
    MISS still shows over the monsters on MAP, and on the card where the card is drawn. The Link (no `enemyHp`) keeps its MONSTER HP
    CARDS toggle as before. `__som.drawn().fightAt` (when the card was last drawn); `..\som-dual\tests\hppage.py`.
- **MISS (0.17, both apps; the user, on Dual 0.20: "Let's also work on a visual for when you miss. Right now you can hit
  an enemy but do no damage because you "missed" a roll. its one of the major complaints"):** the game shows nothing when
  its hit roll fails. The page shows MISS in light blue for 1 s on the fight card's row (before the HP, the name cut for
  it if need be), on the boss's card, and over the monster on MAP (rising 6 px, on a dark strip; where two monsters' would overlap, the later goes up over the
  first, 13 px at a time). `app.js missWatch`:
  - **The Dual:** the core's misses, found the frame they happen (`N.misses()`, "seq,k,kind,frames ago;..."; SHOW
    MISSES in the Dual's menu turns them off, on the top screen and here alike).
  - **The Link:** the monster's dodge read from its record (+`$011` to `$8C`-`$8F`, which lasts 15-26 frames; HP the
    same as the poll before). While the fight card is up, its monsters' records (64 bytes and +`$180`, 8) are read at
    every poll and given to `N.setHot`, so RetroArch.java polls them every round, not every 300 ms. Misses the monster
    doesn't dodge (a hit for 0, or one the game takes within a frame with no reaction) the Link can't see.
  - `RAM-MAP.md`, "A hit that does nothing"; `..\som-dual\tests\misspage.py` (the Dual's mode, the Link's, and the
    Link's as RetroArch paces it).
- **PARTY's AI (0.17, both apps; the user, on Dual 0.20: "The other is ai. Have it so on party tab there is an ai button
  that shows what they are currently set to , and points you to open the menu to change it. Maybe can be a seperate
  button or what shows up when you tap the party member's card"):** each full column (and each row on a narrow pane) has
  the game's ACT. grid in small at the level's height, right: 4 x 4 cells of 2 px, 13 px across, laid out as the game's
  (across Attack to Guard, down Approach to Keep Away), the hero's cell gold (`$CC7A + k`; `RAM-MAP.md`, "The AI
  settings"). 3-px cells touched a two-digit level on the Duo's 95-px columns. On the compact column (a fight on a low
  pane) it sits right of the HP, the bar short of it; on a row, right of the bars. A tap on the grid (since 0.22; until 0.21 on the column, which now opens the stats card) opens its card, which now leads with the AI: the setting in words
  ("AI: Mostly attacks, keeps back."), the charge (`$CC7D + k`: "Charges to level 2 before a swing." or "Swings at a full
  gauge, no charge."), who plays them where it isn't the AI, and how to change it in the game (X, the top button, for an
  ally's ring menu, X again for the next; Y, the left one, for your own; Up to the ring with EQUIP; ACT.), the grid
  bigger beside the first lines. Then the weapons and the magic where the pane has room (SKILL has them all). `$CC00`
  is read as 128 bytes (112 before) to take the settings in with the names, once a second.
  - **In the Dual the card is the grid itself, and a tap sets it (Dual 0.21; the user: "In DUAL only, can we have just
    the grid on click, removing weapon text. HAve it so you can tap and change the gai gird right there"):** where
    `N.aiSet` is there (`AI_SET`), `aiCard` draws the name ("LINA's AI"), the grid big (cells up to 28 px, at least 6;
    21-28 at the Duo's sizes) with APPROACH over it, KEEP AWAY under it, ATTACK left and GUARD right, the setting in
    words, and for the leader "For when another leads." (the cell changes how the AI plays them, and their stats only
    while the AI plays them) or "Player N plays NAME now."; no weapons, magic or how-to. A tap on a cell calls
    `N.aiSet(k, cell)` and shows it gold at once (`aiTap`, held until the page reads it back from `$CC7A`, or 4 s); a
    tap anywhere else closes the card. The core makes the change as the game's ACT. screen does (`RAM-MAP.md`, "The AI
    settings"; `..\som-dual\native\somfix.inc aiFrame`), at the field's next safe frame end: a tap made in a scene,
    a talk or with the ring open waits until the party is back in the player's hands, and a state load drops it. The
    Link (no `N.aiSet`: RetroArch's network commands can't call the game's code) keeps the text card above.
    `__som.ai()` also gives `tapped` and `canSet`, and `card.cells` (each cell's box) on the grid card.
    `..\som-dual\tests\aipage.py`; `..\som-dual\tests\aicheck.py` for the core.
- **TAP TO CAST (Dec 4; on in Dual 0.35 and 0.36, off in the Link; the user: "see if we can add tap to cast magic in the link part
  of DUAL", then "Show a render of it with tap markers", then "Find the MP cost table, then make a short clip in renders
  of its functioning. I'll decide if we roll it into the main app after that", then "Build it into the Dual and install
  on Retroid"):** where the host has `N.castSpell` (`CAST`, the Dual's mode only: the Dual's core presses the game's
  ring, `..\som-dual\native\somfix.inc`; the Link has no such call, as RetroArch's network commands can't press the
  game's buttons, so it shows nothing), the girl's and the sprite's
  columns (and rows) have CAST in gold at the right of the MP line, the MP's words then the figures alone ("23/42", as
  HP's: "MP 23/42" and CAST don't both fit a 95-px column). Its tap (the MP bar and line, after the column's own, before
  the AI grid's) opens `castCard`: "LINA's MAGIC" and the MP, her seven spirits as buttons, always in the same places
  (the girl no Shade, the sprite no Lumina; the ones the party hasn't found yet (S.spirit) grey, their tap doing
  nothing, the user: "Show all, greyed"; each its name's width, in the fewest rows that hold them, split as evenly as can
  be so none sits alone stretched across a row: 3 and 4 on the Duo's lower screen, 2, 2 and 3 on the side panel; the
  chosen one lit and kept per hero), and that spirit's three spells (`SPELLS`, the ROM's list at `0xA98E1`, title-cased; `spellIndex`) with their
  MP cost, grey with the cost red where the MP is short. The costs and who each spell is for come from the player's ROM
  (`castInfo`: the spells' 64-byte records at `0x102AC0 + 64 n`, the cost at +`$1F`, the targets at +`$18`;
  `RAM-MAP.md`, "The spells' records"), read again with each ROM. Mana Magic (+`$18` bit 6) isn't listed (it isn't on
  the game's ring), and Revivifier (+`$1E` bit 7) lists only heroes at 0 HP. A spell opens `castTargetCard`: "Cure Water on:", the party
  with their HP or the monsters near with theirs, and THE WHOLE PARTY / ALL THE MONSTERS where the game offers
  All (two columns, row by row, where one doesn't fit), BACK. **The monsters are the last reading's** (`fight.now`,
  0.27): until 0.26 the card listed the fight card's kept list (`fight.list`, emptied only by another map), and on the
  Duo with Dual 0.35 it offered a monster the allies had killed; the core gave up ("the target not in the game's list")
  and the column said CAN'T CAST. "No monsters near." when none are. `runCalm` (the game screen's tour waits for a calm
  field) now asks whether the fight card is up (`fight.until`), not whether the kept list has anything. If the MP falls below the cost with the targets open (a
  hit, another cast) the card goes back to the spells, where it shows short, and a target's tap reads the MP again
  before it sends anything. A target calls `N.castSpell(k, flag, place, record or -1)` (`castGo`). Each hero's column
  says what came of their own tap (`castBy`, so the girl's refused tap leaves the sprite's CASTING alone): CAN'T CAST
  for 3 s if the host refuses; else CASTING, and where the host has `N.castState()` ('busy' while it presses the ring,
  then 'made' or 'failed', of the cast it took last; read in `poll`, `castPoll`) CASTING lasts until the spell lands
  (the caster's MP taken, about 2 s after the last press; 4 s at most after 'made') or turns to CAN'T CAST for 3 s
  when the host gave up; without `castState`, CASTING for 5 s. A tour step (CAST) only where it's on. Tests:
  `__som.cast()` (on, the host's table, each CAST and its tap box, the card as drawn, the last cast and each hero's,
  the party with each column's note), `__som.set('castNow', v)` (clears them all). **The matrix (Dec 4, the user: "Run
  more simulated tests to make sure it functions without bugs. Check with full MP and not enought, with some spirits
  and none. Also try with faster ring on and off"):** `..\som-dual\tests\cast\castmatrix.py` on the sizzle rig with a host that
  refuses as a real one should; 22 cases with FAST RING MENU off and on, at 640 x 480 and 277 x 468: 620 checks, 0
  failed, after three fixes it found (the targets card sending a cast with the MP gone, one CASTING for both heroes,
  CASTING left up when the host gave up) and one in the stand-in host (Dryad's ring holds two spells). Pictures
  `..\Renders\cast-ui\matrix` (local, game art). Renders with numbered tap markers: `..\Renders\cast-ui` (local, game art;
  `..\som-dual\tests\cast\castui.py`, with the host mocked). **Filmed working (Dec 4):** the sizzle rig with a stand-in
  host that makes the ring's presses on the driver (`..\som-dual\tests\cast\castclip.py`): `..\Renders\cast-ui\Tap to cast - Cure
  Water.mp4` and `Tap to cast - Earth Slide on all.mp4` (local, game art). What a host needs: `RAM-MAP.md`, "Casting
  by presses". **The Dual's host (0.35):** the matrix again with the core's own cast (`--host core`, the default
  now): 621 checks, 0 failed (`..\Renders\cast-ui\matrix-core`); `..\som-dual\tests\cast\castcore.py` for the core
  alone.
- **The door warning:** while someone is a snowman or stone, a line says to cure them before a door.
- **STORY HINT** (0.2, Xenogears Link's way):
  - **The step:** the first in `hints.js` whose flag hasn't reached its value (`STORY-FLAGS.md`).
  - **The header:** the place's name turns gold while there's a step, and a tap opens the pop-up. Its first page says where the story goes on and whether you're there (here, in this area by the maps' names, or not); SHOW THE HINT gives the line and the way (0.9: "Next: <the route's next place>, N doors away.", or "N doors from here." inside the place; 0.8 gave only the count). Once read (pref `hintSeen` = the step), it opens at its second page.
  - **Both toggle (0.12; the user: "Show on map in the Hint tab only toggles on, never toggles off.", then "Show hint should also toggle. If people want to hide the hint and go back to just the 'story continues in'"):** the second page has HIDE THE HINT (back to the first page, `hintSeen` cleared, and the way off MAP, which would give the place away), SHOW ON MAP (the way on, MAP opened) or, while it's on, HIDE FROM MAP, and OK. Three that don't fit a row go two over OK.
  - **MAP's arrow (both apps since 0.7):** while SHOW ON MAP is on (pref `hintMap` = the step; 0.7-0.11: once the hint was read, with no way off), a green arrow off the leader and a green outline on the spot. Off the step's map it points to the door onto the shortest route (`hint.route`, BFS over the door graph); on it, to the person (a record present now) or trigger cell whose event would raise the step's flag now (`hint.raises`, 0.4: the event's IFs on the flags followed, a question's gotos all tried; if none would, any present whose event writes the flag). No route (Flammie, the cannon): no arrow.
  - **Trigger cells** are read from both layers' maps in WRAM (values from the header's trigger base up), as `tests/warp.py` does.
  - **Settings:** STORY HINTS turns it all off.
- **Hooks for tests:** `window.__som` (`S`, `fight`, `set` (`tab`, `zoom`, `lives`, `remap` (MAP built again now), ...), `info`, `actors`, `clearErr`, `shop` and `logo`/`logoPixels` (0.13), `found` and `foundCard` (0.16: the card's lines as drawn), `peek(a, n)` (0.16: the page's copy of memory), and `info()`'s `chest`, `stale`, `cold`, `lookAt` and `gold` (0.16); 0.17: `misses()` (each monster's last MISS, where they come from, the hot set), `ai()` (each hero's setting, the grids drawn), `drawn().miss`, `drawn().map`, `drawn().mapParty`, `set('miss', [k, kind])` and `set('missMs', ms)`), `window.__somStates` and `window.__somHint` (`open`, `reveal`, `forget`, `showMap`, `where` (a button's middle in window pixels, for a real tap; 0.12), `state`).
- **Errors while drawing:** `frame()` paints them for the player to report, so a test never sees a page error; since 0.9
  `info().drawErr` holds the last one and `page_live.py` fails on it.

## Standing rules
- Bump `VERSION` on every delivered build. Deliver `Secret of Mana Link X.Y.apk` and `Secret of Mana Link X.Y source.zip` to the project folder.
- Images with game art never go in chat or on a published page; renders go in `..\Renders`.
- Don't use tcrf.net or Data Crystal.
- No commits or pushes without the user's go-ahead (not a git repo).
- **The quiet screen:** during scenes and dialogue the page shows only the game's logo dimmed and FF. The logo is built from the player's own ROM (0.13, both apps); before a ROM is read, the name in the game's font. A shop's card shows over it. **A find (0.16):** while its FOUND card is up in a scene in the field, the page shows the tab as it was, dimmed above the tabs, with the card over it and no logo (the user: "Let's not ahve it completely dim for chest. Just dim the active screen but don't put the logo there for chest").
- **Words on the page:** the game's font has no `+` (that's why GEAR says "forged" and "found"). Keep the words to letters, digits and `. , / ' : - % ! & ?`.

## Device status
- **0.31 (2026-12-11): built, not on a device** (the Duo has 0.28; not installed without the user's word; not on
  GitHub). The page as Dual 0.43 has it: the fight card follows the Dual's ENEMY HP (the fight card's "Where the host
  draws HP itself"); in the Link nothing changes but the version (no `N.enemyHp`). 167,227 bytes, SHA-256
  `740d046e...`, with its source zip. Checked on the PC: see the Dual's 0.43 entry (`hppage.py`'s Link part,
  `page_live.py --link`, `misspage.py link`, `targets.py`); the APK's page byte for byte the page's. `textfit.py` not
  run (the user's standing word).
- **0.30 (2026-12-09): on GitHub with Dual 0.41 (release v0.41, Dec 9, Latest; the user: "yeah push").** Built, not
  on a device (the Duo has 0.28; Dual 0.41 went on the Duo at 19:47; not installed without the user's word). The
  page as Dual 0.41 has it: SKILL's "Bars and tabs". 167,227 bytes, SHA-256 `4e0039ee...`, with its source zip.
  Checked on the PC: see the Dual's 0.41 entry (`thorfit.py`, `page_live.py`, `runtour.py`, `targets.py`,
  `freezecheck.py`, `statspage.py`, both modes where they have them); the APK's page byte for byte the page's.
  `textfit.py` not run (the user's standing word).
  - **A device must show:** the tabs by finger on the lower screen, each list whole.
- **0.29 (2026-12-09): on GitHub with Dual 0.40 (release v0.40, Dec 9, Latest; the user: "push to github").** Built,
  not on a device (the Duo has 0.28; the Thor isn't on adb; not installed without the
  user's word). The page as Dual 0.40 has it: SKILL and the stats card on the AYN Thor's lower screen (SKILL's "AYN
  Thor" line, "Scrolling views", PARTY's stats card). 167,227 bytes, SHA-256 `6ea45756...`, with its source zip.
  Checked on the PC: `..\som-dual\tests\thorfit.py` (new) and `statspage.py` (the Thor's size added) in both modes,
  `page_live.py --link` and in the Dual's mode, `runtour.py`, `targets.py`, `freezecheck.py`, `aipage.py`: all pass
  (`..\Renders\checks-0.40`, local); the APK's page byte for byte the page's. `textfit.py` not run (the user's standing
  word).
  - **A device must show (the Thor):** SKILL's MAGIC reached by a sideways drag; the stats card whole.
- **0.28 (2026-12-04): built, not on a device** (the Duo has 0.20; not installed without the user's word). The page as
  Dual 0.37 has it: a door holds the last picture and then draws the new place, instead of going quiet ("Doors",
  above). The user's report was on the Dual; the Link did the same. With RetroArch, a state loaded there onto another
  map now keeps the last picture for up to 0.25 s before the usual quiet wait, or up to 1.5 s where the state has the
  game held (a fade, a scene: found by `exitpage.py --java`, the parity pass below). 163,131 bytes, SHA-256 `72bcfe79...`, with its source zip.
  Checked on the PC: see the Dual's 0.37 entry (`doorcheck.py` in the Link's mode and `--java`, `foundcheck.py`,
  `shopcheck.py`, `mapsteady.py --java`, `playtest.py --java`); the APK's page byte for byte the page's. `textfit.py`
  not run (the user's standing word).
  - **The parity pass (Dec 4, 23:45; the user: "Make sure LINK is up to date with all the changes since DUAL started
    taking focus"):** every page file in this APK and in Dual 0.37's `assets/link` byte for byte `page/`, so the Link
    has every page change the Dual has. What the Link lacks is what needs the game in the app (the monsters' pictures
    from video memory, the AI set by a tap, TAP TO CAST, SAVE STATES; RetroArch's network commands only read memory).
    `README.md` was stuck at 0.20's title with changes up to 0.14: now 0.28, "What it shows" as the page is, and 0.15
    to 0.28 written up; the source zip made again with it (262,760 bytes; the APK unchanged; Dual 0.37's too, 1,784,343 bytes, for the test's change below). The top-level
    `Secret of Mana - Dual vs Link.md` and `Secret of Mana - feature table.md` (as of Dual 0.25 / Link 0.20) now as of
    Dual 0.37 / Link 0.28.
    - **Checked on the PC, the Link's modes on this page (`..\Renders\checks-link-0.28`, local):** `ralink.py` (this
      app's `RetroArch.java` end to end; not run since 0.21), `mapcheck.py --link`, `markcheck.py --link`,
      `misspage.py link java`, `statspage.py`, `aipage.py`, `targets.py --only link`, `tourcheck.py`,
      `freezecheck.py --link`, `doorcheck.py --java`: all 0 failed. `exitpage.py --java` failed 3 at first, at
      `1_Potos_s1` and later `8_Matango_s1` after a state loaded onto another map: the test, not the page. Such a load
      with the game held looks like a door's first sign, so the page drew its last picture up to 1.5 s (the 0.28 entry
      said 0.25 s: that's with the game free), and then "Reading the map" (RetroArch's 0.7 s), and `__som.exits()` gives
      the name as last drawn. The test now waits until MAP is drawn again (`drawn().mapAt`); then 0 failed in all three
      modes.
- **0.27 (2026-12-04): built, not on a device** (the Duo has 0.20; not installed without the user's word). The page as
  Dual 0.36 has it (the user: "Yes, fix both", for the Duo's test of Dual 0.35): the cast's target card lists the last
  reading's monsters (`fight.now`), and `runCalm` asks whether the fight card is up (see TAP TO CAST). CAST itself never
  shows in the Link; `runCalm`'s fix is the Link's too: until now a monster seen once kept the game screen's tour back
  for the rest of the map. 163,131 bytes, SHA-256 `280b122f...`, with its source zip. Checked on the PC: see the Dual's
  0.36 entry (`castmatrix.py`'s `foes_gone`, `page_live.py` and `runtour.py` in both modes); the APK's page byte for
  byte the page's. `textfit.py` not run (the user's standing word).
  - **A device must show:** with RetroArch, the game screen's tour coming up on a calm field after a fight on the same
    map.
- **0.26 (2026-12-04): built, not on a device** (the Duo has 0.20; not installed without the user's word: the user
  asked for the Dual). The page as Dual 0.35 has it: the Shade fix (SKILL's MAGIC rows by the spirits' real flags,
  `SPIRIT_FLAG`) and TAP TO CAST's cards with the matrix's three fixes; CAST itself never shows in the Link (no
  `N.castSpell`). 163,131 bytes, SHA-256 `b328beef...`, with its source zip (built 18:41). Checked on the PC:
  `page_live.py --link` (and in the Dual's mode); before the build, at 18:25, `greycheck.py`, `dryadcard.py`,
  `statspage.py`, `aipage.py` and `page_live.py` in both modes on the same page. `textfit.py` not run (the user's
  standing word).
  - **A device must show:** SKILL's MAGIC rows naming the spirits the party has (at the Empire, Shade lit and Dryad dim).
- **0.25 (2026-12-04): built, not on a device** (the Duo has 0.20; not installed without the user's word). The user:
  "The lives here and the corresponding list also needs the HP bar trasnparency. Remove the question mark with the box
  near the map anme, the tour explains it well enough without it." LIVES HERE's tab and card in the fight card's
  see-through fill (`livesFill()`), and the header's framed "?" gone (`hintMark`; see "The cleanup pass"). The same
  page is in Dual 0.32. 154,939 bytes, SHA-256 `1899c7f5...`, with its source zip (built 14:32; 4 KB under 0.24 only
  in the signing block's padding: the same 42 files). Checked on the PC: `runtour.py`, `tourcheck.py`, `targets.py`, `hint_live.py`, `statspage.py`, `aipage.py`,
  `misspage.py`, `page_live.py`, `freezecheck.py` and `exitpage.py` in both modes, and the smoke test, all 0 failed
  (`exitpage.py --link` failed once on a race in the test, fixed in the test: see Dual 0.32); the APK's page byte for
  byte the page's, with no `hintMark` in it. `textfit.py` not run (the user's standing word). Renders of LIVES HERE open in grey
  and blue, both modes, three saves, two sizes (local, game art: `..\Renders\checks-0.32\lives`).
  - **A device must show:** LIVES HERE open over MAP on the lower screen, its names readable over bright ground (the
    Upper Land's trees); the place name gold with no box after it while there's a hint.
- **0.24 (2026-12-04): built, not on a device** (the Duo has 0.20; not installed without the user's word). The game
  screen's tour and the fight card see-through (see "How the page works"). The same page is in Dual 0.31.
  Then the editing pass on all three tours, and the ITEMS step only where GEAR draws the bag. 159,035 bytes, SHA-256
  `d240478c...`, with its source zip (built 14:10). Checked on the PC: `runtour.py` (both modes, three sizes, three
  saves), `tourcheck.py`, `targets.py`, `statspage.py`, `aipage.py`, `hint_live.py`, `misspage.py`, `page_live.py`,
  `freezecheck.py`, `exitpage.py`, `shopcheck.py` and `foundcheck.py` in both modes, and the smoke test, all 0 failed;
  the APK's page byte for byte the page's. `textfit.py` not run (the user's standing word).
  - **A device must show:** the tour on the first calm field (clear the app's data, or a fresh install; an update from
    0.23 shows it once too), by finger, its tabs changing; TOUR in SETTINGS; the fight card over MAP in a real fight.
- **0.23 (2026-12-04): built, not on a device** (the Duo has 0.20; not installed without the user's word). The cleanup
  pass (see "The cleanup pass"): the hint's lines and pages, the header's mark, the cards' words, SETTINGS' WINDOWS, the
  start screen's AT START, the way bands' and the gear's taps, the no-ROM crash; and the start screen's tour. The same
  page is in Dual 0.30. 150,843 bytes, SHA-256 `8b9dac46489fe684...`. Checked on the PC: `..\som-dual\tests\tourcheck.py`
  (new, 0 failed), `targets.py` (new), `exitpage.py`, `page_live.py`, `statspage.py`, `aipage.py`, `freezecheck.py`,
  `shopcheck.py` and `foundcheck.py` in the Link's mode, `hint_live.py`; the ROM check; the APK's page byte for byte the
  page's. `textfit.py` not run (the user's standing word).
  - **A device must show:** the header's "?" by eye and the way bands by finger on the lower screen; how the new hint
    lines read in play; the tour on the first start (clear the app's data, or a fresh install) and its buttons by finger.
- **0.22 (2026-12-04): built, not on a device** (the Duo has 0.20; not installed without the user's word). PARTY's
  stats card on a tap of the column, the AI card from the small grid (see "PARTY's stats card"); the Dual's FF lit from
  its own fast-forward. The stats' places: `RAM-MAP.md`, "The status screen" (Defense and Magic Def are 16 bits; the map
  had them as 8). The same page is in Dual 0.29. 146,747 bytes, SHA-256 `d9c83d93a33a07e4...`. Checked on the PC:
  `..\som-dual\tests\statspage.py` (new; the Link's mode and the Dual's, 0 failed), `aipage.py`, `page_live.py` and
  `freezecheck.py` in both modes; the ROM check; the APK's page byte for byte the page's. `textfit.py` not run (the
  user's standing word).
  - **A device must show:** the card and the grid's tap by finger on the lower screen.
- **0.21 (2026-12-04): built, not on a device** (the Duo has 0.20; not installed without the user's word). From the
  night's playtest (`..\Secret of Mana - playtest 2026-12-04.md`): the map names shortened (`..\Map names.csv`,
  `tools/mapnames.py`; the user: "map names need exported so I can edit them. Some are way to long. Try to trunkate them,
  then export eh list"), and MAP's two marks that weren't there (a freed chest's slot, a boss's record as a way out;
  see MAP's marks). The same page is in Dual 0.28. 146,747 bytes, SHA-256 `df026cc9cc99ab3f...`. Checked on the PC: the
  Java transport end to end (`ralink.py`, 0 failed; `playtest.py --java`), `markcheck.py --link` (new; the 0.20 page
  fails it), `page_live.py`, `exitpage.py`, `mapsteady.py` in both modes, `foundcheck.py --link --lag`, `misspage.py`
  (link and ra), `shopcheck.py --link --lag`, `freezecheck.py --link`, `mapcheck.py --link`, the long play with
  RetroArch's pace (`--lag`, two seeds); `mapwidths.py` for the names (`textfit.py` not run, the user's standing word);
  the ROM check; the APK's page byte for byte the page's.
  - **A device must show:** the new names in the header; no gold square where a chest was opened; and through RetroArch,
    a whole session of play.
- **0.20 (2026-12-03): installed on the Retroid Pocket Duo at 20:09 over 0.19; linked to RetroArch there on Dec 3** (`adb
  install -r`, the user: "Install both"; versionCode 20 and the installed APK's SHA-256 read back; data kept). **Its
  first link on a device (Dec 3, 23:19-23:28):** RetroArch (Snes9x) with the game loaded; the Link linked and showed
  the quiet screen with the logo through the title and attract. The game wasn't played under RetroArch: its on-screen
  d-pad ignores adb's taps. The same page ran in Dual 0.27's lower screen that night, where the phantom chest and the
  boss's way were seen (fixed in 0.21). MAP's place names on a
  tap (see "Place names on a tap"; the user: "hide location name on the mini map unless transition area is tapped").
  The same page is in Dual 0.24. 146,747 bytes (as 0.19: the central directory starts on a 4 KB page in both, and is the same size), SHA-256 `e4ff189b...`. Checked on
  the PC: `..\som-dual\tests\exitpage.py --link` (0 failed, 168 checks), `page_live.py --link`, `mapsteady.py --link`,
  the ROM check. `textfit.py` not run (the user: "Skip text fit checks").
- **0.19 (2026-12-03): installed on the Retroid Pocket Duo at 16:35 over 0.17, not yet run against RetroArch**
  (`adb install -r`, the user: "Install it"; versionCode 19 and the SHA-256 read back; data kept). Its APK was renamed
  `Secret of Mana Link 0.19 Pre - Release.apk` (not by this session; the same file); the first try, at 16:27, was
  refused by the permission check. Only the icon: the eight Mana Seeds in a ring (the user, from four options: "C, the Seeds"; drawn by hand in
  `..\som-link\tools\icon\options.py`, written with `--use seeds`, no pixel from the ROM; the Rabite before).
  Against 0.18 entry by entry: the manifest, `classes.dex` and `assets/link/app.js` (the version), and the 25 icon
  PNGs, which match `linkapp/res` pixel for pixel. 146,747 bytes, SHA-256 `bfc53255...`. The ROM check.
- **0.18 (2026-12-03): built, not on a device, not run against RetroArch.** The start screen on the Dual's launcher
  scene (the user: "Link also needs the themed launcher like dual has with the pixel tree"): `page/scene.js`, moved
  from the Dual's menu so both draw the one file, animated at the Dual's pace (10 changes a second); the Dual's title
  window (Secret of Mana, LINK and the version, 152 wide); the steps, the ROM's line and the buttons low on the screen,
  so the tree shows above them where the screen is tall; the ROM's line in the steps' window under them, a problem in
  light grey (bare grey text didn't read on the scene; a window of its own cost step 4 on a 224-high screen). Nothing
  else changed. 142,651 bytes, SHA-256 `7504de00...`. Checked on the
  PC: the start screen in headless Chromium at the Duo's lower screen (415 x 477), 4:3, 16:9 and a tall phone, each
  state (no reply, no game, linked, not the ROM; no page errors, the scene moving); `scenecheck.py`; the Dual's
  launcher loading the moved file; the APK's page files (`scene.js` byte for byte the page's, the version stamped); the ROM check. `textfit.py --only link` was
  skipped (the user: "skip the text ft"). Pictures: `..\Renders\link-start-0.18` (the game's letters and frames: local).
  - **A device must show:** the scene on the Duo's lower screen behind the start screen, moving smoothly, and the
    buttons by touch.
- **0.17 (2026-12-03): installed on the Retroid Pocket Duo at 15:36, not yet run against RetroArch** (`adb install`,
  the user: "Install newest DUAL and LINK to adb"; the Link's first install there; versionCode 17 and the APK's
  SHA-256 read back; RetroArch's network commands on, port 55355; its history had no SNES game yet). MAP steady (people left off; a monster its
  kind's still where the Dual has taken one, else a red mark; 1/2x first; the party full size at 1x), MISS (the
  monster's dodge, its records polled every round through RetroArch's `setHot`), PARTY's AI grid and its card with how
  to change it in the game, and the page quiet after a load until its reads are fresh ("After the look jumps"). The same
  page is in Dual 0.21, where the card is the grid and a tap sets it. 134,393 bytes, SHA-256 `fab2e470...`. Checked on
  the PC: see the Dual's 0.21 entry (`misspage.py link` and `ra`, the dodge read as the Link reads it and at RetroArch's
  pace; `foundcheck.py --link --lag`; `mapsteady.py --link`; `aipage.py`'s Link card).
  - **RetroArch must show:** how many misses the Link catches in a real fight (on the PC 10 of the core's 14, both as the
    Link reads and at RetroArch's pace), MAP steady while walking, the AI card on the lower screen.
- **0.16 (2026-12-03): built, not on a device, not run against RetroArch.** FOUND after a load and FOUND naming
  equipment (see "The chest card"), and a find's card over the tab dimmed, with no logo. The same page is in Dual 0.20.
  126,201 bytes, SHA-256 `ad60f9fa...`. Checked on the PC: see the Dual's 0.20 entry (`foundcheck.py --link --lag`
  reads as RetroArch answers; a RetroArch state load onto the same map straight into a scene stays open, noted).
- **0.15 (2026-12-03): built, not on a device, not run against RetroArch.** The story hint's table from the hint
  playtest, 44 steps (`STORY-FLAGS.md`, "The hint playtest"); only `page/hints.js` changed. The same page is in Dual 0.19.
  126,201 bytes, SHA-256 `3815df6a...`. Checked on the PC: see the Dual's 0.19 entry.
- **0.14 (2026-12-03): built, not on a device, not run against RetroArch.** The shop card's ring icons for equipment and
  Watts's forge (see "The shop card" above). The same page is in Dual 0.18.
  122,105 bytes, SHA-256 `8f3ec565...`. Checked on the PC: see the Dual's 0.18 entry (`shopcheck.py --link --lag` reads as
  RetroArch answers).
- **0.13 (2026-12-03): built, not on a device, not run against RetroArch.** The quiet screen's logo built from the ROM
  (both apps; the Link had none) and the shop card (see "How the page works"). The same page is in Dual 0.17.
  122,105 bytes, SHA-256 `ff72ca48...`. Checked on the PC: see the Dual's 0.17 entry (`shopcheck.py --link --lag` reads
  as RetroArch answers).
- **0.12 (2026-12-02): built, not on a device, not run against RetroArch.** The hint's buttons toggle (see STORY HINT
  above). The same page is in Dual 0.16. 118,009 bytes, SHA-256 `80827577...`. Checked on the PC: see the
  Dual's 0.16 entry.
- **0.11 (2026-12-02): built, not on a device, not run against RetroArch.** Still pictures off MAP (see Sprites above):
  the heroes as the game's status screen draws them, the monsters one picture a kind; SKILL's whole heads; PARTY's names
  and pictures clear of the frame; grey's backdrop dark grey; the orb message on GEAR. The same page is in Dual 0.12.
  118,009 bytes, SHA-256 `2af847dd...`. Checked on the PC: see the Dual's 0.12 entry.
- **0.10 (2026-12-02): built, not on a device, not run against RetroArch.** MAP's layer 2 counts as apart from layer 1
  only from two polls running (`l2Watch`; see MAP above), after the Dual 0.10 dropped the sword room's water on a read
  made mid-frame. RetroArch reads between frames, so the Link isn't known to have had it. The same page is in Dual 0.11.
  113,913 bytes, SHA-256 `e25598dc...`. Checked on the PC: `..\som-dual\tests\torncheck.py --link` (new),
  `page_live.py` both modes, `mapcheck.py --link` (95.6%), `textfit.py` (2,649 frames, 0 faults), the ROM check.
- **0.9 (2026-12-02): built, not on a device, not run against RetroArch.** LIVES HERE moved from PARTY to a tab on MAP
  that pops out the list (see MAP above); PARTY's summary is as 0.7's again. The same page is in Dual 0.10 (installed on
  the Duo). 113,913 bytes, SHA-256 `a1922a69...`. Checked on the PC: `page_live.py` both modes, `mapcheck.py --link`
  (95.6%), `textfit.py` (all parts, 2,649 frames, 0 faults, with the open card at every state), the ROM check.
- **0.8 (2026-12-02): built, not on a device, not run against RetroArch.** The QC pass's fixes 1, 2, 3, 4, 6, 8, 9 and
  11 (`..\Secret of Mana - QC 0.8 clarity.md`): the run screen with RetroArch up and no game ("No game yet", where 0.5-0.7
  painted an error), MAP's marks and the party as sprites at half size (monsters red: no video memory), the view under
  the fight card, LIVES HERE (names only in the Link), the letter spacing, SKILL's faces, GEAR's wording, the hint's next
  place. The same page is in Dual 0.9 (installed on the Duo). 109,817 bytes, SHA-256 `2e15a8d3...`. Checked on the PC:
  `page_live.py --link` (with the draw-error checks, no game included), `mapcheck.py --link` (95.6%), `textfit.py` (all
  parts, 0 faults), the ROM check.
- **0.7 (2026-12-02): built, not on a device, not run against RetroArch.** MAP in the Link, its tiles decoded from the
  ROM (`rom.js bgTiles`, `animate`; `RAM-MAP.md`, "The field's tiles"); the colour maths from `$21-$23`; the reads' wait
  for RetroArch; the settings sheet's BACK beside START SCREEN. Not yet in a Dual build (Dual 0.8 has the 0.6 page).
  Checked on the PC: `mapcheck.py --link` (95.6% mean over 31 states, the Dual's mode the same; the tiles against video
  memory at most 6 off), `page_live.py` in both modes, `textfit.py --only link` (646 frames, no faults), the ROM check.
  RetroArch must show: how long "Reading the map" stays on a new place.
- **0.6 (2026-12-02): built, not on a device, not run against RetroArch.** Text fitted to the game's windows at the
  Retroid Pocket Duo's sizes, and the tabs PARTY, GEAR, SKILL (MAP first in the Dual); see "How the page works". The
  same page is in Dual 0.8. Checked on the PC: `../som-dual/tests/textfit.py` (this page on the lower screen, 627 frames,
  no faults; the Dual's three shapes too), `page_live.py` in both modes, `hint_live.py`, `look_live.py`. The Java's ROM
  message no longer has "(USA)" (the font has no brackets).
- **0.5 (2026-12-02): built, not on a device, not run against RetroArch.** The hint's steps 6-43 checked against where
  each flag is really written: 34 steps became 43 (`STORY-FLAGS.md`, "Steps 6-43"). Only `hints.js` changed. The same
  page is in Dual 0.7. Checked on the PC: the decode for every step; four handoffs played on the Dual's driver (the
  library, the room past Matango's cave, the ruins' far end, the king); `hint_live.py` (34 points, eight states),
  `page_live.py` in both modes.
- **0.4 (2026-12-02): built, not on a device, not run against RetroArch.** The story hint's opening (steps 1-5) and the
  arrow's people chosen by `hint.js raises` (the events' flag checks followed). The same page is in Dual 0.6. Checked on
  the PC: `hint_live.py` (34 points and six opening states from `../som-dual/tests/make_opening_states.py`), `page_live.py`
  in both modes.
- **0.1 (2026-11-30): built, not on a device, and never run against RetroArch for this game.**
- **0.3 (2026-12-02): built, not on a device, not run against RetroArch.**
  - **What's new:** grey windows, hero sprites on PARTY, the chest card with the item's icon (both apps); in the Dual only, MAP as the PPU composes it, monster sprites and the title logo.
  - **The same page** is in Dual 0.5.
  - **Checked on the PC:** `page_live.py` (both modes), `look_live.py`, `mapcheck.py`, `hint_live.py`.
- **0.2 (2026-12-01): built, not on a device, not run against RetroArch.** The story hint (and the Dual-only SAVE STATES sheet of the Nov 30 source). The same page is in Dual 0.4. Checked on the PC: `page_live.py --link`, and `hint_live.py` in the Dual's mode at 34 save points.

## Next steps
- A device check with RetroArch + Snes9x, played by hand (linking and the quiet screen were seen on Dec 3): the reads,
  PARTY and GEAR in play, the fight card in a fight, and MAP (how long "Reading the map" shows on a new place: about a
  second after the page's quiet on the PC through the Java, its colours and animated tiles), MISS.
- Possibly: `RetroArch.java`'s round could stop waiting for a lost reply sooner than 300 ms (see Tests, "Known").
- Enemy weaknesses on the fight card, once byte 15 of the enemy record is settled in play.
- **Story hints, after 0.2's preliminary version:**
  - check the lines and the arrow in play;
  - the routes that need Flammie or the cannon (the world map isn't in the door graph);
  - doors the story hasn't opened yet (the graph ignores the flags that open them);
  - the arrow aims at a record's tile, not where its person stands now (the king stands seven tiles east of his);
  - steps 20, 26 and 39 in play (not reached on the driver).
