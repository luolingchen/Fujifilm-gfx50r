import struct, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

p = open('xfer/50r/ffboot.bin', 'rb').read()
s5 = open('regions/section-5.bin', 'rb').read(); B5 = 0xB71000
s6 = open('regions/section-6.bin', 'rb').read(); B6 = 0x1670000
raw = open('GXUP0002.DAT', 'rb').read(); inv = bytes(b ^ 0xFF for b in raw)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)


def parse(off):
    c = struct.unpack_from('<I', p, off)[0]; q = off + 4; out = []
    for k in range(c):
        a, l = struct.unpack_from('<II', p, q); q += 8; a4 = (l + 3) & ~3
        sig = p[q:q + l]; q += a4; rep = p[q:q + l]; q += a4
        out.append((a, l, sig, rep))
    return out


def buf_at(addr, shift=0):
    if B5 <= addr < B5 + len(s5):
        return s5, addr - B5
    if B6 <= addr + shift < B6 + len(s6):
        return s6, addr + shift - B6
    return None, 0


def utf16_at(addr, n=60):
    if 0x1AD682C <= addr < 0x2A38000:
        s = inv[addr:addr + n * 2]
        txt = s.decode('utf-16-le', errors='replace')
        txt = ''.join(c if 32 <= ord(c) < 0xFFFD else ' ' for c in txt)
        return txt[:44].strip()
    return None


def scan(addr, shift=0, limit=240):
    d, o = buf_at(addr, shift)
    if d is None:
        print('    <no data>')
        return
    last_mw = None
    for i in md.disasm(d[o:o + limit * 4], addr):
        if i.mnemonic == 'movw':
            try:
                rd = i.op_str.split(',')[0].strip()
                imm = int(i.op_str.split('#')[1], 16)
                last_mw = (rd, imm)
            except Exception:
                last_mw = None
        elif i.mnemonic == 'movt' and last_mw:
            try:
                rd = i.op_str.split(',')[0].strip()
                hi = int(i.op_str.split('#')[1], 16)
                if rd == last_mw[0]:
                    v = (hi << 16) | last_mw[1]
                    t = utf16_at(v)
                    if t:
                        print('    -> 0x%X  %r' % (v, t))
            except Exception:
                pass
            last_mw = None
        else:
            last_mw = None


if sys.argv[1:] == ['b']:
    B = parse(0x23354)
    for k, (a, l, sig, rep) in enumerate(B):
        print('B[%d] @0x%X' % (k, a))
        scan(a, 0xC000, 140)
else:
    A = parse(0x23000)
    for k, (a, l, sig, rep) in enumerate(A):
        print('A[%d] @0x%X' % (k, a))
        scan(a, 0, 260)
    B = parse(0x23354)
    for k, (a, l, sig, rep) in enumerate(B):
        print('B[%d] @0x%X' % (k, a))
        scan(a, 0xC000, 140)
