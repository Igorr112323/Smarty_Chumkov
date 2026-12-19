"""Calibrate on C, choose on val, export the decision, only then score one OOF pass."""
import gzip,json,argparse,hashlib
from pathlib import Path
from collections import defaultdict
from tools.claim_evaluate import select,data,folds
from tools.decision_trace import caches,coords,assign
from tools.recovery_study import views
from tools.mass_meter import read,save,tally,acceptable,delta,audit,verify,BASE
from spanver.claim_decision import vote
from spanver.mass_policy import integrate,locked,scored

def lockpath(stage):
    return Path(f'tools/mass_lock_{stage}.json')

def fresh_votes(k,a,aux,rows,tables,tag,old):
    files=BASE/f'mass-bag-{k}.json.gz'
    model=json.loads(gzip.decompress(files.read_bytes()))
    assert model['sha256']==read(BASE/'mass-approved.json')['sha256']
    ids=[r['pair_id'] for r in map(json.loads,(BASE/'mass-train.jsonl').read_text('utf8').splitlines())]
    assert model['training']==[rows[i]['pair_id'] for i in a+aux]+ids
    out=[]
    for d in old:
        i=d['i']
        r=rows[i]
        out.append(vote(r['model_output'],r['document_text'],tables[i],model['states']))
    return out

def blocks(rows,tables,mode,need):
    for k,a,c,t,aux in folds(rows):
        parts=[]
        for tag,ix in ([('c',c),('v',list(range(551,701)))] if mode=='val' else [('t',t)]):
            old=views(k,tag)
            assert [d['i'] for d in old]==ix
            path=BASE/f'mass-votes-{k}-{tag}.gz'
            if not need:
                fresh=[None]*len(old)
            elif path.exists():
                rec=json.loads(gzip.decompress(path.read_bytes()))
                assert rec['sha']==read(BASE/'mass-approved.json')['sha256'] and rec['ids']==ix
                fresh=rec['values']
            else:
                fresh=fresh_votes(k,a,aux,rows,tables,tag,old)
                payload=dict(sha=read(BASE/'mass-approved.json')['sha256'],ids=ix,values=fresh)
                path.write_bytes(gzip.compress(json.dumps(payload).encode(),mtime=0))
            parts.append((tag,ix,old,fresh))
        yield k,parts

def merged(rows,tables,part,weight):
    tag,ix,old,fresh=part
    return [integrate(rows[i]['model_output'],tables[i],d,new,weight)
            for i,d,new in zip(ix,old,fresh,strict=True)]

def calibration(rows,ids,ds):
    return select(rows,ids,list(map(scored,ds)),.25,.28,.35)[0]

def augmented(rows,tables,mode):
    configs={f'data-{w}':dict(stage=int(w>0),weight=w,cuts=[]) for w in (0.,.25,.5,.75,1.)}
    runs=defaultdict(list)
    for k,(c,v) in blocks(rows,tables,mode,True):
        for name,cfg in configs.items():
            cut=calibration(rows,c[1],merged(rows,tables,c,cfg['weight']))
            cfg['cuts'].append(cut)
            decisions=merged(rows,tables,v,cfg['weight'])
            runs[name].extend((k,d['i'],locked(d,cut)) for d in decisions)
        print('val',k,flush=True)
    return configs,runs,'data-0.0'

def describe(rows,stage,configs,runs,parent):
    measure=tally(rows)
    before,old=measure(runs[parent])
    book={}
    for key,p in runs.items():
        assert len(p)==750 and {(k,i) for k,i,_ in p}=={(k,i) for k in range(5) for i in range(551,701)}
        after,new=measure(p)
        ok=acceptable(after)
        if stage==2 and key!=parent:
            ok=ok and after['density']['pred']>before['density']['pred'] and after['density']['multi']>before['density']['multi']
        book[key]=dict(micro=after,vs_parent=delta(before,old,after,new),eligible=ok,config=configs[key])
    valid=[key for key,x in book.items() if key!=parent and x['eligible']]
    if not valid:
        raise ValueError('no feasible treatment on val')
    def score(key):
        m=book[key]['micro']
        return m['span']['F1'],-m['token']['FPR'],-m['candidate']['FPR']
    winner=max(valid,key=score)
    retain=winner if not book[parent]['eligible'] or score(winner)>score(parent) else parent
    cfg=dict(stage=stage,calibration='C',selection='val x 5 micro',parent=configs[parent],
             chosen=configs[winner],retained=configs[retain],
             name=winner,parent_name=parent,retained_name=retain,validation=book[winner]['micro'],
             training_sha=read(BASE/'mass-approved.json')['sha256'])
    save(BASE/f'mass-val-{stage}.json',book,True)
    save(lockpath(stage),cfg)
    print(parent,before['span'],flush=True)
    print(winner,book[winner]['micro'],book[winner]['vs_parent'],'retain',retain,flush=True)

