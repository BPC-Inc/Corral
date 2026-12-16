"""Run the Z80 flood fill on random / adversarial maps; compare with a Python BFS."""
import random
from collections import deque
from common import *

MAP = 0x6800
def setmap(t, g):
    for y in range(48):
        t.m.set_memory_block(MAP + y * 128, bytes(g[y]))
def ref(g, x, y):
    out = [row[:] for row in g]
    if out[y][x] != 0: return out
    q = deque([(x, y)]); out[y][x] = 3
    while q:
        cx, cy = q.popleft()
        for nx, ny in ((cx+1, cy), (cx-1, cy), (cx, cy+1), (cx, cy-1)):
            if out[ny][nx] == 0: out[ny][nx] = 3; q.append((nx, ny))
    return out
def board(kind, rng):
    g = [[4] * 128 for _ in range(3)] + [[0] * 128 for _ in range(45)]
    for x in range(128): g[3][x] = g[47][x] = 1
    for y in range(3, 48): g[y][0] = g[y][127] = 1
    if kind == 'random':
        d = rng.choice([0.1, 0.3, 0.45])
        for y in range(4, 47):
            for x in range(1, 127):
                if rng.random() < d: g[y][x] = rng.choice([1, 1, 8, 9])
    elif kind == 'comb':          # many short vertical teeth -> lots of seeds
        for y in range(4, 47):
            for x in range(1, 127):
                if x % 2 == 0 and (y + x // 2) % 3: g[y][x] = 1
    elif kind == 'checker':
        for y in range(4, 47):
            for x in range(1, 127):
                if (x + y) % 2 and rng.random() < 0.9: g[y][x] = 1
    return g

t = TRS80('../corral.bin', syms['start'])
SENT = 0x0066
t.m.memory[SENT] = 0x76                     # HALT as a return trap
rng = random.Random(7); fails = 0; maxdepth = 0; overflows = 0
for n in range(60):
    kind = ['random', 'comb', 'checker'][n % 3]
    g = board(kind, rng)
    while True:
        x, y = rng.randrange(1, 127), rng.randrange(4, 47)
        if g[y][x] == 0: break
    setmap(t, g)
    t.m.set_memory_block(0x6800, bytes(192))
    t.m.memory[0x68FE] = SENT & 255; t.m.memory[0x68FF] = SENT >> 8; t.m.sp = 0x68FE
    t.m.halted = False
    t.m.d, t.m.e, t.m.pc = x, y, syms["flood"]
    for _ in range(2000):
        t.m.ticks_to_stop = 20000; t.m.run()
        if t.m.pc in (SENT, SENT + 1): break
    got = [list(t.m.memory[MAP + r * 128: MAP + r * 128 + 128]) for r in range(2, 48)]
    want = ref(g, x, y)[2:]
    used = max((i for i in range(144) if t.m.memory[0x6800 + i] != 0), default=-1) + 1
    maxdepth = max(maxdepth, used // 2); overflows += used >= 144
    if got != want:
        fails += 1; print('MISMATCH', n, kind)
print('cases 60, failures', fails, '| deepest work stack', maxdepth, 'entries |',
      'cases that overflowed and recovered', overflows)
