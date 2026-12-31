"""Serial official timer for one primary after local freeze. No alternative models or retries."""
from qpaths64 import *
import bench63 as b
from fractions import Fraction
ARMS=(('compact310','3.10.11'),('compact312','3.12.14'))
def fixed():
    rows=[list(b.cases(j)) for j,v in ARMS]
    assert all(len(g)==11 and sum(x['section9'] for x in g)==6 for g in rows)
    assert rows[0]==rows[1] and len({q['scenario'] for q in rows[0]})==11
    versions={p:sha(Path(x).resolve(strict=True)) for p,x in [('3.12.14',sys.executable),('3.10.11',os.environ['PY10'])]}
    d=dict(timer=sha(Path(__file__)),old=b.pin(),libraries=sha(D/'qpaths64.py'),cap=8*1024**3,timeout=220,
           scenarios=rows[0],machine=b.machine(),executables=versions,arms=ARMS)
    return d
def annotate(row,h):
    c=row['case'];m=max(c['answer_chars'],c['document_chars'])
    assert m in (1000,10000,50000,2000000)
    assert c['limit']=={1000:.03,10000:None,50000:1,2000000:60}[m]
    r=dict(row,record=h)
    if row['complete']:
        raw=row['stats']
        times=raw['samples_seconds']
        assert all(math.isfinite(x) and x>0 for x in times+[raw['cold_seconds']])
        assert row['process']['exit_code']==0 and raw['runs']==(1 if m==2000000 else 5)
        assert raw['path']=='plugin64' if (c['answer_chars']<=4096 and c['document_chars']<=65536) else raw['path'].startswith('E2-')
        assert len(raw['token_features'])==5 and raw['tokens']>0
        for t,n,q in [('cold','cold_seconds','limit'),('warm','max_seconds','limit'),('legacy','max_seconds','internal')]:
            x=Fraction(str(raw[n]))
            p=Fraction(str(c[q])) if c[q] is not None else None
            assert row[t+'_pass']==(None if p is None else x<=p)
            r[t+'_remaining']=str(p-x) if p is not None else None
            if t!='legacy':
                r[t+'_30ms_per_k_remaining']=str(Fraction(3,100)-x*1000/m)
                r[t+'_linear']=x*1000/m<=Fraction(3,100)
    return r
def summary(data):
    out={}
    for g,rows in [('all',data),('protocol6',[x for x in data if x['case']['section9']]),
                 ('additional',[x for x in data if not x['case']['section9']])]:
        report=dict(n=len(rows),completed=sum(bool(x['complete']) for x in rows))
        for label in ['cold_pass','warm_pass','legacy_pass','cold_linear','warm_linear']:
            subset=[x for x in rows if label.endswith('linear') or x['case']['internal' if label=='legacy_pass' else 'limit'] is not None]
            ok=sum(x['complete'] and x.get(label) is True for x in subset)
            report[label]=dict(eligible=len(subset),passed=ok,all=ok==len(subset) if subset else None)
        out[g]=report
    return out
def main(lockfile,h):
    cfg=qualified(lockfile,h)
    z=cfg['products'][0]
    assert 'TECH' not in z['name']
    folder=D/z['folder'];log=D/'timing'
    pin=fixed()
    session=begin_once(log/'start.json',dict(pin=pin,release=h,primary=z['name'],sha256=z['zip_sha256'],sequential=True))
    reports={};same={}
    for arm,version in ARMS:
        here=log/arm
        here.mkdir(exist_ok=False)
        proof=dict(arm=arm,method=z['name'],python=version,zip=z['zip_sha256'],session=session)
        records=[]
        for case in pin['scenarios']:
            path=here/(case['scenario']+'.json')
            assert not path.exists() and not path.with_suffix('.begin.json').exists()
            trial=b.trial(here,proof,case,folder,None,False)
            assert same.setdefault(case['scenario'],trial['input'])==trial['input']
            records.append(annotate(trial,sha(path)))
        group=summary(records)
        lock(here/'end.json',dict(utc=now(),proof=proof,records=records,summary=group))
        reports[arm]=dict(count=len(records),summary=group,sha=sha(here/'end.json'))
    assert len(same)==11
    assert qualified(lockfile,h)==cfg
    lock(log/'complete.json',dict(utc=now(),origin=session,release=h,reports=reports,checksums=same))
    print('Timing',reports,sha(log/'complete.json'))
if __name__=='__main__':
    if sys.argv[1:]==['preflight']:
        setup=fixed()
        lines=[(r['answer_chars'],r['document_chars'],r['limit'],r['internal']) for r in setup['scenarios']]
        for arm,version in ARMS:
            for c in setup['scenarios']:
                t=dict(case=c,process=dict(exit_code=0),complete=True,
                       stats=dict(samples_seconds=[.01]*(1 if max(c['answer_chars'],c['document_chars'])==2000000 else 5),max_seconds=.01,cold_seconds=.01,
                          runs=1 if max(c['answer_chars'],c['document_chars'])==2000000 else 5,
                          path='plugin64' if c['answer_chars']<=4096 and c['document_chars']<=65536 else 'E2-stub',
                          token_features=[1.]*5,tokens=10),
                       warm_pass=True if c['limit'] is not None else None,cold_pass=True if c['limit'] is not None else None,
                       legacy_pass=True if c['internal'] is not None else None)
                annotate(t,'rehearsal')
        print('preflight (no measurement)',lines,setup['executables'])
    else:
        assert len(sys.argv)==4 and sys.argv[1]=='confirm'
        main(Path(sys.argv[2]),sys.argv[3])
