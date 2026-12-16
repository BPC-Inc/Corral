#!/usr/bin/env python3
"""Draws the CORRAL splash screen (a fenced pasture) as Model I block graphics.

make_screen() returns the 1024 video bytes; run directly for a preview PNG.
"""
import math

W, H = 128, 48


class Canvas:
    def __init__(self):
        self.p = [[0] * W for _ in range(H)]

    def set(self, x, y, v=1):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < W and 0 <= y < H:
            self.p[y][x] = v

    def line(self, x0, y0, x1, y1, v=1):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(n + 1):
            t = i / n
            self.set(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, v)

    def rect(self, x0, y0, x1, y1, v=1):
        for y in range(int(round(y0)), int(round(y1)) + 1):
            for x in range(int(round(x0)), int(round(x1)) + 1):
                self.set(x, y, v)

    def sprite(self, x0, y0, rows):
        for dy, r in enumerate(rows):
            for dx, ch in enumerate(r):
                if ch == '#':
                    self.set(x0 + dx, y0 + dy, 1)
                elif ch == '.':
                    self.set(x0 + dx, y0 + dy, 0)


FONT = {  # 5x7 block lettering
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'L': ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
}

HORSE_R = [  # standing horse, facing right
    "............##...",
    "...........####..",
    "..........######.",
    "..........###.###",
    "#.#######.###....",
    "##############...",
    ".#############...",
    "..############...",
    "..##.......##....",
    "..#.#.....#.#....",
    "..#.#.....#.#....",
]
HORSE_G = [  # grazing horse, facing left, head down
    "....##########.#.",
    "...############.#",
    "..#############..",
    ".###.##########..",
    "###..##.....##...",
    "##...#.#...#.#...",
    "#....#.#...#.#...",
]


