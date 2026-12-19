"""Val-only trade-off after new evidence features. No T sweep, no external labels in scoring."""
import sys,csv,gzip
from tools.pivot_runtime import inputs
from tools.pivot_lab import best,freeze,finish,evaluate,OUT
from tools.swap_curve import steps,HEAD,numbers
from spanver.pivot_blend import estimates,interval,apply
from spanver.pivot_fact import detect
def run(outer):
    m,bags,ref,seq=inputs('t' if outer else 'v',True)
    slots=[detect(e.a,m.rows[b[1]]['document_text']) for e,b in zip(seq,bags)]
    z=[estimates(e) for e in seq]
    positions={}
    for edge in ['base','local-overall','local-fixed-phrase','local-fixed-mixed','local-fixed-lm','soft0','soft2','broad0','broad2']:
        positions[edge]=[interval(e,edge) for e in seq]
    def predict(cfg):
        return [apply(e,cfg,force) for e,force in zip(seq,slots)]
    if outer:return finish('blend',m,bags,ref,predict)
    plans={};trials=0
    bb=[(*b,list(map(tuple,b[2]['base']))) for b in bags]
    mc,cb,rc,ec=inputs('c')
    cz=[estimates(e) for e in ec]
    groups=[[j for j,b in enumerate(cb) if b[0]==k] for k in range(5)]
    cal=[[(*cb[j],list(map(tuple,cb[j][2]['base']))) for j in ix] for ix in groups]
    references=[mc.measure(seq,[q[5] for q in seq])[0] for seq in cal]
    def register(v,cfg,group):
        nonlocal trials
        trials+=1
        if not v['valid']:return
        tags=['overall',group,cfg['method']]
        if v['P']==ref[0]['P']:tags+=['same']
        if v['raw'][0]>ref[0]['raw'][0] and v['raw'][1]<=ref[0]['raw'][1]:
            tags+=['strict','strict-'+group]
            if v['token']>=ref[0]['token']-.005:tags+=['stable']
            if v['token']>=.53:tags+=['protected']
        best(plans,tags,v,cfg)
    with gzip.open(OUT/'22-val-curve.csv.gz','wt',encoding='utf8',newline='') as fp:
        w=csv.writer(fp,lineterminator='\n');w.writerow(HEAD)
        for mode in next(v for v in z if v):
            tables=[list(steps(mc,seq,[None if not cz[j] else (cz[j][mode],tuple(cb[j][2]['chosen'])) for j in ix])) for ix,seq in zip(groups,cal)]
            calsets=[]
            for cap in ('fp','count','slack'):
                cuts=[]
                for table,rr in zip(tables,references):
                    allowed=[cut for cut,d in table if d['token_fpr']<=.35 and d['answer_fpr']<=.40 and
                       (d['raw'][1]<=rr['raw'][1] if cap=='fp' else d['P']<=rr['P']*(1.12 if cap=='slack' else 1.))]
                    cuts.append(allowed[-1] if allowed else 10.)
                calsets.append((cap,cuts))
            for edge,coords in positions.items():
                offers=[(s[mode],tuple(p[0])) if s else None for p,s in zip(coords,z)]
                for cut,d in steps(m,bb,offers):
                    w.writerow(numbers(mode+'/'+edge,'',cut,d))
                    register(d,dict(method=mode,edge=edge,cuts=[cut]*5,cap='val',fact=False),'val')
                for cap,cuts in calsets+[('zero',[0.]*5)]:
                    out=[p if not s or s[mode]>=cuts[b[0]] else [] for p,s,b in zip(coords,z,bags)]
                    d=m.measure(bags,out)[0]
                    register(d,dict(method=mode,edge=edge,cuts=cuts,cap=cap,fact=False),cap)
    for key,v in list(plans.items()):
        cfg=v['cfg']
        d=evaluate(m,bags,ref,predict(cfg))
        assert d['raw']==v['raw']
        plans[key]=dict(d,cfg=cfg)
    for key in ('strict','stable','protected','overall','same','strict-fp','strict-count','strict-zero'):
        if key in plans:
            cfg=dict(plans[key]['cfg'],fact=True)
            plans['fact-'+key]=dict(evaluate(m,bags,ref,predict(cfg)),cfg=cfg)
    print('trials',trials,flush=True)
    freeze('blend',ref,plans,'fact-strict' if 'fact-strict' in plans and plans['fact-strict']['strict'] else 'strict')
if __name__=='__main__':run('--final' in sys.argv)
