import struct
from collections import Counter
d = open('xfer/xe3b2_fmxpp.bin', 'rb').read()
N = len(d)

def recs_at(area):
    recs = []
    o = 0x208
    while o + 20 <= 0x488:
        addr, ln, pad, fo, typ = struct.unpack_from('<IIIII', d, o)
        recs.append((addr, ln, fo, typ, area + fo))
        o += 20
    return recs

def clean_str(f):
    if not (0 <= f < N): return None
    if f and d[f - 1] != 0: return None
    j = f
    while j < N and 32 <= d[j] < 127:
        j += 1
    if j - f < 5: return None
    if j < N and d[j] != 0: return None
    return d[f:j].decode()

for area in (0x4E8, 0x7818):
    recs = recs_at(area)
    if max(p + l for a, l, fo, t, p in recs if fo) > N:
        print('area 0x%X: overrun' % area); continue
    segs = [(a, a + l, p, fo, t) for a, l, fo, t, p in recs]
    def resolve(v):
        for a, b, p, fo, t in segs:
            if a <= v < b:
                return p + (v - a) if fo else None
        return None
    lits = []
    for a, l, fo, t, p in recs:
        if not fo: continue
        for k in range(0, l - 3, 4):
            v = struct.unpack_from('<I', d, p + k)[0]
            if 0x02E00000 <= v < 0x03100000:
                lits.append(v)
    c = Counter(lits)
    hits = [(v, clean_str(resolve(v))) for v in c if resolve(v) is not None and clean_str(resolve(v))]
    print('area 0x%X: segs=%d lits=%d distinct=%d strhits=%d' % (area, len(segs), len(lits), len(c), len(hits)))
    for v, s in hits[:10]:
        print('    %08X -> %r' % (v, s))
