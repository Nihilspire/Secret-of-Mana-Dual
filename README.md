# Secret of Mana Dual 0.72

*Secret of Mana* (Super Nintendo, USA) on two screens: the game on the main screen in widescreen fitted to its shape (16:9, 3:2 and others), and a companion
page (the Link screen) on the other. The Link screen shows a live map, every monster's HP, each hero's stats and AI
setting (tap it to change it), spells to cast with a tap, Watts's orbs, what a shop's item does, and where the story
goes next, if you want to know.

<img width="1280" height="640" alt="social-preview" src="https://github.com/user-attachments/assets/20b3496d-5635-4bce-b816-1ab746650ffd" />

## AI assisted?
- Feel free to skip if you feel strongly about the topic. Initial RAM mapping and code was done with assistance of
  Claude's `Opus 5.5` model. Code is open source so feel free to human it up if you want to.

An unofficial fan project for Android. You need your own copy of the game: nothing from the game comes with the app.

## Design Philosophy
The goal of these projects is to take the most common complaints of a game and see if they can be mitigated through more information. Old reviews, internet forums, and videos are researched beforehand to see where extra information can help.

## What it does
- **Widescreen (WIDESCREEN):** the field carries on past both sides of the SNES picture to fill the screen (16:9, 3:2, 16:10 or 5:3, fitted to its shape), including MODE 7 and Monsters. The HUD and windows stay the SNES's shape, and the text stays sharp. Narrow rooms carry
  their edge on into the sides; the boss rooms, the opening's flight, the sky on Flammie and the fall from the log are drawn wide.
  <img width="800" height="896" alt="02 Widescreen or the original 4x3 picture" src="https://github.com/user-attachments/assets/c0a11cf1-23d4-47a7-9914-12bd7330ee26" />
- **Live map (MAP):** the place drawn from its own tiles exits and other POI marked. Tap a way out to see where it leads, or tap Exits to name every way out in sight. Drag to look around; Follow brings the map back to your party, and Zoom (or a tap) changes the zoom (Follow, Zoom and Exits are Dual Only).
<img width="800" height="896" alt="03 Live MAP with ways out named on a tap" src="https://github.com/user-attachments/assets/1dba358d-6c23-4a9c-aae9-f1e545100c4a" />
- **On Flammie:** the whole world on the map, with where you are and which way you face, the places you can land, and a
  line saying where you would land now.
- **LIVES HERE** lists the
  monsters of the place. Walk through a door and the map stays up, then shows the new place as you walk in.
  <img width="2000" height="2240" alt="04 LIVES HERE monster list" src="https://github.com/user-attachments/assets/f8ceedcc-a34c-430f-b75d-470ef7695b2c" />

- **Enemy HP (ENEMY HP):** a slim bar over each monster on the game screen once it's hurt, and a box for each boss at
  the top right with its name, bar and HP. Or, with LINK PANEL, each monster's HP on a see-through card over the Link
  screen's map, with a big bar for a boss.
<img width="800" height="896" alt="Secret of Mana Dual 0 43 - ENEMY HP" src="https://github.com/user-attachments/assets/eaa8f3b4-3c7f-4a6d-a1c8-97f164ce46d9" />
<img width="2000" height="2240" alt="06 Monster HP cards and the boss bar" src="https://github.com/user-attachments/assets/13e4182f-af0f-44f1-81e9-a6da8462ae62" />

- **Charge meter (CHARGE METER, off):** a slim bar over your character shows the weapon getting ready after a swing
  (grey), its charge with the level beside it (blue), and when it can go no higher (gold).

- **Graphics options (GRAPHICS, each off):** sun rays, dappled sunlight, cloud shade, weather, heat haze, floating lights,
  water effects, shadows, glow, spells that light up the ground, a light depth blur and richer colors on the game screen,
  and an LCD or CRT look on both screens. Weather is snow, sand, petals or leaves in their places, and now and then rain
  outdoors until you go inside.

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
  87 steps cover the whole story, and the arrow leads only where you can walk: past switches, whip posts and ropes, by
  cannon and on Flammie.
  <img width="800" height="896" alt="12 Story hint pop-up" src="https://github.com/user-attachments/assets/6f7c5457-eb92-4953-9705-fe3f80d39d5c" />

- **Shop and forge cards:** while a shop's ring is open, an item's description is displayed on the lower screen. At Watts's, the weapon's next level, its orbs, and whether he can forge it now is displayed.
  <img width="2000" height="2240" alt="15 Watts forge card" src="https://github.com/user-attachments/assets/906ffd37-b587-40cb-bc3e-355ec2c3006d" />
<img width="2000" height="2240" alt="14 Shop card with item notes" src="https://github.com/user-attachments/assets/3b357b59-4dc1-4340-beb0-d7f41ae5c930" />

- **FOUND:** Opening a chest will now list the contents on the lower screen with the in-game description.
  <img width="2000" height="2240" alt="16 FOUND card for a chest" src="https://github.com/user-attachments/assets/752f5533-15ba-4e40-9655-e5b1bd7a1b39" />
