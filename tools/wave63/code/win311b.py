"""CPython 3.11 control for the archival 0.2.3 full fit. Strictly local and diagnostic."""
from pathlib import Path,PurePosixPath
import sys,os,hashlib,zipfile,re
sys.path.insert(0,str(Path(__file__).resolve().parent))
from arithmetic63 import (W,ROOT,REG,NOTICE,C,check,sha,store,read,now,envblock,Arithmetic,numerical,tree_delta)
MANIFEST='e233afccab92b38a7afef136542a5a87f73aed224831b099173ab3b369fc2735'
HERE=W/'publication/python311'
DATA=W.parent/'precision63-01'
WHL=W.parents[1]/'resources/cp311training/wheels'
def verify(name):
    assert __debug__ and re.fullmatch(r'win311-[a-z0-9]{1,10}',name)
    assert W.drive==Path(os.environ['TEMP']).drive=='F:'
    out=W.parent/name
    assert out.resolve().parent==W.parent and not out.is_symlink()
    assert sha(HERE/'registration.json')==MANIFEST
    control=read(HERE/'registration.json')
    assert sha(HERE/'plan.md')==control['plan']
    assert sha(REG/'registration.json')==control['reference']==NOTICE
    assert sha(ROOT/'.github/workflows/metrics.yml')==control['workflow']
    assert sha(W/'parity/pinned_start.json')==control['pin']
    assert sha(Path(sys.executable))==control['exe'] and sys.version_info[:3]==(3,11,9)
    assert sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
    for s,h in control['comparisons'].items():assert sha(DATA/s)==h
    for s,h in control['scripts'].items():assert sha(C/s)==h
    pin=read(REG/'registration.json')
    assert sha(REG/'plan.md')==pin['plan']
    for s,h in pin['inputs'].items():assert sha(W/s)==h
    for s,h in pin['pins'].items():assert sha(ROOT/s)==h
    assert sha(Path(os.environ['OLD_DEV'])/'tools/detector_augmentation.py')==pin['aug']
    assert sha(Path(os.environ['W61_ZIP']))==pin['archive']
    return out,control,pin
def packages(path):
    files={p.relative_to(path).as_posix():sha(p) for p in path.rglob('*') if p.is_file()}
    return dict(n=len(files),bundle=check(''.join(k+' '+files[k]+'\n' for k in sorted(files)).encode()))
def prepare(name):
    path,control,pin=verify(name)
    sys.addaudithook(envblock)
    path.mkdir()
    d=path/'py'
    d.mkdir()
    wheels=control['wheels']
    assert len(wheels)==5
    for n,h in wheels.items():
        base=W/'pins/wheels' if n.endswith('py3-none-any.whl') else WHL
        f=base/n
        assert f.name==n and f.is_file() and sha(f)==h
        with zipfile.ZipFile(f) as wheel:
            assert wheel.testzip() is None
            for entry in wheel.infolist():
                p=PurePosixPath(entry.filename)
                assert not p.is_absolute() and '..' not in p.parts and ':' not in entry.filename
                assert '\\' not in entry.filename and d in (d/p).resolve().parents
                if not entry.is_dir():assert not (d/p).exists()
                wheel.extract(entry,d)
    store(path/'start.json',dict(utc=now(),plan=MANIFEST,exe=sha(Path(sys.executable)),wheels=wheels,
        python=sys.version.split()[0],packages=packages(d),script=sha(Path(__file__))))
    print('Prepared',sha(path/'start.json'),now(),flush=True)
