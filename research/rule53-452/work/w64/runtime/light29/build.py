"""L29/L30 engineering only. Exact P6/M6 templates, no EXE, no product timing."""
import base64,json,subprocess,struct,sys,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
L28=HOME/'light28'
sys.path[:0]=[str(HERE),str(HOME),str(L28)]
import adapter as a
from adapter import b
import lossless as l,pack as earlier,packm,auditlt64,release_archive64 as audit,compactexe64 as exe
from budget128 import task_limits,local_env
from p4pack64 import standard_zip
from codec64 import exact_json
SOURCE={'L29':(earlier.P6,earlier.P6HASH,earlier.AREA,'dfd07b01bdae452c05cd560666812e1641dbc24b60af3ad51b0b0b31331fae42',
        '27c664953febcd46bf7661f029185708256c74bd89c435f74d9095093242c6c5','XU-4843'),
        'L30':(packm.SOURCE,packm.SHA,packm.AREA,'8319e6b39ee707cc25081b0c0992573ad1c3b63d9c1fb54022af7d00310c6ecf',
        'ec9fefd3248906921b9e7b7a8c807c7ed3faa138a5ac88e3b0dc87b7d78a092e','XM-3127')}
CODE='spanver/product.py'
BRIDGE='spanver/plugin64.py'
MODEL='spanver/model64.json.z'
SUMS='SHA256SUMS.txt'
EDITABLE={CODE,BRIDGE,MODEL,SUMS,'README.txt',*audit.CACHES}
def check():
    a.check()
    b.check()
    assert b.shafile(HOME/'byte64.py')=='6f7fc32acf96e2937649c53ff4d1ab64f308e7d843c5b34523a0209e7bd6bbb0'
    assert b.shafile(HERE/'adapter.py')=='97fe30ed008961515ed9de065f43f1bca586f3c053cc71d533618f131c4e40d5'
    assert b.shafile(L28/'pack.py')=='b083b33a0c563d6b452fd2eead62e2b6fa11cdb08a0c66224e261cf10b404abf'
    assert b.shafile(l.ENC)=='018b70fccaa878d7dd19bec3560a062519ef92b0dd6da511c604e6711985a1f6'
    assert b.shafile(L28/'review-one/complete.json')=='eb3171153c8f1356f4e14b2b5ed9f467f6ae8f29a538ada88425bc7c7652edd2'
    return l.setup()
def worker(argv,raw):
    r=subprocess.run(argv,input=raw,cwd=HERE,env=local_env(HERE/'scratch'),capture_output=True,timeout=300)
    if r.returncode or r.stderr:raise ValueError((r.returncode,r.stderr.decode('utf8','replace')[:1400]))
    return r.stdout
def caches(raw):
    result={}
    blob=b.json_bytes({CODE:base64.b64encode(raw).decode('ascii')})
    for version,py in b.CPYTHONS.items():
        more=['-X','no_debug_ranges'] if version=='3.12.14' else []
        p=worker([str(py),'-B','-S','-X','utf8',*more,str(HOME/'byte64.py'),version],blob)
        files={k:base64.b64decode(v,validate=True) for k,v in json.loads(p).items()}
        assert len(files)==1 and not result.keys()&files.keys()
        assert all(v[4:8]==b'\3\0\0\0' for v in files.values())
        result.update(files)
    assert result.keys()==audit.CACHES
    return result
def encode(rows):
    raw=b''.join(struct.pack('<I',len(v))+v for v in rows)
    packed=worker([str(l.NODE),'--single-threaded','--max-old-space-size=512',str(l.ENC)],raw)
    i=0;out=[]
    for v in rows:
        n,=struct.unpack_from('<I',packed,i);i+=4
        stream=packed[i:i+n];i+=n
        l.verify(v,stream)
        out.append(stream)
    assert i==len(packed)
    return out
