"""Independent text and coordinate recount, no threshold tuning and no held reader."""
import csv,hashlib,json,math,sys
from collections import Counter
from functools import lru_cache
import numpy as np
from tools.pivot_lab import path,read,rows,OUT
from tools.pivot_prepare import dump
from tools.swap_check import HEADER
from tools.extent_full5 import counts
from tools.claim_evaluate import evaluate_one
from tools.decision_trace import assign
from spanver.v7_inputs import components

SERIES=('local','rank','rescue','transfer','style','geometry','blend','retain','veto')
SUPPLEMENT='--supplement' in sys.argv
if SUPPLEMENT:SERIES+=('target','cost','trim','conf','syntax','pool')
def output(stem):return OUT/(('22-extra-' if SUPPLEMENT else '22-')+stem)
def csvfile(stem,table):
    if SUPPLEMENT:
        table=[row for row in table if row[0] in ('plan','baseline') or row[0].startswith(('target/','cost/','trim/','conf/','syntax/','pool/'))]
    with output(stem+'.csv').open('w',encoding='utf8',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows(table)
def metrics(x):
    f=lambda i:2*x[i]/max(1,2*x[i]+x[i+1]+x[i+2])
    r=lambda i:x[i+1]/max(1,x[i+1]+x[i+3])
    return [f(0),f(3),r(3),f(7),r(7),r(11)]
def main():
    data=rows()[:551]
    links=components(data)
    split=read(OUT/'22-split.json')
    folds={j:r['k'] for r in split for j in r['t']}
    for r in split:
        assert len(set(r['t']+r['c']+r['train']))==len(r['t'])+len(r['c'])+len(r['train'])==551
    assert all(len({folds[i] for i in g})==1 for g in links)
    labels={(i,j) for i,d in enumerate(data) for j in range(len(d['spans']))}
    assert len(labels)==213
    wide={(int(x['i']),int(x['gold_j'])) for x in csv.DictReader((OUT/'21-fp.csv').open(encoding='utf8')) if x['cause']=='wide'}
    top={(int(x['i']),int(x['j'])) for x in csv.DictReader((OUT/'21-fn.csv').open(encoding='utf8')) if x['cause']=='only_cut'}
    assert len(wide)==24 and len(top)==61
    before=read(OUT/'21-cover-coords.json')['unanimous']
    @lru_cache(None)
    def one(i,coords):
        assert len(set(coords))==len(coords)
        assert all(0<=l<=h<len(data[i]['model_output']) for l,h in coords)
        pp=[dict(start=l,end=h) for l,h in coords]
        extra,outside,_=evaluate_one(data[i],pp)
        return counts(data[i],pp)+extra.tolist()+[outside],set((i,j) for j in assign(pp,data[i]['spans']))
    def flat(i,p):return one(i,tuple(map(tuple,p)))
    base=set().union(*(flat(i,p)[1] for i,p in enumerate(before)))
    assert len(base)==83 and len(base&wide)==5 and len(base&top)==6
    head=['plan',*HEADER,'SpanF1','TokenF1','TokenFPR','AnswerF1','AnswerFPR','CandidateFPR','valid','strict','val_choice']
    extra='pred need_TP need_swaps regained lost deltaTP deltaFP wide_hits top_hits wide_new top_new wide_lost top_lost clean_FP other_FP'.split()
    results=[head+extra];dev=[head]
    block=[['plan','fold','pairs',*HEADER]]
    seen=set();found=set();matrices={};changes={}
    def basic(name,x,chosen):
        y=metrics(x)
        valid=y[1]>=.50 and y[2]<=.35 and y[3]>=.5 and y[4]<=.4 and y[5]<=.40
        strict=valid and x[0]>=83 and x[1]<=105
        return [name,*x,*y,int(valid),int(strict),int(chosen)]
    def verify(name,pred,m,selected):
        assert len(pred)==551
        seen.add(hashlib.sha256(json.dumps(pred,separators=(',',':')).encode()).hexdigest())
        vals=np.zeros((5,16),int);matched=set();clean=0;mat=[]
        for i,p in enumerate(pred):
            v,h=flat(i,p)
            matched.update(h)
            mat.append(v[:3])
            clean+=v[1] if not data[i]['spans'] else 0
            vals[folds[i]]+=v
        matrices[name]=np.array(mat)
        raw=vals.sum(axis=0).tolist()
        assert len(matched)==raw[0] and raw==m['raw'] and vals.tolist()==m['folds'],name
        assert abs(metrics(raw)[0]-m['span'])<1e-12
        for k,v in enumerate(vals.tolist()):
            block.append([name,k,len(split[k]['t']),*v])
        tp,fp,fn=raw[:3];need=math.ceil((213+tp+fp)/4)
        found.update(matched)
        g=matched-base;q=base-matched
        if 'back' in m:
            assert m['back']==len(g) and m['lost']==len(q)
        results.append(basic(name,raw,selected)+[tp+fp,need,need-tp,len(g),len(q),tp-83,fp-105,
          len(wide&matched),len(top&matched),len(wide&g),len(top&g),len(wide&q),len(top&q),clean,fp-clean])
        changes[name]=dict(new=sorted(g),lost=sorted(q),wide=sorted(wide&matched),top=sorted(top&matched))
    verify('baseline',before,read(OUT/'21-cover-final.json')['results']['unanimous'],False)
    for group in SERIES:
        lock=read(path(group));checks=read(OUT/f'22-{group}.json')
        if group=='local':dev.append(basic('baseline',lock['base']['raw'],False))
        assert checks['lock']==hashlib.sha256(path(group).read_text('utf8').encode()).hexdigest()
        records=read(OUT/f'22-{group}-coords.json')
        assert checks['chosen']==lock['chosen']
        assert set(records)==set(checks['results'])==set(lock['plans'])
        for key,record in records.items():
            tag=group+'/'+key;selected=key==lock['chosen']
            d=lock['plans'][key]
            dev.append(basic(tag,d['raw'],selected))
            verify(tag,record,checks['results'][key],selected)
        print(group,len(records),flush=True)
    for line in dev[1:]:
        line[-2]=int(line[-3] and line[1]>=81 and line[2]<=108)
    csvfile('results',results);csvfile('validation',dev);csvfile('folds',block)
    output('recovered.json').write_text(json.dumps(changes,separators=(',',':'))+'\n','utf8')
    variants=len(matrices)-1
    info=dict(variants=variants,unique_with_base=len(seen),groups=len(links),in_union=len(found),
              wide_in_union=len(found&wide),top_in_union=len(found&top),missed_by_all=len(labels-found))
    gen=np.random.default_rng(22001178)
    sample=np.zeros((10000,len(links)),np.int16)
    for k in range(5):
        ix=[i for i,g in enumerate(links) if folds[g[0]]==k]
        sample[:,ix]=gen.multinomial(len(ix),[1/len(ix)]*len(ix),size=len(sample))
    sample=sample.astype(np.float32)
    results_by_name={}
    for name,x in matrices.items():
        b=np.array([x[g].sum(axis=0) for g in links],dtype=np.float32)
        tp,fp,fn=(sample@b).astype(float).T
        s=2*tp/(2*tp+fp+fn)
        if name=='baseline':base_sample=s
        results_by_name[name]=np.quantile(s-base_sample,[.025,.5,.975]).tolist()
    dump(output('verified.json'),info)
    dump(output('bootstrap.json'),dict(seed=22001178,n=10000,difference=results_by_name))
    print(info)
if __name__=='__main__':main()
