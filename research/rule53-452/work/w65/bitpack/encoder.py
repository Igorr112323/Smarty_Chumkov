"""Build-time encoding, no file I/O. Both encoders require an exact parent value."""
import lzma
import math
import struct


def require(ok, message):
    if not ok:
        raise ValueError(message)


def xz(data):
    return lzma.compress(data, format=lzma.FORMAT_XZ, preset=6, check=lzma.CHECK_CRC64)


def encode_style(obj):
    require(type(obj) is dict and len(obj) == 2 and 'vocab' in obj, 'style shape')
    key = next(k for k in obj if k != 'vocab')
    head, vocab = obj[key], obj['vocab']
    require(type(head) is dict and set(head) == {'b', 'mu', 'sd', 'w'}, 'style head')
    require(type(vocab) is list and type(key) is str and key and '\0' not in key and
            all(type(t) is str and '\0' not in t for t in vocab), 'vocabulary shape')
    m = len(head['w'])
    require(m and all(type(head[k]) is list and len(head[k]) == m for k in ('mu','sd','w')),
            'style dimensions')
    values = [head['b'], *head['mu'], *head['sd'], *head['w']]
    require(all(type(v) == float and math.isfinite(v) for v in values), 'non-binary64 value')
    body = struct.pack('<4sHH%dd' % len(values), b'S65W', m, len(vocab), *values)
    return xz(body + '\0'.join((key, *vocab)).encode('utf-8'))


def separate(raw, mode):
    require(mode in ('A', 'B', 'C', 'D'), 'unknown mode')
    magic, width, k, nt = struct.unpack_from('<4sHHH', raw)
    require(magic == b'R65A' and nt == 192, 'forest header')
    start = {'A': b'R', 'B': b'G', 'C': b'T', 'D': b'U'}[mode]
    header = bytearray(start + raw[1:10])
    pos = 10 + 24*k
    y = raw[10:pos]
    cols, refs, children, cuts = (bytearray() for _ in range(4))
    for _ in range(nt):
        size = struct.unpack_from('<H', raw, pos)[0]
        require(size % 2, 'tree size')
        header += raw[pos:pos+2]
        pos += 2
        tree = []
        for j in range(size):
            col, dest = struct.unpack_from('<BH', raw, pos)
            cols.append(col)
            pos += 3
            tree.append((col, dest))
            if col == 255:
                require(dest < k, 'leaf index')
                refs += raw[pos-2:pos]
            else:
                require(col < width, 'column index')
                children += raw[pos-2:pos]
                cuts += raw[pos:pos+8]
                pos += 8
        if mode in ('C', 'D'):
            ends = [0]*size
            for j in range(size-1, -1, -1):
                col, dest = tree[j]
                if col == 255:
                    ends[j] = j+1
                else:
                    require(j+1 < size and ends[j+1] == dest and dest < size, 'non-preorder child')
                    ends[j] = ends[dest]
            require(ends[0] == size, 'tree shape')
    require(pos == len(raw), 'forest length')
    if mode != 'A':
        y = b''.join(y[offset+j:offset+j+8] for j in (0, 8, 16) for offset in range(0, len(y), 24))
    if mode in ('C', 'D'):
        children.clear()
    if mode == 'D':
        cuts = b''.join(cuts[i::8] for i in range(8))
    return b''.join((header, y, cols, refs, children, cuts))


def encode_answer(raw, mode):
    return xz(separate(raw, mode))
