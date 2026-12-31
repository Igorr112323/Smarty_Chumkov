"""Audit archived timing receipts. No timers, worker launches or runtime imports."""
from evidence65 import *
from decimal import Decimal as Dec
import statistics
TIMING=U/'timing'
MARK='98ebbc67a4278e65f7e52e02c8c6524286e62277926d5623148fcd5386821518'
CONF='a3fbcbd9a4bbd4ba85839d89a0d7e7ca54878ecdcea947dd112431a7f5d887dc'
BASE='c226e464b5e49fc688fa8475cc94546e5ebcd1351e1df700b8767db4dc72d2e1'
DEMO='248de8e1e31eccd65fdc36900ec54f940d88d58e19d199f0b8bb348844bf9efa'
GATES={1000:'0.03',10000:'',50000:'1',2000000:'60'}
OLD={1000:'0.025',10000:'',50000:'0.8',2000000:'45'}
def signed(path):
    a=read(TIMING/'context/verified.json',MARK)
    assert a['identical_body_time'] and not a['measured']
    r=read(U/'qualification/complement/registration.json',CONF)
    assert r['inputs']['timing/context/verified.json']==MARK
    for n,h in a['code'].items():check(TIMING/n,h)
    launch=read(path/'launch.json')
    assert launch['bindings']==a['code']['binding65c.py'] and launch['script']==a['code']['time65c.py']
    return launch
