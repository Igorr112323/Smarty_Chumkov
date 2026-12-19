"""Assemble unlabelled features for training and validation only."""
from tools.steady24_fit import rows,OUT,read_features
from spanver.shape25_surface import features
from spanver.veto28_policy import semantic
import numpy as np,json
def lines(name):
    with (OUT/(name+'.jsonl')).open(encoding='utf8') as src:
        for line in src:yield json.loads(line)
def main():
    ds=rows()
    ground=list(lines('ground-train'))+list(lines('ground-val'))
    out=[]
    for j,(r,(i,g),(ii,n),y,rec) in enumerate(zip(ds,ground,lines('prec-nli'),lines('layers'),
                    read_features('24-contrast.npz'),strict=True)):
        assert r['pair_id']==i==ii
        a=r['model_output'];d=r['document_text']
        assert all(0<=x[0]<x[1]<=len(a) for x in y)
        xs=features(a,d,rec)
        out.append(xs+[semantic(a,d,g,n,y)])
        if j%175==0:print(j,flush=True)
    packs=list(map(np.stack,zip(*out)))
    assert len(ds)==701 and all(np.isfinite(v).all() for v in packs)
    np.savez_compressed(OUT/'28-features.npz',*[v.astype('f4') for v in packs])
    print([v.shape for v in packs])
if __name__=='__main__':main()
