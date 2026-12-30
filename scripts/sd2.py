import re
pat=re.compile(rb'(?:[\x20-\x7e]\x00|[\x00-\xff][\x4e-\x9f]|[\x00-\xff]\xff|[\x00-\xff][\x30]){3,}')
def dump(path,out):
    d=open(path,'rb').read()
    inv=bytes(x^0xFF for x in d)
    n=0
    with open(out,'w',encoding='utf-8') as f:
        for tag,buf in (('P',d),('I',inv)):
            for m in pat.finditer(buf):
                raw=m.group()
                try: s=raw.decode('utf-16-le')
                except: continue
                if any('\u4e00'<=c<='\u9fff' for c in s) or sum(c.isalpha() for c in s)>=5:
                    f.write('%s\t0x%X\t%s\n'%(tag,m.start(),s.replace('\t',' ')))
                    n+=1
    print(out,n)
dump(r'C:/Users/luoli/Downloads/FWUP0014.DAT','xfer/xe3_strings.txt')
dump(r'D:/Aiwork/GXUP0002.DAT','xfer/r50_strings.txt')
