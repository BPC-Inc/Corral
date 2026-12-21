import sys, re, os
sys.path.insert(0, '.')
from harness import TRS80
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', '')
os.makedirs(S, exist_ok=True)
syms = {m.group(1).lower(): int(m.group(2), 16) for m in
        (re.match(r"(\w+)\s+EQU\s+0([0-9A-F]+)H", l) for l in open('../corral.sym')) if m}

# extra time a lost life now takes: RESPAWNDLY frames before the next one
RESPAWN = 1.3

def boot():
    t = TRS80('../corral.bin', syms['start'])
    t.key(); t.run(0.3); t.key('enter'); t.run(0.1); t.key(); t.run(0.3)   # title -> directions
    t.key('enter'); t.run(0.1); t.key(); t.run(3.5)                           # directions -> game
    return t

def st(t):
    d = {k: t.mem(syms[k]) for k in ('px', 'py', 'drawing', 'dead', 'lives', 'pct', 'frame', 'level', 'nent', 'safe')}
    d['claimed'] = t.mem(syms['claimed']) | t.mem(syms['claimed'] + 1) << 8
    return d

def until(t, cond, maxs=10, step=0.01):
    n = 0
    while not cond(st(t)) and n < maxs / step:
        t.run(step); n += 1
    return st(t)

def place(t, i, x, y, dx=1, dy=1):
    a = syms['ents'] + 6 * i
    for k, v in enumerate((x, y, dx & 255, dy & 255)):
        t.m.memory[a + k] = v

def stall(t):
    f = t.mem(syms['frame']); n = 0
    while t.mem(syms['frame']) == f: t.run(0.005); n += 1
    return n * 0.005
