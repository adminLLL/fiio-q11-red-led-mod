# -*- coding: utf-8 -*-
"""Q11 (Savitech SA9312L) firmware image helper: format check, trailer
recompute (sum32 + CRC16/XMODEM) and 8051 LJMP-trampoline hook builder.

Read-only w.r.t. the original file: never opens D:/Desktop/*.bin for writing.
All layouts verified against the official 'SA9312L Write EEPROM (MP) Utility
v1.3.0' (Q11固件升级工具.exe) validation code at VA 0x4044D0..0x4046F2.

File layout (0x8010 bytes):
  0x0000..0x0003  "WTC\0"                      (checked by tool)
  0x0004          0x4F                         (checked by tool)
  0x0005..0x000F  11 bytes boot patch for CPU 0x0000..0x000A (NOT checked)
                  CPU 0x0000: LJMP boot stub (0x3D23)
                  CPU 0x0003: LJMP INT0 ISR (0x3A03)
                  CPU 0x0006: init micro-script 01 10 00 00 00
  0x0010..0x7FFF  EEPROM offsets 0x0000..0x7FEF  (mapped at CPU +0x000B)
  0x8000..0x8005  c0 92 12 93 00 00             EEPROM 0x7FF0..0x7FF5 (IC magic)
  0x8006..0x8009  sum32 LE of file[0x0000..0x8005]   EEPROM 0x7FF6..0x7FF9
  0x800A..0x800B  CRC16-XMODEM LE of file[0..0x8005]  EEPROM 0x7FFA..0x7FFB
  0x800C..0x800F  00 00 00 00                   EEPROM 0x7FFC..0x7FFF
"""
import struct

FILE_SIZE = 0x8010
HDR = 0x10
SUM_OFF = 0x8006
CRC_OFF = 0x800A
SUM_END = 0x8006            # covered range is file[0 : 0x8006)
IC_MAGIC = bytes.fromhex("c0921293")
CPU_BIAS = 5                # CPU address = file offset - 5

# safe executable patch area inside the 0x00-filled EEPROM gap
FREE_CPU_START = 0x4017     # = EEPROM 0x400C = file 0x401C
FREE_CPU_END = 0x7FFA       # = EEPROM 0x7FEF = file 0x7FFF (inclusive)
RECOMMEND_CPU_START = 0x4040   # keep >=0x30 bytes away from the 0x4003 record
RECOMMEND_CPU_END = 0x7FE0


def cpu2file(cpu):
    return (cpu + CPU_BIAS) & 0xFFFF


def file2cpu(off):
    return (off - CPU_BIAS) & 0xFFFF


def crc16_xmodem(data, crc=0):
    """CRC-16/XMODEM: poly 0x1021, init 0x0000, MSB first, no reflection, xorout 0.
    Identical to the tool's routine at VA 0x405F30 (table at file 0x40100)."""
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


def sum32(data):
    return sum(data) & 0xFFFFFFFF


def compute_record(buf):
    """expected 12-byte trailer at file 0x8000..0x800B"""
    seg = buf[0:SUM_END]
    return IC_MAGIC + b"\x00\x00" + struct.pack("<I", sum32(seg)) + struct.pack("<H", crc16_xmodem(seg))


def refresh_trailer(buf, recompute_magic=False):
    """recompute sum32/CRC16 after ANY edit; returns bytearray copy.
    Leaves IC magic (0x8000..0x8003) untouched unless recompute_magic."""
    b = bytearray(buf)
    assert len(b) == FILE_SIZE
    if recompute_magic:
        b[0x8000:0x8004] = IC_MAGIC
    rec = compute_record(b)
    b[SUM_OFF:CRC_OFF + 2] = rec[6:12]
    b[0x800C:0x8010] = b"\x00\x00\x00\x00"
    return b


def find_tag(buf, tag):
    i = buf.find(tag)
    return i


def verify(buf, verbose=False):
    """Re-implementation of the checks done by the official tool
    (ValidateFile@0x4044D0 + ParseFw@0x404770). Returns list of problems."""
    probs = []
    if len(buf) != FILE_SIZE:
        probs.append("size != 0x8010 (0x%X)" % len(buf))
        return probs
    if buf[0:4] != b"WTC\x00":
        probs.append("magic != WTC\\0")
    if buf[4] != 0x4F:
        probs.append("file[4] != 0x4F")
    # trailer (tool: "Error! File's IC is different from the Tool." / "Invalid File." / "Invalid File..")
    if buf[0x8000:0x8004] != IC_MAGIC:
        probs.append("IC magic at 0x8000 != c0 92 12 93")
    s = struct.unpack_from("<I", buf, SUM_OFF)[0]
    c = struct.unpack_from("<H", buf, CRC_OFF)[0]
    s2 = sum32(buf[0:SUM_END])
    c2 = crc16_xmodem(buf[0:SUM_END])
    if s != s2:
        probs.append("sum32 mismatch: file=0x%08X computed=0x%08X" % (s, s2))
    if c != c2:
        probs.append("crc16 mismatch: file=0x%04X computed=0x%04X" % (c, c2))
    # tags scanned by ParseFw
    i = find_tag(buf, b"SAFwLTag")
    if i < 0:
        probs.append("SAFwLTag missing")
    i = find_tag(buf, b"SACIdTag")
    if i < 0:
        probs.append("SACIdTag missing")
    else:
        ic = buf[i + 8]
        if ic != 0x27:
            probs.append("SACIdTag IC byte 0x%02X != 0x27" % ic)
    if verbose:
        print("sum32 = 0x%08X  crc16(XMODEM) = 0x%04X" % (s2, c2))
        print("SAFwLTag @ file 0x%04X  SACIdTag @ file 0x%04X (IC byte %s)" % (
            find_tag(buf, b"SAFwLTag"), find_tag(buf, b"SACIdTag"),
            ("0x%02X" % buf[find_tag(buf, b"SACIdTag") + 8]) if find_tag(buf, b"SACIdTag") >= 0 else "-"))
    return probs


