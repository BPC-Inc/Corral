"""High-score entry and the attract cycle."""
from common import *
LET = {c: (0x3800 | 1 << ((ord(c) - 64) // 8), 1 << ((ord(c) - 64) % 8)) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"}
def tap(ch):
    a, bit = LET[ch]; t.m.memory[a] = bit; t.run(0.15); t.m.memory[a] = 0; t.run(0.15)
def hs():
    m = t.mem(syms['hstab'], 30); return [(m[i:i+3].decode(), m[i+3] | m[i+4] << 8 | m[i+5] << 16) for i in range(0, 30, 6)]
t = boot()
sc = syms['score']; t.m.memory[sc] = 3500 & 255; t.m.memory[sc+1] = 3500 >> 8     # pretend 3500 points
for life in range(3):                                   # lose all lives by stopping on the prairie
    place(t, 0, 120, 44); place(t, 1, 118, 40)
    t.key('down'); until(t, lambda s: s['drawing'] == 1, maxs=3); t.run(0.1)
    t.key(); until(t, lambda s: s['dead'], maxs=3); t.run(1.5 + RESPAWN * (life < 2))
t.run(3.0)
print('\n'.join(t.text().splitlines()[2:13]))
tap('K'); tap('I'); tap('D'); tap('Z')                  # 4th letter ignored
t.m.memory[0x3840] = 32; t.run(0.15); t.key(); t.run(0.15)   # LEFT erases D
tap('M')
t.key('enter'); t.run(0.15); t.key(); t.run(1.0)
print(hs())
t.screenshot(S + 'hiscores.png')
print('\n'.join(t.text().splitlines()[2:9]))
# title cycle after entry: scores (6 s) -> picture (8 s) -> scores ...
seq = ''
for i in range(16):
    t.run(1.0); x = t.text(); seq += 'S' if 'RIDE OUT' in x else 'T' if 'T O P' in x else 'H' if 'HOW TO' in x else '?'
print('pages after entry (S=picture, T=scores):', seq)
t.key('enter'); t.run(0.1); t.key(); t.run(0.3)
t.key('enter'); t.run(0.1); t.key(); t.run(3.5); print('started:', st(t)['lives'], st(t)['level'], 'score', t.mem(sc))
