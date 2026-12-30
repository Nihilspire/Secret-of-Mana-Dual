# GRAPHICS: the picture's effects (0.59, three more in 0.61, put right in 0.62; the looks evened in 0.63, the shadows steadied in 0.64 and put right under enemies in 0.65; five more and a smaller blur in 0.66)

Light, depth and weather over the game's picture, after the games that show pixel art in a lit, deep scene (HD-2D). Each effect
is a switch of its own, so the picture can stay exactly as the game made it.

0.61 came from a pass over every room's pictures: it put right what washed out, and added shadows, the shade of clouds, and
weather. Rain is rare and falls only where it fits (never in the desert); once it has begun it stays until the party goes
indoors.

SETTINGS > GRAPHICS, thirteen switches and SCREEN LOOK, all off at first, in any mix (the rows as the page has them):

| Row | Setting | What it does |
|---|---|---|
| SUN RAYS | `gfxRays` | Shafts of light from the upper left on maps with a sky (`GfxMaps.java`'s list, six kinds of light), thinner under treetops and roofs, moving with the ground and slowly by themselves; none in caves and rooms |
| DAPPLED SUNLIGHT (0.66) | `gfxDapple` | Broad soft patches of sun and leaf shade on the ground of the 27 maps with woods, stirring a little; less on treetops and people, none on water or a painted sky, none in the rain |
| CLOUD SHADE (0.61) | `gfxCloud` | The shade of clouds drifts over open land: 80 maps (`GfxMaps.clouds`), not the desert or under thick leaves, where the game has shade of its own, and not on a painted sky |
| WEATHER (0.61) | `gfxWeather` | "The weather", below |
| HEAT HAZE (0.66) | `gfxHeat` | On the 23 desert maps the far ground, the picture's upper part, wavers sideways by one or two of the game's pixels in a thin warm veil. People, monsters and the interface stay still, their edges too |
| AMBIENT PARTICLES (0.66) | `gfxParticles` | A few slow motes, each fading in and out by itself: cyan and gold in the Haunted Forest, green in the Pure Land, each palace's in its spirit's colour, pale pollen in the woods; 82 maps |
| WATER EFFECTS (0.66) | `gfxWater` | Thin glints drift over still water, and rings spread round whoever wades through it; 50 maps |
| SHADOWS (0.61) | `gfxShadow` | Everyone throws a shadow on the ground from their feet: long, to the lower right, where there's sun; a soft spot under them in caves, rooms and rain. Since 0.64 it stays under their feet as they turn, walk and run, and goes with them into a door. Since 0.65 there is one under whoever is in the air, and none of a ghost or of an enemy that is dying |
| GLOW | `gfxGlow` | Magic, fire, lamps, bright water bleed a little light |
| MAGIC LIGHTING (0.66) | `gfxMagic` | A spell lights the ground and everybody near it in its own colour, where its sprites are and for as long as they are there |
| DEPTH BLUR | `gfxBlur` | The field's top and bottom edges go a little soft; the sharp band follows the leader (made smaller in 0.66) |
| LAYER DEPTH | `gfxDepth` | Soft shade on the ground round characters, treetops and roofs; what is overhead is lit a little |
| COLOR AND VIGNETTE | `gfxColor` | Richer colours, darker corners |
| SCREEN LOOK | `screen` = `off`, `lcd`, `crt`, `crtflat` | The playbook's standard (its `05-standard-features.md`, "Screen look"): LCD GRID, CRT CURVED, CRT FLAT, on the game, the Link page and the menus |

## The weather (0.61: `GfxWeather.java`, `GfxMaps.air`, `GfxMaps.rains`)

- **A place's own, always there:** snow on the 16 snow maps, blowing sand on the 23 desert ones, petals in the Upper Land's
  spring wood (034), leaves in its fall one (036).
- **Rain, now and then:** each time the party comes to another map where it can rain there is one chance in 16 (`ONE_IN`).
  Staying never starts it. Once it rains it stays from map to map with no more rolls until they come to a map with no sky
  (`GfxMaps.sun` 0: a house, a cave); outside again it is dry, with a new roll. 55 maps can have it: open land and the
  Haunted Forest. Never the desert, snow, the two woods above, the opening's sword scene, the ending's maps, the Pure Land
  or Matango; a rain that is on isn't shown there but isn't over either.
- **How often that is** (0.62's check, the story's route walked through the rule): about one trip outdoors in seven, one in
  ten if a house is looked into now and then. `ONE_IN` 24 would make it about one in ten, 32 about one in twelve.
- **In rain** there are no sun rays and no cloud shade, the shadows are the soft spot, and a painted sky is overcast.
- **The state is the app's, not the drawing thread's** (`GfxWeather.NOW`): the thread starting again (a setting changed, the
  screens swapped) doesn't change the weather. It isn't saved: the app closed and opened again starts dry.
- Nothing falls on the interface, on the plain black round a room, or on a picture faded to black or white.

## What 0.61 changed in the five of 0.59

Every map a door reaches was drawn with 0.59's values and measured (393 maps, 6,382 pictures;
`..\..\Renders\graphics-pass 2026-12-24\Findings.md`). Pale places washed out, people lost detail against the light, and the
blur took more of the picture than it needed. So: every effect that lights goes by the scene's own light (`light`, `day`,
`white` in `GfxRenderer.draw`: no room's own passes 202 of 255, so 204-228 is a fade or a flash and the effects go with it),
GLOW and SUN RAYS are held back on what is pale already, the characters keep their detail, and LCD GRID's gain is 1.17, not
1.30 (as light, what the eye adds up, the picture is then as bright as without it).

