# Secret of Mana Dual 0.48

*Secret of Mana* (Super Nintendo, USA) on two screens: the game on the main screen in widescreen fitted to its shape (16:9, 3:2 and others), and a companion
page (the Link screen) on the other. The Link screen shows a live map, every monster's HP, each hero's stats and AI
setting (tap it to change it), spells to cast with a tap, Watts's orbs, what a shop's item does, and where the story
goes next, if you want to know.

## AI assisted?
- Feel free to skip if you feel strongly about the topic. Initial RAM mapping and code was done with assistance of
  Claude's `Opus 5.5` model. Code is open source so feel free to human it up if you want to.

An unofficial fan project for Android. You need your own copy of the game: nothing from the game comes with the app.

## What's new in 0.48
- **The end card steps aside on one screen:** with the Link panel over the game (LAYOUT: SINGLE SCREEN, as on the
  Konkr Pocket Advance), SAVE on the signed end card now shrinks the panel to a small box at the right edge with only
  the time, the date and your signature, so the ending plays on around it. Tap the box for the whole card again; shut
  the panel and the card goes with it. On two screens nothing changes.
- **SWAP SCREENS with a second display (new since 0.46):** on the Retroid Pocket Duo and the AYN Thor, SWAP SCREENS
  now puts the game on the lower screen and the Link screen on the top one. Until now the switch did nothing there.
  The pause menu stays on the main screen, and SWAP SCREENS shows in SCREENS only where there are two places to swap.
- **Fixes from a bug check of the source** (made with OpenAI Codex and read through before it came in):
  - Saves, imported saves and the ROM copy are written to a new file and swapped in at once, so a failed write keeps
    the file you had.
  - If the game can't start (the ROM, the battery save or a state can't be read), the launcher stays up and says why.
  - A battery save damaged outside the app no longer stops the game: it is kept as `som-damaged.srm`, any games the
    game can still read in it are kept, and a message says what happened.
  - Held buttons and sticks are let go when you pause, open the menu or unplug a controller, so nothing stays held.
  - SPLIT, or the Duo's hinge, now keeps the game and the Link screen on the main screen even with a second display
    on (one half was left empty).
  - Pausing and QUIT TO TITLE wait for the save to finish.

## Previous changes in 0.46
- **MISS only on a real miss:** a hit could show MISS and still take HP off a moment later. While a monster is still
  reacting to an earlier hit, the game holds a new hit's damage and lands it up to a second later; the app read that
  as a hit that did nothing. It now waits for held damage, so MISS shows only where no damage follows. The Link app
  only ever showed dodges, so it never had this.
- **Clear a button (since 0.45):** in CONTROLLER BUTTONS, pick a row and press nothing: after 4 seconds the row is
  cleared and reads NONE, so a quick save, a quick load, fast forward or a combo can be left with no button at all.
  The line under the list counts the seconds down. BACK cancels without changing anything.
- **The menus' new layout (since 0.45):** one centred column of buttons, a line under it saying what the selected row
  does, and the version at the foot, as the other Dual apps have it. The launcher's rows are CONTINUE, START GAME,
  SAVE STATES, PICK ROM (CHANGE ROM once picked), SETTINGS and EXIT. START GAME and RESET ask you to press again.
  CONTROLLER BUTTONS has its own row in SETTINGS and fits on one screen, the controller's buttons listed before the
  keyboard's.

## Design Philosophy
The goal of these projects is to take the most common complaints of a game and see if they can be mitigated through more information. Old reviews, internet forums, and videos are researched beforehand to see where extra information can help.

## What it does
- **Widescreen (WIDESCREEN):** the field carries on past both sides of the SNES picture to fill the screen (16:9, 3:2, 16:10 or 5:3, fitted to its shape), including MODE 7 and Monsters. The HUD and windows stay the SNES's shape, and the text stays sharp. Narrow rooms carry
  their edge on into the sides; the boss rooms, the opening's flight and the fall from the log are drawn wide.
  <img width="800" height="896" alt="02 Widescreen or the original 4x3 picture" src="https://github.com/user-attachments/assets/c0a11cf1-23d4-47a7-9914-12bd7330ee26" />
