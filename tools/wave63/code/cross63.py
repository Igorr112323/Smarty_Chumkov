"""Run the exported predictor on every assigned public A/C/T fold, never on validation."""
from ship63 import *
from continuity63 import source
from concurrent.futures import ThreadPoolExecutor,as_completed
import zlib,base64,time
CHECK=RUN/'cross'
WORKER=CODE/'projector63.py'
VERSIONS=['3.10.11','3.12.14']
def prep(stage,groups,splits,template,root,modeler):
    by={}
    for q in groups:
        key=q['precompiled']
        if key not in by:
            app=template/('fast' if key else 'source')
            payload=getpath(stage,q['index'],root).read_bytes()
            assert rawhash(payload)==q['sha256']
            extract(payload,app)
            by[key]=dict(folder=app,recipes=[],jobs={},kernel=q['shared_inference'],wrapper=q['wrapper'],sample=q['sha256'])
        else:
            assert q['shared_inference']==by[key]['kernel'] and q['wrapper']==by[key]['wrapper']
        by[key]['recipes'].append(q['index'])
    frozen=book(stage)
    assert [it['index'] for it in groups]==frozen['frozen']
    for s,f in splits.items():
        for k in range(5):
            name=s+str(k)
            ix,c,t=role(f,k)
            nested=frozen['nested'][s][k]
            for fast,bundle in by.items():
                ids=bundle['recipes'][:]
                if nested not in frozen['frozen'] and fast==max(by):ids.append(nested)
                models={}
                for i in ids:
                    item=spec(stage,i)
                    raw,blob=modeler(item,name)
                    assert raw['stage']==stage and raw['recipe']==frozen['definitions'][str(i)]
                    models[str(i)]=[base64.b64encode(blob).decode('ascii'),rawhash(blob)]
                bundle['jobs'][name]=dict(models=models,use={'C':c,'T':t})
    return by

def execute(stage,engine,prepared,texts,location):
    values={}
    receipts=[]
    interpreter=os.environ['PY10'] if engine==VERSIONS[0] else sys.executable
    for fast,cfg in prepared.items():
        proof={}
        jobs=cfg['jobs']
        records={}
        start=time.perf_counter()
        cmd=[interpreter,'-I','-S','-B','-X','utf8',str(WORKER)]
        message=zlib.compress(jbytes(dict(stage=stage,texts=texts,jobs=jobs)),1)
        job=subprocess.run(cmd,input=message,env=env_clean(),cwd=cfg['folder'],capture_output=True,timeout=10800)
        if job.returncode:raise RuntimeError(stage+' '+engine+' '+job.stderr.decode('utf8',errors='replace')[-1050:])
        body=json.loads(zlib.decompress(job.stdout))
        assert body['version']==engine
        items=body.pop('records')
        assert items.keys()==jobs.keys()
        for k,batch in jobs.items():
            assert items[k].keys()==batch['models'].keys()
            proof[k]={i:blob[1] for i,blob in batch['models'].items()}
            for i,res in items[k].items():
                assert i not in values.setdefault(k,{})
                values[k][i]=res
        receipts.append(dict(body,precompiled=fast,sample=cfg['sample'],kernel=cfg['kernel'],
            wrapper=cfg['wrapper'],model_hashes=proof,wall=time.perf_counter()-start))
        print(stage,engine,fast,'calls',body['calls'],'wall',round(receipts[-1]['wall'],1),now(),flush=True)
    return receipts,values

def confirm(stage,g,splits,raw):
    fp=RUN/stage
    lock_=book(stage)
    expected=unpack(fp/'coords.z')
    initial=read(fp/'results.json')
    mismatches=0
    tested=0
    by_level={}
    for s,f in splits.items():
        for side in ('C','T'):
            side_key=s+'.'+side
            assignment=[(h-int(side=='C'))%5 for h in f]
            for i in lock_['frozen']+['nested']:
                values=[None]*len(g)
                for k in range(5):
                    ix,c,t=role(f,k)
                    selected=lock_['nested'][s][k] if i=='nested' else i
                    key=s+str(k)
                    sequence=raw[key][str(selected)][side]
                    for j,v in zip(c if side=='C' else t,sequence,strict=True):
                        assert values[j] is None
                        values[j]=v
                assert all(e is not None for e in values)
                check=expected[side_key][str(i)]
                n_delta=sum(x!=y for x,y in zip(check,values,strict=True))
                mismatches+=n_delta
                tested+=len(values)
                verified=slim(test_set(g,values,assignment))
                same=jbytes(verified)==jbytes(initial['metrics'][side_key][str(i)])
                assert same==(not n_delta)
                by_level[side_key+'.'+str(i)]=dict(coordinates=digest(values),mismatches=n_delta,
                      measures_equal=same,counters=digest(verified),pairs=len(values))
    return dict(rows=tested,coordinate_errors=mismatches,checked=by_level)