- **End card:** after the Mana Beast, the Link screen shows your run's numbers with the date and a field to sign. Tap the
  field and it fills the screen to write on with a finger. Signed cards are kept in SIGNED CARDS (the pause menu, and the
  launcher's SETTINGS), and END CARD in the Link screen's settings shows the card again. On one screen, once it's saved,
  the card shrinks to a small box beside the ending; tap it for the whole card.
- **GEAR and SKILL:**  tracks the number of weapon orbs found and used for each weapon kind, the bag, and every weapon and spirit level.
  Ready first puts the weapons Watts can forge now at the top, and SKILL lists the closest to a level up first (Dual Only).
- **No slowdown (NO SLOWDOWN):** Overclocks the emulated CPU to prevent slowdown when multiple enemies or effects are on-screen
- **Allies keep up (ALLIES KEEP UP):** an ally stuck behind something no longer prevents you from progression; they are brought over to the party after
  a second.
- **Quality of life:** Nine changes to the game, each off by default. EARLY SWING DAMAGE, EARLY SWING AIM, FAST RING
  MENU, FAST CHESTS, MP ON LEVEL UP, EQUAL MAGIC EXP, FREE RUNNING, BUG FIXES and CENTERED CAMERA (see Settings).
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
1. Download `Secret.of.Mana.Dual.0.72.apk` from the Assets of the latest release: <https://github.com/Nihilspire/Secret-of-Mana-Dual/releases/latest>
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
| Back, Mode | Pause menu (first closes the Link screen if it is open over the game) |

The Link screen is used by touch. Every button, and each L3 combo, can be changed in SETTINGS > CONTROLLER BUTTONS:
pick one, then press its new button; a button already in use swaps with it. Press nothing for 4 seconds and the row
is cleared (NONE). BACK TO DEFAULTS puts the table above back. On a device without buttons, an on-screen TOUCH PAD appears (SETTINGS > CONTROLS: TOUCH PAD AUTO, ON or
OFF, and PAD OPACITY).

## The Link screen
Tap a tab at the bottom to switch:
- **MAP:** the live map (tap a light blue way out for its name; drag to look around; tap elsewhere to zoom between
  1/2x, 1/4x and 1x). In the Dual, **Follow**, **Zoom** and **Exits** are at the top right, under one **Tools** button
  where the screen is narrow. Tap **LIVES HERE** at the top left opens the list of this place's monsters. The story hint's arrow
  shows here when you ask for it.
- **PARTY:** each hero's HP, MP, level and status, who leads, If an ally is left behind,
  and the AI grid. **NEXT SKILL** shows the two weapon or magic levels closest to going up, and its SKILL button opens the
  list (Dual; the Link shows the closest spell). Tap a hero for their stats; tap the small grid on their card to open it big, and tap a cell to set
  it. CAST on the girl's and the sprite's cards casts a spell (Dual). In a fight with ENEMY HP at LINK PANEL, the monster
  HP cards show here too.
- **GEAR:** Watts's orbs for each weapon kind, the bag, and which weapons he can forge now. Also shows current usable items held by the party.
  **Ready first** moves the weapons he can forge to the top (Dual).
- **SKILL:** each hero's level with every weapon kind, and the spirits' levels, each with a bar and the % to the next
  level. WEAPON and MAGIC are tabs at the top. In the Dual, the closest to a level up come first.
- **FF:** toggle fast forward on and off.

The place's name and your gold are at the top; a gold name means the story hint has a step for you. The gear at the top
right opens the Link screen's settings and SAVE STATES. During cutscenes and dialogue, the Link screen dims and shows only
FF. Doors don't dim it: it keeps the last place until the new one is ready.

## Default Settings
- **DISPLAY:** WIDESCREEN (ON, fitted to the screen), SHAPE (SQUARE PIXELS, TV 4:3 or STRETCH), INTEGER SCALE, SHOW FPS.
- **GRAPHICS** (each OFF; Android 10 or newer):
  - SUN RAYS: soft light across the field outdoors.
  - DAPPLED SUNLIGHT: sun and leaf shade on the ground in the woods.
  - CLOUD SHADE: the shade of clouds drifts over open land.
  - WEATHER: snow, sand, petals or leaves in their places; now and then rain, until you go indoors.
  - HEAT HAZE: the far ground shimmers in the desert.
  - AMBIENT PARTICLES: lights float in magical places, and pollen in the woods.
  - WATER EFFECTS: still water glints, and rings spread where you wade.
  - SHADOWS: everyone casts a shadow on the ground.
  - GLOW: magic, fire and other bright things shine.
  - MAGIC LIGHTING: spells light the ground and everyone near them.
  - DEPTH BLUR: the top and bottom edges of the field go a little soft.
  - LAYER DEPTH: soft shade under trees and roofs and round characters.
  - COLOR AND VIGNETTE: richer colors and darker corners.
  - SCREEN LOOK: LCD GRID, CRT CURVED or CRT FLAT, on the game and the Link screen.
- **SCREENS:** LAYOUT, SPLIT, HINGE GAP, LINK SIDE PANEL, SECOND DISPLAY, SWAP SCREENS (where it can swap).
- **CONTROLS:** TOUCH PAD, PAD OPACITY, CONTROLLER BUTTONS.
- **CONTROLLER BUTTONS** (its own row too): every button and combo (see Controls).
- **GAME SOUND** (ON).
- **GAMEPLAY:** NO SLOWDOWN (ON), ALLIES KEEP UP (ON), SHOW MISSES (ON), ENEMY HP (ONCE HURT; ALWAYS, LINK PANEL or
  OFF), CHARGE METER (OFF), REWIND (ON).
- **QUALITY OF LIFE** (each OFF):
  - EARLY SWING DAMAGE: a swing before 100% does twice the damage it did (So half-damage from full 100% bar). The game halves it twice; this takes one
    halving out.
  - EARLY SWING AIM: a swing before 100% aims as well as one at 100%.
  - FAST RING MENU: the ring turns twice as fast, and opens and closes sooner.
  - FAST CHESTS: the lock-breaking animation is over in under a second.
  - MP ON LEVEL UP: a level up fills MP as well as HP.
  - EQUAL MAGIC EXP: spells gain full experience where weapons are put away, not half.
  - FREE RUNNING: running costs no stamina with no monsters near.
  - BUG FIXES: bugs of the original game: the freeze when a spell is cast right after a boss falls, damage on its way lost
    by using an item, the Magic Rope always used by the boy, confusion kept in a save and in the ring menu, a charge kept
    across a weapon change, and two more.
  - CENTERED CAMERA: the map scrolls up and down sooner, so you see further ahead. Boss rooms, scenes and two-player
    games keep the game's own camera.
- **RETROACHIEVEMENTS** (OFF): softcore only. ON / OFF, LOG IN or LOG OUT, and ACHIEVEMENTS once the game's set is
  loaded.
- **SIGNED CARDS** (from the launcher, once you've signed one): the end cards you've kept.
- **SYSTEM:** CHANGE ROM, SKIP LAUNCHER, APP TOUR (from the launcher).
- **On the Link screen (the gear):** STORY HINTS, GREY WINDOWS (grey or blue windows; the menus follow), MAP: UPPER
  LAYER. Each ON. TOUR shows the Link screen's tour again. (The Link app also has MONSTER HP CARDS there; in the Dual,
  ENEMY HP decides.)

## Saves
- **The game's own save** is kept in the app, the same battery save other emulators write.
- **SAVE FILE** (the launcher) shows which of the game's four files hold a game, and has two rows:
  - **IMPORT SAVE FILE** brings in a battery save from RetroArch or another emulator: its `.srm` or `.sav` (8 KB;
    RetroArch's compressed `.srm` too). The app checks it is Secret of Mana's, asks before replacing a save that has
    games in it, and keeps the old one. Load your game from the title screen (START GAME). CONTINUE and older save
    states keep the imported saves.
  - **EXPORT SAVE FILE** writes your saved games out as an `.srm` (named after your ROM) wherever you pick, for
    RetroArch or another emulator. In a game, quit to the title first.
- **CONTINUE** starts where you left off: the app saves your place when it goes to the background.
- **SAVE STATES:** four slots, each with a picture and the time, from the pause menu, the launcher's SAVE STATES or the
  Link screen's gear.
- **Quick save and load** (L2 / R2) use a separate slot. **L3 + L1 / L3 + L2** save and load slot 1 without asking.
- **REWIND** goes back through what you played since the last load. Loading a state or a reset clears it.
- **Pause menu:** RESUME, SAVE STATES, ACHIEVEMENTS (with RetroAchievements on and the set loaded), SIGNED CARDS
  (once you've signed one), LINK SCREEN (while the Link screen isn't showing), SETTINGS, RESET, QUIT TO TITLE.

## Known issues
- **Widescreen:** where a room is narrower than the screen, the room's edge is carried on into the sides, which shows
  as repeated stripes in certain places. These require individual fixes, so it's possible I missed a map or two in the testing.
- **NO SLOWDOWN** runs the field at double the SNES's speed; gameplay is unaffected, but it's not an authentic experience.
- **ALLIES KEEP UP:** the game's own tether comes back while a second person plays an ally. Not tried yet with two
  people.
- **ENEMY HP:** when two monsters stand close together their bars overlap. A boss's box can cover the right end of the
  game's spell-name banner at the top of the screen, most on 3:2 screens or with WIDESCREEN off.
- **Story hint:** the arrow points at where a person starts, which isn't always where they stand later. In a few spots
  the way on isn't certain; the hint says so, and the map shows the likely way.

Found a problem? Message on discord or put a note on the github. 

## Source and licence
Secret of Mana Dual is free software under the GNU General Public License, version 3 (the licence of the bsnes-hd core
it's built on). The source for this version is `Secret.of.Mana.Dual.0.72.source.zip`, beside the APK; its `README.md`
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
