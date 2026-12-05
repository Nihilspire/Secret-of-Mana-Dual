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

**Numbers since Link 0.15 / Dual 0.19** (the hint playtest, [below](#the-hint-playtest-link-015-dual-019)). Sections dated before that use the numbers of their time.

| # | Done when | Line while not done |
|---|---|---|
| 1 | `10 >= 1` | Pull the sword out of the rock in the river |
| 2 | `10 >= 5` | Go home to Potos. The elder is outside his house |
| 3 | `10 >= 7` | Beat the monster in the pit |
| 4 | `10 >= A` | Go into the elder's house |
| 5 | `10 >= B` | Talk to the old man on the path south, out of the village |
| 6 | `11 >= B` | Find the Water Palace, past the forest east of Potos. Talk to the woman inside, and agree to help |
| 7 | `13 >= 5` | Head for Pandora, and go up to the castle's throne room |
| 8 | `5F >= 3` | Search the Haunted Forest, past the woods outside the Water Palace |
| 9 | `14 >= 2` | The dwarves' village under Gaia's Navel: see Watts about an axe. Bring at least 100 GP |
| 10 | `15 >= 4` | In the dwarves' village: go and see the show on the stage |
| 11 | `15 >= 5` | Now see the chief, in his house in the village |
| 12 | `0E >= 1` | Back out into the village, and on to the cave past it |
| 13 | `14 >= 7` | Back to Watts for the axe |
| 14 | `17 >= 6` | Elinee's castle, past the Haunted Forest |
| 15 | `17 >= 7` | Back to the castle's library |
| 16 | `A9 >= 2` | Back to the Water Palace, then Undine's cave |
| 17 | `18 >= 8` | Through Gaia's Navel to the Earth Palace |
| 18 | `12 >= 9` | The ruins south of Pandora |
| 19 | `12 >= A` | Back to the king in Pandora's castle |
| 20 | `1B >= 5` | Get the stolen Water Seed back, under Gaia's Navel |
| 21 | `1E >= 5` | Back to the Water Palace: something waits in its lower rooms |
| 22 | `1E >= 7` | Touch the Mana Seed, then talk to Luka |
| 23 | `1E >= 8` | Find the cannon travel man near Potos, and fly out of the region |
| 24 | `21 >= 5` | Upper Land: help the Moogles, then the Wind Palace |
| 25 | `24 >= 6` | Matango, and the cave beyond it |
| 26 | `24 >= 8` | Deeper into the cave |
| 27 | `AA >= 2` | Ice Country: the warm place in the snow |
| 28 | `26 >= 6` | The Ice Palace, north of the tropics: on to its throne room |
| 29 | `28 >= E` | Kakkara and the Sandship |
| 30 | `2C >= 3` | From Kakkara, on to the Fire Palace |
| 31 | `2D >= 8` | The Empire: Southtown, Northtown, then the ruins |
| 32 | `35 >= 8` | Northtown: the resistance, then the palace |
| 33 | `AD >= 2` | Fly back to Matango, then on to Mandala and the Palace of Darkness |
| 34 | `37 >= 7` | Gold City and its tower |
| 35 | `AC >= 2` | The tower's Mana Seed room |
| 36 | `3B >= 2` | The Moon Palace: its way in is on the Sea of Wonders |
| 37 | `AE >= 2` | Inside the Moon Palace: its Mana Seed room |
| 38 | `3C >= 6` | Tasnica: see its king |
| 39 | `3F >= 1` | Lofty Mountains: find Joch in his cave |
| 40 | `3F >= 6` | Pass Joch's test, further into the mountain |
| 41 | `42 >= 6` | The Mana Palace and the sunken continent |
| 42 | `44 >= 9` | The Grand Palace |
| 43 | `46 >= 8` | The Pure Land, to the Mana Tree |
| 44 | `4E >= 8` | The Mana Fortress |

**Where the values come from:**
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
The user, on Link 0.3: "There's a few steps before talk to th elder, which talking to him also doens't set thte flag. Are
we missing flags or?" Both were right. The folder's first save is after the pit's monster (`10` = 9), so the step table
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
| A -> B | Talking to the old man: record 9 (event 10B, `if 10 in A..A` to 11A, a question whose three answers are gotos; one goes through 11C to 11B, `set 10=B`) | Potos (131), tile 33,37, on the path to the south exit | Played: B |

- **Touch and talk.** An object record's event word's high nibble says how it starts: 2 = by walking into it (the elder
  outside, record 2), 4 = by talking (B). `RAM-MAP.md` has it with the records.
- **The old man's question:** every answer tried on the driver gave B, but no answer box was seen in the picture at the
  moment tried, so the other answers may not have been chosen. By the decode one of the three answers sets B and the other
  two only talk; talking to him again asks again. Check in play.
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

**Not done yet:**
- This check should become a test in the page's own test.
- The lines are drafts: each should be checked in play before it ships. The steps can be made finer, one per value of an
area's flag, from `eventflags.json` (each value's event and map). Those values between save points weren't seen in a
save, so they need a play check.

## Steps 6-43, checked (Link 0.5, Dual 0.7)
The user, after the opening's fix: "Check the other hint points". The same questions for every step after the opening:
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
The user, Dec 3: "another headless test, focusing on story hint progression. Start at begining, follllow hints, and propose
new ones if needed for clarity", then "Yes, build them". A bot that plays only by the hint (`..\som-dual\tests\hintplay.py`)
from NEW GAME and from saves; the full account, with each step's evidence, is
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

## In the page (Link 0.2, Dual 0.4)
The user: "Let's add the preliminary hint system. Follow Xeno gears, where hint is accessible from taping the top bar. On
mini-map we can have an arrow pointing off of the player indicator".
- **`page/hints.js`:** the steps (30 then; 34 since Link 0.4, 43 since 0.5, 44 since 0.15), each with `at` (where, for the first page),
  `line` (what to do), and `to`: the map where the step's flag changes, picked from `eventflags.py`'s list for that flag
  and value (Watts' shop for step 10, Kilroy's room on the Scorpion Army's ship for step 19, and so on).
- **`page/hint.js`:** the door graph, built from the player's ROM:
  - **Exits:** each map's trigger list (doors, and events that change the map) and the people whose talk changes the map.
    340 maps have exits, 804 in all.
  - **The route:** BFS, by the fewest doors.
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
- **Routes found:** 37 of the 55 save points have a route. One more has no step left (Jackie's ending). The others need Flammie or the cannon, or a scene, to reach the
  next place: the Empire's palace, Gold City, the Moon Palace, Tasnica, the sunken continent, the Mana Fortress.
- **Preliminary, by design:**
  - The graph ignores the flags that open doors, so a route can pass a door that's still shut.
  - The world map (Flammie, the cannon) isn't in it.
  - The lines are drafts.
  - All of it needs a check in play.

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
- **What the Link must read:** it reads `$CFA0` (48 bytes) once a second already; the hint needs `$CF00` (256 bytes) at
  the same rate. The Link's RetroArch reads are untested for this game.
