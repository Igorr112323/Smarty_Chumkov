"""Raw 5-fold totals and a separate coordinate-based audit. No protected split reader."""
from pathlib import Path
from tools.pivot_prepare import cache,rows,OUT,read,dump,store
from tools.swap_eval import Meter,summarize
from tools.extent_full5 import counts
from tools.claim_evaluate import evaluate_one
from tools.decision_trace import assign
from spanver.v7_inputs import components
from functools import lru_cache
import json,csv,math,hashlib
import numpy as np

def path(name):return Path('tools/cross23_'+name+'_lock.json')
def data(tag):
    ds=rows();bags=cache('cross23-'+tag)
    return Meter(ds),bags

def storelock(name,plans,selection):
    x=dict(chosen=selection,plans=plans)
    path(name).write_text(json.dumps(x,separators=(',',':'))+'\n','utf8')
    for n,d in plans.items():
        y=d['val']
        print(n,y['raw'][:3],round(y['span'],4),round(y['token'],4),round(y['token_fpr'],4),flush=True)
def rawformat(raw):
    s=summarize(raw)
    return [*raw,*[round(s[q],9) for q in ('span','token','token_fpr','answer','answer_fpr','candidate_fpr')],int(s['valid'])]
def measure(name,producer):
    lock=read(path(name))
    if set(lock['plans'])&{'safe','robust'}:
        raise ValueError('Variant name already reserved for a reference policy')
    ds=rows()
    wide,weak=[{(x['i'],x['j']) for x in read(OUT/'23-diagnostic.json')[group]['rows']} for group in ('wide','only_cut')]
    @lru_cache(None)
    def one(i,coords):
        a=ds[i]['model_output']
        assert all(0<=l<=h<len(a) for l,h in coords) and len(set(coords))==len(coords)
        spans=[dict(start=l,end=h) for l,h in coords]
        hits=assign(spans,ds[i]['spans'])
        add,outside,_=evaluate_one(ds[i],spans)
        return counts(ds[i],spans)+add.tolist()+[outside],{(i,j) for j in hits}
    label='TP FP FN token_TP token_FP token_FN token_TN answer_TP answer_FP answer_FN answer_TN cand_TP cand_FP cand_FN cand_TN outside SpanF1 TokenF1 TokenFPR AnswerF1 AnswerFPR CandidateFPR valid'.split()
    scores=[['plan','split','preselected',*label,'P','needed','gap','back','lost','wide','weak','clean_fp','wrong_location']]
    matrix=[['plan','split','fold','pairs',*label]]
    coords={}
    docgroups=components(ds[:551])
    for tag in ('t','c'):
        m,bags=data(tag);folds={i:k for k,i,p in bags}
        assert len(folds)==len(bags)==551 and all(len({folds[j] for j in group})==1 for group in docgroups)
        eval_fn=producer(tag,m,bags)
        coords[tag]={}
        for key in ('safe','robust',*lock['plans']):
            pp=[p[key] for k,i,p in bags] if key in ('safe','robust') else eval_fn(lock['plans'][key]['cfg'])
            value,h=m.measure(bags,pp,True)
            ordered=[None]*551;fold=np.zeros((5,16),int);hits=set();clean=0
            for (k,i,p),q in zip(bags,pp,strict=True):
                ordered[i]=q
                v,found=one(i,tuple(map(tuple,q)))
                hits.update(found);fold[k]+=v
                if not ds[i]['spans']:clean+=v[1]
            assert len(hits)==value['raw'][0] and value['folds']==fold.tolist() and fold.sum(axis=0).tolist()==value['raw']
            if key=='safe':base=hits
            for k,vector in enumerate(fold.tolist()):matrix.append([key,tag,k+1,sum(x==k for x in folds.values()),*rawformat(vector)])
            x=value['raw'];assert x[0]+x[2]==213
            n=x[0]+x[1];needed=math.ceil((213+n)/4)
            scores.append([key,tag,int(key==lock['chosen']),*rawformat(x),n,needed,needed-x[0],
                    len(hits-base),len(base-hits),len(hits&wide),len(hits&weak),clean,x[1]-clean])
            coords[tag][key]=ordered
            if key==lock['chosen'] or key in ('safe','robust'):
                print(key,tag,x[:3],round(value['span'],5),round(value['token'],5),round(value['token_fpr'],5),value['valid'],flush=True)
    for suffix,lines in [('scores',scores),('folds',matrix)]:
        with (OUT/f'23-{name}-{suffix}.csv').open('w',encoding='utf8',newline='') as f:
            csv.writer(f,lineterminator='\n').writerows(lines)
    store('23-'+name+'-coords',coords)
    checksum=hashlib.sha256(path(name).read_text('utf8').encode()).hexdigest()
    dump(OUT/f'23-{name}-verification.json',dict(groups=len(docgroups),checked=2*(len(lock['plans'])+2),lock=checksum))
