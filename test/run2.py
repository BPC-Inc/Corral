import sys; sys.path.insert(0,'.')
from harness import TRS80
import re, os
S=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', '')
os.makedirs(S, exist_ok=True)
syms={m.group(1).lower():int(m.group(2),16) for m in (re.match(r"(\w+)\s+EQU\s+0([0-9A-F]+)H",l) for l in open('../corral.sym')) if m}
t=TRS80('../corral.bin', syms['start'])
def st(): return {k:t.mem(syms[k]) for k in ('px','py','drawing','dead','lives','pct','frame')}
def until(cond, maxs=10, step=0.02):
    n=0
    while not cond(st()) and n<maxs/step: t.run(step); n+=1
    return st()
t.key(); t.run(0.3); t.key('enter'); t.run(0.1); t.key(); t.run(3)
f0=t.mem(syms['frame']); t.run(1.0); print('fps', (t.mem(syms['frame'])-f0)%256)
t.key('left'); print(until(lambda s:s['px']<=20))
t.key('down'); print(until(lambda s:s['py']>=12))
t.key('left'); print(until(lambda s:s['drawing']==0 or s['dead']))
t.key(); t.run(0.3); print(st(), 'claimed', t.mem(syms['claimed'])+256*t.mem(syms['claimed']+1))
print(t.text()[:64])
t.screenshot(S+'fill2.png')
# walk down the left edge on land then cut across the bottom-left
t.key('down'); print(until(lambda s:s['py']>=30 or s['dead']))
t.key('right'); print(until(lambda s:s['px']>=30 or s['dead']))
t.key('down'); print(until(lambda s:s['drawing']==0 or s['dead']))
t.key(); t.run(0.3); print(st()); print(t.text()[:64])
t.screenshot(S+'fill3.png')
f=t.mem(syms['frame']); n=0
while t.mem(syms['frame'])==f: t.run(0.01); n+=1
print('fill stall approx', n*0.01, 's'); print(t.text()[:64])
t.screenshot(S+'fill3.png')
