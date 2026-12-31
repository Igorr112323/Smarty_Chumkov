"""Preregistered analysis. C only until a sealed decision exists."""
from control66 import *
CORE='8997dfcb44a344a3ebeac154a39b6614d065ff9ebc0f9ce18ee4a9965cd22d5d'
MATRIX='152d8cbaa922488999b996bf1ffd9028f0b72c5f30c749a6b719ccf4a690a24d'
pin(R/'learn66.py',CORE);pin(R/'matrix66.py',MATRIX)
from matrix66 import *
def setup():
    return dict(plan=PLAN,core=CORE,matrix=MATRIX,source=PREV,origin=BASESHA,
        driver=sha(Path(__file__)),literal=RULE,cache=CACHE,inference=LOCAL,reference=REFMOD,
        controller=sha(R/'control66.py'),protocol_version='1.0.0',scheme=list(SC),
        grid_sha256=H(encode(MENU)),pools=H(encode(POOLS)),positions=len(MENU))
def ensure(p,x):
    raw=encode(x)+b'\n'
    if p.exists():return sha(pin(p,H(raw)))
    return save(p,raw)
def register(mini,mnli,ver):
    assert not(L/'begin.json').exists()
    assert not(L/'decision.json').exists()
    marks=dict(mini=mini,mnli=mnli)
    for tag,z in marks.items():pin(OUT/('features-'+tag+'.json'),z)
    assert read(rb.REF/'C/complete.json',ver)['setup']==rb.snapshot('C','C')
    menu=ensure(L/'menu.json',dict(parameters=MENU,pools=POOLS))
    reg=seal(L/'begin.json',dict(utc=now(),setup=setup(),marks=marks,reference=ver,menu=menu))
    print('Registered',reg)
def start(begin):
    r=read(L/'begin.json',begin)
    assert r['setup']==setup()and encode(read(L/'menu.json',r['menu']))==encode(dict(parameters=MENU,pools=POOLS))
    assert read(rb.REF/'C/complete.json',r['reference'])['setup']==rb.snapshot('C','C')
    g,trainrows,folds,groups,reg=source()
    pairs=features(g,r['marks'])
    return r,g,folds,groups,pairs,reg
def fit(g,folds,groups,pairs,begin,s,k):
    ids,manifest=prepare(g,folds,groups,s,k)
    key=safe_idx(s,k)
    fitted,audit=train(g,pairs,ids)
    refs={name:H(encode(weights))for name,weights in fitted.items()}
    obj=dict(begin=begin,plan=PLAN,split=manifest,trained=audit,sha256=refs,heads=fitted)
    sig=ensure(L/'weights'/(key+'.json'),obj)
    print('Fit',key,sig,now(),flush=True)
    return fitted,sig
def load(dec):
    weights={}
    for s in SC:
        for k in range(5):
            key=safe_idx(s,k)
            obj=read(L/'weights'/(key+'.json'),dec['weights'][key])
            assert obj['begin']==dec['begin']and obj['plan']==PLAN and obj['split']['s']==s and obj['split']['k']==k
            assert obj['sha256']=={n:H(encode(v))for n,v in obj['heads'].items()}
            weights[key]=obj['heads']
    return weights
def run_c(begin):
    assert not(L/'decision.json').exists()
    r,g,folds,groups,pairs,reg=start(begin)
    weight,receipts,grids,counts,orig,paths={},{},{},{},{},{}
    for s in SC:
        orig[s]=rb.restore('C','C',r['reference'],g,folds,s)
        for k in range(5):
            key=safe_idx(s,k)
            weight[key],receipts[key]=fit(g,folds,groups,pairs,begin,s,k)
        matrix,counts[s]=grid(g,pairs,orig[s],weight,folds,s)
        grids[s]=matrix
        raw=matrix.astype('<i4').tobytes('C');path=L/('counts-C-'+s+'.i4')
        paths[s]=sha(pin(path,H(raw)))if path.exists()else save(path,raw)
        print('C grid saved',s,now(),flush=True)
    ranked,fixed,nested=choose(grids)
    rank=ensure(L/'ranking.json',dict(ordered=ranked,begin=begin))
    dec=dict(begin=begin,setup=setup(),schemes=reg['schemes'],fixed=fixed,nested=nested,parameters={n:MENU[j]for n,j in fixed.items()},
       rank=rank,grids=paths,count=counts,weights=receipts,no_T_used=True,feature_receipts=r['marks'],reference=r['reference'])
    assert encode(load(dec))==encode(weight)
    summaries={}
    for s in SC:
        stats,verified,_=apply_cases(dec,g,pairs,orig[s],weight,folds,s,'C',grids[s])
        summaries[s]=dict(reports=stats,portable_checked=verified)
    dec['C']=ensure(L/'C.json',summaries)
    dec['utc']=now()
    print('Frozen',seal(L/'decision.json',dec),'registered portable',fixed['portable'],'all',fixed['all'],flush=True)
