/* somqol.inc - Secret of Mana Dual's QUALITY OF LIFE options (Dual 0.25, 0.54, 0.55), included by somcore.cpp. Each is a change to
 * the ROM in memory, off by default; the original bytes go back when it is turned off. The first four are the research's
 * ranks 11, 15 and 16 (..\..\Secret of Mana - what a companion can fix.md, "Feasibility checks"), each an option of its
 * own. The bytes, and how each was
 * found and checked on the driver: ..\..\som-link\RAM-MAP.md, "Changes tested for feasibility"; ..\tests\qolcheck.py.
 *
 *  - EARLY SWING DAMAGE (dual_qol_swing): a swing before the gauge is full has its damage halved ($C0:5383 LSR $89) and
 *    then scaled by how far the gauge is from full. The halving goes (NOP NOP), so an early hit does twice what it did;
 *    a full gauge's hit, and every roll, are the same.
 *  - EARLY SWING AIM (dual_qol_aim): the hit roll halves an unready attacker's accuracy ($C0:509D, skipped by the BEQ at
 *    $C0:50A0 when the gauge is full). The BEQ becomes BRA, so an early swing hits as often as a full one (and lands clean
 *    as often: the same accuracy is the glancing-hit roll's). A rebalance, so an option of its own. Monsters' gauges read
 *    full at every attack seen, so neither change reaches them.
 *  - FAST RING MENU (dual_qol_ring): the ring's turn step (0x12 of 0x400 a turn, at $C0:6C7C, 6CEE, 6CFF) and its radius's
 *    steps as it opens, changes and closes (10 at $C0:6C2F and 6C3A, -10 at 6C45) doubled. The shrink before the next ring
 *    ($C0:6C24) stays: doubled, it went past the middle. The game's fixed waits around them stay too.
 *  - FAST CHESTS (dual_qol_chest): the three lock-breaking animations' scripts (on the character $D1:5FB8; the chest from
 *    the side $D1:ED01, from above or below $D1:EC84; the list at $D1:5AF2) end at their first byte (FF). The find's
 *    message is the game's and stays.
 *
 *  - MP ON LEVEL UP (dual_qol_mp, 0.54): a level fills HP
 *    ($C0:44D3 LDA $E184,X / STA $E182,X) but not MP. Those 6 bytes become a JSL to a stub that does the same and then
 *    copies the most MP (+$187) to the MP (+$186), the way the game fills HP.
 *  - EQUAL MAGIC EXP (dual_qol_magic, 0.54), so that a spell teaches as much where the weapons are put away as elsewhere:
 *    a cast's magic experience is halved on a map where the weapons are away ($D0:4DF3 LDA $00ED / BMI / LSR $AC).
 *    The BMI becomes BRA, so the halving is always skipped.
 *  - FREE RUNNING (dual_qol_run, 0.54), away from monsters: a run's end empties the attack gauge
 *    ($C0:B788 ADC #$32 / STA $E1ED,X). A stub makes the same store only when the byte at QOL_FLAG says a fight is on;
 *    qolCombat() works that out before every frame from the monsters' records. The byte is in the ROM's padding, so no
 *    work memory is used, and it follows from memory alone, so REWIND and states replay the same.
 *  - BUG FIXES (dual_qol_fix, 0.54; the research's rank 20): the original game's own bugs, each listed at QOL_FIX and QOL_WAIT.
 *  - CENTERED CAMERA (dual_qol_camera, 0.55; the research's rank 5): the map
 *    scrolls up or down only once the leader is past screen y 72 ($C0:D951 CMP #$0048) or 176 ($C0:D958 CMP #$00B0). Those
 *    become 104 and 136, so walking down there are 90 pixels to see ahead, not 50. The game tests only the edge on the
 *    side the leader walks to, and the scroll is his own step, so the numbers can change at any time with no jump.
 *    Unlike the others it is set before every frame (qolCamera), from memory alone (so REWIND and states replay the
 *    same). The game's own numbers stay: while the game holds control (its scenes' cameras follow the leader under the
 *    same test); with no leader, or in cannon travel; with a second person playing (the game stops player 1 when the
 *    other would leave y 72-175, and with the closer edges they could be only 64 pixels apart, not 104); in the 39 boss
 *    rooms and wherever a boss is (a room is made for its fight's framing: tried there first, a leader at the south wall
 *    had the Lime Slime, the Red Dragon and the Minotaur pushed off the picture's top); and at the map's top and bottom,
 *    each for its own side (the game has no stop there but its own numbers: Frost Gigas' room showed its top wall again
 *    under its floor).
 *    ..\tests\camcheck.py (every boss room, and the other maps).
 *    Since 0.68 they count only for a hero somebody plays (the stub at QOL_CAMERA). The game's step routine runs for every hero,
 *    and what keeps an ally from scrolling is that the ally's step is taken back at these same two numbers ($C0:D9E8). Against the
 *    closer ones an ally's steps did scroll: the picture went along with an ally's fight and left the leader behind, and once above
 *    the picture he could not walk back in (the compares are unsigned). ..\tests\gathercheck.py.
 *
 * The bytes change after a frame, only with the game in the player's hands (a map, a leader, no scene or event, the ring
 * closed: so never under a ring that is turning or a chest that is opening) and the CPU not near any of them. Until then
 * the change waits. BUG FIXES also goes in at the title (map 0): one of them is in the loading of a saved game. Its last one
 * (QOL_WAIT, 0.72) goes in at any time: it is for a scene that hangs, and one that hangs already comes free with it. A stub
 * stays in the padding once written (nothing calls it with its option off). An option whose original bytes, or whose
 * padding, this ROM doesn't have stays off; the others still work. */

