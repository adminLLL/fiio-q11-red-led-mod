# -*- coding: utf-8 -*-
"""Emulate the patched LED stubs on the final signed images (sanity check)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import q11_patchkit as pk  # noqa: E402

REPO = os.path.dirname(HERE)
BINS = [
    (os.path.join(REPO, "firmware", "Q11_V0.13_LO_RED.bin"), 0x0E),
    (os.path.join(REPO, "firmware", "Q11_V0.13_LO_RED_MAX.bin"), 0x00),
]


def run(buf, start, bits, ram, stop, max_steps=200):
    pc = start
    A = DPTR = R0 = 0
    bits = dict(bits)
    ram = dict(ram)
    writes = {}
    steps = 0
    while pc != stop:
        steps += 1
        assert steps < max_steps, "stub did not reach stop address"
        op = buf[pc]
        if op == 0x02:  # LJMP cpu
            pc = ((buf[pc + 1] << 8) | buf[pc + 2]) + 5
        elif op == 0x30:  # JNB bit,rel
            rel = buf[pc + 2] - 256 if buf[pc + 2] >= 128 else buf[pc + 2]
            pc = (pc + 3 + rel) if not bits.get(buf[pc + 1], 0) else pc + 3
        elif op == 0x20:  # JB bit,rel
            rel = buf[pc + 2] - 256 if buf[pc + 2] >= 128 else buf[pc + 2]
            pc = (pc + 3 + rel) if bits.get(buf[pc + 1], 0) else pc + 3
        elif op == 0xC2:
            bits[buf[pc + 1]] = 0; pc += 2
        elif op == 0xD2:
            bits[buf[pc + 1]] = 1; pc += 2
        elif op == 0x90:
            DPTR = (buf[pc + 1] << 8) | buf[pc + 2]; pc += 3
        elif op == 0x74:
            A = buf[pc + 1]; pc += 2
        elif op == 0xE4:
            A = 0; pc += 1
        elif op == 0xF0:
            writes[DPTR] = A; pc += 1
        elif op == 0xA3:
            DPTR = (DPTR + 1) & 0xFFFF; pc += 1
        elif op == 0x78:
            R0 = buf[pc + 1]; pc += 2
        elif op == 0xF6:
            ram[R0] = A; pc += 1
        else:
            raise RuntimeError(f"unhandled opcode {op:02X} at file 0x{pc:04X}")
    return writes, bits, ram


def main():
    for path, red in BINS:
        buf = open(path, "rb").read()
        assert not pk.verify(buf), "official-tool verify failed"
        # ---- stub1: all 8 combinations of (0x38.0, 0x3D.5, 0x3A.2) ----
        for f38 in (0, 1):
            for f3d in (0, 1):
                for f3a in (0, 1):
                    bits0 = {0x38: f38, 0x3D: f3d, 0x3A: f3a, 0x39: 0, 0x34: 0}
                    w, bits, ram = run(buf, 0x4040, bits0, {0xDD: 0x55}, 0x0E96)
                    assert bits[0x3D] == f3d and bits[0x3A] == f3a
                    if not f38:
                        assert w == {} and bits[0x39] == 0 and bits[0x34] == 0 and ram[0xDD] == 0x55
                    else:
                        assert bits[0x38] == 0
                        assert w == {0xD0C9: red, 0xD0CA: 0x1E, 0xD0CB: 0x1E}, w
                        if f3d or f3a:
                            assert bits[0x39] == 0 and bits[0x34] == 0 and ram[0xDD] == 0x55
                        else:
                            assert bits[0x39] == 1 and bits[0x34] == 1 and ram[0xDD] == 0
        # ---- stub2: power-on direct write path ----
        w, bits, ram = run(buf, 0x4064, {0x3D: 1, 0x38: 1}, {0xDD: 0x55}, 0x0275)
        assert w == {0xD0C9: red, 0xD0CA: 0x1E, 0xD0CB: 0x1E}, w
        # ---- init bytes ----
        assert buf[0x0058:0x0061] == bytes([0x74, red, 0xF0, 0xA3, 0x74, 0x1E, 0xF0, 0xA3, 0xF0])
        # ---- all other LED triple write sites are unreachable or neutralised ----
        assert buf[0x0E33:0x0E36] == bytes.fromhex("02 40 3b")
        assert buf[0x0209:0x020C] == bytes.fromhex("02 40 5f")
        print(f"OK {os.path.basename(path)}: red=0x{red:02X}, all branch cases passed")


if __name__ == "__main__":
    main()
