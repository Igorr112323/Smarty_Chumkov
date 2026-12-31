"""Lossless 65 resources. Verify each resource SHA before decoding."""
import struct


def _open(data):
    import lzma
    dec = lzma.LZMADecompressor(lzma.FORMAT_XZ, memlimit=64 << 20)
    buf = dec.decompress(data, max_length=2 << 20)
    if not dec.eof or dec.unused_data or dec.check != lzma.CHECK_CRC64:
        raise ValueError('XZ framing')
    return buf


def style(data):
    buf = _open(data)
    tag, width, count = struct.unpack_from('<4sHH', buf)
    if tag != b'S65W' or width == 0:
        raise ValueError('style format')
    size = 1 + 3*width
    values = struct.unpack_from('<%dd' % size, buf, 8)
    key, *vocab = buf[8+8*size:].decode('utf8').split('\0')
    if not key or key == 'vocab' or len(vocab) != count:
        raise ValueError('style dictionary')
    head = {'b': values[0]}
    for i, name in enumerate(('mu', 'sd', 'w')):
        head[name] = list(values[1+i*width:1+(i+1)*width])
    return {key: head, 'vocab': vocab}


def answer(data):
    buf = _open(data)
    tag, width, k, trees = struct.unpack_from('<4sHHH', buf)
    if tag not in (b'R65A', b'G65A', b'T65A', b'U65A') or trees != 192:
        raise ValueError('answer format')
    sizes = struct.unpack_from('<%dH' % trees, buf, 10)
    total = sum(sizes)
    branches = (total-trees)//2
    leaves = total-branches
    explicit = tag in (b'R65A', b'G65A')
    p = 10 + 2*trees
    if len(buf) != p + 24*k + total + 2*leaves + (10 if explicit else 8)*branches:
        raise ValueError('answer size')
    out = bytearray(b'R'+buf[1:10])
    if tag == b'R65A':
        out += buf[p:p+24*k]
    else:
        y = bytearray(24*k)
        for j in range(24):
            base = p + (j//8)*8*k
            y[j::24] = buf[base+j%8:base+8*k:8]
        out += y
    p += 24*k
    ref = p + total
    child = ref + 2*leaves
    cut = child + (2*branches if explicit else 0)
    if tag == b'U65A':
        tmp = bytearray(buf)
        for j in range(8):
            tmp[cut+j::8] = buf[cut+j*branches:cut+(j+1)*branches]
        buf = tmp
    left = ref
    for size in sizes:
        if size % 2 != 1:
            raise ValueError('tree size')
        out += struct.pack('<H', size)
        cols = buf[p:p+size]
        p += size
        if not explicit:
            ends = [0]*size
            for j in range(size-1, -1, -1):
                if cols[j] == 255:
                    ends[j] = j+1
                else:
                    ends[j] = ends[ends[j+1]]
            if ends[0] != size:
                raise ValueError('tree')
        for j, col in enumerate(cols):
            out.append(col)
            if col == 255:
                out += buf[ref:ref+2]
                ref += 2
            else:
                if explicit:
                    out += buf[child:child+2]
                    child += 2
                else:
                    out += struct.pack('<H', ends[j+1])
                out += buf[cut:cut+8]
                cut += 8
    if ref != left+2*leaves or cut != len(buf):
        raise ValueError('node count')
    return bytes(out)
