"""A fake Model I DOS for the harness: services FSPEC/INIT/OPEN/CLOSE/READ/WRITE."""
from harness import TRS80, CLOCK
VEC = {0x441C: 'fspec', 0x4420: 'init', 0x4424: 'open', 0x4428: 'close', 0x4436: 'read', 0x4439: 'write'}

class DOSMachine(TRS80):
    def __init__(self, binpath, entry, disk=None, fail=()):
        super().__init__(binpath, entry)
        self.disk = disk if disk is not None else {}
        self.fail = set(fail)            # names of calls that should return an error
        self.calls = []                  # (name, sp, iff1)
        self.fcb = {}
        for a in VEC: self.m.set_breakpoint(a)

    def _ret(self, ok, err=0):
        m = self.m
        lo, hi = m.memory[m.sp], m.memory[(m.sp + 1) & 0xFFFF]
        m.sp = (m.sp + 2) & 0xFFFF; m.pc = lo | hi << 8
        m.a = 0 if ok else err
        m.f = (m.f | 0x40) if ok else (m.f & ~0x40)

    def service(self):
        m = self.m; name = VEC[m.pc]
        self.calls.append((name, m.sp, m.iff1))
        if name in self.fail: return self._ret(False, 0x20)
        fcb = m.de
        if name == 'fspec':
            s = bytes(m.memory[m.hl:m.hl + 32]).split(b'\r')[0].decode()
            self.fcb[fcb] = {'name': s}; return self._ret(True)
        f = self.fcb.get(fcb)
        if name in ('init', 'open'):
            if name == 'open' and f['name'] not in self.disk: return self._ret(False, 0x18)
            self.disk.setdefault(f['name'], bytes(256))
            f.update(buf=m.hl, lrl=m.b, pos=0); return self._ret(True)
        if name == 'read':
            data = self.disk[f['name']]
            m.set_memory_block(f['buf'], data[:256]); return self._ret(True)
        if name == 'write':
            assert f['lrl'] == 0, 'expected 256-byte records'
            self.disk[f['name']] = bytes(m.memory[f['buf']:f['buf'] + 256]); return self._ret(True)
        if name == 'close':
            return self._ret(True)

    def run(self, seconds):
        n = int(seconds * CLOCK)
        while n > 0:
            c = min(n, 20000)
            self.m.ticks_to_stop = c
            self.m.run()
            used = c - self.m.ticks_to_stop if self.m.pc in VEC else c
            if self.m.pc in VEC:
                self.service()
            n -= max(used, 1)
