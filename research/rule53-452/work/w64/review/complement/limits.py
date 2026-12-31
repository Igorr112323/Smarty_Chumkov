"""Exact action-space bounds on C. Every bound uses unavailable gold, never a predictor."""
from pathlib import Path
import json,os,sys,re,itertools,math,collections,random
D=Path(__file__).resolve().parent;W=D.parents[1]
sys.path.insert(0,str(W))
from flow64 import *
PLAN='9bc1bd546da963a6ec3fd0a8758fa4917cc61616519d037a031ee703cf7f19d1'
FAMS='xa xb xc xd xe xf xg xh xi xj xk xl xm xn xs xo xp xq xr xtb xu xv xw xx xy xz xga xgb xgc xgd xge xgf xgg xgh xgj'.split()
NEAR='xgj xgh xgg xgf xge xgd xga xz'.split()
EXT=NEAR+'xx xp xm xi xn xr xv xw xu xy'.split()
SETS={'J':['xgj'],'recent':NEAR,'plus':EXT,'portable':[f for f in FAMS if f!='xh'],'all':FAMS}
LEVEL={0:'coverage',4:'one_to_one',8:'strict_iou',12:'tokens',16:'answers',20:'candidates'}
def decode(p,panel,key):
    raw=p.read_bytes()
    start=b'"'+panel.encode()+b'":'
    stop=b',"'+panel[:-1].encode()+b'T":'
    assert raw.count(start)==raw.count(stop)==1
    return json.loads(raw[raw.index(start)+len(start):raw.index(stop)])[key]
def micro(vectors):
    return tuple(map(sum,zip(*vectors,strict=True)))
def ratio(row,i):
    u=2*row[i];v=u+row[i+1]+row[i+2]
    return F(u,v or 1)
def upper(sets,i):
    r=F(0);journal=[]
    while True:
        a,b=r.numerator,r.denominator
        def value(t):return 2*(b-a)*t[i]-a*(t[i+1]+t[i+2])
        chosen=[max(opts,key=value) for opts in sets]
        total=micro(chosen);v=value(total)
        assert v==sum(max(map(value,opts)) for opts in sets)
        assert v>=0
        journal.append([str(r),v])
        nxt=ratio(total,i)
        if v==0:
            assert r==nxt
            return dict(value=str(r),trace=journal,total=total)
        assert nxt>r
        r=nxt
def toy():
    rng=random.Random(239)
    for _ in range(50):
        sets=[[tuple(rng.randrange(6) for _ in range(4)) for __ in range(rng.randrange(1,5))] for j in range(6)]
        assert F(upper(sets,0)['value'])==max(ratio(micro(actions),0) for actions in itertools.product(*sets))
    assert upper([[(0,0,0,1)]],0)['value']=='0'
    print('Brute-force 50 random instances and a zero denominator matched',flush=True)
def inventory():
    assert sha(D/'plan.md')==read(D/'registration.json')['plan']==PLAN
    assert read(D/'registration.json')['loader']==sha(W/'data64.py')
    assert len(set(FAMS))==len(FAMS)==35
    methods={};paths=[D/'plan.md',D/'registration.json',Path(__file__),W/'flow64.py',W/'data64.py',W/'plan.md']
    for fam in FAMS:
        d=W/fam
        paths.extend(d/p for p in ('plan.md','registration.json','start.json','training.json','lock.json','complete.json','results.json','local/coords.json'))
        proof=read(d/'registration.json')
        assert proof.get('plan',proof.get('plan_sha256'))==sha(d/'plan.md'),fam
        picked=read(d/'lock.json')
        assert picked['start']==sha(d/'start.json') and picked['training']==sha(d/'training.json')
        assert read(d/'complete.json')['results']==sha(d/'results.json')
        assert (fam=='xh')==bool(read(d/'complete.json').get('diagnostic_only'))
        methods[fam]=str(picked['chosen']['M'])
    return {p.relative_to(W).as_posix():sha(p) for p in paths},methods
