"""Recompute all portable regression coefficients from the development training side."""
import numpy as np
from spanver.evidence34 import fast_features, _FAST_PARAMS
from spanver.measurement import hit, measure
from spanver.product import verify
from tools.replay34 import development, short
from tools.experiment35 import splitval


def fit(rows):
    """Newton iteration for L2 logistic regression. Coverage is a fractional target."""
    x,y = map(np.array, zip(*rows))
    mu,sd = x.mean(axis=0),np.maximum(x.std(axis=0),.15)
    mu[0],sd[0] = 0,1
    x = (x-mu)/sd
    reg = 32.*np.eye(x.shape[1])
    reg[0,0] = 0
    for target in y.T:
        w = np.zeros(x.shape[1])
        for _ in range(12):
            p = 1/(1+np.exp(-np.clip(x@w,-40,40)))
            step = np.linalg.solve((x.T*(p*(1-p)))@x+reg,x.T@(p-target)+reg@w)
            w -= step
            if np.max(np.abs(step)) < 1e-8:
                break
        w /= sd
        w[0] -= mu@w
        yield tuple(w.round(5).tolist())


def train(rows):
    whole,local=[],[]
    for row in rows:
        answer=row['model_output']
        z,units=fast_features(answer,row['document_text'])
        g=[(s['start'],s['end']) for s in row['spans']]
        size=len(answer)
        whole.append((z,[int(bool(g)),int(any(hit((0,size-1),s) for s in g)),
                         min(1,sum(b-a+1 for a,b in g)/size)]))
        for i,j,x in units:
            local.append((x,[int(any(hit((i,j),s) for s in g))]))
    return (*fit(whole), *fit(local))


def main():
    rows,val,_=development()
    splitval(rows,val)  # includes disjoint document component checks
    params=train(rows)
    if params!=_FAST_PARAMS:
        raise ValueError("Compact coefficients changed")
    print('Coefficients verified',sum(map(len,params)),flush=True)
    predicted=[verify(v['model_output'],v['document_text'])['spans'] for v in val]
    print('Validation, not OOF:',len(val),short(measure(val,predicted)))


if __name__=='__main__':
    main()
