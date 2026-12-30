import re,sys
def find_in(buf, s):
    b=s.encode('utf-16-le'); inv=bytes(x^0xFF for x in b)
    hits=[]
    for tag,pat in (('plain',b),('inv',inv)):
        for m in re.finditer(re.escape(pat), buf): hits.append((tag,m.start()))
    return hits
for name,path in [('s5',r'D:/Aiwork/regions/section-5.bin'),('s6',r'D:/Aiwork/regions/section-6.bin'),('s7',r'D:/Aiwork/regions/section-7.bin'),('s1',r'D:/Aiwork/regions/section-1.bin'),('s2',r'D:/Aiwork/regions/section-2.bin'),('s3',r'D:/Aiwork/regions/section-3.bin'),('s4',r'D:/Aiwork/regions/section-4.bin')]:
    d=open(path,'rb').read()
    for s in ['局部色彩（蓝）','蓝色(低)','彩色效果']:
        h=find_in(d,s)
        if h: print(name,s,h[:6])
