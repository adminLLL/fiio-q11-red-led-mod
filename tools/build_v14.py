# -*- coding: utf-8 -*-
"""Build V0.14-versioned test images (red-LED mod + stock control), signed.

Why: on some PCs the official Q11 upgrade tool freezes right after clicking
"Write EEPROM" before anything is written. One experiment is bumping
bcdDevice 0.13 -> 0.14 in both USB device descriptors and the two SAFwLTag
version fields. (Code-level review of the official tool found no version
comparison, so this is an experiment, not a confirmed fix.)

Usage:
    Q11_ORIG=/path/to/FiiOQ11_FiiO_V0.13.bin python tools/build_v14.py
Outputs:
    firmware/Q11_V0.14_LO_RED.bin        (red LED mod + bcdDevice 0x0014)
    firmware/Q11_V0.14_STOCK_TEST.bin    (stock V0.13 + bcdDevice 0x0014 only)
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import q11_patchkit as pk  # noqa: E402
import build_final_patch as B  # noqa: E402

ROOT = B.REPO
VER_OFFS = (0x2017, 0x201F, 0x204F, 0x2243)  # SAFwLTag x2 + HS/FS bcdDevice


def bump_v14(buf):
    b = bytearray(buf)
    for off in VER_OFFS:
        assert b[off:off + 2] == b"\x13\x00", (hex(off), b[off:off + 2].hex())
        b[off:off + 2] = b"\x14\x00"
    out = pk.refresh_trailer(b)
    assert pk.verify(out) == [], pk.verify(out)
    return bytes(out)


def main():
    orig = open(B.SRC, "rb").read()
    assert hashlib.sha256(orig).hexdigest() == B.ORIG_SHA256, "base firmware is not official V0.13"
    red = bump_v14(B.build(0x0E))
    stock = bump_v14(orig)
    out_red = os.path.join(ROOT, "firmware", "Q11_V0.14_LO_RED.bin")
    out_stock = os.path.join(ROOT, "firmware", "Q11_V0.14_STOCK_TEST.bin")
    open(out_red, "wb").write(red)
    open(out_stock, "wb").write(stock)
    for name, data in (("Q11_V0.14_LO_RED.bin", red), ("Q11_V0.14_STOCK_TEST.bin", stock)):
        diffs = sum(1 for a, b in zip(orig, data) if a != b)
        print(name, "size", len(data), "diff_vs_orig", diffs, "sha256", hashlib.sha256(data).hexdigest())
        print("  verify:", pk.verify(data) or "OK",
              "| bcdDevice HS/FS: 0x%04X / 0x%04X" % (
                  int.from_bytes(data[0x204F:0x2051], "little"),
                  int.from_bytes(data[0x2243:0x2245], "little")),
              "| SAFwLTag ver fields:", data[0x2017:0x2019].hex(), data[0x201F:0x2021].hex())


if __name__ == "__main__":
    main()
