"""Fuse timing: lighting delay and burn speed."""
from common import *
F = lambda t: (t.mem(syms['fuse']), t.mem(syms['fx']), t.mem(syms['fy']))
def out_and_pause(cells, pause):
    t = boot(); place(t, 0, 120, 44); place(t, 1, 118, 40)
    t.key('down'); until(t, lambda s: s['py'] >= 3 + cells); t.key()
    t.run(pause); s = st(t)
    return t, s
for cells, pause in [(2, 0.4), (2, 0.6)]:
    t, s = out_and_pause(cells, pause)
    print('%d cells out, pause %.1fs: dead=%d fuse lit=%s' % (cells, pause, s['dead'], F(t)[0] != 0))
    t.key('down'); t.run(0.5); print('   rode on: dead=%d lives=%d' % (st(t)['dead'], st(t)['lives']))
# time from stopping to death, for several fence lengths
for cells in (1, 5, 10, 20):
    t = boot(); place(t, 0, 120, 44); place(t, 1, 118, 40)
    t.key('down'); until(t, lambda s: s['py'] >= 3 + cells); t.key()
    n = 0
    while not st(t)['dead'] and n < 2000: t.run(0.01); n += 1
    print('%2d-cell fence: stand still -> caught after %.2f s' % (cells, n * 0.01))
# pausing repeatedly just under the delay never lights it
t = boot(); place(t, 0, 120, 44); place(t, 1, 118, 40)
t.key('down'); until(t, lambda s: s['py'] >= 6)
for i in range(5):
    t.key(); t.run(0.55); t.key('down'); t.run(0.05)
print('5 pauses of 0.55 s: fuse lit=%s dead=%d' % (F(t)[0] != 0, st(t)['dead']))
