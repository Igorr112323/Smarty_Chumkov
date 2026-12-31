"""Build-time numeric lanes. Preserve punctuation, exact literals, types and signed zero."""
import hashlib
import json
import re
import struct
import zlib

TOKEN = re.compile(rb'"(?:\\.|[^"\\])*"|-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[Ee][+-]?[0-9]+)?')
LIMIT = 1 << 20
MAGIC = b'L65a'


def pieces(raw):
    if type(raw) is not bytes or not 0 < len(raw) <= LIMIT:
        raise ValueError('Expected nonempty JSON bytes within 1 MiB')
    json.loads(raw.decode('utf-8'))
    result = []
    prev = 0
    for found in TOKEN.finditer(raw):
        token = found[0]
        if token.startswith(b'"'):
            continue
        if b'.' in token or b'e' in token.lower():
            value = float(token)
            if repr(value).encode() != token:
                continue
            value = struct.pack('>d', value)
        else:
            if len(token)>11:
                continue
            value = int(token)
            if not -(1<<30) <= value < (1<<30) or str(value).encode()!=token:
                continue
        result.append((raw[prev:found.start()], token, value))
        prev = found.end()
    return result, raw[prev:]


def plane(values, width):
    return b''.join(values[j::width] for j in range(width))


def lanes(parts, imode, rmode):
    if imode not in range(6) or rmode not in range(4):
        raise ValueError('Profile')
    shape = bytearray()
    ints, refs, doubles = bytearray(), bytearray(), bytearray()
    indices = {}
    last_i = last_ref = 0
    records, trailing = parts
    for prefix, token, value in records:
        shape += prefix
        if type(value) is int:
            if not imode:
                shape += token
                continue
            shape.append(1)
            x = value
            if imode in (3,4):
                x -= last_i
            if imode == 5:
                x ^= last_i
            if imode in (2,4):
                ints += struct.pack('>I', x*2 if x>=0 else -1-2*x)
            else:
                ints += struct.pack('>i', x)
            last_i = value
        elif rmode and value in indices:
            shape.append(3)
            ref = indices[value]
            pos = (ref, len(doubles)//8-ref, ref-last_ref)[rmode-1]
            refs += struct.pack('>i',pos)
            last_ref = ref
        else:
            shape.append(2)
            if rmode:
                indices[value] = len(doubles)//8
            doubles += value
    shape += trailing
    return bytes(shape), plane(ints,4), plane(refs,4), plane(doubles,8)


def assemble(raw, channels, profile):
    imode, rmode, high, compression = profile
    if high not in (1,2,8) or compression not in (0,1,2) or (not compression and high!=8):
        raise ValueError('Compression')
    shape, integers, refs, doubles = channels
    n = len(doubles)//8 * high
    front = shape+integers+refs+doubles[:n]
    if compression:
        mode = zlib.Z_DEFAULT_STRATEGY if compression==1 else zlib.Z_FILTERED
        compressor = zlib.compressobj(9,zlib.DEFLATED,15,8,mode)
        front = compressor.compress(front)+compressor.flush()
    header = struct.pack('>4s4BII',MAGIC,imode,rmode,high,compression,len(raw),len(shape))
    body = hashlib.sha256(raw).digest()+header+front+doubles[n:]
    return hashlib.sha256(body).digest()+body


def pack(raw, profile):
    return assemble(raw,lanes(pieces(raw),profile[0],profile[1]),profile)
