import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

p = open('xfer/50r/ffboot.bin', 'rb').read()
s5 = open('regions/section-5.bin', 'rb').read(); B5 = 0xB71000
s6 = open('regions/section-6.bin', 'rb').read(); B6 = 0x167C000
raw = open('GXUP0002.DAT', 'rb').read(); inv = bytes(b ^ 0xFF for b in raw)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)


def body(addr, buf, base, limit=150):
    o = addr - base
    out = []
    for i in md.disasm(buf[o:o + limit * 4], addr):
        out.append(i)
        if i.mnemonic == 'bx' and 'lr' in i.op_str:
            break
        if i.mnemonic == 'pop' and 'pc' in i.op_str:
            break
    return out


def strs(insns):
    res = []
    mw = None
    for i in insns:
        if i.mnemonic == 'movw':
            try:
                mw = (i.op_str.split(',')[0].strip(), int(i.op_str.split('#')[1], 16))
            except Exception:
                mw = None
        elif i.mnemonic == 'movt' and mw:
            try:
                rd = i.op_str.split(',')[0].strip()
                hi = int(i.op_str.split('#')[1], 16)
                if rd == mw[0]:
                    v = (hi << 16) | mw[1]
                    if 0x1AD682C <= v < 0x2A38000:
                        t = inv[v:v + 80].decode('utf-16-le', errors='replace')
                        t = ''.join(c if 32 <= ord(c) < 0xFFFD else '.' for c in t)
                        res.append((v, t))
            except Exception:
                pass
            mw = None
        else:
            mw = None
    return res


for addr in (0x1852AFC, 0x1852D14, 0x1853CA0, 0x185A8EC, 0x17AF890):
    buf, base = (s6, B6) if addr >= 0x1670000 else (s5, B5)
    b = body(addr, buf, base)
    print('=== func 0x%X  (%d insns) ===' % (addr, len(b)))
    for v, t in strs(b):
        print('   0x%X %r' % (v, t))
