"""XD: bind only matching release and nested fold predictions for all sources."""
from pathlib import Path
import sys,os,itertools,subprocess
HOME=Path(__file__).resolve().parent
W=HOME.parent
sys.path[:0]=[str(W),str(W/'semantics')]
from flow64 import *
import xd64 as rt,sem64
MENU=list(itertools.product('MS','MS',range(12),range(5),range(11)))
assert len(MENU)==2640
SOURCES=('xa','xc','xs')
LIB=HOME/'transport/spanver'
def setup():
    assert sha(HOME/'plan.md')=='b2fd05b02e728eb678ed4568bfc0ea1540a48c96ac61b0d76cca992e10f75c85'
    paths=[HOME/'fitxd.py',HOME/'xd64.py',HOME/'checkxd.py',W/'semantics/sem64.py']
    for n in SOURCES:
        d=W/n
        paths.extend([d/p for p in ['complete.json','lock.json','training.json','menu.json','results.json','start.json','plan.md','full.json','local/coords.json','local/fold-indices.json']])
        paths.append(d/(n+'64.py'))
    for filename,h in read(W/'xs/start.json')['transport'].items():
        p=W/'xs/transport/spanver'/filename
        assert sha(p)==h
        save_bytes(LIB/filename,p.read_bytes())
    for n in ['xa','xc','xd']:
        p=W/n/(n+'64.py')
        save_bytes(LIB/p.name,p.read_bytes())
    assert sha(LIB/'sem64.py')==sha(W/'semantics/sem64.py')
    paths.extend(sorted(LIB.glob('*.py')))
    begin(HOME,MENU,paths,dict(order=['XA','XC','XS-833'],sem64=True,constants=['Q-18651'],grids=['fixed','nested']))
def load_sources(splits,groups):
    allinfo={};data={};proof={}
    membership=[-1]*551
    for k,cluster in enumerate(groups):
        for i in cluster:membership[i]=k
    for n in SOURCES:
        d=W/n
        first=read(d/'start.json');end=read(d/'complete.json');log=read(d/'training.json')
        result=read(d/'results.json');locked=read(d/'lock.json')
        menu=read(d/'menu.json')['menu'];full=read(d/'full.json')
        assert end['cross_version'] and not end['held_access'] and not end['val_access']
        assert end['results']==sha(d/'results.json')==full['results']
        assert end['models']==sha(d/'full.json') and end['start']==sha(d/'start.json')==locked['start']
        assert all(sha(d/file)==h for file,h in first['scripts'].items())
        assert set(end['standard_library'])=={'3.10.11','3.12.14'}
        for v,r in end['standard_library'].items():assert r['tested']==r['equal']>0 and r==read(d/('standalone-'+v+'.json'))
        assert result['lock']==sha(d/'lock.json')==full['lock']
        assert locked['training']==sha(d/'training.json') and locked['menu']==sha(d/'menu.json')
        assert result['local_coords']==sha(d/'local/coords.json')
        assignments=read(d/'local/fold-indices.json')
        assert assignments['splits']==splits and digest(assignments['groups'])==digest(membership)
        assert full['complete_train'] and full['repeat']
        models={}
        for tag,idx in [('full',list(range(551)))]+[(s+str(k),role(f,k)[0]) for s,f in splits.items() for k in range(5)]:
            receipt=log['fits'][tag] if tag!='full' else full['fit']
            z=read(d/'models'/(tag+'.json'))
            assert receipt['indices']==digest(idx) and receipt['n']==len(idx) and receipt['repeat_exact']
            assert digest(z)==receipt['sha'] and digest(z['theta'])==receipt['theta']
            models[tag]=z
        if n=='xs':assert menu[833]==[0,0,0.,0.,None,-1]
        data[n]=read(d/'local/coords.json')
        for key,values in data[n].items():
            for j,coords in values.items():
                q=result['metrics'][key][j]
                assert len(coords)==551 and digest(coords)==q['coords']
                a=locked['nested'][j[-1]][key.split('.')[0]] if j.startswith('nested') else [int(j)]*5
                assert a==q['options']
        allinfo[n]=(locked,menu,models)
        proof[n]=dict(complete=sha(d/'complete.json'),start=sha(d/'start.json'),training=sha(d/'training.json'),
            selection=sha(d/'lock.json'),result=sha(d/'results.json'),coords=sha(d/'local/coords.json'),
            models={k:digest(m) for k,m in models.items()})
    for tag in models:
        assert len({digest(t[2][tag]['theta']) for t in allinfo.values()})==1
    return allinfo,data,proof
