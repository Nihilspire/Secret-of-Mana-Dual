#!/usr/bin/env python3
"""A small 65816 disassembler for reading Secret of Mana's routines (HiROM).
    python3 dis65.py ROM ADDR [COUNT] [m=1|0] [x=1|0]
ADDR is a SNES address (bank:addr as BBAAAA hex). M and X flags are tracked through REP/SEP; give the entry state.
"""
import sys

OPS = {}
def op(code, mn, mode):
    OPS[code] = (mn, mode)
# mode: imp, imm_m, imm_x, imm8, dp, dpx, dpy, idp, idpx, idpy, idpl, idply, abs, absx, absy, absl, abslx, iabs, iabsx, iabsl,
#       rel, rell, sr, isry, mv, acc
T = """
00 BRK imm8|01 ORA idpx|02 COP imm8|03 ORA sr|04 TSB dp|05 ORA dp|06 ASL dp|07 ORA idpl|08 PHP imp|09 ORA imm_m|0A ASL acc|0B PHD imp
0C TSB abs|0D ORA abs|0E ASL abs|0F ORA absl|10 BPL rel|11 ORA idpy|12 ORA idp|13 ORA isry|14 TRB dp|15 ORA dpx|16 ASL dpx|17 ORA idply
18 CLC imp|19 ORA absy|1A INC acc|1B TCS imp|1C TRB abs|1D ORA absx|1E ASL absx|1F ORA abslx|20 JSR abs|21 AND idpx|22 JSL absl|23 AND sr
24 BIT dp|25 AND dp|26 ROL dp|27 AND idpl|28 PLP imp|29 AND imm_m|2A ROL acc|2B PLD imp|2C BIT abs|2D AND abs|2E ROL abs|2F AND absl
30 BMI rel|31 AND idpy|32 AND idp|33 AND isry|34 BIT dpx|35 AND dpx|36 ROL dpx|37 AND idply|38 SEC imp|39 AND absy|3A DEC acc|3B TSC imp
3C BIT absx|3D AND absx|3E ROL absx|3F AND abslx|40 RTI imp|41 EOR idpx|42 WDM imm8|43 EOR sr|44 MVP mv|45 EOR dp|46 LSR dp|47 EOR idpl
48 PHA imp|49 EOR imm_m|4A LSR acc|4B PHK imp|4C JMP abs|4D EOR abs|4E LSR abs|4F EOR absl|50 BVC rel|51 EOR idpy|52 EOR idp|53 EOR isry
54 MVN mv|55 EOR dpx|56 LSR dpx|57 EOR idply|58 CLI imp|59 EOR absy|5A PHY imp|5B TCD imp|5C JML absl|5D EOR absx|5E LSR absx|5F EOR abslx
60 RTS imp|61 ADC idpx|62 PER rell|63 ADC sr|64 STZ dp|65 ADC dp|66 ROR dp|67 ADC idpl|68 PLA imp|69 ADC imm_m|6A ROR acc|6B RTL imp
6C JMP iabs|6D ADC abs|6E ROR abs|6F ADC absl|70 BVS rel|71 ADC idpy|72 ADC idp|73 ADC isry|74 STZ dpx|75 ADC dpx|76 ROR dpx|77 ADC idply
78 SEI imp|79 ADC absy|7A PLY imp|7B TDC imp|7C JMP iabsx|7D ADC absx|7E ROR absx|7F ADC abslx|80 BRA rel|81 STA idpx|82 BRL rell|83 STA sr
84 STY dp|85 STA dp|86 STX dp|87 STA idpl|88 DEY imp|89 BIT imm_m|8A TXA imp|8B PHB imp|8C STY abs|8D STA abs|8E STX abs|8F STA absl
90 BCC rel|91 STA idpy|92 STA idp|93 STA isry|94 STY dpx|95 STA dpx|96 STX dpy|97 STA idply|98 TYA imp|99 STA absy|9A TXS imp|9B TXY imp
9C STZ abs|9D STA absx|9E STZ absx|9F STA abslx|A0 LDY imm_x|A1 LDA idpx|A2 LDX imm_x|A3 LDA sr|A4 LDY dp|A5 LDA dp|A6 LDX dp|A7 LDA idpl
A8 TAY imp|A9 LDA imm_m|AA TAX imp|AB PLB imp|AC LDY abs|AD LDA abs|AE LDX abs|AF LDA absl|B0 BCS rel|B1 LDA idpy|B2 LDA idp|B3 LDA isry
B4 LDY dpx|B5 LDA dpx|B6 LDX dpy|B7 LDA idply|B8 CLV imp|B9 LDA absy|BA TSX imp|BB TYX imp|BC LDY absx|BD LDA absx|BE LDX absy|BF LDA abslx
C0 CPY imm_x|C1 CMP idpx|C2 REP imm8|C3 CMP sr|C4 CPY dp|C5 CMP dp|C6 DEC dp|C7 CMP idpl|C8 INY imp|C9 CMP imm_m|CA DEX imp|CB WAI imp
CC CPY abs|CD CMP abs|CE DEC abs|CF CMP absl|D0 BNE rel|D1 CMP idpy|D2 CMP idp|D3 CMP isry|D4 PEI dp|D5 CMP dpx|D6 DEC dpx|D7 CMP idply
D8 CLD imp|D9 CMP absy|DA PHX imp|DB STP imp|DC JML iabsl|DD CMP absx|DE DEC absx|DF CMP abslx|E0 CPX imm_x|E1 SBC idpx|E2 SEP imm8|E3 SBC sr
E4 CPX dp|E5 SBC dp|E6 INC dp|E7 SBC idpl|E8 INX imp|E9 SBC imm_m|EA NOP imp|EB XBA imp|EC CPX abs|ED SBC abs|EE INC abs|EF SBC absl
F0 BEQ rel|F1 SBC idpy|F2 SBC idp|F3 SBC isry|F4 PEA abs|F5 SBC dpx|F6 INC dpx|F7 SBC idply|F8 SED imp|F9 SBC absy|FA PLX imp|FB XCE imp
FC JSR iabsx|FD SBC absx|FE INC absx|FF SBC abslx
"""
for chunk in T.replace('\n', '|').split('|'):
    chunk = chunk.strip()
    if not chunk: continue
    c, mn, mode = chunk.split()
    op(int(c, 16), mn, mode)

