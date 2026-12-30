import struct, sys
from capstone import *

D = open('xfer/xe3b2_fmxpp.bin', 'rb').read()
N = len(D)
AREA = 0x7818

def load_segs():
    segs = []
    o = 0x208
    while o + 20 <= 0x488:
        addr, ln, pad, fo, typ = struct.unpack_from('<IIIII', D, o)
        # type bit3 (0x8) marks a zero-filled region (no file payload)
        segs.append((addr, addr + ln, 0 if (typ & 8) else (AREA + fo), fo, typ))
        o += 20
    return segs

SEGS = load_segs()

def resolve(v):
    for a, b, p, fo, t in SEGS:
        if a <= v < b:
            return (a, b, p, fo, t, (p + v - a) if p else None)
    return None

def cstr(f, maxlen=48):
    if f is None or not (0 <= f < N):
        return None
    if f and D[f - 1] != 0:
        return None
    j = f
    while j < N and 32 <= D[j] < 127 and j - f < maxlen:
        j += 1
    if j - f < 2:
        return None
    if j < N and D[j] != 0:
        return None
    return D[f:j].decode()

def va2file(va):
    r = resolve(va)
    if r and r[5] is not None:
        return r[5]
    return None

def annot(va, word):
    if (word & 0x0FFF0000) not in (0x051F0000, 0x059F0000):
        return ''
    imm = word & 0xFFF
    lo_va = va + 8 + (imm if (word & 0x00800000) else -imm)
    r = resolve(lo_va)
    if not r or r[5] is None:
        return ''
    lw = struct.unpack_from('<I', D, r[5])[0]
    info = ''
    if 0x02E00000 <= lw < 0x03100000:
        t = resolve(lw)
        if t is None:
            info = '-> OUTSIDE(0x%08X)' % lw
        elif t[3] == 0:
            info = '-> BSS 0x%08X (+0x%X in seg)' % (lw, lw - t[0])
        else:
            s = cstr(t[5])
            info = '-> 0x%08X file 0x%X%s' % (lw, t[5], (' = %r' % s) if s else '')
    else:
        info = '-> 0x%08X' % lw
    return '   ; lit 0x%08X %s' % (lw, info)

def dump_file(off, size, base=None):
    # find runtime base of the file offset
    for a, b, p, fo, t in SEGS:
        if p and p <= off < b - a + p:
            base = a + (off - p)
            break
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    for i in md.disasm(D[off:off + size], base):
        f = i.address - base + off
        w = struct.unpack_from('<I', D, f)[0]
        print('f%05X %08X: %-8s %-34s%s' % (f, i.address, i.mnemonic, i.op_str, annot(i.address, w)))

if __name__ == '__main__':
    s = int(sys.argv[1], 0); e = int(sys.argv[2], 0)
    dump_file(s, e - s)
