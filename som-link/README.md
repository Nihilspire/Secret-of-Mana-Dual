# Secret of Mana Link 0.42

A second screen for **Secret of Mana (USA)** on the SNES, played in RetroArch on an Android handheld with two screens (Retroid Pocket Duo, AYN Thor) or on one screen beside RetroArch. It reads the game while you play and shows what the game keeps to itself. It's themed from your own copy of the game: its font, and its window frames in the style you picked in the game's Window Edit.

The same page is the second screen of **Secret of Mana Dual**, which runs the game itself. The Dual adds what needs the game inside the app: SAVE STATES on the page, the monsters' own pictures, setting an ally's AI with a tap, and casting a spell with a tap (TAP TO CAST). Why each feature is there: `..\Secret of Mana - what a companion can fix.md`.

## What it shows
| Tab | What |
|---|---|
| **MAP** | The place you're in, drawn from your ROM's tiles as the game draws them. The ways off are light blue: tap one to name the place it leads to (tap it again to hide the name); Crystal Orbs are blue diamonds; the party is drawn as the game draws them, the leader with a gold point over the head; monsters are red marks, a boss bigger. It opens at 1/2x: drag it, and tap it to change the zoom (1/2x, 1/4x, 1x). SHOW ON MAP in the story hint puts a green arrow on the way. The small window at its top left says how many kinds of monster live here; tap it for LIVES HERE, their list, the ones you've met bright. **On Flammie** it is the whole world: where you are and which way you face, the places you can land, and a line saying where you would land now |
| **PARTY** | Each character's HP and MP (the game's HUD shows only HP), with bars and the level. Under each, a note: DOWN, a status in words (snowman, stone, Moogle, poison and the rest), LEFT BEHIND for an ally off the screen, PLAYER 2 or 3, or LEADS. Under them, the spell closest to its next level. **Tap a character** for their stats as the game's status screen shows them (Strength to Magic Def, and the experience to the next level). **Each has a small grid** at the right, their AI setting as the game's ACT. grid; tap it for the setting in words, the charge, and how to change it in the game |
| **GEAR** | WEAPON ORBS, Watts's side: each weapon kind forged so far and the orbs found for it (gold when he can forge it now, and a line at the foot names them: "Watts can forge: ..."). The items you carry, by name or as the ring shows them |
| **SKILL** | Each character's level with each kind of weapon, and the girl's and the sprite's level with each spirit found, under the heroes' faces: each level with a bar of the way to the next and the % in light blue. WEAPON and MAGIC are tabs at the top: tap one to see its list, whole on every screen |

It also shows:
- **When monsters are about:** a card with their HP, or a big bar for a boss, see-through so MAP shows under it. **MISS** over a monster that dodged a hit, on the card and on MAP (the game shows nothing then). In the Dual, the pause menu's ENEMY HP says where HP shows: over the monsters on the game screen (ONCE HURT, the default, or ALWAYS), on this card (LINK PANEL), or nowhere (OFF).
- **While someone is a snowman or stone:** a line says to cure them before you take a door, because the game can lose a character changed that way at a door.
- **In a shop:** a card for the thing at the top of the ring, with its icon: what an item does and how many you carry, or what a helmet, armor or armlet gives and would change for each of the party. At Watts's: the weapon's next level, its orbs, and whether he can forge it now or what's missing (an orb, or gold).
- **What a chest gave:** FOUND, over the tab you were on, dimmed: the item, the weapon's orb, the gold, or a piece of equipment by name with what it gives and who can wear it.
- **During scenes and dialogue:** the screen goes quiet, with the game's title logo dimmed. **Through a door** it doesn't: it keeps the last picture until the new place has loaded, then shows it as the party walks in.
- **Where the story goes next:** while there's a story hint, the place's name at the top is gold. Tap it: first where the story goes on and whether you're there; then, with SHOW THE HINT, what to do and the next place on the way. SHOW ON MAP puts the way on MAP as an arrow. Both toggle: HIDE THE HINT goes back to the first page, HIDE FROM MAP takes the arrow off.
- **At the ending:** after the Mana Beast, THE END: your run's numbers (each hero's level, spirits, weapon orbs, gold,
  weapon skill and magic, each a tap from its list), a field to sign with a finger, and the date. Tap the field (or
  SIGN) and it fills the whole screen to write on; SAVE there keeps the card, BACK goes back to it with the writing kept.
  The kept cards are under CARDS here, and under SIGNED CARDS in the Dual's menus; END CARD in the settings shows the
  card again. In the Dual on one screen the Link panel slides in with it, and once it's saved shrinks to a small box with
  the time, the date and the signature (tap it for the whole card).
