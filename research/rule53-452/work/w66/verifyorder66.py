"""Verify ordered452 portable computation against the full independently trained estimators."""
from control66 import *
import subprocess
ASSEMBLE='9ec11b0b2557f56defd65c5839246f305836895d872e2f3936ee7b42cfe3d63b'
pin(R/'makeorder66.py',ASSEMBLE)
import makeorder66 as mk
from makeorder66 import DKEY,W,order
st=order.st
rel=order.rel
exe=rel.exe
m=st.m
X=exe.X;XP=exe.XP;EXE=exe.EXE
environment=exe.environment
BINARY='1e8d91397432d863b7287f782fd92c0afd6f0142e339daa1445d7ce9a3784cec'
BASE_ORDER=X/'ordered'
def call(path,sig,v,inputs,mode,run):
    pin(X/'plan.md',XP)
    py=pin(*EXE[v]);worker=pin(X/'processor452.py',BINARY)
    assert __debug__ and run.resolve()==run and X in run.parents and not run.exists()
    cmd=[str(py),'-I','-S','-B','-X','utf8','-u',str(worker),str(path),sig,mode]
    env=environment(run)
    proc=subprocess.run(cmd,input=encode(inputs),capture_output=True,timeout=2400,cwd=run,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
    save(run/'stderr.log',proc.stderr)
    meta=dict(utc=now(),worker=BINARY,release=sig,version=v,exit=proc.returncode,code=sha(Path(__file__)),mode=mode,calls=len(inputs),
        answers=H(proc.stdout),stderr=H(proc.stderr))
    seal(run/'exit.json',meta)
    if proc.returncode!=0:raise RuntimeError('failure in isolated '+run.name)
    result=json.loads(proc.stdout)
    rows=result.pop('items')
    assert result['program']==BINARY and result['receipt']==sig and result['runtime']==v
    assert len(rows)==result['count']==len(inputs)and result['files']==(136 if mode=='old'else 126)
    return rows,dict(meta=meta,details=result,receipt=sha(run/'exit.json'))

def config(reg,sig,part,receipt,sets):
    assert part in ('C','T')and re.fullmatch('o[0-9]+',sets)
    mk.authorized(reg);dec,base=mk.loadset(DKEY)
    directory=R/'shipment/folds'/sets
    proof=read(directory/'proof.json',sig)
    assert proof['program']==ASSEMBLE and proof['lock']==reg and proof['decision']==DKEY and len(proof['releases'])==10
    if part=='C':
        assert receipt==DKEY
        data=read(W/'C.json',dec['C'])
        control=dec['control']
    else:
        doc=read(W/'complete.json',receipt)
        assert doc['selection']==DKEY and doc['pairs']==551 and doc['groups']==533
        assert not any(doc[k]for k in ('val','M7','M8','held'))
        data={s:read(W/(s+'-T.json'),doc['reports'][s])for s in st.SC}
        control=doc['reference']
    report=read(rel.ZONE/'counts'/part/'complete.json',control)
    assert report['part']==part and report['freeze']==mk.REFREL
    for s in st.SC:
        previous=read(rel.ZONE/'counts'/part/(s+'.json'),report['scheme'][s])
        variant=data[s]
        assert variant['parameters']['fixed-all']==[452]*5
        assert all(variant['reports'][key]==previous['reports'][key]for key in ('rule53','rule53-vessel-2','fixed-statement'))
    return directory,proof,report['control'],data,dec
def run(reg,sig,part,receipt,sets,version,tag):
    assert version in EXE and re.fullmatch('r[0-9]+',tag)
    folder,proof,rc,data,dec=config(reg,sig,part,receipt,sets)
    weights=order.verified(dec)
    base=BASE_ORDER/part/tag/version
    assert not (base/'complete.json').exists()
    g,_,folds,groups,meta=source()
    begin=st.ensure(base/'start.json',dict(reg=reg,part=part,series=sets,receipt=receipt,zip_proof=sig,decision=DKEY,
        schema=meta['schemes'],version=version,worker=BINARY,controller=sha(Path(__file__)),plan=mk.PLAN))
    runs={};n=0
    for s in st.SC:
        known=st.rb.restore(part,'C'if part=='C'else mk.TRAINKEY,rc,g,folds,s)
        pred=data[s]['reports']['fixed-all']
        for k in range(5):
            ids=rel.take(folds,s,k,part);label=st.safe_idx(s,k)
            name=label+'-fixed';entry=proof['releases'][name];path=folder/name
            record=read(path/'receipt.json',entry['receipt']);recipe=record['recipe']
            assert record['zip']==entry['zip']and tuple(record['option'])==mk.OPTION and record['fold']==label
            assert recipe['weights']==entry['trained']==dec['weights'][label]and recipe['decision']==DKEY
            assert not recipe['full']and not recipe['test'] and recipe['binding']==reg
            assert mk.reduce(weights[label])==read(path/'expanded/spanver/learn66.json',entry['weights'])
            expected=pred['details'][k]
            dst=base/label;report=dst/'result.json';sealfile=dst/'verified.json'
            if report.exists()and sealfile.exists():
                code=read(sealfile)['sha256'];r=read(report,code)
                assert r['equal'] and r['archive']==entry and r['start']==begin and r['report']==expected
            else:
                pairs=[[g[i]['model_output'],g[i]['document_text']]for i in ids]
                launch=dst/'job';t=0
                while launch.exists():
                    t+=1;launch=dst/('job-'+str(t))
                obs,rec=call(path,entry['receipt'],version,pairs,'open',launch)
                actual=[q['output']for q in obs]
                exact=[m.minimal(order.alg.standalone(g[i],order.alg.anchors(known,i),weights[label],mk.OPTION))for i in ids]
                for i,y in zip(ids,actual,strict=True):m.stable(y,g[i]['model_output'])
                assert len(obs)==len(actual)==len(exact)==len(ids)==expected['pairs']
                got=m.score([g[i]for i in ids],actual)
                matches={k:got[k]==v for k,v in expected.items()}
                matches['all_fields']=exact==actual and H(encode(exact))==H(encode(actual))
                r=dict(archive=entry,start=begin,observed=H(encode(obs)),product=H(encode(actual)),
                   independent=H(encode(exact)),report=got,metadata=rec,checks=matches,equal=all(matches.values()))
                code=seal(report,r)
                seal(sealfile,dict(sha256=code))
                if not r['equal']:
                    print('Mismatch in',label,part,version,[k for k,y in matches.items()if not y])
                    raise RuntimeError('No access to individual examples')
            runs[label]=code;n+=expected['pairs']
            print('Ordered parity',part,version,label,n,now(),flush=True)
    assert len(runs)==10 and n==1102
    print('Complete',seal(base/'complete.json',dict(start=begin,utc=now(),worker=BINARY,controller=sha(Path(__file__)),version=version,
        part=part,receipt=receipt,decision=DKEY,zip_proof=sig,runs=runs,calls=n,folds=10)))
def compare(reg,sig,part,receipt,sets,tag,lo,hi):
    assert re.fullmatch('r[0-9]+',tag)
    folder,proof,rc,data,dec=config(reg,sig,part,receipt,sets)
    base=BASE_ORDER/part/tag
    versions=dict(zip(EXE,(lo,hi),strict=True));allruns=[]
    for v,c in versions.items():
        new=read(base/v/'complete.json',c);start=read(base/v/'start.json',new['start'])
        assert new['version']==v and new['part']==part and new['decision']==DKEY and new['receipt']==receipt and new['calls']==1102
        assert new['worker']==BINARY and new['zip_proof']==sig and new['controller']==sha(Path(__file__))
        assert start['reg']==reg and start['part']==part and start['decision']==DKEY
        runs={k:read(base/v/k/'result.json',n)for k,n in new['runs'].items()}
        assert len(runs)==10
        assert all(d['equal']and d['start']==new['start']and d['archive']==proof['releases'][k+'-fixed']for k,d in runs.items())
        allruns.append({k:{u:r[u]for u in ('observed','product','independent','report')}for k,r in runs.items()})
    assert allruns[0]==allruns[1]
    print('Compared',part,seal(base/'proof.json',dict(utc=now(),part=part,decision=DKEY,registration=reg,zip_proof=sig,
       series=sets,versions=versions,receipt=receipt,calls=2204,identical=True,controller=sha(Path(__file__)))))
if __name__=='__main__':
    task,*args=sys.argv[1:]
    {'run':run,'compare':compare}[task](*args)
