import sys
def strings_near(path, off, before=0x600, after=0x600, inv=True):
    d=open(path,'rb').read()
    s=off-before; e=off+after
    seg=d[s:e]
    if inv: seg=bytes(x^0xFF for x in seg)
    txt=seg.decode('utf-16-le',errors='replace')
    out=[];cur=[]
    for i,ch in enumerate(txt):
        o=s+i*2
        if 0x20<=ord(ch)<0xFFFD and ch not in '\uFFFD':
            cur.append(ch)
        else:
            if len(cur)>=1:
                out.append((o-len(cur)*2,''.join(cur)))
            cur=[]
    if cur: out.append((e-len(cur)*2,''.join(cur)))
    for o,t in out:
        if len(t)>=1: print('  0x%X %r'%(o,t))
print("=== XE3 around 0x1A25CA2")
strings_near(r'C:/Users/luoli/Downloads/FWUP0014.DAT',0x1A25CA2,0x400,0x500)
print("=== 50R around 0x1D319DE")
strings_near(r'D:/Aiwork/GXUP0002.DAT',0x1D319DE,0x400,0x500)
