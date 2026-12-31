"""Reproducibility layer for train-only substudies. Never imports an experiment runner."""
from data64 import *
from common63 import (digest,read,jbytes,role,scores,unvec,compute,rank63,pick,grid_sha,
                      slim,test_set,brief,table,contribution,total25)
from tools.wave62.audit62 import LEVELS
import io,csv,itertools
from fractions import Fraction as F
def save_bytes(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists():
        with p.open('xb') as f:
            f.write(data);f.flush();os.fsync(f.fileno())
    if p.read_bytes()!=data:raise ValueError('Mismatch '+p.name)
    return sha(p)
def write_json(p,x):return save_bytes(p,jbytes(x)+b'\n')
def begin(folder,menu,inputs,meta):
    reg=read(folder/'registration.json')
    assert sha(folder/'plan.md')==reg['plan'] and sha(FOLDER/'plan.md')==reg['base']
    assert sha(FOLDER/'registration.json')==reg['registration'] and sha(FOLDER/'data64.py')==reg['loader']
    assert not (folder/'results.json').exists()
    assert len(menu)>0 and len(set(digest(t) for t in menu))==len(menu)
    files={p.relative_to(FOLDER).as_posix():sha(p) for p in list(inputs)+[FOLDER/'flow64.py',FOLDER/'data64.py']}
    menu_sha=write_json(folder/'menu.json',dict(menu=menu))
    record=lock(folder/'start.json',dict(utc=now(),plan=reg['plan'],registration=sha(folder/'registration.json'),menu=menu_sha,
        count=len(menu),inputs=files,definition=meta,val=False,final=False,protocol_version='1.0.0'))
    print('Started',folder.name,record['count'],sha(folder/'start.json'),record['utc'],flush=True)
    return record
def choose(arrays,candidates,policy='M',filtered=False):
    ids=np.asarray(list(candidates),dtype=np.int32)
    if not len(ids):return None
    i=pick([a[ids] for a in arrays],policy,filtered,fast=True)
    return None if i is None else int(ids[i])
def freeze(folder,menu,arrays,candidates=None,diagnostics=None):
    assert set(arrays)=={'gkf','v7'}
    assert all(a.shape==(5,len(menu),25) for a in arrays.values())
    for scheme,a in arrays.items():
        save_bytes(folder/'local'/('C_'+scheme+'.i4'),a.astype('<i4',copy=False).tobytes('C'))
    ids=range(len(menu)) if candidates is None else list(candidates)
    totals=[a.sum(0,dtype=np.int64) for a in arrays.values()]
    decision={s:choose(totals,ids,s) for s in ('M','S','W')}
    decision['filtered']=choose(totals,ids,'S',True)
    eligible=list(dict.fromkeys(t for t in decision.values() if t is not None))
    nested={p:{s:[choose([a[k]],ids,p) for k in range(5)] for s,a in arrays.items()} for p in ('M','S')}
    diag={}
    if diagnostics:
        for key,cands in diagnostics.items():
            best=choose(totals,cands)
            if best is not None:diag[key]=best
    frozen=list(dict.fromkeys(eligible+list(diag.values())))
    configs=set(frozen)
    for block in nested.values():
        for seq in block.values():configs.update(seq)
    out=lock(folder/'lock.json',dict(utc=now(),chosen=decision,nested=nested,eligible=eligible,frozen=frozen,
        definitions={str(i):menu[i] for i in sorted(configs)},diagnostics=diag,grid=grid_sha(arrays),start=sha(folder/'start.json'),
        training=sha(folder/'training.json'),C={s:{str(i):list(map(int,a[:,i].sum(0))) for i in frozen} for s,a in arrays.items()}))
    print('Frozen before T',out['chosen'],'diagnostics',diag,sha(folder/'lock.json'),now(),flush=True)
    return out
def metrics(folder,menu,g,splits,arrays,predict):
    locked=read(folder/'lock.json')
    assert grid_sha(arrays)==locked['grid']
    assert sha(folder/'start.json')==locked['start'] and sha(folder/'training.json')==locked['training']
    assert digest(menu)==digest(read(folder/'menu.json')['menu'])
    result={};coords={}
    for s,f in splits.items():
        for part in ('C','T'):
            key=s+'.'+part;result[key]={};coords[key]={}
            folds=[(x-int(part=='C'))%5 for x in f]
            for trial in locked['frozen']+['nested_M','nested_S']:
                indices=locked['nested'][trial[-1]][s] if isinstance(trial,str) else [trial]*5
                pred=[predict(s,part,i,k,indices[k]) for i,k in enumerate(folds)]
                for r,units in zip(g,pred):
                    assert tuple(sorted(units))==tuple(units)
                    prev=-1
                    for l,h in units:
                        assert type(l)==type(h)==int and prev<l<=h<len(r['model_output'])
                        prev=h
                hit=slim(test_set(g,pred,folds))
                if part=='C':
                    for k,vec in enumerate(hit['folds']):
                        assert tuple(vec)==tuple(arrays[s][k,indices[k]]),(key,k,trial)
                result[key][str(trial)]=hit;coords[key][str(trial)]=pred
                if part=='T':
                    print(folder.name,key,trial,brief(unvec(hit['total'])),hit['passed_folds'],flush=True)
    coord_hash=write_json(folder/'local/coords.json',coords)
    proof=lock(folder/'results.json',dict(utc=now(),metrics=result,lock=sha(folder/'lock.json'),local_coords=coord_hash,
        levels=list(LEVELS),note='Training outcomes only. C and T not independent after global selection.'))
    return proof
def vector_report(name,result):
    for scope,runs in result.items():
        scheme,part=scope.split('.')
        for trial,stats in runs.items():
            for k,v in list(enumerate(stats.get('folds',[])))+[('micro',stats['total'])]:
                yield dict(method=name+'-'+str(trial),scheme=scheme,part=part,fold=str(k),values=v)
def common_gate(x):
    cov,t,p,ft,fp,fc,iou,one=scores(unvec(x))
    m=(iou-F(11,20),t-F(29,50),p-F(13,20),F(7,20)-ft,F(3,10)-fp,F(1,5)-fc)
    dm=lambda val:min(val-F(1,2),t-F(1,2),p-F(1,2),F(2,5)-ft,F(2,5)-fp,F(2,5)-fc)
    return dict(pass_D=dm(cov)>=0,pass_if_one=dm(one)>=0,pass_if_iou=dm(iou)>=0,pass_M1_M6=min(m)>=0,
                min_gap_D=str(dm(cov)),min_gap_M=str(min(m)))
def write_counts(file,records):
    data=io.StringIO()
    keys=['method','scheme','part','fold','level','TP','FP','FN','TN','outside','precision','recall','f1','fpr','pass_D','pass_if_one','pass_if_iou','pass_M1_M6','min_gap_D','min_gap_M']
    out=csv.DictWriter(data,fieldnames=keys,lineterminator='\n')
    out.writeheader()
    for item in records:
        row=dict(item);v=row.pop('values')
        row.update(common_gate(v))
        for name,c in zip(LEVELS,unvec(v)):
            d=dict(row,level=name,TP=c[0],FP=c[1],FN=c[2],TN=c[3],outside=v[24] if name=='audit' else '')
            for tag,x in zip(('precision','recall','f1','fpr'),compute(c)):d[tag]=str(x) if x is not None else ''
            out.writerow(d)
    return save_bytes(file,data.getvalue().encode('utf-8-sig'))
