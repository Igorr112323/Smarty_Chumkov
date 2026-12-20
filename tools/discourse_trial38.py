"""Compare evidence-only and discourse-aware predictors on the development set.

Run from the source tree: python -m tools.discourse_trial38
Only the development loader can provide rows. Fit the two models on training
documents within each split. Choose a scalar decision threshold on val with
the refitted model. The five out-of-fold results share that threshold.
"""
import hashlib
from pathlib import Path
import numpy as np

from spanver.discourse38 import signals
from spanver.fact38 import segments, trim
from spanver.evaluate import iou
from spanver.protocol_candidates import candidate_spans
from tools.replay34 import development
from tools.scoreboard38 import CounterRow, concise, export, report, totals, rates

REPORT=Path("docs/reports/release38/discourse-study.json")
BASE=("miss","conflict_mass","support","novel_arguments","new_quantity","uninterrupted",
      "missing_share","unseen_tail","unseen_start","contrast")
ROLES=("nonassertion","refusal_only","disclaimer_share","after_turn","asserted_mass","listed",
       "limited_scope","elaboration","introduced_example","introduced_view","new_added",
       "new_cause","new_infer","new_report","new_force","new_hedge","new_duty","new_view",
       "novel_predicate","novel_modifier","new_topic","mixed_claim","escalation","changed_frame")


def encode(row):
    a=row["model_output"]
    d=row["document_text"]
    left,stop=trim(a,0,len(a))
    full=left,stop-1
    units={(l,h-1)for l,h in segments(a)if h-l>=6}or{full}
    boxes=[full]+sorted((units|{(l,h)for l,h,_ in candidate_spans(a)})-{full})
    vectors=signals(a,d,boxes)
    keys=sorted(vectors[0])
    x=np.array([[m[k]for k in keys]for m in vectors])
    assert np.isfinite(x).all()and x.min()>=0 and x.max()<=1
    sentence=np.array([j for j,b in enumerate(boxes)if b in units])
    y=[(s["start"],s["end"])for s in row["spans"]]
    quality=np.array([max([iou(l,h,i,j)for i,j in y]or [0.])for l,h in boxes])
    cover=sum(h-l+1 for l,h in y)/len(a)
    target=.64*(quality>=.5)+.24*quality+.12*(quality>=1.)
    features=[[int((l,h)==full),int((l,h)in units),(h-l+1)/len(a),
               float(l==left),float(h==stop-1),min(1.,len(units)/6)]for l,h in boxes]
    return dict(keys=keys,x=x,shape=np.array(features),y=target,units=sentence,boxes=boxes,
        pair=.70*int(bool(y))+.15*int(quality[0]>=.5)+.15*cover)


def features(records,enabled):
    heads=[];anchors=[];indices=[];boxes=[];rank=[];pair=[]
    keys=records[0]["keys"]
    cols=[j for j,name in enumerate(keys)if enabled is None or name[5:] in enabled]
    for n,r in enumerate(records):
        assert keys==r["keys"]
        mat=r["x"][:,cols]
        local=mat[r["units"]]
        mean=local.mean(axis=0)
        heads.append(np.concatenate([mat[0],mean,local.max(0),local.min(0),local[0],local[-1],
                                     [min(1.,len(local)/6),min(1.,len(mat)/16)]]))
        anchors.append(np.column_stack([r["shape"],mat,mat-mean]))
        indices.extend([n]*len(mat))
        boxes.extend(r["boxes"])
        rank.extend(r["y"])
        pair.append(r["pair"])
    return np.stack(heads),np.vstack(anchors),np.array(pair),np.array(rank),np.array(indices),boxes


def ridge(x,y,weight,test,alpha):
    weight=weight/weight.sum()
    mean=weight@x
    sd=np.maximum(.075,np.sqrt(weight@((x-mean)**2)))
    train=np.clip((x-mean)/sd,-3,3)
    target=weight@y
    cov=train.T*weight
    coefficients=np.linalg.solve(cov@train+alpha*np.eye(len(sd)),cov@(y-target))
    return np.clip(target+np.clip((test-mean)/sd,-3,3)@coefficients,0.,1.)


def predict(inputs,tr,te):
    assert not set(tr)&set(te)
    a,b,y,z,idx,boxes=inputs
    risk=ridge(a[tr],y[tr],np.ones(len(tr)),a[te],3.0)
    positives=tr[y[tr]>0]
    learn=np.where(np.isin(idx,positives))[0]
    evaluate=np.where(np.isin(idx,te))[0]
    w=1./np.bincount(idx)[idx[learn]]**.75
    quality=ridge(b[learn],z[learn],w,b[evaluate],.25)
    out=[]
    offsets=np.r_[0,np.cumsum(np.bincount(idx)[te])]
    for l,h in zip(offsets,offsets[1:]):
        chosen=l+int(np.argmax(quality[l:h]))
        out.append([boxes[evaluate[chosen]]])
    return risk,out


