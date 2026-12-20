"""Independent document-held fits and two source-transfer fits. No record keys as features."""
import argparse,json,time,os
from pathlib import Path
import numpy as np
from tools.scoreboard38 import data,ev,ROOT,REPORT,sha,export
from tools.encode38 import load
from tools.corpus38 import get
from spanver.fact38 import checksum


def targets(rows,m):
    ys=[];zs=[]
    def overlaps(i,l,r):
        g=rows[i]['spans']
        is_hit=any(ev.iou(int(l),int(r),s['start'],s['end'])>=.5 for s in g)
        cover=sum(max(0,min(int(r),s["end"])-max(int(l),s["start"])+1) for s in g)/(r-l+1)
        return int(is_hit),float(cover)
    for i,(l,r) in enumerate(m['F']):
        g=rows[i]['spans']
        whole,coverage=overlaps(i,l,r)
        ys.append([int(bool(g)),whole,coverage,int(len(g)>=2),int(bool(g) and not whole)])
    for i,(l,r) in zip(m['I'],m['B']):
        hit,covered=overlaps(int(i),l,r)
        zs.append([hit,covered,int(hit and not ys[i][1]),int(covered>=.6),int(covered>0)])
    return np.array(ys),np.array(zs)


def choice(names,style):
    def use(s):
        neural=any(k in s for k in ['top_','context_','second_'])
        # top_count is lexical coverage.
        neural=neural and not s.endswith('top_count')
        if style=='full':return True
        if style=='lex':return not neural
        if style=='minimal':
            return not s.startswith(('first_','last_','dev_','gap_','near_','global_')) and not any(k in s for k in [
                'doc_char','ratio','units','position','density','length','index','r_','char','words','terms','proper','digit',
                'content_share','year','question','latin','commas','ends','breaks','quote','caps','punct','peak_gap','max_char'])
        if style=='nli':return neural or s in ('fraction','units')
        if style=='transfer':
            return not any(k in s for k in ('doc_chars','doc_units','paragraph_position','ratio','position',
                   'first_','last_','index','r_list','r_attribution','quote','breaks','text_in_doc','latin','length','qmark'))
        raise ValueError(style)
    return np.array([j for j,key in enumerate(names) if use(key)],dtype=int)


def build(family,X,Y,sample,seed):
    from sklearn.ensemble import ExtraTreesRegressor,RandomForestRegressor
    if family in ('extra','rf','deep'):
        ctor=RandomForestRegressor if family=='rf'else ExtraTreesRegressor
        trees=96 if family=='rf' else 168
        model=ctor(n_estimators=trees,random_state=seed,n_jobs=1,criterion='squared_error',
            max_features=.19 if family=='deep'else .24, min_samples_leaf=3 if family=='deep'else 8,
            max_depth=11 if family=='deep'else 7)
        model.fit(X,Y,sample_weight=sample)
        return model.predict,model
    if family in ('ridge','linear'):
        from sklearn.linear_model import Ridge,LogisticRegression
        mu=X.mean(axis=0,dtype='f8')
        sd=X.std(axis=0,dtype='f8')
        sd[sd<1.e-6]=1.
        def scale(A):return np.clip((A-mu)/sd,-4.,4.)
        train=scale(X)
        if family=='ridge':
            model=Ridge(alpha=len(X)*1.9,solver='cholesky')
            model.fit(train,Y,sample_weight=sample)
            return lambda A:np.clip(model.predict(scale(A)),0,1),(mu,sd,model)
        mods=[]
        for j,v in enumerate(Y.T):
            if j==1 or j==2:
                # Smooth targets such as geometric coverage.
                y=np.r_[np.ones(len(v)),np.zeros(len(v))]
                w=np.r_[v*sample,(1-v)*sample]
                train2=np.concatenate([train,train])
            else:
                y=(v>.5).astype('int')
                w=sample
                train2=train
            if len(np.unique(y))==1:
                mods.append(float(y[0]))
            else:
                model=LogisticRegression(C=6./len(X),solver='lbfgs',max_iter=200,random_state=seed)
                mods.append(model.fit(train2,y,sample_weight=w))
        def run(A):
            V=scale(A)
            return np.stack([z.predict_proba(V)[:,1] if not isinstance(z,float)else np.full(len(V),z)for z in mods],axis=1)
        return run,(mu,sd,mods)
    if family=='boost':
        from sklearn.ensemble import HistGradientBoostingRegressor
        mods=[]
        for j,v in enumerate(Y.T):
            model=HistGradientBoostingRegressor(random_state=seed+j,max_iter=55,max_leaf_nodes=7,
                min_samples_leaf=18,max_bins=32,max_depth=4,learning_rate=.068,l2_regularization=4.,early_stopping=False)
            mods.append(model.fit(X,v,sample_weight=sample))
        return lambda A:np.clip(np.stack([z.predict(A)for z in mods],axis=1),0,1),mods
    raise ValueError(family)


