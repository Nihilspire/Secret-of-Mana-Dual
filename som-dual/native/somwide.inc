/* somwide.inc - Secret of Mana Dual's widescreen for the field, included by somcore.cpp (docs/widescreen.md).
 *
 * How the game draws its field (read from the ROM, docs/widescreen.md "The map engine"):
 * - Two layers, BG1 (the ground, tile map at VRAM word $5000) and BG2 (the upper layer, $3800), each a 64x32-tile map
 *   (512 x 256 px) used as a ring. Mode 1; BG3 is the HUD and windows.
 * - Each layer's map is a byte grid in bank $7F, 128 bytes a row: layer 1 at $7F:0000 + ($C8), layer 2 at $7F:0000 + ($CA)
 *   (normally $4000). A byte is a 16x16 metatile: 4 tile words at $7F:C000 + 8 * n (layer 2: $7F:C800), top-left,
 *   top-right, bottom-left, bottom-right.
 * - Cameras in world pixels: layer 1 ($A8, $AA), layer 2 ($AC, $AE); map sizes in pixels ($C0, $C2) and ($C4, $C6); the
 *   scroll registers' copies ($B0, $B2) and ($B4, $B6). World column x is at ring column (x - $A8 + $B0) mod 512, row y
 *   at (y - $AA + $B2) mod 256. Maps wrap at their size ($00:C945, $00:D158 build columns modulo it).
 * - The game streams one 16-px column (the ring's full height) at its 256-px screen's leading edge as the camera moves,
 *   and rows likewise. So past its own screen the ring holds what was there 512 px ago, and the bands' tiles are put in
 *   here, from the game's own maps, just before the PPU draws, and taken out again after: the game's video memory and a
 *   save state never see them.
 * - The picture stops at the map's edge as a game made for the width would (Soul Blazer Dual 0.7): near an edge it is
 *   moved by s for the drawing only, the layers by s, sprites and windows by -s, the HUD not at all. A map that the
 *   game itself scrolls across its seam (a looping forest) is drawn wrapped, as the game does, and never moved.
 */

enum { BAND = 96 };
struct Put { uint16_t at, was; };
static Put bandPut[12288];
static int nput, frameOn = 1;
static int edgeOn = 1, leavesOn = 1;    /* the sides with nothing to show: a narrow room's edge carried on, the game select screen's leaves */
static int wideInfo[8];                 /* the last picture: words put (layer 1, 2), middle checked/agreeing (layer 1), drawn camera, s, map, loops */
static int drawCam = -1, drawS, drawS2, lastCam1 = -1;
static bool drawField;                  /* this frame is the field: drawCam is its camera (negative in a narrow room) */
enum { NOCAM = -100000 };
static int bandCam[2][2] = {{NOCAM, NOCAM}, {NOCAM, NOCAM}};
/* per map: the width at which the game's camera was seen across the seam for LOOP_RUN frames running, 0 if never.
 * 0.57: across means the leader walked through the seam (loopWalked), or, where the camera isn't the leader's (a scene),
 * more than PAST_EDGE px past the map's end on either side. The game doesn't stop its camera at a map's
 * edge: it keeps the leader between 56 and 199 on its screen, so in a room that doesn't loop a leader at the wall has the
 * camera up to 56 px past the end, and a door that sets the party down by it up to 128. Until 0.56 1 px past was enough: in Pandora Ruins' entry way (0x0A1, 528 wide), a
 * walk to the right wall marked the room as looping at 8 px past, and the picture, held 78 px over to stay on the room,
 * jumped back in one frame, with the left wall shown again beside the right one: the wall shifted as one walked up to
 * it. Until a map
 * is marked the picture stays held at the map's edge (unwrapCam); when a map is marked, the
 * picture moved for the edge glides back (loopGlide) rather than jumping.
 * Keyed by the width as well (0.10): as a scene changes map, $DC can name the new map a frame or two before
 * the layers are the new map's, and the opening's horizon (map 179, 1920 wide) was marked looping from map 178's camera at 321
 * of 576, so its left side showed the far end of the map, empty, instead of the picture stopping at the map's edge. */
static uint16_t loopsSeen[0x200];
enum { LOOP_RUN = 4, PAST_EDGE = 56, GLIDE = 4 };
static int markAge = 1000;              /* frames since a map was marked. Through a door the map's number is the new one's while the
                                         * old map is still up, then the sizes are 0 as the new one loads: a mark just before is the old map's */
static int heroK = -1, heroX, heroCam;  /* the leader the frame before: the slot, the place on the map, layer 1's camera */
/* The leader's place on the map went round this frame, with the camera following on. tied: the camera is the leader's. */
static bool loopWalked(const uint8_t *r, int cam, int w, bool cont, bool &tied) {
  int c = r[0xD9], k = c & 1 ? 0 : c & 2 ? 1 : c & 4 ? 2 : -1, was = heroK, x0 = heroX, c0 = heroCam;
  auto gap = [w](int a) { a %= w; if (a < 0) a += w; return a > w / 2 ? w - a : a; };
  tied = false; heroK = -1;
  if (k < 0) return false;
  int x = r[0xE002 + k * 0x200] | r[0xE003 + k * 0x200] << 8, sx = (int16_t)(r[0xE020 + k * 0x200] | r[0xE021 + k * 0x200] << 8);
  tied = gap(x - sx - cam) <= 16;
  if (!tied) return false;
  heroK = k; heroX = x; heroCam = cam;
  return cont && was == k && abs(x - x0) > w / 2 && gap(x - x0) <= 16 && gap(cam - c0) <= 16;
}
static int loopGlide;                   /* what is left of the shift after a map was marked, a step nearer 0 a frame */
static int loopRun, loopRunMap = -1, loopRunW, loopVx;
/* Maps known to loop from their first frame (0.42), at the width given. Vampire's room (0x198): layer 1 is drifting clouds,
 * 480 wide and looping, and the room is layer 2. Until the clouds had been seen past their seam for LOOP_RUN frames,
 * shiftFor took their camera for the field's and moved the whole picture with them as they drifted, 34 to 72 px over the
 * room's first 84 frames, then back to 0 once the loop was marked (the boss audit, docs/widescreen.md). */
struct KnownLoop { int map, w; };
static const KnownLoop LOOPS_KNOWN[] = { { 0x198, 480 } };
/* Fog rooms (0.57): layer 1 is drifting fog, 1920 wide and looping, and the room the party walks is layer 2 (Pandora Ruins'
 * lower floors, Northtown Ruins). The maps whose header byte 4 ends in 0x28 (of 0x3F), Vampire's room with them (its
 * clouds are 480 wide; at 3:2 the picture is narrower than the room). Until 0.56 the fog's camera was taken for the room's: within 72 px of the fog's edge the whole room
 * slid with the fog, 72 px and more over some 300 frames with the party standing still, then jumped back. Here the fog loops
 * from the first frame, and the picture stops at layer 2's edges. */
static const int FOG_ROOMS[] = { 0x0A2, 0x0A3, 0x0A4, 0x0A7, 0x191, 0x192, 0x193, 0x194, 0x195 };
static inline bool fogRoom(int mapId, int w) {
  if (mapId == 0x198 && w == 480) return true;
  if (w == 1920) for (int m : FOG_ROOMS) if (m == mapId) return true;
  return false;
}
static inline bool loopsAt(int mapId, int w) {
  if (fogRoom(mapId, w)) return true;
  for (const KnownLoop &k : LOOPS_KNOWN) if (k.map == mapId && k.w == w) return true;
  return mapId >= 0 && mapId < 0x200 && loopsSeen[mapId] && loopsSeen[mapId] == w;
}
/* A scene whose map in memory is wider than its picture (0.15). The opening's horizon with the Mana Tree (map 179): the game
 * sets the map 1920 wide for the scene's camera, but its picture (clouds, mountains, the land and the tree, all layer 2) is
 * 21 metatiles, 336 px, and the camera stays at x 8. Taken as 1920 wide, the picture was moved 64 px to keep its left edge
 * on the map's, and past 336 the right side showed the empty map: a column of backdrop the full height, black beside the
 * tree (0.12 to 0.14). Its art repeats (the mountains every 7
 * metatiles, so 21 joins), so it's drawn as a map that loops at 336: not moved, the sides from the picture's other end.
 * The Mana Tree's last scene (map 236, 0.72) is the same picture with a hill before it: the hill's layer is 336 wide in memory too,
 * layer 2 1920, and the camera stays at x 8, so past the art's left edge the picture showed the bare backdrop, a plain strip of up to
 * 64 px the full height. Both layers join at 336. */
struct ArtLoop { int map, w, art; };
static const ArtLoop ART_LOOPS[] = { { 179, 1920, 336 }, { 236, 336, 336 } };
static inline int artLoop(int mapId, int w) {
  for (const ArtLoop &a : ART_LOOPS) if (a.map == mapId && a.w == w) return a.art;
  return 0;
}

static inline unsigned w16(const uint8_t *r, unsigned a) { return r[a] | r[a + 1] << 8; }

