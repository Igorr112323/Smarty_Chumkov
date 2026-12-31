"""Rebuild exactly the registered training weights without touching study files."""
from pathlib import Path
import os,sys,hashlib,importlib,inspect,re,math,datetime
P=Path(__file__).resolve().parent
W=P.parent.parent
assert __debug__ and sys.dont_write_bytecode and P==Path(os.environ['WORK64'])/'review/retrain' and W.drive=='F:'
assert all(Path(os.environ[k]).drive.upper()=='F:' for k in ('TMP','TEMP'))
assert all(os.environ[k]=='1' for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'))
op,fam,case,selection=sys.argv[1:]
assert op in ('validate','reproduce','check')
assert fam in ('xgj','xgm','xgo') and re.fullmatch(r'run[0-9]{2}[a-z]?',case)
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
entries={'xgm':'125ed164a09d2539d498f37bb646d4664e869218c51bafad572d169b5f1e5f58',
         'xgo':'3aa1527942cb094f901eebbcfcfcaf3ca3d14188fcd3916beff2afe956de8e1d',
         'xgj':'ac351dd41962e0d0a86d488cf73fbe84b123ab3105ec71f9cd8049d21ba6f52a'}
assert watch(P/'plan.md')==read(P/'registration.json')['plan']=='30e14ab430d825df3e0b4284a91bcc54a76078652c3241981e0499148bcf3e13'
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
watch(D/'full.json',dict(xgj='7a1e8d222da3a87e8987a66ee9f68a3736f46127dcf5ec9920709fa99041b32f',xgo='261dde631de0d223f17e70cc78353f2a967d479fb4b724268b6a504ef9b6170f',xgm='f9c021bac20a2a963f06ac45a7ff9aae80393f75bab8edb6e4eb5d5554b50b35')[fam]);watch(D/'lock.json')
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
orig=a.minimize
def solve(fn,x0,**kw):
    h=orig(fn,x0,**kw)
    if len(x0)!=33:return h
    assert kw['method']=='L-BFGS-B' and kw['options']==dict(maxiter=400,ftol=1e-12,gtol=1.e-7,maxls=40)
    v,g=fn(h.x)
    val=float(np.max(abs(g)))
    assert h.status==0 and h.success and np.isfinite(h.x).all() and v<=fn(x0)[0]+1.e-10
    saved=dict(first=val,before=float(v),step=int(h.nit),ok=val<.002)
    if val>=.002:
        assert 'REL' in h.message.upper()
        assert any(e['maximum']==val and e['after']==float(v) and not e['requirements'] for e in proof['steps'])
        kw['options']['ftol']=1.e-15
        h=orig(fn,x0,**kw)
        v,g=fn(h.x)
        saved.update(tight=float(np.max(abs(g))),after=float(v),n=int(h.nit))
        assert saved['tight']<.002 and h.success and h.status==0 and v<=fn(x0)[0]+1.e-10
        attempts.append(len(steps))
    steps.append(saved)
    return h

if fam=='xgm':
    numer=D/'numerical'
    watch(numer/'continue.py','99989f67db238f0be7ae0a43da08bfff65b4cc6e9daca324e2ffff52f5f045c8')
    watch(D/'continuation.json','4929159bbc2da221836ca98af7cc712e619189c4aab96d41fd0d3005e27aca35')
    assert tr['continuation']==full['continuation']==sha(D/'continuation.json')
    for p,h in read(D/'continuation.json')['inputs'].items():watch(D/p,h)
    proof=read(numer/'diagnostic.json')
    assert proof['train_only'] and not proof['evaluation'] and proof['failures']==14 and proof['fits']==46
    src=(numer/'continue.py').read_text('utf8')
    assert inspect.getsource(solve).strip()==src[src.index('def solve('):src.index('def once(')].strip()
    a.minimize=solve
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
    if fam=='xgm':
        if tag=='full':expect=full['token_solver']['steps'][:6]
        else:
            t=all_tags.index(tag)*8
            expect=tr['token_solver']['steps'][t:t+4]
        assert jbytes(steps[before:])==jbytes(expect)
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
    if fam=='xgm' and selection=='all':assert len(steps)==46 and len(attempts)==14
    for k,h in files.items():assert sha(W/k)==h,k
    lock(res,dict(start=sha(origin),utc=now(),family=fam,count=len(tags),evidence=evidence,solver_checks=len(steps),
                  tightened=len(attempts),source='train',metrics=False,confirmed=True))
    print('Identical',fam,len(tags),sha(res),flush=True)
if __name__=='__main__':main()
