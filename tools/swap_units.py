"""Compare a fixed broad interval with a natural high-disagreement subregion."""
import json,argparse
from tools.swap_eval import Meter,rows,check,compare,utility,freeze,final,read,lockfile,OUT
from tools.swap_budget import suggest
from tools.swap_curve import bags_for,emit
from spanver.swap_units import units,localize

def run(outer):
    meter=Meter(rows())
    bags=bags_for(meter,'t' if outer else 'v')
    nli=[json.loads(line) for line in (OUT/'prec-nli.jsonl').read_text('utf8').splitlines()]
    sub=[]
    for k,i,z,c,t,f,a,o in bags:
        r=meter.rows[i]
        assert r['pair_id']==nli[i][0] and len(nli[i][1])==len(c)
        sub.append(units(r['model_output'],r['document_text'],c,nli[i][1]) if o else [])
    parents={'initial':[b[5] for b in bags]}
    for name,v in read(lockfile('budget'))['validation'].items():
        cfg=v['cfg']
        if name==cfg['method']:
            parents[name]=emit(bags,suggest(bags,name,cfg['w']),cfg['cuts'])
    def apply(rule):
        pred=parents[rule['parent']]
        cand=[localize(s,pp,rule['mode'],rule['depth']) for s,pp in zip(sub,pred)]
        return [v[1] if v and v[0]>=rule['min'] else pp for pp,v in zip(pred,cand)]
    if outer:
        return final('units',bags,meter,apply)
    base=check('v',bags,meter,'f')
    log=[];best={}
    for name,pp in parents.items():
        init=meter.measure(bags,pp)[0]
        for mode in ('semantic','lexical','agreement','pressure'):
            for depth in (0.,.06,.12):
                proposals=[localize(s,p,mode,depth) for s,p in zip(sub,pp)]
                for t in (.03,.065,.10,.14,.18,.225,.27,.32,.40,.50,.65):
                    result=[v[1] if v and v[0]>=t else p for v,p in zip(proposals,pp)]
                    if result==pp:
                        continue
                    m,h=meter.measure(bags,result)
                    assert m['P']==init['P']
                    cfg=dict(parent=name,mode=mode,depth=depth,min=t)
                    d=dict(compare(m,h,base),cfg=cfg)
                    log.append((name,d))
                    if not m['valid']:
                        continue
                    keys=[name,'overall']
                    if name=='initial':
                        keys.append('initial-'+mode)
                    if d['step']:
                        keys.append('strict')
                    for key in keys:
                        if key not in best or utility(d)>utility(best[key]):
                            best[key]=d
    freeze('units',base,best,'overall',log)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--final',action='store_true')
    run(p.parse_args().final)