struct Layer { int cx, cy, w, h, map, defs, hofs, vofs, vbase; };
static bool layerOf(const uint8_t *r, int n, Layer &l) {
  l.cx = (int)w16(r, 0xA8 + 4 * n); l.cy = (int)w16(r, 0xAA + 4 * n);
  l.w = (int)w16(r, 0xC0 + 4 * n); l.h = (int)w16(r, 0xC2 + 4 * n);
  l.map = 0x10000 + (int)w16(r, 0xC8 + 2 * n); l.defs = 0x1C000 + 0x800 * n;
  l.hofs = (int)w16(r, 0xB0 + 4 * n); l.vofs = (int)w16(r, 0xB2 + 4 * n);
  l.vbase = n ? 0x3800 : 0x5000;
  if (l.w < 16 || l.h < 16 || (l.w & 15) || (l.h & 15) || l.w > 2048 || l.h > 2048) return false;
  if (l.cx < 0 || l.cx >= l.w || l.cy < 0 || l.cy >= l.h) return false;
  return l.map >= 0x10000 && l.map + (l.h >> 4) * 128 <= 0x1C000;
}
static inline unsigned layerWord(const uint8_t *r, const Layer &l, int mx, int my, int q) {   /* metatile (mx, my), its tile q */
  int mw = l.w >> 4, mh = l.h >> 4;
  mx %= mw; if (mx < 0) mx += mw;
  my %= mh; if (my < 0) my += mh;
  unsigned t = r[l.map + my * 128 + mx];
  return w16(r, l.defs + t * 8 + q * 2);
}
/* The ring's VRAM word for world tile (tx, ty) in pixels / 8. */
static inline unsigned ringSlot(const Layer &l, int px, int py) {
  unsigned rx = (unsigned)((px - l.cx + l.hofs) & 511) >> 3, ry = (unsigned)((py - l.cy + l.vofs) & 255) >> 3;
  return l.vbase + (rx & 32 ? 0x400 : 0) + ry * 32 + (rx & 31);
}
/* Is this frame the field the tables describe? Mode 1 with both field maps where the game keeps them, and the middle of
 * layer 1's ring agreeing with its map (a menu, a scene, a fade in the middle of a load: not). */
static int fieldLine = -1;              /* a line of this frame drawn as the field (mode 1, the field's maps) */
static int findFieldLine() {
  static const int TRY[] = { 24, 112, 176, 8, 200 };
  for (int y : TRY) {
    unsigned o[8]; SuperFamicom::dualLineBg((unsigned)y, o);
    if (o[0] == 1 && o[1] == 0x5000 && o[2] == 0x3800 && (o[7] & 15) == 5) return y;
  }
  return -1;
}
/* The camera each layer is drawn with (0.27). In memory the game keeps each layer's camera ($A8/$AA, $AC/$AE) and its
 * scroll registers' copies ($B0/$B2, $B4/$B6) in step, and the ring's mapping holds through both: world column x is ring
 * column x - camera + copy. The PPU draws with the registers, which can differ from the copies: late in a frame the game
 * may already hold the next frame's camera (a few px), and when an event changes the room (the Water Palace's switches,
 * map 0x8B) the game sweeps both cameras and copies down the room, 16 px a frame for 15 frames, then puts them back,
 * with the registers held all the while: the picture stays put while the camera in memory runs up to 240 px away. Taken
 * from memory, the bands showed the rows the camera passed, then the field's check failed and the sides went black
 * (until 0.26: the sides flickered while the switch made its bridge).
 * So the camera drawn is the one in memory moved by the registers against the copies. That
 * gives it only to within the ring (512 x 256): of the candidates, the one within 32 px of the last frame's drawn camera
 * (the same map, the field), else memory's moved by at most 32 px, else memory's (0.26's rule, which had x only).
 * viewD is the drawn camera less memory's, so the bands keep memory's labelling of the map (a narrow room's unwrapped
 * camera, the ring's mapping). */
static int viewD[2][2];                 /* this frame's, per layer: x, y */
static int viewAt[2][2], viewMap = -1;  /* the drawn camera as memory counts it, and its map: for the next frame */
static int viewOff(int cam, int copy, int drawn, int ring, int last) {
  int d = (drawn - copy) % ring; if (d < 0) d += ring;
  if (d >= ring / 2) d -= ring;
  if (last != NOCAM) {
    int k = last - (cam + d); k = (k + (k >= 0 ? ring / 2 : -(ring / 2))) / ring;
    if (abs(cam + d + k * ring - last) <= 32) return d + k * ring;
  }
  return d >= -32 && d <= 32 ? d : 0;
}
/* 0.58: the last frame's drawn camera as this frame's memory counts it, or NOCAM where memory's camera didn't move on from the
 * last frame's (over 32 px, or a map of another size: a door, a load). Two faults before. Memory's camera goes round at the
 * map's size, the registers at the ring's, so in a map within 32 px of a multiple of the ring (Pandora Ruins' entry way, 528
 * wide) the camera going from 527 to 0 was matched to the ring instead, and the picture was drawn 16 px out from there on, a
 * second wall beside the first (0.57 still had this one). And a door's jump could match by chance, a
 * whole ring away. */
static int memAt[2][2], memSize[2][2];  /* memory's cameras and the maps' sizes the frame before */
static int lastView(int n, int a, int cam, int size) {
  int was = memAt[n][a], last = viewAt[n][a], same = memSize[n][a] == size, go = cam - was;
  memAt[n][a] = cam; memSize[n][a] = size;
  if (!same || size <= 0) return NOCAM;
  if (abs(go) <= 32) return last;
  if (abs(go + size) <= 32) return last - size;           /* round past the right end (or the foot) */
  if (abs(go - size) <= 32) return last + size;
  return NOCAM;
}
static void viewFrame(const uint8_t *r, int mapId) {   /* once a frame, with its first lines, fieldLine found */
  unsigned o[8]; SuperFamicom::dualLineBg((unsigned)fieldLine, o);
  bool cont = viewMap == mapId;
  for (int n = 0; n < 2; n++) {
    int cx = (int)w16(r, 0xA8 + 4 * n), cy = (int)w16(r, 0xAA + 4 * n);
    int lx = lastView(n, 0, cx, (int)w16(r, 0xC0 + 4 * n)), ly = lastView(n, 1, cy, (int)w16(r, 0xC2 + 4 * n));
    viewD[n][0] = viewOff(cx, (int)w16(r, 0xB0 + 4 * n), (int)o[3 + 2 * n], 512, cont ? lx : NOCAM);
    viewD[n][1] = viewOff(cy, (int)w16(r, 0xB2 + 4 * n), (int)o[4 + 2 * n], 256, cont ? ly : NOCAM);
    viewAt[n][0] = cx + viewD[n][0]; viewAt[n][1] = cy + viewD[n][1];
  }
}
static int fieldCheck(const uint8_t *r, const uint16_t *v, Layer &l1, int *seenOut, int *sameOut) {
  if ((fieldLine = findFieldLine()) < 0) return 0;
  if (!layerOf(r, 0, l1)) return 0;
  int seen = 0, same = 0;
  for (int y = 16; y < 208; y += 32) for (int x = 16; x < 256; x += 32) {
    int wx = l1.cx + viewD[0][0] + x, wy = l1.cy + viewD[0][1] + y;   /* where the picture is drawn */
    seen++;
    same += v[ringSlot(l1, wx & ~15, wy & ~15)] == layerWord(r, l1, wx >> 4, wy >> 4, 0);
  }
  if (seenOut) *seenOut = seen;
  if (sameOut) *sameOut = same;
  return same * 4 >= seen * 3;
}
/* The game pixels each side of the picture the PPU is drawing. Since 0.39 the width follows the screen's shape (the app
 * asks for it, MainActivity.wideFit: 72 on a 16:9 screen, 40 on a 3:2 one, 48 with TV 4:3 pixels), so it is read from the
 * PPU, which sets it at each batch's start: a frame right after a change is worked out at its own width. Between frames
 * it's the last frame's; before the first, the last picture's, else 72 as before. */
static int wsNow() { int ws = (int)SuperFamicom::dualWs(); return ws ? ws : curWide ? curWide : 72; }
/* A map narrower than the wide picture (105 of the game's 493 at 16:9: rooms 256-384 px wide in a map of their own
 * darkness) is drawn once, never wrapped: wrapped, the room showed again in the sides. Its camera often sits just across
 * the seam (a 256-px room at 248, i.e. -8); of the two ways to read it, take the one that shows more of the map. */
static bool narrowMap(int w) { return w < 256 + 2 * wsNow(); }
static int unwrapCam(int cam, int w, bool stops = false) {
  if (!narrowMap(w)) return stops && cam > w - 128 ? cam - w : cam;     /* a wide map that stops: past its left end, below 0 */
  if (cam + 256 <= w) return cam;
  int alt = cam - w;
  int a = (cam + 256 < w ? cam + 256 : w) - (cam > 0 ? cam : 0), b = (alt + 256 < w ? alt + 256 : w) - (alt > 0 ? alt : 0);
  return b > a ? alt : cam;
}
/* How far the picture is moved so it stays on the map: 0 in a map that loops, or one too narrow for it. */
static int shiftFor(int cam, int w, int mapId) {
  int ws = wsNow(), view = 256 + 2 * ws;
  if (w < view || loopsAt(mapId, w)) return 0;
  int x = cam - ws, hi = w - view;
  return (x < 0 ? 0 : x > hi ? hi : x) - x;
}

/* Rooms the field's way of widening doesn't fit (0.13, 0.14). Two kinds:
 *  ROOM_43: kept 4:3 with black sides. The frame counts as off the field (no bands, no shift, the sides black) and the
 *    game's own sprite culls stand, so nothing is drawn into the sides. None now; the way stays for a room that needs it.
 *  ROOM_OWN: drawn as the core draws it. The room's own layers already reach past the game's 256 px, so nothing is put into
 *    the bands, the picture isn't moved, the sides aren't masked, and sprites are culled for the full width (as off the
 *    field).
 * The Mana Beast's room (map 0x0FD), the last fight. Wide, its purple sky stopped at the game's 256 px until 0.12, with
 * black bands beside it, a hard edge on both sides, so 0.13 kept the room 4:3. Since 0.14 it is wide, and its sky fills
 * the width. Read on the driver
 * (Renders\playtest-0.12\beast43): the fight is mode 7 on lines 8-190 (the beast and its purple sky are mode 7's plane)
 * over the HUD's mode 1 lines. bsnes-hd draws mode 7 wide by itself, and with the frontend's mask off (dual_frame off) the
 * sky went on across the width, the beast's wingtips (which 4:3 cuts) whole. The black came from us: wideVideo leaves a
 * frame to the core only when the frame's last line is mode 7, and here that's the HUD; and on frames where the field's
 * check passed (the HUD's lines have the field's map addresses), 0.12 filled the bands from the field's maps in WRAM.
 * Checked over the whole fight to its end: every band pixel is a colour of the game's own picture within 4 rows.
 * The room is taken as up only while the middle of the screen is mode 7: the map number turns 0x0FD while the Fortress's
 * exterior is still on the screen, and unmasked those frames showed the ring's other columns (garbage, the first 0.14
 * build). Until then, the usual way (0.13's black sides).
 * 0.15, the other bosses: every one's room reached from its map record and fought on the driver
 * wide against 4:3 (docs/widescreen.md, "The boss rooms"): two more are mode 7 over the HUD, as the Mana Beast's, the Lime
 * Slime's (map 0x1E9) and the Dread Slime's (0x1E8): the slime is mode 7's plane and the room's crystals are sprites. 0.14
 * filled their bands from the field's maps (rows of the wrong tiles) or masked them black; the core's own picture (dual_frame
 * and, until 0.50, dual_bands off) has the slime's backdrop and the crystals across the width. Every other boss room is mode 1 and the
 * field's way fits it. */
