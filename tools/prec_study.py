"""A, C and external val only for choice. Locked P11 pass exports all comparisons."""
from pathlib import Path
from collections import Counter
import argparse,csv,hashlib,json
import numpy as np
from tools.mass_meter import tally,delta,verify,read,save,acceptable,audit,BASE
from tools.mass_study import views,signals,folds,caches,data
from tools.prec_fit import features,CONFIG
from tools.decision_trace import assign,coords
from spanver.prec_policy import raw,original,score,choose,bounds
LOCK=Path('tools/prec_lock.json')
BASELINE=read(Path('tools/mass_lock_2.json'))['chosen']

def context(rows,part):
    tables=caches(rows)
    x=features('main')
    out=[]
    for k,a,c,t,aux in folds(rows):
        seq=dict(c=c,t=t,v=list(range(551,701)))[part]
        records=views(k,part)
        assert seq==[v['i'] for v in records]
        scores={}
        for name in CONFIG:
            with np.load(BASE/f'prec-prob-{k}-{name}.npz',allow_pickle=False) as f:
                assert all(f[n].tolist()==v for n,v in [('fit',a),('cal',c),('outer',t),('aux',aux)])
                scores[name]=f['score']
        for i,d,sig in zip(seq,records,signals(k,part,seq),strict=True):
            answer=rows[i]['model_output']
            tab=tables[i]
            base=original(answer,tab,d,sig,BASELINE,k)
            view=raw(answer,tab,d,sig,base)
            mask=np.where(x['idx']==i)[0]
            assert x['coords'][mask].tolist()==[[z['l'],z['h']] for z in view['raw']]
            probs={n:s[mask].tolist() for n,s in scores.items()}
            assert all(all(0<=v<=1 for v in u) for u in probs.values())
            out.append((k,i,view,probs))
    return out

def decisions(matrix,name):
    return [(k,i,ctx,score(ctx,probs[name])) for k,i,ctx,probs in matrix]

def predict(prep,rule):
    return [(k,i,choose(z,c,rule)) for k,i,z,c in prep]

def settings():
    for mode in ('bound','snap','extend','narrow'):
        for margin in (0.,.035,.09,.16):
            for anchor in (0.,.08):
                yield dict(method=mode,t=margin,anchor=anchor)
    for mode in ('weak','gate','quorum','strict','dual','propose'):
        for n in (2,3):
            for j in range(26,76,4):
                yield dict(method=mode,t=j/100,quorum=n)
    for mode in ('rerank','precision','width'):
        for m in (.0,.5,1.):
            for j in range(29,72,3):
                yield dict(method=mode,t=j/100,mix=m)

def utility(v):
    m=v['micro']
    # Maximize pooled val F1 with fewer FP as the first tie-break.
    return m['span']['F1'],-m['span']['FP'],-m['token']['FPR']

