/* somgfx.inc - GRAPHICS (0.59): what every pixel of the picture is, for the app's effects (Gfx.java, GfxRenderer.java).
 * The effects are light, depth and weather over the game's picture, after the games that show pixel art in a lit, deep
 * scene (HD-2D); each has a switch of its own in SETTINGS > GRAPHICS.
 *
 * With dual_gfx on, the patched line.cpp writes a byte a game pixel beside the picture (dual_layers): the layer that shows
 * (bsnes's Source: 0 BG1, 1 BG2, 2 BG3, 3 BG4, 4 and 5 sprites, 6 the backdrop; 7 on a hires line) << 5 | 0x10 where it is
 * see-through (colour maths with the sub screen) | its priority (at most 12). Off (the default) dual_layers is null and
 * nothing is written: the picture's path is 0.58's.
 *
 * som_gfx turns that into a packet for the GPU, after a frame: GFX_HEAD ints, then a class a pixel (G_*, << 5, | 0x10
 * see-through; a sprite's lowest 4 bits: whose it is). Reads only: nothing here writes to the game.
 *  - The field (mode 1): the game's sprites stand at priority 6 or 9 and its tiles at 4/5 (behind them) or 7/8 (before
 *    them: treetops, roofs, the rails of a bridge). Water is a "before" tile too, but see-through, so legs show in it: that
 *    is G_THIN, which throws no shadow and takes none, or a river would darken its banks.
 *  - What is read, not looked at, is G_UI and no effect touches it: BG3 (the HUD's bars, the windows and their text), the
 *    HUD's faces (sprites with characters $E8-$EF at y 200), the ring's icons while it is open: with the ring drawn the first
 *    64 of the 128 sprites are the ring's, and the HUD's faces and everyone else come after them (0.62; until then it was every
 *    sprite at the front priority, the leader too in most houses, who lost their colours as the ring opened). The windows are
 *    hatched, the field showing between their pixels, so gaps of up to 3 pixels between two G_UI pixels are G_UI as well.
 *
 * SHADOWS (0.61): head[11..25] are where everyone stands,
 * for the renderer to lay each one's own shape on the ground from there: the records' feet (+$20/+$22, the ground under them
 * whatever their height +$45), kept a frame back, since the picture is drawn from the OAM of the frame before (hpFrame), and
 * how far they reach to each side, from their pieces (+$90). A boss drawn by the boss-part drawer has no pieces: its reach is
 * measured on the picture, the sprite pixels that go on from its feet. A record not in use is parked at 0, 0. After a state is
 * loaded or a step taken back the records are read again (gfxAgain, 0.62), or the picture after it had the feet of before.
 * Only who the picture shows (0.62): a scene can hide somebody and keep their record going (the opening's log, the ending), and
 * a shadow lay there under nobody. So one of their pieces must be among the sprites the picture was drawn from, the same
 * character at the same x (143 saved states, 16,346 people drawn: none missed for a frame); a boss, who has no pieces, must have
 * sprite pixels over its feet.
 * Under the feet, and only on the ground (0.64). Until then three things looked wrong: people who turn on the spot cut into
 * their own shadow, the party's stayed behind on the wall for a moment at a door, and a hero's swung from side to side with
 * every step, most of all on the way up. So head[26..31] say for each foot where the figure really touches
 * the ground (gfxBase: the pixels of its pose's lowest rows, from the sprites' own graphics) and how much of a shadow it has, and
 * head[3] whose feet they are. Until then the soft spot lay in the middle of the pieces: a merchant spinning on the spot threw it
 * 14 pixels from side to side with their arms, a hero walking or running up to 14 with their steps. A hero going in by a door is
 * walked on up the wall over it, out of sight behind the lintel, while the picture fades: their shadow lay on the house's front
 * (gfxGround). And somebody standing behind a tent or a counter threw theirs on the front of it, a monster buried in the sand on the
 * sand over it (gfxBase's hidden).
 * One shadow each, and their own (0.65; until then a flying enemy had two, and a killed one's grew as wide as the burst it
 * went up in). The game draws a hard oval on the ground under everybody ($C0:E760), however high they fly:
 *  - In the air ($45, 4 pixels or more) the oval is where the shadow is, so the soft spot keeps to it, a rim round it, and a bit of the
 *    foot (31) tells the renderer to let the long shadow go, which lay apart from it: every flier, 11 species that never land, and
 *    everybody's hop.
 *  - Whom the game gives no oval has no shadow (GfxFoot.bare): the ghosts, and everybody from the moment they die. The burst they go up
 *    in is drawn from the same record, up to 72 pixels wide.
 *  - A boss draws its own oval, 32 or 64 wide, every other frame (GFX_OVALS; 39 rooms looked at): its spot is there, and goes when that
 *    goes (it leaps out of the picture, digs in, has blown up). It was at the boss's place, which for the three dragons is 32 pixels
 *    over the ground, behind their legs. Of the eleven kinds with none (the walls and their eyes, the Lich, the snakes) only the
 *    Bramblers keep mine.
 *  - The long shadow is made of the figure's own pixels only: each sprite pixel says whose it is (gfxMark), its record + 1 in its
 *    lowest 4 bits. Until then any sprite over the feet was in it: the numbers of a hit, sparks, whoever stood behind. Since 0.66 the
 *    ghosts' pixels are theirs as well, for DAPPLED SUNLIGHT and MAGIC LIGHTING; only the burst of a death stays nobody's.
 *  - One map of the game blends sprites with the layer behind them, the Mana Tree's last scene (236): the three who stand there, by the
 *    game's own hand pale and seen through, and later the beams of light. A see-through pixel is somebody's only where its record has
 *    the game's oval (0.72): so GLOW lights the beams as magic and leaves the three alone, and a beam casts no shadow.
 *
 * A painted sky (0.62): on six maps layer 2 behind the sprites is a view far off, the sky with its clouds and the land under it,
 * and the backdrop colour is that sky's (every outdoor map's layers looked at, 1,382 places). No shade of clouds, no figure's
 * shadow and no glow belong on it, and it greys over in the rain: such a pixel is G_BACK with the see-through bit, which a
 * plain backdrop never has. The game changes its map's number up to 1.6 s before the old place has faded from the screen, so the
 * number is taken only once the picture is dark (gfxMap), as the renderer takes the light and the weather.
 *
 * Still water (0.66, WATER EFFECTS): a G_THIN pixel can be water, and as well a cloud's shade, fog or a treetop's edge. So the maps
 * that have water one can wade in were looked at one by one (gfxWaters: 33 of them) and which of their tiles are water that lies
 * still (gfxStill), not a fall, not foam, not a bank: such a pixel has 1 in its lowest 4 bits. The tile is the one the picture was
 * drawn with, read out of video memory as each batch of lines is done (gfxWet), the sides' tiles still in it.
 * The rivers and ponds of the woods and towns nobody can step into (WET_RIVER, 17 more maps) are layer 1's brown bed, half blended with
 * layer 2's blue: ordinary ground (G_GROUND) that is seen through where the blue is and nowhere else, the lilies, the bridges and the
 * banks cut out of it, so those pixels have the 1 as well, for the glints and to keep the sun's patches (DAPPLED SUNLIGHT) off them.
 * Not in: the castles' moats, the sea, Todo Village's ice.
 *
 * The spells' light (0.66, MAGIC LIGHTING): after the classes come up to GFX_LIGHTS ints, as many as head[3]'s bits 24-26 say, one for
 * each place a spell is at work on the picture (gfxLights). While one is, the record it is on (or that throws it) is busy ($60 bit 7;
 * bit 5 as well while it throws) and what it carries (+$D0, their number at +$84) is the spell's, at the front priority, which no
 * weapon ($2x) and no number has. Which spell: the script the effect runs (gfxSpell); for the one throwing +$170. Not +$10A, the last
 * spell that landed: it stays, and a Candy used later would shine as that one. The items play spells' own scripts, so they shine as those
 * do: Candy, Chocolate and Royal Jam as Cure Water, the Medical Herb as Remedy, the Cup of Wishes as Revivifier, the Moogle Belt, the
 * Midge Mallet and the Barrel as Change Form. The pieces are on the picture wherever the spell throws them: a light is where its sprites
 * really are. */