FMT = {'imp': ('', 0), 'acc': ('A', 0), 'imm8': ('#$%02X', 1), 'dp': ('$%02X', 1), 'dpx': ('$%02X,X', 1), 'dpy': ('$%02X,Y', 1),
       'idp': ('($%02X)', 1), 'idpx': ('($%02X,X)', 1), 'idpy': ('($%02X),Y', 1), 'idpl': ('[$%02X]', 1), 'idply': ('[$%02X],Y', 1),
       'abs': ('$%04X', 2), 'absx': ('$%04X,X', 2), 'absy': ('$%04X,Y', 2), 'absl': ('$%06X', 3), 'abslx': ('$%06X,X', 3),
       'iabs': ('($%04X)', 2), 'iabsx': ('($%04X,X)', 2), 'iabsl': ('[$%04X]', 2), 'sr': ('$%02X,S', 1), 'isry': ('($%02X,S),Y', 1),
       'rel': ('', 1), 'rell': ('', 2), 'mv': ('', 2)}


def rom_off(a):
    bank, lo = a >> 16 & 0xFF, a & 0xFFFF
    if bank >= 0xC0: return (bank - 0xC0) << 16 | lo
    if bank >= 0x80: bank -= 0x80
    if bank >= 0x40: return (bank - 0x40) << 16 | lo
    if lo >= 0x8000: return bank << 16 | lo
    return None


def dis(rom, addr, count=40, m=1, x=1, stop_at_rts=False):
    out = []
    pc = addr
    for _ in range(count):
        o = rom_off(pc)
        if o is None or o >= len(rom): break
        b = rom[o]
        mn, mode = OPS[b]
        if mode == 'imm_m': n = 1 if m else 2
        elif mode == 'imm_x': n = 1 if x else 2
        else: n = FMT[mode][1]
        arg = int.from_bytes(rom[o + 1:o + 1 + n], 'little')
        if mode in ('imm_m', 'imm_x'): s = '#$%0*X' % (n * 2, arg)
        elif mode == 'rel': s = '$%04X' % ((pc + 2 + (arg - 256 if arg > 127 else arg)) & 0xFFFF)
        elif mode == 'rell': s = '$%04X' % ((pc + 3 + (arg - 65536 if arg > 32767 else arg)) & 0xFFFF)
        elif mode == 'mv': s = '$%02X,$%02X' % (rom[o + 2], rom[o + 1])
        else: s = FMT[mode][0] % arg if FMT[mode][1] else FMT[mode][0]
        raw = ' '.join('%02X' % v for v in rom[o:o + 1 + n])
        out.append('%02X:%04X  %-12s %s %s' % (pc >> 16, pc & 0xFFFF, raw, mn, s))
        if mn == 'REP': m = 0 if arg & 0x20 else m; x = 0 if arg & 0x10 else x
        if mn == 'SEP': m = 1 if arg & 0x20 else m; x = 1 if arg & 0x10 else x
        pc = (pc & 0xFF0000) | ((pc + 1 + n) & 0xFFFF)
        if stop_at_rts and mn in ('RTS', 'RTL', 'RTI', 'JMP', 'JML', 'BRA', 'BRL'): break
    return out


if __name__ == '__main__':
    rom = open(sys.argv[1], 'rb').read()
    a = int(sys.argv[2], 16)
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    kw = dict(a.split('=') for a in sys.argv[4:])
    for l in dis(rom, a, n, int(kw.get('m', 1)), int(kw.get('x', 1))): print(l)
