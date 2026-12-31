"""Recompute every C and T counter from approved train predictions and original evaluator."""
from pathlib import Path
import os,sys,collections
D=Path(__file__).resolve().parent
W=D.parent
sys.path[:0]=[str(D),str(W)]
from flow64 import *
from common63 import unpack
import interval64 as ci
V=Path(os.environ['WORK63'])
REFS={'ref61-raw':'raw','ref61-rule53':'p0_N','ref61-p5_N':'p5_N'}
PREVIOUS={'Q-18651':('Q','18651'),'AC-123':('AC','123'),'AE-10036':('AE','10036')}
SCOPES=['v7.C','v7.T','gkf.C','gkf.T']
def controls():
    log=read(W/'controls/control.json')
    assert log['source']==sha(W/'audit64.py') and log['registration']==sha(W/'registration.json') and log['checked_blocks']==144
    assert set(log['controls'])==set(REFS)|set(PREVIOUS)
    def raw(p):
        assert sha(V/p)==log['inputs'][p]
        return unpack(V/p)
    orig={s:raw('audit/'+s+'_control.z') for s in ('v7','gkf')}
    for name,k in REFS.items():
        yield name,'reference',{s:orig[s.split('.')[0]][s][k] for s in SCOPES},log['controls'][name]
    for name,(p,k) in PREVIOUS.items():
        x=raw(p+'/coords.z')
        yield name,'reference',{s:x[s][k] for s in SCOPES},log['controls'][name]
def eligible(folder):
    f=W/folder;d=read(f/'lock.json')
    allowed=list(dict.fromkeys(v for v in d['chosen'].values() if v is not None))
    available=d.get('eligible',allowed)
    assert set(allowed)==set(available) and set(available)<=set(d['frozen'])
    return available if folder!='xh' else []
def variants(folder,teacher=False):
    d=W/folder
    if folder in ('xl','xq') and teacher:d=d/'teacher'
    prefix='teacher-' if teacher and folder not in ('xl','xq') else ''
    log=read(d/(prefix+'results.json'))
    coords=d/('local/'+prefix+'coords.json')
    assert log['local_coords']==sha(coords) and log['lock']==sha(d/'lock.json')
    assert log['levels']==list(LEVELS)
    locked=read(d/'lock.json');hits=log['metrics'];z=read(coords)
    assert locked['training']==sha(d/'training.json') and locked['start']==sha(d/'start.json')
    assert set(z)==set(hits)==set(SCOPES)
    available=eligible(folder)
    for key in z['v7.C']:
        assert all(set(z[s])==set(hits[s])==set(z['v7.C']) for s in SCOPES)
        if teacher or folder=='xh':tier='diagnostic'
        elif key in ('nested_M','nested_S'):tier='nested'
        elif key in set(map(str,available)):tier='fixed'
        else:tier='diagnostic'
        name=folder.upper()+('-teacher-' if teacher else '-')+key
        yield name,tier,{s:z[s][key] for s in SCOPES},{s:hits[s][key] for s in SCOPES}
def entries(folders):
    yield from controls()
    for folder in folders:
        yield from variants(folder)
        if folder in ('xc','xl','xq'):yield from variants(folder,True)
def snapshots(folders):
    p=[W/'registration.json',W/'plan.md',W/'controls/control.json',W/'data64.py',W/'flow64.py',W/'audit64.py',D/'plan.md',D/'registration.json',D/'observed64.py',D/'all64.py',D/'allnext64.py',D/'interval64.py']
    for f in folders:
        p.extend(W/f/name for name in ['start.json','menu.json','lock.json','training.json','results.json','plan.md','registration.json','local/coords.json'])
        if f in ('xl','xq'):p.extend(W/f/'teacher'/name for name in ['plan.md','registration.json','start.json','menu.json','lock.json','training.json','results.json','local/coords.json'])
        if f=='xtb':p.extend([W/'fixes/xtbprep.py',W/'xt/start.json',W/'xt/menu.json',W/'xt/isolation.json',W/f/'repair.md',W/f/'repair.json'])
        if f=='xc':p.extend([W/f/'teacher-results.json',W/f/'local/teacher-coords.json'])
    return {q.relative_to(W).as_posix():sha(q) for q in p}
def export(p,records):
    lines=iter(records)
    first=next(lines);data=io.StringIO()
    writer=csv.DictWriter(data,fieldnames=list(first.keys()),lineterminator='\n')
    writer.writeheader();writer.writerow(first);writer.writerows(lines)
    return save_bytes(p,data.getvalue().encode('utf-8-sig'))
def checks(x):
    agg=ci.aggregate(x);gate=common_gate(x)
    assert all(agg[k]==gate[l] for k,l in zip(ci.SCOPES,('pass_D','pass_if_one','pass_if_iou','pass_M1_M6')))
    vecs=unvec(x)
    for row in ci.targets(x):
        j=LEVELS.index(row['metric'].rsplit('_',1)[0])
        score=compute(vecs[j])[2 if row['metric'].endswith('F1') else 3]
        assert str(score)==row['value']
        r=F(row['gap'])
        assert (r>=0)==row['passed']
        if row['denominator']:
            assert (not (row['missing_TP'] or row['excess_FP']))==row['passed']
    return agg
