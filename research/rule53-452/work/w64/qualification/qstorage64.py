"""Check distribution sizes and optional, local encoder for two synthetic calls only."""
from qpaths64 import *
from ops63 import clean_extra
from collections import Counter
import shutil, platform
HERE=D/'storage'
RES=BASE/'resources'
META=V/'optional'
LIB=RES/'accelerated/runtime'
WEIGHTS=RES/'public-models/rubert-tiny2'
WORKER=V/'code/optworker363.py'
EXPECTED='0c9bc782f0395f436c3de02adf16e91db3d2ae4240831b1bcf59af3f62862cf0'
def fixed():
    files={HERE/'plan.md':'4f3054e44adbea47413e66ea5113ab252bc5a21096afa5c306ce9a44a69f7c43',
           META/'files.json':'7777d7f39c212e2c0c11d0d32de2d7bf0525f0276d6fb0c36105c39560236344',
           META/'runtime.json':'7c47850d13812d00d0d996d335c32d404850452a50425b04a5a6238566193175',
           WORKER:'04d8598a74036042be71a61efd9814b9b63bf6784e7f9206c2ed92812f394aa5',
           RES/'accelerated/whl.json':'fe06125efd124f547979a8b97386bd6e8f38687f1d98667ee471ae64bd4bedef'}
    for p in [HERE/'registration.json',Path(__file__),D/'qpaths64.py',V/'code/ops63.py',V/'code/funcbase63.py']:
        files[p]=sha(p)
    for p,h in files.items():assert sha(safe_file(p))==h,p.name
    assert files[HERE/'plan.md']==read(HERE/'registration.json')['plan']
    return {p.relative_to(BASE).as_posix():h for p,h in files.items()}
def inventory():
    meta=read(META/'runtime.json')
    assert meta['files']==sha(META/'files.json')
    sets=read(META/'files.json')
    assert Path(os.environ['BDEPS63'])/'runtime'==LIB and Path(os.environ['BERT63'])==WEIGHTS
    result={}
    for group,directory,n_items,volume in [('model',WEIGHTS,6,120369739),('runtime',LIB,16733,497844531)]:
        seen=set();nbytes=0
        assert directory.resolve(strict=True)==directory and not directory.is_junction() and not directory.is_symlink()
        for base,dirs,paths in os.walk(directory,followlinks=False):
            folder=Path(base)
            for d in dirs:
                pp=folder/d
                assert not pp.is_symlink() and not pp.is_junction()
            for n in paths:
                p=folder/n
                k=p.relative_to(directory).as_posix()
                assert k in sets[group] and k not in seen,(group,k)
                assert p.is_file() and not p.is_symlink()
                size,h=sets[group][k]
                assert p.stat().st_size==size and sha(p)==h,(group,k)
                nbytes+=size;seen.add(k)
        assert seen==set(sets[group]) and len(seen)==n_items and nbytes==volume
        result[group]=dict(files=len(seen),bytes=nbytes,tree=digest(sets[group]))
        print('Verified',group,len(seen),nbytes,now(),flush=True)
    assert meta['deployed_bytes']==result['runtime']['bytes'] and meta['model_bytes']==result['model']['bytes']
    encoder=dict(schema='encoder-bundle-v1',files_sha256={k:v[1] for k,v in sets['model'].items()})
    assert digest(encoder)==EXPECTED
    result['encoder']=EXPECTED;result['file_bytes']=sets['model']['pytorch_model.bin'][0]
    result['configuration']=encoder['files_sha256']
    return result
def linked(files):
    head=strict(files['spanver/model_head.json'])
    assert head['schema']=='lexical-token-ensemble-v1'
    assert head['feature_schema_version']=='token-five-v2' and head['weights_sha256']==EXPECTED
    assert head['lexical_sha256']==H(files['spanver/ranker_weights.json'])
    assert head['precision_sha256']==H(files['spanver/precision_config.json'])
    return dict(head=H(files['spanver/model_head.json']),head_kind=head['schema'],schema=head['feature_schema_version'],
        lexical=head['lexical_sha256'],precision=head['precision_sha256'],encoder=EXPECTED,
        prior_calibration_split=head['span_calibration']['fit_split'],development_inputs=False)
