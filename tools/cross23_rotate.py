"""Independent repeat with frozen A fits and C/T exchanged. Nothing trains on its own target."""
from pathlib import Path
import sys,json,copy
from spanver.v7_inputs import components
from tools.swap_audit import load,read,rows,OUT
from tools.pivot_prepare import cache,store,dump
from tools.pivot_runtime import books
from tools.swap_eval import Meter,lockfile
from tools.swap_curve import steps
from tools.swap_budget import suggest
from tools.mass_study import signals,calibration,views
from tools.mass_options import floor
from tools.decision_trace import caches
from tools.prec_second import calibration as recalibrate,suggestions
from tools.pivot_rescue import train
from spanver.mass_policy import locked,shortlist
from spanver.prec_policy import original,raw,score
from spanver.swap_policy import table,endpoint,details,options
from spanver.swap_guard import decorate
from spanver.pivot_base import describe
from spanver.pivot_frame import signal,value
from spanver.pivot_rescue import feature,restoration
from spanver.pivot_runtime import Example
from spanver.pivot_fact import detect
from spanver.pivot_pool import panels,vote

FAMILIES=('local','rank','rescue','transfer','style','geometry','blend','retain','target','cost','trim','conf','syntax','pool')
UPSTREAM={'rescue':['strict','safe','overall','zero','learn-standard','fixed-weak-missed'],
          'style':['strict','both','balance','partial','explain','novel']}
def mass(k,tag,ds,ts,check):
    v=views(k,tag);idx=[r['i'] for r in v]
    cfg=read(Path('tools/mass_lock_2.json'))['chosen']
    assert not cfg['weight']
    cut=calibration(ds,idx,v)
    base=[locked(r,cut) for r in v]
    extra=[shortlist(ds[i]['model_output'],ts[i],r,s,p,cfg['mode']) for i,r,s,p in zip(idx,v,signals(k,tag,idx),base)]
    floor2=floor(ds,idx,base,extra,cfg['extra'])
    if check:assert [cut,floor2]==[cfg['cuts'][k],cfg['floors'][k]],(k,cut,floor2)
    cfg['cuts'][k]=cut;cfg['floors'][k]=floor2
    return cfg

def reconstruct(ds,seq,k,tag,ts,cfg,check):
    # Cached p and posteriors u/v are functions of A alone. Discard cached cut and decisions.
    vv=views(k,tag);idx=[r['i'] for r in vv]
    out=[]
    for r,s,(f,i,old,p,u,v,*_) in zip(vv,signals(k,tag,idx),seq,strict=True):
        assert i==r['i'] and k==f
        a=ds[i]['model_output']
        base=original(a,ts[i],r,s,cfg,k)
        z=raw(a,ts[i],r,s,base)
        if check:assert json.dumps(z,sort_keys=True)==json.dumps(old,sort_keys=True),(i,'mass')
        out.append((i,z,p,u,v))
    return out

def candidates(ds,k,raws,cut):
    out=[]
    for i,z,p,u,v in raws:
        c=table(z,p,u,v,cut)
        first,second=[endpoint(z,c,j) for j in (0,1)]
        details(z,c)
        o=options(z,c,first)
        decorate(ds[i]['model_output'],c)
        out.append((k,i,z,c,cut,first,second,o))
    return out

def prepare(ds,split,cal,to,check):
    ts=caches(ds);m=Meter(ds)
    blocks={tag:load(tag) for tag in (cal,to)}
    nli=[json.loads(row)[1] for row in (OUT/'prec-nli.jsonl').read_text('utf8').splitlines()]
    budget={n:r['cfg'] for n,r in read(lockfile('budget'))['validation'].items()}
    layout=read(lockfile('cover'))['validation']['unanimous']['cfg']
    ctrl=read(Path('tools/prec_second_lock.json'))['plans']['cheap-0']
    seq={cal:[],to:[]};log=[]
    for k,fold in enumerate(split):
        cfg=mass(k,cal,ds,ts,check)
        entries={tag:reconstruct(ds,[r for r in blocks[tag] if r[0]==k],k,tag,ts,cfg,check) for tag in seq}
        for tag in seq:assert [v[0] for v in entries[tag]]==fold[tag]
        group=[(i,z,{'tydi':score(z,p['tydi'])},[u,v]) for i,z,p,u,v in entries[cal]]
        cut=recalibrate(ds,group,suggestions(group,ctrl),ctrl,[.345])[0]
        if check:assert abs(cut-ctrl['cuts'][k])<1e-10
        bags={tag:candidates(ds,k,entries[tag],cut) for tag in seq}
        block=bags[cal];ref=m.measure(block,[b[5] for b in block])[0]
        for key in ('clean','unanimous','limited','priority','evidence','corroborate','two_pass'):
            b=budget[key];rule=b['rule'];ratio=b['ratio']
            curve=steps(m,block,suggest(block,b['method'],b['w']))
            ok=[t for t,v in curve if v['token_fpr']<=b['token'] and v['answer_fpr']<=.38 and
                 (rule!='count' or v['P']<=ref['P']*ratio) and (rule!='fp' or v['raw'][1]<=ref['raw'][1]*ratio)]
            q=ok[-1] if ok else 10.
            if check:assert abs(q-b['cuts'][k])<1e-10,(k,key,q,b['cuts'][k])
            b['cuts'][k]=q
        log.append(dict(k=k,mass=cfg['cuts'][k],floor=cfg['floors'][k],cheap=cut,budget=budget['unanimous']['cuts'][k]))
        for tag,bag in bags.items():
            for _,i,z,c,_,first,_,opts in bag:
                r=ds[i]
                v=describe(r['model_output'],r['document_text'],c,z,first,opts,nli[i],budget,layout,k)
                seq[tag].append([k,i,v])
        print('upstream',k,check,flush=True)
    if check:
        for tag in seq:assert json.dumps(seq[tag],sort_keys=True)==json.dumps(cache(tag),sort_keys=True),tag
    return seq,log

