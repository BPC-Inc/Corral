#!/usr/bin/env python3
"""Make corral.dsk: a Model I data disk (JV1: 35 tracks x 10 sectors x 256
bytes, single sided, single density) holding CORRAL/CMD and CORRAL/HI, the
high-score file, so the scores are saved on this disk rather than drive 0.

Layout follows TRSDOS 2.3 / LDOS 5 conventions:
  track 0 sector 0  boot sector: 00 FE 11 (byte 2 = directory track), then a
                    small program that explains this is not a system disk
  track 17          sector 0 GAT, sector 1 HIT, sectors 2-9 directory
                    (32-byte entries, 8 per sector; slots 0-1 of each of the
                    first 8 sectors are reserved for system files)
  granule = 5 sectors, 2 granules per track
"""
import subprocess, os, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
TRACKS, SECTORS, SSIZE, DIRTRK = 35, 10, 256, 17
SPG = 5                                    # sectors per granule
BLANK_PW = bytes([0x96, 0x42])             # hash of a blank password
MASTER_PW = bytes([0xE0, 0x42])            # hash of "PASSWORD"

disk = bytearray(TRACKS * SECTORS * SSIZE)


def sector(t, s):
    o = (t * SECTORS + s) * SSIZE
    return memoryview(disk)[o:o + SSIZE]


def fhash(name11):
    """TRSDOS/LDOS filename hash for the HIT."""
    c = 0
    for ch in name11:
        c ^= ch
        c = ((c << 1) | (c >> 7)) & 0xFF
    return c or 1


def name11(name, ext):
    return name.ljust(8).encode() + ext.ljust(3).encode()


