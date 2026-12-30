import struct
from capstone import *
S5=open('regions/section-5.bin','rb').read()
BASE=0xB71000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
va=0xBB55D4
while va>0xB90000:
    w=struct.unpack_from('<I',S5,va-BASE)[0]
    if w==0xE12FFF1E or (w&0xFFFF0000)==0xE8BD0000:
        va+=4; break
    va-=4
print('func start',hex(va))
ins=list(md.disasm(S5[va-BASE:0xBB813C-BASE],va))
def nm(p):
    off=p-BASE; e=S5.find(b'\0',off); return S5[off:e].decode('latin1')
def getname(target):
    w0,w1=struct.unpack_from('<II',S5,target-BASE)
    if (w0&0xFFF0F000)==0xE3000000 and (w1&0xFFF0F000)==0xE3400000:
        lo=((w0>>4)&0xF000)|(w0&0xFFF); hi=((w1>>4)&0xF000)|(w1&0xFFF)
        return nm((hi<<16)|lo)
    return None
cases={}; pr3=None
for i,it in enumerate(ins):
    o=it.op_str; m=it.mnemonic
    if m=='cmp' and o.startswith('r0, #'):
        v=int(o.split('#')[1],0)
        if i+1<len(ins) and ins[i+1].mnemonic=='beq':
            cases[v]=getname(int(ins[i+1].op_str.lstrip('#'),0))
    elif m=='movw' and o.startswith('r3, #'):
        pr3=int(o.split('#')[1],0)
    elif m=='cmp' and o=='r0, r3' and pr3 is not None:
        if i+1<len(ins) and ins[i+1].mnemonic=='beq':
            cases[pr3]=getname(int(ins[i+1].op_str.lstrip('#'),0))
        pr3=None
print('cases',len(cases),'min',min(cases),'max',max(cases))
for k in sorted(cases)[:6]: print(k,cases[k])
print('--- chrome/color')
for k,n in sorted(cases.items()):
    if n and any(s in n.upper() for s in ('CHROME','COLOR','FX','BLUE')):
        print(k,hex(k),n)