enum { ROOM_FIELD = 0, ROOM_43 = 1, ROOM_OWN = 2 };
static const int OWN_ROOMS[] = { 0x0FD, 0x1E9, 0x1E8 };
static bool lineMode7(unsigned y) { unsigned o[8]; SuperFamicom::dualLineBg(y, o); return o[0] == 7; }
static int roomKind(int mapId) {
  /* a room to keep 4:3 would return ROOM_43 here: none now */
  for (int m : OWN_ROOMS)
    if (m == mapId) return lineMode7(64) && lineMode7(112) ? ROOM_OWN : ROOM_FIELD;
  return ROOM_FIELD;
}
static int roomNow;                     /* this frame's kind, set at the frame's first lines */
/* The map in memory as the picture shows it (0.27). When the Water Palace's switch changes the room, the game builds the
 * room's map in memory again: for one frame its pieces (the pillars, 339 bytes) are gone from it and back the next, while
 * the game's own picture in the ring doesn't change. The bands, read from memory, lost the pillars for that frame. So once
 * a frame each layer's ring under the game's own screen is held against its map in memory, every tile; where all agree
 * the layer's map and metatiles are copied, and where some don't, the bands come from that copy, for up to HOLD frames
 * running on the same map and layer (then from memory again, until a frame agrees).
 * 0.42: a layer whose ring disagrees with its map in more than half its tiles, with no copy to hold, isn't drawn from that
 * map at all: its band columns are left as the game has them in the ring. The first Dark Lich's room (0x0F5): the game
 * puts its own picture in layer 2's video memory, and its map in memory (1920 x 1920) differs in 780 of the 896 tiles under
 * the screen, every frame; drawn from memory, both sides had a dotted grid where the game's own view is black, and so did
 * the game's own first and last 8 columns (the boss audit, docs/widescreen.md). A door or a switch changes a few tiles,
 * never half. */
enum { HOLD = 8 };
static uint8_t heldMap[0x1D000];        /* as WRAM: the layers' maps and metatiles at 0x10000-0x1CFFF */
static int heldFor[2] = {-1, -1}, heldRun[2], heldKey[2][3], ringBadNow[2], heldNow[2];   /* heldNow: 1 the copy, 2 the ring as it is */
static int ringBad(const uint8_t *r, const uint16_t *v, const Layer &l, int vx, int vy, int *all) {
  int bad = 0, n = 0;
  for (int my = (vy + 15) >> 4; my * 16 + 16 <= vy + 224; my++)
    for (int mx = (vx + 15) >> 4; mx * 16 + 16 <= vx + 256; mx++)
      for (int q = 0; q < 4; q++, n++)
        bad += v[ringSlot(l, mx * 16 + (q & 1) * 8, my * 16 + (q >> 1) * 8)] != layerWord(r, l, mx, my, q);
  *all = n;
  return bad;
}
static const uint8_t *heldOrLive(const uint8_t *r, const uint16_t *v, const Layer &l, int n, int mapId, int vx, int vy) {
  int key[3] = { l.map, l.w, l.h }, all;
  int bad = ringBadNow[n] = ringBad(r, v, l, vx, vy, &all);
  if (!bad) {
    memcpy(heldMap + l.map, r + l.map, (size_t)(l.h >> 4) * 128);
    memcpy(heldMap + l.defs, r + l.defs, 0x800);
    heldFor[n] = mapId; heldRun[n] = 0; memcpy(heldKey[n], key, sizeof key);
    return r;
  }
  if (heldFor[n] == mapId && !memcmp(heldKey[n], key, sizeof key) && heldRun[n] < HOLD) { heldRun[n]++; return heldMap; }
  heldRun[n] = HOLD;
  return bad * 2 > all ? nullptr : r;                    /* nullptr: not this map's picture; the bands leave the layer */
}
static const uint8_t *bandSrc[2];       /* this frame's, per layer: memory or the copy */
static void bandsIn(unsigned start, unsigned hofs1, unsigned hofs2) {
  const uint8_t *r = (const uint8_t *)SuperFamicom::dualWram();
  uint16_t *v = (uint16_t *)SuperFamicom::dualVram();
  if (!r || !v) return;
  int mapId = (int)w16(r, 0xDC) & 0x1FF;
  if (start <= 1) roomNow = roomKind(mapId);              /* before the field's check, which a room can pass */
  if (roomNow != ROOM_FIELD) {
    if (start <= 1) { drawCam = -1; drawField = false; drawS = drawS2 = 0; wideInfo[6] = mapId; viewMap = -1; }
    return;
  }
  if (start <= 1) {
    if (markAge < 1000) markAge++;
    if (!w16(r, 0xC0) && markAge < 240) { loopsSeen[mapId] = 0; markAge = 1000; loopRun = 0; }
  }
  Layer l1;
  int seen = 0, same = 0;
  if (start <= 1) {                                       /* once a frame, with its first lines: the cameras it's drawn with */
    if ((fieldLine = findFieldLine()) >= 0) viewFrame(r, mapId);
    else memset(viewD, 0, sizeof viewD);
  }
  if (!fieldCheck(r, v, l1, &seen, &same)) {
    wideInfo[2] = seen; wideInfo[3] = same;
    if (start <= 1) { drawCam = -1; drawField = false; drawS = drawS2 = 0; viewMap = -1; }
    return;
  }
  static bool viewCont;                                   /* the frame before was this map's field too */
  if (start <= 1) { viewCont = viewMap == mapId; viewMap = mapId; }
  int art = artLoop(mapId, l1.w);                         /* a scene's picture narrower than its map: it loops at its own width */
  if (art) l1.w = art;
  if (start <= 1) {                                       /* the game itself shows the seam, frame after frame: a map that loops */
    int vx = (l1.cx + viewD[0][0]) % l1.w; if (vx < 0) vx += l1.w;
    bool was = loopsAt(mapId, l1.w), tied, walked = loopWalked(r, l1.cx, l1.w, viewCont, tied);
    if (walked && !narrowMap(l1.w)) loopsSeen[mapId] = (uint16_t)l1.w;
    if (!tied && !narrowMap(l1.w) && vx > l1.w - 256 + PAST_EDGE && (art || vx < l1.w - PAST_EDGE || was)) {
      if (mapId == loopRunMap && l1.w == loopRunW) loopRun++; else { loopRunMap = mapId; loopRunW = l1.w; loopRun = 1; }
      if (vx == loopVx && loopRun) loopRun--;             /* only a camera on the move: a door's arrival stands still */
      if (loopRun >= LOOP_RUN) loopsSeen[mapId] = (uint16_t)l1.w;
    } else loopRun = 0;
    loopVx = vx;
    if (!was && loopsAt(mapId, l1.w)) markAge = 0;
    if (!was && loopsAt(mapId, l1.w)) loopGlide = drawField && viewCont ? drawS : 0;
    else if (loopGlide) loopGlide = loopsAt(mapId, l1.w) ? (abs(loopGlide) <= GLIDE ? 0 : loopGlide - (loopGlide > 0 ? GLIDE : -GLIDE)) : 0;
  }
  bool stops = !art && !loopsAt(mapId, l1.w);
  l1.cx = unwrapCam(l1.cx, l1.w, stops);
  if (start <= 1) {                                       /* once a frame: the drawn camera for the shift and the sides */
    (void)hofs1;
    drawCam = (l1.cx + viewD[0][0]) % l1.w;
    if (drawCam < 0) drawCam += l1.w;
    drawCam = unwrapCam(drawCam, l1.w, stops);                /* a narrow room: the camera as the room is seen (it may be < 0) */
    drawField = true;
    /* a scene whose art loops (ART_LOOPS) is never moved: at 16:9 its art (336) was narrower than the picture, so shiftFor
     * gave 0 anyway; at 3:2 (0.39) the picture is 336 too, and it was moved 32 px off the game's own */
    drawS = art ? 0 : stops ? shiftFor(drawCam, l1.w, mapId) : loopGlide;
    Layer room;
    if (fogRoom(mapId, l1.w) && layerOf(r, 1, room)) {     /* the room is layer 2: its camera and its edges */
      drawCam = (room.cx + viewD[1][0]) % room.w;
      if (drawCam < 0) drawCam += room.w;
      drawCam = unwrapCam(drawCam, room.w, true);
      drawS = shiftFor(drawCam, room.w, mapId);
    }
    drawS2 = drawS;
    wideInfo[2] = seen; wideInfo[3] = same; wideInfo[4] = drawCam; wideInfo[5] = drawS; wideInfo[6] = mapId; wideInfo[7] = art || loopsAt(mapId, l1.w);
  }
  (void)hofs2;
  int ws = wsNow();
  if (start <= 1) { bandSrc[0] = bandSrc[1] = r; heldNow[0] = heldNow[1] = 0; ringBadNow[0] = ringBadNow[1] = -1; }
  for (int n = 0; n < 2; n++) {
    Layer l;
    if (n == 0) l = l1; else if (!layerOf(r, 1, l)) continue; else { if (art) l.w = art; l.cx = unwrapCam(l.cx, l.w); }
    /* columns on the game's own screen under both this frame's camera and the last one's are left as the game has them;
     * everything else in the picture comes from the map. The cameras as drawn (viewD; l keeps memory's for the ring) */
    int cx = l.cx + viewD[n][0], cy = l.cy + viewD[n][1];
    if (start <= 1) { bandSrc[n] = heldOrLive(r, v, l, n, mapId, cx, cy); heldNow[n] = !bandSrc[n] ? 2 : bandSrc[n] != r; }
    const uint8_t *src = bandSrc[n];
    int px = bandCam[n][0], py = bandCam[n][1];
    if (px == NOCAM || abs(px - cx) > 32 || abs(py - cy) > 32) { px = cx; py = cy; }
    bandCam[n][0] = cx; bandCam[n][1] = cy;
    if (!src) continue;                                   /* the layer isn't drawn from its map (heldOrLive) */
    int lo = px < cx ? px : cx, hi = px > cx ? px : cx, top = py < cy ? py : cy, bot = py > cy ? py : cy;
    int sh = n ? drawS2 : drawS;
    int left = (lo + sh - ws - 16) >> 4, right = (hi + sh + 256 + ws + 16) >> 4;
    int keep0 = (hi + 15) >> 4, keep1 = (lo + 240) >> 4;     /* whole metatiles inside the game's own screen under both */
    int y0 = top >> 4, y1 = (bot + 223) >> 4;
    /* 0.42: layer 2 wraps at its own map's width unless that map is narrower than the picture. The game builds both layers'
     * columns modulo their own widths; the desert's cloud shadows (0x154, layer 2 624 wide) are scrolled by the game on
     * their own across their seam, and taken from layer 1's loop they were carried on in stripes in the right side and in
     * the game's own last 8 columns, where the game shows them wrapped (the Mech Rider check, Dec 10) */
    bool loops = art || loopsAt(mapId, l1.w) || (n == 1 && !narrowMap(l.w));
    int mw = l.w >> 4;
    for (int mx = left; mx <= right; mx++) {
      if (mx >= keep0 && mx <= keep1) continue;
      /* past a map that doesn't loop (a narrow room) its edge is carried on (since 0.2): the map's first or
       * last column of metatiles again, so a room's own surround goes on without a seam. Off: black, in video() */
      int sx = mx;
      if (!loops && (mx < 0 || mx >= mw)) {
        if (!edgeOn) continue;
        sx = mx < 0 ? 0 : mw - 1;
      }
      for (int my = y0 - 1; my <= y1 + 1; my++) {
        for (int q = 0; q < 4; q++) {
          unsigned at = ringSlot(l, mx * 16 + (q & 1) * 8, my * 16 + (q >> 1) * 8), w = layerWord(src, l, sx, my, q);
          if (v[at] == w || nput >= (int)(sizeof bandPut / sizeof *bandPut)) continue;
          bandPut[nput].at = (uint16_t)at; bandPut[nput].was = v[at]; nput++;
          v[at] = (uint16_t)w;
          wideInfo[n]++;
        }
      }
    }
  }
}
static void bandsOut(void) {
  uint16_t *v = (uint16_t *)SuperFamicom::dualVram();
  while (nput) { nput--; v[bandPut[nput].at] = bandPut[nput].was; }
}

