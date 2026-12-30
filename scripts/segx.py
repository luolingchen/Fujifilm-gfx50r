import struct
from collections import Counter
d = open('xfer/xe3b2_fmxpp.bin', 'rb').read()
N = len(d)

def load_recs():
    recs = []
    o = 0x208
    while o + 20 <= 0x488:
        addr, ln, pad, fo, typ = struct.unpack_from('<IIIII', d, o)
        recs.append((addr, ln, fo, typ))
        o += 20
    return recs

def main():
    recs = load_recs()
    segs = [(a, a + l, t, fo) for a, l, fo, t in recs]
    print('segments:')
    for s in segs:
        print('  %08X-%08X type=%2d fo=%06X%s' % (s[0], s[1], s[2], s[3], '' if s[3] else '  (no payload)'))

    def inseg(v):
        for a, b, t, fo in segs:
            if a <= v < b:
                return t
        return None

    ptrs = Counter()
    for addr, ln, fo, typ in recs:
        if fo == 0:
            continue
        p = 0x4E8 + fo
        for k in range(0, ln - 3, 4):
            v = struct.unpack_from('<I', d, p + k)[0]
            if 0x02E00000 <= v < 0x03100000:
                ptrs[v] += 1
    print('pointer-like distinct:', len(ptrs), 'total', sum(ptrs.values()))
    unk = Counter({v: c for v, c in ptrs.items() if inseg(v) is None})
    print('unknown (outside segments):', len(unk), 'total', sum(unk.values()))

    tail0 = 0x31C88
    starts = []
    i = tail0
    while i < N:
        if 32 <= d[i] < 127 and (i == 0 or d[i - 1] == 0):
            j = i
            while j < N and 32 <= d[j] < 127:
                j += 1
            if j - i >= 3:
                starts.append(i)
            i = j
        else:
            i += 1
    print('tail string starts:', len(starts))
    cand = Counter()
    for v, c in unk.items():
        for f in starts:
            T = v - f
            if 0x02E00000 <= T <= 0x03000000:
                cand[T] += 1
    for T, n in cand.most_common(12):
        print('T=%08X hits=%d' % (T, n))
    print('sample unknown values:')
    for v, c in unk.most_common(20):
        print('  %08X x%d' % (v, c))

if __name__ == '__main__':
    main()