def stage_job(stage,g,splits,root=SHIP,out=CHECK,modeler=model_for):
    index=root/stage/'index.json'
    if not index.exists():raise FileNotFoundError('not built '+stage)
    refs=read(index)['items']
    assert read(index)['identical']
    directory=out/stage
    parts=[]
    by=prep(stage,refs,splits,directory/'packages',root,modeler)
    texts=[[u['model_output'],u['document_text']] for u in g]
    for version in VERSIONS:
        p=directory/(version+'.json')
        if not p.exists():
            meta,raw=execute(stage,version,by,texts,directory)
            verify=confirm(stage,g,splits,raw)
            receipt=dict(utc=now(),stage=stage,version=version,packages=sha(index),worker=sha(WORKER),
                code=sha(Path(__file__)),export_runs=meta,verified=verify,open_results=sha(RUN/stage/'results.json'))
            lock(p,receipt)
        payload=read(p)
        assert payload['packages']==sha(index) and payload['worker']==sha(WORKER)
        assert payload['open_results']==sha(RUN/stage/'results.json') and payload['code']==sha(Path(__file__))
        print('verified',stage,version,payload['verified']['rows'],'different',payload['verified']['coordinate_errors'],now(),flush=True)
        parts.append(payload)
    first,second=parts
    assert len(first['export_runs'])==len(second['export_runs'])
    diff=sum(x['verified']['coordinate_errors'] for x in parts)
    same={q:all(a[q]==b[q] for a,b in zip(first['export_runs'],second['export_runs'])) for q in
        ['calls','tokens','model_hashes','spans','full']}
    record=dict(utc=now(),stage=stage,compared=sum(r['verified']['rows'] for r in parts),mismatches=diff,
        versions={p:sha(directory/(p+'.json')) for p in VERSIONS},identical_between_versions=same)
    lock(directory/'status.json',record)
    if diff:print('review',stage,diff,flush=True)
    return stage,record
def main(stages=FIRSTBATCH):
    assert plan('package')==PKG
    g,_,_,splits,groups,receipt=source()
    assert len(g)==551
    lock(CHECK/'start.json',dict(utc=now(),worker=sha(WORKER),code=sha(Path(__file__)),slate=sha(SHIP/'start.json'),
         stages=FIRSTBATCH,schemes=receipt['schemes'],inference=['3.10.11','3.12.14'],evaluator=receipt['pins']))
    done=[]
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures={pool.submit(stage_job,s,g,splits):s for s in stages}
        for task in as_completed(futures):
            try:done.append(task.result()[0])
            except Exception as e:
                print('ERROR',futures[task],type(e).__name__,str(e)[-1050:],flush=True)
                import traceback
                traceback.print_exc(file=sys.stdout)
    if len(done)!=len(stages):raise RuntimeError('investigate '+','.join(sorted(set(stages)-set(done))))
    if all((CHECK/s/'status.json').exists() for s in FIRSTBATCH):
        rows=[read(CHECK/s/'status.json') for s in FIRSTBATCH]
        summary=dict(utc=now(),start=sha(CHECK/'start.json'),stages={s:sha(CHECK/s/'status.json') for s in FIRSTBATCH},
                 compared=sum(q['compared'] for q in rows),differences=sum(q['mismatches'] for q in rows))
        print('complete',summary['compared'],summary['differences'],now(),flush=True)
        lock(CHECK/'ready.json',summary)
if __name__=='__main__':main(sys.argv[1].split(',') if len(sys.argv)>1 else FIRSTBATCH)
