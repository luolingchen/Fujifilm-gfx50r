import struct
d=open('xfer/xe3b2_fmxpp.bin','rb').read()
n=len(d)//4
w=struct.unpack_from('<%dI'%n,d,0)
res={}
i=0
while i<n:
    x=w[i]
    if (x & 0x0FF00000)==0x03000000:
        imm16=((x>>16)&0xF)<<12 | (x&0xFFF); rd=(x>>12)&0xF
        for j in range(i+1,min(i+4,n)):
            y=w[j]
            if (y & 0x0FF00000)==0x03400000 and ((y>>12)&0xF)==rd:
                full=((((y>>16)&0xF)<<12)|(y&0xFFF))<<16 | imm16
                if 0x02F70000<=full<0x02FA0000:
                    res.setdefault(full,[]).append(i*4)
                break
    i+=1
print('distinct targets',len(res),'total refs',sum(len(v) for v in res.values()))
ks=sorted(res)
for k in ks[:80]:
    print(' 0x%08X  x%d  e.g.@%s'%(k,len(res[k]),[hex(a) for a in res[k][:3]]))
