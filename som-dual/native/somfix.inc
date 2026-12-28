/* somfix.inc - Secret of Mana Dual's fixes for what players find most frustrating (Secret of Mana - what a companion can
 * fix.md), included by somcore.cpp. Each is an option; the ROM is changed in memory only, between frames.
 *
 * ALLIES KEEP UP (dual_allies, on by default): the game stops the leader whenever an ally would leave the middle of its
 * screen ($00:D9AE horizontally, $00:DA34 vertically: STZ $1E / STZ $1F when an ally's screen x leaves 56..199 or y
 * 72..175), so an ally caught on a tree pins everyone. Here the two STZs become NOPs (the Secret of Mana Randomizer's
 * FreeWalking does the same), and an ally the AI walks off the picture for a second is brought to the leader: its X, Y
 * and Z ($7EE002/4/B + $200 a character) copied from the leader's, as FreeWalking does. Unlike FreeWalking it waits for
 * the game to hand control back (no events, scenes, menus or transitions), leaves out allies who are down, away from
 * the party or played by a person, and Flammie and cannon travel. Before a ring menu or a character switch can open on
 * an ally outside the game's own box (Y, X or Select pressed), the ally is brought over first and the press held two
 * frames: a ring opened near the screen's edge can spin for good (FreeWalking's notes), which the box never allowed.
 * With a second or third player in the game the tether stays as it was: the camera follows player 1 only. Since 0.44
 * the tether is the game's own again in its scenes (alliesFrame). Since 0.68 a scene that gathers the party can't wait for good
 * for an ally who was left off the picture as it began (gatherFrame).
 */

static int alliesOn = 1;
static bool tetherOk;                   /* the ROM has the bytes this is for */
static int tetherSet = -1;              /* 1 = NOPs in, 0 = the original STZs */
static int allyOff[3];                  /* frames each character has been off the picture */
static int allyMap = -1, allyHold;      /* the map the counts are for; frames a menu press is held back */
static unsigned allyHeld;               /* the pad bits held back */
static int allyWarps;                   /* warps so far (tests, the Link page) */
static const unsigned TETHER_AT[2] = { 0xD9E5, 0xDA6B };
static const uint8_t TETHER_ORIG[2][2] = { { 0x64, 0x1E }, { 0x64, 0x1F } };

static void alliesCheck() {
  tetherOk = false; tetherSet = -1;
  unsigned n; uint8_t *r = SuperFamicom::dualRom(&n);
  if (!r || n < 0x10000) return;
  for (int i = 0; i < 2; i++) if (r[TETHER_AT[i]] != TETHER_ORIG[i][0] || r[TETHER_AT[i] + 1] != TETHER_ORIG[i][1]) { som_log("allies: not this ROM"); return; }
  tetherOk = true;
}
static void tetherPut(int want) {
  unsigned n; uint8_t *r = SuperFamicom::dualRom(&n);
  if (!tetherOk || !r || want == tetherSet) return;
  for (int i = 0; i < 2; i++) {
    r[TETHER_AT[i]] = want ? 0xEA : TETHER_ORIG[i][0];
    r[TETHER_AT[i] + 1] = want ? 0xEA : TETHER_ORIG[i][1];
  }
  tetherSet = want;
}
static inline int s16(const uint8_t *r, unsigned a) { return (int16_t)(r[a] | r[a + 1] << 8); }

/* Everyone the game's tether counts ($C0:D9AE / $DA34: a record whose first byte is set and not bit 7) inside its box. */
static bool partyInBox(const uint8_t *r) {
  for (int k = 0; k < 3; k++) {
    unsigned b = 0xE000 + k * 0x200;
    if (!r[b] || (r[b] & 0x80)) continue;
    int sx = s16(r, b + 0x20), sy = s16(r, b + 0x22);
    if (sx < 0x38 || sx >= 0xC8 || sy < 0x48 || sy >= 0xB0) return false;
  }
  return true;
}

/* 0.68: "everyone to player 1" (the event command 03: every whip post, many switches, before a boss) sets $D0 and $4E to $80 and
 * waits until each of the others stands on the leader's very spot ($C0:F02E-$F086: a record whose first byte is set and not bit 7,
 * and unless $F1 has bit 7 nobody plays it). They walk through walls to get there, but the game takes back an ally's step that
 * would end outside its box ($C0:D9E8), by unsigned compares: an ally above or left of the picture can take no step in, and one
 * inside can't come out to a leader who isn't. The game never lets either be. ALLIES KEEP UP does, for an ally left behind just as a
 * scene begins, and CENTERED CAMERA did for the leader until 0.68: the scene then never ended. So once nobody has moved for two
 * seconds they are set there, as the walk would have; the game copies the layer itself. Whatever the options are: a state from
 * before 0.68 can hold a party that stands so. */
static int gatherStill, gatherSet, gatherMost;   /* frames nobody has moved in this gathering; tests: times it was ended here, the longest that ended by itself */
static unsigned gatherAt[3];
static void gatherFrame(uint8_t *r) {
  unsigned lead = r[0xD4] | r[0xD5] << 8;
  if (r[0xD0] != 0x80 || r[0x4E] != 0x80 || (lead != 0 && lead != 0x200 && lead != 0x400) || !(r[0xDC] | r[0xDD])) {
    if (gatherStill > gatherMost) gatherMost = gatherStill;
    gatherStill = 0;
    return;
  }
  const uint8_t *l = r + 0xE000 + lead;
  bool moved = false, away[3];
  for (unsigned k = 0; k < 3; k++) {
    const uint8_t *b = r + 0xE000 + k * 0x200;
    unsigned at = b[2] | b[3] << 8 | (unsigned)b[4] << 16 | (unsigned)b[5] << 24;
    if (at != gatherAt[k]) moved = true;
    gatherAt[k] = at;
    away[k] = b != l && b[0] && !(b[0] & 0x80) && ((r[0xF1] & 0x80) || !b[0x2C]) && memcmp(b + 2, l + 2, 4);
  }
  if (moved || !(away[0] || away[1] || away[2])) { if (gatherStill > gatherMost) gatherMost = gatherStill; gatherStill = 0; return; }
  if (++gatherStill < 120) return;
  gatherStill = 0; gatherSet++;
  for (unsigned k = 0; k < 3; k++) if (away[k]) memcpy(r + 0xE000 + k * 0x200 + 2, l + 2, 4);
}