extern "C" { unsigned char *dual_layers; }
static uint8_t gfxRaw[SOM_MAX_W / 2 * 240];

enum { G_BACK = 0, G_GROUND = 1, G_OVER = 2, G_SPRITE = 3, G_UI = 4, G_THIN = 5, G_OVAL = 6 };      /* the last in here only: a boss's own oval, a sprite like any in the packet */
enum { GFX_HEAD = 32, GFX_FEET = 11, GFX_MORE = 26, GFX_MAGIC = 0x31474D53 };       /* "SMG1"; 15 feet from int 11, more of each from 26 */
enum { GF_FIELD = 1, GF_MODE7 = 2, GF_RING = 4, GF_PLAY = 8, GF_BOSS = 16 };      /* GF_BOSS (0.66): one is alive in the room, so a sprite's pixel that is nobody's can be its */

enum { GFX_KEEP = 4, GFX_GONE = 255 };                  /* frames somebody not among the sprites keeps their shadow; not seen at all */

/* A boss's own oval by its kind, from 87: the character on each side of its middle, 2 or 4 (32 pixels wide) or 8 (64, with a 6 at each
 * end); 0 none. */
static const char GFX_OVALS[] = "80448848" "28048844" "04008088" "84288884" "84020080" "0";
/* air: off the ground, away from their shadow. bare: the game gives them no oval; burst: they have died, and that is what is drawn; oval: half its width, mark: a boss's, from the table.
 * folk: with the game's own oval, so a figure and no light. bush: a Brambler, with no oval and a shadow all the same. The first n pieces are the figure, the rest of all what it carries (+$D0: a
 * weapon), drawn with it unless it is on its way through the air. */
struct GfxFoot { bool have, boss, bush, air, bare, burst, folk; int x, y, lo, hi, z, n, all, oval, mark, mx, my, up, face; int8_t dx[30], dy[30]; uint8_t ch[30], at[30]; };
static GfxFoot gfxNow[15], gfxWas[15];                   /* the records as they stand, and as the picture just drawn has them */
static uint8_t gfxUnseen[15];                            /* for how many frames running the picture hasn't shown them */
static int8_t gfxHigh[15];                               /* how far above its record's place each is drawn, its height left out */
static struct { uint8_t who, at; } gfxOwn[128];          /* whose piece each sprite is, record + 1 (0 nobody's: a number, a spark, an oval; 255 a boss's oval), and its attributes */
static int gfxSince;                                     /* frames since the last jump (gfxAgain) */
static int gfxMap = -1, gfxWait;                         /* the map the picture is of; how long the game has said another */

/* A spell at work on a record, or on its way from it (fly): its number, 0-41, and its pieces' characters and attributes, flips left out. */
enum { GFX_LIGHTS = 6, GFX_NEAR = 24, SPELLS = 42 };
struct GfxCast { bool fly; uint8_t id, n, ch[12], at[12]; };
static GfxCast gfxCastNow[15], gfxCastWas[15];
static uint8_t gfxCastOf[128];                           /* whose spell each sprite is a piece of, record + 1 */
/* Where the spells' scripts start in bank $D0 (the table at $D0:2AA8, 64 bytes a spell, five strengths of 8: the lowest of each spell's):
 * they lie in the spells' order, each strength of one before the next one, after them (96EC) what is thrown, then (974E) the Walnut's. */
static const uint16_t gfxScript[SPELLS] = {
  0x8986, 0x8A0C, 0x8A85, 0x8AED, 0x8B02, 0x8B24, 0x8B4C, 0x8BA0, 0x8C86, 0x8CC6, 0x8CDB, 0x8CEF, 0x8D39, 0x8DB8, 0x8E09, 0x8F19, 0x8F2D, 0x8F56, 0x8FA4, 0x8FCB, 0x90BB,
  0x9108, 0x911D, 0x9147, 0x915E, 0x917B, 0x91AF, 0x9291, 0x92A5, 0x92DE, 0x92F3, 0x9326, 0x9374, 0x93A1, 0x942F, 0x946F, 0x949C, 0x94F7, 0x95E5, 0x9657, 0x966B, 0x96AE };
/* The spell whose effect a busy record (r) shows, or -1: where its script is (+$FC), or will go on (+$5E) while it runs a part that they all share. */
static int gfxSpell(const uint8_t *r) {
  unsigned p = r[0xFC] | r[0xFD] << 8; if (p < gfxScript[0] || p >= 0x9800) p = r[0x5E] | r[0x5F] << 8;
  if (r[0x60] & 0x20) return p >= 0x96EC && p < 0x974E && r[0x170] < SPELLS ? r[0x170] : -1;
  if (p < gfxScript[0] || p >= 0x96EC) return -1;
  int i = 0; while (i < SPELLS - 1 && p >= gfxScript[i + 1]) i++;
  return i;
}

