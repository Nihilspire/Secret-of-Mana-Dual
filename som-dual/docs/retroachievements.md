# Softcore RetroAchievements in Secret of Mana Dual (0.33, 0.34)

Portrait of Ruin Dual had softcore RetroAchievements first and took them easily, so the same was tried here (the feasibility
test, below).
Built into **Dual 0.33** (2026-12-04), organized as Portrait of Ruin Dual 0.28/0.29's: checked on the PC, **not on a
device yet**, and never against RetroAchievements' own server (only mock servers). **0.34** (below) adds PoR 0.29's
and 0.30's pictures and warning filter. **0.36** keeps a state's progress when it's saved before the set has come.

## 0.36: progress saved before the set comes (Portrait of Ruin Dual 0.31's fix)

Seen on the Duo with 0.35 (Dec 4, 19:06): CONTINUE, then Home about 4 s later, removed `auto.st.ra`. CONTINUE loads
the state at once and its `.ra` waits (`som_ra_progress_load` keeps the bytes in `pend` until the set loads, 0.33), but
`som_ra_progress_size`/`_save` gave nothing until the set was loaded, so the pause's state save took that as "no
progress" and `somjni.c ra_progress_write` removed the file. The player's progress was put back from a backup.
- **`ra.c`:** with no set loaded, `som_ra_progress_size` and `_save` give the waiting bytes (nothing counts without a
  set, so they're still the game's); with none waiting, nothing, and the old file goes as before.
- **`som_ra_unload_game` keeps the waiting bytes:** `Ra.ensure` unloads before it asks again for a set whose fetch
  failed (offline at CONTINUE, then the pause menu), and that unload threw them away. They go with the game
  (`som_ra_live(0)`), a reset, or another state's load. As Portrait of Ruin Dual 0.31 (`por-dual\native\ra.c`).
- **Test:** `tests/ra/ra.sh` case C (racheck's "C:" lines): the state loaded before the set and saved at once (its `.ra`
  byte for byte the loaded one's), the set's fetch failed offline, the retry's unload, a save after it (the same
  bytes), the set on the retry (put in once) and the measured count going on from the state's to its unlock. 0.35's
  `ra.c` fails four of its five checks (the offline failure itself passes). `tests/ra/jvm/jvm.sh` unchanged, 106 pass.

## 0.34: RA's pictures, the warning entry, the page easier to read

The rest of what Portrait of Ruin Dual's has: RA's own pictures, and the share of players who have an achievement hidden until it
is unlocked. The words of the ACHIEVEMENTS page and of the cards are easier to read too (the RETROACHIEVEMENTS page's lines got
lighter as well).

| Where | What |
|---|---|
| `Ra.java` | PoR Dual 0.29's pictures section as it is: each achievement's badge (`Badge/<name>.png`) and the game's icon (`Images/<name>.png`) from `https://media.retroachievements.org/`, fetched once by two `ra-img` threads after a set loads (and for the page's JSON), kept as `b_<name>.png` and `g_<name>.png` in `files/ra-badges` (`MainActivity` gives the folder). Only plain names (letters, digits, `_`, `-`), only an answer that starts as a PNG and is under 1 MB, written as `.tmp` + rename; a failed one asked again after 60 s at the soonest; nothing kept is asked for again. Not `rc_api_set_image_host` (the set's own URLs aren't used: the names are). The page gets `file://` URLs (`icon` in the head, `badge` per row) only for pictures kept; a picture that came redraws the page at most once a second (`imgNew`). The cards: an unlock's has its badge, the set's and the bonus set's done cards the game's icon |
| `native/ra.c`, `ra.h` | PoR 0.30's warning filter: RA's server adds an entry "Warning: Unknown Emulator" (id 101000001, 0 points; others like it start "Warning: ") that every unknown client "unlocks". `client_warning()` leaves it out of the list, the counts (`game_counts()`: "n OF 85", the page's heading) and the cards (its award is still sent, as rc_client does). Each event has a 7th field, the badge's name (the set's done cards: the subset's); `som_ra_list`'s head ends with the game's icon name and each row with its badge's |
| `GameView.java` | The card with a picture: 32 game pixels at its left (decoded once a card, filtered, not pixelated), the words beside it, up to 4 description lines, at most 248 wide; without one as 0.33 |
| `menu.js`, `index.html` | ACHIEVEMENTS: each row's badge at its left, 32 game pixels (RA's are 64), dark and grey while locked, a gold edge once won; the game's icon left of the heading. The menu's canvas is the game's 398 x 224 drawn pixelated, so the pictures go on a second canvas (`#pics`) at the screen's own resolution over it, clipped to the list's window, not under a toast, none while a question or the crash report shows. "% OF PLAYERS HAVE IT" only once unlocked. Easier to read: the game's own letter spacing (0.33 set the rows tight), 14 px a line, descriptions light not grey, the points right-aligned beside the title (on the status line where a title leaves no room), the summary line clear of the up arrow |

