# Secret of Mana Dual: widescreen

WIDESCREEN is built the way Soul Blazer Dual's is, with this game's own maps, cameras and sprites.

On a 16:9 screen the field now goes on 72 game pixels past each side of the game's own 256, monsters and people included. Since 0.39 the width fits the screen: 40 a side on a 3:2 screen (see "The width" below). The HUD and the windows stay in the middle, the game's text stays sharp, and near a map's end the picture stops where the map does. This page covers:
- how the game draws its field;
- what bsnes-hd does on its own, and why that isn't enough;
- the things the Dual adds;
- what was checked, and what's still open.

Code: `native/somwide.inc` (included by `somcore.cpp`) and `native/bsnes-dual.patch`. Pictures, which are game art and stay local: `..\..\Renders\wide1`.

## How the game draws its field
Read from the ROM, with the desktop driver's watch hooks and `tools/re/dis65.py`. Where an address came from the Secret of Mana Randomizer's or som-decomp's notes, it was checked in the running game.

**Layers, maps and cameras**
- **Mode 1:**
  - **BG1:** the ground. Tile map at VRAM word `$5000`.
  - **BG2:** the upper layer. Tile map at `$3800`.
  - **BG3:** the HUD and the windows (tile map `$5800`).
  - BG1 and BG2 are each **64 x 32 tiles (512 x 256 px), used as a ring**.
- **The maps in memory:** each layer's map is a byte grid in bank `$7F`, 128 bytes a row.
  - Layer 1 is at `$7F:0000 + ($C8)`; layer 2 at `$7F:0000 + ($CA)`, normally `$4000`.
  - A byte is a 16 x 16 metatile: four tile words at `$7F:C000 + 8n` (layer 2: `$7F:C800`), top-left, top-right, bottom-left, bottom-right.
- **Cameras and sizes:**
  - Cameras in world pixels: layer 1 `$A8/$AA`, layer 2 `$AC/$AE`.
  - Map sizes in pixels: `$C0/$C2` and `$C4/$C6`.
  - The scroll registers' copies: `$B0/$B2` and `$B4/$B6`. These are not the cameras: the offset between the two is set when a map loads.
- **Where a world pixel lands in the ring:** world column x is ring column `(x - $A8 + $B0) mod 512`, and row y is `(y - $AA + $B2) mod 256`.
- **Maps wrap at their size:** the column builders `$00:C945` and `$00:D158` build modulo it. Some maps (the forests) are walked across the seam on purpose.

**Streaming**
- The game streams one 16-px column, the ring's full height, at its 256-px screen's leading edge as the camera moves, and rows likewise.
- So past its own screen the ring holds whatever was there 512 px ago. bsnes-hd's widescreen shows exactly that: the bands show the wrong place.

**Sprites**
- Two routines build the sprites into the OAM buffer at `$7E:0800`:
  - `$00:E5F5`: an actor's frame, piece by piece. It drops pieces outside x -16..255.
  - `$00:E80F`: single sprites, -32..255, with the map's wrap.
- A boss's parts go through `$C2:2095`, which keeps x + `$20` in 0..`$11F`.
- These tests only decide what goes into the OAM buffer.
- The actors' own on-screen test, which wakes and parks them, is separate: the despawn around `$00:FC2E`/`$00:FC54`. It is left alone (see the open issues).

**The HUD**
- BG3 rows 25-27.
- The character portraits are sprites at y 200, characters `$E8`-`$EF`.

**Text**
- The dialogue, the menus' text and the HUD's numbers are **hires**: mode 5 lines, 512 px wide.

## What bsnes-hd does, and doesn't
**Settings**
- bsnes-hd's widescreen needs the HD renderer, so it runs at 1x (`bsnes_mode7_scale`) with `wsMode all`.
- BG1 and BG2 are drawn wide.
- BG3 is kept 4:3: its 32-wide map would repeat in the bands.
- Sprites are allowed in the bands (`wsobj unsafe`), with no sprite limit.
- `igwin none` (windows as the hardware has them); overscan on (224 lines).

**What it lacks:** the right tiles in the bands, sprites past the game's culls, a stop at the map's edge, and full-detail hires text.

## The width: fitted to the screen (0.39)
**Why:** 72 pixels a side are 16:9. On a 3:2 screen (the Konkr Pocket Advance, 960 x 640) that picture leaves black above and below, so the app fits the width to the screen, with no setting for it.

**How it's asked for:**
- bsnes-hd works out each side's width from `bsnes_mode7_widescreen` (`HdToolkit::determineWsExt`): a ratio, 224 lines times the ratio less 256, halved, in steps of 8 (16:9 gives 72, 16:10 48, 2:1 96). Its list has no 3:2.
- `bsnes-dual.patch` (`libretro.cpp`) also takes `"Npx"`: N game pixels a side, at most 200, rounded to 8.
- The app works the width out from the game's own view (`MainActivity.wideFit`): the picture the view's shape at 224 lines (TV 4:3 pixels count 8/7 wide), to the nearest 8, at most 72. On every change of the view's size (`GameView.onSizeChanged`: a layout, a split, the side panel, another display) it's worked out again and asked for between frames. 0 turns WIDESCREEN off.