- **Live map (MAP):** the place drawn from its own tiles exits and other POI marked. Tap a way out to see where it leads. Drag to look around; tap to change the zoom.
<img width="800" height="896" alt="03 Live MAP with ways out named on a tap" src="https://github.com/user-attachments/assets/1dba358d-6c23-4a9c-aae9-f1e545100c4a" />
- **LIVES HERE** lists the
  monsters of the place. Walk through a door and the map stays up, then shows the new place as you walk in.
  <img width="2000" height="2240" alt="04 LIVES HERE monster list" src="https://github.com/user-attachments/assets/f8ceedcc-a34c-430f-b75d-470ef7695b2c" />

- **Enemy HP (ENEMY HP):** a slim bar over each monster on the game screen once it's hurt, and a box for each boss at
  the top right with its name, bar and HP. Or, with LINK PANEL, each monster's HP on a see-through card over the Link
  screen's map, with a big bar for a boss.
<img width="800" height="896" alt="Secret of Mana Dual 0 43 - ENEMY HP" src="https://github.com/user-attachments/assets/eaa8f3b4-3c7f-4a6d-a1c8-97f164ce46d9" />
<img width="2000" height="2240" alt="06 Monster HP cards and the boss bar" src="https://github.com/user-attachments/assets/13e4182f-af0f-44f1-81e9-a6da8462ae62" />

- **Hero stats (PARTY):** tap a hero to see their stats, laid out like the game's status screen. Tap again to close them.
 <img width="800" height="896" alt="08 Hero stats card on PARTY" src="https://github.com/user-attachments/assets/11e6244f-8bed-4a86-976d-2012cb84615a" />

- **Ally AI on the second screen (PARTY):** Each hero's AI grid. Tap the small grid on a hero's card and it opens big;
  tap a cell to set it in the game (Dual Only). For Link, ai settings are still more transparent but require menuing.
  <img width="800" height="896" alt="09 AI grid set from the Link screen" src="https://github.com/user-attachments/assets/eaecfdcb-c9f1-4bc4-85a0-95e989bd33b5" />

- **Tap to cast (PARTY):** tap CAST on the girl's or the sprite's card, then a spirit, a spell and who it's for. The
  ring menu opens and turns by itself on the game screen, and the spell goes off. Attack spells can hit one monster or
  all of them (Dual Only).
  <img width="800" height="896" alt="10 Tap to cast from the Link screen" src="https://github.com/user-attachments/assets/ed9547d2-f20a-4bdd-8c4f-cfcd074c6962" />

- **MISS:** the game shows originally has no indication when a hit does nothing. The app shows MISS over the monster on the game screen and
  on the Link screen (SHOW MISSES).
- **Story hint:** the title bar name turns gold while the story has somewhere to go. Tap it for where it goes on, then
  for the hint itself and an arrow on the map. Two levels of guidance: Where next story flag is set and map name, or a more guided experience with a compass pointing the way.
  <img width="800" height="896" alt="12 Story hint pop-up" src="https://github.com/user-attachments/assets/6f7c5457-eb92-4953-9705-fe3f80d39d5c" />

- **Shop and forge cards:** while a shop's ring is open, an item's description is displayed on the lower screen. At Watts's, the weapon's next level, its orbs, and whether he can forge it now is displayed.
  <img width="2000" height="2240" alt="15 Watts forge card" src="https://github.com/user-attachments/assets/906ffd37-b587-40cb-bc3e-355ec2c3006d" />
<img width="2000" height="2240" alt="14 Shop card with item notes" src="https://github.com/user-attachments/assets/3b357b59-4dc1-4340-beb0-d7f41ae5c930" />

- **FOUND:** Opening a chest will now list the contents on the lower screen with the in-game description.
  <img width="2000" height="2240" alt="16 FOUND card for a chest" src="https://github.com/user-attachments/assets/752f5533-15ba-4e40-9655-e5b1bd7a1b39" />
