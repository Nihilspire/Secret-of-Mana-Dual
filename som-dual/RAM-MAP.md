# Secret of Mana Dual: what the core reads and changes

Every game address, and how each was established, is in the Link's `..\som-link\RAM-MAP.md`. This file lists what is the Dual's own: what the frontend reads, what it changes in the ROM in memory, and the core's accessors.

## What the frontend reads (WRAM, RetroAchievements numbering)
| Address | What | Used in |
|---|---|---|
| `$00A8`-`$00CB` | Cameras, scroll copies, map sizes, map bases for both layers | `somwide.inc layerOf` (the bands, the shift) |
| `$00DC` | Map id | `somwide.inc` (maps that loop) |
| `$7F:0000+`, `$7F:C000`, `$7F:C800` | The layers' maps and metatiles | `somwide.inc layerWord` |
| `$00D9`, `$00DA` | Players 1 and 2's characters (bit 7: no control) | `somfix.inc` |
| `$0105` | `0x4B` on Flammie | `somfix.inc` |
| `$E000 + $200 k`: +`$00`, +`$02`-`$05`, +`$0B`, +`$0E`, +`$20`/`$22`, +`$2C`, +`$182` | State, place, layer, cannon, screen place, who plays it, HP | `somfix.inc alliesFrame` (warps write +`$02`-`$05` and +`$0B`) |
| `$E182`, `$E184`, `$E186`, `$E187` (+`$200 k`) | HP and MP, for KEEP HP FULL and REFILL | `MainActivity.fillHp` |
| `$CC6A` | Gold, for 999999 GP | `MainActivity.devAction` |
| `$E000 + $200 k` (k 0-2): +`$000`, +`$00E`, +`$01A`/`$01B`, +`$020`/`$022`, +`$02C`, +`$045`, +`$083`, +`$182`, +`$19C`, +`$1ED` | A hero's charge, gauge and place (read only) | `somfix.inc chargeFrame` (CHARGE METER, 0.56) |
| `$E000 + $200 k` (k 3-14): +`$011`, +`$059`, +`$180`, +`$182`-`$185`; `$00DC` | A monster's action (its dodge), its hit waiting, kind, HP and max HP; the map | `somfix.inc missFrame` (SHOW MISSES, 0.21) |
| `$A257 + k`, `$CC73 + k`, `$CC7A + k` (written); `$0056`, `$00D9` bit 7, the hero's +`$00` and +`$182` | The AI setting as the ACT. screen leaves it; the main loop's pass count; the game in the player's hands; the hero there and up | `somfix.inc aiFrame` (the AI grid from the page, 0.21) |
| `$E000 + $200 k` (k 0-14): +`$05E`, +`$060`, +`$084`, +`$0D0`, +`$0FC`, +`$170`; video memory `$5000`-`$57FF`, `$3800`-`$3FFF` (words) | A spell at work and its sprites; the tiles layers 1 and 2 are drawn from (read only) | `somgfx.inc gfxLoad`, `gfxLights`, `gfxWet` (MAGIC LIGHTING and WATER EFFECTS, 0.66) |

## What a spell shows, and which water is which (Dec 26, read off the driver for 0.66)
- **An effect on somebody is a script in bank `$D0`.** `$02:B49C` starts one on their record: +`$04F` the palette, +`$060` = `$C0` (busy), +`$06A` the
  graphics, +`$0FC` where the script goes on. Its opcode `$F1` is a call, the way back kept at +`$05E` (`$01:D588`). Bit 5 of +`$060` as well: the record
  is throwing a spell.
- **The spells' table** is at `$D0:2AA8` (file `0x102AA8`): 64 bytes a spell, in the order of its number (`..\som-link\RAM-MAP.md`: the sprite's three, then the
  girl's, a spirit), five strengths of 8 bytes: the palette, one byte not known, the graphics word, the flight's script, the script. The items' is at
  `$D0:4157`, 16 bytes each: the palette at +0, the graphics at +3, the script at +5.
- **The scripts lie in the spells' order**, `$D0:8986` to `$96C9`; from `$96EC` what is thrown; from `$974E` the Magic Walnut's. Parts that several share are at
  `$86xx`-`$87xx`. So where +`$0FC` points, or +`$05E` during a shared part, says which spell shows (`gfxScript`, `gfxSpell`).
- **Items play spells' scripts:** Candy `$8CEF`, Chocolate `$8D02` and Royal Jam `$8D19` are Cure Water's, the Medical Herb's `$8CDB` Remedy's, the Cup of Wishes'
  `$93A1` Revivifier's; the Moogle Belt, the Midge Mallet and the Barrel's `$915E` Change Form's.
- **+`$170`** is the spell of whoever throws it. **+`$10A`**, the last spell that landed on somebody, stays there long after: no use for what shows now.
- **An effect's sprites** are the pieces the record carries (+`$084` & 15 of them, four bytes each from +`$0D0`) with priority 3 in their attributes; no weapon in
  a hand and no number has that.