/* The records as they stand, into gfxNow. */
static void gfxLoad() {
  const uint8_t *r = (const uint8_t *)SuperFamicom::dualWram();
  if (!dual_layers || !r) return;
  for (int k = 0; k < 15; k++) {
    unsigned b = 0xE000 + (unsigned)k * 0x200; GfxFoot &f = gfxNow[k]; int n = r[b + 0x83] & 15, kind = r[b + 0x180];
    GfxCast &c = gfxCastNow[k]; c.n = 0;
    int spell = r[b] && (r[b + 0x60] & 0x80) ? gfxSpell(r + b) : -1;
    if (spell >= 0) {
      c.fly = r[b + 0x60] & 0x20; c.id = (uint8_t)spell;
      for (unsigned p = b + 0xD0, i = 0; i < (r[b + 0x84] & 15u) && i < 12; i++, p += 4)
        if ((r[p + 3] & 0x30) == 0x30) { c.ch[c.n] = r[p + 2]; c.at[c.n++] = r[p + 3] & 0x3F; }
    }
    f.boss = k >= 3 && kind >= 87 && kind < 128;
    f.have = r[b] && !(r[b] & 0x80) && (n || f.boss);
    f.x = s16at(r, b + 0x20); f.y = s16at(r, b + 0x22); f.lo = f.hi = n ? -100 : 8; f.z = s16at(r, b + 0x45); f.n = n; f.all = f.boss ? n : n + (r[b + 0x84] & 15);
    /* a boss's $45 is its body over its legs: 64 for the two Beaks as they stand, 31 for Hexas, 8 for Kilroy and Kettle Kin. The three
     * Mech Riders and the three dragons never land */
    bool drake = kind == 0x73 || kind == 0x75 || kind == 0x77, rider = kind == 0x60 || kind == 0x64 || kind == 0x72;
    int up = !f.boss ? 0 : kind == 0x5D || kind == 0x76 ? 64 : kind == 0x6F ? 31 : kind == 0x65 || kind == 0x70 ? 8 : 0;
    f.air = f.z >= up + 4 || (f.boss && (drake || rider)); f.bush = f.boss && kind == 0x67;
    if (f.boss) f.y += drake ? 32 : kind == 0x6E ? 42 : 0;                          /* the ground under them. Aegagropilon hangs from its legs */
    bool oval = (r[b + 0x74] & 0x80) && !r[b + 0x0F] && !(r[b + 0x0E] & 0x80);      /* the game's rule. Its big things in parts (a cannon) have none either, and keep mine */
    f.folk = oval;
    f.mark = f.boss ? GFX_OVALS[kind - 87] - '0' : 0; f.oval = f.boss ? f.mark == 8 ? 32 : 16 : "\x08\x10\x10\x18"[r[b + 0x89] & 3];
    f.bare = k >= 3 && (f.boss ? !f.mark && !f.bush : !oval && (kind < 87 || kind >= 0xF9)); f.burst = k >= 3 && kind >= 0xF9;
    f.mx = s16at(r, b + 2); f.my = s16at(r, b + 4); f.up = r[b + 0x0B] >> 7; f.face = r[b + 0x10];      /* the place on the map, the layer they walk on, the way they face (0 up) */
    for (int i = 0; i < n; i++) {
      int dx = f.dx[i] = (int8_t)r[b + 0x90 + 4 * i]; f.dy[i] = (int8_t)r[b + 0x91 + 4 * i]; f.ch[i] = r[b + 0x92 + 4 * i]; f.at[i] = r[b + 0x93 + 4 * i];
      if (-dx > f.lo) f.lo = -dx; if (dx + 16 > f.hi) f.hi = dx + 16;
    }
    for (int i = n; i < f.all; i++) { unsigned p = b + 0xD0 + 4 * (unsigned)(i - n); f.dx[i] = (int8_t)r[p]; f.dy[i] = (int8_t)r[p + 1]; f.ch[i] = r[p + 2]; f.at[i] = r[p + 3]; }
  }
}

/* Another moment of the game: a state loaded, a step back, the effects switched on. */
static void gfxAgain(bool step) {
  gfxLoad(); gfxMap = -1; gfxWait = 0;
  if (!step) { memset(gfxUnseen, GFX_GONE, sizeof gfxUnseen); gfxSince = 0; }        /* a step of REWIND is a frame away: whoever blinks was drawn just now, and keeps their shadow */
}

/* After every frame. */
static void gfxFrame() {
  const uint8_t *r = (const uint8_t *)SuperFamicom::dualWram();
  if (!dual_layers || !r) return;
  memcpy(gfxWas, gfxNow, sizeof gfxWas); memcpy(gfxCastWas, gfxCastNow, sizeof gfxCastWas); gfxLoad();
  unsigned at[128][5]; for (unsigned j = 0; j < 128; j++) SuperFamicom::dualObj(j, at[j]);
  uint8_t off[128]; memset(off, 255, sizeof off); memset(gfxOwn, 0, sizeof gfxOwn); gfxSince += gfxSince <= GFX_KEEP;
  /* a spell's pieces: every record has characters of its own, so the character and the attributes say whose, wherever they are */
  memset(gfxCastOf, 0, sizeof gfxCastOf);
  for (int k = 0; k < 15; k++) for (int i = 0; i < gfxCastWas[k].n; i++) for (int j = 0; j < 128; j++)
    if ((at[j][3] & 255) == gfxCastWas[k].ch[i] && (at[j][4] >> 8 & 0x3F) == gfxCastWas[k].at[i]) gfxCastOf[j] = (uint8_t)(k + 1);
  for (int k = 0; k < 15; k++) {
    const GfxFoot &f = gfxWas[k]; int8_t votes[33]; int most = 0;       /* the height most of its pieces are drawn at: a twin right behind it has the same characters */
    memset(votes, 0, sizeof votes);
    for (int i = 0; f.have && i < f.n; i++) for (int j = 0; j < 128; j++) {
      if ((at[j][0] & 511) != ((unsigned)(f.x + f.dx[i]) & 511) || (at[j][3] & 255) != f.ch[i]) continue;
      int d = (int8_t)((f.y + f.dy[i] - f.z - (int)at[j][1]) & 255);       /* -1 to 14 by kind (hpMeasure) */
      if (d >= -8 && d <= 24 && ++votes[d + 8] > most) { most = votes[d + 8]; gfxHigh[k] = (int8_t)d; }
    }
    if (f.have && f.mark) for (int j = 0; j < 128; j++) {                /* a boss's oval: pieces of 16 on both sides of its middle, the right ones mirrored */
      int dx = (int)((at[j][0] - (unsigned)f.x + 32 + 8) & 511), up = (int8_t)((f.y - (int)at[j][1]) & 255), i = dx >> 4;
      if (i > 3 || (int)at[j][3] != (i == 1 || i == 2 ? f.mark : f.mark == 8 ? 6 : -1) || (dx & 15) < 6 || (dx & 15) > 10 || up < 7 || up > 13) continue;
      gfxOwn[j].who = 255; gfxOwn[j].at = i > 1 ? 0x42 : 2; if (i == 1) most = 1;
    }
    if (most) gfxUnseen[k] = 0; else if (gfxUnseen[k] < GFX_GONE) gfxUnseen[k]++;
    /* which sprites are its own: those at its pieces' places (2 pixels off for a moment, shaken by a hit), the nearest of twins */
    for (int i = 0; f.have && !f.burst && i < f.all; i++) for (int j = 0; j < 128; j++) {
      if ((at[j][3] & 255) != f.ch[i]) continue;
      int dx = (int)((at[j][0] - (unsigned)(f.x + f.dx[i]) + 256) & 511) - 256, dy = (int8_t)((f.y + f.dy[i] - f.z - gfxHigh[k] - (int)at[j][1]) & 255), d = abs(dx) + abs(dy);
      if (abs(dx) <= 2 && abs(dy) <= 2 && d < off[j]) { off[j] = (uint8_t)d; gfxOwn[j].who = (uint8_t)(k + 1); gfxOwn[j].at = f.at[i]; }
    }
  }
  int map = (int)(r[0xDC] | r[0xDD] << 8) & 0x1FF; unsigned io[6]; SuperFamicom::dualLineIo(113, io);
  bool dark = (io[5] >> 8 & 1) || !(io[5] >> 4 & 15);
  if (map == gfxMap) gfxWait = 0;
  else if (gfxMap < 0 || dark || ++gfxWait > 180) { gfxMap = map; gfxWait = 0; }
}

