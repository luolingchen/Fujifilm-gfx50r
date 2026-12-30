import re
for path,name in [(r'C:/Users/luoli/Downloads/FWUP0014.DAT','XE3'),(r'D:/Aiwork/GXUP0002.DAT','50R')]:
    d=open(path,'rb').read()
    inv=bytes(x^0xFF for x in d)
    print('#####',name)
    for tag,buf in (('plain',d),('inv',inv)):
        for kw in (b'CHROME', b'C\x00H\x00R\x00O\x00M\x00E\x00'):
            pass
    # ascii
    for m in re.finditer(rb'[\x20-\x7e]{4,}', d):
        s=m.group().decode()
        if 'CHROME' in s.upper():
            print(' [ascii] 0x%X %r'%(m.start(), s[:120]))
    # utf16
    t=d.decode('utf-16-le',errors='replace')
    for m in re.finditer('CHROME', t):
        o=m.start()*2
        print(' [u16  ] 0x%X %r'%(o, t[m.start()-30:m.start()+60].replace('\x00',' ')))
