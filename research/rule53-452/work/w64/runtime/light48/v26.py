"""L48-B reversible columnar representation of the exact single historical V26 asset."""
import hashlib,json,struct,zlib
from pathlib import Path
FILE='spanver/ranker_weights_v26.zlib'
DECODER='spanver/tree_model.py'
PLAN='e96f31a0a502b0703db6e8c48e22ec47849cbed7f28e29209b0145839e59e44d'
SOURCE='54e4922aa929bc0638659d43bc4138bc402d16518477938868de6114c6c2a9e3'
PACKED='10f20983c49bc8a6f82cda7101885c7e4ceb4f05002c49cda28c9bcb9f1180bd'
RAW='a4c79513738647771783f5f327a157546dbc545eee5ce67dfdbf0720e2cf2887'
V2=b'SV26\2'
def sha(d):return hashlib.sha256(d).hexdigest()
def columns(vals,kind):
    n=struct.calcsize('<'+kind)
    raw=struct.pack('<'+str(len(vals))+kind,*vals)
    return b''.join(raw[j::n]for j in range(n))
def transfer(blob):
    assert __debug__ and sha(blob)==PACKED
    raw=zlib.decompress(blob)
    assert len(raw)==176468 and sha(raw)==RAW and raw[:5]==b'SV26\1'
    end=9+int.from_bytes(raw[5:9],'little')
    assert end==3220
    p=end
    trees=[]
    for _ in range(400):
        n,=struct.unpack_from('<I',raw,p)
        p+=4
        arrays=[]
        for k in 'hhhdf':
            s=struct.Struct('<'+str(n)+k)
            arrays.append(s.unpack_from(raw,p));p+=s.size
        tree=list(zip(*arrays,strict=True))
        assert struct.pack('<f',tree[0][4])==bytes(4)
        def next_branch(i):
            f,left,right,t,v=tree[i]
            if left==-1:
                assert (f,right)==(0,0)and struct.pack('<d',t)==bytes(8)
                return i+1
            assert left==i+1 and next_branch(left)==right
            return next_branch(right)
        assert next_branch(0)==len(tree)
        trees.append(tree)
    assert p==len(raw)
    mask=bytes(l!=-1 for t in trees for _,l,_,_,_ in t)
    splits=[(f,x)for t in trees for f,l,r,x,y in t if l!=-1]
    keys=sorted(set(splits))
    index={item:i for i,item in enumerate(keys)}
    thresholds=columns([x for f,x in keys],'d')
    values=columns([r[4]for t in trees for r in t[1:]],'f')
    assert (len(mask),len(splits),len(keys),len(thresholds),len(values))==(9536,4568,1447,11576,36544)
    data=b''.join([V2,raw[5:end],bytes(f for f,x in keys),thresholds,mask,
                     struct.pack('<4568H',*(index[k]for k in splits)),values])
    assert len(data)==71459
    return data
EXPAND=r'''
def _expand48(raw):
    """Invert SV26 v2 byte planes, preserving the complete SV26 v1 stream."""
    from hashlib import sha256
    if sha256(raw).hexdigest()!='__INPUT__':raise ValueError('SV26 v2 checksum')
    p=raw[3220:4667]
    def column(i,n,f):
        fields=tuple(raw[j:j+n]for j in range(i,i+n*struct.calcsize('<'+f),n))
        return struct.unpack('<'+str(n)+f,b''.join(map(bytes,zip(*fields))))
    t=column(4667,1447,'d')
    branch=iter(raw[16243:25779])
    tags=iter(struct.unpack_from('<4568H',raw,25779))
    values=iter(column(34915,9136,'f'))
    out=bytearray(MAGIC+raw[5:3220])
    def node():
        i=len(tree)
        y=next(values) if i else 0.
        if next(branch):
            k=next(tags)
            tree.append(None)
            tree[i]=(p[k],node(),node(),t[k],y)
        else:tree.append((0,-1,0,0.,y))
        return i
    for _ in range(400):
        tree=[]
        node()
        n=len(tree)
        out.extend(struct.pack('<I',n))
        for code,x in zip('hhhdf',zip(*tree)):
            out.extend(struct.pack('<'+str(n)+code,*x))
    if sha256(out).hexdigest()!='__OUTPUT__':raise ValueError('SV26 v1 checksum')
    return bytes(out)
'''
def source(original,data):
    assert sha(original)==SOURCE and data.startswith(V2)
    string=original.decode('utf8')
    marker='    raw = zlib.decompress(data)\n'
    assert string.count(marker)==1 and '_expand48'not in string
    string=string.replace(marker,marker+"    if raw.startswith(b'SV26\\2'):raw=_expand48(raw)\n")
    added=EXPAND.replace('__INPUT__',sha(data)).replace('__OUTPUT__',RAW)
    return (string.rstrip()+'\n\n'+added).encode('utf8')
def repack(files,encode):
    assert sha(Path(__file__).with_name('plan-b.md').read_bytes())==PLAN
    data=transfer(files[FILE])
    standard=zlib.compress(data,9)
    part,=encode([data])
    alt=b'\x78\xda'+part+struct.pack('>I',zlib.adler32(data))
    assert data==zlib.decompress(standard)==zlib.decompress(alt)
    out=min((standard,alt),key=len)
    reader=source(files[DECODER],data)
    meta=dict(input=PACKED,raw=RAW,source=SOURCE,output=sha(out),planes=sha(data),decoder=sha(reader),
              sizes=[len(files[FILE]),len(data),len(standard),len(alt),len(out)],plan=PLAN)
    return {FILE:out,DECODER:reader},meta