/* Called before each frame with player 1's buttons; returns the buttons the game gets this frame.
 * 0.44: the tether is the game's own while the game holds control ($D9 bit 7: scenes, talks, the ring). Its scenes lean
 * on it: at the Mana Tree (map 0x0EC) the camera's pan up is stopped by it, and without it the camera went on into the
 * empty sky for a minute of the scene, most of the picture one plain colour (Snes9x
 * and this core with ALLIES KEEP UP off keep the party in view). It comes back only once everyone it
 * counts is inside its box, as the game itself always has them, so an ally left behind can't hold a scene's walk; until
 * then the NOPs stay. */
static unsigned alliesFrame(unsigned pad1) {
  uint8_t *r = (uint8_t *)SuperFamicom::dualWram();
  if (!r || !tetherOk) return pad1;
  gatherFrame(r);
  bool humanAlly = r[0x00DA] != 0 && (r[0x00DA] & 7) != 0;             /* player 2 has a character */
  unsigned ctl = r[0x00D9];
  int want = !alliesOn || humanAlly ? 0 : !(ctl & 0x80) ? 1 : tetherSet == 1 && !partyInBox(r) ? 1 : 0;
  tetherPut(want);
  if (!alliesOn || humanAlly) { memset(allyOff, 0, sizeof allyOff); allyHold = 0; return pad1; }
  int map = (int)(r[0xDC] | r[0xDD] << 8);
  int leader = ctl & 1 ? 0 : ctl & 2 ? 1 : ctl & 4 ? 2 : -1;
  bool control = !(ctl & 0x80) && leader >= 0 && map != 0 && r[0x0105] != 0x4B;
  if (map != allyMap || !control) { memset(allyOff, 0, sizeof allyOff); allyMap = map; }
  if (!control) { allyHold = 0; return pad1; }
  unsigned lb = 0xE000 + leader * 0x200;
  if (r[lb + 0x0E] & 0x80) return pad1;                                  /* cannon travel */
  const unsigned MENU = (1u << RETRO_DEVICE_ID_JOYPAD_Y) | (1u << RETRO_DEVICE_ID_JOYPAD_X) | (1u << RETRO_DEVICE_ID_JOYPAD_SELECT);
  static unsigned lastPad;
  unsigned pressed = pad1 & ~lastPad & MENU;
  lastPad = pad1;
  bool menuNow = pressed != 0;
  bool warped = false;
  for (int k = 0; k < 3; k++) {
    if (k == leader) { allyOff[k] = 0; continue; }
    unsigned b = 0xE000 + k * 0x200;
    unsigned st = r[b];
    if (!(st & 1) || (st & 0x80) || r[b + 0x2C] || !(r[b + 0x182] | r[b + 0x183])) { allyOff[k] = 0; continue; }
    int sx = s16(r, b + 0x20), sy = s16(r, b + 0x22);                   /* where the game puts it on its 256 x 224 screen */
    int ws = curWide;
    bool off = sx < -ws - 8 || sx >= 256 + ws + 8 || sy < -8 || sy >= 232;
    bool outBox = sx < 0x38 || sx >= 0xC8 || sy < 0x48 || sy >= 0xB0;
    allyOff[k] = off ? allyOff[k] + 1 : 0;
    if (allyOff[k] >= 60 || (menuNow && outBox)) {
      r[b + 0x02] = r[lb + 0x02]; r[b + 0x03] = r[lb + 0x03];
      r[b + 0x04] = r[lb + 0x04]; r[b + 0x05] = r[lb + 0x05];
      r[b + 0x0B] = r[lb + 0x0B];
      allyOff[k] = 0; allyWarps++; warped = true;
    }
  }
  if (warped && menuNow) { allyHold = 2; allyHeld = pressed; }
  if (allyHold > 0) { allyHold--; return pad1 & ~allyHeld; }
  return pad1;
}

/* SHOW MISSES (dual_misses, on by default; Dual 0.21). A blow can land and do nothing, because the game's roll for it
 * failed; misses that say nothing are second on the research's list of what players complain about.
 * The game shows nothing when a hit does nothing. Read after each frame, from the monsters' records ($7EE000 + $200 k,
 * k = 3-14, as the Link page counts them; ..\som-link\RAM-MAP.md, "A hit that does nothing"):
 *  - +$059 is a hit waiting: set when a weapon reaches the monster, cleared when the game takes it ($C0:4F7B, every 5
 *    frames or so: the evade roll at $C0:505B, then the damage). Cleared with the HP the same (and not 0), the hit did
 *    nothing: the roll failed, the damage came to nothing, or the monster couldn't be hurt just then.
 *  - +$011 going to $8C-$8F is the monster's dodge, which a failed roll starts ($C0:4E6F) when the monster is free to. A
 *    hit that lands on the frame the game takes it is never seen waiting, and this catches most of those.
 *  - Damage held (0.46). A roll that hits writes its damage to +$1F1/+$1F2 ($C0:51E4), and $C0:40C1 takes it off the
 *    HP and clears it ($C0:40D3). Mostly on the same frame; but while the monster is still reacting to an earlier hit
 *    the damage waits there and lands 5-60 frames later (through $C1:8401), a newer hit's replacing it. 0.21-0.45 read
 *    "taken, HP the same" as a miss there too, so MISS showed and the damage came after (Dec 14, counted on the
 *    driver: 30 of 32 MISSes at the Upper Land were such hits, none at Lofty
 *    Mountain, whose monsters take it at once). So a take that leaves damage waiting isn't a miss. A miss writes none.
 * Checked on the driver against the game's own roll (its code read at $C0:4FD0 for a hit, $C0:4FE0 for a miss):
 * ..\tests\misscheck.py (since 0.46 at the Upper Land too). Each one is kept as an event (the monster, its kind, when) for
 * the host, which draws "MISS" over the monster, and for the Link page's fight card (Native.misses). Nothing in the game
 * is changed. */
