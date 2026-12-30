import struct,sys
def dump(path,taboff=0x1202C0,n=8):
    d=open(path,'rb').read(0x121000)
    print('==',path)
    for i in range(n):
        e=bytes(b^0xFF for b in d[taboff+i*0x24:taboff+(i+1)*0x24])
        be=struct.unpack('>9I',e); le=struct.unpack('<9I',e)
        print(' e%d BE:'%i,' '.join('%08x'%x for x in be))
        print('    LE:',' '.join('%08x'%x for x in le))
dump(r'C:/Users/luoli/Downloads/FWUP0014.DAT')
dump(r'D:/Aiwork/GXUP0002.DAT')
