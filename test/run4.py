from common import *
t = boot()
place(t, 0, 110, 40); place(t, 1, 100, 20)
# pretend most of the board is already ours, then make a small claim
c = syms['claimed']; t.m.memory[c] = 4060 & 255; t.m.memory[c+1] = 4060 >> 8
t.key('left'); until(t, lambda s: s['px'] <= 10)
t.key('down'); until(t, lambda s: s['py'] >= 8)
t.key('left'); until(t, lambda s: s['drawing'] == 0 or s['dead'])
t.key(); t.run(0.9); print(st(t)); print(t.text().splitlines()[7])
t.screenshot(S + 'cleared.png')
s = until(t, lambda s: s['level'] == 2, maxs=8); t.run(0.3)
print('level 2:', s, 'ents', list(t.mem(syms['ents'], 20)))
t.run(4.0); t.screenshot(S + 'level2.png'); print(st(t))
print('rustler', list(t.mem(syms['ents'] + 18, 6)))
for i in range(6):
    t.run(0.5); print('rustler', list(t.mem(syms['ents'] + 18, 2)))
# self-cross: draw a loop into own fence
t.key('down'); until(t, lambda s: s['drawing'] == 1 or s['dead'], maxs=3)
place(t, 0, 120, 44); place(t, 1, 120, 40); place(t, 2, 118, 42)
t.run(0.3); t.key('right'); t.run(0.25); t.key('up'); t.run(0.15); t.key('left')
s = until(t, lambda s: s['dead'] or s['lives'] < 3, maxs=2); print('self-cross ->', s)
