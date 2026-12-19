"""Choose a representative interval by expected IoU hits and evidence contrast."""
from pathlib import Path
import json
import math
from tools.check_ranks import read, diagnostic
from spanver.measurement import measure, hit
from spanver.ranker import score_candidates
from spanver.protocol_candidates import candidate_spans

def collect(row):
    a=row['model_output']
    result=score_candidates(a,row['document_text'])
    cs={s[:2] for s in candidate_spans(a)}
    rows=[r for r in result['rows'] if (r['start'],r['end']) in cs]
    return rows,result['gate_probability']

def choose(table,power):
    items,gate=table
    if not items:
        return None,0.,0.,0.,0.
    risks=[r['risk'] for r in items]
    coords=[(r['start'],r['end']) for r in items]
    peak=max(risks)
    weights=[(x/max(peak,1e-15))**power for x in risks]
    support=[r['features'][16] for r in items]
    consensus=[sum(w for w,p in zip(weights,coords) if hit(c,p))/max(1e-15,sum(weights)) for c in coords]
    i=max(range(len(items)),key=lambda j:(consensus[j],risks[j]))
    entropy=sum(-x*math.log(max(x,1e-15)) for x in [w/sum(weights) for w in weights]) if sum(weights) else 0
    separation=1-entropy/math.log(max(2,len(weights)))
    return dict(start=coords[i][0],end=coords[i][1]),peak,gate,consensus[i],separation

def utility(s):
    return min(s[k]['f1'] or 0 for k in ('span','answer','token'))-max(0,max(s[k]['fpr'] or 0 for k in ('token','answer','candidate'))-.35)

def compact(r):
    return [r[k] for k in ('tp','fp','fn','tn')]

def sweep(rows,allpred,values):
    best=None
    # Uniform grid fixed before evaluation, retain every raw matrix.
    grid={}
    for t in range(10,96,5):
        pred=[[p] if p and v>=t/100 else [] for p,v in zip(allpred,values)]
        stats=measure(rows,pred)
        grid[t]={k:compact(stats[k]) for k in ('span','answer','token','candidate')}
        if not best or utility(stats)>utility(best[1]):
            best=(t,stats)
    return {'threshold_percent':best[0],'selected':best[1],'grid':grid}

def main():
    val=read('val')
    batches=[collect(r) for r in val]
    results={}
    for exponent in (2,6,20,100):
        x=[choose(batch,exponent) for batch in batches]
        pred=[s[0] for s in x]
        for name,func in [('peak',lambda r,g,c,h:r),('gate',lambda r,g,c,h:g),
                          ('joint',lambda r,g,c,h:math.sqrt(g*r)),
                          ('agreement',lambda r,g,c,h:(g*r*c)**(1/3)),
                          ('concentration',lambda r,g,c,h:(g*r*h)**(1/3))]:
            key=name+str(exponent)
            v=results[key]=sweep(val,pred,[func(*s[1:]) for s in x])
            print(key,v['threshold_percent'],*[round(v['selected'][k]['f1'] or 0,3) for k in ('span','answer','token')],flush=True)
    Path('out/vote.json').write_text(json.dumps(results,separators=(',',':'))+'\n','utf8',newline='\n')

if __name__=='__main__':
    main()
