"""Compare exact storage formats. Does not run the detector or load any input documents."""
from start65 import *
from smaller import codec65
import struct,lzma
DIR=U/'smaller'
AF=U/'afit/a1'
def packed(raw,mode):
    if mode==1:return lzma.compress(raw,format=lzma.FORMAT_XZ,preset=6)
    tag,n,k,nt=struct.unpack_from('<4sHHH',raw)
    assert tag==b'R65A' and nt==192
    offset=10+24*k
    head=bytearray(raw[:10]);values=raw[10:offset]
    f=bytearray();refs=bytearray();children=bytearray();cuts=bytearray()
    for _ in range(nt):
        size=struct.unpack_from('<H',raw,offset)[0]
        head.extend(raw[offset:offset+2]);offset+=2
        for j in range(size):
            col=raw[offset];f.append(col);offset+=1
            if col==255:
                refs.extend(raw[offset:offset+2]);offset+=2
            else:
                children.extend(raw[offset:offset+2]);offset+=2
                cuts.extend(raw[offset:offset+8]);offset+=8
    assert offset==len(raw)
    for blob,size in [(values,24),(f,1),(refs,2),(children,2),(cuts,8)]:
        if mode==2:head.extend(blob)
        else:
            for j in range(size):head.extend(blob[j::size])
    if mode==0:return zlib.compress(head,9)
    return lzma.compress(head,format=lzma.FORMAT_XZ,preset=6)
def main(tag):
    reg='83766944129e63b7f40115de2ccc365795b258c99c9a972486ed8669070797e0'
    assert re.fullmatch('[a-z][a-z0-9]+',tag) and sha(DIR/'registration.json')==reg
    assert sha(AF/'complete.json')==read(DIR/'registration.json')['weights']=='f7fc135163f145205d0d86f37bae33f8e7cb6a9481cb537e290f1164d78ac53c'
    assert sha(DIR/'plan.md')==read(DIR/'registration.json')['plan']
    start=once(DIR/tag/'start.json',dict(utc=now(),reg=reg,code=sha(Path(__file__)),codec=sha(Path(codec65.__file__))))
    results={};chosen=None
    for mode in range(4):
        records={}
        for label,expected in sorted(read(AF/'complete.json')['outputs'].items()):
            folder=AF/label
            assert sha(folder/'complete.json')==expected
            proof=read(folder/'complete.json')
            p=folder/'weights.z'
            assert sha(p)==proof['weights']
            source=zlib.decompress(p.read_bytes())
            body=packed(source,mode)
            assert codec65.restore(body,mode)==source
            assert hashlib.sha256(source).hexdigest()==proof['uncompressed']
            h=save_bytes(DIR/tag/str(mode)/(label+'.z'),body)
            records[label]=dict(bytes=len(body),sha=h,decoded=proof['uncompressed'],original=proof['weights'])
        assert len(records)==11
        size=records['full']['bytes']
        results[str(mode)]=records
        print(mode,size,records['full']['sha'],flush=True)
        if size<=157000:chosen=mode;break
    print(once(DIR/tag/'complete.json',dict(utc=now(),start=start,results=results,chosen=chosen,exact=True)),flush=True)
if __name__=='__main__':main(*sys.argv[1:])
