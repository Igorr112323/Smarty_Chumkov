"""Run independent, synthetic V26 compatibility checks on CPython 3.10 and 3.12."""
import importlib.util,json,sys,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import v26 as v
def module(path,identity):
    spec=importlib.util.spec_from_file_location(identity,path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
def reject(fn,raw):
    try:fn(raw)
    except (ValueError,zlib.error)as exc:return type(exc).__name__,str(exc)
    raise AssertionError('Unexpectedly accepted invalid source')
def one(folder,root,version):
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.no_site
    assert sys.version.split()[0]==version
    original=(root/v.FILE).read_bytes()
    packed=(folder/v.FILE).read_bytes()
    text=(root/v.DECODER).read_bytes()
    assert v.sha(original)==v.PACKED and v.sha(text)==v.SOURCE
    expanded=zlib.decompress(packed)
    assert v.source(text,v.transfer(original))==(folder/v.DECODER).read_bytes()
    assert v.transfer(original)==expanded
    before=module(root/v.DECODER,'old48')
    after=module(folder/v.DECODER,'new48')
    unpacked=after._expand48(expanded)
    assert after.MAGIC==before.MAGIC
    assert unpacked==zlib.decompress(original)and len(unpacked)==176468 and v.sha(unpacked)==v.RAW
    stable=original==zlib.compress(unpacked,9)
    if version=='3.10.11':assert stable
    header,base=before.unpack(original)
    tag,left=after.unpack(packed)
    assert before.unpack(original)==after.unpack(original)==after.unpack(packed)
    assert header==tag and base==left
    same=0
    count=trees=0
    for name,model in base.items():
        new=left[name]
        for x,y in zip(model['trees'],new['trees'],strict=True):
            assert len(x)==len(y)==5
            trees+=1
            count+=len(x[0])
            for a,b in zip(x,y,strict=True):
                assert type(a) is type(b)is list
                for value,value2 in zip(a,b,strict=True):assert type(value) is type(value2)and value==value2
        for j in range(17):
            features=[((i*3+j*7)%31-15)/11 for i in range(model['n_features'])]
            assert before.predict(model,features).hex()==after.predict(new,features).hex()
            same+=1
    assert (trees,count)==(400,9536)
    sample={'invented':{'n_features':1,'baseline':0.0,
             'trees':[dict(f=[0,0,0],l=[1,-1,-1],r=[2,0,0],t=[0.5,0.,0.],v=[0.,-0.25,0.75])]}}
    meta={'v':1}
    one=before.pack(sample,meta)
    assert one==after.pack(sample,meta)
    assert after.unpack(one)==before.unpack(one)
    assert [after.predict(after.unpack(one)[1]['invented'],[i])for i in (0,1)]==[-.25,.75]
    common=corrupt=0
    for payload in (original,packed):
        src=zlib.decompress(payload)
        for damaged in (b'',payload[:-1],payload[:-1]+bytes([payload[-1]^1]),zlib.compress(b'NOPE'+src[4:])):
            assert reject(before.unpack,damaged)==reject(after.unpack,damaged)
            common+=1
    for i in (5,9,3219,3220,4666,4667,16242,16243,25778,25779,34914,34915,71458):
        bad=expanded[:i]+bytes([expanded[i]^1])+expanded[i+1:]
        assert reject(after.unpack,zlib.compress(bad))[1]=='SV26 v2 checksum'
        corrupt+=1
    for bad in (expanded[:-1],expanded+b'\x00'):
        assert reject(after.unpack,zlib.compress(bad))[1]=='SV26 v2 checksum'
        corrupt+=1
    return dict(python=version,bytes=len(unpacked),sha=v.sha(unpacked),compressed_identical=stable,
                trees=trees,vertices=count,predict=same,foreign=2,damaged_common=common,damaged_v2=corrupt)
def execute(tag):
    import limits48 as s
    from limits48 import b,e
    reader=s.task_limits()
    assert tag.isalnum()
    prefix='v26-results/'+tag+'/'
    folder=HERE/'v26-results'/tag
    assert not folder.exists()
    try:
        base=s.baseline()
        out,meta=v.repack(base[1],s.encode)
        for k,payload in out.items():e.write(prefix+k,payload)
        rows=[]
        for version,cmd in b.CPYTHONS.items():
            q=s.worker([str(cmd),'-I','-B','-S','-X','utf8',__file__,'--probe',str(folder),str(e.ROOT/'app'),version],b'')
            rows.append(json.loads(q))
        info={'control':meta,'checks':rows,'cpu':reader(),'program':v.sha(Path(__file__).read_bytes()),
              'generator':v.sha(Path(v.__file__).read_bytes()),'decoder_delta_estimate':s.zlen(out[v.DECODER])-s.zlen(base[1][v.DECODER])}
        e.write(prefix+'complete.json',b.receipt(info))
        print(json.dumps(info,ensure_ascii=False))
    except Exception:
        import traceback
        e.write(prefix+'failure.txt',traceback.format_exc().encode('utf8'))
        raise
if __name__=='__main__':
    if sys.argv[1]=='--probe':print(json.dumps(one(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4])))
    else:execute(sys.argv[1])
