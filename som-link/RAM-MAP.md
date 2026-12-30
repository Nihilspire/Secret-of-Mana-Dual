# Secret of Mana (USA): the addresses the Link and the Dual use

**The game:** Secret of Mana (USA), CRC32 `d0176b24`. 2 MiB HiROM, no copier header.

**Address forms:**
- **ROM:** a file offset = the SNES address - `$C00000`. Banks `$00-$3F` mirror `$8000-$FFFF`, so `$00:D9E5` is file `0x00D9E5`.
- **WRAM:** addresses are RetroAchievements numbers, which are also what `READ_CORE_RAM` takes and what the page uses: `$0000-$1FFFF` = `$7E:0000-$7F:FFFF`.

**A save state of the Dual's (`.st`, 355,957 bytes):** the battery RAM (8 KB) from byte `0x284`, the WRAM (128 KB, from `$7E:0000`) from byte 8836 (`0x2284`).

**How each address was established:**

| Tag | Meaning |
|---|---|
| **code** | Read from the game's own routine, with the desktop driver's watch hooks and `som-dual\tools\re\dis65.py` |
| **live** | Seen doing what's said in the running game, on the Dual's desktop driver (bsnes-hd) |
| **RA** | RetroAchievements' code notes for the game (`..\Ram Addresses.txt`) |
| **decomp** | som-decomp's companion map and docs, mostly marked by its author as run in an emulator; via the research survey, not opened here |
| **rando** | The Secret of Mana Randomizer's source (Moppleton, LGPL-2.1) |

An address marked only RA, decomp or rando has not been checked here.

## Who plays, where, and what the game is doing
| WRAM | Size | What | Used by | How |
|---|---|---|---|---|
| `$00D9` | 8 | Player 1's character: bit 0 boy, 1 girl, 2 sprite. **Bit 7: no control** (talk, scene, transition) | Page (leader, quiet), ALLIES KEEP UP | RA; live (`$01`, the boy leading, in every test state; bit 7 not watched yet) |
| `$00DA` | 8 | Player 2's character, same bits. Non-zero once a second player joins | Page (PLAYER 2), ALLIES KEEP UP (the tether stays) | RA; live (`tests/smoke.py`: 0 before, the girl's bit after START on pad 2) |
| `$00DB` | 8 | Player 3's character | — | decomp |
| `$00DC` | 16 | Map id (0 = the file select, 8 = the intro's black screens) | Page (place name, field), widescreen (looping maps) | RA; live (every test state's map matches its place) |
| `$00D0` | 8 | The event machine: non-zero while an event runs (81-86 in dialogue, 1 in a warp) | Page (quiet) | decomp |
| `$00E4`, `$00E6` | 8 | A map is loading unless `$E6` = `0x0F` and `$E4` = 1 | Page (quiet) | decomp |
| `$007D` | 8 | 1 while a ring menu is open | Page | decomp |
| `$00ED` | 8 | Bit 7: a hostile map (weapons drawn; 3 monster slots) | — | RA, decomp |
| `$0105` | 8 | `0x4B` while riding Flammie (`0xCF` not) | ALLIES KEEP UP (no warps) | RA |
| `$A24E` | 8 | The window style picked in the game's Window Edit, 0-7 | Page and menus (frame tiles) | code: `$C0:09C5` `LDA $A24E`, then x 128 + `$D080` |
| `$0600` | 512 | The palette buffer the NMI copies to CGRAM (256 colours, BGR555) | Page (MAP's colours) | decomp (the NMI's source); live (equal to CGRAM in six places, 256 of 256 colours; 255 in Ice Country, a colour mid-animation) |

