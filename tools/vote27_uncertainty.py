"""Paired resampling of saved predictions. No model selection or inference."""
import numpy as np
from spanver.v7_inputs import components
from tools.cross23_meter import OUT,rows,read,dump,assign
from collections import Counter

def sample(rows,coords):
    found=set()
    raw=[];causes=Counter()
    for i,(r,pp) in enumerate(zip(rows,coords,strict=True)):
        gold=r['spans']
        pred=[dict(start=l,end=h) for l,h in pp]
        hits=assign(pred,gold)
        found.update((i,j) for j in hits)
        tp=len(hits);fp=len(pred)-tp;fn=len(gold)-tp
        raw.append([tp,fp,fn])
        causes['fp_location' if gold else 'fp_clean']+=fp
        if fn:causes['fn_silent' if not pp else ('fn_location' if not hits else 'fn_extra')]+=fn
    return np.asarray(raw),found,dict(causes)
def interval(x):
    return np.quantile(x,[.025,.975]).tolist()
def main():
    ds=rows()[:551];groups=components(ds);parts=read(OUT/'22-split.json')
    assert len(groups)==533
    n=10000;seed=270117812;rng=np.random.default_rng(seed)
    f=np.zeros((n,len(groups)),np.int16)
    for part in parts:
        j=[k for k,g in enumerate(groups) if g[0] in part['t']]
        assert all(set(groups[k])<=set(part['t']) for k in j)
        f[:,j]=rng.multinomial(len(j),np.full(len(j),1./len(j)),size=n)
    assert np.all(f.sum(1)==len(groups))
    report=dict(groups=len(groups),draws=n,seed=seed,studies={})
    for study in ['24','25','26']:
        scores=read(OUT/(study+'-scores.json'));coords=read(OUT/(study+'-coords.json'))
        rec={};hits={};span={}
        for tag,pp in coords.items():
            raw,found,causes=sample(ds,pp)
            assert raw.sum(0).tolist()==scores[tag]['raw'][:3]
            hits[tag]=found
            vec=np.stack([raw[g].sum(0) for g in groups])
            tp,fp,fn=(f@vec).T
            span[tag]=2*tp/(2*tp+fp+fn)
            rec[tag]=dict(span95=interval(span[tag]),causes=causes)
        rec['same_coords']=sum(x==y for x,y in zip(coords['t'],coords['c'],strict=True))
        rec['same_answer']=sum(bool(x)==bool(y) for x,y in zip(coords['t'],coords['c'],strict=True))
        rec['common_tp']=len(hits['t']&hits['c'])
        rec['only_t']=len(hits['t']-hits['c']);rec['only_c']=len(hits['c']-hits['t'])
        rec['diff95']=interval(span['t']-span['c'])
        report['studies'][study]=rec
        print(study,rec['same_coords'],rec['common_tp'],rec['t']['span95'],rec['c']['span95'])
    dump(OUT/'27-uncertainty.json',report)
if __name__=='__main__':main()