static bool gfxOption(const char *key, bool on) {
  if (strcmp(key, "dual_gfx")) return false;
  if (on != (dual_layers != nullptr)) {
    memset(gfxRaw, 6 << 5, sizeof gfxRaw); memset(gfxNow, 0, sizeof gfxNow); memset(gfxWas, 0, sizeof gfxWas);
    memset(gfxCastNow, 0, sizeof gfxCastNow); memset(gfxCastWas, 0, sizeof gfxCastWas); memset(gfxCastOf, 0, sizeof gfxCastOf);
    dual_layers = on ? gfxRaw : nullptr;
    gfxAgain();                                           /* the pause menu runs one frame to show a switch's effect: its shadows too */
  }
  return true;
}

/* The maps with a painted sky: Lofty Mountain and its ending, the Mandala Temple, the castle's and the Lighthouse's roofs, the
 * ending's snowy cliff. */
static bool gfxFar(int map) { return map == 0x03E || map == 0x040 || map == 0x064 || map == 0x06E || map == 0x096 || map == 0x0B4; }

/* The maps with water that lies still and shows as such on the picture (0.66), by the tiles it is made of: the rivers and lakes outside (the
 * Upper Land's, the Gaia's Navel's), the Water Palace's (its courtyard, the sea by it, the sewers), the caves', the Pure Land's, and the
 * two pools of the Hydra's place, which are layer 1; last the rivers and ponds nobody steps into, layer 2 under the bed. All of them walked
 * over by eye with the mark laid on, 389 maps. */
enum { WET_OUT = 1, WET_PALACE, WET_CAVE, WET_PURE, WET_HYDRA, WET_RIVER };
static int gfxWaters(int map) {
  switch (map) {
  case 0x019: case 0x065: case 0x06D: case 0x080: case 0x081: case 0x082: case 0x098: return WET_OUT;
  case 0x014: case 0x067: case 0x087: case 0x088: case 0x089: case 0x08B: case 0x08C: case 0x08E: case 0x08F: case 0x0C3: case 0x19C: case 0x19D: case 0x19F: return WET_PALACE;
  case 0x049: case 0x113: case 0x115: case 0x116: case 0x11C: case 0x11D: case 0x11E: case 0x142: return WET_CAVE;
  case 0x0B2: case 0x0CB: case 0x0DD: return WET_PURE;
  case 0x1B2: case 0x1B3: return WET_HYDRA;
  case 0x010: case 0x013: case 0x017: case 0x027: case 0x028: case 0x031: case 0x034: case 0x035: case 0x036: case 0x037: case 0x03F: case 0x068: case 0x06A: case 0x084: case 0x090: case 0x099: case 0x0A8: return WET_RIVER;
  }
  return 0;
}
/* Is a tile (its word: priority $2000, palette, number) such water? The falls, the foam and the spray are others. */
static bool gfxStill(int kind, unsigned word) {
  unsigned t = word & 0x3FF, p = word >> 10 & 7;
  if (kind == WET_RIVER) return !(word & 0x2000) && p == 7 && t >= 0x330 && t <= 0x345;
  if (!(word & 0x2000)) return false;
  switch (kind) {
  case WET_OUT: return p == 6 && ((t >= 0x170 && t <= 0x1AB) || (t >= 0x330 && t <= 0x345));
  case WET_PALACE: return p == 6 ? t >= 0x330 && t <= 0x345 : p == 7 && ((t & 0x3EE) == 0xE0 || (t >= 0x101 && t <= 0x103) || (t & 0x3EE) == 0x10A || t == 0x112);
  case WET_CAVE: return p == 7 && ((t >= 0xA0 && t <= 0xAA && t != 0xA3) || (t & 0x3FE) == 0xB8 || t == 0xEB || t == 0x10F);
  case WET_PURE: return p == 7 && ((t >= 0xF3 && t <= 0xFF) || t == 0x102 || (t & 0x3FE) == 0xAA || (t & 0x3FE) == 0xA4);
  case WET_HYDRA: return p == 5 && t >= 0x331 && t <= 0x336;
  }
  return false;
}
static uint64_t gfxWetRow[240];                          /* a line of the picture: which of the 64 tiles round its layer are such water */
static int16_t gfxWetAt[240];                            /* and how far into them the game's x 0 is */
static int gfxWetOf = -1;                                /* the layer whose pixels are it, 0 or 1; -1 none on this picture */
static uint8_t gfxWetAs;                                 /* and the class such a pixel has */
/* After a batch of lines is drawn, from its first one on: what comes after is a later batch's, which writes over it. */
static void gfxWet(unsigned start) {
  const uint8_t *r = (const uint8_t *)SuperFamicom::dualWram(); const uint16_t *v = (const uint16_t *)SuperFamicom::dualVram();
  int kind = dual_layers && r && v ? gfxWaters(gfxMap < 0 ? (r[0xDC] | r[0xDD] << 8) & 0x1FF : gfxMap) : 0;
  if (start <= 1) gfxWetOf = -1;
  if (!kind) return;
  int n = kind == WET_HYDRA ? 0 : 1; uint64_t row[32]; const uint16_t *at = v + (n ? 0x3800 : 0x5000);
  for (int y = 0; y < 32; y++) { row[y] = 0; for (int x = 0; x < 64; x++) if (gfxStill(kind, at[(x & 32) * 32 + y * 32 + (x & 31)])) row[y] |= (uint64_t)1 << x; }
  if (start <= 1) memset(gfxWetRow, 0, sizeof gfxWetRow);
  for (unsigned y = start; y < 240; y++) {
    unsigned o[8]; SuperFamicom::dualLineBg(y, o);
    gfxWetRow[y] = o[0] == 1 && o[1] == 0x5000 && o[2] == 0x3800 && (o[7] & 15) == 5 ? row[(y + o[4 + 2 * n] & 255) >> 3] : 0;
    gfxWetAt[y] = (int16_t)((o[3 + 2 * n] + (unsigned)dual_shift[n]) & 511);
  }
  gfxWetOf = kind == WET_RIVER ? 0 : n; gfxWetAs = (uint8_t)((kind == WET_RIVER ? G_GROUND : G_THIN) << 5 | 0x10);
}