def parse(p):return list(csv.DictReader(p.read_text(encoding='utf-8-sig').splitlines()))
def report(frozen,proof):
    validate()
    official=frozen!='engineering'
    folder=TIMING/'runs'/('release01'if official else 'l2first')
    if official:
        public=read(U/'qualification/release.json',frozen)
        launch=signed(folder)
        assert launch['options']['frozen'] and launch['options']['mode']=='full'
    else:assert proof==DEMO
    accepted=(folder/'complete.json').is_file()
    end=read(folder/('complete.json'if accepted else 'incomplete.json'),proof)
    assert end['engineering']!=official and end['integrity_ok']==accepted and end['tag']==folder.name
    start=read(folder/'session.json',end['session'])
    assert start['session_attempt']==sha(folder/'launch.json')
    assert start['serial']
    if official:
        assert start['options']==launch['options'] and start['material']['compact']['zip']==public['zip_sha256']
        assert start['material']['rule53']['zip']==BASE
    rows=parse(check(folder/'results.csv',end['csv']));summary=parse(check(folder/'summary.csv',end['summary_csv']))
    assert len(rows)==end['attempts']==(44 if official else 10)
    assert len(summary)==len(end['groups'])
    assert all(a=={k:str(v)for k,v in b.items()}for a,b in zip(summary,end['groups'],strict=True))
    assert len({(x['series'],x['scenario'])for x in rows})==len(rows)
    event=[];issues=[];groups=[]
    for series,h in end['reports'].items():
        area=folder/series
        out=read(area/'outcome.json',h)
        part=[x for x in rows if x['series']==series]
        assert out['session']==end['session'] and len(out['checks'])==len(part)==(11 if official else 5)
        assert [v for v in end['groups']if v['series']==series]==out['counts']
        arm=series.split('-')[0]
        for row in part:
            case=row['scenario']
            assert re.fullmatch('[a-z0-9-]+',case)
            review=read(area/(case+'.review.json'),out['checks'][case])
            attempt=read(area/(case+'.attempt.json'),review['attempt'])
            assert attempt['session']==end['session'] and review['row']['scenario']==case
            assert row['zip']==start['material'][arm]['zip'] and row['tag']==folder.name
            if row['complete']!='True':
                assert not accepted
                issues.append(dict(series=series,scenario=case,kind=row['status'],source=out['checks'][case]))
                continue
            rec=read(area/(case+'.json'),row['result_sha256'])
            assert rec['begin']==row['begin_sha256']==sha(area/(case+'.begin.json'))
            assert rec['complete'] and rec['data']==review['proof'] and review['proof']['zip']==row['zip']
            assert rec['input']==end['shared_input_hashes'][case]==[row['answer_sha256'],row['document_sha256']]
            a=rec['stats']
            n=max(int(row['answer_chars']),int(row['document_chars']))
            assert row['section9']in ('True','False')
            s9=row['section9']=='True';limit=GATES[n];prev=OLD[n] if s9 else ''
            assert (Dec(row['limit'])==Dec(limit) if limit else not row['limit'])
            assert (Dec(row['internal'])==Dec(prev) if prev else not row['internal'])
            warm=a['samples_seconds']
            assert int(row['runs'])==len(warm)==(1 if n==2000000 else 5)
            assert [float(row['warm'+str(i+1)])for i in range(len(warm))]==warm
            assert max(warm)==float(row['max_seconds'])==a['max_seconds']
            assert statistics.median(warm)==a['median_seconds']==float(row['median_seconds'])
            cold=a['cold_seconds'];assert cold==float(row['cold_seconds'])
            for value,field,bound in [(cold,'cold_pass',limit),(max(warm),'warm_pass',limit),(max(warm),'legacy_pass',prev)]:
                passed=Dec(str(value))<=Dec(bound) if bound else None
                assert rec[field] is passed and row[field]==('' if passed is None else str(passed))
            for i,z in enumerate([cold]+warm):
                value=Dec(str(z))
                event.append(dict(arm=arm,series=series,python=row['python'],scenario=case,section9=s9,
                       chars=n,answer=row['answer_chars'],document=row['document_chars'],rep=i,phase='warm'if i else 'cold',
                       seconds=repr(z),limit=limit,margin=str(Dec(limit)-value) if limit else '',
                       passed=value<=Dec(limit) if limit else None,
                       previous=prev if i else '',pass_previous=value<=Dec(prev)if prev and i else None,
                       process_peak=rec['process']['peak_committed_process'],job_peak=rec['process']['peak_committed_job'],
                       receipt=row['result_sha256']))
    assert len(issues)+end['valid_measurements']==len(rows)
    for name in sorted(end['reports']):
        for n in GATES:
            for phase in ('cold','warm'):
                points=[v for v in event if v['series']==name and v['chars']==n and v['phase']==phase]
                if not points:continue
                worst=max(points,key=lambda x:Dec(x['seconds']))
                numbers=[x['passed']for x in points if x['passed']is not None]
                groups.append(dict(series=name,python=worst['python'],chars=n,phase=phase,attempts=len(points),limit=GATES[n],
                         passed=sum(numbers),applicable=len(numbers),max_seconds=worst['seconds'],min_margin=worst['margin'],
                         scenario=worst['scenario'],max_process=max(t['process_peak']for t in points),max_job=max(t['job_peak']for t in points)))
    detail={}
    for arm in sorted({v['arm']for v in event}):
        armrows=[v for v in event if v['arm']==arm];detail[arm]={}
        for name,fn in [('all',lambda x:True),('protocol',lambda x:x['section9']),('extra',lambda x:not x['section9'])]:
            selected=[v for v in armrows if fn(v)]
            metrics={}
            for scope,phase,key in [('cold','cold','passed'),('warm','warm','passed'),('legacy_warm','warm','pass_previous')]:
                n=[v[key]for v in selected if v['phase']==phase and v[key]is not None]
                metrics[scope]=[sum(n),len(n)]
            detail[arm][name]=dict(count=len(selected),**metrics)
        if official and accepted:
            assert detail[arm]['all']['count']==92
            assert detail[arm]['all']['cold'][1]==20 and detail[arm]['all']['warm'][1]==60
    if not official:
        print('Existing engineering receipt only',len(event),len(issues));return
    directory=O/'latency';files={}
    if event:
        files={'samples.csv':save(directory/'samples.csv',table(event)),'extrema.csv':save(directory/'extrema.csv',table(groups))}
    doc=dict(qualified=frozen,code=sha(Path(__file__).resolve()),report=proof,accepted=accepted,
        all_attempts=len(rows),valid=end['valid_measurements'],issues=issues,files=files,counts=detail,
        peak_process=max([v['process_peak']for v in event],default=None),peak_job=max([v['job_peak']for v in event],default=None))
    print('Evidence',save(directory/'verified.json',encoded(doc)+b'\n'),detail)
if __name__=='__main__':report(*sys.argv[1:])
