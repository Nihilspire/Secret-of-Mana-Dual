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
| `$E000 + $200 k` (k 3-14): +`$011`, +`$059`, +`$180`, +`$182`-`$185`; `$00DC` | A monster's action (its dodge), its hit waiting, kind, HP and max HP; the map | `somfix.inc missFrame` (SHOW MISSES, 0.21) |
| `$A257 + k`, `$CC73 + k`, `$CC7A + k` (written); `$0056`, `$00D9` bit 7, the hero's +`$00` and +`$182` | The AI setting as the ACT. screen leaves it; the main loop's pass count; the game in the player's hands; the hero there and up | `somfix.inc aiFrame` (the AI grid from the page, 0.21) |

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
| `dual_view`, `dual_frame`, `dual_bands` | on/off (`dual_bands all`) | For tests only: the shift, the sides (off: the core's picture unmasked), the bands |
| `dual_edge`, `dual_leaves` | on/off | For tests only: off gives 0.1's black sides in narrow rooms / on the game select screen |
| `dual_sky` | on/off | For tests only (0.11): off leaves the opening flight's sky in the bands as the game has it, with black boxes where its columns are still empty (`docs/widescreen.md`, Mode 7) |