def calibrate(val,risk,suggestions):
    counters=[CounterRow(x)for x in val]
    empty=np.array([o.counts([])for o in counters])
    change=np.array([o.counts(b)for o,b in zip(counters,suggestions)])-empty
    grid=np.arange(.10,.701,.01).round(2)
    raw=empty.sum(0)+(risk[None,:]>=grid[:,None]).astype(np.int64)@change
    frag,tok,ans,tfr,afr,cfr=rates(raw).T
    score=.65*frag+.23*tok+.12*ans-.95*np.maximum(np.maximum.reduce([tfr,afr,cfr])-.35,0.)
    smoothed=np.convolve(np.pad(score,(1,1),mode="edge"),[.25,.5,.25],mode="valid")
    index=int(np.argmax(smoothed))
    return float(grid[index]),dict(thresholds=grid.tolist(),counts=raw.tolist(),chosen=index)


def auroc(risk,gold):
    p=risk[gold]
    n=np.sort(risk[~gold])
    return float((np.searchsorted(n,p,side="left")+np.searchsorted(n,p,side="right")).mean()/(2*len(n)))


def assess(rows,folds,threshold,risk,boxes):
    predictions=[v if q>=threshold else []for v,q in zip(boxes,risk)]
    stats=report(rows,predictions,folds)
    stats["answer_auc"]=auroc(risk,np.array([bool(x["spans"])for x in rows]))
    return stats


def evaluate(r,v,f,records,enabled,reference):
    inputs=features(records,enabled)
    risk,sug=predict(inputs,np.arange(len(r)),np.arange(len(r),len(r)+len(v)))
    cut,grid=calibrate(v,risk,sug)
    val=assess(v,None,cut,risk,sug)
    assert totals(grid["counts"][grid["chosen"]])==val["total"]
    result=dict(cut=cut,validation=val,calibration=grid)
    # Keep the lexical gate unchanged to isolate the choice of boundaries.
    if "validation" not in reference:
        reference["validation"]=risk,cut
    gate,prior=reference["validation"]
    fixed={"validation":assess(v,None,prior,gate,sug)}
    fixed_cut={"validation":assess(v,None,prior,risk,sug)}
    domain=np.array([x["domain"]for x in r])
    for name,mask in (("oof",f),("transfer",domain)):
        a=np.full(len(r),np.nan);b=[None]*len(r)
        for key in sorted(set(mask)):
            tr=mask!=key
            if name=="transfer" and key!="mfava":tr &= (domain!="mfava")
            te=np.where(mask==key)[0]
            values,sentences=predict(inputs,np.where(tr)[0],te)
            a[te]=values
            for i,candidate in zip(te,sentences):b[i]=candidate
        assert np.isfinite(a).all()and all(b)
        result[name]=assess(r,f if name=="oof" else None,cut,a,b)
        if name not in reference:
            reference[name]=a,cut
        gate,prior=reference[name]
        fixed[name]=assess(r,f if name=="oof" else None,prior,gate,b)
        fixed_cut[name]=assess(r,f if name=="oof" else None,prior,a,b)
    result["fixed_lexical_gate"]=fixed
    result["fixed_lexical_cut"]=fixed_cut
    return result


def main():
    r,v,f=development()
    records=[encode(x)for x in r+v]
    print("encoded",len(records),len(records[0]["keys"]),flush=True)
    groups={"lexical":BASE,"roles":BASE+ROLES,"full":None}
    attempts={};reference={}
    for label,enabled in groups.items():
        arm=evaluate(r,v,np.array(f),records,enabled,reference)
        attempts[label]=arm
        print(label,"cut",arm["cut"],flush=True)
        for mode in ("validation","oof","transfer"):
            print(mode,concise(arm[mode]["total"]),"auc",round(arm[mode]["answer_auc"],4),flush=True)
        for mode in ("fixed_lexical_gate","fixed_lexical_cut"):
            print(mode,concise(arm[mode]["oof"]["total"]),flush=True)
    details=dict(
        scope="Development only, no official score. Five assigned document folds. Validation used to select cut.",
        ablations="fixed_lexical_gate preserves the exact decisions on which answers to flag. fixed_lexical_cut preserves only the threshold value.",
        caveat="Pooled validation includes both source styles. Transfer excludes each training source and uses the same pooled validation cut. Two examples in the third source.",
        calibration="Grid .10 to .70 step .01. Maximize .65 span F1 + .23 token F1 + .12 answer F1 - .95 positive part of (max FPR - .35), smoothed .25/.50/.25.",
        raw_order="TP FP FN TN in order span (TN=0 sentinel, undefined), token, answer, candidate, then outside candidate universe",
        formulas="IoU >= 0.5. F1 = 2TP/(2TP+FP+FN). FPR = FP/(FP+TN). AUC = P(score_positive > score_negative) + 0.5 P(tie).",
        labels="Single interval, weighted ridge. Head .70 presence + .15 whole hit + .15 character coverage. Positive-document ranking .64 hit + .24 max IoU + .12 exact.",
        features={k:list(v) if v is not None else [n[5:]for n in records[0]["keys"]]for k,v in groups.items()},
        fingerprints={p:hashlib.sha256(Path(p).read_bytes()).hexdigest()for p in ("spanver/discourse38.py","tools/discourse_trial38.py")},
        observations=len(records),count=sum(len(x["boxes"])for x in records),arms=attempts)
    export(REPORT,details)


if __name__=="__main__":main()