/* Where the spells are at work on the picture (left: where the game's x 0 is on it), an int each into out, how many: x + 64 (9 bits),
 * y + 32 (8), how many pieces are together there (3, at most 7), which spell (6), whose record (4). One for each record a spell is on, at the
 * thickest of its pieces (the ice has sparks falling all over the picture and its crystal on the target); for the one who throws, up to
 * three, one a thing thrown. With the ring open the first 64 sprites are the ring's. */
static int gfxLights(uint8_t *out, int w, int h, int left, bool ring) {
  int n = 0;
  for (int k = 0; k < 15 && n < GFX_LIGHTS; k++) {
    int x[128], y[128], m = 0;
    for (int j = ring ? 64 : 0; j < 128 && gfxCastWas[k].n; j++) {
      if (gfxCastOf[j] != k + 1) continue;
      unsigned o[5]; SuperFamicom::dualObj((unsigned)j, o);
      int px = (int)(o[0] > 352 ? o[0] - 512 : o[0]) + left + 8, py = (int)(o[1] > 239 ? o[1] - 256 : o[1]) + 7;
      if (px > -GFX_NEAR && px < w + GFX_NEAR && py > -GFX_NEAR && py < h) { x[m] = px; y[m++] = py; }
    }
    for (int groups = gfxCastWas[k].fly ? 3 : 1; m && groups && n < GFX_LIGHTS; groups--) {
      int best = 0, most = 0, sx = 0, sy = 0, rest = 0;
      for (int i = 0; i < m; i++) {
        int near = 0;
        for (int j = 0; j < m; j++) near += abs(x[i] - x[j]) <= GFX_NEAR && abs(y[i] - y[j]) <= GFX_NEAR;
        if (near > most) { most = near; best = i; }
      }
      for (int i = 0, bx = x[best], by = y[best]; i < m; i++) {
        if (abs(x[i] - bx) <= GFX_NEAR && abs(y[i] - by) <= GFX_NEAR) { sx += x[i]; sy += y[i]; } else { x[rest] = x[i]; y[rest++] = y[i]; }
      }
      uint32_t v = (uint32_t)(sx / most + 64) | (uint32_t)(sy / most + 32) << 9 | (uint32_t)(most > 7 ? 7 : most) << 17 | (uint32_t)gfxCastWas[k].id << 20 | (uint32_t)k << 26;
      memcpy(out + 4 * n++, &v, 4); m = rest;
    }
  }
  return n;
}

/* A sprite's pixel that is nobody's we know of: a boss's (whose parts say nothing of whose they are), a number, a spark. */
static bool gfxLoose(uint8_t c) { return (c & 0xEF) == G_SPRITE << 5; }
/* How far the sprite pixels over (x, y) go on, one way: up to 62, a gap of 4 columns ending them. */
static int gfxReach(const uint8_t *m, int w, int h, int x, int y, int way) {
  int far = 8, gap = 0;
  for (int d = 0; d <= 62 && gap < 5; d++) {
    int c = x + d * way; bool any = false;
    if (c < 0 || c >= w) break;
    for (int j = y - 56 < 0 ? 0 : y - 56; j < y && j < h && !any; j++) any = gfxLoose(m[j * w + c]);
    if (any) { gap = 0; if (d > far) far = d; } else gap++;
  }
  return far;
}

/* Is a boss on the picture: any sprite pixel from its feet up to its head, however high it flies. */
static bool gfxThere(const uint8_t *m, int w, int h, int x, int y, int z) {
  for (int j = y - (z > 0 ? z : 0) - 72 < 0 ? 0 : y - (z > 0 ? z : 0) - 72; j < y + 4 && j < h; j++)
    for (int c = x - 24 < 0 ? 0 : x - 24; c < x + 24 && c < w; c++) if (gfxLoose(m[j * w + c])) return true;
  return false;
}

/* The opaque pixels of a row (0-15) of a piece, its character and attributes given, the leftmost in the highest bit of 16: 16 x 16
 * each, their tiles at $C000 of video memory. */
static unsigned gfxRow(const uint8_t *v, unsigned ch, unsigned at, int y) {
  unsigned tile = ch | (at & 1) << 8, bits = 0, back = 0; int row = at & 0x80 ? 15 - y : y;
  for (unsigned c = 0; c < 2; c++) {
    const uint8_t *p = v + 0xC000 + 32 * ((tile & 0x100) | ((tile + (row & 8 ? 16 : 0)) & 0xF0) | ((tile + c) & 15)) + 2 * (row & 7);
    bits = bits << 8 | (unsigned)(p[0] | p[1] | p[16] | p[17]);
  }
  if (!(at & 0x40)) return bits;
  for (int x = 0; x < 16; x++) back = back << 1 | (bits >> x & 1);
  return back;
}
/* The colour the game's ovals have on line y of the picture: the second of the second sprite palette, in the line's light. */
static unsigned gfxShade(int y) {
  unsigned io[6]; SuperFamicom::dualLineIo((unsigned)y + 1, io);
  const uint32_t *luma = SuperFamicom::dualLight(io[5] >> 4 & 15); const uint16_t *cg = SuperFamicom::dualCgram(); uint32_t p = luma && cg ? luma[cg[0x91] & 0x7FFF] : 0;
  return (p >> 8 & 0xF800) | (p >> 5 & 0x07E0) | (p >> 3 & 0x001F);
}
/* Whose each figure's pixels are, on the picture (left: where the game's x 0 is on it). From the back of the sprites to the front, so
 * where two figures overlap it is the one that shows; under a number it is still the figure's. A boss's oval only where its colour
 * shows: what is before it is the boss's legs. */