def fit(name,mode):
    start=now()
    path,control,pin=verify(name)
    assert mode in control['modes']
    record=read(path/'start.json')
    assert record['script']==sha(Path(__file__)) and record['plan']==MANIFEST
    assert record['wheels']==control['wheels'] and packages(path/'py')==record['packages']
    table=(DATA/'lengths.bin').read_bytes()
    assert check(table)==read(DATA/'setup.json')['table']
    sys.path.insert(0,str(path/'py'))
    sys.addaudithook(envblock)
    import parity63 as original
    from tools.training_registry import load_registry
    from continuity63 import isolation
    from spanver import claim_evidence,module,ranker,fresh_ranker
    np=original.np
    libs=(np,original.scipy,original.sklearn,original.joblib,original.threadpoolctl)
    versions=[x.__version__ for x in libs]
    assert versions==original.PINS
    for lib in libs:assert (path/'py') in Path(lib.__file__).resolve().parents
    assert all(os.environ[v]=='1' for v in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'))
    assert os.environ['OPENBLAS_CORETYPE']=='Haswell'
    rec=isolation()
    source,v,prov=load_registry(Path(os.environ['OLD_DEV'])/'out/data',root=ROOT,with_provenance=True)
    assert prov==rec['receipt'] and rec['val_intersections']==0
    valkeys=set().union(*(original.data_keys(r) for r in v))
    assert not valkeys & set().union(*(original.data_keys(r) for r in source))
    del v
    with zipfile.ZipFile(os.environ['W61_ZIP']) as z:
        archived=z.read('spanver/ranker_weights.json')
    assert archived==(ROOT/'spanver/ranker_weights.json').read_bytes()
    ref=original.json.loads(archived)
    assert ref['training']['training_data_sha256']==prov['training_data_sha256']
    fn=original.functions()
    aug,desc=fn.generate(source)
    assert len(source)==2584 and len(aug)==6973 and not valkeys&set().union(*(original.data_keys(r) for r in aug))
    assert ref['training']['augmentation_sha256']==desc['sha256']
    previous=read(W/'parity/pinned_archive.json')
    assert previous['augmented']==desc and previous['registration']['versions']==versions
    peer=read(DATA/(mode[0]+'.json'))
    prior=peer['matrix']
    head=dict(utc=now(),began=start,setup=sha(path/'start.json'),mode=mode,script=sha(Path(__file__)),
        versions=versions,package=pin['archive'],record=pin['pins']['spanver/ranker_weights.json'],train=len(source),
        augmented=len(aug),augmentation=desc['sha256'],shared_with_val=0,training_only=True,updated_hyperparameters=False,
        validation_calls=0,acceptance_calls=0,semantic_calls=0,python=sys.version.split()[0],seed=0,
        source=control['comparisons'][mode[0]+'.json'],isolated=bool(sys.flags.isolated))
    stamp=path/(mode+'-begin.json')
    store(stamp,head)
    modules=(module,ranker,fresh_ranker,claim_evidence)
    print('Computing',mode,versions,now(),flush=True)
    runtime=Arithmetic(mode[0],table,np)
    with numerical(runtime,modules):
        x,y,wt,groups=original.train_matrix(fn,source+aug,{})
    assert x.shape==(130587,57) and list(y.shape)==[130587] and str(y.dtype)=='int32'
    assert sum(y)==18527 and np.isfinite(x).all() and np.isfinite(wt).all()
    input_hash=check(x.tobytes()+y.tobytes()+wt.tobytes())
    score=dict(size=list(x.shape),positives=int(sum(y)),input_hash=input_hash,row_weight=check(wt.tobytes()),
        target_hash=check(y.tobytes()),columns=[check(x[:,i].tobytes()) for i in range(x.shape[1])])
    score['diff_columns']=[i for i,h in enumerate(score['columns']) if h!=prior['columns'][i]]
    print('Compared candidates with 3.12.14',mode,input_hash==prior['input_hash'],score['diff_columns'],now(),flush=True)
    clf=fn.fit(x,y,wt,ref['training']['parameters'])
    forest=fn.export(clf)
    with numerical(runtime,modules):
        gate,arrays=fn.fit_pair(clf,x,groups)
    payload=dict(schema=fresh_ranker.SCHEMA,features=list(fresh_ranker.FEATURE_NAMES),candidate=forest,pair=gate,
        pair_features=list(fresh_ranker.PAIR_FEATURE_NAMES),config=ref['config'],training=dict(ref['training'],augmentation_sha256=desc['sha256']))
    receipt=dict(forest=original.digest(forest),gate=original.digest(gate),assembled=check(fn.serialized(payload)),
        pair_design=check(b''.join(t.tobytes() for t in arrays)))
    expected=dict(forest=original.digest(ref['candidate']),gate=original.digest(ref['pair']),assembled=check(archived))
    comparison=original.compare(ref,payload)
    audit=tree_delta(ref,payload) if comparison['structure'] else None
    names={f:[n for n,a,b in zip(ref['pair_features'],ref['pair'][f],gate[f],strict=True) if a!=b] for f in ['mu','sd']}
    threads=[{k:t.get(k) for k in ('architecture','num_threads','internal_api','version')} for t in original.threadpoolctl.threadpool_info()]
    assert threads and all(t['num_threads']==1 for t in threads)
    assert all(t['architecture']=='Haswell' for t in threads if t['internal_api']=='openblas')
    assert all(mod.math is __import__('math') for mod in modules)
    result=dict(utc=now(),mode=mode,begin=sha(stamp),receipt=receipt,goal=expected,comparison=comparison,
       numerical=runtime.evidence(),matrix=score,details=audit,exact_bytes=fn.serialized(payload)==archived,
       exact_forest=expected['forest']==receipt['forest'],exact_gate=expected['gate']==receipt['gate'],
       differing=names,threadpool=threads,matched_candidates=input_hash==prior['input_hash'],
       matched_pairs=peer['receipt']['pair_design']==receipt['pair_design'])
    store(path/(mode+'.json'),result)
    print('Finished',mode,comparison,names,result['exact_forest'],result['exact_gate'],result['exact_bytes'],now(),flush=True)
if __name__=='__main__':
    assert __debug__ and len(sys.argv)==3
    if sys.argv[2]=='prepare':prepare(sys.argv[1])
    else:fit(*sys.argv[1:])
