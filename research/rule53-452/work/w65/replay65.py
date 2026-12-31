"""Rebuild fold-bound 0.2.3 packages with the original loader, fenced off from nontraining inputs."""
from assess65 import *
import pathrun63 as prior
from train65 import current,prior as weights,parts,REG
import time
RUN=U/'refit'
ORIGIN='16a69e0b97bd27a41aa9b4c9229fe68430f7c18d2b5161368c60d41cf9524aa6'
FILE=Path(__file__).resolve()
LANE=U/'refplay'
VERSIONS=['3.10.11','3.12.14']
def sources():
    a=current()
    assert sha(RUN/'start.json')==ORIGIN
    assert sha(U/'train65.py')==read(RUN/'start.json')['script']=='6af16cd3adb97fd00fa9f5cae1f1f857905ffd3d6d40237f6f8f446547301b27'
    assert sha(U/'assess65.py')=='ba1164a132b53daad2fca9e3f0aca087cf1774f65f8a9c329334700316a2a55d'
    assert sha(prior.WORKER)=='cd26b7bd5972c6fa73ecd06787a09d0c41468d5e958a3e3a7e2b6bc44754edeb'
    assert list(prior.VERS)==VERSIONS
    prior.PACK['base']=ZIP
    with zipfile.ZipFile(ZIP) as z:
        assert len(z.namelist())==85 and set(z.namelist())==set(a['items'])
        assert all(hashlib.sha256(z.read(n)).hexdigest()==h for n,h in a['items'].items())
    return dict(train=ORIGIN,script=sha(FILE),plan=PLAN,registration=REG,parent=SOURCE,
        safe_archive=sha(ZIP),loader=sha(Path(prior.__file__)),worker=sha(prior.WORKER),
        verifier=sha(U/'assess65.py'),runtimes=VERSIONS,method='tools.rule53.transform',protocol_version='1.0.0',
        train_only=True,full_inference=False)
def start():
    print('Open control',once(LANE/'start.json',dict(utc=now(),**sources())))
def verify_start(key):
    assert sha(LANE/'start.json')==key
    reg=read(LANE/'start.json');reg.pop('utc')
    assert reg==sources()
def fitting(label,ix):
    s,k=parts(label)
    p=RUN/'first'/label
    info=read(p/'complete.json')
    assert not (p/'failure.json').exists()
    assert info['start']==ORIGIN and info['reg']==REG and info['label']==label
    assert info['begin']==sha(p/'begin.json') and info['design']==sha(p/'design.json')
    expect,ref=weights(s,k)
    assert info['final_design']==expect['design'] and info['model']==ref['model']
    assert info['part']==ref['by_part'] and info['ref61_equal'] and info['donor_crossings']==0
    assert [digest(x) for x in ix]==[info[x] for x in ('fit_rows','cal_rows','test_rows')]
    assert info['training_lengths']==list(map(len,ix))
    assert sha(p/'base.z')==info['exported']
    obj=unpack(p/'base.z')
    assert digest(obj['base'])==info['activated']
    for name,param in obj['base'].items():assert digest(param)==info['part'][name]
    return obj,info,sha(p/'complete.json')
def standard(g,record):
    a=g['model_output'];d=g['document_text']
    raw=stable(record['spans'],a)
    with lexical_session():out=rule53.transform(raw,a,d)
    stable(out,a)
    return raw,out
