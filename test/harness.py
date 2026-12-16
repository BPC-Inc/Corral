"""Headless TRS-80 Model I harness for CORRAL using the `z80` emulator package."""
import z80
from PIL import Image, ImageDraw, ImageFont

ORG = 0x5200
KEY = 0x3840
CLOCK = 1774000
KEYS = {"enter": 1, "clear": 2, "break": 4, "up": 8, "down": 16,
        "left": 32, "right": 64, "space": 128}


class TRS80:
    def __init__(self, binpath, entry):
        self.m = z80.Z80Machine()
        img = open(binpath, "rb").read()
        self.m.set_memory_block(ORG, img)
        self.m.pc = entry
        self.m.sp = 0x6000
        self.out = []
        self.m.set_output_callback(lambda port, val: self.out.append(val) or None)
        self.ticks = 0

    def key(self, *names):
        v = 0
        for n in names:
            v |= KEYS[n]
        self.m.memory[KEY] = v

    def run(self, seconds):
        n = int(seconds * CLOCK)
        while n > 0:
            c = min(n, 20000)
            self.m.ticks_to_stop = c
            self.m.run()
            n -= c
            self.ticks += c

    def run_until_pc(self, addr, max_seconds=5):
        """Run until PC == addr (approximate via breakpoint)."""
        self.m.set_breakpoint(addr)
        self.m.ticks_to_stop = int(max_seconds * CLOCK)
        self.m.run()
        self.m.clear_breakpoint(addr)
        return self.m.pc == addr

    def mem(self, a, n=1):
        return bytes(self.m.memory[a:a + n]) if n > 1 else self.m.memory[a]

    def text(self):
        rows = []
        for r in range(16):
            s = ""
            for c in range(64):
                ch = self.m.memory[0x3C00 + r * 64 + c]
                s += chr(ch) if 32 <= ch < 128 else ("#" if ch & 0x3F else " ")
            rows.append(s)
        return "\n".join(rows)

    def screenshot(self, path, scale=2):
        # 6x12 dots per character, block pixels 3 dots wide x 4 tall
        W, H = 64 * 6 * scale, 16 * 12 * scale * 1
        img = Image.new("RGB", (W, H), (8, 10, 12))
        d = ImageDraw.Draw(img)
        fg = (215, 245, 225)
        try:
            font = ImageFont.truetype("DejaVuSansMono-Bold.ttf", 10 * scale)
        except OSError:
            font = ImageFont.load_default()
        for r in range(16):
            for c in range(64):
                ch = self.m.memory[0x3C00 + r * 64 + c]
                x0, y0 = c * 6 * scale, r * 12 * scale
                if ch >= 0x80:
                    for k in range(6):
                        if ch & (1 << k):
                            px, py = k & 1, k >> 1
                            d.rectangle([x0 + px * 3 * scale, y0 + py * 4 * scale,
                                         x0 + (px + 1) * 3 * scale - 1, y0 + (py + 1) * 4 * scale - 1], fill=fg)
                elif ch > 32:
                    d.text((x0, y0), chr(ch & 0x7F), fill=fg, font=font)
        img.save(path)
