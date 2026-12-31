"""XM training and terminal open comparisons. The only data reader is data64.source_train."""
import sys,os,json,math,hashlib,itertools,subprocess,collections
from pathlib import Path
D=Path(__file__).resolve().parent
W=D.parent
V=Path(os.environ['WORK63'])/'code'
assert W==Path(os.environ['WORK64'])==Path('F:/Smarty_Chumkov_work/work/w64')
assert D==W/'xm' and __debug__
sys.path[:0]=[str(D),str(W)]
from flow64 import *
from fitA63 import language
from xm_loss import corrections,gradient_check,PENALTY
assert sha(D/'plan.md')=='196475b2f551c2b04bd059e36d6b70bfd7741f0db63a0680d648d29b573acb93'
assert sha(D/'registration.json')=='b83ddb57dc334f4bf173616e2ed3af6e91380accd49ffa96eb9fe9670b909fb8'
assert sha(W/'review/plan.md')=='93d1b7ba9969f3ba359c1af80ead79946160636abc146a0c9c328a54231d4ca0'
assert sha(W/'xi/start.json')=='f5a2d198456996c44467ca67481930a5c50c19431acade8e5278f8d1fc413d4e'
assert sha(D/'xm64.py')=='1d070124297f760457dcdb43ba091dafa55bd62439791dcc3e823903731b850c'
SOURCE=read(W/'xi/start.json')
FILES=('__init__.py','cost64.py','dual64.py','entry63.py','locate.py','module.py','proof64.py','sem64.py','types.py','xm64.py')
for name in FILES:
    source=D/name if name=='xm64.py' else W/'xi/transport/spanver'/name
    if name!='xm64.py':assert sha(source)==SOURCE['inputs'][source.relative_to(W).as_posix()]
    data=source.read_bytes()
    for target in (D/'xmportable',D/'transport/spanver'):
        assert save_bytes(target/name,data)==sha(source)
from xmportable import xm64 as rt
assert Path(rt.__file__).resolve()==D/'xmportable/xm64.py'
MENU=list(itertools.product(range(len(rt.RANGES)),rt.GATES,range(10)))
assert len(MENU)==4000 and MENU.index((0,.7,0))==120 and len(rt.OPTIONS)==8
REF=120

