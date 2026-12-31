"""XB train, select and verify on the approved 551 only."""
from pathlib import Path
import sys,os
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from flow64 import *
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.tree import DecisionTreeRegressor
import xb64 as rt
import fitA63 as att
import lean63,ground63
STAGES=('R','E','G','REG')
GATES=tuple(k/100 for k in range(20,61,2))
MENU=list(itertools.product(STAGES, range(4), (0.,.07),GATES,range(25)))
assert len(MENU)==16800
def targets(r,prep):
    def utility(lh):
        x=contribution(r,(lh,))
        return (int(x[8]>0),x[12]/max(1,x[12]+x[13]))
    wall,frac=utility(prep[1])
    glob=(float(bool(r['spans'])),frac,wall)
    loc=[]
    for b in prep[0]:
        y,v=utility(b);loc.append((y,v,y*(1-wall)))
    return glob,loc
def forest64(t):
    model=t.tree_;steps=[]
    for n,f in enumerate(model.feature):
        if f<0:steps.append([-1]+list(map(float,np.round(model.value[n].ravel(),8))))
        else:
            assert model.children_left[n]==n+1
            steps.append([int(f),int(np.floor(model.threshold[n])),int(model.children_right[n])])
    return steps
def fithead(x,y,wt,seed):
    x=np.asarray(x,float);y=np.asarray(y,float);wt=np.asarray(wt,float)
    mean=x.mean(0);sd=x.std(0)
    scale=np.where(sd>1e-7,1/np.maximum(sd,1e-7),0.)
    a=np.c_[np.clip((x-mean)*scale,-3.5,3.5),np.ones(len(x))]
    mat=a.T*wt
    beta=np.linalg.solve(mat@a+np.diag([180.]*(a.shape[1]-1)+[0.]),mat@y)
    ridge=[np.round(z,8).tolist() for z in [mean,scale,beta.T]]
    model=ExtraTreesRegressor(n_estimators=80,random_state=seed,max_depth=6,max_features=.28,min_samples_leaf=5,n_jobs=1)
    model.fit(x,y,sample_weight=wt)
    extra=[[0.,0.,0.],1./80,[forest64(t) for t in model.estimators_]]
    init=np.round(np.average(y,axis=0,weights=wt),8)
    trees=[];p=np.tile(init,(len(x),1))
    for j in range(64):
        m=DecisionTreeRegressor(random_state=seed+j,max_depth=3,min_samples_leaf=10,max_features=.4)
        m.fit(x,y-p,sample_weight=wt)
        p+=.075*m.predict(x)
        trees.append(forest64(m))
    return dict(E=extra,G=[init.tolist(),.075,trees],R=ridge)
def filtered(model,learner,recipe=None):
    rtmodel=dict(theta=model['theta'])
    for tag in ('g','l'):rtmodel[tag]={n:head for n,head in sorted(model[tag].items()) if n in learner}
    if recipe is not None:rtmodel['recipe']=recipe
    return rtmodel
def calc(g,prep,blocks,groups,targets,index,others,label):
    wgt={i:1/len(cluster) for cluster in groups for i in cluster}
    lm=[u for i in index for b in blocks[i] for u in b['lm']]
    theta,receipt=att.language(lm)
    if label!='full':
        base=read(Path(os.environ['WORK63'])/'A/training.json')['training'][label]
        assert base['fit_rows']==digest(index) and base['theta']==theta
    def build(i):
        out=[]
        for b in blocks[i]:
            out.extend((l,h,t) for (l,h),t in zip(b['coords'],ground63.channels(b['lm'],theta),strict=True))
        return out
    xg=[];xl=[];yg=[];yl=[];wg=[];wl=[]
    for i in index:
        gfeat,lfeat=rt.make64(prep[i],build(i))
        xg.append(gfeat);xl.extend(lfeat)
        yg.append(targets[i][0]);yl.extend(targets[i][1])
        wg.append(wgt[i]);wl.extend([wgt[i]/len(lfeat)**.5]*len(lfeat))
    def fit(theta):
        return dict(g=fithead(xg,yg,wg,6401),l=fithead(xl,yl,wl,6402),theta=theta)
    model=fit(theta)
    theta2,check=att.language(lm)
    assert check==receipt and theta2==theta
    assert jbytes(model)==jbytes(fit(theta2))
    sha_out=write_json(HERE/'models'/(label+'.json'),model)
    scores={}
    for i in others:
        t=build(i);pred=[]
        for algo in STAGES:
            selected=filtered(model,algo)
            pred.append(rt.evidence64(prep[i],t,selected))
        scores[i]=pred
    info=dict(sha256=sha_out,fit_rows=digest(index),theta=digest(theta),n=len(index),tokens=len(lm),refit=True,
              output=digest(scores),widths=[len(xg[0]),len(xl[0])])
    print(label,len(index),len(lm),info['widths'],sha_out[:16],now(),flush=True)
    return model,scores,info