- **End card:** after the Mana Beast, the Link screen shows your run's numbers with a field to sign with a finger and
  the date. Signed cards are kept (CARDS), and END CARD in the Link screen's settings shows it again. On one screen,
  once it's saved, the card shrinks to a small box beside the ending; tap it for the whole card.
- **GEAR and SKILL:**  tracks the number of weapon orbs found and used for each weapon kind, the bag, and every weapon and spirit level.
- **No slowdown (NO SLOWDOWN):** Overclocks the emulated CPU to prevent slowdown when multiple enemies or effects are on-screen
- **Allies keep up (ALLIES KEEP UP):** an ally stuck behind something no longer prevents you from progression; they are brought over to the party after
  a second.
- **Quality of life:** Four changes to the game, each off by default. EARLY SWING DAMAGE, EARLY SWING AIM, FAST RING
  MENU and FAST CHESTS (see Settings).
- **Rewind:** hold L3 and X to go back, about two and a half minutes at most.
- **Fast forward:** press R3, or tap FF on the Link screen; again for normal speed.
- **Save states:** four slots, each with a picture and the time, plus a quick save and CONTINUE.
- **Tours:** the launcher and the Link screen each show a short tour the first time, framing each part and saying what
  it does. APP TOUR (SETTINGS > SYSTEM, from the launcher) and TOUR (the Link screen's gear) show them again.

## What you need
- **Android 9 or newer**, 64-bit (arm64-v8a).
- **Two screens** for the full layout. Played on the Retroid Pocket Duo and Microsoft Surface Duo. On one screen, ONE SCREEN gives the game the
  whole screen and slides the Link screen in from the right (see Screens).
- **Your own *Secret of Mana* (USA) game file:** a plain `.sfc` or `.smc` file, not zipped, 2 MB.
  CRC32 `D0176B24`, SHA-1 `8133041a363e3cc68cedef40b49b6d20d03c505d`. A copier header is taken off. The app checks the
  file when you pick it and refuses any other: NOT SECRET OF MANA USA. Other regions and fan translations aren't
  accepted.
- **RetroAchievements (softcore):** SETTINGS > RETROACHIEVEMENTS, off at first. Turn it on and LOG IN with your
  retroachievements.org account (it needs an internet connection). Unlocks show as cards over the game, and
  ACHIEVEMENTS lists the set. For hardcore RA, use LINK with RetroArch Nightly.

## Install
1. Download `Secret.of.Mana.Dual.0.48.apk` from the Assets of the latest release: <https://github.com/Nihilspire/Secret-of-Mana-Dual/releases/latest>
2. Open it on the device. The first time, Android asks you to allow installs from the app you opened it with (your
   browser or file manager).
3. Start **Secret of Mana Dual** and choose **PICK ROM**, then pick your game file. The app keeps its own copy (2 MB),
   so the file can stay where it is. If using LINK, start the LINK app on the secondary display once Retroarch Nightly is running.
4. Choose **START GAME**.

**Updating:** install the new APK over the old one. Your saves stay.

## Screens
SETTINGS > SCREENS > LAYOUT. SECOND SCREEN is the default.

| LAYOUT | Main screen | Second screen |
|---|---|---|
| **SECOND SCREEN** | The game | The Link screen |
| **ONE SCREEN** | The Link screen slides in from the right (tap the arrow at the edge, or use the hotkey) | Allows for playing the game in 16:9 support with a single-screen device |

With SECOND SCREEN on a single screen:
- **SPLIT** (AUTO, OFF, SIDE BY SIDE, TOP AND BOTTOM) and **HINGE GAP** divide the screen in two. AUTO splits at the
  hinge of a device that reports one.
- **LINK SIDE PANEL** puts the Link screen beside the game on one wide screen.
- **SWAP SCREENS** swaps the game's half and the Link screen's, e.g. moves game to bottom screen and Link panel above.
  With a second display (the Retroid Pocket Duo, the AYN Thor) it puts the game on the second display and the Link
  screen on the main one; the menus stay on the main one. It shows only where there are two places to swap.
- **SECOND DISPLAY** (on by default) puts the Link screen on a second display when there is one. Turned off, the game
  plays alone, and **LINK SCREEN** in the pause menu puts the Link screen over the game until you press Back or the
  menu button.

## Controls
| Button | Does |
|---|---|
| D-pad, left stick | D-pad |
| Bottom / right face button | B / A, in the SNES's positions |
| Left / top face button | Y / X |
| L1 / R1 | L / R |
| Start, Select | Start, Select |
| L2 / R2 | Quick save / quick load |
| R3 | Fast forward on / off |
| L3 | Slide the Link screen in or out (ONE SCREEN) |
| L3 + L1 / L3 + L2 | Save to slot 1 / load slot 1 |
| L3 + X (hold) | Rewind |
| L3 + R1 | Fast forward on / off |
| Back, Mode | Pause menu |

The Link screen is used by touch. Every button, and each L3 combo, can be changed in SETTINGS > CONTROLLER BUTTONS:
pick one, then press its new button; a button already in use swaps with it. Press nothing for 4 seconds and the row
is cleared (NONE). BACK TO DEFAULTS puts the table above back. On a device without buttons, an on-screen TOUCH PAD appears (SETTINGS > CONTROLS: TOUCH PAD AUTO, ON or
OFF, and PAD OPACITY).

## The Link screen
Tap a tab at the bottom to switch:
- **MAP:** the live map (tap a light blue way out for its name; drag to look around; tap elsewhere to zoom between
  1/2x, 1/4x and 1x). Tap **LIVES HERE** at the top left opens the list of this place's monsters. The story hint's arrow
  shows here when you ask for it.
- **PARTY:** each hero's HP, MP, level and status, who leads, If an ally is left behind, the spell closest to its next level,
  and the AI grid. Tap a hero for their stats; tap the small grid on their card to open it big, and tap a cell to set
  it. CAST on the girl's and the sprite's cards casts a spell (Dual). In a fight with ENEMY HP at LINK PANEL, the monster
  HP cards show here too.
- **GEAR:** Watts's orbs for each weapon kind, the bag, and which weapons he can forge now. Also shows current usable items held by the party.
- **SKILL:** each hero's level with every weapon kind, and the spirits' levels, each with a bar and the % to the next
  level. WEAPON and MAGIC are tabs at the top.
- **FF:** toggle fast forward on and off.

The place's name and your gold are at the top; a gold name means the story hint has a step for you. The gear at the top
right opens the Link screen's settings and SAVE STATES. During cutscenes and dialogue, the Link screen dims and shows only
FF. Doors don't dim it: it keeps the last place until the new one is ready.

## Default Settings
- **DISPLAY:** WIDESCREEN (ON, fitted to the screen), SHAPE (SQUARE PIXELS, TV 4:3 or STRETCH), INTEGER SCALE, SHOW FPS.
- **SCREENS:** LAYOUT, SPLIT, HINGE GAP, LINK SIDE PANEL, SECOND DISPLAY, SWAP SCREENS (where it can swap).
- **CONTROLS:** TOUCH PAD, PAD OPACITY, CONTROLLER BUTTONS.
- **CONTROLLER BUTTONS** (its own row too): every button and combo (see Controls).
- **GAME SOUND** (ON).
- **GAMEPLAY:** NO SLOWDOWN (ON), ALLIES KEEP UP (ON), SHOW MISSES (ON), ENEMY HP (ONCE HURT; ALWAYS, LINK PANEL or
  OFF), REWIND (ON).
- **QUALITY OF LIFE** (each OFF):
  - EARLY SWING DAMAGE: a swing before 100% does twice the damage it did (So half-damage from full 100% bar). The game halves it twice; this takes one
    halving out.
  - EARLY SWING AIM: a swing before 100% aims as well as one at 100%.
  - FAST RING MENU: the ring turns twice as fast, and opens and closes sooner.
  - FAST CHESTS: the lock-breaking animation is over in under a second.
- **RETROACHIEVEMENTS** (OFF): softcore only. ON / OFF, LOG IN or LOG OUT, and ACHIEVEMENTS once the game's set is
  loaded.
- **SYSTEM:** CHANGE ROM, SKIP LAUNCHER, IMPORT SAVE (from the launcher), APP TOUR (from the launcher).
- **On the Link screen (the gear):** STORY HINTS, GREY WINDOWS (grey or blue windows; the menus follow), MAP: UPPER
  LAYER. Each ON. TOUR shows the Link screen's tour again. (The Link app also has MONSTER HP CARDS there; in the Dual,
  ENEMY HP decides.)

