"""L28A exact member-preserving engineering ZIP. Never modifies an input archive."""
import sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import lossless as l
from lossless import b,HOME,P6,P6HASH
import compactexe64 as exe,release_archive64 as audit
AREA=HERE/'a/XP-2982/P6/standard'
def optimized(raw,meta):
    info=l.setup()
    assert b.sha(raw)==meta['zip'] and len(raw)==meta['zip_bytes'] and meta['identical_rebuild']
    files,old=l.original(raw)
    keys=l.selected(files,old,True)+l.selected(files,old,False)
    assert set(keys)=={k for k,v in files.items() if len(v)>=1500 and old[k][1]==8}
    new,log=l.optimized(files,old,keys)
    assert len(raw)-len(new)==log['gain']
    expanded,index=audit.files_from(new)
    assert expanded==files
    choices={k:r if r[2]==-1 else meta['compression'][k] for k,r in log['choices'].items()}
    assert all(choices[k][:2]==[r['method'],r['packed']] for k,r in index.items())
    final=dict(meta,compression=choices,zip=b.sha(new),zip_bytes=len(new),zip_pass=len(new)<=b.CAP,
        attempts=meta['attempts']+[dict(meta['attempts'][-1],bytes=len(new))],
        l28=dict(algorithm='L28A',encoder=info,packer=b.shafile(Path(__file__)),
            prior=b.sha(raw),prior_bytes=len(raw),gain=log['gain'],unchanged=sorted(files),
            method8_negative_options='dynamic DEFLATE built by encode.cjs',records=log['records']))
    final.pop('identical_rebuild')
    return new, final
def twice(raw,meta):
    x,a=optimized(raw,meta)
    y,c=optimized(raw,meta)
    assert x==y and a==c
    return x,dict(a,identical_rebuild=True)
def emit(path,out,meta):
    b.emit(path,out,meta)
    assert exe.validate(path,meta['zip'])==meta
    content,index=audit.files_from(out)
    for k,v in content.items():
        assert b.read(path/'app'/k)==v
        if not k.endswith('.pyc') and k!='SHA256SUMS.txt':
            b.write(path.parent/'portable/app'/k,v)
    return index
def main():
    usage=l.task_limits()
    b.check()
    raw,files,old=l.source()
    meta=json.loads(b.read(P6/'receipt.json'))
    assert meta['zip']==P6HASH and meta['name']=='TECH-XP-2982' and meta['demo']
    assert meta==exe.validate(P6,P6HASH)
    first=json.loads(b.read(HERE/'large.json'))
    assert first['inputs']==l.setup() and first['source']==P6HASH and first['headroom']<65000
    out,final=twice(raw,meta)
    assert all(first['records'][k]==final['l28']['records'][k] for k in first['records'])
    members=emit(AREA,out,final)
    smaller=sum(row['packed']<old[k][0] for k,row in members.items())
    assert all(b.read(P6/'app'/k)==b.read(AREA/'app'/k)==v for k,v in files.items())
    log=dict(original=P6HASH,sha256=final['zip'],previous=len(raw),bytes=len(out),
             gain=len(raw)-len(out),headroom=b.CAP-len(out),member_count=len(files),smaller=smaller,
             identical_members=True,identical_rebuild=True,exe_preflight=True,exe_built=False,
             manifest=final['manifest'],receipt=b.shafile(AREA/'receipt.json'),job=usage())
    b.write(HERE/'a/build.json',b.receipt(log))
    print(log)
if __name__=='__main__':main()
