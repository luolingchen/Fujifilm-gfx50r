import struct, sys
D = open('xfer/xe3b2_fmxpp.bin', 'rb').read()
N = len(D)
SEGS = []
o = 0x208
while o + 20 <= 0x488:
    addr, ln, pad, fo, typ = struct.unpack_from('<IIIII', D, o)
    SEGS.append((addr, addr + ln, 0 if (typ & 8) else 0x7818 + fo, fo, typ))
    o += 20

def resolve(v):
    for a, b, p, fo, t in SEGS:
        if a <= v < b:
            return (a, b, p, fo, t)
    return None

def cstr(f, n=40):
    if f is None or not (0 <= f < N): return None
    if f and D[f - 1] != 0: return None
    j = f
    while j < N and 32 <= D[j] < 127 and j - f < n:
        j += 1
    if j - f < 2 or j >= N or D[j] != 0: return None
    return D[f:j].decode()

def desc(v):
    r = resolve(v)
    if r is None:
        return '0x%08X' % v
    a, b, p, fo, t = r
    if p == 0:
        return '0x%08X (BSS+0x%X)' % (v, v - a)
    f = p + v - a
    s = cstr(f)
    if s:
        return '0x%08X -> "%s"' % (v, s)
    return '0x%08X -> file 0x%X (seg %08X)' % (v, f, a)

def dump(lo, hi):
    o = lo
    while o < hi:
        w = struct.unpack_from('<I', D, o)[0]
        if w == 0:
            print('%06X  %08X  -' % (o, w))
        elif 0x00010000 <= w < 0x03100000 and resolve(w):
            print('%06X  %08X  %s' % (o, w, desc(w)))
        else:
            print('%06X  %08X' % (o, w))
        o += 4

if __name__ == '__main__':
    dump(int(sys.argv[1], 0), int(sys.argv[2], 0))
