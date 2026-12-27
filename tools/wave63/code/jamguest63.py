"""Inside the standalone TCG guest. No host devices or network interfaces."""
import sys,os,hashlib,json,math,struct,ast,time
from pathlib import Path
from collections import Counter
from types import SimpleNamespace
def no_network(tag,args):
    if tag.startswith('socket.'):raise PermissionError(tag)
sys.addaudithook(no_network)
def check(data):return hashlib.sha256(data).hexdigest()
def digest(x):return check(json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode())
def read(key):return json.loads(Path(key).read_bytes())
def report(label,body):
    payload=json.dumps(body,ensure_ascii=True,sort_keys=True,allow_nan=False,separators=(',',':'))
    print('RECORD_'+label+' '+check(payload.encode())+' '+payload,flush=True)
def definitions(src,extra):
    tree=ast.parse(Path(src).read_bytes())
    functions=[t for t in tree.body if isinstance(t,ast.FunctionDef) and t.name in extra]
    assert {x.name for x in functions}==set(extra)
    return ast.Module(body=functions,type_ignores=[])
def original():
    from spanver import fresh_ranker
    from spanver.claims import candidate_spans
    from spanver.evaluate import iou
    from tools.detector_augmentation import generate
    env=dict(Counter=Counter,fresh_ranker=fresh_ranker,candidate_spans=candidate_spans,SEED=0,math=math,json=json,iou=iou)
    src='tools/train_detector_ranker.py'
    names=('serialized','params_of','train_rows','fit','export','fit_pair_matrix','fit_pair')
    exec(compile(definitions(src,names),src,'exec'),env)
    return SimpleNamespace(generate=generate,**{k:env[k] for k in names})
def compare(ref,obtained):
    env=dict(struct=struct,collections=__import__('collections'))
    for path,selected in [('parity63.py',('compare',)),('arithmetic63.py',('bitdiff','tree_delta'))]:
        exec(compile(definitions(path,selected),path,'exec'),env)
    comp=env['compare'](ref,obtained)
    details=env['tree_delta'](ref,obtained) if comp['structure'] else None
    return comp,details
def work():
    assert __debug__ and sys.version_info[:3]==(3,11,18) and sys.flags.hash_randomization==0
    assert sys.flags.no_site and sys.dont_write_bytecode and os.listdir('/sys/class/net')==['lo']
    assert Path.cwd()==Path('/experiment')
    spec=read('spec.json')
    for k,v in spec['files'].items():assert check(Path(k).read_bytes())==v
    head=read('start.json')
    assert head['sha256']==check(Path('train.json').read_bytes()) and head['rows']==2584 and head['count']==6973
    assert spec['registration']==head['reg']
    sys.path.insert(0,'/experiment')
    import numpy as np,scipy,sklearn,joblib,threadpoolctl,platform
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from spanver import fresh_ranker
    func=original()
    versions=[m.__version__ for m in (np,scipy,sklearn,joblib,threadpoolctl)]
    assert versions==['1.26.4','1.14.1','1.5.2','1.4.2','3.5.0']
    assert os.environ['PYTHONHASHSEED']=='0' and os.environ['OPENBLAS_CORETYPE']=='Haswell'
    libs=[{k:t.get(k) for k in ('architecture','num_threads','version','internal_api')} for t in threadpoolctl.threadpool_info()]
    assert all(t['num_threads']==1 for t in libs)
    assert [t['architecture'] for t in libs if t['internal_api']=='openblas']==['Haswell','Haswell']
    report('ENV',dict(python=sys.version.split()[0],packages=versions,host=platform.machine(),
        kernel=platform.release(),libc=platform.libc_ver(),libraries=libs,network_devices=0,registration=spec['registration'],
        source=check(Path('spec.json').read_bytes()),hash_seed=0,seed=0))
    train=read('train.json')
    assert len(train)==2584 and all(list(x)==head['added_fields'] for x in train)
    aug,augment=func.generate(train)
    assert len(aug)==6973 and augment['sha256']==head['synth']
    cfg=read('fixed.json')
    assert cfg['training']['seed']==0 and cfg['training']['training_data_sha256']==head['train']
    assert cfg['training']['augmentation_sha256']==augment['sha256']
    params=cfg['training']['parameters']
    assert params==dict(max_iter=140,max_leaf_nodes=31,learning_rate=.08,l2_regularization=5.0,min_samples_leaf=25)
    report('TRAIN',dict(counts=[len(train),len(aug)],parameters=params,generation=augment['sha256'],
                         training=cfg['training']['training_data_sha256'],val=0,acceptance=0))
    vectors,labels,weights,counts,groups=func.train_rows(train+aug)
    x,y,wt=np.asarray(vectors,dtype=float),np.asarray(labels,dtype=int),np.asarray(weights,dtype=float)
    del vectors,labels,weights
    assert x.shape==(130587,57) and y.shape==wt.shape==(130587,) and str(y.dtype)=='int64'
    assert int(y.sum())==18527 and np.isfinite(x).all() and np.isfinite(wt).all()
    assert len(groups)==9557
    standard=check(x.tobytes()+y.astype('int32').tobytes()+wt.tobytes())
    report('MATRIX',dict(shape=list(x.shape),counts=counts,dtypes=[str(a.dtype) for a in (x,y,wt)],positives=int(y.sum()),
        standard=standard,full=check(x.tobytes()+y.tobytes()+wt.tobytes()),row_weight=check(wt.tobytes()),
        columns=[check(x[:,i].tobytes()) for i in range(x.shape[1])],target_hash=check(y.astype('int32').tobytes())))
    fitted=func.fit(x,y,wt,params)
    forest=func.export(fitted)
    report('FOREST',dict(hash=digest(forest),trees=len(forest['trees'])))
    gate,arrays=func.fit_pair(fitted,x,groups)
    assert list(arrays[0].shape)==[9557,70]
    payload=dict(schema=fresh_ranker.SCHEMA,features=list(fresh_ranker.FEATURE_NAMES),candidate=forest,pair=gate,
         pair_features=list(fresh_ranker.PAIR_FEATURE_NAMES),config=cfg['config'],training=cfg['training'])
    rec=dict(forest=digest(forest),gate=digest(gate),assembled=check(func.serialized(payload)),
        pair_design=check(b''.join(t.tobytes() for t in arrays)),
        pair_design_int32=check(arrays[0].tobytes()+arrays[1].astype('int32').tobytes()+arrays[2].tobytes()),
        pair_columns=[check(arrays[0][:,i].tobytes()) for i in range(arrays[0].shape[1])])
    archive=Path('spanver/ranker_weights.json').read_bytes()
    ref=json.loads(archive)
    goal=dict(forest=digest(ref['candidate']),gate=digest(ref['pair']),assembled=check(archive))
    comp,det=compare(ref,payload)
    report('RESULT',dict(receipt=rec,goal=goal,comparison=comp,details=det,exact_bytes=func.serialized(payload)==archive,
        exact_forest=rec['forest']==goal['forest'],exact_gate=rec['gate']==goal['gate'],exact_parameters=ref==payload))
    print('LAB_OK',flush=True)
if __name__=='__main__':work()