- **A tour:** the first time the field is calm, a short tour frames each part of the screen and says what it does and where to tap. TOUR in the settings shows it again; the start screen has its own.

The tabs share the bottom, with FF (RetroArch's fast-forward) at its right end. The gear at the top right opens the settings: MONSTER HP CARDS (not in the Dual, whose ENEMY HP says it), STORY HINTS, WINDOWS (GREY or BLUE), MAP: UPPER LAYER, SHOW START SCREEN, and TOUR.

## Setting it up
1. In **RetroArch Nightly**: Settings > Network > **Network Commands ON**.
2. Load **Secret of Mana (USA)** with the **Snes9x** core.
3. In the Link: **PICK ROM** and pick the same file, once. The page draws from it, and nothing from the game is in the app.
4. Press **START**. The start screen says what it's waiting for: RetroArch, the game, the right game, or memory reads. AT START sets whether it shows when the app opens; TOUR walks through it.

The Link's window never takes the controller, so RetroArch keeps it.

## Build
In WSL, from this folder: `bash tools/build_apk.sh`. It writes `..\Secret of Mana Link X.Y.apk`.
- **No Gradle and no native code:** Java with javac and dx; the page is `page/`.
- **Source zip:** `python3 tools/make_source_zip.py`.
- **Signing:**
  - The key is `tools/somlink.keystore`, with its password in its `.pass` file. Both stay out of source zips.
  - **Keep them:** a new key forces an uninstall.

## Changes

From 0.15 on, every change but 0.19's icon is in the page, which Secret of Mana Dual shares: an entry names the Dual build with the same page.

### 0.42 (2026-12-28)
The story hint once more, after the story was played through by its lines and its arrow alone. The same page is in Secret of Mana Dual 0.71.
- **The arrow led wrong in six steps, and no longer does:** the top floor of the Empire's castle, the Palace of Darkness (the way goes over its roof), the desert on the way to the Moon Palace, the last room of the Test of Courage, the Grand Palace's second and fourth floors, and the Tree Palace. It now knows waterfalls and strong quicksand, ropes that leave a map by its edge, lifts, and whip posts that have nothing to catch yet. `page/hint.js`, `page/ways.js`.
- **87 steps:** the orb on the Grand Palace's fourth floor, which opens the way on to the Tree Palace, has a step of its own.
- **Eight lines say what was missing:** which doorway leads on where the stairs turn you back, what to answer in the Ice Palace's throne room, the switches that can only be struck while sliding past them, the monsters that magic doesn't hurt.
- **Orbs and whip posts:** the words for an orb name its spirit, or the spell where only one works. At a whip post they say to stand on the spot and strike across the gap.
- **Where there is no sure way, the hint says so:** "The way on isn't clear from here. MAP shows the likely way." Before, it showed a way as if nothing stood in it.

### 0.41 (2026-12-26)
The story hint gone over from start to end. The same page is in Secret of Mana Dual 0.67.
- **86 steps, where there were 44.** The new ones are things the story needs that no hint named: the Magic Rope, the Crystal Orbs that take one spell and no other, the Fire Seed before the cannon to the Empire, the number for the guard there, the key to Gold City's tower, the fight at Tasnica, the Grand Palace's orbs and switches, the last battle. Two parts of the story were in the wrong order. Nearly every line is written again, to say where to go and what to do there. `page/hints.js`; `STORY-FLAGS.md`, "The hint audit".
- **MAP's arrow leads only where the party can walk:** past switches, whip posts, ropes, falls and springs, by cannon and on Flammie, and the hint says in words what MAP marks. Before, there was no way at all at 12 of the 44 steps, and at many others it led to shut doors. `page/hint.js`, `page/ways.js`.
- **Place names:** 28 put right, 16 added.
- **A door at a map's edge:** MAP and the arrow are right at once. Until 0.40 they were wrong for half a second or more there, and the screen went blank for about a second and a half. The arrow also stays through a door or a talk, where it went away for 0.7 seconds.

### 0.40 (2026-12-24)
Since 0.35; 0.36 to 0.39 weren't released on their own. The same page is in Secret of Mana Dual 0.62.
- **The world from Flammie (0.36):** during a flight MAP is the whole world, drawn from your ROM: a gold arrowhead where you are, the places you can land marked, and a line saying where you would land now. Before, a flight showed only the logo.
- **MAP holds still in the fog rooms (0.38):** Pandora Ruins' lower floors, Northtown Ruins and Vampire's room. The room was placed by the drifting fog, so it stood somewhere else at every redraw.
- **SCREEN LOOK (`page/screen.js`, 0.37) is the Dual's alone.** The file here is the one in Dual 0.65, its lines and light evened since the 0.40 APK was built; the Link doesn't use it.

### 0.35 (2026-12-22)
The Dual's new layout for MAP, PARTY, GEAR and SKILL (Follow, Zoom and Exits; NEXT SKILL; Ready first; the closest skills first). The same page is in Secret of Mana Dual 0.53. **The Link looks and works as before:** the layout shows only in the Dual.

### 0.34 (2026-12-19)
The Dual Playbook's "Tap to sign: the field fills the screen". The same page is in Secret of Mana Dual 0.52.
- **TAP TO SIGN:** the card's field opens over the whole screen the page is on, with CLEAR, BACK and SAVE under it. One finger draws; a palm on the glass does nothing. BACK and the app's Back keep the writing unsaved; SIGN AGAIN replaces the card it's on instead of adding one.
- **The signature keeps its shape** wherever it's shown, at any size. Cards signed before now draw as they were.
- **A double tap** can't sign, save or close by accident: a tap within a quarter second of the card, the field or the small box coming up is dropped.
- **In the Dual,** the kept cards are in the launcher's and pause menu's SIGNED CARDS (so the card has no CARDS there), and a card closed by mistake comes back when the Link panel is opened again during the ending. **The Link** keeps CARDS.

### 0.33 (2026-12-15)
The Dual Playbook's "Single screen: the end card shrinks after it's signed". The same page is in Secret of Mana Dual 0.48.
- **In the Dual on one screen,** SAVE on the signed end card asks for the panel as a small 4:3 box at the right edge (`N.panelCompact`), and the page draws only the time and the date, large, and the signature: the ending plays on around it. A tap anywhere on the box brings the whole card back, saved; shutting the panel while it's small shuts the card for the rest of the ending.
- **The Link is as before:** RetroArch's own window has no panel to shrink.

### 0.32 (2026-12-12)
The end card that the other Duals have: the run's numbers, and a field to sign. No build before had one. The same page is in Secret of Mana Dual 0.44.
- **THE END:** after the Mana Beast's death, through the flight and the montage to "The End", a card with the run's numbers, a field to sign, the date and time; SAVE, CARDS, CLOSE. END CARD in the settings after an ending. `CLAUDE.md`, "The end card".

### 0.31 (2026-12-10)
Goes with Secret of Mana Dual's new HP bars over the monsters: where those show, this screen's fight card doesn't. The same page is in Secret of Mana Dual 0.43.
- **In the Dual, the fight card follows ENEMY HP** (the pause menu's GAMEPLAY): it shows with LINK PANEL only. With ONCE HURT or ALWAYS the Dual draws the bars over the monsters on the game screen instead, and with OFF there are none. The settings' MONSTER HP CARDS row isn't shown there, and the tour's IN A FIGHT step says where HP shows.
- **The Link is as before:** the card, and its MONSTER HP CARDS setting.

### 0.30 (2026-12-09)
SKILL shows on every screen how far each level is, and its lists are whole. The same page is in Secret of Mana Dual 0.41.
- **SKILL's levels have bars.** Each hero's level, then a small bar of the way to the next level and the % in light blue, on every screen. On the Duo's lower screen the % never showed before (no room).
- **WEAPON and MAGIC are tabs** at SKILL's top, on every screen. Each list fits whole, with no scrolling (but under the door warning), on the AYN Thor's lower screen too.
- **The rows sit 3 px lower,** clear of the faces.

### 0.29 (2026-12-09)
Two things the AYN Thor's lower screen cut off: SKILL's MAGIC, and the last rows of the stats card. The same page is in Secret of Mana Dual 0.40.
- **SKILL on a narrow screen:** the Thor's lower screen is a 257 x 224 page, and SKILL put MAGIC under WEAPON there, under the tabs where it couldn't be seen. Now the two windows sit side by side as on the Duo's lower screen, and where they don't fit, a drag (or a mouse's wheel) scrolls them, across and, where the screen is short, down. Thin gold bars at the edges show where you are.
- **The stats card keeps every row:** the stats in two columns on every screen, Exp. and Next level beside each other or a row each; where the card is still taller than its room, it scrolls. Until 0.28 it went to one column for a long "Next level" figure and dropped the rows that didn't fit (on the Thor, Magic Def and both experience rows).

### 0.28 (2026-12-04)
One fix, for doors. The same page is in Secret of Mana Dual 0.37.
- **A door no longer dims the screen.** It keeps the last picture until the new place has loaded, with the tabs still working, then draws the new place as the party walks in. A door that runs into a scene or a talk still goes quiet, as before.
- With RetroArch, a state you load there onto another place now keeps the last picture for up to a quarter of a second before the usual short wait, or up to 1.5 seconds where the state was saved with the game holding control (a fade, a scene).

### 0.27 (2026-12-04)
The same page as Secret of Mana Dual 0.36.
- **The game screen's tour comes up on a calm field after a fight.** Until now a monster seen once on a map kept it back until you left the map.

### 0.26 (2026-12-04)
The same page as Secret of Mana Dual 0.35.
- **SKILL's magic rows show the spirits you really have.** The game keeps Lumina, Shade, Luna and Dryad in another order than their levels, so until you had all eight the wrong ones could show as had (at the Empire, Dryad lit and Shade dim). PARTY's next spell level had the same fault.
- The Dual's TAP TO CAST is drawn by the same page, but shows only where the app can press the game's buttons, so not in the Link.

### 0.25 (2026-12-04)
Two small changes to MAP and the header. The same page is in Secret of Mana Dual 0.32.
- **LIVES HERE is see-through,** its tab and its list, as the fight card is.
- **The "?" box after the place's name is gone.** The gold name still means there's a hint, and a tap on it still opens it.

### 0.24 (2026-12-04)
A tour for the game screen, and a see-through fight card. The same page is in Secret of Mana Dual 0.31.
- **The game screen has a tour.** The first time the field is calm it frames each part in turn, changing the tabs as it goes: the story hint, MAP, the ways out, LIVES HERE, a character's stats, the AI grid, Watts's orbs, the items, SKILL, FF and the settings. A fight, a shop and a find are told in words. TOUR in the settings shows it again.
- **The fight card is see-through,** a little darker than the game's windows, so MAP shows under it.
- **All three tours read better** after another pass over their words, for what was clumsy or could be misread.

### 0.23 (2026-12-04)
A cleanup pass over the words, the hints and what's small to tap, and a tour for the start screen. The same page is in Secret of Mana Dual 0.30.
- **The start screen has a tour,** with a gold frame round the part it explains; it shows the first time, and TOUR shows it again. Without the ROM it says the app needs it.
- **The hint's lines say what to do** ("Go to the Grand Palace."), and its pages read more plainly.
- **Words:** clearer lines on FOUND, the shop and Watts's cards, GEAR and the door warning. The AI card names the character and says how to change it. The settings say WINDOWS: GREY or BLUE, and the start screen AT START: ON or OFF.
- **Bigger taps:** MAP's ways out and the gear.
- **Fixed:** PARTY and MAP stopped with an error when the game ran before a ROM was picked.

### 0.22 (2026-12-04)
A character's column on PARTY has two taps now: one for the stats, one for the AI. The same page is in Secret of Mana Dual 0.29.
- **Tap a character on PARTY for their stats,** as the game's status screen shows them: Strength, Agility, Constitution, Intelligence, Wisdom, Attack, Hit %, Defense, Evade %, Magic Def, the experience and what the next level needs. A tap anywhere closes it.
- **The AI card now opens from the small grid** alone.

### 0.21 (2026-12-04)
From the night's playtest. The same page is in Secret of Mana Dual 0.28.
- **Shorter place names** in the header, so that they fit on one line beside the gold. They come from a list that can be edited (`..\Map names.csv`).
- **MAP no longer marks what isn't there:** a gold square where a chest had been opened, and a blue square on a boss's start in its room.

### 0.20 (2026-12-03)
The same page is in Secret of Mana Dual 0.24. Installed on the Retroid Pocket Duo and linked to RetroArch there (the quiet screen with the logo at the title).
- **MAP names a way out only when you tap it;** tap it or its name again to hide it.

### 0.19 (2026-12-03)
- **The icon is the eight Mana Seeds in a ring,** drawn by hand, as the Dual's. Installed on the Retroid Pocket Duo.

### 0.18 (2026-12-03)
- **The start screen stands on the Mana Tree scene,** the same drawing as the Dual's launcher, with the Dual's title window.

### 0.17 (2026-12-03)
The same page is in Secret of Mana Dual 0.21. Installed on the Retroid Pocket Duo, its first install there.
- **MAP holds still.** Its people and monsters came and went; now people aren't drawn, and monsters are steady red marks. It opens at 1/2x, and the party is full size at 1x.
- **MISS** over a monster that dodged a hit, on the fight card and on MAP, where the game itself shows nothing. The fight's monsters are read every round for it.
- **PARTY shows each character's AI** as a small grid, and a tap opens a card with the setting in words and how to change it in the game.
- After a load, the screen waits until its reads are fresh, so it no longer shows "0 GP" or black pictures for a moment.

### 0.16 (2026-12-03)
The same page is in Secret of Mana Dual 0.20.
- **FOUND after a load no longer lists the whole bag.**
- **FOUND names a piece of equipment,** with its icon, what it gives and who can wear it (it said only "Armor").
- **A find shows over the tab you were on,** dimmed, with no logo: a chest is over too soon for the whole screen to go quiet.

### 0.15 (2026-12-03)
The same page is in Secret of Mana Dual 0.19.
- **The story hint's steps** from a playtest that played the story by the hint alone: 44 steps.

### 0.14 (2026-12-03)
The shop card, finished: equipment has its icon, and Watts's forge has a card. The same page is in Secret of Mana Dual 0.18.
- **The shop card shows a helmet's, armor's or armlet's icon,** as the ring draws it.
- **Watts's forge has a card:** the weapon at the top of his ring and its next level, the orbs found and used for it, and whether he can forge it now, or what's missing (an orb, or gold: the game says so only after "Okay?"); who holds it.
- **Not run against RetroArch for this game, and not on a device,** as before. Checked on the PC against the game's own window at two of his forges, through a real forge, and with the reads as RetroArch answers them.
### 0.13 (2026-12-03)
The logo on the quiet screen, and a card for shops. The same page is in Secret of Mana Dual 0.17.
- **The quiet screen shows the game's title logo,** built from your ROM (before, only the Dual had it, cut from its title screen).
- **The shop card.** While a shop's ring is open, a card for the thing at the top of the ring: an item's use and how many you carry; a helmet's, armor's or armlet's defense, evade and magic defense, and what it would change for each of the party, or who can't wear it; at Neko's, that he charges double.
- **Selling no longer shows a FOUND card for the gold.**
- **Not run against RetroArch for this game, and not on a device,** as before. Checked on the PC: the shop card at every item in two shops, with the reads as RetroArch answers them, and the page tests in both apps' modes.

### 0.12 (2026-12-02)
The story hint can be put away again. The same page is in Secret of Mana Dual 0.16.
- **The story hint's buttons toggle.** On the hint's second page:
  - **HIDE THE HINT** goes back to the first page, which says only where the story goes on, and the hint opens there next time. It takes the way off MAP too, since the arrow would give the place away.
  - **SHOW ON MAP** turns the way on MAP on and opens MAP. While it's on, the button reads **HIDE FROM MAP** and turns it off.
- **Reading the hint no longer puts the arrow on MAP by itself;** SHOW ON MAP does. Before, reading turned it on, nothing turned it off, and SHOW ON MAP only opened MAP.
- Where three buttons don't fit in a row (the Duo's lower screen), the two toggles share a row with OK under them.
- **Not run against RetroArch for this game, and not on a device,** as before. Checked on the PC: the hint's buttons pressed as a tap at every test state, and the page tests in both apps' modes.

### 0.11 (2026-12-02)
- **PARTY's heroes and SKILL's heads stand still now,** as the game's own status screen draws them: the boy and the girl exactly as that screen shows them, read from your ROM. The sprite's status screen wasn't reached, so his is his standing pose facing down, the first in his set. Only MAP still shows everyone as they move.
- The monsters' pictures (the Dual's fight card and LIVES HERE) are taken once a kind and stay; the Link has none.
- **SKILL's heads are whole** (before, little but the hair was in sight): each hero's head down to the chin, the sprite's pigtails too, clear of the window's edge.
- **PARTY's names and pictures sit 3 pixels lower,** clear of the window's edge.
- **Grey windows sit on a dark grey,** not near black.
- **What Watts can forge moved from PARTY to GEAR,** where the weapons are: "Watts can forge: Sword, Boomerang" at GEAR's foot, in gold like those weapons' names; "No orbs waiting for Watts." when there are none. PARTY keeps the next spell level.
- **Not run against RetroArch for this game, and not on a device,** as before.

### 0.10 (2026-12-02)
- **MAP ignores a single stray reading of the upper layer's position.** The Dual could read the game in the middle of a frame, and MAP then took the river room's water for a drifting mist and left it out. The upper layer now counts as apart from the ground only when two reads running say so. The Link reads through RetroArch, between frames, so it isn't known to have had the fault; the page is shared, so it has the rule too.
- **Not run against RetroArch for this game, and not on a device,** as before.

### 0.9 (2026-12-02)
- **LIVES HERE moved from PARTY to MAP,** as Xenogears Link does it: a small window at MAP's top left with a monster and how many kinds live here (under the fight card in a fight). Tap it and a card opens beside it with their names, the ones you've met bright; tap again to close it.
- PARTY's summary is back to Watts's line and the next spell.
- **Not run against RetroArch for this game, and not on a device,** as before.

### 0.8 (2026-12-02)
From a QC pass against the DS and 3DS second-screen research (`..\Secret of Mana - QC 0.8 clarity.md`): its findings 1, 2, 3, 4, 6, 8, 9 and 11.
- **The run screen no longer breaks** when RetroArch answers but no game is loaded (since 0.5 it drew an error there). It says "No game yet".
- **MAP's marks:** every way off filled light blue, and the place it leads to named beside it while you've tapped it (0.20; until 0.19 every name showed); the Crystal Orbs the game places there now (by its records and the story's flags); the party drawn as the game draws them at half size, the leader with a gold point; monsters as red marks (a boss bigger), a dropped chest gold. In a fight, MAP shows the part under the fight card, so the leader is never hidden by it.
- **LIVES HERE** on PARTY: the monsters of the place you're in, the ones you've met bright. A box of their own on a tall screen, one line on the lower screen.
- **Letters:** words no longer split ("Chob in Hood") or run together ("firstroom").
- **SKILL's columns** are headed by the heroes' faces, not Z, L and I.
- **GEAR** says WEAPON ORBS, and a line under the bag says what gold means.
- **The hint** names the next place on the way ("Next: Elinee's Castle, 4 doors away."), not only how many doors.
- **Not run against RetroArch for this game, and not on a device,** as before.

### 0.7 (2026-12-02)
- **MAP in the Link,** its tiles decoded from your ROM as the game loads them (video memory isn't readable through RetroArch), with the animated tiles as they stand in memory and the game's own colour maths. RetroArch answers reads a round late, so on a new place MAP waits for its rows ("Reading the map").
- **Settings:** with MAP there are five toggles, so BACK sits beside START SCREEN.
- **Not run against RetroArch for this game, and not on a device.**

### 0.6 (2026-12-02)
- **Text that didn't fit, at the Retroid Pocket Duo's lower screen, fixed:** the header's second line, the settings' rows, the start screen (its buttons, and the last run's line drawn off the screen), GEAR's tables, the chest card, the fight card and the door warning had the window frame through their letters or ran past the screen. Checked by Secret of Mana Dual's `tests/textfit.py` (627 frames of this page, no faults).
- **The tabs are PARTY, GEAR and SKILL** (MAP first in the Dual). GEAR is Watts's side and the bag; SKILL the weapon and spell levels.
- **Words the game's font can't draw** are gone: "(USA)" and "(40%)".
- **Not run against RetroArch for this game, and not on a device,** as before.

### 0.5 (2026-12-02)
- **The story hint's steps after the opening, checked against the game's events.** Seven steps finished somewhere other than the place they named, or skipped something the player has to do first, and one place had no step. They're split or added: Watts, the caves and the axe; the castle and its library; the ruins and the king; the Water Palace before the cannon; the cave past Matango; each Mana Seed room; Joch and his test. 43 steps in all (`STORY-FLAGS.md`, "Steps 6-43").
- **Not run against RetroArch for this game, and not on a device,** as before. Checked on the PC: the decode for every step, four handoffs played on the Dual's driver, and the hint at the 34 save points and eight states.

### 0.4 (2026-12-02)
- **The story hint's opening.** The first step used to be "speak to the elder", shown from a new game on, and still after his talk, which doesn't finish it. Now five steps come first, from the events that move the opening's flag: the sword in the river, home to Potos and the elder outside his house, the monster in the pit, the elder's house, and the old man on the path south. 34 steps in all (`STORY-FLAGS.md`, "The opening").
- **In Secret of Mana Dual, MAP's arrow on the step's own map** now points only at the people (or trigger cells) whose event would move the story on now, with the game's own flag checks followed (`hint.js raises`). In Potos with the sword it could point at the old man, who only matters after the elder's talk.
- **Not run against RetroArch for this game, and not on a device,** as before. Checked on the PC: the hint at the 34 save points and six new states for the opening.

### 0.3 (2026-12-02)
- **Grey windows,** Chrono Trigger DS's way. GREY WINDOWS in the settings goes back to 0.2's blue.
- **PARTY shows each hero as the game draws them now:** their pose's pieces from the game's memory, the tiles from your ROM (`page/sprite.js`).
- **A chest's contents:** while a chest opens, FOUND with the item, its ring icon (decoded from your ROM) and what it does, the weapon's orb, or the gold. A shop's purchase doesn't count.
- **In Secret of Mana Dual only:**
  - MAP is drawn as the game draws it (layer order, priority and colour maths, from the Dual's `io()`);
  - the fight card shows each monster's sprite (from the Dual's video memory);
  - the quiet screen shows the game's own logo (cut from the Dual's title screen).
  - The Link has none of these: RetroArch gives no video memory or picture.
- **Not run against RetroArch for this game, and not on a device,** as 0.1 and 0.2. Checked on the PC in both modes.

### 0.2 (2026-12-01)
- **STORY HINT,** Xenogears Link's way: the place's name in the header turns gold while there's a hint, and a tap opens it. 30 steps from the game's event flags (`STORY-FLAGS.md`, `page/hints.js`); the words are ours, and drafts until checked in play. The page now reads the event flags (`$CF00`, 256 bytes, once a second; it read `$CFA0`-`$CFEF` before).
- **In Secret of Mana Dual only, the arrow on MAP** (`page/hint.js`): the way through the game's doors to the step's place, worked out from your ROM.
- **Not run against RetroArch for this game, and not on a device**, as 0.1. Checked on the PC: the page in Link mode (`..\som-dual\tests\page_live.py --link`), and the hint in the Dual's mode at 34 save points.
- **And the SAVE STATES sheet** (from the source 0.2 of 2026-11-30, in Dual 0.3), which shows in Secret of Mana Dual alone:
  - **The sheet's buttons:** 24 px high, so the window frame stays clear of the game's 12-px letters (18 crossed them on the Retroid Pocket Duo).
  - **The cards:** on a wide card, the picture sits on the left, with SLOT n, the time and the buttons beside it. On a 4:3 page (the Duo's lower screen), each slot is one row; the picture was 8 px high there before.

### 0.1 (2026-11-30)
The first build, structured from Soul Blazer Link 0.12.
- **The tabs:** PARTY, GEAR, the fight card, the door warning and the quiet screen, as above.
- **The look:** the game's font, window frames and the HUD's digits, decoded from the player's ROM.
- **The icon:** a Rabite in the Mana Tree's greens, with LINK. Hand-drawn; editable in Pixel Icon Lab (`tools/icon`).
- **Test status:**
  - **Passing:** the page in Link mode on the Dual's desktop driver, in three places at three screen shapes (`..\som-dual\tests\page_live.py --link`); no ROM pieces in the APK.
  - **Not run against RetroArch for this game, and not on a device.**
