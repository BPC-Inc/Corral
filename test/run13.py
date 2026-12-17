"""Rustlers drawn as flickering characters, sparks as dots: the screen always
matches the map except under an enemy, so nothing is ever left behind."""
from common import *
sys.path.insert(0, "..")
import splash

MAP = 0x6800
def ents(t): return [tuple(t.mem(syms['ents'] + 6 * i, 6)) for i in range(t.mem(syms['nent']))]

def check(t):
    """Compare video rows 1-15 with the map; returns (bad cells, glyphs seen)."""
    m = t.mem(MAP, 48 * 128); v = t.mem(0x3C00, 1024)
    s = st(t); fx, fy, fuse = t.mem(syms['fx']), t.mem(syms['fy']), t.mem(syms['fuse'])
    glyph = {}
    for e in ents(t):
        if e[4]: glyph[(e[1] // 3, e[0] // 2)] = '*+X'
    loose = {}                                   # pixels the player, fuse and sparks flip
    dots = [(e[0], e[1]) for e in ents(t) if not e[4]]
    for x, y in [(s['px'], s['py'])] + ([(fx, fy)] if fuse else []) + dots:
        loose[(y // 3, x // 2)] = loose.get((y // 3, x // 2), 0) | 1 << ((y % 3) * 2 + (x & 1))
    bad, seen = [], set()
    for r in range(1, 16):
        for c in range(64):
            got = v[r * 64 + c]
            if (r, c) in glyph:
                if chr(got) not in glyph[(r, c)]: bad.append((r, c, got))
                seen.add(chr(got)); continue
            want = 0x80
            for b in range(6):
                if m[(r * 3 + b // 2) * 128 + c * 2 + (b & 1)]: want |= 1 << b
            mask = loose.get((r, c), 0)
            if (got | mask) != (want | mask): bad.append((r, c, got, want))
    return bad, seen

def in_delay(t):
    return syms['delay'] <= t.m.pc < syms['delay'] + 10 and not st(t)['dead']

def sample(t, n, label):
    bads, seen, frames = 0, set(), 0
    while frames < n:
        t.run(0.013)
        if not in_delay(t): continue
        b, s = check(t); seen |= s; frames += 1
        if b:
            bads += 1
            if bads < 3: print('  mismatch', b[:4])
    print(label, '| frames checked', frames, '| frames with a wrong cell', bads, '| characters seen', sorted(seen))

# splash: the tighter packing must unpack to the same picture
t = TRS80('../corral.bin', syms['start']); t.key(); t.run(0.3)
print('splash unpacks exactly:', bytes(t.mem(0x3C00, 1024)) == bytes(splash.make_screen()))

t = boot()
sample(t, 150, 'level 1, sparks bouncing (dots)')
# ride out so the player, its fence and the fuse share cells with sparks.
# (sparks are placed during the level banner: moving one by hand mid-game
# would leave its old character behind, which play itself never does)
t = TRS80('../corral.bin', syms['start'])
t.key(); t.run(0.3); t.key('enter'); t.run(0.1); t.key(); t.run(0.3)
t.key('enter'); t.run(0.1); t.key(); t.run(0.3)
place(t, 0, 60, 30); place(t, 1, 64, 24); t.run(3.2)
t.key('down'); t.run(0.6); t.key('left'); t.run(0.3); t.key()
sample(t, 60, 'level 1, fence and fuse out')

# level 2 brings rustlers ('@') on the land
t = boot()
place(t, 0, 110, 40); place(t, 1, 100, 20)
c = syms['claimed']; t.m.memory[c] = 4060 & 255; t.m.memory[c + 1] = 4060 >> 8
t.key('left'); until(t, lambda s: s['px'] <= 10)
t.key('down'); until(t, lambda s: s['py'] >= 8)
t.key('left'); until(t, lambda s: s['drawing'] == 0 or s['dead'])
t.key(); until(t, lambda s: s['level'] == 2, maxs=8); t.run(3.0)
sample(t, 150, 'level 2, sparks and rustlers')
t.screenshot(S + 'glyphs.png')