enum { QOL_MAX = 32 };
struct QolPatch { unsigned off; uint8_t n, orig[QOL_MAX], now[QOL_MAX]; bool stub; };   /* stub: orig is all $FF padding, and stays once written */
#define QOL_FF { 0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF }
static const QolPatch QOL_SWING[] = { { 0x005383, 2, { 0x46, 0x89 }, { 0xEA, 0xEA } } };
static const QolPatch QOL_AIM[] = { { 0x0050A0, 1, { 0xF0 }, { 0x80 } } };
static const QolPatch QOL_RING[] = {
  { 0x006C7C, 1, { 0x12 }, { 0x24 } }, { 0x006CEE, 1, { 0x12 }, { 0x24 } }, { 0x006CFF, 1, { 0x12 }, { 0x24 } },
  { 0x006C2F, 1, { 0x0A }, { 0x14 } }, { 0x006C3A, 1, { 0x0A }, { 0x14 } }, { 0x006C45, 2, { 0xF6, 0xFF }, { 0xEC, 0xFF } } };
static const QolPatch QOL_CHEST[] = { { 0x115FB8, 1, { 0x83 }, { 0xFF } }, { 0x11ED01, 1, { 0x8F }, { 0xFF } }, { 0x11EC84, 1, { 0x8F }, { 0xFF } } };
/* The stubs: in the $FF padding at $CB:3400-$3FFF. */
static const unsigned QOL_END = 0x0B3510;       /* past the last stub (QOL_WAIT's, at $CB:34E0) and 16 bytes more */
static const unsigned QOL_FLAG = 0x0B3490;      /* $CB:3490: 0 no fight on (FREE RUNNING), else a fight */
static const QolPatch QOL_MP[] = {
  { 0x0B3410, 17, QOL_FF, { 0xBD,0x84,0xE1, 0x9D,0x82,0xE1, 0xE2,0x20, 0xBD,0x87,0xE1, 0x9D,0x86,0xE1, 0xC2,0x20, 0x6B }, true },
                                                /* LDA $E184,X; STA $E182,X; SEP #$20; LDA $E187,X; STA $E186,X; REP #$20; RTL */
  { 0x0044D3, 6, { 0xBD,0x84,0xE1, 0x9D,0x82,0xE1 }, { 0x22,0x10,0x34,0xCB, 0xEA,0xEA } } };