static bool gfxMark(uint8_t *m, int w, int h, int left) {
  const uint8_t *v = (const uint8_t *)SuperFamicom::dualVram(); bool oval = false; int hx = curHx ? curHx : 1;
  if (v) for (int j = 127; j >= 0; j--) {
    if (!gfxOwn[j].who) continue;
    int who = gfxOwn[j].who; bool folk = who > 15 || gfxWas[who - 1].folk;
    unsigned o[5]; SuperFamicom::dualObj((unsigned)j, o);
    int x0 = (int)(o[0] > 352 ? o[0] - 512 : o[0]) + left, y0 = (int)(o[1] > 239 ? o[1] - 256 : o[1]) - 1;     /* bsnes keeps a sprite's line + 1 */
    for (int y = 0; y < 16; y++) {
      if (y0 + y < 0 || y0 + y >= h) continue;
      unsigned bits = gfxRow(v, o[3] & 255, gfxOwn[j].at, y); uint8_t *p = m + (y0 + y) * w;
      if (who == 255) {
        unsigned shade = bits ? gfxShade(y0 + y) : 0; const uint16_t *q = fb + (y0 + y) * fbW;
        for (int x = x0; bits & 0xFFFF; x++, bits <<= 1) if ((bits & 0x8000) && x >= 0 && x < w && p[x] >> 5 == G_SPRITE && q[x * hx] == shade) { p[x] = (uint8_t)(G_OVAL << 5 | (p[x] & 0x10)); oval = true; }
      } else for (int x = x0; bits & 0xFFFF; x++, bits <<= 1) if ((bits & 0x8000) && x >= 0 && x < w && (p[x] >> 5 == G_SPRITE || p[x] >> 5 == G_OVAL)) p[x] = (uint8_t)(G_SPRITE << 5 | (p[x] & 0x10) | (!(p[x] & 0x10) || folk ? who : 0));
    }
  }
  return oval;
}
/* Where a figure touches the ground: how far the pixels of its pose's lowest 10 rows go left and right of its place, and hidden: how
 * many tenths of those rows something in front of it covers on the picture, where it stands or would stand.
 * x: its place on the picture; high: how far above it it is drawn. Something small (a fire, a post, a tree's thin top: under a square
 * and a half of the 3 the ground is looked at beside it) hides the feet and not the shadow, which lies on past it. Somebody with no
 * pixels at all (a monster under the desert's sand, its sprites there and blank) is hidden. */
static bool gfxBase(const GfxFoot &f, const uint8_t *m, int w, int h, int x, int high, int &left, int &right, int &hidden) {
  const uint8_t *v = (const uint8_t *)SuperFamicom::dualVram();
  unsigned rows[15][16]; int low = -999, all = 0, over = 0;
  if (!v) return false;
  for (int i = 0; i < f.n; i++) for (int y = 0; y < 16; y++) if ((rows[i][y] = gfxRow(v, f.ch[i], f.at[i], y)) && f.dy[i] + y > low) low = f.dy[i] + y;
  if (low == -999) { left = right = 0; hidden = 10; return true; }
  left = 999; right = -999;
  for (int i = 0; i < f.n; i++) for (int y = 0; y < 16; y++) {
    int j = f.dy[i] + y, at = f.y - high + j;
    if (!rows[i][y] || j <= low - 10) continue;
    for (int c = 0; c < 16; c++) {
      if (!(rows[i][y] >> (15 - c) & 1)) continue;
      int d = f.dx[i] + c;
      if (d < left) left = d; if (d + 1 > right) right = d + 1;
      if (at < 0 || at >= h || x + d < 0 || x + d >= w) continue;
      int k = m[at * w + x + d] >> 5; all += k != G_UI; over += k == G_OVER;
    }
  }
  hidden = all ? over * 10 / all : 0;
  if (hidden <= 3) return true;
  all = over = 0;
  for (int j = f.y - 6 < 0 ? 0 : f.y - 6; j < f.y + 4 && j < h; j++) for (int i = x - 24 < 0 ? 0 : x - 24; i < x + 24 && i < w; i++) { int k = m[j * w + i] >> 5; all += k != G_UI; over += k == G_OVER; }
  int wide = all ? over * 100 / all : 0; wide = wide < 35 ? 0 : (wide - 35) / 2;
  if (wide < hidden) hidden = wide;
  return true;
}

/* What a hero stands on: 0 floor, 1 a door, 2 wall, 3 past the map's edge, 4 behind the wall over an open door. A square is a byte in
 * its layer's map; its record's first three bits are 3 for a wall ($C1:BE15); from $4D up they set something off, a door mostly. A
 * door that opens as it is taken gets other squares in that moment, the same on every map: $B3 (and $B7, its right half) at its foot,
 * $B2 (and $B6) over them, where the game walks everybody on out of sight. On many maps they are ordinary floor (77 have one on layer
 * 1, 23 on layer 2), but one right over the other so on two only. */
static int gfxSquare(const uint8_t *r, int up, int x, int y) {
  int w = (int)w16(r, 0xC0), h = (int)w16(r, 0xC2);
  if (x < 0 || y < 0 || (w && x >= w) || (h && y >= h)) return 3;
  const uint8_t *q = r + (up ? 0x14000 : 0x10000), *t = r + (up ? 0x1BC00 : 0x1B800);
  int at = (y & 0x7F0) << 3 | (x >> 4 & 127), c = q[at], top = c & 1 ? at - 128 : at;      /* top: where the upper one of the two would be */
  if (c >= r[0x4D]) return 1;
  if ((c & 0xFA) == 0xB2 && top >= 0 && top < 0x3F80 && q[top] == (c & 0xFE) && q[top + 128] == (c | 1)) return c & 1 ? 1 : 4;
  return (t[4 * c] & 7) == 3 ? 2 : 0;
}
/* How much of a shadow a hero has, 0 to 7. A door in a wall is always gone into upwards, facing up: as the picture goes dark ($E7: the
 * light the game is going to), less with each step into it, and none beyond, where the game walks them on behind the wall. All of it
 * anywhere else: sideways and down everybody stays in sight, over squares marked as wall too (220 doors walked). */
