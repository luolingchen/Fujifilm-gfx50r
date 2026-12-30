import struct
D = open('xfer/xe3b2_fmxpp.bin', 'rb').read()
# scan FM_XPP for literal words in app range 0x00C00000..0x01000000
hits = []
for o in range(0, len(D) - 3, 4):
    v = struct.unpack_from('<I', D, o)[0]
    if 0x00C00000 <= v < 0x01000000:
        hits.append((o, v))
print('lits in app range:', len(hits))
S5 = open('xe3_s5.bin', 'rb').read()
BASE = 0xB51000
for o, v in hits[:80]:
    off = v - BASE
    ok = 0 <= off < len(S5)
    w = struct.unpack_from('<I', S5, off)[0] if ok else 0
    print('%06X -> %08X  off %s  word %08X %s' % (o, v, hex(off) if ok else '-', w,
          'PUSH' if (w & 0xFFFF4000) == 0xE92D4000 else ''))
