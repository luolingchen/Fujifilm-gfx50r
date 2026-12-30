#!/usr/bin/env python3
# 50R 资源区文本反查工具
#
# 用法:
#   python 50r_strlookup.py "COLOR CHROME EFFECT"
#   python 50r_strlookup.py --off 0x6BAC58
#
# 背景: r50_full.bin = GXUP0002.DAT XOR 0xFF (raw unpacked file image).
# 资源区在 0x1AE0000..0x2300000 (段表 8 项不覆盖), 内容是「条目流」:
#   - 内联 UTF-16LE 字符串 (以 0x0000 结尾, 对齐到 4)
#   - 8B 记录  {u32 off, u32 attr}   attr 高16 = 1..7 (样式/组), 低16 <= 0x300
#   - 12B 记录 {u32 off, u16 100, u16 100, u32 flags}  flags 0..7
# 记录的 off 是「块内偏移」, 字符串地址 = B + off, B = 0x148025C.
# 注意: 资源区本身不含菜单 item id; 这里只做「文本 -> 副本/引用记录/所在块」的反查。
import struct, sys

B = 0x148025C
REGION = (0x1AE0000, 0x2300000)

def load(path='r50_full.bin'):
    return open(path, 'rb').read()

def read_u16str(d, va, maxc=120):
    if not (0 <= va < len(d) - 2):
        return None
    j = va
    out = []
    while j + 1 < len(d):
        w = d[j] | (d[j + 1] << 8)
        if w == 0:
            return ''.join(out) if out else None
        if (w < 0x20 and w not in (9, 10, 13)) or w == 0xFFFF:
            return None
        out.append(chr(w)); j += 2
        if len(out) > maxc:
            return None
    return None

def describe_record(d, p):
    """若 p 处是 8B/12B 记录, 返回 (kind, off, field2, target_text)."""
    if p + 12 <= len(d):
        off, x, y, fl = struct.unpack_from('<IHHI', d, p)
        if 0x500000 <= off <= 0x7FFFFF and x == 100 and y == 100 and fl <= 7:
            t = read_u16str(d, B + off)
            return ('12B', off, fl, t)
    if p + 8 <= len(d):
        off, attr = struct.unpack_from('<II', d, p)
        if 0x500000 <= off <= 0x7FFFFF and 1 <= (attr >> 16) <= 7 and (attr & 0xFFFF) <= 0x300:
            t = read_u16str(d, B + off)
            return ('8B', off, attr, t)
    return None

def find_copies(d, text):
    pat = text.encode('utf-16-le')
    res = []
    i = -1
    while True:
        i = d.find(pat, i + 1)
        if i < 0:
            break
        res.append(i)
    return res

def find_refs(d, off):
    """找所有引用 off 的记录 (8B 或 12B, 允许 off 在记录首字段)."""
    pat = struct.pack('<I', off)
    res = []
    i = -1
    while True:
        i = d.find(pat, i + 1)
        if i < 0:
            break
        r = describe_record(d, i)
        if r and r[1] == off and r[3] is not None:
            res.append((i,) + r)
            continue
        if i >= 8:
            r = describe_record(d, i - 8)
            if r and r[1] == off and r[3] is not None and r[0] == '8B':
                res.append((i - 8,) + r)
    return sorted(set(res))

def max_run(d, p, step, same_attr=True, base_attr=None):
    """从 p 向前/向后数同类型(且同 attr)记录的连续段."""
    def ok(q):
        r = describe_record(d, q)
        if not r:
            return False
        if r[0] != ('12B' if step == 12 else '8B'):
            return False
        if same_attr and base_attr is not None and r[2] != base_attr:
            return False
        return True
    lo = p
    while ok(lo - step):
        lo -= step
    hi = p
    while ok(hi + step):
        hi += step
    return lo, hi

def main():
    args = sys.argv[1:]
    d = load()
    if not args:
        print(__doc__ or 'usage: 50r_strlookup.py "TEXT" | --off 0x6BAC58')
        return
    if args[0] == '--off':
        off = int(args[1], 16)
        copies = [B + off]
        text = read_u16str(d, B + off) or '?'
        print('off 0x%X -> va 0x%X  text %r' % (off, B + off, text))
    else:
        text = ' '.join(args)
        copies = find_copies(d, text)
        print('%r : %d copies' % (text, len(copies)))
    for c in copies:
        off = c - B
        print('\ncopy @0x%X off=0x%X' % (c, off))
        refs = find_refs(d, off)
        print('  refs: %d' % len(refs))
        for p, kind, o, f2, t in refs:
            step = 12 if kind == '12B' else 8
            if kind == '8B':
                lo, hi = max_run(d, p, 8, True, f2)
                extra = ' attr=0x%08X (hi=%d lo=%d) run 0x%X..0x%X n=%d' % (
                    f2, f2 >> 16, f2 & 0xFFFF, lo, hi, (hi - lo) // 8 + 1)
            else:
                extra = ' flags=%d' % f2
            print('    %s @0x%X%s -> %r' % (kind, p, extra, (t or '')[:60]))
    # also: records pointing to a record that itself points to text (indirection)
    if len(copies) == 1:
        off = copies[0] - B
        for p, kind, o, f2, t in find_refs(d, off):
            if kind == '12B':
                roff = p - B
                for p2, k2, o2, f22, t2 in find_refs(d, roff):
                    print('    indirection: %s @0x%X -> rec 0x%X (%s)' % (k2, p2, p, kind))

if __name__ == '__main__':
    main()
