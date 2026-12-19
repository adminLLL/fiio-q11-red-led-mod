# -*- coding: utf-8 -*-
"""Complete MCS-51 (8051) disassembler used for the FiiO Q11 V0.13 firmware."""
import sys

SFR = {
    0x80: "P0", 0x81: "SP", 0x82: "DPL", 0x83: "DPH", 0x84: "DPL1", 0x85: "DPH1",
    0x86: "DPS", 0x87: "PCON", 0x88: "TCON", 0x89: "TMOD", 0x8A: "TL0", 0x8B: "TL1",
    0x8C: "TH0", 0x8D: "TH1", 0x90: "P1", 0x91: "P1DIR?", 0x98: "SCON", 0x99: "SBUF",
    0x9A: "T2CON", 0x9B: "T2MOD", 0xA0: "P2", 0xA8: "IE", 0xA9: "IE2?", 0xB0: "P3",
    0xB8: "IP", 0xC8: "T2CON?", 0xD0: "PSW", 0xE0: "ACC", 0xF0: "B",
}
BITNAMES = {
    0xD0: ["P", "F1", "OV", "RS0", "RS1", "F0", "AC", "CY"],
    0xE0: ["ACC.0", "ACC.1", "ACC.2", "ACC.3", "ACC.4", "ACC.5", "ACC.6", "ACC.7"],
    0xF0: ["B.0", "B.1", "B.2", "B.3", "B.4", "B.5", "B.6", "B.7"],
    0xA8: ["EX0", "ET0", "EX1", "ET1", "ES", "ET2", "ES2", "EA"],
    0xB8: ["PX0", "PT0", "PX1", "PT1", "PS", "PT2", "PS2", "P4"],
    0x88: ["IT0", "IE0", "IT1", "IE1", "TR0", "TF0", "TR1", "TF1"],
    0x80: ["P0.0", "P0.1", "P0.2", "P0.3", "P0.4", "P0.5", "P0.6", "P0.7"],
    0x90: ["P1.0", "P1.1", "P1.2", "P1.3", "P1.4", "P1.5", "P1.6", "P1.7"],
    0xA0: ["P2.0", "P2.1", "P2.2", "P2.3", "P2.4", "P2.5", "P2.6", "P2.7"],
    0xB0: ["P3.0", "P3.1", "P3.2", "P3.3", "P3.4", "P3.5", "P3.6", "P3.7"],
}


def bitname(b):
    if b < 0x80:
        return f"0x{b:02X}.{b & 7}"
    base = b & 0xF8
    if base in BITNAMES:
        return BITNAMES[base][b & 7]
    return f"0x{b:02X}"


def direct(d):
    return SFR.get(d, f"0x{d:02X}")


ONE = {
    0x00: "NOP", 0x03: "RR A", 0x04: "INC A", 0x13: "RRC A", 0x14: "DEC A",
    0x22: "RET", 0x23: "RL A", 0x32: "RETI", 0x33: "RLC A", 0x73: "JMP @A+DPTR",
    0x83: "MOVC A,@A+PC", 0x84: "DIV AB", 0x93: "MOVC A,@A+DPTR", 0xA3: "INC DPTR",
    0xA4: "MUL AB", 0xC3: "CLR C", 0xC4: "SWAP A", 0xD3: "SETB C", 0xD4: "DA A",
    0xE0: "MOVX A,@DPTR", 0xE4: "CLR A", 0xF0: "MOVX @DPTR,A", 0xF4: "CPL A",
    0xB3: "CPL C",
    0x06: "INC @R0", 0x07: "INC @R1", 0x16: "DEC @R0", 0x17: "DEC @R1",
    0x26: "ADD A,@R0", 0x27: "ADD A,@R1", 0x36: "ADDC A,@R0", 0x37: "ADDC A,@R1",
    0x46: "ORL A,@R0", 0x47: "ORL A,@R1", 0x56: "ANL A,@R0", 0x57: "ANL A,@R1",
    0x66: "XRL A,@R0", 0x67: "XRL A,@R1", 0x96: "SUBB A,@R0", 0x97: "SUBB A,@R1",
    0xE6: "MOV A,@R0", 0xE7: "MOV A,@R1", 0xF6: "MOV @R0,A", 0xF7: "MOV @R1,A",
    0xC6: "XCH A,@R0", 0xC7: "XCH A,@R1", 0xD6: "XCHD A,@R0", 0xD7: "XCHD A,@R1",
    0xE2: "MOVX A,@R0", 0xE3: "MOVX A,@R1", 0xF2: "MOVX @R0,A", 0xF3: "MOVX @R1,A",
}


