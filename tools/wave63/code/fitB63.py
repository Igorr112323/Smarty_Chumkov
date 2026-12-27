"""Stage B. Predict extent and local agreement of claims from A-only fits."""
from common63 import *
import ground63 as base,witness63 as model_b,fitA63 as earlier
from sklearn.ensemble import ExtraTreesRegressor,HistGradientBoostingRegressor
from fitA63 import GATES,CUTS

PLAN='5b310f26cd176b3c2a0331667cedfdede2a0ea8aa8a04999d4894e1cd6375e2e'
MENU=list(itertools.product('FHMJ',range(2),range(5),GATES,CUTS,range(4)))
DIAG=[MENU.index((x,0,2,.35,.30,0)) for x in 'FHMJ']
assert len(MENU)==16640

def export_h(model):
    trees=[]
    for stage in model._predictors:
        tree=stage[0]
        nodes=[]
        for j,row in enumerate(tree.nodes):
            if row['is_leaf']:nodes.append((-1,float(row['value']),0))
            else:
                assert row['left']==j+1
                nodes.append((int(row['feature_idx']),math.floor(float(row['num_threshold'])),int(row['right'])))
        trees.append(nodes)
    return float(model._baseline_prediction.item()),trees
def export_f(model):
    trees=[]
    for m in model.estimators_:
        t=m.tree_
        nodes=[]
        for i,key in enumerate(t.feature):
            if key==-2:
                y=list(t.value[i].ravel())+[0.]
                nodes.append((-1,*(round(float(a)*1.e6) for a in y[:3])))
            else:
                assert t.children_left[i]==i+1
                nodes.append((int(key),math.floor(float(t.threshold[i])),int(t.children_right[i]),0))
        trees.append(nodes)
    return trees
def fit_part(data,local):
    x=np.array(data[0],dtype=float)
    y=np.array(data[1],dtype=float)
    wt=np.array(data[2],dtype=float)
    wt/=wt.mean()
    assert np.isfinite(x).all() and np.max(np.abs(x))<2**24
    f=ExtraTreesRegressor(n_estimators=96,max_depth=7,min_samples_leaf=4,max_features=.28,
                          random_state=6312 if local else 6311,n_jobs=1).fit(x,y,sample_weight=wt)
    fp=export_f(f)
    err=np.max(np.abs(np.array([model_b.predict_f(fp,vec) for vec in data[0]])[:,:y.shape[1]]-f.predict(x)))
    assert err<=5.0001e-7,err
    hm=[]
    ref=[]
    for col in y.T:
        h=HistGradientBoostingRegressor(max_iter=50,learning_rate=.06,max_leaf_nodes=6,
               min_samples_leaf=28 if local else 16,l2_regularization=8,early_stopping=False,random_state=6313)
        h.fit(x,col,sample_weight=wt)
        hm.append(export_h(h))
        ref.append(h.predict(x))
    err2=np.max(np.abs(np.array([model_b.predict_h(hm,vec) for vec in data[0]])-np.clip(np.array(ref).T,0.,1.)))
    assert err2<1e-12,err2
    return fp,hm,dict(matrix=hashlib.sha256(x.tobytes()+y.tobytes()+wt.tobytes()).hexdigest(),
                shape=x.shape,errors=[float(err),float(err2)])
def fit(g,order,blocks,aux,theta):
    x=[];y=[];local=[];truth=[];weights=[]
    for i in order:
        spans=[(s['start'],s['end']) for s in g[i]['spans']]
        for b,extra in zip(blocks[i],aux[i],strict=True):
            q,units,tok=model_b.matrix(b,extra,theta)
            (p,d),s,w=earlier.labels(b,g[i])
            x.append(q)
            y.append((p,d,int(d>=.90)))
            local.extend(units)
            weights.extend(w)
            for (l,r,left,right,_),z in zip(b['bounds'],s,strict=True):
                h=int(any(2*(min(right,a1)-max(left,a0)+1)>=a1-a0+1 for a0,a1 in spans))
                truth.append((z[0],h))
    f,h,b=fit_part((x,y,[1]*len(x)),False)
    fu,hu,u=fit_part((local,truth,weights),True)
    model=dict(F=(f,fu),H=(h,hu),theta=theta)
    return model,dict(rows=digest(order),n_pairs=len(order),branchB=digest(model),block=b,unit=u)