def draw():
    c = Canvas()
    # --- title lettering in the sky
    x = 4
    for ch in "CORRAL":
        for ry, row in enumerate(FONT[ch]):
            for rx, b in enumerate(row):
                if b == '1':
                    c.rect(x + rx * 2, 1 + ry * 2, x + rx * 2 + 1, 1 + ry * 2 + 1)
        x += 12
    # --- sun with rays, birds
    sx, sy, r = 88, 6, 3.4
    for y in range(H):
        for xx in range(W):
            if (xx - sx) ** 2 + ((y - sy) * 1.3) ** 2 <= r * r:
                c.set(xx, y)
    for ang in range(0, 360, 45):
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        c.line(sx + ca * 5.5, sy + sa * 4.2, sx + ca * 7.5, sy + sa * 5.7)
    c.sprite(104, 4, ["#.#.#", ".#.#."])
    c.sprite(112, 8, ["#.#", ".#."])
    # --- distant hills
    for xx in range(W):
        c.set(xx, 20 + 2.0 * math.sin(xx / 12.0) + 1.0 * math.sin(xx / 4.7 + 1))
    # --- barn on the right
    bx, by = 101, 29                      # bottom-left corner
    c.rect(bx - 1, by - 16, bx + 22, by, 0)  # clear the hills behind
    c.line(bx - 1, by - 10, bx + 10, by - 16)
    c.line(bx + 11, by - 16, bx + 22, by - 10)
    c.rect(bx, by - 10, bx, by)
    c.rect(bx + 21, by - 10, bx + 21, by)
    c.rect(bx, by - 10, bx + 21, by - 10)
    for xx in (bx + 5, bx + 16):           # door frame with X brace
        c.rect(xx, by - 7, xx, by)
    c.rect(bx + 5, by - 7, bx + 16, by - 7)
    c.line(bx + 5, by - 7, bx + 16, by)
    c.line(bx + 16, by - 7, bx + 5, by)
    c.rect(bx + 9, by - 14, bx + 12, by - 12)  # loft window
    c.set(bx + 10, by - 13, 0); c.set(bx + 11, by - 13, 0)
    # --- tree on the left
    tx, ty = 12, 20
    c.rect(tx - 9, ty - 6, tx + 9, ty + 10, 0)
    for y in range(H):
        for xx in range(W):
            d = ((xx - tx) / 7.0) ** 2 + ((y - ty) / 5.0) ** 2
            if d <= 1 and (xx * 3 + y * 5) % 7 != 0:
                c.set(xx, y)
    c.rect(tx - 1, ty + 4, tx, ty + 10)
    # --- the corral: back fence, two side fences in perspective, front
    #     fence with the gate swung open
    def post(x, base, h, w=1):
        c.rect(x, base - h - 1, x + w - 1, base)

    def rails(x0, b0, h0, x1, b1, h1):
        c.line(x0, b0 - h0, x1, b1 - h1)
        c.line(x0, b0 - h0 / 2, x1, b1 - h1 / 2)

    BACK_B, BACK_H = 30, 4
    FRONT_B, FRONT_H = 46, 7
    for xx in range(30, 99, 7):          # back fence
        post(xx, BACK_B, BACK_H)
    rails(30, BACK_B, BACK_H, 98, BACK_B, BACK_H)
    for xb, xf in ((30, 4), (98, 124)):  # side fences: posts + top rail
        pts = []
        for i in range(4):
            t = i / 3
            pts.append((round(xb + (xf - xb) * t), BACK_B + (FRONT_B - BACK_B) * t,
                        BACK_H + (FRONT_H - BACK_H) * t))
        for (x0, b0, h0), (x1, b1, h1) in zip(pts, pts[1:]):
            c.line(x0, b0 - h0, x1, b1 - h1)
            c.line(x0, b0 - h0 / 2, x1, b1 - h1 / 2)
        for xx, b, h in pts[1:-1]:
            post(xx, b, h, 1)
    for xx in list(range(4, 52, 8)) + list(range(84, 125, 8)):   # front fence
        post(xx, FRONT_B, FRONT_H, 2)
    rails(4, FRONT_B, FRONT_H, 53, FRONT_B, FRONT_H)
    rails(84, FRONT_B, FRONT_H, 125, FRONT_B, FRONT_H)
    post(52, FRONT_B, FRONT_H + 1, 2)     # gate posts, gate standing open
    post(83, FRONT_B, FRONT_H + 1, 2)
    # --- horses inside
    c.sprite(62, 27, HORSE_R)
    c.sprite(33, 34, HORSE_G)
    # --- grass tufts
    for xx, y in [(74, 41), (96, 36), (46, 31), (20, 34), (112, 33), (66, 43)]:
        c.sprite(xx, y, ["#.#", ".#."])
    return c


def to_video(c):
    """128x48 bitmap -> 1024 Model I video bytes; row 15 gets a text line."""
    v = bytearray()
    for r in range(16):
        for col in range(64):
            b = 0x80
            for k in range(6):
                x, y = col * 2 + (k & 1), r * 3 + (k >> 1)
                if c.p[y][x]:
                    b |= 1 << k
            v.append(b)
    msg = "PRESS ENTER TO RIDE OUT"
    o = 5 * 64 + 3
    for i, ch in enumerate(msg):
        v[o + i] = ord(ch)
    return v


def make_screen():
    return to_video(draw())


def rle(data):
    """01-1F = that many blank cells (80h); 00 n v = n copies of v;
    other bytes literal; 00 00 ends."""
    out, i = bytearray(), 0
    while i < len(data):
        j = i
        while j < len(data) and data[j] == data[i] and j - i < 255:
            j += 1
        n = j - i
        if data[i] == 0x80 and n < 32:
            out.append(n)
        elif n >= 4:
            out += bytes([0, n, data[i]])
        else:
            out += data[i:j]
        assert data[i] >= 0x20
        i = j
    return out + b"\x00\x00"


if __name__ == "__main__":
    import sys
    sys.path.insert(0, "test")
    from harness import TRS80
    v = make_screen()
    print("raw", len(v), "rle", len(rle(v)))
    t = TRS80.__new__(TRS80)
    import z80
    t.m = z80.Z80Machine()
    t.m.set_memory_block(0x3C00, bytes(v))
    t.screenshot(sys.argv[1] if len(sys.argv) > 1 else "splash.png")