## What 0.62 put right

Dec 24, a second and closer check of 0.61's effects and weather. This time in motion: over the
looping maps' seams, through 347 doors, past the moment the effects' clock starts again; every outdoor map by eye; and every
saved state frame by frame with the effects' clock stopped, to see what still moves where the game's own picture stands still
(166 cases, 5,976 frames: 15 jumped, none do now). What was wrong in 0.61:

- **The rain fell straight down while its streaks lean.** Its cells lean already, and its layers were moved across as well,
  which cancelled it: every streak slid sideways. Now a drop goes down its own line (`DRIFT`).
- **On a map that goes round** (25: the cannons' woods, the desert, the Goblin Village) everything fixed to the ground, the
  weather, the cloud shade and the rays, jumped at the seam, where the picture's place starts again at 0. The renderer takes
  out what the place has jumped by (`SEAM`, `slipX`, `slipY`).
- **Painted skies** (six maps: Lofty Mountain and its ending, the Mandala Temple, the castle's high walk, the Lighthouse's
  roof, the ending's snowy cliff) had blotches of cloud shade on them and stayed bright blue in the rain. The core now tells a far view
  from the ground ("What the core gives").
- **The Mandala Temple** stood in the desert's list: blown sand on a green mountain. **Southtown itself (072), the wood
  between the Sprite Ruins and the Wind Palace (03c) and one map of the Pure Land (0dc)** were in no list, so they had an
  indoors' light and stopped the rain. All three have no name in `Map names.csv`, which is where the lists came from.
- **A picture without a packet** (SCREEN LOOK alone, or the first after a switch) counted as "no map": rain was forgotten and
  rolled again, and the first effect switched on after a look alone took 3 s to know where it was. Now it says nothing, and
  what is known waits.
- **After a state load or a step of REWIND** one picture had the shadows where everyone stood before (`gfxLoad`).
- **The clock comes round after 105 minutes** (a thousand turns): the petals, the leaves and the rain's rings jumped then.
  Every rate in the shaders has at most three places now, so each fits.
- **The CRT looks** gave more light than the picture without them, as LCD GRID had: a ninth more on average over 47 rooms at the
  Duo's size, a fifth in the snow. Their gain is 1.46, not 1.62: 1.01 times the light on average (0.88 to 1.12).
- **A shadow under nobody.** The core gave feet to every record in play, but the opening's log scene and parts of the ending keep
  one going for somebody they don't draw. Now only who the picture shows has feet ("The feet"). Whoever walked off the top or
  the left edge also left a smear there, their shape being read from outside the picture: now their shadow thins out over the
  last steps.
- **The ring took its leader out of the effects.** With it open every sprite at the front priority counted as interface, which in
  most houses is the party: they lost their colour and shade while it was open. Its icons are known by their place in the sprite
  table now ("The interface").

## 0.63: the looks' lines and light

Dec 24, evening. Koudelka Dual 0.14 looked closer than a whole picture's light and found two faults in the shader the
Duals share. Here, at the sizes this app draws at (`tests/gfx/look_light.py`):

- **LCD GRID's lines were uneven.** The shader asked whether the middle of a screen pixel lay in a dark line. The game stands at 4.80 screen pixels
  to one on the Duo above and 4.21 below, and there the weakest line had 76% and 59% of the strongest's strength; on the Konkr (2.86) some
  weren't there. Now a screen pixel takes the share of the line that lies in it (`dark`): 98% and 99%, and on the Konkr 99%, 98% on
  its pages. The lines are a little softer. Its gain stays 1.17.
- **The CRT looks' pale patches glared and dark ones sank.** A scanline is wider where the picture is bright, and a wider line carries more light:
  patches of one colour came out at 0.83 to 1.16 of theirs, though the whole picture was right. `beam` now divides by the width (`.42 / w`), and
  the gain is 1.41, not 1.46: 0.99 to 1.01. Near-white ones are at 0.87 or more, as no lit part can be brighter than the screen.
- With SCREEN LOOK off nothing changes, to the bit (16 pictures and 18 pages, old against new).

## 0.64: the shadows stay under the feet

Dec 24, night. Played on the Duo, 0.62's shadows looked wrong in three ways: people who turn on the spot cut into their own, the
party's stayed behind for a moment as they went into a building, and a hero's swung from side to side as they ran up.
Three sights, two causes, and two more faults seen while checking them:

- **The soft spot lay in the middle of the figure's sprite pieces, not under their feet.** A piece is a 16 x 16 square with the drawing
  anywhere in it, so every new pose threw the spot to one side: 13 to 14 px in a single picture under the merchants who dance on the
  spot, and up to 16 px from side to side under a hero, with every step, walking or running. Now the core reads the pose's own pixels
  from the sprites' graphics (`gfxBase`, its lowest 10 rows) and says where they touch the ground and how wide. The renderer moves the
  spot over to a new place in a few pictures, by whose it is, and has it there at once for whoever has just come (`spot`, `cast0`).
  Under the dancers it stands still now; under a hero who walks or runs it goes 2 px at most.
- **At a door the shadow stayed behind on the wall.** As a door in a wall is taken the game walks the party on up, out of sight behind
  the lintel, for the second in which the picture goes dark, and their shadows lay on the front of the house. Now the core looks at the
  square of the map each hero is on (`gfxSquare`, `gfxGround`; `..\..\som-link\RAM-MAP.md`, "Squares, walls and doors"): going up into
  such a door the shadow thins out over the first 12 px, and beyond it there is none. Everywhere else, on a way out in the open, sideways
  and down, everybody keeps all of theirs, as they stay in plain sight.
- **Behind a tent, a counter or a tree the shadow lay on the front of it** (0.61 to 0.63; a shadow of 20 px or more past something in front of
  its owner in 3.7% of 91,618 looks, on 120 maps): what is drawn as ground is ground to SHADOWS, and a tent's front is. Now the core looks
  the pixels of the pose's lowest 10 rows up in the picture (`gfxBase`'s `hidden`): with up to 3 tenths of them covered by something the
  shadow is whole, from 8 on there is none, in steps between.
  - Something small in front (a fire, a post, a sign, the top of a little tree) hides the feet and leaves the shadow, which lies on past
    it on the same ground: under a square and a half of the three beside the feet (35% to 55% of 48 x 10 px).
  - The renderer takes a shadow away within 3 pictures and gives it back only once it has been due for .15 s, and then gently (`lag`); at
    once in the game's own fades, for the doors. A sword swung behind a railing shows the feet between its posts for a few pictures at a
    time, and the shadow blinked. Of 27,596 spells of 12 pictures on all the maps the strength went up and down by over a quarter in 333
    without these two, in 16 with them.
- **A monster buried in the desert's sand threw a shadow on it.** Its sprites are there and blank. Somebody without a single pixel has none now.
- The long shadow in the sun is the figure's own shape and still moves with it, as a real one does. A boss's shadow is as it was (until 0.65).

## 0.65: one shadow each under the enemies

Dec 25. Played on the Duo, 0.64's enemies had two faults: the flying bugs threw two shadows, and a Rabite's grew very large as it
was killed. So every kind of monster was filmed alive, hurt and dying (84 kinds, 48,025 frames), and every boss in its room.
Both faults were there from 0.61 on, for many more than those two:

- **Two shadows: whoever is in the air.** The game draws a hard oval on the ground under them, however high they are, and the long shadow of
  the sun lay apart from it, away to the lower right. So with every flier (11 kinds never land), with everybody who hops, and with a hero knocked
  off their feet. Now there is one in the air: the game's oval, the soft spot a rim round it. The long shadow goes as they leave the ground
  (4 px) and comes back as they land.
- **The huge one of a kill: the burst.** A dying monster goes up in smoke or sparks drawn from its own record, a Rabite 32 px wide in a cloud of
  72, and that was laid on the ground as if it were the Rabite. The game takes its oval away the moment one dies, and so does the core now. The
  shadow goes in a few pictures, where and as wide as it was.
- **Numbers, sparks and neighbours in a shadow.** The long shadow was made of any sprite over the feet: the number of a hit, a spark, whoever
  stood behind. Now every sprite pixel says whose it is (`gfxMark`) and a shadow is made of its owner's alone.
- **Ghosts threw one** (Specter, Dark Funk, LA Funk, Ghost). The game gives them none on purpose. The great cannon, the pedestal and Tropicallo's
  Bramblers have no oval either, but stand on the ground, and keep ours.
- **Bosses.** The three dragons' spot lay behind their legs (their place is 32 px over the ground), the Mech Riders' and leaping bosses' long shadow
  lay apart from the oval, and one that had leapt out of the picture, dug in or blown up left its spot behind. A boss draws its own oval, by its
  kind (`GFX_OVALS`): the spot is there now, and only while that is.

Over the same 84 kinds, 0.64 and 0.65: a shadow on 5,905 and 0 of 10,041 frames of dying; in the air another shadow than the oval on 4,204
of 6,819 and none (30 frames of the Imp, out of sight, have none at all); a ghost's on 1,727 and 0 of 2,154. On the ground nothing changed.
The picture itself and what each pixel is are the same in all 395 rooms. The packet takes at most 0.004 ms longer (0.106 to 0.116 ms on the PC).
`..\..\som-link\RAM-MAP.md`, "A figure's height and its shadow", has the game's side.

## 0.66: five more effects, and a smaller DEPTH BLUR

**Built Dec 26; not on a device yet.** Six effects were made after a set of prototypes, and each was looked at in clips of
play beside the plain picture before anything was built. Five of them are in. DEPTH BLUR is smaller: until 0.65 it blurred
so much that it took over the scene.

**RIM LIGHTING is in no build.** It was a thin warm edge on the sun's side of people and monsters. Its switch, its shader and its tests came out, and the
switches after it moved up a bit (they are kept by name, so nothing saved goes by the bits). It stays out.

The prototypes were drawn over stills, with zones, outlines and centres set by hand. Here every effect goes by the map, by what the core says a
pixel is and by whose it is, so it keeps to its things while the picture moves.

- **WATER EFFECTS.** The glints are thin streaks fixed to the map that drift and fade, only on pixels the core marks as still water ("What the core
  gives"): never on a bank, a stair, a fall, foam, or anybody standing in it. A ring starts where somebody steps into water and again every 12 px they wade,
  .32 s apart at least; it lives 1.7 s, ten at most, and whoever stands still makes none. On 17 of the 50 maps the water is a river or a pond nobody
  can step into, so there are only glints. Left out: falls, the castles' moats, the sea, Todo Village's ice.
- **AMBIENT PARTICLES.** Up to 64 places in every 512 x 288 px of the map (48 on a picture at most), the same ones each time one comes there; each wanders
  a few pixels and fades in and out by itself. What floats where is `GfxMaps.FLOATS`. They lie over everything but the interface, less than half as many while
  WEATHER's snow, petals or leaves fall, none in the rain, and fade before they reach the dark outside a palace's walls.
- **MAGIC LIGHTING.** The core says where a spell's own sprites are and which spell it is, from the script the effect runs, never from colours. So a hit's number, a
  bright dress or an icon gives no light. Up to six at once, their sum held to one light's most; up within a few pictures, gone about a quarter of a second after the last
  sprite. Items shine as the spell whose effect they play (each used from the game's ring): Candy, Chocolate and Royal Jam as Cure Water, Medical Herb as Remedy, Cup of
  Wishes as Revivifier, the Moogle Belt, Midge Mallet and Barrel as Change Form; the Faerie Walnut has none. When a whole picture goes white the light is off: that flash is
  the game's.
- **HEAT HAZE.** Only the ground and what is overhead move, whole game pixels at a time, strongest at the top of the picture and gone at .86 of its height.
  Both the place and the place it takes its colour from must be clear of people and the interface, by a soft edge, so nothing of theirs is dragged along.
- **DAPPLED SUNLIGHT.** Patches of two sizes (31 x 18 px and 11 x 7, slanting as the light does) fixed to the map, swaying up to 3 px. Full on the ground, .42 on
  treetops, .72 on people. Less of the sun's part under a cloud's shade.
- **DEPTH BLUR, smaller.** It starts farther from the leader (.30 of the picture's height, not .25), reaches its most later (.76, not .68), that most is half
  of what it was (.50; .14 on people, not .28), and it is one soft picture, not two of which one was softer still. On the forest path's walk 0.65's took nine
  tenths of the fine detail out of the picture's top 48 rows; this takes a third out of the first 16 and less below. Over the whole picture: 5% of the detail, not 23%.

**Where, and how much** (177 maps, 2,948 pictures, each effect alone against none, on the PC; the last row was measured with RIM LIGHTING still in, which alone touched
0.2% of a picture and added 0.1 to its light):

| Effect | Maps | How much of the picture it touches there | The picture's mean light, of 255 |
|---|---|---|---|
| WATER EFFECTS | 50 | 2.4%, 12.3% at most (0c3) | +0.6, +3.4 at most |
| AMBIENT PARTICLES | 82 | 2.5%, 6.7% at most (01d) | +0.4, +1.3 at most |
| HEAT HAZE | 23 | 53.8%, 60.9% at most | +3.2 (+1.8 to +5.1) |
| DAPPLED SUNLIGHT | 27 | 81%, 98.9% at most | -0.3 (-3.8 at 034 to +4.1 at 065) |
| 0.65's eight | | 90.3% | -2.9 |
| everything on | | 90.3% | -2.5; near white +0.78% at most |

**MAGIC LIGHTING's spells.** 38 of the 42 were cast and followed: each light stays within 14 px of the spell's own sprites and ends with the last of
them, three at most at once. Dryad's Sleep Flower and Burst weren't reached in the test and Mana Magic isn't on the ring: their light goes by the
same rule, unseen. Monsters' spells run the same scripts and shine too.

**Found on the way:**

- **The game's own flashes.** Some spells turn the whole picture white for a moment, and light added there took the flash's edge off. `blank()`: with nine tenths of the
  ground white the new effects step back.
- **The haze laid a veil over plain black** (a made-up picture showed it) and drew bands in the near-black hollow of map 060: it goes by how light the ground is now.
- **Motes hung in the dark outside a palace's walls**, which is made of ordinary map tiles in near black, not the backdrop: `inside()`.
- **A ghost's pixels were nobody's** (0.65 left them out with its shadow), so no light would fall on it. They are its own now; only the burst of a death is nobody's.
- **A uniform both shaders of a program use must have one precision.** The particles' picture size was one: it links on every device with `highp` in fragment shaders, as the
  Duo has, and nowhere else. The vertex shader has its own now (`uWh`).

**Checked on the PC** (local: `..\..\Renders\checks-0.66`, and `..\..\Renders\graphics-0.66\index.html`, which compares the effects off and on in clips of play):

- **What was there before.** With the new switches off, all 128 mixes of 0.65's effects without DEPTH BLUR draw as 0.65 did, to the bit. The new core beside 0.65's at
  280 saved places: the packets differ only by what 0.66 adds. In four boss rooms int 3's boss bit was never up without a living boss.
- **The interface.** Not a pixel of it changed over 33 stretches of play with each new effect alone, nor over 50 with the five, all thirteen, and all thirteen in the rain; nor at 336 and 256 wide.
- **In motion.** Seven looping maps draw the same to the bit over the seam as beside it; twelve stretches hold steady; over ten (spells, bosses, walks) no effect adds
  flashing. The ring, doors, fades, state loads and REWIND are in the tests below.
- **The tests:** `weather.sh`, `effectlook.py`, `feetcheck.py`, `foecheck.py`, `shadowlook.py`, `gfxcore.py`, `looks.py`, `look_light.py`, `screen_same.py`; `smoke.py`,
  `sidescheck.py`, `cast/castcore.py`, `tethercheck.py`, `hpbars/hpbars.sh`, and `--quick` of `rewindcheck.py`, `misscheck.py`, `chargecheck.py`, `hpcheck.py`;
  `menushots.py`, `menurenders.py`, `tourcheck.py`, `cardsmenu.py`: 0 failed. Not run: `textfit.py`; the page's tests (the Link page
  didn't change).
- **Without RIM LIGHTING.** The list above ran with it in. What is built draws as that did with it switched off, to the bit: every mix of the five with none, all and
  two mixes of 0.65's eight, half of them in the rain, some under a screen look (128 mixes over 20 frames of ten stretches). The core built on the PC is the tested one
  byte for byte. Run again after it came out: `weather.sh`, `effectlook.py`, `shadowlook.py`, `looks.py`, `look_light.py`, `screen_same.py`, the menus' four, and the interface
  over the 50 stretches.
- **Known:** on map 142, 36 pixels that aren't water are marked as water; on the other 49 maps none are, and none are missed.

**What it costs on this PC** (a phone's numbers: none yet):

- **The core.** GRAPHICS adds .034 to .145 ms to a frame of 2.2 to 2.6 ms at eight places; 0.65's added .040 to .153. At one place alone .055 ms more than 0.65 at most.
- **The drawing**, 1920 x 1075 in Chromium's software GL, where COLOR AND VIGNETTE alone takes 38 ms, most of it the bench's own: DAPPLED SUNLIGHT
  +0.7, WATER EFFECTS +1.1, AMBIENT PARTICLES too little to tell, MAGIC LIGHTING +3.1 during a Fireball, HEAT HAZE +7.0 (it works at the screen's size, the others at the
  game's). 0.65's eight 50 to 60 ms, everything on 53 to 67 (0.8 of it RIM LIGHTING's, gone since): 5% more, 13% in the desert.

**Only a device can show** (nothing of 0.66 has run on one): that the programs the switches can make compile (`effectlook.py` draws with 52 of them) and look right on the Adreno; the speed (SHOW FPS's
GFX figure with each switch, and with all); DEPTH BLUR's new strength at a real screen's size; the glints and motes on a small screen; the
drawing thread starting again (screens swapped, the app left and opened) with the new effects on; the 15 rows of GRAPHICS by the real pad; the five
switches after a real restart (they are kept by the same list as the eight before them, `GFX_KEYS`).

## 0.72: the Mana Tree's last scene

The three who stand under the Mana Tree at the end of the Pure Land (map 236) shone: pale, with a white halo round each of them.

- **Pale: the game's own.** That map is the only one of the game that blends sprites with the layer behind them (its blend number, header byte 4, is `0A`), for the beams of light near its end. Until then three stand-ins (kinds `8A` to `8C`, records 3 to 5) are there in the heroes' place, of palettes the blend takes in.
- **The halo: GLOW's.** It lets see-through sprites shine more than twice as much as solid ones, as magic and sparks are, and took the three for magic. Light added round them, on average: 18.8 of 255, where people elsewhere have 0.7 to 2.6.
- **Now they are drawn solid** until the white flash, in the colours they have everywhere else (`somwide.inc`, `treeSolid`: while all three records are of those kinds, the sprites' colour maths is off for each line, after the game has set the line up and before it is drawn; `interface.cpp`, `dualLineSolid`). In the packet they are people like any others, so GLOW and SHADOWS treat them so. It is the drawing alone, WIDESCREEN on or off: the game's memory and registers stay its own. From the flash on, beams and all, the picture is the game's.
- **And a see-through pixel is somebody's only where its record has the game's own oval** (`somgfx.inc`, `GfxFoot.folk`); the renderer lets somebody seen through shine less than anybody solid (.30 for .55: such colours are pale already). The beams' records have no oval: their pixels are nobody's, they shine as before, and SHADOWS gives them no shadow.
- **Nothing else changes:** the blend is the map's own, set as it loads, and no spell touches it (every spell of both casters looked at). 0.71 and this at 117 kept places: the picture, the memory and the packet the same. `tests/treecheck.py` has the scene.

## The two paths

- **Everything off:** the picture goes exactly as in 0.58. The core writes nothing extra, no thread runs, `GameView.onDraw`
  draws the core's bitmap.
- **Anything on:** `Gfx` (a thread with its own OpenGL ES 2 context, Portrait of Ruin Dual's test build's way) takes the
  waiting pictures from `FrameQueue` in `onDraw`'s place, draws each into an `ImageReader`'s surface at its size on the
  screen (1440 tall at most), and hands it back as a hardware bitmap (`Shot`) with the HP bars, MISS and charge meter that
  belong to that picture. `GameView` draws the shot where its own bitmap would be. So SWAP SCREENS, the messages, the cards
  and the thumbnails (always the plain picture) didn't change.
- **Android 10 or newer** (`Bitmap.wrapHardwareBuffer`). Below that the page is dimmed: THESE NEED ANDROID 10 OR NEWER.
- **A failure** anywhere on the thread ends it, `GameView` goes back to the plain path, and the page is dimmed until the app
  starts again: THIS DEVICE COULD NOT RUN THEM (`fxCant`, the reason in logcat, tag `SoMDual`).
- **SHOW FPS** adds `GFX x MS`: a picture's time on that thread, the drawing finished (`glFinish`).

## What the core gives (`native/somgfx.inc`)

With `dual_gfx` on (any effect; SCREEN LOOK alone needs nothing) the patched `line.cpp` writes a byte a pixel:
the layer that shows, see-through or not, its priority. `som_gfx` makes a packet of it: 32 ints (sizes, flags, the map, the
picture's place in the world, the focus row, the scene's light) and a class a game pixel: backdrop, ground, overhead, sprite,
interface, water. It only reads.

**The far view (0.62):** on six maps (`gfxFar`) layer 2 behind the sprites is a painted sky with the land far under it, and the
backdrop's colour is that sky's. Those pixels are the backdrop's class with the see-through bit (`0x10`), which a plain
backdrop never has: the shader's `kind()` gives .5 for them. No cloud shade, no figure's shadow and no glow fall there; the
rays do. The game changes its map's number up to 1.9 s before the old place has faded from the screen, so the core takes a new
one only once the picture is dark (`gfxMap`, 3 s at most), as the renderer does for the light and the weather.

**The feet (0.61, SHADOWS):** ints 11-25 are up to 15 figures' feet on the picture: `(x + 512) | (y + 256) << 11 | left / 2 << 21 |
right / 2 << 26 | in the air << 31` (the last since 0.65: no long shadow then), left and right how far the figure reaches to each side; 0 is none. From the party's, people's and monsters'
records (`$7E:E000 + k * $200`: +$20/+$22), kept a frame back, since the picture is drawn from the OAM the game built a frame
before, and read again after a state load or a step of REWIND (0.62). A jump leaves the shadow on the ground. The reach is the sprite pieces' own; a boss has none in its record, so it is
measured on the picture (`gfxReach`), and since 0.65 its place is the ground under it, not its record's. A record not in use is parked at 0, 0 and left out. **Only who the picture shows (0.62):**
one of a person's pieces must be among the sprites the picture was drawn from, the same character at the same x and about the same
y (with 4 frames' grace). A boss is there while its own oval is among the sprites (0.65; the same grace, as it is drawn every other
frame), and in the first frames after a state load, or for a Brambler, while sprite pixels stand over its feet (0.62's rule).

**Whose a pixel is (0.65):** the lowest four bits of a sprite pixel's class are the record it belongs to + 1, 0 for nobody (a number, a spark, an
oval). `gfxFrame` finds the sprites that are the records' own pieces, `gfxMark` the pixels of theirs that show. A boss's parts aren't in its
record: its own are the sprite pixels over its feet that are nobody else's, less its oval (known by its colour as well, since the legs stand on it).
Since 0.66 a living ghost's are its own as well (`burst`), and int 3's bit 4 says a boss is alive in the room, so a sprite pixel that is nobody's may be its.

**Still water (0.66, WATER EFFECTS):** the class of see-through tiles (5) is water, and as well fog, a cloud's shade or a treetop's edge. So a pixel of water that
lies still has 1 in its lowest four bits: `0xB1` where one can wade, `0x31` for the rivers and ponds nobody steps into, which are drawn as see-through ground. Which
they are goes by the tile, not the colour: `gfxWaters` lists the 50 maps (each looked at) and how its water is drawn, `gfxStill` that kind's tiles, and `gfxWet` reads
the tiles the picture is drawn from in video memory as each batch of lines is done, the sides' too.

**The spells' lights (0.66, MAGIC LIGHTING):** after the classes come up to six ints, as many as int 3's bits 24-26 say: `(x + 64) | (y + 32) << 9 | how many
sprites are together there << 17 | the spell << 20 | whose record << 26`. A record is busy while a spell is on it or it throws one, and what it carries then is the spell's
sprites; the spell is known by the script the effect runs (`gfxSpell`), and for the one who throws it by the record's own word. The place is the thickest of its
sprites among those the picture was drawn from. `..\RAM-MAP.md`, "What a spell shows, and which water is which".

**How each shadow lies (0.64):** ints 26-31 are three 64-bit numbers with 12 bits a foot, five feet to each: `(the soft spot's middle from
the feet + 32) / 2 | (half its width - 4) / 2 << 5 | how much of a shadow there is, 0 to 7, << 9`. Bits 8-22 of int 3 say whose the feet
are: the records, in the order of the feet. How much there is: the door's rule and what hides the feet, the smaller the less; none (0.65) for whom
the game gives no oval (`GfxFoot.bare`). In the air the spot is the game's oval: its middle 0, its half width the oval's and 6 more.
The shader gets each foot's spot, how much, and whose it is with how much of the long shadow lies (`uE`: the record + 1 + .9 of that, which goes
to 0 within a few pictures as they leave the ground). All of it goes
by what is in memory at that moment and nothing before it, so a state load or a step of REWIND says what that moment said. A figure is drawn
-1 to 14 px above its record's place by kind; `gfxHigh` is that, the height most of its pieces are at in the sprite table (one piece alone can
match a twin right behind).

- **The interface** (the HUD, windows, text, the ring's icons) is left out of every effect but the screen look, and taken
  from the plain picture last. The windows are hatched, so gaps up to 3 pixels between interface pixels count as interface.
  With the ring open the first 64 of the 128 sprites are the ring's, and the HUD's faces and everyone else come after them: that
  tells its icons from people at the same priority (0.62).
- **On a flight with Flammie** (mode 7) only GLOW, COLOR AND VIGNETTE and SCREEN LOOK act: there are no layers to go by.
- **Water** is drawn over the characters' legs, as treetops are, but see-through: it throws no shadow and takes none.

## Things found on the way

- **The map's number changes at a door while the old room is still in full view.** Rays and focus snapped a moment early.
  `GfxRenderer` keeps the old map's light until the packet says the screen is dark (light 12 or less), 3 s at most; a state
  load switches at once (`Over.loads`, `anew()`).
- **Walls are made of both overhead and ground tiles.** Shadows fell in the middle of them until the two sides' colours were
  compared: the same colours, no edge, no shadow.
- **What is drawn over the curved glass must be bent too.** The HP bars, MISS and the charge meter go through
  `GameView.bend`; taps on the pages through `SomScreen.from`.
- **One program a set of effects** (`#define`), only its own code in it, `highp` in every fragment shader: one shader with
  everything has come out wrong on the Duo's Adreno before (Portrait of Ruin Dual).

## Tests

The app's own `GfxRenderer.java` runs on the PC: its GL calls are written down by a stand-in `GLES20` and run again in
Chromium's WebGL. That shows what the shaders draw. It says nothing about a phone's driver, or its speed.

| Test (WSL, from `som-dual`) | Checks |
|---|---|
| `bash tests/gfx/weather.sh [FOLDER]` | (0.61) `GfxWeather` and `GfxMaps` as the app has them: one roll a new place, none while they stay, rain from place to place until indoors, never on a map it doesn't belong on, and with the real dice 6.2% of 160,000 arrivals; 1,024 checks. (0.62) `StateTest.java`: what `GfxRenderer` remembers from picture to picture, over a GL that only writes down what it is told: a door's old light until the dark, pictures without a packet, looping maps both ways, the clock's round and every rate in the shaders, the rain along its streaks; (0.64) each shadow there at once under whoever comes and eased for whoever was there, by the record; (0.65) the long shadow gone while its owner is in the air and made of their pixels alone, and whoever is killed: theirs neither grows nor slides as it goes; 1,872 checks (1,862 with 0.65's shaders: it counts every rate in them). (0.66) `LightTest.java`, only where `GfxMaps` has `floats`: which of the 512 maps each new effect is on; rings by steps and none at rest, ten at most; a light for each of the 42 spells and for nothing else, up in a few pictures, following, kept while its sprites blink, gone soon after the last, two and six at once; the particles staying with the map, inside a palace's walls only; all of it going on over a looping map's seam and gone at another place and after a state load; none on a white flash, on a faded picture or in the rain; 1,582 checks. Three seconds. FOLDER: an older build's three `Gfx*.java` (0.61's fail 12) |
| `python3 tests/gfx/effectlook.py [OUT.png]` | (0.66) The five as they are drawn, on made-up pictures through the bench, each beside the same picture with everything off: which kinds of pixel each may touch, and never the interface; nothing changed in a house or, of the sun's, in the rain; a flash, a picture faded to black and a title out as they went in; a ring where somebody wades and none where they stand; many spells in one place and nothing white; and no program of any set of effects with more than the 8 textures every OpenGL ES 2 phone has. 83 checks, under 10 s, no game art |
| `python3 tests/gfx/feetcheck.py` | (0.61) The packet's feet against the game's records and the sprites in the picture, walking, jumping and fighting, at 72, 40 and 0 a side and at a map's edge; (0.62) the first picture after a state load, and 60 steps of REWIND against the packets those moments had; no feet for anybody the picture doesn't show, over the opening's and the ending's scenes that hide somebody (0.61's driver fails all three); (0.64) the soft spot under the figure's lowest rows, still under three merchants who dance on the spot, at most 2 px from side to side under heroes walked and run all four ways, and at eight doors: all of the shadow until the door is taken, then less with each step into a wall and none behind it, all of it kept on a way out in the open; and at every look whoever stands behind something wide has as much of a shadow as their feet show, and all of it behind something small, worked out again from the sprite table and the sprites' graphics (0.63's driver fails 43 times); (0.65) whoever has no oval in the game, no shadow. About 25 s |
| `python3 tests/gfx/foecheck.py [--all] [--only 0,41,x104] [--jobs N] [-v]` | (0.65) Shadows under enemies, played: 18 kinds of monster alive, hurt and killed, and 14 boss rooms fought, won, stepped back through and loaded from a state. One shadow in the air and that the game's oval; none from the moment somebody dies; none of a ghost; every sprite pixel its owner's by the sprite table, a number's nobody's, a living ghost's its own (0.66); a boss's spot where its own oval is and gone when that is. 0.64's driver fails 77 times. About 30 s with 6 drivers; `--all`: all 84 kinds and 38 rooms, 95 s with 12 (a driver takes 400 MB) |
| `python3 tests/gfx/shadowlook.py [OUT.png]` | (0.65) SHADOWS as they are drawn, on made-up pictures through the bench: on the ground the spot and the figure's shape; a number over it, or somebody behind, no part of it; in the air the oval alone; none of whoever has none. 22 checks, about 40 s, no game art |
| `tests/gfx/packet.py` | (0.65) The packet's reader and the game's rules (the sprite table, the oval, whose piece a sprite is), which `feetcheck.py` and `foecheck.py` share |
| `tests/gfx/shadowstates.py [--again]` | (0.64) Makes the 15 places those checks play in, once, into `~/som-work/states/shadows`; (0.65) `foe(kind)`, one monster of a kind beside the party, and `boss(map)`, a boss met, each made the first time it is asked for |
| `python3 tests/gfx/gfxcore.py` | The core's side over 17 states: `dual_gfx` off gives 0.58's picture and work memory byte for byte, on gives the same as off; the packets, whose a pixel is on sprites alone (0.65); (0.62) the far view on the six maps that have one and nowhere else, and through six doors kept until the dark; the ring opened over every story save and in the shops: its icons interface, everybody else still a sprite; the cost; (0.66) the still water's mark on see-through pixels alone, and the lights' tail as long as int 3 says. 345 checks, about 30 s. Needs 0.58's driver at `~/.cache/som-dual-build/out/host/drive058` |
| `python3 tests/gfx/looks.py OUT` | SCREEN LOOK on the menu and the Link page: each look, real taps on the curved glass, a lost context, no WebGL, off again, and nothing of it in the Link; since 0.62 each look's brightness as light (sRGB undone), within 15% of the page's without it. 263 checks (203 before 0.66's five more rows) |
| `python3 tests/gfx/look_light.py` | (0.63) Each look's light patch by patch and each of its lines against the next, on a made-up card, at every size the game and the pages are drawn at. 247 checks, about 30 s |
| `python3 tests/gfx/screen_same.py` | The look's shader in `GfxRenderer.java` and `som-link/page/screen.js` is the same text; (0.66) the thirteen switches agree in the menu, the settings and the renderer: each row its own effect, each setting its own bit |
| `python3 tests/gfx/gfxframes.py` | Makes the frames the bench draws (`~/som-work/gfx/pk`) |
| `tests/gfx/gfxbench.py` | The bench itself (`Bench(w, h).run(jobs)`), for renders |
| `python3 tests/menushots.py OUT` | The GRAPHICS page: every switch by presses, SCREEN LOOK round its four, dimmed with its reason; since 0.66 the pad walked down and up its 15 rows at six sizes, the focused row and its tip always in view |

The bench's `fx` takes 65536 as "it rains where it can" (never otherwise; 1024 until 0.65, a switch's own bit since 0.66), so a picture doesn't hang on the dice.

Renders (game art, local only): `..\..\Renders\graphics-0.59`, `graphics-pass 2026-12-24`, `graphics-0.61`, `graphics-0.62`, `graphics-0.66` (`index.html`: each of 0.66's effects and
the smaller DEPTH BLUR in play, off and on, with the strengths turned down too).
