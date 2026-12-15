# 0.48 maintenance checks

0.48 takes in a bug check of 0.47's source made outside this folder (OpenAI Codex's, Dec 15), read line by line before it
came in, with one change of ours (the damaged battery file, below). What it changed:

- **Jobs for the emulation thread** (`EmuJob`): a job that times out while still waiting is cancelled and never runs
  later; once one has started, a caller that waits gets its result. A call made on the emulation thread runs at once.
- **Controllers** (`ControllerState`): each player's buttons and stick held under one lock, and let go on pause, on the
  menu opening or closing, and when a controller goes (its player's slot freed for the next).
- **Files written whole** (`SaveManager.replace`): a `.tmp` beside the file, synced, then moved over it in one step.
  IMPORT SAVE keeps the old file as `som-before-import.srm` the same way (only where it held a game).
- **Starting a game** (`MainActivity.startSession`): the ROM, the battery save and the state load on the emulation
  thread; any failure unloads the game and says why (ROM LOAD FAILED, BATTERY SAVE READ FAILED, STATE LOAD FAILED) on
  the launcher.
- **States** (`Native.restoreState`): a state's battery RAM is put back from the file only where the state is older
  than the last import, in one call with the load.
- **Quitting** and **pausing**: the save on pause waits up to 1.5 s for the emulation thread; QUIT TO TITLE waits for
  its save before the launcher shows.
- **SPLIT with a second display**: the Link stays in this window's half (it went to the second display, leaving the
  half empty).
- **The build**: `build_native.sh` refuses a cached build whose `native` folder isn't this checkout's; `build_apk.sh`
  takes the Link page's version from `../som-link`, or says it's the page as embedded where that folder isn't there.

## The battery file the wrong size (ours)

The app writes `files/som.srm` whole, so only damage from outside makes it any size but 8,192 bytes. Codex's core
refuses such a file (`som_sram_load`, -3), and its Java then refused START GAME, CONTINUE, every slot and IMPORT SAVE
alike: clearing the app's data was the only way on. Since our 0.48 (`SaveManager.damaged`, `setAside`):

- **At start** the file is kept as `files/som-damaged.srm` (the newest one) and taken out of the way. Where the game's
  own check finds games in its first 8 KB (a longer file, as RetroArch pads one), those become the battery file; else
  there is none and the game starts with no saves. A toast says which: SAVE FILE WAS DAMAGED: n GAMES KEPT, or
  STARTING WITH NO SAVES.
- **IMPORT SAVE** over a damaged file keeps it as `som-damaged.srm` and installs the new one (no question: it holds no
  game the app can read).
- A file that can't be read at all (not a size problem) still refuses, with BATTERY SAVE READ FAILED.

## Host checks

From `som-dual`, with a JDK, Python 3 and a C++17 compiler:

```sh
out=$(mktemp -d)
src=app/src/com/jack/somdual
javac --release 8 -encoding UTF-8 -d "$out" "$src"/{SaveImport,SaveManager,EmuJob,ControllerState,HpBars}.java tests/java/MaintenanceTest.java tests/hpbars/HpBarsTest.java
java -cp "$out" com.jack.somdual.MaintenanceTest
java -cp "$out" com.jack.somdual.HpBarsTest
python3 tests/maintenance_native.py
```

`maintenance_native.py` compiles the core's own battery save and state restore code over a stand-in core and makes a
rename fail, a short file, an allocation fail and a load fail. `MaintenanceTest` covers the backup's failure, the
damaged file's three cases (IMPORT SAVE over it, a padded one, a cut-short one), the controllers and the jobs.

## For a device

On a test install with saves you can lose, signed with the same key:

1. A new game, a save, CONTINUE, each slot. IMPORT SAVE of another battery save, then an older slot: the imported
   games still there after a restart.
2. `som.srm` cut short (adb, as the app's own user), then START GAME: the toast, the game playing, `som-damaged.srm`
   kept; the same with a padded one: its games at the file select. A ROM that fails to load: the launcher stays.
3. A direction and a button held as the menu opens, let go, the menu closed: nothing held. With players 2 and 3, the
   app in the background and back, a controller unplugged and plugged in again.
4. SWAP SCREENS with a second display, each SPLIT and back to AUTO, the display unplugged while swapped: both panes
   reachable, also after the background.
5. RetroAchievements' progress after a slot loaded from the launcher; sound, REWIND and the auto state through pause
   and QUIT TO TITLE.
