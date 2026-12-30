import struct, sys
from capstone import *

D = open('xe3_s5.bin', 'rb').read()
BASE = 0xB51000

def dump(va, n, base=BASE):
    off = va - base
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    for i in md.disasm(D[off:off + n], va):
        print('%08X: %-8s %s' % (i.address, i.mnemonic, i.op_str))

if __name__ == '__main__':
    a = int(sys.argv[1], 0); n = int(sys.argv[2], 0)
    dump(a, n)
