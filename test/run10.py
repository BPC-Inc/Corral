"""In-game keys: P pause, H help, S sound."""
from common import *
P, H, S_ = (0x3804, 1), (0x3802, 1), (0x3804, 8)
def press(k, hold=0.1):
    t.m.memory[k[0]] = k[1]; t.run(hold); t.m.memory[k[0]] = 0; t.run(0.1)
t = boot(); place(t, 0, 120, 44); place(t, 1, 118, 40)
def frozen(sec=1.0):
    a = list(t.mem(syms['ents'], 12)); f = t.mem(syms['frame']); t.run(sec)
    return a == list(t.mem(syms['ents'], 12)) and f == t.mem(syms['frame'])
t.run(0.5)
press(P); print('P: banner', [l.strip('# ') for l in t.text().splitlines() if 'PAUSED' in l], '| frozen 1s:', frozen())
press(P); print('P again: running:', not frozen(0.3))
t.key('down'); until(t, lambda s: s['py'] >= 10)         # out on the prairie
t.key(); t.m.memory[P[0]] = P[1]; t.run(0.1); t.m.memory[P[0]] = 0
print('paused mid-fence; 5 s later dead=%d fuse=%d' % (lambda: (t.run(5.0), st(t)['dead'], t.mem(syms['fuse'])))()[1:])
t.key('enter'); t.run(0.1); t.key(); t.run(0.1); t.key('down'); t.run(0.3)
print('ENTER resumes, rode on: py=%d dead=%d' % (st(t)['py'], st(t)['dead']))
place(t, 0, 120, 44); place(t, 1, 118, 40)
t.key('left'); until(t, lambda s: s['drawing'] == 0 or s['dead']); t.key(); t.run(1.2)
print('closed fence: claimed', st(t)['claimed'], 'dead', st(t)['dead'])
press(H); txt = t.text(); print('H: help page', 'HOW TO PLAY' in txt, '| back line:', txt.splitlines()[15].strip(), '| frozen:', frozen())
t.screenshot(S + 'help_ingame.png')
press(H); t.run(0.4); print('H again: playfield back', 'SCORE' in t.text() and 'HOW TO' not in t.text(), '| running:', not frozen(0.3))
n0 = len(t.out); press(S_); print('S: banner', [l.strip('# ') for l in t.text().splitlines() if 'SOUND' in l], 'mask', t.mem(syms['sndmask']))
t.run(1.0); print('  playfield restored:', 'SOUND' not in t.text())
t.out.clear(); c0 = st(t)['claimed']; place(t, 0, 120, 44); place(t, 1, 118, 40)
t.key('up'); until(t, lambda s: s['py'] <= 3); t.key('right'); until(t, lambda s: s['px'] >= 80); t.key('down')
until(t, lambda s: s['py'] >= 8); t.key('left'); until(t, lambda s: s['drawing'] == 0 or s['dead']); t.key(); t.run(1.2)
print('  claim with sound off: port FF values', set(t.out), '(only 0 = silent)', 'newly claimed', st(t)['claimed'] - c0)
press(S_); t.run(1.0); print('S again: mask', t.mem(syms['sndmask']), [l.strip('# ') for l in t.text().splitlines() if 'SOUND' in l] or 'banner gone')
press(P); t.key('break'); t.run(0.1); t.key(); t.run(0.5); print('BREAK while paused -> title:', 'RIDE OUT' in t.text())