static int missOn = 1;
struct MissEv { int seq, k, sp; unsigned at; };
static MissEv missEv[16];
static int missSeq;                                    /* events so far; missEv[missSeq % 16] is the next */
static unsigned missFrameNo, missLast[15];
static uint8_t mWait[15], mAct[15], mSp[15];
static uint16_t mHp[15];
static bool mKnown[15];
static int missMap = -1;
static void missReset() { memset(mKnown, 0, sizeof mKnown); missMap = -1; }
static inline bool dodging(unsigned a) { return a >= 0x8C && a <= 0x8F; }
static void missFrame() {
  uint8_t *r = (uint8_t *)SuperFamicom::dualWram();
  missFrameNo++;
  if (!r || !missOn) { missReset(); return; }
  int map = (int)(r[0xDC] | r[0xDD] << 8);
  if (map != missMap) { missReset(); missMap = map; }     /* a new place: its slots are new monsters */
  for (int k = 3; k < 15; k++) {
    unsigned b = 0xE000 + k * 0x200;
    unsigned sp = r[b + 0x180], hp = r[b + 0x182] | r[b + 0x183] << 8, mx = r[b + 0x184] | r[b + 0x185] << 8;
    unsigned wait = r[b + 0x59], act = r[b + 0x11];
    bool ok = map != 0 && sp < 0x80 && mx && mx < 30000 && hp <= mx;   /* a monster or a boss; not a person or a chest */
    if (ok && mKnown[k] && mSp[k] == sp) {
      bool held = r[b + 0x1F1] || r[b + 0x1F2];                        /* damage waiting to land (0.46) */
      bool nothing = mWait[k] && !wait && hp == mHp[k] && hp > 0 && !held;
      bool dodge = dodging(act) && !dodging(mAct[k]);
      if ((nothing || dodge) && missFrameNo - missLast[k] > 20) {        /* one dodge follows one roll: count it once */
        MissEv &e = missEv[missSeq % 16];
        e.seq = ++missSeq; e.k = k; e.sp = (int)sp; e.at = missFrameNo;
        missLast[k] = missFrameNo;
      }
    }
    mKnown[k] = ok; mSp[k] = (uint8_t)sp; mHp[k] = (uint16_t)hp; mWait[k] = (uint8_t)wait; mAct[k] = (uint8_t)act;
  }
}
/* The misses of the last 'within' frames, newest first: seq, k, kind, frames ago, 4 ints each. Returns how many. */
extern "C" int som_misses(int *out, int max, int within) {
  int n = 0;
  for (int i = 0; i < 16 && n < max; i++) {
    int s = missSeq - i;
    if (s <= 0) break;
    const MissEv &e = missEv[(s - 1) % 16];
    unsigned ago = missFrameNo - e.at;
    if ((int)ago > within) break;
    out[n * 4] = e.seq; out[n * 4 + 1] = e.k; out[n * 4 + 2] = e.sp; out[n * 4 + 3] = (int)ago;
    n++;
  }
  return n;
}

/* ENEMY HP (Dual 0.43; A of the mock-ups, ..\Renders\hpbars-mock 2026-12-10): ONCE HURT (as it comes), ALWAYS, LINK PANEL
 * or OFF. A bar over each monster, and for a boss one at the picture's top right with its name and the HP as a number, as
 * Portrait of Ruin Dual has it; where the bars show, the Link screen has no HP card.
 * After each frame: every monster's record (k 3-14, as SHOW MISSES reads them) with its HP, and where its
 * sprite's top is on the picture just drawn, for GameView to draw a bar over it; a boss (species 87-127, drawn by the
 * boss-part drawer, with no pieces of its own) only by its HP, for the bar at the top right. Nothing in the game changes.
 *  - Where: +$20/+$22 are its feet on the game's 256 x 224 screen; its pieces at +$90 (4 bytes each, +$83 & 15 of them,
 *    16 x 16) lie at the feet plus (dx, dy), and are drawn at OAM y = +$22 + dy - +$45 - off: +$45 is its height (a
 *    Silktail's hop, up to 23; a hit throwing a Bomb Bee up, up to 18), off the kind's own (the driver, Dec 10: the
 *    Silktail 5, the Bomb Bee 9, the Eggatrice 10, the same through every hop and hit). So each monster's off is learned
 *    from the OAM: every piece found at its x with the same off, the same off 8 frames running, 9 until then; the bar
 *    rides the height. In WIDESCREEN the patch draws sprites x - dual_shift[2] (the
 *    picture moved at a map's edge, somwide.inc drawS), so x is given less that shift; SHOW MISSES' MISS was placed
 *    without it (0.21-0.42) and sat up to the band's width beside its monster near a map's edge.
 *  - When: the picture a frame leaves was drawn from the OAM the game built the frame before, from its records as they
 *    stood then (the driver: a record's new pose shows in the OAM a frame later). So the bars are placed from the
 *    records kept from the frame before (hpPrev), in step with the picture.
 *  - The top held: a pose's top moves with its animation, so the bar is set by the tallest pose seen and only comes down
 *    after HP_HOLD frames without one that tall, a pixel a frame (a bee knocked to the ground).
 *  - A monster drawn with no pieces (burrowed, hidden, a blink) keeps its bar HP_BLINK frames, then has none.
 *  - out: the frame's state first (bit 0 in the player's hands: a field, a leader, no dialogue, no load; bit 1 the ring
 *    open), then 8 ints a record: k, kind, HP, max HP, x (the feet, on the game's 256), y (the bar's foot: the sprite's
 *    top), flags (bit 0 a boss, bit 1 placed), off (as learned). */
#define HP_HOLD 90
#define HP_BLINK 12
#define HP_BODY 9
#define HP_LEARN 8
#define HP_NONE (-1000)
struct HpRec { int k, sp, hp, mx, x, y, fl, off; };
struct HpPrev { bool have; int sx, sy, z, n; int8_t dx[15], dy[15]; };
static HpRec hpNow[12];
static HpPrev hpPrev[15];
static int hpN, hpState;
static int hpTop[15], hpAge[15], hpGone[15], hpOff[15], hpOffAt[15], hpOffRun[15], hpMap = -1;
static uint8_t hpSp[15];
static bool hpHave[15], hpKnown[15];
static unsigned hpOx[128], hpOy[128];
static void hpForget(int k) { hpHave[k] = false; hpAge[k] = 0; hpGone[k] = 0; hpOff[k] = HP_BODY; hpOffAt[k] = HP_NONE; hpOffRun[k] = 0; hpPrev[k].have = false; }
static void hpReset() { for (int k = 0; k < 15; k++) { hpForget(k); hpKnown[k] = false; } hpMap = -1; hpN = 0; }
static inline int s16at(const uint8_t *r, unsigned a) { return (int16_t)(r[a] | r[a + 1] << 8); }
/* The off the picture just drawn shows for these pieces: each found in the OAM at its x, the one nearest want; HP_NONE
 * unless every piece is found and all agree. */
