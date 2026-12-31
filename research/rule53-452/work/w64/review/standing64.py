"""Order only previously locked results. Never fits, opens data or searches a threshold."""
from pathlib import Path
import sys,os,re
D=Path(__file__).resolve().parent;W=D.parent
sys.path[:0]=[str(D),str(W)]
from flow64 import *
from all64 import export
import interval64 as ci
def raw(table,n,scope):
    return table[n]['scopes'][scope]['total']
def metric(table,n,scope):
    return scores(unvec(raw(table,n,scope)))
def ranks(table,n,p):
    v=[unvec(raw(table,n,k+'.'+p)) for k in ('v7','gkf')]
    return rank63(v,'M')+rank63(v,'S')
def checked(folder,methodset):
    d=W/folder
    primary=read(d/'lock.json')
    ok=read(d/'complete.json')
    assert primary['start']==sha(d/'start.json') and primary['training']==sha(d/'training.json')
    assert ok['results']==sha(d/'results.json')
    fixed=list(dict.fromkeys(v for v in primary['chosen'].values() if v is not None))
    header=dict(choices=primary['chosen'],nested=primary['nested'],scope=folder.upper(),receipt=sha(d/'complete.json'),results=ok['results'],
       start=sha(d/'start.json'),registration=sha(d/'registration.json'),plan=sha(d/'plan.md'),selection=sha(d/'lock.json'),training=sha(d/'training.json'))
    if folder=='xh':
        assert ok['diagnostic_only'] and not ok['release']
        return dict(header,diagnostic=True,rerun=sha(d/'rechecked.json'),protected=False,models={})
    full=read(d/'full.json')
    if folder=='xb':
        assert ok['match'] is True and ok['full']==sha(d/'full.json')
        runs=ok['workers']
        cnt=[v['total'] for v in runs.values()]
        items=full['weights']
    else:
        assert ok['start']==sha(d/'start.json') and ok['models']==sha(d/'full.json')
        assert ok['cross_version'] and ok['held_access'] is False and ok['val_access'] is False
        runs=ok['standard_library']
        cnt=[]
        for key,v in runs.items():
            a=v.get('tested',v.get('count',v.get('checks')))
            assert v['python']==key and v.get('equal',v.get('matched'))==a
            cnt.append(a)
        assert len(set(v.get('coordinates',v.get('digest')) for v in runs.values()))==1
        items=full['models']
    assert set(runs)=={'3.10.11','3.12.14'} and cnt[0]==cnt[1]>=2204
    models={}
    for i in fixed:
        name=folder.upper()+'-'+str(i)
        assert methodset[name]['kind']=='fixed'
        assert all(len(item['folds'])==5 for item in methodset[name]['scopes'].values())
        p=d/'models'/(name+'.json')
        rec=items[name]
        h=rec['sha'] if isinstance(rec,dict) else rec
        assert h==sha(p)
        models[name]=dict(sha256=h,bytes=p.stat().st_size,configuration=digest(read(p)))
    for variant in ('M','S'):
        n=folder.upper()+'-nested_'+variant
        assert methodset[n]['kind']=='nested'
        for s in ('v7','gkf'):
            assert len(primary['nested'][variant][s])==5
            assert len(methodset[n]['scopes'][s+'.T']['folds'])==5
    return dict(header,models=models,full=sha(d/'full.json'),diagnostic=False,protected=False,
                versions=sorted(runs),matched_per_version=cnt[0])
def eligible(model):
    a,b=model.split('-')
    return a,int(b)
