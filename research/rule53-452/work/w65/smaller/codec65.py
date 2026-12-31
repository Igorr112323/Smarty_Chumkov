"""Lossless shuffle of the answer forest. The returned bytes are checked against the original."""
import struct,zlib
def unmix(data,k):
    out=bytearray(len(data))
    n=len(data)//k
    if len(data)!=n*k:raise ValueError('dimension')
    for i in range(k):out[i::k]=data[i*n:(i+1)*n]
    return out
def restore(data,mode):
    if mode==0:buf=zlib.decompress(data)
    else:
        import lzma
        buf=lzma.decompress(data,format=lzma.FORMAT_XZ)
    if mode==1:return buf
    tag,n,k,nt=struct.unpack_from('<4sHHH',buf)
    dtree=struct.unpack_from('<%dH'%nt,buf,10)
    total=sum(dtree);branches=(total-nt)//2;leaves=total-branches
    cur=10+nt*2
    def section(count,size):
        nonlocal cur
        start=cur
        cur+=count*size
        block=buf[start:cur]
        if len(block)!=count*size:raise ValueError('truncated')
        return unmix(block,size) if mode!=2 and size>1 else block
    y=section(k,24)
    f=section(total,1)
    refs=section(leaves,2)
    children=section(branches,2)
    cuts=section(branches,8)
    if cur!=len(buf):raise ValueError('length')
    out=bytearray(buf[:10]);out.extend(y)
    pos=l=b=0
    for size in dtree:
        out.extend(struct.pack('<H',size))
        for j in range(size):
            col=f[pos];pos+=1
            out.append(col)
            if col==255:
                out.extend(refs[l:l+2]);l+=2
            else:
                out.extend(children[2*b:2*b+2])
                out.extend(cuts[8*b:8*b+8]);b+=1
    if b!=branches or l!=2*leaves:raise ValueError('inconsistent')
    return bytes(out)
