# The sizzle reel's scripts (Dual 0.19 / Link 0.15)

These make `..\..\..\Renders\Sizzle reel renders 2026-12-03\`: one MP4 per feature, 10-12 s each, named for what it shows.
There are no captions: the only things on the picture are what the apps draw, plus a white disc where a finger taps the
Link screen (it fades in about half a second).

## How a clip is made
`rig.py` (class `Rig`) films in lockstep, so nothing depends on the PC's speed:
- **The game:** the desktop driver (`tests/dualdrive.py`, bsnes-hd as the Dual builds it) with NO SLOWDOWN, WIDESCREEN and
  ALLIES KEEP UP on. Each film frame (30 fps) runs the game 2 frames (6 with FF), then takes the picture.
- **The Link screen:** the page from `..\..\..\som-link\page`, in headless Chromium at 640 x 480 CSS, 2x (the Duo's lower
  screen). It reads the driver's memory through a small server that answers as `MainActivity.LinkBridge` does. Its clock
  is Playwright's, moved 33.3 ms a film frame.
- **The pause menu and launcher:** `app/assets/menu` at 1920 x 1080, through the same kind of server (`Host`).
- **The on-screen messages** (QUICK SAVED, PLAYER 2: PRESS START TO JOIN): drawn as `GameView` draws them, in the ROM's
  font.
- **The frame:** 2000 x 2240, the top screen (1920 x 1080) at 40,40 and the lower one (1280 x 960) at 360,1240, sent to
  ffmpeg (libx264, crf 18). `end()` checks the length with ffprobe and copies the clip to the output folder.
- **A contact sheet** per clip (12 frames at a quarter size) goes to `..\..\..\Renders\sizzle-0.19 sheets\`.

`clips.py` holds what happens in each clip: the state, the warp, the bot or the fixed presses, and the taps (in the page's
canvas pixels, 299 x 224, or found from the page's own test hooks).

## Running it (WSL)
The folder has spaces, so run it through a script, in the background, with WSL held up:
```bash
bash tests/sizzle/film.sh all            # every clip (about 15 minutes)
bash tests/sizzle/film.sh map lives      # some, by key
```
From PowerShell, keep WSL's VM up for the run (a detached job dies when the VM stops, and `/tmp` goes with it), and log
on the Windows side:
```powershell
Start-Process wsl.exe -ArgumentList '-e','sleep','3600' -WindowStyle Hidden
```
`film.sh` logs to `$SIZZLE_LOG` (default `/tmp/som_sizzle.log`): set it to a `/mnt/c/...` path in a small wrapper script.

Keys: `wide text narrow tree flight log boss noslow allies players menustates pagestates launcher map lives hint arrow
party gear fight chest shop watts ff windows` (and `test`, a quick check of the rig).

## What it needs
- `~/som-work` (the ROM, the test states: `states/srm`, `states/opening`, `states/shop`, and the hand-made ones).
- The desktop driver: `bash tools/build_native.sh host`.
- Python 3 with numpy, Pillow and Playwright's Chromium; ffmpeg and ffprobe.

## Looking for places
`probe.py` takes strips of frames (game pixels) from states or warped maps, to choose where a clip is filmed:
`states`, `narrow`, `boss`, `warpfields`, `opening`, `fields`. Its pictures go to
`..\..\..\Renders\sizzle-0.19 sheets\probe` (game art: they stay on this PC).

## Notes
- **The FOUND card after a warp.**
  - **How the page judges a find:** it keeps the bag "in play" from its once-a-second read. While a scene holds the party, it compares that with the bag it reads then.
  - **What went wrong in the rig:** the page's first read came before the state was loaded, so its bag in play was zeros. That read counted as fresh for about a second. A warp's arrival is a scene, and one in that second made FOUND list everything carried.
  - **The fix in the clips:** the page watches for 1.5 s (45 film frames) before anything happens (`warped()`, `r.warm(45)`). The opening's clips have the page watching from the state's first frame.
  - **On a device:** the same could happen after CONTINUE or a load, with a scene starting within about a second (the output folder's README, "Found while filming").
  - **Fixed in Dual 0.20 / Link 0.16** (the page's `bagWatch`; `tests/foundcheck.py`). The clips keep their 1.5 s warm-up, so they film the same.
- **The chest's clip (21)** plays clip 15's winter part again: the same presses from the same state give the same play, and the Steamed Crab it kills drops a chest. Nothing is poked. `chest_bot` opens it:
  - a dropped chest is the dead monster's own slot, its +$180 $FA, then $EA (not the species $56 a map's records use);
  - whoever walks into it pushes it;
  - B opens it, facing it from its side on its row, about 11 px off; A does nothing;
  - it opens only about 2 s after the kill.
- **An earlier search for a drop** (save, rewind, idle frames) found none in about 70 kills: it looked for $56 only. The kills came on the same steps after every rewind.
- Pictures and clips hold game art: they stay in `..\..\..\Renders`.

## The second reel: GIFs (Dual 0.21 / Link 0.17)
`reel2.py` makes `..\..\..\Renders\Sizzle reel 2 GIFs 2026-12-03\` (its README lists the clips), with contact sheets in
`..\..\..\Renders\sizzle-2 sheets\`.
More scenes of the same features, with the AI grid and the screen modes in several clips each.
```bash
bash tests/sizzle/film2.sh all                 # 11 GIFs, about 6 minutes; logs to $SIZZLE_LOG (default /tmp/som_sizzle2.log)
bash tests/sizzle/film2.sh ai_keep panel       # some, by key
```
Keys: `ai_keep ai_charge ai_act wide_off shape panel side miss mapzoom boss todo` (and `test`).

`Rig2` (in `reel2.py`) is `Rig` with 0.21's bridge and the screen settings:
- **The bridge:** `loads`, `misses` and `aiSet` answered from the driver (`misses 180`, `aiset k cell`); the menu's
  `/set` works on the driver at once (`opt dual_wide`, `dual_misses`) and on the picture (SHAPE, INTEGER SCALE, the
  layout).
- **The layouts:** `second` (the Duo's two screens), `panel` (ONE SCREEN: the page at 624 x 468 CSS in a 1440 x 1080
  panel that slides in 260 ms, decelerating, with `PanelArrow`'s arrow), `side` (SECOND DISPLAY off, LINK SIDE PANEL on:
  the game in 1280 x 1080, the page at 277 x 468 in the 640 x 1080 beside it). The lower screen is black when the app
  puts nothing there.
- **MISS over the game** as `GameView.drawMisses` draws it, from `MainActivity.missPopups`'s rule.
- **Taps** land wherever the page is (`css()`, `screen_of()`), with a disc on that screen.
- **The GIF:** a lossless 800 x 896 intermediate, then one palette (`palettegen stats_mode=full`) and `paletteuse
  dither=none` at 15 fps.
- **Map changes on film** are logged ("MAP CHANGED") and counted in the clip's line. `warp.py` leaves the party at the
  door it came in by, so a bot that walks can go straight back out: the first run's clips 02 and 06 did (a load's black,
  then the page's quiet hold). Clips 02, 06 and 07 now only fight what comes.
- **The page's size** changes on the main thread at the next step: `/set` comes on the server's thread, and Playwright
  answers only the thread that started it (the first run's ONE SCREEN kept the page at 640 x 480).

## The third reel: MP4s of 20 s (Dual 0.22 / Link 0.19)
`reel3.py` makes `..\..\..\Renders\Sizzle reel 3 MP4s 2026-12-03\` (its README lists the clips), with contact sheets
(16 moments each) in `..\..\..\Renders\sizzle-3 sheets\`.
More of the same features: the AI grid and the screen modes, at least two clips each, 20 seconds
a clip.
```bash
bash tests/sizzle/film3.sh all                 # 8 MP4s; logs to $SIZZLE_LOG (default /tmp/som_sizzle3.log)
bash tests/sizzle/film3.sh ai_moon overlay     # some, by key
```
Keys: `ai_moon ai_both ai_panel wide original one overlay side` (and `test`).

`Rig3` (in `reel3.py`) is `Rig2` filmed as the first reel films (2000 x 2240, 30 fps, H.264 CRF 18, the first reel's
backdrop), with:
- **0.22's version strings** in both bridges and `/menuinfo`.
- **The pause menu's LINK SCREEN.** `menu.js` shows the row only while the page is on no screen (`linkShown` false:
  SECOND DISPLAY off with no side panel, or ONE SCREEN with the panel shut), so SETTINGS is one row further down then
  (`to_settings(t, link_row=True)`). `Host.showLink(true)` is answered as `MainActivity.MenuBridge.showLink` does: in
  ONE SCREEN it opens the panel, otherwise the page goes over the whole top screen (`DualLayout`'s linkMode 2, 832 x 468
  CSS) with the game running under it. `overlay_off()` is MENU on the controller taking it away.
- **Rig2's path list** is now `Rig2.PATHS`, so a subclass can answer another bridge call (`/showlink`).

What the refilms taught:
- **Pick rooms at least ~1024 px wide for WIDESCREEN.** The picture is 400 px wide, so a 640-wide room (the Imperial
  Palace's 2nd floor, Gaia's Navel's entryway) shows black past the map's edge. Pick rooms where monsters are already
  standing too: in both 640-wide rooms the only monster was dead or out of reach within 2 s.
- **A town walk can still find the door it came in by.** Pandora's square loop went back up through the forest gate.
  The fix was a walk down into the town first, then side to side only.
- **menu.js keeps the cursor's row number when rows come and go.** After LAYOUT back to SECOND SCREEN, LINK SCREEN leaves
  the pause page and the cursor lands on RESET, not SETTINGS (clip 06, for a beat before the last BACK). It's menu.js,
  so the Duo should do the same (not checked there); RESET still asks first.

## The fourth reel: GIFs again (Dual 0.22 / Link 0.19)
`reel4.py` makes `..\..\..\Renders\Sizzle reel 4 GIFs 2026-12-03\` (its README lists the clips), with contact sheets
(12 moments each) in `..\..\..\Renders\sizzle-4 sheets\`.
```bash
bash tests/sizzle/film4.sh all                 # 8 GIFs of 12 s; logs to $SIZZLE_LOG
bash tests/sizzle/film4.sh ai_both split_tb    # some, by key
```
Keys: `ai_side ai_over ai_both split_lr swap_gap split_tb integer side_swap` (and `test`).

`Rig4` (in `reel4.py`) is `Rig3` written as GIFs again (`Rig2.rec` and `Rig2.end`: 800 x 896, 15 fps, reel 2's flat
backdrop), with the rest of `DualLayout.compute`:
- **Which layout.** ONE SCREEN gives the panel. Otherwise SPLIT side by side or top and bottom wins, then SECOND DISPLAY,
  then the side panel, then the game alone. `_apply` works the mode out again whenever LAYOUT, SECOND DISPLAY, SIDE
  PANEL, SPLIT, SWAP or HINGE GAP changes, and asks for the page's size again at the next step.
- **The panes** (`panes()`): side panel game 1280 x 1080 and page 640 x 1080; split side by side `(W - gap) // 2` each
  side of the gap, top and bottom the same down the height; gap = HINGE GAP dp x 2.31 (1920 px = 832 dp). SWAP SCREENS
  exchanges the two only when there are two panes in the window. The page's CSS size is its pane in px / 2.31, so the
  side panel's swap gives it 555 x 468 and top and bottom 832 x 234.
