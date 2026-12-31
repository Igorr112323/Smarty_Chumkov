"""Make a compact timing appendix from the signed 44-case series. No timed code or package import."""
from evidence65 import *
from decimal import Decimal as N
DIR=O/'latency'
def read_rows(p):return list(csv.DictReader(p.read_text(encoding='utf-8-sig').splitlines()))
def bg(x):return str(x) if x is not None else ''
def main(release,proof):
    validate()
    base=read(DIR/'verified.json',proof)
    check(U/'qualification/release.json',release)
    assert base['qualified']==release
    rows=read_rows(check(DIR/'samples.csv',base['files']['samples.csv']))
    session=U/'timing/runs/release01'
    end=read(session/('complete.json'if base['accepted']else'incomplete.json'),base['report'])
    allrows=read_rows(check(session/'results.csv',end['csv']))
    details=[];outputs=[]
    for line in allrows:
        series=line['series']
        scenario=line['scenario']
        n=max(int(line['answer_chars']),int(line['document_chars']))
        limit={1000:'0.03',10000:'',50000:'1',2000000:'60'}[n]
        assert not line['limit'] if not limit else N(line['limit'])==N(limit)
        obs=[v for v in rows if v['series']==series and v['scenario']==scenario]
        if not obs:
            assert line['complete']=='False'
            continue
        assert all(v['receipt']==line['result_sha256'] for v in obs)
        assert len(obs)==(2 if n==2000000 else 6)
        assert [int(v['rep'])for v in obs]==list(range(len(obs)))
        a=obs[0];w=obs[1:]
        b=max(w,key=lambda x:N(x['seconds']))
        assert a['phase']=='cold'and all(v['phase']=='warm' for v in w)
        assert N(line['max_seconds'])==N(b['seconds']) and N(line['cold_seconds'])==N(a['seconds'])
        rec=dict(series=series,abi=a['python'],scenario=scenario,section9=a['section9'],answer=a['answer'],document=a['document'],
           chars=n,limit_s=limit,first_s=a['seconds'],worst_warm_s=b['seconds'],warm_count=len(w),
           first_pass=a['passed'],all_warm_pass=b['passed'],warm_ok=sum(v['passed']=='True'for v in w) if limit else '',
           first_margin_s=a['margin'],worst_warm_margin_s=b['margin'],legacy_warm_limit=b['previous'],legacy_warm_pass=b['pass_previous'],
           normalized_first_s=str(N(a['seconds'])*1000/n),normalized_worst_warm_s=str(N(b['seconds'])*1000/n),
           normalized_diagnostic_only=n==10000,process_peak=a['process_peak'],job_peak=a['job_peak'],sha=a['receipt'])
        details.append(rec)
    assert len(details)==base['valid']
    for arm in ('compact','rule53'):
        pool=[v for v in rows if v['arm']==arm]
        for n in (1000,10000,50000,2000000):
            for phase in ('cold','warm'):
                group=[v for v in pool if int(v['chars'])==n and v['phase']==phase]
                if not group:continue
                worst=max(group,key=lambda v:N(v['seconds']))
                applies=[v for v in group if v['limit']]
                linear=[v for v in group if N(v['seconds'])*1000<=N('0.03')*n]
                num=sum(v['passed']=='True'for v in applies)
                margin=N(worst['limit'])-N(worst['seconds'])if applies else None
                if applies:
                    assert len(applies)==len(group)and all(v['limit']==worst['limit']for v in applies)
                    assert (margin>=0)==(num==len(applies))
                outputs.append(dict(arm=arm,chars=n,phase=phase,samples=len(group),threshold_s=worst['limit'],applicable=len(applies),
                  passed=num if applies else '',all_met=bg(margin>=0 if applies else None),max_s=worst['seconds'],
                  margin_s=bg(margin),normalized_passes=len(linear),max_s_per_1000=str(N(worst['seconds'])*1000/n),
                  abi=worst['python'],scenario=worst['scenario'],rep=worst['rep'],max_alloc=max(int(v['process_peak'])for v in group)))
        cmp=base['counts'].get(arm)
        if cmp:
            for mode in ('cold','warm'):
                group=[d for d in outputs if d['arm']==arm and d['phase']==mode]
                assert [sum(int(t['passed']or 0)for t in group),sum(t['applicable']for t in group)]==cmp['all'][mode]
    assert base['accepted'] or base['issues']
    files={'cases.csv':save(DIR/'cases.csv',table(details)), 'limits.csv':save(DIR/'limits.csv',table(outputs))}
    record=dict(script=sha(Path(__file__)),release=release,source=proof,inputs=base['report'],files=files,
           all_cases=len(allrows),measured=len(details),issues=base['issues'],all_samples=len(rows),diagnostic=10000)
    print('Timing report',save(DIR/'index.json',encoded(record)+b'\n'),record['measured'],len(rows))
if __name__=='__main__':main(*sys.argv[1:])
