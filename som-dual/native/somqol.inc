/* somqol.inc - Secret of Mana Dual's QUALITY OF LIFE options (Dual 0.25), included by somcore.cpp. Each is a change to
 * the ROM in memory, off by default; the original bytes go back when it is turned off. The user, Dec 3, on the research's
 * list (..\..\Secret of Mana - what a companion can fix.md, "Feasibility checks: 11, 15, 16 and 20"): "11, 15, 16 and 20
 * work on feasibility", then "Yes, build all of them as options under Quality of life tab". The bytes, and how each was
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
 * The bytes change after a frame, only with the game in the player's hands (a map, a leader, no scene or event, the ring
 * closed: so never under a ring that is turning or a chest that is opening) and the CPU not near any of them. Until then
 * the change waits. A ROM without the original bytes gets none of it. */

struct QolPatch { unsigned off; uint8_t n, orig[2], now[2]; };
static const QolPatch QOL_SWING[] = { { 0x005383, 2, { 0x46, 0x89 }, { 0xEA, 0xEA } } };
static const QolPatch QOL_AIM[] = { { 0x0050A0, 1, { 0xF0 }, { 0x80 } } };
static const QolPatch QOL_RING[] = {
  { 0x006C7C, 1, { 0x12 }, { 0x24 } }, { 0x006CEE, 1, { 0x12 }, { 0x24 } }, { 0x006CFF, 1, { 0x12 }, { 0x24 } },
  { 0x006C2F, 1, { 0x0A }, { 0x14 } }, { 0x006C3A, 1, { 0x0A }, { 0x14 } }, { 0x006C45, 2, { 0xF6, 0xFF }, { 0xEC, 0xFF } } };
static const QolPatch QOL_CHEST[] = { { 0x115FB8, 1, { 0x83 }, { 0xFF } }, { 0x11ED01, 1, { 0x8F }, { 0xFF } }, { 0x11EC84, 1, { 0x8F }, { 0xFF } } };
struct QolOpt { const char *key; const QolPatch *p; int n; };
static const QolOpt QOL[] = {
  { "dual_qol_swing", QOL_SWING, 1 }, { "dual_qol_aim", QOL_AIM, 1 }, { "dual_qol_ring", QOL_RING, 6 }, { "dual_qol_chest", QOL_CHEST, 3 } };
enum { QOL_N = 4 };
static int qolWant[QOL_N];                      /* the options as set (kept across games) */
static int qolHave[QOL_N];                      /* what the ROM holds now: 1 the change, 0 the game's own */
static bool qolOk;                              /* this ROM has every original byte */

static void qolLoad() {
  qolOk = false;
  for (int i = 0; i < QOL_N; i++) qolHave[i] = 0;
  unsigned n; uint8_t *r = SuperFamicom::dualRom(&n);
  if (!r) return;
  for (int i = 0; i < QOL_N; i++)
    for (int j = 0; j < QOL[i].n; j++) {
      const QolPatch &p = QOL[i].p[j];
      if (p.off + p.n > n || memcmp(r + p.off, p.orig, p.n)) { som_log("qol: not this ROM"); return; }
    }
  qolOk = true;
}
/* The CPU's next instruction more than 16 bytes from every changed byte of option i (its banks $C0/$40 and $D1/$51). */
static bool qolClear(int i) {
  unsigned pc = som_pc(), bank = pc >> 16 & 0x3F, a = pc & 0xFFFF;
  for (int j = 0; j < QOL[i].n; j++) {
    const QolPatch &p = QOL[i].p[j];
    if (bank == (p.off >> 16 & 0x3F) && a + 16 >= (p.off & 0xFFFF) && a <= (p.off & 0xFFFF) + p.n + 16) return false;
  }
  return true;
}
/* After each frame. */
static void qolFrame() {
  if (!qolOk) return;
  bool any = false;
  for (int i = 0; i < QOL_N; i++) if (qolWant[i] != qolHave[i]) any = true;
  if (!any) return;
  uint8_t *w = (uint8_t *)SuperFamicom::dualWram();
  unsigned n; uint8_t *r = SuperFamicom::dualRom(&n);
  if (!w || !r) return;
  unsigned ctl = w[0x00D9];
  int map = (int)(w[0xDC] | w[0xDD] << 8), leader = ctl & 1 ? 0 : ctl & 2 ? 1 : ctl & 4 ? 2 : -1;
  if ((ctl & 0x80) || leader < 0 || map == 0 || w[0x7D] || w[0xD0]) return;
  for (int i = 0; i < QOL_N; i++) {
    if (qolWant[i] == qolHave[i] || !qolClear(i)) continue;
    for (int j = 0; j < QOL[i].n; j++) {
      const QolPatch &p = QOL[i].p[j];
      memcpy(r + p.off, qolWant[i] ? p.now : p.orig, p.n);
    }
    qolHave[i] = qolWant[i];
  }
}
static bool qolOption(const char *key, bool on) {
  for (int i = 0; i < QOL_N; i++) if (!strcmp(key, QOL[i].key)) { qolWant[i] = on ? 1 : 0; return true; }
  return false;
}
/* "on" / "off" as set; tests read what the ROM holds with rompeek. */
static const char *qolGet(const char *key) {
  for (int i = 0; i < QOL_N; i++) if (!strcmp(key, QOL[i].key)) return qolWant[i] ? "on" : "off";
  return nullptr;
}
