"""Execute the actual compact fold releases. No messages can contain corpus examples."""
from control66 import *
pin(R/'relationaudit66.py','f73ebbcd9a1bcf24ae6a5e2495463a0c75ad6c2a0c68e56a3c8b28cc75e26852')
import relationaudit66 as rel
exe=rel.exe;st=rel.st;m=rel.m
REG='bcf6ba5f631b3600027d97a4b3a3115ed44416f656f5336630cf6f354893636c'
BASE=exe.X/'folds'
def config(key,part,counts):
    rel.confirm(REG)
    assert part in ('C','T')
    path=rel.ZONE/'counts'/part
    report=read(path/'complete.json',counts)
    assert report['freeze']==key and report['part']==part and report['source']==sha(Path(rel.__file__))
    doc=read(rel.ZONE/'freeze.json',key)
    assert doc['registered']==REG
    proof=read(R/'shipment/folds'/doc['sets']/'proof.json',doc['proof'])
    assert proof['decision']==doc['decision'] and len(proof['releases'])==20
    assert proof['program']==sha(Path(exe.make.__file__))
    targets={s:read(path/(s+'.json'),report['scheme'][s])for s in st.SC}
    return doc,proof,targets
def run(key,part,counts,version,trial):
    assert version in exe.EXE and re.fullmatch('r[0-9]+',trial)
    doc,proof,targets=config(key,part,counts)
    out=BASE/part/trial/version
    assert not(out/'complete.json').exists()
    g,_,folds,groups,meta=source()
    now_item=dict(version=version,controller=sha(Path(__file__)),part=part,program=exe.BINARY,freeze=key,counts=counts,
        trained_on_A=True,registration=REG,selection=doc['decision'],plan=exe.XP,scheme=meta['schemes'],trial=trial)
    start=st.ensure(out/'start.json',now_item)
    records={};total_calls=0;unique_requests=0
    for s in st.SC:
        for k in range(5):
            ids=rel.take(folds,s,k,part)
            label=st.safe_idx(s,k)
            wanted=targets[s]
            inp=[[g[i]['model_output'],g[i]['document_text']]for i in ids]
            cache={}
            for mode in rel.MODES:
                n=label+'-'+mode
                zone=out/n;entry=proof['releases'][n]
                path=R/'shipment/folds'/doc['sets']/n
                fixed=read(path/'receipt.json',entry['receipt'])
                assert fixed['zip']==entry['zip']and fixed['recipe']['mode']==mode
                assert fixed['recipe']['weights']==read(st.L/'decision.json',doc['decision'])['weights'][label]
                assert fixed['option'][0]in ('base','L','D')and fixed['fold']==label and not fixed['recipe']['test']
                wp=mode+'-statement'
                expected=wanted['reports'][wp]['details'][k]
                sig=wanted['verified_rows'][wp][k]
                summary=zone/'result.json';sealfile=zone/'result.sha'
                if summary.exists()and sealfile.exists():
                    stamp=read(sealfile)['sha256']
                    rec=read(summary,stamp)
                    assert rec['start']==start and rec['archive']==entry and rec['equal'] and rec['report']==expected
                    assert rec['signed']==sig
                else:
                    if entry['zip']not in cache:
                        batch=zone/'job'
                        if batch.exists():
                            j=1
                            while (zone/('job-'+str(j))).exists():j+=1
                            batch=zone/('job-'+str(j))
                        rows,metadata=exe.call(path,entry['receipt'],version,inp,'open',batch)
                        preds=[t['output']for t in rows]
                        for i,answers in zip(ids,preds,strict=True):m.stable(answers,g[i]['model_output'])
                        got=m.score([g[i]for i in ids],preds)
                        digest=H(encode([m.minimal(x) for x in preds]))
                        num=len(rows)
                        assert num==len(ids)==got['pairs']
                        body=dict(metadata=metadata,features=H(encode([{k:t[k]for k in ('share','means','count','path')}for t in rows])),
                           observed=H(encode(rows)),n=num,source=n)
                        cache[entry['zip']]=got,digest,body
                    got,digest,body=cache[entry['zip']]
                    checks={j:(expected[j]==v)for j,v in got.items()}
                    checks['all_fields']=digest==sig
                    rec=dict(start=start,archive=entry,checks=checks,report=got,signed=digest,equal=all(checks.values()),
                        actual=body,executed=body['source']==n)
                    stamp=seal(summary,rec)
                    seal(sealfile,dict(sha256=stamp))
                    if not rec['equal']:
                        print('Mismatch',n,part,version,[j for j,v in checks.items()if not v],flush=True)
                        raise RuntimeError('Disagreement, no per-row access')
                records[n]=stamp
                total_calls+=len(ids)
                unique_requests+=len(ids)*rec['executed']
            print(version,part,label,'verified',total_calls,unique_requests,now(),flush=True)
    assert len(records)==20 and total_calls==2204 and 1102<=unique_requests<=2204
    print('Implementation verified',version,part,seal(out/'complete.json',dict(utc=now(),begin=start,protocol_version='1.0.0',
        runs=records,checks=total_calls,executed=unique_requests,folds=10,schemes=list(st.SC),version=version)))
def combine(key,part,counts,trial,lo,hi):
    doc,proof,targets=config(key,part,counts)
    dest=BASE/part/trial;bundles={}
    for v,h in zip(exe.EXE,[lo,hi],strict=True):
        p=dest/v;all_runs=read(p/'complete.json',h);start=read(p/'start.json',all_runs['begin'])
        assert start['freeze']==key and start['controller']==sha(Path(__file__))and start['counts']==counts
        assert start['version']==v and start['part']==part and start['trial']==trial
        runs={n:read(p/n/'result.json',sig)for n,sig in all_runs['runs'].items()}
        assert set(runs)==set(proof['releases'])
        for n,rec in runs.items():
            assert rec['equal']and rec['archive']==proof['releases'][n]and rec['start']==all_runs['begin']
        bundles[v]=(runs,all_runs)
    a,b=[q[0]for q in bundles.values()]
    for n in a:
        assert a[n]['report']==b[n]['report']and a[n]['signed']==b[n]['signed']
        assert a[n]['actual']['features']==b[n]['actual']['features']and a[n]['actual']['observed']==b[n]['actual']['observed']
    summary={v:dict(checks=bundle['checks'],executed=bundle['executed'])for v,(run,bundle)in bundles.items()}
    print('Parity',part,summary,seal(dest/'proof.json',dict(utc=now(),counts=counts,freeze=key,part=part,
         bundles=dict(zip(exe.EXE,[lo,hi])),summary=summary,identical=True,code=sha(Path(__file__)))))
if __name__=='__main__':
    command,*args=sys.argv[1:]
    {'run':run,'compare':combine}[command](*args)
