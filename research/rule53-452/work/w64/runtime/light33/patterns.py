"""L33 lossless paired-opcode runtime resource. Full CP310/CP312 verification at build time."""
from pathlib import Path
import ast,sys,subprocess,json,zlib,hashlib,struct,re,importlib.util,collections
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
sys.path[:0]=[str(HOME),str(HERE)]
import bundle64 as b
from budget128 import local_env
from codec64 import exact_json
ORIGINAL='45de0ff7243e566fe37888d50ed930e71d3a5843125eb9f33007ef45d8c0eec3'
EDITS=HOME.parent/'edits/adjust.py'
EDITS_SHA='91f351b39d54bec021bf5778f09f353e7b286d099f48d39a767776ae1f66ea8c'
CP_HASH='24eaf152b86bffebfb275d42986ccbadf97ad595f0b590885f0e6cd4e1a5f66f'
EXPECTED=['_END','_NUM','_RISK','_NEG','_PORTION','_WORD_NUMBER','_UNITS']
def output(exe,version,pairs):
    script=HOME/'sre64.py'
    assert b.shafile(script)==CP_HASH
    args=[str(exe),'-B','-I','-S','-X','utf8',str(script),version]
    p=subprocess.run(args,cwd=HERE,capture_output=True,input=exact_json(pairs),env=local_env(HERE/'scratch'),timeout=60)
    if p.returncode or p.stderr:raise AssertionError((p.returncode,p.stderr[:500]))
    return json.loads(p.stdout)
def fields(raw):
    n=int.from_bytes(raw[:4],'little')
    values,keys,bind=json.loads(raw[4:4+n])
    return values,keys,bind,raw[4+n:]
def split(packed):
    values,keys,bind,wire=fields(zlib.decompress(packed))
    n=int.from_bytes(wire[:4],'little')
    ids=wire[4:4+n]
    table=wire[4+n:]
    assert len(table)==2048+ids.count(255)*8
    result=[]
    for j in (0,1):
        seq=bytearray(4*n)
        for i in range(4):
            q=j*1024+i*256
            seq[i::4]=ids.translate(table[q:q+256])
        stream=table[2048+j*4*ids.count(255):]
        at=0
        for i,x in enumerate(ids):
            if x==255:
                seq[4*i:4*i+4]=stream[at:at+4]
                at+=4
        assert at==ids.count(255)*4
        result.append(bytes(seq))
    original=[]
    start=0
    for _,_,_,_,_,_,at,k,h in keys:
        assert k==h and at==start*2 and k>0 and k%4==0
        original.extend(row[start:start+k] for row in result)
        start+=k
    assert start==n*4
    return values,keys,bind,b''.join(original)
def pack(values,keys,bind,full):
    assert sys.byteorder=='little'
    words=memoryview(full).cast('I')
    pairs=[]
    for _,_,_,_,_,_,at,k,h in keys:
        assert k==h and at%4==k%4==0
        a,u=at//4,k//4
        assert len(pairs)*2==a
        pairs.extend(zip(words[a:a+u],words[a+u:a+u*2],strict=True))
    assert len(pairs)*2==len(words)
    counts=collections.Counter(pairs)
    order=sorted(counts,key=lambda p:-counts[p])
    assert len(order)>=256
    ranks={pair:min(j,255)for j,pair in enumerate(order)}
    ids=bytes(map(ranks.__getitem__,pairs))
    fixed=[]
    sparse=[]
    for j in (0,1):
        table=b''.join(struct.pack('<I',p[j])for p in order[:256])
        fixed.extend(table[i::4]for i in range(4))
        sparse.extend(struct.pack('<I',p[j])for p in pairs if ranks[p]==255)
    head=exact_json([values,keys,bind])
    raw=b''.join([struct.pack('<I',len(head)),head,struct.pack('<I',len(ids)),ids,*fixed,*sparse])
    blob=zlib.compress(raw,9)
    assert split(blob)==(values,keys,bind,full)
    return blob,dict(words=len(words),fragments=len(order),literals=ids.count(255),paired_bytes=len(raw),
        original_sha256=b.sha(full),head_sha256=b.sha(head))
def originals(values,keys):
    assert b.shafile(EDITS)==EDITS_SHA
    spec=importlib.util.spec_from_file_location('_l33_f29',EDITS)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    args=[(values[row[0]],row[1])for row in keys]
    assert len(args)==len(set(args))==75
    slots=[row[0]for row in keys]
    mapped={}
    for name in EXPECTED:
        item=getattr(module,name)
        forms=item if isinstance(item,tuple) else (item,)
        mapped[name]=[]
        for p in forms:
            pair=p.pattern,int(p.flags&~re.U)
            assert pair[1] in (0,2) and re.compile(*pair)==p
            if pair not in args:
                args.append(pair)
                slots.append(len(values))
                values.append(pair[0])
            mapped[name].append([slots[args.index(pair)],pair[1]])
    return args,slots,mapped
