"""Independent A-only calibration re-fits, after locked open T. No official mixture inputs."""
from control66 import *
pin(R/'verifyfolds66.py','460dbab243944883e07c103bcc541ddd1cc540623a934938082f6a24c8cfa126')
pin(R/'verifyorder66.py','6e0e4501da71e7c9ed52e9e9db55637d6718c6ac7ba74b0580f47fb3831e390b')
import verifyorder66 as gates
from fractions import Fraction as Q
import subprocess
BASEM=R/'mix'
PLAN='5533ede201f850287c074ccbecc4733180f02bd459f6850c3f8921c9a6224206'
TESTER='a54ff416c951725380b819693dfad7b4f81d39a7a851752fe74c3d300529b070'
pin(BASEM/'plan.md',PLAN);pin(BASEM/'worker452.py',TESTER)
def units(text):
    orig=[m[0].strip()for m in re.finditer(r'[^.!?\n]+[.!?]?',text)if m[0].strip()]
    parts=[s for s in orig if any(x.isalnum()for x in s)] or orig[:1]
    assert parts,'Unrepresentable sentence boundary'
    return (parts*4)[:4]
def assemble(g,groups,ids,fit):
    chosen=set(ids)
    parts=sorted(sorted(p)for p in groups if chosen.intersection(p))
    assert len(parts)>=24 and sorted(i for p in parts for i in p)==sorted(chosen)
    dest={i:parts[(j+len(parts)//2)%len(parts)][0]for j,p in enumerate(parts)for i in p}
    assert set(dest)==chosen and all(dest[i]not in p for p in parts for i in p)
    series=[parts[j*len(parts)//12][0]for j in range(12)] if fit else sorted(chosen)
    profiles={'external':[]}
    if not fit:profiles['same']=[]
    for i in series:
        doc=g[i]['document_text']
        original=units(doc)
        for key in profiles:
            src=dest[i]if key=='external'else i
            novel=units(g[src]['model_output'])
            for q in range(5):
                a='\n'.join(novel[:q]+original[q:])
                assert a.strip()and 1<=len(a)<=2000000 and 1<=len(doc)<=2000000
                profiles[key].append([a,doc])
    return profiles['external'] if fit else profiles
def prove(g,groups,folds,s,k):
    ap,c,t=init.role(folds[s],k)
    aa,bb,cc=(set().union(*(init.keys(g[i])for i in ids))for ids in (ap,c,t))
    assert not (aa&bb or aa&cc or bb&cc)and sorted([*ap,*c,*t])==list(range(551))
    inp=dict(train=assemble(g,groups,ap,True),test=assemble(g,groups,t,False))
    assert len(inp['train'])==60 and len(inp['test']['same'])==len(inp['test']['external'])==5*len(t)
    return inp,dict(A=len(ap),C=len(c),T=len(t),crossings=0,assignments=H(encode([sorted(x)for x in (ap,c,t)])))
def direct(folder,p,sig,d):
    version='3.12.14'
    exe=gates.exe
    py=pin(*exe.EXE[version]);worker=pin(BASEM/'worker452.py',TESTER)
    env=exe.environment(folder)
    data=encode(d)
    proc=subprocess.run([str(py),'-I','-S','-B','-X','utf8','-u',str(worker),str(p),sig],cwd=folder,env=env,
        input=data,capture_output=True,timeout=600,creationflags=subprocess.CREATE_NO_WINDOW)
    save(folder/'stderr.txt',proc.stderr)
    state=seal(folder/'exit.json',dict(utc=now(),code=TESTER,status=proc.returncode,output=H(proc.stdout),error=H(proc.stderr),inputs=H(data)))
    assert proc.returncode==0,'Calibration child failed'
    q=json.loads(proc.stdout)
    assert q['plan']==PLAN and q['version']==version and q['receipt']==sig and q['inputs']==H(data)and q['code']==TESTER
    return q,state
def rows(record):
    value=record['results']
    for name,stat in value['exclusions'].items():
        for series in ('rounded','exact'):
            yield 'A',name,'all',series,0,0,stat[series]
    for name,stat in value['evaluation'].items():
        assert stat['direct']==5
        for q,group in zip(('all','0/1','1/4','1/2','3/4','1/1'),[stat['total'],*stat['by_step']],strict=True):
            for series in ('as_shipped','fold_estimate','exact','raw'):
                yield 'T',name,q,series,group['changed'],group['copied'],group[series]
def overview(trials):
    by=collections.defaultdict(list)
    for obj in trials:
        for row in rows(obj):
            part,profile,step,series,diff,match,stat=row
            by[part,profile,step,series].append((diff,match,stat))
    for key,vals in by.items():
        n=sum(u['n']for _,_,u in vals)
        num=sum(Q(u['total'])for _,_,u in vals)
        high=max(Q(u['maximum'])for _,_,u in vals)
        over=sum(u['over']for _,_,u in vals)
        assert all(u['passed']==(u['over']==0)for _,_,u in vals)
        assert (high<=Q(3,20))==(over==0)
        yield dict(part=key[0],profile=key[1],level=key[2],version=key[3],n=n,mae=str(num/n),
                   maximum=str(high),over=over,within_limit=not over,changed_estimates=sum(d for d,c,u in vals),
                   ambiguous_examples=sum(c for d,c,u in vals))
def run(key,counts,trial):
    assert re.fullmatch('b[0-9]+',trial)
    folder,proof,control,targets,dec=gates.config('a65dbb4d0cf0f43b7f25572d12d5130d97bb56944b810bcfd27459b5ededefd7',key,'T',counts,'o1')
    frozen={'sets':'o1'}
    g,_,folds,groups,meta=source()
    working=BASEM/trial
    start=gates.st.ensure(working/'start.json',dict(freeze=key,counts=counts,plan=PLAN,program=sha(Path(__file__)),worker=TESTER,folds=meta['schemes']))
    seals={};allstats=[];curves=[]
    for s in gates.st.SC:
        series=[]
        for k in range(5):
            idx=s+str(k);tag=idx+'-fixed';folder=working/tag
            archive=R/'shipment/folds'/frozen['sets']/tag
            mark=proof['releases'][tag]
            inp,split=prove(g,groups,folds,s,k)
            output=folder/'results.json'
            if output.exists():
                obj=read(output,read(folder/'sealed.json')['sig'])
                assert obj['inputs']==H(encode(inp))and obj['start']==start and obj['partition']==split
                assert obj['code']==TESTER and obj['receipt']==mark['receipt']
                pin(folder/'exit.json',obj['log'])
            else:
                obj,log=direct(folder,archive,mark['receipt'],inp)
                obj.update(start=start,partition=split,log=log)
                sig=seal(output,obj);seal(folder/'sealed.json',dict(sig=sig))
            assert obj['archive']==mark['zip']
            seals[tag]=sha(output)
            r=obj['results'];series.append(obj)
            assert all(z['total']['raw']['n']==split['T']*5 for z in r['evaluation'].values())
            assert all(z['exact']['n']==60 for z in r['exclusions'].values())
            curves.append(dict(scheme=s,fold=k,archive=mark['zip'],receipt=seals[tag],**split,
               obs=r['coefficients']['observations'],slope=r['slope'],intercept=r['intercept'],exactly_equal=r['same_curve'],
               train_ambiguous=r['ambiguous_A']))
            print('Mix complete',idx,split['T'],r['same_curve'],now(),flush=True)
        for label,subset in [*[(j,[r])for j,r in enumerate(series)],('sum',series)]:
            allstats.extend(dict(scheme=s,fold=label,**v)for v in overview(subset))
    assert len(allstats)==624 and len(seals)==len(curves)==10
    assert all(y['n']==2755 for y in allstats if y['fold']=='sum'and y['part']=='T'and y['level']=='all')
    overview1=save(OUT/'mixtures'/trial/'profiles.csv',table(allstats))
    curvehash=save(OUT/'mixtures'/trial/'refit.csv',table(curves))
    complete=seal(working/'complete.json',dict(utc=now(),start=start,results=seals,profiles=overview1,refit=curvehash,
              full_agreement=sum(int(x['exactly_equal'])for x in curves),controlled_calls=100,official=False))
    print('Calibration complete',complete)
    for r in allstats:
        if r['fold']=='sum'and r['level']=='all'and r['version']in ('rounded','fold_estimate'):
            print(r['scheme'],r['profile'],r['n'],r['mae'],r['maximum'],r['over'])
def smoke():
    fict=[dict(document_text=f'У причала видны {i} парусов. Чайки над берегом!',model_output=f'У рощи возвели {i} шатров.')for i in range(78)]
    groups=[list(range(i,i+3))for i in range(0,78,3)]
    tr=assemble(fict,groups,range(len(fict)),True)
    ts=assemble(fict,groups,range(len(fict)),False)
    assert len(tr)==60 and len(ts['same'])==390
    assert sum(i[0].count('шатров')for i in tr)==120
    print('Invented geometry only',len(tr),len(ts['same'])*2)
if __name__=='__main__':
    if sys.argv[1:]==['static']:smoke()
    else:run(*sys.argv[1:])
