import struct
from collections import defaultdict
D = open('xfer/xe3b2_fmxpp.bin', 'rb').read()
N = len(D)
SEGS = []
o = 0x208
while o + 20 <= 0x488:
    addr, ln, pad, fo, typ = struct.unpack_from('<IIIII', D, o)
    SEGS.append((addr, addr + ln, 0 if (typ & 8) else 0x7818 + fo, typ))
    o += 20

def resolve(v):
    for a, b, p, t in SEGS:
        if a <= v < b:
            return (a, b, p, t)
    return None

def cstr(f):
    if not (0 <= f < N): return None
    if f and D[f - 1] != 0: return None
    j = f
    while j < N and 32 <= D[j] < 127:
        j += 1
    if j - f < 2 or j >= N or D[j] != 0: return None
    return D[f:j].decode()

# gather all literals with their holder file offsets (payload words that are code-side literal pools)
refs = defaultdict(list)
for a, b, p, t in SEGS:
    if not p: continue
    for k in range(0, (b - a) - 3, 4):
        v = struct.unpack_from('<I', D, p + k)[0]
        r = resolve(v)
        if r and r[2] and (v & 3) == 0:
            s = cstr(r[2] + v - r[0])
            if s:
                refs[s].append((p + k, v))
for s in sorted(refs):
    print('%-40s n=%d  %s' % (s[:40], len(refs[s]), ', '.join('%X:%08X' % x for x in refs[s][:4])))
