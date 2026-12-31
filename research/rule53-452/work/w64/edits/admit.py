"""F29 one-shot qualification on synthetic material and the train-only geometry."""
import os,json,sys,hashlib,subprocess,datetime
from pathlib import Path
F=Path(__file__).resolve().parent
W=F.parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def receipt(path,data):
    with path.open('x',encoding='utf8',newline='\n') as f:
        json.dump(data,f,sort_keys=True,ensure_ascii=False,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    print(path.name,sha(path),flush=True)
def stamp():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def test():
    reg=read(F/'registration.json')
    assert reg['plan']==sha(F/'plan.md')=='8a1f9c70e130702ed0e44db7887eaf873dd7e9d804b50f2bd733e723bc37cbca'
    assert reg['loader']==sha(W/'data64.py') and reg['base']==sha(W/'plan.md')
    model=W/'details/details64.py'
    assert sha(model)=='805a8c49ccf5afe9bf04c02c99afaea64c9ef58a1eda3b8687860b441a759191'
    assert (F/'adjust.py').read_bytes().startswith(model.read_bytes().rstrip())
    paths=[model,W/'data64.py',W/'review/plan.md',W/'qualification/plan.md',F/'plan.md',F/'registration.json',F/'edcheck.py',F/'adjust.py',Path(__file__)]
    hashes={p.relative_to(W).as_posix():sha(p) for p in paths}
    receipt(F/'test-start.json',dict(files=hashes,utc=stamp()))
    results=[]
    for py in (os.environ['PY10'],sys.executable):
        job=subprocess.run([py,'-I','-B','-S','-X','utf8',str(F/'edcheck.py')],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        if job.returncode:
            print(job.stderr.decode('utf8')[-1100:])
            receipt(F/'test-failure.json',dict(error=job.stderr.decode('utf8'),utc=stamp()))
            raise ValueError('synthetic tests did not pass')
        results.append(json.loads(job.stdout))
    assert results[0]['checks']==results[1]['checks'] and [t['python'] for t in results]==['3.10.11','3.12.14']
    print(results)
    receipt(F/'tested.json',dict(start=sha(F/'test-start.json'),utc=stamp(),results=results))
def audit(tag,families):
    assert tag.isalnum() and all(p.isalpha() and p.startswith('x') for p in families)
    assert read(F/'tested.json')['start']==sha(F/'test-start.json')
    for p,h in read(F/'test-start.json')['files'].items():assert sha(W/p)==h
    sys.path[:0]=[str(F),str(W)]
    from data64 import source_train
    import adjust as ed
    checks={}
    for fam in families:
        d=W/fam
        for n in ('results.json','local/coords.json','complete.json','training.json','lock.json'):
            p=d/n
            checks[p.relative_to(W).as_posix()]=sha(p)
        assert sha(d/'local/coords.json')==read(d/'results.json')['local_coords']
    receipt(F/(tag+'-start.json'),dict(files=checks,utc=stamp(),tested=sha(F/'tested.json')))
    g,_,_,spl,_,_=source_train()
    base=[(r['document_text'],r['model_output']) for r in g]
    count=sum(ed._edits_signal(d,a)!=((),False) for d,a in base)
    seen=changed=calls=0
    for fam in families:
        z=W/fam/'local/coords.json'
        for key,records in read(z).items():
            assert key in ('gkf.T','v7.T','v7.C','gkf.C')
            for idx,output in records.items():
                assert len(output)==len(base)
                for (d,a),spans in zip(base,output,strict=True):
                    intervals=tuple(map(tuple,spans))
                    calls+=1
                    if not intervals:continue
                    seen+=1
                    changed+=ed.adjust64(d,a,intervals,())!=(intervals,())
    report=dict(protocol_version='1.0.0',start=sha(F/(tag+'-start.json')),code=sha(F/'adjust.py'),utc=stamp(),
                rows=len(g),signals=count,decisions=calls,nonempty=seen,changed=changed,admissible=count==changed==0,
                val=False,held=False,semantic=False)
    receipt(F/(tag+'-complete.json'),report)
    print(report)
    assert count==changed==0
if __name__=='__main__':
    if sys.argv[1:]==['test']:test()
    elif sys.argv[1]=='audit':audit(sys.argv[2],sys.argv[3:])
    else:raise ValueError('mode')