- **Its own `/menuinfo`:** `screens.how` (`external`, `panel`, `side`, `single`, `split`), `screens.split` (1 side by
  side, 2 top and bottom) and `linkShown` as `MainActivity.linkVisibleSomewhere` gives it, so `menu.js` shows HINGE GAP
  only in a split and LINK SCREEN only while the page is on no screen.
- **Not modelled:** SPLIT with SECOND DISPLAY on (the page stays on the second display, half the window empty). The rig
  logs it if a clip asks for it, and every split clip turns SECOND DISPLAY off first.
- **`reel2.py`'s `_view`** now logs the page's size itself (it was in `step()`, which looked up `VIEW[mode]` and would
  have failed for the split modes).

What the refilms taught:
- **The Haunted Forest's rooms end in a repeated column with WIDESCREEN on.** Past the right edge of its second room the
  picture carried one column of tiles on; another place with a wide map was picked (the lost city).
- **The fighting bot will chase a monster through a door.** In the Grand Palace's brazier hall the leader followed a
  Gremlin down the stairs and out the bottom door 9 s in. The clip now gives `Fighter` a `target` that keeps it to
  monsters no lower than the door the party came in by, and the map watch said 0 changes.

## The fifth reel: GIFs for the Discord post (Dual 0.28 / Link 0.21)
`reel5.py` makes `..\..\..\Renders\Sizzle reel 5 GIFs 2026-12-04\` (its README lists the clips), with contact sheets
(12 moments each) in `..\..\..\Renders\sizzle-5 sheets\`.
They fill the release post's GIF slots: MAP, chests, QUALITY OF LIFE and REWIND as 0.28 has them, and a smaller clip of ALLIES
KEEP UP (reel 1's was 13.3 MB).
```bash
bash tests/sizzle/film5.sh all                 # 7 GIFs; logs to $SIZZLE_LOG (default /tmp/som_sizzle5.log)
bash tests/sizzle/film5.sh map qol_ring        # some, by key
python3 tests/sizzle/reel5.py probe            # where MAP has ways out to tap with no monster near
```
Keys: `map lives chest qol_chest qol_ring rewind allies` (and `test`).

`Rig5` (in `reel5.py`) is `Rig4` with:
- **0.28's version strings** in both bridges and `/menuinfo`.
- **QUALITY OF LIFE:** the menu's `qolSwing`, `qolAim`, `qolRing`, `qolChest` reach the core as `dual_qol_*`, as
  `MainActivity.applyCoreOptions` sends them.
- **REWIND** as `MainActivity.Emu.run` makes it. `rewind_on()` turns `dual_rewind` on (the driver has it off); while
  `rewind(True)` holds, each film frame's two game frames are two of the driver's `rw` steps (a state back, a frame with
  no buttons), REWIND (or NO FURTHER BACK) over the game, shown again every 60 frames, and `/loads` goes up as it starts
  and as it ends (the app's `stateLoads`).
- **GIFs under 9.5 MB:** if one comes out bigger, it's made again at 12 or 10 fps and 128 or 96 colours (none needed it).
- **Bots across the pause menu:** the chest clips count only the frames the game runs, so a menu in the middle doesn't
  move the bots' plan and the play stays reel 1's.

What the refilms taught:
- **`__som.hitAt` says `zoom` on MAP's own box**, not null: the first MAP run's zoom taps looked for null and never
  fired.
- **A field's fights take MAP's top** (the fight card). For a clip about MAP, a town: Northtown has a way at 1/2x and a
  second at 1/4x.
- **`15_Pure_Land_s1` stands at the map's left edge:** a fifth of the wide picture is black there.
- **ALLIES KEEP UP's warp puts the ally on the leader's very spot,** and walking on she stays on it, one sprite with his.
  The AI leaves an ally be once she is within about 32 px across and 16 up or down of the leader, and walks both allies
  to the same place behind him: a long turn down put them on one spot, a turn back left put the leader on the sprite.
  A step down-left of 0.3 s after the warp leaves her clear beside him. The first cut also held the sprite while the
  leader went on down-right, but he stopped at the desert's cliff with the sprite still on the picture (no second warp),
  and its 12 s made 11.6 MB at 15 fps.

## The sixth reel: longer MP4s, before and after (Dual 0.28 / Link 0.21)
`reel6.py` makes `..\..\..\Renders\Sizzle reel 6 MP4s 2026-12-04\` (its README lists the clips), with contact sheets in
`..\..\..\Renders\sizzle-6 sheets\`.
The main features at length: the same play without and with QUALITY OF LIFE, and WIDESCREEN place by place.
```bash
bash tests/sizzle/film6.sh all                 # every clip; logs to $SIZZLE_LOG (default /tmp/som_sizzle6.log)
bash tests/sizzle/film6.sh qol_ring allies     # some, by key (qol_all joins 01-04's parts: film those first)
python3 tests/sizzle/reel6.py wide slime tree  # the widescreen clip with only those places filmed again
```
Keys: `qol_aim qol_damage qol_ring qol_chest qol_all wide allies` (and `test`). `reel6.py duelprobe [EVERY]` is the
probe that chose 01 and 02's place and swing rate (below).

`Rig6` (in `reel6.py`) is `Rig5` filmed as the first reel films (2000 x 2240, 30 fps, H.264 CRF 18, its backdrop), with:
- **NO SLOWDOWN and ALLIES KEEP UP** from the menu reaching the core (`dual_oc`, `dual_allies`), as `MainActivity`'s
  onSet does (the earlier rigs only kept the setting).
- **Clips made of parts.** Each part is its own rig from the same start with the same presses; `run_part` films it and
  leaves its MP4 in its folder, `assemble` joins the parts end to end (`ffmpeg -f concat -c copy`: the same encoder
  settings, so nothing is encoded twice) and makes one sheet of every part's moments.
- **A before and after** is two parts: `page_seq` takes the pause menu to the option's row and either only shows it
  (OFF) or turns it ON, at the same times either way; `in_play` gives the bot the frames the game has run, so the menu
  doesn't move its plan, and the play before the change is the same.

What the filming taught:
- **The ring takes every press.** Held right showed the same item at the same moments with and without FAST RING MENU;
  right tapped every 0.27 s turned it every time, queueing the presses that come mid-turn, so both runs made the same
  turns (the slow one only fell behind). A press every 1.1 s (a slow turn is about a second) shows the difference.
- **NO SLOWDOWN is too small a change for a before and after here.** The game's frame counter (`$F4`, one step a frame)
  over 15 s of fighting at four places: 57-60 steps a second with NO SLOWDOWN, 48-54 without (80-87% speed), with a
  second now and then at 20-36. Not filmed.
- **A bot that walks to monsters can't show the early swing options.** `clips.Fighter` leaves a monster after two seconds
  with no HP lost, and a run of misses is that too: in the first cut Randi walked off from what he was missing and
  landed almost nothing, and a bot that stays on its monster did no better at 12 saves. `Duel` stages it as
  `tests/qolcheck.py` does: the monster written 18 px right of the leader every film frame, the allies 56 px left, the
  other monsters off the picture, a swing every N film frames. `duelprobe` (15 s at six places, both rates): in the
  Mana Fortress (0x0F9, a Heck Hound of 550 HP) the quick swings all miss with neither option (1 hit, the first, a full
  gauge, and 27 misses) and land with EARLY SWING AIM (8 hits, 1 miss); with EARLY SWING DAMAGE too they do about
  2.5-3 times as much and the hound falls. The Lofty Mountains still missed 25 times with the aim; the Upper Land's
  quick hits were 2-6. Three saves had no monster near the start. So 02 (damage) keeps EARLY SWING AIM on in both takes.
- **The opening's tree:** reel 1's start (game frame 1,990) shows only the night sky and the first line for the first
  4.5 s; the camera is on the tree from about 2,200 and the screen goes dark at about 2,500.

## The seventh reel: GIFs of what came after 0.28 (Dual 0.37 / Link 0.28)
`reel7.py` makes `..\..\..\Renders\Sizzle reel 7 GIFs 2026-12-04\` (its README lists the clips), with contact sheets
in `..\..\..\Renders\sizzle-7 sheets\`.
TAP TO CAST is the first of them.
```bash
bash tests/sizzle/film7.sh all                 # 8 GIFs; logs to $SIZZLE_LOG (default /tmp/som_sizzle7.log)
bash tests/sizzle/film7.sh heal doors          # some, by key
python3 tests/sizzle/reel7.py probe            # the tours' steps, the inn's way out, the cast's tap boxes
```
Keys: `heal slide stats linktour apptour doors lives ff` (and `test`).

`Rig7` (in `reel7.py`) is `Rig5` (its GIF end writes to reel 7's folders) with:
- **0.37's version strings** in both bridges and `/menuinfo`. The page is `app/assets/link` (byte for byte
  `som-link/page` at 0.37).
- **TAP TO CAST as the Dual has it:** `N.castSpell` and `N.castState` in the bridge, answered by the core's own cast
  (the driver's `cast k flag place rec` and `caststate`), as `tests/cast/castmatrix.py --host core` does. The core
  presses the ring itself in the frames the rig runs, so stepping is as usual; `step` logs each `caststate` change.
- **`tour=True`:** the launcher's tour left to show itself (`want_menu` leaves `somd.tour` unset). The game screen's
  tour is brought back in the clip with `__som.runTourReset()`; it is up on the next calm frame.
- **Fingers by label:** `box` and `tap_label` from `tests/cast/castclip.py` (the middle of the part of a tap box no
  later box covers).
- **`warped7(..., heal=False)`** for clips with no fight after the warp (below).

What the filming taught:
- **The game redraws its HUD's numbers only when its own code changes HP.** Writing HP full after a warp left the top
  screen at the save's 641/699 while the Link screen said 699/699. In 08's fight the HUD caught up within a couple of
  seconds; in a town it never did.
- **The core's cast takes 3 to 4 s** from the target's tap to the last press (it waits for the ring at each step), and
  the spell lands about 4 s after that: a cast clip needs about 14 s.
- **`1_Potos_s1` (the Potos inn) and `8_Matango_s1` both start with the leader at 328,234**, 46 px from the way out:
  walk at once and the door is taken in a third of a second.
- **The tours:** the Link screen's has 15 steps, the launcher's 10. `__som.runTour()` and `__menu.tour()` give the
  steps; NEXT is a tap box (`NEXT`, `DONE` on the last), the launcher's steps on with the pad's `ok`.
- **FF's tap box is labelled `FF`** (the tour's framed part is `ff`).

## The eighth reel: RetroAchievements GIFs (Dual 0.37 / Link 0.28)
`reel8.py` makes `..\..\..\Renders\Sizzle reel 8 GIFs 2026-12-05\` (its README says what's real and what's made up),
with contact sheets in `..\..\..\Renders\sizzle-8 sheets\`. Both GIFs were then moved to `Renders\Discord release 0.37
GIFs` as 33 and 34.
The unlocks are staged from RA's real set, as Wario Land 2 Dual's and Portrait of Ruin Dual's reels did: its icons and words
come from RA's page for the game, saved in the project folder.
```bash
bash tests/sizzle/film8.sh unlock list         # the 2 GIFs; logs to $SIZZLE_LOG (default /tmp/som_sizzle8.log)
python3 tests/sizzle/reel8.py probe            # the set from the page, the badges, the Mantis Ant's fight logged
```
Keys: `unlock list`. `UNLOCK_SECONDS` and `LIST_SECONDS` change the lengths (13 and 15).

The set comes from the page saved in the project folder (`Secret of Mana (SNES_Super Famicom) ·
RetroAchievements.html`): its game part only (`props.game`), never its account or player parts. Its `_files` folder has
the game's icon, RA's colour badges for two achievements and RA's grey locked pictures for the rest. `badges()` copies
them to the work folder, the grey ones brightened to full range to stand in for the colour ones. Nothing is fetched.

`Rig8` (in `reel8.py`) is `Rig7` with:
- **The menu's RA calls:** `Host.raList` answered from `/ralist` (a made-up player's list in `Ra.achievementsJson`'s
  shape, `ra_list()`), `/menuinfo` given `ra` (`MainActivity.raJson`, `ra_info()`), so ACHIEVEMENTS is on the pause
  menu. The badges are served at `/ra-test/NAME.png`, the route `menu.js` takes for pictures over http:.
- **The badges filmed:** `menu.js` draws them on their own canvas (`#pics`, 1920 x 1080 here) over the menu's 224-high
  one; `_canvas` puts the two together.