def preflight(path,h,tag):
    assert re.fullmatch('tech[a-z]+[0-9]+',tag)
    files,raw,info=envelope(path,h)
    assert 'TECH' in raw['name']
    snap=fixed()
    report=linked(files)
    receipt=inventory()
    assert snap==fixed()
    stamp=HERE/(tag+'-only.json')
    lock(stamp,dict(utc=now(),inventory=receipt,inputs=snap,archive=h,technical=report,product_calls=0))
    print('Storage only',sha(stamp),report,flush=True)
def confirm(path,h):
    cfg=qualified(path,h)
    p=cfg['products'][0]
    pins=fixed()
    assert all(cfg['pinned'][k]==v for k,v in pins.items())
    files,raw,info=envelope(BASE/p['zip'],p['zip_sha256'])
    dist=D/p['folder']
    folder=HERE/'confirmation'
    stamp=begin_once(folder/'start.json',dict(release=h,primary=p['name'],inputs=pins,source=p['zip_sha256']))
    head=linked(files);inv=inventory()
    assert fixed()==pins
    storage=dict(exe=(BASE/p['exe']).stat().st_size,zip=info['bytes'],unpacked=info['unpacked'])
    light=sum(storage.values());extra=sum(inv[x]['bytes'] for x in ('runtime','model'));total=light+extra
    assert light and extra
    sizes=dict(**storage,compact_keep_all=light,compact_limit=100000000,compact_pass=light<=100000000,
       external=extra,expanded_only=extra+storage['unpacked'],combined_keep_all=total,
       combined_limit=1500000000,combined_pass=total<=1500000000,zip_pass=storage['zip']<=600000,exe_pass=storage['exe']<=9000000)
    fs=shutil.disk_usage(HERE)
    store=write_json(folder/'bytes.json',dict(start=stamp,release=h,head=head,inventory=inv,sizes=sizes,machine=platform.platform(),
        drive=HERE.drive,free_before=fs.free,free_min=1500000000,available=fs.free>=1500000000))
    tmp=folder/'tmp';tmp.mkdir()
    env=clean_extra(tmp);env.update(TORCH_FORCE_WEIGHTS_ONLY_LOAD='1',HF_HUB_DISABLE_PROGRESS_BARS='1')
    for x in ['HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE','HF_HUB_DISABLE_TELEMETRY']:assert env[x]=='1'
    assert all(Path(env[x]).drive.lower()=='f:' for x in ['TMP','TORCH_HOME','TEMP','HF_HOME','APPDATA','LOCALAPPDATA'])
    call=[sys.executable,'-I','-B','-S','-X','utf8',str(WORKER),str(dist),str(LIB),str(WEIGHTS)]
    mark=begin_once(folder/'worker.begin.json',dict(start=stamp,storage=store,python=sha(Path(sys.executable)),only_weights=True))
    job=subprocess.run(call,env=env,cwd=dist,capture_output=True,timeout=1200)
    info=dict(stdout_sha=H(job.stdout),stderr_sha=H(job.stderr),code=job.returncode)
    if job.returncode:
        log=job.stderr.decode('utf8','replace').splitlines()
        info.update(reason=(log[-1][:360] if log else 'no details'))
        lock(folder/'worker.error.json',dict(start=mark,**info))
        raise RuntimeError(info)
    result=strict(job.stdout)
    assert result['weights']==EXPECTED and result['inputs']==2 and result['offline'] and result['backend']=='ensemble'
    assert all(math.isfinite(t) and t>0 for t in result['seconds'])
    assert qualified(path,h)==cfg and fixed()==pins
    dest=folder/'complete.json'
    lock(dest,dict(utc=now(),start=stamp,mark=mark,storage=store,sizes=sizes,head=head,inventory=inv,worker=info,
                      release=h,test=result,measured_quality=False,applicability='Windows CPython 3.12.14 ZIP only'))
    print('Optional mode',sha(dest),result,sizes,flush=True)
if __name__=='__main__':
    if len(sys.argv)==5 and sys.argv[1]=='dry':preflight(Path(sys.argv[3]),sys.argv[4],sys.argv[2])
    else:
        assert len(sys.argv)==4 and sys.argv[1]=='confirm'
        confirm(Path(sys.argv[2]),sys.argv[3])
