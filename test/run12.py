"""Regression: dying must not disturb the sparks (enemy table lives in map row 1)."""
from common import *
def ents(t): return [tuple(t.mem(syms['ents'] + 6 * i, 6)) for i in range(t.mem(syms['nent']))]
t = boot(); place(t, 0, 120, 44); place(t, 1, 100, 30)
t.key('down'); until(t, lambda s: s['py'] >= 12)
t.key(); s = until(t, lambda s: s['dead'], maxs=5)          # stand still: the fuse gets us
print('died:', s['dead'], '| sparks at death:', ents(t))
t.key(); t.run(2.0 + RESPAWN); print('after respawn: lives', st(t)['lives'], '| sparks:', ents(t))
pos0 = ents(t); t.run(1.0); pos1 = ents(t)
print('sparks still inside the field and moving:', all(1 <= e[0] <= 126 and 4 <= e[1] <= 46 for e in pos1) and pos0 != pos1)
lit = sum(1 for e in pos1 if (t.mem(0x3C00 + (e[1] // 3) * 64 + e[0] // 2) >> ((e[1] % 3) * 2 + (e[0] & 1))) & 1)
print('sparks visible on screen:', lit, 'of', len(pos1))
