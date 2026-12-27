"""Local isolated single-pass worker. Inputs are unlabelled pairs, never the data registry."""
import os,sys,time,json,math,hashlib,re
from pathlib import Path
root=Path.cwd().resolve()
sys.path.insert(0,str(root))
def prohibit_network(event,args):
    if event.startswith('socket.') or event in ('subprocess.Popen','os.system','os.spawn'):
        raise PermissionError('Offline single-call worker')
sys.addaudithook(prohibit_network)
from spanver import product as pr
assert sys.version.split()[0]=='3.10.11' and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert Path(pr.__file__).resolve().parent==root/'spanver'
TAGS={'contradiction','number','temporal','entity','omission','scope','unsupported_addition'}
def fixed(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()

def inspect(a,d,r,method):
    x=r['meta']
    assert x['method']==method
    assert x['tokens']==len(a.split())
    assert x['answer_len']==len(a) and x['doc_len']==len(d)
    assert x['backend']=='compact'
    assert x['ai_share_validation_accepted'] and x['ai_share_calibrated']
    assert 0<=r['answer_risk']<=1 and 0<=r['ai_share']<=1 and 0<=x['reliability']<=1
    assert x['offsets']=='unicode-zero-based-inclusive'
    assert len(x['token_features'])==len(x['token_feature_means'])==5
    assert len(set(x['token_features']))==5
    assert all(math.isfinite(y) for y in x['token_feature_means'])
    assert x['n_spans']==len(r['spans'])
    prev=-1
    for s in r['spans']:
        assert prev<s['start']<=s['end']<len(a) and s['type'] in TAGS
        assert type(s['start']) is type(s['end']) is int
        assert 0<=s['risk']<=1 and 0<=s['confidence']<=1
        prev=s['end']
    return [(s['start'],s['end']) for s in r['spans']]
def mean(a,d,x):
    num=0
    values=[0.]*6
    for t,m in zip(pr.iter_tokens(a,d),re.finditer(r'\S+',a),strict=True):
        assert (t['start'],t['end'])==(m.start(),m.end()-1)
        f=t['features']
        assert len(f)==5 and all(math.isfinite(y) for y in f)
        assert 0<=t['risk']<=1
        for j,y in enumerate((*f,t['risk'])):values[j]+=y
        num+=1
    assert num==x['tokens'] and num
    target=[*x['token_feature_means'],x['mean_token_risk']]
    errors=[abs(s/num-t) for s,t in zip(values,target,strict=True)]
    assert max(errors)<1e-9,(num,errors,x['method'])
    return errors

def append(handle,x):
    handle.write(fixed(x)+b'\n')
    handle.flush()
def work():
    name=sys.argv[1]
    log=Path(sys.argv[2]).resolve()
    assert log.is_file() and log.suffix=='.events'
    payload=json.load(sys.stdin)
    assert all(len(item)==2 and all(isinstance(x,str) for x in item) for item in payload)
    existing=[json.loads(z) for z in log.read_bytes().splitlines()]
    index=len(existing)//3
    assert 0<=index<=len(payload)
    for n,item in enumerate(existing):
        assert item[0]==('begin','record','features')[n%3]
    # No unrecorded or lost predictions are retried.
    if len(existing)%3==1:raise RuntimeError('Open call found. Check before proceeding.')
    partial=bool(len(existing)%3)
    predictions=0
    expected=sys.argv[3] if len(sys.argv)>3 else ''
    with log.open('ab',buffering=0) as handle:
        for a,d in payload[index:]:
            if partial:result=existing[-1][1];partial=False
            else:
                append(handle,['begin'])
                tic=time.perf_counter_ns()
                result=pr.verify(a,d,backend='compact')
                dt=time.perf_counter_ns()-tic
                append(handle,['record',result,dt])
                predictions+=1
                if expected=='simulate' and predictions==2:break
            inspect(a,d,result,name)
            delta=mean(a,d,result['meta'])
            append(handle,['features',delta])
        os.fsync(handle.fileno())
    print(json.dumps(dict(worker=sys.version.split()[0],calls=predictions,existing=index)))
if __name__=='__main__':work()