/* The sky over a mode 7 flight (0.10; the opening's flight over the land, and Flammie's): the lines above the horizon are
 * mode 1, the sky's gradient and the far horizon on BG2 (a 64 x 32 map at $5800), clouds on BG1 (64 x 32 at $5000).
 * Each is a ring: the game writes a column only as its own 256-px view turns onto it. So in the sides stood what the ring
 * still held from before: tile 0 at first, which bsnes-hd widened into black boxes (0.1 to 0.10), and after a turn the
 * clouds and the horizon of another part of the sky, cut off straight at the old screen's edge (until 0.69).
 * Since 0.70 the sides' columns come from where the game takes its own ($C0:8455): the ROM has the whole sky, a byte a row
 * and 16 rows a column, BG1's 224 columns round from $C6:5700 and BG2's 160 from $C6:4A00, and $BC and $BD name the ones
 * at the left edge of the view at the scrolls $A9 and $AD. They go in for the drawing only (taken out with the bands), and
 * only while every column inside the game's own view is as the ROM has it. Otherwise, for BG2, as from 0.10 to 0.69: each
 * column outside the view that is tile 0 gets the word 32 columns away, which is on the game's own screen and so always
 * written (the gradient rows are one tile across, and the horizon goes on as the game draws it 256 px along). */
static const struct { unsigned rom; int cols; unsigned at, px; } SKY[2] = { { 0x65700, 224, 0xBC, 0xA9 }, { 0x64A00, 160, 0xBD, 0xAD } };
static int skyMap = -1, skyHofs;
static int skyRing[2], skyLeft[2], skyCol[2] = { -1, -1 };   /* per layer: its map, the ring's column at the view's left edge, and the ROM's there (-1: not as the ROM has it) */
static unsigned skySlot(int n, int j, int r) { int c = (skyLeft[n] + j) & 63; return (unsigned)(skyRing[n] + (c & 32 ? 0x400 : 0) + r * 32 + (c & 31)) & 0x7FFF; }
static bool skyFits(int n, const uint16_t *v, const uint8_t *rom, int at) {
  for (int j = 1; j <= 30; j++) {                          /* whole inside the view; the ones at its edges may come a frame late */
    const uint8_t *q = rom + SKY[n].rom + 16 * ((at + j) % SKY[n].cols);
    for (int r = 0; r < 16; r++) if ((v[skySlot(n, j, r)] ^ (q[r] | (v[skySlot(n, 16, r)] & 0xFF00))) & 0xFFFF) return false;
  }
  return true;
}
static void skyFind(const uint16_t *v, const uint8_t *r, const uint8_t *rom) {
  for (int n = 0; n < 2; n++) {
    int d = ((skyLeft[n] - (int)(w16(r, SKY[n].px) >> 3) + 32) & 63) - 32, at = r[SKY[n].at], N = SKY[n].cols;
    skyCol[n] = -1;
    if (at >= N) continue;
    for (int t = 0; t < 3 && skyCol[n] < 0; t++) {         /* memory's words may be a step ahead of the picture's scroll */
      int c = ((at + d + (t == 1 ? 1 : t == 2 ? -1 : 0)) % N + N) % N;
      if (skyFits(n, v, rom, c)) skyCol[n] = c;
    }
  }
}
static void skyIn(unsigned start) {
  uint16_t *v = (uint16_t *)SuperFamicom::dualVram();
  const uint8_t *w = (const uint8_t *)SuperFamicom::dualWram();
  unsigned size = 0; const uint8_t *rom = SuperFamicom::dualRom(&size);
  if (!v) return;
  if (start <= 1) {                                       /* once a frame: is this the flight, and its maps and scrolls */
    skyMap = -1; skyCol[0] = skyCol[1] = -1;
    unsigned a[8], b[8];
    SuperFamicom::dualLineBg(24, a); SuperFamicom::dualLineBg(64, b);
    if (a[0] == 1 && b[0] == 1 && a[2] == b[2] && a[5] == b[5] && ((a[7] >> 2) & 3) == 1 &&
        (lineMode7(120) || lineMode7(160) || lineMode7(200))) {
      skyMap = (int)(a[2] & 0x7FFF); skyHofs = (int)a[5];
      if (w && rom && size >= 0x66500 && (a[7] & 3) == 1 && a[1] == b[1] && a[3] == b[3]) {
        skyRing[0] = (int)(a[1] & 0x7FFF); skyRing[1] = skyMap;
        skyLeft[0] = (int)(a[3] & 511) >> 3; skyLeft[1] = (int)(a[5] & 511) >> 3;
        skyFind(v, w, rom);
      }
    }
  }
  if (skyMap < 0) return;
  int side = (wsNow() + 7) / 8 + 1; if (side > 15) side = 15;
  for (int n = 0; n < 2; n++) {
    if (skyCol[n] < 0 || !rom) continue;
    uint16_t hi[16];
    for (int r = 0; r < 16; r++) hi[r] = v[skySlot(n, 16, r)] & 0xFF00;
    for (int j = -side; j <= 32 + side; j++) {
      if (j >= 1 && j <= 30) continue;
      const uint8_t *q = rom + SKY[n].rom + 16 * ((skyCol[n] + j + SKY[n].cols) % SKY[n].cols);
      for (int r = 0; r < 16; r++) {
        unsigned at = skySlot(n, j, r); uint16_t t = (uint16_t)(hi[r] | q[r]);
        if (v[at] == t || nput >= (int)(sizeof bandPut / sizeof *bandPut)) continue;
        bandPut[nput].at = (uint16_t)at; bandPut[nput].was = v[at]; nput++;
        v[at] = t;
        wideInfo[n]++;
      }
    }
  }
  if (skyCol[1] >= 0) return;
  int c0 = (skyHofs & 511) >> 3;                          /* the view's first column: it covers c0 .. c0 + 32 (33 with a part) */
  for (int r = 0; r < 32; r++) for (int c = 0; c < 64; c++) {
    if (((c - c0) & 63) <= 32) continue;
    unsigned at = (unsigned)(skyMap + (c & 32 ? 0x400 : 0) + r * 32 + (c & 31)) & 0x7FFF;
    if (v[at] & 0x3FF) continue;
    int c2 = (c + 32) & 63;
    unsigned from = (unsigned)(skyMap + (c2 & 32 ? 0x400 : 0) + r * 32 + (c2 & 31)) & 0x7FFF;
    if (!(v[from] & 0x3FF) || nput >= (int)(sizeof bandPut / sizeof *bandPut)) continue;
    bandPut[nput].at = (uint16_t)at; bandPut[nput].was = v[at]; nput++;
    v[at] = v[from];
    wideInfo[1]++;
  }
}