def baseids(source,recipe,scope=None,k=None):
    def which(n,x):
        decision=source[n][0]
        return decision['chosen'][x] if scope is None else decision['nested'][x][scope][k]
    return which('xa',recipe[0]),which('xc',recipe[1]),833
def to_model(source,recipe,tag='full',nested=False):
    ma,mc,mq=baseids(source,recipe,tag[:-1] if nested else None,int(tag[-1]) if nested else None)
    a=dict(source['xa'][2][tag],recipe=source['xa'][1][ma])
    theta=a.pop('theta')
    r=source['xc'][1][mc]
    h=str(r[0])
    c=dict(recipe=r,schema=source['xc'][2][tag]['schema'],heads={h:source['xc'][2][tag]['heads'][h]})
    return dict(recipe=recipe,a=a,c=c,theta=theta,base=[ma,mc,mq],schema='xd.1')
def calls(data,source,nested,recipe,scope,i):
    def value(n,b):
        key='nested_'+b if nested else str(source[n][0]['chosen'][b])
        return data[n][scope][key][i]
    a=value('xa',recipe[0]);c=value('xc',recipe[1]);q=data['xs'][scope]['833'][i]
    return tuple(tuple(tuple(u) for u in hyp) for hyp in (a,c,q))
def compute_grids(g,splits,ops,data,source):
    arrays={};nested={}
    for s,f in splits.items():
        arrays[s]=np.zeros((5,len(MENU),25),np.int32);nested[s]=np.zeros_like(arrays[s])
        for k in range(5):
            for i in role(f,k)[1]:
                ans=g[i]['model_output'];oper=ops[i]
                code,measure=table(g[i]);none=code(rt.finalize64((),oper))
                index=[]
                for local,grid in ((False,arrays),(True,nested)):
                    buf=[];cache={}
                    for x,y in itertools.product('MS',repeat=2):
                        preds=calls(data,source,local,(x,y),s+'.C',i)
                        if preds not in cache:
                            ids=np.array([code(rt.finalize64(o,oper)) for o in rt.bounds64(ans,preds)])
                            use=np.array(rt.gates64(preds,len(ans.split())))
                            cache[preds]=np.where(use[:,:,None],ids,none)
                        buf.append(cache[preds])
                    index.append(np.array(buf).reshape(-1))
                mat=measure()
                for grid,ix in zip((arrays,nested),index):grid[s][k]+=mat[ix]
    return arrays,nested

def decisions(source,fixed,nested,proof):
    for name,f in [('C',fixed),('nestedC',nested)]:
        for s,g in f.items():save_bytes(HOME/'local'/(name+'_'+s+'.i4'),g.astype('<i4').tobytes())
    lock(HOME/'training.json',dict(utc=now(),sources=proof,fixed=grid_sha(fixed),nested=grid_sha(nested),
          weights='reuse exact verified A models',selection='nested choices for each C[k], independently of the global C choices'))
    allidx=range(len(MENU));arrays=[g.sum(0,dtype=np.int64) for g in fixed.values()]
    chosen={p:choose(arrays,allidx,p) for p in ('M','S','W')}
    chosen['filtered']=choose(arrays,allidx,'S',True)
    eligible=list(dict.fromkeys(t for t in chosen.values() if t is not None))
    diag={n:choose(arrays,[i for i,v in enumerate(MENU) if v[-1]==j]) for n,j in [('full',0),('medoid',10)]}
    frozen=list(dict.fromkeys(eligible+list(diag.values())))
    local={p:{s:[choose([a[k]],allidx,p) for k in range(5)] for s,a in nested.items()} for p in ('M','S')}
    bases={p:{s:[baseids(source,MENU[i],s,k) for k,i in enumerate(ids)] for s,ids in block.items()} for p,block in local.items()}
    lock(HOME/'lock.json',dict(utc=now(),start=sha(HOME/'start.json'),training=sha(HOME/'training.json'),grid=grid_sha(fixed),
        grid_nested=grid_sha(nested),chosen=chosen,nested=local,eligible=eligible,frozen=frozen,diagnostics=diag,
        bases={str(i):baseids(source,MENU[i]) for i in frozen},bases_nested=bases,definitions={str(i):MENU[i] for i in frozen},
        C={s:{str(i):list(map(int,t[:,i].sum(0))) for i in frozen} for s,t in fixed.items()}))
    print('Locked before T',chosen,diag,sha(HOME/'lock.json'),now(),flush=True)
