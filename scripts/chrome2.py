import re
for path,name in [(r'C:/Users/luoli/Downloads/FWUP0014.DAT','XE3'),(r'D:/Aiwork/GXUP0002.DAT','50R')]:
    d=open(path,'rb').read()
    inv=bytes(x^0xFF for x in d)
    print('#####',name)
    for m in re.finditer(rb'[\x20-\x7e]{4,}', inv):
        s=m.group().decode()
        if 'CHROME' in s.upper():
            print(' [inv ascii] 0x%X %r'%(m.start(), s[:150]))
    t=inv.decode('utf-16-le',errors='replace')
    n=0
    for m in re.finditer('CHROME', t):
        print(' [inv u16] 0x%X %r'%(m.start()*2, t[max(0,m.start()-40):m.start()+70]))
        n+=1
    print('  inv-u16 CHROME count', n)
