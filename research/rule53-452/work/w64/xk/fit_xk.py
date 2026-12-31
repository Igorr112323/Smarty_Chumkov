"""XK training and measurement in frozen open A/C/T folds.
Use CPython with the project's wave63 context and WORK64 set to the wave64 root.
"""
import os,sys,hashlib,subprocess,math,re
from pathlib import Path
D=Path(__file__).resolve().parent
W=Path(os.environ['WORK64'])
V=Path(os.environ['WORK63'])/'code'
assert __debug__ and W==Path('F:/Smarty_Chumkov_work/work/w64')
assert D==W/'xk' or (W/'xk/replay' in D.parents)
assert os.environ['GIT_NO_LAZY_FETCH']=='1' and os.environ['GIT_ALLOW_PROTOCOL']=='file'
sys.path[:0]=[str(W),str(D),str(V)]
from flow64 import *
import ground63,lean63
from fitA63 import language
from xk_loss import fit64,test_math,LEVELS_K

PACKAGE=D/'xkportable'
BASE=W/'runtime/link-artifacts/P0/standard/app/spanver'
assert sha(D/'plan.md')=='03157b00437b2d4b071072e174202fe2c0bbef78892c385d0eadda44c28a0ea8'
assert sha(W/'semantics/sem64.py')=='561e6d5dffc3c0f56bbad70c8adca43ae469f6a8f2c0e99e4089d809afb2a24b'
assert sha(BASE/'product.py')=='84806f4154c2dbf0bbd0865671bbe3f070a86faeb3fc181251272d920d868ca6'
assert sha(D/'xk64.py')=='6f39c0e25a47ab31821e38c47066522cd3745509253ee7302b9a2aaba3ebd2b7'
for name in ('module.py','product.py','types.py','__init__.py','locate.py','sem64.py','xk64.py'):
    src=(W/'semantics' if name=='sem64.py' else D if name=='xk64.py' else BASE)/name
    assert src.resolve()==src
    assert save_bytes(PACKAGE/name,src.read_bytes())==sha(src)
from xkportable import xk64 as rt
from xkportable import product
assert product.token_rows64 is rt.token_rows64 and Path(rt.__file__).resolve()==PACKAGE/'xk64.py'
MENU=list(itertools.product(range(3),range(5),range(2),rt._XGATES,range(9)))
STRIDE=2250
PRIMARY=STRIDE*2
assert len(MENU)==6750 and MENU[PRIMARY][0]==2

def git_info():
    def cmd(*args):
        return subprocess.check_output(['git','--no-lazy-fetch','--no-optional-locks','-c','safe.directory='+ROOT.as_posix(),
              '-c','core.fsmonitor=false','-C',str(ROOT),*args])
    head=cmd('rev-parse','HEAD').strip().decode()
    branch=cmd('branch','--show-current').strip().decode()
    status=cmd('status','--porcelain=v1','-uall')
    sig=hashlib.sha256(status).hexdigest()
    assert head=='735172a0af234c1379d8635ccd96041cb58d3e12'
    assert branch=='arena/a2172796-smarty-chumkov'
    assert sig=='3d8bc45f712bf4621c6c3d36d3bef37f875decce3dada741354d79db86ba75e2'
    assert len(status.splitlines())==608
    return dict(branch=branch,head=head,worktree=sig,rows=608)

