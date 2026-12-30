import re,sys
def strings(path, out):
    d=open(path,'rb').read()
    inv=bytes(x^0xFF for x in d)
    res=[]
    for tag,buf in (('P',d),('I',inv)):
        # utf16le runs
        for m in re.finditer(rb'(?:[\x20-\x7e]\x00|[\x00-\xff][\x4e-\x9f]|[\x00-\xff][\x30\x20\xff]){3,}\x00\x00', buf):
            pass
    # simpler: scan both, decode wide, regex on unicode text
    for tag,buf in (('P',d),('I',inv)):
        t=buf.decode('utf-16-le',errors='replace')
        for m in re.finditer(r'[\u0020-\u007e\u00a0-\u02ff\u2000-\u206f\u3000-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uff00-\uffef]{3,}', t):
            s=m.group()
            if any('\u4e00'<=c<='\u9fff' for c in s) or (len(s)>=5 and any(c.isalpha() for c in s)):
                res.append((tag,m.start()*2,s))
    with open(out,'w',encoding='utf-8') as f:
        for tag,o,s in res:
            f.write('%s\t0x%X\t%s\n'%(tag,o,s))
    print(out,len(res))
strings(r'C:/Users/luoli/Downloads/FWUP0014.DAT','xfer/xe3_strings.txt')
strings(r'D:/Aiwork/GXUP0002.DAT','xfer/r50_strings.txt')
