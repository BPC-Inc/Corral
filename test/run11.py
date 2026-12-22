"""High scores saved to and loaded from disk under (fake) DOS."""
from common import *
from fakedos import DOSMachine
LET = {c: (0x3800 | 1 << ((ord(c) - 64) // 8), 1 << ((ord(c) - 64) % 8)) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"}
def tap(t, ch):
    a, bit = LET[ch]; t.m.memory[a] = bit; t.run(0.15); t.m.memory[a] = 0; t.run(0.15)
def table(t):
    m = t.mem(syms['hstab'], 30); return [(m[i:i+3].decode(), m[i+3] | m[i+4] << 8 | m[i+5] << 16) for i in range(0, 30, 6)]
def row13(t): return t.text().split('\n')[13].strip()
def play_to_hiscore(t, points, initials, answer=None):
    t.key(); t.run(0.3); t.key('enter'); t.run(0.1); t.key(); t.run(0.3); t.key('enter'); t.run(0.1); t.key(); t.run(3.5)
    sc = syms['score']; t.m.memory[sc] = points & 255; t.m.memory[sc+1] = points >> 8
    for life in range(3):
        place(t, 0, 120, 44); place(t, 1, 118, 40)
        t.key('down'); until(t, lambda s: s['drawing'] == 1, maxs=3); t.run(0.1)
        t.key(); until(t, lambda s: s['dead'], maxs=5); t.run(1.5 + RESPAWN * (life < 2))
    t.run(3.0)
    for ch in initials: tap(t, ch)
    t.key('enter'); t.run(0.15); t.key(); t.run(0.5)
    t.prompt = row13(t)
    if answer: tap(t, answer); t.result = row13(t); t.run(3.0)
CMD, CAS = syms['dosentry'], syms['start']
# the game disk already holds CORRAL/HI (as mkdisk.py writes it)
disk = {}
t = DOSMachine('../corral.bin', CMD, disk)
t.key(); t.run(0.5)
print('1. first run, no file: calls', [c[0] for c in t.calls], '| table', table(t)[0])
t.calls.clear()
play_to_hiscore(t, 4500, "NOP", 'N')
print('2. prompt after initials:', repr(t.prompt))
print('   answered N: DOS calls', t.calls, '| line now', repr(t.result), '| disk', list(disk))
t.calls.clear()
play_to_hiscore(t, 4600, "ZED", 'Y')
print('3. answered Y, no file yet: calls', [c[0] for c in t.calls], '|', repr(t.result))
print('   every call on DOS stack with interrupts on:', all(0x7000 < c[1] <= 0x7FF0 and c[2] for c in t.calls))
print('   file:', list(disk), disk['CORRAL/HI'][:4], '| table after save', table(t)[:3])
t.calls.clear()
play_to_hiscore(t, 4700, "TWO", 'Y')
print('4. file exists: calls', [c[0] for c in t.calls], '(OPEN finds it, no INIT)')
t2 = DOSMachine('../corral.bin', CMD, disk); t2.key(); t2.run(0.5)
print('5. reboot, file loaded:', table(t2)[:3], '| interrupts off after load:', not t2.m.iff1)
t2.run(8.5); print('   scores page shows ZED:', 'ZED' in t2.text())
bad = {'CORRAL/HI': b'XXXX' + bytes(252)}
t3 = DOSMachine('../corral.bin', CMD, bad); t3.key(); t3.run(0.5)
print('6. file with wrong signature ignored:', table(t3)[0])
t4 = DOSMachine('../corral.bin', CAS, disk); t4.key(); t4.run(0.5)
play_to_hiscore(t4, 4500, "TAP")
print('7. tape version: DOS calls', t4.calls, '| no prompt:', repr(t4.prompt), '| table', table(t4)[1])
t5 = DOSMachine('../corral.bin', CMD, {}, fail={'write'}); t5.key(); t5.run(0.5)
play_to_hiscore(t5, 4500, "ERR", 'Y')
print('8. write fails:', repr(t5.result))