static int hpMeasure(const HpPrev &p, int want) {
  int got = HP_NONE;
  for (int i = 0; i < p.n; i++) {
    unsigned x = (unsigned)(p.sx + p.dx[i]) & 511;
    int best = HP_NONE, err = 1000;
    for (int j = 0; j < 128; j++) {
      if ((hpOx[j] & 511) != x) continue;
      int d = (int8_t)((p.sy + p.dy[i] - p.z - (int)hpOy[j]) & 255);
      if (d < -8 || d > 24) continue;                 /* seen: -1 (Spider Legs) to 11 (Lullabud) */
      int e = d > want ? d - want : want - d;
      if (e < err) { err = e; best = d; }
    }
    if (best == HP_NONE || (got != HP_NONE && got != best)) return HP_NONE;
    got = best;
  }
  return got;
}
static void hpFrame() {
  const uint8_t *r = (const uint8_t *)SuperFamicom::dualWram();
  hpN = 0; hpState = 0;
  if (!r) return;
  int map = (int)(r[0xDC] | r[0xDD] << 8);
  if (map != hpMap) { hpReset(); hpMap = map; }
  unsigned ctl = r[0xD9];
  bool leader = (ctl & 7) != 0, dialogue = r[0xD0] >= 0x80, loading = r[0xE6] != 0x0F || r[0xE4] != 1;
  if (map != 0 && map != 8 && leader && !dialogue && !loading) hpState |= 1;
  if (r[0x7D] == 1) hpState |= 2;
  int shift = wantWide && curWide && drawField ? drawS : 0;
  for (int j = 0; j < 128; j++) { unsigned o[5]; SuperFamicom::dualObj((unsigned)j, o); hpOx[j] = o[0]; hpOy[j] = o[1]; }
  for (int k = 3; k < 15; k++) {
    unsigned b = 0xE000 + k * 0x200;
    unsigned sp = r[b + 0x180], hp = r[b + 0x182] | r[b + 0x183] << 8, mx = r[b + 0x184] | r[b + 0x185] << 8;
    bool ok = map != 0 && r[b] && sp < 0x80 && sp != 84 && sp != 85 && sp != 86 && mx && mx < 30000 && hp <= mx;
    if (!ok) { hpKnown[k] = false; hpPrev[k].have = false; continue; }
    if (!hpKnown[k] || hpSp[k] != sp) hpForget(k);
    hpKnown[k] = true; hpSp[k] = (uint8_t)sp;
    bool boss = sp >= 87;
    HpPrev cur;
    cur.have = true; cur.sx = s16at(r, b + 0x20); cur.sy = s16at(r, b + 0x22); cur.z = (int8_t)r[b + 0x45]; cur.n = r[b + 0x83] & 15;
    for (int i = 0; i < cur.n; i++) { cur.dx[i] = (int8_t)r[b + 0x90 + 4 * i]; cur.dy[i] = (int8_t)r[b + 0x91 + 4 * i]; }
    const HpPrev &p = hpPrev[k];                    // what the picture just drawn shows
    int fl = boss ? 1 : 0;
    if (!boss && p.have) {
      if (p.n) {
        int d = hpMeasure(p, hpOff[k]);
        if (d != HP_NONE) {
          if (d == hpOffAt[k]) { if (++hpOffRun[k] >= HP_LEARN && hpOff[k] != d) { hpOff[k] = d; hpHave[k] = false; } }
          else { hpOffAt[k] = d; hpOffRun[k] = 1; }
        }
        int top = 0x7FFF;
        for (int i = 0; i < p.n; i++) if (p.dy[i] < top) top = p.dy[i];
        top += 1 - hpOff[k];
        if (!hpHave[k] || top <= hpTop[k]) { if (!hpHave[k] || top < hpTop[k]) hpTop[k] = top; hpAge[k] = 0; hpHave[k] = true; }
        else if (++hpAge[k] > HP_HOLD) hpTop[k]++;
        hpGone[k] = 0;
      } else hpGone[k]++;
      if (hpHave[k] && hpGone[k] <= HP_BLINK && hp > 0) fl |= 2;
    }
    const HpPrev &at = p.have ? p : cur;
    if (hpN < 12) hpNow[hpN++] = { k, (int)sp, (int)hp, (int)mx, at.sx - shift, at.sy - at.z + (hpHave[k] ? hpTop[k] : 0), fl, hpOff[k] };
    hpPrev[k] = cur;
  }
}
/* The last frame's: its state, then 8 ints a record (see above). Returns how many records. */
extern "C" int som_hp_bars(int *out, int max) {
  out[0] = hpState;
  int n = hpN < max ? hpN : max;
  for (int i = 0; i < n; i++) {
    const HpRec &h = hpNow[i]; int *o = out + 1 + i * 8;
    o[0] = h.k; o[1] = h.sp; o[2] = h.hp; o[3] = h.mx; o[4] = h.x; o[5] = h.y; o[6] = h.fl; o[7] = h.off;
  }
  return n;
}
/* CHARGE METER (Dual 0.56; B of the mock-ups, ..\Renders\chargemeter-mock 2026-12-23). After each frame, every
 * hero a person plays (+$2C, 1-3; not away, HP over 0, not in the cannon): +$1ED the gauge a swing or a run fills (0 =
 * 100%, a frame each) with the most it stood at since 0 (a swing's own size differs by hero, 73-86 seen; a state loaded
 * midway starts from what it finds, at least 73), +$1A the count to the next level (0-44), +$1B the level, +$19C the
 * highest the weapon goes to. Placed as hpFrame places a monster, from the record of the frame before, but at one height:
 * a hero's pieces stand 13 above the record's place whichever hero or pose, and 28 above the feet is the top of the
 * standing pose, so the meter doesn't bob with each step. Only reads: nothing in the game changes. */
#define CHG_TOP 28
#define CHG_PEAK 73
struct ChgPrev { bool have; int sx, sy, z, n; };
static ChgPrev chgPrev[3];
static int chgPeak[3], chgGone[3], chgOut[3][8], chgN;
static void chargeReset() { for (int k = 0; k < 3; k++) { chgPrev[k].have = false; chgPeak[k] = chgGone[k] = 0; } chgN = 0; }
static void chargeFrame() {                                      /* after hpFrame, whose state goes with it */
  const uint8_t *r = (const uint8_t *)SuperFamicom::dualWram();
  chgN = 0;
  if (!r) return;
  unsigned io[6]; SuperFamicom::dualIo(io);
  if ((io[5] & 7) == 7) { chargeReset(); return; }               /* Mode 7: Flammie */
  int shift = wantWide && curWide && drawField ? drawS : 0;
  for (int k = 0; k < 3; k++) {
    unsigned b = 0xE000 + k * 0x200;
    int hp = r[b + 0x182] | r[b + 0x183] << 8, gauge = r[b + 0x1ED];
    if (!(hpState & 1) || !(r[b] & 1) || (r[b] & 0x80) || !r[b + 0x2C] || r[b + 0x2C] > 3 || (r[b + 0x0E] & 0x80) || hp <= 0) {
      chgPrev[k].have = false; chgPeak[k] = 0; continue;
    }
    if (!gauge) chgPeak[k] = 0;
    else { if (chgPeak[k] < CHG_PEAK) chgPeak[k] = CHG_PEAK; if (gauge > chgPeak[k]) chgPeak[k] = gauge; }
    ChgPrev cur = { true, s16at(r, b + 0x20), s16at(r, b + 0x22), (int8_t)r[b + 0x45], r[b + 0x83] & 15 };
    const ChgPrev p = chgPrev[k];
    chgPrev[k] = cur;
    if (!p.have) continue;
    chgGone[k] = p.n ? 0 : chgGone[k] + 1;
    if (chgGone[k] > HP_BLINK) continue;                         /* not drawn, and not a blink */
    int o[8] = { k, gauge, chgPeak[k], r[b + 0x1A], r[b + 0x1B], r[b + 0x19C], p.sx - shift, p.sy - p.z - CHG_TOP };
    memcpy(chgOut[chgN++], o, sizeof o);
  }
}
/* The last frame's: 8 ints a hero (k, gauge, its most, count, level, highest level, x, the sprite's top). Returns how many. */
extern "C" int som_charge(int *out, int max) {
  int n = chgN < max ? chgN : max;
  memcpy(out, chgOut, n * sizeof chgOut[0]);
  return n;
}
/* The picture's move at a map's edge in the last frame (sprites drawn x - this): what MISS needs too. */
extern "C" int som_sprite_shift(void) { return wantWide && curWide && drawField ? drawS : 0; }