def run():
    begin(HERE,MENU,[HERE/'fitxb.py',HERE/'xb64.py'],dict(evaluators=read(FOLDER/'registration.json')['evaluators'],heads=STAGES))
    g,_,_,splits,groups,receipt=source_train()
    assert not any(len(r['model_output'])>4096 or len(r['document_text'])>65536 for r in g)
    preps=[rt.prep64(r['document_text'],r['model_output']) for r in g]
    blocks=[[a for a,z in lean63.prepare(r['model_output'],r['document_text'])] for r in g]
    assert sum(len(b['lm']) for sub in blocks for b in sub)==20836
    truth=[targets(r,p) for r,p in zip(g,preps)]
    log={};signals={};arrays={}
    for scheme,fold in splits.items():
        a=np.zeros((5,len(MENU),25),dtype=np.int32)
        for k in range(5):
            tr,cal,test=role(fold,k)
            label=scheme+str(k)
            _,outputs,log[label]=calc(g,preps,blocks,groups,truth,tr,cal+test,label)
            signals[label]=outputs
            for i in cal:
                code,measure=table(g[i])
                none=code(())
                ids=[]
                for info in outputs[i]:
                    props=np.asarray([code(x) for x in rt.options64(info)])
                    raw=np.array(rt.risks64(info))
                    risk=raw[:,None]-(np.asarray([0.,.07]) if info[3]>40 else np.zeros(2))[None,:]
                    active=risk[:,:,None]>=np.asarray(GATES)
                    ids.append(np.where(active[:,:,:,None],props,none))
                tab=measure()
                ix=np.asarray(ids).reshape(-1)
                assert len(ix)==len(MENU)
                a[k]+=tab[ix]
                if i==cal[0]:
                    for j in range(0,len(MENU),37):
                        recipe=MENU[j]
                        assert ix[j]==code(rt.decide64(outputs[i][STAGES.index(recipe[0])],recipe))
        arrays[scheme]=a
    lock(HERE/'training.json',dict(utc=now(),splits=receipt['schemes'],folds=log))
    frozen=freeze(HERE,MENU,arrays,diagnostics={m:[i for i,x in enumerate(MENU) if x[0]==m] for m in STAGES})
    def pred(s,side,i,k,j):
        recipe=MENU[j]
        return rt.decide64(signals[s+str(k)][i][STAGES.index(recipe[0])],recipe)
    report=metrics(HERE,MENU,g,splits,arrays,pred)
    stats=write_counts(HERE/'counts.csv',vector_report('XB',report['metrics']))
    full,_,rec=calc(g,preps,blocks,groups,truth,list(range(len(g))),[],'full')
    hashes={}
    for j in frozen['frozen']:
        name='XB-'+str(j)
        cfg=filtered(full,MENU[j][0],MENU[j])
        hashes[name]=write_json(HERE/'models'/(name+'.json'),cfg)
    lock(HERE/'full.json',dict(utc=now(),weights=hashes,model=rec,report=sha(HERE/'results.json'),counts=stats))
    print('Complete',hashes,flush=True)
if __name__=='__main__':run()