def locked(sig):
    dec=read(L/'decision.json',sig)
    assert dec['setup']==setup() and dec['no_T_used'] and dec['schemes']==init.registered()['schemes']
    evidence=read(L/'C.json',dec['C'])
    assert set(evidence)==set(SC)
    ar={}
    for s in SC:
        raw=pin(L/('counts-C-'+s+'.i4'),dec['grids'][s]).read_bytes()
        ar[s]=np.frombuffer(raw,dtype='<i4').reshape(5,N,25)
    ranks,fixed,nested=choose(ar)
    assert fixed==dec['fixed']and nested==dec['nested']
    assert read(L/'ranking.json',dec['rank'])==dict(ordered=ranks,begin=dec['begin'])
    return dec
def run_t(sig,old):
    assert not(L/'complete.json').exists()
    dec=locked(sig)
    assert read(rb.REF/'T/complete.json',old)['setup']==rb.snapshot('T',sig)
    r,g,folds,groups,pairs,reg=start(dec['begin'])
    weights=load(dec)
    if not(L/'start-T.json').exists():
        seal(L/'start-T.json',dict(utc=now(),decision=sig,program=setup(),control=old))
    mark=read(L/'start-T.json')
    assert mark['decision']==sig and mark['control']==old and mark['program']==setup()
    totals={};paths={};ci={}
    for s in SC:
        orig=rb.restore('T',sig,old,g,folds,s)
        stats,verified,values=apply_cases(dec,g,pairs,orig,weights,folds,s,'T',matrices=True)
        totals[s]=dict(reports=stats,portable_checked=verified)
        paths[s]=ensure(L/(s+'-T.json'),totals[s])
        print('T verified',s,paths[s],now(),flush=True)
        for base in ('rule53','rule53-vessel-2'):
            tag=s+'-'+base
            interval=intervals(values,groups,base)
            assert interval['totals']=={name:st['total']for name,st in stats.items()}
            ci[tag]=ensure(L/'uncertainty'/(tag+'.json'),interval)
            print('Intervals',tag,ci[tag],now(),flush=True)
    report=dict(protocol_version='1.0.0',utc=now(),plan=PLAN,sources=setup(),begin=dec['begin'],start=sha(L/'start-T.json'),
       freeze=sig,reference_C=dec['reference'],reference_T=old,reports=paths,intervals=ci,
       train=reg['training'],schemes=reg['schemes'],components=len(groups),pairs=len(g),evaluated_T=True,
       val=False,test=False,M7=False,M8=False)
    print('T sealed',seal(L/'complete.json',report))
def full(sig,receipt):
    dec=locked(sig)
    assert read(L/'complete.json',receipt)['freeze']==sig
    r,g,folds,groups,pairs,reg=start(dec['begin'])
    models,proof=fit(g,folds,groups,pairs,dec['begin'],'full',0)
    chosen=MENU[dec['fixed']['portable']]
    ch,l=chosen[:2];small=models[model_key(ch,l)]if ch!='base'else None
    payload=ensure(L/'portable.json',dict(choice=chosen,heads=small))
    full=ensure(L/'full.json',dict(decision=sig,study=receipt,portable=payload,weights=proof,choice=chosen,program=setup()))
    print('Full',full,'selection',chosen,'payload',payload)
if __name__=='__main__':
    mode,*args=sys.argv[1:]
    {'register':register,'train':run_c,'frozen':run_t,'full':full}[mode](*args)
