"""Independent read-only arithmetic on all signed engineering timing rows."""
from pathlib import Path
from fractions import Fraction
import io,csv,json,sys,hashlib,os,collections
H=Path(__file__).resolve().parent; W=H.parents[1]
assert __debug__ and H==Path(os.environ['WORK64'])/'qualification/speed48'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def data(p):return json.loads(p.read_bytes())
def put(name,payload):
    with (H/name).open('xb') as f:f.write(payload)
    return h(H/name)
def table(rows):
    s=io.StringIO(newline='')
    w=csv.DictWriter(s,rows[0].keys(),lineterminator='\n')
    w.writeheader();w.writerows(rows)
    return s.getvalue().encode('utf-8-sig')
def compare(latest):
    baseline='d418010b61eccd4742e212beb3ad7a0e017b5f0e4e5c770a7d411afe99668528'
    old={}
    clocks=[];profiles=[];answers={}
    for label,bound,expected in [('L47','cbd4b4bf3b2577d08cedd356e39e0b59eb2dade2b9aeaa3515c96f2150793a77',baseline),
                           ('L48','b2b0e751bc2add7646223519a90b65349aec12f5d7069de6d4039e9891543d92',latest)]:
        f=H.parent/('speed'+label[1:])
        source=f/'input.json'
        d=f/'records'
        assert h(source)==bound and h(d/'complete.json')==expected
        inputs=data(source)['setup']
        z=data(d/'complete.json')
        assert z['start']==h(d/'start.json') and data(d/'start.json')['input']==bound
        assert len(z['records'])==len(inputs['cases'])==26
        for i,k in enumerate(z['records']):
            p=d/f'{i:02}.json'
            assert h(p)==k
            obs=data(p)
            e=inputs['cases'][i]
            assert obs['entry']==e and obs['index']==i and obs['ok'] and obs['code']==0 and obs['start']==z['start']
            b=obs['value'];case=e['label']
            assert e['input']==b['input'] and b['stable'] and b['answer']==answers.setdefault(case,b['answer'])
            assert b['mode']==e['mode'] and b['case']==case
            if label=='L48':assert b['plugin'] is False
            common=dict(build=label,abi=e['python'],case=case,answer_chars=e['input']['answer'],document_chars=e['input']['document'],
                route=b['path'],spans=b['spans'],tokens=b['tokens'],loaded_plugin=b['plugin'],source_sha=k)
            if e['mode']=='profile':
                assert i>=16 and not b['warm'] and b['profile']
                for line in b['profile']:
                    module,first,func=line['label']
                    profiles.append(dict(**common,module=module,first_line=first,function=func,calls=line['calls'],
                        self_ns=line['self_ns'],total_ns=line['total_ns']))
                continue
            limit=e['limit']
            assert limit in (30000000,1000000000) and max(b['warm'])==b['max_warm'] and len(b['warm'])==5
            assert obs['first_over']==(b['cold']>limit) and obs['warm_over']==sum(t>limit for t in b['warm'])
            for r,n in enumerate([b['cold'],*b['warm']]):
                assert type(n) is int and n>0
                prev=old.setdefault((i,r),n)
                clocks.append(dict(**common,phase='cold' if not r else 'warm',index=r,ns=n,limit_ns=limit,
                        margin_ns=limit-n,passes=n<=limit,ratio_to_L47=Fraction(n,prev),
                        delta_ns=n-prev,worker_ms=b['elapsed_ms'][r],process_ns=obs['process_ns']))
    assert len(answers)==8 and len(clocks)==192
    by={}
    for c in clocks:
        key='.'.join([c['build'],str(c['limit_ns']),c['phase']])
        s=by.setdefault(key,dict(n=0,passed=0,max_ns=0,overruns=0,strictly_faster=0))
        s['n']+=1;s['passed']+=c['passes'];s['overruns']+=not c['passes']
        s['max_ns']=max(s['max_ns'],c['ns']);s['strictly_faster']+=c['delta_ns']<0
    records={'engineering.csv':put('engineering.csv',table(clocks)), 'profiles.csv':put('profiles.csv',table(profiles))}
    print('Recorded',put('comparison.json',(json.dumps(dict(script=h(Path(__file__)),current=latest,prior=baseline,
         engineering_only=True,answers=answers,summary=by,files=records),indent=2,sort_keys=True)+'\n').encode()),by)
if __name__=='__main__':compare(sys.argv[1])
