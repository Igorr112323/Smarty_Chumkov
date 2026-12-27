"""Read the machine records, recompute candidate-engine decision and status for every timing trial."""
from pathlib import Path
import sys,statistics
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import *
ARMS=('compact310','compact312','prior030','rule53','lexical','model')
LABELS=('0.4.0 · Python 3.10','0.4.0 · Python 3.12','0.3.0 · Python 3.10','0.2.3 + rule53','Режим lexical','Режим model')
LIMITS={1000:Fr(3,100),10000:None,50000:Fr(1),2000000:Fr(60)}
NATIVE='spanver-0.4.0.exe'
RUNTIME='spanver-0.4.0.zip'
def compare_development(ev,source):
    frozen=read(ev/'frozen.json')
    pub=ev/'function'
    engine=pub/'engineering'
    run=read(pub/'runtime.json')
    assert run['frozen']==filehash(ev/'frozen.json') and run['no_new_validation'] and not run['authorization_for_final_test']
    proof=ensure(engine/'equivalence.json',run['confirmed'])
    result=ensure(engine/'comparison.json',run['comparison'])
    start=ensure(engine/'start.json',result['start'])
    assert proof['frozen']==run['frozen'] and run['script']==filehash(source/'code/clocktrial63.py')
    assert proof['code']==run['script']==result['program']==start['code']
    assert proof['plan']==filehash(source/'plans/runtime/plan.md')==start['plan']==result['plan']
    assert start['proof']==result['proof']==run['confirmed']
    assert run['engine']==result['version'] and proof['packages']['base']==run['original']==run['validation_artifact']==frozen['item']['sha256']
    assert proof['packages'][run['engine']]==run['sha256']
    assert result['primary']==frozen['primary']==run['name']
    sat([frozen['utc'],proof['utc'],start['utc'],result['utc'],run['utc']])
    stages=('base','E1','E2')
    rows=[]
    assert len(result['rows'])==6
    sizes=[(1017,1025),(1017,1025),(1387,1387),(3561,47883),(46169,46169),(47033,5251)]
    for i,part in enumerate(result['rows']):
        assert len({q['input'] for q in part.values()})==1
        assert len({q['stats']['source'] for q in part.values()})==1
        previous=None
        for j in range(3):
            name=stages[(i+j)%3]
            r=part[name];data=r['stats']
            path=engine/'measurements'/(r['case']+'-'+name+'.json')
            assert read(path)==r
            marker=ensure(path.with_suffix('.started.json'),r['begin'])
            assert all(r[k]==v for k,v in marker.items() if k!='utc')
            assert r['start']==result['start'] and r['sha']==proof['packages'][name] and r['trial']==[i,j]
            assert r['program']==start['worker']==filehash(source/'code/armtime63.py')
            assert data['method']==run['name'] and data['worker']==PY[0]
            assert tuple(data['lengths'])==sizes[i] and data['longest']==max(sizes[i])
            assert len(data['warm_ns'])==5 and data['median_ns']==statistics.median(data['warm_ns'])
            assert min(data['warm_ns'])>0
            sat([previous or start['utc'],marker['utc'],r['utc'],result['utc']]);previous=r['utc']
            rows.append(dict(case=r['case'],order=i,rotation=j,version=name,answer=sizes[i][0],document=sizes[i][1],
                cold_ns=data['cold_ns'],median_ns=data['median_ns'],process_ns=r['wall_ns'],
                scaled=str(Fr(data['median_ns'],data['longest'])),same_output=part['base']['stats']['answer']==data['answer'],
                sha256=r['sha'],**{'warm_'+str(k+1)+'_ns':x for k,x in enumerate(data['warm_ns'])}))
    choices=[]
    for order,name in enumerate(stages):
        d=[row for row in rows if row['version']==name]
        total=sum(Fr(r['scaled']) for r in d)
        top=max(r['median_ns'] for r in d[1:3])
        same=all(r['same_output'] for r in d)
        score=result['scores'][name]
        if name=='base':
            base=total;fast=top;eq=True
        else:
            item=proof['arms'][name]
            eq=all(p['all_same'] for p in item['pins'].values())
            assert eq==item['equivalent']
        size=score['bytes']
        elig=eq and same and size<=600000 and top<=fast and 20*total<=19*base
        expected=dict(rate=str(total),worst_short_median_ns=top,relative_gain=str(1-total/base),equal_dev=same,
            equal_train=eq,small_enough=size<=600000,bytes=size,qualifies=elig)
        assert score==expected
        if elig:choices.append((total,size,order,name))
    assert run['engine']==(min(choices)[3] if choices else 'base')
    return rows
def check_published(ev,source,directory):
    pub=ev/'function';op=pub/'operations'
    identity=read(op/'identity.json')
    run=ensure(pub/'runtime.json',identity['runtime'])
    chosen=ensure(ev/'frozen.json',run['frozen'])['item']
    assert identity['operations']==filehash(source/'plans/operations/plan.md')
    p=directory/RUNTIME
    m=package(p,run,chosen,False)
    assert identity['zip']==run['sha256'] and identity['model']==run['model']==chosen['model_sha256']
    assert run['web']==WEB and run['calibration']==CAL and run['original']==chosen['sha256']
    binary=directory/NATIVE
    assert filehash(binary)==identity['exe'] and binary.stat().st_size==identity['exe_bytes']
    assert binary.open('rb').read(2)==b'MZ'
    return identity