def disasm(code, pc):
    """Return (length, text, kind, target). kind: l/sj/cj/lj/aj/lc/ac/j/err"""
    if pc >= len(code):
        return (1, "???", "err", None)
    op = code[pc]
    b1 = code[pc + 1] if pc + 1 < len(code) else 0
    b2 = code[pc + 2] if pc + 2 < len(code) else 0
    w = (b1 << 8) | b2
    srel = b1 - 256 if b1 >= 128 else b1

    if op in ONE:
        return (1, ONE[op], "j" if op == 0x73 else "l", None)
    if op == 0xA5:
        return (1, "DB 0xA5", "l", None)
    if (op & 0x1F) == 0x01:  # AJMP
        tgt = ((pc + 2) & 0xF800) | ((op & 0xE0) << 3) | b1
        return (2, f"AJMP 0x{tgt:04X}", "aj", tgt)
    if (op & 0x1F) == 0x11:  # ACALL
        tgt = ((pc + 2) & 0xF800) | ((op & 0xE0) << 3) | b1
        return (2, f"ACALL 0x{tgt:04X}", "ac", tgt)
    if op == 0x02:
        return (3, f"LJMP 0x{w:04X}", "lj", w)
    if op == 0x12:
        return (3, f"LCALL 0x{w:04X}", "lc", w)
    if op == 0x90:
        return (3, f"MOV DPTR,#0x{w:04X}", "l", None)
    if op == 0x75:
        return (3, f"MOV {direct(b1)},#0x{b2:02X}", "l", None)
    if op == 0x85:
        return (3, f"MOV {direct(b2)},{direct(b1)}", "l", None)
    if op in (0x10, 0x20, 0x30):
        m = {0x10: "JBC", 0x20: "JB", 0x30: "JNB"}[op]
        r = b2 - 256 if b2 >= 128 else b2
        tgt = (pc + 3 + r) & 0xFFFF
        return (3, f"{m} {bitname(b1)},0x{tgt:04X}", "cj", tgt)
    if op in (0x43, 0x53, 0x63):
        m = {0x43: "ORL", 0x53: "ANL", 0x63: "XRL"}[op]
        return (3, f"{m} {direct(b1)},#0x{b2:02X}", "l", None)
    if op == 0xB4:
        r = b2 - 256 if b2 >= 128 else b2
        tgt = (pc + 3 + r) & 0xFFFF
        return (3, f"CJNE A,#0x{b1:02X},0x{tgt:04X}", "cj", tgt)
    if op == 0xB5:
        r = b2 - 256 if b2 >= 128 else b2
        tgt = (pc + 3 + r) & 0xFFFF
        return (3, f"CJNE A,{direct(b1)},0x{tgt:04X}", "cj", tgt)
    if op in (0xB6, 0xB7):
        r = b2 - 256 if b2 >= 128 else b2
        tgt = (pc + 3 + r) & 0xFFFF
        return (3, f"CJNE {'@R0' if op==0xB6 else '@R1'},#0x{b1:02X},0x{tgt:04X}", "cj", tgt)
    if 0xB8 <= op <= 0xBF:
        r = b2 - 256 if b2 >= 128 else b2
        tgt = (pc + 3 + r) & 0xFFFF
        return (3, f"CJNE R{op-0xB8},#0x{b1:02X},0x{tgt:04X}", "cj", tgt)
    if op == 0xD5:
        r = b2 - 256 if b2 >= 128 else b2
        tgt = (pc + 3 + r) & 0xFFFF
        return (3, f"DJNZ {direct(b1)},0x{tgt:04X}", "cj", tgt)
    if op in (0x72, 0xA2):
        m = {0x72: "ORL C,", 0xA2: "MOV C,"}[op]
        return (2, f"{m}{bitname(b1)}", "l", None)
    if op == 0x82:
        return (2, f"ANL C,{bitname(b1)}", "l", None)
    if op == 0xB0:
        return (2, f"ANL C,/{bitname(b1)}", "l", None)
    if op == 0x92:
        return (2, f"MOV {bitname(b1)},C", "l", None)
    if op in (0xB2, 0xC2, 0xD2):
        m = {0xB2: "CPL", 0xC2: "CLR", 0xD2: "SETB"}[op]
        return (2, f"{m} {bitname(b1)}", "l", None)
    if op == 0x80:
        tgt = (pc + 2 + srel) & 0xFFFF
        return (2, f"SJMP 0x{tgt:04X}", "sj", tgt)
    if op in (0x40, 0x50, 0x60, 0x70):
        m = {0x40: "JC", 0x50: "JNC", 0x60: "JZ", 0x70: "JNZ"}[op]
        tgt = (pc + 2 + srel) & 0xFFFF
        return (2, f"{m} 0x{tgt:04X}", "cj", tgt)
    if 0xD8 <= op <= 0xDF:
        tgt = (pc + 2 + srel) & 0xFFFF
        return (2, f"DJNZ R{op-0xD8},0x{tgt:04X}", "cj", tgt)
    if op == 0x74:
        return (2, f"MOV A,#0x{b1:02X}", "l", None)
    if 0x78 <= op <= 0x7F:
        return (2, f"MOV R{op-0x78},#0x{b1:02X}", "l", None)
    if op in (0x76, 0x77):
        return (2, f"MOV {'@R0' if op==0x76 else '@R1'},#0x{b1:02X}", "l", None)
    if op in (0x24, 0x34, 0x44, 0x54, 0x64, 0x94):
        m = {0x24: "ADD", 0x34: "ADDC", 0x44: "ORL", 0x54: "ANL", 0x64: "XRL", 0x94: "SUBB"}[op]
        return (2, f"{m} A,#0x{b1:02X}", "l", None)
    if op in (0x25, 0x35, 0x45, 0x55, 0x65, 0x95):
        m = {0x25: "ADD", 0x35: "ADDC", 0x45: "ORL", 0x55: "ANL", 0x65: "XRL", 0x95: "SUBB"}[op]
        return (2, f"{m} A,{direct(b1)}", "l", None)
    if op == 0x05:
        return (2, f"INC {direct(b1)}", "l", None)
    if op == 0x15:
        return (2, f"DEC {direct(b1)}", "l", None)
    if op in (0x42, 0x52, 0x62):
        m = {0x42: "ORL", 0x52: "ANL", 0x62: "XRL"}[op]
        return (2, f"{m} {direct(b1)},A", "l", None)
    if op in (0x86, 0x87):
        return (2, f"MOV {direct(b1)},{'@R0' if op==0x86 else '@R1'}", "l", None)
    if 0x88 <= op <= 0x8F:
        return (2, f"MOV {direct(b1)},R{op-0x88}", "l", None)
    if op in (0xA6, 0xA7):
        return (2, f"MOV {'@R0' if op==0xA6 else '@R1'},{direct(b1)}", "l", None)
    if 0xA8 <= op <= 0xAF:
        return (2, f"MOV R{op-0xA8},{direct(b1)}", "l", None)
    if op == 0xC0:
        return (2, f"PUSH {direct(b1)}", "l", None)
    if op == 0xD0:
        return (2, f"POP {direct(b1)}", "l", None)
    if op == 0xC5:
        return (2, f"XCH A,{direct(b1)}", "l", None)
    if op == 0xE5:
        return (2, f"MOV A,{direct(b1)}", "l", None)
    if op == 0xF5:
        return (2, f"MOV {direct(b1)},A", "l", None)
    if 0x08 <= op <= 0x0F:
        return (1, f"INC R{op-0x08}", "l", None)
    if 0x18 <= op <= 0x1F:
        return (1, f"DEC R{op-0x18}", "l", None)
    if 0x28 <= op <= 0x2F:
        return (1, f"ADD A,R{op-0x28}", "l", None)
    if 0x38 <= op <= 0x3F:
        return (1, f"ADDC A,R{op-0x38}", "l", None)
    if 0x48 <= op <= 0x4F:
        return (1, f"ORL A,R{op-0x48}", "l", None)
    if 0x58 <= op <= 0x5F:
        return (1, f"ANL A,R{op-0x58}", "l", None)
    if 0x68 <= op <= 0x6F:
        return (1, f"XRL A,R{op-0x68}", "l", None)
    if 0x98 <= op <= 0x9F:
        return (1, f"SUBB A,R{op-0x98}", "l", None)
    if 0xC8 <= op <= 0xCF:
        return (1, f"XCH A,R{op-0xC8}", "l", None)
    if 0xE8 <= op <= 0xEF:
        return (1, f"MOV A,R{op-0xE8}", "l", None)
    if 0xF8 <= op <= 0xFF:
        return (1, f"MOV R{op-0xF8},A", "l", None)
    return (1, f"DB 0x{op:02X}", "l", None)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else r"D:/Desktop/FiiOQ11_FiiO_V0.13.bin"
    data = open(path, "rb").read()
    if len(sys.argv) > 2 and sys.argv[2] == "range":
        s = int(sys.argv[3], 0); e = int(sys.argv[4], 0)
        pc = s
        while pc < e:
            n, t, k, tg = disasm(data, pc)
            print(f"{pc:04X}: {data[pc:pc+n].hex(' '):<10} {t}")
            pc += n
        return
    print("usage: range start end")


if __name__ == "__main__":
    main()
