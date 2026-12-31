"""L28A, offline deterministic lossless recompressor for a trusted ZIP."""
import io,json,os,pathlib,struct,subprocess,sys,zipfile,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
sys.path.insert(0,str(HOME))
import bundle64 as b
from budget128 import task_limits,local_env
from p4pack64 import standard_zip
NODE=Path('C:/UsersLocal/LOCAL_PROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe')
P6=HOME/'p6-artifacts/XP-2982/P6/standard'
P6HASH='c79e0e77464cef0ab478bc49193432573ed2471db66d39f96680740f60890632'
NODEHASH='b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484'
ENC=HERE/'encode.cjs'
PLAN='d6be45644283915fdc886afc674e5492a69696e61a38e6fba96f68f7f14322d5'
DETAIL='1df2707e44d40781906ead82338648b1156b21f11072d896196a348789ced7aa'
def setup():
    assert __debug__ and b.shafile(HERE/'plan.md')==PLAN and b.shafile(HERE/'plan-a.md')==DETAIL
    assert b.shafile(NODE)==NODEHASH
    return dict(engine=b.shafile(ENC),source=b.shafile(Path(__file__)),node=NODEHASH,plan=PLAN,detail=DETAIL)
def verify(data,blob):
    v=zlib.decompressobj(-15)
    assert v.decompress(blob,len(data)+1)==data and v.eof
    assert not (v.unconsumed_tail or v.unused_data or v.flush())
def original(raw):
    files={};options={};dig={}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None and z.namelist()==sorted(set(z.namelist()))
        for f in z.infolist():
            k=f.filename
            assert f.date_time==b.STAMP and k.isascii() and f.compress_type in (0,8)
            data=files[k]=z.read(k)
            cursor=f.header_offset+30+len(k)
            blob=raw[cursor:cursor+f.compress_size]
            if f.compress_type:verify(data,blob)
            else:assert blob==data
            choice=(len(blob),f.compress_type,0,0,0,blob)
            options[k]=choice
            dig[b.sha(data)]=choice
    assert standard_zip({k:v for k,v in files.items() if k!='SHA256SUMS.txt'},dig)[0]==raw
    return files,options
def encode(rows):
    packed=b''.join(struct.pack('<I',len(v))+v for v in rows)
    env=local_env(HERE/'scratch')
    cmd=[str(NODE),'--single-threaded','--max-old-space-size=512',str(ENC)]
    p=subprocess.run(cmd,cwd=HERE,env=env,capture_output=True,input=packed,timeout=480)
    if p.returncode or p.stderr:raise RuntimeError((p.returncode,p.stderr.decode('utf8','replace')[:1200]))
    result=[];i=0
    for data in rows:
        n,=struct.unpack_from('<I',p.stdout,i);i+=4
        blob=p.stdout[i:i+n];i+=n
        assert len(blob)==n
        verify(data,blob)
        result.append(blob)
    assert i==len(p.stdout)
    return result
def selected(data,old,large):
    return [k for k in sorted(data) if old[k][1]==8 and len(data[k])>=1500 and (old[k][0]>35000)==large]
def optimized(files,old,keys,pack=encode):
    rows=[files[k] for k in keys]
    improvements=pack(rows)
    assert len(improvements)==len(rows)
    log={}
    cache={b.sha(v):old[k] for k,v in files.items()}
    for k,new in zip(keys,improvements):
        prev=old[k];gain=max(0,prev[0]-len(new))
        log[k]=dict(prev=prev[0],trial=len(new),gain=gain,trial_sha=b.sha(new))
        if gain:cache[b.sha(files[k])]=(len(new),8,-1,-1,-1,new)
    out,expanded,choices=standard_zip({k:v for k,v in files.items() if k!='SHA256SUMS.txt'},cache)
    assert expanded==files
    recovered,options=original(out)
    assert recovered==files and options.keys()==old.keys()
    return out,dict(gain=sum(r['gain'] for r in log.values()),records=log,zip=b.sha(out),bytes=len(out),choices=choices)
def source():
    raw=b.read(P6/b.PACKED)
    assert b.sha(raw)==P6HASH and len(raw)==599389
    files,old=original(raw)
    assert len(files)==86
    return raw,files,old
def first():
    usage=task_limits()
    info=setup()
    raw,files,old=source()
    demos=[b'',b'a',b'aaa',b'a'*1291,bytes(range(256))*282,b'hello abcD'*4500]
    assert len(encode(demos))==len(demos)
    keys=selected(files,old,True)
    out,r=optimized(files,old,keys)
    assert len(raw)-len(out)==r['gain']
    r.update(source=P6HASH,inputs=info,headroom=600000-len(out),job=usage(),checks=len(demos))
    b.write(HERE/'large.json',b.receipt(r))
    print('large',r['gain'],'headroom',r['headroom'],r['job'])
    print({k:v['gain'] for k,v in r['records'].items()})
if __name__=='__main__':first()