## The characters: `$E000 + $200 x k` (k: 0 boy, 1 girl, 2 sprite)
| Offset | Size | What | Used by | How |
|---|---|---|---|---|
| +`$000` | 8 | State: bit 0 in the party, bit 7 away (left the party for now) | Page, ALLIES KEEP UP | RA; live |
| +`$002`/`$004` | 16 | X, Y in map pixels | Page (MAP markers), ALLIES KEEP UP (copied in a warp) | RA; live |
| +`$00B` | 8 | Layer (bit 7) and floor height (bits 0-1) | ALLIES KEEP UP (copied in a warp) | decomp, rando (FreeWalking copies it) |
| +`$00E` | 8 | Bit 7 during cannon travel | ALLIES KEEP UP (no warps) | RA |
| +`$010` | 8 | Facing: 1 down, 0 up, 2 to a side; bit 7 the left. The same in monsters' records | Page (a monster's still picture is taken facing down, 0.11) | driver, Dec 2: walked each way, a hero's and monsters' |
| +`$018` | 8 | The action: `$0F` standing facing down, `$72` walking down, `$02` standing up, `$1C` standing to a side (the hero's; others not listed) | — | driver, Dec 2 |
| +`$01A`/`$01B` | 8 | Charge counter (0-44 a level, about 90 frames; it stays at 44 on the last level) and level | CHARGE METER (Dual 0.56) | RA; live, Dec 23 |
| +`$19C` | 8 | The highest level the hero in play charges to (an AI hero's is `$CC7D + k`). The charge waits for the gauge, +`$1ED`, to be 0 | CHARGE METER (Dual 0.56) | code `$C0:B354`-`$B3E1`; live: 4 and 1 at two saves |
| +`$020`/`$022` | 16 signed | Screen X, Y on the game's 256 x 224 screen | Page (LEFT BEHIND), ALLIES KEEP UP (off the picture, outside the box) | decomp, rando; live |
| +`$02C` | 8 | The player number controlling it: 0 = the AI, 1-3 | Page (PLAYER n), ALLIES KEEP UP (leaves a person's character alone) | rando; live (smoke test: the girl's +`$2C` = 2 after player 2 joins) |
| +`$180` | 8 | Sprite and species: `$80` boy, `$81` girl, `$82` sprite; `$F0` as a Moogle | — | RA |
| +`$181` | 8 | Level, from 0 (the page shows +1) | Page | RA; live (`page_live.py` compares the boy's level) |
| +`$182`/`$184` | 16 | HP, max HP | Page, ALLIES KEEP UP (no warp at 0), playtest codes | RA; live |
| +`$186`/`$187` | 8 | MP, max MP | Page | RA (the girl's); live |
| +`$188`-`$18C` | 8 each | Strength, Agility, Constitution, Intelligence, Wisdom, as the STAT. screen shows them | Page (PARTY's stats card, Link 0.22) | status screen (below) |
| +`$18D` | 24 | Experience | Page (the stats card) | status screen |
| +`$197` / +`$198` | 8 / 8 | Hit %, Attack | Page (the stats card) | status screen; code (8-bit reads) |
| +`$190` | 16 | Status word (below) | Page | decomp |
| +`$1C0`-`$1C3` | 4 x 2 nibbles | Weapon levels: even weapon in the high nibble (glove, axe, whip, boomerang), odd in the low (sword, spear, bow, javelin) | Page (GEAR) | RA |
| +`$1C4`-`$1C7` | 4 x 2 nibbles | Magic levels, spirits in the game's order (Gnome, Undine, Salamando, Sylphid, Luna, Dryad, Shade, Lumina) | Page (GEAR) | RA (the girl's) |
| +`$1D0`-`$1D7` | 8 | Weapon progress to the next level, 0-99 | Page (GEAR) | RA |
| +`$1D8`-`$1DF` | 8 | Magic progress to the next level, 0-99 | Page (GEAR, PARTY's summary line) | RA (the girl's) |
| +`$1B1` | 8 | Bit `$10`: Lucid Barrier is up. The next hit takes no HP and clears it | — | driver, Dec 28 |

**Status word (+`$190`), from decomp:**

| Bit | Status |
|---|---|
| `0002` | Held by a boss's blow (Dec 28, played against the Aegagropilon). A hero can stand at 0 HP with it for 1 to 3 s before `8000` comes; until then the ring offers nobody for a Cup of Wishes, and B on it does nothing |
| `0004` | Slow |
| `0010` | Asleep |
| `0020` | **Snowman** |
| `0040` | **Stone** |
| `0080` | Confused (live, Dec 23): the game then flips bits 0-1 of `$EE`-`$F0`, each player's button layout byte (from `$CC6D`-`$CC6F` in the save), which turns the directions round. The page doesn't name it |
| `0100` | Balloon |
| `0200` | Pygmy |
| `0400` | Barrel |
| `0800` | Transformed |
| `1000` | Moogle |
| `2000` | Poison |
| `4000` | Burn |
| `8000` | KO |

The page's door warning uses `0x0020` and `0x0040`: the game can lose a character changed into a snowman or stone at a door.

### The status screen (Dec 4, for PARTY's stats card: Dual 0.29 / Link 0.22)
The game's STAT. screen (from a hero's ring: the ring with EQUIP, then STAT.) was opened on the driver for each hero at
two saves (`10_Kakkra_Desert_s1`, levels 31; `15_Pure_Land_s1`, level 61) and every number on it held against the
hero's record:
- **The right window:** Strength, Agility, Constitution, Intelligence, Wisdom (+`$188`-`$18C`), Attack (+`$198`), Hit %
  (+`$197`), Defense (+`$1A5`, 16 bits), Evade % (+`$1A4`), Magic Def (+`$1A8`, 16 bits).
- **The left:** the level (+`$181` + 1), HP, MP, EXP. (+`$18D`, 24 bits) and FOR NEXT LEVEL.
- **The code that reads them** (a read watch on +`$188`-`$1AA` while the screen opens): `$C7:67C2` reads +`$188`-`$18C`,
  +`$197`, +`$198` and +`$1A4` a byte each; `$C7:67D2` reads +`$1A5`/`$1A6` and +`$1A8`/`$1A9` as words; `$C7:6946` and
  `$C7:6A8B` read the experience's three bytes. So Attack is one byte (+`$199` was 0 at all six records seen).
- **FOR NEXT LEVEL** is the experience level L + 1 needs in all, less the hero's: the ROM's table at `0x104B58`, 3 bytes a
  level from level 2 (16, 47, 105, 204, ...; 143,611 for level 32; 9,999,999 for level 99). The three heroes share it: at
  level 31 the boy needed 2,386, the girl 2,503 and the sprite 3,911, each 143,611 less their own.
- **The bars** beside the numbers are the game's own scale; the page shows the numbers only.
- `..\som-dual\tests\statspage.py` holds the page's card to the record.

## Monsters and bosses: `$E000 + $200 x k`, k = 3-14
| Offset | Size | What | Used by | How |
|---|---|---|---|---|
| +`$180` | 8 | Species: an index into the ROM's enemy names. Past "Treasure Chest" in that list are the bosses | Page (fight card) | RA ("Object 1 data" at `$E780` = `$E600` + `$180`); decomp; live |
| +`$182`/`$184` | 16 | HP, max HP | Page (fight card) | RA (for slots 3-5); live |
| +`$020`/`$022` | 16 signed | Screen X, Y | Page (only those on or near the screen) | live |
| +`$002`/`$004` | 16 | X, Y in map pixels | Page (MAP markers) | live |

- **How many slots:** on a hostile map the game uses slots 3-5. Elsewhere actors run through `$F7FF`.
- **The species ranges** (Dec 2, from the ROM's name list and the object records):

  | Species | What |
  |---|---|
  | 0-83 | Monsters (the enemy names' 84 entries) |
  | 84 | `.` (not seen) |
  | 85 (`$55`) | Crystal Orb |
  | 86 (`$56`) | Treasure Chest |
  | 87-127 | Bosses |
  | 128 and up | People |

  An empty slot reads as species 0 at 0,0 with max HP 0. MAP (0.9) takes a monster only with its HP as the fight card does, and anything only away from 0,0.
- **+`$011`, its reaction** (Dec 3): `$8C`-`$8F` while it dodges a hit that missed (15-26 frames); after a hit that did
  damage 00, 04, 80, 88 or 89. See "A hit that does nothing", below. `89` is a spell's hit, `88` a blow's (Dec 28): so what a
  spell did can be told from an ally's blow that lands before it (a spell takes 2 to 5 s from the last press).

### A hit that does nothing (Dec 3, Dual 0.21 / Link 0.17: MISS)
A hit can do no damage because a roll missed, and the game shows nothing. On the driver, with
read watches on the code and write watches on the records (`..\som-dual\tests\misscheck.py`):
- **The hits waiting:** a monster's +`$059` is set by the collision code (`$C1:D1BF`, `$C2:C64C`) and taken at
  `$C0:4F7B`, about every 5 frames an actor: cleared at `$C0:4F92`, then the roll.
- **The roll:** `$C0:505B`, carry clear a miss. A hit goes on at `$C0:4FD0` (the damage at `$C0:50CA`, `$514B`,
  `$5119`), a miss at `$C0:4FE0`: `JSL $C0:4E6B`, the monster's reaction, and no damage. A hit for 0 goes through
  `$C0:5176`.
- **What a reader can see:** the monster's +`$011` goes to `$8C`-`$8F` on most misses and stays 15-26 frames (a hit
  leaves 00, 04, 80, 88 or 89). And at the frame's end +`$059` set, at the next one cleared with the HP unchanged and above
  0: "the hit did nothing", misses and hits for 0 alike. About 22% of hits are set and taken within one frame, which a
  look once a frame can't see; the dodge still shows for most of those.
- **The Dual** looks after every frame (`..\som-dual\native\somfix.inc missFrame`, both signals, 20 frames apart a
  monster at least): 21 of the 23 rolls that missed at Lofty Mountain from seven starts, none on a monster the
  hit hurt (`misscheck.py`, Dec 3). **The Link** reads +`$011` itself while the fight card is up (`app.js missWatch`), its monsters
  polled hot.
- **Damage held (Dec 14, Dual 0.46; until then MISS could show over a hit that did hurt the monster):** the
  take writes, on a hit, +`$1F0` (from the hit's +`$059`: 0, 1, 2, as the collision code set it), +`$1EC`, and the
  damage at +`$1F1`/+`$1F2` (`$C0:51E4`, 16 bits). `$C0:40C1` takes it off the HP (+`$182`), writes it to +`$17B`/+`$17C`
  (the number shown) and clears +`$1F1`/+`$1F2` (`$C0:40D3`); a heal goes through `$C0:403F` instead. Mostly on the take's
  frame. But while the monster is still reacting to an earlier hit, the damage waits there: `$C1:8401` writes +`$059`
  = 0 and 2 frames later `$C0:40C1` lands it, 5-60 frames after the take. A take meanwhile writes its own damage over
  the waiting one (38 then 39 waiting, 39 landed), so only the last counts. A roll that misses writes nothing there. So
  "+`$059` taken, HP the same" is no miss while +`$1F1`/+`$1F2` hold damage. At the Upper Land (`7_The_Upper_Land_s3`,
  kind 20) 30 of the 32 MISSes 0.21-0.45 showed were such hits; at Lofty Mountain the monsters take it at once.
  Seen with write watches on the records (`misscheck.py` 5 since 0.46). Not seen: what decides a hold (the reaction at
  +`$011` was `$88`, `$89`, `$92` or `$04`, and hits also landed at once with `$89`).

### Experience and drops (Dec 16, the driver; Dual 0.49: PLAYTEST CODES' EXP and DROP MULTIPLIER)
Found with write watches on the records and read watches on the code, and `tools/re/dis65.py`. Death, the drop's roll
and the experience all happen in one frame.
- **Experience:** a hero's is 24 bits at +`$18D`-`$18F` (k 0-2). A monster's is 16 bits at its +`$18D`, copied when it
  appears from its stats record (`0x101C10 + 29 x species`, the record's bytes 16-17; the table's start, `0x101C00`, is
  "Enemy stats" below). **The award** is `$C0:4476` (Y = the dead monster's record, X = a hero's, M 16): the monster's
  +`$18D` added to the hero's 24 bits into `$D0`/`$D2` (`$C0:447A`-`$448B`), then `JSR $39A4` caps it at 9,999,999
  and writes it back, and `$C0:449D`-`$44E1` raises the level while the experience reaches the next level's need, so a
  big award gives several at once. Every living hero gets the whole amount (a fallen one none).
- **Death:** `$C0:4278` turns the species into a death type, `$F9 + (+$1CA & $1E) / 2`. It goes by the kind, not the place (Dec 25,
  the table under "A figure's height and its shadow").
- **The drop:** `$C0:428A` `JSR $38A0` (the game's random number), `AND #$3F` (file `0x00428E`), `INC`, `STA $A8` (the
  direct page is `$0300`, so `$7E:03A8`): a roll of 1-64. Then the monster's drop byte, +`$1CE`: bit 6 set, a chest
  always; else a chest if (byte & `$3F`) is at least the roll. `$C0:42A1` is the way with no chest, `$C0:42A4` the way
  with one. The chest is the slot again as species `$EA`, 108-150 frames after the death; opened, the slot is freed
  (+`$00` = 0) and later reused. At Lofty Mountain and the Upper Land the monsters' drop bytes make it about 1 chest in
  16 deaths (26 deaths in `devcheck.py`: 1.6 expected, 1 seen).
- **The Dual's changes** (`..\som-dual\native\somdev.inc`, off unless the playtest codes are on): the roll's mask
  `$3F` to `$1F`, `$0F`, `$07` or `$00` (2X, 4X, 8X: the roll 1-32, 1-16, 1-8; ALWAYS: 1, so every monster with a drop
  byte above 0 drops); `$C0:447A` to `JSL $CA:FF80`, `BRA $448C`, a stub in bank `$CA`'s padding (`$CA:FF70`-`$FFFF`,
  all `FF`) that shifts the monster's experience left 1-3 times into 24 bits before the add. `..\som-dual\RAM-MAP.md`
  has the bytes; `..\som-dual\tests\devcheck.py` checks each award (every hero's gain the dead monsters' experience
  times the setting, capped) and each roll (its range, the choice by the byte, a chest for each choice).

### What a blow takes, and how a weapon grows (Dec 28, the code and the driver)
Read with `dis65.py`, then held against fights on the driver: the last battle's blows came out as reckoned.
- **A blow (`$C0:51E7`-`$537E`):** the attack (+`$198`) x (1 + charge / 2), the charge being the levels let go (`$C0:51EB`); 25% more under Lunar Boost (+`$1B0` bit `40`), 25% less with bit `80`; a saber adds a share by the low nibble of +`$1AE`;
  x 2 against a weakness, x 1/2 against what the target resists; + the hero's level in that weapon squared; then up to 1/16 by chance. A critical hit doubles it: +`$196` chances in 256, twice as many against a sleeper, and sure while the high nibble of +`$1AE`
  isn't 0 (Moon Energy counts blows there). While the gauge (+`$1ED`) isn't 0 the blow is weaker and never critical. The target's defense comes off last, with a 1/16 of its own. 999 at most.
- **`$CC76`, what all eight weapons add to the last sword (`$C0:491F`-`$4999`):** the boy's eight weapon levels added up, // 8, + the eight weapons' progress points added up, // 100. It counts as charge levels for the sword under Mana Magic. So 99 points in one weapon are
  worth as much as eight levels, and a new level takes the points away. What a blow then takes from the Mana Beast, measured on the driver with a party of level 58 (attack 195 with both Mana Magics on, 12 blows at each):

  | `$CC76` | 0 | 1 | 2 | 3 | 4 | 5 | 6 to 8 |
  |---|---|---|---|---|---|---|---|
  | An ordinary blow | 0 | 0-23 | 114-161 | 244-298 | 375-437 | 498-542 | 523-545 |
  | A critical one | 192-200 | 468 | 722-740 | 999 | 999 | 999 | 999 |

  From 6 on a blow is at its most (999, less his defense), so more practice adds nothing. On the Duo at 4: 368 to 438, critical ones 803 to 999. An earlier party of level 71 with 2 took only 7 to 60.
- **Weapon points for a kill (`$C0:4358`, `$43B7`):** 9 less the killer's level in the weapon in hand, half of it when the monster's level is below the killer's; the other two get half as much for what they hold. Only when a blow was the last hit: the last hitter is at the monster's +`$1F0`,
  and a spell writes `FF` there (`$C8:E783`). 99 points and more make the next level, and the count starts at 0. A level goes as high as the weapon is forged (`$CFB0` + kind, + 1): at that top the points go back to 0, but at level 8 they stay at 99.
- **What is in a hero's hand,** +`$1E3`: the kind x 9 + the forging, 0 to 8. The sixth sword is 14; under one of the two Mana Magics it is 16, under both 17.
- **Spells:** several that hit a boss in a row land as one, 999 at most. Nobody can be given a spell while another is at work on them (+`$60` bit `40`).
- **+`$60` as a spell goes on (Dec 28, looks a sixth of a second apart):** the caster's is `20` from the ring's last press until its turn comes, `80` while its show plays, then 0; whoever it falls on has `C0` during the show and `40` while it works on them. A hero at `C0` stands still:
  the attack button does nothing until it is over (a second or three), and a spell chosen on the ring for a party with somebody just being hit (+`$11` = `8E`) can come up with no hand and no target.

### The Fortress's three bosses (Dec 28, the driver and the Duo, levels 56 to 58)
| Map | Boss | HP | What tells |
|---|---|---|---|
| `0F4` | Buffy, kind 120 | 4,200 | Freeze, about 330 a cast |
| `1E8` | Dread Slime, kind 124 | 5,000 | Weak to Shade (+`$1A0` = `10`): Dark Force, 473 to 624 a cast at Shade's level 5 and up, 1 at level 0. Defense 200: a blow does nothing unless it is critical |
| `0F6` | Dark Lich, kind 121 | 6,666 | Freeze, 194 to 318 a cast, from a distance. Close up he puts everybody to sleep and kills them |

- **No way back after the Dark Lich:** the only way on is (17,31) in `0F6`. The first step on it plays a scene (`4E` 6 to 8), the next leads by a scene on `0FF` straight into the last battle, `0FD`. Inside the Fortress (`0F4` to `0FD`, `1E8`) neither the Magic Rope nor the Flammie Drum works (the map header's byte 4, below); the Drum does outside, on `0FE` and `0FF`.
- **At 0 HP a hero isn't down yet:** they are thrown (+`$190` = `0002`) for a moment first, and a Cure Water already at work then still brings them back (seen on the Duo, the last battle).

### The last battle (Dec 28; won on the driver seven times: level 56 at strength 6 in 292 and 393 s of play, at 5 in 549, 568 and 832 s, level 58 at 4 in 425 and 446 s; and on the Duo at level 58 and strength 4 in 429 s, 21 blows)
Map `0FD`, the Mana Beast: record 3, kind 127, 9,990 HP, defense 450, magic defense 999, so only the sword under Mana Magic tells. Dryad's third spell, 1 MP each, by the girl and the sprite on the boy, the second once the first one's show is over (+`$1E3` = 17).
- **A round is about 60 s:** far off, then hits on everybody (about 365), then he hovers for 24 s at (296,354), the only time a blow lands, from right below (y about 404, facing up). The clock stands while a ring is open.
- **The floor there** is a strip at y 400 to 411, x 246 to 344, with a pocket up to y 388 at each end (x up to 264 and from 328). A hit throws people into a pocket; the way back under him is down first, then across.
- **If the boy falls** with one spell on him, the game puts another weapon in his hand: the sword has to be taken from the ring again.
- **The ending** begins 28.9 s after the last blow: maps 8, 180, 148, 149, 150, 108, 147, 146, 106, 151, 105, 152, 153, 104, 103, 102, 101, 107; at 440 s it stands still. Nothing has to be pressed.

### A figure's height and its shadow (Dec 25, the driver; Dual 0.65: SHADOWS under enemies)
Used by the Dual's shadows (`..\som-dual\native\somgfx.inc`, `gfxLoad`, `gfxMark`, `GFX_OVALS`). The two drawers were read with
`tools/re/dis65.py`; then every kind of monster was filmed alive, hurt and dying (84 kinds, 48,025 frames) and every boss in its room
(39), the records held against the sprite table. `..\som-dual\tests\gfx\foecheck.py` looks at all of it again (`--all`).

| Offset (heroes too) | What |
|---|---|
| +`$045` | 16 bits: the height over the ground in pixels. +`$020`/+`$022` stay on the ground under them |
| +`$074` | bit 7: has an oval on the ground. Bits 0-6: how far above its place the figure is drawn, by kind |
| +`$083` & 15, +`$090` | The pieces: how many, then 4 bytes each (dx, dy, character, attributes), 16 x 16 |
| +`$084` & 15, +`$0D0` | The same for what it carries. A weapon in the hand is drawn at the figure's own place and height; thrown, +`$118`/+`$11A` more (`$C0:E527`) |
| +`$089` & 3 | How wide the oval is: 16 px (0: every hero standing), 32 (1: a hero lying down; 2), 48 (3) |
| +`$00D` | A shake: 2 px to a side on alternate frames |
| +`$00E` | Bits 5 and 6: drawn every other frame only. Bit 7 (the cannon): no oval |
| +`$00F` | Not 0: no oval |

- **The figure's drawer** is `$C0:E5E0`: a piece's y in the sprite table is +`$022` + dy - (+`$045` + (+`$074` & `$7F`)). A hero knocked into the
  air has the weapon following some frames late (12, 8, 4, 2 px lower).
- **The game's own shadow** is a hard oval, drawn by `$C0:E760`-`$E889` on the ground at the place less 8 both ways, however high the figure is:
  characters `$00`, `$02`, `$04`, `$06`, `$08`, attributes `$02` with the figure's priority. Its one colour is the second of the second
  sprite palette (CGRAM word `$91`). In tests `80 00` at file `0x00E76A` turns the drawer off (`rompoke`).
- **Who never has one:** Specter 9, Dark Funk 15, LA Funk 29, Ghost 48, Spider Legs 50 (a single blank piece: it shows nothing); big things made of
  several objects (`$CC` on map 038, `$D2` on 041, the great cannon's `$D4`, `$D9`-`$DE`, the pedestal `$DF`); what the bosses throw (kind 0 in a
  boss's room, with junk in +`$045`). And **nobody from the moment they die**: the burst is drawn from the same record, wider than they were
  (a Rabite's 72 px, alive 32).
- **Sprites that are nobody's:** the numbers of a hit (`$C8`, `$CA`, `$CC`), a puff of smoke (`$AC`, `$AE`), the ovals.
- **What a monster's death looks like** (the type `$C0:4278` gives, seen on every kind):

  | Type | Who |
  |---|---|
  | `$F9` | Rabite, Mushboom, Lullabud, Iffish, Blat, Silktail, Pebbler, Howler, Grave Bat, Tomato Man, Mushgloom, Trap Flower, Dinofish, Beast Zombie, Needlion, Eggplant Man, Basilisk, Heck Hound |
  | `$FA` | Kimono Bird, Nemesis Owl, Eggatrice, Kimono Wizard, Griffin Hand |
  | `$FB` | Specter, Polter Chair, Dark Funk, Chess Knight, LA Funk, Evil Sword, Mystic Book, Ghost, Imp, Armored Man, Gremlin, National Scar, Dark Knight, Doom Sword, Terminator |
  | `$FC` | The Drops, Emberman, Marmablue, Tsunami, Shape Shifter |
  | `$FD` | Buzz Bee, Bomb Bee, Crawler, Steamed Crab, Sand Stinger, Metal Crawler, Metal Crab, Steelpion |
  | `$FE` | Eye Spy, Pumpkin Bomb, Wizard Eye, Mimic Box, Spider Legs, Weepy Eye, Fierce Head, Nitro Pumpkin, the ninjas, Whimper, Fiend Head, Dark Stalker |
  | `$FF` | Chobin Hood, the goblins, the thugs, Zombie, Robin Foot, Werewolf, Mad Mallard, Shellblast, Ghoul, Captain Duck, Turtlance, Wolf Lord |

  The heroes' own shadows (kinds 32, 46, 63) didn't die from HP poked to 0. A chest (`$EA`) that follows has an oval again.
- **A boss (87-127) has bit 7 of +`$074` clear and draws an oval of its own**, every other frame (steady while the ring is open), the same
  characters centred on +`$020`: 64 px wide (`$06 $08 $08 $06`, the right two mirrored) or 32 (`$04 $04` or `$02 $02`), 9 px over its line on the
  ground (11 for Boreal Face and Tropicallo). Fixed by kind, 87 first, the character left of the middle, 0 none:
  `80448848 28048844 04008088 84288884 84020080 0`. So none for Wall Face, Doom's Wall, their eyes, the Bramblers, Great Viper, the two slimes,
  Dark Lich, Dragon Worm and the Mana Beast.
  - The three dragons' ground is 32 px under +`$022`, Aegagropilon's 42.
  - It goes while a plant is dug in and while Spikey Tiger and Blue Spike leap high, and about 280 frames after the boss has fallen.
  - Its +`$045` is the body over the legs: 64 for the Beaks as they stand (Axe Beak also 58), 31 Hexas, 8 Kilroy and Kettle Kin, 0 the rest; the
    Mech Riders (16) and the dragons (32-56) never come down, Buffy and Vampire fly at 50. In a fight's first 6-10 frames, in the dark, 24-48.
  - A Gigas's record goes out of use while it is a cloud of sparks, and is back a frame before its oval.
  - The Biting Lizard comes when the Tonpole's HP goes by real damage (+`$1F1` waiting), not when it is poked to 0.
- **The rooms the bosses are in:** `..\som-dual\tests\camcheck.py` (`rooms()`), from the maps' object records in the ROM: `0x080000 +` the word
  at `0x087000 + 2 x map`, `+ 8 + 8 i`: +0 the flag it hangs on, +1 the flag's range, +2/+3 its tile (& `$7F`), +5 the species.

### Magic experience (Dec 16, the driver: does the weapon in hand change it?)
A write watch on the girl's magic progress (`$E3D8`-`$E3DF`) through the core's cast, then `tools/re/dis65.py`. The
award is `$D0:4D9E`-`$4E6D`, once per cast, with `$83` the caster's record and the spell's spirit s at the caster's
+`$177`:
- **The gain is 9 minus the spirit's level** (the level from +`$1C4 + s/2`: s even the high nibble, odd the low),
  **halved, rounded down, unless `$00ED` bit 7 is set** (`$D0:4DF3`: a hostile map, weapons drawn). So in a town or a
  save point's room a cast gives half: level 5, +4 on a hostile map, +2 on a peaceful one; level 0, +9 or +4; level 7,
  +2 or +1.
- **The cap:** no gain while the level is at least `$CFFC` (9 when `$CFFC` is 8, so level 8 can be reached). 7 at
  Lofty Mountain.
- **A level:** progress (+`$1D8 + s`, 0-99) reaching 100 goes back to 0 and the level's nibble goes up 1 (`$D0:4E1C`);
  at level 8 it stops at 99.
- **Nothing else counts:** no weapon, stat, target, MP or monster is read. The equipped weapon doesn't change it.
- **Seen:** Cure Water (Undine at 5) cast twice on the boy, at `13_Lofty_Mountain_pt_2_s3` (`$ED` = `$80`): 28, 32, 36;
  at `13_Lofty_Mountain_pt_2_s1` (`$ED` = 0, the save point): 36, 38, 40. The write each time from `$D0:4E68`.
  Poking `$ED` on a hostile map is no test: the game lays its objects out by it, and the records were overwritten.
- Scripts (scratch, not kept): `mexp.py`, `scan.py`.

### The AI settings (Dec 3, the driver; Dual 0.21 / Link 0.17: PARTY's AI grid)
The game's ACT. screen sets, per hero k (0 boy, 1 girl, 2 sprite), how the AI plays them:

| WRAM | What | How |
|---|---|---|
| `$CC7A + k` | The grid cell, 0-15, row by row: across from Attack (0) to Guard (3), down from Approach (0) to Keep Away (3), as the screen lays it out | decomp; set on the screen and read back, Dec 3 |
| `$CC7D + k` | How far the hero charges a weapon before a swing: 0 none, else that level. The AI reads it as it fights (`$C1:1DD9`, `$C1:2231`) | decomp; set on the screen, Dec 3 |
| `$CC73 + k` | The cell's quarter, bits 0-1 (bit 7 kept): bit 1 the Guard half, bit 0 the Keep Away half (the table at `$C7:6D8B`: 00 00 02 02 / 00 00 02 02 / 01 01 03 03 / 01 01 03 03). **This is what the AI script reads** at its decisions, a few times a fight | the driver, Dec 3 |
| `$A257 + k` | The ACT. screen's own cursor: the screen opens there (`$C7:6BF3`), and it is kept in the save (`$C7:5948` loads it from battery RAM) | the driver, Dec 3 |
| `$1808` | The ring menu's owner, 0-2 (`$18A0` is it + 1) | driver |

**What the game does with them** (Dec 3, the driver: read and write watches, WRAM diffs, `dis65.py`; for the Dual's AI
card, `..\som-dual\native\somfix.inc` and `..\som-dual\tests\aicheck.py`):
- **Leaving the ACT. screen (START)**, `$C7:6CA7`: `$A257+k` = the cursor (`$A136`), `$CC73+k` = (its bit 7) | the
  quarter, `$CC7A+k` = the cell (the table at `$C7:6D9B` is 0-15 as they are), `$CC7D+k` = the charge (`$A211`). Then
  `JSL $C1:0020` with A = `$80+k` (its high byte 0) and X = the hero's record. Nothing is written while the screen is up.
- **`$C1:0020`** (`JSR $25B6`; also called from `$C0:BDB6`, `$C0:DF3E`, `$C0:E052`, `$C1:93AB`, `$C1:94AF`, `$C1:DE22`,
  `$C1:ECFA`, `$C8:E480`): the actor's AI script starts again (+`$1AC` = `FFFF`, +`$144` = its start from `$D0:0009`
  + 16 x (`$80+k`), +`$146`, +`$14C`, +`$14E`, +`$14F` cleared), then (`$C1:2599`, `JSL $C0:0036`, `JMP $C0:4530`) the
  hero's stats are worked out again from the level table (`$D0:4210`: +`$184` max HP, +`$186`/`$187` MP, +`$188`-`$18C`
  the five stats).
- **The cell itself only changes three stats**, and only for a hero the AI plays: `$C0:46D7`-`$473E` (in that
  recompute; skipped when `$00D9` or `$00DA` is that hero) reads `$CC7A+k` (`$C0:4705`) and adds to +`$188`, +`$189`,
  +`$18A` two bits each of the byte at `$C0:473F + cell` (0 none, 1 +1, 2 +2, 3 -1): `35 04 04 17 / 32 00 00 23 /
  32 00 00 23 / 35 04 04 17`. So Attack's corners give +1, +1, -1 and Guard's -1, +1, +1. Which stats those are
  (likely Strength, Agility, Constitution: the girl at level 61 had 59, 56, 49, 46, 66) wasn't checked on the STAT.
  screen.
- **The AI script reads the quarter**, not the cell: its compare ops read WRAM at an address from the script (`$C1:208D`
  and its neighbours: `LDA $0180,X`, X from `JSR $1FEB`), which a search for `$CC73` as an operand can't find. In 480
  frames of a fight at Lofty Mountain it read the girl's `$CC74` two or three times (`aicheck.py` 4: each read the
  tapped quarter); nothing read `$CC73`-`$CC7C` in a walk with
  no fight.
- **The field's main loop**, `$C0:B070` (run in bank `$00`): `JSR $B08C` (the frame's work; its first instruction is
  `JSL $02:C786`), then the wait for the next frame (`$C0:B077`-`$B07B`: `TSB $EC`, then `BIT $EC` until the NMI clears
  it; a frame ends with the CPU there), then `$56` = (`$56` + 1) mod 5, the "every 5 frames" count.
- **The Dual's tap** (Dual 0.21): the same writes as the screen's exit, then the same `JSL $C1:0020` from a stub in the
  `$FF` padding at `$C8:FF40` (bank `$C8` ends in 298 bytes of it from `$C8:FED6`), reached by pointing the main loop's
  `JSL $02:C786` at it for one pass; the stub then jumps on to `$02:C786`. `aicheck.py`: from the same state, a tap and
  the game's own screen leave the settings and all three heroes' stats byte for byte the same.

**The way there** (the game's own buttons, which its CONTROLLER EDIT can change): Y opens the leader's ring menu, X an
ally's (X again the next ally's). Up and Down turn to the other rings: weapons, items, magic (the girl and the sprite),
and the one with EQUIP. That one, clockwise from its top: EQUIP, the target icon, STAT., LEVEL, ACT., then the
controller's EDIT and the window's. From EQUIP, L four times reaches ACT.; B opens it.
- **Where the game draws an actor** (Dec 2, OAM against +`$20`/+`$22` at 7 save points): the pieces at +`$83`/+`$90` sit 14 px above the actor's position, so on the map a picture with its point at (fx, fy) goes at (X - fx, Y - 14 - fy). A hopping Chobin Hood is 4 px higher mid-hop.
- **The message ring:** `$FE00` holds 12 records of `$1E` bytes (RA).

### Casting by presses (Dec 4, research for tap to cast; built into the Dual 0.35, the core making the presses)
Could a tap on the second screen cast a spell? It can: a whole cast works from the pad alone, each
press checked against WRAM before the next (the driver, `13_Lofty_Mountain_pt_2_s3` and `15_Pure_Land_s1`):
| WRAM | What | How |
|---|---|---|
| `$1809` | Which ring: 3 weapons, 2 the one with EQUIP, 1 magic, 0 items. Down takes 1 and wraps; an ally's ring opened at 3 | live |
| `$1812`, `$1806`, `$181E` | At rest (ready for the next press): `$1812` = 0, `$1806` = 0 and the radius `$181E` = `0x24`. A press made while the ring opens is lost: `$7D` is 1 from the 5th frame after Y or X, the ring at rest from the 47th (Dec 28). Y or X itself is lost while the hero swings or is being hit; pressed again and again until `$7D` = 1 it opens as soon as it can | live |
| `$1881 + 2 p` | On the magic ring, place p's spirit: `0x96` + its flag number (below). On a spell ring, an icon only (one icon can serve two spells) | live, every test state |
| `$1812 + 2 i` | At the target step (the hand up), the targets: each a record's address (`$E000` the boy ... `$E600` the first monster), then `$FFFF` for All. `$1822` is the hand's place in that list (`0x12` the first) and `$181E` = 1 while it is on All; `$19D3` the target's kind (a monster's species, 1 and 2 the girl and the sprite). A place can be `0000`, a monster gone (`E600 E800 0000 FFFF` at Lofty Mountain, filming): skip it. The game's list can hold a monster off the screen that the fight card doesn't show | live |
- **The buttons:** B chooses (a spirit, a spell, the target), Left / Right turn the ring (Left adds 1 to `$180A`) and move
  the hand, Down / Up change the ring. A doesn't choose.
- **The order:** the magic ring holds the spirits the party has (flags 0-3, then 6, 7, then 4 for the girl or 5 for the
  sprite), so find the place by its icon, not by counting. Each spirit's spell ring holds that hero's three, in the
  ROM list's order (below) **going round from the ring's start, `$182E`, not from the first (corrected Dec 22)**: see
  "Where a spell ring opens" next.
- **Where a spell ring opens (Dec 22: why TAP TO CAST could pick the wrong spell with FAST RING MENU on):**
  the game remembers, for each spirit, the spell last at the top of its ring (cast, or only turned to and backed out of),
  at `$1878` + the spirit's flag (`00`/`10`/`20` for the girl's three), and opens the ring there: `$182E` is the start,
  so place p holds spell (`$182E` + p) % the ring's count. `$19D3` is the number, in the ROM's list, of the spell at the
  top (right at all 40 spell rings read at three saves; it settles a few frames after a turn). `$1880 + 2 p` is the ROM
  list's number only for Gnome, Undine, Salamando and Sylphid: the other four are numbered in the flags' order. Dual
  0.35-0.52 took place p for spell p and cast the wrong one of the three (`castrepeat.py`; 16 of 24 taps).
- **A ring's leftovers (Dec 22):** after a ring shuts, `$181E` can still read `0x24` and `$1809`, `$180A` the last ring's,
  as if it were open and at rest. Take a new ring for ready only once its radius has moved since the press.
- **When a cast is refused or lost (Dec 22):** the caster's +`$60` is not 0 while an earlier spell or a hit is at work on
  them. The ring then marks their spells unusable (`$18A0 + 2 p`, below), except at `0x40` (reeling from a hit): the
  ring takes that spell, then the game drops it and takes no MP. Wait for 0. A status at +`$190` marks them too.
- **Which monsters the target list holds (Dec 22, code at `$D0:DA60` and `$D0:DAAA`):** those with their feet at screen x
  8-247 and y under 216, so not every monster the fight card shows (or WIDESCREEN draws). Their +`$00` has to be 1 and +`$191` without bit 7. The
  same holds for the party: a fallen hero off the picture can't be given a Cup of Wishes.
- **All is offered only where two or more can be chosen (Dec 28):** a girl left alone has to aim Lucid Barrier or Cure Water at herself.
- **Who can open a ring (Dec 28, the driver):** not a leader asleep, turned to stone or into a snowman, nor one with a blow at work (+`$11` = `8E`, `8F`, about 3 s). SELECT
  works even while the leader sleeps (0.17 s), and the new leader's rings, an ally's too, open at once.
- **Spell names:** zero-ended at `0xA98E1` (the ROM), 42 of them: for each of Gnome, Undine, Salamando, Sylphid, Luna and
  Dryad six, the sprite's three then the girl's; then Shade's three (the sprite) and Lumina's three (the girl). The
  spirits' names follow (`GNOME` ... `LUMINA`), then the weapons. In capitals: the page reads it (`SPELLS`, since the
  tap-to-cast mock-up of Dec 4) and title-cases it.