- **GameView's cards:** `show_card()` queues one (8 at most), and each is drawn for 4.5 s at the top of the game's
  picture by `draw_card()`, a port of `GameView.drawCard` (0.34) in the game's letters (`reel2.text_on`). `set_card()`
  and `unlock_card()` give `Ra.loadDone`'s and `Ra.event`'s words.
- **`BossFighter`:** `clips.Fighter` held on one monster kind. A boss out of reach loses no HP, and `Fighter` would
  give up on it after 60 frames.

What the filming taught:
- **The pit under Potos (`op_pit_10-6`):** the Mantis Ant (kind `0x57`, 150 HP) comes down from the top of the screen.
  The boy's swings there do 15 to 19, so with its HP set to 12 one swing ends it, about 5 s into the fight. It drops out
  of the game's list on that hit. Its scene starts about 2 s later and the map doesn't change.
- **Badges load once each:** one scrolled into view shows a dark square for a frame or two, then the badge.

## The ninth reel: every function, GIF and PNG, and one MP4 (Dual 0.42 / Link 0.30)
`reel9.py` makes `..\..\..\Renders\Sizzle reel 9 2026-12-10\`: a GIF and a PNG for each of 29 functions, and one MP4
of them all, made by `montage9.py`. Its README lists the clips and says what's staged. Contact sheets are in
`..\..\..\Renders\sizzle-9 sheets\`.
The combination reel is the one MP4.
```bash
bash tests/sizzle/film9.sh all                 # 29 GIFs + PNGs; logs to $SIZZLE_LOG (default /tmp/som_sizzle9.log)
bash tests/sizzle/film9.sh bosswide skill      # some, by key
python3 tests/sizzle/reel9.py restill doors=3  # a clip's PNG taken again from its sheet's moment N (0-11)
python3 tests/sizzle/reel9.py probe_boss 154   # a boss room's records, its picture every 30 film frames
python3 tests/sizzle/montage9.py               # the MP4 from each clip's piece.mkv (~/som-work/sizzle9)
```
Keys, in the reel's order: `bosswide wide map lives doors boss miss stats ai cast skill hint arrow shop watts chest
allies qol rewind ff states apptour linktour one side split swap raunlock ralist`.

**New clips:** `bosswide` (0.42's Mech Rider) and `skill` (0.41's tabs). The other 27 are earlier reels' clips run as
they are, through `clip(key, name, (module, key))`.

**`Rig9`** is `Rig8` with:
- **0.42's version strings.**
- **The earlier reels' clip functions pointed at it:** each module's rig class name is set to `Rig9` (`C.Rig`,
  `R2.Rig2` ... `R8.Rig8`). Python 3's `super()` uses the class cell, so the chain is unchanged.
- **The reel's own names:** a clip's rig takes the reel's name (`NOW`), so files and work folders are reel 9's. The
  earlier name goes into `log.json` as `staged_as`.
- **`end()` writes each output itself:**
  - the GIF at 800 wide, under 9.5 MB, its fps lowered until it fits;
  - `piece.mkv` (half size, CRF 14) for the montage;
  - the PNG from a full-size frame (`Tee` saves `full_NNNN.png` at each sheet moment as the frames go to ffmpeg; the
    still is moment 7 unless `STILL` or `restill` picks another).

**`boss_room(name, map)`:** a boss's room reached from the ROM's object records (`0x080000 + w16(0x087000 + 2*map)` +
8, 8 bytes each). Its flag byte `$CF00+flag` is set inside the record's range, then the rig warps there from
`16_Mana_Fortress_s1`.

**`montage9.py`:**
- a title card in our own words on the rig's backdrop (no game art);
- each piece with its name in the hinge (`HINGE_Y0`-`HINGE_Y1`, about y 569-611 at half size), 0.3 s fades;
- the pieces joined with the concat demuxer;
- the caption frames' sheet for a look.

What the filming taught:
- **The Mech Rider (map 0x154, kind 0x60, flag 40, range 0-15):** with the party idle for 150 film frames after the
  warp, he then drives in from the left, out through the right side (screen x 254-422 at film 210-270), back in from
  the right and off to the left. `BOSS_WARM` is 150.
- **One white frame on a boss is the game's hit flash** (clip 01 at 1.2 s, as the damage lands): not a drawing fault.
- **Every earlier clip's staging still worked on 0.42:** 29 of 29 with no page errors. Reel 3's `wide` turns
  WIDESCREEN off from DISPLAY, so it is named "Widescreen or the original 4x3 picture".
- **The whole reel takes about 19 minutes to film** and the MP4 about 1 minute to build. Clip 01's GIF was 10.0 MB at
  15 fps and 8.6 MB at 12.

## The ENEMY HP reel: one GIF of five takes (Dual 0.43 / Link 0.31)
`reelhp.py` makes `..\..\..\Renders\Sizzle reel HP bars 2026-12-11\Secret of Mana Dual 0.43 - ENEMY HP.gif`: OFF, ONCE
HURT, ALWAYS, a boss, LINK PANEL, 8 s each, cut straight from one to the next. Its README says what's staged; the sheets
are in `..\..\..\Renders\sizzle-hp sheets\`.
A box at the upper left names the setting. The order is OFF, ONCE HURT, ALWAYS (several monsters about), a boss,
LINK PANEL.
```bash
python3 tests/sizzle/reelhp.py                 # the five takes (about 20 s each), then the GIF
python3 tests/sizzle/reelhp.py off hurt gif    # some takes again, then the GIF from all five
python3 tests/sizzle/reelhp.py probe group     # or boss (the Mantis Ant from five saves), boss2 (Tropicallo, Wall Face)
```
**`RigHP`** is `Rig9` with:
- 0.43's version strings and `N.enemyHp` in the bridge, answering the take's setting (`window.__enemyHp`);
- the driver's `hpbars` read after every film frame's game frames (`_read_ppm`), as the app reads them with each picture;
- over the picture, in game pixels on the core's frame (`Pic`, hires-doubled across), Python ports of `GameView`'s
  `drawMonsterBars`, `drawMisses` (0.43's place: the shift taken off, over a bar where one shows) and `drawBosses`, with
  `HpBars`' animation on the film's clock (`BossBars`);
- the setting's box at the top left (`draw_option`, not the app's);
- `end()` keeping the take lossless (`seg.mkv`) and its sheet; `make_gif` joins the five with the concat demuxer.

What the filming taught:
- **A group:** `13_Lofty_Mountain_pt_2_s3` has a Bomb Bee and two Eggatrices on the screen as it loads. None of the
  4 saves and 13 warped field maps probed had more than 3 on the screen at once. Let the game run 45 film frames before a take and one of the
  Eggatrices is dead, so `settle()` holds the game while the page builds MAP.
- **ONCE HURT from full HP shows no bar for the first 4.8 s,** so it reads like OFF. The save as it is (two hurt, one
  not) shows the rule better; ALWAYS has the HP set full.
- **The boss:** the Mantis Ant has 150 HP. The opening's party took 22 in 10 s; the Mana Fortress's party kills it in
  one hit; the Elinee's Castle party takes 30, 2, 71 and 12 in 7.5 s. `warp.py` works only from a save standing where
  there are doors (an inn, a house): from field saves such as `7_The_Upper_Land_s3` it reaches nothing. Tropicallo
  (on its ledge) and Wall Face (off the top) took no hits from the bot in 12 s.
- **The GIF:** 40 s fit at 12 fps with 96 colours (9.06 MB). 128 colours came to 9.7 MB; 15 fps at 256 to 11.6 MB.

## The end card GIF (Dual 0.44 / Link 0.32)
`reelend.py` makes `..\..\..\Renders\Sizzle end card 2026-12-12\Secret of Mana Dual 0.44 - End card signed Randi.gif`:
- the Mana Beast's death;
- the end card opening on the Link screen;
- a finger signing "Randi", then SAVE, CARDS, BACK.

Its README says what's staged; the sheet is in `..\..\..\Renders\sizzle-end sheets\`.
```bash
python3 tests/sizzle/reelend.py probe          # when the card opens, its field's box (~/som-work/sizzleend/probe.json)
python3 tests/sizzle/reelend.py take gif       # the take (about 2.5 minutes, most of it the game off the film), the GIF
python3 tests/sizzle/reelend.py still          # (Dec 15) the Link screen alone at 2560 x 1440, signed and SAVEd (45 s)
```
- **`wideshot.py` (Dec 15):** a still of play that shows WIDESCREEN.
  - It makes one game screen at 2560 x 1440: the core's frame with GameView's drawing (reelhp's), from the earlier reels' widescreen places with `clips.Fighter`.
  - `cands` gives frames and a sheet per place, `dense` every Nth frame of the same play, `make` the chosen frame scaled (nearest 8 x 7, then averaged to 2560 x 1440). `mark` does the same frame with the game's own 4:3 edges marked: hires columns 144 and 656 of 800, gold lines, the bands dimmed, and labels in the ROM's letters (`hpcheck`'s glyphs, 5 px a letter pixel).
  - The output and its README are in `..\..\..\Renders\Widescreen still 2026-12-15\` (the Upper Land's forest).
- **`still`:** the page at 1280 x 720 CSS on its 2x screen, laid out for 16:9 (398 x 224 page px). The card is signed by `pg.mouse` straight, not the rig's gestures: the rig's `css()` assumes 640 x 480. The strokes are at the Duo's field width (204 page px) inside the wider field (303), so the hand isn't drawn out sideways. Then SAVE, and `page.screenshot` (2560 x 1440).
- **The rig:** `reelhp.RigHP` with 0.44's strings and `draw_option` emptied, so there's no setting box.
- **The state:** `endcard.py`'s `~/som-work/states/ending/beast.st`, with the beast's HP set to 0.
- **Timing:**
  - the take runs off the film until `PRE` (75) film frames before the probe's opening;
  - the plan starts from the frame the page's `__som.end().open` turns true;
  - the game and the page give the same frames each run: it opened at film 1557 both times.
- **The signature:** `STROKES` in the field's 0-1 space, Catmull-Rom between the points, one pointer move every 3.2 page px a film frame (`even`). These are the rig's `down`/`move`/`up` gestures, which the page takes as a finger's.

What the filming taught:
- **From the beast's HP set to 0:**
  - the game holds the room about 49 s (1,482 film frames) before 4E goes to 9;
  - the card opens 28 film frames after that;
  - the Link screen shows the dimmed logo in between, as the game holds control.
- **On the Duo's lower screen:** the field is 204 x 56 page px, with the date on two lines beside it.

## The 0.53 GIF: ten titled clips (Dual 0.53 / Link 0.35)
`reel53.py` makes `..\..\..\Renders\Sizzle reel 0.53 2026-12-22\Secret of Mana Dual 0.53 - what's new.gif` (its README
says what's real and staged): an opening card, two casting fixes and eight features, a title between the screens.
```bash
bash tests/sizzle/film53.sh                    # all ten side by side (cards after sign), then the GIF: about 3 minutes
bash tests/sizzle/film53.sh follow gif         # one take again, and the GIF
python3 tests/sizzle/reel53.py party 0 1       # what NEXT SKILL and Ready first have at every save (exits, fields: MAP's names)
```
- **The rig:** `Rig53` (on `reelhp.RigHP`) with 0.53's strings, the bridge's signed cards (`saveCards`, `signedCards`, `Host.cards`), `saveFiles`, and `panelFull`.
- **`TITLES`** are the titles as approved, `UNDER` the opening's big line (Patch Notes), `KINDS` the small box at each clip's upper left (`tag`); **`CUTS`** each take's kept stretches; the band between the screens is 16 rows taller than the film's, so a title fits at 3 px a dot.
- **`sign` signs on the full-screen field** (0.52): `hand()` and `on_pad()`. `reelend.py` still uses the old small one.