static int gfxGround(const uint8_t *r, const GfxFoot &f) {
  if (r[0xE7] || f.face) return 7;
  int here = gfxSquare(r, f.up, f.mx, f.my), below = gfxSquare(r, f.up, f.mx, f.my + 16), over = gfxSquare(r, f.up, f.mx, f.my - 16);
  if (here == 4) return 0;
  if (here == 2) return below != 1 || (over == 0 && (f.my & 15) < 8) ? 7 : 0;      /* a wall's top edge: anybody can stand there */
  if (here != 1 || below > 1) return 7;
  if (over == 1) over = gfxSquare(r, f.up, f.mx, f.my - 32);
  if (over != 2 && over != 4) return 7;                                            /* a way out into the open */
  int in = 16 - (f.my & 15) + 16 * below;
  return in >= 12 ? 0 : 7 - in * 7 / 12;
}
static const int GFX_X = 3, GFX_Y = 2;                   /* the gaps closed between interface pixels, across and down */
static void gfxClose(uint8_t *m, int w, int h) {
  const uint8_t ui = G_UI << 5;
  for (int y = 0; y < h; y++) {
    uint8_t *p = m + y * w; int last = -100;
    for (int x = 0; x < w; x++) if (p[x] == ui) { if (x - last > 1 && x - last <= GFX_X + 1) memset(p + last + 1, ui, (size_t)(x - last - 1)); last = x; }
  }
  static int16_t at[SOM_MAX_W / 2];
  for (int x = 0; x < w; x++) at[x] = -100;
  for (int y = 0; y < h; y++) {
    uint8_t *p = m + y * w;
    for (int x = 0; x < w; x++) if (p[x] == ui) { for (int k = y - at[x] <= GFX_Y + 1 ? at[x] + 1 : y; k < y; k++) m[k * w + x] = ui; at[x] = (int16_t)y; }
  }
}

