"""Training-only postprocessors. Exact candidate selection, per-fold pointers, open OOF tables."""
from assess65 import *
from common63 import contribution
import replay65 as rp
from fix import logic65 as fix
from support import tight65 as support
from functools import lru_cache
import time
PROGRAM=Path(__file__).resolve()
REPLAY='e485732bd1be8190361c183917e3cfd73ede43442b75647338633f86d2569dfe'
PROOF='d3474aef8d435c93a0b0e723c27b2a38b0c5073808bbe970d478ddd9fd892ad7'
ART={
  "fix": [
    "fix/logic65.py",
    "a68ecbebabe5825bad9742416d43d7d019589dc2a62221350cfbd33a1e079d49",
    "25fbc53f60f3090cc938f2c039a19e2dbe516ace57969cf674843d5288028ad3",
    "56a4e8ca53bc87fee1f5a11a01c8aba4b91e00d804291ea95ddd4c090fd50ec8"
  ],
  "support": [
    "support/tight65.py",
    "07d73acbef20f4810460bce74399cbab757a75228853dedd3afde0061584f543",
    "31f9b922490aa65c501951f2dd0b3210d1e2721bd2680abff1cb9ccaf6ef86a0",
    "0afba2ba2b6fa40e07f3eaf9380f0cd050f4cb5060f12e59d95050ae8d07466a"
  ]
}
def setup(name,tag):
    assert name in ART and re.fullmatch('[a-z0-9]+',tag)
    folder=U/name
    calc,logic,registered,unit=ART[name]
    assert sha(folder/'registration.json')==registered
    rec=read(folder/'registration.json')
    assert rec['plan']==sha(folder/'plan.md') and rec['base']==PLAN and rec['registration']==rp.REG and rec['replay']==REPLAY
    assert sha(U/calc)==logic and sha(U/ART['fix'][0])==ART['fix'][1]
    assert sha(U/('test'+name+'65.py'))==unit
    assert sha(rp.LANE/'complete.json')==PROOF
    proof=read(rp.LANE/'complete.json')
    rp.verify_start(REPLAY)
    assert proof['begin']==REPLAY and proof['call_count']==4408 and proof['checks']==8816
    for k,h in proof['fits'].items():assert sha(rp.RUN/'first'/k/'complete.json')==h
    for k,h in proof['reports'].items():
        p=rp.LANE/k/'complete.json'
        assert h==sha(p)
        r=read(p)
        assert r['comparison']['different']==0 and len(set(r['cache'].values()))==1
    menu=list(range(8)) if name=='fix' else support.menu()
    assert len(set(menu))==len(menu)==(8 if name=='fix' else 12096)
    assert menu[0] in (0,support.BASE)
    out=folder/tag
    out.mkdir()
    m=once(out/'menu.json',dict(parameters=menu))
    a=dict(utc=now(),stage=name,tag=tag,plan=rec['plan'],registration=registered,baseline=PROOF,menu=m,options=len(menu),
      processor=logic,script=sha(PROGRAM),unit=unit,fix=ART['fix'][1],schemes=SCHEMES,protocol_version='1.0.0',use_train_only=True)
    begin=once(out/'start.json',a)
    print('Registered options',name,len(menu),begin,now(),flush=True)
    return out,menu,begin,proof
def raw_inputs(g,folds,scheme,part):
    return rp.readout(g,folds,scheme,part,rp.VERSIONS[0],REPLAY)
def decision(name,param,spans,a,d,state=None):
    if name=='fix':return fix.transform(spans,a,d,param,score=state)
    assert name=='support'
    return support.transform(spans,a,d,param,state=state)
def evaluate_c(name,menu,g,folds,s,known):
    raw=raw_inputs(g,folds,s,'C')
    indices=[(x-1)%5 for x in folds[s]]
    totals=np.zeros((5,len(menu),25),np.int64)
    rows=measurements=0
    for i,(pair,ob,k) in enumerate(zip(g,raw,indices,strict=True)):
        a=pair['model_output'];d=pair['document_text'];spans=ob['spans']
        audit=independent.evidence(pair)
        memo={}
        def measure(vals):
            key=independent.tos(vals)
            if key not in memo:
                stat=tuple(contribution(pair,key))
                assert stat==audit(key) and len(stat)==25
                memo[key]=stat
            return memo[key]
        with lexical_session():
            expected=rule53.transform(spans,a,d)
            assert fix.transform(spans,a,d,0)==expected
            if name=='fix':
                q=support.Support(a,d)
                values=np.array([measure(decision(name,p,spans,a,d,q)) for p in menu],np.int32)
            else:
                values=support.grid(spans,a,d,measure)
                # A deterministic projection of the full direct enumerator, plus every selected item later.
                ids={0,1,144,len(menu)-1,(113*i+97)%len(menu),(229*i+1009)%len(menu)}
                q=support.Support(a,d)
                for idx in ids:
                    direct=measure(decision(name,menu[idx],spans,a,d,q))
                    assert tuple(values[idx])==direct,(name,s,idx)
        assert tuple(values[0])==measure(expected)
        assert values.shape==(len(menu),25)
        totals[k]+=values
        measurements+=len(memo)
        rows+=1
        if rows%200==0:print(s,'C',rows,'exact counter evaluations',measurements,now(),flush=True)
    assert rows==551 and totals[:,0,:].tolist()==known['folds']
    return totals,dict(rows=rows,unique_evaluations=measurements,logical_calls=rows*len(menu))