static const QolPatch QOL_MAGIC[] = { { 0x104DF6, 1, { 0x30 }, { 0x80 } } };
static const QolPatch QOL_RUN[] = {
  { 0x0B3430, 16, QOL_FF, { 0x69,0x32, 0x48, 0xAF,0x90,0x34,0xCB, 0xF0,0x05, 0x68, 0x9D,0xED,0xE1, 0x6B, 0x68, 0x6B }, true },
                                                /* ADC #$32; PHA; LDA QOL_FLAG; BEQ +; PLA; STA $E1ED,X; RTL; +: PLA; RTL */
  { 0x00B788, 5, { 0x69,0x32, 0x9D,0xED,0xE1 }, { 0x22,0x30,0x34,0xCB, 0xEA } } };
/* BUG FIXES. The sites were known ones (..\..\som-link\RAM-MAP.md, "The game's bugs"); the changes are this project's:
 *  1. using an item threw away damage on its way to whoever used it ($C0:550C STZ +$1F1, +$1F2);
 *  2. a message's copy ran one byte past its buffer ($C0:5869, $1E bytes for a slot of $1D after its first);
 *  3. the Magic Rope took the boy for its user whoever opened the ring ($C1:DC48 $19F3; who opened it is $1808);
 *  4. a boss's fall could wait for good on "everyone to player 1", the last command of its event 0x7F8;
 *  5. confusion was kept in a saved game. $EE-$F0 are each player's button layout ($CC6D-$CC6F), and confusion flips their
 *     bits 0-1 ($C0:3F5D EOR #$03), which no layout uses: a load ($C7:58DC) drops those two bits and keeps the layout;
 *  6. and it turned the ring, dialogue, scenes and Flammie round too ($C0:9476): the two bits count only while the party
 *     walks, the layout always;
 *  7. a charge was kept across a change of weapon ($C0:EA67): a different weapon starts from none (+$1A, +$1B and +$19B,
 *     the three the game's own $C1:CACD clears). */
static const QolPatch QOL_FIX[] = {
  { 0x00550C, 6, { 0x9E,0xF1,0xE1, 0x9E,0xF2,0xE1 }, { 0xEA,0xEA,0xEA,0xEA,0xEA,0xEA } },
  { 0x00586A, 1, { 0x1E }, { 0x1D } },
  { 0x01DC48, 3, { 0xAD,0xF3,0x19 }, { 0xAD,0x08,0x18 } },
  { 0x0A978F, 1, { 0x03 }, { 0x00 } },
  { 0x0B3480, 7, QOL_FF, { 0xBF,0x00,0x60,0x30, 0x29,0xFC, 0x6B }, true },      /* LDA $306000,X; AND #$FC; RTL */
  { 0x0758DC, 4, { 0xBF,0x00,0x60,0x30 }, { 0x22,0x80,0x34,0xCB } },
  { 0x0B3440, 32, QOL_FF, { 0x85,0x02, 0xA5,0xD9, 0x30,0x12, 0x29,0x07, 0xF0,0x0E, 0xA5,0x7D, 0x05,0xD0, 0xD0,0x08,
                            0xAF,0x05,0x01,0x7E, 0xC9,0x4B, 0xD0,0x04, 0x8A, 0x29,0xFC, 0xAA, 0x8A, 0x29,0xC0, 0x6B }, true },
                                                /* STA $02; LDA $D9; BMI m; AND #$07; BEQ m; LDA $7D; ORA $D0; BNE m; LDA $7E0105;
                                                 * CMP #$4B; BNE k; m: TXA; AND #$FC; TAX; k: TXA; AND #$C0; RTL */
  { 0x009476, 5, { 0x85,0x02, 0x8A, 0x29,0xC0 }, { 0x22,0x40,0x34,0xCB, 0xEA } },
  { 0x0B3460, 23, QOL_FF, { 0x48, 0xD9,0x68,0xE0, 0xF0,0x0B, 0xA9,0x00, 0x99,0x1A,0xE0, 0x99,0x1B,0xE0, 0x99,0x9B,0xE1, 0x68, 0x99,0x68,0xE0,
                            0xEB, 0x6B }, true },
                                                /* PHA; CMP $E068,Y; BEQ +; LDA #0; STA $E01A,Y; STA $E01B,Y; STA $E19B,Y; +: PLA;
                                                 * STA $E068,Y; XBA; RTL */
  { 0x00EA67, 4, { 0x99,0x68,0xE0, 0xEB }, { 0x22,0x60,0x34,0xCB } } };
