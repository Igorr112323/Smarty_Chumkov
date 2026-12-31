"""Fold-only calibration of rule53 decisions. Numeric CPU training without embedded corpus references."""
from assess65 import *
from cuefit import cues65 as feat
from replay65 import fitting,verify_start,LANE
import train65
from sklearn.ensemble import ExtraTreesRegressor
import sklearn,scipy
THIS=Path(__file__).resolve()
DIR=U/'cuefit'
REGC='2524d8668bfb831a2642f49d5abdfb52ab21c658da655bd7988f5109961ca65f'
REPLAY='e485732bd1be8190361c183917e3cfd73ede43442b75647338633f86d2569dfe'
ORIGIN='d3474aef8d435c93a0b0e723c27b2a38b0c5073808bbe970d478ddd9fd892ad7'
def source():
    a=train65.current()
    assert sha(DIR/'registration.json')==REGC and sha(DIR/'plan.md')==read(DIR/'registration.json')['plan']
    assert sha(DIR/'cues65.py')=='8ca7a78b2362ac6f69f258e009857b7dd685a7d7ad8f358b438e5c1c36a97793'
    assert sha(LANE/'complete.json')==ORIGIN
    verify_start(REPLAY)
    for mod in ('fix/logic65.py','support/tight65.py','bridge/frame65.py','bridge/gate65b.py'):
        if mod.startswith('fix'):h='a68ecbebabe5825bad9742416d43d7d019589dc2a62221350cfbd33a1e079d49'
        elif mod.startswith('support'):h='07d73acbef20f4810460bce74399cbab757a75228853dedd3afde0061584f543'
        else:h=read(U/'duo/entry.json')['signed'][mod]
        assert sha(U/mod)==h
    return dict(reg=REGC,program=sha(THIS),feature=sha(DIR/'cues65.py'),versions=a['versions'],entry=sha(U/'duo/entry.json'),
                numpy=np.__version__,sklearn=sklearn.__version__,scipy=scipy.__version__,reference=ORIGIN)
def target(row):
    a=row['model_output'];n=len(a);gs=row['spans']
    g=[(s['start'],s['end']) for s in gs]
    active=sum(any(l<=t.start()<=r or l<=t.end()-1<=r for l,r in g) for t in re.finditer(r'\S+',a))
    counts=independent.evidence(row)(())
    tokens=len(a.split())
    assert counts[14]==active and counts[14]+counts[15]==tokens and tokens>0
    return [int(bool(g)),int(any(2*(r-l+1)>=n for l,r in g)),active/tokens,int(any(2*(r-l+1)<n for l,r in g))]
def fitted(x,y):
    assert x.dtype==np.float64 and y.dtype==np.float64 and x.shape[0]==y.shape[0]
    mu=x.mean(0)
    sd=np.where(x.std(0)>0,x.std(0),1.)
    z=((x-mu)/sd).clip(-3.,3.)
    xx=z-z.mean(0);yc=y.mean(0)
    coef=np.linalg.solve(xx.T@xx+150*np.eye(x.shape[1]),xx.T@(y-yc))
    b=yc-z.mean(0)@coef
    fitted_lr=(z@coef+b).clip(0,1)
    reg=(mu.tolist(),sd.tolist(),b.tolist(),coef.T.tolist())
    model=ExtraTreesRegressor(n_estimators=64,max_depth=6,min_samples_leaf=6,max_features=.5,
        bootstrap=False,criterion='squared_error',random_state=650053,n_jobs=1)
    model.fit(x,y)
    preds=model.predict(x)
    trees=[]
    for estimator in model.estimators_:
        tree=estimator.tree_
        out=[]
        for k in range(tree.node_count):
            if tree.children_left[k]<0:
                assert tree.children_right[k]<0
                out.append((-1,tree.value[k,:,0].tolist()))
            else:
                out.append((int(tree.feature[k]),float(tree.threshold[k]),int(tree.children_left[k]),int(tree.children_right[k])))
        trees.append(out)
    portable=dict(ridge=reg,forest=trees,columns=x.shape[1])
    cpu=np.array([feat.channels(v,portable) for v in x.tolist()])
    check=np.stack([fitted_lr,preds],axis=1)
    assert check.shape==cpu.shape==(len(y),2,4) and np.isfinite(check).all()
    deviation=float(np.abs(check-cpu).max())
    assert deviation<=1e-10,deviation
    return portable,dict(max_delta=deviation,scalars=cpu.size,nodes=sum(map(len,trees)),matrix=hashlib.sha256(check.tobytes()).hexdigest())