def choose(name,out,menu,begin,grids):
    paths={}
    for s,arr in grids.items():paths[s]=save_bytes(out/('C-'+s+'.i4'),arr.astype('<i4').tobytes('C'))
    sums=[grids[s].sum(axis=0,dtype=np.int64) for s in SCHEMES]
    indices=range(len(menu))
    keys=[priority([m[i] for m in sums],i) for i in indices]
    order=sorted(indices,key=lambda x:keys[x],reverse=True)
    overall=order[0]
    nested={}
    for s,arr in grids.items():
        nested[s]=[max(indices,key=lambda i:priority([arr[k,i]],i)) for k in range(5)]
    ranks=[dict(place=j+1,index=i,M=serialrank(keys[i])[0],S=serialrank(keys[i])[1]) for j,i in enumerate(order)]
    manifest=once(out/'ranking.json',dict(begin=begin,ordered=ranks))
    content=dict(utc=now(),name=name,script=sha(PROGRAM),begin=begin,source=PROOF,order=manifest,files=paths,
        fixed=overall,params=menu[overall],rank=serialrank(keys[overall]),nested=nested,
        inspected=list(indices) if name=='fix' else sorted({0,overall}),no_T_used=True)
    seal=once(out/'choice.json',content)
    print('C selected',name,overall,menu[overall],nested,seal,now(),flush=True)
    return content,seal
def scores_for(name,content,g,folds,s,part,menu,grids,old):
    raw=raw_inputs(g,folds,s,part)
    assignment=[(x-1)%5 if part=='C' else x for x in folds[s]]
    def sublabel(x):return 'rule53' if x==0 else 'rule53-'+name+'-'+str(x)
    cases={sublabel(idx):[idx]*5 for idx in content['inspected']}
    cases['rule53-'+name+'-nested']=content['nested'][s]
    preds={key:[] for key in cases}
    for pair,item,k in zip(g,raw,assignment,strict=True):
        a=pair['model_output'];d=pair['document_text'];spans=item['spans']
        with lexical_session():
            q=support.Support(a,d)
            previous={}
            for b,arr in cases.items():
                idx=arr[k]
                if idx not in previous:
                    output=decision(name,menu[idx],spans,a,d,None)
                    stable(output,a)
                    assert output==decision(name,menu[idx],spans,a,d,q)
                    if idx==0:assert output==rule53.transform(spans,a,d)
                    previous[idx]=output
                preds[b].append(previous[idx])
    reports={}
    for tag,p in preds.items():
        result=block(g,p,folds,s,part)
        if part=='C':assert all(result['folds'][k]==grids[s][k,idx].tolist() for k,idx in enumerate(cases[tag]))
        if tag=='rule53':assert result==old
        reports[tag]=result
    best=sublabel(content['fixed'])
    report=reports[best]
    print(s,part,best,report['total'],report['accept'],now(),flush=True)
    return reports
def run(name,tag):
    out,menu,begin,ref=setup(name,tag)
    g,t,f,groups,meta=train_only()
    current=ref['methods']['ref61-rule53']
    grids={};checks={}
    for s in SCHEMES:
        grids[s],checks[s]=evaluate_c(name,menu,g,f,s,current[s+'.C'])
    content,seal=choose(name,out,menu,begin,grids)
    methods={}
    for part in ('C','T'):
        for s in SCHEMES:
            assert sha(out/'choice.json')==seal and sha(PROGRAM)==content['script']
            key=s+'.'+part
            reports=scores_for(name,content,g,f,s,part,menu,grids,current[key])
            for code,r in reports.items():methods.setdefault(code,{})[key]=r
    assert all(len(r)==4 for r in methods.values())
    assert sha(rp.LANE/'complete.json')==PROOF
    table=tables(methods,O/name/tag)
    evidence=dict(utc=now(),method=name,label=tag,start=begin,selection=seal,registered=ART[name][2],checks=checks,
        script=sha(PROGRAM),files=table,source=PROOF,methods=methods,train_only=True)
    print('Completed rule53',name,once(out/'complete.json',evidence),now(),flush=True)
if __name__=='__main__':run(*sys.argv[1:])