/* THE AI GRID FROM THE PAGE (Dual 0.21): a tap on a cell of a hero's grid on the Link screen sets it in the game, with no
 * way through the ring's menus. Done as the game's own ACT. screen
 * does when it is left (..\som-link\RAM-MAP.md, "The AI settings"; found on the driver, Dec 3):
 *  - $C7:6CA7 writes $A257+k (the screen's own cursor, kept in the save), $CC73+k (bit 7 kept, the rest the cell's
 *    quarter from the table at $C7:6D8B), $CC7A+k (the cell) and $CC7D+k (the charge, left as it is here);
 *  - then JSL $C1:0020 with A = $80+k, X = the hero's record: the hero's AI script starts again ($C1:25B6; the script
 *    reads the quarter, $CC73+k, at its decisions, $C1:208D, a few times a fight) and their stats are worked out again
 *    ($C0:4530, where for a hero the AI plays the cell adds to or takes from three of them, the table at $C0:473F).
 * The core can't call the game's code, so for one pass of the field's main loop ($C0:B070: JSR $B08C once a frame, whose
 * first instruction is JSL $02:C786) that JSL is pointed at a stub in the padding at the end of bank $C8, which makes the
 * same call and jumps on to $02:C786. The ROM is changed only while the CPU waits in that loop's wait for the frame
 * ($C0:B079-$B07D) at a frame's end, so it is never in the middle of those bytes, and only while the game is in the
 * player's hands (no scene, event, menu, Flammie or cannon), so the call is made where the field's own code makes it.
 * Taken back once the loop's frame count ($56) shows a pass went by, the same way. Each hero's last tap waits its turn. */
static const unsigned AI_HOOK = 0x00B08D;                /* the JSL $02:C786's address bytes at $C0:B08C */
static const uint8_t AI_HOOK_ORIG[3] = { 0x86, 0xC7, 0x02 };
static const unsigned AI_STUB = 0x08FF40;                /* $C8:FF40, in the $FF padding at $C8:FED6-$FFFF */
static const unsigned AI_QUARTER = 0x076D8B;             /* the ACT. screen's cell -> $CC73 table */
enum { AI_STUB_N = 35 };
static bool aiOk;                                        /* this ROM has the bytes all this is for */
static int aiWant[3] = { -1, -1, -1 };                   /* a tapped cell waiting, per hero */
static int aiHooked = -1, aiPass, aiDone;                /* the hero the stub is for; $56 when put in; calls made */
static int aiUndo;                                       /* the hook is to be taken out at the next safe frame end */
static void aiCheck() {
  aiOk = false; aiHooked = -1; aiUndo = 0;
  unsigned n; uint8_t *r = SuperFamicom::dualRom(&n);
  if (!r || n < 0x100000) return;
  if (r[AI_HOOK - 1] != 0x22 || memcmp(r + AI_HOOK, AI_HOOK_ORIG, 3)) { som_log("ai: not this ROM"); return; }
  for (int i = -16; i < AI_STUB_N + 16; i++) if (r[AI_STUB + i] != 0xFF) { som_log("ai: no room"); return; }
  if (r[0x10020] != 0x20 || r[0x10021] != 0xB6 || r[0x10022] != 0x25) { som_log("ai: not this ROM"); return; }
  aiOk = true;
}
/* The CPU waits for the next frame in the field's main loop: not in the hook's bytes, nor in the stub. */
static bool aiQuiet() {
  unsigned pc = som_pc(), bank = pc >> 16 & 0x7F, a = pc & 0xFFFF;
  return (bank == 0x00 || bank == 0x40) && a >= 0xB079 && a <= 0xB07D;
}
static void aiStub(uint8_t *r, int k) {
  unsigned rec = 0xE000 + k * 0x200;
  const uint8_t s[AI_STUB_N] = {
    0x08, 0xC2, 0x30, 0x48, 0xDA, 0x5A, 0x8B, 0x0B,      /* PHP; REP #$30; PHA; PHX; PHY; PHB; PHD */
    0xA9, 0x00, 0x00, 0xE2, 0x20,                        /* LDA #$0000; SEP #$20 (A's high byte 0, as at $C7:6CE3) */
    0xA9, (uint8_t)(0x80 + k),                           /* LDA #$80+k */
    0xA2, (uint8_t)rec, (uint8_t)(rec >> 8),             /* LDX #record */
    0x22, 0x20, 0x00, 0xC1,                              /* JSL $C1:0020 */
    0xC2, 0x30, 0x2B, 0xAB, 0x7A, 0xFA, 0x68, 0x28,      /* REP #$30; PLD; PLB; PLY; PLX; PLA; PLP */
    0x5C, 0x86, 0xC7, 0x02,                              /* JML $02:C786, whose RTL goes back to $C0:B090 */
    0xEA };
  memcpy(r + AI_STUB, s, AI_STUB_N);
}
static void aiTakeOut(uint8_t *r) {
  memcpy(r + AI_HOOK, AI_HOOK_ORIG, 3);
  memset(r + AI_STUB, 0xFF, AI_STUB_N);
  aiHooked = -1; aiUndo = 0;
}
/* After each frame. */
static void aiFrame() {
  if (!aiOk) return;
  uint8_t *w = (uint8_t *)SuperFamicom::dualWram();
  unsigned n; uint8_t *r = SuperFamicom::dualRom(&n);
  if (!w || !r) return;
  unsigned ctl = w[0x00D9];
  int map = (int)(w[0xDC] | w[0xDD] << 8), leader = ctl & 1 ? 0 : ctl & 2 ? 1 : ctl & 4 ? 2 : -1;
  bool hands = !(ctl & 0x80) && leader >= 0 && map != 0 && w[0x0105] != 0x4B && !(w[0xE000 + leader * 0x200 + 0x0E] & 0x80);
  if (aiHooked >= 0) {
    if (!aiQuiet()) return;
    if (w[0x56] != aiPass) { aiDone++; aiTakeOut(r); }  /* a pass went by: the stub ran */
    else if (!hands || aiUndo) {                         /* a scene came first: its hero waits again */
      if (!aiUndo && aiWant[aiHooked] < 0) aiWant[aiHooked] = w[0xCC7A + aiHooked];
      aiTakeOut(r);
    }
    else return;
  }
  if (!hands || !aiQuiet()) return;
  for (int k = 0; k < 3; k++) {
    int cell = aiWant[k];
    if (cell < 0) continue;
    unsigned b = 0xE000 + k * 0x200;
    if (!(w[b] & 1) || (w[b] & 0x80) || !(w[b + 0x182] | w[b + 0x183])) continue;   /* not with the party, or down */
    aiWant[k] = -1;
    w[0xA257 + k] = (uint8_t)cell;
    w[0xCC73 + k] = (uint8_t)((w[0xCC73 + k] & 0x80) | r[AI_QUARTER + cell]);
    w[0xCC7A + k] = (uint8_t)cell;
    aiStub(r, k);
    r[AI_HOOK] = (uint8_t)AI_STUB; r[AI_HOOK + 1] = (uint8_t)(AI_STUB >> 8); r[AI_HOOK + 2] = (uint8_t)(0xC0 + (AI_STUB >> 16));
    aiHooked = k; aiPass = w[0x56];
    return;
  }
}
/* A state loaded: the taps were for the game that was. The hook comes out at the next safe frame end (the loaded CPU may
 * be anywhere). */
