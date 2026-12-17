"""Title flow: picture <-> scores until ENTER, then directions until ENTER."""
from common import *
def page(t):
    x = t.text()
    return 'H' if 'HOW TO PLAY' in x else 'S' if 'PRESS ENTER TO RIDE OUT' in x else 'T' if 'T O P' in x else '?'
t = TRS80('../corral.bin', syms['start']); t.key()
seq = ''
for i in range(30): t.run(1.0); seq += page(t)
print('30 s idle (S=picture, T=scores):', seq)
t.key('enter'); t.run(0.1); t.key(); t.run(0.5); print('after ENTER:', page(t))
t.run(60.0); print('after 60 s more:', page(t), '| playing:', t.mem(syms['lives']) != 0 and t.mem(syms['frame']) != 0)
t.key('enter'); t.run(0.1); t.key(); t.run(3.5)
print('after 2nd ENTER, game running:', 'SCORE' in t.text(), st(t)['lives'], st(t)['level'])
t.key('break'); t.run(0.1); t.key(); t.run(0.5); print('BREAK in play ->', page(t))
# holding ENTER through the directions must not skip them
t = TRS80('../corral.bin', syms['start']); t.key(); t.run(0.5)
t.key('enter'); t.run(2.0); print('ENTER held 2 s:', page(t)); t.key(); t.run(0.5); print('released:', page(t))