def indices(r,v,f):
    n=len(r)
    all_ids=np.arange(n+len(v))
    cases=[('f'+str(k),np.where(f!=k)[0],np.where(f==k)[0]) for k in range(5)]
    groups=np.array([s['domain'] for s in r])
    for domain in ('sberquad','ruscibench','mfava'):
        if domain=='mfava':
            keep=groups!='mfava'
        else:
            keep=np.isin(groups,['ruscibench','sberquad']) & (groups!=domain)
        cases.append((domain,np.where(keep)[0],np.where(groups==domain)[0]))
    cases.append(('final',all_ids[:n],all_ids[n:]))
    return cases


def select(mat,style):
    cols=choice(mat['names'],style)
    units=choice(mat['unit_names'],style)
    return mat['X'][:,cols],mat['U'][:,units],mat['I'],mat['names'][cols],mat['unit_names'][units]


def take(m,N,M):
    fid=list(m['names']);uid=list(m['unit_names'])
    return m['X'][:,[fid.index(k)for k in N]],m['U'][:,[uid.index(k)for k in M]],m['I']


def combine(a,b):
    return np.concatenate([a,b],axis=0)


def run(group='gold',views=['top-224'],style='full',families=('extra','linear','rf'),test=None,seed=3800):
    start=time.time()
    if group=='gold':
        r,v,f,_=data()
        rows=r+v
        cases=indices(r,v,f)
    else:
        rows=get(group)
        cases=[('final',np.arange(len(rows)),np.array([],dtype=int))]
    m=load(group,views,rows)
    X,U,I,N,M=select(m,style)
    Y,Z=targets(rows,m)
    valM={}
    for g in test or []:
        dest=data()[0]+data()[1] if g=='gold' else get(g)
        other=load(g,views,dest) if style!='lex' else load(g,['top-224']if g=='gold' else [],dest)
        valM[g]=take(other,N,M)
    print('fit',group,style,X.shape,U.shape,flush=True)
    results={}
    specs=[]
    for s,(name,tr,te) in enumerate(cases):
        if set(tr)&set(te):raise ValueError('overlap')
        is_train=np.isin(I,tr)
        test_claims=np.where(np.isin(I,te))[0]
        w=np.ones(len(tr))
        t=I[is_train]
        weights=1./(np.maximum(1,np.bincount(I)[t])**.45)
        weights/=np.mean(weights)
        fold_seed=seed+s*19
        for model in families:
            ph,head=build(model,X[tr],Y[tr],w,fold_seed)
            pu,unit=build(model,U[is_train],Z[is_train],weights,fold_seed+1)
            if len(te):
                arm='domain'if name in ('ruscibench','sberquad','mfava') else 'standard'
                for k,target,scorer,source,where in [('x',Y,ph,X,te),('u',Z,pu,U,test_claims)]:
                    key=model+'_'+arm+'_'+k
                    if key not in results:
                        results[key]=np.full_like(target,np.nan)
                    if not np.isnan(results[key][where]).all():raise ValueError('double assignment')
                    results[key][where]=scorer(source[where])
            if name=='final':
                for key,(xx,uu,ii) in valM.items():
                    results[model+'_'+key+'_x']=ph(xx)
                    results[model+'_'+key+'_u']=pu(uu)
        print(name,len(tr),len(te),round(time.time()-start,2),flush=True)
        specs.append(dict(tag=name,seed=fold_seed,train=tr.tolist(),test=te.tolist()))
    for k,a in results.items():
        z=(a[:(len(r) if k.endswith('_x') else sum(I<len(r)))] if '_domain_' in k else a)
        assert np.isfinite(z).all()
    tag='-'.join([group,style]+views+[str(seed)])
    path=ROOT/('scores-'+tag+'.npz')
    np.savez_compressed(path,**results)
    info=dict(group=group,views=views,columns=N.tolist(),unit_columns=M.tolist(),families=families,
        folds=specs,seed=seed,test=test,script=checksum(__file__),sha=checksum(path))
    export(ROOT/('fit-'+tag+'.json'),info)
    print(path,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('group')
    p.add_argument('--views',nargs='*',default=['top-224'])
    p.add_argument('--style',default='full')
    p.add_argument('--families',nargs='+',default=['extra','linear','rf'])
    p.add_argument('--test',nargs='*',default=[])
    p.add_argument('--seed',type=int,default=3800)
    options=p.parse_args()
    run(**vars(options))