static void aiLoad() { for (int k = 0; k < 3; k++) aiWant[k] = -1; if (aiHooked >= 0) aiUndo = 1; }
/* The page's tap (Native.aiSet): hero k (0 boy, 1 girl, 2 sprite) to cell 0-15. 1 = taken (made at a frame end in the
 * player's hands), 0 = not for this ROM or out of range. */
extern "C" int som_ai_set(int k, int cell) {
  if (!aiOk || k < 0 || k > 2 || cell < 0 || cell > 15) return 0;
  aiWant[k] = cell;
  return 1;
}
/* Tests: "hooked done want0 want1 want2" (the hero the stub is in for, or -1; calls made; cells waiting). */
extern "C" void som_ai_state(int *o) { o[0] = aiOk ? aiHooked : -2; o[1] = aiDone; o[2] = aiWant[0]; o[3] = aiWant[1]; o[4] = aiWant[2]; }

/* TAP TO CAST (Dual 0.35): a spell cast by taps on the Link screen.
 * The page's tap on a target (Native.castSpell: the caster, the spirit's flag, the spell's
 * place on its ring, the target's record or -1 for All) is made here as a player makes it: player 1's buttons, a frame
 * at a time, through the game's own ring, each press checked against the ring's state in WRAM before the next
 * (..\som-link\RAM-MAP.md, "Casting by presses"; the steps are ..\tests\cast\castclip.py's cast_gen, which the matrix,
 * tests\cast\castmatrix.py, ran 620 checks on). Nothing in the game is changed: the game takes the MP, checks the spell
 * can be cast now and picks its own targets. On any surprise (the ring not the caster's, no such spirit or spell on it,
 * the target not in the game's list) it gives up and closes the ring with Y. While a cast is made the player's own
 * buttons wait; the pause menu stops it where it is (no frames run), a load or a rewind ends it.
 * The presses pass through ALLIES KEEP UP as the player's do: an ally outside the game's box is brought over before the
 * ring opens and the press is held back two frames, so a press counts only the frames that reached the game. */
enum { CAST_IDLE, CAST_BUSY, CAST_MADE, CAST_FAILED };
enum { CS_OPEN, CS_OWNER, CS_MAGIC, CS_SPIRIT, CS_TURN, CS_SPELLS, CS_PLACE, CS_PICK, CS_LIST, CS_HAND, CS_GO, CS_DONE, CS_QUIT, CS_CHECK, CS_SHUT };
static const unsigned CB_B = 1u << 0, CB_Y = 1u << 1, CB_DOWN = 1u << 5, CB_LEFT = 1u << 6, CB_RIGHT = 1u << 7, CB_X = 1u << 9;
static int castSt = CAST_IDLE, castStep, castTries, castOpens, castFrames, castCount;
static int castK, castFlag, castPlace, castSpirit, castIconN;
static int castMap, castWaited;                          /* the map tapped on; frames waited for an earlier spell (castReady) */
static int castAt;                                       /* the place on the spell ring that holds the spell asked for */
static unsigned castWant, castOpen;                      /* the target's record ($FFFF All); the press that opened the ring */
static uint8_t castIcons[8];
static const char *castWhy = "";
/* The press being made: its buttons for 'hold' frames that reach the game, 'idle' frames of none, then (with 'rest') up to
 * 120 frames until the ring is at rest 3 frames in a row. 'opens' (0.53): the press that opens the ring, which isn't at
 * rest before it has been seen to open ($1812 not 0). $7D is 1 about 7 frames before the game builds the new ring, and
 * until then WRAM can hold the last one as it was left, at rest: a spell ring after a cast by hand, taken for the new
 * ring, and the cast given up ("no such spirit"). */
static struct { bool on, rest, opens, moved; unsigned btn; int hold, idle, held, tries, idled, waited, still; } cp;
static void castPress(unsigned btn, int hold, int idle, bool rest, bool opens = false) {
  cp.on = true; cp.rest = rest; cp.opens = opens; cp.moved = false; cp.btn = btn; cp.hold = hold; cp.idle = idle;
  cp.held = cp.tries = cp.idled = cp.waited = cp.still = 0;
}
static inline unsigned u16w(const uint8_t *w, unsigned a) { return w[a] | w[a + 1] << 8; }
/* The ring open and still: ready for the next press ($7D 1, $1812 0, $1806 0, the radius $181E 0x24). */
static bool castRest(const uint8_t *w) { return w[0x7D] == 1 && w[0x1812] == 0 && w[0x1806] == 0 && w[0x181E] == 0x24; }
/* The press's buttons for this frame, or -1 once it is over. */
static int castPressNext(const uint8_t *w) {
  if (cp.opens && w[0x7D] == 1 && w[0x1812]) cp.moved = true;
  if (cp.held < cp.hold) return (int)cp.btn;
  if (cp.idled < cp.idle) { cp.idled++; return 0; }
  if (!cp.rest) { cp.on = false; return -1; }
  if (cp.waited > 0) {
    cp.still = castRest(w) && (cp.moved || !cp.opens) ? cp.still + 1 : 0;
    if (cp.still >= 3 || cp.waited >= 120) { cp.on = false; return -1; }
  }
  cp.waited++;
  return 0;
}
/* The spell asked for, by its number in the ROM's list (0xA98E1): for each of Gnome, Undine, Salamando, Sylphid, Luna and
 * Dryad the sprite's three then the girl's, then Shade's three and Lumina's (the page's spellIndex; the flags are in
 * another order: Lumina 4, Shade 5, Luna 6, Dryad 7). */
