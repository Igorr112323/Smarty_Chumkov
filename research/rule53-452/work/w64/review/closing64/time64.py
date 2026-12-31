"""Export all original timer records, including failures and every repetition, from signed evidence."""
import sys,os,io,csv,hashlib,json,math,datetime
from fractions import Fraction as Q
from pathlib import Path
W=Path(os.environ['WORK64'])
D=W/'qualification'
O=Path(os.environ['OUT64'])
F=O.parents[1]
T=D/'timing'
PIN='fa18c3be69b40023a4b23793b788be723612fcec83008f61d0377d090b081c8d'
def sha(path):
    with path.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
def load(path):
    return json.loads(path.read_bytes())
def output(path,data):
    assert (O in path.parents or W in path.parents) and path.resolve()==path and path.drive=='F:'
    with path.open('xb') as fp:fp.write(data);fp.flush();os.fsync(fp.fileno())
    return sha(path)
def csvout(rows):
    table=io.StringIO()
    out=csv.DictWriter(table,fieldnames=list(rows[0]),lineterminator='\n')
    out.writeheader();out.writerows(rows)
    return table.getvalue().encode('utf-8-sig')
def generate(h):
    assert sha(D/'release-lock.json')==PIN and sha(T/'complete.json')==h
    results=load(T/'complete.json')
    assert results['release']==PIN and results['origin']==sha(T/'start.json')
    start=load(T/'start.json')
    assert start['release']==PIN and start['primary']=='XGP-196' and start['sequential']
    rows=[];all_times=[];files={}
    for arm in ['compact310','compact312']:
        meta=results['reports'][arm]
        d=T/arm
        assert sha(d/'end.json')==meta['sha']
        x=load(d/'end.json')
        assert x['summary']==meta['summary'] and len(x['records'])==11
        assert x['proof']['session']==results['origin'] and x['proof']['zip']==start['sha256']
        files[arm+'/end.json']=meta['sha']
        for data in x['records']:
            c=data['case'];case=c['scenario'];m=max(c['answer_chars'],c['document_chars'])
            p=d/(case+'.json');assert data['record']==sha(p)
            files[p.relative_to(T).as_posix()]=data['record']
            earlier=load(p)
            assert all(data[k]==v for k,v in earlier.items())
            assert results['checksums'][case]==data['input']
            lim=c['limit'];internal=c['internal']
            basic=dict(python=x['proof']['python'],scenario=case,section9=c['section9'],answer=c['answer_chars'],
                document=c['document_chars'],limit_s=lim,internal_s=internal,complete=data['complete'])
            row=dict(**basic,cold_s='',warm_max_s='',warm_min_s='',warm_median_s='',runs=0,warm_ok=0,
                 cold_pass=False,warm_pass=False,cold_gap='',warm_gap='',protocol_pass='',linear_cold='',linear_warm='',
                 process_wall_ns='',memory_peak_commit_job_bytes='',path='',sha256=data['record'])
            if data['complete']:
                import statistics
                a=data['stats'];warm=a['samples_seconds']
                cold=a['cold_seconds'];peak=max(warm)
                assert max(warm)==a['max_seconds'] and len(warm)==a['runs']==(1 if m==2000000 else 5)
                limit=Q(str(lim)) if lim is not None else None
                t=Q(str(cold));u=Q(str(peak))
                assert data['cold_pass']==(t<=limit if limit else None)
                assert data['warm_pass']==(u<=limit if limit else None)
                assert data['cold_linear']==(t*1000/m<=Q(3,100)) and data['warm_linear']==(u*1000/m<=Q(3,100))
                if internal is not None:assert (u<=Q(str(internal)))==data['legacy_pass']
                row.update(cold_s=cold,warm_max_s=peak,warm_min_s=min(warm),warm_median_s=statistics.median(warm),runs=len(warm),
                   warm_ok=sum(Q(str(v))<=limit for v in warm) if limit else None,cold_pass=data['cold_pass'],warm_pass=data['warm_pass'],
                   cold_gap=data['cold_remaining'],warm_gap=data['warm_remaining'],protocol_pass=data['legacy_pass'],
                   linear_cold=data['cold_linear'],linear_warm=data['warm_linear'],path=a['path'])
                for j,v in enumerate([cold]+warm):
                    exact=Q(str(v))
                    all_times.append(dict(**basic,phase='cold' if j==0 else 'warm',iteration=j,seconds=v,
                        threshold_gap=str(limit-exact) if limit else None,passed=exact<=limit if limit else None,
                        seconds_per_1000=str(exact*1000/m),linear_pass=exact*1000/m<=Q(3,100),sha256=data['record']))
            row.update(process_wall_ns=data['process'].get('wall_ns'),memory_peak_commit_job_bytes=data['process'].get('peak_committed_job'))
            rows.append(row)
    assert len(rows)==22
    for name,values in [('times.csv',rows),('samples.csv',all_times)]:
        print(name,len(values),output(O/name,csvout(values)))
    for flt in [True,False,None]:
        z=[i for i in rows if flt is None or i['section9']==flt]
        for n in (1000,10000,50000,2000000):
            q=[a for a in z if max(a['answer'],a['document'])==n]
            if q:print(flt,n,len(q),sum(a['cold_pass'] is True for a in q),sum(a['warm_pass'] is True for a in q),
                 sum(a['warm_ok'] or 0 for a in q),sum(a['runs'] for a in q),
                 max((a['cold_s'] for a in q if a['complete']),default=None),max((a['warm_max_s'] for a in q if a['complete']),default=None))
if __name__=='__main__':generate(*sys.argv[1:])