What the filming taught:
- **An HP poked into memory leaves the game's own HUD showing the old number.** One tick of poison (the status word's `2000`) makes the game draw it again; then wait about 110 film frames for its "poisoned!" line to go (`hurt`).
- **The saves stand in inns and caves**, where MAP has one way out or none and the whole map fits the pane. `exits` and `follow` warp to the forest (`010`) and Northtown (`073`).
- **Squeeze only the clips that move.** One setting for all gave 64 colours, which turned the heroes' small faces grey. The scrolling street and the ending's flight were over 70% of the bytes, so they get 96 colours at 10 fps and the rest keep 255 (`HEAVY`, `LIGHT`).
- **The ending's flight** over the world starts about 215 film frames after the card opens (`FLIGHT`); before it the top screen is white or black.

## The 0.60 GIFs: eight of 6 seconds (Dual 0.54-0.60 / Link 0.36-0.38)
`reel60.py` makes the eight GIFs in `..\..\..\Renders\Sizzle GIFs 0.60 2026-12-23\` (its README says what's real and
staged), one a feature.
Twelve were proposed and the first four (GRAPHICS) left out, so they are numbered 5-12.
```bash
bash tests/sizzle/film60.sh                    # every take, five at a time (JOBS), then the eight GIFs
bash tests/sizzle/film60.sh charge gif:charge  # one take again, and its GIF
bash tests/sizzle/film60.sh gif:mp             # a GIF again from its take: the words, the boxes and the cut are CLIPS
bash tests/sizzle/film60.sh all                # the eight in one behind the tree opening, as 0.53's: the cuts are ALL
```
- **The one GIF** (`make_all`): every clip is made at every step of `STEPS`, then the one that saves the most goes a step down until the whole fits. An encode is kept with its cut (`.key`) and isn't made again while that stays the same.
- **Screen look keeps 255 colours** (`OWN`): at 96 the panel's greys turned teal and purple, so only its frames per second go down.
- **`graph` writes the title and box pictures**, so call it before the encodes start: side by side, one read a picture another was writing.
- **The rig:** `Rig60` (on `reel53.Rig53`) with 0.60's strings and CHARGE METER drawn by `chargecheck_rules.py`, a copy of `chargecheck.py`'s rules for `ChargeMeter.java`.
- **A take has nothing written on it** (`~/som-work/sizzle60/KEY/seg.mkv`); the title and the boxes go on with the GIF.
- **The before halves** are the old versions: `wall_before` needs the 0.56 driver (`out/host/drive056`), `fog_before` the 0.59 source zip in the project folder.
- **SCREEN LOOK** (`scene`, `look 0`-`3`, `lookseg`): the film's frames through `screen.js`'s own shader in Chromium's WebGL, at 1920 x 1076 and 1280 x 960.

What the filming taught:
- **A busy PC broke the page's clock:** it stops at 1 s, and with five pages starting at once the load took longer ("Cannot fast-forward to the past"). `reel60.py` stops it at 40 s.
- **A look's pattern can't be shrunk.** The grid and the scanlines are a few screen pixels, so those are 1:1 close-ups; only the curved one is shown whole.
- **A small thing needs a close-up.** The gauge and the meter were lost at 800 wide until each was shown again larger at the upper right.
- **A charged swing filmed with free monsters rarely lands:** they jump the boy first, or their spells hold him. `t_charge` sends them away before the walk, holds one in reach, and lets go 16 film frames after gold, when it's on the ground between hops.
- **Neko stands in the Upper Land's clearing.** Walk into him and B talks.

## The 0.71 patch notes GIF (Dual 0.66-0.71 / Link 0.41-0.42)
`reel71.py` makes the one GIF in `..\..\..\Renders\Patch notes GIF 0.71 2026-12-28\` (its README says what's real and staged): the tree opening, the story hint, then five fixes, 0.65 beside 0.71.
```bash
bash tests/sizzle/film71.sh core:sky:old core:sky:new   # a scene of the game alone on both cores (core71.py: pickup, sky, camera, gather)
bash tests/sizzle/film71.sh room hint_words hint_old hint_new   # the hint's takes, with the page
bash tests/sizzle/film71.sh pic:arrows                  # one frame of a clip laid out, before any encoding (AT=0.8 for a later one)
bash tests/sizzle/film71.sh all                         # the GIF; enc:CLIP makes a clip's steps ahead (UPTO=5)
```
- **One key at a time,** each once WSL and Windows have room. Two `film71.sh` side by side are fine; more was not tried.
- **The game alone where the page isn't in the clip:** a core takes about 400 MB, a core with a browser about 1 GB.
- **Both drivers are copied beside the takes** (`setup`), so another build changes nothing while this films.

What the filming taught:
- **Join GIFs by copying their frames** (`join`). gifsicle packs a joined GIF again without the lossy steps, which made it 8% larger and put it over the limit. `same` holds every frame of the result against its clip.
- **An arrow on one page and none on the other** shows a hint's fix at a glance. Two arrows to different squares look alike while the squares lie the same way.
- **The Ice Palace hall's gates never open for the right wing's switch:** the way there is the passage at the hall's far right.