/*  8. (0.72) the game froze for good when a spell was sent off in the last second before the scene that follows a boss's fall. (A talk
 *     and a trigger's square wait for a spell by themselves; that scene the game starts whatever goes on.) Between the ring's last
 *     press and the spell the caster stands in the casting pose for 62 frames (+$60 is $20, "a spell on the way"; +$1C is $40, the
 *     pose). A scene takes the pose away, and with it what would have begun the spell or dropped it ($C1:8707). +$60 stays, and
 *     command 06 of the scene's event ($C2:B053, "until nobody has a spell on the way or at work on them") waits for ever: the
 *     game's own count for a spell that doesn't come ($C0:3A99, +$1FC to $40) stands still in a scene. Now that wait itself drops
 *     a spell whose pose is gone, as the count would have; no MP was taken for it yet. One still in the pose, and every spell at
 *     work, is waited for as before. ..\tests\qolfix.py hold. */
static const QolPatch QOL_WAIT[] = {
  { 0x0B34E0, 29, QOL_FF, { 0xF0,0x15, 0x30,0x13, 0xBD,0x60,0xE0, 0xF0,0x10, 0xC9,0x20, 0xD0,0x0C,
                            0xBD,0x1C,0xE0, 0xC9,0x40, 0xF0,0x06, 0x9E,0x60,0xE0,
                            0xA9,0x00, 0x6B, 0xA9,0x01, 0x6B }, true },
                                                /* (LDA $E000,X); BEQ k; BMI k; LDA $E060,X; BEQ r; CMP #$20; BNE r; LDA $E01C,X; CMP #$40; BEQ w;
                                                 * STZ $E060,X; k: LDA #0; r: RTL; w: LDA #1; RTL (not zero: wait) */
  { 0x02B05D, 9, { 0xF0,0x07, 0x30,0x05, 0xBD,0x60,0xE0, 0xD0,0x29 }, { 0x22,0xE0,0x34,0xCB, 0xD0,0x2C, 0xEA,0xEA,0xEA } } };
/* CENTERED CAMERA: the two numbers ($C0:D951 up, $C0:D958 down), and while either is the closer one a call at $C0:D94D (BIT $1E;
 * BPL $D958) to a stub that sends an ally (+$2C is 0) by the game's own numbers and a hero somebody plays on to these:
 *   PHA; LDA $E02C,X; AND #$00FF; BNE p; LDA $01,S; BIT $1E; BPL d; CMP #$0048; BCS s; BCC g; d: CMP #$00B0; BCS g;
 *   s: LDA #$000C; BRA a; g: LDA #$0010; a: CLC; ADC $03,S; STA $03,S; PLA; RTL; p: BIT $1E; BPL q; PLA; RTL; q: LDA #$0007; BRA a
 * back at $D951 (up), $D958 (down), $D95D (no scroll) or $D961 (scroll). In a boss's room, a scene and wherever else the game's own
 * numbers stay, its own four bytes are there too, so not a cycle differs. */
