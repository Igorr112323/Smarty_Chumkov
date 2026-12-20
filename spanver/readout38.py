"""Evaluate fixed multivariate regressors without sklearn or deserialization code."""
import numpy as np

def matrix(answer,document,context,views):
    from .levels38 import representations
    regions,x,u=representations(answer,document,views=views,source=context)
    head=sorted(x)
    unit=sorted(u[0])
    return dict(X=np.asarray([[x[k]for k in head]],dtype='f4'),
                U=np.asarray([[vec[k]for k in unit]for vec in u],dtype='f4'),
                F=np.asarray([[regions[0][0],regions[0][1]-1]],dtype=np.int64),
                B=np.asarray([[i,j-1]for i,j in regions[1:]],dtype=np.int64),
                I=np.zeros(len(u),dtype=np.int64),names=np.array(head),unit_names=np.array(unit))

def predict(weights,features):
    kind=weights['kind']
    if kind=='tree':
        trees=weights['trees']
        scores=[]
        for row in features:
            # Match sklearn's float32 input and float64 comparison thresholds.
            values=row.tolist()
            total=[0.]*5
            for tree in trees:
                k=0
                while True:
                    node=tree[k]
                    if len(node)==5:
                        for j,x in enumerate(node):total[j]+=x
                        break
                    f,t,left,right=node
                    k=left if values[f]<=t else right
            scores.append([a/len(trees)for a in total])
        return np.array(scores)
    if kind not in ('logit','ridge'):raise ValueError('unknown detector')
    scaled=np.clip((features-np.asarray(weights['mu']))/np.asarray(weights['sd']),-4.,4.)
    raw=scaled@np.asarray(weights['coef']).T+np.asarray(weights['intercept'])
    if kind=='logit':
        return 1./(1.+np.exp(-np.clip(raw,-100.,100.)))
    return np.clip(raw,0.,1.)

def apply(mat,params):
    views=[]
    for branch,key,which in [('head','X','names'),('unit','U','unit_names')]:
        group=params[branch]
        order=list(mat[which])
        cols=[order.index(k)for k in group['columns']]
        features=np.asarray(mat[key][:,cols],dtype='f4')
        views.append(sum(mix*predict(model,features)for mix,model in group['blend']))
    return tuple(views)