def register64():
    top=read(W/'registration.json')
    git=git_info()
    assert top['base']==git['head'] and top['read_splits']==['train']
    assert top['loader']==sha(W/'data64.py') and top['base_plan']==sha(W/'plan.md')
    assert all(sha(ROOT/f)==h for f,h in top['evaluators'].items())
    assert all(Path(os.environ[k]).drive=='F:' for k in ('TEMP','TMP'))
    assert all(os.environ.get(k)=='1' for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'))
    deps={p:sha(V/p) for p in ['common63.py','fitA63.py','lean63.py','ground63.py','continuity63.py']}
    deps.update({p:sha(ROOT/p) for p in ['tools/wave62/common62.py','tools/wave62/grid62.py','tools/wave62/audit62.py']})
    files=[D/p for p in ['fit_xk.py','xk_loss.py','xk64.py','check_xk.py']]+sorted(PACKAGE.glob('*.py'))
    begin(D,MENU,files,dict(git=git,trainer=top['trainer'],registered=sha(W/'registration.json'),train=top['registry'],
        analysis_plan=sha(W/'review/plan.md'),deps=deps,evaluators=top['evaluators'],primary=PRIMARY,
        levels=list(LEVELS_K),penalty=[75,40,2],methods=5,shapes=9,columns=['mode','score','cost','gate','shape'],
        schema='xk64.1',threads=1,group='component',time='local UTC only',package={p.name:sha(p) for p in PACKAGE.glob('*.py')}))
    test=test_math(rt)
    g,none,_,splits,groups,proof=source_train()
    assert not none and len(g)==551 and len(groups)==533 and top['schemes']==proof['schemes']
    assert sum(bool(r['spans']) for r in g)==195 and sum(len(r['spans']) for r in g)==213
    assert all(r['split']=='train' and len(r['model_output'])<=4096 and len(r['document_text'])<=65536 for r in g)
    assert sorted(i for cluster in groups for i in cluster)==list(range(len(g)))
    group=[-1]*len(g);weight=[0.]*len(g)
    for j,cluster in enumerate(groups):
        for i in cluster:group[i]=j;weight[i]=1./len(cluster)
    assert math.isclose(math.fsum(weight),len(groups))
    keys=[data_keys(row) for row in g]
    log={}
    for s,fold in splits.items():
        for k in range(5):
            partitions=role(fold,k)
            ap,cp,tp=[set().union(*(keys[i] for i in part)) for part in partitions]
            ag,cg,tg=[{group[i] for i in part} for part in partitions]
            assert not (ap&cp or ap&tp or cp&tp or ag&cg or ag&tg or cg&tg)
            log[s+str(k)]={name:dict(n=len(ix),sha=digest(ix),components=len(c)) for name,ix,c in zip('ACT',partitions,(ag,cg,tg))}
    h=write_json(D/'local/fold-indices.json',dict(groups=group,splits=splits))
    lock(D/'isolation.json',dict(utc=now(),start=sha(D/'start.json'),schemes=splits.keys() and top['schemes'],
         assignments=h,partitions=log,comparisons=30,overlap=0,pairs=len(g),components=len(groups),read_splits=['train'],selftest=test))
    print('Validated',len(g),len(groups),'math',test,'time',now(),flush=True)
    return g,splits,weight

def _prep(d,a):
    ob=rt.static64(d,a)
    assert ob is not None
    blocks=[b for b,_ in lean63.prepare(a,d)]
    assert tuple(z for b in blocks for z in b['coords'])==ob[0]
    return ob,blocks
def _features(pair,theta):
    ob,blocks=pair
    ch=[vec for b in blocks for vec in ground63.channels(b['lm'],theta)]
    return rt.features64(ob,ch)
def _label(row,ob):
    coords,pieces,bounds=ob[:3]
    truth=[(s['start'],s['end']) for s in row['spans']]
    full=(coords[0][0],coords[-1][1])
    def match(i,j):
        return 2*(min(full[1],j)-max(full[0],i)+1)>=max(full[1],j)-min(full[0],i)+1
    wide=any(match(i,j) for i,j in truth)
    mask=[0]*len(coords);units=[0]*len(pieces)
    for low,high in truth:
        v=[int(low<=l<=high or low<=h<=high) for l,h in coords]
        mask=[max(a,b) for a,b in zip(mask,v)]
        hits=[sum(v[l:h]) for l,h in pieces]
        if max(hits)>0:units[hits.index(max(hits))]=1
    fractions=[sum(mask[i:j])/(j-i) for i,j in pieces]
    for k,q in enumerate(fractions):
        if q>=.40:units[k]=1
    return (int(bool(truth)),sum(mask)/len(mask),int(wide),units),fractions

def _synthesis(d,a,ob,target,fractions):
    # No request to another example, no use of neighbouring records.
    clean=rt._XHEAD.sub('\n',d)
    coords,pieces,bounds,info=ob[:4]
    if not target[0]:
        eligible=[k for k,(l,h,score,runner,unique) in enumerate(info)
                    if l>=0 and score>=.56 and score-runner>=.10 and pieces[k][1]-pieces[k][0]>=3]
        for k in sorted(eligible,key=lambda i:(-info[i][2],-info[i][4],i)):
            l,h,score,_,_=info[k]
            probe=clean[:l]+'\n'+clean[h+1:]
            if len(probe.split())<8:continue
            obs=rt.static64(probe,a)
            if obs[3][k][2]<=score-.22:
                yield 'erase',k,probe,a
                break
        for q in re.finditer(r'(?<!\w)[0-9]{1,10}(?!\w)',a):
            base=q.group()
            if base not in clean:continue
            b=q.start()
            k=next(j for j,(l,h) in enumerate(bounds) if l<=b<=h)
            if info[k][2]<.35:continue
            num=next((base[:-1]+str((int(base[-1])+x)%10) for x in range(1,10) if base[:-1]+str((int(base[-1])+x)%10) not in clean),None)
            if not num:continue
            altered=a[:b]+num+a[q.end():]
            if rt.windows64(altered)!=(coords,pieces):continue
            yield 'number',k,d,altered
            break
    else:
        allowed=[i for i,(l,h) in enumerate(bounds) if fractions[i]>=.4 and a[l:h+1] not in clean and pieces[i][1]-pieces[i][0]>=2]
        if allowed:
            k=max(allowed,key=lambda j:(fractions[j],1.-info[j][2],pieces[j][1]-pieces[j][0]))
            l,h=bounds[k]
            restored=clean+'\n'+a[l:h+1]
            if len(restored)<=65536:yield 'restore',k,restored,a

def _learn(tag,g,weights,prepared,idx):
    assert len(idx)==len(set(idx))
    lm=[q for i in idx for b in prepared[i][1] for q in b['lm']]
    theta,lm_proof=language(lm)
    parents=set(idx);seen=[];events=collections.Counter()
    real=[];aug=[]
    for i in idx:
        assert i in parents
        row=g[i];d=row['document_text'];a=row['model_output'];ob=prepared[i][0]
        label,fractions=_label(row,ob)
        original=_features(prepared[i],theta)
        real.append((original,label,weights[i]))
        extras=[]
        for edit,k,doc,answer in _synthesis(d,a,ob,label,fractions):
            assert doc!=d or answer!=a
            assert 0<len(doc)<=65536 and 0<len(answer)<=4096
            v=_prep(doc,answer)
            if v[0][1]!=ob[1]:continue
            altered=_features(v,theta)
            if original==altered:continue
            seen.append([i,edit,k,digest([doc,answer])])
            events[edit]+=1
            extras.append((original,altered,k) if edit=='restore' else (altered,original,k))
        assert len(extras)<=2
        for hi,lo,k in extras:aug.append((hi,lo,k,weights[i]/len(extras)))
    assert all(i in parents for i,*_ in seen)
    assert len(seen)==len(aug) and set(events)=={'erase','number','restore'}
    result,training=fit64(real,aug,theta,rt)
    return result,dict(n=len(idx),indices=digest(idx),theta=digest(theta),language=lm_proof,loss=training,schema=result['schema'],
        real_features=digest(real),paired_features=digest(aug),events=digest(seen),parents=len({x[0] for x in seen}),
        outside_A=0,counts=dict(events),sha=digest(result))
def double_fit(tag,g,weights,prepared,idx):
    m,log=_learn(tag,g,weights,prepared,idx)
    n,again=_learn(tag,g,weights,prepared,idx)
    assert jbytes(m)==jbytes(n) and jbytes(log)==jbytes(again)
    h=write_json(D/'models'/(tag+'.json'),m)
    log.update(file=tag+'.json',sha256=h,repeat_exact=True)
    print('XK',tag,'n',len(idx),'events',log['counts'],'sha',h[:16],now(),flush=True)
    return m,log

def _signal(prepared,action,model):
    ob=prepared[0]
    features=_features(prepared,model['theta'])
    return tuple(rt.decode64(ob,features,action,model,key) for key in range(3))
def estimate(g,splits,weights):
    original=digest(g)
    prepared=[];ops=[]
    for r in g:
        d,a=r['document_text'],r['model_output']
        prepared.append(_prep(d,a));ops.append(rt.inspect64(d,a))
    assert sum(len(z[0][0]) for z in prepared)==20836
    arrays={};proof={};signals={};models={}
    for s,f in splits.items():
        a=np.zeros((5,len(MENU),25),np.int32)
        for k in range(5):
            tr,cal,test=role(f,k)
            tag=s+str(k)
            model,proof[tag]=double_fit(tag,g,weights,prepared,tr)
            assert digest(g)==original
            models[tag]=model;signals[tag]={}
            for i in cal:
                code,lookup=table(g[i])
                signals[tag][i]=signal=_signal(prepared[i],ops[i],model)
                views=[]
                for risk,options,empty in signal:
                    on=np.array(risk)[:,:,None]>=np.array(rt._XGATES)
                    ix=np.array([code(z) for z in options])
                    views.append(np.where(on[:,:,:,None],ix,code(empty)))
                pos=np.array(views).reshape(-1)
                assert len(pos)==len(MENU)
                a[k]+=lookup()[pos]
                if i==cal[0]:
                    for j in range(len(MENU)):
                        recipe=MENU[j]
                        assert code(rt.choose64(signal[recipe[0]],recipe))==pos[j]
            proof[tag]['C_scores']=digest(signals[tag])
        arrays[s]=a
    lock(D/'training.json',dict(utc=now(),start=sha(D/'start.json'),isolation=sha(D/'isolation.json'),
        folds=proof,scheme=read(W/'registration.json')['schemes'],unchanged=digest(g)==original,read_splits=['train']))
    views=[v.sum(0,dtype=np.int64) for v in arrays.values()]
    best=choose(views,range(PRIMARY),'M')
    names=('low','high','base')
    controls={name:range(j*STRIDE,(j+1)*STRIDE) for j,name in enumerate(names)}
    controls.update(paired_base=[PRIMARY+best%STRIDE],paired_full=[best-best%9])
    locked=freeze(D,MENU,arrays,candidates=range(PRIMARY),diagnostics=controls)
    assert locked['chosen']['M']==best and all(x<PRIMARY for x in locked['eligible'])
    assert all(x<PRIMARY for sets in locked['nested'].values() for group in sets.values() for x in group)
    def predict(s,side,i,k,j):
        tag=s+str(k)
        if i not in signals[tag]:
            assert side=='T' and splits[s][i]==k
            signals[tag][i]=_signal(prepared[i],ops[i],models[tag])
        recipe=MENU[j]
        return rt.choose64(signals[tag][i][recipe[0]],recipe)
    log=metrics(D,MENU,g,splits,arrays,predict)
    h=write_counts(D/'counts.csv',vector_report('XK',log['metrics']))
    assert digest(g)==original
    full,receipt=double_fit('full',g,weights,prepared,list(range(len(g))))
    outputs={}
    for i in locked['frozen']:
        key='XK-'+str(i)
        mode=str(MENU[i][0])
        cfg=dict(full,recipe=MENU[i],heads={mode:full['heads'][mode]})
        outputs[key]=write_json(D/'models'/(key+'.json'),cfg)
    assert digest(g)==original
    lock(D/'full.json',dict(utc=now(),complete_train=True,repeat=True,unchanged=True,fit=receipt,models=outputs,
        results=sha(D/'results.json'),lock=sha(D/'lock.json'),counts=h))
    print('Full XK exports',outputs,now(),flush=True)
def verify(g):
    assert len(g)==551 and all(r['split']=='train' for r in g)
    data=jbytes([[r['document_text'],r['model_output']] for r in g])
    workers={}
    for exe in (Path(os.environ['PY10']),Path(sys.executable)):
        print('XK standalone starting',sha(exe)[:16],now(),flush=True)
        proc=subprocess.run([str(exe),'-B','-S','-I','-X','utf8',str(D/'check_xk.py')],cwd=D,input=data,stdout=subprocess.PIPE,check=True)
        record=json.loads(proc.stdout)
        assert record['equal']==record['tested']>0
        version=record['python'];workers[version]=record
        write_json(D/('standalone-'+version+'.json'),record)
        print('XK standalone done',version,record['equal'],record['invocations'],now(),flush=True)
    assert set(workers)=={'3.10.11','3.12.14'} and len({r['coordinates'] for r in workers.values()})==1
    assert git_info()==read(D/'start.json')['definition']['git']
    lock(D/'complete.json',dict(utc=now(),start=sha(D/'start.json'),results=sha(D/'results.json'),models=sha(D/'full.json'),
        cross_version=True,standard_library=workers,held_access=False,val_access=False,splits=['train']))
    print('XK verified',sha(D/'complete.json'),now(),flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['verify']:
        assert (D/'full.json').exists()
        g,_,_,_,_,_=source_train()
    else:
        assert not sys.argv[1:]
        g,splits,weights=register64()
        estimate(g,splits,weights)
    verify(g)
