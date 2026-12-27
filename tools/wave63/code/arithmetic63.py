"""Numerical audit of the original full-training D1 export. No product release or validation."""
from pathlib import Path
import hashlib,sys,os,json,datetime,math,zipfile,decimal,subprocess,re,struct,contextlib,functools
import collections
C=Path(__file__).resolve().parent
sys.path.insert(0,str(C))
W=Path(os.environ['WORK63']).resolve()
ROOT=Path(os.environ['ROOT_PROJECT']).resolve()
REG=W/'publication/arithmetic'
NOTICE='44a3f7408db8193511ea18a7e40c8fdb0f9f10e4b7329fae338635091ec946e0'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(path):return json.loads(path.read_bytes())
def check(data):return hashlib.sha256(data).hexdigest()
def sha(path):return check(path.read_bytes())
def store(path,value):
    with path.open('xb') as f:
        f.write(json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False,indent=2).encode()+b'\n')
def parent(name):
    assert re.fullmatch(r'precision63-[a-z0-9]{1,12}',name)
    root=W.parent/name
    assert __debug__ and root.resolve().parent==W.parent and root.drive.upper()==Path(os.environ['TEMP']).drive.upper()=='F:'
    assert sys.version_info[:3]==(3,12,14) and sha(REG/'registration.json')==NOTICE
    pin=read(REG/'registration.json')
    assert sha(Path(sys.executable))==pin['exe']
    assert sha(REG/'plan.md')==pin['plan']
    for s,h in pin['inputs'].items():assert sha(W/s)==h
    for s,h in pin['pins'].items():assert sha(ROOT/s)==h
    assert sha(Path(os.environ['OLD_DEV'])/'tools/detector_augmentation.py')==pin['aug']
    assert sha(Path(os.environ['W61_ZIP']))==pin['archive']
    assert read(W/'parity/pinned_start.json')['wheels']=={f.name:sha(f) for f in (W/'pins/wheels').glob('*.whl')}
    return root,pin
def envblock(evt,_):
    if evt in ('socket.connect','socket.sendto','socket.getaddrinfo','socket.bind'):raise PermissionError(evt)
def generate(name):
    path,pin=parent(name)
    assert not path.exists()
    node=Path(os.environ['NODE63'])
    assert sha(node)==pin['node']
    src=C/'integers63.cjs'
    env={k:os.environ[k] for k in ('TEMP','TMP','TMPDIR','SystemRoot')}
    sys.addaudithook(envblock)
    path.mkdir()
    v=subprocess.check_output([str(node),'-p','JSON.stringify([process.version,process.versions.v8])'],cwd=path,env=env)
    assert json.loads(v)==[pin['shell'],pin['v8']]
    dt=subprocess.check_output([str(node),str(src)],cwd=path,env=env)
    assert len(dt)==2000001*8
    with (path/'lengths.bin').open('xb') as f:f.write(dt)
    store(path/'setup.json',dict(utc=now(),driver=sha(Path(__file__)),registration=NOTICE,backend=sha(src),
        node=sha(node),versions=json.loads(v),points=2000001,table=check(dt),modes=pin['expected']))
    print('Setup',sha(path/'setup.json'),now(),flush=True)
def bitdiff(a,b):
    if a==b:return 0
    return abs(struct.unpack('>Q',struct.pack('>d',a))[0]-struct.unpack('>Q',struct.pack('>d',b))[0])
class Arithmetic:
    def __init__(self,mode,dt,np):
        self.mode=mode
        self.table=dt
        self.np=np
        self.count=0
        self.diff=0
        self.maxulp=0
        self.domain=set()
        self.context=decimal.Context(prec=88,rounding=decimal.ROUND_HALF_EVEN)
    def __getattr__(self,key):return getattr(math,key)
    @functools.lru_cache(None)
    def value(self,i):
        if self.mode=='V':return struct.unpack_from('<d',self.table,i*8)[0]
        if self.mode=='N':return float(self.np.log1p(self.np.float64(i)))
        if self.mode=='D':return float(self.context.ln(decimal.Decimal(i+1)))
        assert self.mode=='W'
        return math.log1p(i)
    def log1p(self,n):
        i=int(n)
        assert 0<=i<=2000000 and i==n
        self.count+=1
        self.domain.add(i)
        a,b=math.log1p(n),self.value(i)
        if a!=b:
            self.diff+=1
            self.maxulp=max(self.maxulp,bitdiff(a,b))
        return b
    def evidence(self):
        return dict(calls=self.count,changed=self.diff,maximum_ulp=self.maxulp,distinct=len(self.domain),
             lookup=check(b''.join(struct.pack('<id',i,self.value(i)) for i in sorted(self.domain))))
