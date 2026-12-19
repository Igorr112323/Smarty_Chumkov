"""Same 150 development rows, with A-only fits. Calibration C and T stay unopened."""
import json
import time
from pathlib import Path
import numpy as np
from tools.claim_study import inputs,examples,check
from tools.dev_local import learner
from tools.window_study import compact
from spanver.claim_decision import raw_table, vote, blend, decide

def wait(path):
    until = time.monotonic()+2700
    while not path.is_file() and time.monotonic()<until:
        time.sleep(4)
    time.sleep(.5)
    return json.loads(path.read_text('utf8'))

def main():
    rows = examples()
    val = rows[551:]
    _,x,y,_ = inputs(rows,0)
    log = {}
    for k in range(5):
        d = wait(Path(f'out/claim-d1-{k}.json'))
        b = wait(Path(f'out/claim-bag-{k}.json'))
        assert b['training']==d['training']
        models = [d['state']]+b['states']
        if k==0:
            cache = [raw_table(r['model_output'],r['document_text'],models[0]) for r in val]
        ids = set(b['training'])
        ix = [i for i,r in enumerate(rows[:551]) if r['pair_id'] in ids]
        p = learner().fit(x[ix],y[ix]).predict_proba(x[551:])
        predictions = [vote(r['model_output'],r['document_text'],t,models) for r,t in zip(val,cache)]
        log[k] = {}
        for name,subset in [('d1',[0]),('reweighted',[1,2,3]),('mean',[0,1,2,3])]:
            scored = [blend(r['model_output'],t,[pr[i] for i in subset],[v[i] for i in subset])
                       for r,t,(pr,v) in zip(val,cache,predictions)]
            for policy in ('original','expand','prior','balanced','wide','wide_cost','both'):
                decisions = [decide(r['model_output'],t,z,policy) for r,t,z in zip(val,scored,p)]
                for cut in (.15,.2,.25,.3,.35):
                    output = [s if q>=cut else [] for s,q in decisions]
                    key = f'{name}-{policy}-{cut}'
                    log[k][key] = check(val,output)
            print(k,name,compact(log[k][name+'-original-0.25']),flush=True)
        Path('out/claim-bag-val.json').write_text(json.dumps(log,separators=(',',':')),'utf8')

if __name__=='__main__':
    main()