def calibrate(ds,cal,raw,features,rules,check):
    m=Meter(ds)
    scores=cache('scores-'+cal)
    style=cache('style-'+cal)
    bins=[(k,i,p,*features[i]) for k,i,p in raw]
    ff=[feature(p,x,w,s) for (_,i,p,x,w),s in zip(bins,scores['extra'])]
    models=train(m,bins,ff)
    for k in range(5):
        ids=[j for j,b in enumerate(bins) if b[0]==k]
        seq=[(*bins[j],list(map(tuple,bins[j][2]['base']))) for j in ids]
        ref=m.measure(seq,[b[5] for b in seq])[0]
        for family,keys in UPSTREAM.items():
            for key in keys:
                cfg=rules[family][key];cap=cfg['cap']
                scoreset=[]
                for j in ids:
                    _,_,p,x,_=bins[j]
                    if family=='style':
                        v=signal(x,p,scores['all'][j],style[j],cfg['mode'])
                        z=value(p,v,cfg['rate'],cfg['side'])
                    else:z=restoration(p,ff[j],models[k],cfg['mode'])
                    scoreset.append((z,tuple(p['chosen'])) if z is not None else None)
                good=[t for t,d in steps(m,seq,scoreset) if d['token_fpr']<=.35 and d['answer_fpr']<=.40
                      and (cap!='fp' or d['raw'][1]<=ref['raw'][1])
                      and (cap!='slack' or d['P']<=ref['P']*1.1)
                      and (cap not in ('count','same') or d['P']<=ref['P'])]
                cut=0. if cap=='zero' else good[-1] if good else 10.
                if check:assert abs(cut-cfg['cuts'][k])<1.e-10,(family,key,k,cut,cfg['cuts'][k])
                cfg['cuts'][k]=cut
    return models

def examples(ds,tag,raw,features,rules,models):
    stats={**cache('scores-'+tag),**cache('transfer-'+tag)}
    sources=zip(raw,cache('style-'+tag),cache('regions-'+tag),cache('target-'+tag),strict=True)
    for j,((k,i,p),sty,geo,regions) in enumerate(sources):
        x,w=features[i]
        ss={key:dict(v[j]) for key,v in stats.items()}
        if not w:
            for v in ss.values():v['region']=p['chosen']
        a,d=ds[i]['model_output'],ds[i]['document_text']
        e=Example(a,p,x,w,ss,sty,rules,models,k,geo)
        yield k,i,e,regions,detect(a,d)

def run(check):
    ds=rows();ref=read(OUT/'22-split.json')
    cal,to=('c','t') if check else ('t','c')
    links=components(ds[:551])
    for g in links:
        for tag in ('train','c','t'):
            assert sum(set(g).issubset(f[tag]) for f in ref)==(3 if tag=='train' else 1)
    for j,b in enumerate(ref):
        assert sorted(b['train']+b['c']+b['t'])==list(range(551))
        assert b['c']==ref[(j+1)%5]['t']
    raw,log=prepare(ds,ref,cal,to,check)
    rules=books(FAMILIES);features=cache('features')
    heads=calibrate(ds,cal,raw[cal],features,rules,check)
    preds={name:[None]*551 for name in ('baseline','safe','robust')}
    for k,i,e,rr,f in examples(ds,to,raw[to],features,rules,heads):
        pan=panels(e,rr,f)
        preds['baseline'][i]=e.p['base']
        for n in ('safe','robust'):
            preds[n][i]=vote(pan,f,rules['pool'][n])
    if check:
        oracle=read(OUT/'22-pool-coords.json')
        oracle['baseline']=read(OUT/'21-cover-coords.json')['unanimous']
        for key in preds:
            assert json.loads(json.dumps(preds[key]))==oracle[key],key
        print('original matched exactly',flush=True)
        return
    store('repeat23-points',raw[to])
    dump(OUT/'23-heads.json',heads)
    dump(OUT/'23-cuts.json',{fam:{key:rules[fam][key]['cuts'] for key in keys} for fam,keys in UPSTREAM.items()})
    dump(OUT/'23-rotated-coords.json',preds)
    result={}
    for key,pp in preds.items():
        bags=[(k,i) for k,i,p in raw[to]]
        result[key]=Meter(ds).measure(bags,[pp[i] for k,i in bags],True)[0]
        print(key,result[key]['raw'],result[key]['span'],result[key]['valid'],flush=True)
    dump(OUT/'23-repeat.json',dict(calibration=log,results=result))
if __name__=='__main__':run('--original' in sys.argv)