def tidy(value):return None if value is None else str(value)
def timing(ev,source):
    root=ev/'function/operations/timing'
    identity=read(root.parent/'identity.json')
    finish=read(root/'complete.json')
    session=ensure(root/'session.json',finish['origin'])
    assert session['native_freeze']==filehash(root.parent/'identity.json')
    assert session['runtime']==identity['runtime'] and session['binary']==identity['exe']
    assert session['arms']==list(ARMS) and session['serial'] and session['timeout']==220 and session['cap']==8*1024**3
    assert session['pinned']['program']==filehash(source/'code/bench63.py') and session['pinned']['job']==filehash(source/'code/job63.py')
    flat=[];grouped=[]
    last=identity['utc']
    for label,arm in zip(LABELS,ARMS):
        path=root/arm
        summary=ensure(path/'outcome.json',finish['reports'][arm])
        meta=summary['data']
        assert meta['session']==finish['origin'] and meta['arm']==arm
        assert meta['python']==(PY[0] if arm in ('compact310','prior030','rule53') else PY[1])
        if arm not in ('prior030','rule53'):assert meta['zip']==identity['zip']
        rows=summary['results']
        assert len(rows)==(6 if arm in ('lexical','model') else 11)
        for i,r in enumerate(rows):
            q=r['case']
            assert q==session['cases'][arm][i] and r['data']==meta and r['input']==finish['checksums'][q['scenario']]
            p=path/(q['scenario']+'.json')
            assert read(p)==r
            begin=ensure(p.with_suffix('.begin.json'),r['begin'])
            assert all(r[k]==v for k,v in begin.items() if k!='utc')
            sat([last,begin['utc'],r['utc'],summary['utc'],finish['utc']]);last=r['utc']
            n=max(q['answer_chars'],q['document_chars'])
            limit=LIMITS[n]; legacy=Fr(str(q['internal'])) if q['internal'] is not None else None
            assert limit==(None if q['limit'] is None else Fr(str(q['limit'])))
            assert q['section9']==(i<6)
            pinfo=r['process']
            assert pinfo['process_cap']==session['cap'] and pinfo['wall_ns']>0
            record=dict(arm=arm,label=label,python=meta['python'],scenario=q['scenario'],kind=q['kind'],section9=q['section9'],
                 answer_chars=q['answer_chars'],document_chars=q['document_chars'],limit=q['limit'],legacy=q['internal'],
                 valid=r['complete'],status=pinfo['status'],validation_issue=r.get('validation_issue'),
                 cold_s=None,warm_median_s=None,warm_max_s=None,repeats=None,cold_pass=None,warm_pass=None,legacy_pass=None,
                 cold_margin_s=None,warm_margin_s=None,cold_per_1000_s=None,warm_per_1000_s=None,
                 cold_per_1000_pass=None,warm_per_1000_pass=None,
                 wall_ns=pinfo['wall_ns'],peak_process=pinfo['peak_committed_process'],peak_job=pinfo['peak_committed_job'],
                 exit_code=pinfo.get('exit_code'),source=p.relative_to(ev).as_posix(),sha256=filehash(p),
                 zip_sha256=meta['zip'],answer_sha256=r['input'][0],doc_sha256=r['input'][1])
            samples=[]
            if r['complete']:
                assert pinfo['status']=='measured' and pinfo['exit_code']==0
                z=r['stats']
                assert z['version'].split()[0]==meta['python'] and z['method']==meta['method']
                assert [z['answer_sha256'],z['document_sha256']]==r['input']
                samples=z['samples_seconds']
                assert z['runs']==len(samples)==(1 if n==2000000 else 5)
                assert max(samples)==z['max_seconds'] and statistics.median(samples)==z['median_seconds']
                record.update(cold_s=z['cold_seconds'],warm_median_s=z['median_seconds'],warm_max_s=max(samples),repeats=len(samples))
                for k,t in (('cold',z['cold_seconds']),('warm',max(samples)),('legacy',max(samples))):
                    bound=legacy if k=='legacy' else limit
                    val=Fr(str(t))
                    assert val>0
                    good=val<=bound if bound is not None else None
                    assert good==r[k+'_pass']
                    record[k+'_pass']=good
                    if k!='legacy':
                        record[k+'_margin_s']=tidy(bound-val) if bound is not None else None
                        record[k+'_per_1000_s']=str(val*1000/n)
                        record[k+'_per_1000_pass']=val*1000/n<=LIMITS[1000]
            else:assert r.get('validation_issue') or pinfo['status'] in ('timeout','error')
            for j in range(5):record['warm_'+str(j+1)+'_s']=samples[j] if j<len(samples) else None
            flat.append(record)
        for subgroup,ds in (('all',rows),('protocol6',rows[:6]),('extra',rows[6:])):
            if not ds:continue
            actual=summary['groups'][subgroup]
            assert actual==finish['summary'][arm][subgroup]
            passed=sum(bool(z['complete']) for z in ds)
            assert actual['count']==len(ds) and actual['completed']==passed
            for mode in ('cold','warm','legacy'):
                eligible=[z for z in ds if z['case']['internal' if mode=='legacy' else 'limit'] is not None]
                size=len(eligible)
                ok=sum(z['complete'] and z[mode+'_pass'] for z in eligible)
                assert actual[mode]==dict(passed=ok,total=size,all=(ok==size if size else None))
                grouped.append(dict(arm=arm,group=subgroup,timing=mode,attempts=len(ds),complete=passed,applicable=size,passed=ok,
                    failed=sum(z['complete'] and not z[mode+'_pass'] for z in eligible),
                    unknown=sum(not z['complete'] for z in eligible),all_verified=actual[mode]['all']))
        last=summary['utc']
    assert len(flat)==56
    return flat,grouped

