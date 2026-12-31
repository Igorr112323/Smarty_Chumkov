"""Recount signed, already frozen predictions and quantify paired gains/losses.

No fitting or search. This supplementary check uses only data64.source_train()
and the unmodified evaluator. No row identifiers or individual cases are emitted.
"""
from pathlib import Path
import os,sys,collections
D=Path(__file__).resolve().parent;W=D.parent
assert __debug__ and sys.dont_write_bytecode and Path.cwd()==D and D==Path('F:/Smarty_Chumkov_work/work/w64/xgb')
assert Path(os.environ['TMP']).resolve().is_relative_to(D)
def offline(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','os.system'):raise PermissionError('XGB comparison offline')
    if event=='open' and not isinstance(args[0],int) and args[2]&(os.O_WRONLY|os.O_RDWR|os.O_TRUNC|os.O_CREAT|os.O_APPEND):
        p=Path(os.fsdecode(args[0])).resolve()
        if os.fsdecode(args[0]).casefold()!=os.devnull.casefold() and not p.is_relative_to(D):raise PermissionError('XGB scope')
sys.addaudithook(offline)
sys.path[:0]=[str(D),str(W)]
from flow64 import *

def diff(counter,old,new,orig,output):
    counter['pairs']+=1
    counter['changed']+=int(orig!=output)
    counter['answer_changed']+=int(bool(orig)!=bool(output))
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

def main():
    assert sha(D/'start.json')=='73e12ede12a0668bcb1ad965fb63f0a50ad1459799127eccc620fd0dd1028c37'
    for path,h in read(D/'start.json')['inputs'].items():assert sha(W/path)==h
    audit=read(D/'audit.json');stats=read(D/'results.json')
    assert audit['complete']==sha(D/'complete.json') and audit['results']==sha(D/'results.json')
    assert sha(D/'local/coords.json')==stats['local_coords']
    assert sha(D/'lock.json')==stats['lock']
    frozen=read(D/'lock.json');menu=read(D/'menu.json')['menu']
    predictions=read(D/'local/coords.json')
    g,_,_,splits,groups,_=source_train()
    assert len(g)==551 and len(groups)==533
    groups_out={};calls=entries=0
    scenarios={}
    for label,runs in predictions.items():
        scheme,stage=label.split('.')
        assert set(runs)==set(stats['metrics'][label])
        scenarios[label]={k:[[0]*25 for _ in range(5)] for k in runs}
        groups_out[label]={k:collections.defaultdict(collections.Counter) for k in runs}
    diag=frozen['diagnostics']
    best=str(diag['new_M'])
    matched={str(j) for code,j in diag.items() if '_same' in code}
    for i,row in enumerate(g):
        memo={}
        kind=category(row)
        for label,runs in predictions.items():
            scheme,stage=label.split('.')
            k=(splits[scheme][i]-int(stage=='C'))%5
            role_ids=role(splits[scheme],k)
            assert i in role_ids[1 if stage=='C' else 2]
            val={}
            for j,answers in runs.items():
                result=tuple(map(tuple,answers[i]))
                if result not in memo:
                    memo[result]=contribution(row,result)
                    calls+=1
                v=memo[result]
                assert len(v)==25
                entries+=1
                val[j]=(result,v)
                accum=scenarios[label][j][k]
                for c,z in enumerate(v):accum[c]+=int(z)
            for j,(out,new) in val.items():
                idx=frozen['nested'][j[-1]][scheme][k] if j.startswith('nested') else int(j)
                parent=str(menu[idx][0])
                if idx in (2,3,4):parent='0'
                assert bool(out)==bool(val[parent][0])
                counters=groups_out[label][j]
                for prefix,ref in [('XX1208','2'),('parent',parent)]+([('new_M',best)] if j in matched else []):
                    orig,old=val[ref]
                    diff(counters[prefix],old,new,orig,out)
                    if prefix=='XX1208':diff(counters[prefix+'/'+kind],old,new,orig,out)
    for label,methods in scenarios.items():
        for j,folds in methods.items():
            target=stats['metrics'][label][j]
            assert folds==target['folds'] and [sum(t) for t in zip(*folds)]==target['total']
            q=groups_out[label][j]
            assert q['parent']['answer_changed']==0
            assert q['XX1208']['strict_tp_new']==target['total'][8]
            for key,v in q['XX1208'].items():
                assert sum(q['XX1208/'+z][key] for z in ('negative','wide','local'))==v
            for t in q.values():
                for key in t:
                    if key.endswith('_plus'):
                        prefix=key[:-4]
                        assert t[prefix+'old']+t[key]-t[prefix+'minus']==t[prefix+'new']
    note=dict(version='1.0.0',source=sha(Path(__file__)),audit=sha(D/'audit.json'),recount=read(D/'results.json')['local_coords'],
         stage='open_train_only',scenarios=groups_out,entries=entries,calls=calls,
         pairing='XX1208 versus each, parent versus each, best new M versus previously fixed ablations',
         selectors=frozen['chosen'],new_m=best,predeclared_matches=sorted(matched))
    print('XGB checked entries',entries,'unique evaluator calls',calls,'digest',write_json(D/'compare.json',note))
if __name__=='__main__':main()