/* The packet for the last picture into out: its size in bytes, or 0 (dual_gfx off, no picture, or no room). */
extern "C" int som_gfx(uint8_t *out, size_t max) {
  int hx = curHx ? curHx : 1, w = fbW / hx, h = fbH;
  size_t need = GFX_HEAD * 4 + (size_t)w * h;
  const uint8_t *r = (const uint8_t *)SuperFamicom::dualWram();
  if (!dual_layers || !r || w <= 0 || h <= 0 || w > SOM_MAX_W / 2 || h > 224 || max < need) return 0;
  uint8_t *m = out + GFX_HEAD * 4;
  int map = (int)(r[0xDC] | r[0xDD] << 8) & 0x1FF;
  bool ring = r[0x7D] == 1, m7 = false, sky = gfxFar(gfxMap < 0 ? map : gfxMap);
  int seven = 0, bright = 0;
  for (int y = 0; y < h; y++) {
    unsigned io[6]; SuperFamicom::dualLineIo((unsigned)y + 1, io);
    int mode = (int)(io[5] & 7);
    if (y == h / 2) bright = (io[5] >> 8 & 1) ? 0 : (int)(io[5] >> 4 & 15);
    seven += mode == 7;
    /* a class for each raw byte of this line */
    uint8_t of[256];
    for (int v = 0; v < 256; v++) {
      int src = v >> 5, pri = v & 15, k = G_BACK;
      if (src == 7) k = G_UI;
      else if (src == 6) k = G_BACK;
      else if (src >= 4) k = G_SPRITE;
      else if (src == 2 && mode == 1) k = (dual_wideline[y + 1] & 1) ? G_GROUND : G_UI;     /* the opening's log is BG3 */
      else if (src == 1 && sky && mode == 1 && pri < 7) k = G_BACK;
      else k = mode == 1 && pri >= 7 ? (v & 0x10) ? G_THIN : G_OVER : G_GROUND;
      of[v] = (uint8_t)(k << 5 | (k == G_UI ? 0 : k == G_BACK ? (sky ? 0x10 : 0) : v & 0x10));
    }
    const uint8_t *in = gfxRaw + (y + 8) * w;             /* the picture is the core's from row 8 (videoFrame) */
    uint8_t *o = m + y * w;
    for (int x = 0; x < w; x++) o[x] = of[in[x]];
    if (gfxWetOf >= 0 && gfxWetRow[y + 1]) {              /* its water (0.66) */
      uint64_t wet = gfxWetRow[y + 1]; int at = gfxWetAt[y + 1] - (w - 256) / 2;
      for (int x = 0; x < w; x++) if (o[x] == gfxWetAs && in[x] >> 5 == gfxWetOf && (wet >> (((x + at) & 511) >> 3) & 1)) o[x] |= 1;
    }
  }
  m7 = seven * 4 > h;
  bool field = map != 0 && !m7 && findFieldLine() >= 0;
  int ws = curWide, shift = wantWide && curWide && drawField ? drawS : 0;      /* the picture moved at a map's edge, with every sprite but the HUD's */
  int faces = 128;                                        /* the first of the HUD's faces among the sprites */
  if (field) for (int i = 127; i >= 0; i--) {             /* the HUD's faces, then the ring's icons, which come before them */
    unsigned o[5]; SuperFamicom::dualObj((unsigned)i, o);
    bool face = (o[3] & 0xF8) == 0xE8 && o[1] >= 196 && o[1] <= 204;
    if (face && (i >= 64 || faces == 128)) faces = i;
    bool icon = ring && i < 64 && faces >= 64 && faces < 128;
    if (!face && !icon) continue;
    int x0 = (int)(o[0] > 352 ? o[0] - 512 : o[0]) + ws - (icon ? shift : 0), y0 = (int)(o[1] > 239 ? o[1] - 256 : o[1]);
    for (int y = y0 < 1 ? 0 : y0 - 1; y < y0 + 17 && y < h; y++) for (int x = x0 < 0 ? 0 : x0; x < x0 + 16 && x < w; x++)
      if (m[y * w + x] >> 5 == G_SPRITE && (!icon || (gfxRaw[(y + 8) * w + x] & 15) >= 9)) m[y * w + x] = G_UI << 5;
  }
  gfxClose(m, w, h);
  bool ovals = field && gfxMark(m, w, h, ws - shift);
  /* how light the scene is, 0-255, its interface left out: the light added follows the game's own fades */
  unsigned long sum = 0; unsigned n = 0;
  for (int y = 2; y < h; y += 4) for (int x = 1; x < w; x += 4) {
    if (m[y * w + x] >> 5 == G_UI) continue;
    unsigned p = fb[y * fbW + x * hx];
    sum += (p >> 11) * 77 * 8 + (p >> 5 & 63) * 150 * 4 + (p & 31) * 29 * 8; n++;
  }
  /* the picture's place on the map, and where the leader stands in it (their middle) */
  int wx = (int)w16(r, 0xA8) - ws, wy = (int)w16(r, 0xAA), fy = -1;
  if (wantWide && drawField) { wx = drawCam + drawS - ws; wy += viewD[0][1]; }
  int lead = r[0xD9] & 1 ? 0 : r[0xD9] & 2 ? 1 : r[0xD9] & 4 ? 2 : -1;
  if (field && lead >= 0) {
    unsigned b = 0xE000 + (unsigned)lead * 0x200;
    int y = (int16_t)(r[b + 0x22] | r[b + 0x23] << 8) - (int8_t)r[b + 0x45] - 14;
    if (y > -32 && y < h + 32) fy = y < 0 ? 0 : y >= h ? h - 1 : y;
  }
  int32_t head[GFX_HEAD]; memset(head, 0, sizeof head);
  head[0] = GFX_MAGIC; head[1] = w; head[2] = h;
  head[3] = (field ? GF_FIELD : 0) | (m7 ? GF_MODE7 : 0) | (ring ? GF_RING : 0) | ((hpState & 1) ? GF_PLAY : 0);
  head[4] = map; head[5] = wx; head[6] = wy; head[7] = fy; head[8] = n ? (int32_t)(sum / n >> 8) : 0; head[9] = bright; head[10] = ws;
  /* everyone's feet: x + 512 (11 bits), y + 256 (10), then how far they reach left and right in twos (5 bits each); 0 none. And 12
   * bits a foot in head[26..31], five to each pair of ints: where the soft spot lies ((its middle from the feet + 32) / 2, 5 bits;
   * (its half width - 4) / 2, 4 bits) and how much of a shadow there is (0-7). head[3] from bit 8: the records they are of. A foot's
   * bit 31: in the air, so no long shadow. */
  uint64_t more[3] = { 0, 0, 0 }; struct { int x, y, lo, hi, who; } big[12]; int bigs = 0;
  if (field) for (int k = 0, i = GFX_FEET; k < 15; k++) {
    const GfxFoot &f = gfxWas[k]; int x = f.x - shift + ws, lo = f.lo, hi = f.hi;
    if (f.have && f.boss) head[3] |= GF_BOSS;
    if (!f.have || (!f.x && !f.y) || x < -64 || x > w + 64 || f.y < -32 || f.y > h + 64) continue;
    /* there: a boss while its oval is, seen in the last few frames; right after a jump, with a frame that has none, while its body is */
    bool seen = f.bush ? gfxThere(m, w, h, x, f.y, f.z) : gfxUnseen[k] <= GFX_KEEP || (f.mark && gfxSince <= GFX_KEEP && gfxThere(m, w, h, x, f.y, f.z));
    if (!seen && (!f.mark || gfxUnseen[k] == GFX_GONE)) continue;
    if (f.boss) { lo = gfxReach(m, w, h, x, f.y, -1); hi = gfxReach(m, w, h, x, f.y, 1); }
    lo = lo < 8 ? 8 : lo > 62 ? 62 : lo; hi = hi < 8 ? 8 : hi > 62 ? 62 : hi;
    /* the spot, both in twice the pixels: under the feet, a little lean let be, and 6 pixels past them each way. Feet hidden by 3
     * tenths or less keep all of the shadow, by 8 or more none */
    if (f.bare || !seen) {                                /* no shadow, or no longer: the renderer lets it go where it was */
      more[(i - GFX_FEET) / 5] |= (uint64_t)(16 | 2 << 5) << (i - GFX_FEET) % 5 * 12; head[3] |= 256 << k;
      head[i++] = (int32_t)((uint32_t)((x + 512) | (f.y + 256) << 11 | 4 << 21 | 4 << 26) | (f.air ? 1u << 31 : 0)); continue;
    }
    int much = k < 3 ? gfxGround(r, f) : 7, left, right, hidden, lean = hi - lo, wide = hi + lo;
    if (f.mark) {                                         /* over all of its oval, whichever way it leans; the widest has no room to */
      left = lo < f.oval + 6 ? f.oval + 6 : lo; right = hi < f.oval + 6 ? f.oval + 6 : hi; wide = right + left; lean = right - left;
      if (f.mark == 8) lean = lean > 4 ? 4 : lean < -4 ? -4 : lean;
    }
    if (!f.boss && gfxBase(f, m, w, h, x, gfxHigh[k], left, right, hidden)) {
      lean = left + right; lean = lean > 5 ? lean - 5 : lean < -5 ? lean + 5 : 0; wide = (right - left < 14 ? 14 : right - left) + 12;
      much = hidden >= 8 ? 0 : hidden <= 3 ? much : much * (8 - hidden) / 5;
    }
    if (f.air) { lean = 0; wide = 2 * f.oval + 12; }                                  /* the oval is under the middle of them: 6 pixels past it each way */
    int mid = (lean + 65) / 4, half = (wide - 6) / 4;
    mid = mid < 0 ? 0 : mid > 31 ? 31 : mid; half = half < 0 ? 0 : half > 15 ? 15 : half;
    more[(i - GFX_FEET) / 5] |= (uint64_t)(mid | half << 5 | much << 9) << (i - GFX_FEET) % 5 * 12; head[3] |= 256 << k;
    head[i++] = (int32_t)((uint32_t)((x + 512) | (f.y + 256) << 11 | (lo + 1) / 2 << 21 | (hi + 1) / 2 << 26) | (f.air ? 1u << 31 : 0));
    if (f.boss) { big[bigs].x = x; big[bigs].y = f.y; big[bigs].lo = lo; big[bigs].hi = hi; big[bigs++].who = k + 1; }
  }
  /* what a boss's long shadow is made of: the sprite pixels over its feet that are nobody else's */
  for (int i = 0; i < bigs; i++) for (int y = big[i].y - 90 < 0 ? 0 : big[i].y - 90; y < big[i].y + 4 && y < h; y++) {
    uint8_t *p = m + y * w;
    for (int x = big[i].x - big[i].lo - 1 < 0 ? 0 : big[i].x - big[i].lo - 1; x <= big[i].x + big[i].hi + 1 && x < w; x++) if (gfxLoose(p[x])) p[x] |= (uint8_t)big[i].who;
  }
  if (ovals) for (int i = 0; i < w * h; i++) if (m[i] >> 5 == G_OVAL) m[i] = (uint8_t)(G_SPRITE << 5 | (m[i] & 0x10));
  memcpy(head + GFX_MORE, more, sizeof more);
  if (field && max >= need + GFX_LIGHTS * 4) { int lights = gfxLights(out + need, w, h, ws - shift, ring); head[3] |= lights << 24; need += (size_t)lights * 4; }
  memcpy(out, head, sizeof head);
  return (int)need;
}
