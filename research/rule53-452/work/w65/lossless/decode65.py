def decode(blob,expected_sha256=None,raw_sha256=None,raw_size=None):
    import hashlib,struct,zlib
    H=hashlib.sha256
    def check(ok):
        if not ok:raise ValueError('Invalid numeric container')
    check(type(blob) is bytes and 80<len(blob)<=10486016)
    check(expected_sha256 is None or H(blob).hexdigest()==expected_sha256)
    check(H(blob[32:]).digest()==blob[:32] and blob[64:72]==b'L65a\2\3\2\2')
    n,s=struct.unpack_from('>II',blob,72)
    check(0<s<=n<=1048576 and len(blob)<=10*n+256)
    check(raw_size is None or raw_size==n)
    check(raw_sha256 is None or raw_sha256==blob[32:64].hex())
    z=zlib.decompressobj()
    try:d=z.decompress(blob[80:],5*s+1)
    except zlib.error:raise ValueError('Deflate') from None
    check(z.eof and not z.unconsumed_tail)
    shape=d[:s]
    a,b,c=map(shape.count,(1,2,3))
    check(s+2*(b+c)<=n and len(d)==s+4*(a+c)+2*b and len(z.unused_data)==6*b)
    d+=z.unused_data
    def lane(count,fmt,w=4):
        nonlocal s
        v=bytearray(count*w)
        for j in range(w):
            v[j::w]=d[s:s+count]
            s+=count
        return struct.iter_unpack(fmt,v)
    integers=lane(a,'>I')
    refs=lane(c,'>i')
    floats=lane(b,'>d',8)
    values=[]
    out=bytearray()
    idx=0
    for x in shape:
        if x>3:
            out.append(x)
            continue
        if x==1:
            u=next(integers)[0]
            check(u<2147483648)
            out+=str((u>>1)^-(u&1)).encode()
        elif x==2:
            f=next(floats)[0]
            check(f-f==0)
            values.append(repr(f).encode())
            out+=values[-1]
        else:
            check(x==3)
            idx+=next(refs)[0]
            check(0<=idx<len(values))
            out+=values[idx]
        check(len(out)<=n)
    check(len(out)==n and H(out).digest()==blob[32:64])
    return bytes(out)