/* What hangs in that sky (0.71): the compass (N, NE, E ...: a name every 192 px, y 16) and, late in the story, the Mana Fortress. The game places
 * them itself, as sprites ($C1:FDE4, then $C2:B10A; ..\..\som-link\RAM-MAP.md, "The sky in flight"), and drops each piece outside its own
 * 256 px, so in the wide picture they went at the old screen's edges (0.1 to 0.70).
 * Letting the game itself place more isn't safe: it has 20 places for them, two names and the Fortress fill 19, and with all 20 taken the
 * loop that hides the ones left over runs through the whole of its memory. So the pieces for the sides go among the PPU's sprites for the drawing only, in
 * places that hold nobody, and are taken out with the bands. The game never sees them.
 * They are worked out as the game does it, from the numbers it had when it made the list being drawn: those of the end of a frame, where the
 * flight's loop waits for the screen ($EC bit 0: skySnap). Only while that gives, piece by piece, what the game's own list holds. */
enum { SKY_AT = 64, SKY_PLACES = 20, SKY_MORE = 28 };
struct SkyPiece { int x, y; unsigned t; };               /* t: its character | its attributes << 8 */
struct SkyNums { bool ok; uint8_t dp[256], fort[4], line; };
static SkyNums skyNums[2];                               /* the newest, and the ones before: a late frame shows the list before again */
struct SkyList { SkyPiece own[SKY_PLACES], more[SKY_MORE]; int no, nm, letters, hide; };     /* the game's, those to add (letters first); the game's from hide on go out of sight */
static SkyList skyNow;
static struct { unsigned at, was[5]; } skyPut[SKY_MORE + SKY_PLACES];
static int skyPutN, skyInfo[4];                          /* for the tests: whose numbers fit (1 the newest, 2 the ones before, 0 none), the game's pieces, letters and pieces of the Fortress added */
static void skySnap(bool loaded) {
  const uint8_t *r = (const uint8_t *)SuperFamicom::dualWram();
  if (loaded) skyNums[0].ok = skyNums[1].ok = false;
  if (!r || !wantWide || !(r[0xEC] & 1)) return;
  skyNums[1] = skyNums[0];
  SkyNums &s = skyNums[0];
  s.ok = true; memcpy(s.dp, r, sizeof s.dp); memcpy(s.fort, r + 0x128, sizeof s.fort); s.line = r[0xFD8];
}
static int skyTimes(int v, int m) { int a = v < 0 ? -v : v; if (m < 256) a = a * m >> 8; return v < 0 ? -a : a; }     /* $C2:B453 */
static int skyOff(unsigned a, unsigned b) { int v = (int16_t)(uint16_t)(a - (b & 0xFFF)); return v >= 0x800 ? v - 0x1000 : v < -0x7FF ? v + 0x1000 : v; }
static void skyList(const SkyNums &s, const uint8_t *rom, int ws, SkyList &l) {
  l.no = l.nm = l.letters = 0; l.hide = SKY_PLACES;
  if (w16(s.dp, 0x8C) || (s.dp[0xF2] & 0x80)) return;      /* neither is shown */
  int head = (int)w16(s.dp, 0xF6);
  auto side = [&](int x) { return x > -8 - ws && x < 256 + ws; };
  auto add = [&](const SkyPiece &p, bool his) {
    if (his) { if (l.no < SKY_PLACES) l.own[l.no] = p; l.no++; }
    else if (l.nm < SKY_MORE) l.more[l.nm++] = p;
  };
  /* the compass: eight names, each its heading and its tiles, an arrow at either end; $400 a full circle, 1.5 px each */
  for (int k = 0; k < 8; k++) {
    unsigned p = 0x10000 + w16(rom, 0x1FEE2 + 2 * k);
    int at = (int)w16(rom, p), d = at - head, n = at & 0x80 ? 4 : 3;
    if (d >= 0x200) d -= 0x400; else if (d < -0x200) d += 0x400;
    int x = 128 - (d + (d >> 1)) - 4 * n;
    for (int i = 0; i < n; i++, x += 8) {
      bool his = d >= -0x80 && d < 0x80 && x >= -8 && x < 256;
      if (his || side(x)) add({ x, 16, w16(rom, p + 2 + 2 * i) }, his);
    }
  }
  l.letters = l.nm;
  if (!(s.dp[0xE3] & 0x40)) return;
  /* the Fortress: where it is from him, turned by his heading ($C2:B287), then how far off to the side and how deep */
  int dx = skyOff(w16(s.fort, 0), w16(s.dp, 0xFA)), dy = skyOff(w16(s.fort, 2), w16(s.dp, 0xFC)), i = head & 0xFF;
  if (head & 0x100) i = 256 - i;
  int m = (int)w16(rom, 0xFD22 + 2 * i), c = (int)w16(rom, 0xFD22 + 2 * (256 - i));
  int xs = skyTimes(dx, m), ys = skyTimes(dy, m), xc = skyTimes(dx, c), yc = skyTimes(dy, c), off, deep;
  switch (head >> 8 & 3) {
  case 0: off = xc - ys; deep = -(yc + xs); break;
  case 1: off = -(xc + ys); deep = yc - xs; break;
  case 2: off = ys - xc; deep = yc + xs; break;
  default: off = xc + ys; deep = xs - yc;
  }
  if (deep < 8 || deep >= 0x200) return;
  int z = deep >> 1, e = 256 - z, a = off < 0 ? -off : off;
  int q = (((a >> 1) - (a >> 3)) << 8) / (z + (e >> 3) + (e >> 2 & 1));
  bool shown = a < 0x150 && q < 0x80;                     /* by the game */
  int x0 = off < 0 ? 127 - q : 128 + q, up = s.dp[0xF8] - 0xD0, y0 = (((up < 0 ? -up : up) >> 3) << 8) / z;
  if (q > 128 + ws + 24 || y0 >= 0x80) return;
  y0 = up < 0 ? ((y0 ^ 0xFF) + s.line) & 0xFF : y0 + s.line;
  if (y0 > (up < 0 ? 0x7F : 0xFF) || (y0 -= 0x20) < 0) return;
  SkyPiece f[18]; bool his[18], cut = false; int nf = 0, no = l.no;
  auto piece = [&](unsigned p) {
    int x = x0 + (int8_t)rom[p + 1], y = y0 + (int8_t)rom[p];
    if (y < 0 || y > 255 || !side(x)) return;
    his[nf] = shown && x >= 0 && x < 256; cut |= !his[nf]; f[nf++] = { x, y, w16(rom, p + 2) };
  };
  unsigned p = 0x20000 + w16(rom, 0x2B7A4 + 2 * (z >> 5 ^ 7));
  for (int n = rom[p++] & 15; n > 0; n--, p += 4) piece(p);
  if (shown && s.dp[0xBF]) {                               /* he is about to land on it: its light */
    int b = s.dp[0xBF] & 0x80 ? 0x7F : s.dp[0xBF];
    y0 = ((2 * b * (y0 + 0x20) >> 8) + 0xE4) & 0xFF;
    p = 0x20000 + w16(rom, 0x2B7B4 + (w16(s.dp, 0xF4) >> 1 & 6)); piece(p); piece(p + 4);
  }
  for (int k = 0; k < nf; k++) if (his[k]) add(f[k], true);
  if (!cut) return;
  if (l.no > no) l.hide = no;                              /* cut by the old edge: all of it is drawn from here, in the game's order (they lie over one another) */
  for (int k = 0; k < nf; k++) add(f[k], false);
}
static bool skyIsHis(const SkyList &l) {                   /* the PPU's list is what the numbers give */
  if (!l.no || l.no >= SKY_PLACES) return false;
  for (int i = 0; i < SKY_PLACES; i++) {
    unsigned o[5]; SuperFamicom::dualObj((unsigned)(SKY_AT + i), o);
    if (i >= l.no) { if (o[1] != 225) return false; continue; }          /* hidden at y 224; bsnes keeps a sprite's line + 1 */
    if ((int)o[0] != (l.own[i].x & 511) || (int)o[1] != l.own[i].y + 1 || (o[3] | (o[4] & 0xFF00)) != l.own[i].t) return false;
  }
  return true;
}
static void skyObjsOut() { while (skyPutN) { skyPutN--; SuperFamicom::dualObjPut(skyPut[skyPutN].at, skyPut[skyPutN].was); } }
static void skyObjsIn(unsigned start) {
  if (start <= 1) {                                       /* once a frame, with its first lines */
    unsigned size = 0; const uint8_t *rom = SuperFamicom::dualRom(&size);
    if ((skyMap >= 0 || lineMode7(200)) && rom && size >= 0x68000) for (int k = 0; k < 2 && !skyInfo[0]; k++) {      /* and the picture as he comes down, all ground */
      if (!skyNums[k].ok) continue;
      skyList(skyNums[k], rom, wsNow(), skyNow);
      if (skyIsHis(skyNow)) { skyInfo[0] = k + 1; skyInfo[1] = skyNow.no; skyInfo[2] = skyNow.letters; skyInfo[3] = skyNow.nm - skyNow.letters; }
      else skyNow.nm = 0;
    }
  }
  if (!skyNow.nm) return;
  auto put = [&](unsigned at, const unsigned *n) { SuperFamicom::dualObj(at, skyPut[skyPutN].was); skyPut[skyPutN++].at = at; SuperFamicom::dualObjPut(at, n); };
  unsigned at = 127, o[5];
  for (int i = skyNow.nm - 1; i >= 0; i--, at--) {         /* the last furthest back: a sprite lies over those after it */
    for (; at >= SKY_AT + SKY_PLACES; at--) { SuperFamicom::dualObj(at, o); if (!o[2] && o[1] >= 225 && o[1] <= 240) break; }
    if (at < SKY_AT + SKY_PLACES) return;
    const SkyPiece &p = skyNow.more[i];
    unsigned n[5] = { (unsigned)p.x & 511, (unsigned)p.y + 1, 0, p.t & 0xFF, p.t & 0xFF00 };
    put(at, n);
  }
  for (int i = skyNow.hide; i < skyNow.no; i++) { SuperFamicom::dualObj((unsigned)(SKY_AT + i), o); o[1] = 225; put((unsigned)(SKY_AT + i), o); }
}
extern "C" void som_sky_info(int *o) { memcpy(o, skyInfo, sizeof skyInfo); }
extern "C" int som_sky_piece(int i, int *o) { if (i < 0 || i >= skyNow.nm) return 0; o[0] = skyNow.more[i].x; o[1] = skyNow.more[i].y; o[2] = (int)skyNow.more[i].t; return 1; }