static const QolPatch QOL_CAMERA[] = { { 0x00D951, 3, { 0xC9,0x48,0x00 }, { 0xC9,0x68,0x00 } }, { 0x00D958, 3, { 0xC9,0xB0,0x00 }, { 0xC9,0x88,0x00 } },
  { 0x00D94D, 4, { 0x24,0x1E, 0x10,0x07 }, { 0x22,0xA0,0x34,0xCB } },
  { 0x0B34A0, 32, QOL_FF, { 0x48, 0xBD,0x2C,0xE0, 0x29,0xFF,0x00, 0xD0,0x21, 0xA3,0x01, 0x24,0x1E, 0x10,0x07, 0xC9,0x48,0x00, 0xB0,0x07, 0x90,0x0A,
                            0xC9,0xB0,0x00, 0xB0,0x05, 0xA9,0x0C,0x00, 0x80,0x03 }, true },
  { 0x0B34C0, 21, QOL_FF, { 0xA9,0x10,0x00, 0x18, 0x63,0x03, 0x83,0x03, 0x68, 0x6B, 0x24,0x1E, 0x10,0x02, 0x68, 0x6B, 0xA9,0x07,0x00, 0x80,0xEE }, true } };
enum { QOL_FIELD, QOL_TITLE, QOL_ANYTIME };     /* when it may go in: with the game in the player's hands; at map 0 too; always */
struct QolOpt { const char *key; const QolPatch *p; int n, when; };            /* one option can be two entries (BUG FIXES is) */
#define QOL_N_OF(a) (int)(sizeof(a) / sizeof *(a))
static const QolOpt QOL[] = {
  { "dual_qol_swing", QOL_SWING, QOL_N_OF(QOL_SWING), QOL_FIELD }, { "dual_qol_aim", QOL_AIM, QOL_N_OF(QOL_AIM), QOL_FIELD },
  { "dual_qol_ring", QOL_RING, QOL_N_OF(QOL_RING), QOL_FIELD }, { "dual_qol_chest", QOL_CHEST, QOL_N_OF(QOL_CHEST), QOL_FIELD },
  { "dual_qol_mp", QOL_MP, QOL_N_OF(QOL_MP), QOL_FIELD }, { "dual_qol_magic", QOL_MAGIC, QOL_N_OF(QOL_MAGIC), QOL_FIELD },
  { "dual_qol_run", QOL_RUN, QOL_N_OF(QOL_RUN), QOL_FIELD }, { "dual_qol_fix", QOL_FIX, QOL_N_OF(QOL_FIX), QOL_TITLE },
  { "dual_qol_camera", QOL_CAMERA, QOL_N_OF(QOL_CAMERA), QOL_FIELD }, { "dual_qol_fix", QOL_WAIT, QOL_N_OF(QOL_WAIT), QOL_ANYTIME } };
enum { QOL_N = sizeof QOL / sizeof *QOL, QOL_RUN_I = 6, QOL_CAMERA_I = 8 };
static int qolWant[QOL_N];                      /* the options as set (kept across games) */
static int qolHave[QOL_N];                      /* what the ROM holds now: 1 the change, 0 the game's own (CENTERED CAMERA: a bit an edge) */
static bool qolOk[QOL_N];                       /* this ROM has every original byte of the option */

/* The maps with a boss: a map's object records ($C8:0000 + the word at $C8:7000 + 2 x map; 8 bytes each after an 8 byte
 * header, the object at +5), kinds 87-127. */