def test():
    paths=source()
    print('Resources',paths)
    x=np.array([[i/300,1.,(3*i+4)%7,j/3] for i,j in enumerate(range(130))],np.float64)
    y=np.array([[k%2,j%3==0,j/130.,k>=100] for k,j in enumerate(range(130))],np.float64)
    a=fitted(x,y)
    b=fitted(x,y)
    assert digest(a)==digest(b)
    print('Synthetic CPU match',a[1])
def sig(x,y):
    return hashlib.sha256(x.astype('<f8').tobytes()+y.astype('<f8').tobytes()).hexdigest()
def fit(tag):
    assert re.fullmatch('[a-z][a-z0-9]+',tag)
    d=DIR/tag;d.mkdir()
    begun=source()
    key=once(d/'start.json',dict(utc=now(),inputs=begun,training_only=True,full_separate=True))
    g,t,f,groups,meta=train_only()
    values=[];labels=[]
    for z in g:
        with lexical_session():
            v=feat.vector(z['model_output'],z['document_text'])
            assert len(v)==146
            values.append(v)
        labels.append(target(z))
    values=np.array(values,dtype='<f8');labels=np.array(labels,dtype='<f8')
    assert values.shape==(551,146) and labels.shape==(551,4) and int(labels[:,0].sum())==195
    assert np.isfinite(values).all() and np.isfinite(labels).all()
    xsha=save_bytes(d/'stateless.f8',values.tobytes())
    print('Design',key,xsha,now(),flush=True)
    fits={}
    for label in train65.ALL:
        s,k=train65.parts(label)
        a,c,ids,_,lineage=selection(s,k,f,g,t)
        assert set(a).isdisjoint(c+ids) and len(a+c+ids)==551 and not set(c)&set(ids)
        _,old,proof=fitting(label,[a,c,ids])
        assert proof==read(LANE/'complete.json')['fits'][label]
        assert lineage['crossings']==0 and lineage['rejected_v19']==1218
        x=values[a].copy();y=labels[a].copy()
        start=once(d/label/'start.json',dict(utc=now(),experiment=key,fold=label,reference=proof,rows=digest(a),n=len(a),
                                           design=sig(x,y),full=label=='full',zero_crossings=True))
        first,stats=fitted(x,y)
        second,other=fitted(x,y)
        assert stats==other and digest(first)==digest(second)
        data=zlib.compress(jbytes(first),9)
        h=save_bytes(d/label/'weights.z',data)
        assert digest(unpack(d/label/'weights.z'))==digest(first)
        fits[label]=once(d/label/'complete.json',dict(utc=now(),fit=start,fold=label,model=digest(first),second=digest(second),
                                                  checks=stats,archive=h,bytes=len(data),fit_rows=old['fit_rows']))
        print(label,len(a),len(data),stats['max_delta'],h[:16],flush=True)
    assert len(set(fits.values()))==11 and source()==begun
    print('Cues',once(d/'complete.json',dict(utc=now(),script=sha(THIS),input=key,features=xsha,folds=fits,
          selector_fitted=False,out_of_sample_metrics_computed=False)),now(),flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['test']:test()
    elif sys.argv[1]=='fit' and len(sys.argv)==3:fit(sys.argv[2])
    else:raise ValueError('fit label | test')