def val(rows):
    mx=context(rows,'v')
    meter=tally(rows)
    baseline=[(k,i,c['base']) for k,i,c,v in mx]
    ref,hits=meter(baseline)
    log=[]
    plans={}
    def trial(name,prep,rule):
        run=predict(prep,rule)
        m,new=meter(run)
        entry=dict(name=name,config=rule,micro=m,eligible=acceptable(m),change=delta(ref,hits,m,new))
        log.append(entry)
        return entry
    learn=decisions(mx,'original')
    # Same decoder and same numerical cut for the source ablations.
    orig=[trial('original',learn,dict(method='source',t=t/100)) for t in range(20,63,3)]
    control=max((v for v in orig if v['eligible'] and v['change']!=dict(recovered=0,lost=0,FP_delta=0,token_FP_delta=0)),key=utility)
    basis={}
    for name in CONFIG:
        op=control['config']
        z=trial(name,decisions(mx,name),op)
        basis[name]=z
        plans[name]=dict(head=name,rule=op)
        print('head',name,round(utility(z)[0],4),flush=True)
    preferred=max((k for k,v in basis.items() if v['eligible']),key=lambda k:utility(basis[k]))
    tests={}
    # Alternative operating policies use the val-selected head or all sources.
    for head in dict.fromkeys([preferred,'complete']):
        value=decisions(mx,head)
        for setting in settings():
            z=trial(head,value,setting)
            family=setting['method']
            if z['eligible'] and (family not in tests or utility(z)>utility(tests[family])):
                tests[family]=z
    winners=dict(basis)
    for name,v in tests.items():
        plans[name]=dict(head=v['name'],rule=v['config'])
        winners[name]=v
    pick=max((k for k,v in winners.items() if v['eligible']),key=lambda k:utility(winners[k]))
    if utility(winners[pick])[0]<=ref['span']['F1']:
        pick='baseline'
    summary=dict(baseline=ref,plans=plans,validation=winners,chosen=pick,primary_head=preferred)
    save(LOCK,summary)
    with (BASE/'prec-val.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f)
        w.writerow(['head','policy','eligible','span_tp','fp','fn','tok_tp','fp','fn','tn',
                    'ans_tp','fp','fn','tn','candidate_tp','fp','fn','tn','outside','regained','lost'])
        for z in log:
            m=z['micro']
            w.writerow([z['name'],json.dumps(z['config'],sort_keys=True),int(z['eligible'])]+
                [m[b][v] for b in ('span','token','answer','candidate') for v in ('TP','FP','FN','TN') if m[b][v] is not None]
                +[m['candidate']['outside'],z['change']['recovered'],z['change']['lost']])
    print('chosen',pick,plans.get(pick),flush=True)

def transition(rows,base,run):
    stages=dict(risk=0,gate=0,alternative=0)
    for (k,i,v,p),(kk,ii,pred) in zip(base,run,strict=True):
        assert (k,i)==(kk,ii)
        before=assign(v['base'],rows[i]['spans'])
        after=assign(pred,rows[i]['spans'])
        for j in range(len(rows[i]['spans'])):
            if j in after:
                continue
            if j in before:
                stages['lost']=stages.get('lost',0)+1
            elif v['has'] and not v['base']:
                stages['gate']+=1
            elif not v['base']:
                stages['risk']+=1
            else:
                stages['alternative']+=1
    return stages

def cleanout(rows,mx,plans,apply,lock,out):
    if (BASE/f'{out}-final.json').exists():
        raise FileExistsError('archive previous run before repeating')
    meter=tally(rows)
    ref,hits=meter([(k,i,c['base']) for k,i,c,v in mx])
    assert ref==read(BASE/'mass-final-2.json')['micro']
    summary={}
    coordinates={}
    for name,rule in plans.items():
        run=apply(rule)
        m,new=meter(run)
        records={str(i):dict(fold=k,coords=list(map(coords,p)),matches=sorted(assign(p,rows[i]['spans']))) for k,i,p in run}
        byfold=verify(rows,records,m)
        changes=delta(ref,hits,m,new)
        groups=audit(rows,records)
        report=dict(micro=m,folds=byfold,change=changes,breakdown=groups,remaining=transition(rows,mx,run))
        if 'original' in summary and name in CONFIG:
            report['vs_original']=delta(summary['original']['micro'],control,m,new)
        if name=='original':
            control=new
        summary[name]=report
        coordinates[name]=[records[str(i)]['coords'] for i in range(551)]
        print(name,m['span']['TP'],m['span']['FP'],round(m['span']['F1'],4),round(m['token']['FPR'],4),flush=True)
    save(BASE/f'{out}-coords.json',coordinates,True)
    save(BASE/f'{out}-final.json',dict(baseline=ref,method_order='span TP FP FN, token answer candidate TP FP FN TN',
         lock_hash=hashlib.sha256(lock.read_text('utf8').encode()).hexdigest(),results=summary))

def final(rows):
    plans=read(LOCK)['plans']
    mx=context(rows,'t')
    cache={}
    def apply(setting):
        name=setting['head']
        if name not in cache:
            cache[name]=decisions(mx,name)
        return predict(cache[name],setting['rule'])
    cleanout(rows,mx,plans,apply,LOCK,'prec')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--final',action='store_true')
    arg=p.parse_args()
    (final if arg.final else val)(data())
