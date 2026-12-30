import struct, sys


def scan(path, base, lo, hi):
    d = open(path, 'rb').read()
    n = len(d) // 4
    w = struct.unpack_from('<%dI' % n, d, 0)
    res = []
    i = 0
    while i < n:
        x = w[i]
        # ARM movw: cond 0011 0000 imm4 Rd imm12
        if (x & 0x0FF00000) == 0x03000000:
            imm16 = ((x >> 16) & 0xF) << 12 | (x & 0xFFF)
            rd = (x >> 12) & 0xF
            for j in range(i + 1, min(i + 4, n)):
                y = w[j]
                if (y & 0x0FF00000) == 0x03400000 and ((y >> 12) & 0xF) == rd:
                    full = ((((y >> 16) & 0xF) << 12 | (y & 0xFFF)) << 16) | imm16
                    if lo <= full < hi:
                        res.append((base + i * 4, full, rd))
                    break
        i += 1
    return res


if __name__ == '__main__':
    segs = [('regions/section-5.bin', 0xB71000), ('regions/section-6.bin', 0x1664000),
            ('regions/section-7.bin', 0x0), ('regions/section-1.bin', 0x1E0000),
            ('regions/section-2.bin', 0x6F0000), ('regions/section-3.bin', 0x970400),
            ('regions/section-4.bin', 0xA70400)]
    tot = 0
    for path, base in segs:
        r = scan(path, base, 0x1900000, 0x2100000)
        tot += len(r)
        print(path, len(r))
        for a, v, rd in r[:10]:
            print('   @0x%X r%d -> 0x%X' % (a, rd, v))
    print('total', tot)