def checked(g,groups,splits,folders,here):
    meta={};records={s:{} for s in SCOPES};table_cache=[{} for i in g]
    def vector(i,raw):
        spans=tuple(map(tuple,raw))
        cache=table_cache[i]
        if spans in cache:return cache[spans]
        prev=-1
        for l,h in spans:
            assert type(l)==type(h)==int and 0<=l<=h<len(g[i]['model_output'])
            prev=h
        out=contribution(g[i],spans)
        assert len(out)==25 and all(t>=0 for t in out)
        cache[spans]=out
        return out
    for method,tier,coords,reports in entries(folders):
        assert method not in meta
        meta[method]=dict(kind=tier,scopes={})
        for s in SCOPES:
            rule,part=s.split('.')
            roles=np.array([(k-int(part=='C'))%5 for k in splits[rule]])
            proposals=coords[s]
            proof=reports[s]
            assert digest(proposals)==proof['coords'] and len(proposals)==len(g)
            # Order of predictions is meaningful to greedy matching. Preserve the original order,
            # and record the historical unsorted baseline separately instead of sorting its outputs.
            unordered=sum(any(p[0]<=q[1] for q,p in zip(row,row[1:])) for row in proposals)
            if unordered:assert method=='ref61-raw' and s=='gkf.T' and unordered==1
            a=np.array([vector(i,p) for i,p in enumerate(proposals)],np.int64)
            assert a.shape==(551,25)
            total=a.sum(0).tolist()
            folds=[a[roles==k].sum(0).tolist() for k in range(5)]
            assert total==proof['total'] and folds==proof['folds'],(method,s)
            assert sum(checks(v)['D'] for v in folds)==proof['passed_folds']
            assert np.all(a[:,16:20].sum(1)==1)
            assert total[0]+total[2]==213 and total[8]+total[10]==213 and total[16]+total[18]==195
            cc=checks(total)
            records[s][method]=a
            meta[method]['scopes'][s]=dict(coords=proof['coords'],original_order_anomalies=unordered,observations=digest(a.tolist()),total=total,folds=folds,
                 passed_folds=proof['passed_folds'],gates=cc)
    out=lock(here/'recount.json',dict(utc=now(),plan=sha(D/'plan.md'),methods=meta,distinct_calls=sum(map(len,table_cache)),
          n=len(g),groups=len(groups),levels=list(LEVELS),scopes=SCOPES,protocol_version='1.0.0'))
    return records,meta
def lines(meta):
    for method,entry in meta.items():
        for s,val in entry['scopes'].items():
            for k,z in list(enumerate(val['folds']))+[('micro',val['total'])]:
                yield dict(method=method,kind=entry['kind'],scheme=s.split('.')[0],part=s.split('.')[1],fold=k,values=z)
def long(meta):
    for line in lines(meta):
        v=line.pop('values')
        for row in ci.targets(v):
            yield {**line,**row}
def boot(recs,groups,scopes,refnames,path):
    proofs={}
    for label,group,seed in (('components',groups,20261204),('pairs',[[i] for i in range(sum(map(len,groups)))],20261203)):
        bootstrap,sh=ci.resampling(group,seed,sum(map(len,group)))
        for scope in scopes:
            cases=recs[scope]
            refs={name:bootstrap(cases[name]) for name in refnames}
            out={}
            for i,(name,array) in enumerate(cases.items()):
                vec=refs[name] if name in refs else bootstrap(array)
                record=ci.summary(vec,refs)
                for x in ci.targets(array.sum(0).tolist()):
                    assert x['value']==record['metrics'][x['metric']]['point']
                out[name]=record
                if (i+1)%25==0:print(label,scope,i+1,'samples audited',now(),flush=True)
            p=path/(scope+'-'+label+'.json')
            proofs[p.name]=write_json(p,dict(methods=out,scope=scope,seed=seed,n=ci.N,scheme=label,groups=len(group),
                  indices=digest(group),multiplicities=sh,order_statistics='linear',raw_coordinates=False,from_source='paired sampling of original counts'))
            print(label,scope,len(cases),sh[:12],now(),flush=True)
    return proofs
def main(tag,folders):
    assert tag.isalnum() and all(t.islower() and t.isalpha() and t.startswith('x') for t in folders)
    here=D/tag
    ci.selftest()
    g,_,_,splits,groups,r=source_train()
    assert read(D/'registration.json')['plan']==sha(D/'plan.md')
    assert read(W/'registration.json')['evaluators']=={n:sha(ROOT/n) for n in read(W/'registration.json')['evaluators']}
    snap=snapshots(folders)
    lock(here/'input.json',dict(utc=now(),folders=folders,cases=551,components=533,snapshots=snap,protocol_version='1.0.0'))
    print('Start original independent recount',tag,folders,now(),flush=True)
    recs,meta=checked(g,groups,splits,folders,here)
    hs=write_counts(here/'open-counts.csv',({k:v for k,v in l.items() if k!='kind'} for l in lines(meta)))
    tg=export(here/'open-gaps.csv',long(meta))
    print('Direct count verification complete',len(meta),sha(here/'recount.json'),now(),flush=True)
    ci_files=boot(recs,groups,['v7.T','gkf.T'],['ref61-rule53','Q-18651'],here/'ci')
    assert snap==snapshots(folders)
    lock(here/'receipt.json',dict(utc=now(),ci=ci_files,inputs=sha(here/'input.json'),replay=sha(here/'recount.json'),
           methods=len(meta),values=24*len(meta)*25,targets=24*len(meta)*len(ci.RULES),counts=hs,gaps=tg))
    print('Certified',tag,sha(here/'receipt.json'),flush=True)
if __name__=='__main__':main(sys.argv[1],sys.argv[2:])