def configuration(mode):
    if mode=='L29':
        full=json.loads(b.read(a.FULL))
        active,note=a.project_xu(full)
        assert note['full']==a.FU_SHA and note['common_xp']==a.xp.WEIGHTS
    else:
        _,full=a.xp.xm.example()
        active,note=a.xp.xm.check(full)
        assert note['full']==a.xp.xm.WEIGHTS==note['active']
    name='TECH-'+SOURCE[mode][-1]
    cfg=b.wrapper.configuration64(active,full['theta'],name)
    plain,decoded,packed=a.codec64.encode(cfg,'J')
    assert plain==decoded==exact_json(cfg)==zlib.decompress(packed)
    mapping=dict(name=name,model_json=b.sha(plain),content_sha=b.sha(plain),model_packed=b.sha(packed),model_bytes=len(packed),
        plugin_model=b.sha(b.json_bytes(active)),theta=b.sha(b.json_bytes(cfg['theta'])),reduction=note)
    return packed,mapping
def basis(mode):
    source,h,lean,hash28,receipt,name=SOURCE[mode]
    assert b.shafile(source/'receipt.json')==receipt
    prior=exe.validate(source,h)
    oldmeta=exe.validate(lean,hash28)
    before,index=audit.files_from(b.read(source/b.PACKED))
    same,old=l.original(b.read(lean/b.PACKED))
    assert before==same and len(before)==86 and prior['demo'] and prior['identical_rebuild']
    assert prior['compression'].keys()==oldmeta['compression'].keys()==same.keys()
    return before,prior,old,oldmeta
def once(mode,placement):
    info=check()
    before,prior,old,oldmeta=basis(mode)
    packed,changes=configuration(mode)
    assert changes['theta']==prior['theta']
    if mode=='L30':assert packed==before[MODEL] and changes['reduction']==prior['reduction']
    src,bridge=a.transform(before[CODE],before[BRIDGE],prior,changes['name'],changes,placement,mode=='L29')
    files={k:v for k,v in before.items() if k not in EDITABLE}
    readme=before['README.txt'].decode('utf8')
    if mode=='L29':
        readme=readme.replace('XP-2982','XU-4843')
        readme=a.one(readme,'дополнительный forest.W','дополнительные forest.W и joint[1]')
    readme+='В короткой ветви после plugin64.infer64 проверяется контекст числовых замен и отрицаний. Техническая сборка с F29.\n'
    assert changes['name'] in readme
    files.update({CODE:src,BRIDGE:bridge,MODEL:packed,'README.txt':readme.encode('utf8'),**caches(src)})
    graph=auditlt64.audit({**files,**{k:b.read(b.SOURCE/k) for k in auditlt64.LT}})
    assert graph['isolated'] and graph['removed']==prior['training_graph']['removed']
    # L28 streams are reused only after checking the complete original and every expanded byte.
    cache={b.sha(v):old[k] for k,v in files.items() if v==before[k]}
    standard,allfiles,choices=standard_zip(files,cache)
    assert len(allfiles)==86 and allfiles.keys()==before.keys()
    changed=sorted(k for k in allfiles if before[k]!=allfiles[k])
    assert set(changed)<=EDITABLE and {SUMS,CODE,'README.txt',*audit.CACHES}<=set(changed)
    assert (MODEL in changed)==(mode=='L29')
    originals,streams=l.original(standard)
    assert originals==allfiles
    targets=[k for k in changed if streams[k][1]==8 and len(originals[k])>=1500]
    final,delta=l.optimized(originals,streams,targets,pack=encode)
    assert len(standard)-len(final)==delta['gain']
    finalfiles,index=audit.files_from(final)
    assert finalfiles==allfiles
    compression={k:oldmeta['compression'][k] if k not in changed else
          delta['choices'][k] if delta['choices'][k][2]==-1 else choices[k] for k in sorted(allfiles)}
    assert all(compression[k][:2]==[idx['method'],idx['packed']] for k,idx in index.items())
    signature={k:b.sha(v) for k,v in finalfiles.items() if k.endswith('.py')}
    note=dict(plan=a.PLAN,implementation={k:b.shafile(HERE/k) for k in ('adapter.py','build.py')},
         mode=mode,placement=placement,edits=a.EDITS_SHA,tests=a.TEST_SHA,changed=changed,
         template=prior['zip'],template_receipt=SOURCE[mode][4],prior_product=prior['product'],
         compression_template=oldmeta['zip'],reused_streams=len(finalfiles)-len(changed),deflate=info,
         compression_trials=delta['records'],template_projection=prior['reduction']['full'],
         scripts=a.SRC if mode=='L29' else a.xp.xm.SOURCES,precompression=len(standard),
         references={'cold_timer':'verify','fold':'verify_fold','hook':'_run_plugin64','before_adjustment':'plugin64.infer64'})
    link=dict(prior['link'],mode=mode)
    meta=dict(prior,**changes)
    meta.pop('identical_rebuild')
    meta.update(product=b.sha(src),code=b.sha(b.json_bytes(signature)),plugin={BRIDGE:b.sha(bridge)},
          zip=b.sha(final),zip_bytes=len(final),zip_pass=len(final)<=b.CAP,manifest=b.sha(finalfiles[SUMS]),
          expanded=sum(map(len,finalfiles.values())),training_graph=graph,compression=compression,
          attempts=[dict(prior['attempts'][-1],bytes=len(final))],link=link,l29=note,
          assembly_inputs={**prior['assembly_inputs'],'spanver/adjust.py':a.EDITS_SHA,
             **({'spanver/xu64.py':a.ORIGINAL} if mode=='L29' else {})})
    return final,meta