def prepare_all(g):
    blocks=[]
    aux=[]
    for row in g:
        a,d=row['model_output'],row['document_text']
        data=list(base.prepare(a,d))
        blocks.append(data)
        aux.append(model_b.augment(a,d,data))
    return blocks,aux
def full(g,old):
    blocks,aux=prepare_all(g)
    model,rec=fit(g,list(range(len(g))),blocks,aux,old['theta'])
    model['E']=old['E']
    return model,rec

def infer(g,blocks,aux,splits):
    old=read(RUN/'A/training.json')
    src=unpack(RUN/'A/signals.z')
    assert digest(src)==old['signals']
    assert read(RUN/'A/start.json')['files']['ground63.py']==sha(CODE/'ground63.py')
    tables={s:{side:[None]*len(g) for side in ('C','T')} for s in splits}
    training={}
    for s,part in splits.items():
        for k in range(5):
            a,c,t=role(part,k)
            before=old['training'][s+str(k)]
            assert digest(a)==before['fit_rows']
            model,rec=fit(g,a,blocks,aux,before['theta'])
            rec['stage_a']=before['sha']
            for side,rows in [('C',c),('T',t)]:
                assert before[side]==digest([src[s][side][i] for i in rows])
                for i in rows:
                    tables[s][side][i]=[model_b.prediction(b,e,model,v['E'])[0] for b,e,v in
                                            zip(blocks[i],aux[i],src[s][side][i],strict=True)]
                rec[side]=digest([tables[s][side][i] for i in rows])
            print('B fit',s,k,rec['branchB'][:16],now(),flush=True)
            training[s+str(k)]=rec
    return training,tables

def coords(blocks,pred,x):
    return sum((model_b.decide(b['bounds'],p,x) for b,p in zip(blocks,pred,strict=True)),())
def row_grid(memo,blocks,pred):
    encode,materialize=memo
    empty=encode(())
    shape=(4,2,5,len(GATES),len(CUTS),4)
    indices=np.full(shape,empty,dtype=np.int32)
    if len(blocks)==1:
        b=blocks[0]
        for j,key in enumerate('FHMJ'):
            gates,local=model_b.risks(pred[0][key])
            matrix=np.asarray([[[encode(base.offsets(b['bounds'],proposal))
                    for proposal in base.regions(b['bounds'],p,cut)] for cut in CUTS] for p in local])
            valid=np.asarray(gates)[:,None]>=np.asarray(GATES)
            indices[j]=np.where(valid[:,None,:,None,None],matrix[None,:,None,:,:],empty)
    else:
        indices=np.array([encode(coords(blocks,pred,x)) for x in MENU],dtype=np.int32)
    contributions=materialize()
    return contributions[indices.reshape(-1)]
def run(keep=False):
    assert PLAN==plan('B')
    stage_start('B',['fitB63.py','fitA63.py','ground63.py','witness63.py'],MENU,DIAG)
    g,v,t,splits,groups,receipt=source()
    blocks,aux=prepare_all(g)
    assert read(RUN/'A/training.json')['schemes']==receipt['schemes']
    print('B features',len(blocks),now(),flush=True)
    training,tables=infer(g,blocks,aux,splits)
    lock(RUN/'B/training.json',dict(utc=now(),schemes=receipt['schemes'],training=training,
                                   predecessor=sha(RUN/'A/training.json'),signals=digest(tables)))
    # Scores are optional for future analysis and are not part of the package.
    if '--signals' in sys.argv:pack(RUN/'B/signals.z',tables)
    arrays={}
    for s,f in splits.items():
        matrix=np.zeros((5,len(MENU),25),np.int32)
        for i,r in enumerate(g):
            matrix[(f[i]-1)%5]+=row_grid(table(r),blocks[i],tables[s]['C'][i])
        arrays[s]=matrix
    chosen=freeze_grid('B',arrays,MENU,DIAG,keep)
    def predict(s,side,n,x):
        return coords(blocks[n],tables[s][side][n],x)
    evaluate_fold('B',g,splits,MENU,arrays,predict,chosen)
    print('B complete',now(),flush=True)
if __name__=='__main__':run('--store' in sys.argv)