@contextlib.contextmanager
def numerical(runtime,modules):
    assert all(m.math is math for m in modules)
    try:
        for m in modules:m.math=runtime
        yield
    finally:
        for m in modules:m.math=math
def tree_delta(arch,rec):
    a,b=arch['candidate'],rec['candidate']
    levels=collections.Counter()
    differing=collections.Counter()
    maximum=tol=0
    leaves=nodes=0
    for t,u in zip(a['trees'],b['trees'],strict=True):
        for x,y in zip(t,u,strict=True):
            key='v' if x['leaf'] else 't'
            if x['leaf']:leaves+=1
            else:nodes+=1
            assert {k:v for k,v in x.items() if k!=key}=={k:v for k,v in y.items() if k!=key}
            if x[key]!=y[key]:
                differing['leaves' if x['leaf'] else 'thresholds']+=1
                if not x['leaf']:
                    h=bitdiff(x[key],y[key])
                    levels[(arch['features'][x['f']],x[key].hex(),y[key].hex(),h)]+=1
                    tol=max(tol,h)
                maximum=max(maximum,abs(x[key]-y[key]))
    gate={}
    for key in ('mu','w','sd','b'):
        q,z=arch['pair'][key],rec['pair'][key]
        if key=='b':q,z=[q],[z]
        delta=[abs(i-j) for i,j in zip(q,z,strict=True)]
        gate[key]=dict(items=len(q),changed=sum(t>0 for t in delta),maximum=max(delta))
    return dict(leaves=leaves,nodes=nodes,changed_leaves=differing['leaves'],changed_thresholds=differing['thresholds'],
        maximum=maximum,largest_step=tol,feature_diff=[dict(channel=c,archive=i,replay=j,spacing=g,count=n)
            for (c,i,j,g),n in sorted(levels.items())],gate=gate)
