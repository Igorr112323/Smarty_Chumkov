"""Recount study 21 from coordinates with the pre-existing protocol implementation."""
from pathlib import Path
from functools import lru_cache
from collections import Counter
import json,csv,hashlib
import numpy as np
from tools.swap_eval import rows,summarize,lockfile,OUT,read,save
from tools.extent_full5 import counts
from tools.claim_evaluate import evaluate_one
from tools.decision_trace import assign
from spanver.v7_inputs import components

SERIES=('first','guard','transfer','curve','budget','committee','exchange','units','cover','joint','reserve')
HEADER='TP FP FN token_TP token_FP token_FN token_TN answer_TP answer_FP answer_FN answer_TN cand_TP cand_FP cand_FN cand_TN outside'.split()
def write(name,values):
    with (OUT/f'21-{name}.csv').open('w',encoding='utf8',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows(values)
def row(tag,m):
    return [tag,*m['raw'],m['P'],m['need'],m['span'],m['token'],m['token_fpr'],
            m['answer'],m['answer_fpr'],m['candidate_fpr'],int(m['valid'])]

def main():
    data=rows()[:551]
    graph=read(OUT/'mass-coords-2.json')
    fold=[int(graph[str(i)]['fold']) for i in range(551)]
    groups=components(data)
    assert all(len({fold[i] for i in g})==1 for g in groups)
    @lru_cache(None)
    def one(i,lr):
        pp=[dict(start=l,end=h) for l,h in lr]
        vec,outside,_=evaluate_one(data[i],pp)
        return counts(data[i],pp)+vec.tolist()+[outside],set(assign(pp,data[i]['spans']))
    before=read(OUT/'prec-sixth-coords.json')['cost-long']
    base=[one(i,tuple(map(tuple,pp)))[1] for i,pp in enumerate(before)]
    fp={int(r['i']):r['cause'] for r in csv.DictReader((OUT/'21-fp.csv').open(encoding='utf8'))}
    fn={(int(r['i']),int(r['j'])):r['cause'] for r in csv.DictReader((OUT/'21-fn.csv').open(encoding='utf8'))}
    assert len(fp)==111 and len(fn)==139
    common=['plan',*HEADER,'pred','need_TP','SpanF1','TokenF1','TokenFPR','AnswerF1','AnswerFPR','CandidateFPR','eligible']
    total=[common+'val_leader regained lost delta_FP from_overlap from_disjoint from_silent on_cleanFP on_errorFP'.split()]
    dev=[common+['val_leader']]
    byfold=[['plan','fold','pairs',*HEADER]]
    union=set()
    distinct=set()
    initial=read(OUT/'21-first-final.json')['baseline']
    valref=read(lockfile('first'))['control']
    dev.append(row('baseline',valref)+[0])
    matrices={};diagnostics={}
    def process(n,output,m,leader):
        assert len(output)==len(data)
        raw=np.zeros((5,16),dtype=int)
        events=Counter();miss=Counter();gain=Counter()
        allcost=[]
        distinct.add(hashlib.sha256(json.dumps(output,separators=(',',':')).encode()).hexdigest())
        for i,p in enumerate(output):
            cost,correct=one(i,tuple(map(tuple,p)))
            allcost.append(cost)
            raw[fold[i]]+=cost
            for j in correct:
                union.add((i,j))
            events['regained']+=len(correct-base[i])
            events['lost']+=len(base[i]-correct)
            events['on_errorFP' if data[i]['spans'] else 'on_cleanFP']+=cost[1]
            for j in correct-base[i]:
                gain[fn[i,j]]+=1
                events[{'wide':'from_overlap','short':'from_overlap','shift':'from_overlap',
                    'disjoint':'from_disjoint'}.get(fp.get(i),'from_silent')]+=1
            for j in set(range(len(data[i]['spans'])))-correct:
                miss[fn.get((i,j),'lost_old_TP')]+=1
        assert raw.tolist()==m['folds'] and raw.sum(axis=0).tolist()==m['raw']
        if 'recovered' in m:
            assert m['recovered']==events['regained'] and m['lost']==events['lost']
        assert events['regained']-events['lost']==m['raw'][0]-74
        assert events['from_overlap']+events['from_disjoint']+events['from_silent']==events['regained']
        for k,r in enumerate(raw.tolist()):
            byfold.append([n,k,fold.count(k),*r])
        total.append(row(n,m)+[int(leader),events['regained'],events['lost'],m['raw'][1]-111,
                  events['from_overlap'],events['from_disjoint'],events['from_silent'],events['on_cleanFP'],events['on_errorFP']])
        diagnostics[n]=dict(changes=events,recovered=gain,remaining=miss)
        matrices[n]=np.array(allcost)
    process('baseline',before,initial,False)
    for branch in SERIES:
        path=lockfile(branch)
        lock=read(path)
        measures=read(OUT/f'21-{branch}-final.json')
        coords=read(OUT/f'21-{branch}-coords.json')
        assert measures['hash']==hashlib.sha256(path.read_text('utf8').encode()).hexdigest()
        assert set(measures['results'])==set(lock['validation'])==set(coords)
        for key,m in measures['results'].items():
            name=branch+'/'+key; selected=key==lock['chosen']
            process(name,coords[key],m,selected)
            dev.append(row(name,lock['validation'][key])+[int(selected)])
        print(branch,len(coords),flush=True)
    write('results',total);write('validation',dev);write('folds',byfold)
    save('changes',diagnostics)
    names=['baseline','guard/same_count','transfer/return-science','budget/priority','committee/stable']
    names.extend(tag for tag in matrices if tag.startswith(("units/","cover/","joint/","reserve/")))
    block=np.hstack([matrices[n][:,:7] for n in names])
    agg=np.array([block[g].sum(axis=0) for g in groups],float)
    gen=np.random.default_rng(21117812)
    boot=np.zeros((10000,block.shape[1]))
    for k in range(5):
        ids=[j for j,g in enumerate(groups) if fold[g[0]]==k]
        draws=gen.multinomial(len(ids),[1./len(ids)]*len(ids),size=len(boot))
        boot+=draws@agg[ids]
    v=boot.reshape(len(boot),len(names),7)
    f1=2*v[:,:,0]/(2*v[:,:,0]+v[:,:,1]+v[:,:,2])
    estimates={n:np.quantile(f1[:,j]-f1[:,0],[.025,.5,.975]).tolist() for j,n in enumerate(names)}
    unfound=Counter(fn[q] for q in fn if q not in union)
    reachable=Counter(fp.get(i,'silent') for i,j in fn if (i,j) in union)
    save('verified',dict(missed_by_all=unfound,recovered_somewhere=reachable,variants=len(total)-2,unique_including_base=len(distinct),groups=len(groups),
          sample_size=list(map(fold.count,range(5))),gold_found_in_union=len(union),
          seed=21117812,draws=len(boot),delta_intervals=estimates))
    print('verified',len(total)-2,len(distinct),len(union))
if __name__=='__main__':
    main()
