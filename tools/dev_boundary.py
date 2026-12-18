"""Can a classifier of broad versus local errors rescue the predicted boundary?"""
from tools.check_ranks import read
from tools.extent_predict import DEFAULT,probability
from spanver.ranker import score_candidates
from spanver.measurement import measure,hit
from spanver.module import verify
from spanver.protocol_candidates import candidate_spans
from pathlib import Path
import json
import numpy as np

def run():
    val=read('val')
    x=np.load('out/extent-design.npy',allow_pickle=False)[-len(val):]
    head=json.loads(DEFAULT.read_text('utf8'))
    variants={}
    for row,fv in zip(val,x):
        a=row['model_output']
        d=row['document_text']
        base=verify(a,d)['spans']
        _,local,broad=probability(fv,head)
        weights={(r['start'],r['end']):r['risk'] for r in score_candidates(a,d)['rows']}
        pool=[((l,r),weights.get((l,r),0)) for l,r,t in candidate_spans(a)]
        def pick(power,bonus):
            if not base:
                return []
            point=(base[0]['start'],base[0]['end'])
            def objective(c):
                (l,r),risk=c
                p=broad if 2*(r-l+1)>=len(a) else local
                return risk*(p/(local+broad))**power*(1+bonus*int(c[0]==point))
            (l,r),_=max(pool,key=objective,default=(point,0))
            return [dict(start=l,end=r)]
        for power in (.25,.5,1,2):
            for bonus in (.25,.5,1.,2.):
                pred=pick(power,bonus)
                variants.setdefault(f'{power}/{bonus}',[]).append((pred,local+broad))
    out={}
    for name,proposals in variants.items():
        out[name]={}
        for cut in [.15,.2,.25,.3,.35]:
            pre=[s if p>=cut else [] for s,p in proposals]
            out[name][str(cut)]=measure(val,pre)
    key,cut,z=max(((key,t,s) for key,d in out.items() for t,s in d.items()),key=lambda row:row[2]['span']['f1'])
    print(key,cut,z['span'])
    Path('out/boundary.json').write_text(json.dumps(out,separators=(',',':'))+'\n','utf8',newline='\n')

if __name__=='__main__':
    run()
