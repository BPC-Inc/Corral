"""Regression: an arrow key still held (or replayed by an emulator) when a life
is lost must not steer the next life. After a death the game waits RESPAWNDLY
frames, then for the arrows to come up, before play resumes."""
from common import *

def crash(t):
    """Ride out, then turn back across our own fence. Returns with LEFT held."""
    place(t, 0, 120, 44); place(t, 1, 120, 40)          # sparks well away
    lives = st(t)['lives']
    t.key('down'); until(t, lambda s: s['py'] >= 12)
    t.key('right'); t.run(0.25); t.key('up'); t.run(0.15); t.key('left')
    until(t, lambda s: s['lives'] < lives, maxs=5)       # life lost, respawn pending
    return st(t)

ok = True
def check(name, cond):
    global ok
    ok &= bool(cond)
    print(('PASS ' if cond else 'FAIL ') + name)

# 1. keep holding LEFT long after the death
t = boot(); s0 = crash(t); f0 = s0['frame']; p0 = (s0['px'], s0['py'])
t.run(3.0); s1 = st(t)
print('respawn at', p0, 'lives', s0['lives'], '| 3 s later, LEFT still held:', (s1['px'], s1['py']), 'frame moved', (s1['frame'] - f0) & 255)
check('held arrow does not move the new life', (s1['px'], s1['py']) == p0)
check('play waits while an arrow is held', s1['frame'] == f0 and s1['lives'] == s0['lives'])
t.key(); s2 = until(t, lambda s: s['frame'] != f0, maxs=1)
check('play resumes once the arrow is let go', s2['frame'] != f0)
t.run(0.5); s3 = st(t)
check('new life stands still and stays alive', (s3['px'], s3['py']) == p0 and s3['lives'] == s0['lives'] and not s3['dead'])
t.key('left'); t.run(0.3)
check('arrows work again afterwards', st(t)['px'] != p0[0])

# 2. let go straight after the death: there is still a pause before play
t = boot(); s0 = crash(t); f0 = s0['frame']; p0 = (s0['px'], s0['py'])
t.key(); n = 0
while st(t)['frame'] == f0 and n < 400:
    t.run(0.01); n += 1
print('arrow let go at the death: play resumed after %.2f s' % (n * 0.01))
check('pause of about a second before the next life', 0.8 <= n * 0.01 <= 2.5)
check('player still at the respawn point', (st(t)['px'], st(t)['py']) == p0)

# 3. BREAK while waiting for the arrows to come up still quits to the title
t = boot(); crash(t); t.run(2.0); t.key('left', 'break'); t.run(0.3); t.key(); t.run(0.3)
check('BREAK while waiting goes back to the title', 'LEVEL' not in t.text().splitlines()[0])

print('all passed' if ok else 'SOME CHECKS FAILED')
sys.exit(0 if ok else 1)
