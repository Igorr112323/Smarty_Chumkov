"""Compare frozen A fits on the same independent 150 development pairs. No outer scoring."""
import json
import time
from pathlib import Path
import numpy as np
from tools.claim_study import examples,inputs,check
from tools.dev_local import learner
from tools.window_study import compact
from spanver import fresh_ranker as fr, multispan, precision
from spanver.claim_policy import proposal
from spanver.compact_claims import span

def score_table(record,model,previous=None):
    a,d = record['model_output'],record['document_text']
    if previous is None:
        table = fr.score_candidates(a,d,model)
    else:
        rows = [dict(r,risk=fr.predict_candidate(model['candidate'],r['vector'])) for r in previous['rows']]
        gate = fr.logistic(fr.pair_features(rows,a,d),model['pair'],len(fr.PAIR_FEATURE_NAMES))
        table = dict(previous,rows=rows,gate_probability=gate)
    return multispan.with_units(precision.apply(table,a,d),a),table

def compare(val,tables,prob,sem):
    log = {}
    policy = multispan.lexical_config()['policy']
    base = [multispan.decode(t,policy) for t in tables]
    log['raw'] = check(val,base)
    for method in ['original','recover','risk','risk_cost','cost','rescue','align','expand']:
        dec = [proposal(r['model_output'],b,p,method) for r,b,p in zip(val,base,prob)]
        for cut in (.2,.25,.3,.35,.4):
            output = [s if q>=cut else [] for s,q in dec]
            log[f'{method}_{cut}'] = check(val,output)
    for power in (-.25,0.,.3,.7):
        for strength in (.25,.6):
            candidate = []
            for table,pr,original in zip(tables,prob,base):
                pp = pr[2]/(pr[1]+pr[2])
                rows = []
                for r in table['rows']:
                    size = (r['end']-r['start']+1)/max(1,table['answer_size'])
                    conf = pp if size>=.5 else 1-pp
                    rows.append(dict(r,risk=r['risk']*(1-strength+strength*conf)))
                revised = multispan.decode(dict(table,rows=rows),dict(policy,primary_length_power=power))
                candidate.append(revised if revised else original)
            for cut in (.25,.32):
                output = [s if 1-p[0]>=cut else [] for s,p in zip(candidate,prob)]
                log[f'rerank_{power}_{strength}_{cut}'] = check(val,output)
    return log

def main():
    rows = examples()
    val = rows[551:]
    control,x,y,sem = inputs(rows,0)
    config = json.loads(Path('spanver/ranker_weights.json').read_text('utf8'))
    log = {}
    cache = []
    for index in range(-1,5):
        if index<0:
            ix = np.arange(551)
            model = config
        else:
            path = Path('out/claim-d1-'+str(index)+'.json')
            until = time.monotonic()+2100
            while not path.is_file() and time.monotonic()<until:
                time.sleep(5)
            time.sleep(1)
            state = json.loads(path.read_text('utf8'))
            ids = set(state['training'])
            ix = np.array([i for i,r in enumerate(rows[:551]) if r['pair_id'] in ids])
            assert len(ix)==state['provenance']['human']
            model = state['state']
        prob = learner().fit(x[ix],y[ix]).predict_proba(x[551:])
        tables = []
        for k,r in enumerate(val):
            t,v = score_table(r,model,cache[k] if index>=0 else None)
            t['answer_size'] = len(r['model_output'])
            tables.append(t)
            if index<0:
                cache.append(v)
        log[index] = compare(val,tables,prob,sem)
        if index<0:
            assert log[index]['raw']==check(val,control)
        for name in ['raw','original_0.25','recover_0.25']:
            print(index,name,compact(log[index][name]),flush=True)
        Path('out/claim-transfer.json').write_text(json.dumps(log,indent=1)+'\n','utf8')

if __name__=='__main__':
    main()
