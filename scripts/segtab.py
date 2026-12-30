import struct,sys
def dump(path,taboff=0x1202C0,n=16):
    d=open(path,'rb').read(0x121000)
    print('==',path,len(open(path,'rb').read()))
    for i in range(n):
        e=d[taboff+i*0x24:taboff+(i+1)*0x24]
        w=struct.unpack('<9I',e)
        print(' entry%2d:'%i,' '.join('%08x'%x for x in w))
dump(sys.argv[1] if len(sys.argv)>1 else r'C:/Users/luoli/Downloads/FWUP0014.DAT')
dump(r'D:/Aiwork/GXUP0002.DAT')
