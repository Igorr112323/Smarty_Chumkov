"""Recount signed, already frozen predictions and quantify paired gains/losses.

No fitting or search. This supplementary check uses only data64.source_train()
and the unmodified evaluator. No row identifiers or individual cases are emitted.
"""
from pathlib import Path
import os,sys,collections
D=Path(__file__).resolve().parent;W=D.parent
assert __debug__ and sys.dont_write_bytecode and Path.cwd()==D and D==Path('F:/Smarty_Chumkov_work/work/w64/xgq')
assert Path(os.environ['TMP']).resolve().is_relative_to(D)
def offline(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','os.system'):raise PermissionError('XGQ comparison offline')
    if event=='open' and not isinstance(args[0],int) and args[2]&(os.O_WRONLY|os.O_RDWR|os.O_TRUNC|os.O_CREAT|os.O_APPEND):
        p=Path(os.fsdecode(args[0])).resolve()
        if os.fsdecode(args[0]).casefold()!=os.devnull.casefold() and not p.is_relative_to(D):raise PermissionError('XGQ scope')
sys.addaudithook(offline)
sys.path[:0]=[str(D),str(W)]
from flow64 import *
import importlib.util
spec=importlib.util.spec_from_file_location('xgqcmp',D/'core/spanver/__init__.py')
pkg=importlib.util.module_from_spec(spec)
sys.modules['xgqcmp']=pkg;spec.loader.exec_module(pkg)
from xgqcmp import xx64 as xx
assert Path(xx.__file__).resolve()==D/'core/spanver/xx64.py'

def novelty(row):
    cache={}
    base=xx._support(xx.xm.clean_document(row['document_text']))[1]
    words=[xx.ground._norm(token.group(),cache) for token in xx.ground._TOK.finditer(row['model_output'])]
    assert words
    return ('low' if 4*sum(t[1] not in base for t in words)<=len(words) else 'high'),len(words)


def diff(counter,old,new,orig,output):
    counter['pairs']+=1
    counter['changed']+=int(orig!=output)
    counter['original_count']+=len(orig);counter['output_count']+=len(output)
    counter['new_multi']+=int(len(orig)<=1<len(output))
    counter['output_multi']+=int(len(output)>1)
    counter['original_multi']+=int(len(orig)>1)
    counter['answer_changed']+=int(bool(orig)!=bool(output))
    counter['added']+=int(not orig and bool(output))
    counter['removed']+=int(bool(orig) and not output)
    counter['relocated']+=int(bool(orig) and bool(output) and orig!=output)
    counter['actual_positive']+=new[16]+new[18]
    def length(seq):return sum(y-x+1 for x,y in seq)
    h0,h1=map(length,[orig,output])
    counter['shorter']+=h1<h0;counter['longer']+=h1>h0
    counter['before_chars']+=h0;counter['after_chars']+=h1
    for key,v in [('coverage',0),('one',4),('strict',8),('token',12),('answer',16),('candidate',20)]:
        for stage,idx in [('tp',v),('fp',v+1)]:
            change=new[idx]-old[idx]
            counter[key+'_'+stage+'_plus']+=max(change,0)
            counter[key+'_'+stage+'_minus']+=max(-change,0)
            counter[key+'_'+stage+'_old']+=old[idx]
            counter[key+'_'+stage+'_new']+=new[idx]
    counter['outside_old']+=old[24];counter['outside_new']+=new[24]

def category(r):
    if not r['spans']:return 'negative'
    a=r['model_output'];lo=len(a)-len(a.lstrip());hi=len(a.rstrip())-1
    if any(2*(min(hi,z['end'])-max(lo,z['start'])+1)>=hi-lo+1 for z in r['spans']):return 'wide'
    return 'local'

def shortfall(record,a,b,c=None,d=None):
    t,p,n,tn=record
    f=max(0,(a*(2*t+p+n)+2*b-1)//(2*b)-t)
    r=max(0,p-(tn+p)*c//d) if c is not None else 0
    m=max(f,r)
    assert ((2*b*(t+m)>=a*(2*t+p+n)) and (c is None or d*(p-m)<=c*(tn+p)))
    if m:assert 2*b*(t+m-1)<a*(2*t+p+n) or (c is not None and d*(p-m+1)>c*(tn+p))
    return dict(F1_tp_gap=f,FPR_fp_gap=r if c is not None else None,required=m,possible_by_counts=m<=min(p,n))
def bounds(v,cap):
    hit,covered=cap
    gt=v[8]+v[10];pred=v[8]+v[9]
    assert v[8]<=hit<=min(gt,pred)
    gt_tokens=v[12]+v[14]
    assert v[12]<=covered<=gt_tokens
    return dict(strict_max_matches=hit,strict_bound=str(F(2*hit,gt+pred) if gt+pred else F(0)),
          token_max_hits=covered,token_bound=str(F(2*covered,gt_tokens+covered) if gt_tokens+covered else F(0)),
          M1=shortfall(v[8:12],11,20),M2_M4=shortfall(v[12:16],29,50,7,20),M3_M5=shortfall(v[16:20],13,20,3,10))
def main():
    assert sha(D/'start.json')=='3db3c0ed49ac0a3b002ca942242b1b88f2b5e708b181ee3f8b792f5a049a8773'
    for path,h in read(D/'start.json')['inputs'].items():assert sha(W/path)==h
    audit=read(D/'audit.json');stats=read(D/'results.json')
    assert audit['complete']==sha(D/'complete.json') and audit['results']==sha(D/'results.json')
    assert sha(D/'local/coords.json')==stats['local_coords']
    assert sha(D/'lock.json')==stats['lock']
    frozen=read(D/'lock.json');menu=read(D/'menu.json')['menu']
    predictions=read(D/'local/coords.json')
    g,none,_,splits,groups,_=source_train()
    assert none==[] and all(row['split']=='train' for row in g)
    assert splits==read(D/'local/fold-indices.json')['splits']
    assert len(g)==551 and len(groups)==533
    groups_out={};calls=entries=0
    scenarios={};attainable={};caps={}
    for label,runs in predictions.items():
        scheme,stage=label.split('.')
        assert set(runs)==set(stats['metrics'][label])
        scenarios[label]={k:[[0]*25 for _ in range(5)] for k in runs}
        caps[label]={k:[[0,0] for _ in range(5)] for k in runs}
        attainable[label]={}
        groups_out[label]={k:collections.defaultdict(collections.Counter) for k in runs}
    diag=frozen['diagnostics']
    best=str(diag['new_M'])
    matched={str(j) for code,j in diag.items() if code.startswith('paired_')}
    prior=collections.Counter();kinds=collections.Counter()
    for i,row in enumerate(g):
        memo={}
        kind=category(row);kinds[kind]+=1
        col,n=novelty(row)
        prior[col]+=1
        for label,runs in predictions.items():
            scheme,stage=label.split('.')
            k=(splits[scheme][i]-int(stage=='C'))%5
            role_ids=role(splits[scheme],k)
            assert i in role_ids[1 if stage=='C' else 2]
            val={}
            for j,answers in runs.items():
                result=tuple(map(tuple,answers[i]))
                if result not in memo:
                    memo[result]=tuple(map(int,contribution(row,result)))
                    calls+=1
                v=memo[result]
                assert len(v)==25 and sum(v[12:16])==n
                assert len(row['spans'])==v[8]+v[10] and len(result)==v[8]+v[9]
                caps[label][j][k][0]+=min(len(row['spans']),len(result))
                caps[label][j][k][1]+=int(bool(result))*(v[12]+v[14])
                entries+=1
                val[j]=(result,v)
                accum=scenarios[label][j][k]
                for c,z in enumerate(v):accum[c]+=int(z)
            for j,(out,new) in val.items():
                idx=frozen['nested'][j[-1]][scheme][k] if j.startswith('nested') else int(j)
                parent=str(6-menu[idx][0]) if idx>=7 else str(idx)
                counters=groups_out[label][j]
                refs=[('XGN81','6'),('XGJ799','5'),('parent',parent)]
                if j in matched:refs.append(('new_M',best))
                for prefix,ref in refs:
                    orig,old=val[ref]
                    diff(counters[prefix],old,new,orig,out)
                    diff(counters[prefix+'/'+col],old,new,orig,out)
                    if prefix in ('XGN81','XGJ799'):diff(counters[prefix+'/'+kind],old,new,orig,out)
                    if orig!=out:
                        name='added' if not orig else 'removed' if not out else 'relocated'
                        diff(counters[prefix+'/'+name],old,new,orig,out)
                    if prefix=='parent' and idx>=7:
                        mode=menu[idx][-1]
                        if mode==0:assert bool(orig)==bool(out)
                        if mode in (1,2):assert not orig or out
                        if mode==2 and orig:assert orig==out
                        if orig!=out and out:assert len(out)==1
    for label,methods in scenarios.items():
        for j,folds in methods.items():
            target=stats['metrics'][label][j]
            assert folds==target['folds'] and [sum(t) for t in zip(*folds)]==target['total']
            cells=caps[label][j]
            attainable[label][j]=dict(folds=[bounds(v,c) for v,c in zip(folds,cells,strict=True)],
                 micro=bounds(target['total'],list(map(sum,zip(*cells,strict=True)))))
            q=groups_out[label][j]
            for prefix in ('XGN81','XGJ799','parent'):
                top=q[prefix]
                assert top['output_count']==target['total'][8]+target['total'][9]
                assert top['strict_tp_new']==target['total'][8]
                assert top['answer_changed']==top['added']+top['removed']
                assert top['answer_changed']+top['relocated']==top['changed']
                for key,v in top.items():
                    assert sum(q[prefix+'/'+z][key] for z in ('low','high'))==v
                    if prefix in ('XGN81','XGJ799'):assert sum(q[prefix+'/'+z][key] for z in ('negative','wide','local'))==v
                    if key.endswith(('_plus','_minus')):
                        assert sum(q.get(prefix+'/'+z,{}).get(key,0) for z in ('added','removed','relocated'))==v
            for t in q.values():
                for key in t:
                    if key.endswith('_plus'):
                        prefix=key[:-4]
                        assert t[prefix+'old']+t[key]-t[prefix+'minus']==t[prefix+'new']
    for family,index,control in [('xgj','799','5'),('xgn','81','6')]:
        reference=read(W/family/'results.json')
        assert sha(W/family/'results.json')==read(W/family/'complete.json')['results']
        for label in scenarios:assert reference['metrics'][label][index]==stats['metrics'][label][control]
    assert kinds==dict(wide=139,local=56,negative=356)
    upper=write_json(D/'bounds.json',dict(source=sha(Path(__file__)),plan=sha(D/'plan.md'),audit=sha(D/'audit.json'),
         results=sha(D/'results.json'),reason='optimistic inequalities only, no simulated output',scenarios=attainable))
    note=dict(bounds=upper,version='1.0.0',source=sha(Path(__file__)),audit=sha(D/'audit.json'),recount=read(D/'results.json')['local_coords'],
         stage='open_train_only',scenarios=groups_out,entries=entries,calls=calls,
         pairing='XGN81 and XGJ799 versus each, parent versus each, best new M versus previously fixed ablations',
         selectors=frozen['chosen'],new_m=best,novelty=prior,kinds=kinds,predeclared_matches=sorted(matched))
    print('XGQ checked entries',entries,'unique evaluator calls',calls,'digest',write_json(D/'compare.json',note))
if __name__=='__main__':main()