**Tests (all pass on 0.34):**
- `tests/ra/jvm/jvm.sh`: 106 checks (81 before). The mock serves made-up PNGs (`mockserver.py`, `made_up_png`; the
  mock set's badges and icon in `mock/achievementsets_...json`, one with a bad name `../x`, one pointing elsewhere, and
  the two warning entries RA sends). No picture asked before the set loads; the first card without one (none kept
  yet); the 7 pictures kept, each asked once, with our User-Agent, no `.tmp` left; the cards' pictures (LOW HP's badge,
  BONUS's, "Bonus set complete" the icon); the page's JSON with `file://` URLs and none for `../x`; the warning entries'
  awards sent once each and no card, still "2 of 6"; CONTINUE asks for nothing again; a deleted badge asked again at the
  next load, a non-PNG answer not kept, not asked again within the retry time, kept after it.
- `tests/ra/ra.sh` + `racheck.py`: each event's badge name; the awards the wanted ones plus the two warnings; "6 not
  8"; B's list head ends with the icon and its 11-field rows with their badges.
- `tests/menushots.py` and `tests/menurenders.py` serve made-up PNGs (`tests/rapics.py`) at `/ra-test/` (a test-only
  route the page takes only over `http:`): the pictures on `#pics`, grey only on locked rows, the icon there, the
  players' share only on unlocked rows, at 960 x 540, 640 x 480 and 480 x 800 (the 480-wide shots caught the share cut
  on a 2-line status, now up to 4).
- Not on the PC: the cards' picture (`GameView`), the WebView loading `file://` pictures into `#pics`, RA's real
  media server.

## In the app (0.33)

| Where | What |
|---|---|
| `native/ra.c`, `ra.h` | The glue (below, "The prototype"), plus since 0.33: a state's progress loaded before its set has come is kept and put in when the set loads (`pend`, in `load_cb`): CONTINUE loads `auto.st` at once, and the set comes over the network after. `som_ra_list()` gives ACHIEVEMENTS its list, as PoR's `por_ra_list` |
| `native/rajni.c` | PoR's: `Native.raInit`, `raLogin` (the secret's bytes wiped), `raLogout`, `raLoad`, `raUnload`, `raReset`, `raIdle`, `raNext`, `raReply`, `raPoll`, `raUser`, `raGame`, `raList`, `raUserAgent` |
| `native/somjni.c` | `som_ra_frame()` after each `som_run()`; `som_ra_live(1)` after a load, `(0)` before an unload; `som_ra_reset()` with a reset; after a state's save or load, its progress as `<state>.ra` beside it (`.tmp` + rename; none, removed) |
| `native/Makefile` | rcheevos (`-DNDEBUG`, no disc, zip or encrypted hashing), `ra.o` and `rajni.o` into `libsomdual.so`; the host build unchanged. No `-ffile-prefix-map=$(CURDIR)`: CURDIR is the real path, with spaces. The sources are named relative, so no build path is in the library (checked) |
| `app/src/.../Ra.java` | PoR 0.29's as delivered (Core, Store, Ui; the network thread and three senders; the token in prefs `raOn`, `raUser`, `raToken`, never the password; the User-Agent `SoMDual/0.33 (Android N) rcheevos/12.3`), without its badge pictures. The cards' and menu's words fit the game's letters: `Ra.plain()` takes accents off, puts quotes, dashes and brackets as the font has them, and leaves out what it hasn't |
| `MainActivity.java` | `ra` made at the start; `gameStart` at each game (fresh unless CONTINUE's `auto.st` is there), `resumed` as the menu closes, `gameOver` at QUIT; `raTick` every 200 ms (the events; rc_client's pings while not in play); the Host's `raOn`, `raLogin` (Android's dialog: name and password, the password's chars wiped after), `raLogout`, `raList`, and `info.ra` (`raJson`) |
| `GameView.java` | The cards (`showCard`, `drawCard`): at the top of the game's picture (the HUD is at its foot), at most 240 game pixels wide, in the game's letters: the head (lavender), the title (gold, 2 lines), the description (white, 3 lines), 4.5 s each, up to 8 waiting. Only in play |
| `AndroidManifest.xml` | INTERNET, the Dual's first permission |
| `menu.js` | SETTINGS > RETROACHIEVEMENTS: ON / OFF (off by default), LOG IN or LOG OUT, ACHIEVEMENTS while a set is loaded, and lines saying who's logged in, the set (title, n OF 85), and what's sent. ACHIEVEMENTS: PoR 0.29's page (every achievement grouped as rc_client groups it, a window that scrolls by pad or finger). On the pause menu under SAVE STATES while a set is loaded; not on the launcher, whose five rows fill a 224-high screen. Ra's messages come as toasts on other pages |
| `assets/licenses/CREDITS.md`, `rcheevos-MIT.txt` | bsnes-hd (GPL-3.0), rcheevos (MIT; `build_apk.sh` copies its LICENSE), the glue after PoR's and upstream SeedlessDS's; what goes to retroachievements.org |