def fit(name,mode):
    seconds=datetime.datetime.now(datetime.timezone.utc)
    path,pin=parent(name)
    assert mode in pin['expected']
    setup=read(path/'setup.json')
    assert setup['registration']==NOTICE and setup['driver']==sha(Path(__file__)) and setup['backend']==sha(C/'integers63.cjs')
    table=(path/'lengths.bin').read_bytes()
    assert check(table)==setup['table']
    sys.addaudithook(envblock)
    import parity63 as original
    from tools.training_registry import load_registry
    from continuity63 import isolation
    from spanver import claim_evidence,module,ranker,fresh_ranker
    np=original.np
    versions=[x.__version__ for x in (np,original.scipy,original.sklearn,original.joblib,original.threadpoolctl)]
    pinpath=W/'pins/py'
    assert versions==original.PINS and pinpath in Path(np.__file__).resolve().parents
    for name0 in (original.scipy,original.sklearn,original.joblib,original.threadpoolctl):
        assert pinpath in Path(name0.__file__).resolve().parents
    assert all(os.environ[v]=='1' for v in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'))
    assert os.environ['PYTHONHASHSEED']=='0' and os.environ['OPENBLAS_CORETYPE']=='Haswell'
    rec=isolation()
    source,v,prov=load_registry(Path(os.environ['OLD_DEV'])/'out/data',root=ROOT,with_provenance=True)
    assert prov==rec['receipt'] and rec['val_intersections']==0
    valkeys=set().union(*(original.data_keys(r) for r in v))
    assert not valkeys & set().union(*(original.data_keys(r) for r in source))
    del v
    with zipfile.ZipFile(os.environ['W61_ZIP']) as z:
        archived=z.read('spanver/ranker_weights.json')
    assert archived==(ROOT/'spanver/ranker_weights.json').read_bytes()
    ref=json.loads(archived)
    assert ref['training']['training_data_sha256']==prov['training_data_sha256']
    fn=original.functions()
    aug,desc=fn.generate(source)
    assert len(source)==2584 and len(aug)==6973 and not valkeys&set().union(*(original.data_keys(r) for r in aug))
    assert ref['training']['augmentation_sha256']==desc['sha256']
    previous=read(W/'parity/pinned_archive.json')
    assert previous['augmented']==desc and previous['registration']['versions']==versions
    head=dict(utc=now(),began=seconds.isoformat(),setup=sha(path/'setup.json'),mode=mode,script=sha(Path(__file__)),
        versions=versions,package=pin['archive'],record=pin['pins']['spanver/ranker_weights.json'],train=len(source),
        augmented=len(aug),augmentation=desc['sha256'],shared_with_val=0,training_only=True,updated_hyperparameters=False,
        validation_calls=0,acceptance_calls=0,semantic_calls=0)
    stamp=path/(mode+'-begin.json')
    store(stamp,head)
    modules=(module,ranker,fresh_ranker,claim_evidence)
    print('Computing',mode,versions,now(),flush=True)
    runtime=Arithmetic(mode,table,np)
    with numerical(runtime,modules):
        x,y,wt,groups=original.train_matrix(fn,source+aug,{})
    assert x.shape==(130587,57) and list(y.shape)==[130587] and str(y.dtype)=='int32'
    assert sum(y)==18527 and np.isfinite(x).all() and np.isfinite(wt).all()
    input_hash=check(x.tobytes()+y.tobytes()+wt.tobytes())
    if mode=='W':assert input_hash==previous['matrix_sha']
    score=dict(size=list(x.shape),positives=int(sum(y)),input_hash=input_hash,row_weight=check(wt.tobytes()),
        target_hash=check(y.tobytes()),columns=[check(x[:,i].tobytes()) for i in range(x.shape[1])])
    ctrl=path/'control_TRAIN.f64'
    if mode=='W':
        with ctrl.open('xb') as f:f.write(x.tobytes())
        assert sha(ctrl)==read(W/'parity/matrix_standardized.json')['x']
    else:
        assert sha(ctrl)==read(W/'parity/matrix_standardized.json')['x']
    test=np.memmap(ctrl,dtype='float64',mode='r',shape=x.shape)
    score.update(changed_cells=int(np.sum(x!=test)),changed_rows=int(np.sum(np.any(x!=test,axis=1))),
        cell_max=float(np.abs(x-test).max()),by_feature=np.sum(x!=test,axis=0).tolist())
    print('Matrix',mode,score['input_hash'],score['changed_cells'],now(),flush=True)
    clf=fn.fit(x,y,wt,ref['training']['parameters'])
    forest=fn.export(clf)
    with numerical(runtime,modules):
        gate,arrays=fn.fit_pair(clf,x,groups)
    payload=dict(schema=fresh_ranker.SCHEMA,features=list(fresh_ranker.FEATURE_NAMES),candidate=forest,pair=gate,
        pair_features=list(fresh_ranker.PAIR_FEATURE_NAMES),config=ref['config'],training=dict(ref['training'],augmentation_sha256=desc['sha256']))
    receipt=dict(forest=original.digest(forest),gate=original.digest(gate),assembled=check(fn.serialized(payload)),
        pair_design=check(b''.join(t.tobytes() for t in arrays)))
    expected=dict(forest=original.digest(ref['candidate']),gate=original.digest(ref['pair']),assembled=check(archived))
    if mode=='W':assert receipt==previous['repeat'][0]==previous['repeat'][1]
    comparison=original.compare(ref,payload)
    audit=tree_delta(ref,payload) if comparison['structure'] else None
    if mode=='W':
        assert comparison==previous['comparison']
        assert audit['changed_thresholds']==45 and audit['largest_step']==1 and audit['changed_leaves']==0
    assert all(mod.math is math for mod in modules)
    result=dict(utc=now(),mode=mode,begin=sha(stamp),receipt=receipt,goal=expected,comparison=comparison,
       numerical=runtime.evidence(),matrix=score,details=audit,exact_bytes=fn.serialized(payload)==archived,
       exact_forest=expected['forest']==receipt['forest'],exact_gate=expected['gate']==receipt['gate'])
    store(path/(mode+'.json'),result)
    print('Finished',mode,comparison['exact_trees'],result['exact_forest'],result['exact_gate'],result['exact_bytes'],now(),flush=True)
if __name__=='__main__':
    assert __debug__ and len(sys.argv)>=3
    name=sys.argv[1]
    for action in sys.argv[2:]:
        if action=='new':generate(name)
        else:fit(name,action)
