"""Test coverage-constrained clipping. Preserve count and protect exact full answers."""
import json,argparse
from tools.swap_eval import Meter,rows,check,compare,utility,freeze,final,read,lockfile,OUT
from tools.swap_budget import suggest
from tools.swap_curve import bags_for,emit
from spanver.swap_units import units
from spanver.swap_cover import alternatives,proposal,decide
from spanver.swap_policy import overlap

def run(outer):
    meter=Meter(rows())
    bags=bags_for(meter,'t' if outer else 'v')
    nli=[json.loads(line) for line in (OUT/'prec-nli.jsonl').read_text('utf8').splitlines()]
    base=check('t' if outer else 'v',bags,meter,'f')
    parents={'initial':[b[5] for b in bags]}
    for name,v in read(lockfile('budget'))['validation'].items():
        cfg=v['cfg']
        if name==cfg['method']:
            parents[name]=emit(bags,suggest(bags,name,cfg['w']),cfg['cuts'])
    options=[]
    for k,i,z,c,t,f,a,o in bags:
        r=meter.rows[i]
        assert r['pair_id']==nli[i][0] and len(nli[i][1])==len(c)
        text=r['model_output']
        seq=units(text,r['document_text'],c,nli[i][1]) if o else []
        full=(0,len(text)-1)
        opt=alternatives(text,seq,c,[full])
        assert all(overlap(lr,full)>=.5 for lr,*_ in opt)
        options.append((full,opt))
    def apply(rule):
        pp=parents[rule['parent']]
        out=[decide(opts,p,rule) if p==[full] else p for p,(full,opts) in zip(pp,options)]
        for p,q in zip(pp,out):
            assert len(p)==len(q)
            if q!=p:
                assert overlap(q[0],p[0])>=.5
        return out
    if outer:
        return final('cover',bags,meter,apply)
    best={}
    base_cost={n:meter.measure(bags,p)[0] for n,p in parents.items()}
    for mode in ('agreement','semantic','lexical','blend','position'):
        for grid in (False,True):
            for minimum in (.50,.60,.70):
                opts=[proposal(seq,mode,grid,minimum) for _,seq in options]
                for name,pp in parents.items():
                    idx=[j for j,p in enumerate(pp) if p==[options[j][0]] and opts[j]]
                    if not idx:
                        continue
                    prev=None
                    for cut in (-.03,.0,.035,.075,.12,.17,.24,.32,.42):
                        select=[j for j in idx if opts[j][0]>=cut]
                        if not select or select==prev:
                            continue
                        prev=select
                        pred=pp.copy()
                        for j in select:
                            pred[j]=opts[j][1]
                        m,h=meter.measure(bags,pred)
                        rule=dict(parent=name,mode=mode,grid=grid,minimum=minimum,cut=cut)
                        d=dict(compare(m,h,base),cfg=rule)
                        assert m['P']==base_cost[name]['P']
                        if not m['valid']:
                            continue
                        keys=[name,'overall']
                        if d['step']:
                            keys.append('strict')
                            if grid:
                                keys.append('strict-grid')
                        if grid:
                            keys.append('grid')
                        if m['token']>=base_cost[name]['token']-.015:
                            keys.append('token')
                            if d['step']:
                                keys.append('strict-token')
                        for key in keys:
                            if key not in best or utility(d)>utility(best[key]):
                                best[key]=d
        print(mode,flush=True)
    for tag,entry in best.items():
        assert meter.measure(bags,apply(entry['cfg']))[0]['raw']==entry['raw']
    freeze('cover',base,best,'overall',list(best.items()))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--final',action='store_true')
    run(p.parse_args().final)