def check_round(tag):
    assert re.fullmatch('round[0-9]+[a-z]?',tag)
    folder=D/tag
    receipt=read(folder/'receipt.json')
    assert sha(folder/'input.json')==receipt['inputs'] and sha(folder/'recount.json')==receipt['replay']
    assert receipt['counts']==sha(folder/'open-counts.csv') and receipt['gaps']==sha(folder/'open-gaps.csv')
    for f,h in receipt['ci'].items():
        assert sha(folder/'ci'/f)==h
    src=read(folder/'input.json')
    for n,h in src['snapshots'].items():
        assert sha(W/n)==h,n
    allrows=read(folder/'recount.json')
    assert allrows['n']==551 and allrows['groups']==533 and allrows['protocol_version']=='1.0.0'
    t=allrows['methods']
    assert len(t)==receipt['methods']
    families={name.upper():checked(name,t) for name in sorted(src['folders'])}
    fixed=sorted((n for n,d in t.items() if d['kind']=='fixed'),key=eligible)
    nested=sorted(n for n,d in t.items() if d['kind']=='nested')
    assert set(fixed)==set(n for x in families.values() for n in x['models'])
    def order(names,part):return sorted(names,key=lambda n:ranks(t,n,part),reverse=True)
    fC=order(fixed,'C');fT=order(fixed,'T');nT=order(nested,'T')
    a=fC[0]
    report={}
    for s in ('v7','gkf'):
        scope=s+'.T'
        nums={n:metric(t,n,scope) for n in nested}
        fair=[n for n in nested if nums[n][3]<=F(2,5)]
        report[s]={}
        for goal,m in [('strict',6),('coverage',0),('tokens',1)]:
            if not fair:report[s][goal]=None;continue
            b=max(fair,key=lambda n:(nums[n][m],nums[n][3]<=F(7,20)))
            sr,recipe=b.split('-nested_')
            full=sr+'-'+str(families[sr]['choices'][recipe])
            assert full in fixed
            report[s][goal]=dict(name=b,score=str(nums[b][m]),token_FPR=str(nums[b][3]),fixed=full)
    alt=report['v7']['strict']
    comparator=alt['fixed'] if alt and alt['fixed']!=a else None
    def criterion(n):
        m=metric(t,n,'v7.T')
        return dict(score=str(m[6]),fpr=str(m[3]),passed=m[6]>F(372,1000) and m[3]<=F(2,5))
    source=a.split('-')[0]
    gates=dict(nested=criterion(alt['name']) if alt else None,primary_M_nested=criterion(source+'-nested_M'),
               primary_S_nested=criterion(source+'-nested_S'),primary_fixed=criterion(a))
    def details(n):
        return {p:[str(v) for v in ranks(t,n,p)] for p in ('C','T')}
    output=dict(protocol_version='1.0.0',review=tag,receipt=sha(folder/'receipt.json'),input=receipt['inputs'],
        policy=sha(D/'plan.md'),base=sha(W/'plan.md'),qualification=sha(W/'qualification/plan.md'),
        code=sha(Path(__file__)),ranker=sha(Path(os.environ['WORK63'])/'code/common63.py'),
        families=families,ordered=dict(fixed_C=fC,fixed_T=fT,nested_T=nT),ranking={n:details(n) for n in fixed+nested},
        protocol=report,threshold_0372=gates,recommendation=dict(primary=a,comparison=comparator),
        contract_held_confirmed=False,qualifications_pending=True,whole_analysis=len(t),
        policy_counts=dict(eligible_fixed=len(fixed),eligible_nested=len(nested),all_others=len(t)-len(fixed)-len(nested)))
    return output,t
def entries(output,t):
    for group,items in output['ordered'].items():
        for index,name in enumerate(items,1):
            r=output['ranking'][name]
            for scope in ['v7.C','gkf.C','v7.T','gkf.T']:
                details=t[name]['scopes'][scope];total=details['total']
                yield dict(ranking=group,position=index,method=name,panel=scope,**{n:str(F(a,b) if b else 0) for n,(_,_,_,_,a,b) in ci.raw(total).items()},
                   **ci.aggregate(total),fold_D=details['passed_folds'],fold_M=sum(ci.aggregate(q)['M1_M6'] for q in details['folds']),
                   rank_M_C=' '.join(r['C'][:5]),rank_S_C=' '.join(r['C'][5:]),rank_M_T=' '.join(r['T'][:5]),rank_S_T=' '.join(r['T'][5:]))
def main(tag):
    d=D/'standings'/tag
    out,t=check_round(tag)
    hc=export(d/'order.csv',entries(out,t))
    pin=write_json(d/'order.json',dict(out,csv=hc))
    print(tag,pin,out['recommendation'],out['policy_counts'],out['threshold_0372'])
    print('T leader',out['ordered']['fixed_T'][0],out['ordered']['nested_T'][0])
    print('v7',out['protocol']['v7'])
if __name__=='__main__':main(sys.argv[1])