/* The opening's log (0.15; map 256, where the hero and the two boys stand on a log across the waterfall), drawn from one
 * edge of the screen to the other; until then it stopped short on both sides, with the waterfall beside it.
 * On the log's lines the game hides BG1 (the waterfall) under window 1 over its whole 256 px and shows BG3, which
 * holds the log; BG2 is on the sub screen only. bsnes-hd draws BG3 within the 256 px (wsbg3 off: elsewhere it's the HUD and
 * the windows, a 32-wide map that would repeat), and since 0.3 a field layer's window over the whole width keeps that width
 * (the 0.3 fix for the black beside this log), so the sides showed the cliffs and waterfall where the log stops. Now, on
 * such a line (mode 1, window 1 over 0-255 hiding BG1 on the main screen, BG3 on the main screen), BG3 is drawn over the
 * width (its 256-px map repeats, as the hardware wraps it) and the window is stretched as bsnes-hd does, so the log runs
 * to both edges as it does to the game's own. Only in the maps listed (LOG_MAPS), in the field. bsnes-dual.patch reads
 * dual_wideline in background.cpp.
 * The scene's end: the map word turns to the next scene's (0x080) 56 frames before the log has faded out, so a frame
 * right after one with log lines is checked whatever its map (logLast); the run ends at the first frame without them. */
static int logLinesNow, logLast;
static const int LOG_MAPS[] = { 0x100 };
static void logLines(unsigned start) {
  if (start > 1) return;                                  /* once a frame, with its first lines */
  memset(dual_wideline, 0, sizeof dual_wideline);
  logLast = logLinesNow;
  logLinesNow = 0;
  if (!drawField) return;
  const uint8_t *r = (const uint8_t *)SuperFamicom::dualWram();
  if (!r) return;
  int mapId = (int)w16(r, 0xDC) & 0x1FF;
  bool listed = logLast > 0;
  for (int m : LOG_MAPS) listed |= m == mapId;
  if (!listed) return;
  for (unsigned y = 1; y < 240; y++) {
    unsigned w[10], io[6], b[8];
    SuperFamicom::dualLine(y, w); SuperFamicom::dualLineIo(y, io); SuperFamicom::dualLineBg(y, b);
    if (b[0] == 1 && w[0] == 0 && w[1] == 255 && (w[4] & 0x1F) == 0x11 && (io[0] & 4)) { dual_wideline[y] = 1; logLinesNow++; }
  }
}

/* Flammie over the field (0.69). Picking the party up and setting it down ($00:A462, a frame at a time) he isn't sprites but layer 3, the
 * HUD's, with a map of its own at $5C00: his picture is 24 x 12 tiles, and the game writes one column of it a frame, as it comes
 * onto its 256-px view, and blanks each as it leaves. In the wide picture he so came in and went out at the old screen's edges,
 * cut off straight (0.1 to 0.68), and a landing's scene ends, the HUD's map back, with his tail not yet past the sides.
 * So he is drawn here, whole, and the core leaves layer 3 out on those frames (dual_wideline bit 1; bsnes-dual.patch background.cpp): his tiles by
 * the game's own tables in the ROM, their characters, colours and light as the lines had them, in front of everything, as layer 3
 * is there; moved with the field near a map's edge, where layer 3 alone wouldn't be; and after the scene's last frame on at his
 * 8 px a frame until he is past the sides.
 * The place is from the scene's phase ($52: 1 and 2 a landing, from the right; 3 and 4 he picks them up, from the left) and its scroll ($3E),
 * put back to the scroll the lines were drawn with. Only while the game's own view holds just what the tables say, every
 * column of it; otherwise (a hack's other picture) the core draws layer 3 as before. */
enum { FLAM_MAP = 0x5C00, FLAM_COLS = 24, FLAM_ROWS = 12, FLAM_TOP = 8, FLAM_STEP = 8, FLAM_LINE = 100, FLAM_TILES = 0x67400, FLAM_ATTR = 0x67520 };
static int flamWay;                     /* 0 nobody, 1 a landing, 3 he picks the party up */
static int flamGone;                    /* the px he has flown since he came in, as drawn */
static bool flamOn;                     /* he is drawn here on this picture */
static int flamV, flamInfo[4];          /* layer 3's vertical scroll; for the tests: way, px, drawn here, columns that weren't as the tables say */
static uint8_t flamPix[FLAM_ROWS * 8][FLAM_COLS * 8];     /* his tiles as they show: a colour 0-15, nothing where its low two bits are 0 */
static uint16_t flamCol[16];
extern "C" unsigned char *dual_layers;     /* GRAPHICS: what each pixel is (somgfx.inc) */
static int flamX(int c) { return flamWay == 1 ? 8 * (c - 1) - flamGone + 256 : flamGone - 8 - 8 * c; }     /* column c on the game's screen */
static uint16_t flamWord(const uint8_t *rom, int c, int r) {
  int t = rom[FLAM_TILES + c + FLAM_COLS * r], n = rom[FLAM_ATTR + (c >> 1) + 12 * r];
  n = c & 1 ? n >> 4 : n & 15;
  if (flamWay == 3) n ^= 4;                                /* mirrored: he flies to the right */
  return (uint16_t)((t & 0x80 ? 0x20 : t + 0x20) | (((n & 12) | 2) << 4 | (n & 3) << 2 | 1) << 8);
}
static void flamIn(unsigned start) {
  if (start > 1) return;                                  /* once a frame, with its first lines */
  int was = flamWay, gone = flamGone, ws = wsNow();
  flamOn = false; flamWay = 0; memset(flamInfo, 0, sizeof flamInfo);
  const uint8_t *r = (const uint8_t *)SuperFamicom::dualWram();
  const uint16_t *v = (const uint16_t *)SuperFamicom::dualVram();
  unsigned size = 0; const uint8_t *rom = SuperFamicom::dualRom(&size);
  if (!frameOn || !drawField || !r || !v || !rom || size < 0x68000) return;
  unsigned b[7]; SuperFamicom::dualLineBg3(FLAM_LINE, b);
  int ph = r[0x52], q = r[0x3E], hofs = (int)(b[3] & 255);
  bool his = b[1] == FLAM_MAP && !b[2] && (b[6] & 15) == 9;           /* mode 1, layer 3 in front, its map his */
  if (his && ph >= 1 && ph <= 4) {
    int late = (int8_t)(uint8_t)(hofs - q);               /* the lines were drawn with the scroll of the frame before */
    flamWay = ph < 3 ? 1 : 3;
    flamGone = ph == 1 ? q + late : ph == 2 ? 256 + q + late : (ph == 3 ? (q ? 256 - q : 0) : q ? 512 - q : 256) - late;
  } else if (was && !ph && gone >= 432) {                  /* the scene is over: on, out of the picture */
    flamWay = was;
    flamGone = his && hofs ? (was == 1 ? 256 + hofs : 512 - hofs) : gone + FLAM_STEP;
    if (flamGone >= 432 + 2 * ws || (was == 3 && !his)) { flamWay = 0; return; }
  } else return;
  if (his) {
    /* the lines alike, and the game's view as the tables say */
    bool ok = !(hofs & 7);
    for (unsigned y = 1; y <= 224 && ok; y++) {
      unsigned l[7]; SuperFamicom::dualLineBg3(y, l);
      if (!(l[6] & 16)) ok = l[0] == b[0] && l[1] == b[1] && l[2] == b[2] && l[3] == b[3] && l[4] == b[4] && (l[5] & 3) == 1 && (l[6] & 15) == 9;
    }
    auto empty = [&](unsigned word) { unsigned at = b[0] + (word & 0x3FF) * 8, any = 0; for (int i = 0; i < 8; i++) any |= v[(at + i) & 0x7FFF]; return !any; };
    for (int k = 0; k < 32 && ok; k++) {
      int x = (8 * k - hofs) & 255, c = flamWay == 1 ? (x + flamGone - 256 + 8) >> 3 : (flamGone - 8 - x) >> 3;
      bool in = c >= 0 && c < FLAM_COLS;
      for (int j = 0; j < 32; j++) {
        uint16_t have = v[(FLAM_MAP + 32 * j + k) & 0x7FFF];
        if (in && j >= FLAM_TOP && j < FLAM_TOP + FLAM_ROWS) { uint16_t want = flamWord(rom, c, j - FLAM_TOP); if (have != want && !(empty(have) && empty(want))) ok = false; }
        else if (!empty(have)) ok = false;
      }
      if (!ok) flamInfo[3] = c + 100;
    }
    flamInfo[0] = flamWay; flamInfo[1] = flamGone;
    if (!ok) return;                                       /* as the core draws it */
    flamV = (int)(b[4] & 255);
    for (int c = 0; c < FLAM_COLS; c++) for (int j = 0; j < FLAM_ROWS; j++) {
      unsigned e = flamWord(rom, c, j), pal = e >> 10 & 7;
      for (int i = 0; i < 8; i++) {
        unsigned p = v[(b[0] + (e & 0x3FF) * 8 + (e & 0x8000 ? 7 - i : i)) & 0x7FFF];
        for (int k = 0; k < 8; k++) { int bit = e & 0x4000 ? k : 7 - k; flamPix[8 * j + i][8 * c + k] = (uint8_t)(pal << 2 | (p >> bit & 1) | (p >> (8 + bit) & 1) << 1); }
      }
    }
    if (!(b[6] & 16)) memcpy(flamCol, SuperFamicom::dualLineCg(FLAM_LINE), sizeof flamCol);
    for (unsigned y = 1; y < 240; y++) dual_wideline[y] |= 2;
  }
  flamOn = true;
  flamInfo[0] = flamWay; flamInfo[1] = flamGone; flamInfo[2] = his ? 1 : 2;
}
static void flamDraw(unsigned w, unsigned h) {
  if (!flamOn) return;
  int hx = curHx, gw = (int)w / hx, x0 = curWide - drawS, litFor = -1;
  uint16_t lit[16];
  for (unsigned y = 0; y < h; y++) {
    int row = (int)((y + 1 + (unsigned)flamV) & 255) - 8 * FLAM_TOP;       /* row y is line y + 1 */
    if (row < 0 || row >= 8 * FLAM_ROWS) continue;
    unsigned l[10]; SuperFamicom::dualLine(y + 1, l);
    const uint32_t *luma = SuperFamicom::dualLight(l[9] & 15);
    if ((l[9] & 16) || !luma) continue;
    if ((int)(l[9] & 15) != litFor) {
      litFor = (int)(l[9] & 15);
      for (int k = 0; k < 16; k++) { uint32_t p = luma[flamCol[k] & 0x7FFF]; lit[k] = (uint16_t)(((p >> 8) & 0xF800) | ((p >> 5) & 0x07E0) | ((p >> 3) & 0x001F)); }
    }
    uint16_t *o = fb + y * w;
    unsigned char *m = dual_layers ? dual_layers + (y + 8) * (unsigned)gw : nullptr;       /* GRAPHICS: layer 3 in front, as the core says it (somgfx.inc) */
    for (int c = 0; c < FLAM_COLS; c++) {
      int x = x0 + flamX(c);
      const uint8_t *p = flamPix[row] + 8 * c;
      for (int k = 0; k < 8; k++, x++) {
        if (!(p[k] & 3) || x < 0 || x >= gw) continue;
        for (int i = 0; i < hx; i++) o[x * hx + i] = lit[p[k]];
        if (m) m[x] = 2 << 5 | 10;
      }
    }
  }
}

