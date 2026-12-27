"""Parity audit for the historical full TRAIN export. No val optimization or protected input."""
import ast,csv,base64,gc,math,os,re,sys,json,hashlib,importlib.util
from pathlib import Path
from collections import Counter
from types import SimpleNamespace
from common63 import *
from spanver import fresh_ranker
from spanver.claims import candidate_spans
from spanver.evaluate import iou
from spanver.module import lexical_session
from spanver import v7_inputs as v7
import scipy,sklearn,joblib,threadpoolctl
from common62 import data_keys
PLAN='c5de8a9344d9947e61e04020a0df02d15d30a8e354cfbdc34aacb9a233421d14'
PINS=['1.26.4','1.14.1','1.5.2','1.4.2','3.5.0']
MODERN=['2.5.5','1.18.1','1.10.0','1.6.0','3.8.0']
def functions():
    src=ROOT/'tools/train_detector_ranker.py'
    assert sha(src)=='e6dcf9f0f0d874773f0c63457b7cd6c9e140a1ac3c828e75b8d8c751ca265967'
    t=ast.parse(src.read_bytes())
    wanted={'train_rows','params_of','fit_pair_matrix','fit_pair','fit','export','serialized'}
    part=[f for f in t.body if isinstance(f,ast.FunctionDef) and f.name in wanted]
    assert {f.name for f in part}==wanted
    env=dict(Counter=Counter,fresh_ranker=fresh_ranker,candidate_spans=candidate_spans,
             SEED=0,math=math,json=json,iou=iou)
    exec(compile(ast.Module(body=part,type_ignores=[]),str(src),'exec'),env)
    p=ROOT/'tools/detector_augmentation.py'
    if not p.is_file():p=Path(os.environ['OLD_DEV'])/'tools/detector_augmentation.py'
    raw=p.read_bytes().replace(b'\r\n',b'\n')
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='786d83543a61232e2ff5490991543d7b72087206'
    spec=importlib.util.spec_from_file_location('aug_parity',p)
    aug=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(aug)
    return SimpleNamespace(**{name:env[name] for name in wanted},generate=aug.generate)
def train_matrix(fn,pairs,cache):
    arrays=[];labels=[];weights=[];groups=[]
    total=0
    for i,p in enumerate(pairs):
        key=(p['document_text'],p['model_output'])
        val=cache.get(key)
        if val is None:
            with lexical_session():
                x,y,w,c,g=fn.train_rows([p])
            val=(np.asarray(x,float).reshape(-1,len(fresh_ranker.FEATURE_NAMES)),g[0][2])
            cache[key]=val
        x,loc=val
        assert len(loc)==len(x)
        # Independent of any label in the cache. Recompute y and w using
        # exactly the original formula. Cross-check the original code on
        # generated rows and regular training examples below.
        wt=(.35 if p.get('source_dataset')=='approved-train-derived-microclaims' else 1.)/math.sqrt(max(1,len(loc)))
        ys=[int(any(iou(l,r,s['start'],s['end'])>=.5 for s in p['spans'])) for l,r in loc]
        ws=[wt*(4. if y else 1.) for y in ys]
        if i%179==0:
            with lexical_session():a,b,c,d,e=fn.train_rows([p])
            assert np.array_equal(np.asarray(a).reshape(x.shape),x) and ys==b and ws==c and loc==e[0][2]
        arrays.append(x);labels.extend(ys);weights.extend(ws)
        groups.append((p,total,loc))
        total+=len(loc)
        if (i+1)%1200==0:print('matrix',i+1,total,len(cache),now(),flush=True)
    a=np.vstack(arrays)
    target=np.asarray(labels,dtype=int)
    wt=np.asarray(weights,float)
    assert np.all(np.isfinite(a)) and len(target)==len(wt)==len(a)
    return a,target,wt,groups
def compare(a,b):
    ta=a['candidate']['trees'];tb=b['candidate']['trees']
    def values(t):return [z.get('v',z.get('t')) for r in t for z in r]
    def structure(t):return [[(r['leaf'],r.get('l'),r.get('r'),r.get('f')) for r in tree] for tree in t]
    va,vb=values(ta),values(tb)
    same=structure(ta)==structure(tb)
    return dict(identical=a==b,base_equal=a['candidate']['baseline']==b['candidate']['baseline'],
            exact_trees=sum(r==s for r,s in zip(ta,tb,strict=True)),structure=same,
            split_leaf_max=max(abs(x-y) for x,y in zip(va,vb)) if same else None,
            gate_max={k:max(abs(x-y) for x,y in zip(a['pair'][k],b['pair'][k],strict=True)) for k in ('w','mu','sd')},
            intercept=abs(a['pair']['b']-b['pair']['b']),exact_gate=a['pair']==b['pair'])
