import sys,re
def dump(path, off, before=0x200, after=0x600):
    d=open(path,'rb').read()
    s=off-before; e=off+after
    seg=bytes(x^0xFF for x in d[s:e])
    txt=seg.decode('utf-16-le',errors='replace')
    # keep runs of CJK/ASCII printable, split on weird chars
    runs=[]; cur=[]; st=0
    for i,ch in enumerate(txt):
        o=s+i*2
        ok = ('\u4e00'<=ch<='\u9fff') or ('\u3000'<=ch<='\u303f') or ('\uff00'<=ch<='\uffef') or ch.isalnum() or ch in '()（）/+-,.: %'
        if ok:
            if not cur: st=o
            cur.append(ch)
        else:
            if len(cur)>=2: runs.append((st,''.join(cur)))
            cur=[]
    if len(cur)>=2: runs.append((st,''.join(cur)))
    for o,t in runs: print('  0x%X %r'%(o,t))
if __name__=='__main__':
    dump(sys.argv[1], int(sys.argv[2],0), int(sys.argv[3],0) if len(sys.argv)>3 else 0x200, int(sys.argv[4],0) if len(sys.argv)>4 else 0x600)