| The game's view | Game pixels a side | The picture |
|---|---|---|
| 16:9 (the Duo's top screen, 1920 x 1080) | 72 | 400 x 224, as 0.1-0.38 |
| 16:9 with TV 4:3 pixels | 48 | 352 x 224 (0.38 asked for 16:10: the same) |
| 5:3 | 56 | 368 x 224 |
| 16:10 | 48 | 352 x 224 |
| 3:2 (the Konkr Pocket Advance, 960 x 640) | 40 | 336 x 224 |
| 4:3 | 24 | 304 x 224 |
| wider than 16:9 | 72 | 400 x 224, black either side as before |

**What follows the width:** everything here already took it from the picture (`curWide`), not a fixed 72. Two places now read it from the PPU itself (`SuperFamicom::dualWs`, set at each batch's start: `wsNow()`), so the frame after a change is worked out at its own width: the stop at the map (`shiftFor`) and which maps are narrow (`narrowMap`). The sprite patch is set again when the width changes, not only the shift (`cullW`).

**What changes with a narrower picture:**
- A map is narrow below 256 + 2 x the width. At 40 that's 336: rooms 336-399 px wide (the Matango shop, Tasnica's room, Wall Face's) are no longer narrow. The picture stays on the map near its ends, and nothing is carried on past them.
- The opening's tree horizon (map 179, `ART_LOOPS`): its art is 336 px, as wide as a 3:2 picture. A scene whose art loops is never moved now (`!art`). At 16:9 the art was narrower than the picture, so it was never moved anyway. The first 0.39 build moved it 32 px.
- The opening's log (map 0x100) isn't narrow at 40 either. Near the map's end BG1, BG2 and the sprites move to stay on the map, and the log, a BG3 line, stays (its wood repeats every 256 px).
- The game's own despawn at -64..319 is past a 40-px band, so the open issue below is a 16:9 one only.

**Checked on the PC (0.39):**
- `smoke.py`: the picture and the sprite patch at 40, 48 and 72, and `16:9` still.
- `sidescheck.py --ws 72/40/48`: all pass.
- The opening from NEW GAME at 40 and at 72, against the 4:3 picture in lockstep (a scratch script, pictures in `..\..\Renders\opening-0.39`).
- `playtest.py --ws 40` over all 68 test states (900 frames each, seed `ws40`), then the same at `--ws 72`. No errors. The page and the picture checks pass.
  - Every (state, map) flagged at 40 is flagged at 72 as well: 26 pairs, 24 black and 2 seams. Six more are flagged only at 72, where a wider band shows more of a room's own dark surround.
  - The two seams are the game's own edges, checked by eye: a Mana Palace pillar at x 40 and a Pure Land tower at x 296.
  - The black is the rooms' own dark surround: inns, shops, castles, Elinee's castle.
  - Pictures: `..\..\Renders\playtest-0.39` and `playtest-0.39-ws72`.
- `menushots.py`: DISPLAY at 960 x 640.

Not on a device yet.

## 1. The bands' tiles (`bandsIn`, `bandsOut`, `dual_bands`)
**When:** the patched `ppu-fast/line.cpp` calls `dual_bands(true, ...)` before each batch of lines is drawn, and `dual_bands(false, ...)` after.

**In:** `bandsIn` writes into VRAM, from the game's own maps in WRAM, every tile word the picture needs outside the game's own screen:
- both layers;
- the columns from the picture's left edge to its right, plus 16 px;
- the rows the picture covers, plus one metatile each way.

**Out:** `bandsOut` puts every word back. So the game's video memory, and a save state, never hold them.

**Rules**
- **Leave the game's own screen alone:** columns on the game's own screen under both this frame's camera and the last one's are left as the game has them.
- **Is this the field?** The frame must be the field the tables describe, or nothing is put in:
  - `findFieldLine`: one of lines 24, 112, 176, 8 or 200 is mode 1, with the field's two tile maps (`$5000`, `$3800`), both 64 x 32.
  - `fieldCheck`: the middle of layer 1's ring agrees with its map in memory at 75% or more of 48 sampled metatiles. A menu, a scene, or a fade in the middle of a load fails this.
- **Which camera:** the camera the frame is drawn with is the one in memory, corrected by the drawn scroll against the stored one (within 32 px). Late in a frame the game may already hold the next frame's camera.
  - **Since 0.27 (`viewFrame`, `viewOff`, `viewD`): both layers, x and y, and further than 32 px.**
    - In memory the game keeps each layer's camera (`$A8/$AA`, `$AC/$AE`) in step with its copy of the scroll registers (`$B0/$B2`, `$B4/$B6`). The ring's mapping holds through both: world column x is ring column x - camera + copy. The PPU draws with the registers themselves (read from the field's line, `dualLineBg`).
    - **The Water Palace's switches (map 0x8B; until 0.26 the sides flickered there while the bridge was made):** when an event changes the room, the game sweeps both cameras and their copies down the room, 16 px a frame for 15 frames, then puts them back. All the while the registers stay put, so the picture doesn't move while the camera in memory runs up to 240 px away. Read from memory, the bands showed the rows the camera passed, then `fieldCheck` failed and the sides went black.
    - **Now:** the drawn camera is memory's moved by the registers against their copies. That is known only within the ring (512 x 256), so of the candidates it takes the one within 32 px of the last frame's drawn camera (the same map, the field), else memory's moved by at most 32 px, else memory's (0.26's rule, which had x only). `viewD` is the drawn camera less memory's, so the bands keep memory's labelling of the map. `fieldCheck` samples the ring where the picture is drawn.
- **A room the game is building (0.27, `heldOrLive`, `ringBad`, `HOLD` 8):** in the same scene, the game builds the room's map in memory again. For one frame (the event's 20th) its pillars (339 bytes) are gone from memory and back the next, while the game's own picture in the ring doesn't change, so the bands lost the pillars for that frame.
  - Once a frame, each layer's ring under the game's own screen is held against its map in memory, every tile.
  - Where all agree, the layer's map and metatiles are copied.
  - Where some don't, the bands come from that copy, for up to 8 frames running on the same map and layer, then from memory again until a frame agrees.
- **Checked (0.27):** on the driver, the switch's event stepped a frame at a time from a state in the room (the party stood on the trigger): the sides hold through the sweep, and the 20th frame draws from the copy (32 tiles differ from memory). Smoke, `sidescheck.py`, `torncheck.py` in both modes and `mapcheck.py` (95.6%) pass. The driver's `view` command prints the drawn cameras less memory's, the ring's disagreement and which source each layer used; `linebg Y` prints line Y's BG1 and BG2 scrolls as drawn. 0.27 was played on the Duo (Dec 3), but not in the Water Palace, so the fix there hasn't been seen on a device.
- **A layer that isn't its map (0.42):** where a layer's ring disagrees with its map in memory in more than half the tiles under the game's screen, and there's no copy to hold, the layer gets no band tiles: its band columns stay as the game has them in the ring (`heldOrLive` returns none; `view`'s source flag is 2).
  - **Found in the first Dark Lich's room (0x0F5, the boss audit below):** the game puts its own picture in layer 2's video memory. Its map in memory (1920 x 1920) differs in 780 of the 896 tiles every frame, so the sides had a dotted grid where the game's own view is black, and the game's own first and last 8 columns had it too.
  - **Scope:** a door or a switch changes a few tiles, never half. In 900 walked frames at each of the 68 test states the rule never fired.
- **Layer 2 wraps by its own map (0.42):** past layer 2's map edge the bands wrap it unless that map is narrower than the picture. Until 0.41 both layers took wrap or carry from layer 1's loop. The game builds each layer's columns modulo its own width.
  - **The desert (0x154):** the cloud shadows are a 624-px layer 2 the game scrolls across its own seam. They were carried on in stripes in the right side, and in the game's own last 8 columns, where the game shows them wrapped.
  - **Scope:** in the 68 test states it changes only the Haunted Forest (0x1C), whose mist drifts the same way. There, wide against 4:3 at 75 frames with the mist across its edge, the middle was the same at every one, and the woods run on into both sides with no stripes (`..\..\Renders\checks-0.42\haunted-forest`). The playtest against 0.41's driver agrees: only the Haunted Forest's states differ ("The recheck on 0.42").
- **Looping maps:** a map the game itself is seen scrolling across its seam (camera past width - 256) is marked as looping. It is drawn wrapped, as the game does.
  - **Since 0.11 (`loopsAt`):** the mark needs the camera past the seam on the first batch of 4 frames running (`LOOP_RUN`), and it holds the map's width when it was seen: a map read at another width isn't looping. In the opening, map 179 (the horizon with the Mana Tree) was marked from a single frame while it loaded; drawn as looping, with no shift, its left band was empty.
  - **0.15, a map wider than its picture (`ART_LOOPS`, `artLoop`):** the same scene, which until 0.14 had a black column on its right side. For the scene the game sets map 179 to 1920 px, but its picture (the clouds, the mountains, the land and the tree, all layer 2) is 21 metatiles, 336 px, and the camera stays at x 8. Taken as 1920 wide, the picture was moved 64 px to keep its left edge on the map's (section 2), and past 336 px the right side showed the empty map: a column of backdrop the full height. The art repeats (the mountains every 7 metatiles, so 21 join), so a scene listed in `ART_LOOPS` (map, the width the game sets, the art's width) is drawn as a map that loops at the art's width: not moved, and the sides come from the picture's other end. Map 179 at 1920 is listed, and since 0.72 the Mana Tree's last scene (map 236 at 336).
- **0.72, the Mana Tree's last scene (map 236, event `5F8`):** 179's picture again with a hill before it. The hill (layer 1) is 336 px wide in memory too, layer 2 1920 with 336 px of art, and the camera stays at x 8. So past the art's left edge the picture showed the bare backdrop: a plain strip the full height, 40 px of a side of 48 and 64 of 72, through all of the scene's two minutes. Both layers join at 336, so it is in `ART_LOOPS`. All 391 maps' own art was held against their widths, read from memory: no other map with a light backdrop has less art than the wide picture shows. `tests/treecheck.py`. (The three who stand there, whom the game draws pale, are drawn solid from the same file, `treeSolid`: `graphics.md`, "0.72".)
  - **0.42, a map known to loop from its first frame (`LOOPS_KNOWN`):** Vampire's room (0x198). Its layer 1 is drifting clouds, 480 wide and looping; the room itself is layer 2. Until the clouds had been seen across their seam for 4 frames, `shiftFor` took their camera for the field's, and the whole picture slid with them, 34 to 72 px over the room's first 84 frames, then jumped back to 0 (the boss audit below). `loopsAt` now answers yes for a listed map at its width from the first frame.
  - **0.57, how far past the edge counts (`PAST_EDGE`):** until 0.56 the wall shifted on the screen as one walked up to it from the left in Pandora Ruins' entry way. The game doesn't stop its camera at a map's edge: it keeps the leader between 56 and 199 on its screen, so at the wall of a room that doesn't loop the camera can be up to 56 px past the end. Until 0.56, 1 px past for 4 frames marked the map as looping: in the entry way (0x0A1, 528 wide) the picture jumped 80 px in a frame and the left wall showed beside the right one. Of the 393 maps walked, 0.56 jumped in 20 (nine rooms, five places that do loop, as they were first gone round, and six fog rooms, below) and wrongly marked 25. Now a map is marked when the leader's own place on it goes round with the camera following on (`loopWalked`); a door can set the party down with the camera 128 px past an edge, so the camera alone doesn't show it. Where the camera isn't the leader's (a scene), a moving camera more than 56 px past marks it. Until then the picture stays at the map's edge (`unwrapCam`'s `stops`), and when a map is marked the picture glides back 4 px a frame (`loopGlide`).
  - **0.57, fog rooms (`FOG_ROOMS`):** Pandora Ruins' lower floors (0x0A2, 0x0A3, 0x0A4, 0x0A7) and Northtown Ruins (0x191-0x195). Layer 1 is drifting fog, 1920 wide; the room is layer 2 (the maps whose header byte 4 ends in 0x28; Vampire's room, 0x198, is the tenth: at 3:2 the picture stops at its edges now). The fog's camera was taken for the room's, so the room slid with the fog while the party stood still. Now the fog loops and `shiftFor` takes layer 2's camera and width.
  - **Checked:** `tests/edgewalk.py`: every map a door leads to, walked left and right, at 72 and 40 a side. No jump, no slide, never off the map. The opening from NEW GAME, the ending's last maps and eight saves against 0.56: the game the same every frame; in the opening the picture no longer hops as the scene before the Mana Tree fades. Pictures: `..\..\Renders\edge-0.57` (local, game art).
  - **0.58, the camera going round (`lastView`):** on 0.57 the same entry way still shifted, gone in by the left stairs and walked to the right. The game's camera goes round at the map's size, the picture's registers at the ring's (512 x 256). In a map within 32 px of a multiple of the ring, the camera passing the end (the entry way, 528 wide: up the left stairs the camera is at 520, and walking right takes it through 527 to 0) was matched to the ring instead: the picture was drawn 16 px out from there on, with a second wall beside the first. A door's jump could also match by chance, a whole ring away (seen by the test on 0x190 and 0x196). Now last frame's drawn camera is followed only where memory's camera moved on from it by at most 32 px, round the map's end included. On 0.57 the test finds it in seven maps: 0x02C, 0x02D, 0x0A1, 0x0B4, 0x10A, 0x190 and 0x196.
- **Narrow maps are never looping** (after 0.1, Nov 30; `narrowMap`, `unwrapCam`).
  - **What happened before:** a room narrower than the wide picture sits in a map of its own darkness, and the game's camera often rests a few pixels across the seam (a 256-px room at camera 248, i.e. -8). In 0.1 that marked the room as looping, so it was drawn wrapped, and copies of its walls showed at the far edges of the sides.
  - **The rule now:** a map narrower than 400 px is drawn once. Its camera is read whichever way shows more of the map (248 becomes -8), so the camera, `drawCam`, can be negative. Whether the frame is the field is now its own flag (`drawField`), and the columns past the room's edges are the sides' business (section 5).
  - **Seen:** Elinee's castle (0x157), the Ice Palace (0x164) and the Imperial Palace (0x17F), all 256 px wide, now draw once: 72 px past the room on the left and 64 on the right.
  - **Checked:** the smoke test passes. Wider maps aren't touched (the rule only acts below 400 px).
  - **In Dual 0.2.**

## 2. A picture that stops at the map (`shiftFor`, `dual_shift`)
**The problem:** near a map's left or right end, the bands would show past the map.

**The fix:** the picture is moved by `s` for the drawing only, so its edge sits on the map's edge, as a game made for the width would do. `s` is set once a frame from the drawn camera:
- `dual_shift[0]` and `[1]`: BG1 and BG2 scroll by s.
- `dual_shift[2]`: sprites, and the windows' edges, move by -s.

**What is never moved:**
- **The HUD's portraits:** sprites at y 200 with characters `$E8`-`$EF`.
- **A hires line's layers:** a hires line is the text window, which stays put.
- **A looping map, or one narrower than the wide picture (400 px):** s is 0 there.

### A window over the game's whole width (0.3)
- **What the game does:** on some lines it hides a layer under a window from x 0 to 255 (not inverted). The intro's log, where Elliott and Timothy hide, hides BG1's waterfall that way.
- **What bsnes-hd did with it:** its widescreen stretches any window that touches both edges across the bands, so the layer was hidden there too. With nothing else on those lines, the bands went black, as a save state made on the Retroid Pocket Duo showed.
- **Now:** in the field (`dual_shift[3]`, set by `dual_bands` from `drawField`), a BG1/BG2 window over the whole width keeps the game's width (`bsnes-dual.patch`: `window.cpp keepWidth`, passed from `background.cpp`). Every other window is as bsnes-hd has it.
- **Checked:** that state has no black on the log's rows (0 of 6,912 side pixels); the cliffs carry on beside the log.

### The log over the width (0.15, `logLines`, `dual_wideline`, `dual_log`)
- **What was wrong until 0.14:** in the opening, the log the hero falls from into the waterfall stopped short of both screen edges.
- **What the game does on the log's lines** (map 256, read with `line Y` and `lineio Y`): mode 1, window 1 over x 0-255 hiding BG1 (the waterfall) on the main screen, and BG3 on the main screen. **The log is BG3**, the layer bsnes-hd keeps 4:3 (elsewhere BG3 is the HUD and the windows, a 32-wide map that would repeat in the bands). BG2 is on the sub screen only. With 0.3's rule above, the sides showed the cliffs and the waterfall where the log stopped at the game's 256 px.
- **Now:** at a frame's first lines `logLines` marks each line that is exactly that (`dual_wideline[y]` bit 0, `somcore.cpp`). On a marked line the patched `background.cpp` draws BG3 over the widescreen width (its 256-px map repeats, as the hardware wraps it) and doesn't keep the window's width, so the window is stretched as bsnes-hd does and BG1 stays hidden beside the log. The log runs to both screen edges, in front of the cliffs as in the game's own 256 px.
- **Where:** only on the field, in the maps in `LOG_MAPS` (0x100), and on a frame right after one with marked lines whatever its map: the map word turns to the next scene's (0x080) 56 frames before the log has faded out, and without that the log went short for the fade (the first 0.15 build).
- **`sides` flag 16:** this frame has marked lines. `dual_log off` (tests; taken out in 0.50, no test used it) drew the log as 0.14 did.
- **Checked:** from NEW GAME, wide against 4:3 every 20 frames through the scene (`..\..\Renders\opening-0.15\log15`, with `dual_log off` beside it in `log15off`), then every 2 frames through the fade (`logend`): flag 16 on every frame from the scene's first to the fade's last (f1576), then off; the log reaches both screen edges through the talk, the hero's fall and the fade. The middle 256 px are the same with the log on and off.

### Flammie over the field (0.69, `flamIn`, `flamDraw`)
- **What was wrong until 0.68:** where Flammie picks the party up or sets it down, he came in and went out at the old 256-px screen's edges, cut off straight, with the field going on beside him. At a landing his tail also vanished
  early. Near a map's edge, where the picture is moved (section 2), he passed that much off the party's place.
- **What the game does** (`$C0:A462`-`$A5CB`; the addresses are in `..\..\som-link\RAM-MAP.md`, "His pickup and his landing on the field"): he isn't sprites but layer 3, the HUD's layer, with a map of its own. His picture is 24 x 12
  tiles. The game writes one column of it a frame as it comes onto its own view, and empties each as it leaves. A landing's scene ends, with the HUD's map back, once his tail has left those 256 px.
- **Now:** `flamIn`, with a frame's first lines, reads the scene and its scroll and works out where he is on the picture being drawn. It decodes him whole, by the game's own tables in the ROM and the characters, colours and light the lines
  have. It marks every line (`dual_wideline[y]` bit 1), and on those the patched `background.cpp` leaves layer 3 out. `flamDraw` then puts him over the finished picture, in front of everything as the game has him, moved with
  the field. After a landing's last frame he flies on at his 8 px a frame until he is past the side. For GRAPHICS his pixels are marked as layer 3's, as the core marks them.
- **Only when it is he:** all 224 lines alike, and every column in the game's own view just what the tables say (`flam` in the driver: way, px, drawn here, a column that wasn't his). Otherwise the core draws layer 3 as before.
- **Only the drawing changes:** no memory of the game's is written, so states, REWIND and RetroAchievements see what they saw.
- **Checked** (`tests/flammiecheck.py`; `..\..\Renders\flammie-pickup-2026-12-28`, game art, local): a pickup, and landings on all 11 maps he can land on before the late story, frame by frame beside a core with
  WIDESCREEN off: the game's own picture is in the wide one to the pixel, and all of him that lies in the picture shows. With his drawing off the memory is the same on every frame. Also at 40 and 48 a side, with NO SLOWDOWN off and with
  GRAPHICS on. At 117 kept places 0.68 and 0.69 play the same (1,053 looks at memory, picture and GRAPHICS' packet, none different). 0.68's core fails the new test.

## 3. Sharp text (`dual_hx`)
**The problem:** in the HD renderer at 1x, bsnes-hd draws a 256-wide line per row. A hires line's two halves are blended, so the game's text lost half its detail: a "T" read as "'".

**The fix:** with `dual_hx` on (always, in the app), the core gives every output row double width:
- 800 x 224 in widescreen, 512 x 224 without.
- An ordinary line's pixels are doubled.
- A hires line keeps both halves.

**Where it's handled:** `ppu.cpp` (the pitch and width), `background.cpp` and `object.cpp` (hires alternation), and `line.cpp` (the output). `somcore.cpp video()` knows a 512+ picture is doubled (`curHx`), and so does `GameView`, which draws it at the game's shape.

## 4. Sprites in the bands (`CULL[]`, `cullSync`)
The game's culls (above) are widened for the drawing only. The immediates of seven instructions in the ROM in memory are rewritten between frames, never during one.
- **The four `CMP` bounds** of `$00:E5F5` and `$00:E80F`: `$E67F`, `$E686`, `$E837`, `$E83D`, `$E844`.
- **A boss's parts** (`$C2:2095`):
  - the `ADC #$0020` at file `0x0220A8`, by the band less the shift;
  - the `SBC #$0120` at `0x0220AE`, by both bands.

| Site (file offset) | Original | New operand |
|---|---|---|
| `0x00E67F` CMP | `#$0100` | + band + s |
| `0x00E686` CMP | `#$FFF0` | - band + s |
| `0x00E837` CMP | `#$0100` | + band + s |
| `0x00E83D` CMP | `#$FFE0` | - band + s |
| `0x00E844` CMP | `#$0100` | + band + s |
| `0x0220A8` ADC | `#$0020` | + band - s |
| `0x0220AE` SBC | `#$0120` | + 2 x band |

**Effect:** pieces are kept from x -16 - band + s to 256 + band + s (-32 for single sprites and bosses). The PPU's ninth x bit still tells them apart: the patched `object.cpp` treats x above 352 + s as negative.

**Safety:**
- `cullCheck` checks every site's opcode and operand against the ROM before any is changed. On another ROM, or a hacked one, nothing is touched.
- With WIDESCREEN off, the original bytes go back.
- `som_cull_set()`, and the driver's `cull` command, say what's set.

The compass and the Mana Fortress over the sky in flight are sprites too, but nothing in the ROM is changed for them: section 5, "What hangs in that sky".

## 5. The sides with nothing to show (`bandsIn`, `wideVideo`, `leavesDraw`)
- **When:** past the end of a map that doesn't loop, or in both bands off the field (menus, the title, scenes, the file select).
- **0.1:** those columns were black.
- **0.2,** option 2 of the renders below:
  - **Past a narrow room's edge: the edge carried on.** In `bandsIn`, a column past a map that doesn't loop takes the map's first or last column of metatiles (`edgeOn`). It is put into the ring like every band tile, for the drawing only, and taken out after. The PPU draws it with the room, both layers, so it fades and changes palette as the game does. `wideVideo` no longer blacks those columns.
  - **The game select screen: its leaves carried on.** `leavesScreen` recognises it: every sampled line is mode 5 with BG1's 32 x 32 map at `$4800` on the main screen. `leavesDraw` then draws BG1 into the sides from VRAM, line by line with each line's scroll (hires: it counts twice) and light. Colours come from the PPU's own light table (`SuperFamicom::dualLight`, added to `bsnes-dual.patch`), so the leaves join the middle exactly and fade with it. The name entry after NEW GAME is the same screen, so it has the leaves too.
  - **0.11, faster** (the name entry felt slow on the Duo): `leavesDraw` runs on the emulation thread after the line threads, so its cost is the frame's. It decoded each pixel's tile and colour on its own; now it decodes a tile's row once for its 8 pixels, and keeps the line's 128 colours at its light (`lit[]`, made again only when the light changes). The same pixels (`sidescheck.py`); on the PC the leaves cost 0.08 ms a frame instead of 0.25 (`nameentry`: 1.80 ms a frame with them, 1.72 without, 1.45 at 4:3).
  - **Anything else off the field** stays black: the title and logo (pictures on black), a load's dark frames.
  - **Test switches:** `dual_edge off` and `dual_leaves off` give 0.1's black sides.
  - **`sides` / `som_frame_info`** now give the columns blacked, the columns past the map (or the screen) on the left and right, and flags: 1 the field, 2 the leaves drawn, 4 the edge carried on, 8 a room drawn as the core draws it (0.14), 16 the log's lines over the width (0.15).

**Where that is (surveyed Nov 30):**
- **Map sizes, read from the ROM:** the first layer-1 piece in each map's placement list sets its size (`0x085000 + 2 x map`; the piece's header gives width and height in 16-px tiles). This matched the size read live in all 10 test places.
- **105 of the 493 maps are narrower than 400 px:** castle and palace rooms, boss rooms, Tasnica, the cannon scenes. A 256-px room leaves 72 px a side; 336 px leaves 32.
- **Inns and shops are 512 px maps** with the game's own black around the room, so the test states' places (mostly inns) never masked a column.
- **Off the field:**
  - **The game select screen** (mode 5, a leafy backdrop on BG1): bsnes-hd doesn't widen this hires screen, so its sides are black even with nothing masked.
  - **The title and logo screens:** pictures on black (mode 3).
