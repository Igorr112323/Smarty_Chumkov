"""Counterfactual bounds for a fixed number of outputs per answer. Diagnostic only."""
from pathlib import Path
import json
from collections import Counter
from tools.check_ranks import read
from tools.recovery_study import views
from tools.decision_trace import assign
from spanver.claim_policy import overlap

def measure(rows,emitted):
    q=Counter()
    for i,p in emitted.items():
        r=rows[i]
        g=r['spans']
        matches=assign(p,g)
        q['oracle']+=min(len(p),len(g))
        q['given']+=len(p)
        q['TP']+=len(matches)
        q['absent']+=len(g) if not p else 0
        q['wrong_width']+=max(0,min(len(g),len(p))-len(matches))
        q['extra']+=max(0,len(p)-len(g))
        q['insufficient_slots']+=max(0,len(g)-len(p)) if p else 0
        for j,z in enumerate(g):
            w='broad' if 2*(z['end']+1-z['start'])>=len(r['model_output']) else 'local'
            stage='hit' if j in matches else 'nothing' if not p else 'other'
            q[w+'_'+stage]+=1
            if stage=='other':
                best=max(overlap((z['start'],z['end']),(s['start'],s['end'])) for s in p)
                q['iou_none' if not best else 'iou_low' if best<.25 else 'iou_mid' if best<.5 else 'collision']+=1
    assert len(emitted)==551 and q['TP']+q['absent']+q['wrong_width']+q['insufficient_slots']==213
    q.update(required_TP=(213+q['given']+3)//4,oracleF1=2*q['oracle']/(213+q['given']))
    return q

def main():
    rows=[r for r in read('train') if r['source_dataset'] in ('gold_v3','mfava_train_v3')]
    old=json.loads(Path('out/claim-outer.json').read_text('utf8'))
    before={}
    for k,fold in enumerate(old['folds']):
        for d in views(k,'t'):
            before[d['i']]=d['direct'] if d['direct'] is not None else d['base'] if d['q']>=fold['cut'] else []
    new=json.loads(Path('out/decision-output.json').read_text('utf8'))
    after={int(i):[dict(start=l,end=r) for l,r in d['coords']] for i,d in new.items()}
    oracle=dict(old=measure(rows,before),new=measure(rows,after))
    assert oracle['old']['TP']==63 and oracle['new']['TP']==65
    Path('out/decision-oracle.json').write_text(json.dumps(oracle,indent=2)+'\n','utf8')
    print(oracle)
if __name__=='__main__':
    main()
