import struct
from capstone import *
S5=open('regions/section-5.bin','rb').read()
BASE=0xB71000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
ins=list(md.disasm(S5[0xBB82CC-BASE:0xBC1FA8-BASE],0xBB82CC))
print('insns',len(ins))
def getname(va):
    w0,w1,w2=struct.unpack_from('<III',S5,va-BASE)
    if (w0&0xFFF0F000)==0xE3000000 and (w1&0xFFF0F000)==0xE3400000 and ((w0>>12)&0xF)==0:
        lo=((w0>>4)&0xF000)|(w0&0xFFF); hi=((w1>>4)&0xF000)|(w1&0xFFF)
        p=(hi<<16)|lo; off=p-BASE
        e=S5.find(b'\0',off)
        return S5[off:e].decode('latin1')
    return None
cases={}
pend_imm=None; pend_r3=None
for i,it in enumerate(ins):
    m=it.mnemonic; o=it.op_str
    if m=='cmp' and o.startswith('r0, #'):
        try: pend_imm=int(o.split('#')[1],0)
        except Exception: pend_imm=None
        if i+1<len(ins) and ins[i+1].mnemonic=='beq':
            cases[pend_imm]=getname(int(ins[i+1].op_str.lstrip('#'),0)); pend_imm=None
    elif m=='movw' and o.startswith('r3, #'):
        pend_r3=int(o.split('#')[1],0)
    elif m=='cmp' and o=='r0, r3' and pend_r3 is not None:
        if i+1<len(ins) and ins[i+1].mnemonic=='beq':
            cases[pend_r3]=getname(int(ins[i+1].op_str.lstrip('#'),0))
        pend_r3=None
print('cases',len(cases),'min',min(cases),'max',max(cases))
bad=[k for k,n in cases.items() if not n]
print('bad',len(bad),bad[:10])
items=sorted(cases.items())
print('--- matches')
for k,n in items:
    U=(n or '').upper()
    if any(s in U for s in ('CHROME','GRAIN','SMOOTHSKIN','CEDIT','BLUE','FX')):
        print('ID %5d 0x%04X %s'%(k,k,n))

open('xfer/r50_msgids.txt','w').write('\n'.join('%5d 0x%04X %s'%(k,k,n) for k,n in items)+'\n')
for k,n in items:
    U=(n or '').upper()
    if any(s in U for s in ('EFFECT','COLOR','CHRO','CLARITY','C_','DRANGE','FILM')):
        print('SCAN %5d 0x%04X %s'%(k,k,n))
