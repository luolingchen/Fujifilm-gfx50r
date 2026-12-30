import struct, sys

def decode_method4(src, mask=0):
    w = lambda o: struct.unpack_from("<I", src, o)[0] ^ mask
    unpacked, packed, pages = w(0), w(4), w(8)
    assert w(12) == 0x4000, hex(w(12))
    assert w(16) == 4, w(16)
    body = src[20:packed]
    out = bytearray()
    pos = 0
    while pos < len(body):
        cmd = body[pos] ^ mask
        pos += 1
        if cmd < 0x80:
            assert cmd > 0
            lit = body[pos:pos + cmd]
            out += lit if mask == 0 else bytes(b ^ mask for b in lit)
            pos += cmd
        else:
            second = body[pos] ^ mask
            pos += 1
            distance = ((cmd & 0x7F) << 4) | (second >> 4)
            length = second & 0x0F
            assert distance > 0 and distance <= len(out) and length > 0
            start = len(out) - distance
            if distance == 1:
                out += bytes([out[start]]) * length
            else:
                end = len(out) + length
                while len(out) < end:
                    take = min(len(out) - start, end - len(out))
                    out += out[start:start + take]
    assert len(out) == unpacked, (len(out), unpacked)
    return bytes(out)

if __name__ == '__main__':
    dat, off, out = sys.argv[1], int(sys.argv[2], 0), sys.argv[3]
    raw = open(dat, 'rb').read()
    inv = bytes(b ^ 0xFF for b in raw)
    data = decode_method4(inv[off:off + 0x400000], 0)
    open(out, 'wb').write(data)
    print(out, len(data), hex(len(data)))