def resource(template):
    assert b.sha(template)==ORIGINAL
    values,keys,bind,words=fields(zlib.decompress(template))
    assert len(values)==144 and len(keys)==75 and len(bind)==43 and len(words)==43826*4
    pairs,slots,mapped=originals(values,keys)
    versions=['3.10.11','3.12.14']
    compilers={v:output(b.CPYTHONS[v],v,pairs)for v in versions}
    out=[]
    programs=bytearray()
    for i,(f,a) in enumerate(pairs):
        aa,bb=[compilers[v]['tables'][i]for v in versions]
        assert aa[0]==bb[0]==a and aa[1][0]==bb[1][0]==f
        p,q=aa[1],bb[1]
        assert p[:2]==q[:2] and p[3:]==q[3:] and len(p[2])==len(q[2])
        u,v=(struct.pack('<%dI'%len(row[2]),*row[2])for row in (p,q))
        out.append([slots[i],a,p[1],p[3],list(map(list,p[4].items())),p[5],len(programs),len(u),len(v)])
        programs.extend(u)
        programs.extend(v)
    assert out[:75]==keys and programs[:len(words)]==words
    assert len(out)==86
    final,report=pack(values,out,bind,bytes(programs))
    report.update(programs=len(out),added=mapped,source=ORIGINAL,format='paired33',zlib=b.sha(final),
        raw=b.sha(zlib.decompress(final)),bytes=len(final),static=b.sha(exact_json(pairs)),
        compilers={v:dict(abi=c['abi'],hash=b.sha(exact_json(c)))for v,c in compilers.items()})
    return final,report
def convert_f29(original,mapped):
    assert b.sha(original.encode('utf8'))==EDITS_SHA
    lines=original.splitlines(keepends=True)
    seen=set()
    proof={}
    for node in ast.parse(original).body:
        if not isinstance(node,ast.Assign):continue
        v=node.targets[0]
        if not isinstance(v,ast.Name) or v.id not in mapped:continue
        name=v.id
        seen.add(name)
        i,j=node.lineno-1,node.end_lineno
        old=''.join(lines[i:j])
        assert old.startswith(name+'=')
        items=mapped[name]
        expr=','.join('_rt64_compile(_L64[%d],%d)'%tuple(par) for par in items)
        if len(items)>1:expr='('+expr+')'
        lines[i]=name+'='+expr+'\n'
        for k in range(i+1,j):lines[k]=''
        proof[name]=(old,lines[i])
    assert seen==set(EXPECTED)
    result=''.join(lines)
    recovered=result
    for old,new in proof.values():
        assert recovered.count(new)==1
        recovered=recovered.replace(new,old)
    assert recovered==original
    return result
SOURCE=r'''def _unpack33(buf,second):
    n=int.from_bytes(buf[:4],'little')
    seq=buf[4:4+n]
    base=4+n+second*1024
    out=bytearray(n*4)
    for j in range(4):
        t=base+j*256
        out[j::4]=seq.translate(buf[t:t+256])
    pos=4+n+2048+second*seq.count(255)*4
    i=seq.find(b'\xff')
    while i>=0:
        out[4*i:i*4+4]=buf[pos:pos+4]
        pos+=4
        i=seq.find(b'\xff',i+1)
    return memoryview(out).toreadonly()
'''
def apply(src,packed):
    def one(s,a,z):
        if s.count(a)!=1:raise AssertionError(a)
        return s.replace(a,z)
    src=one(src,ORIGINAL,b.sha(packed))
    src=one(src,'def _constants64():',SOURCE+'def _constants64():')
    src=one(src,'memoryview(raw)[stop:]','raw[stop:]')
    src=one(src,'    second=current==signatures[1]','    native=_unpack33(_words64,current==signatures[1])')
    return one(src,'''        if second:start+=n;n=m
        code=list(_words64[start:start+n].cast('I'))''',"""        start//=2
        code=list(native[start:start+n].cast('I'))""")
if __name__=='__main__':
    from budget128 import task_limits
    usage=task_limits()
    raw,info=resource(b.read(HERE/'template/runtime64.z'))
    src=apply(b.read(HERE/'template/product.py').decode(),raw)
    compile(src,'spanver/product.py','exec')
    mod=convert_f29(b.read(EDITS).decode(),info['added'])
    compile(mod,'adjust.py','exec')
    print('SRE',info['words'],info['fragments'],info['literals'],len(raw),info['zlib'],len(mod),usage())