def main():
    fn=functions()
    assert plan('parity')==PLAN
    modules=[np,scipy,sklearn,joblib,threadpoolctl]
    pins=[m.__version__ for m in modules]
    mode='current' if '--current' in sys.argv else 'pinned'
    assert pins==(MODERN if mode=='current' else PINS)
    assert all(os.environ[k]=='1' for k in ('MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS'))
    assert os.environ['PYTHONHASHSEED']=='0' and os.environ['OPENBLAS_CORETYPE']=='Haswell'
    root=RUN/'parity'
    wheels={x.name:sha(x) for x in (RUN/'pins/wheels').glob('*.whl')}
    stamp=lock(root/(mode+'_start.json'),dict(utc=now(),plan=PLAN,source=sha(Path(__file__)),
                         wheels=wheels,versions=pins,python=sys.version.split()[0],mode=mode))
    g,v,t,data=registry()
    archive=read(ROOT/'spanver/ranker_weights.json')
    assert data['training_data_sha256']==archive['training']['training_data_sha256']
    ids=set().union(*(data_keys(r) for r in v))
    assert not set().union(*(data_keys(r) for r in t))&ids
    opaque=v7.opaque_isolation(t,read(ROOT/'data/protected_fingerprints.json'))
    keep=[p for p in t if p['source_dataset']!='ru_clause_gen_v19' or
           (not p.get('donor_corpora') and not p['spans'] and p['clean'])]
    ref=read(RUN/'audit/comparison.json')['differences']
    previous=unpack(Path(os.environ['W61_CODE'])/'model.json.z')
    cache={}
    for population,source in [('archive',t),('control',keep)]:
        if mode=='current' and population=='control':continue
        augmented,desc=fn.generate(source)
        block=ref['available']['old' if population=='archive' else 'new']
        assert desc==block
        assert not set().union(*(data_keys(r) for r in augmented))&ids
        print('generated',population,len(source),len(augmented),now(),flush=True)
        x,y,w,groups=train_matrix(fn,source+augmented,cache)
        xinfo=hashlib.sha256(x.tobytes()+y.tobytes()+w.tobytes()).hexdigest()
        truth=ref['old_mass' if population=='archive' else 'new_mass']
        assert int(y.sum())==truth['positive'] and len(y)-int(y.sum())==truth['negative']
        print('training',population,x.shape,xinfo,now(),flush=True)
        settings=archive['training']['parameters']
        receipts=[]
        for rep in range(2):
            clf=fn.fit(x,y,w,settings)
            forest=fn.export(clf)
            pair,pairmat=fn.fit_pair(clf,x,groups)
            payload={'schema':fresh_ranker.SCHEMA,'features':list(fresh_ranker.FEATURE_NAMES),'candidate':forest,
                'pair':pair,'pair_features':list(fresh_ranker.PAIR_FEATURE_NAMES),'config':archive['config'],
                'training':dict(archive['training'],augmentation_sha256=desc['sha256'])}
            raw=fn.serialized(payload)
            receipts.append(dict(forest=digest(forest),gate=digest(pair),assembled=hashlib.sha256(raw).hexdigest(),
                pair_design=hashlib.sha256(b''.join(m.tobytes() for m in pairmat)).hexdigest()))
            if rep==0:
                proba=clf.predict_proba(x)[:,1]
                control=np.array([fresh_ranker.predict_candidate(forest,row) for row in x])
                export_error=float(np.max(abs(proba-control)))
                assert export_error<=1.e-10
                old_pred=np.array([fresh_ranker.predict_candidate(archive['candidate'],row) for row in x])
                gap=float(np.max(abs(control-old_pred)))
                reference_gap=float(np.mean(abs(control-old_pred)))
            print(mode,population,rep,receipts[-1],now(),flush=True)
            del clf
        assert receipts[0]==receipts[1]
        comparison=compare(archive,payload)
        info=dict(utc=now(),registration=stamp,receipt=data,opaque=opaque,validation_crossings=0,
                  n_train=len(source),augmented=desc,matrix=x.shape,matrix_sha=xinfo,counts=truth,
                  repeat=receipts,export_error=export_error,historical_max_gap=gap,historical_mean_gap=reference_gap,
                  comparison=comparison,config_fixed=True,exact_bytes=raw==(ROOT/'spanver/ranker_weights.json').read_bytes(),
                  control61=compare(dict(candidate=previous['D1'],pair=previous['gate']),
                                    dict(candidate=forest,pair=pair)),
                  threads=[{k:p.get(k) for k in ('internal_api','num_threads','version','architecture')}
                              for p in threadpoolctl.threadpool_info()])
        lock(root/(mode+'_'+population+'.json'),info)
        print('comparison',mode,population,comparison,now(),flush=True)
        del x,y,w,groups,pairmat
        gc.collect()
if __name__=='__main__':main()

