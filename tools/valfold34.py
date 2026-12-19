"""Sensitivity to calibration on two equal-sized grouped halves of the dev validation split."""
from tools.fit34 import fit, build, predict
from tools.replay34 import development, summarize, short, dump
from tools.score34 import threshold, infer
from spanver.v7_inputs import document_keys, digest


def main():
    gold,val,folds=development()
    rows=gold+val
    n=len(gold)
    groups=[]
    for i,r in enumerate(rows):
        keys=document_keys(r) | {'pair:'+r['pair_id']}
        ids={i}
        keep=[]
        for sources,group in groups:
            if keys & sources:
                keys.update(sources)
                ids.update(group)
            else:
                keep.append((sources,group))
        groups=keep+[(keys,ids)]
    skip={i for _,ids in groups if min(ids)<n for i in ids if i>=n}
    calib=[ids for _,ids in groups if min(ids)>=n]
    assignment={}
    sizes=[0,0]
    for ids in sorted(calib,key=lambda g:(-len(g),digest(['release34-validation-halves',sorted(g)]))):
        fold=sizes.index(min(sizes))
        sizes[fold]+=len(ids)
        for i in ids:
            assignment[rows[i]['pair_id']]=fold
    desc=dict(sizes=sizes,groups=len(calib))
    x=build(rows,'compact')
    tests=[(.36,'context'),(.38,'adaptive'),(.39,'context'),(.40,'hybrid')]
    result={'validation_groups':desc,'excluded_validation_overlap':len(skip),'experiments':[]}
    outputs={}
    for k in range(5):
        fit_ids=[i for i,f in enumerate(folds) if f!=k]
        model=fit(rows,x,fit_ids)
        pred={i:predict(model,x[i]) for i in range(len(rows)) if i>=n or folds[i]==k}
        for half in range(2):
            valid=[(rows[i],pred[i]) for i in range(n,len(rows))
                   if i not in skip and assignment[rows[i]['pair_id']]==half]
            for anchor,policy in tests:
                cut=threshold(valid,anchor)
                cuts,scores=outputs.setdefault((anchor,policy,half),([],[None]*n))
                cuts.append(cut)
                for i,f in enumerate(folds):
                    if k==f:
                        scores[i]=infer(rows[i],pred[i],cut,policy)
        print('fold',k,flush=True)
    for (a,p,h),(cuts,scores) in outputs.items():
        trial=dict(anchor=a,policy=p,half=h,cuts=cuts,**summarize(gold,scores,folds))
        print(a,p,h,short(trial['total']),flush=True)
        result['experiments'].append(trial)
    dump('valfold.json',result)


if __name__=='__main__':
    main()