static bool qolBossMap[0x1F0];
static void qolBossMaps(const uint8_t *r, unsigned n) {
  memset(qolBossMap, 0, sizeof qolBossMap);
  if (n < 0x090000) return;
  for (int m = 0; m < 0x1F0; m++) {
    unsigned a = r[0x087000 + 2 * m] | r[0x087001 + 2 * m] << 8, e = r[0x087002 + 2 * m] | r[0x087003 + 2 * m] << 8;
    if (e <= a || e - a > 1024 || 0x080000 + e > n) continue;
    for (unsigned k = a + 8; k + 8 <= e; k += 8) if (r[0x080000 + k + 5] >= 87 && r[0x080000 + k + 5] <= 127) qolBossMap[m] = true;
  }
}
static void qolLoad() {
  for (int i = 0; i < QOL_N; i++) { qolHave[i] = 0; qolOk[i] = false; }
  unsigned n; uint8_t *r = SuperFamicom::dualRom(&n);
  if (!r) return;
  qolBossMaps(r, n);
  bool pad = QOL_END <= n;                      /* the stubs' whole stretch of padding, and 16 bytes either side */
  for (unsigned a = 0x0B3400; pad && a < QOL_END; a++) if (r[a] != 0xFF) pad = false;
  for (int i = 0; i < QOL_N; i++) {
    bool ok = true;
    for (int j = 0; j < QOL[i].n; j++) {
      const QolPatch &p = QOL[i].p[j];
      if (p.off + p.n > n || memcmp(r + p.off, p.orig, p.n) || (p.stub && !pad)) ok = false;
    }
    qolOk[i] = ok;
    if (!ok) som_log("qol: not this ROM");
  }
}
/* The CPU's next instruction more than 16 bytes from every changed byte of option i. */
static bool qolClear(int i) {
  unsigned pc = som_pc(), bank = pc >> 16 & 0x3F, a = pc & 0xFFFF;
  for (int j = 0; j < QOL[i].n; j++) {
    const QolPatch &p = QOL[i].p[j];
    if (bank == (p.off >> 16 & 0x3F) && a + 16 >= (p.off & 0xFFFF) && a <= (p.off & 0xFFFF) + p.n + 16) return false;
  }
  return true;
}
/* A fight is on: a living monster on the picture or within WIDESCREEN's 72 pixels of it (as the page's fight card counts
 * them: a record in use, its kind a monster's, HP above 0 and no more than its most). */
