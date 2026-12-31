"""Reproduce public aggregates without opening a single example, fitter or evaluator."""
import os,sys,io,csv,json,hashlib,datetime,collections
from pathlib import Path
from fractions import Fraction as F
H=Path(__file__).resolve().parent
R=H.parent
W=R.parent
D=W/'qualification'
O=Path(os.environ['OUT64'])
BASE=O.parents[1]
assert __debug__ and W==Path(os.environ['WORK64']) and W.drive=='F:' and R.name=='review'
assert sys.flags.isolated and sys.dont_write_bytecode and sys.flags.no_site
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def rel(path):
    assert path.resolve()==path and BASE in path.parents and not path.is_symlink()
    return path.relative_to(BASE).as_posix()
def serialize(x):return (json.dumps(x,sort_keys=True,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
used={}
def pin(p,h=None):
    k=rel(p)
    d=sha(p)
    assert used.setdefault(k,d)==d and (h is None or h==d),(p.name,d)
    return p
def get(p,h=None):return json.loads(pin(p,h).read_bytes())
def output(p,data):
    assert O in p.parents and rel(p)
    with p.open('xb') as f:f.write(data)
    return sha(p)
def table(rows):
    x=io.StringIO(newline='')
    writer=csv.DictWriter(x,list(rows[0]),lineterminator='\n')
    writer.writeheader();writer.writerows(rows)
    return x.getvalue().encode('utf-8-sig')

pin(R/'account64.py','fb645cd6a0988f7ac3a100545521cb4ca80a8953426f22e5f7d54188faebd21d')
sys.path.insert(0,str(R))
from account64 import score,compact,levels,LEVELS,GATES
NAMES=['XGP-196','XGP-nested_M','XGO-5','XGO-nested_M','ref61-raw','ref61-rule53','Q-18651','AC-123','XGK-749','XGQ-nested_M']
LV=['Покрытие','Один к одному','IoU ≥ 1/2','Токены','Ответы','Кандидаты']
SCOPE=('v7.C','v7.T','gkf.C','gkf.T')
BASIC=['D1','D2','D3','D4','D5','D6']
def gates(v):
    s=score(v)
    assert len(s)==14
    for name,(i,cap,n,d) in GATES.items():
        k,t,FN,TN=v[4*i:4*i+4]
        q=levels(v,i)['fpr' if cap else 'f1']
        a=s[name]
        assert a['value']==q and a['threshold']==F(n,d)
        delta=(q-F(n,d))*(-1 if cap else 1)
        assert a['passed']==(delta>=0) and a['gap']==delta
    return s

def preflight():
    pin(Path(__file__).resolve())
    registration=get(H/'registration.json','630cd3681b7de7da2e0db1c9feed38f60cbd2cef121392a2a438ed8eaa67d5ff')
    pin(H/'plan.md',registration['plan'])
    check=get(O/'checkpoint10.json','79b93e3894381e0746612413389fad06ffb697136c1d1a5002fcbd18fd55acc9')
    assert len(check['pins'])==3452 and check['aggregate_only'] and not check['held_authorized']
    assert check['round']=='round12' and len(check['complete'])==44 and check['method']==NAMES[0]
    rd=R/check['round']
    def verified(p):return pin(p,check['pins'][rel(p)])
    scorecard=get(verified(R/'standings/round12/order.json'))
    note=get(verified(rd/'receipt.json'))
    assert scorecard['receipt']==sha(rd/'receipt.json') and scorecard['recommendation']==dict(primary=NAMES[0],comparison=NAMES[2])
    methods=get(verified(rd/'recount.json'))['methods']
    assert len(methods)==670 and sha(rd/'recount.json')==note['replay']
    assert sha(verified(O/'open44/open-counts.csv'))==note['counts']
    assert sha(verified(O/'open44/open-gaps.csv'))==note['gaps']
    return methods

def release(token,models,artifacts):
    lock=get(D/'release-lock.json',token)
    assert lock['state']=='frozen' and not lock['held_authorized'] and not lock['allow_ci']
    assert [x['name'] for x in lock['products']]==NAMES[::2][:2]
    for p in lock['products']:
        method=p['name']
        pin(BASE/p['zip'],p['zip_sha256'])
        if p['role']=='primary':pin(BASE/p['exe'],p['exe_sha256'])
        d=(D/p['folder']).parent
        proof=get(d/'complete.json',p['portable'])
        assert proof['full_fit_not_loaded'] and proof['train_only'] and not proof['rehearsal']
        assert proof['model']['name']==method and proof['source_sha']==p['weights']
        assert proof['n_calls_per_runtime']==2204 and proof['features_per_runtime']==416720
        assert set(proof['reports'])=={'3.10.11','3.12.14'} and len(set(proof['reports'].values()))==1
        for abi,h in proof['reports'].items():
            stats=get(d/(abi+'.json'),h)
            for s in SCOPE:
                result=stats[s];ref=models[method]['scopes'][s]
                assert ref['total']==result['total'] and ref['folds']==result['folds']
                assert ref['coords']==result['coord_sha']
                assert result['pairs']==551 and result['tokens']==20836
                artifacts[method,s]=result
    a=get(D/'open150/complete.json')
    assert a['release']==token
    return a

def run(name,token=None):
    assert name.isalnum() and name.isascii() and len(name)<40
    methods=preflight()
    reports={}
    receipt=release(token,methods,reports) if token else None
    main=NAMES[0];events=[];records=[];summary=[];types=[]
    def record(n,scope,fold,v,source,q=None):
        key=dict(method=n,split=scope,fold=fold)
        s=gates(v);status=compact(s)
        for j,level in enumerate(LEVELS):records.append(dict(**key,level=level,**levels(v,j),source=rel(source)))
        for rule,row in s.items():events.append(dict(**key,rule=rule,**row,source=rel(source)))
        summary.append(dict(**key,**{nm:s[nm]['value'] for nm in s},**status,source=rel(source)))
        if q is not None:
            a,b=q['type_correct'],q['type_denominator']
            assert 0<=a<=b==v[8]
            types.append(dict(**key,correct=a,strict_TP=b,accuracy=F(a,b) if b else '',threshold='',source=rel(source)))
    for n in NAMES:
        for scope in SCOPE:
            ref=methods[n]['scopes'][scope];folds=ref['folds'];v=ref['total']
            assert len(folds)==5 and list(map(sum,zip(*folds,strict=True)))==v
            assert sum(v[16:20])==551 and v[0]+v[2]==213 and sum(v[12:16])==20836
            source=R/'round12/recount.json'
            for j,vj in enumerate(folds):record(n,scope,j,vj,source)
            record(n,scope,'micro',v,source)
            if (n,scope) in reports:
                q=reports[n,scope]
                path=D/next(x['folder'] for x in get(D/'release-lock.json',token)['products'] if x['name']==n)
                assert 0<=q['type_correct']<=q['type_denominator']==v[8]
                types.append(dict(method=n,split=scope,fold='micro',correct=q['type_correct'],strict_TP=v[8],
                    accuracy=F(q['type_correct'],v[8]) if v[8] else '',threshold='',source=rel(path.parent/'3.10.11.json')))
    if receipt:
        for n,q in receipt['products'].items():
            v=q['total']
            assert q['pairs']==sum(v[16:20])==150 and v[0]+v[2]==49
            record(n,'val','micro',v,D/'open150/complete.json',q)
    # The CSV values and the authoritative 25-vector agree for every selected fold.
    known={}
    for row in records:
        if row['split']=='val':continue
        known[row['method'],row['split'],str(row['fold']),row['level']]=row
    with (O/'open44/open-counts.csv').open(encoding='utf-8-sig',newline='') as fp:
        for line in csv.DictReader(fp):
            if line['method'] not in NAMES:continue
            key=line['method'],line['scheme']+'.'+line['part'],line['fold'],line['level']
            rr=known.pop(key)
            assert all(line[k]==str(rr[k]) for k in ('TP','FP','FN','TN','outside','precision','recall','f1','fpr'))
    assert not known
    out=O/name
    out.mkdir()
    written={}
    for file,values in [('raw.csv',records),('metrics.csv',events),('summary.csv',summary),('type.csv',types)]:
        if values:written[file]=output(out/file,table(values))
    for k,h in used.items():assert sha(BASE/k)==h
    for k,h in written.items():assert sha(out/k)==h
    state=dict(utc=now(),methods=NAMES,base_method=main,before_lock=token is None,protocol_version='1.0.0',
        release=token,validations=len(receipt['products']) if receipt else 0,files=written,inputs=used,closed_run=False,
        entries=len(summary),tests=len(events),levels=len(records),type_summaries=len(types))
    final=output(out/'proof.json',serialize(state))
    print(name,final,len(summary),len(events),len(records),len(types))
if __name__=='__main__':run(*sys.argv[1:])
