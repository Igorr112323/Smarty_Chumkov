"""Fit a small second opinion with sparse answer word/style features, on A only."""
from collections import Counter
import json
import zlib
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from tools.replay34 import development, read, dump
from tools.fit34 import build, labels
from tools.score34 import study
from spanver.evidence34 import style, adjust


def fitting(rows,features,terms,ids):
    # No pair, source, domain, query or document keys. Terms require 9 separate train examples.
    freq = Counter(t for i in ids for t in set(terms[i]))
    lex = sorted(k for k,v in freq.items() if v>=9)
    x = np.array([features[i][0] for i in ids])
    mu = np.mean(x,axis=0)
    sd = np.maximum(.03,np.std(x,axis=0))
    z = np.clip((x-mu)/sd,-3.,3.)
    w = np.array([[float(t in terms[i]) for t in lex] for i in ids])
    w *= 2.5
    y = np.array([labels(rows[i])[:2] for i in ids])
    results=[]
    for j in range(2):
        model=LogisticRegression(C=.018,solver='lbfgs',max_iter=1000)
        model.fit(np.column_stack((z,w)),y[:,j])
        value=model.coef_[0]
        results.append([round(float(model.intercept_[0]),7),value[:len(mu)].round(7).tolist(),
                        {k:round(float(v)*2.5,7) for k,v in zip(lex,value[len(mu):])}])
    return dict(mu=mu.round(7).tolist(),sd=sd.round(7).tolist(),weights=results)


def main():
    rows, val, folds=development()
    data=rows+val
    features=build(data,'compact')
    terms=[style(r['model_output']) for r in data]
    base=read('out/compact-34.json')
    heads=[]
    for k in range(6):
        ids=[i for i,f in enumerate(folds) if k==5 or f not in (k,(k+1)%5)]
        heads.append(fitting(data,features,terms,ids))
    summary=[]
    for alpha in (.30,.55,.80):
        preds=[]
        for b,head in zip(base,heads):
            head['alpha']=alpha
            preds.append([(adjust(p[0],features[i][0],terms[i],head),p[1]) if p else None for i,p in enumerate(b)])
        Path('out/linear-34.json').write_text(json.dumps(preds),'utf8')
        model=json.loads(zlib.decompress(Path('out/compact-34.zlib').read_bytes()))
        model['style']=heads[-1]
        blob=zlib.compress(json.dumps(model,separators=(',',':')).encode(),9)
        Path('out/linear-34.zlib').write_bytes(blob)
        Path(f'out/linear-{alpha}-34.zlib').write_bytes(blob)
        Path(f'out/linear-{alpha}-34.json').write_text(json.dumps(preds),'utf8')
        for anchor,policy in ((.36,'context'),(.37,'hybrid'),(.38,'adaptive')):
            print(alpha,anchor,policy,flush=True)
            trial=study('linear',policy,anchor,False)
            summary.append(dict(alpha=alpha,**trial))
    dump('linear-trials.json',summary)


if __name__=='__main__':
    main()
