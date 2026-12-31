"""Paired engineering comparison. Uses the original unchanged isolated L47 worker."""
from pathlib import Path
from fractions import Fraction
from statistics import median
from collections import defaultdict
import json,sys,os,subprocess,itertools,time,csv,io
N=Path(__file__).resolve().parent
W=N.parents[1];T=W/'runtime'
WORK=W/'qualification/speed47/probe47.py'
sys.path[:0]=[str(N),str(T),str(WORK.parent)]
from verify53 import fixed
from pack53 import h,save,now,read,runtimes
from budget128 import task_limits,local_env
import probe47
OUT=N/'times01'
def bound():
    c=N/'check01'
    assert h(c/'complete.json')=='bcce09d4d94d4655595badf7fde4e4f30cdb441c26cba32697f9ba9d05314d84'
    x=read(c/'complete.json')
    assert x['paired'] and h(c/'start.json')==x['start']
    assert read(c/'start.json')['files']==fixed()
    assert h(WORK)=='76ccc92da5db16db419824da4dda60a2ae24dd5493a0b3f9caff7121114e4f0a'
    assert h(T/'budget128.py')=='8b0c1d4206edc21b89931bf7188f882e8060b1e40248a59336d61920ec51514c'
    old=W/'qualification/speed48/comparison.json'
    assert h(old)=='a412fb06f2a865f4b3ecfd486bae03a2a0c292fbc3afaec3c65703b34eb11fbb'
    table=read(old)['answers']
    archive=read(N/'ready01/complete.json')
    series=[]
    for j,(v,exe) in enumerate(runtimes().items()):
        for sub in ('base','native'):
            check=c/(v+'-'+sub+'.json')
            assert x['files'][check.name]==h(check)
        assert read(c/(v+'-base.json'))['outcomes']==read(c/(v+'-native.json'))['outcomes']
        for i,name in enumerate(probe47.LABELS):
            order=('base','native') if not (i+j)%2 else ('native','base')
            for sub in order:
                code='310' if j==0 else '312'
                abi=archive['files'][sub]['spanver/__pycache__/product.cpython-'+code+'.pyc']
                series.append(dict(exe=h(exe),abi=v,cache=abi,key=name,version=sub,order=len(series),answer=table[name],
                             inputs=probe47.identity(name),limit=30000000 if i<6 else 1000000000))
    assert len(series)==32
    return dict(prior=h(old),proof=h(c/'complete.json'),worker=h(WORK),plan=h(N/'plan.md'),program=h(Path(__file__)),
        parity=h(N/'ready01/complete.json'),entries=series)
def run(marker,cap):
    record=N/'times-input.json'
    assert h(record)==marker and read(record)['checked']==bound()
    assert not OUT.exists()
    OUT.mkdir()
    start=save(OUT/'start.json',dict(utc=now(),key=marker,budget=cap()))
    log=[]
    for e in read(record)['checked']['entries']:
        idx=e['order'];abi=e['abi'];sub=e['version'];case=e['key']
        cmd=[str(runtimes()[abi]),'-I','-B','-S','-X','utf8',str(WORK),case,'measure']
        working=N/'ready01'/sub/'app'
        env=local_env(N/'scratch')
        r=dict(start=start,entry=e,utc=now(),ok=False)
        try:
            t=time.perf_counter_ns()
            z=subprocess.run(cmd,capture_output=True,cwd=working,env=env,timeout=210)
            r.update(process=time.perf_counter_ns()-t,exit=z.returncode,stderr=z.stderr.decode('utf8','replace')[:1000])
            assert not z.returncode
            val=json.loads(z.stdout)
            r['value']=val
            assert val['method']=='TECH-XGP-196' and val['cache']==e['cache']
            assert val['answer']==e['answer'] and val['input']==e['inputs'] and val['case']==case
            assert val['stable'] and not val['plugin'] and val['python']==abi
            assert len(val['warm'])==5 and all(type(x) is int and x>0 for x in val['warm']+[val['cold']])
            assert max(val['warm'])==val['max_warm']
            r.update(ok=True,cold=val['cold']<=e['limit'],warm=sum(x<=e['limit']for x in val['warm']))
        except Exception as ex:r.update(error=repr(ex))
        log.append(save(OUT/('%02d.json'%idx),r))
        print(idx,abi,sub,case,r['ok'],r.get('cold'),r.get('warm'),flush=True)
    assert h(record)==marker and bound()==read(record)['checked']
    manifest=save(OUT/'complete.json',dict(utc=now(),files=log,start=start,cap=cap()))
    print('First and all repeats',manifest,flush=True)
    return manifest
def report(manifest):
    assert h(OUT/'complete.json')==manifest and read(N/'times-input.json')['checked']==bound()
    index=read(OUT/'complete.json')
    assert h(OUT/'start.json')==index['start'] and h(N/'times-input.json')==read(OUT/'start.json')['key']
    assert len(index['files'])==32
    rows=[];tt={};stats=defaultdict(int);failure=[]
    for i,s in enumerate(index['files']):
        p=OUT/f'{i:02}.json'
        assert h(p)==s
        q=read(p);e=q['entry']
        assert e==read(N/'times-input.json')['checked']['entries'][i] and q['start']==index['start']
        if not q['ok']:
            failure.append(i);continue
        result=q['value']
        arr=[result['cold']]+result['warm']
        for rep,n in enumerate(arr):
            key=(e['abi'],e['version'],e['key'],rep)
            tt[key]=n
            cls='short' if e['limit']==30000000 else 'long'
            if n>e['limit']:stats['.'.join((cls,e['version'],'warm' if rep else 'cold'))]+=1
            rows.append(dict(index=i,abi=e['abi'],version=e['version'],case=e['key'],phase='warm' if rep else 'cold',
              repetition=rep,answer=e['inputs']['answer'],document=e['inputs']['document'],ns=n,limit_ns=e['limit'],
              passes=n<=e['limit'],remaining_ns=e['limit']-n,source=s))
    ratios={}
    if not failure:
        assert len(tt)==192
        for v in runtimes():
            ratios[v]=median(Fraction(tt[v,'native',key,0],tt[v,'base',key,0])for key in probe47.LABELS[:6])
            print(v,'cold median ratio',ratios[v],float(ratios[v]))
            for name in probe47.LABELS:
                print(name,*[tt[v,k,name,0] for k in ('base','native')],*[max(tt[v,k,name,j] for j in range(1,6)) for k in ('base','native')])
    def over(sub):return sum(stats['short.'+sub+'.'+k]for k in ('cold','warm'))
    verdict=not failure and all(m<=1 for m in ratios.values()) and min(ratios.values())<=Fraction(9,10) and over('native')<over('base')
    dest=io.StringIO(newline='')
    if rows:
        writer=csv.DictWriter(dest,list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    with (OUT/'times.csv').open('xb') as stream:stream.write(dest.getvalue().encode('utf-8-sig'))
    final=save(OUT/'decision.json',dict(utc=now(),record=manifest,table=h(OUT/'times.csv'),counts=dict(stats),
          technical_time_gate=verdict,acceptance=False,failures=failure,ratios={k:str(v)for k,v in ratios.items()}))
    print('Opportunity for further integration',verdict,dict(stats),final)
if __name__=='__main__':
    op,*args=sys.argv[1:]
    if op=='register':print('Time binding',save(N/'times-input.json',dict(utc=now(),checked=bound())))
    elif op=='measure':report(run(args[0],task_limits()))
    elif op=='report':report(args[0])
    else:raise ValueError('operation')