static int castSpellId() {
  static const uint8_t BASE[8] = { 0, 6, 12, 18, 39, 36, 24, 30 };
  return BASE[castFlag] + (castK == 1 && castFlag != 4 && castFlag != 5 ? 3 : 0) + castPlace;
}
/* The game takes no spell from a caster an earlier one is still at work on: as the ring opens it marks every spell and
 * spirit unusable ($18A0's bit 14; $C0:73AC and $D9:FD39) while the record's +$60 is neither 0 nor $40, for about 2 s
 * after a cast on the caster herself. The ring stops the game, so waiting in it doesn't help. Until 0.52 a tap then opened
 * the ring, got no target and said CAN'T CAST; now it waits (6 s at most) with the ring shut and the game in the player's
 * hands, and the presses start once the game would take the spell. At $40 (the caster reeling) the ring takes the spell and
 * the game then drops it, no MP taken: waited out too. */
static bool castReady(const uint8_t *w, int k) { return w[0xE060 + k * 0x200] == 0; }
static bool castGiveUp(const char *why) { castWhy = why; castStep = CS_QUIT; castTries = 0; return true; }
/* The next step: starts its press and returns true, or ends the cast and returns false. */
static bool castNext(const uint8_t *w) {
  switch (castStep) {
  case CS_OPEN: {                                        /* Y opens the leader's ring (player 1's, $D9), X an ally's */
    unsigned ctl = w[0x00D9];
    int lead = ctl & 1 ? 0 : ctl & 2 ? 1 : ctl & 4 ? 2 : -1;
    castOpen = lead == castK ? CB_Y : CB_X;
    castPress(castOpen, 2, 4, true, true);
    castStep = CS_OWNER; castTries = 0; castOpens = 1;
    return true;
  }
  case CS_OWNER:
    if (!w[0x7D]) {                                      /* not open: the press was lost; a scene came, or the press again */
      if ((w[0xD9] & 0x80) || castOpens >= 3) { castWhy = "the ring didn't open"; castSt = CAST_FAILED; return false; }
      castOpens++; castPress(castOpen, 2, 4, true, true); return true;
    }
    if (w[0x1808] == castK) { castStep = CS_MAGIC; castTries = 0; return true; }
    if (castTries++ < 3) { castPress(CB_X, 2, 4, true); return true; }
    return castGiveUp("not the caster's ring");
  case CS_MAGIC:
    if (w[0x1809] == 1) { castStep = CS_SPIRIT; return true; }
    if (castTries++ < 4) { castPress(CB_DOWN, 2, 4, true); return true; }
    return castGiveUp("no magic ring");
  case CS_SPIRIT: {
    int n = w[0x180B];
    if (n < 1 || n > 8) return castGiveUp("no spirits on the ring");
    castIconN = n; castSpirit = -1;
    for (int p = 0; p < n; p++) { castIcons[p] = w[0x1881 + 2 * p]; if (castSpirit < 0 && castIcons[p] == 0x96 + castFlag) castSpirit = p; }
    if (castSpirit < 0) return castGiveUp("no such spirit");
    castStep = CS_TURN; castTries = 0;
    return true;
  }
  case CS_TURN:                                          /* Left adds 1 to $180A */
    if (w[0x180A] == castSpirit) {
      if (w[0x18A1 + 2 * castSpirit] & 0x40) {           /* marked unusable: an earlier spell took hold as the ring opened */
        if (castReady(w, castK) || castWaited > 360) return castGiveUp("the game takes no spell from the caster");
        castStep = CS_SHUT; castTries = 0; return true;
      }
      castPress(CB_B, 2, 4, true); castStep = CS_SPELLS; return true;
    }
    if (castTries++ < castIconN + 1) { castPress(CB_LEFT, 2, 4, true); return true; }
    return castGiveUp("the spirit not reached");
  case CS_SPELLS: {                                      /* the spell ring: its icons aren't the spirits' (Dryad's holds 2) */
    int n = w[0x180B];
    bool same = n == castIconN;
    for (int q = 0; same && q < n; q++) same = w[0x1881 + 2 * q] == castIcons[q];
    if (same || n < 1 || n > 3) return castGiveUp("no spell ring");
    if (castPlace >= n) return castGiveUp("no such spell");
    /* The ring opens at the spell that was last at its top ($182E, counted in the ROM's list's order), not at the first:
     * until 0.52 the spell's place in the list was taken for its place on the ring, and after a Cure Water a tap on Ice
     * Saber cast Cure Water again. */
    int from = w[0x182E];
    if (from >= n) return castGiveUp("the spell ring's start unknown");
    castAt = (castPlace - from + n) % n;
    castStep = CS_PLACE; castTries = 0;
    return true;
  }
  case CS_PLACE:
    if (w[0x180A] == castAt) { castStep = CS_CHECK; castTries = 0; return true; }
    if (castTries++ < 4) { castPress(CB_LEFT, 2, 4, true); return true; }
    return castGiveUp("the spell not reached");
  case CS_CHECK:                                         /* the spell at the top ($19D3, the ROM list's number: it follows a
                                                          * turn a few frames late) is the one asked for, or no cast */
    if (w[0x19D3] == castSpellId()) { castStep = CS_PICK; return true; }
    if (castTries++ < 15) { castPress(0, 0, 2, false); return true; }
    return castGiveUp("another spell at the top");
  case CS_PICK:                                          /* B on the spell; the hand comes up (or not: no MP, no target) */
    castPress(CB_B, 2, 24, false); castStep = CS_LIST;
    return true;
  case CS_LIST: {                                        /* records, a place left empty (0: a monster gone), $FFFF All */
    bool in = false; int n = 0;
    for (unsigned j = 0x12; j <= 0x2E; j += 2) {
      unsigned v = u16w(w, 0x1800 + j);
      if (!v) continue;
      if (v < 0xE000) break;
      n++;
      if (v == castWant) in = true;
      if (v == 0xFFFF) break;
    }
    if (!in) return castGiveUp("the target not in the game's list");
    castStep = CS_HAND; castTries = n + 2;
    return true;
  }
  case CS_HAND:                                          /* the hand moved until its place holds the record */
    if (u16w(w, 0x1800 + w[0x1822]) == castWant) { castStep = CS_GO; return true; }
    if (castTries-- > 0) { castPress(CB_RIGHT, 2, 12, false); return true; }
    return castGiveUp("the target not reached");
  case CS_GO:
    castPress(CB_B, 2, 0, false); castStep = CS_DONE;
    return true;
  case CS_DONE:
    castSt = CAST_MADE; castWhy = "";
    return false;
  case CS_SHUT:                                          /* the ring shut again, and the wait before it opens (castFrame) */
    if (w[0x7D] && castTries < 4) { castTries++; castPress(CB_Y, 2, 4, true); return true; }
    if (w[0x7D]) return castGiveUp("the ring wouldn't shut");
    castStep = CS_OPEN; castFrames = 0;
    return true;
  case CS_QUIT:                                          /* Y back out, a ring at a time, until it is closed */
    if (!w[0x7D] || castTries >= 4) { castSt = CAST_FAILED; return false; }
    castTries++; castPress(CB_Y, 2, 4, true);
    return true;
  }
  castSt = CAST_FAILED;
  return false;
}
/* Why no cast can be started now, or null: a scene or a menu, no one leading, Flammie or the cannon, the ring open, the
 * caster away, down or another player's. */