static bool qolCombat(const uint8_t *w) {
  for (int k = 3; k < 15; k++) {
    const uint8_t *b = w + 0xE000 + k * 0x200;
    unsigned sp = b[0x180], hp = b[0x182] | b[0x183] << 8, mx = b[0x184] | b[0x185] << 8;
    if (!b[0] || sp >= 0x80 || sp == 0x55 || sp == 0x56 || !hp || !mx || mx > 30000 || hp > mx) continue;   /* 0x55 a Crystal Orb, 0x56 a chest */
    int x = (int16_t)(b[0x20] | b[0x21] << 8), y = (int16_t)(b[0x22] | b[0x23] << 8);
    if (x >= -72 && x < 256 + 72 && y >= -16 && y < 256) return true;
  }
  return false;
}
static void qolPut(uint8_t *r, int i, bool on) {
  for (int j = 0; j < QOL[i].n; j++) {
    const QolPatch &p = QOL[i].p[j];
    if (on) memcpy(r + p.off, p.now, p.n);
    else if (!p.stub) memcpy(r + p.off, p.orig, p.n);
  }
  qolHave[i] = on;
}
/* CENTERED CAMERA: which of the two closer edges are wanted now: bit 0 up, bit 1 down (QOL_CAMERA's order). */
static int qolCamWant(const uint8_t *w) {
  unsigned ctl = w[0x00D9];
  int leader = ctl & 1 ? 0 : ctl & 2 ? 1 : ctl & 4 ? 2 : -1, map = w[0xDC] | w[0xDD] << 8;
  if ((ctl & 0x80) || leader < 0 || !map || (w[0x00DA] & 7) || (w[0xE00E + leader * 0x200] & 0x80)) return 0;
  if (map < 0x1F0 && qolBossMap[map]) return 0;
  for (int k = 3; k < 15; k++) { const uint8_t *b = w + 0xE000 + k * 0x200; if (b[0] && b[0x180] >= 87 && b[0x180] <= 127) return 0; }
  int h = w[0xC2] | w[0xC3] << 8, y = w[0xAA] | w[0xAB] << 8, past = y + 224 - h;    /* rows of the picture under the map's last */
  if (h < 224 + 8 || h > 2048) return 0;
  return (y >= 4 && past <= 112 ? 1 : 0) | (past <= -4 || past > 112 ? 2 : 0);       /* past 112: the camera above the map's top */
}
static void qolCamera() {
  const int i = QOL_CAMERA_I;
  if (!qolOk[i] || (!qolWant[i] && !qolHave[i])) return;
  const uint8_t *w = (const uint8_t *)SuperFamicom::dualWram();
  unsigned n; uint8_t *r = SuperFamicom::dualRom(&n);
  if (!w || !r) return;
  int want = qolWant[i] ? qolCamWant(w) : 0;
  if (want == qolHave[i]) return;
  if (!want != !qolHave[i]) {                    /* the call in or out: not while the CPU is in the routine or the stub (the next frame, then) */
    if (!qolClear(i)) return;
    if (want) for (int j = 3; j < 5; j++) memcpy(r + QOL_CAMERA[j].off, QOL_CAMERA[j].now, QOL_CAMERA[j].n);
    memcpy(r + QOL_CAMERA[2].off, want ? QOL_CAMERA[2].now : QOL_CAMERA[2].orig, QOL_CAMERA[2].n);
  }
  for (int j = 0; j < 2; j++) memcpy(r + QOL_CAMERA[j].off, want >> j & 1 ? QOL_CAMERA[j].now : QOL_CAMERA[j].orig, QOL_CAMERA[j].n);
  qolHave[i] = want;
}
/* Before each frame: CENTERED CAMERA's numbers, FREE RUNNING's byte. */
static void qolBefore() {
  qolCamera();
  if (!qolHave[QOL_RUN_I]) return;
  const uint8_t *w = (const uint8_t *)SuperFamicom::dualWram();
  unsigned n; uint8_t *r = SuperFamicom::dualRom(&n);
  if (w && r) r[QOL_FLAG] = qolCombat(w) ? 1 : 0;
}
/* After each frame. */
static void qolFrame() {
  bool any = false;
  for (int i = 0; i < QOL_N; i++) if (i != QOL_CAMERA_I && qolOk[i] && qolWant[i] != qolHave[i]) any = true;
  if (!any) return;
  uint8_t *w = (uint8_t *)SuperFamicom::dualWram();
  unsigned n; uint8_t *r = SuperFamicom::dualRom(&n);
  if (!w || !r) return;
  unsigned ctl = w[0x00D9];
  int map = (int)(w[0xDC] | w[0xDD] << 8), leader = ctl & 1 ? 0 : ctl & 2 ? 1 : ctl & 4 ? 2 : -1;
  bool field = !((ctl & 0x80) || leader < 0 || map == 0 || w[0x7D] || w[0xD0]);
  for (int i = 0; i < QOL_N; i++) {
    bool may = field || QOL[i].when == QOL_ANYTIME || (QOL[i].when == QOL_TITLE && map == 0);
    if (i == QOL_CAMERA_I || !qolOk[i] || qolWant[i] == qolHave[i] || !may || !qolClear(i)) continue;
    qolPut(r, i, qolWant[i]);
  }
}
static bool qolOption(const char *key, bool on) {
  bool ours = false;
  for (int i = 0; i < QOL_N; i++) if (!strcmp(key, QOL[i].key)) { qolWant[i] = on ? 1 : 0; ours = true; }
  return ours;
}
/* "on" / "off" as set; tests read what the ROM holds with rompeek. */
static const char *qolGet(const char *key) {
  for (int i = 0; i < QOL_N; i++) if (!strcmp(key, QOL[i].key)) return qolWant[i] ? "on" : "off";
  return nullptr;
}
