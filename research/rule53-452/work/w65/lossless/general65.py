def decode(blob,expected_sha256=None,raw_sha256=None,raw_size=None):
    import hashlib,struct,zlib
    H=hashlib.sha256
    def guard(ok):
        if not ok:raise ValueError('Invalid numeric container')
    guard(type(blob) is bytes and 80<len(blob)<=10486016)
    guard(expected_sha256 is None or H(blob).hexdigest()==expected_sha256)
    guard(H(blob[32:]).digest()==blob[:32])
    tag,i,r,h,z,n,s=struct.unpack_from('>4s4BII',blob,64)
    guard(tag==b'L65a' and i<=5 and r<=3 and h in (1,2,8) and z<=2 and (z or h==8))
    guard(0<s<=n<=1048576 and (raw_size is None or n==raw_size) and len(blob)<=10*n+256)
    guard(raw_sha256 is None or blob[32:64].hex()==raw_sha256)
    d=blob[80:]
    if z:
        stream=zlib.decompressobj()
        try:d=stream.decompress(d,9*n+1)
        except zlib.error:raise ValueError('Deflate') from None
        guard(stream.eof and not stream.unconsumed_tail and len(d)<=9*n)
        tail=stream.unused_data
    else:tail=b''
    shape=d[:s]
    a,b,c=(shape.count(bytes([v])) for v in (1,2,3))
    guard((i or not a) and (r or not c) and len(d)==s+4*(a+c)+h*b and len(tail)==(8-h)*b)
    d+=tail
    def lane(count,fmt,width=4):
        nonlocal s
        v=bytearray(count*width)
        for j in range(width):
            v[j::width]=d[s:s+count]
            s+=count
        return struct.iter_unpack(fmt,v)
    integers=lane(a,'>I' if i in (2,4) else '>i')
    refs=lane(c,'>i')
    floats=lane(b,'>d',8)
    cache=[]
    out=bytearray()
    last=idx=0
    for x in shape:
        if x>3:
            out.append(x)
            continue
        if x==1:
            u=next(integers)[0]
            if i in (2,4):u=(u>>1)^-(u&1)
            if i in (3,4):u+=last
            if i==5:u^=last
            guard(-1073741824<=u<1073741824)
            last=u
            out+=str(u).encode()
        elif x==2:
            f=next(floats)[0]
            guard(f-f==0)
            cache.append(repr(f).encode())
            out+=cache[-1]
        else:
            guard(x==3)
            v=next(refs)[0]
            idx=v if r==1 else len(cache)-v if r==2 else idx+v
            guard(0<=idx<len(cache))
            out+=cache[idx]
        guard(len(out)<=n)
    guard(len(out)==n and H(out).digest()==blob[32:64])
    return bytes(out)