- **Menus from the field:** the ring menu and its windows stay on the field, so their sides are the map.

**The renders** (`..\..\Renders\sides-0.1`, made by `tests/sides_mockups.py` from real frames, to pick from before anything was built):
- **Narrow rooms**, four options:
  1. black;
  2. the edge carried on (the map's edge column repeated outward: a room's own dark surround goes on with no seam; out of doors it repeats the place's edge);
  3. a game window in the player's Window Edit style, at 60%;
  4. the game select screen's leaves at 60%, with the window's edge against the picture.
- **The game select screen:** black, or its leaves carried on. These are drawn from video memory: BG1, 4bpp, map `$4800`, characters `$4000`, the scroll counting twice in hires. They match 84% of the middle's pixels, and the rest are under its windows.
- **Reaching the rooms:** `tests/warp.py` points the Potos inn's exit doors at a door into the room wanted (the driver's `rompoke`, tests only) and lets the game take the party there.

**Mode 7** (Flammie's flight, some scenes) is drawn wide by the core itself and left as it is.

**The sky in flight (0.11, whole since 0.70; `skyIn`):** the opening's flight, after the Mana Tree's horizon, and every flight on Flammie: mode 7's land under a mode 1 sky on lines 2-87 (BG1 the clouds, map `$5000`; BG2 the gradient and the horizon, map `$5800`; both 64 x 32). Each map is a ring: the game writes a column only as its own 256 px turn onto it. So the sides showed what the ring still held:
- **until 0.10** black boxes, where a column of BG2 was still empty; 0.11 filled those from the column 32 away (256 px, half the map);
- **until 0.69** clouds and a horizon from another part of the sky, cut off straight at the old screen's edge, while turning and until the next turn.

**Since 0.70** the sides' columns come from where the game takes its own: the ROM holds the whole sky, a byte a row (`..\..\som-link\RAM-MAP.md`, "The sky in flight"). They go in for the drawing only (`bandPut`, taken out after like every band word), and only while the 30 whole columns inside the game's own view are as the ROM says for the scroll drawn. Otherwise BG2 is filled as in 0.11 and the clouds are left alone. `wideinfo`'s first two numbers count the words put, clouds and horizon. `tests/skycheck.py`: the same place in the sky reached from the right and from the left is the same picture; with 0.69's core it never was.

**What hangs in that sky (0.71; `skySnap`, `skyList`, `skyObjsIn`):** the compass (N, NE, E ...: a name every 192 px) and, late in the story, the Mana Fortress. Both are single sprites, in places 64 to 83 of the game's list, and the game drops each piece outside its own 256 px (`..\..\som-link\RAM-MAP.md`, "The sky in flight"). Until 0.70 they went at the old screen's edges.
- **Not by the ROM, as in section 4:** with a third name let in, the game's 20 places can all be taken, and then the loop that hides the rest writes over the whole of its memory. The Fortress's limits also decide whether Flammie lands on it.
- **So for the drawing only.** `skySnap` keeps the numbers the game had at the end of each frame, where the flight's loop waits for the screen: the next picture's sprites were made from them. `skyList` works out every piece of the two from them, as the game does. The pieces the game dropped go into places of the PPU's list that hold nobody, together with the bands' tiles, and come out with them (`dualObjPut`, in the patch). A Fortress cut by the old edge is drawn whole this way, the game's own pieces of it out of sight meanwhile, because they lie over one another.
- **Only where it fits:** the same numbers have to give what the game's own 20 places hold, piece by piece. Where they don't, as on a changed ROM, nothing is added. They fitted on every frame of flight looked at, landing on the Fortress too.
- **`tests/skyobj.py`:** at 72, 48 and 40 px a side, and with GRAPHICS on, the sides show to the pixel what the game's own code draws there (further cores, whose ROM is changed in memory to place the letters and the Fortress further out). Then a state kept in flight, REWIND, and the game's memory and its own sprites beside a core without WIDESCREEN. 0.70 fails it. The driver's `skyobj` says what was added.

**Rooms the field's widening doesn't fit (`roomKind`, 0.13 and 0.14):** the Mana Beast's room.
- **0.12:** wide, map 0x0FD's purple sky stopped at the game's 256 px, with black bands beside it: a hard edge on both sides of the last fight.
- **0.13, kept 4:3,** with black sides, since wide it was broken. The frame counted as off the field: no bands, no shift, the sides black, the ROM's own sprite culls.
- **0.14, drawn wide:**
  - **What the room is** (read on the driver, `..\..\Renders\playtest-0.12\beast43`): mode 7 on lines 8-190. The beast and its purple sky are mode 7's plane. Below that, the HUD's lines are mode 1, with the field's map addresses (`$5000`, `$3800`). The frame-end registers (`bg`, `ppu`, `dualIo`) show only that last mode 1, so read a scene's modes line by line (`lineio Y`: mode `0f7` on the fight's lines).
  - **Where the black came from:** bsnes-hd draws mode 7 wide by itself, so the sky goes on across the width. But `wideVideo` leaves a frame to the core only when the frame-end mode is 7, and here that's the HUD's mode 1. On frames where the field's check passed on the HUD's lines, 0.12 filled the bands from the field's maps still in WRAM (the Fortress's), and 0.13 masked them. With the driver's `opt dual_frame off`, the core's own picture showed the sky whole.
  - **Now:** `roomKind()` gives 0x0FD `ROOM_OWN`. `bandsIn` puts nothing in and moves nothing (`drawCam = -1`, `drawField = false`). `wideVideo` masks nothing (`sides` flag 8). `cullSync` culls sprites for the full width at no shift, as off the field.
  - **Only while the room is up:** lines 64 and 112 must be mode 7 (`OWN_ROOMS` lists the maps). The map number turns 0x0FD while the Fortress's exterior is still on the screen, and unmasked those frames showed the ring's other columns (garbage, the first 0.14 build). The field's own check can't tell them apart (it passed on some frames of the fight), so `roomKind` runs before it. Until mode 7 is up, frames go the usual way (black sides off the field).
  - **`ROOM_43`** (black sides, the ROM's culls) is kept for a room that needs it; none does now.
- **0.15, the slimes' rooms** (found by looking at every other boss fight): the Lime Slime's (0x1E9) and the Dread Slime's (0x1E8) are built as the Mana Beast's: the slime is mode 7's plane (lines 64 and 112 mode 7, the HUD mode 1), and the room's crystals are sprites. 0.14 took some of their frames for the field (the HUD's lines pass its check) and filled the bands from the field's maps still in WRAM, rows of the wrong tiles; other frames it masked black. With `dual_frame` and `dual_bands` off, the core's own picture has the slime's backdrop and the crystals across the width. Both are now in `OWN_ROOMS`. Every other boss room is mode 1 (below, "The boss rooms").
- **To add a room:** name its map in `roomKind()`. Look first with `dual_frame off`: if the room's own layers already reach past 256 px, it's `ROOM_OWN`.

## What was checked
**The ending (0.13):** reached on the driver from `17_The_End_s3` by pointing the Potos inn's exit trigger at the ending's events in the ROM in memory (`rompoke`, tests only). Event 0x429 leads through the Fortress's exterior into the Mana Beast room. Event 0x42F, the beast's end, leads to 0x4FD: the montage over 17 maps, then "The End". Each was run wide and 4:3 side by side.
- **The Fortress's exterior (0x0FF)** is a field map: wide, it matches its 4:3 picture through the scene.
- **The montage:** every place matches its 4:3 picture, with more of it on each side, and the credits' text sits where the game puts it. The snowy cliff (a 256-px room) is centred, as every narrow room is.
- **"The End":** the 4:3 picture on black (off the field).
- **The Mana Beast room:** broken before 0.13 (above). On the 0.13 driver, from frame 5,160 in 0x0FD, `sides` reads off the field, and the sky stays within the game's 256 px with black sides.
- **The fight to its end** (the beast's HP set to 0 in memory; the bot's swings never reach it). On 0.13 the beast, its death and the white flash all stay inside the 4:3 frame. After them comes the game's mode 7 fall over the world, still in 0x0FD. The core draws it wide as all mode 7 (`sides` 0 blacked), with the sky across the bands; one cloud at the left band's top edge ends straight, as in the opening's flight. Then the montage.
- **0.14, the room wide:** the fight played again to its end, a picture every 120 frames (`..\..\Renders\playtest-0.12\beast43\v014`). `sides` reads flag 8 (the core's picture, nothing masked) from frame 5,340, the room's first mode 7 frame, through the death and the fall, until the montage's first map. The sky fills the width on every frame, and the beast's wingtips run out into the sides. Over frames 5,400-9,240, no side pixel has a colour missing from the game's own 256 px within 4 rows. Frame 5,160 (the map word already 0x0FD, the exterior still on the screen) is drawn as the exterior's field, its machinery carried on into the sides as on any field.
- **A save state in the room**, loaded again: 0.13 gave black sides from the first frame after the load. 0.14 gives flag 8 from the first frame, the sky lit in the left side (810 of its sampled pixels). `wideLoad` clears the room's kind and `bandsIn` sets it again at the frame's first lines.
- A door warp straight into 0x0FD shows garbage tiles in both modes: the room's graphics are loaded by the event, so reach it through 0x429.

**The playtest (0.13, `tests/playtest.py`):** all 68 test states, a minute of play each by a bot. Every 60 frames it checked for band columns black beside a lit game column, and for a seam at the band's edge. No seam (the 11 flags are a Matango pillar's own edge at x 72); the black flags are all the game's own black around inns and shops (512-px maps). Pictures from every area by eye (`..\..\Renders\playtest-0.12\wide_tour.png`). The write-up: `..\..\Secret of Mana - playtest 2026-12-02.md`.

**Smoke test** (`tests/smoke.py`, passes):
- The picture is 800 x 224 with 72 px bands, and 512 x 224 with WIDESCREEN off.
- The cull is set with WIDESCREEN on, and the ROM's own bytes are back with it off.

**By eye** (`Renders\wide1`):
- **18 places**, each as loaded and after walking right (`map_XXXX.png`, `map_XXXX_r.png`): the bands' tiles from the maps, the stop at the edges, a forest that loops.
- **A walk through the Upper Land** (`ul_*.png`).
- **The cull on and off** in the Haunted Forest (`cull_hf_*.png`): monsters in the bands only with it on.
- **Dialogue boxes 4:3 with the field beside them** (`talk_*.png`).
- **The text** with WIDESCREEN on and off (`..\boot\hx_select_*.png`).

**The game's memory** (`tests/widetwin.py`):
- **How it runs:** two drivers from the same state with the same random walking, swings and menu presses. One has WIDESCREEN on, the other off; both have NO SLOWDOWN on and ALLIES KEEP UP off.
- **What it compares:** all of WRAM every 30 frames, except the OAM buffer `$0800-$0A1F` and the direct page's scratch `$00-$1F`.
- **Result on 2026-11-30:** 1,500 frames from each of six states, 300 comparisons.

| State | Result |
|---|---|
| Ice Country, Lofty Mountain part 2, Potos | equal at every check |
| The Upper Land, Pure Land | 3 rows differ: `$0050`, `$0070`, `$0120`. These hold the sprite builders' own counters (`$59`-`$5A`, `$7C`-`$7D`, `$0120`-`$0121`), which count the extra pieces drawn. Nothing else |
| Haunted Forest | 78 rows differ, from frame 1310 on |

**The Haunted Forest drift**
- **The first difference** is `$7E:1E10`.
- **Its cause, found with the watch hooks:** the extra sprite work moves where in the frame the CPU leaves the sound driver's upload loop (`$C3:04A3` against `$C3:04B0`). From there the frame's timing differs, and with it what the game does with its frame-counted randomness.
- **What it means:** the widened culls change no decision of the game's. The extra drawing costs CPU time, and the game is sensitive to when its work ends in a frame, even at 200%.
- **Open:** a long play hasn't shown whether this matters. The test does not pass as it stands, and that is said wherever its result is given.

**The sides as built** (`tests/sidescheck.py`, 0.2, passes):
- **Nine narrow places** (Elinee's castle, the Ice Palace, the Imperial Palace, the Palace of Darkness, Pandora Castle, the Matango shop, Tasnica outside, Tasnica's throne room, and since 0.15 Wall Face's room in place of the Lime Slime's): every side pixel equals the map's edge column carried on, 7,168 to 60,928 a place, and none is black.
- **The Lime Slime's room (0.15):** drawn as the core draws it (flag 8), nothing blacked or carried on, with `dual_edge` on or off. Up to 0.14 it was one of the narrow places, and the test passed there: it compares the sides with the Dual's own edge rule, so it can't say whether that rule fits a room. In the 0.14 survey's pictures of the fight (`..\..\Renders\bosses-0.15\1e9`) the sides were tiles that aren't the room's, or black.
- **Halfway through the fade on the way out** (light 10 of 15), in the seven places with a way out downward: the same.
- **The drawing only:** after a random walk, WRAM and VRAM are byte-for-byte the same with the fill on and off.
- **The game select screen:** all 64,512 side pixels equal its backdrop decoded independently in Python (within the RGB565 rounding).
- **Switched off:** with `dual_edge` and `dual_leaves` off, the sides are black as in 0.1.

**The opening (0.11), wide against 4:3:** two drivers in lockstep from the file select's NEW GAME (a scratch script, every 60 frames for 3,840 frames, pairs in `..\..\Renders\bugs-0.10\compare`): maps 8, 176-179, the flight and the log (256). The middle 256 columns equal the 4:3 picture except where the picture is moved at a map's edge (section 2); map 179 is no longer taken for looping, and its left band has the sky; the flight's bands have no black boxes (`wideinfo` counts 48-384 words put while the game's columns are missing, then 0).

**The opening (0.15), its two faults above, the black column beside the tree and the log cut short:**
- **The tree's horizon (map 179):** from NEW GAME, wide against 4:3 every 30 frames from frame 1,900 to 3,250 (`..\..\Renders\opening-0.15\tree15`): the middle 256 px equal the 4:3 picture on every frame, no column of backdrop in either side (the pillar test: a black run of 24 rows or more in the wide picture that the 4:3 one hasn't, none), and the clouds, the mountains and the land run on into both sides with no seam. The text frames and the fade are off the field (black sides) as before.
- **The log (map 256):** above, section 2.
- **Seen, not changed:** in the log scene the wide picture's own columns 0-1 and 242-255 differ from the 4:3 picture (the same cliff, other tiles; 2.4% of the middle), the same with `dual_log off`, so 0.14 had it too. Not looked into.

**The Mana Tree's last scene (0.72), the bare strip on its left:** `tests/treecheck.py` at 48 a side: the whole scene wide beside 4:3, the middle 256 px equal, no strip of one colour in a side (0.71's core fails it), and the scene by eye at 48, 72 and 40. The picture's places elsewhere: `tests/edgewalk.py --ws 48`, 393 maps walked both ways, none failed; 0.71's core and this one at 117 kept places (1,053 looks), memory, picture and GRAPHICS' packet the same at all; `tests/sidescheck.py` at 72, 48 and 40, `tests/skycheck.py`, `tests/skyobj.py`, `tests/flammiecheck.py`, `tests/tethercheck.py`, `tests/smoke.py`, `tests/rewindcheck.py`.

