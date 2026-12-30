import struct, sys


def scan(path, base, lo, hi, verbose=0):
    d = open(path, 'rb').read()
    n = len(d) // 4
    w = struct.unpack_from('<%dI' % n, d, 0)
    res = []
    i = 0
    while i < n:
        x = w[i]
        if (x & 0xF6F08000) == 0xF2400000:
            imm4 = (x >> 16) & 0xF
            i_bit = (x >> 26) & 1
            imm3 = (x >> 12) & 0x7
            rd = (x >> 8) & 0xF
            imm8 = x & 0xFF
            imm16 = (imm4 << 12) | (i_bit << 11) | (imm3 << 8) | imm8
            for j in range(i + 1, min(i + 5, n)):
                y = w[j]
                if (y & 0xF6F08000) == 0xF2C00000:
                    rd2 = (y >> 8) & 0xF
                    if rd2 != rd:
                        continue
                    h4 = (y >> 16) & 0xF
                    hi_bit = (y >> 26) & 1
                    h3 = (y >> 12) & 0x7
                    h8 = y & 0xFF
                    imm16b = (h4 << 12) | (hi_bit << 11) | (h3 << 8) | h8
                    full = (imm16b << 16) | imm16
                    if lo <= full < hi:
                        res.append((base + i * 4, full, rd))
                    break
        i += 1
    return res


if __name__ == '__main__':
    segs = [('regions/section-5.bin', 0xB71000), ('regions/section-6.bin', 0x1664000), ('regions/section-7.bin', 0x0), ('regions/section-1.bin', 0x1E0000)]
    for path, base in segs:
        r = scan(path, base, 0x1900000, 0x2100000)
        print(path, len(r))
        for a, v, rd in r[:15]:
            print('   @0x%X r%d -> 0x%X' % (a, rd, v))
