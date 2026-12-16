"""Decode CORRAL.CMD and corral.cas and check they load the exact image."""
import os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
img = open('corral.bin', 'rb').read(); ORG = 0x5200
def check(mem, entry, name):
    ok = bytes(mem[ORG:ORG + len(img)]) == img
    print(name, 'image ok' if ok else 'MISMATCH', 'entry %04X' % entry); assert ok
# CMD
d = open('CORRAL.CMD', 'rb').read(); mem = bytearray(65536); i = 0; entry = None
while i < len(d):
    t, n = d[i], d[i + 1]; n = n or 256
    if t == 1:
        if n < 3: n += 256
        a = d[i + 2] | d[i + 3] << 8; mem[a:a + n - 2] = d[i + 4:i + 2 + n]
    elif t == 2: entry = d[i + 2] | d[i + 3] << 8; break
    i += 2 + n
check(mem, entry, 'CMD')
# CAS
d = open('corral.cas', 'rb').read(); i = d.index(b'\xA5'); assert d[i + 1] == 0x55
print('tape name', d[i + 2:i + 8]); i += 8; mem = bytearray(65536)
while d[i] == 0x3C:
    n = d[i + 1] or 256; a = d[i + 2] | d[i + 3] << 8; blk = d[i + 4:i + 4 + n]
    assert (sum(blk) + d[i + 2] + d[i + 3]) & 255 == d[i + 4 + n], 'checksum'
    mem[a:a + n] = blk; i += 5 + n
assert d[i] == 0x78; check(mem, d[i + 1] | d[i + 2] << 8, 'CAS')
