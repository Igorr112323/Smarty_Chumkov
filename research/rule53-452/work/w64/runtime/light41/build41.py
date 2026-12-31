"""L41/L42 technical only. Isolated source patch over a selected F29 package, no EXE, no product timing."""
import base64,json,subprocess,struct,sys,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
L28=HOME/'light28'
sys.path[:0]=[str(HERE),str(HOME),str(L28)]
import adapter41 as a
from adapter41 import b
import lossless as l,pack as earlier,packm,auditlt64,release_archive64 as audit,compactexe64 as exe
from budget128 import task_limits,local_env
from p4pack64 import standard_zip
from codec64 import exact_json
SOURCE=a.REFERENCE
CODE='spanver/product.py'
BRIDGE='spanver/plugin64.py'
MODEL='spanver/model64.json.z'
SUMS='SHA256SUMS.txt'
TABLE='spanver/runtime64.z'
EDITABLE={TABLE,CODE,BRIDGE,MODEL,SUMS,'README.txt',*audit.CACHES}
def check():
    a.require()
    b.check()
    assert b.shafile(HOME/'byte64.py')=='6f7fc32acf96e2937649c53ff4d1ab64f308e7d843c5b34523a0209e7bd6bbb0'
    assert b.shafile(HERE/'adapter41.py')=='c6d2473f8c960306ac353fc34e31b7e213113c2024244b1c61c5edc7c9ec7d50'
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
def once(mode,placement):
    info=check()
    src,prior=a.parent(mode)
    lab,k,name,h,receipt,active_sha=SOURCE[mode]
    before,old=l.original(b.read(src/b.PACKED))
    audit_files,idx=audit.files_from(b.read(src/b.PACKED))
    assert before==audit_files and len(before)==86
    baseline=prior[k.lower()]
    mapped=baseline['native']['added']
    assert b.sha(before[TABLE])=='3b91cce93d020c5c55510dede62d5f9f12448db7563493bb1ad6b9bd78b180c2'
    assert b.sha(before[MODEL])==prior['model_packed']
    assert b.sha(exact_json(json.loads(zlib.decompress(before[MODEL]))['model']))==active_sha
    program,bridge=a.transform(before[CODE],before[BRIDGE],mapped,placement)
    guide=a.one(before['README.txt'].decode('utf8'),'Техническая сборка с F29.','Техническая сборка с F41.').encode('utf8')
    mutable={CODE,'README.txt',SUMS,*audit.CACHES}
    if placement=='plugin':mutable.add(BRIDGE)
    else:assert bridge==before[BRIDGE]
    files={n:v for n,v in before.items() if n not in mutable}
    files.update({CODE:program,BRIDGE:bridge,'README.txt':guide,**caches(program)})
    graph=auditlt64.audit({**files,**{k:b.read(b.SOURCE/k) for k in auditlt64.LT}})
    assert graph['isolated'] and graph['removed']==prior['training_graph']['removed']
    cache={b.sha(v):old[n] for n,v in files.items() if n not in mutable}
    standard,allfiles,choices=standard_zip(files,cache)
    assert allfiles.keys()==before.keys()
    changed=sorted(n for n in allfiles if before[n]!=allfiles[n])
    assert set(changed)==mutable
    originals,streams=l.original(standard)
    assert originals==allfiles
    targets=[n for n in changed if streams[n][1]==8 and len(originals[n])>=1500]
    final,delta=l.optimized(originals,streams,targets,pack=encode)
    assert len(standard)-len(final)==delta['gain']
    finalfiles,index=audit.files_from(final)
    assert finalfiles==allfiles
    compression={n:prior['compression'][n] if n not in changed else
          delta['choices'][n] if delta['choices'][n][2]==-1 else choices[n] for n in sorted(allfiles)}
    assert all(compression[n][:2]==[row['method'],row['packed']]for n,row in index.items())
    signature={n:b.sha(v) for n,v in finalfiles.items() if n.endswith('.py')}
    note=dict(plan=a.PLAN,implementation={n:b.shafile(HERE/n) for n in ('adapter41.py',Path(__file__).name)},
        mode=mode,placement=placement,edits=a.F41,tests=a.AUTH['edcheck2.py'],prior_edits=a.F29,prior_tests=a.TEST29,
        approvals=a.AUTH,changed=changed,source=lab,source_mode=k,reference=h,receipt=receipt,
        prior_product=prior['product'],prior_plugin=prior['plugin'][BRIDGE],native=baseline['native'],
        table=b.sha(before[TABLE]),table_bytes=len(before[TABLE]),precompression=len(standard),
        reused=86-len(changed),deflate=info,compression_trials=delta['records'],scripts=baseline['scripts'])
    meta=dict(prior)
    meta.pop('identical_rebuild')
    meta['link_programs']={**prior['link_programs'],**{'light41/'+n:v for n,v in note['implementation'].items()}}
    meta.update(product=b.sha(program),code=b.sha(b.json_bytes(signature)),plugin={BRIDGE:b.sha(bridge)},
          zip=b.sha(final),zip_bytes=len(final),zip_pass=len(final)<=b.CAP,manifest=b.sha(finalfiles[SUMS]),
          expanded=sum(map(len,finalfiles.values())),training_graph=graph,compression=compression,
          attempts=[dict(prior['attempts'][-1],bytes=len(final))],link=dict(prior['link'],mode=mode),l41=note,
          projection=dict(prior['projection'],source=b.sha(program)),
          assembly_inputs={**prior['assembly_inputs'],'spanver/adjust.py':a.F41})
    for key in ('web','theta','plugin_model','model_json','model_packed','calibration','reduction','asset','entry63'):
        assert meta[key]==prior[key]
    return final,meta
def twice(mode,placement):
    data,meta=once(mode,placement)
    twin,proof=once(mode,placement)
    assert data==twin and meta==proof
    return data,dict(meta,identical_rebuild=True)
def build(mode,run):
    assert run.isalnum() and mode in SOURCE and __debug__
    out=HERE/run/mode
    assert not out.exists()
    attempts=[]
    for placement in ('product','plugin'):
        raw,meta=twice(mode,placement)
        folder=out/placement/a.NAME[mode]/mode/'standard'
        index=earlier.emit(folder,raw,meta)
        ok=meta['zip_pass']
        failed=0 if ok else len(raw)-b.CAP
        info=dict(path=folder.relative_to(HERE).as_posix(),sha256=meta['zip'],bytes=len(raw),
             headroom=b.CAP-len(raw),overrun=failed,mode=mode,placement=placement,placement_origin='plan.md',
             product=meta['product'],plugin=meta['plugin'][BRIDGE],model=meta['model_json'],packed=meta['model_packed'],
             theta=meta['theta'],count=len(index),changed=meta['l41']['changed'],manifest=meta['manifest'],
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
    b.write(out/'attempts.json',b.receipt(attempts))
    return attempts
if __name__=='__main__':
    usage=task_limits()
    mode,run=sys.argv[1:]
    try:status=build(mode,run)
    except Exception:
        import traceback
        b.write(HERE/(run+'-'+mode+'-failure.txt'),traceback.format_exc().encode('utf8'))
        raise
    print('verified',mode,status[-1]['overrun']==0,usage(),flush=True)