**The boss rooms (0.15).** Every boss's place found in the ROM (`bossrecs.py`, a scratch script: the maps' object records, header at `0x080000 + w16(0x087000 + 2 x map)`, 8 bytes a record, species 87-127 the bosses), the record's event flag set inside its range, and the room reached with `warp.py`. Then two drivers in lockstep, wide and 4:3, 1,500 frames each, A tapped now and then and the party's HP kept full (tests only). Every 60 frames: `sides`, the modes of lines 64/112/200, band columns black where the 4:3 edge isn't, band colours the middle hasn't within 4 rows, the boss on the screen. Pictures every 120 frames in `..\..\Renders\bosses-0.15\<map>` (game art), looked at by eye.

| Kind | Rooms (map) | What the wide picture does |
|---|---|---|
| Mode 1, a map wider than the picture | Mantis Ant (104), Tropicallo (122), Spikey Tiger (136), Spring Beak (03C), Jabberwocky (08F), Fire Gigas (1EF), Tonpole (115), Great Viper (145), Minotaur (15B), Mech Rider (154, 064, 0ED), Kilroy (13D), Vampire (198), Boreal Face (04F), Metal Mantis (179), Snap Dragon (1AE), Hexas (1A2), Aegagropilon (0EE), Blue Spike (06F), Gorgon Bull (077), Dragon Worm (0CC), Axe Beak (0D5), Thunder Gigas (0E2), Snow Dragon (0E6), Red Dragon (0E7), Blue Dragon (0E8), Buffy (0F4), Dark Lich (0F5, 0F6) | The field's way (`sides` flag 1): the room and the boss go on into both sides. Black band columns where a room has its own dark surround past its walls; colours the middle lacks where the sides show other parts of the room |
| Mode 1, a narrow room | Frost Gigas (16C), Doom's Wall (197), Wall Face (0A6), Kettle Kin (02E), Tonpole (169), Hydra (1B2) | The room's edge carried on (flag 5), as in every narrow room since 0.2; Wall Face's and Hydra's walls repeat in stripes |
| Mode 7 over the HUD | Lime Slime (1E9), Dread Slime (1E8), Mana Beast (0FD) | Drawn as the core draws it (`ROOM_OWN`, flag 8): the slime's backdrop and the room's crystals across the width. **0.14 was wrong in the slimes' rooms** (section 5); fixed in 0.15 and checked again (`v15_1e9`, `v15_1e8`: flag 8 on every sample in the room) |