**Tests (all pass on 0.33):**
- `tests/ra/ra.sh` + `racheck.py` (the prototype's, with the real core): A as below; **B (0.33)**, a state loaded
  before its set came (CONTINUE): its progress kept, put in when the set loaded, and the count went on from 192/600 to
  unlock exactly where it said; then the ACHIEVEMENTS list (all 7, the bonus set's too; the one past the battery RAM as
  unsupported; the unlock with its time).
- `tests/ra/jvm/jvm.sh` (0.33, PoR's): the app's own `Ra.java` and `Native.java` over `rajni.c` + `ra.c` + rcheevos
  built for the PC's JVM (`testlib.c` stands in for the WRAM and battery RAM), against `mockserver.py`, under
  `-Xcheck:jni`. 81 checks in about 11 s: `Ra.plain`; off sends nothing; the login (the password wiped, only the token
  kept); the set by the ROM's hash, softcore; unlock cards and their words; the bonus set's card ("Bonus set complete":
  rc_client raises it only when the server says none of the set is left, so the mock now counts what's left);
  ALMOST THERE; offline unlock, Offline and Back online; START OVER; **CONTINUE** (a state's progress loaded with no
  set, the set loaded after: TEST WALK went on from 10 of its 20 frames and unlocked after exactly 10 more); a ROM with
  no set; a failed fetch asked again after the menu; the token at the next start, an expired token, LOG OUT; nothing
  hardcore, the User-Agent, form-encoded. Then the ACHIEVEMENTS page's JSON at three steps parses, in the right groups,
  every word in the game's letters.
- `tests/menushots.py` and `tests/menurenders.py` draw RETROACHIEVEMENTS (each login and set state) and ACHIEVEMENTS
  (a made-up list).
- Not testable on the PC: `GameView`'s cards, Android's login dialog, the network on a phone, the `.ra` files beside
  the app's states (`somjni.c`; `ra.sh`'s B does the same through `ratest.c`).

**A device must show (with a player's own RA account):** LOG IN from SETTINGS; the set and its count on the
RETROACHIEVEMENTS page against RA's own page; an early real achievement's card over the game; CONTINUE mid-progress;
airplane mode for an unlock; how the cards sit on the Duo's top screen.

## The feasibility test (before 0.33)

A test on the PC only: nothing was in the app, no build, nothing sent to RetroAchievements but two public look-ups
(below).

## Answer

**Feasible, and easier than Portrait of Ruin: no blocker.**
- **The set:** RA has a set for this exact ROM, game 400, Secret of Mana. Its comments say it was made on the No-Intro
  "Secret of Mana (USA).sfc". There are 85 achievements, plus a "Rare Drops" subset of 78.
- **The ROM's hash is linked:** `10a894199a9adc50ff88815fd9853e19`. The Dual only takes that ROM (CRC `d0176b24`, a
  copier header stripped), so every player's ROM hashes to a linked hash. Portrait of Ruin's USA ROM wasn't linked.
- **No core changes:** PoR's glue carries over with two changes, the memory callback and the hash's console. The core
  needs no patch: the Dual's own frontend runs the frames, so the frame hook is a call after `som_run()`. WRAM and the
  battery RAM are already in RA's SNES addressing (`som_peek`).
- **The prototype works on the PC against a mock server** (below). RA's work costs about 1 microsecond a frame.

## What was looked up (public, no login)

- **`r=hashlibrary&c=3`** (RA's SNES hash list, a POST as an rcheevos client sends it; a browser-style GET got 403):
  - our hash maps to game 400;
  - seven hashes are linked to game 400 in all.
- **`r=gameid&m=<hash>`:** `{"Success":true,"GameID":400}`.
- **The set's logic** (`r=achievementsets`, `r=patch`) needs a login: both answered 401 "Invalid user/token
  combination". So the real set's addresses weren't seen.
- **RA's game page** is behind a Cloudflare check that a script or the browser pane doesn't pass, and that was left
  alone. The title and counts come from a web search:
  - https://retroachievements.org/game/400/comments (game 400 is Secret of Mana; the set is on the No-Intro USA ROM);
  - user progress pages (85 achievements; the "Rare Drops" subset of 78).

## The prototype (the feasibility test's files; the app builds `ra.c` and rcheevos since 0.33)

| File | What |
|---|---|
| `native/rcheevos/` | rcheevos **v12.3.0** (MIT), PoR Dual 0.28's copy: the parts `rc_client` needs, no disc, zip or encrypted hashing |
| `native/ra.c`, `ra.h` | The glue, PoR's `ra.c` for the SNES. Below |
| `tests/ra/ratest.c` | A driver of its own: `drive.c`'s commands plus `ra ...`, `time N`, and states with progress beside them, against a mock server in the same file. Built from the host build's `somcore.o` and `libbsnes.a`, so the Makefile and `drive.c` are untouched |
| `tests/ra/ra.sh`, `racheck.py`, `mock/` | Build, run and check (about 30 s). The set in `mock/` is made up, under the real hash and game id |

**`ra.c` (`som_ra_*`), as PoR's but:**
- **Memory:** RA's SNES map.
  - `0x000000`-`0x01FFFF` is WRAM; `0x020000` on is the battery RAM (8 KB).
  - Past the battery RAM it answers nothing, as RetroArch does with this core. A set reading there gets that
    achievement disabled at load ("Invalid address").
  - Before a frame has given it the memory, it answers zeros, so a set loaded early isn't disabled.
- **The hash:** rcheevos' own SNES hash of the ROM file (`rc_hash_generate_from_file`, console 3).
- **The frame:** `som_ra_frame()` after every `som_run()`, on the emulation thread, fast-forward and REWIND frames too.
- **Progress:** bytes the host keeps beside a state (`som_ra_progress_size/save/load`). The Dual's states are written by
  its Java, so it would write `slotN.st.ra` beside `slotN.st`. A state with none starts every count again.
- **Softcore only:** hardcore, encore, unofficial and spectator modes are off.

**`tests/ra/ra.sh`: all pass (`RACHECK PASS`).** It runs from `1_Potos_s1` with the app's options on (WIDESCREEN,
NO SLOWDOWN, ALLIES KEEP UP, SHOW MISSES, REWIND):
- **The set loads by rcheevos' own hash** (`10a8941...`, game 400) after a password login. The session is softcore
  (`startsession ... h=0`).
- **A bonus subset loads with the core set**, as RA's Rare Drops would.
- **The address past the battery RAM is refused:** `Disabled achievement 900006. Invalid address 022000`.
- **Each kind of read unlocks:**

  | Test | What it reads |
  |---|---|
  | WALK | the boy's X, `$E002`, walking left |
  | LOW HP | the boy's HP, `$E182`, poked |
  | GOLD | 24 bits at `$CC6A` |
  | BATTERY RAM | RA `0x021FFF`, the last byte |
  | 600 FRAMES | a measured hit count |
  | BONUS | the subset's achievement |

  All six awards were sent with `h=0`, none with `h=1`.
- **Progress goes with a state:**
  - 188 bytes were saved with the state at count 191; 150 frames ran on, then the state was loaded.
  - The count came back as 192/600 at frame 342, and the achievement unlocked at frame 750 = 342 + 408, exactly as the
    restored count says.
- **REWIND:** 120 steps back with RA looking at every frame: no crash, and nothing unlocked twice.
- **Cost:** `som_ra_frame` averages 1 microsecond (worst 21) against `som_run`'s 2,050 on the PC.

Found on the way:
- **A trigger true at load never fires.** rcheevos waits for it to be false first. Test achievements have to start
  false (poke, walk, count).
- **Potos's boy meets a wall 16 frames to the right,** so the walk goes left.

## What the app would need (the plan before 0.33; built as "In the app" above says, the cards over the game)

1. **Native:**
   - the Makefile builds rcheevos and `ra.c` into `libsomdual.so`, with `-DNDEBUG -ffile-prefix-map` (rcheevos'
     `assert()`s put build paths in the library);
   - `somjni.c` (or PoR's separate `rajni.c`) gives `Native.ra*`;
   - the emulation loop calls `som_ra_frame()` after each `som_run()`;
   - `som_ra_live(1/0)` round a game.
2. **Java:**
   - PoR's `Ra.java` (plain Java: a network thread over `HttpURLConnection`, the User-Agent e.g.
     `SoMDual/0.33 (Android N) rcheevos/12.3`, the token in prefs, never the password);
   - the **INTERNET permission**, the Dual's first (it asks for none today);
   - `slotN.st.ra` / `quick` / `auto` progress beside the states.
3. **The menu (`menu.js`):** SETTINGS > RETROACHIEVEMENTS: ON / OFF (off by default), LOG IN (the player types their
   own login in the app's box), LOG OUT, and a status line (who, points, n of 85).
4. **Messages:** an unlock card over the game (PoR's `showCard`), or, the Dual's own idea, on the Link screen. An
   ACHIEVEMENTS tab there could list the set (titles and descriptions come with the set; badges would be image
   downloads).
5. **Notices:** `CREDITS.md` (rcheevos, MIT; the glue after upstream SeedlessDS's, GPL-3.0-or-later) and what's sent to
   retroachievements.org (the name, the token, the ROM's hash, unlocks, rich presence).
6. **On a device, with a player's own account:** log in, an early real achievement, n of 85 against RA's page, a state
   loaded mid-progress, airplane mode for an unlock.

The Link needs none of it: RetroArch has RetroAchievements built in.

## Open questions

- **Which addresses the real set reads:** only seen after a login. Most SNES sets read WRAM and the battery RAM, which
  are both given. Anything else would show as unsupported in the log (`Set 1: n/85 achievements active (k unsupported)`).
- **Options that change the game:**
  - EARLY SWING DAMAGE and EARLY SWING AIM (QUALITY OF LIFE, off by default) make early swings stronger.
  - ALLIES KEEP UP moves allies and switches off the tether.
  - NO SLOWDOWN runs the CPU at 200%.
  - **0.54's four (MP ON LEVEL UP, EQUAL MAGIC EXP, FREE RUNNING, BUG FIXES)**, matched against the 215 code notes
    (`..\..\Ram Addresses.txt`) by `tests/qolfix.py ra`: no noted address moves or changes meaning, and with all four on
    and nothing of theirs triggered every noted address is the same as with them off, all the way, at eight saves, the
    battery RAM too. When one acts it writes only values the game itself puts there: HP and MP at a level-up
    (`E182`/`E186` + `$200` k), the charge cleared (`E01A`/`E01B` + `$200` k). Magic experience (`E3D8`-`DF`, `E5D8`-`DF`) is
    the game's own full award. The set's logic itself wasn't seen (it needs a login).
  - **0.72's repair in BUG FIXES** (a spell on its way as the scene after a boss begins no longer hangs it) writes one byte, and only then: 0 to
    a hero's +`$60` (`E060` + `$200` k), which no code note names, as the game's own count for a spell that never comes does.
    That count itself (`E3FC`, `E5FC`), which the notes do name, is left to the game.
  - **0.55's CENTERED CAMERA** changes two numbers in the ROM and stores nothing in work memory. No code note is about the
    camera. With it on the picture is in another place, so a walk plays out a little differently (which monsters are in
    sight, and what they do): `tests/qolfix.py racam`, the same walk at eight saves, finds two with no noted address
    different, four with only monsters' own ability and AI bytes, and two (the Upper Land, Lofty Mountain) where the walks
    parted and the party's place and messages differ too. Nothing noted moves or changes meaning; the battery RAM is the
    same at all eight. In the 39 boss rooms the whole of work memory is the same as with it off (`tests/camcheck.py`).
  - **0.56's CHARGE METER** only reads work memory (`E01A`, `E01B`, `E19C`, `E1ED` + `$200` k and the hero's place) and
    draws on the app's side; nothing in the game or its memory changes.
  - Softcore doesn't police any of this, as with cheats in RetroArch's softcore. The set's commenters call some
    achievements "sadistic" (no spells, no damage), so the swing options could make a few easier. Whether to warn, or
    to pause RA while they're on, is open.
- **RA's account rules:** unlocking "outside hardcore-compliant emulators" can get an account marked untracked, and it
  isn't said whether softcore counts (as in PoR's research,
  https://docs.retroachievements.org/guidelines/users/global-leaderboard-and-achievement-hunting-rules.html).
- **Hardcore:** not offered. The Dual has save states, REWIND and options that change the game, and RA's server takes
  an unrecognised client's unlocks as softcore anyway.