- **Each spell's MP cost and targets** (`castall.py`: every spell the party had at `13_Lofty_Mountain_pt_2_s3`, cast
  with the MP topped up, the MP spent and the target list read), by the ROM list's index:
  `3 2 1 4 3 2 2 3 2 2 1 2 2 4 3 2 3 4 2 4 2 3 2 1 5 1 8 3 2 2 - - - - - - 8 2 4 5 8 4` (Dryad's 30-35 not had there).
  The girl's 3, 4, 5, 9, 10, 11, 15, 21, 27, 28, 39, 41 go to the party with All; her 16, 17, 22, 40 to the monsters with
  All; 23 (Analyzer) to one monster, no All; 29 (Moon Energy) to one hero, no All. Every sprite's spell goes to the
  monsters with All.
- **The spells' records (found Dec 4; the MP costs are in them):** 64 bytes a spell in bank `$D0`, record n
  (n the spell's index in the names' list) at ROM `0x102AC0 + 64 n`. Where the game takes a cast's MP (`$C8:E6E0`):
  the spell's id (`$E170,Y`) times 64 by the multiplier (`$4202`/`$4203`) into `$DC`, `$DE` = `$D0`, `JSL $D0:4DCD`,
  then `LDY #$2ADF`, `LDA [$DC],Y` is the cost, taken off the caster's MP (+`$186`) and held at 0 or more (`STA` at
  `$C8:E724`). Found with a write watch on the girl's MP through a cast (the `DUAL_TRACE` driver, `mpwatch.py`); the
  stride, 64, is why the search at strides up to 32 (`spellcost*.py`) missed it.
  - **+`$1F`, the MP cost:** `3 2 1 4 3 2 2 3 2 2 1 2 2 4 3 2 3 4 2 4 2 3 2 1 5 1 8 3 2 2 2 4 1 10 6 1 8 2 4 5 8 4`:
    every one of the 36 measured above, and the filmed casts' (Cure Water 2, Earth Slide 3).
  - **+`$18`, who it's for:** bit 7 the monsters (else the party), bit 0 All offered. `0x81` the monsters with All,
    `0x01` the party with All, `0xA0` Analyzer (23: one monster), `0x00` Moon Energy (29: one hero): every target list
    measured above agrees. **Bit 6, not on the ring:** `0x40` for 32 and 35 (Mana Magic, the sprite's and the girl's)
    alone; at `13_Lofty_Mountain_pt_2_s2` (the save with Dryad) each hero's Dryad ring held two spells (`$180B` = 2),
    without it. **In the last battle's room (`0FD`) it is there (Dec 27):** Dryad's ring holds three for both. The second
    one's magic ring opens only once the first one's show is over, about 5 s. With both on the boy, a sword in hand, his weapon number
    (+`$1E3`) goes from 14 to 17, the ninth sword, for about 25 s.
  - **+`$1E` bit 7, only the fallen:** Revivifier (33) alone of the 42 (others have `0x01`-`0x40` there, meaning not
    found). With no one down the game's target list for it was empty.
  - **A spell with no target now:** its word at `$18A0 + 2 p` is `0x8000` and B does nothing on it (the girl's
    Revivifier with no one down, the sprite's Sleep Flower and Burst with no monsters near); the hand sits with an
    empty list. `castall.py` hung there (no bound on its loops): `dryad.py` cast Dryad's with every loop bounded. Of
    Dryad's, only Wall could be cast at that save: 6 MP, as the record says.
  - **On the page (Dec 4):** the card leaves out a spell with bit 6 (Dryad shows Revivifier and Wall, Sleep Flower and
    Burst), and a spell with +`$1E` bit 7 lists only heroes at 0 HP ("No one is down."): `castInfo`'s `hide` and
    `down`. Checked by taps at the Dryad save (`dryadcard.py`, scratch; pictures `..\Renders\cast-ui\checks`, local).
  - The page reads both from the player's ROM (`castInfo`), so a hack's own costs are the ones it shows.
  - **+`$1A` its strength, +`$1C` its element** (the bits of a monster's byte 15: "The ROM", below; Dec 27).
  - **Magic Absorb (25) does no damage** (Dec 28, played), whatever its record's strength of 43 says: it takes MP.
  - **Lucid Barrier (41, the girl's third of Lumina's, 4 MP for all three)** (Dec 28, the driver): bit `$10` of +`$1B1` on each hero, +`$1BD` 65-68. The next hit takes no HP
    and clears it; with no hit it was still up after 20 s. Defender and Speed Up at magic level 3 changed neither the defense nor the evade number of
    a hero, and their mark in +`$1B0` was gone within 14 s.
- **The page (Dec 4):** `app.js`'s TAP TO CAST (`castCard`,
  `castTargetCard`, `castTag`) shows only where the host has `N.castSpell(k, flag, place, record or -1)`; neither app
  has it, so it's off in both builds. Renders with tap markers: `..\Renders\cast-ui` (local, game art).
- **Filmed with a host on the PC (Dec 4):** the sizzle rig
  (the game in the Dual's core, the page in Chromium, in lockstep) with the page as it stands in `page/`, the Dual's
  mode, and a stand-in `N.castSpell` that queues the cast and makes the presses above a frame at a time, each checked
  against the ring first, closing the ring if one fails (`..\som-dual\tests\cast\castclip.py`). The fingers are real taps on the
  page's tap boxes. Two clips, 15 s each, `..\Renders\cast-ui\Tap to cast - Cure Water.mp4` (the girl on the boy:
  HP 148 to 495, MP 42 to 40) and `Tap to cast - Earth Slide on all.mp4` (the sprite on ALL THE MONSTERS: MP 42 to 39,
  the Bomb Bee down, the Eggatrice 185 to 104), each with a contact sheet (local, game art). From the target's tap to
  the ring closed: 248 game frames (4.1 s) and 188 (3.1 s), the ring turning on the top screen meanwhile and the page
  dimmed under it as for any ring.
- **What a host in the Dual needs:** the presses made by the core (as `somfix.inc`'s AI tap waits for a safe frame
  end) only with the game in the player's hands; each checked as above, giving up and closing the ring on any surprise;
  the target found by moving the hand until its place holds the record (or `$181E` = 1 for All), not by counting;
  `LinkBridge.castSpell`, false (the page says CAN'T CAST) with no game, the pause menu up, a cast already being made,
  the ring open, a scene (`$D9` bit 7) or the caster down; and `LinkBridge.castState()`: 'busy' while it presses,
  then 'made' after the target's B or 'failed' once it gave up and closed the ring (the page says CASTING until the MP
  goes, or CAN'T CAST). The spell ring is open when its icons aren't the magic ring's any more: count it from `$180B`
  (Dryad's holds two), not as three. **Built in Dual 0.35:**
  `..\som-dual\native\somfix.inc`, "TAP TO CAST". Each frame before the game runs, `castFrame` reads WRAM
  as the last frame left it and gives player 1's buttons for this one: the stand-in's steps (`castclip.cast_gen`),
  made stricter where the stand-in carried on: a spirit or spell not reached after its turns, or the hand not on the
  target after its moves, gives up rather than pressing B on the wrong one; the ring not open after the opening press
  is pressed again (twice at most). The presses go through ALLIES KEEP UP as the player's do; a press it holds back
  (an ally brought over before a ring opens) counts only the frames that reached the game. A state load, a rewind's
  step or a reset ends a cast as given up. The core's refusals: no game (Java), a cast being made, the ring open,
  not in the player's hands (`$D9` bit 7, no leader, map 0, `$0105` = `0x4B`, the cannon), the caster away or down,
  an ally another player has (+`$2C`). On the driver, the core's presses took 237 game frames for Cure Water on one
  (187 with FAST RING MENU), one more than the stand-in's as the matrix counts them.
- **The game's magic ring isn't built from `$CFA8` alone:** with `$CFA8 + 4` (Lumina) poked to 0 at
  `13_Lofty_Mountain_pt_2_s3`, the girl's ring still held Lumina (`96 97 98 99 9C 9A`) and the core cast Light Saber
  (`castcore.py`, Dec 4). The page's spirit list reads `$CFA8`, and agrees with the game's ring at every save
  tried (`greycheck.py`); only the pokes in the page's tests (`none_poked`, `spirits_gone`) part them, so those are
  page checks, not game ones.
- **The matrix (Dec 4, `..\som-dual\tests\cast\castmatrix.py`: MP enough and too little, all the spirits, a few and none):**
  22 cases with FAST RING MENU off and on, at the Duo's lower screen and
  its side panel, 620 checks, 0 failed. Found in the game on the way: **B on a spell the caster can't pay for does
  nothing** (the MP taken away after the tap: the hand never came up, `$1812` held no list, and the host closed the
  ring: no MP spent); Revivifier on the sprite at 0 HP (`14_Mana_Palace_s3`, HP poked to 0) had the list `0000 0000
  E400 FFFE` (two empty places, then the fallen sprite, then `FFFE`, not `FFFF`) and revived her for 10 MP. The host's
  presses, the target's tap to the ring closed, in game frames, off / on: Cure Water on one 236 / 186, on all 256 /
  192, Earth Slide on one 164 / 130, on all 192 / 158, Evil Gate 233 / 174, Light Saber 259 / 202, Revivifier 213 /
  161: FAST RING MENU saves 34-64 frames (0.6-1.1 s) a cast; the MP is taken about 2 s after the last press either way.
  **Again with the core's own cast (Dual 0.35, `--host core`):** 621 checks, 0 failed, and every tap taken or refused
  as the stand-in would; each cast one game frame longer (Cure Water 237 / 187, Earth Slide on one 165 / 131).
- **The spirit flags `$CFA8 + f` are not in the levels' order:** f = 0 Gnome, 1 Undine, 2 Salamando, 3 Sylphid,
  **4 Lumina, 5 Shade, 6 Luna, 7 Dryad** (each turned to on the ring and named by the game's window: Shade at
  `11_Empire_s1`, Lumina at `12_Lofty_Mountain_s2`, Luna and Dryad at `13_Lofty_Mountain_pt_2_s2`). The magic levels
  (+`$1C4`) are Gnome, Undine, Salamando, Sylphid, Luna, Dryad, Shade, Lumina. **The page's `S.spirit(s)` reads
  `$CFA8 + s` with s in the levels' order**, so SKILL's MAGIC rows and PARTY's "closest to its next level" line take
  the wrong spirit as had for s = 4-7 until the party has all eight (at the Empire it shows Dryad had and Shade not).
  The fix: `$CFA8 + [0, 1, 2, 3, 6, 7, 5, 4][s]`. **Fixed in the page on Dec 4** (`app.js` `SPIRIT_FLAG`; built in
  Link 0.26 / Dual 0.35).
- **Timing:** the girl's Cure Water on the boy (record `$E000` found in the list), from the first press: the ring open
  at frame 41, at the spell 181, the target 245, the ring closed 259 (4.3 s), the HP up at 478. With FAST RING MENU
  on: closed at 204 (3.4 s). The game is paused under the ring as always; the cast itself then runs as the game's own.
- Scripts: kept in the project since Dec 4, `..\som-dual\tests\cast`: `castclip.py` (the rig and the stand-in host),
  `castmatrix.py` (since 0.35 the core's cast by default), `castcore.py` (0.35, the core alone), `greycheck.py`,
  `dryadcard.py`, `castui.py`; scratch, not kept: `cast1.py`-`cast12.py`,
  `castall.py`, `mpwatch.py`, `costtab.py`, `tgttab.py`, `dryad.py`. Pictures (game art, local) `..\Renders\cast`,
  `..\Renders\cast-ui`, `..\Renders\cast-ui\matrix`.

## Party, items, money, orbs
| WRAM | Size | What | Used by | How |
|---|---|---|---|---|
| `$CC00 + 12 k` | 12 | Character names in the game's text code | Page | decomp; live |
| `$CC48-$CC53` | 12 x 8 | Consumables: `FF` empty, else count << 5 \| item (0 Candy ... 10 Barrel) | Page (GEAR's items line) | decomp; live |
| `$CC6A` | 24 | Gold | Page, playtest code | RA |
| `$CF00 + n` | 8 each | Event flags: 4-bit counters that events set, add to and test. Which flag follows which part of the story, its values at 55 points of the folder's two sets of saves, and the events that change each one: `STORY-FLAGS.md` | Page (STORY HINT, 0.2) | rando, decomp, saves |
| `$CFB8` (32-bit) | 32 | `0x030CAD03` all through the boot, the title and its attract loop (not only the title) | The Dual's logo cut (with the picture's own check) | RA, checked |
| `$0C00 + 0x20 k` | 16 x 16 | Hero k's pose: a ROM pool offset per 8 x 8 tile, four a piece (top left, top right, bottom left, bottom right); pools boy/girl `0x150000`, sprite `0x160000` | Page (PARTY's sprites, 0.3) | decomp, checked (equals video memory) |
| actor +`$83` / +`$90` | 1 / 4 x n | Sprite piece count (low nibble) and pieces: dx, dy (signed), tile, attributes (bit 0 name table, 1-3 palette, 6 mirror, 7 flip); 16 x 16 each, tiles at video memory byte `$C000 + 32 n` | Page (sprites, 0.3) | decomp, checked against the frame |
| `$9C00` | 8 | The name entry's cursor: steps by 8 a letter | — (the name entry's speed, Dec 2) | driver, Dec 2 |

**The heroes' still pictures (Dec 2, the Link page 0.11):** the game's status screen (from the ring: the config ring, then
STAT.) draws the hero standing facing down, from a fixed place in the ROM, never from the pose now: eight 8 x 8 sprite
tiles at x 16 / 24, OAM y 33-57, the sprite tiles from video memory byte `$8000`.
- **The boy:** `0x150000`-`0x1500FF`, 2 tiles across and 4 down, in order.
- **The girl:** `0x158000` and `0x158020` each followed by itself mirrored (her head's two rows), then `0x158040` /
  `0x158060` and `0x158080` / `0x1580A0`.
- **The sprite:** his status screen wasn't reached. His pool's first frame, `0x160000`-`0x1600BF`, 4 across and 3 down,
  the right half the left mirrored, is the field's standing-facing-down pose his record holds.
- **Colours 1-15:** the ROM at `0x81F00 + 30 k` (equal to each hero's row of the palette buffer at six save points and in
  the opening).
- **Checked:** the boy's and the girl's equal the status screen's frame pixel for pixel (408 and 382 inked pixels;
  `..\som-dual\tests\freezecheck.py`).

**The game's name entry (Dec 2, the driver):** a second press within about 18 frames of a move is ignored unless it is
held (repeat after 18 frames, then every 4). On the PC, two taps of 1-3 frames up to 12 frames apart move the cursor
(`$9C00`) once. That is the game's own pace, not the emulator's.

**In the ROM, for the chest card (0.3):** item n's ring icon at `0x12BEE0 + 96 n` (four 8 x 8 tiles, top left to bottom right, three bytes a row: bits from the three give code 7 clear, 1-5 a colour); its five colours (BGR555) at `0x12CE32 + 10 s`, s = n, but 16 for the Barrel (n = 10). Found by opening the ring with all 11 items in the emulator: each tile and colour equals what the ring put in video memory and CGRAM (rows 12-15, three icons to a row).
| `$CFA8-$CFAF` | 8 each | Spirits found, one byte each | Page (GEAR) | RA |
| `$CFB0-$CFB7` | 8 each | Orbs used (forged by Watts), weapon order glove ... javelin | Page (GEAR, "Watts can forge") | RA, decomp |
| `$CFB8-$CFBF` | 8 each | Orbs found | Page | RA, decomp |
| `$CFC0-$CFC7` | 8 each | The weapon itself found ("getting glove" ...) | — | RA |

**The ending (Dec 12, the driver; for the end card, Link 0.32 / Dual 0.44):**
- **No play time.** The game counts no time that is saved: the only steady counter is `$F4`, a frame count since power-on
  (a probe of every byte that went up by one each frame, each second or each minute found nothing else). So the end
  card has no time played.
- **No lasting flag.** Flag `4E` (`$CF4E`) is the Fortress's counter: 8 after the Dark Lich, 9 at the Mana Beast's death,
  in his room (0x0FD), where the flight over the world follows. Event 0x42F *adds* one (from the Matango inn's save,
  where it is 4, it went to 5), and the credits change it again (7 at "The End"). Event 0x429 (the Fortress's exterior,
  then the beast's room) does nothing short of 8.
- **The montage's maps** (in order): 0x0B4, 0x094, 0x095, 0x096, 0x06C, 0x093, 0x092, 0x06A, 0x097, 0x069, 0x098,
  0x099, 0x068, 0x067, 0x066, 0x065, 0x06B, each a scene with `$D9` = `81`; map 8 (black) for about 5 s before them.
  "The End" holds on 0x06B. Each has one door record (0x40-0x44, 0x159, 0x26C, 0x26F, 0x3E6-0x3E9, 0x3EE-0x3F1,
  0x3FF; the beast's room 0xBC), and no map's trigger list uses any of them: only the ending's events reach those maps.
- **"The End" overwrites `$CC00`-`$CFFF` with code** about 970 frames after 0x06B starts: the names, the gold, the bag,
  the event flags, the spirits and the orbs are gone until the game is reset (the title has the same bytes there). The
  heroes' records (`$E000` +`$180`-) keep their levels and skills. In all 118 play states every byte of `$CF00`-`$CFFF`
  is 0-15 and every orb count 8 or less; with the code there, never.

**Ally AI settings** (`$CC73`-`$CC7F`): see "The AI settings" under the monsters' section. Read once a second with the
names since 0.21 / Link 0.17 (`$CC00`, 128 bytes; 112 before).

## Shops (Dec 2, for the shop card: Dual 0.17, Link 0.13)
A shop is a ring of up to 12 icons around the hero, all on the screen, no scrolling. The one at the top is the one
chosen; the game's window names it and gives its price, nothing more. L and R turn the ring. One ring to buy holds the
items and the equipment together; to sell, a ring for each kind the party has (items, helmets, armor, armlets), Up and
Down between them. Found on the driver: WRAM diffed across turns of the ring, write watches, `dis65.py` on the writers,
the game's window text against the decode. Checked at Neko's (shop 1, 11 things) and Todo Village's (shop 8, 9).

| WRAM | Size | What | How |
|---|---|---|---|
| `$007D` | 8 | 1 while any ring is open (the status screen too) | live |
| `$1847` | 8 | 1 a shop's ring to buy, 2 to sell, 3 Watts's forge (Dec 3, below), 0 the normal ring (set when it opens). **It stays set in the field after a shop:** a shop is open only while `$7D` = 1 too | watch (`$C0:6621`); live |
| `$180A` | 8 | The ring's place, 0 to n - 1: L adds 1, R takes 1, both wrap. Changes on the press's frame | live |
| `$180B` | 8 | How many in the ring | live |
| `$19D3` | 8 | **The game's id of the one at the top**, to buy and to sell, 2 frames after `$180A` | watch (`$D0:D3C4`, `$D0:D4D9`); live |
| `$19D6-$19DC` | text | Its price as the window shows it ("   20GP"), about 16 frames after a turn | live |
| `$1840` | 8 | The shop, 0-15 (to buy; 0 to sell) | watch (`$C0:66B1`) |
| `$183C` | 16 | Its list in bank `$D8`: the word at `0x18FC32 + 2 x $1840` (to buy) | code (`$C0:6AD1`) |
| `$185B` | 8 | The shopkeeper's species. `0x99`, Neko, **doubles his prices** to buy | code (`$D0:CDB9`, `$C0:7CE5`) |
| character +`$1A4` / +`$1A5` / +`$1A8` | 8 / 16 / 16 | Evade %, defense, magic defense, as the status screen shows them. Defense and magic defense are 16 bits (Dec 4: 536 and 518 at the Pure Land; until then this said 8) | status screen; code (Dec 4, below) |
| character +`$1A7` | 8 | A fourth value from the equipment (+4 of its record), on no screen: magic evade? | equipping |
| character +`$1E0` / +`$1E1` / +`$1E2` | 8 | The helmet, armor and armlet worn, as e (below). Nothing: 0, 21 or 42 (an armlet slot never used reads 0) | equipping and taking off |
| `$CC24` / `$CC30` / `$CC3C` | 12 each | The helmets, armor and armlets carried: e, with who wears it in bits 6-7 (1 the boy, 2 the girl, 3 the sprite, 0 no one); `FF` none. The twelfth is `FE` at every state seen (an end?). Until Dec 3 this said "`| 0x40` while worn": the boy's only | equipping; Dec 3 (Dual 0.20): four saves against each hero's +`$1E0`-`$1E2` |

- **The game's ids:** `0x48 + e` the equipment (e 1-20 the helmets, 22-41 the armor, 43-62 the armlets; 0, 21, 42 stand
  for nothing), `0x88 + n` item n (the bag's numbering, `$CC48`). A shop's list holds codes, up to 12, `FF` ending them:
  the id is the code - `0x33` below `0xBA`, else the code - `0x32` (`$D0:D45D`).
- **Names:** one zero-ended list from `0xA9E0E`, by id - `0x48`: Bare Head, the 20 helmets, a stand-in, the 20 armor, a
  stand-in ("Nothing"), the 20 armlets, an empty one, then the 11 items (the item list at `0xAA0EB` is its tail).
- **The equipment's records:** `0x103ED0 + 10 e`: +1 defense, +2 evade %, +3 magic defense, +4 the hidden value
  (to +`$1A7`), +5 who can wear it (bit 7 the boy, 6 the girl, 5 the sprite; `$C0:7A02`); +0, +7, +8 not known. Each
  value is what wearing it adds: the Bandanna on the boy gave 2, 23, 2 (and 23 hidden), the Overalls taken off took
  3, 37, 1 (15), the Wristband gave 1, 15, 3 (37). Who can wear it equals the shop's own marks (OAM `$082C`, `$0830`,
  `$0834`) for nine pieces.
- **Prices:** the word at `0x18FBB4 + 2 e` (equipment) or `0x18FB9C + 2 n` (items); doubled at Neko's to buy; to sell,
  the price / 3 (rounded down) x 2, never doubled. All 20 prices to buy and three to sell equal the game's window.
- **The page while a shop is open:** in the ring `$D9` = `0x81`, `$D0` = 1; at the buy/sell question both `0x81`; `$E4` /
  `$E6` 1 / `0x0F`. So the page is quiet, and the shop card is drawn over the quiet screen, as FOUND is. It reads `$1800`
  (96 bytes) and `$19D0` (16) while `$7D` = 1, and each character's +`$180` read is 99 bytes (to +`$1E2`).
- **Tests:** `..\som-dual\tests\make_shop_states.py` makes the states (`~/som-work/states/shop`), `shopcheck.py` checks
  the card.
- **To sell (Dec 27, by the buttons):** R at the keeper's question moves to the second answer, B opens the ring. It opens at the items; Down goes on to
  the armlets, the armor and the helmets. Place 0 is what the leader wears, L adds 1. What somebody wears can be sold too. B asks the price, B sells, B
  takes his thanks, and the ring is built again at place 0.
- **Eleven pieces of a kind are the most a party can carry** (the twelfth byte stays `FE`). With eleven helmets, armors or armlets nothing more of that
  kind can be bought: no gold goes and nothing changes. A bag nobody sells from is full by about Kakkara.
- **Two rooms on one map (Dec 28):** Tasnica's shop is on map `025`, but its room is reached only from the castle's yard, `01A` (10,9), door 749, which lands at
  (32,91) beside the keeper. The castle's own door to `025`, `024` (38,10), lands at (8,91) in another room of the same map.
- **Not known yet:** the hidden value; which map holds each of the shops 0-15.

### Ring icons (Dec 3, for the shop card's icons: Dual 0.18, Link 0.14)
Every ring draws its icons the same way, from the ROM (found by reading the ring's sprites back from OAM, video memory
and CGRAM on the driver, and `dis65.py` on `$D0:CF87`, which fills a shop's ring):
- **The pair:** a thing's icon k and palette p are a byte pair in the table at `0x18FD60`: weapon kind w at forge level L at
  `0x18FDE2 + 2 (9 w + L)`, equipment e at `0x18FE72 + 2 e`, item n at `0x18FEF0 + 2 n` (157 + n and 133 + n; the
  Barrel 167, 149). A near-copy at `0x1281E2` differs in places and is not what the game reads.
- **The tiles:** icon k at `0x128400 + 96 k`, four 8 x 8 tiles (top left, top right, bottom left, bottom right), three
  bytes a row; the three bits give code 7 clear, codes 1-5 a colour. (The chest card's `0x12BEE0 + 96 n` is k = 157 + n.)
- **The colours:** five BGR555 words at `0x12C900 + 10 p` (the chest card's `0x12CE32 + 10 s` is p = 133 + s).
- **In WRAM:** a ring place's pair at `$1880 + 2 place`, its word at `$18A0 + 2 place`. **Bit 14 of the word draws it grey**:
  the game's `$D0:CBB0` (`AND #$4000`, then `LDA $D0:CBCC,X`) takes the five colours from the grey ramp at `0x10CBCC`
  (`5294 4210 35AD 294A 1084`) instead. At Watts's that bit marks a weapon with no orb to forge it with.
- **On the screen:** 16 x 16 sprites in the OAM buffer (`$0800`, high table `$0A00`), priority 3, palettes 4-7 (each holds
  three icons' five colours, at 1-5, 6-10, 11-15), tiles from video memory byte `$C000`.
- **Checked:** every item, every piece of equipment and every weapon at every level equals the game's sprite pixel for
  pixel; `shopcheck.py` checks the card's icon against the ring's sprite at every place it turns to, grey ones too.

### Watts's forge (Dec 3, Dual 0.18 / Link 0.14)
The same ring code, `$1847` = 3, `$185B` = `0x9C` (Watts). Reached on the driver with `warp.py`: the Dwarven Village's
forge (map `0x126`, from `5_Gaias_Navel_s3`) and Northtown's (map `0x07E`, from `11_Empire_s3`); states
`~/som-work/states/shop/watts_*.st`.

| WRAM | Size | What | How |
|---|---|---|---|
| `$19D3` | 8 | The weapon at the top: 9 x kind + its level now (0-8) | live |
| `$1843` / `$1842` | 8 | Its kind and its level | live |
| `$180A` / `$180B` | 8 | The place and the count, as in a shop. The ring holds each kind owned, in kind order from `$182E` | live |
| `$182E` | 8 | The kind the ring starts at: 0 when it opens, the kind forged after a forge (the ring is built again from it, so the places' words move round) | live (a forge on the driver) |
| `$18A0 + 2 place` | 16 | Bit 14: no orb to forge it with (the icon grey) | live, code |
| `$CC54 + w` | 8 | The weapon kind: `FF` not owned; bits 6-7 who holds it (1 the boy, 2 the girl, 3 the sprite, 0 nobody); bits 0-5 its level | live |

- **Can he forge it (`$C0:7B95`, in the game's order):** fewer than 8 orbs used for the kind (`$CFB0 + w`), fewer used
  than found (`$CFB8 + w`), then the gold (`$CC6A`, 3 bytes) at least the price. **The gold is checked only after
  "Okay?"**: the ring's window doesn't say.
- **The price:** the word at `0x18FCFB + 2 level`: 200, 400, 800, 1600, 3000, 6500, 12500, 25000; `FFFF` at level 8.
  Not doubled anywhere.
- **The window:** the name, `→N` (N the level after the forge) or `→...` when there's no orb (and at level 8), and the
  price (none at level 8).
- **The names:** 72 zero-ended, from `0xA9ADB`, by 9 kind + level (`SPIKE KNUCKLE` ... `DAEDALUS LANCE`, in capitals); the
  list runs into the equipment's at `0xA9E0E`.
- **A forge** (B, "Okay?" B, his line B): `$CFB0 + w` and `$CC54 + w` up 1, the gold down by the price, the holder's
  +`$1E8` up 1. The ring stays open throughout (`$7D` = 1), and the page stays quiet (`$D9` `0x81`/`0x82`, `$D0` = 1).
- **Where he stands (species `9C`; the maps' records, Dec 27; square, and the flag that has to be in the range):** `037` (28,20) `20` 0-2; `03B` Moogle
  Village (28,27) `20` 3-F; `047` the Lost Continent's refuge (18,65) `47` 0; `059` Kakkara (37,15); `07D` Gold City (13,50) `37` 0-E; `07E` Northtown (59,11)
  `33` 0-E; `126` Dwarf Village (9,14) `14` 0-E; `12A` Todo Village (14,9); `150` Matango's castle (10,11); `156` Mandala (16,12) `3E` 0-E.
- **Tests:** `shopcheck.py` turns his ring all the way round at four states and forges the sword once.

## The field engine (the Dual's widescreen and MAP)
| WRAM | What | How |
|---|---|---|
| `$00A8`/`$00AA` | Layer 1 camera, world pixels | code; live |
| `$00AC`/`$00AE` | Layer 2 camera | code; live |
| `$00B0`/`$00B2`, `$00B4`/`$00B6` | The scroll registers' copies for layers 1 and 2. **Not the cameras**: the offset is set when a map loads | code; live |
| `$00C0`/`$00C2`, `$00C4`/`$00C6` | Map width and height in pixels, layers 1 and 2 | code; live |
| `$00C8`, `$00CA` | Where each layer's map starts in bank `$7F` (layer 2 normally `$4000`) | code; live |
| `$7F:0000+` | The maps: one byte a 16 x 16 metatile, 128 bytes a row; they wrap at the map's size | code; live (the bands drawn from them match the game) |
| `$7F:C000`, `$7F:C800` | Each layer's metatiles: 4 tile words each (TL, TR, BL, BR), 8 bytes | code; live |
| `$7F:B800`, `$7F:BC00` | What each metatile is to walk on, layers 1 and 2: 4 bytes each ("Squares, walls and doors", below) | code; live |
| `$0800-$0A1F` | The OAM buffer the sprite builders fill | code |

| VRAM (word) | What | How |
|---|---|---|
| `$0000-$37FF` | BG1 and BG2's 4bpp tiles, 0-`$37F` (`$3600-$37FF` the animated strip) | code (below); live |
| `$5000` | BG1 tile map, 64 x 32 (two pages) | live |
| `$3800` | BG2 tile map, 64 x 32 | live |
| `$5800` | BG3 (HUD, windows), 32 x 32 | live, decomp |

| WRAM | What | Used by | How |
|---|---|---|---|
| `$0021`, `$0022`, `$0023` | TM, TS and CGADSUB as the map set them, by its blend number (header byte 4, the low 6 bits; number `0A`'s three bytes, `17 02 10`, are at `$C8:01A3`: every sprite of palettes 4 to 7 gets layer 2's colour added; only map `0EC`, the Mana Tree's last scene, has it) (`$C1:FF81`, `$C2:AAC7`; written to the PPU only at a load; CGWSEL is 2 and the fixed colour 0 there) | The Link's MAP (the Dual reads the line's own registers, `io()`) | code; live (equal to `io(100)` at all 41 test states) |
| `$0090` | Bit 6: the strip animates (set at a load when the set's byte 0 has bit 7); bit 7: a copy is waiting for the NMI | The Link's MAP | code (`$C1:B0EC`, `$C1:B033`, `$C0:C304`) |
| `$0092`, `$0096` | The strip's copy waiting: source in bank `$DC`, VRAM word | — | code |
| `$009A` | Low nibble: how many tile slots; bit 7: copies waiting | The Link's MAP | code (`$C1:BFE0`, `$C0:C337`) |
| `$7F:8000 + 8 k` | The strip's slots (k 0-7): +0 mode (bits 7, 6), +1 counter, +2 the first frame in `$DC` (bit 15 set: the slot is on), +4 VRAM word, +6 the frame now (0-`$1FF` in `$80` steps; mode `$40` instead runs the counter 0-5 as frames 0 1 2 3 2 1). One slot moves on a frame (`$F4 & 7`) | The Link's MAP | code (`$C1:B052`); live |
| `$7F:8200 + 16 i` | Tile slots: +0 copy this frame, +1 kind (0, 1, 6, 7: 32 bytes; 4, 5, 8, 9, C, E, F: 64 bytes; 2, 3, A, B, D: tile map words instead), +2 the first frame (bank `$7F`), +4 the frame now, +6 VRAM word, +8 timer, +9 its reload. The frames themselves are in bank `$7F` | The Link's MAP | code (`$C1:BFE0`, `$C1:C026`); live |

### Squares, walls and doors (Dec 24, the driver; Dual 0.64: SHADOWS at doors)
Used by the Dual's shadows (`..\som-dual\native\somgfx.inc`, `gfxSquare`, `gfxGround`). The code: `$C0:D74F`-`$D8C5`,
`$C1:B729`-`$BEF6`.
- **Which square a figure is on:** the metatile at (place on the map >> 4) in the layer they walk on, a record's +`$00B` bit 7
  (0 layer 1, 1 layer 2); its bits 0-1 are their floor level.
- **The metatile's 4 bytes** (`$7F:B800 + 4 c`, layer 2 `$7F:BC00 + 4 c`): byte 0 bits 0-2 are 3 for a wall, 1 or 2 for a floor of
  that level (a walker of another level is stopped), 0 for either; byte 1 has flags at `$10` and `$40`; byte 2 bits 0-2 are 4-7 on
  the slanted walls. A wall stops who comes from the side in its lower half only, so feet can stand up to 8 px into its top.
- **`$004D`:** metatiles from this number up set something off, a door or an event (`$C0` less the map header's byte 3 & 3).
- **A door taken:** `$00E7`, the light the picture is going to, falls to 0 in that frame, the map's number changes, and the game
  walks the party on by itself, while the old room's squares stay in memory until the dark (56-58 frames). Of 220 doors walked, 43
  open as they are taken: the closed door's lower squares become `$B3` (the right half `$B7`) and the wall over them `$B2` (`$B6`),
  and the party walks up one square past the door's foot, out of sight behind the lintel. The other 177 change nothing.
- **Those four numbers are ordinary floor on many maps** (77 have one on layer 1, 23 on layer 2). `$B2` right over `$B3` with no door
  taken is only on 075 and 13a, and on 11a and 1c1, whose doors always stand open.
- **Only going up is anybody hidden by a wall:** all 7,011 looks at a hero on a door's or a wall's square there had them facing up
  (+`$010` = 0). Sideways and down they stay in plain sight, over squares marked as wall too.
- Three ways out have no dark at all: 05e to 061, 044 to 058, 0aa to 090.

### Where the party can walk (Dec 26, the code and the driver; the story hint: Dual 0.67 / Link 0.41)
The code: `$01:B93E`, `$01:BBE3`, `$01:BC37`-`$BD15`, `$C0:D74F`-`$D88F`, `$C0:D65D`-`$D6B0`. Three programs hold these rules, each written on its
own: the page's `hint.js` (`flood`), `..\som-dual\tools\re\ways\` (which writes `ways.js`) and the test player (`..\som-dual\tests\hintplay.py`,
`Ground`). `..\som-dual\tests\hint_flood.py` holds the first against the second on every map.
- **The walker** is a box, 7 px each side and 4 px up and down of their place. Beside walls they come to rest 4 px under a square's top, 8 to 10
  above its foot, 6 from its left edge and 8 from its right.
- **Byte 0, bits 0-2:** 3 a wall; 1 or 2 a floor of that level (whoever is on the other is stopped, whoever comes takes it); 0 either, and the
  level becomes 0; 4 to 7 open, and the walker keeps the level they had.
- **Byte 0, bit 3:** the middle of the walker stepping on it passes with no wall test and changes layer once (+`$00B` bit 7), at level 0.
- **Byte 1:** `$10` sends the party back the way they came (the ways out of small rooms) and stops monsters, and everybody during a scene;
  `$40` lets allies onto squares that set something off.
- **Byte 2, high nibble 1:** a slanting wall, by its low 3 bits: 4 open at the top and right, 5 at the left and foot, 6 at the right and foot,
  7 at the left and top. The leader slides along it. **`$C`:** can be cut or broken away, the low nibble by which weapons (the bushes and tall grass:
  sword or axe, never the whip; whoever stands in one, as by door `38F`, has to cut it before they can leave it). The nibble: 1 the sword, 2 the axe,
  3 either; the stone spikes in the Palace of Darkness (`172`) are 2. **`$F`:** a switch or
  a lever in the wall: struck, it starts event `byte 3 << 4 | byte 2 & 15`.
- **Byte 2, high nibble 2, 3, 4, D** work through the walker's own copy (`$C0:D8B3` puts the square's bytes 2 and 3 in +`$048` and +`$049`; `$C0:D2E0`-`$D479`
  reads them every frame, before the walk, unless +`$060` or +`$01C` is set). **2, stairs** (223 maps): 4 of every 8 frames' step is stopped; with bit 1 set,
  walking left or right goes up or down as well. **3, a current:** low 2 bits the way (0 up, 1 down, 2 left, 3 right), bits 2-3 plus 1 its speed in
  pixels a frame, added to the walker's own step (`$C0:D3DD`-`$D448`). **4** a sound. **D** an event of the square's own; no square in reach has one.
  - The party walks 2 px a frame, so quicksand (`$34`-`$37`: 2) stops a walk against it and running gets out, and a **waterfall (`$38`-`$3B`: 3) can't be
    climbed**, walking or running: 0 px a frame either way (measured on `1B0`). It can be crossed sideways and gone down. The current is that of the square
    the walker stands on, so what is impossible is a step out of a fall against it. 27 maps have currents, five have falls that cut a way off:
    `02A`, `02B`, `146`, `1B0` and `1B1`.
  - **Nor into one (Dec 27, played):** nobody gets into a square of a 3 or 4 px current against its run either, and crossing one carries the walker a square
    along with it. That shuts one more way: on `061`, the Kakkara Desert, the quicksand under the north way out runs down at 3 px, so on foot nobody comes to
    `060`, where the ferry is; Flammie lands there. Until then all three programs led that way.
  - **A strip that runs against the way** (the lost city, `02A`, columns 14-15) stops a walk for good; one held run gets down it in 2.3 s. A run can't be steered.
  - **Landed in one (Dec 28):** in the Ice Country, `045`, the way in puts the party down in quicksand at (23,28): walking stands still there, running gets out.
- **A square that sets something off counts only on the walker's own layer,** and only if it is no wall and the walker is a person's hero. On
  a field or dungeon map layer 2 is often blank, which reads as open floor everywhere; in the house maps (`101`, `102`, `105`, `107`, `118`,
  `12A`, `14F`, `156`) and the fog rooms it is the other way round.
  - **When it goes off:** the square's value goes to +`$04B` and +`$04C` as the hero comes onto it (`$C0:D682`; +`$04C` keeps it from going off again until they
    have stood on another), and `$C0:B63C` starts it in the next frame, once nothing else runs (`$D0`) and the hero is on the ground (+`$045`, the height, 0).
  - **The seven Mana Seeds' rooms** (`078`, `111`, `114`, `15D`, `15F`, `177`, `1AF`) have the way out's value once more at (16,16), on layer 2,
    where the light beside the seed is. It does nothing. MAP marked it as a way out and the hint's arrow went for it until Dual 0.66 / Link 0.40.
- **Doors that slide open** (`075`, `076`, `0F0`, `109`, `138`, `139`, `13A`, `168`): a floor switch in front of them opens them, and the switch's own
  squares are walls from then on.
- **The map goes on over its edges** (`$C0:D8D6`, a compare with the map's size and a subtraction; Dec 27): who walks off the top comes in at the foot. It matters
  on one map, `170`, the Palace of Darkness' entry hall: the two outer ropes go up past the top edge and come out at the foot of the picture, on the
  roof, and that roof is the only way from the right wing to the left one. All three programs take the edge for a wall there.
- **Only the five maps with waterfalls have one-way ground** (above): from the top of a fall its foot is in reach, from the foot not the top. On every
  other map two doors reach the same squares or none in common (Dec 26, every map from every door; the four springs below apart).

- **Pillars a weapon breaks (Dec 28, on `0F8`, the Mana Fortress's first floor):** metatile 122, walk bytes `23 00 C8 7B`; its byte 3 is the metatile it turns into at a blow: 122, 123, 124, 125 = open floor. Three blows of the sword or the axe; no other weapon does anything. They stay open, but the
  floor switch between them, (45,90), event `6F0`, puts all of them back.

### Ways off a map, and across it (Dec 26, the code and the driver)
- **A map's words:** the lists of "Checked here on Nov 30", below. Word `0x6D8` is a whip post, `0x780` and `0x781` the two ends of a rope,
  `0x6F0`-`0x6F3` floor switches for flags `A4`-`A7` (0 to 1 and back; F stays).
- **Back out of a small room:** every door first saves the place left at `$CD00` (the map at `$CD08`) and copies it to `$CE00`. So `$CE08` is the map
  a square with byte 1 `$10` leads back to, and `$010E` the door record that brought the party. 39 maps have only that way out.
- **A door record's byte 3** is how the party walks in. From the record's square, in squares: `81` 2.4 down, `84` 3.3 down, `8B` 1.5 up, `A2` 2.6 up,
  `AC` 1.5 down, `C3` 3.5 left, `CF` 1 right and 1.5 down, `E4` 3.5 right; the others stay. **They stop where the floor does:** all 1,003 doors in use taken
  in the running game (Dec 26) end on the ground this gives, among them `3EA`, on a ledge of `19F` two squares deep. At `191` (into `0E4`, Todo Village) they
  come in from the map's left edge instead, (8,31) to (11,31), on the same ground.
- **Flammie's landings** (`0x067780`, 3 bytes each, read at `$C0:822B`) are laid out as door records are, but byte 2 is kept whole: the layer is its
  bit 0. Only landing `92` (Matango's courtyard) is on layer 2.
- **The cannons:** event command `1D n`; the flight at `0x067C80 + 4n` is its start and end, x and y in 16ths of a cell of the world.
- **Whip posts:** the leader stands on the post's own square with the whip in hand (its event sets flag `03`), then swings toward the other. The
  swing takes the party 5 squares right, down or up, or 6 to the left, along the post's own row or column, wherever the other post is. The pairs lie 4 to 7
  squares apart one way and at most 1 the other. Only the one on `17A` at (24,24) has no partner.
  - **The whip needs a post to strike** (Dec 27): a square with byte 2 `$F` and byte 3 `6F` (its event, `6F8`), in line with the square stood on, on the far side.
    On `1A1`, the Grand Palace's fourth floor, the one for the way down on the right stands at (29,34) only once the seventh orb is lit (flag `EE`; until
    then the square is plain floor), so until then nobody gets down there. The left pair, (18,30) and (19,34), has both from the start.
    **Every crossing of every map in every state was looked at for its post (Dec 28: 370, of them 58 different):** it stands exactly 4 squares from the
    square stood on, straight along that square's row or column (3 from (28,27) on `19E`, whose pair lies 7 apart: the one post is at (25,27)). Only
    two lack theirs at first: this one, and (12,11) > (16,10) on `172`, the Palace of Darkness, while flag `38` is 0.
  - A light tap on the d-pad (2 frames) turns the leader on the post. It moves them 2 to 4 px, so from a square's edge it is a step off it (Dec 28):
    stand well inside the square first.
  - The picture's edges count: a scene gathers the party before the crossing ("Everybody to the leader", below).
- **Springs:** object `D3`, event `6F9` (it starts as they walk into it). Walked into from the one side it works from, it throws all three 5.3 squares, over what
  can't be walked, and not back; no weapon is needed. The way is the top two bits of the record's byte 4: 1 up, 2 right, 3 left. There are four: `010` (29,85) up,
  only while flag `0A` is 0; `1B0` (10,20) up, from (10,21) to (10,15), the way through the tunnels; `17A` (11,23) right and (15,24) left, facing each other.
- **Ropes:** up from one end or down from the other, always 15 squares. On `159` (48 squares high) the rope at the top goes on at the foot of the map: up from
  (20,5) to (20,39), where a chest is.
- **Pieces that come and go** (bridges, doors, stairs, rubble): `0x085000 + 2 x map` lists them, some only while a flag is in a range. 67 maps have such
  pieces; which flags, and which squares hang together in each state, are in `page/ways.js` (`STATES`).
- **Stairs that turn the party back (Dec 28, played):** the Empire's top floor, `186`: the stairs straight ahead walk them down again (byte 1 `$10`), though every square of
  them is in reach. The switch step 61 asks for is reached by the doorway on the right, (22,17). The squares: (17,17) event `529`, (19,19) and (20,19)
  event `52B`, while flag `35` is under 3; the way round, (22,17) event `52A`, goes by door `357` to (11,26), and (12,26), event `52C`, by door `359`.
  Besides the sword's room of the opening (`080`) no other map has such squares.
- **Squares that shut the way on as they are stepped on:** only in the Ice Palace's hall (`160`). The plate on the carpet, (19,24), sets flag `55` to 1 and the
  door ahead opens; the two squares before it, (19,23) and (20,23), the only way there, set it back to 0. The switch in the right wing, (25,16), sets it to 2,
  and the door stays open. The one in the left wing, (14,16), calls a monster and changes nothing.
- **A floor switch, frame by frame** (map `08B`): control goes in frame 3, the flag changes in 6, the map in memory in 16-20, control comes back in 42.
- **After a door** the map's number changes at once, and the party walks in with control still taken for 0.4 to 0.9 s. On the Upper Land's seasons the game
  writes flag `54` only at the end of that.
- **`$E1`, a door being taken** (measured at eight doors): in the frame a door is taken the game writes `$DC` (the new map), `$DE`/`$DF` (where they land) and `$E0`
  (the record's byte 3). In the next frame `$E1` is no longer 0 (1, 2, 3 or `0B`, the way they walk), and it is 0 again when the party has walked in. At an
  ordinary door the picture begins to go dark in that same frame. **A way out at a map's edge that is a door record alone** (`044` to `058`, `05E` to `061`, `0AA` to
  `090`, `091` to `090`, `053` to `04C`) takes no control (`$D0` 0, `$D9` bit 7 clear): the number changes at once, the party walks off by itself, and it goes dark
  only 31 to 43 frames later, the old ground still in memory till then. Until Dual 0.66 / Link 0.40 the page took that for a load made elsewhere after a
  quarter of a second: MAP drew the new place's ways out on the old ground, and the Link went quiet for a second and a half.

### Everybody to the leader (Dec 27, the code and the driver; Dual 0.68)
- The event command **03** (`$C1:E9FB`) gathers the party: `$4E` = `$D0` = `$80`, and the others walk to the leader, through walls. Before every whip crossing, many switches, most bosses.
- **Its end** (`$C0:F02E`-`$F086`, every frame): `$D5` is the leader (0, 2, 4). Each other hero whose +`$00` is set without bit 7 must have the leader's very +`$02` and +`$04`; one a person plays (+`$2C`) is left out unless `$F1` has bit 7. Then `$4E` = 0, and the
  leader's +`$10`, +`$0B` and +`$8E` go to all three. The wait state of `$D0` = `$80` (`$C1:F2E9`) goes on once `$4E` is 0. `$C0:B9DF` sets `$4E` to `$80` as well.
- **It never ends when somebody can't come:** an ally's step that would end outside the box (x 56-199, y 72-175) is taken back, by unsigned compares. An ally above or left of the picture has no step in; from under it and from the right they come. A leader outside the box can't be reached at all. Copying the leader's x and y to the others is enough: the scene goes on at the next frame.

### Events (Dec 26, the code and the driver)
- **The interpreter:** `$C1:E8D3`, its table `$C1:E922`. `00` ends the whole event, even inside a call; `02` comes back from a call; `10`-`17` go to,
  `20`-`27` call; `30 f v`, `29 f`, `2A f` set, add and take one; `36`/`37` give and take gold (flag `0F` when short); `18`-`1B` a door by its record;
  `1C n` up on Flammie; `1D n` a cannon; `1E n` gives a thing. A check that fails (`42`, `38`, `3B`, `3C`, `49`-`4E`) skips the next 2 bytes.
  `42 f lh` goes on only while flag f is in l to h. `0A` draws the map again, `31 0k ..` walks a hero, `30 FA n` opens shop n and `30 F9 n` inn n (Dec 27).
- **`06`** (`$C1:EA43`: `$F1` bit 7 on, `JSL $02:B053`) waits until nobody's +`$60` is set: until no hero has a spell on the way (`20`) or at work (`80`, `C0`, `E0`; `40` on them).
  - **How a spell goes:** the ring's last press (`$C1:88C7`, for a hero `$C1:8918`) puts +`$60` = `20`, +`$1C` = `40` (the casting pose), +`$11` = `94`, +`$30` = `FF`. Refused with `$F1` bit 7 on, with +`$60` set, or while an event runs for the one who set it off (`$D0`, `$D4`). 62 frames on, the pose's script begins the show (`$C1:8707`): +`$60` = `80` and the MP taken, or, with `$F1` bit 7 on, the spell dropped.
  - **The game's own count for a spell that never comes** (`$C0:3A99`): in the field, while +`$60` is `20`, +`$1FC` goes up about every 5 frames, and at `40` both are cleared. It stands still in a scene.
  - **The freeze after a boss (Dec 28), the original's own:** a scene that begins in those 62 frames takes the pose away (+`$1C` and +`$11` 0). Nothing begins the spell any more and nothing drops it, and `06` waits for ever. In all 35 boss rooms whose end has such a scene, Cure Water sent 5 to 50 frames before it froze the game every time; three rooms have none (`115`, `169`, `1AE`). In play: 40 to 80 frames after the Thunder Gigas fell. **Only a scene the game starts by itself does it:** 97 events hold an `06`, but no trigger's square fires while a spell is on its way (24 squares on 14 maps, each of which fires without one), and a talk begins only once the spell is over. Dual 0.72's BUG FIXES has the wait drop such a spell (below).
- **`49`-`4E i off v`** (`$C1:F1F1`): a byte at +`$100` + off of an actor's record against v: at least, at most, any bit, the OR, not equal, equal. i is 0 for
  the one who set it off, else the slot + 1. So the plants in the Haunted Forest want the axe in hand (+`$1E4` = 2), the posts the whip (4), and the ways out of the Moogle
  Village change nothing until its three monsters are gone. **So does the way out of the last room of the Test of Courage, `048` (Dec 28),** until its three shadows are
  beaten; there the question stands in event `4E5`, which the way out's own event (`3DF`) goes to: the only way off a map in the game that asks one event further on.
- **`$C1:E77B`** starts whatever a number names: under `0x800` an event, `0x800` on a door record, `0xC00` on Flammie, `0xD00` on a cannon.
- **How a person's or a thing's event starts** (an object record's byte 7, high nibble): 0 a boss's fall or magic on an orb, 1 a touch, 2 walking into them,
  3 as 1 (the stove, the springs), 4 and 12 talking (B, from the square beside them, facing them), 5 the soldiers who open cells and some of
  the seeds, 6 pulling or touching (the sword, the other seeds).
- **A text waits for a button** only while `$A160` is 1 (Dec 27). Y turns a page as B does.
- **A question waits** while `$A170` is `5A` (`59`: one is coming up). `$A200` is its cursor (0 the first answer); L and R move it, B takes it, Y backs out.
- **Crystal Orbs (object `55`):** a spell that hits one leaves its number in the orb's +`$181`. Events `350`-`357` (Gnome, Undine, Sylphid, Salamando, Lumina,
  Shade, Luna, Dryad) turn the spirit's own three into 1, 2 or 3 in flag `98`-`9F`, anything else into 0, and the orb's event asks for one of them. The Analyzer
  (`17`) makes it say which spirit it wants. Every spell cast at every orb of the story (Dec 26): one works, always the same.

  | Map | Where | The one spell | Its number |
  |---|---|---|---|
  | `123` | the lava cave in the Dwarf Village | Freeze | `06` |
  | `029` | the Upper Land, before Matango | Air Blast | `12` |
  | `133` | the cave behind Matango | Earth Slide | `00` |
  | `15C` | the Fire Palace's basement (the fire on the way up) | Exploder | `0D` |
  | `159` | the Fire Palace's second floor | Fireball | `0C` |
  | `0F0` | the Fire Palace's torch room | Freeze | `06` |
  | `023` | the Moon Palace | Lucent Beam | `28` |
  | `1A4`-`1A9` | the Grand Palace's six side rooms | any of the spirit's own three (Lumina: Lucent Beam) | |
  | `1AA` | the Grand Palace's seventh room, from the fourth floor (`1A1`) by its left posts and the door at (10,36) | Luna's (tried: Lunar Magic) | |

  The spells' names, in capitals, by their number: ROM `0x0A98E1`, zero-ended.
- **Two scenes end in the air:** after Geshtar (`064`, event `532`) and after the Tree Palace's seed (`1AF`, `4B5`/`4B6`) the party is on Flammie at once.
  After the Hexas (`1A2`) a long scene has them on him (`$0105` = `4B`) with the map still `1A2` (Dec 27).
- **What is struck:** a swing (`$C1:D293`-`$D424`) tests the point where the weapon is now, a shot (`$C2:C183`-`$C1D0`) the square that stops it; both only for a
  person's hero. Measured with every weapon at every switch of the story: from one or two squares off in a straight line, the whip only from the third; a skull
  high on a wall (Gaia's Navel) from the third square straight below, not with the gloves. The two in `1B1` are on layer 2: from beside them, facing the wall.
  **They stand beside falling water (Dec 27),** (44,38) left of one fall and (21,43) right of the other: nobody can stand there. In at the top on the switch's own
  side ((49,15) and (21,24)), down along the wall leaning on it, and the button as they pass. From the wrong bank, (9,18), the water ends in a nook at (10,30).
- **A lift before a monster (Dec 27):** on `1AE`, the Tree Palace's entry hall, the party comes in on a ledge at the right and the monster stands across a gap at
  (23,25). The floor switch at (32,38) (event `4C5`) takes them down to it. The way there is the Grand Palace's fourth floor, open once all four of its switches
  are struck (flags `48`, `49`, then `44`) and the seventh orb is lit (`EE`). **The Tree Palace's own front door (`3D7`, from the Lost Continent) lets them into
  the same map, but only as far as (23,32), under the hall:** at step 83 (82 in 0.41) it is a dead end, and in 0.41 the page's way led there from outside.
  The lift's event raises flag `4C` and lowers it again before it ends, so the map stands as before and no table of its states shows the way: it is
  the only lift in the game that does so (Dec 28).
- **The Palace of Darkness' switches (Dec 27):** `172` (16,15) event `6B0` raises a whip post at (16,11); (18,8) `6B2`; `170` (24,10) `6B1` (flag `39`); `176` has
  `6B3` to `6B5`.
- **The weapon in hand:** +`$1E3` is its number (9 x kind + level, again at +`$1E8`); the game loads it (`$C0:EA41`, `$C0:48B4`) at a door from the 12 bytes at
  `0x101000 + 12 n`, whose first goes to +`$068` (0 gloves, 1 sword, 2 axe, 3 spear, 4 whip, 5 bow, 6 boomerang, 7 javelin) and +`$1E4`. Events ask +`$1E4`.
- **Flag `02`** is written by no event: the game's code sets it from `$E3` after a scene on the world map (`$C0:8CDA`; bit 7, the Lost Continent risen: 2; bit 6, the
  Mana Fortress flying: 1) and back at a load (`$C2:AA50`).
- **The Flammie Drum** works on maps whose header byte 4 has bit 7 (`$C0:7291`), the Magic Rope where it has bit 6.
- **On Flammie** (`$0105` = `4B`): place `$FA`/`$FC`, heading `$F6` (0-1023, 0 north, more is to the left), height `$F8`. With the d-pad let go he hangs still; A climbs.
  **The Mana Fortress** (`$0128`/`$012A`, `$02:B10A`-`$B1EB`): he lands on it by himself after 348 frames beside it at height `B8` or more.

## The field's tiles (the Link's MAP, Dec 2)
The Link can't read video memory, so its MAP decodes the place's tiles from the ROM (`page/rom.js` `bgTiles`, `animate`;
in Python `..\som-dual\tools\re\bgtiles.py`). All from the game's code, read with `dis65.py` and the driver's watches.
- **The load:** `$C0:C45E` / `$C0:C481` read the map header (a pointer at `0x087000 + 2 x map`, bank `$C8`): byte 0 to `$1C`
  (the graphics set), byte 1 to `$1B` (the palette, `0x0C8000 + 0xD2 x (byte & 0x7F)`, `$C1:F62D`). Then `$C1:F403`.
- **`$C1:F5CE`:** 8 x 128 bytes to VRAM word `$3600 + 64 k` from `$DC:((b & 0x3F) x 2 | 0x80) << 8`, b = `0x080441 + 2 tbl + k`,
  tbl = the byte at `0x080400 + $1C` (the whole byte, bit 7 included).
- **`$C1:F413`:** from VRAM word 0 on, the set's records: a pointer at `0x0CE27E + 2 x ($1C & 0x3F)` (bank `$CC`) to 3-byte
  records up to the next set's pointer. Each: a word and a count - 1. The word's top 3 bits are the kind, its low 13 the
  first tile in the kind's pool (`0x0CE270`, 3 bytes each: `$DF:E7E0`, `$DF:6000`, `$DC:0000`, `$DD:0000`):
  - 0-3: 2bpp tiles (16 bytes each), planes 2 and 3 filled with bit 14 and bit 13 (CPU writes; the start address's carry
    is lost in the game's own sum, `PHP`/`PLP` at `$C1:F52F`);
  - 4-5: 3bpp (24 bytes), plane 3 filled with bit 13;
  - 6: 4bpp, 32-byte units, by DMA;
  - 7: 4bpp, 64-byte units (pairs), by DMA.
  - Every set seen ends at byte `0x6C00`, just under the strip. One set's last record reads past the ROM's end (map 28,
    the Haunted Forest): the banks mirror, so the read wraps to the start.
- **The animation:** the strip's slots at `$7F:8000` (copied from `$DC` by the NMI at `$C0:C304`) and the tile slots at
  `$7F:8200` (from bank `$7F`, `$C0:C337`), above. Elinee's castle's torches are tile slots.
- **Checked** (`bgtiles.py --check`, Dec 2): at all 41 test states, three times 7 frames apart, tiles 0-`$35F` equal video
  memory, and with the slots from WRAM the animated ones too, but for a slot now and then that WRAM has moved on and the
  NMI hasn't copied yet (at most two slots, 6 tiles). `..\som-dual\tests\mapcheck.py --link` checks the page's own decode.

## The game's packed data, and the title logo (Dec 2, Dual 0.17 / Link 0.13)
The quiet screen's logo was cut from the title screen (the Dual's Java, 0.5), which the launcher's CONTINUE never shows.
Now both apps build it from the ROM (`page/rom.js` `unpack`, `titleLogo`).
- **The unpacker** (`$C1:4C40`): it copies a small routine to the direct page (on the stack) with two MVNs, one for
  literal runs (the source bank patched in) and one for back-references, and runs it there. Its writes go to WRAM
  directly, never through `$2180`; a write watch on the target shows PCs `$00:01DD` / `$00:01EC`.
- **A block:** byte 0 is h (0-5), byte 1 unused here, then the unpacked size, big-endian (2 bytes). Then, until that many
  bytes are out:
  - c < `0x80`: c + 1 bytes copied as they are;
  - c >= `0x80`: with the next byte n, distance = ((((c & 0x7F) & (0x1F >> h)) << 8) | n) + 1 and length =
    ((c & 0x7F) >> (5 - h)) + 3, copied a byte at a time from that far back (it may overlap itself).
  - h picks the mask from a table and is also added to a BNE's offset in the copied routine, skipping that many of five
    LSRs: so the split between length and distance changes per block.
- **The boot unpacks** (read watch on the ROM during the first 30 frames): `$C7:7C00` to WRAM `$8000`, `$C7:B480` to
  `$5000`, `$DC:F240` to `$2000`, `$DC:E800` to `$4000` (the title's BG tiles, also copied to VRAM 0), `$C7:C1C0` to
  `$4C00`. Each unpacked in Python equals the WRAM it filled, byte for byte.
- **The logo** (the title: mode 3, BG2 only, tiles at VRAM 0, the map at VRAM byte `$1000`, palette 0; it stands from
  frame 690 after power-on): 16 x 6 tiles from column 8, row 7 of the map, tiles from unpack(`0x1CE800`). The 96 tile
  numbers are in `rom.js LOGO_GRID` (read from the title's map; row 1 columns 4-8 are blank, `0x60`). Colours: unpack(
  `0x07B480`) at `0x11E + 2 i`, BGR555; the logo uses 8-14, and 14 is black (its outline).
- **Checked** (`..\som-dual\tests\logocheck.py`): the page's logo, in both apps' modes, equals the title's frame pixel for
  pixel (each colour within 1 of the 5-to-8-bit rounding; the frame's row 0 is the BG's line 1), and no lit pixel of the
  title lies outside it.

## The ROM: what the page and the menus decode
Nothing from it ships. The page reads the player's own copy through `Native.rom()`.

| File offset | What | Used by | How |
|---|---|---|---|
| `0x12DC00` | The dialogue and menu font, 1bpp, 8 x 12, 12 bytes a glyph, index = code - `0x80` | Page, menus, the touch pad | code: `$C0:1664` reads `$D2:DC00,X`; live (rendered and matched against the game's text). Two earlier guesses were a glyph off |
| `0x12D080 + 128 n` | The window frame's tiles for style n (corner, top, bottom, side), 2bpp | Page, menus | code: `$C0:09BA`-`$C0:09D5` |
| `0x127F00` | HUD tiles, 2bpp, 16 bytes each. The digits 0-9 and `/` are at `0x127F80` | Page (digits) | live (found uncompressed, matching VRAM) |
| `0x060E2` | The weapon kinds' names (Gloves ... Javelin), 8 zero-ended strings | Page (GEAR) | live (found by searching for the game's words) |
| `0x0AA0EB` | Item names, 11 | Page | live (decoded) |
| `0x0AA1CA` | Enemy names, 84, then the bosses after them (40) | Page (fight card) | live (decoded; the boss names follow the list) |
| `0x0AB3AC` | Flammie's map's place names, 33 | Not used: the page's names on Flammie are its own by map ("The world from Flammie") | live (decoded) |
| `0x0A9E0E` | Equipment names, 64 by e, then the items (`rom.js names().gear`; "Shops" above) | Page (the shop card, 0.13) | live (the shop's window names; until 0.13 read from `0xA9E0C`, two bytes early, and unused) |
| `0x103ED0 + 10 e` | The equipment's records: defense, evade, magic defense, who can wear it (`rom.js gearStats`) | Page (the shop card, 0.13) | live (equipping on the driver; "Shops" above) |
| `0x104B58 + 3 (L - 2)` | The experience level L needs in all, L 2-99 (`rom.js expFor`) | Page (the stats card, 0.22) | live (the STAT. screen's FOR NEXT LEVEL at six records; "The status screen" above) |
| `0x0A9ADB` | Weapon names, 72 by 9 kind + level (`rom.js names().weapons`; "Watts's forge" above) | Page (Watts's card, 0.14) | live (his window's names) |
| `0x18FCFB + 2 level` | Watts's price by the level now | Page (Watts's card, 0.14) | live (his window's prices, a forge's gold) |
| `0x18FD60` | Ring icon pairs (icon, palette): weapons `+0x82`, equipment `+0x112`, items `+0x190` ("Ring icons" above) | Page (the shop card, FOUND, 0.14) | code (`$D0:CF87`), live |
| `0x128400 + 96 k` | Ring icon tiles, 3bpp | Page (as above) | live (the ring's sprites) |
| `0x12C900 + 10 p` | Ring icon colours, 5 a palette | Page (as above) | live |
| `0x10CBCC` | The grey ramp for a ring place marked bit 14 | Page (Watts's card, 0.14) | code (`$D0:CBB0`), live |

**Text code:**
- `0x80` is a space.
- `0x81-0x9A` a-z, `0x9B-0xB4` A-Z, `0xB5-0xBE` 0-9.
- `0xBF-0xCA` are `. , / ' " " : - % ! & ?`.
- `0x00` ends a string.
- Source: rando, decomp; live (the page's names read right).

**Checked here on Nov 30** (from decomp and rando, now used by the Dual's tests):
- **Door records:** `0x083000 + 4n`. Byte 0 plus bit 0 of byte 1 is the target map, the rest of bytes 1 and 2 the arrival tile, and byte 3 the transition.
- **Trigger lists:** a pointer at `0x084000 + 2 x map`, in bank `$C8`. The entry event comes first when header byte 3 bit 2 is set; then words `0x800`-`0xBFF` are door n - `0x800`. The trigger tiles are map cells from the header's trigger base (`0xC0` - byte 3 & 3) up, in either layer.
- **Live:** `som-dual\tests\warp.py` reaches nine maps through them.
- **Object records** (people, chests, bosses; Dec 2, for the hint's arrow): after the map header's 8 bytes, 8 bytes each,
  up to the next map's header. +0 the flag and +1 its range (lo << 4 | hi: the record exists while lo <= flag <= hi), +2/+3
  the tile (& `0x7F`), +5 the object, +6/+7 the event word: & `0xFFF` the event, and the high nibble how it starts, 2 by
  walking into it, 4 by talking (B). Live (Dec 2): Potos's elder outside his house (record 2, nibble 2) started his scene
  when walked into with Up held; the old man on the south path (record 9, nibble 4)
  answered B. The others: "Events", above.
  - **+5 for a monster is its species** (the index at +`$180`; Dec 2, every map's records against the monsters that came
    out at the test states). 14 records hold a Crystal Orb (`$55`). None hold a Treasure Chest (`$56`): every chest in this
    game is a monster's drop. The page's LIVES HERE (0.9) lists the monster records present now, on this map first, then
    on the place's other maps.
- **Map sizes:** the first layer-1 piece in each map's placement list (`0x085000 + 2 x map`, `FE` then 5-byte records) sets the size. The piece pointer is at `0x0D0004 + 2 x id`, with the bank from the id. The piece's first two bytes give the width and height in 16-px tiles, (b >> 1) + 1.
  - Live: this matched the size in memory in all 10 test places; 493 maps have one.

**The map header and the field's 8 x 8 tiles:** checked from the code (Dec 2), in "The field's tiles" above.

**For later** (enemy weaknesses and more; from decomp and rando, not checked here):
- **16 x 16 tilesets:** a 24-bit pointer at `0x0B4000 + 3 x set`.
- **Palettes:** `0x0C8000 + 0xD2 x set` (the loader `$C1:F62D` agrees; the page reads the palette buffer instead).
- **Map pieces:** a pointer at `0x0D0004 + 2 x id`. The bank depends on the id.
- **A monster's record:** `0x101C00 + 29 x species` (settled in play, Dec 27). 0 the level, 1-2 HP, 4 strength, 8 evade, 9-10 defense, 11 magic evade, 12-13
  magic defense, 14 a kind of its own, **15 its element: magic of its own element does nothing to it, the opposite one hurts most.** The bits: `01` Gnome, `02` Sylphid,
  `04` Undine, `08` Salamando, `10` Shade, `20` Lumina, `40` Luna, `80` Dryad. Magic defense decides as much: at 403 (species 79 in the
  Test of Courage) and 500 (the Dread Slime) the party's spells do 1 or nothing, so only blows help (but he is weak to Shade: Dark Force takes 310 at Shade's level 3, 477 at 5, 1 at 0); at 0 (species 66) one spell is enough.
- **The bosses' records** (Dec 28, from the ROM, with the maps whose objects hold them; species, then the level and so on as the record has them). The element is byte
  15's: magic of its own does nothing, of the opposite one the most.

| Species | Map | Level | HP | Strength | Defense | Magic defense | Element |
|---|---|---|---|---|---|---|---|
| `57` | `104` | 3 | 150 | 8 | 0 | 0 | Gnome |
| `58` | `0A6` | 16 | 920 | 33 | 15 | 0 | Sylphid |
| `59` | `122` | 7 | 315 | 15 | 0 | 0 | Dryad |
| `5A` | `15B` | 30 | 1200 | 33 | 21 | 150 | Gnome |
| `5B` | `136` | 10 | 520 | 19 | 0 | 0 | Salamando |
| `5C` | `08F` | 18 | 950 | 28 | 12 | 15 | Undine |
| `5D` | `03C` | 20 | 720 | 31 | 0 | 105 | Sylphid |
| `5E` | `16C` | 29 | 1140 | 33 | 37 | 121 | Undine |
| `5F` | `1AE` | 56 | 1215 | 61 | 105 | 407 | Undine |
| `60` | `154` | 23 | 980 | 33 | 9 | 65 | - |
| `61` | `197` | 34 | 1180 | 30 | 33 | 81 | Shade |
| `62` | `198` | 35 | 2550 | 65 | 20 | 70 | Shade |
| `63` | `179` | 34 | 1220 | 39 | 15 | 95 | - |
| `64` | `064` | 37 | 1258 | 30 | 15 | 53 | - |
| `65` | `13D` | 17 | 900 | 13 | 11 | 61 | - |
| `66` | `077` | 44 | 2470 | 70 | 57 | 290 | Gnome |
| `68` | `04F` | 26 | 1100 | 24 | 13 | 161 | Dryad |
| `69` | `145` | 22 | 1330 | 29 | 0 | 81 | Gnome |
| `6A` | `1E9` | 41 | 3470 | 21 | 31 | 400 | Undine |
| `6B` | `06F` | 43 | 1980 | 38 | 53 | 250 | - |
| `6D` | `1B2` | 48 | 3382 | 66 | 90 | 400 | Undine |
| `6E` | `0EE` | 46 | 3016 | 55 | 15 | 97 | Dryad |
| `6F` | `1A2` | 57 | 3465 | 50 | 81 | 323 | - |
| `70` | `02E` | 52 | 1230 | 41 | 30 | 282 | - |
| `71` | `115`, `169` | 11 | 600 | 22 | 0 | 0 | Undine |
| `72` | `0ED` | 58 | 4327 | 61 | 117 | 323 | - |
| `73` | `0E6` | 63 | 2800 | 50 | 88 | 474 | Undine |
| `74` | `1EF` | 13 | 850 | 25 | 0 | 45 | Salamando |
| `75` | `0E7` | 65 | 3000 | 50 | 88 | 474 | Salamando |
| `76` | `0D5` | 64 | 2800 | 89 | 88 | 474 | Salamando |
| `77` | `0E8` | 67 | 3200 | 50 | 88 | 474 | Sylphid |
| `78` | `0F4` | 70 | 4200 | 81 | 100 | 323 | Shade |
| `79` | `0F5`, `0F6` | 72 | 6666 | 74 | 200 | 423 | Shade |
| `7B` | `0CC` | 61 | 3525 | 54 | 90 | 474 | Gnome |
| `7C` | `1E8` | 71 | 5000 | 46 | 200 | 500 | Lumina |
| `7D` | `0E2` | 66 | 4462 | 87 | 90 | 474 | Sylphid |
| `7F` | `0FD` | 73 | 9990 | 99 | 450 | 999 | Dryad |

- **A dragon off the picture waits (Dec 28, the driver):** the Pure Land's Red Dragon (`0E7`), flown out of the picture at the start of its fight, stayed on one spot there for as long
  as the leader stood still (400 s watched; the Dual's options on and off alike) and came back 2 s after they began to walk about.
  Beaten while it is off the picture, its end waits the same way.
- **The Aegagropilon (`6E`, the Tree Palace) by spell (Dec 28, one cast each from the same moment; the levels as the page shows them: Gnome 2, Undine 6, Salamando 5, Sylphid 4,
  Shade 1):** Freeze 322, Exploder 257, Acid Storm 256, Fireball 233, Air Blast 164, Thunderbolt 149, Gem Missile 109, Earth Slide 104, Dark Force 53, Evil Gate 1; the boy's blow
  91 to 96 at level 31. Its own blows take 160 to 270 HP, more than half of the girl's or the sprite's.
- **Three later bosses by spell (Dec 28, the same way, a party of levels 39 to 44):** the Hexas (`6F`): Fireball 84, Freeze 82, Thunderbolt 59, Acid Storm 12, the others 1. The
  Snow Dragon (`73`): Exploder 400, Fireball 333, the others 1. The Red Dragon (`75`): Freeze 400, Acid Storm 400, the others 1. (400 twice over may be a most the game allows.)

## The game's code the Dual changes (in memory, between frames, only after checking the bytes)
| File offset | Original | Dual | Why |
|---|---|---|---|
| `0x00D9E5` | `64 1E` (STZ `$1E`) | `EA EA` | ALLIES KEEP UP: the leader's step isn't cancelled horizontally when an ally would leave the screen's middle. Site from rando (FreeWalking); bytes checked |
| `0x00DA6B` | `64 1F` (STZ `$1F`) | `EA EA` | The same, vertically |
| `0x00E67F`, `0x00E686`, `0x00E837`, `0x00E83D`, `0x00E844` | `CMP #$0100` / `#$FFF0` / `#$0100` / `#$FFE0` / `#$0100` | widened by the band and the shift | Sprites in the wide picture (code; `som-dual\docs\widescreen.md`) |
| `0x0220A8`, `0x0220AE` | `ADC #$0020`, `SBC #$0120` | widened | A boss's parts in the wide picture (code) |
| `0x00447A`-`0x00447F` | `LDA $E18D,Y`, `CLC`, `ADC $E18D,X` (the start of the EXP award) | `JSL $CA:FF80`, `BRA $448C` | PLAYTEST CODES' EXP MULTIPLIER (Dual 0.49): the stub at `0x0AFF80` (bank `$CA`'s `FF` padding) adds the experience shifted ("Experience and drops") |
| `0x00428E` | `AND #$3F` (the drop roll) | `#$1F` / `#$0F` / `#$07` / `#$00` | PLAYTEST CODES' DROP MULTIPLIER (Dual 0.49) |

**The box an ally must stay in** is screen x `0x38`-`0xC7`, y `0x48`-`0xAF`. Its bounds are at `$C0:D962`, `$C0:D9E8`, `$C0:D9AE` and `$C0:DA34` (decomp).

## Changes tested for feasibility (Dec 3, `..\som-dual\tests\qolcheck.py`)
Ranks 11, 15, 16 and 20 of `..\Secret of Mana - what a companion can fix.md`: can they be done, and does anything break?
Each change was made to the ROM in memory on the driver (`rompoke`, the original bytes checked first) and played from
the same state with the same presses, with it and without. **Since Dual 0.25 the early swing's two, the ring's and the
chests' are built** as QUALITY OF LIFE's options, off by default (`..\som-dual\native\somqol.inc`),
and `qolcheck.py` sets them through the core as the app does. The
bug fixes (#20, the table after the next) are not built.

| File offset | Original | Change | What |
|---|---|---|---|
| `0x005383` | `46 89` (LSR `$89`) | `EA EA` | 11: an unready swing's damage halved a second time |
| `0x0050A0` | `F0` (BEQ) | `80` (BRA) | 11, a rebalance: an unready attacker's accuracy not halved |
| `0x006C7C`, `0x006CEE`, `0x006CFF` | `12` | `24` | 15: the ring's turn step (`$1824`, and the two checks that land a turn on an item) |
| `0x006C2F`, `0x006C3A` | `0A` | `14` | 15: the ring's radius growing (states 1, 2 and 6) |
| `0x006C45` | `F6 FF` | `EC FF` | 15: the radius shrinking to the ring's size (states 3 and 5) |
| `0x115FB8`, `0x11ED01`, `0x11EC84` | `83`, `8F`, `8F` | `FF` | 16: the lock-breaking animation's scripts end at once (on the character; from the side; from above or below) |

**The swing (11):**
- **The roll** (`$C0:505B`; Y the attacker, X the target): the attacker's accuracy (+`$197`, at most 99) is halved
  while its gauge isn't full (`$C0:509D`). It is then held against a random number over the target's evade (+`$1A4`,
  `$C0:4FED`).
- **The gauge** is +`$1ED`: 0 when full, about 73 after a swing, down 1 a frame.
- **The damage:**
  - At `$C0:528E`, a random number 0-100 under that same accuracy gives a clean hit; otherwise the damage is scaled
    down by it (a glancing hit).
  - Then an unready attacker (`$C0:5333`) goes to `$C0:5381`. There the damage is halved (`$C0:5383`) and multiplied by
    (AC - gauge) / AC, where AC = (99 - +`$189`) / 2 + 80.
- **So an early swing is cut three ways:** more misses, more glancing hits, and the damage halved and scaled.
  - At Lofty Mountain every early swing missed (12 of 12).
  - At the Haunted Forest and the Upper Land, early swings hit.
- **Monsters:** their +`$1ED` read 0 at every attack seen (5), so neither change touches them.

**The ring (15):**
- **Its bytes:**
  - `$7D` is 1 while the ring is open.
  - `$1812` is its animation state (`JMP ($6C0F,X)`): 0 at rest; 1 grows the radius to `0x24` (`$C0:6C28`); 2 and 6
    grow it to `0xFE` (`$6C33`); 3 and 5 shrink it to `0x24` (`$6C3E`); 4 shrinks it to `0x10` (`$6C1D`).
  - `$181E` is the radius, and `$1806` the turn's direction (0 none).
  - A direction held for 1 to 3 frames turns the ring one place, on the Duo too (Dec 28). `$1822` stays 0 until the ring is at the target step.
  - `$1824` is the turn step: `0x12` a frame, less on the last step so the turn lands on the item; `0x400` is a whole
    turn.
- **The buttons:** Y opens and closes the ring; B does nothing in it.
- **Fixed waits, not found:** about 13 frames before the opening's shrink starts, 6 at a ring change, and 14 after
  the close's growth before `$7D` is 0. These run on timers outside the states.
- **State 4 was left at its step:** at 20 a frame, it took the radius to -4 for the 6 frames before the next ring.

**Chests (16):**
- A dropped chest is species `$EA` (`$FA` while it falls).
- B beside it sets `$D0` to 1, then `$85` while the lock's animation runs (183 frames). Then the find's message shows
  (133 frames; "won't fit" with 4 carried), and the chest goes.
- The animation's script comes from the list at `D1:5AF2` (read by `$00:F589`): `D1:ED01` from the side, `D1:EC84`
  from above or below.

**Bugs with known fixes (20): the sites. Built in Dual 0.54 as BUG FIXES but for the two marked left out (`..\som-dual\native\somqol.inc`, `..\som-dual\tests\qolfix.py`).**
- **Where they come from:** the Secret of Mana Randomizer's notes (Moppleton, LGPL-2.1), read for where and why.
- **Checked here:** each site's bytes against our ROM.
- **The changes would be ours.**

| File offset | Original | Change | What |
|---|---|---|---|
| `0x00550C` | `9E F1 E1 9E F2 E1` (STZ +`$1F1`, +`$1F2`) | NOPs | Using an item zeroes the user's pending damage: the "damage cancel" exploit. This is in the routine that starts an actor's action (+`$1F8` = `0x10`, `$80` bit 6) . **Proven** in play: 40 damage on its way vanished with a Candy, lands with the fix |
| `0x00586A` | `1E` | `1D` | The whip: a loop at `$C0:5869` copies `0x1E` bytes to `$7E:FF69`, one too many by the randomizer's note . In 0.54; its effect was never seen in play, and no harm from the change. The extra byte is `$FF86` |
| `0x14D8C7` | `3C` | `4C` | The whip's reach downward . **Left out:** the reach was the same in all four directions with it |
| `0x01DC48` | `AD F3 19` (LDA `$19F3`) | `AD 08 18` (LDA `$1808`) | The Magic Rope takes its user from `$19F3` & 3. That reads 0 (the boy) whoever opened the ring: `$19F3` was `0x80` at every open tried. `$1808` held who opened it (0-2), opened with Y, X, X X, and Select then Y . **Proven:** opened by the sprite, the boy used it (nobody, with the boy busy); with the fix the sprite does |
| `0x02EB61` | `63 EB` | `00 00` | The Mech Rider's death: the pointer to the drive-away animation that drags a map layer . **Left out:** with it the rider stays put and the camera wraps; no clear gain |
| `0x0A978F` | `03` | `00` | Event `0x7F8`, a boss's death (file `0xA972E`, 99 bytes): its last command before the end, `03` (everyone to player 1), which can wait forever . In 0.54; three bosses ended the same with and without it, the endless wait itself was not reproduced |
| `0x0758DC`, `0x009476` | LDA `$306000,X` (the save's read); the reversal's start | hooks | Confusion. **Proven:** a save made while confused loaded with bits 0-1 of the layout byte still flipped (left walked right); the read now drops those two bits. With a ring open the reversal is skipped, so the ring turns the right way. The other bits, a player's own layout, are kept |
| `0x02B05D` | `F0 07 30 05 BD 60 E0 D0 29` (command `06`'s look at a hero) | hook | A spell sent off in the last second before the scene after a boss's fall froze the game for good ("Events", `06`). Found here, not in the notes; in 0.72. **Proven** in every boss's room: with it the wait drops a spell whose casting pose is gone (+`$60` `20`, +`$1C` not `40`), no MP taken; one still in the pose or at work is waited for as before. The stub: `$CB:34E0`, 29 bytes |
| `0x00EA67` | STA `$E068,Y` (the weapon) | hook | Overcharge. **Proven:** a charge of 3 stayed on the next weapon; now it goes, by the clear the game makes itself at `$C1:CACD` (+`$1A`, +`$1B`, +`$19B`). The AI's charge setting (`0x076CD0`) is as it was |

**MP, magic experience, running (12 and 17; built in Dual 0.54, `..\som-dual\tests\qolfix.py`):**

| File offset | Original | Change | What |
|---|---|---|---|
| `0x0044D3` | LDA +`$184` / STA +`$182` (a level-up's HP) | JSL to a stub at `$CB:3410` | MP ON LEVEL UP: the same, then +`$187` (most MP) to +`$186` |
| `0x104DF6` | `30` | `80` | EQUAL MAGIC EXP: a cast's experience on a map with the weapons away (`$ED`) is halved; now as on a hostile map (2 to 4 in the test) |
| `0x00B788` | ADC `#$32` / STA +`$1ED` (a run's cost) | JSL to a stub at `$CB:3430` | FREE RUNNING: no cost while the flag at `$CB:3490` (ROM in memory, set by the core each frame) says no monster is near |

All the stubs are in bank `$CB`'s `$FF` padding (`$CB:3410`-`$349F`). None uses work RAM of its own.

**The camera (5; built in Dual 0.55 as CENTERED CAMERA with `68` / `88`, `..\som-dual\native\somqol.inc`, `..\som-dual\tests\camcheck.py`):**
- The map scrolls only while the leader is outside a box in the picture's middle. The numbers, checked by walking at eight saves:

| Operand (file) | Value | The edge |
|---|---|---|
| `0x00D952` | `48` (72) | Up |
| `0x00D959` | `B0` (176) | Down |
| `0x00D903` | `38` (56) | Left |
| `0x00D90A` | `C8` (200) | Right |

- So walking down, the leader stands at 174 of 224 and sees 50 px ahead, 24 of them under the HUD; walking up, 72.
- With `68` / `88` he stands at 104 and 134: 90 px ahead down, 104 up. `60` / `98`: 74 and 96. `78` / `80`: 98 and 114, close to a fixed camera.
- The same 1-2 px a frame as before, no jump, the tiles complete at every edge, WIDESCREEN on or off, ALLIES KEEP UP on or off.
- The look-alikes at `$D994`/`$D99B`, `$DA1A`/`$DA21` do nothing to the camera when changed. `$D9D8`/`$D9DD` and `$DA5E`/`$DA63` are the allies' tether, a box of its own.
- **Only the edge on the side he walks to is tested** (`$C0:D951` up, `$C0:D958` down, by the sign of `$1E`), and the scroll is his own step. So the numbers can change at any frame with no jump, and a door that sets him down past an edge scrolls from there.
- **The game has no stop at a map's top or bottom but these numbers.** With closer ones the picture runs past the edge and the map wraps: Frost Gigas' room showed its top wall under its floor. So the option puts the game's number back, each side by itself, within 4 px of the edge.
- **Boss rooms are made for the game's own numbers.** With `68` / `88` and the leader at the south wall, the Lime Slime, the Red Dragon and the Minotaur were pushed off the picture's top. The option keeps `48` / `B0` in the 39 maps with a boss record (species 87-127) and wherever one is alive; work memory is then the same byte for byte off and on, in all 39.
- **Also the game's own:** while `$D9` bit 7 is set (scenes; the Mana Tree's stairs end at the same frame, the camera at most 8 px apart and 0 at the end), with a second person playing (their tether would leave them 64 px apart, not 104), and in cannon travel.
- **The 1920 x 1920 maps** (`0A2`-`0A7`, `191`-`195`) drift a pixel by themselves and scroll 4-5 px a frame, off as well as on.
- **The step routine runs for every hero, not only the leader** (Dec 27: `$C0:D8C5`-`$D961`, X the mover's record; `$84`/`$86` the scroll it asks for). What keeps an ally from scrolling is that `$C0:D9E8` takes the ally's step
  back at the SAME two numbers (`$DA1B` `B0`, `$DA22` `48`). Change only the camera's pair and an ally above y 104 or under 136 takes the picture along while the leader stands: the fault of CENTERED CAMERA until Dual 0.68.
- **All these compares are unsigned.** A leader above the picture (a negative y) can't walk back in: up does not scroll, down scrolls along. From under it, walking up brings him back. Select to a hero who is still in the picture helps; so do a door and a state.
- **The ring menu** opened with the leader at y <= about -10 or >= about 270 of the picture and turned to another ring turns for good, options on or off (y 0-240 is fine). The game's box never lets him be there.

## The world from Flammie (Dec 23, the driver; Dual 0.54 / Link 0.36)
In flight:

| Address | What |
|---|---|
| `$0105` | `4B` all the while |
| `$E4` | 4 all the while (elsewhere a load: until Dual 0.53 / Link 0.35 the page took the flight for one) |
| `$FA`, `$FC` | X and Y in world pixels, 4096 a side; Y can go past: mask with `$FFF` |
| `$F6` | Heading, 0-1023, 0 north; right lowers it |
| `$E3` | Story bits. Bit 6: the dark sky and its colours (as he takes off), and the storm: each time the frame counter `$F4` (16 bits) comes round to a multiple of 512, twice for 30 frames, 64 frames apart, every colour loses its red for two frames and has it back for two (proved: the bit set in an early save's flight makes it flash too). Bits 7 and 6 also open the late places. In the saves: 0, `80` from the Tree Palace's seed on (the Lost Continent), `40`, not `C0`, from the Grand Palace on (the Pure Land and the Fortress; the Lost Continent is shut) |
| `$0100` | The frame's jump: `JML $0088CF` in flight, `$00A64A` while the globe is up |
| `$DC` | Still the map he took off from |

The ROM (`rom.js` `worldTiles`, `worldLand`, `worldArt`):

| File offset | What |
|---|---|
| `0x068000` | 512 row pointers into bank `$C6`, then `$C7` once they drop. A row is 512 tiles: `C0`-`FF` n, t is t repeated (n & 63) + 1 times |
| `0x060000` | The tiles |
| `0x067D80` | Each tile's palette row |
| `0x067E00`, `0x064840` | The colours, 15 a row: day; dark |
| `0x067600` + 24 q | A bit a tile, set where he can't land; q = the 1024 px square, 0-15 |
| `0x067780` | The map each 256 px cell lands at, 3 bytes |

- **Where he can land** (the game's check, `$C0:8160`-`$81D3`): the tile's bit clear; tiles `A0`-`AE` also need `$E3` bit 7, `AF` bit 6; above `AF` no condition. Checked by landing at 12 spots in each mode (`..\som-dual\tests\worldpage.py`), the late places among them.
- The game's `BIT $E2` there is a 16-bit read, so the bits are `$E3`'s.
- The game keeps 128 rows round him in memory: a position poked in flight reads the old rows. Poke it while he takes off.
- **The globe (Dec 26):** the Tree Palace's seed and the Grand Palace's end put the party on Flammie, and about 576 frames later the game shows the globe with
  the place that has opened. It stays until B; then he flies on. Start opens it in flight.

### His pickup and his landing on the field (Dec 28, the code and the driver; Dual 0.69)
There he is a picture on **background layer 3**, the layer of the HUD and the text, not sprites. `$C0:A462`-`$A5CB` moves him, once a frame from `$C0:B0A3`.

| Address | What |
|---|---|
| `$52` | The scene: 0 none; 1, then 2 a landing; 3, then 4 a pickup |
| `$3E`, `$40` | Layer 3's scrolls. `$3E` goes 8 px a frame: up at a landing (he comes from the right, facing left), down at a pickup (from the left, mirrored). The registers of the frame being drawn are 8 px behind it |
| `$2109` | Layer 3's map: at VRAM word `$5C00` while he is there (32 x 32 tiles of 8 x 8, characters at word `$4000`), `$5800` (the HUD's) otherwise. Chosen as the map loads (`$C1:FD6E`); `$C0:A4BA` puts `$5800` back at a landing's end |

The ROM holds the picture as 24 columns by 12 rows (columns 2-21 have something in them):

| File offset | What |
|---|---|
| `0x067400 + c + 24 r` | The tile's low byte; `80` and up is an empty tile (`20`), else add `20` |
| `0x067520 + (c >> 1) + 12 r` | Two attribute nibbles, the high one for an odd c. n ^ 4 at a pickup (mirrored); the tile's high byte is `(((n & C) | 2) << 4) | ((n & 3) << 2) | 1` |

- **Fed a column at a time:** as a column comes into the game's own 256-px view it is written to map rows 8-19 (from `$7F:FF00`), and it is emptied as it leaves. So a
  wider picture sees him begin and end at the game's own edges, whatever the sprites' culls say.
- **Column c on the game's screen:** at a pickup x = T - 8 - 8c, with T = 256 - `$3E` in scene 3 (0 at its very start), 512 - `$3E` in scene 4 (256 while `$3E` is 0) and 512 at
  the end; at a landing x = 8(c - 1) - H + 256, with H = `$3E` in scene 1 and 256 + `$3E` in scene 2. Both 8 px back for the frame being drawn.
- **A landing's scene ends at H = 448,** when his tail has just left the game's 256 px: the HUD's map and colours are back while up to 40 px of him would still be in a 72-px side.
- Layer 3 isn't moved with the field: his place is the party's place on the game's own screen.
- **Where he lands before the late story** (one place each, by the ROM's rule): maps 69, 70, 84, 89, 90, 92, 93, 94, 95, 97, 115 in decimal.

### The sky in flight
Live and code (`$C0:8455`, Dec 28). In the opening's flight and on Flammie the sky is two layers in mode 1, each a ring of 64 columns that the game fills a column at a time as its view turns:

| Address | Clouds (BG1, map `$5000`) | Horizon and gradient (BG2, map `$5800`) |
|---|---|---|
| Scroll, 8 bits of fraction first | `$A8`-`$AA` | `$AC`-`$AE` |
| The panorama's column at the view's left edge | `$BC`, 0-223 | `$BD`, 0-159 |
| The column last written, in pixels (& `1F8`) | `$B0` | `$B2` |
| What to write at the next vertical blank: from, to (0: nothing) | `$B4`, `$B6` | `$B8`, `$BA` |
| **The whole sky in the ROM,** a byte a row, 16 rows a column | `0x065700 + 16 c`, 224 columns | `0x064A00 + 16 c`, 160 columns |

- **A byte is the tile's low byte.** The high byte goes by the row: the clouds' is 0; the horizon's `0C` in rows 0-6, `08` in 7-10, `04` in 11-15.
- **Turning** moves the heading (`$F6`, `0`-`3FF`) by 4 a frame, the clouds by 7 px and the horizon by 5: 256 frames, 1,792 and 1,280 px a full circle. To the right the column 32 ahead is written, to the left the one at the edge.
- The picture is drawn with the scroll of the frame before.
- **The compass over the sky** (N, NE, E ...): `$C1:FDE4`, called once a turn of the flight's loop (`$C0:8078`); nothing while the word at `$F1` is negative or `$8C` isn't 0. Eight names, their pointers at `$C1:FEE2`: the heading a name stands for (`80` apart), then its tiles, an arrow at either end (3 sprites for N, E, S and W, 4 for the others; `3100` N, `3101` W, `3102` S, `3103` E, `3104` the arrow).
  - **Its place:** d = the name's heading less `$F6`, the shorter way round; its middle is at x 128 - 1.5 d, so a name every 192 px; y 16. Shown for d from -`80` to `7F` (`$C1:FE21`, `$C1:FE26`), and each sprite only at x -8 to 255 (`$C1:FE8A`, `$C1:FE8F`). Sprites 64 on (`$7E:0900`).
  - **It shares 20 places (64 to 83) with the Mana Fortress, and all 20 must never be taken.** The loop that hides the places left over (`$C1:FE3D`) counts down from their number: with none left it runs 65,536 times and writes over the whole of work memory. The game takes 19 at most. So a patch that lets a third name in, as a picture 72 px wider on each side needs, isn't safe.
- **The Mana Fortress in flight:** `$C2:B10A`, called by the compass's routine; only with `$E3` bit 6 (late in the story) and `$8C` 0. It flies by itself: its place `$0128` and `$012A`, his `$FA` and `$FC`; its height `D0`, his `$F8`.
  - **Where it shows** (`$C2:B287`): the way from him to it, turned by the heading (a sine table of 257 words at `$C0:FD22`, `100` = 1), gives a depth and a distance to the side. With h = depth / 2 and a = 3/8 of the distance: x = 128 +- 256 a / (h + (256 - h) / 8), y = the horizon (`$0FD8`) +- 256 (|`$F8` - `D0`| / 8) / h, less 32. Shown for a depth of `8` to `1FF`, under `150` to the side and under 128 px from the middle.
  - **Its pieces:** 8 sizes by the depth (pointers at `$C2:B7A4`; a count, then y, x and the tile word of each: 1, 4 or 10 pieces); 2 more while `$BF` isn't 0, the light as he lands on it (`$C2:B7B4`). A piece's x has 8 bits: past 0 or 255 it is dropped.
  - **Being in view also decides the landing on it** (`$CF`, `$BE`, `$BF`, `$E8`), so its limits aren't only drawing.
- **In the wide picture** both went at the old edges until Dual 0.70. Since 0.71 the missing pieces are put among the PPU's sprites for the drawing alone (`..\som-dual\docs\widescreen.md`, "What hangs in that sky").
