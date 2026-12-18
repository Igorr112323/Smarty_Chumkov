"""Validation comparison with fixed, interpretable thresholds. No outer scoring."""
import json
from pathlib import Path
import numpy as np
from tools.claim_study import examples,inputs,check
from tools.window_study import compact
from tools.dev_local import learner
from spanver.claim_policy import proposal

def main(stage):
    rows = examples()
    base,x,y,sem = inputs(rows,stage)
    probs = learner().fit(x[:551],y).predict_proba(x[551:])
    log = {}
    policies = ['original','align','rescue','expand','risk','cost','risk_cost','rescue_cost','recover']
    if stage==2:
        policies = ['original','contrast','contrast_add']
    for method in policies:
        decisions = [proposal(r['model_output'],s,p,method,c) for r,s,p,c in
                    zip(rows[551:],base,probs,sem[551:],strict=True)]
        for cut in [.25,.30,.35]:
            pred = [s if score>=cut else [] for s,score in decisions]
            m = check(rows[551:],pred)
            log[f'{method}_{cut}'] = m
            print(method,cut,compact(m),flush=True)
    Path('out/claim-policy-'+str(stage)+'.json').write_text(json.dumps(log,indent=2)+'\n','utf8')

if __name__=='__main__':
    import sys
    main(int(sys.argv[1]))
