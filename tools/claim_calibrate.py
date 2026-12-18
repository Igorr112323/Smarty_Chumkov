"""Alternative per-candidate calibrator. Fit on C, compare only on external val."""
from pathlib import Path
import json
import numpy as np
from tools.claim_study import check,inputs,examples
from tools.claim_evaluate import select,models_for,folds,data,p4_iou
from tools.window_study import compact,classifier
from tools.dev_local import learner
from spanver.aligned_facts import align_facts
from spanver.claim_decision import raw_table,vote,blend,decide
from spanver.compact_claims import span

def proposals(row,models,p,raw=None):
    a,d = row['model_output'],row['document_text']
    exact = align_facts(a,d)
    if exact is not None:
        return (exact,1.),[]
    if raw is None:
        raw = raw_table(a,d,models[0])
    gates,votes = vote(a,d,raw,models)
    mix = blend(a,raw,gates,votes)
    primary,score = decide(a,mix,p,'balanced')
    selected = {(s['start'],s['end']) for s in primary}
    risks = {(r['start'],r['end']):v for r,v in zip(raw['rows'],zip(*votes))}
    fields = []
    for z in mix['rows']:
        l,r = z['start'],z['end']
        relative = (r+1-l)/len(a)
        scores = risks[l,r]
        evidence = z['precision_evidence']
        v = [*p,z['risk'],max(scores),min(scores),max(scores)-min(scores),scores[0],
             sum(gates)/len(gates),max(gates),l/len(a),relative,int(l==0),int(r==len(a)-1),
             int(relative>=.5),p[2 if relative>=.5 else 1],p[2]*relative,
             float(evidence.get('aligned_content_recall',0)),int(z['precision_type']=='number'),
             int(z['precision_type']=='unsupported_addition'),int((l,r) in selected),score,
             len(a.split()),len(d),len(mix['rows'])]
        fields.append((l,r,v))
    return (primary,score),fields

def adapt(rows,c,info):
    x,y = [],[]
    for j,(_,fields) in zip(c,info):
        for l,r,v in fields:
            x.append(v)
            y.append(int(any(p4_iou((l,r),(s['start'],s['end']))>=.5 for s in rows[j]['spans'])))
    return classifier('linear').fit(np.asarray(x),np.asarray(y))

def choices(info,model):
    default,fields = info
    if not fields:
        return default,default,default
    probs = model.predict_proba(np.asarray([r[2] for r in fields]))[:,1]
    best = int(probs.argmax())
    l,r,v = fields[best]
    q = float(probs[best])
    original,z = default
    vote = [span(l,r,q)]
    if original:
        vote = original if v[-5] else vote
    return default,(vote,q),(vote if q>.27 or not original else original,.52*q+.48*z if original else q)

def main():
    rows = data()
    _,X,Y,_ = inputs(rows[:701],0)
    val = rows[551:701]
    log = {}
    for k,a,c,t,aux in folds(rows):
        models = models_for(k,a,aux,rows,'mean')
        clf = learner().fit(X[a],Y[a])
        cal = [proposals(rows[i],models,p) for i,p in zip(c,clf.predict_proba(X[c]))]
        threshold,_ = select(rows,c,[x[0] for x in cal],.25,.28,.35)
        model = adapt(rows,c,cal)
        if k==0:
            cache = [raw_table(r['model_output'],r['document_text'],models[0]) for r in val]
        out = [choices(proposals(r,models,p,raw),model) for r,p,raw in zip(val,clf.predict_proba(X[551:]),cache)]
        log[k] = {}
        for name,index,cuts in [('balanced',0,[('plain',.25),('controlled',threshold)]),
                               ('logistic',1,[('lo',.19),('hi',.25)]),
                               ('combine',2,[('lo',.22),('hi',.27)])]:
            for tag,cut in cuts:
                preds = [z[index][0] if z[index][1]>=cut else [] for z in out]
                r = check(val,preds)
                log[k][name+'-'+tag] = r
                print(k,name,tag,compact(r),flush=True)
        Path('out/claim-calibration.json').write_text(json.dumps(log,indent=1)+'\n','utf8')
if __name__=='__main__':
    main()