static const char *castRefusal(const uint8_t *w, int k) {
  unsigned ctl = w[0x00D9], b = 0xE000 + k * 0x200;
  int map = (int)(w[0xDC] | w[0xDD] << 8), leader = ctl & 1 ? 0 : ctl & 2 ? 1 : ctl & 4 ? 2 : -1;
  if ((ctl & 0x80) || leader < 0 || map == 0 || w[0x0105] == 0x4B || (w[0xE000 + leader * 0x200 + 0x0E] & 0x80)) return "not in the player's hands";
  if (w[0x7D]) return "the ring open";
  if (!(w[b] & 1) || (w[b] & 0x80) || !(w[b + 0x182] | w[b + 0x183]) || (k != leader && w[b + 0x2C])) return "the caster away or down";
  return nullptr;
}
/* Before each frame: player 1's buttons for it (the cast's while one is made). */
static unsigned castFrame(unsigned pad) {
  if (castSt != CAST_BUSY) return pad;
  uint8_t *w = (uint8_t *)SuperFamicom::dualWram();
  if (!w) { castSt = CAST_FAILED; return pad; }
  if (castStep == CS_OPEN && castFrames == 0) {
    const char *no = (int)(w[0xDC] | w[0xDD] << 8) != castMap ? "another map" : castRefusal(w, castK);
    if (!no && !castReady(w, castK)) { if (++castWaited <= 360) return pad; if (w[0xE060 + castK * 0x200] != 0x40) no = "an earlier spell still at work"; }
    if (no) { castWhy = no; castSt = CAST_FAILED; return pad; }
  }
  if (++castFrames > 1800 && castStep != CS_QUIT) { castWhy = "too long"; castStep = CS_QUIT; castTries = 0; cp.on = false; }
  for (int guard = 0; guard < 32; guard++) {
    if (cp.on) { int b = castPressNext(w); if (b >= 0) return (unsigned)b; }
    if (castStep == CS_OPEN && castFrames == 0) return pad;       /* CS_SHUT's: the wait again, from the next frame */
    if (!castNext(w)) { cp.on = false; return pad; }
  }
  castSt = CAST_FAILED; cp.on = false;
  return pad;
}
/* After ALLIES KEEP UP: what reached the game. A press held back is held again (6 frames at most). */
static void castSent(unsigned out) {
  if (castSt != CAST_BUSY || !cp.on || cp.held >= cp.hold) return;
  if ((out & cp.btn) || ++cp.tries > 6) cp.held++;
}
/* A state loaded, a rewind's step, a reset: the cast was for the game that was. */
static void castLoad() { if (castSt == CAST_BUSY) { castSt = CAST_FAILED; castWhy = "a state loaded"; } cp.on = false; }
/* The page's tap (Native.castSpell): 1 = taken (made from the next frame), 0 = not now (no game, a cast being made, the
 * ring open, a scene, a menu, Flammie or the cannon, the caster away, down or another player's). */
extern "C" int som_cast_start(int k, int flag, int place, int rec) {
  uint8_t *w = (uint8_t *)SuperFamicom::dualWram();
  if (!w || !tetherOk || castSt == CAST_BUSY) return 0;
  if (k < 0 || k > 2 || flag < 0 || flag > 7 || place < 0 || place > 2 || (rec != -1 && (rec < 0xE000 || rec > 0xFFFF))) return 0;
  if (castRefusal(w, k)) return 0;
  castMap = (int)(w[0xDC] | w[0xDD] << 8); castWaited = 0;
  castK = k; castFlag = flag; castPlace = place; castWant = rec < 0 ? 0xFFFF : (unsigned)rec;
  castSt = CAST_BUSY; castStep = CS_OPEN; castTries = 0; castFrames = 0; castWhy = ""; cp.on = false;
  castCount++;
  return 1;
}
/* The last cast taken: 0 none, 1 being made, 2 made (the target's B pressed), 3 given up (the ring closed). */
extern "C" int som_cast_state(void) { return castSt; }
/* Tests: state, step, frames, casts taken; why it gave up. */
extern "C" const char *som_cast_info(int *o4) { o4[0] = castSt; o4[1] = castStep; o4[2] = castFrames; o4[3] = castCount; return castWhy; }

static void fixLoad() { alliesCheck(); memset(allyOff, 0, sizeof allyOff); allyMap = -1; allyHold = 0; tetherPut(alliesOn ? 1 : 0); missReset(); hpReset(); chargeReset(); aiCheck(); for (int k = 0; k < 3; k++) aiWant[k] = -1; castLoad(); }
static bool fixOption(const char *key, const char *val, bool on) {
  (void)val;
  if (!strcmp(key, "dual_allies")) { alliesOn = on; if (!on) tetherPut(0); return true; }
  if (!strcmp(key, "dual_misses")) { missOn = on; return true; }
  return false;
}
extern "C" int som_ally_warps(void) { return allyWarps; }
extern "C" int som_gather(int most) { return most ? gatherMost : gatherSet; }
extern "C" int som_tether(void) { return tetherOk ? tetherSet : -1; }
