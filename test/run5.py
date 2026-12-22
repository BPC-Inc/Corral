from common import *
t = boot()
for life in range(3):
    place(t, 0, 120, 44, 1, 1); place(t, 1, 118, 40, 1, 1)
    t.key('down'); until(t, lambda s: s['drawing'] == 1 or s['dead'], maxs=3)
    t.run(0.3); t.key('right'); t.run(0.25); t.key('up'); t.run(0.15); t.key('left')
    s = until(t, lambda s: s['dead'], maxs=2); t.key(); t.run(1.5 + RESPAWN * (life < 2))   # no pause after the last life
    print('life lost ->', st(t)['lives'])
t.run(1.0); print([l for l in t.text().splitlines() if 'GAME' in l or 'ENTER' in l])
t.screenshot(S + 'gameover.png')
t.run(2.0); print('after game over, scores page:', 'T O P' in t.text())
t.key('enter'); t.run(0.1); t.key(); t.run(0.5); print('ENTER -> directions:', 'HOW TO PLAY' in t.text())
t.key('enter'); t.run(0.1); t.key(); t.run(3.5); print('new game', st(t))
t.key('break'); t.run(0.1); t.key(); t.run(0.5); print('break -> title:', 'RIDE OUT' in t.text())
print('sound bytes written to port FF:', len(t.out), set(t.out))
