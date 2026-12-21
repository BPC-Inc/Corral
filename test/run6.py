"""Fuse behaviour."""
from common import *
F = lambda: (t.mem(syms['fuse']), t.mem(syms['fx']), t.mem(syms['fy']))
t = boot()
place(t, 0, 120, 44); place(t, 1, 118, 40)
t.key('down'); until(t, lambda s: s['py'] >= 12)          # 9 fence cells out
t.key(); t.run(1.0); print('stopped 1.0s:', st(t)['py'], 'fuse', F())
t.key('down'); t.run(0.2); print('moving again: fuse holds', F(), 'player y', st(t)['py'])
t.key(); s = until(t, lambda s: s['dead'], maxs=3); print('stood still until fuse arrived:', s['dead'], 'fuse', F())
t.run(2.0 + RESPAWN); print('after death: lives', st(t)['lives'], 'fuse', F(), 'player', st(t)['px'], st(t)['py'])
# a fence closed while the fuse is lit: fuse goes out, area claimed
place(t, 0, 120, 44); place(t, 1, 118, 40)
t.key('left'); until(t, lambda s: s['px'] <= 20)
t.key('down'); until(t, lambda s: s['py'] >= 10)
t.key(); t.run(0.9); print('lit:', F())
t.key('left'); s = until(t, lambda s: s['drawing'] == 0 or s['dead']); t.key(); t.run(1.2)
print('closed with fuse lit:', 'dead', s['dead'], 'fuse', F(), 'claimed', st(t)['claimed'])
t.screenshot(S + 'fuse.png')
