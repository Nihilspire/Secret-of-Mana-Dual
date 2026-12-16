/* somdev.inc - the PLAYTEST CODES' changes to the game (Dual 0.49), included by somcore.cpp. The user, Dec 16: "ADD an
 * exp and item drop chance multiplier to dev codes". Both are changes to the ROM in memory, the game's own bytes back at
 * 1x; the app sets them only while the playtest codes are unlocked (MainActivity.loadCodes), and a run with either on
 * carries the end card's DEV mark (devUsed). Found on the driver (Dec 16; ..\..\som-link\RAM-MAP.md, "Experience and
 * drops"; ..\tests\devcheck.py):
 *
 *  - EXP (dual_dev_exp: 1, 2, 4 or 8). A kill gives every hero in the party the monster's experience: $C0:4476 takes the
 *    dead monster's +$18D (16 bits, from the enemy stats table $D0:1C10 + 29 x species when it appeared, $C0:5664) and adds
 *    it to the hero's +$18D-$18F (24 bits) into $D0/$D2, then $C0:39A4 caps the total at 9,999,999 and $C0:4491 stores it.
 *    The 6 bytes at $C0:447A (LDA $E18D,Y / CLC / ADC $E18D,X) become JSL DEV_STUB / BRA $448C; the stub (in the $FF
 *    padding at $CA:FF70-$FFFF) does the same add with the monster's experience shifted left 1-3 times into 24 bits, and
 *    leaves A, $D0 and $D2 as the old code did, so the cap and the level-up after it are the game's own. Monsters on the
 *    map already and bosses go through it too (the award reads the record, not the table).
 *  - DROPS (dual_dev_drop: 1, 2, 4, 8 or all). A monster's death rolls for a chest at $C0:428A: r = random & $3F, + 1
 *    (1-64), against its drop byte +$1CE (from $D0:3A50 + 5 x +$1E7 when it appeared, $C0:56FE): bit 6 always, else a
 *    chest when (+$1CE & $3F) >= r. The AND's operand ($C0:428E, $3F) becomes $1F, $0F or $07: r 1-32, 1-16 or 1-8, so
 *    every chance x2, x4 or x8 (at most certain); "all" makes it $00 (r always 1): every monster that can drop a chest
 *    does. A monster whose byte is 0 (never) still never does. The random number is drawn as ever, so nothing else in
 *    the game's rolls moves.
 *
 * As QUALITY OF LIFE (somqol.inc): the bytes change after a frame, only with the game in the player's hands, and never
 * with the CPU within 16 bytes of a byte that changes (the hook, the stub, the AND). The stub stays in the padding once
 * written, until the next game is loaded. A ROM without the original bytes, or without the padding, gets neither. */

static const unsigned DEV_EXP_AT = 0x00447A;                   /* $C0:447A */
static const uint8_t DEV_EXP_ORIG[21] = {                      /* LDA $E18D,Y .. STA $D2, JSR $39A4: checked whole */
  0xB9, 0x8D, 0xE1, 0x18, 0x7D, 0x8D, 0xE1, 0x85, 0xD0, 0xE2, 0x20, 0xA9, 0x00, 0x7D, 0x8F, 0xE1, 0x85, 0xD2,
  0x20, 0xA4, 0x39 };
static const unsigned DEV_STUB = 0x0AFF80;                     /* $CA:FF80, in the $FF padding at $CA:FF70-$FFFF */
enum { DEV_STUB_N = 53, DEV_HOOK_N = 6 };
static const unsigned DEV_DROP_AT = 0x00428E;                  /* $C0:428D AND #$3F: its operand */
static const uint8_t DEV_DROP_ORIG[4] = { 0x20, 0xA0, 0x38, 0x29 };  /* JSR $38A0 / AND, before the operand */

static int devExpWant = 1, devExpHave = 1;                    /* 1, 2, 4, 8 */
static int devDropWant = 1, devDropHave = 1;                  /* 1, 2, 4, 8, or 0 for "all" */
static int devStubShift = -1;                                  /* the stub as written: its shifts, -1 none */
static bool devExpOk, devDropOk;

