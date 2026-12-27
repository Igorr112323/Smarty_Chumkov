"""Self-authored synthetic comparisons, no official M7 fixtures and no parameter updates."""
from funcbase63 import *
from continuity63 import isolation
import probes63,recount63,slate63
from tools import rule53
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor,as_completed
from copy import deepcopy
PROBES='fcb5d6d255cf253b90aba063a1e71abdc4628f295d06e1af059570e18643b551'
FOLDER=FUNCTION/'own'
def score(rows,spans):
    assert len(rows)==len(spans)==56
    details=defaultdict(list)
    for r,y in zip(rows,spans,strict=True):
        m=recount63.evidence(r)(y)
        ok=m[9]==0 and m[10]==0
        parts=(r,y,m,ok)
        details['all'].append(parts)
        details[r['group']].append(parts)
    metrics={}
    for name,cluster in details.items():
        truth,outputs,mat,ok=zip(*cluster,strict=True)
        totals=recount63.total(mat)
        measurement=evaluate(truth,outputs)
        assert total25(measurement)==totals
        recount63.verify_levels(measurement,totals)
        clean=sum(not r['spans'] for r in truth)
        clean_ok=sum(not r['spans'] and z for r,z in zip(truth,ok,strict=True))
        metrics[name]=dict(total=totals,passed=sum(ok),n=len(cluster),clean=clean,clean_pass=clean_ok,
                                positive=len(cluster)-clean,positive_pass=sum(ok)-clean_ok)
    assert recount63.total([x['total'] for s,x in metrics.items() if s!='all'])==metrics['all']['total']
    return metrics
def fixtures():
    assert sha(Path(probes63.__file__))==PROBES and plan('functional')==PIN
    rows=list(probes63.cases())
    assert len(rows)==56 and len({r['pair_id'] for r in rows})==56
    assert all(g['text']==r['model_output'][g['start']:g['end']+1] for r in rows for g in r['spans'])
    return rows
def controls(rows):
    isolation()
    seq=run_rows(rows)
    raw={}
    for folder,expected,target in [('023',BASE,'compact'),('030',FORMER,'D-P-25858')]:
        z,u=previous(folder)
        assert sha(z)==expected
        result=run_process(u,'legacy' if folder=='023' else target,'probes',seq)
        out=result['records']
        raw[target]=dict(metrics=score(rows,out),provenance=expected)
        if folder=='023':
            x=[rule53.transform(deepcopy(y),a,d) for y,(a,d) in zip(out,seq,strict=True)]
            raw['rule53']=dict(metrics=score(rows,x),provenance=expected,operator=sha(ROOT/'tools/rule53.py'))
    return raw
def old():
    rows=fixtures()
    path=FOLDER/'controls.json'
    if path.exists():return read(path)
    return lock(path,dict(utc=now(),test=PROBES,code=sha(Path(__file__)),worker=sha(WORKER),
         plan=PIN,sources=digest(rows),n=len(rows),items=controls(rows)))
def measure(rows,name,checksum,directory,final,run):
    path=FOLDER/'releases'/(name+'.json')
    proof=dict(sha256=checksum,method=name,final=final,test=PROBES,start=run)
    if path.exists():
        x=read(path)
        assert all(x[k]==v for k,v in proof.items())
        return x
    data=run_process(directory,name,'probes',run_rows(rows))
    return lock(path,dict(utc=now(),**proof,metrics=score(rows,data['records']),calls=data['count']))
def main():
    rows=fixtures()
    proof,current,p,u=start_proof('compareprobes63')
    controls=old()
    assert controls['code']==proof['script'] and controls['worker']==sha(WORKER)
    assert controls['test']==PROBES and controls['sources']==digest(rows)
    pinned=slate63.ensure()['candidates']
    start=FOLDER/'start.json'
    registered(start,dict(proof,test=PROBES,cases=len(rows),slate=sha(slate63.SLATE),control=sha(FOLDER/'controls.json')))
    records={}
    h=sha(start)
    with ThreadPoolExecutor(max_workers=3) as pool:
        pending={}
        for it in pinned:
            name=it['name'];final=name==current['name']
            if final:directory=u;code=current['sha256']
            else:
                directory=unpacked(it);code=it['sha256']
                verify_directory(archive(it),directory,code)
            pending[pool.submit(measure,rows,name,code,directory,final,h)]=name
        for q in as_completed(pending):
            x=q.result();n=x['method']
            assert n==pending[q] and x['calls']==56
            records[n]=sha(FOLDER/'releases'/(n+'.json'))
            if len(records)%50==0:print('own probes',len(records),len(pinned),now(),flush=True)
    assert len(records)==len(pinned)
    result=lock(FOLDER/'index.json',dict(utc=now(),start=h,primary=current['name'],releases=records,control=sha(FOLDER/'controls.json'),n=len(rows)))
    print('synthetic only',current['name'],read(FOLDER/'releases'/(current['name']+'.json'))['metrics']['all'])
    return result
if __name__=='__main__':
    if sys.argv[1:]==['--controls']:
        result=old()
        print('controls done',len(result['items']),result['n'])
    else:
        assert not sys.argv[1:]
        main()
