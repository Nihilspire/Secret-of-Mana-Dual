# Secret of Mana Dual: credits

**Emulator core: bsnes-hd** by DerKoun (https://github.com/DerKoun/bsnes-hd @ `fc26b25`), after bsnes by byuu,
GPL-3.0. This app builds it from source with the changes in `native/bsnes-dual.patch` and its own frontend
(`native/somcore.cpp`). The full text is in `bsnes-hd-GPL-3.0.txt` beside this file.

**RetroAchievements** (0.33, softcore only, off until the player turns it on and logs in): **rcheevos** 12.3.0 by the
RetroAchievements team (https://github.com/RetroAchievements/rcheevos, MIT; the text is in `rcheevos-MIT.txt` beside
this file), in `native/rcheevos` with the disc, zip and encrypted hashing left out. The app's glue (`native/ra.c`)
follows Portrait of Ruin Dual's, itself after upstream SeedlessDS's `ra_client.c` (GPL-3.0-or-later). What goes to
retroachievements.org: the player's name and login token (the password once, at LOG IN), the ROM's hash, unlocks and
the game being played. Not affiliated with RetroAchievements.org.

**Nothing from the game ships.** The player supplies their own *Secret of Mana* (USA) ROM; the menus, the Link screen
and the touch pad draw the game's letters, windows and pictures from it at run time.

*Secret of Mana* is a trademark of Square Enix. This project is not affiliated with Square Enix or Nintendo.