static void devLoad() {
  devExpOk = devDropOk = false;
  devExpHave = devDropHave = 1;
  devStubShift = -1;
  unsigned n; uint8_t *r = SuperFamicom::dualRom(&n);
  if (!r) return;
  if (DEV_STUB + DEV_STUB_N + 16 <= n && DEV_EXP_AT + sizeof DEV_EXP_ORIG <= n && !memcmp(r + DEV_EXP_AT, DEV_EXP_ORIG, sizeof DEV_EXP_ORIG)) {
    devExpOk = true;
    for (int i = -16; i < DEV_STUB_N + 16; i++) if (r[DEV_STUB + i] != 0xFF) devExpOk = false;
  }
  if (DEV_DROP_AT + 1 <= n && !memcmp(r + DEV_DROP_AT - 4, DEV_DROP_ORIG, 4) && r[DEV_DROP_AT] == 0x3F) devDropOk = true;
  if (!devExpOk || !devDropOk) som_log("dev: not this ROM");
}
static int devShifts(int m) { return m >= 8 ? 3 : m >= 4 ? 2 : m >= 2 ? 1 : 0; }
static uint8_t devMask(int m) { return m == 0 ? 0x00 : m >= 8 ? 0x07 : m >= 4 ? 0x0F : m >= 2 ? 0x1F : 0x3F; }
/* The CPU's next instruction more than 16 bytes from [off, off + len) (bank $C0/$40 or $CA/$4A). */
static bool devClear(unsigned off, unsigned len) {
  unsigned pc = som_pc(), bank = pc >> 16 & 0x3F, a = pc & 0xFFFF;
  return !(bank == (off >> 16 & 0x3F) && a + 16 >= (off & 0xFFFF) && a <= (off & 0xFFFF) + len + 16);
}
static void devStub(uint8_t *r, int sh) {
  uint8_t s[DEV_STUB_N]; int o = 0;
  const uint8_t head[] = { 0xB9, 0x8D, 0xE1,  0x85, 0xD0,  0xE2, 0x20,  0x64, 0xD2 };  /* LDA $E18D,Y; STA $D0; SEP #$20; STZ $D2 */
  memcpy(s + o, head, sizeof head); o += sizeof head;
  for (int i = 0; i < 3; i++) {                                /* REP #$20; ASL $D0; SEP #$20; ROL $D2 (or the same length of NOPs) */
    const uint8_t sh1[] = { 0xC2, 0x20, 0x06, 0xD0, 0xE2, 0x20, 0x26, 0xD2 }, no[] = { 0xC2, 0x20, 0xEA, 0xEA, 0xE2, 0x20, 0xEA, 0xEA };
    memcpy(s + o, i < sh ? sh1 : no, 8); o += 8;
  }
  const uint8_t tail[] = { 0xC2, 0x20,  0xA5, 0xD0,  0x18,  0x7D, 0x8D, 0xE1,  0x85, 0xD0,  0xE2, 0x20,  0xA5, 0xD2,
                           0x7D, 0x8F, 0xE1,  0x85, 0xD2,  0x6B };  /* REP; LDA $D0; CLC; ADC $E18D,X; STA $D0; SEP; LDA $D2;
                                                                       ADC $E18F,X; STA $D2; RTL */
  memcpy(s + o, tail, sizeof tail); o += sizeof tail;
  memcpy(r + DEV_STUB, s, DEV_STUB_N);
  devStubShift = sh;
}
/* After each frame. */
static void devFrame() {
  if ((!devExpOk || devExpWant == devExpHave) && (!devDropOk || devDropWant == devDropHave)) return;
  uint8_t *w = (uint8_t *)SuperFamicom::dualWram();
  unsigned n; uint8_t *r = SuperFamicom::dualRom(&n);
  if (!w || !r) return;
  unsigned ctl = w[0x00D9];
  int map = (int)(w[0xDC] | w[0xDD] << 8), leader = ctl & 1 ? 0 : ctl & 2 ? 1 : ctl & 4 ? 2 : -1;
  if ((ctl & 0x80) || leader < 0 || map == 0 || w[0x7D] || w[0xD0]) return;
  if (devExpOk && devExpWant != devExpHave && devClear(DEV_EXP_AT, DEV_HOOK_N) && devClear(DEV_STUB, DEV_STUB_N)) {
    int sh = devShifts(devExpWant);
    if (sh) {
      if (devStubShift != sh) devStub(r, sh);
      const uint8_t hook[DEV_HOOK_N] = { 0x22, (uint8_t)DEV_STUB, (uint8_t)(DEV_STUB >> 8), (uint8_t)(0xC0 + (DEV_STUB >> 16)), 0x80, 0x0C };
      memcpy(r + DEV_EXP_AT, hook, DEV_HOOK_N);                /* JSL $CA:FF80; BRA $448C */
    } else memcpy(r + DEV_EXP_AT, DEV_EXP_ORIG, DEV_HOOK_N);
    devExpHave = devExpWant;
  }
  if (devDropOk && devDropWant != devDropHave && devClear(DEV_DROP_AT, 1)) {
    r[DEV_DROP_AT] = devMask(devDropWant);
    devDropHave = devDropWant;
  }
}
static bool devOption(const char *key, const char *val) {
  if (!strcmp(key, "dual_dev_exp")) {
    int m = atoi(val); devExpWant = m >= 8 ? 8 : m >= 4 ? 4 : m >= 2 ? 2 : 1; return true;
  }
  if (!strcmp(key, "dual_dev_drop")) {
    if (!strcmp(val, "all")) devDropWant = 0;
    else { int m = atoi(val); devDropWant = m >= 8 ? 8 : m >= 4 ? 4 : m >= 2 ? 2 : 1; }
    return true;
  }
  return false;
}
/* As set; tests read what the ROM holds with rompeek. */
static const char *devGet(const char *key) {
  static char b[8];
  if (!strcmp(key, "dual_dev_exp")) { snprintf(b, sizeof b, "%d", devExpWant); return b; }
  if (!strcmp(key, "dual_dev_drop")) { if (!devDropWant) return "all"; snprintf(b, sizeof b, "%d", devDropWant); return b; }
  return nullptr;
}
