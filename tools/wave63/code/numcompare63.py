"""Instrument the old pipeline off line. Only D1 and integrity references differ."""
import subprocess,zipfile
from common63 import *
from tools import rule53
POLICY='ed4265b4bbf488c282a37aa6f39c4bae21dd5a6b8b463cd79eccf8f07edcb02e'
def bytedigest(x):return hashlib.sha256(x).hexdigest()
def layout(zpath,key):
    with zipfile.ZipFile(zpath) as z:
        original={n:z.read(n) for n in z.namelist()}
    p=RUN/'numeric'/('copy-'+key)
    copies=dict(original)
    changed={}
    if key!='original':
        raw=zlib.decompress((RUN/'numeric'/(key+'.json.z')).read_bytes())
        assert bytedigest(raw)==read(RUN/'numeric'/(key+'.json'))['weights']
        name='spanver/ranker_weights.json'
        old,new=json.loads(original[name]),json.loads(raw)
        assert set(new)==set(old)
        assert all(new[k]==old[k] for k in old if k not in ('candidate','pair'))
        copies[name]=raw
        for f in (name,'spanver/precision_config.json','spanver/type_thresholds.json','spanver/span_confidence.json',
                  'spanver/multispan_config.json','spanver/model_head.json'):
            src,dst=map(bytedigest,(original[f],copies[f]))
            assert src!=dst
            changed[f]=[src,dst]
            for k,v in copies.items():
                if k!=f and src.encode() in v:
                    assert k.endswith('.json')
                    copies[k]=v.replace(src.encode(),dst.encode())
        for k,z0 in original.items():
            if k==name:continue
            current=copies[k]
            for prior,after in reversed(list(changed.values())):
                current=current.replace(after.encode(),prior.encode())
            assert current==z0,k
    for k,v in copies.items():
        t=p/k
        assert t.resolve().is_relative_to(p.resolve())
        t.parent.mkdir(parents=True,exist_ok=True)
        if not t.exists():t.write_bytes(v)
        assert t.read_bytes()==v
    assert set(x.relative_to(p).as_posix() for x in p.rglob('*') if x.is_file())==set(copies)
    return p,changed
def run_one(folder,inputs):
    script="""import json,sys
from spanver.product import verify
data=json.load(sys.stdin)
def predict(pair):
    a,d=pair
    q=verify(a,d,backend='compact')
    return q['spans'],q['answer_risk'],q['ai_share']
print(json.dumps(list(map(predict,data)),sort_keys=True,allow_nan=False))
"""
    raw=subprocess.check_output([sys.executable,'-E','-B','-S','-X','utf8','-c',script],
               input=json.dumps(inputs).encode(),cwd=folder)
    full=json.loads(raw)
    post=[rule53.transform(spans,a,d) for (spans,_,_),(a,d) in zip(full,inputs,strict=True)]
    return dict(compact=[r[0] for r in full],rule53=post,risks=[r[1] for r in full],mixtures=[r[2] for r in full])
def summary(rows,outputs,reference):
    info=dict(risk_changes=sum(a!=b for a,b in zip(outputs['risks'],reference['risks'])),
              mixtures_changed=sum(a!=b for a,b in zip(outputs['mixtures'],reference['mixtures'])),outputs=digest(outputs))
    for key in ('compact','rule53'):
        spans=outputs[key];expected=reference[key]
        def coords(x):return [(q['start'],q['end']) for q in x]
        def types(x):return [(q['start'],q['end'],q['type']) for q in x]
        info[key]=dict(metrics=evaluate(rows,spans),coord_hash=digest(list(map(coords,spans))),
                       all_changed=sum(p!=q for p,q in zip(spans,expected)),
                       with_types=sum(types(p)!=types(q) for p,q in zip(spans,expected)),
                       coords_changed=sum(coords(p)!=coords(q) for p,q in zip(spans,expected)))
    return info
def main():
    assert plan('numeric')==POLICY
    g,v,t,prov=registry()
    base=Path(os.environ['W61_ZIP'])
    assert sha(base)==read(RUN/'audit/baseline.json')['sha256']
    inputs=[(r['model_output'],r['document_text']) for r in v]
    doc=dict(utc=now(),protocol_version='1.0.0',plan=POLICY,package=sha(base),source=sha(Path(__file__)),variants={})
    for k in ('original','pinned','current','control61'):
        place,edits=layout(base,k)
        out=run_one(place,inputs)
        if k=='original':
            ref=out
            old=read(RUN/'audit/baseline.json')['val']
            for tag in ('compact','rule53'):assert counts(evaluate(v,out[tag]))==counts(old[tag])
        details=summary(v,out,ref)
        doc['variants'][k]=dict(edits=edits,**details)
        print(k,[(tag,details[tag]['coords_changed'],details[tag]['all_changed'],
                  brief(counts(details[tag]['metrics']))) for tag in ('compact','rule53')],now(),flush=True)
    lock(RUN/'numeric/comparison.json',doc)
if __name__=='__main__':main()
