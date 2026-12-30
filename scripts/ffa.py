import struct, sys
from capstone import *

D = open('xfer/xe3b2_ffboot.bin', 'rb').read()
RAM = 0x1F638          # ram = file + RAM  (for file 0x0..0x2D50 low image)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)


def s_at(f):
    if not (0 <= f < len(D)):
        return None
    e = D.find(b'\0', f)
    s = D[f:e if e > 0 else f + 32]
    if len(s) >= 2 and all(32 <= c < 127 for c in s):
        return s.decode()
    return None


def word(a):
    if 0 <= a <= len(D) - 4:
        return struct.unpack_from('<I', D, a)[0]
    return None


def annot(a):
    w = word(a)
    if w is None:
        return ''
    # ldr Rt,[pc,#imm] : bits27:20 == 0x5F (U=1) / 0x51 (U=0), Rn=1111
    if (w & 0x0FFF0000) in (0x051F0000, 0x059F0000):
        imm = w & 0xFFF
        lo = a + 8 + (imm if (w & 0x00800000) else -imm)
        v = word(lo)
        if v is None:
            return ''
        info = []
        f = v - RAM
        s = s_at(f) if 0 <= f < len(D) else None
        if s:
            info.append('str@%X=%r' % (f, s))
        if 0x1F638 <= v < 0x1F638 + 0x10600:
            info.append('ram_file=%X' % (v - RAM))
        info.append('word@%X=%08X' % (lo, v))
        return '   ; [%X]->0x%08X %s' % (lo, v, ' '.join(info))
    return ''


def dump(off, size, base=None):
    if base is None:
        base = RAM  # ram addr displayed as 0x01F638+off
    for i in md.disasm(D[off:off + size], base + off):
        f = i.address - base
        print('f%04X %05X: %-8s %-32s%s' % (f, i.address, i.mnemonic, i.op_str, annot(f)))


if __name__ == '__main__':
    s = int(sys.argv[1], 0)
    e = int(sys.argv[2], 0)
    dump(s, e - s)