def measure(g,splits,source,data,ops,arrays,nested):
    locked=read(HOME/'lock.json')
    assert grid_sha(arrays)==locked['grid'] and grid_sha(nested)==locked['grid_nested']
    assert sha(HOME/'start.json')==locked['start'] and sha(HOME/'training.json')==locked['training']
    result={};coords={};models={}
    for s,f in splits.items():
        for part in ('C','T'):
            key=s+'.'+part;result[key]={};coords[key]={}
            folds=[(x-int(part=='C'))%5 for x in f]
            for trial in locked['frozen']+['nested_M','nested_S']:
                local=isinstance(trial,str)
                indices=locked['nested'][trial[-1]][s] if local else [trial]*5
                models[str(trial),s]=[write_json(HOME/'models'/(s+str(k)+'-'+str(trial)+'.json'),to_model(source,MENU[j],s+str(k),local)) for k,j in enumerate(indices)]
                pred=[]
                for i,k in enumerate(folds):
                    recipe=MENU[indices[k]]
                    ans=g[i]['model_output']
                    p=rt.combine64(ans,calls(data,source,local,recipe,key,i),ops[i],recipe)
                    prev=-1
                    for l,h in p:
                        assert type(l)==type(h)==int and prev<l<=h<len(ans)
                        prev=h
                    pred.append(p)
                hit=slim(test_set(g,pred,folds))
                if part=='C':
                    for k,v in enumerate(hit['folds']):
                        assert tuple(v)==tuple((nested if local else arrays)[s][k,indices[k]])
                hit['options']=indices
                result[key][str(trial)]=hit;coords[key][str(trial)]=pred
                if part=='T':print('XD',key,trial,brief(unvec(hit['total'])),hit['passed_folds'],flush=True)
    cm=write_json(HOME/'local/coords.json',coords)
    records={j+'|'+s:h for (j,s),h in models.items()}
    sh=write_counts(HOME/'counts.csv',vector_report('XD',result))
    lock(HOME/'results.json',dict(utc=now(),metrics=result,lock=sha(HOME/'lock.json'),local_coords=cm,counts=sh,
            levels=list(LEVELS),note='two separated fixed and nested selections',models=records))
    out={}
    for j in locked['frozen']:out['XD-'+str(j)]=write_json(HOME/'models'/('XD-'+str(j)+'.json'),to_model(source,MENU[j]))
    lock(HOME/'full.json',dict(utc=now(),results=sha(HOME/'results.json'),models=out,lock=sha(HOME/'lock.json')))
def check(g):
    payload=jbytes([[r['document_text'],r['model_output']] for r in g])
    outputs={}
    for exe in [Path(os.environ['PY10']),Path(sys.executable)]:
        proc=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(HOME/'checkxd.py')],input=payload,cwd=HOME,stdout=subprocess.PIPE,check=True)
        rec=json.loads(proc.stdout)
        assert rec['count']==rec['matched']>0
        outputs[rec['python']]=rec
        write_json(HOME/('standalone-'+rec['python']+'.json'),rec)
        print('Verified',rec['python'],rec['count'],now(),flush=True)
    assert set(outputs)=={'3.10.11','3.12.14'} and len({t['coordinates'] for t in outputs.values()})==1
    lock(HOME/'complete.json',dict(utc=now(),models=sha(HOME/'full.json'),results=sha(HOME/'results.json'),start=sha(HOME/'start.json'),
             cross_version=True,standard_library=outputs,splits=['train'],held_access=False,val_access=False))
    print('XD complete',sha(HOME/'complete.json'),flush=True)
def main():
    g,none,_,splits,groups,receipt=source_train()
    assert not none
    if not (HOME/'results.json').exists():
        source,data,proof=load_sources(splits,groups)
        setup()
        ops=[sem64.inspect64(r['document_text'],r['model_output']) for r in g]
        assert all(len(r['model_output'])<=4096 and len(r['document_text'])<=65536 for r in g)
        arrays,nested=compute_grids(g,splits,ops,data,source)
        decisions(source,arrays,nested,proof)
        measure(g,splits,source,data,ops,arrays,nested)
    check(g)
if __name__=='__main__':main()