def reconstruct(g,scheme,f,methods):
    scope=scheme+'.C'
    def coords(fam,key):return decode(W/fam/'local/coords.json',scope,key)
    rows=[];counts=[]
    saved={n:coords(n,j) for n,j in methods.items()}
    assert all(len(v)==551 for v in saved.values())
    for i,ex in enumerate(g):
        cache={}
        choices={}
        for n in FAMS:
            act=tuple(map(tuple,saved[n][i]))
            if act not in cache:
                z=tuple(map(int,contribution(ex,act)))
                assert len(z)==25 and z[8]+z[10]==len(ex['spans'])
                cache[act]=z
            choices[n]=(act,cache[act])
        rows.append(choices);counts.append(len(cache))
    totals={}
    for fam,j in methods.items():
        rec=decode(W/fam/'results.json',scope,j)
        assert digest(saved[fam])==rec['coords']
        v=[r[fam][1] for r in rows]
        folds=[micro([x for x,t in zip(v,f,strict=True) if (t-1)%5==k]) for k in range(5)]
        assert list(micro(v))==rec['total'] and list(map(list,folds))==rec['folds'],(fam,scope)
        totals[fam]=rec['total']
    print(scope,'methods',len(methods),'all original counters verified',sum(counts),flush=True)
    return rows,totals
def oracle(rows,names):
    fixed=[];free=[];groups=collections.defaultdict(collections.Counter);hist=collections.Counter()
    tally=collections.Counter();tally.update(dict(rows=0,all_off=0,all_on=0,unanimity=0,same_coords=0,all_on_negative=0,
                     all_off_positive=0,all_off_gold=0,multiple=0))
    for r in rows:
        prior=r['xgj'][0]
        j=r['xgj'][1]
        items=[r[n] for n in names]
        uniq={f:c for f,c in items}
        assert prior in uniq
        on=sum(bool(act) for act,_ in items)
        y=j[16]+j[18];ns=len(uniq)
        hist[ns]+=1
        tally.update(dict(rows=1,all_off=int(on==0),all_on=int(on==len(names)),
                     unanimity=int(on in (0,len(names))),same_coords=int(ns==1),all_on_negative=int(on==len(names) and not y),
                     all_off_positive=int(on==0 and y),all_off_gold=(j[8]+j[10]) if not on else 0,multiple=int(ns>1)))
        groups[on].update(dict(n=1,gold=j[8]+j[10],iou_tp=j[8],iou_fp=j[9],iou_fn=j[10],
                     answer_tp=j[16],answer_fp=j[17],answer_fn=j[18],answer_tn=j[19],one_action=int(ns==1),
                     token_tp=j[12],token_fp=j[13],token_fn=j[14],token_tn=j[15]))
        fixed.append([v for act,v in uniq.items() if bool(act)==bool(prior)])
        free.append(list(uniq.values()))
    assert tally['rows']==sum(hist.values())==551
    assert sum(v['n'] for v in groups.values())==551
    assert sum(v['gold'] for v in groups.values())==213
    record=dict(families=names,tallies=tally,frequency=hist,by_votes=groups)
    j=micro([r['xgj'][1] for r in rows])
    demand=max(0,math.ceil(F(11,20)*(2*j[8]+j[9]+j[10])/2)-j[8])
    for k,grid in [('same_answer_status',fixed),('any',free)]:
        maximal=sum(max(v[8] for v in opts) for opts in grid)
        bounds={tag:upper(grid,i) for i,tag in LEVEL.items()}
        assert all(F(bounds[tag]['value'])>=ratio(j,i) for i,tag in LEVEL.items())
        record[k]=dict(strict_available=maximal,strict_improvement=maximal-j[8],strict_unreachable=213-maximal,
              required_without_changing_denominator=demand,independent_maxima=bounds)
    assert record['any']['strict_available']>=record['same_answer_status']['strict_available']
    return record
def main():
    assert sys.argv[1:] in (['test'],['compute'])
    toy()
    pins,methods=inventory()
    if sys.argv[1]=='test':
        for fam,j in methods.items():
            for s in ['v7.C','gkf.C']:
                assert digest(decode(W/fam/'local/coords.json',s,j))==decode(W/fam/'results.json',s,j)['coords']
        print('C-only integrity',len(pins),flush=True)
        return
    lock(D/'start.json',dict(utc=now(),pins=pins,methods=methods))
    g,_,_,splits,groups,r=source_train()
    assert len(groups)==533
    panels={}
    for s,assign in splits.items():
        rows,totals=reconstruct(g,s,assign,methods)
        result={}
        for code,names in SETS.items():
            rec=oracle(rows,names);result[code]=rec
            print(s,code,'COMMON',rec['tallies']['same_coords'],'FIXED/ANY',*[str(rec[k]['strict_available'])+' '+rec[k]['independent_maxima']['strict_iou']['value'] for k in ('same_answer_status','any')],flush=True)
        panels[s+'.C']=dict(totals=totals,limits=result)
    assert (pins,methods)==inventory()
    log=dict(start=sha(D/'start.json'),protocol_version='1.0.0',assumes_gold=True,releasable=False,panels=panels)
    print('Aggregate only',write_json(D/'complete.json',log))
if __name__=='__main__':main()
