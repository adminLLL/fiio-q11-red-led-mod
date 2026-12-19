# -*- coding: utf-8 -*-
"""Build the final 'always red ambient LED' Q11 V0.13 firmware variants.

Patches (all offsets are FILE offsets; CPU address = file - 5):
  1) 0x0058..0x0060  init triple (1E,1E,0E)->(0E,1E,1E)  [53% red] (or 00,1E,1E for max)
  2) 0x0E33          JNB 0x38.0,0x0E96 -> LJMP 0x403B (stub1 @ file 0x4040)
  3) 0x0209          MOV DPTR,#0xD0C9  -> LJMP 0x405F (stub2 @ file 0x4064)
Stub1 replaces the whole LED update routine: if 0x38.0 set, clear it, write
(R,G,B) = (R_VAL, 1E, 1E), then replicate original exit actions unless
0x3D.5 or 0x3A.2 is set (exactly like the original four T1-T4 paths).
Stub2 replaces the power-on direct write of (1E,1E,1E) with red, then jumps
back to file 0x0275.
Trailer (sum32 + CRC16/XMODEM over file[0..0x8005]) is recomputed so the
official 'SA9312L Write EEPROM (MP) Utility' accepts the file.
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import q11_patchkit as pk  # noqa: E402
from dis51 import disasm  # noqa: E402

# Base firmware (official V0.13) is NOT redistributed here. Point Q11_ORIG at your
# own copy (or put it at ../original/FiiOQ11_FiiO_V0.13.bin).
SRC = os.environ.get("Q11_ORIG") or os.path.join(REPO, "original", "FiiOQ11_FiiO_V0.13.bin")
ORIG_SHA256 = "643663eae29e6d8a648d7fc90b42852cdee954ea7fe450d94e5d3da8358d041d"
OUT_STD = os.path.join(REPO, "firmware", "Q11_V0.13_LO_RED.bin")
OUT_MAX = os.path.join(REPO, "firmware", "Q11_V0.13_LO_RED_MAX.bin")


def build(red_val):
    assert red_val in (0x0E, 0x00)
    b = bytearray(open(SRC, "rb").read())
    assert len(b) == 0x8010 and pk.verify(b) == []

    # --- 1) power-on init triple ---
    old = bytes.fromhex("74 1e f0 a3 f0 a3 74 0e f0")
    new = bytes([0x74, red_val, 0xF0, 0xA3, 0x74, 0x1E, 0xF0, 0xA3, 0xF0])
    assert b[0x0058:0x0061] == old
    b[0x0058:0x0061] = new

    # --- 2) hook LED routine entry ---
    assert b[0x0E33:0x0E36] == bytes.fromhex("30 38 60")
    b[0x0E33:0x0E36] = pk.ljmp(0x403B)  # -> file 0x4040

    # --- 3) hook power-on direct write at 0x0209 ---
    assert b[0x0209:0x020C] == bytes.fromhex("90 d0 c9")
    b[0x0209:0x020C] = pk.ljmp(0x405F)  # -> file 0x4064

    # --- stub1 @ file 0x4040 (CPU 0x403B), 32 bytes ---
    stub1 = bytes([
        0x30, 0x38, 0x1C,        # 4040 JNB 0x38,0x405F  (no update -> skip)
        0xC2, 0x38,              # 4043 CLR 0x38
        0x90, 0xD0, 0xC9,        # 4045 MOV DPTR,#0xD0C9
        0x74, red_val, 0xF0,     # 4048 MOV A,#red_val ; MOVX @DPTR,A   (R)
        0xA3,                    # 404B INC DPTR
        0x74, 0x1E, 0xF0,        # 404C MOV A,#0x1E ; MOVX @DPTR,A       (G off)
        0xA3, 0xF0,              # 404F INC DPTR ; MOVX @DPTR,A           (B off)
        0x20, 0x3D, 0x0B,        # 4051 JB 0x3D,0x405F  (T1 path skipped exit actions)
        0x20, 0x3A, 0x08,        # 4054 JB 0x3A,0x405F  (T2 path skipped exit actions)
        0x78, 0xDD,              # 4057 MOV R0,#0xDD
        0xE4, 0xF6,              # 4059 CLR A ; MOV @R0,A
        0xD2, 0x39,              # 405B SETB 0x39
        0xD2, 0x34,              # 405D SETB 0x34
        0x02, 0x0E, 0x91,        # 405F LJMP 0x0E91 (CPU) -> file 0x0E96
    ])
    assert len(stub1) == 0x22
    assert all(x == 0 for x in b[0x4040:0x4040 + len(stub1)])
    b[0x4040:0x4040 + len(stub1)] = stub1

    # --- stub2 @ file 0x4064 (CPU 0x405F), 15 bytes ---
    stub2 = bytes([
        0x90, 0xD0, 0xC9,        # 4064 MOV DPTR,#0xD0C9
        0x74, red_val, 0xF0,     # 4067 MOV A,#red_val ; MOVX @DPTR,A   (R)
        0xA3,                    # 406A INC DPTR
        0x74, 0x1E, 0xF0,        # 406B MOV A,#0x1E ; MOVX @DPTR,A       (G off)
        0xA3, 0xF0,              # 406E INC DPTR ; MOVX @DPTR,A           (B off)
        0x02, 0x02, 0x70,        # 4070 LJMP 0x0270 (CPU) -> file 0x0275
    ])
    assert len(stub2) == 0x0F
    assert all(x == 0 for x in b[0x4064:0x4064 + len(stub2)])
    b[0x4064:0x4064 + len(stub2)] = stub2

    # --- recompute official tool trailer ---
    out = pk.refresh_trailer(b)
    probs = pk.verify(out)
    assert not probs, probs
    return bytes(out)


def show_code(buf, start, n):
    pc = start
    end = start + n
    while pc < end:
        ln, text, kind, tgt = disasm(buf, pc)
        print(f"  {pc:04X}: {buf[pc:pc+ln].hex(' '):<12} {text}")
        pc += ln


def main():
    orig = open(SRC, "rb").read()
    got = hashlib.sha256(orig).hexdigest()
    print("base firmware:", SRC, "\n  sha256:", got)
    assert got == ORIG_SHA256, "base firmware is not official FiiO Q11 V0.13"
    print("  verify(original):", pk.verify(orig) or "OK")
    for label, val, path in (("red53", 0x0E, OUT_STD), ("red100", 0x00, OUT_MAX)):
        out = build(val)
        open(path, "wb").write(out)
        diffs = [i for i in range(len(orig)) if orig[i] != out[i]]
        # allowed diff ranges
        ok = all(
            0x0058 <= i < 0x0061 or 0x0209 <= i < 0x020C or 0x0E33 <= i < 0x0E36
            or 0x4040 <= i < 0x4062 or 0x4064 <= i < 0x4074 or 0x8006 <= i < 0x800C
            for i in diffs)
        print(f"\n== {label} -> {path}")
        print("  size:", len(out), "sha256:", hashlib.sha256(out).hexdigest())
        print("  diff bytes:", len(diffs), "all in allowed ranges:", ok)
        print("  trailer:", out[0x8000:0x8010].hex(" "))
        print("  verify(patched):", pk.verify(out, verbose=True) or "OK")
        print("  patched bytes @0x0058:", out[0x0058:0x0066].hex(" "))
        print("  patched bytes @0x0209:", out[0x0209:0x020C].hex(" "), " @0x0E33:", out[0x0E33:0x0E36].hex(" "))
        print("  stub1 disasm (file 0x4040, 34 bytes):")
        show_code(out, 0x4040, 32)
        print("  stub2 disasm (file 0x4064, 15 bytes):")
        show_code(out, 0x4064, 15)
        # untouched safety anchors
        assert out[0x2947:0x295F] == orig[0x2947:0x295F], "SAVfyTag changed!"
        assert out[0x4008:0x4020] == orig[0x4008:0x4020], "residual record changed!"
        assert out[0:0x10] == orig[0:0x10], "header changed!"


if __name__ == "__main__":
    main()
