"""One isolated, local, no-site worker for fold-specific applications to open training pairs."""
import sys,os,json,base64,hashlib,zlib,math,re
sys.path.insert(0,os.getcwd())
from spanver.product import validate,decode,_compact

TYPES={'contradiction','number','temporal','entity','omission','scope','unsupported_addition'}
def to_bytes(x):
    return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def one(answer,document,m):
    validate(answer,document)
    q=_compact(answer,document,m,True)
    x=q['meta']
    assert not x['ai_share_calibrated'] and x['ai_share_estimator']=='mechanical-fold'
    assert 0<=q['ai_share']<=1 and 0<=q['answer_risk']<=1
    assert x['method']==m['name'] and x['tokens']==len(answer.split())
    assert len(x['token_feature_means'])==5 and all(map(math.isfinite,x['token_feature_means']))
    assert 0<=x['mean_token_risk']<=1
    end=-1
    for p in q['spans']:
        assert p['type'] in TYPES
        assert 0<=p['risk']<=1 and 0<=p['confidence']<=1
        assert end<p['start']<=p['end']<len(answer)
        end=p['end']
    return [[s['start'],s['end']] for s in q['spans']],q
def run():
    payload=json.loads(zlib.decompress(sys.stdin.buffer.read()))
    texts=payload['texts']
    output={}
    runs=tokens=0
    digest=hashlib.sha256()
    span_hash=hashlib.sha256()
    for key,job in payload['jobs'].items():
        outcome={}
        for i,model in job['models'].items():
            blob=base64.b64decode(model[0])
            assert hashlib.sha256(blob).hexdigest()==model[1]
            m=decode(blob)
            assert m['name']==payload['stage']+'-'+str(i)
            values={}
            for side,rows in job['use'].items():
                raw=[]
                for j in rows:
                    a,d=texts[j]
                    pred,r=one(a,d,m)
                    digest.update(to_bytes(r))
                    span_hash.update(to_bytes([r['spans'],r['ai_share'],r['answer_risk']]))
                    tokens+=r['meta']['tokens']
                    runs+=1
                    raw.append(pred)
                values[side]=raw
            outcome[i]=values
        output[key]=outcome
    result=dict(version=sys.version.split()[0],records=output,calls=runs,tokens=tokens,full=digest.hexdigest(),
                spans=span_hash.hexdigest())
    sys.stdout.buffer.write(zlib.compress(to_bytes(result),3))
if __name__=='__main__':run()