def twice(mode,placement):
    data,meta=once(mode,placement)
    twin,proof=once(mode,placement)
    assert data==twin and meta==proof
    return data,dict(meta,identical_rebuild=True)
def recover(mode,destination):
    source,h,_,_,receipt,_=SOURCE[mode]
    assert HERE in destination.resolve().parents and not destination.exists()
    assert b.shafile(source/'receipt.json')==receipt and b.shafile(source/b.PACKED)==h
    raw=b.read(source/b.PACKED)
    b.emit(destination,raw,json.loads(b.read(source/'receipt.json')))
    return exe.validate(destination,h)['zip']
def build(mode,run):
    assert run.isalnum() and mode in SOURCE and __debug__
    out=HERE/run/mode
    assert not out.exists()
    attempts=[]
    for placement in ('product','plugin'):
        raw,meta=twice(mode,placement)
        folder=out/placement/SOURCE[mode][-1]/mode/'standard'
        index=earlier.emit(folder,raw,meta)
        ok=meta['zip_pass']
        failed=0 if ok else len(raw)-b.CAP
        info=dict(path=folder.relative_to(HERE).as_posix(),sha256=meta['zip'],bytes=len(raw),
             headroom=b.CAP-len(raw),overrun=failed,mode=mode,placement=placement,placement_origin='plan.md',
             product=meta['product'],plugin=meta['plugin'][BRIDGE],model=meta['model_json'],packed=meta['model_packed'],
             theta=meta['theta'],count=len(index),changed=meta['l29']['changed'],manifest=meta['manifest'],
             receipt=b.shafile(folder/'receipt.json'),checked=True,deterministic=True,exe_preflight=True)
        attempts.append(info)
        b.write(out/placement/'size.json',b.receipt(info))
        print(mode,placement,len(raw),info['headroom'],meta['zip'],flush=True)
        if ok:
            outcome=audit.windows(folder,meta['zip'],out/placement,mode)
            assert outcome['success'] and outcome['files_ok']==86
            info['shell']=outcome
            b.write(out/'selected.json',b.receipt(info))
            break
    assert recover(mode,out/'recovered')==SOURCE[mode][1]
    b.write(out/'attempts.json',b.receipt(attempts))
    return attempts
if __name__=='__main__':
    usage=task_limits()
    mode,run=sys.argv[1:]
    status=build(mode,run)
    print('verified',mode,status[-1]['overrun']==0,usage(),flush=True)
