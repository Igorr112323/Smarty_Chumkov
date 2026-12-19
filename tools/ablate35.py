"""Component impact. All masks are reported, without choosing by final F1."""
from tools.experiment35 import *
from tools.fusion34 import choose
from statistics import mean


def run():
    rows,val,f,sets,study,sem=loadset()
    control=past(rows,f,sets,study)
    result={}
    weights={}
    for k in range(5):
        z=[(features(row['model_output'],row['document_text'],study[0][k][i],study[1][k][i],sem[i]),
            list(map(box,row['spans']))) for i,row in enumerate(val,len(rows))]
        # Inverse validation Brier weighting. Only calibration data are involved.
        b=evaluate_weights(z)
        weights[k]=round(b['ground']['brier']/(b['compact']['brier']+b['ground']['brier']),4)
    for role,h in zip('tc',(0,1)):
        ref=[[box(x)for x in pair] for pair in control[role]]
        for method in ['no-compact','no-ground','no-veto','no-edges','no-other-view','no-proposals','val-weighted']:
            paths=[]
            for i,(x,k) in enumerate(zip(rows,f)):
                a=x['model_output']
                pair=[sets[0][t][i] for t in 'tc']
                numbers=[k,(k-1)%5]
                if method=='no-other-view':
                    pair=[pair[h]]*2
                    numbers=[numbers[h]]
                signals=[m[j][i] for n,m in enumerate(study) for j in numbers
                         if not ((method=='no-compact' and n==0) or (method=='no-ground' and n==1))]
                if method=='val-weighted':
                    signals=[]
                    for j in numbers:
                        p,q=study[0][j][i],study[1][j][i]
                        c=weights[j]
                        signals.append(([c*u+(1-c)*v for u,v in zip(p[0],q[0])],
                                    [(l,r,c*u+(1-c)*v) for (l,r,u),(_,_,v)in zip(p[1],q[1])]))
                if method=='no-proposals':
                    conf=mean(map(risk,signals))
                    out=[(0,len(a)-1)] if conf>=.37 else []
                else:
                    if method=='no-veto':
                        signals=[([1.,1.,1.],p[1])for p in signals]
                    if method=='no-edges':
                        signals=[(p[0],[])for p in signals]
                    out=list(map(box,choose(a,x['document_text'],pair,signals,h,'abstain')))
                paths.append(out)
            stats=summarize(rows,list(map(coords,paths)),f)
            stats['delta']=deltas(rows,ref,paths)
            result[role+'-'+method]=stats
            print(role,method,short(stats['total']),stats['delta'],flush=True)
    save(OUT/'ablation.json',dict(weights=weights,scores=result))


if __name__=='__main__':run()
