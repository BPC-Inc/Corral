#!/usr/bin/env python3
"""Build CORRAL for the TRS-80 Model I.

Generates tables.inc and strings.inc, assembles corral.asm with pasmo,
then writes:
  CORRAL.CMD  - DOS load module (TRSDOS / LDOS / NEWDOS: run with CORRAL)
  corral.cas  - Level II SYSTEM tape (SYSTEM, CORRAL, then /)
  corral.bin  - raw image loaded at 5200h
"""
import subprocess, sys, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)

VIDEO = 0x3C00
ORG = 0x5200

# ---------------------------------------------------------------- tables
tab = [0] * 256
for y in range(48):
    addr = VIDEO + (y // 3) * 64
    tab[y] = addr & 0xFF
    tab[64 + y] = addr >> 8
    tab[128 + y] = 1 << ((y % 3) * 2)
# spare bytes in the table page: high-score file data and the score table
def put(off, data):
    assert all(b == 0 for b in tab[off:off + len(data)]), off
    tab[off:off + len(data)] = data
put(48, b"CRL1")                                  # hssig (dosflag, savesp = 0)
put(112, b"CORRAL/HI\r")                         # fname
hs_default = [("TEX", 5000), ("SAL", 4000), ("JED", 3000), ("MAE", 2000), ("GUS", 1000)]
put(176, b"".join(n.encode() + v.to_bytes(3, "little") for n, v in hs_default))
diskerr = b"DISK ERROR - SCORES NOT SAVED\0"
assert 208 + len(diskerr) <= 256
put(208, diskerr)
with open("tables.inc", "w") as f:
    for i in range(0, 256, 16):
        f.write("          db " + ",".join("%03Xh" % b for b in tab[i:i + 16]) + "\n")

# --------------------------------------------------------------- strings
def asmstr(s):
    """Text for prints: a run of 3+ spaces packs into one byte (01h-1Fh)."""
    assert all(32 <= ord(c) < 96 for c in s), s   # Model I has no lower case
    parts = re.split(r"( {3,31})", s)
    out = []
    for p in parts:
        if not p:
            continue
        if p.startswith("   ") and p.strip() == "":
            out.append(str(len(p)))
        elif '"' in p:
            out += [str(ord(c)) for c in p]
        else:
            out.append('"' + p + '"')
    return ",".join(out)

import splash

# a row of post-and-rail fence in block graphics: post + two rails
POST, RAIL = 0x80 | 0b110111, 0x80 | 0b110011
fence = [POST if i % 4 == 0 else RAIL for i in range(63)] + [POST]


def centred(row, s):
    assert len(s) <= 64, s
    return row, (64 - len(s)) // 2, s


how_lines = [centred(*x) for x in [
    (1,  "HOW TO PLAY"),
    (3,  "YOU OWN THE LIT LAND AROUND THE EDGE OF A DARK PRAIRIE."),
    (4,  "HOLD AN ARROW KEY TO RIDE OUT AND STRING A FENCE, THEN GET"),
    (5,  "BACK TO YOUR LAND. EVERY PATCH WITH NO SPARK IN IT IS YOURS."),
    (7,  "OUT ON THE PRAIRIE YOU CAN TURN BUT NOT BACK UP. STAND STILL"),
    (8,  "AND THE FUSE LIGHTS - IT BURNS ALONG YOUR FENCE TOWARD YOU."),
    (10, "A SPARK THAT TOUCHES YOUR FENCE COSTS A LIFE. SO DOES CROSSING"),
    (11, "IT. FROM LEVEL 2, RUSTLERS PROWL YOUR LAND - KEEP AWAY!"),
    (12, "CLAIM 75% OF THE PRAIRIE TO WIN THE LEVEL."),
    (13, "IN PLAY: P PAUSES, H SHOWS THIS PAGE, S SOUND, BREAK QUITS"),
    (15, "PRESS ENTER TO START"),
]]
hs_lines = [centred(2, "T O P   H A N D S")]
newhand_lines = [centred(11, "A NEW TOP HAND! TYPE YOUR INITIALS, THEN PRESS ENTER."),
                 centred(12, "(LEFT ARROW ERASES)")]
status = "SCORE 0000000    LEVEL 00    LIVES 00    CLAIMED 00% (NEED 75%)"
assert status.index("0000000") == 6
assert status.index("LEVEL 00") + 6 == 23
assert status.index("LIVES 00") + 6 == 35
assert status.index("D 00%") + 2 == 49

msgs = {
    "msg_level":    "      LEVEL 00      ",
    "msg_cleared":  "   LEVEL CLEARED!   ",
    "msg_gameover": "     GAME  OVER     ",
    "msg_start":    "PRESS ENTER TO START",
    "msg_paused":   "PAUSED - P TO RESUME",
    "msg_sndoff":   "     SOUND OFF      ",
    "msg_sndon":    "     SOUND ON       ",
}
short_msgs = {   # row 13 at column 17, under the score table
    "msg_ask":   " SAVE SCORES TO DISK? (Y/N)",
    "msg_saved": "   TOP HANDS SAVED TO DISK",
}


def plist(f, label, lines, extra=()):
    f.write("%s:\n" % label)
    for row, col, s in lines:
        f.write("          dw VIDEO+%d\n          db %s,0\n" % (row * 64 + col, asmstr(s)))
    for row in extra:
        f.write("          dw VIDEO+%d\n          db %s,0\n" % (row * 64, ",".join(str(b) for b in fence)))
    f.write("          dw 0\n")


with open("strings.inc", "w") as f:
    plist(f, "howtext", how_lines, extra=(0, 14))
    plist(f, "hstext", hs_lines, extra=(0, 14))
    plist(f, "newhandtext", newhand_lines)
    f.write("stattext: db %s,0\n" % asmstr(status))
    back = "PRESS H OR ENTER TO GO BACK TO THE GAME"
    f.write("msg_helpback: db %s,0\n" % asmstr(back.center(64)[:64]))
    for k, v in msgs.items():
        assert len(v) == 20, k
        f.write("%s: db %s,0\n" % (k, asmstr(v)))
    for k, v in short_msgs.items():
        assert len(v) <= 64 - 17, k
        f.write("%s: db %s,0\n" % (k, asmstr(v)))

packed = splash.rle(splash.make_screen())
with open("splash.inc", "w") as f:
    for i in range(0, len(packed), 16):
        f.write("          db " + ",".join("%03Xh" % b for b in packed[i:i + 16]) + "\n")

# -------------------------------------------------------------- assemble
r = subprocess.run(["pasmo", "-v", "corral.asm", "corral.bin", "corral.sym"],
                   capture_output=True, text=True)
if r.returncode:
    print(r.stdout, r.stderr)
    sys.exit(1)
img = open("corral.bin", "rb").read()
syms = {}
for line in open("corral.sym"):
    m = re.match(r"(\w+)\s+EQU\s+0([0-9A-F]+)H", line)
    if m:
        syms[m.group(1).lower()] = int(m.group(2), 16)
entry = syms["start"]             # tape: no disk access
dosentry = syms["dosentry"]       # CMD: under DOS, scores go to disk
end = ORG + len(img)
print("code %04X-%04X (%d bytes), entry %04X (CMD %04X)" % (ORG, end - 1, len(img), entry, dosentry))
assert end <= 0x6800, "code runs into the playfield map"
assert syms["sparkg"] & 0xFF <= 0xFC, "spark glyph table crosses a page"

# ------------------------------------------------------------- CMD file
cmd = bytearray()
# (no module-name record: plain load records + transfer address)
for i in range(0, len(img), 252):
    chunk = img[i:i + 252]
    a = ORG + i
    cmd += bytes([0x01, len(chunk) + 2, a & 0xFF, a >> 8]) + chunk
cmd += bytes([0x02, 0x02, dosentry & 0xFF, dosentry >> 8])
open("CORRAL.CMD", "wb").write(cmd)

# ------------------------------------------------------ SYSTEM tape (CAS)
cas = bytearray(b"\x00" * 255) + b"\xA5" + b"\x55" + b"CORRAL"
for i in range(0, len(img), 256):
    chunk = img[i:i + 256]
    a = ORG + i
    cas += bytes([0x3C, len(chunk) & 0xFF, a & 0xFF, a >> 8]) + chunk
    cas.append(((a & 0xFF) + (a >> 8) + sum(chunk)) & 0xFF)
cas += bytes([0x78, entry & 0xFF, entry >> 8])
open("corral.cas", "wb").write(cas)
print("wrote CORRAL.CMD (%d bytes), corral.cas (%d bytes)" % (len(cmd), len(cas)))

# ------------------------------------------------------- data disk image
subprocess.run([sys.executable, "mkdisk.py"], check=True)
