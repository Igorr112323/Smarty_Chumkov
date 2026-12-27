"""One execution per new public candidate. All outputs are retained on local storage."""
from common63 import *
from continuity63 import source
from concurrent.futures import ThreadPoolExecutor,as_completed
import slate63, compat63, delivery63, recount63, statistics
import singlefixed63 as single63
from pathlib import Path
PARENT=RUN/'validation'
COMPLETE=PARENT/'complete.json'
PIN=slate63.SLATE
def location(it):return PARENT/'receipts'/it['name']
def records(it):
    status=read(location(it)/'verified.json')
    log=location(it)/'answers.events'
    assert sha(log)==status['events'] and status['name']==it['name']
    outs,clock,errors=single63.records(log,150)
    return outs,clock,errors
def groups(rows):
    return dict(tokens=sum(r['meta']['tokens'] for r in rows),spans=sum(len(r['spans']) for r in rows),
              exact=sum(r['meta']['path']=='literal' for r in rows),raw=digest(list(map(single63.stable,rows))),
              mixture=digest([r['ai_share'] for r in rows]),risk=digest([r['answer_risk'] for r in rows]),
              signals=digest([r['meta']['token_feature_means'] for r in rows]))
def validate(it,req,v):
    name=it['name']
    path=location(it)
    pin=dict(slate=sha(PIN),item=digest(it),name=name,global_start=sha(slate63.START),
             worker=sha(single63.WORKER),driver=sha(Path(__file__)))
    with single63.acquire(path):
        path_start=path/'start.json'
        log=path/'answers.events'
        receipt=path/'verified.json'
        if receipt.exists():
            done=read(receipt)
            assert all(done[k]==z for k,z in pin.items())
            assert sha(log)==done['events'] and sha(path_start)==done['start']
            return done
        if not path_start.exists():
            assert not log.exists()
            lock(path_start,dict(pin,utc=now(),expected=150))
        old=read(path_start)
        assert all(old[k]==z for k,z in pin.items())
        compat63.seal(it,it['stage'])
        if not log.exists():log.touch(exist_ok=False)
        i=len(log.read_bytes().splitlines())
        assert i<=450 and i%3!=1
        if i<450:
            response=single63.isolated(it,req,log)
            assert response['calls']==150-((i+1)//3) and response['worker']=='3.10.11'
        data,times,errors=single63.records(log,150)
        assert all(row['meta']['method']==name and row['meta']['backend']=='compact' for row in data)
        spans=[q['spans'] for q in data]
        metric=evaluate(v,spans)
        values=total25(metric)
        coords=list(map(recount63.tos,spans))
        matrix=recount63.matrix(v,coords)
        assert values==recount63.total(matrix)
        recount63.verify_levels(metric,values)
        assert recount63.type_correct(v,spans)==(metric['type_correct'],values[8])
        assert values[0]+values[2]==49 and values[16]+values[18]==46 and sum(values[16:20])==150
        assert values[12]+values[14]==1519 and values[13]+values[15]==3445
        assert values[20]+values[22]==85 and values[21]+values[23]==1289
        assert all(isinstance(t,int) and t>0 for t in times)
        d=lock(receipt,dict(pin,utc=now(),start=sha(path_start),events=sha(log),total=values,metrics=metric,rows=150,
                    coords=digest(coords),matrix=digest(matrix),measurements=groups(data),features_max=list(map(max,zip(*errors))),
                    mean_ns=[sum(times),len(times)],slowest_ns=max(times),first_ns=times[0],lowest_ns=min(times),
                    median_twice_ns=int(2*statistics.median(times)),one_call_per_request=True))
        return d
def main(workers=3):
    assert 2<=workers<=4
    slate=slate63.ensure()
    if COMPLETE.exists():
        report=read(COMPLETE)
        assert report['slate']==sha(PIN)
        return report
    g,v,t,splits,clusters,receipt=source()
    assert slate['registry']==digest(receipt['receipt']) and len(v)==150
    req=jbytes([[r['model_output'],r['document_text']] for r in v])
    lock(slate63.START,dict(utc=now(),plan=single63.MEASUREMENT,slate=sha(PIN),
          packages=len(slate['candidates']),count=len(v),workers=workers,program=sha(Path(__file__)),
          inputs='only [answer,document] via stdin',worker=sha(single63.WORKER)))
    available={};failures=[]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        jobs={pool.submit(validate,it,req,v):it for it in slate['candidates']}
        for queued in as_completed(jobs):
            it=jobs[queued];name=it['name']
            try:available[name]=queued.result()
            except Exception as ex:
                print('FAILED',name,type(ex).__name__,str(ex)[:260],flush=True)
                failures.append(name)
            n=len(available)
            if n and (n%10==0 or n==len(slate['candidates'])):
                print('verified',n,'of',len(jobs),'at',now(),flush=True)
    if failures:raise RuntimeError('incomplete: '+','.join(failures))
    assert len(available)==len(jobs)
    pins={it['name']:sha(location(it)/'verified.json') for it in slate['candidates']}
    assert len({d['measurements']['mixture'] for d in available.values()})==1
    assert len({d['measurements']['tokens'] for d in available.values()})==1
    return lock(COMPLETE,dict(utc=now(),slate=sha(PIN),start=sha(slate63.START),receipts=pins,
                   calls=sum(row['rows'] for row in available.values()),roster=slate['roster'],n=len(pins)))
if __name__=='__main__':
    a=main()
    print('open-only complete',a['calls'],sha(COMPLETE),now(),flush=True)