def environment():
    assert os.environ.get('GIT_ALLOW_PROTOCOL')=='file' and os.environ.get('GIT_NO_LAZY_FETCH')=='1'
    assert all(Path(os.environ[k]).drive=='F:' for k in ('TEMP','TMP'))
    assert all(os.environ[k]=='1' for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'))
    def cmd(*args):
        return subprocess.check_output(['git','--no-lazy-fetch','--no-optional-locks','-c','safe.directory='+ROOT.as_posix(),
            '-c','core.fsmonitor=false','-C',str(ROOT),*args])
    git=dict(head=cmd('rev-parse','HEAD').strip().decode(),branch=cmd('branch','--show-current').strip().decode())
    status=cmd('status','--porcelain=v1','-uall')
    git.update(tree=hashlib.sha256(status).hexdigest(),n=len(status.splitlines()))
    assert git['head']=='735172a0af234c1379d8635ccd96041cb58d3e12'
    assert git['branch']=='arena/a2172796-smarty-chumkov'
    assert git['tree']=='3d8bc45f712bf4621c6c3d36d3bef37f875decce3dada741354d79db86ba75e2' and git['n']==608,git
    base=read(W/'registration.json')
    assert git['head']==base['base'] and base['read_splits']==['train']
    assert base['loader']==sha(W/'data64.py') and base['base_plan']==sha(W/'plan.md')
    assert all(sha(ROOT/p)==h for p,h in base['evaluators'].items())
    deps={q:sha(V/q) for q in ('fitA63.py','continuity63.py','common63.py','ground63.py','lean63.py','proof63.py','dual63.py','cost63.py')}
    assert all(deps[q]==h for q,h in SOURCE['definition']['source'].items())
    deps.update({p:sha(ROOT/p) for p in ('tools/wave62/common62.py','tools/wave62/grid62.py','tools/wave62/audit62.py')})
    return dict(git=git,dependencies=deps,analysis=sha(W/'review/plan.md'),train_sha=base['registry'],
                trainer=base['trainer'],levels=PENALTY,control=REF)

def synthetic():
    import random
    checks=gradient_check()
    n=0
    examples=[
       ('', ''),('Источник.','Ответ.'),('Норма составляет 5 кг.','Норма составляет 6 кг.'),
       ('Начало. Условие выполняется только с картой.','Условие выполняется. Иное правило неизвестно.'),
       ('Сроки могут меняться. Срок от 4 до 7 дней.','Сроки точно известны. Срок ровно 5 дней.'),
       ('Договор действует с 1 марта.', '  Договор действует с 1 марта.  '),
       ('Погода меняется.', 'Первый пункт.\n1. Сплошная облачность.\n2. Возможен снег.\n3. Ветер.'),
       ('## ABC-883\nВторой документ.','(Заявка) Вторая статья.'),
       ('## 303\nНовые данные.','Лучшие оценки! Каждая новая запись. Более того, новая запись.'),
       ('## Section 8\n## Heading\nВторой документ.','Один. Вторая часть. Дополнение.'),
       ('Не указано.', ' \t  '),('Дождь', 'Ветер. '*270)]
    assert rt.clean_document('## Section 8\n## Heading\n')=='## Section 8\n## Heading\n'
    for d,a in examples:
        forms=[rt.clean_document(d),'## ORG-023\n'+d,'## 999\n'+d]
        pairs,op=rt.prep64(d,a)
        model=dict(theta=[0.]*10,conditional=[[0.]*10,[0.]*10])
        pairs2=rt.prep64(forms[0],a)
        assert digest([pairs,op])==digest(pairs2)
        samples=[rt.sample64(a,pair,e,model) for pair,e in pairs]
        width=len(samples[0][2]) if samples else 0
        rng=random.Random(164)
        def head():return [[0.]*width,[1./4096]*width,[rng.uniform(-.05,.05) for _ in range(width+1)]]
        model.update(whole=head(),heads={k:head() for k in ('E','H','R')},hist=[(0,5,.25),(4,8,.5),(10,12,.25)])
        profiles=[rt.profile64(s,model) for s in samples]
        for j in (0,1,2,3,6,8,9,120,854,1274,1992,2735,3999):
            recipe=MENU[j]
            target=rt.decide64(profiles,op,recipe)
            small=rt.active_model(model,recipe)
            actual=rt.infer64(d,a,small)
            assert target==actual
            prev=-1
            for l,u in actual:
                assert prev<l<=u<len(a)
                prev=u
            if j==REF:
                old=sum((rt.cost.decide(s[0],rt.AE) for s in samples),())
                assert rt.sem_apply(old,op)==target
            n+=1
    return dict(input_cases=len(examples),comparisons=n,gradient_checks=checks)

def baseline(tr,g,prep):
    stream=[];by=[[],[]]
    for i in tr:
        gold=[(u['start'],u['end']) for u in g[i]['spans']]
        for (block,words),events in prep[i][0]:
            for line,(x,y) in zip(block['lm'],block['coords'],strict=True):
                stream.append(line)
                covered=int(any(l<=x<=h or l<=y<=h for l,h in gold))
                by[covered].append(line)
    theta,a=language(stream)
    neg,b=language(by[0]);pos,c=language(by[1])
    assert len(theta)==len(neg)==len(pos)==10
    result=dict(theta=theta,conditional=[neg,pos])
    return result,dict(theta=digest(theta),law=digest(result),estimation=[a,b,c])

def row_targets(g,ids,weights,part,prep,model):
    emitted=[]
    for i in ids:
        row=g[i]
        gold=[(u['start'],u['end']) for u in row['spans']]
        blocks,op=prep[i]
        for pair,events in blocks:
            block,words=pair
            sample=rt.sample64(row['model_output'],pair,events,model)
            state,r,x=sample
            l=state[0][0][2];h=state[0][-1][3]
            local=[(max(l,start),min(h,end)) for start,end in gold if end>=l and start<=h]
            wide=any(2*(v-u+1)>=h-l+1 for u,v in local)
            ntok=sum(any(a<=u<=b or a<=v<=b for a,b in gold) for u,v in block['coords'])
            emitted.append(dict(weight=weights[i]/len(blocks),part=part[i],r=r,x=x,
                            n=len(words),frac=ntok/len(words),minimum=l,maximum=h,gold=local,wide=wide))
    return emitted

def fit(tr,g,part,weights,prep,ids,keys):
    records=[];history=[];seen=set()
    for k in sorted({part[i] for i in tr}):
        inner=[i for i in tr if part[i]!=k]
        test=[i for i in tr if part[i]==k]
        assert not (set(ids[i] for i in inner)&set(ids[i] for i in test))
        assert not (set().union(*(keys[i] for i in inner))&set().union(*(keys[i] for i in test)))
        assert not seen & set(test)
        seen.update(test)
        model,stats=baseline(inner,g,prep)
        rows=row_targets(g,test,weights,part,prep,model)
        records.extend(rows)
        history.append(dict(k=k,trained=len(inner),excluded=len(test),fit_digest=digest(inner),scored_digest=digest(test),
            intersections=0,rows=len(rows),predictions=digest(rows),base=stats))
    assert seen==set(tr) and len(history)==(5 if len(tr)==len(g) else 3)
    assert len(records)==len(tr)
    assert abs(math.fsum(t['weight'] for t in records)-len({ids[i] for i in tr}))<1.e-8
    extra,heads=corrections(records,rt._logit)
    main,logs=baseline(tr,g,prep)
    model=dict(main,**extra)
    info=dict(inner=history,head_training=heads,learned=digest(model),language=logs,feature_count=len(records[0]['x']),
              independent_features=digest(records),inner_scheme_parts=len(history))
    return model,info

def double_fit(tag,tr,g,part,w,prep,ids,keys):
    m,r=fit(tr,g,part,w,prep,ids,keys)
    again,rep=fit(tr,g,part,w,prep,ids,keys)
    assert jbytes([m,r])==jbytes([again,rep])
    h=write_json(D/'models'/(tag+'.json'),m)
    report=dict(sha256=h,fit_rows=digest(tr),group_count=len({ids[i] for i in tr}),rows=len(tr),
                identical_two_fits=True,details=r)
    print('XM',tag,len(tr),'refit identical',h[:12],now(),flush=True)
    return m,report

def summary(m,prep,a):
    profiles,op=rt.generate64(a,prep,m)
    assert len(profiles)==1
    prior=()
    for pair,events in prep[0]:
        state,_,_=rt.sample64(a,pair,events,m,False)
        prior+=rt.cost.decide(state,rt.AE)
    assert rt.sem_apply(prior,op)==rt.decide64(profiles,op,MENU[REF])
    return profiles,op

def scores_block(g,projs,ix):
    out=np.zeros((len(MENU),25),np.int32)
    gates=np.asarray(rt.GATES)[None,:]
    for i in ix:
        profiles,op=projs[i]
        signal,off,on=profiles[0]
        code,table_for=table(g[i])
        emit=np.asarray([code(rt.sem_apply(x,op)) for x in on],np.int32)
        empty=code(rt.sem_apply(off,op))
        mask=np.asarray(signal)[:,None]>=gates
        idx=np.where(mask[:,:,None],emit[None,None,:],empty).reshape(-1)
        assert len(idx)==len(MENU)
        for j in range(0,len(MENU),37):
            assert code(rt.decide64(profiles,op,MENU[j]))==idx[j]
        out+=table_for()[idx]
    return out

def isolate(g,splits):
    payload=jbytes(dict(data=[[r['document_text'],r['model_output']] for r in g],splits=splits))
    checked={}
    for exe in (os.environ['PY10'],sys.executable):
        job=subprocess.run([exe,'-I','-B','-S','-X','utf8',str(D/'check_xm.py')],cwd=D,
                           input=payload,stdout=subprocess.PIPE,check=True)
        reply=json.loads(job.stdout)
        version=reply['python']
        checked[version]=reply
        write_json(D/('standalone-'+version+'.json'),reply)
        print('XM isolated replay',version,reply['equal'],reply['direct'],now(),flush=True)
    assert set(checked)=={'3.10.11','3.12.14'} and len({p['coordinates'] for p in checked.values()})==1
    full=read(D/'full.json')
    assert full['results']==sha(D/'results.json') and full['counts']==sha(D/'counts.csv')
    lock(D/'complete.json',dict(utc=now(),models=sha(D/'full.json'),results=sha(D/'results.json'),
        start=sha(D/'start.json'),standard_library=checked,cross_version=True,splits=['train'],
        controls_after_header_normalization=2204,held_access=False,val_access=False))
    print('XM complete',sha(D/'complete.json'),now(),flush=True)

def run():
    mode=sys.argv[1:]
    assert mode in (['test'],['fit'],['check'])
    meta=environment()
    checks=synthetic()
    print('XM environment',meta['git'],'synthetic',checks,now(),flush=True)
    if mode==['test']:return
    paths=[D/p for p in ('fit_xm.py','xm_loss.py','check_xm.py','xm64.py')]
    for target in (D/'xmportable',D/'transport/spanver'):
        paths.extend(target/q for q in FILES)
    if mode==['check']:
        g,_,_,splits,_,_=source_train()
        isolate(g,splits)
        return
    begin(D,MENU,paths,dict(meta,synthetic=checks))
    g,empty,_,splits,groups,receipt=source_train()
    assert not empty and len(g)==551 and len(groups)==533
    assert all(len(r['model_output'])<=4096 and len(r['document_text'])<=65536 for r in g)
    marker_count=collections.Counter()
    weights={i:1./len(group) for group in groups for i in group}
    ids={i:h for h,group in enumerate(groups) for i in group}
    keys=[data_keys(row) for row in g]
    prep=[]
    for r in g:
        d=r['document_text'];a=r['model_output']
        clean=rt.clean_document(d)
        for z in rt.HEADER.finditer(d):
            marker_count['prefixed' if '-' in z.group() else 'numeric']+=1
        subs=rt.HEADER.sub('## NEW-83904\n',d)
        assert rt.clean_document(subs)==clean and rt.clean_document(clean)==clean
        prep.append(rt.prep64(d,a))
    assert all(len(blocks)==1 for blocks,op in prep)
    ntokens=sum(len(pair[0]['lm']) for blocks,op in prep for pair,e in blocks)
    assert ntokens==20836
    print('XM all open inputs ready',ntokens,dict(marker_count),now(),flush=True)
    history={};projs={};arrays={}
    for scheme,f in splits.items():
        rows=[]
        for k in range(5):
            tr,cal,test=role(f,k)
            tag=scheme+str(k)
            model,info=double_fit(tag,tr,g,f,weights,prep,ids,keys)
            projected={i:summary(model,prep[i],g[i]['model_output']) for i in cal+test}
            info['projection']=digest(projected)
            history[tag]=info
            projs[tag]=projected
            rows.append(scores_block(g,projected,cal))
        arrays[scheme]=np.asarray(rows)
    lock(D/'training.json',dict(utc=now(),splits=receipt['schemes'],folds=history,
        headers_ignored=dict(marker_count),pairs=len(g),components=len(groups),tokens=ntokens,inner=30))
    ids_all=range(len(MENU))
    best=choose([a.sum(0,dtype=np.int64) for a in arrays.values()],ids_all)
    gate,cut,decoder=MENU[best]
    diag={'aligned':[REF],'no_correction':[j for j in ids_all if MENU[j][0]==0]}
    for name in ('E','H','R'):
        diag[name]=[j for j in ids_all if rt.RANGES[MENU[j][0]][0]==name]
    diag['old_boundary']=[j for j in ids_all if MENU[j][2]==0]
    diag['best_without_correction']=[MENU.index((0,cut,decoder))]
    diag['best_original_border']=[MENU.index((gate,cut,0))]
    frozen=freeze(D,MENU,arrays,diagnostics=diag)
    assert frozen['chosen']['M']==best
    def predict(s,part,i,k,j):
        signals,op=projs[s+str(k)][i]
        return rt.decide64(signals,op,MENU[j])
    result=metrics(D,MENU,g,splits,arrays,predict)
    counts=write_counts(D/'counts.csv',vector_report('XM',result['metrics']))
    model,detail=double_fit('full',list(range(len(g))),g,splits['v7'],weights,prep,ids,keys)
    hashes={}
    for j in frozen['frozen']:
        key='XM-'+str(j)
        active=rt.active_model(model,MENU[j])
        hashes[key]=write_json(D/'models'/(key+'.json'),active)
    lock(D/'full.json',dict(utc=now(),models=hashes,complete_train=detail,results=sha(D/'results.json'),
           counts=counts,aligned_control=REF,inner_scheme='v7',training_only=True))
    print('XM current M',best,hashes['XM-'+str(best)],now(),flush=True)
    isolate(g,splits)

if __name__=='__main__':run()