def ljmp(cpu_target):
    return bytes([0x02, (cpu_target >> 8) & 0xFF, cpu_target & 0xFF])


def lcall(cpu_target):
    return bytes([0x12, (cpu_target >> 8) & 0xFF, cpu_target & 0xFF])


def make_psw_safe(body, save_dptr=True):
    """wrap 8051 code so ACC/PSW/(DPTR) are preserved (safe inline inside any routine).
    Never uses R0-R7 (only ACC/DPTR), so no register-bank concerns."""
    out = bytearray([0xC0, 0xE0, 0xC0, 0xD0])        # PUSH ACC ; PUSH PSW
    if save_dptr:
        out += bytes([0xC0, 0x82, 0xC0, 0x83])         # PUSH DPL ; PUSH DPH
    out += body
    if save_dptr:
        out += bytes([0xD0, 0x83, 0xD0, 0x82])         # POP DPH ; POP DPL
    out += bytes([0xD0, 0xD0, 0xD0, 0xE0])           # POP PSW ; POP ACC
    return bytes(out)


def add_trampoline(buf, site_cpu, new_cpu, displaced_len, body, save_regs=True):
    """Classic 8051 hook.  Returns (new_buf, info).

    site_cpu      : CPU address of hook site (file off = site_cpu+5)
    new_cpu       : CPU address of free code (0x4017..0x7FFA); must be zero-filled
    displaced_len : number of bytes at site replaced by the 3-byte LJMP (>=3); the
                    overwritten original bytes are re-emitted at new_cpu
    body          : extra 8051 machine code executed between displaced bytes and
                    the jump back. If save_regs, it is wrapped with PUSH/POP ACC,
                    PSW, DPL, DPH (use only ACC/DPTR inside body, no R0-R7).
    After body, execution continues at site_cpu + displaced_len (LJMP back).
    Trampoline layout at new_cpu:
        [orig bytes site..site+displaced_len) ]   (exact copy -> same rel addresses? only
                                                   safe if none of them is PC-relative!)
    NOTE: if the displaced original bytes contain relative jumps/calls, do NOT
    relocate them here; instead choose site where the first bytes are absolute
    or non-branch (typical: MOV/CLR/SETB/PUSH/MOVX/LCALL/LJMP).
    """
    b = bytearray(buf)
    assert len(b) == FILE_SIZE
    site_f = cpu2file(site_cpu)
    new_f = cpu2file(new_cpu)
    assert displaced_len >= 3
    assert FREE_CPU_START <= new_cpu and new_cpu + displaced_len + len(body) + 64 <= FREE_CPU_END + 1, "new code outside free area"
    # free area must be zero-filled (don't clobber leftover records)
    region = b[new_f:new_f + displaced_len + len(body) + 16]
    assert all(x == 0 for x in region), "target free area is not empty at %04X" % new_f
    disp = bytes(b[site_f:site_f + displaced_len])
    code = bytearray(disp)
    if save_regs:
        code += make_psw_safe(bytes(body))
    else:
        code += bytes(body)
    code += ljmp(site_cpu + displaced_len)
    # write new code
    b[new_f:new_f + len(code)] = code
    # write hook: LJMP new_cpu + NOP padding over displaced bytes
    hook = ljmp(new_cpu) + bytes([0x00]) * (displaced_len - 3)
    b[site_f:site_f + displaced_len] = hook
    out = refresh_trailer(b)
    info = {
        "site_cpu": site_cpu, "site_file": site_f,
        "new_cpu": new_cpu, "new_file": new_f,
        "displaced": disp.hex(" "), "new_code": code.hex(" "),
        "hook_bytes": hook.hex(" "),
    }
    return out, info


if __name__ == "__main__":
    import sys, hashlib
    src = sys.argv[1] if len(sys.argv) > 1 else r"D:/Desktop/FiiOQ11_FiiO_V0.13.bin"
    buf = open(src, "rb").read()
    print("file:", src, len(buf), "sha256", hashlib.sha256(buf).hexdigest())
    probs = verify(buf, verbose=True)
    print("verify(original):", "OK (no problems)" if not probs else probs)
    print("trailer @0x8000:", buf[0x8000:0x8010].hex(" "))
    print("computed fresh :", compute_record(buf).hex(" ") + " 00000000")
    b2 = refresh_trailer(buf)
    print("refresh_trailer is no-op on original:", bytes(b2) == buf)
