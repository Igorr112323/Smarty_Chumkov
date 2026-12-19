"""Choose a joint decision on development data and report its price curve separately."""
import argparse,json
from tools.swap_eval import Meter,rows,check,utility,compare,freeze,read,lockfile,final,OUT
from tools.swap_curve import steps,emit,bags_for
from spanver.swap_joint import context,offer,boundary

def rules():
    for source in ('same','edge'):
        for policy,minimum,cut,grid in [('full',1.,0.,False),('unit',0.,0.,False),
              ('semantic',.60,-.03,False),('semantic',.60,-.03,True),('semantic',.50,-.03,False),
              ('semantic',.70,-.03,False),('semantic',.60,.06,False),('agreement',.55,.06,False)]:
            yield dict(source=source,policy=policy,minimum=minimum,cut=cut,grid=grid)

def run(outer):
    tag='t' if outer else 'v'
    meter=Meter(rows())
    bags=bags_for(meter,tag)
    base=check(tag,bags,meter,'f')
    budget={n:r['cfg'] for n,r in read(lockfile('budget'))['validation'].items()}
    nli=[json.loads(line) for line in (OUT/'prec-nli.jsonl').read_text('utf8').splitlines()]
    points=[]
    for k,i,z,c,t,f,a,o in bags:
        r=meter.rows[i]
        assert r['pair_id']==nli[i][0] and len(nli[i][1])==len(c)
        points.append(context(r['model_output'],r['document_text'],nli[i][1],z,c,f,o,budget,k))
    def apply(cfg):
        return emit(bags,[offer(x,cfg) for x in points],cfg['threshold'])
    if outer:
        return final('joint',bags,meter,apply)
    best={};num=0
    for rule in rules():
        lr=[boundary(x,rule) for x in points]
        for mode in next(x for x in points if x)['bids']:
            offers=[(x['bids'][mode],y) if x else None for x,y in zip(points,lr)]
            for threshold,m in steps(meter,bags,offers):
                num+=1
                if not m['valid']:
                    continue
                cfg=dict(rule,method=mode,threshold=threshold)
                good=m['raw'][0]>base[0]['raw'][0] and m['raw'][1]<=base[0]['raw'][1]
                tags=[mode,'overall']
                if good:
                    tags.extend(['strict','strict-'+mode])
                if m['token']>=.54:
                    tags.append('safety')
                    if good:
                        tags.append('safety-strict')
                if m['raw'][-1]==0:
                    tags.append('grid')
                if m['P']==base[0]['P']:
                    tags.append('same-count')
                for name in tags:
                    if name not in best or utility(m)>utility(best[name]):
                        best[name]=dict(m,cfg=cfg)
    for name,d in list(best.items()):
        m,h=meter.measure(bags,apply(d['cfg']))
        assert m['raw']==d['raw']
        best[name]=dict(compare(m,h,base),cfg=d['cfg'])
    print('val cuts',num)
    freeze('joint',base,best,'overall',list(best.items()))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--final',action='store_true')
    run(p.parse_args().final)
