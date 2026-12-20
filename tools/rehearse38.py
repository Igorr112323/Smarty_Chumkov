"""Rehearse release inference offline with development rows only.

The archive is imported in isolation. The two neural forward passes are
replaced by their cached validation results. This is a fast rehearsal, not a
substitute for the live, uncached validation performed at the freeze.
"""
import argparse,hashlib,json,os,pkgutil,random,subprocess,sys,threading,zipfile,zlib
from pathlib import Path

def worker(tag):
    import numpy as np
    root=Path('out/transfer38')
    bundle=(root/'bundles'/(tag+'.zip')).resolve()
    sys.path.insert(0,str(bundle))
    from spanver.serve38 import Verifier
    from spanver.evaluate import metrics
    from spanver.product import verify
    from spanver import serve38
    from spanver.protocol_candidates import CANDIDATE_UNIVERSE_VERSION
    assert CANDIDATE_UNIVERSE_VERSION=='audit-candidates-v1'
    def digest(b):return hashlib.sha256(b).hexdigest()
    def identifier(r):return digest((r['model_output']+'\0'+r['document_text']).encode('utf-8'))
    def read(dev):return json.loads(dev.read_bytes())
    assert all(Path(o.__file__).resolve().is_relative_to(bundle) for k,o in sys.modules.items() if k.startswith('spanver.'))
    with zipfile.ZipFile(bundle)as z:
        c=json.loads(z.read('spanver/release38.json'))
        saved={k:z.read('spanver/heads38/'+k+'.z') for k in c['heads']}
        frozen_interface={k:digest(z.read(k))for k in ['spanver/api.py','spanver/cli.py','spanver/web.py','spanver/evaluate.py','spanver/protocol_candidates.py']}
        assert frozen_interface=={k:digest(Path(k).read_bytes())for k in frozen_interface}
    engine=Verifier.__new__(Verifier)
    engine.config=c['settings']
    engine.models={}
    engine.label=tag
    engine.lock=threading.RLock()
    for k,v in saved.items():
        assert digest(v)==c['heads'][k]
        engine.models[k]=json.loads(zlib.decompress(v))
    assert c['id']==tag and engine.config['encoder']=='native'and engine.config['guard']
    data=Path('out/data/val.jsonl').read_bytes()
    cfg=read(Path('data/frozen_manifest.json'))
    assert digest(data)==cfg['outputs']['val.jsonl']['sha256']
    rows=list(map(json.loads,data.splitlines()))
    assert len(rows)==150
    table=(root/'gold-top-224n.ndjson').read_bytes().splitlines()[1:]
    guard=(root/'gold-guard-bridge-320.ndjson').read_bytes().splitlines()[1:]
    assert len(guard)==len(table)==701
    v1={k:vec for k,vec in map(json.loads,table[-150:])}
    v2={k:vec for j,k,vec in map(json.loads,guard) if j>=551}
    assert set(v1)==set(v2)==set(map(identifier,rows))
    class Cached:
        def __init__(self,values):
            self.v=values
            self.i=0
        def run(self,*args,**kw):return self.v
        def predict(self,*args,**kw):
            self.i+=1
            return self.v[self.i-1][2:]
    def set_case(x):
        h=identifier(x)
        engine.net=Cached(v1[h])
        engine.guard=Cached(v2[h])
    calls=0
    def predict(x):
        nonlocal calls
        calls+=1
        set_case(x)
        a=x['model_output']
        result=engine.predict(a,x['document_text'])
        assert engine.guard.i==len(engine.guard.v)
        last=-1
        for span in result:
            assert last<span['start']<=span['end']<len(a)
            assert 0<=span['risk']<=1 and 0<=span['confidence']<=1 and span['type']
            last=span['end']
        return result
    shuf=list(rows)
    random.Random(38).shuffle(shuf)
    m=metrics(shuf,predict)
    assert calls==len(shuf)
    for a,k in [('span','span_level'),('answer','pair_existence'),('token','token_level'),('candidate','fragment_candidate_level')]:
        assert c['validation'][a]=={name:m[k][name]for name in c['validation'][a]},a
    # Exercise the same public backend seen by the CLI and loopback server.
    serve38.engine=lambda home:engine
    n=0
    for x in shuf[:12]:
        expected=predict(x)
        set_case(x)
        got=verify(x['model_output'],x['document_text'],weights=os.environ['SPANVER_NLI_HOME'],backend='model')
        assert expected==got['spans']and 0<=got['ai_share']<=1 and 0<=got['answer_risk']<=1
        n+=1
    result=dict(id=tag,package=digest(bundle.read_bytes()),procedure=digest(Path(__file__).read_bytes()),inputs='development/val only',
                checks=dict(aggregate_calls=150,shuffled=True,wrapper_checks=n,interfaces=frozen_interface),
                forward_pass='cached development NLI and guard, live feature extraction and decoding',metrics=c['validation'])
    path=Path('docs/reports/release38')/('rehearsal-'+tag+'.json')
    out=(json.dumps(result,sort_keys=True,allow_nan=False,indent=1)+'\n').encode()
    if path.exists():assert path.read_bytes()==out
    else:path.write_bytes(out)
    print(tag,len(shuf),n,digest(out),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('tag')
    worker(p.parse_args().tag)
