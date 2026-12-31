"""Dependency-free tests with synthetic 0-, 1- and 2-level trees. Never load actual folds."""
from pathlib import Path
import sys,math,json,hashlib
def fingerprint(data):
    return hashlib.sha256(json.dumps(data,ensure_ascii=False,separators=(',',':'),sort_keys=True,allow_nan=False).encode()).hexdigest()
def old():
    base=Path.cwd().resolve()
    assert base.name=='app' and base.parent.parent.name=='P2'
    sys.path.insert(0,str(base))
    def no_external(event,args):
        if event.startswith('socket.'):raise AssertionError('Network access disabled')
    sys.addaudithook(no_external)
    from spanver import product
    old=product._linked_plugin64()
    result={}
    for k in (0,1,2):
        probe=[0.,[([ [i,0] for i in range(k)],list(range(2**k)))]*72]
        try:
            x=old._eval64([1]*103,probe)
        except ValueError:
            assert k in (0,1)
            result[k]='ValueError'
        else:
            assert k==2 and x==72.*3.
            result[k]='passes'
    print(json.dumps(result))

def reach(actual,xp,head):
    total=possible=tree_count=0
    covered=set()
    for tests,values in head[1]:
        tree_count+=1
        for index,value in enumerate(values):
            total+=1
            lower={}
            upper={}
            for k,(j,t) in enumerate(tests):
                bit=(index>>(len(tests)-1-k))&1
                if bit:lower[j]=max(lower.get(j,-math.inf),math.floor(t)+1)
                else:upper[j]=min(upper.get(j,math.inf),math.floor(t))
            columns=set(lower)|set(upper)
            if any(lower.get(j,-math.inf)>upper.get(j,math.inf) for j in columns):continue
            x=[0]*103
            for j in columns:x[j]=min(max(0,lower.get(j,-math.inf)),upper.get(j,math.inf))
            direct=(0.,[(tests,values)])
            assert actual._eval64(x,direct)==xp._eval(x,direct)==value
            assert actual._eval64(x,head).hex()==xp._eval(x,head).hex()
            possible+=1
            covered.add((len(tests),index))
    return dict(trees=tree_count,total=total,reachable=possible,unreachable=total-possible,groups=sorted(covered))

def check(product,actual,xp,entry,raw,fold):
    bias,trees=raw['forest']['W']
    assert len(trees)==72
    copy=raw['forest']['W']
    before=fingerprint(raw)
    cases=[
       ('У старого причала рыбаки подняли медный якорь. Находку передали в музей.',
        'Открылась библиотека в посёлке.'),
       ('Игорь не подписал документ.','Игорь подписал документ.'),
       ('Со склада вывезли 25 ламп.','Со склада вывезли 35 ламп.'),
       ('Объект прошёл осмотр. Парусник вернулся к причалу.','## Q-77\nОбъект прошёл осмотр.'),
       ('На трассе установили новые столбы. Геодезисты нанесли разметку.','Парк подготовили к открытию.'),
       ('Проверены письма.','## X-71\nПроверены письма.')]
    controls=(0,2,2,1,2,0,4,1,2,3)
    scenarios=[('shape-'+str(i),[1]*n+[2]*(72-n)) for i,n in enumerate(controls)]
    scenarios.extend([('constant',[0]*72),('stumps',[1]*72),('mix',[0,1,2]*24)])
    groups={}
    count=0
    shapes={0:0,1:0,2:0}
    references=0
    calls=[]
    def track(frame,event,arg):
        if frame.f_code is actual._eval64.__code__ and event=='call':calls.append(1)
    def denied():raise AssertionError('Historical full model read on fold')
    saved=product._resources
    saved_load=product._load
    product._resources=denied
    product._load=denied
    try:
        for name,layout in scenarios:
            new_trees=[]
            for k,(tests,scores) in zip(layout,trees,strict=True):
                new_trees.append([tests[:k],scores[:2**k]])
                shapes[k]+=1
            small=[bias,new_trees]
            complete=dict(raw,theta=fold['theta'],forest=dict(raw['forest'],W=small))
            subset=dict(complete,forest={'W':small})
            cfg=dict(fold,name='TECH-DEPTH-'+name,model=subset)
            stamp=fingerprint(cfg)
            for vectors in ((0,)*103,tuple(j*423-5200 for j in range(103))):
                assert actual._eval64(vectors,small).hex()==xp._eval(vectors,small).hex()
                references+=1
            prior=len(calls)
            responses=[]
            for a,d in cases:
                truth=xp.infer64(d,a,complete)
                total=[0.]*5
                risk=0.
                n=0
                lefts=[]
                rights=[]
                risks=[]
                for pair,e in xp.xm.prep64(d,a)[0]:
                    nums=xp.xm.cost.inputs(a,*pair,e,complete)[1]
                    for (l,r),values in zip(pair[0]['coords'],nums,strict=True):
                        lefts.append(l)
                        rights.append(r)
                        value=entry.token_risk(values)
                        risk+=value
                        risks.append(value)
                        n+=1
                        for j,z in enumerate(values):total[j]+=z
                spans=entry._render(a,truth,(),lefts,rights,risks)
                share=round(product.copy_novelty(a,d),4)
                answer_risk=round(max(0.,min(1.,max((float(z['risk']) for z in spans),default=0.))),4)
                meta=dict(answer_len=len(a),doc_len=len(d),n_spans=len(spans),backend='compact',tokens=n,
                     token_feature_means=[round(v/n,10) for v in total],mean_token_risk=round(risk/n,10),
                     token_features=product.NAMES,path='plugin64',detector=cfg['name'],attention='conditional-copy-lm-v1',
                     method=cfg['name'],score_is_probability=False,confidence_calibrated=False,
                     ai_share_raw=share,ai_share_calibrated=False,ai_share_estimator='mechanical-fold')
                expected=dict(spans=spans,ai_share=share,meta=meta,answer_risk=answer_risk)
                profiler=sys.getprofile()
                try:
                    sys.setprofile(track)
                    answer=product.verify_fold(a,d,cfg)
                finally:sys.setprofile(profiler)
                assert answer==expected,(name,count)
                responses.append(answer)
                count+=1
            assert fingerprint(cfg)==stamp and product._request64.get() is None
            groups[name]=dict(cases=len(responses),calls=len(calls)-prior,stumps=layout.count(1),constant=layout.count(0),
                coordinates_and_metadata=fingerprint(responses))
    finally:
        product._resources=saved
        product._load=saved_load
    assert fingerprint(raw)==before
    observed=reach(actual,xp,copy)
    small=reach(actual,xp,[0.,[([ [j,0] for j in range(d)],list(range(2**d))) for d in (0,1,2)]])
    assert small['total']==small['reachable']==7
    assert [groups['shape-'+str(i)]['stumps'] for i in range(10)]==list(controls)
    return dict(shapes=shapes,scenarios=groups,fold_calls=count,forest_calls=len(calls),direct=references,
        supplied=observed,constructed=small,model_unchanged=True,full_fit_banned=True)
if __name__=='__main__':old()