extern "C" void som_flam_info(int *o) { memcpy(o, flamInfo, sizeof flamInfo); }

/* The Mana Tree's last scene (map 236, 0.72): the game blends its sprites with the layer behind them there, for the beams of light near the end, and so
 * the three stand-ins who are there until the white flash (records 3 to 5, kinds 8A to 8C) come out pale. Drawn solid here, as everybody is elsewhere. */
static void treeSolid(unsigned start) {
  const uint8_t *r = (const uint8_t *)SuperFamicom::dualWram(); if (!r || (r[0xDC] | r[0xDD] << 8) != 236) return;
  bool three = true; for (unsigned b = 0xE600; b < 0xEC00; b += 0x200) three &= r[b + 0x180] >= 0x8A && r[b + 0x180] <= 0x8C;   /* a beam (BE) takes two of the places */
  if (three) for (unsigned y = start; y < 240; y++) SuperFamicom::dualLineSolid(y);
}
static void gfxWet(unsigned start);                        /* GRAPHICS (somgfx.inc, 0.66): reads the water's tiles while the sides' are in video memory */
extern "C" void dual_bands(bool in, unsigned start, unsigned hofs1, unsigned hofs2) {
  static unsigned from;                                    /* the batch's first line */
  if (!in) { gfxWet(from); skyObjsOut(); if (nput) bandsOut(); memset(dual_shift, 0, sizeof dual_shift); return; }
  from = start; nput = 0; skyPutN = 0; treeSolid(start);
  memset(dual_shift, 0, sizeof dual_shift);
  if (start <= 1) { wideInfo[0] = wideInfo[1] = 0; skyNow.nm = 0; memset(skyInfo, 0, sizeof skyInfo); }
  if (!wantWide) { drawCam = -1; drawField = false; drawS = drawS2 = 0; if (start <= 1) { memset(dual_wideline, 0, sizeof dual_wideline); flamOn = false; flamWay = 0; } return; }
  bandsIn(start, hofs1, hofs2);
  logLines(start);
  flamIn(start);
  if (!drawField) { skyIn(start); skyObjsIn(start); }
  if (drawField && drawS) { dual_shift[0] = drawS; dual_shift[1] = drawS2; dual_shift[2] = drawS; }
  /* the field: a layer's window over the game's whole width keeps that width (bsnes-dual.patch window.cpp); stretched over
   * the bands it blacked them (the intro's log: BG1 hidden behind it on those lines) */
  dual_shift[3] = drawField ? 1 : 0;
}

/* ------------------------------------------------------------------ the sides with nothing of the game to show */
/* Where the sides have nothing of the game to show (since 0.2; renders of each way: ..\Renders\sides-0.1):
 * - a room narrower than the wide picture: its edge carried on (bandsIn puts the map's edge column there, so the PPU draws
 *   it with the picture: its fades, palettes and layers as the game's own);
 * - the game select screen (mode 5, its leafy backdrop on BG1, which bsnes-hd doesn't widen): the backdrop carried on,
 *   drawn here from video memory with the PPU's own light table, so it joins the middle exactly and fades with it;
 * - anything else off the field (the title and logo screens, on black; a load's dark frames): black. Mode 7 is wide by
 *   itself. */

/* The game select screen: every sampled line mode 5 with BG1's 32 x 32 map at $4800 on the main screen. */
static bool leavesScreen() {
  static const unsigned TRY[] = { 24, 112, 200 };
  for (unsigned y : TRY) {
    unsigned o[8], l[10];
    SuperFamicom::dualLineBg(y, o); SuperFamicom::dualLine(y, l);
    if (o[0] != 5 || o[1] != 0x4800 || (o[7] & 3) != 0 || !(l[6] & 1)) return false;
  }
  return true;
}
/* BG1 (4bpp, a 16 x 8 hires tile is characters n and n + 1) into the output columns outside the middle, line by line with
 * each line's scroll and light. Hires: an output column is a hires pixel, and the scroll counts twice.
 * 0.10: a character's row is decoded once for its 8 columns, and the 128 colours are lit once a line (once a frame while the
 * light holds), not per pixel. Per pixel it cost an eighth of a frame on the PC on these screens only, the game select and
 * the name entry, which felt slow on the Duo. The same pixels:
 * tests/sidescheck.py. */
static void leavesDraw(uint16_t *out, unsigned w, unsigned h, int ws) {
  const uint16_t *vr = (const uint16_t *)SuperFamicom::dualVram();
  const uint16_t *cg = SuperFamicom::dualCgram();
  unsigned b[7]; SuperFamicom::dualBg(0, b);         /* character base (VRAM word), screen, size, tile size, scroll, mode */
  unsigned chars = b[0] & 0x7FFF;
  int X0 = ws * 2, X1 = (ws + 256) * 2;
  uint16_t lit[128]; int litFor = -1;                 /* the colours (0: the backdrop, else palette * 16 + index) as lit */
  for (unsigned y = 0; y < h; y++) {
    unsigned line = y + 1, o[8], l[10];               /* row y is line y + 1 (224 lines) */
    SuperFamicom::dualLineBg(line, o); SuperFamicom::dualLine(line, l);
    const uint32_t *luma = SuperFamicom::dualLight(l[9] & 15);
    bool dark = (l[9] & 16) || o[0] != 5 || !luma || !(l[6] & 1);
    uint16_t *row = out + y * w;
    if (dark) {
      for (int X = 0; X < X0; X++) row[X] = 0;
      for (int X = X1; X < (int)w; X++) row[X] = 0;
      continue;
    }
    if ((int)(l[9] & 15) != litFor) {
      litFor = (int)(l[9] & 15);
      for (int k = 0; k < 128; k++) {
        uint32_t p = luma[cg[k & 15 ? k : 0] & 0x7FFF];
        lit[k] = (uint16_t)(((p >> 8) & 0xF800) | ((p >> 5) & 0x07E0) | ((p >> 3) & 0x001F));
      }
    }
    int v = (int)((line + o[4]) & 255);
    for (int part = 0; part < 2; part++) {
      int X = part ? X1 : 0, end = part ? (int)w : X0;
      while (X < end) {
        int u = (X - X0 + 2 * (int)o[3]) & 511, col = u & 7, n = 8 - col;
        if (n > end - X) n = end - X;
        unsigned e = vr[(0x4800 + (v >> 3) * 32 + (u >> 4)) & 0x7FFF];
        unsigned ch = e & 0x3FF, pal = e >> 10 & 7, hf = e >> 14 & 1, vf = e >> 15 & 1;
        int r = vf ? 7 - (v & 7) : (v & 7);
        unsigned base = (chars + (((ch + (((u >> 3) & 1) ^ hf)) & 0x3FF) * 16)) & 0x7FFF;
        unsigned p0 = vr[(base + r) & 0x7FFF], p1 = vr[(base + 8 + r) & 0x7FFF];
        for (int k = 0; k < n; k++, X++) {
          int cc = col + k, bit = hf ? cc : 7 - cc;
          unsigned idx = (p0 >> bit & 1) | (p0 >> (8 + bit) & 1) << 1 | (p1 >> bit & 1) << 2 | (p1 >> (8 + bit) & 1) << 3;
          row[X] = lit[idx ? pal * 16 + idx : 0];
        }
      }
    }
  }
}

