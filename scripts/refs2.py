import struct, sys
D = open('xfer/xe3b2_fmxpp.bin', 'rb').read()
SEGS = []
o = 0x208
while o + 20 <= 0x488:
    a, l, pad, fo, t = struct.unpack_from('<IIIII', D, o)
    SEGS.append((a, a + l, 0 if (t & 8) else 0x7818 + fo, t))
    o += 20

TARGETS = [int(x, 0) for x in sys.argv[1:]]

for a, b, p, t in SEGS:
    if not (p and (t & 1)):
        continue
    n = b - a
    W = [struct.unpack_from('<I', D, p + k)[0] for k in range(0, n - 3, 4)]
    for k, w in enumerate(W):
        if (w & 0x0E000000) == 0x0A000000 or (w & 0xFE000000) == 0xFA000000:
            imm = w & 0xFFFFFF
            if imm & 0x800000:
                imm -= 0x1000000
            tgt = a + k * 4 + 8 + (imm << 2)
            if tgt in TARGETS:
                print('CALL  %08X -> %08X' % (a + k * 4, tgt))
    for k in range(len(W) - 1):
        w = W[k]
        if (w & 0xFFF00000) == 0xE3000000:
            rd = (w >> 12) & 0xF
            imm16 = (w & 0xFFF) | ((w >> 4) & 0xF000)
            for j in range(k + 1, min(k + 6, len(W))):
                w2 = W[j]
                if (w2 & 0xFFF00000) == 0xE3400000 and ((w2 >> 12) & 0xF) == rd:
                    imm2 = (w2 & 0xFFF) | ((w2 >> 4) & 0xF000)
                    v = (imm2 << 16) | imm16
                    if v in TARGETS:
                        print('ADDR  %08X (via %08X/%08X) -> %08X' % (a + k * 4, a + k * 4, a + j * 4, v))
