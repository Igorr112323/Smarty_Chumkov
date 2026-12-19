"""Refit only on train. No file text or pair identifiers in the output."""
from pathlib import Path
import json
from statistics import mean
from tools.replay34 import development
from tools.calibrate_ai_share import mixtures
from spanver.share_calibration import copy_novelty,estimate,fit,predict

def describe(rows):
    return dict(n=len(rows),mae=mean(abs(r['estimate']-r['target']) for r in rows),
                max_error=max(abs(r['estimate']-r['target']) for r in rows),
                exact=sum(r['estimate']==r['target'] for r in rows),
                by_share=[dict(target=v,avg=mean(r['estimate']for r in rows if r['target']==v))
                          for v in [0,.25,.5,.75,1]],rows=rows)

def calibrate():
    _,val,_=development()
    train=[json.loads(s) for s in Path('out/data/train.jsonl').read_text('utf8').splitlines()]
    def collect(rows,role):
        out=[]
        for x in mixtures(rows,role):
            doc=x['document']
            lines=x['components']
            answer='\n'.join(v['text']for v in lines)
            raw=copy_novelty(answer,doc)
            value,meta=estimate(answer,doc)
            collisions=sum(c['source']=='response' and copy_novelty(c['text'],doc)==0 for c in lines)
            out.append(dict(group=x['group'],target=x['share'],raw=raw,estimate=value,
                            repeated=collisions,units=len(lines),accepted=meta['ai_share_validation_accepted']))
        return out
    a=collect(train,'train')
    curve=fit([(r['raw'],r['target'])for r in a])
    b=collect(val,'val')
    for r in b:
        r['refit']=predict(r['raw'],payload=curve)
    out=dict(curve=curve,train=describe(a),val=describe(b),
             refit_mae=mean(abs(r['refit']-r['target'])for r in b))
    Path('docs/reports/release35/share.json').write_text(json.dumps(out,indent=2),encoding='utf8')
    print(curve,out['val']['mae'],out['val']['exact'],out['refit_mae'],out['val']['max_error'])
    print([(r['group'],r['target'],r['estimate'],r['repeated'],r['units'])for r in b if r['estimate']!=r['target']])

if __name__=='__main__':
    calibrate()
