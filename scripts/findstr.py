import sys,re
def scan(path, keys):
    d=open(path,'rb').read()
    n=len(d)
    # 1) plain utf-16le
    for k in keys:
        b=k.encode('utf-16-le')
        for m in re.finditer(re.escape(b), d):
            print('[plain] %-10s @0x%X' % (k, m.start()))
    # 2) inverted utf-16le
    inv=bytes(x^0xFF for x in d)
    for k in keys:
        b=k.encode('utf-16-le')
        for m in re.finditer(re.escape(b), inv):
            print('[inv  ] %-10s @0x%X' % (k, m.start()))
keys=['彩色FX','FX蓝','FX藍','彩色效果','蓝色(低)','蓝色(高)','藍色(低)','藍色(高)','彩色','色效果','ＣＨＲＯＭＥ','CHROME FX','FX 蓝']
print('##### XE3')
scan(r'C:/Users/luoli/Downloads/FWUP0014.DAT', keys)
print('##### 50R')
scan(r'D:/Aiwork/GXUP0002.DAT', keys)