static int frameInfo[4];
static void wideVideo(unsigned w, unsigned h) {
  if (!curWide) { lastCam1 = -1; return; }
  if (!frameOn) { frameInfo[0] = frameInfo[1] = frameInfo[2] = 0; frameInfo[3] = drawField; return; }   /* tests: the core's picture, unmasked */
  const uint8_t *r = (const uint8_t *)SuperFamicom::dualWram();
  unsigned io[6]; SuperFamicom::dualIo(io);
  int hx = curHx, ws = curWide, gw = (int)w / hx;
  bool field = drawField;
  int mapW = field ? (int)w16(r, 0xC0) : 0, mapId = field ? (int)w16(r, 0xDC) & 0x1FF : 0;
  bool loops = field && (artLoop(mapId, mapW) || loopsAt(mapId, mapW));
  /* mode 7 (Flammie's flight, some scenes) is drawn wide by the core itself: leave it */
  if ((io[5] & 7) == 7) { frameInfo[0] = 0; return; }
  /* a room drawn as the core draws it (ROOM_OWN): nothing masked; flag 8 for the tests */
  if (roomNow == ROOM_OWN) { frameInfo[0] = frameInfo[1] = frameInfo[2] = 0; frameInfo[3] = 8; return; }
  bool leaves = !field && leavesOn && hx == 2 && leavesScreen();
  if (leaves) leavesDraw(fb, w, h, ws);
  /* frameInfo: columns blacked, columns past the map (or the screen) left and right, the field */
  int ml = 0, mr = 0, black = 0;
  int x0 = field ? drawCam + drawS - ws : 0;            /* the world x of the picture's first column */
  bool edge = edgeOn;
  for (int x = 0; x < gw; x++) {
    if (x >= ws && x < ws + 256) continue;
    bool past, masked;
    if (!field) { past = true; masked = !leaves; }
    else if (loops) continue;
    else { int wx = x0 + x; past = wx < 0 || wx >= mapW; masked = past && !edge; }
    if (!past) continue;
    if (x < ws) ml++; else mr++;
    if (!masked) continue;
    black++;
    for (unsigned y = 0; y < h; y++) for (int k = 0; k < hx; k++) fb[y * w + x * hx + k] = 0;
  }
  frameInfo[0] = black; frameInfo[1] = ml; frameInfo[2] = mr;
  frameInfo[3] = field | (leaves ? 2 : 0) | (field && edge && ml + mr ? 4 : 0) | (logLinesNow ? 16 : 0);
}

/* ------------------------------------------------------------------ sprites in the bands (the cull, for drawing only) */
/* The game builds its sprites in two routines that drop every piece outside its own screen: $00:E5F5 (an actor's frame,
 * piece by piece: x kept in -16..255) and $00:E80F (single sprites: -32..255, with the map's wrap). Nothing else reads
 * those tests: they only decide what goes into the OAM buffer ($7E:0800), so widening them changes the drawing and
 * nothing the game does. (The actors' own on-screen test, $00:FC54, which wakes and parks them, is left alone.)
 * The operands are set between frames for the picture's width and shift: pieces at screen x
 * -16 - ws + s ... 256 + ws + s (s as the picture is moved), which the PPU's ninth x bit still tells apart (bsnes-dual.patch:
 * x above 352 + s is negative). Off: the original bytes, as the ROM has them. */
/* Each site: the instruction's file offset, its opcode and operand as the ROM has them, and how the operand moves:
 * + a x the picture's band width + b x its shift. */
struct CullSite { unsigned op; uint8_t opcode; uint16_t orig; int a, b; };
static const CullSite CULL[] = {
  { 0xE67F, 0xC9, 0x0100, +1, +1 }, { 0xE686, 0xC9, 0xFFF0, -1, +1 },          /* $00:E5F5's pieces: CMP high, CMP low */
  { 0xE837, 0xC9, 0x0100, +1, +1 }, { 0xE83D, 0xC9, 0xFFE0, -1, +1 },          /* $00:E80F's, and its wrapped case */
  { 0xE844, 0xC9, 0x0100, +1, +1 },
  /* $C2:2095, a boss's parts (the multi-part drawer): x + $20 must be 0..$11F. ADC by the band less the shift, SBC by
   * both bands: x kept in -32 - ws + s ... 256 + ws + s, as the others */
  { 0x0220A8, 0x69, 0x0020, +1, -1 }, { 0x0220AE, 0xE9, 0x0120, +2, 0 },
};
/* 0.42: the same drawer takes a part's ninth x bit from the sign of x ($C2:2116 and $C2:2179: LDA $9A, x's high byte, 8-bit;
 * ASL; BCC), right for the game's own -32..255 but not for the band's 256..256 + ws: a part there had the bit clear and was
 * drawn 256 px left, in the middle of the screen. The Mech Rider drove in from the right as a broken copy mid-screen, as a
 * tester saw first, and the boss audit (docs/widescreen.md) found the
 * same in 12 rooms: the dragons' necks, Wall Face's and Metal Mantis' beams, the Dread Slime room's crystals. LSR takes bit
 * 8 itself, the same as the sign over the game's own range; both ways on from the branch load A again. Set with the culls,
 * the ROM's own byte when they're off. */
struct ByteSite { unsigned at; uint8_t orig, wide; };
static const ByteSite CULL_BYTES[] = { { 0x022118, 0x0A, 0x4A }, { 0x02217B, 0x0A, 0x4A } };
static bool cullOk;                     /* the ROM is the one these are for */
static int cullSet = 0x7FFF;            /* the shift the operands are set for, 0x7FFF = the original bytes */
static int cullW;                       /* and the band width (0.39: it can change with the screen's shape) */
static void cullCheck() {
  cullOk = false; cullSet = 0x7FFF; cullW = 0;
  unsigned n; uint8_t *r = SuperFamicom::dualRom(&n);
  if (!r || n < 0x30000) return;
  for (auto &c : CULL) if (r[c.op] != c.opcode || r[c.op + 1] != (c.orig & 0xFF) || r[c.op + 2] != (c.orig >> 8)) { som_log("sprite cull: not this ROM"); return; }
  for (auto &b : CULL_BYTES) if (r[b.at] != b.orig) { som_log("sprite cull: not this ROM"); return; }
  cullOk = true;
}
static void cullSync() {
  unsigned n; uint8_t *r = SuperFamicom::dualRom(&n);
  if (!cullOk || !r) return;
  int want = wantWide && curWide && roomNow != ROOM_43 ? (drawField ? drawS : 0) : 0x7FFF;   /* a room kept 4:3: the ROM's own */
  if (want == cullSet && (want == 0x7FFF || curWide == cullW)) return;
  for (auto &c : CULL) {
    unsigned v = want == 0x7FFF ? c.orig : (unsigned)(c.orig + c.a * curWide + c.b * want) & 0xFFFF;
    r[c.op + 1] = (uint8_t)v; r[c.op + 2] = (uint8_t)(v >> 8);
  }
  for (auto &b : CULL_BYTES) r[b.at] = want == 0x7FFF ? b.orig : b.wide;
  cullSet = want; cullW = curWide;
}

static void wideLoad() { loopGlide = 0; heroK = -1; memset(loopsSeen, 0, sizeof loopsSeen); loopRun = 0; loopRunMap = -1; drawCam = -1; drawField = false; roomNow = ROOM_FIELD; logLinesNow = 0; drawS = drawS2 = 0; bandCam[0][0] = bandCam[1][0] = NOCAM; viewMap = -1; memset(viewD, 0, sizeof viewD); heldFor[0] = heldFor[1] = -1; skyMap = -1; skySnap(true); cullCheck(); cullSync(); }
static void wideUnload() { cullOk = false; }
static void wideAfterFrame() { cullSync(); skySnap(false); }
static void wideAfterLoad() { flamWay = 0; loopGlide = 0; heroK = -1; drawCam = -1; drawField = false; roomNow = ROOM_FIELD; logLinesNow = 0; bandCam[0][0] = bandCam[1][0] = NOCAM; viewMap = -1; heldFor[0] = heldFor[1] = -1; skySnap(true); cullSync(); }
extern "C" int som_cull_set(void) { return cullOk ? cullSet : -0x8000; }
static bool wideOption(const char *key, bool on) {
  if (!strcmp(key, "dual_frame")) { frameOn = on; return true; }                       /* tests only: the core's picture */
  if (!strcmp(key, "dual_edge")) { edgeOn = on; return true; }                         /* tests only: a narrow room's sides black */
  if (!strcmp(key, "dual_leaves")) { leavesOn = on; return true; }                     /* tests only: the game select screen's sides black */
  return false;
}

extern "C" void som_wide_info(int *out8) { memcpy(out8, wideInfo, sizeof wideInfo); }
extern "C" void som_frame_info(int *out4) { memcpy(out4, frameInfo, sizeof frameInfo); }
/* tests (0.27): the last frame's drawn cameras less memory's (layer 1 x, y, layer 2 x, y), and the map they were kept for
 * (-1: not the field); then a line's BG1/BG2 scrolls as drawn (hofs, vofs, hofs, vofs) */
extern "C" void som_wide_view(int *out9) {
  out9[0] = viewD[0][0]; out9[1] = viewD[0][1]; out9[2] = viewD[1][0]; out9[3] = viewD[1][1]; out9[4] = viewMap;
  out9[5] = ringBadNow[0]; out9[6] = ringBadNow[1]; out9[7] = heldNow[0]; out9[8] = heldNow[1];   /* the ring against memory, the copy used */
}
extern "C" void som_line_bg(int y, unsigned *out4) { unsigned o[8]; SuperFamicom::dualLineBg((unsigned)(y < 0 ? 0 : y), o); out4[0] = o[3]; out4[1] = o[4]; out4[2] = o[5]; out4[3] = o[6]; }