- **Water** (the driver's `lineio`, TM TS CGWSEL CGADSUB): what one can wade in is layer 2 in front, half blended (`17 11 2 42`; the desert's cloud shade and the Pure
  Land's dark are drawn the same way, so the tile has to tell); the woods' and towns' rivers are layer 1's bed half blended over layer 2 (`1F 02 2 41`); the
  Haunted Forest's mist is layer 2 added (`17 11 2 2`).

## What it changes in the ROM in memory
Only between frames, and only after checking that the bytes are the ones expected. With the option off, the original bytes go back.

| File offset | Original | With the option | Option |
|---|---|---|---|
| `0x00D9E5` | `64 1E` | `EA EA` | ALLIES KEEP UP, while no person plays player 2 |
| `0x00DA6B` | `64 1F` | `EA EA` | ALLIES KEEP UP |
| `0x00E67F` / `0x00E686` / `0x00E837` / `0x00E83D` / `0x00E844` | `C9 00 01` / `C9 F0 FF` / `C9 00 01` / `C9 E0 FF` / `C9 00 01` | operand ± band + shift | WIDESCREEN |
| `0x0220A8` / `0x0220AE` | `69 20 00` / `E9 20 01` | operand + band - shift / + 2 band | WIDESCREEN |
| `0x00B08D` | `86 C7 02` (the `JSL $02:C786` at `$C0:B08C`) | `40 FF C8`, for one pass of the field's main loop | A tap on the page's AI grid (0.21): `aiFrame`, only at a frame's end with the CPU at `$00:B079`-`$B07D` (the loop's wait for the frame, or just past it) and the game in the player's hands, taken back once `$56` shows the pass went by |
| `0x08FF40`-`0x08FF62` | `FF` (bank `$C8`'s padding, `$C8:FED6`-`$FFFF`) | the stub: save the registers, `JSL $C1:0020` with A = `$80+k` and X = the hero's record (as the ACT. screen's exit does), restore them, `JML $02:C786`; `FF` again when taken out | The same |
| `0x00447A`-`0x00447F` | `B9 8D E1 18 7D 8D` (the EXP award at `$C0:4476`: the dead monster's +`$18D` added to the hero's 24-bit +`$18D`) | `22 80 FF CA 80 0C` (`JSL $CA:FF80`, `BRA $448C`) | PLAYTEST CODES' EXP MULTIPLIER 2X/4X/8X (0.49, `somdev.inc`). The 21 bytes at `0x447A` and the stub's padding ±16 are checked at load |
| `0x0AFF80`-`0x0AFFB4` | `FF` (bank `$CA`'s padding, `$CA:FF70`-`$FFFF`) | the stub: the monster's 16-bit EXP into `$D0`/`$D2` (24 bits), shifted left 1-3 times, added to the hero's, `RTL`. `$C0:448C`'s `JSR $39A4` still caps it at 9,999,999 | The same |
| `0x00428E` | `29 3F` (`AND #$3F`: the drop roll 1-64 at `$C0:428A`) | `29 1F` / `0F` / `07` / `00` | PLAYTEST CODES' DROP MULTIPLIER 2X/4X/8X/ALWAYS: the roll 1-32/16/8/1 against the monster's drop byte +`$1CE` (a chest if (byte & `$3F`) ≥ the roll) |

PLAYTEST CODES' changes are made only in the player's hands (`$D9` bit 7 clear, a leader, a map, `$7D` and `$D0` clear) and with the CPU more than 16 bytes from them; `tests/devcheck.py` checks the bytes and the awards and drops they give.

The reasons and the checks are in `docs/widescreen.md` and `CLAUDE.md`, "ALLIES KEEP UP".

## The core's accessors (`native/bsnes-dual.patch`, `SuperFamicom::dual*`)
| Accessor | What |
|---|---|
| `dualWram`, `dualVram`, `dualSram` (+ size), `dualCgram` | The memories, directly |
| `dualRom(&n)` | The ROM in memory, writable: the culls and the tether are changed here |
| `dualPc` | The CPU's program counter (the driver's `pc`) |
| `dualBg(n, o)`, `dualIo(o)` | BG registers; the PPU's mode and screen registers |
| `dualLine(y, o)`, `dualLineBg(y, o)` | A line's cached state as the fast PPU will draw it: mode, the field's tile maps, scrolls, sizes |
| `dualObj(i, o)` | An OAM entry |
| `dualLight(l)` | The PPU's own light table for brightness l (a CGRAM colour as the PPU outputs it): the game select screen's leaves in the sides (0.2) |
| `dualLineIo(y, o6)` | The screens and colour maths as line y was drawn: TM, TS, CGWSEL (blend mode, windows), CGADSUB (enables BG1-4, OBJ2 at bit 4, backdrop at bit 5, halve, subtract), fixed colour, mode. somcore `som_line_io`, JNI `Native.lineIo(y)`, the bridge's `io(y)` (line 100): the Link page's MAP composes the layers with it (0.5). The driver's `lineio Y` |
| `dual_rwatch`, `dual_wwatch` | Read and write watch hooks (host builds with `DUAL_TRACE` only) |

## Frontend options (`som_set_option`)
| Key | Values | What |
|---|---|---|
| `dual_wide` | on/off | WIDESCREEN: the core's widescreen, the bands, the shift, the culls |
| `dual_oc` | on/off | NO SLOWDOWN: CPU overclock 200 |
| `dual_allies` | on/off | ALLIES KEEP UP |
| `dual_hx` | on/off | Hires rows at full detail (always on in the app) |
| `dual_multitap` | on/off | A multitap in port 2 (the app turns it on with a second controller) |
| `dual_threads` | auto, 0-3 | Line-drawing workers |
| `dual_frame` | on/off | For tests only: the sides (off: the core's picture unmasked) |
| `dual_edge`, `dual_leaves` | on/off | For tests only: off gives 0.1's black sides in narrow rooms / on the game select screen |

0.50 took out four test switches no test used any more: `dual_view` (the shift), `dual_bands` (the bands; `all` filled
the game's own columns too), `dual_sky` (the opening flight's sky as the game has it) and `dual_log` (the opening's log
as 0.14 drew it). Each did only what its own off did; on, as always in the app, is now the only way.