def one(label,key,g,folds):
    s,k=parts(label)
    assert label in FOLDNAMES
    a,c,t=role(folds[s],k)
    obj,info,proof=fitting(label,[a,c,t])
    old=unpack(V/'audit'/(s+'_control.z'))
    folder=LANE/label
    start=once(folder/'begin.json',dict(utc=now(),program=sha(FILE),source=proof,run=key,label=label))
    dst=folder/'base'
    meta=prior.layout('base',obj,dst)
    assert meta['archive']==sha(ZIP) and meta['fast']==info['part']['fast']
    assert not (dst/'spanver/splits.json').exists()
    items=c+t
    inputs=[(g[i]['model_output'],g[i]['document_text']) for i in items]
    outputs={};jobs={};records={};caches={}
    for ver in VERSIONS:
        result=prior.run(dst,meta,ver,inputs)
        body=result.pop('outputs')
        assert len(body)==len(inputs)
        outputs[ver]=body
        result.update(digest=digest(body))
        checks={}
        for scope,ids,rows in [('C',c,body[:len(c)]),('T',t,body[len(c):])]:
            gold=[g[i] for i in ids]
            computed=[standard(r,x) for r,x in zip(gold,rows,strict=True)]
            for j,name,term in [(0,'raw','raw'),(1,'rule53','p0_N')]:
                key1=scope+'.'+name
                point=old[s+'.'+scope][term]
                out=[x[j] for x in computed]
                assert [independent.tos(p) for p in out]==[independent.tos(point[i]) for i in ids]
                data=score(gold,out)
                assert data['total']==read(W/'controls/control.json')['controls']['ref61-'+name][s+'.'+scope]['folds'][k]
                checks[key1]=data
        result['checks']=checks
        records[ver]=result
        # Only numeric annotations and method names. No text, identifiers, questions, labels or document.
        reduced=[dict(spans=minimal(r['spans']),answer_risk=r['answer_risk'],method=r['meta'].get('method','compact')) for r in body]
        for i,(a0,d0) in enumerate(inputs):
            assert all(set(p)<=set(fields) for p in reduced[i]['spans'])
            with lexical_session():assert minimal(rule53.transform(reduced[i]['spans'],a0,d0))==minimal(rule53.transform(body[i]['spans'],a0,d0))
        caches[ver]=save_bytes(folder/(ver+'.z'),zlib.compress(jbytes(reduced),9))
        jobs[ver]=once(folder/(ver+'.json'),dict(utc=now(),begin=start,cache=caches[ver],**result))
        print('Completed',label,ver,len(body),jobs[ver][:16],now(),flush=True)
    left,right=VERSIONS
    assert records[left]['checks']==records[right]['checks']
    diff=prior.compare(outputs[left],outputs[right])
    summary=dict(utc=now(),begin=start,train=proof,model=info['model'],start=key,layout=meta,
        reports=jobs,cache=caches,comparison=diff,calls=2*len(items),checks=4*len(items),matched=True,source='isolated')
    print('Parity',label,once(folder/'complete.json',summary),diff,flush=True)
def replay(key,labels):
    verify_start(key)
    gold,_,folds,groups,reg=train_only()
    for label in labels:one(label,key,gold,folds)
def readout(g,folds,s,part,ver,key):
    k1=0 if part=='C' else 1
    assert part in ('C','T') and ver in VERSIONS
    out=[None]*len(g)
    for k in range(5):
        side=role(folds[s],k)[k1+1]
        folder=LANE/(s+str(k))
        receipt=read(folder/'complete.json')
        assert receipt['start']==key and receipt['matched'] and receipt['begin']==sha(folder/'begin.json')
        assert receipt['reports'][ver]==sha(folder/(ver+'.json'))
        p=folder/(ver+'.z')
        assert sha(p)==receipt['cache'][ver]==read(folder/(ver+'.json'))['cache']
        data=unpack(p)
        rows=data[:len(side)] if part=='C' else data[-len(side):]
        for i,x in zip(side,rows,strict=True):
            assert out[i] is None
            out[i]=x
    assert all(row is not None for row in out)
    return out
def finish(key):
    verify_start(key)
    g,_,f,groups,reg=train_only()
    results={'ref61-raw':{},'ref61-rule53':{}}
    terms={};control={}
    for label in FOLDNAMES+['full']:
        sch,k=parts(label)
        ix=role(f[sch],k) if label!='full' else (list(range(len(g))),[],[])
        _,fit,h=fitting(label,ix)
        control[label]=h
        if label!='full':terms[label]=sha(LANE/label/'complete.json')
    count=sum(read(LANE/n/'complete.json')['calls'] for n in FOLDNAMES)
    assert count==4408
    for s in SCHEMES:
        for part in ('C','T'):
            scope=s+'.'+part
            for ver in VERSIONS:
                raw=readout(g,f,s,part,ver,key)
                items=[standard(r,z) for r,z in zip(g,raw,strict=True)]
                for name,j in [('raw',0),('rule53',1)]:
                    arr=[x[j] for x in items]
                    report=block(g,arr,f,s,part)
                    check_baseline(report,name,scope)
                    assert results['ref61-'+name].setdefault(scope,report)==report
                    if ver==VERSIONS[0]:print(scope,name,report['total'],report['accept']['pass_D'],flush=True)
    files=tables(results,O/'baseline')
    proof=dict(utc=now(),program=sha(FILE),begin=key,train_only=True,call_count=count,checks=2*count,
             fits=control,reports=terms,files=files,methods=results)
    print('Folds and archive verified',once(LANE/'complete.json',proof))
if __name__=='__main__':
    mode,*args=sys.argv[1:]
    if mode=='start' and not args:start()
    elif mode=='replay':replay(args[0],args[1:])
    elif mode=='finish':finish(*args)
    else:raise ValueError('start/replay/finish')