# ---------------------------------------------------------- boot sector
boot_src = """
          org 4200h
          nop                   ; 00 FE 11: byte 2 is the directory track
          cp 11h
          di
          ld hl,3C00h
          ld de,3C01h
          ld bc,1023
          ld (hl),' '
          ldir
          ld hl,msg1
          ld de,3C00h+6*64+%d
          call pr
          ld hl,msg2
          ld de,3C00h+8*64+%d
          call pr
          ld hl,msg3
          ld de,3C00h+9*64+%d
          call pr
stop:     jr stop
pr:       ld a,(hl)
          or a
          ret z
          ld (de),a
          inc hl
          inc de
          jr pr
msg1:     db "%s",0
msg2:     db "%s",0
msg3:     db "%s",0
"""
m1 = "CORRAL GAME DISK - THIS IS NOT A SYSTEM DISK"
m2 = "BOOT A DOS DISK IN DRIVE 0, PUT THIS DISK IN"
m3 = "DRIVE 1, THEN TYPE CORRAL AT THE DOS PROMPT."
src = boot_src % ((64 - len(m1)) // 2, (64 - len(m2)) // 2, (64 - len(m3)) // 2, m1, m2, m3)
open("boot.asm", "w").write(src)
r = subprocess.run(["pasmo", "boot.asm", "boot.bin"], capture_output=True, text=True)
if r.returncode:
    sys.exit(r.stdout + r.stderr)
bootbin = open("boot.bin", "rb").read()
os.remove("boot.asm"); os.remove("boot.bin")
assert bootbin[:3] == b"\x00\xFE\x11" and len(bootbin) <= SSIZE
sector(0, 0)[:len(bootbin)] = bootbin

# ---------------------------------------------------------------- files
cmd = open("CORRAL.CMD", "rb").read()
nsec = -(-len(cmd) // SSIZE)                      # pad to whole sectors (EOF byte 0)
ngran = -(-nsec // SPG)
data = cmd.ljust(nsec * SSIZE, b"\x00")
FILE_TRACK = 1
assert ngran <= 32 and FILE_TRACK * 2 + ngran <= DIRTRK * 2, "file must fit below the directory"
for i in range(nsec):
    t, s = FILE_TRACK + i // SECTORS, i % SECTORS
    sector(t, s)[:] = data[i * SSIZE:(i + 1) * SSIZE]

# CORRAL/HI: one 256-byte record, "CRL1" + the default score table, in the
# granule right after the program. It is read from the assembled game
# (corral.bin starts with the table page: hssig at +48, hstab at +176).
gamebin = open("corral.bin", "rb").read()
hirec = (gamebin[48:52] + gamebin[176:206]).ljust(SSIZE, b"\x00")
assert hirec[:4] == b"CRL1"
HI_TRACK, HI_GRAN = FILE_TRACK + ngran // 2, ngran % 2
sector(HI_TRACK, HI_GRAN * SPG)[:] = hirec

# ------------------------------------------------------------------ GAT
gat = sector(DIRTRK, 0)
gat[:] = b"\xFF" * SSIZE
for t in range(TRACKS):
    gat[t] = 0xFC                                  # both granules free
    gat[0x60 + t] = 0xFC                           # lockout table: usable
gat[0] = 0xFD                                      # BOOT/SYS: granule 0
gat[DIRTRK] = 0xFF                                 # directory
for g in range(ngran):                             # CORRAL/CMD
    t, gi = FILE_TRACK + (g // 2), g % 2
    gat[t] |= 1 << gi
gat[HI_TRACK] |= 1 << HI_GRAN                      # CORRAL/HI
gat[0xCB] = 0x51                                   # LDOS 5.1-style data disk
gat[0xCC] = TRACKS - 35
gat[0xCD] = 0x01                                   # 2 granules per track, SS, SD
gat[0xCE:0xD0] = MASTER_PW
gat[0xD0:0xD8] = b"CORRAL  "
gat[0xD8:0xE0] = datetime.date.today().strftime("%m/%d/%y").encode()
gat[0xE0:0x100] = bytes(0x20)                      # no auto command

# ------------------------------------------------------ HIT + directory
hit = sector(DIRTRK, 1)
hit[:] = bytes(SSIZE)


def dirent(slot, flags, nm, eof, ern, extents, upd, acc):
    s, e = (slot & 0x1F) + 2, slot >> 5
    ent = bytearray(32)
    ent[0] = flags
    ent[3] = eof
    ent[4] = 0                                     # LRL 256
    ent[5:16] = nm
    ent[16:18] = upd
    ent[18:20] = acc
    ent[20:22] = ern.to_bytes(2, "little")
    ent[22:30] = b"\xFF" * 8
    for i, (t, g0, n) in enumerate(extents):
        ent[22 + 2 * i] = t
        ent[23 + 2 * i] = (g0 << 5) | (n - 1)
    ent[30:32] = b"\xFF\xFF"                       # no extended entry
    sector(DIRTRK, s)[e * 32:(e + 1) * 32] = ent
    hit[slot] = fhash(nm)


dirent(0x00, 0x5E, name11("BOOT", "SYS"), 0, 5, [(0, 0, 1)], bytes([0xF6, 0x37]), bytes([0xF5, 0x9C]))
dirent(0x01, 0x5D, name11("DIR", "SYS"), 0, 10, [(DIRTRK, 0, 2)], bytes([0xF6, 0x37]), BLANK_PW)
dirent(0x40, 0x10, name11("CORRAL", "CMD"), 0, nsec, [(FILE_TRACK, 0, ngran)], BLANK_PW, BLANK_PW)
dirent(0x41, 0x10, name11("CORRAL", "HI"), 0, 1, [(HI_TRACK, HI_GRAN, 1)], BLANK_PW, BLANK_PW)

open("corral.dsk", "wb").write(disk)
print("wrote corral.dsk (%d bytes): CORRAL/CMD %d bytes in %d sectors, %d granules at track %d;"
      " CORRAL/HI at track %d granule %d" % (len(disk), len(cmd), nsec, ngran, FILE_TRACK, HI_TRACK, HI_GRAN))
