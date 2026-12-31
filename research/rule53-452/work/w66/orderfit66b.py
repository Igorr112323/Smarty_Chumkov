"""Fit answer heads and centered within-answer rankers. No learned input from the outside folds."""
from control66 import *
import itertools
D=R/'ordered'
PLAN='9d658df9e83ce6a48c71fb2e0850cfb8468b5155ab777743052e365a9f9ef5b1'
RUNTIME='9aaf0dc3f66ddf919e9970cfa8e8dec5dd0a3606a019ad043be18659739c6045'
UP='7d5d60c40c37591d2622bb38a52e18f07cb2114899e2dff277a2bf03aceed2dc'
REL='8b4727f1a46f564051452d3cb86dc49bac6a27a479cd65fb9a3c0109c2daf116'
pin(D/'plan.md',PLAN);pin(D/'segments66.py',RUNTIME);pin(R/'search66.py',UP);pin(R/'relation/relation66b.py',REL)
import search66 as st
from ordered import segments66 as seg
from relation import relation66b as relation
from sklearn.ensemble import ExtraTreesRegressor
import sklearn,sklearn.tree._tree as tt,numpy as np,scipy
assert Path(seg.__file__)==D/'segments66.py'and Path(st.__file__)==R/'search66.py'
assert Path(relation.__file__)==R/'relation/relation66b.py'
assert sklearn.__version__=='1.10.0'and np.__version__=='2.5.5' and scipy.__version__=='1.18.1'
assert all(os.environ[k]=='1'for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'))
for module,sig in [(np,'a6958cb364663b7acce81ccfd58eeb65a2b34d5376157f924777b97211a73be4'),
    (scipy,'a11ad8a1eaf423d32a0d3dd6c9be6c7be86068321f043dacd2d555a49418b92f'),
    (sklearn,'8b9f214f4a9176d8d627b20c18c2509af711c266f9548b00ea5eb9a2babd1b6b'),
    (tt,'045d77285ba590d4e264145971e8160b05d629149a1902d93b1da0e2421895f7')]:
    pin(Path(module.__file__),sig)
m=st.m
SEL=[('N',0.,0)]+list(itertools.product('OV',(.12,.24,.36),range(3)))
MENU=[(-1,'O',0.,0,0.,0),(-1,'V',0.,0,0.,0)]+[(j,*anchor,t,h)for j,anchor,t,h in itertools.product(
            range(4),SEL,(.26,.32,.38,.44,.50,.56),range(2))]
POOLS={'all':list(range(len(MENU))),'direct':[],'anchored':[],'R':[],'E':[],'P':[],'mix':[]}
for i,point in enumerate(MENU[2:],2):
    POOLS['direct'if point[1]=='N'else'anchored'].append(i)
    POOLS[('R','E','P','mix')[point[0]]].append(i)
assert len(MENU)==len(set(MENU))==914
def geometry(obj,features):
    measured=m.independent.evidence(obj)
    y=bool(obj['spans'])
    intervals=features[1]
    allrow=measured([(intervals[0][0],intervals[-1][1])])
    labels=[float(y),(allrow[12]+allrow[14])/max(1,sum(allrow[12:16])),float(allrow[8]>0)]
    assert y==bool(labels[0])
    xs=[];ys=[]
    if y and len(intervals)>1:
        for (a,b),x,i,j in seg.regions(features):
            v=measured([(a,b)])
            assert v[8]in (0,1)and v[0]+v[2]==len(obj['spans'])
            bit=max(seg.iou(a,b,h)for h in obj['spans'])
            assert int(bit>=.5)==v[8]
            token=2*v[12]/max(1,2*v[12]+v[13]+v[14])
            shared=.25*token+.15*v[0]/len(obj['spans'])
            targets=[shared+.60*v[8],shared+.60*bit]
            xs.append(x);ys.append(targets)
    return labels,xs,ys
def within(terms):
    x=[];y=[];w=[]
    for rows,marks in terms:
        d=np.asarray(rows,np.float64);o=np.asarray(marks,np.float64)
        assert len(d)==len(o)>1 and d.shape[1]==102 and o.shape[1]==2
        x.append(d-d.mean(0));y.append(o-o.mean(0))
        w.extend([1./len(rows)]*len(rows))
    x=np.vstack(x);y=np.vstack(y);w=np.asarray(w,np.float64)
    assert abs(float(w.sum())-len(terms))<1e-8
    scale=np.maximum(.1,np.sqrt((x*x).T@w/w.sum()))
    z=x/scale;zt=z.T*w
    solution=np.linalg.solve(zt@z+18*np.eye(x.shape[1]),zt@y)
    pred=solution.T/scale
    assert pred.shape==(2,102)and np.isfinite(pred).all()
    return [list(map(st.sig,q))for q in pred],dict(documents=len(terms),candidates=len(z),features=len(scale))
def forest(xs,ys):
    base=ExtraTreesRegressor(n_estimators=96,n_jobs=1,random_state=117812,max_depth=5,max_leaf_nodes=12,
           max_features=.35,min_samples_leaf=5,bootstrap=False)
    base.fit(np.asarray(xs,np.float64),np.asarray(ys,np.float64))
    rows=[]
    for tree in base.estimators_:
        src=tree.tree_;info=[]
        for j in range(src.node_count):
            l,r=int(src.children_left[j]),int(src.children_right[j])
            val=[st.sig(float(src.value[j,0,0]))]if l<0 else [int(src.feature[j]),st.sig(float(src.threshold[j])),l,r]
            info.append(val)
            assert (l==r==-1)or (j<l and j<r)
        assert len(info)<=23
        rows.append(info)
    assert len(rows)==96
    return rows,dict(samples=len(xs),outputs=len(ys[0]),trees=len(rows),nodes=sum(map(len,rows)))
def learn(g,zones,pairs,ids):
    x=[];y=[];priv=[];terms=[]
    ids0=set(ids);used=[]
    assert len(ids0)==len(ids)
    for i in ids:
        feat=zones[i]
        if feat is None:continue
        records=pairs[i]
        assert list(feat[1])==[(l,r)for l,r,_,_ in records[0][1:]]==[(l,r)for l,r,_,_ in records[1][1:]]
        nli=[st.soft(v)for v in zip(*records,strict=True)]
        assert len(nli)==len(feat[1])+1 and min(nli)>=0 and max(nli)<=1
        labels,rows,targets=geometry(g[i],feat)
        if rows:terms.append((rows,targets))
        x.append(feat[0]);y.append(labels);priv.append(labels+[nli[0],max(nli[1:])])
        used.append(i)
    assert set(used)<=ids0 and len(set(used))==len(used)
    param={};description={}
    assert all(len(z)==181 and all(math.isfinite(t)for t in z)for z in x)
    param['R'],description['R']=st.estimate([(u,a[0],1.)for u,a in zip(x,y)],72)
    param['E'],description['E']=forest(x,y)
    param['P'],description['P']=forest(x,priv)
    param['rank'],description['rank']=within(terms)
    description.update(selection=H(encode(list(ids))),used=H(encode(used)),excluded=len(ids)-len(used),fitted=len(used))
    assert encode(json.loads(encode(param)))==encode(param)
    return param,description
def fallback(obj,feat,anchors):
    if feat is None:return anchors['V']
    z=relation.resolve(obj['model_output'],obj['document_text'])
    if z is not None:return z
    if st.is_literal(obj):return []
def records(obj,feat,anchors,w,requested):
    reference=fallback(obj,feat,anchors)
    pred={0:anchors['O'],1:anchors['V']}
    if reference is not None:
        return {n:pred[n]if n in pred else reference for n in requested}
    probs,rank=seg.scores(feat,w)
    shape={}
    assert len(probs)==4 and all(0<=x<=1 for x in probs)
    out={}
    for n in requested:
        if n in pred:out[n]=pred[n];continue
        point=MENU[n]
        j,base,b,mode,t,h=point
        v=anchors[base]if base!='N'else []
        key=(base,b,mode,h)
        if key not in shape:shape[key]=seg.locate(feat,rank,v,b,mode,h)
        out[n]=seg.predict(probs,point,v,shape[key])
    return out
def standalone(obj,anchors,w,point):
    a,d=obj['model_output'],obj['document_text']
    feat=seg.encode(a,d)
    ref=fallback(obj,feat,anchors)
    return ref if ref is not None else seg.decode(feat,w,point,anchors)
def anchors(known,i):
    return {name:known[key][i]for name,key in st.SOURCES.items()}
def count_grid(s,g,features,weights,folds,known):
    matrix=np.zeros((5,len(MENU),25),np.int64);observations=0
    for i,row in enumerate(g):
        k=st.idx(folds[s][i],'C');w=weights[st.safe_idx(s,k)]
        refs=anchors(known,i)
        values=records(row,features[i],refs,w,range(len(MENU)))
        seen={};oracle=m.independent.evidence(row);out=[]
        for j in range(len(MENU)):
            intervals=m.independent.tos(values[j])
            if intervals not in seen:
                actual=tuple(m.contribution(row,intervals))
                assert actual==tuple(oracle(intervals))and len(actual)==25
                seen[intervals]=actual
            out.append(seen[intervals])
        observations+=len(seen)
        matrix[k]+=np.asarray(out,np.int32)
    ref=st.rb.check()
    for j in [0,1]:assert matrix[:,j,:].tolist()==ref[st.CODE[1+j]][s+'.C']['folds']
    return matrix,dict(logical=len(g)*len(MENU),unique=observations)
def ranks(grid):
    summed=[grid[s].sum(0,dtype=np.int64)for s in st.SC]
    rank=[m.priority([arr[j]for arr in summed],j)for j in range(len(MENU))]
    fixed={p:max(xs,key=rank.__getitem__)for p,xs in POOLS.items()}
    nested={}
    for s in st.SC:
        nested[s]={q:[]for q in (*POOLS,'token11')}
        for k in range(5):
            local=[m.priority([row],j)for j,row in enumerate(grid[s][k])]
            for name,numbers in POOLS.items():nested[s][name].append(max(numbers,key=local.__getitem__))
            nested[s]['token11'].append(max(range(len(MENU)),key=lambda i:st.token_order(grid[s][k,i],i)))
    return fixed,nested,[dict(position=j,rank=m.serialrank(rank[j]))for j in sorted(range(len(MENU)),key=rank.__getitem__,reverse=True)]