## Saves
- **The game's own save** is kept in the app, the same battery save other emulators write.
- **IMPORT SAVE** (SETTINGS > SYSTEM, from the launcher) brings in a battery save from RetroArch or another emulator: its
  `.srm` or `.sav` (8 KB; RetroArch's compressed `.srm` too). The app checks it is Secret of Mana's, asks before replacing a save that has games in it, and
  keeps the old one. Load your game from the title screen (START GAME). CONTINUE and older save states keep
  the imported saves.
- **CONTINUE** starts where you left off: the app saves your place when it goes to the background.
- **SAVE STATES:** four slots, each with a picture and the time, from the pause menu, the launcher's SAVE STATES or the
  Link screen's gear.
- **Quick save and load** (L2 / R2) use a separate slot. **L3 + L1 / L3 + L2** save and load slot 1 without asking.
- **REWIND** goes back through what you played since the last load. Loading a state or a reset clears it.
- **Pause menu:** RESUME, SAVE STATES, ACHIEVEMENTS (with RetroAchievements on and the set loaded), LINK SCREEN (while
  the Link screen isn't showing), SETTINGS, RESET, QUIT TO TITLE.

## Known issues
- **Widescreen:** where a room is narrower than the screen, the room's edge is carried on into the sides, which shows
  as repeated stripes in certain places. These require individual fixes, so it's possible I missed a map or two in the testing.
- **NO SLOWDOWN** runs the field at double the SNES's speed; gameplay is unaffected, but it's not an authentic experience.
- **ALLIES KEEP UP:** the game's own tether comes back while a second person plays an ally. Not tried yet with two
  people.
- **ENEMY HP:** when two monsters stand close together their bars overlap. A boss's box can cover the right end of the
  game's spell-name banner at the top of the screen, most on 3:2 screens or with WIDESCREEN off.
- **Story hint:** there's no arrow where the way on the cannon. The route can pass a door the story
  hasn't opened yet, and the arrow points at where a person starts, which isn't always where they stand later.

Found a problem? Message on discord or put a note on the github. 

## Source and licence
Secret of Mana Dual is free software under the GNU General Public License, version 3 (the licence of the bsnes-hd core
it's built on). The source for this version is `Secret.of.Mana.Dual.0.48.source.zip`, beside the APK; its `README.md`
says how to build it.

## Credits
- **Emulation:** bsnes-hd by DerKoun (GPL-3.0, <https://github.com/DerKoun/bsnes-hd>), based on bsnes by Near, with
  this project's patch for the wide picture and the sharp text.
- **RAM map:** this project's own work from the game's ROM and RAM, starting from RetroAchievements' code notes for
  the game.
- **QUALITY OF LIFE:** the changes are this project's own few bytes. Where to look came from known community fixes,
  among them the notes of Moppleton's Secret of Mana Randomizer.
- **RetroAchievements:** rcheevos (MIT, <https://github.com/RetroAchievements/rcheevos>); the achievement set and its
  pictures come from retroachievements.org.

*Secret of Mana* is a trademark of Square Enix. This project isn't affiliated with or endorsed by Square Enix or
Nintendo.
