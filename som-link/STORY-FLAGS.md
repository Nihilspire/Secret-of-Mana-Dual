# Story flags and a "where next" hint

Research for the "where next" line (complaint 6 in `..\Secret of Mana - what a companion can fix.md`). Built into the page
in Link 0.2 and Dual 0.4 as STORY HINT (see [In the page](#in-the-page-link-02-dual-04)). **The step table now lives in
`page/hints.js`**: the table below is its copy, and the tools read `hints.js`.

## What was looked at (2026-11-30)
- **som-decomp** (`github.com/cidwel/som-decomp`, GPL-3.0): a decompilation with documentation of the event engine
  (`docs/cutscene-engine.md`), the text format (`docs/text.md`) and a WRAM map for a companion (`docs/wram-companion-map.md`).
  - **It has no guide, walkthrough or story-flag list.**
  - What it gives:
    - the event commands and their lengths;
    - where the scripts live;
    - how a map's events and object records are found;
    - that the event flags are one byte each at `$7E:CF00 + n`.
- **secret-of-mana-ds** (`github.com/cidwel/secret-of-mana-ds`, GPL-3.0), the same author's companion apps:
  - Snes9x with a second screen (ring menu, status, map), widescreen and save states, for the AYN Thor, 3DS and PC.
  - **No "where next" hint either.** It's prior art for the Dual; no code was taken from it.
- **The Secret of Mana Randomizer's `EventFlags.cs`** (Moppleton, LGPL-2.1) names most flags by area (Potos, Water Palace,
  Gaia's Navel, Witch Castle and on). The flag notes below are in our words, checked against the saves.

## How the flags work (som-decomp, checked here)
- **Storage:** 256 bytes at `$7E:CF00`. Events treat each one as a 4-bit counter, keeping the high nibble:
  - `30 f v` sets it;
  - `29 f` adds one;
  - `2A f` takes one away.
- **Checks:**
  - `42 f lo|hi` runs the next command only while `lo <= flag <= hi`.
  - Each map object record (people, chests, bosses) exists only while its flag is in the record's range.
  - Map pieces (doors, walls) test flags the same way.
- **No single story counter.** Each area has its own flags, which count up as its part of the story goes on.

## The flags along the story (OhNoMelon's 17 battery saves)
`..\som-dual\tools\re\story_steps.py` loads the 34 test states made from the saves and puts them in story order. Its
output is in `~/som-work/re/story_steps.txt`.
- **Matching states to notes:** the states were matched to the saves' own notes by gold. A save's slot order isn't its
  notes' order.
- **Slots 2 and 4 are missing** (see "Gaps").
- **Every flag only counts up along the story,** apart from four:
  - `0D`: 8 while the girl is held on the Sandship;
  - `90`: F while the Water Seed is stolen;
  - `90-97`: 2 while the seeds are broken, 1 again after the Mana Tree;
  - `34`: E, then 4, in the Empire.

| Flag | What it follows | Values seen, in story order |
|---|---|---|
| `10` | Potos, the sword and the elder | 9 after the boss, B after the elder (the opening's values, 0 to B, are in [The opening](#the-opening-before-the-first-save-link-04-dual-06)) |
| `11` | Water Palace and Luka, through the game | B Luka met, C, D after Elinee's castle, E Water Seed back, F the Mana Palace |
| `12`, `13` | Pandora, the ruins, the girl | 1, 5 the girl joins, 6, A Pandora saved / 5, 7 |
| `14`, `15` | Gaia's Navel: Watts, the show and the sprite | 7, F / 6, 7 |
| `17`, `53` | Elinee's castle | 2 inside, 7 Spikey Tiger beaten / B the castle's switches |
| `18`, `1C`, `1D`, `61` | Earth Palace and Gnome | 1, 8 / 2 / 2 / 2, 4 |
| `1A`, `1B` | Pandora Ruins' end, Kilroy and the Water Seed | 8 / 1, 5 |
| `1E` | Cannon travel out of the first region | 7, 8 |
| `20`, `21`, `22` | Upper Land: the Moogles, the seasons, Spring Beak | 2, 4 / 5 / 2 |
| `24` | Matango, the Great Viper, the Flammie Drum | 8, A |
| `25`, `26`, `27`, `55`, `56` | Ice Country, the tropics, Salamando, the Ice Palace | 3 / 2, 6 / 5 / 3 / 6 |
| `36`, `28` | Kakkara and the Sandship | 2 / 6 on board, E done |
| `2B`, `2C` | Fire Palace | A / 3 |
| `30`, `31`, `32`, `34`, `5A` | Empire: Southtown, the password, Northtown | 2, 3, 4 / 1 / 1, 2, 3 / E, 4 / 3 |
| `2D`, `3A` | Northtown ruins | 8 / 2, 3 |
| `35`, `38`, `39`, `5C` | Imperial palace, Palace of Darkness, the Midge Mallet | 8, 9 / 5 / 1 / 1 |
| `37` | Gold City's tower and Lumina | 7 |
| `3B` | Moon Palace and Luna | 2 |
| `3C`, `3F` | Tasnica, Joch's cave | 6 / 6 |
| `02`, `41`, `45` | The Mana Palace rises; the sunken continent | 2, 1 / 1, 2, 4 / 3 |
| `40`, `42`, `47` | Sunken continent: switches, the lost city, Kettle Kin | 4 / 6 / 3 |
| `44`, `48`, `49`, `E8-EE` | Grand Palace: Hexas, switches, the seven orbs | 9 / 3 / 3 / 1 each |
| `46`, `5D`, `4D` | Pure Land: the dragons and the Mana Tree | 1, 2 Snow Dragon, 6 Blue Dragon, 8 the Tree / 1 / 1 |
| `4E`, `4F` | Mana Fortress | 4 / E |
| `90-97` | The eight Mana Seeds | 1 sealed, 2 broken |
| `A8-AF` | The eight spirits found | 2 found |
| `0D`, `0E`, `04` | The girl and the sprite in the party | 1 / 1 / 3 |

## Where each step happens: from the event scripts
`..\som-dual\tools\re\eventflags.py` decodes all 2,048 events statically:
- **What it finds:** every event that changes a flag, and the map it runs on. It follows calls and jumps, and moves to the
  new map after a map change in the script.
- **Exact decoding:** 2,047 events decode to exactly the next event's start; the last is empty.
- **Reach:** 1,307 events are reached from a map's own lists. The rest are canned sounds, menus, boss deaths and tile code.

**The check:** for every step between two save points, `story_steps.py` lists the maps whose events move that step's
flags. In every step the maps include the place the next save's note names. Examples:
- **Witch's castle:** `17`, `53` on Elinee's castle's rooms.
- **Earth Palace:** `18`, `A8` on the Earth Temple's rooms.
- **Kilroy:** `1B` on the Scorpion Army's ship.
- **Fire Palace:** `2B`, `2C` on its rooms.
- **Gold City's tower:** `37` on the Golden Tower.
- **The Grand Palace's orbs:** `E8`-`EE`, one per room (420-426).

**Where it is loose:**
- An add-one (`29 f`) with no flag test before it can't say which value it makes, so it matches any step of that flag.
- Some steps list extra maps: the seed rooms, the Pure Land's seed reset, the Water Palace's events that serve every
  visit.
- Steps with no event found are boss deaths (the boss's record word starts them) or values set back.

## A first-cut step table for the hint
**How it would work:**
- Take the first step that isn't done and show its line.
- Each step is "done" when its flag reaches its value. Every boundary below sits between two save points where the flag
  changes.
- Keep to places and goals in our own words: no game text, no boss names before the player meets them.

**Numbers since Link 0.42 / Dual 0.71:** 82 is new, and 83 to 87 were 82 to 86 in Link 0.41 / Dual 0.67 (the hint audit,
[below](#the-hint-audit-link-041-dual-067)). Sections dated before that use the numbers of their time. A step can also have a place to go to first (`via`), or show only at times (`if`): both
are in `page/hints.js`, whose header says how to read them.

| # | Done when | Goes to | Line while not done |
|---|---|---|---|
| 1 | `10 >= 1` | Intro: Mana Sword room (128) | Pull the sword out of the rock in the river |
| 2 | `10 >= 5` | Potos (131) | Go home to Potos and see the elder outside his house |
| 3 | `10 >= 7` | Potos: Mantis Ant (260) | Beat the monster in the pit |
| 4 | `10 >= A` | Potos: elder's house (258) | Go into the elder's house |
| 5 | `10 >= B` | Potos (131) | Talk to the man at the south end of Potos. Tell him you are ready to leave |
| 6 | `11 >= B` | Water Palace: Mana Seed (139) | Go west through the forest to the Water Palace. Talk to Luka inside and agree to help |
| 7 | `13 >= 5`, or `11 C-F` or `14 1-F` | Pandora Castle: throne room (266) | Go south through the forest to Pandora, then up to the throne room of Pandora Castle |
| 8 | `04 >= 3`, or `14 1-F` | Haunted Forest: room 2 (29) | In the Haunted Forest, north of Gaia's Navel, strike the plants that block the stairs. Your sword can't cut them, so you will need an axe |
| 9 | `D7 >= 1`, or `14 2-F` | Gaia's Navel: rope room (289) | In the cave on the left at Gaia's Navel, strike the skull on the wall to open the way down. Take the Magic Rope from the chest: you will need it |
| 10 | `14 >= 2` | Dwarf Village: Watts' shop (294) | Further in, another skull on a wall opens the way to the Dwarf Village. Pay Watts 100 GP to repair your sword, and keep 100 GP for an axe |
| 11 | `15 >= 4` | Dwarf Village: stage (297) | In the elder's hall in the Dwarf Village, take the door on the left and pay 50 GP to see the show |
| 12 | `15 >= 5` | Dwarf Village: elder's house (296) | After the show, take the door on the right in the hall and talk to the elder. You get your 50 GP back |
| 13 | `0E >= 1` | Dwarf Village: Tropicallo (290) | Go back outside. Beat the monster in the village, then talk to the sprite child |
| 14 | `14 >= 7` | Dwarf Village: Watts' shop (294) | Go back to Watts and pay 100 GP for the axe |
| 15 | `11 >= C`, or `D9 3-F` | Gaia's Navel: entryway (284) | At Gaia's Navel, step into the cave on the left once. Until you do, the way into Undine's Cave stays shut |
| 16 | `5F >= 3` | Haunted Forest: room 3 (30) | Go back to the Haunted Forest. In the south of its third room, step on the red circle on the ground to open the way north |
| 17 | `17 >= 2` | Elinee's Castle: dungeon (308) | With the axe in hand, chop the plants on the stairs in the second room. Then go on to Elinee's Castle and talk to the soldier in its dungeon |
| 18 | `17 >= 6` | Elinee's Castle: Spikey Tiger (309), Elinee's Castle: Spikey Tiger (310) | On the floor above the dungeon, step on the blue floor switch. Then see Elinee in the library, follow her, and beat the monster |
| 19 | `D9 >= 2` | Elinee's Castle: library (306) | Go back to the castle's library and talk to Elinee. Then open the chests for the whip |
| 20 | `A9 >= 2`, or `11 0-C` and `D9 3-F` | Undine's Cave: inner room (278) | Go into Undine's Cave, behind the waterfall east of the Water Palace. Beat the monster there, then walk up to Undine in the room beyond |
| 21 | `18 >= 2`, or `11 0-C` and `D9 3-F` | Dwarf Village: lava cave (291) | In the cave in the middle of the Dwarf Village, cast Undine's Freeze on the orb to cool the lava |
| 22 | `18 >= 8`, or `11 0-C` and `D9 3-F` | Underground Palace: Mana Seed (276) | Go on through the cave to the Underground Palace. Beat the monster inside, meet Gnome, and touch the Mana Seed |
| 23 | `12 >= 9` | Pandora Ruins: Altar in 3B (167) | Talk to Phanna at the south end of Pandora, then again at the ruins beyond. Go through them to the altar, beat the monster, and talk to Jema |
| 24 | `12 >= A`, or `1B 2-F` | Pandora Castle: king's room (283) | Talk to the king in Pandora Castle for a reward |
| 25 | `1B >= 5` | Scorpion Ship: Kilroy (317) | Thieves took the Water Seed. With the Magic Rope from Gaia's Navel, go down the hole in the Dwarf Village and beat the monster on their ship |
| 26 | `1E >= 5` | Water Palace: Jabberwocky (143) | Take the Water Seed back to the Water Palace, then beat the monster in the rooms below it |
| 27 | `1E >= 7` | Water Palace: Mana Seed (139) | Touch the Mana Seed, then talk to Luka |
| 28 | `20 >= 1` | Cannon: near Potos (159) | Go to the cannon in the forest near Potos and pay 50 GP to fly to the Upper Land |
| 29 | `20 >= 2` | Upper Land: Winter landing (55) | In the winter forest, where you land, talk to the Moogles |
| 30 | `20 >= 3` | Moogle Village: Pebblers (58) | Go through the summer forest to the Moogle Village, beat every monster there, then leave by the south |
| 31 | `21 >= 1` | Moogle Village (59) | Talk to the Moogles in the Moogle Village |
| 32 | `21 >= 2` | Upper Land: Winter (49) | Walk through the seasons in order: spring, summer, fall, winter, then spring again |
| 33 | `21 >= 5` | Wind Palace: Mana Seed (273) | Go through the ruins northeast of the spring forest and beat the monster there. Then talk to the sprite's grandfather in the Wind Palace |
| 34 | `20 >= 4` | Upper Land: Wind orb forest (41) | Go back to the spring forest and on to the southwest. Cast Sylphid's Air Blast on the orb there to open the way to Matango |
| 35 | `24 >= 3` | Matango: throne room (337) | Go to Matango, northwest through the forest and the cave. Talk to the king in the castle there |
| 36 | `24 >= 4` | Dragon Cave: Gnome orb (307) | Leave by the exit on the right of the castle's entrance hall and go into the cave behind the castle. Cast Gnome's Earth Slide on the orb inside |
| 37 | `24 >= 5` | Dragon Cave: Great Viper (325) | Go deeper into the cave and beat the big snake |
| 38 | `24 >= 8` | Dragon Cave: Flammie's room (134) | Go on to the end of the cave and talk to the young dragon |
| 39 | `AA >= 2` | Ice Country: warm tropics (194) | From Todo Village, go through the house to the west, then southwest. Beat the monster guarding the warm spot, and look into the stove there |
| 40 | `26 >= 6` | Ice Palace: Frost Gigas (364) | Go to the Ice Palace, north of the warm spot. A switch in the room on the right opens the first door. In the throne room, say No and beat the monster |
| 41 | `28 >= 1` | Kakkara Desert: by the ship (98) | Go back through the cave to the Upper Land and take the cannon in the south to the Kakkara Desert. Head north until you meet a ship |
| 42 | `28 >= 4` | Sandship: storage (271) | Talk to Sergo twice, then to the guards by the stairs |
| 43 | `28 >= 6` | Sandship: kitchen (319) | Go to the ship's kitchen and talk to the sprite |
| 44 | `28 >= A` | Sandship: Morie's room (339) | Below the deck, talk to the guards outside the commander's room, then go in |
| 45 | `28 >= E` | Kakkara Desert: after fight (91) | Go to the north end of the deck and beat the enemy who comes aboard. Then tell the sailor in the desert that you are leaving |
| 46 | `AA >= 2` | Ice Country: warm tropics (194) | Take the cannon near Kakkara to the Ice Country. Go west and southwest to the warm spot, beat the monster guarding it, and look into the stove |
| 47 | `2C >= 1` | Fire Palace: lava basement (348) | Go to the Fire Palace, southwest of Kakkara. In its basement, cast Salamando's Exploder on the orb to blow out the fire |
| 48 | `2B >= 1` | Fire Palace: 2nd floor (345) | Go up to the second floor and cast Salamando's Fireball on the orb there |
| 49 | `2B >= 3` | Fire Palace: torch room (240) | Step on the floor switch between the fires on the first floor, then on the one in the torch room upstairs |
| 50 | `2C >= 3` | Fire Palace: Minotaur (347) | Cast Undine's Freeze on the orb in the torch room and walk between the two torches still burning. Take the stairs and beat the monster |
| 51 | `93 >= 1` (up to 2) | Fire Palace: Mana Seed (349) | Touch the Fire Palace's Mana Seed |
| 52 | `30 >= 2` | Southtown: Mara's house (124) | Take the cannon near Kakkara to the Empire. Go into Southtown and talk to Mara in her house |
| 53 | `32 >= 1` | Northtown: resistance HQ (122) | In the east of Southtown, tell the guard Mara's number, 634. Then go through the sewers to the Resistance in Northtown |
| 54 | `2D >= 4` | Northtown Ruins: Doom's Wall (407) | Search the ruins northeast of Northtown. Floor switches open the way down. Beat the monster at the bottom |
| 55 | `2D >= 8` | Northtown Ruins: Vampire (408) | Walk up to Dyluck at the altar. Then go through the door behind him and beat the monster there |
| 56 | `32 >= 3` | Northtown: resistance HQ (123) | Go back to the Resistance in Northtown |
| 57 | `34 >= 1` | Empire Castle: banquet hall (387) | Go to the castle north of Northtown and talk to the Emperor in the banquet hall |
| 58 | `34 >= 4` | Empire Castle: Metal Mantis (377) | Talk to the guards outside your cell to be let out. Then beat the monster they take you to |
| 59 | `35 >= 1` | Empire Castle: dungeon (380) | Go back to the cells and step on the switch to free the others |
| 60 | `35 >= 2` | Empire Castle: assembly (386) | Go in by the castle's front gate, up to the second floor, and out onto the terrace over the gate. Step on the switch in the assembly hall there |
| 61 | `35 >= 3` | Empire Castle: top floor (390) | Go up to the top floor. The stairs ahead turn you back, so take the doorway on the right. Then strike the switch on the wall |
| 62 | `35 >= 8` | Empire Castle: throne room (391), Empire Castle: Geshtar (100) | Go on to the throne room, beat Geshtar, and talk to Truffle |
| 63 | `24 >= A` (up to E), or `95 1-F` or `38 1-F` | Matango: castle courtyard (224) | Fly Truffle home to Matango, southwest of the castle, and talk to him there. The Flammie Drum calls Flammie when you are outdoors |
| 64 | `95 >= 1` | Palace of Darkness: Mana Seed (375) | Fly to the Lofty Mountains, south of Mandala. In the palace, the way to the floor switches goes over the roof. Beat the monster and touch the seed |
| 65 | `30 >= 3` | Gold City (113) | Fly to Gold City. The tower's gate is locked, so talk to the man just east of it |
| 66 | `37 >= 1` | Southtown: Mara's house (124) | Talk to Mara in Southtown. She has the key to the tower |
| 67 | `94 >= 1` | Golden Tower: Mana Seed (120) | Go into the Golden Tower in Gold City, beat the monsters on the way up, and touch the Mana Seed at the top |
| 68 | `3B >= 2` | Moon Palace: void room (35) | Fly to the east end of the Kakkara Desert and take Karon's ferry to the Moon Palace. Cast Lumina's Lucent Beam on the orb inside |
| 69 | `96 >= 1` | Moon Palace: Mana Seed (351) | Go on through the Moon Palace and touch the Mana Seed |
| 70 | `3C >= 4` | Tasnica: throne room (51) | Fly to Tasnica, west of the Lofty Mountains, and see the king in the castle's throne room. Be ready for a fight |
| 71 | `3C >= 6` | Tasnica: throne room (51) | Talk to the king again, then to Jema |
| 72 | `3F >= 4` | Lofty Mountains: Joch's cave (18) | Go to Joch's cave in the Lofty Mountains. Talk to Jehk, then to Joch, and agree to take the test |
| 73 | `3F >= 6` | Test of Courage: shadow (72) | Go through the Test of Courage to its end and beat the shadows there. Magic does not hurt them, so use your weapons |
| 74 | `41 >= 1` | Tree Palace: Mana Seed (431) | Fly to the coral reef southeast of Potos and go into the Tree Palace. Beat the monster, then touch the Mana Seed |
| 75 | `40 >= 4` | Lost Continent: Hydra (434) | In the tunnels in the southwest of the Lost Continent, slide down beside two waterfalls and strike the switch in each wall. Beat the monster beyond |
| 76 | `42 >= 3` | Lost Continent: lost city (42) | In the lost city below, step on three floor switches: west, northeast, then east. Hold A to run where the floor moves against you |
| 77 | `42 >= 4` | Lost Continent: lost city (43) | Strike the four lamps on the wall in this order: red, blue, yellow, green |
| 78 | `42 >= 6` | Lost Continent: lost city (43) | Step on the last two floor switches: first the one in the north of the city, then the one in the southeast |
| 79 | `47 >= 3` | Lost Continent: Kettle Kin (46) | Go into the last room, in the south of the city, and beat the monster there |
| 80 | `48 >= 2`, or `E8 1-F` and `E9 1-F` and `EA 1-F` and `EB 1-F` and `EC 1-F` and `ED 1-F` | Grand Palace (425) | In the Grand Palace, cast magic on the orb in each side room. Floor by floor, left and right: Gnome, Undine, Sylphid, Salamando, Lumina, Shade |
| 81 | `44 >= 1` | Grand Palace (417) | On the third floor, take the stairs right of the gate and come down left of it. Strike the round switch there. Upstairs, step on four floor switches |
| 82 | `EE >= 1`, or `44 2-F` | Grand Palace (426) | On the fourth floor, cross by the whip posts on the left and take the door there. Cast Luna's magic on the orb inside |
| 83 | `44 >= 3` | Tree Palace: entryway (430), Tree Palace: Mana Seed (431) | Take the lower right door on the fourth floor to the Tree Palace. Step on the floor switch to ride down, beat the monster, and go on to the seed |
| 84 | `44 >= 9` | Grand Palace: Geshtar (237) | Go through the door behind the Mana Seed. Beat the enemies there, one after the other |
| 85 | `46 >= 8` | Pure Land (235) | Fly to the Pure Land, north of Kakkara, and go through it to the Mana Tree. Six monsters block the way |
| 86 | `4E >= 8` | Mana Fortress: to Thanatos (245), Mana Fortress: Thanatos (246) | Hold A on Flammie to fly high, and stay beside the Mana Fortress until he lands on it. Step on its floor switches and beat its monsters |
| 87 | `4E >= 9` | Mana Fortress: Mana Beast (253) | Go on to the last battle. Have the girl and the sprite cast Mana Magic on the boy's sword |

**From the numbers of Link 0.15 to 0.40 (Dual 0.19 to 0.66) to these:** 1 to 7 the same; 8 → 16; 9 → 10; 10 → 11; 11 → 12; 12 → 13; 13 → 14; 14 → 18; 15 → 19; 16 → 20; 17 → 22; 18 → 23; 19 → 24; 20 → 25; 21 → 26; 22 → 27; 23 → 28; 24 → 33; 25 → 37; 26 → 38; 27 → 39, 46; 28 → 40; 29 → 45; 30 → 50; 31 → 55; 32 → 62; 33 → 64; 34 → 67; 35 → 67; 36 → 68; 37 → 69; 38 → 71; 39 → 72; 40 → 73; 41 → 78; 42 → 83; 43 → 84; 44 → 85. The other 42 are new.

**Where the values come from** (in the numbers of Link 0.15 to 0.40; the audit's are in its section):
- **Steps 1-5** (Link 0.4, Dual 0.6) are the opening, before the folder's first save. Until then step 1 was `10 >= B`
  ("Speak to the elder in Potos"), shown from a new game on and still after the elder's talk. See
  [The opening](#the-opening-before-the-first-save-link-04-dual-06).
- **Steps 10-14, 17-18, 20, 23-24, 34, 36, 38-39 in 0.5's numbers** (Link 0.5, Dual 0.7) split or added after the check in
  [Steps 6-43](#steps-6-43-checked-link-05-dual-07).
- **Steps 7, 9-13, 21-22, 33 and the clearer lines** (Link 0.15, Dual 0.19): the hint playtest,
  [below](#the-hint-playtest-link-015-dual-019).
- **Step 44:** `4E` is the Fortress's counter. It is 4 after its first bosses (four of OhNoMelon's points, and Jackie's
  "To Final Battles") and 9 in Jackie's ending state. som-decomp documents 8 as set by the Dark Lich's post-fight event.
- **Step 33** was added for Jackie's Mandala save ("the Palace of Darkness quest"): `35` and `24` are done there, Shade
  (`AD`) isn't. Until 0.15 a step before it, "Back to Matango, for Flammie" (`24 >= A`), never showed: the palace's last
  event (532) sets `35` to 8 and `24` to F at once, past A. 33's line now names Matango.

**Checked against both sets of saves** (`..\som-dual\tools\re\story_steps.py` prints the line for every point):
- **OhNoMelon's 34 points:**
  - At each point the line agrees with that save's own note, and the step never goes back. For example, "Potos: boss
    beaten, elder not seen" gets step 4, "Haunted Forest: go to the dwarf village for an axe" gets step 9, and "Joch went
    to Tasnica" gets step 38 (0.15's numbers, from `story_steps.py` run again on Dec 3).
  - Points 10 and 11 share step 20: no flag changes between "Pandora saved" and "the Water Seed stolen".
- **Jackie's 21 states**, a second player's: each agrees with its title on the saves page, and the step never goes back.
  For example, "Potos Village" gets step 2 (flag `10` is below 5 there), "Dwarf Village (the Underground Palace quest)"
  gets step 17, "Lofty Mountains (prove your courage)" gets step 39, and "To Final Battles" gets step 44. The ending state
  has no line.
- **Never shown at a save:** the opening's 1, 3 and 5, and the steps between saves (10-13, 15, 19, 21, 22, 26, 35, 37,
  40); 16 finishes at the same boundary as the step before it.

## The opening, before the first save (Link 0.4, Dual 0.6)
Link 0.3's first step was wrong in two ways: several things come before the talk with the elder, and that talk doesn't
take the story past the step. The folder's first save is after the pit's monster (`10` = 9), so the step table
began at "Speak to the elder" (`10 >= B`): shown from a new game on, and still shown after the elder's talk, which sets A.
B comes from someone else.

Flag `10` through the opening, from the events (`eventflags.py`; the short forms from a scratch tracer of its decode):

| `10` | What moves it | Where | How it was checked |
|---|---|---|---|
| 0 -> 1 | Pulling the sword: record 0's event (103, `inc 10`) | The river room (128), tile 31,59 | Decode; the page's arrow there (state below) |
| 1 -> 2 | A trigger cell (event 104, `if 10 in 1..1`) | The river room (128) | Decode |
| 2 -> 3 | The map's entry event (105, `if 10 in 3..F: end`, `set 10=3`) | The way to Potos (129) | Decode |
| 3 -> 5 -> 6 | Walking into the elder outside his house: record 2 (event 10C, `set 10=5`, the scene, `inc 10`, then the pit) | Potos (131), tile 36,19 | Played: 5, then 6 and the pit |
| 6 -> 7 -> 9 | The monster's death (record 0, event 112: `set 10=7`, back to Potos, `set 10=9`) | The pit (260), then Potos | Decode |
| 9 -> A | The elder's house's entry event (113: `if 10 in A..F: end`, then 4E6, `inc 10`) | The elder's house (258) | Played: A on walking in |
| A -> B | Talking to the old man: record 9 (event 10B, `if 10 in A..A` to 11A, a yes or no; yes goes through 11C to 11B, `set 10=B`) | Potos (131), tile 33,37, on the path to the south exit | Played: B |

- **Touch and talk.** An object record's event word's high nibble says how it starts: 2 = by walking into it (the elder
  outside, record 2), 4 = by talking (B). `RAM-MAP.md` has it with the records.
- **The old man's question** is a yes or no (settled on Dec 26 by its bytes: two choices and three gotos, the first for a
  question closed without an answer). Yes goes to 11C and 11B and sets B; no, or closing it, only talks, and he asks again
  the next time. So the step's line says to tell him you are ready to leave.
- **The arrow on the step's own map** used to point at anyone present whose event ever writes the flag. In Potos at
  `10` = 3 that is the elder *and* the old man (he is there from the start), and whichever was nearer the leader won: from
  the west entrance they are about as far, from the south it is the old man. `hint.js raises()` now runs the event's IFs against the flags as they are (a false IF skips the next
  command, its own writes counted as it goes, calls followed, every goto of a question followed), and the arrow points
  only at the people and cells whose event would raise the flag now. If none would, it falls back to the old rule.
- **The states:** `..\som-dual\tests\make_opening_states.py` makes six from the first save, with `10` (and `0B`, which the
  elder's scene and the monster set) put back and `warp.py` into the map: the river room at 0, the way to Potos and Potos
  at 3, the pit at 6, Potos at 9 and at A (`~/som-work/states/opening`). `hint_live.py` runs them after the 34 points and
  checks the arrow's people exactly: the sword's rock at 0, the elder at 3 (not the old man, though the party arrives
  right below him), the monster at 6, the old man at A.

**Done since:** the check is a test (`..\som-dual\tests\hint_live.py`, `hint_table.js`), and the steps are finer, one for each thing
the player does ("The hint audit", above). What the test's bot couldn't do alone still wants a person's play.

## Steps 6-43, checked (Link 0.5, Dual 0.7)
After the opening's fix, the same questions for every step that comes later:
does the step's flag reach its value on the map the step points at, and does the line skip something the player has to do
in between?

**How:**
- **The decode:** for each step, every event that can write its flag to the done value (`eventflags.py`), and the maps
  whose entry event, trigger cells or people start that event.
- **A chain, step after step** (a scratch tool): on each map, the events that would raise the flag from the values it has
  now. Their IFs are followed and the whole script runs with all its flag writes; the lowest new value wins. Where the flag
  stops short of the step's value on another map first, or reaches it somewhere the step doesn't point, the step was split
  or its target moved.
- **Play, on the desktop driver,** for the handoffs that were split or moved. From the nearest save, the flags were put
  back. Then the party was set down beside the person, through a door record of our own: a door sets the game's camera,
  where moving the party by hand left the person off the screen and out of reach. Then the person was talked to or walked
  into.

**What changed** (old numbers are Link 0.4's):

| Link 0.4 | Now | Why |
|---|---|---|
| 10 `0E >= 1`, "see Watts about an axe" (Watts' shop, 294) | 10 `14 >= 2` Watts; 11 `0E >= 1` the village and the caves past it (290); 12 `14 >= 7` back to Watts for the axe | `0E` is set only in a cave room past the village (290, events 041/042, a record there while `14` is 4-5, which also sets `14` = 6), never at Watts'. Talking to Watts takes `14` from 0 to 2; the axe (event 1B6) sets 7 |
| 11 `17 >= 7`, Elinee's castle (309) | 13 `17 >= 6` the castle (309); 14 `17 >= 7` the library (306) | The castle's boss sets 6 (event 1E2, map 310, no door in the graph). 7 comes from talking to someone in the library (306, record 3, tile 8,23, events 1E3 then 1ED) |
| 14 `12 >= A`, the ruins (160) | 17 `12 >= 9` the ruins (167); 18 `12 >= A` the king (283) | 8 in the ruins' courtyard (160, event 167). 9 at the ruins' far end (167, record 3 while `1A` = 7, event 173, which also sets `13` = 7). A only by talking to the king in his chambers (283, record 0 while `13` is 6-7, events 1A0 then 1A5) |
| 16 `1E >= 8`, the cannon | 20 `1E >= 7` back to the Water Palace (143); 21 `1E >= 8` the cannon | After the Water Seed is back, a record in room 143 (while `50` = 1, event 20C) sets `1E` = 5 and takes the party to the seed room (139), whose event 13E sets 7. The cannon's events want 7 |
| 18 `24 >= 8`, Matango and the cave (325) | 23 `24 >= 6` Matango and the cave (325); 24 `24 >= 8` deeper in (134) | 6 at the cave's boss. 7 in a room further in (134, records 0 and 1, events 284 then 4E4), and 8 as that scene ends in Matango's throne room (337) |
| 20 `26 >= 6`, the Ice Palace (363) | 26, to 363 and 364 | 6 is set in the boss room (364, event 66D), which has no door in the graph: 363 stays for the route |
| — | 34 `AC >= 2` the tower's Mana Seed room (120) | Lumina's flag, set in that room after 33's flag: no save sits between them, so it had no step |
| 28 `3B >= 2`, the Moon Palace (351) | 35 `3B >= 2` the Moon Palace (35); 36 `AE >= 2` its Mana Seed room (351) | `3B` is 1 from the dock's ferry (32, events 2C1 then 2C3) and 2 in the room before the palace (35, record 0, events 2C4 then 2C5 if `9C` = 1), which takes the party in (350). Luna's flag `AE` is set in the seed room (351) |
| 30 `3F >= 6`, "Find Joch" (18) | 38 `3F >= 1` find Joch (18); 39 `3F >= 6` his test (72) | Talking to Joch (event 3DD) sets 1; the test room's cells (72, events 3DF then 4E5) set 6 |
| 33 `46 >= 8`, the Pure Land (236) | 42, to 235 | Event 5F8 sets 7 then 8 from the cells of 235, not 236 |

**Kept as they were:** 6-9, 15, 16, 19, 22, 25, 27-33, 37, 40, 41, 43 (new numbers), each finishing on its own map. The
chain still marks a few:
- some first move their flag on another map, on the way: Pandora's `13` rises through the town before the throne room;
- for others the chain finds no event that would raise the flag: the event waits on another flag the chain doesn't follow,
  such as `9C` for 35.

None of those needed a change.

**Played on the driver:**

| Step | What was done | Seen |
|---|---|---|
| 14 | The library's person, at `17` = 6 | `17` 6 -> 7 |
| 24 | The room past the cave's boss, at `24` = 6 | 7, then 8 in Matango's throne room |
| 17 | The ruins' far end, walked into from above, at `12` = 8 | 9, and the scene takes the party to the courtyard (160) |
| 18 | The king, at `12` = 9 | A. He stood at about tile 76,37, seven tiles east of his record's tile (69,37), so the arrow points a little west of him |

**Not reached on the driver:**
- **20:** nobody in room 143 answered. The nearest save is before the Water Seed is back (`1B` = 1, `50` = 0), and putting
  those two back wasn't enough.
- **26:** the Ice Palace's boss is a fight.
- **39:** standing on Joch's test cells started nothing. It may need the right way in, or a fight.
- **Decode only:** 10-13, 34-36, 38 and 42.

**The checks:**
- `story_steps.py`: at every one of the 55 points the line agrees with the save's note and the step never goes back.
- `hintroute.py`: 17 points without a route, as before (26's 364 alone had cost two).
- `hint_live.py`: the 34 points, the six opening states, and two more states between saves from
  `make_opening_states.py`: the library at `17` = 6
  (from `4_Elinees_castle_s3`) and the room past Matango's cave at `24` = 6 (from `7_The_Upper_Land_s1`). The arrow's
  people are checked exactly there: the library's person (8,23), and the room's two records (both at 30,34).

**Not done:**
- The arrow aims at a record's tile, not at where its person stands now (the king).
- 20, 26 and 39 in play.
- The lines are still drafts.

## The hint playtest (Link 0.15, Dual 0.19)
Can the story be played by the hint alone? A bot that does only what the hint says (`..\som-dual\tests\hintplay.py`),
from NEW GAME and from saves, showed where a step was missing or unclear; what it found was built. The full account, with
each step's evidence, is
`..\Secret of Mana - hint playtest 2026-12-03.md`.

**What changed** (old numbers are 0.14's):

| 0.14 | Now | Why |
|---|---|---|
| 7 `12 >= 1` Head for Pandora; 8 `13 >= 5` Pandora: the girl can join you | 7 `13 >= 5` Pandora's throne room | 7 never showed: Luka's talk (event 204) raises `11` to B and `12` to 1 together. 8 ends at a spot by the throne (record 0 at 11,14, event 180), not with the girl |
| 10 `14 >= 2` Watts | 9, the same, "Bring at least 100 GP" | His event checks 100 GP; without it his talk does nothing |
| 11 `0E >= 1` the village and the caves | 10 `15 >= 4` the stage show (297); 11 `15 >= 5` the chief (296); 12 `0E >= 1` back out, to the cave (290, 287) | Played: going out into the village (or the inn) after the chief starts event 1B8 (`14` = 3), which takes the party to the cave. Straight to the cave does nothing while `14` is 2 |
| 20 `1E >= 7` back to the Water Palace (143) | 21 `1E >= 5` its lower rooms (143); 22 `1E >= 7` touch the Mana Seed, then Luka (139) | Luka's event 13D wants `90` at 0-1. The way to Jabberwocky (event 084) sets it to 2; the seed's event 588 sets 1 while `45` is 0. Played: Luka alone twice did nothing; the seed, then Luka, raised `1E` to 7 |
| 31 `24 >= A` back to Matango | dropped; 33's line names Matango | Never showed: the palace's event 532 sets `24` to F. Nothing later tells F from A, so a step held on "is F" could stick for good if Matango is skipped |
| 6, 9, 21, 26, 28, 35, 37, 38 | 6, 8, 23, 28, 30, 36, 38, 39: more words | 6: Luka's question loops on its first answer. The others said only a place |

**Kept, with notes for play:**
- **41 (lost city, `42`; 0.14's 40):** the flag rises by floor spots in a fixed order (cells on 0x02A at 0, 1, 2 and 4, on 0x02B at
  5; events 560-564, each tests one value, then 56B). At 3, four other events (565-568, counted in `43`, a wrong one back
  to 0) take over, and nothing the decode reads starts them. So `hint.js setters` falls back to the five spots, which do
  nothing then. A new line ("the sunken continent: on to its lost city") was withdrawn: OhNoMelon's note at this point,
  the save set's chapter name and Jackie's title use "Mana Palace" / "Tree Palace" for this stretch.
- **42 (Grand Palace, `44`; 0.14's 41):** at 0 the route (fewest doors) goes into the Tree Palace, whose floor door on to the Hexus
  room (0x1A2) isn't on the map yet (played on foot from the surface). In by the palace's own entrance (0x19C), the bot's
  doors-on-the-map walk reached four rooms and no more. Warped into the Hexus room, a scene sets `44` from 0 to 5; warped
  into 0x1A3, its floor spot sets 1 and leads to a boss. A split aiming at 0x1A3 was withdrawn: its route is the same.
  A route that leaves out a door whose cell isn't on the current map would help here and in the Northtown ruins.
- **Rooms the route doesn't pass:** in the Ice Palace (28), the ruins (31) and the Grand Palace (42) the flag is also
  raised in rooms the shortest route skips. Whether the story keeps those shortcuts shut needs play.

**The checks:** `story_steps.py` (every point agrees with its save's note, never back), `hint_live.py`, `textfit.py` (the
hint at all 44 steps).

## The hint audit (Link 0.41, Dual 0.67)
Dec 26: every step's place in the story, its wording and its map gone over again. Every line old beside new, what was wrong
and how it was checked: `..\Secret of Mana - hint audit 2026-12-26.md`. What the events say of the flags the steps hang on
(steps by the numbers above; places and springs, falls, posts and switches in the walls: `RAM-MAP.md`):

- **`04` (8, the axe):** 3 once the party knows it needs one. Striking the plants at the top of the stairs in the forest's
  second room (29, at 14-15,18: event 1EC, then 1FD) does it, with the girl along (`0D` = 1) and `14` under 7. The forest's
  first room always brings her in first. At Gaia's Navel the left cave's entry (284, event 1BA) has her turn the party
  back while `04` is under 2, unless the boy goes alone.
- **`60` (9, 10):** the ropes in Gaia's Navel. The skull on 285 (14,4) makes it 1, for the rope there; the one on 286 (45,28)
  makes it 7 while it is under 4, for the rope on 287. `61` says which map this is (285 1, 286 2, 291 4), set at its entry.
- **`D7` (9, 25):** the Magic Rope, from the chest in 289 (15,15; event 687). The hole in the Dwarf Village (287, cell BF,
  event 368, while `1B` is 1 to 5) needs it, so 25 goes by 289 while `D7` is 0.
- **`11` (6, 15, 20):** Luka's talk takes it 9, A, B; her two questions go round on their first answers. **B to C only at the left
  cave's entry (284, event 1BA)**, which who takes the short way to Watts never sees. C to D by event 1F6, on leaving Elinee's
  castle with `D9` = 2 (which makes `D9` 3). Undine's Cave (109's C0 and C1, event 231) stays shut while `11` is 0 to C.
- **`5F` (16), `5E` (17):** one step on the red circle in the third room (30, C5 at 16,32) makes `5F` 3 and opens the upper part's
  way north; `5E` is the plants of the second room, chopped with the axe in hand.
- **`A8`, `18` (22, 23):** the Fire Gigas's fall makes `A8` 1; Gnome (276, event 22E) 2, and `18` 7; the seed makes `18` 8. Phanna's
  talk (event 146) goes no further while `A8` is 0.
- **`90` (27):** F while the Water Seed is stolen, 2 once it is back, 1 once it is touched (139, event 12E, then 588). Luka (event 13D) wants
  0 or 1 before she makes `1E` 7. Going into the Tree Palace sets `90` to `96` to 2 again.
- **`20` (28):** 1 as the party comes down in the Upper Land (event 619, then 259). `1E` 8, the old step's flag, is set at the first word with
  the cannon's man.
- **`54`, `21` (32):** the seasons, 52 spring, 53 summer, 54 fall, 49 winter: spring to summer `54` 0 to 1, summer to fall 1 to 2, fall to winter 2
  to 3, winter to spring `21` 1 to 2, written only as control comes back. From fall back to summer `54` goes to 0. The way from
  52 to the ruins opens at `21` = 2.
- **`24` (34 to 38, 63):** the orb in 307 makes it 4. The Empire's end (event 532) makes it F, and Truffle stands in Matango's courtyard
  (224, at 16,33, event 278) only while it is F; the talk makes it A. 63 is done, too, once the Palace of Darkness
  is begun (`38` or `95`), so who flies there first isn't held up by it.
- **`28`, `AA`, `26`, `FE` (39 to 46):** the desert and the Ice Country can be done in either order. 39 and 40 show while the party is in the Ice
  Country (`FE` = D) or has begun there (`AA`, `26` or `27` 1 or more); 46 is 39 again for who comes from the desert, and once it is
  done 40 shows by itself. The cannon in the Ice Country doesn't offer Kakkara while `28` is 0.
- **`55` (40), the hall of the Ice Palace (352), three switches:** the plate on the carpet (C6, 19,24, event 660) takes it from 0 to 1 and opens
  the door ahead; the only two squares before that door (C4 and C5, 19-20,23, event 661) take it back to 0 and shut it.
  **C3 in the right wing (25,16, event 663) makes it 2, and the door stays open.** C2 in the left wing (event 662) only
  calls a monster. Nowhere else in the game do squares shut the way on. `56` counts the rooms after it: 355, 357, 360, 361.
- **`2C`, `2B` (47 to 50), the Fire Palace:** the orb in 348 (18,14, event 2C8) makes `2C` 1. From the front door only 326's C2 and C3 lead on, to
  328 and 348; 327 is a dead end from there. Then `2B`: 1 by the orb in 345 (3,12), 2 by the floor switch in 327 (12,15), 3 by the one in 240
  (16,23), 4 by the orb that comes up there (16,18). The Minotaur's fall in 347 makes `2C` 3.
- **`93` (51):** F when 348 is first seen while `2C` is 0, E in 349 while `26` is under 6, 1 once the seed is touched. The cannon near
  Kakkara offers the Empire only while it is 1 or 2.
- **`94`, `95`, `96` (64 to 72):** the seeds of the Golden Tower, the Palace of Darkness and the Moon Palace, 1 once touched. Karon's ferry wants `94`;
  Jehk lets the party on only after all three and `3C` = 6. The rest can be done in any order (24 orders played through on the flags).
- **The crystal orbs (21, 34, 36, 47, 48, 50, 68, 80):** object 55 has the number of the spell last cast at it at +`$181`; its event calls one of 350 to 357, which
  put one to three spell numbers in `98` to `9F`, and compares. **One spell each:** 291 Freeze, 41 Air Blast, 307 Earth Slide, 348
  Exploder, 345 Fireball, 240 Freeze, 35 Lucent Beam. The Grand Palace's (420 to 425, `E8` to `ED`) take any spell of their spirit.
  426's (`EE`, 82) takes any of Luna's: until it has, the whip finds nothing to catch at the fourth floor's right crossing, the way to the Tree Palace.
- **`40`, `42`, `43` (75 to 78), under the Lost Continent:** `40` is 1 and 2 by the two switches in the tunnels' walls (433: 44,38, then 21,43), 4 by
  the monster in 434. `42` goes by floor spots in a fixed order: three on 42, one more there and one on 43. **Between them, at 3, it is
  the four lamps on 43,** which are struck: the events 565 to 568 that the playtest
  couldn't place. Red (40,46), blue (34,46), yellow (37,46), green (31,46); a wrong one takes `43` back to 0.
- **`$E3`, `02`, `47` (74, 79, 85):** which land is up is `$7E:00E3`, not a flag: 0, 80 from the Tree Palace's seed on (the Lost Continent), 40
  from the Grand Palace's end on (the Pure Land and the Mana Fortress; the Lost Continent is gone). The game's code writes
  `02` from it, 2 at 80 and 1 at 40; no event does. `47` = 3 opens the Lost Continent's C6 and C7 to the Grand Palace (412).
- **`48`, `49`, `44` (81, 83, 84):** the third floor (415). The gate opens by the round switch on its left (21,24), struck from a ledge
  that is reached by the stairs on the right and the small room behind (416); then four floor switches on 417. `44`: 1 once
  all four are down, 3 in the Tree Palace (430, then 431), 9 behind the seed (237). On 431 the way on (13-15,8) is open only
  while it is 2 to 8, so the hint must not lead there at 1.
- **Scenes that begin by themselves as the party walks in,** so there is nobody for the arrow to point at: 296 (12), 387 (57), 431 at `44` = 2 (83).

## Played by the hint alone (Link 0.42, Dual 0.71)
Dec 27 and 28: the story from step 35 on, played by the lines and the arrow alone, on a device and on the PC
(`..\Secret of Mana - hint audit 2026-12-26.md`, "Played by the hints alone"). What it changed:

- **82 is new** (`EE`, the seventh orb of the Grand Palace, Luna's): done, too, once `44` is 2 or more.
- **Lines:** 35, 40, 61, 64, 73, 75, 76 and 83 say what was missing. An orb's words name its spirit, or the spell where only one works.
- **The way** knows strong currents (waterfalls, the quicksand of the desert's south), walks over the edge of a map (the Palace of Darkness's
  rope), the lift in the Tree Palace's hall, and whip posts only where they have something to catch; a fight on the spot comes before the way
  out, and the Grand Palace's orbs in the order the line names them. Where no way is sure, the hint says so.

## In the page (Link 0.2, Dual 0.4)
As in Xenogears Link: a tap on the place's name at the top opens the hint, and MAP can show an arrow from the leader toward
the next place.
- **`page/hints.js`:** the steps (30 then; 34 since Link 0.4, 43 since 0.5, 44 since 0.15, 86 since 0.41, 87 since 0.42), each with `at` (where, for the first page),
  `line` (what to do), and `to`: the map where the step's flag changes, picked from `eventflags.py`'s list for that flag
  and value (Watts' shop for step 10, Kilroy's room on the Scorpion Army's ship for step 25, and so on).
- **`page/hint.js`:** the door graph, built from the player's ROM:
  - **Exits:** each map's trigger list (doors, and events that change the map) and the people whose talk changes the map.
    340 maps have exits, 804 in all.
  - **The route:** until Link 0.40, BFS by the fewest doors. **Since 0.41 (`way`)** the cheapest way through the parts of the maps, not the
    maps: what the party can walk to from where it stands (`flood`, on the map in memory) or came in (`page/ways.js`, made from the
    ROM by `..\som-dual\tools\re\ways\mkways.py`), with the doors the flags have open now, switches to step on or strike, whip
    posts, ropes, waterfalls, springs, the way back out of small rooms, the cannons and Flammie's landings.
  - **On the step's own map:** the person (a record present now) or trigger cell whose event would raise the flag now
    (`raises`, since Link 0.4; before, any whose event ever wrote it).
- **The header:** the place's name is gold while there's a step, and a tap opens the STORY HINT:
  - **First page:** where, and "You are here", "You are in this area" (the maps' names agree) or "Not where you are now".
  - **SHOW THE HINT:** the line, and how many doors away ("Not on foot from here" without a route).
  - **SHOW ON MAP** (Dual) closes the pop-up and opens MAP.
  - **Both toggle (Link 0.12, Dual 0.16):** HIDE THE HINT goes back to the first page; SHOW ON MAP turns the way on
    MAP on, and while it's on the button is HIDE FROM MAP. Hiding the hint takes the way off MAP too.
- **MAP (Dual; the Link since 0.7):** while SHOW ON MAP is on (until Link 0.12 / Dual 0.16: once the step's hint had
  been read, with no way off), a green arrow off the leader points at the nearest cell of the door on
  the route, or at the step's spot on its own map, and that spot is outlined in green. Hidden until read, against spoilers.
- **The checks:**
  - `..\som-dual\tools\re\hintroute.py`: the same graph in Python, with the route from each save point.
  - `..\som-dual\tests\hint_live.py`: at OhNoMelon's 34 points against the real core, the page's step and route agree with
    Python's, both pages of the pop-up open, and there's an arrow wherever there's a route. Since Link 0.4 also the six
    opening states, with the arrow's people checked exactly; since 0.5 two states between saves (steps 14 and 24).
- **Routes found:** until 0.40, 37 of the 55 save points had a route; the others needed Flammie, the cannon or a scene.
  **Since 0.41** every save point with a step left has an open way.
- **Preliminary until 0.40:** the graph ignored the flags that open doors, had no Flammie and no cannon, and the lines were
  drafts. All three were done in the audit above. What is still open is a person playing by it.

## The saves page (`..\Secret of Mana - Game Saves.html`)
A saved copy of a fan site's page about the two sets of saves in the folder:
- **OhNoMelon's 17 battery saves:** the page lists the same one-line notes as the `.txt` files in the zips, one per slot.
  Those notes put the 34 points above in order.
- **Jackie's 21 saves:** ZSNES states (`.zst`) and battery saves, each titled by place and quest, from "Potos Village"
  to "Ending".
  - The states load without an emulator: WRAM is 128 KB at file offset `0xC13` (ZSNES v143, as som-decomp's tools read
    it). `story_steps.py` reads the flags from there.
  - The "God Mode" copies are the same points with stats maxed, and are left out.
- **Not a guide:** the page links to the site's walkthrough, which isn't in the folder. Its notes and titles are someone
  else's words, used here only to put the saves in order: the hint's lines stay our own.

## Gaps
- **Only slots 1 and 3** of each of OhNoMelon's battery saves are test states:
  - `tests/make_states.py`'s cursor moves miss on slots 2 and 4.
  - Since 0.3 (overclock in the field only) the title takes its real time. A copy of the script's steps with a 3000-frame
    boot reached only one slot.
  - Not re-run, so the states on disk are 0.2's and still good.
  - Jackie's states cover much of the same ground.
- **Side quests** (orbs, weapons, Watts) aren't in the table. GEAR already shows orbs found and forged.
- **What the Link must read:** once a second `$CE00` (512 bytes): the flags at `$CF00`, and since 0.41 the page before them, for the
  map a small room's way out goes back to (`$CE08`). 0.2 to 0.40 read `$CF00` alone (256).
