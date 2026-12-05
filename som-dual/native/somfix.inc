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
 * With a second or third player in the game the tether stays as it was: the camera follows player 1 only.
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

/* Called before each frame with player 1's buttons; returns the buttons the game gets this frame. */
static unsigned alliesFrame(unsigned pad1) {
  uint8_t *r = (uint8_t *)SuperFamicom::dualWram();
  if (!r || !tetherOk) return pad1;
  bool humanAlly = r[0x00DA] != 0 && (r[0x00DA] & 7) != 0;             /* player 2 has a character */
  tetherPut(alliesOn && !humanAlly ? 1 : 0);
  if (!alliesOn || humanAlly) { memset(allyOff, 0, sizeof allyOff); allyHold = 0; return pad1; }
  int map = (int)(r[0xDC] | r[0xDD] << 8);
  unsigned ctl = r[0x00D9];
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

/* SHOW MISSES (dual_misses, on by default; Dual 0.21). The user, on Dual 0.20: "Let's also work on a visual for when you
 * miss. Right now you can hit an enemy but do no damage because you "missed" a roll. its one of the major complaints."
 * The game shows nothing when a hit does nothing. Read after each frame, from the monsters' records ($7EE000 + $200 k,
 * k = 3-14, as the Link page counts them; ..\som-link\RAM-MAP.md, "A hit that does nothing"):
 *  - +$059 is a hit waiting: set when a weapon reaches the monster, cleared when the game takes it ($C0:4F7B, every 5
 *    frames or so: the evade roll at $C0:505B, then the damage). Cleared with the HP the same (and not 0), the hit did
 *    nothing: the roll failed, the damage came to nothing, or the monster couldn't be hurt just then.
 *  - +$011 going to $8C-$8F is the monster's dodge, which a failed roll starts ($C0:4E6F) when the monster is free to. A
 *    hit that lands on the frame the game takes it is never seen waiting, and this catches most of those.
 * Checked on the driver against the game's own roll (its code read at $C0:4FD0 for a hit, $C0:4FE0 for a miss):
 * ..\tests\misscheck.py. Each one is kept as an event (the monster, its kind, when) for the host, which draws "MISS" over
 * the monster, and for the Link page's fight card (Native.misses). Nothing in the game is changed. */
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
      bool nothing = mWait[k] && !wait && hp == mHp[k] && hp > 0;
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

/* THE AI GRID FROM THE PAGE (Dual 0.21). The user, on the PARTY card: "In DUAL only, can we have just the grid on click,
 * removing weapon text. Have it so you can tap and change the ai grid right there". Done as the game's own ACT. screen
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

/* TAP TO CAST (Dual 0.35). The user, on Dec 4: "see if we can add tap to cast magic in the link part of DUAL", then
 * "Build it into the Dual". The page's tap on a target (Native.castSpell: the caster, the spirit's flag, the spell's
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
enum { CS_OPEN, CS_OWNER, CS_MAGIC, CS_SPIRIT, CS_TURN, CS_SPELLS, CS_PLACE, CS_PICK, CS_LIST, CS_HAND, CS_GO, CS_DONE, CS_QUIT };
static const unsigned CB_B = 1u << 0, CB_Y = 1u << 1, CB_DOWN = 1u << 5, CB_LEFT = 1u << 6, CB_RIGHT = 1u << 7, CB_X = 1u << 9;
static int castSt = CAST_IDLE, castStep, castTries, castOpens, castFrames, castCount;
static int castK, castFlag, castPlace, castSpirit, castIconN;
static unsigned castWant, castOpen;                      /* the target's record ($FFFF All); the press that opened the ring */
static uint8_t castIcons[8];
static const char *castWhy = "";
/* The press being made: its buttons for 'hold' frames that reach the game, 'idle' frames of none, then (with 'rest') up to
 * 120 frames until the ring is at rest 3 frames in a row. */
static struct { bool on, rest; unsigned btn; int hold, idle, held, tries, idled, waited, still; } cp;
static void castPress(unsigned btn, int hold, int idle, bool rest) {
  cp.on = true; cp.rest = rest; cp.btn = btn; cp.hold = hold; cp.idle = idle;
  cp.held = cp.tries = cp.idled = cp.waited = cp.still = 0;
}
static inline unsigned u16w(const uint8_t *w, unsigned a) { return w[a] | w[a + 1] << 8; }
/* The ring open and still: ready for the next press ($7D 1, $1812 0, $1806 0, the radius $181E 0x24). */
static bool castRest(const uint8_t *w) { return w[0x7D] == 1 && w[0x1812] == 0 && w[0x1806] == 0 && w[0x181E] == 0x24; }
/* The press's buttons for this frame, or -1 once it is over. */
static int castPressNext(const uint8_t *w) {
  if (cp.held < cp.hold) return (int)cp.btn;
  if (cp.idled < cp.idle) { cp.idled++; return 0; }
  if (!cp.rest) { cp.on = false; return -1; }
  if (cp.waited > 0) {
    cp.still = castRest(w) ? cp.still + 1 : 0;
    if (cp.still >= 3 || cp.waited >= 120) { cp.on = false; return -1; }
  }
  cp.waited++;
  return 0;
}
static bool castGiveUp(const char *why) { castWhy = why; castStep = CS_QUIT; castTries = 0; return true; }
/* The next step: starts its press and returns true, or ends the cast and returns false. */
static bool castNext(const uint8_t *w) {
  switch (castStep) {
  case CS_OPEN: {                                        /* Y opens the leader's ring (player 1's, $D9), X an ally's */
    unsigned ctl = w[0x00D9];
    int lead = ctl & 1 ? 0 : ctl & 2 ? 1 : ctl & 4 ? 2 : -1;
    castOpen = lead == castK ? CB_Y : CB_X;
    castPress(castOpen, 2, 4, true);
    castStep = CS_OWNER; castTries = 0; castOpens = 1;
    return true;
  }
  case CS_OWNER:
    if (!w[0x7D]) {                                      /* not open: the press was lost; a scene came, or the press again */
      if ((w[0xD9] & 0x80) || castOpens >= 3) { castWhy = "the ring didn't open"; castSt = CAST_FAILED; return false; }
      castOpens++; castPress(castOpen, 2, 4, true); return true;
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
    if (w[0x180A] == castSpirit) { castPress(CB_B, 2, 4, true); castStep = CS_SPELLS; return true; }
    if (castTries++ < castIconN + 1) { castPress(CB_LEFT, 2, 4, true); return true; }
    return castGiveUp("the spirit not reached");
  case CS_SPELLS: {                                      /* the spell ring: its icons aren't the spirits' (Dryad's holds 2) */
    int n = w[0x180B];
    bool same = n == castIconN;
    for (int q = 0; same && q < n; q++) same = w[0x1881 + 2 * q] == castIcons[q];
    if (same || n < 1 || n > 3) return castGiveUp("no spell ring");
    if (castPlace >= n) return castGiveUp("no such spell");
    castStep = CS_PLACE; castTries = 0;
    return true;
  }
  case CS_PLACE:
    if (w[0x180A] == castPlace) { castStep = CS_PICK; return true; }
    if (castTries++ < 4) { castPress(CB_LEFT, 2, 4, true); return true; }
    return castGiveUp("the spell not reached");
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
  case CS_QUIT:                                          /* Y back out, a ring at a time, until it is closed */
    if (!w[0x7D] || castTries >= 4) { castSt = CAST_FAILED; return false; }
    castTries++; castPress(CB_Y, 2, 4, true);
    return true;
  }
  castSt = CAST_FAILED;
  return false;
}
/* Before each frame: player 1's buttons for it (the cast's while one is made). */
static unsigned castFrame(unsigned pad) {
  if (castSt != CAST_BUSY) return pad;
  uint8_t *w = (uint8_t *)SuperFamicom::dualWram();
  if (!w) { castSt = CAST_FAILED; return pad; }
  if (++castFrames > 1800 && castStep != CS_QUIT) { castWhy = "too long"; castStep = CS_QUIT; castTries = 0; cp.on = false; }
  for (int guard = 0; guard < 32; guard++) {
    if (cp.on) { int b = castPressNext(w); if (b >= 0) return (unsigned)b; }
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
  unsigned ctl = w[0x00D9];
  int map = (int)(w[0xDC] | w[0xDD] << 8), leader = ctl & 1 ? 0 : ctl & 2 ? 1 : ctl & 4 ? 2 : -1;
  if ((ctl & 0x80) || leader < 0 || map == 0 || w[0x0105] == 0x4B || (w[0xE000 + leader * 0x200 + 0x0E] & 0x80)) return 0;
  if (w[0x7D]) return 0;
  unsigned b = 0xE000 + k * 0x200;
  if (!(w[b] & 1) || (w[b] & 0x80) || !(w[b + 0x182] | w[b + 0x183]) || (k != leader && w[b + 0x2C])) return 0;
  castK = k; castFlag = flag; castPlace = place; castWant = rec < 0 ? 0xFFFF : (unsigned)rec;
  castSt = CAST_BUSY; castStep = CS_OPEN; castTries = 0; castFrames = 0; castWhy = ""; cp.on = false;
  castCount++;
  return 1;
}
/* The last cast taken: 0 none, 1 being made, 2 made (the target's B pressed), 3 given up (the ring closed). */
extern "C" int som_cast_state(void) { return castSt; }
/* Tests: state, step, frames, casts taken; why it gave up. */
extern "C" const char *som_cast_info(int *o4) { o4[0] = castSt; o4[1] = castStep; o4[2] = castFrames; o4[3] = castCount; return castWhy; }

static void fixLoad() { alliesCheck(); memset(allyOff, 0, sizeof allyOff); allyMap = -1; allyHold = 0; tetherPut(alliesOn ? 1 : 0); missReset(); aiCheck(); for (int k = 0; k < 3; k++) aiWant[k] = -1; castLoad(); }
static bool fixOption(const char *key, const char *val, bool on) {
  (void)val;
  if (!strcmp(key, "dual_allies")) { alliesOn = on; if (!on) tetherPut(0); return true; }
  if (!strcmp(key, "dual_misses")) { missOn = on; return true; }
  return false;
}
extern "C" int som_ally_warps(void) { return allyWarps; }
extern "C" int som_tether(void) { return tetherOk ? tetherSet : -1; }
