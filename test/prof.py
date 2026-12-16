from common import *
t = boot()
place(t, 0, 110, 40); place(t, 1, 100, 20)
t.key('left'); until(t, lambda s: s['px'] <= 40)
t.key('down'); until(t, lambda s: s['py'] >= 25)
t.key('left')
m = t.m
marks = ['dofill', 'df4', 'df7', 'calcpct', 'redraw_all', 'status', 'fillfx']
# fillfx is called again in levelup; we stop at first ret after fillfx by watching lvldone path
addrs = {syms[k]: k for k in marks}
for a in addrs: m.set_breakpoint(a)
ticks = 0; log = []
while True:
    m.ticks_to_stop = 20000; m.run()
    used = 20000 - m.ticks_to_stop; ticks += used
    if m.pc in addrs:
        log.append((addrs[m.pc], ticks)); m.clear_breakpoint(m.pc)
        if addrs[m.pc] == 'fillfx': break
prev = None
for k, tk in log:
    if prev: print('%-10s -> %-10s %7d cycles %.3f s' % (prev[0], k, tk - prev[1], (tk - prev[1]) / 1774000))
    prev = (k, tk)