- **Reaching them:** a record's flag set to 0 when its range is 0-F broke the warp (Boreal Face's flag `00`, which the game uses from the start: the door led to another map), so such a flag is left alone.
- **Not seen to the end:** in Frost Gigas', Gorgon Bull's, Snow Dragon's and the second Dark Lich's rooms the party still fell partway with its HP kept full every 10 frames, so the fight is seen from its start to the fall (the boss on the screen in 8-20 of 25 samples). Snap Dragon was on the screen in 2 of 25 samples (the room seen; the boss mostly not). The rooms' pictures up to then were right.
- **What that covers:** 43 records on 39 maps, 35 boss names; every map was reached (the Mana Beast's through the ending's events, 0.13). A boss that no map record names (one an event puts there, if the game has any) wasn't looked for.

**The boss audit (Dec 10, 0.41's core).** The same 39 rooms, reached the same way, each fought by three drivers in lockstep:
- **W:** wide, as built.
- **P:** wide, with the boss-part fix (finding 1) made in memory with `rompoke`.
- **N:** 4:3.

Each fight ran 6,000 frames: A tapped, the party's HP held at 999, and every boss's HP set to 0 at frame 4,800 so its death is seen. Every 4 frames (1,500 samples) the script compared:
- P against W: the fix's effect.
- P's middle 256 against N at the frame's shift. A pixel counts only where it differs both at the shift and at offset 0, so the HUD staying 4:3 isn't counted. Window edges over a shifted field still count, and those were looked at by eye.
- The game state, W against N and P against W: the boss records, the party's places, the cameras.
- The band columns, black and junk.
- Which layers the bands cross a map's edge on.

The 14 rooms with a finding were then run again at 40 a side. The script is `bossaudit.py`, in the session's scratchpad `audit\` (not kept in the project). Pictures of every flagged frame are in `..\..\Renders\bosses-0.41` and `bosses-0.41-ws40` (game art, local).

The findings:
1. **The boss-part drawer puts right-side pieces 256 px left.** `$C2:2095`, the drawer `CULL` widens, sets a piece's ninth x bit from the sign of x (`$C2:2116` LDA `$9A`, ASL, BCC; the same at `$C2:2179`). That is right for -32..255, but a piece at 256..256+ws gets the bit clear and is drawn inside the game's own view.
   - **Rooms:** 12 (the table below). The Snow, Red and Blue Dragons' necks and tails show at the screen's left while the head is at the right. Wall Face's and Metal Mantis' beams show on the wrong side. The Mech Rider shows as a broken copy as he drives in from the right, as a tester had seen. The Dread Slime room's crystals show as a second set in the left middle. Boreal Face and Hexas have it only in their death flash.
   - **The left side** is right.
   - **The fix:** ASL to LSR at file `0x022118` and `0x02217B`. Bit 8 itself is the same as the sign for the game's own range. With it, none of the 12 rooms has such a frame left, and P's game state was W's at every sample in every room.
   - **At 40 a side:** the same rooms, with fewer frames (the band is narrower).
   - **Fixed in 0.42 (`CULL_BYTES`):** the two bytes are set with the culls while they're widened, the ROM's own when they're not; `smoke.py` checks both ways.
2. **Layer 2 past its own map's edge, the desert only (0x154).** Layer 2 is a 624-px cloud-shadow map the game scrolls and wraps by itself. `bandsIn` takes wrap or carry for both layers from layer 1's `loops`, so it carries layer 2's edge on: stripes in the right side in 270 samples, and in the game's own last 8 columns in 800.
   - **Fixed in 0.42:** layer 2 wraps by its own map unless that map is narrower than the wide picture (section 1, "Layer 2 wraps by its own map").
3. **Vampire's room slides on entry (0x198).** Layer 1 is drifting clouds (480 wide, looping) and layer 2 the platform (352). Until the clouds' loop is seen (`loopsSeen`, 4 frames running), `shiftFor` takes the clouds' camera for the field's. The whole field slides right as they drift, 34 to 72 px (to 40 at 40 a side) over 84 frames, then jumps back to 0 when `loops` turns on. This happens on every entry. No other room jumps like this.
   - **Fixed in 0.42:** 0x198 at 480 is listed as looping from its first frame (`LOOPS_KNOWN`; "Looping maps").
4. **The first Dark Lich's sides show a map the game isn't drawing (0x0F5).** Its layer 2 is 1920 x 1920 in memory, and its tiles in video memory differ from that map almost everywhere: the ring check (`view`) gives 780 tiles every frame. The held copy (`heldOrLive`, `HOLD` 8) gives out, and the bands come from memory. The result is a dotted grid in both sides where the game's own view is black below the floor, and the same dots in the game's own first and last 8 columns (the partial metatiles `bandsIn` fills). It shows in 284 of 1,500 samples, while layer 2 is on the main screen. The second Dark Lich (0x0F6) has no layer 2.
   - **Fixed in 0.42:** a layer whose ring disagrees with its map in more than half its tiles, with no copy to hold, gets no band tiles (section 1, "A layer that isn't its map").
5. **The game's last 8 columns in two narrow rooms.** Wall Face's room (0x0A6, 352 wide) and Hydra's (0x1B2, 368) have the game's view running 7-8 px past the map's edge, where the 4:3 game shows black. The Dual carries the edge column on from the edge itself, so the stripes start 8 px inside the game's own 256 (1,050 and 413 samples). This is the narrow-room rule working as designed. At 40 a side neither room is narrow, and it doesn't show.

Not faults:
- **Windows and the HUD over a shifted field:** Blue Spike, Blue Dragon, the Grand Palace's Mech Rider, Aegagropilon, Buffy, Vampire and Spikey Tiger. The field moves and the windows stay 4:3, as designed; each window looked at matches 4:3's in its own place.
- **Strips 1-7 rows high on a boss, for a frame:** Jabberwocky 37 samples, Axe Beak 44, the Dread Slime 27, Dragon Worm 19, Hexas 11, Great Viper 6. The 4:3 picture has the strip and the wide one is whole.
  - The sprite list is the same in both (checked at two frames), and it isn't the sprite limit (4:3 run without it: the same strips). The cause wasn't found.
  - The Mana Beast's room (mode 7) has a similar 7-row difference in 2 samples.
- **The game drifting from 4:3** (the drift `widetwin.py` knows): the desert's Mech Rider at frame 1,108, the Lime Slime at 1,796, the Dread Slime at 2,892. From then on the wide game is a different game, and its picture was held only against W.
- **A boss in a side with nothing drawn there:** Spring Beak and the Grand Palace's Mech Rider have their records at the picture's top edge (Spring Beak's flames are drawn in the left side's top corner). The Mana Beast is mode 7, not sprites. Boreal Face's other two records are a plant on the screen and one below the picture.
- **Tonpole's room (0x169)** changes map at frame 5,444: the room's own exit after the fight.

Coverage:
- Every boss's death was started. In 28 rooms the record was gone by frame 6,000. In 11 it stayed to the end: Boreal Face, Wall Face, Axe Beak, Buffy, the first Dark Lich, Tropicallo, Vampire, Hexas, Hydra and both slimes.
- Frost Gigas, Gorgon Bull, Snow Dragon and the second Dark Lich (not seen to the end in 0.15) were seen to their deaths.
- Snap Dragon was on the screen in 33 of 1,500 samples: the room was seen, not the fight.
- The three Gigas were on the screen about half the time (they turn to wisps).

The findings by number; for finding 1, the samples (of 1,500, at 72 a side) it showed in:

| Map | Boss | Result |
|---|---|---|
| 104 | Mantis Ant | Fine |
| 122 | Tropicallo | Fine |
| 136 | Spikey Tiger | Fine |
| 03C | Spring Beak | Fine |
| 08F | Jabberwocky | Fine (4:3's strips) |
| 1EF | Fire Gigas | Fine |
| 115 | Tonpole | Fine |
| 145 | Great Viper | Fine (4:3's strips) |
| 15B | Minotaur | Fine |
| 154 | Mech Rider (desert) | 1 (441); 2; drifted at 1,108 |
| 13D | Kilroy | Fine |
| 16C | Frost Gigas | Fine (narrow) |
| 197 | Doom's Wall | Fine (narrow) |
| 198 | Vampire | 3 |
| 0A6 | Wall Face | 1 (10, a beam); 5 |
| 04F | Boreal Face | 1 (61, its death flash only) |
| 064 | Mech Rider (Empire Castle) | 1 (187) |
| 179 | Metal Mantis | 1 (7, a beam) |
| 1AE | Snap Dragon | Fine where seen; the fight not seen (it needs flag `41` set, found Dec 23: below) |
| 1A2 | Hexas | 1 (54, its death flash only) |
| 1B2 | Hydra | 5 |
| 0EE | Aegagropilon | 1 (2) |
| 06F | Blue Spike | Fine |
| 077 | Gorgon Bull | Fine |
| 02E | Kettle Kin | Fine (narrow) |
| 1E9 | Lime Slime | Fine (mode 7); drifted at 1,796 |
| 169 | Tonpole | Fine (narrow) |
| 0ED | Mech Rider (Grand Palace) | 1 (393) |
| 0CC | Dragon Worm | Fine (4:3's strips) |
| 0D5 | Axe Beak | Fine (4:3's strips) |
| 0E2 | Thunder Gigas | Fine |
| 0E6 | Snow Dragon | 1 (119) |
| 0E7 | Red Dragon | 1 (170) |
| 0E8 | Blue Dragon | 1 (69) |
| 0F4 | Buffy | Fine |
| 0F5 | Dark Lich | 4 |
| 0F6 | Dark Lich (second) | Fine |
| 1E8 | Dread Slime | 1 (898, the crystals); drifted at 2,892 |
| 0FD | Mana Beast | Fine (mode 7) |

**The recheck on 0.42 (Dec 10).** The 15 rooms with a finding (the 14, and Hydra) were fought again the same way, on the 0.42 core, at 72 a side and at 40, five rooms' drivers at a time (the first run at 40 had WSL run out of memory). The drawer's bytes are now the build's own, so P is W. Pictures in `..\..\Renders\bosses-0.42` and `bosses-0.42-ws40` (game art, local).

| Finding | Rooms | 0.41 at 72 / at 40 | 0.42 at 72 / at 40 |
|---|---|---|---|
| 1, the drawer | the 12 | 2,411 / 1,748 samples | none / none |
| 2, the desert's layer 2 | 0x154 | 22,882 / 22,882 pixels differing in the game's last 8 columns | none / none |
| 3, Vampire's slide | 0x198 | jump at frame 84, 19 samples sliding | no shift from the first frame, no jump |
| 4, the first Dark Lich | 0x0F5 | 284 / 284 samples | none / none |

- **Seen by eye:** the desert at frame 480, where 0.41 had stripes in the right side: the cloud shadows go on wrapped. The first Dark Lich at frame 2,160, where 0.41 had the dotted grid in both sides: black, as the game's own view below the floor.
- **The rest as 0.41's,** sample for sample at 72: finding 5 (Wall Face's and Hydra's last columns), the windows and HUD over a shifted field (Blue Dragon, the Grand Palace's Mech Rider, Aegagropilon, Vampire), 4:3's strips on Hexas and the Dread Slime, and the drift at 1,108 and 2,892. At 40 the same, and Hydra has 100 samples of small differences inside (the frames where it has them at 72); 0.41 wasn't run there at 40.
- **The other band rules across the test states:** in 900 walked frames at each of the 68, the layer-2 wrap acts only in the Haunted Forest (checked against 4:3, section 1) and a layer is never left out. `smoke.py`, `sidescheck.py` at 72, 40 and 48, `torncheck.py` in both modes and `playtest.py` over all 68 states pass.
- **0.41 against 0.42 in the playtest:** a 0.41 driver (its `somwide.inc` from its source zip, built as `drive41`, `SOM_DRIVE`) and 0.42's played the same 68 states. 0.42 run twice is identical sample for sample. Against 0.41, 64 states' wide checks are the same at every sample, the game never parted, and the 50 state-maps flagged black are the same 50. The other 4 are the Haunted Forest: the same black (none), the seam readings at the right edge different (larger in 18 samples, smaller in 16, none flagged in either).

**Not checked yet:**
- the bands against a reference frame by frame (Soul Blazer's `bandcheck.py` / `bandframes.py` have no Secret of Mana version);
- every place: 18 by eye at first, and since 0.13 the 52 maps the playtest walked;
- the boss rooms at 48 a side (TV 4:3);
- Snap Dragon's fight with the sides looked at closely. How to reach it (Dec 23, `tests/camcheck.py`): story flag `41` at 1 on
  the way in. At 0 a scene ("can't move!") sends the party out first, which is what the audit saw. With it set the boss was
  on the picture for all of a 4,300-frame visit;
- Mode 7 beyond the opening's flight, the ending and the three mode 7 boss rooms;
- anything on a device.

## Open issues
- **The boss audit's four faults** (Dec 10, above): fixed in 0.42 and gone in the recheck at 72 and 40; not yet seen on a device.
- **The sides' art** (section 5): built in 0.2, option 2 of the renders. Not seen on a device. Outdoors (Tasnica's outskirts) the edge carried on repeats the place's edge in stripes; a fade toward the screen's edge would soften it.
- **The drift in `widetwin.py`** (above).
- **The game's own despawn** (`$00:FC2E`) removes or parks objects outside -64..319 px once a map holds 10 or more (4 or more where weapons are drawn).
  - The bands reach -72..327, so a monster in the outermost 8 px of a band may be parked by the game while it could be seen.
  - Widening that test would change the game, so it's left.
  - Not seen in the renders.
- **Speed on a device:** each frame is 800 x 224 (the rows doubled for the text), and the bands' tiles go in and out around every batch of lines. The line threads share the drawing; whether that holds 60 fps on the Duo Lite is unknown.
- **A zoomed-out view** (more rows as well as wider sides): a feasibility only, not built, in `..\..\Secret of Mana - zoomed-out view feasibility 2026-12-16.md`. In short: the SNES draws 224 lines, a sprite's y has 8 bits and the game already uses all 256 values, and the despawn above stops the sides at 64 px; extra rows would be drawn by the core after the frame, as the bands are.
