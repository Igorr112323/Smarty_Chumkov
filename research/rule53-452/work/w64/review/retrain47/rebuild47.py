"""Rebuild exactly the registered training weights without touching study files."""
from pathlib import Path
import os,sys,hashlib,importlib,inspect,re,math,datetime
P=Path(__file__).resolve().parent
W=P.parent.parent
assert __debug__ and sys.dont_write_bytecode and P==Path(os.environ['WORK64'])/'review/retrain47' and W.drive=='F:'
assert all(Path(os.environ[k]).drive.upper()=='F:' for k in ('TMP','TEMP'))
assert all(os.environ[k]=='1' for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'))
op,fam,case,selection=sys.argv[1:]
assert op in ('validate','reproduce','check')
assert fam=='xgp' and re.fullmatch(r'run[0-9]{2}[a-z]?',case)
all_tags=[s+str(k) for s in ('v7','gkf') for k in range(5)]+['full']
assert selection=='all' or selection in all_tags
tags=all_tags if selection=='all' else [selection]
D=W/fam
folder=P/(fam+'-'+case)
def guard(name,args):
    if name in ('socket.connect','socket.bind','socket.getaddrinfo','os.system','socket.sendto'):raise PermissionError('offline')
    if name!='open' or isinstance(args[0],int) or os.fsdecode(args[0]).casefold()==os.devnull.casefold():return
    if args[2]&(os.O_WRONLY|os.O_RDWR|os.O_TRUNC|os.O_CREAT|os.O_APPEND):
        path=Path(os.fsdecode(args[0])).resolve()
        if not (path.is_relative_to(P) or path.is_relative_to(Path(os.environ['TEMP']).resolve())):raise PermissionError('outside reproduction folders')
sys.addaudithook(guard)
sys.path[:0]=[str(D),str(W)]
from flow64 import *
def watch(path,expected=None):
    key=path.relative_to(W).as_posix()
    assert path.resolve(strict=True)==path and path.is_file() and not path.is_symlink()
    flag=sha(path)
    if expected:assert expected==flag,path.name
    assert files.setdefault(key,flag)==flag
    return flag
files={}
entries={'xgp':'fd24ec51143749bffc7c751a53616e14438da3dd608359904449c3f095d8e5dd'}
assert watch(P/'plan.md')==read(P/'registration.json')['plan']=='1e4883fc0a161ea3d23e63f9b529cbac10e27c28b2ee9537f9fe605ef098bbda'
watch(P/'registration.json');watch(Path(__file__))
start=read(D/'start.json')
watch(D/'start.json',entries[fam])
assert not start['val'] and not start['final']
for k,h in start['inputs'].items():watch(W/k,h)
for field,k in [('menu','menu.json'),('plan','plan.md'),('registration','registration.json')]:watch(D/k,start[field])
tr=read(D/'training.json')
full=read(D/'full.json')
assert tr['start']==entries[fam]
watch(D/'training.json',read(D/'lock.json')['training'])
watch(D/'full.json','25405eb927416473085b69dba92562734f68ef7cb03bd6be003c4e30e485c71d');watch(D/'lock.json')
watch(D/'auxiliary.json');watch(D/'isolation.json')
assert sorted(tr['folds'])==sorted(all_tags[:-1])
wanted={**tr['folds'],'full':full['complete_train']}
for t,rec in wanted.items():
    assert rec['twice'] is True
    watch(D/'models'/(t+'.json'),rec['sha256'])
a=importlib.import_module('fit'+fam)
rt=a.rt
assert a.D==D and a.W==W and a.observer.equivalent()
assert a.jbytes(a.MENU)==jbytes(read(D/'menu.json')['menu'])
assert sha(Path(a.__file__))==start['inputs'][fam+'/fit'+fam+'.py']
steps=[];attempts=[]
def get_data():
    g,none,allrows,splits,groups,receipt=source_train()
    assert none==[] and len(g)==551 and len(groups)==533 and sum(len(r['spans']) for r in g)==213
    assert set(splits)=={'v7','gkf'} and receipt['schemes']==read(W/'registration.json')['schemes']
    weights={i:1./len(c) for c in groups for i in c}
    ids={i:k for k,c in enumerate(groups) for i in c}
    keys=[a.data_keys(r) for r in g]
    extended=[rt.z.prep64(row['document_text'],row['model_output']) for row in g]
    prep=[(blocks,op0) for blocks,op0,records in extended]
    assert all(len(blocks)==len(records)==1 for blocks,op0,records in extended)
    permitted=[r for r in allrows if r['source_dataset']=='rushallu_style_v26_regenerated']
    del allrows
    assert len(permitted)==395
    aux=a.lossxx.Admission(rt.xx,g,permitted,groups,keys,extended,weights)
    for s,part in splits.items():
        for k in range(5):
            idx,c,t=role(part,k)
            for x,y in ((idx,c),(idx,t),(c,t)):a.disjoint(x,y,ids,keys)
            n={'v7':[141,136,135,148,145],'gkf':[143,159,152,142,135]}[s][k]
            assert len(aux.compatible(idx))==n
    assert list(aux.compatible(list(range(len(g)))))==list(range(395))
    observations=[rt.z.describe64(row['document_text'],row['model_output'],storage) for row,storage in zip(g,extended)]
    stories,codes=zip(*observations)
    a.OBS=a.precalc(g,prep)
    a.RIGHT=[rt.reverse(row['document_text'],item[0]) for row,item in zip(g,extended,strict=True)]
    assert all(len(x)==1 and len(x[0])==len(h[0][0][0][1]) for x,h in zip(a.RIGHT,prep,strict=True))
    assert sum(len(item[0][0][0][1]) for item in prep)==20836
    return g,splits,(weights,ids,keys,prep,stories,codes,extended,aux)
def train(tag,g,splits,options):
    if tag=='full':
        part=splits['v7'];idx=list(range(len(g)))
    else:
        part=splits[tag[:-1]];idx=role(part,int(tag[-1]))[0]
    prior=wanted[tag]
    assert prior['fit_rows']==digest(idx) and prior['n']==len(idx)
    before=len(steps);t0=now()
    model,report=a.onefit(tag,idx,part,g,*options)
    raw=jbytes(model)+b'\n'
    path=D/'models'/(tag+'.json')
    assert sha(path)==prior['sha256'] and path.read_bytes()==raw
    assert jbytes(report)==jbytes(prior['details'])
    return dict(start=t0,end=now(),rows=len(idx),indices=digest(idx),weights=sha(path),training_trace=digest(report),
                token_fits=len(steps)-before,tighter=sum(u>=before for u in attempts),identical=True)
def main():
    origin=folder/'start.json'
    res=folder/'complete.json'
    fixed=dict(family=fam,selection=selection,inputs=files,tags=tags)
    if op=='check':
        first=read(origin);detail=read(res)
        for k,v in fixed.items():assert first[k]==v,k
        assert detail['start']==sha(origin) and detail['family']==fam and detail['count']==len(tags)
        for t,h in detail['evidence'].items():
            p=folder/(t+'.json');q=read(p)
            assert sha(p)==h and q['weights']==wanted[t]['sha256'] and q['training_trace']==digest(wanted[t]['details'])
            assert q['indices']==wanted[t]['fit_rows'] and q['identical']
        print('Reproduction verified',fam,tags,sha(res));return
    if op=='validate':
        print('Inputs verified',len(files),fam,tags,now());return
    folder.mkdir(exist_ok=False)
    lock(origin,dict(utc=now(),**fixed))
    print('Start independent reproduction',fam,tags,sha(origin),now(),flush=True)
    g,splits,options=get_data()
    evidence={}
    for t in tags:
        report=train(t,g,splits,options)
        evidence[t]=write_json(folder/(t+'.json'),dict(report,origin=sha(origin)))
        print('FIT',t,report['rows'],report['weights'][:15],report['tighter'],now(),flush=True)
    for k,h in files.items():assert sha(W/k)==h,k
    lock(res,dict(start=sha(origin),utc=now(),family=fam,count=len(tags),evidence=evidence,solver_checks=len(steps),
                  tightened=len(attempts),source='train',metrics=False,confirmed=True))
    print('Identical',fam,len(tags),sha(res),flush=True)
if __name__=='__main__':main()