def signals(k,tag,ix):
    block=json.loads(gzip.decompress((BASE/f'mass-signals-{k}-{tag}.gz').read_bytes()))
    assert [r[0] for r in block]==ix
    return [r[1:] for r in block]

def dev(rows,tables,stage):
    if stage==1:
        return describe(rows,stage,*augmented(rows,tables,'val'))
    from tools.mass_options import options
    parent=read(lockpath(stage-1))['retained']
    describe(rows,stage,*options(stage,parent,rows,tables))

def infer(a,tab,d,sig,cfg,k):
    base=locked(d,cfg['cuts'][k])
    if cfg['stage']<2:
        return base
    from spanver.mass_policy import deploy
    return deploy(a,tab,d,sig,base,cfg,k)

def final(rows,tables,stage):
    history=read(BASE/'mass-coords-1.json') if stage>1 else {}
    output=BASE/f'mass-final-{stage}.json'
    if output.exists():
        raise FileExistsError('one pass per stage')
    lock=read(lockpath(stage))
    assert lock['stage']==stage and lock['training_sha']==read(BASE/'mass-approved.json')['sha256']
    parent,chosen=lock['parent'],lock['chosen']
    records={}
    current,previous,control=[],[],[]
    for k,(t,) in blocks(rows,tables,'test',any(z['weight'] for z in (parent,chosen))):
        sig=signals(k,'t',t[1]) if stage>1 else [None]*len(t[1])
        assert len(t[1])==len(set(t[1]))
        for i,d,f,x in zip(t[1],t[2],t[3],sig,strict=True):
            a,tab=rows[i]['model_output'],tables[i]
            def apply(z):
                view=integrate(a,tab,d,f,z['weight'])
                return infer(a,tab,view,x,z,k)
            if stage==1:
                ctrl=apply(parent)
            else:
                ctrl=[dict(start=l,end=r) for l,r in history[str(i)]['control']]
            prev=apply(parent)
            pred=apply(chosen)
            assert str(i) not in records
            records[str(i)]=dict(fold=k,coords=list(map(coords,pred)),control=list(map(coords,ctrl)),
                                matches=sorted(assign(pred,rows[i]['spans'])))
            current.append((k,i,pred))
            previous.append((k,i,prev))
            control.append((k,i,ctrl))
        print('T',k,flush=True)
    measure=tally(rows)
    first,ref=measure(control)
    prev,old=measure(previous)
    after,new=measure(current)
    assert first['span']['TP']==63 and first['span']['FP']==99 and first['token']['FP']==4089
    assert after['density']['gold']==213
    if parent['stage']:
        assert prev==read(BASE/f"mass-final-{parent['stage']}.json")['micro']
    byfold=verify(rows,records,after)
    report=dict(stage=stage,lock_sha=hashlib.sha256(lockpath(stage).read_text('utf8').encode()).hexdigest(),
                chosen=lock['name'],parent=parent,baseline=first,before=prev,micro=after,
                vs_parent=delta(prev,old,after,new),vs_baseline=delta(first,ref,after,new),
                order='span TP FP FN, token / answer / fixed candidate TP FP FN TN',
                folds=byfold,verified=True,audit=audit(rows,records))
    save(BASE/f'mass-coords-{stage}.json',records,True)
    save(output,report)
    print(after,report['vs_parent'],flush=True)

if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('stage',type=int,choices=(1,2,3))
    args.add_argument('--final',action='store_true')
    a=args.parse_args()
    rows=data()
    tables=caches(rows)
    if a.final:
        final(rows,tables,a.stage)
    else:
        dev(rows,tables,a.stage)
