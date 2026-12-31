"""Local restoration receipt. Pure standard library, no model calls and no corpus reads."""
import csv,hashlib,json,math,sys
from pathlib import Path
from fractions import Fraction as F
D=Path(__file__).resolve().parent
assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.dont_write_bytecode
def get(p):
    out=(D/p).resolve()
    assert out.is_relative_to(D)
    return out
def sha(p):return hashlib.sha256(get(p).read_bytes()).hexdigest()
def read(p):return json.loads(get(p).read_bytes())
def rows(p):
    with get(p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def check():
    assert sha('start.json')=='7055743e18733202b05c533c5891eca7239b1f7abf9e2abbe9cd4a15d0b4b552'
    assert sha('complete.json')=='3d0a8a6df8f1699dd617d5442180cd4f325c0069c4e3ab1410b220b2859307db'
    assert sha('results.json')=='523208cd0128cd7299e3c7cd632590fe9edd31a5aa5cacda923127e47b1f96dc'
    assert sha('models/XGI-4215.json')=='f11707c656acdff6353a45c155aedc7fcd063dde4f86114d0cee910c02fccc9d'
    for p,h in read('summary.json')['files'].items():assert sha(p)==h,p
    projected=read('projection-complete.json')
    for key,path in [('start','projection-start.json'),('complete','complete.json'),('test','projection-tested.json'),
                     ('results','results.json'),('weights','projection-XGI-4215.json')]:
        assert projected[key]==sha(path)
    for k,h in projected['checks'].items():
        p='projection-check-'+k+'.json'
        assert h==sha(p) and read(p)['matched']==2204 and read(p)['channels']==416720
    assert projected['same_coordinates'] and projected['same_five_features']
    x=read('integration.json')
    for k,f in [('status','STATUS.md'),('thresholds','thresholds.csv'),('summary','summary.json')]:
        assert sha(f)==x[k]
    assert x['entries']==50692 and x['methods']=={'diagnostic':18,'fixed':3,'nested':2}
    table=rows('counts.csv');metrics=rows('thresholds.csv')
    by_scope={(r['method'],r['scheme']+'.'+r['part'],r['fold'],r['level']):r for r in table}
    assert len(by_scope)==len(table)==3312 and len(metrics)==7176
    checks={}
    levels=(['coverage','tokens','answers','tokens','answers','audit']+
            ['iou','tokens','answers','tokens','answers','audit','one'])
    ids=['D'+str(i) for i in range(1,7)]+['M'+str(i) for i in range(1,7)]+['1:1']
    req=[F(1,2)]*3+[F(2,5)]*3+[F(11,20),F(29,50),F(13,20),F(7,20),F(3,10),F(1,5)]
    for r in metrics:
        q=ids.index(r['check'])
        key=r['id'],r['scope'],r['fold']
        ref=by_scope[key+(levels[q],)]
        for n in ('TP','FP','FN','TN','outside'):assert ref[n]==r[n]
        f1=q%6<3 or q==12
        assert r['metric']==('F1' if f1 else 'FPR')
        n,d=int(r['numerator']),int(r['denominator'])
        t,p,g,z=[int(r[k] or '0') for k in ('TP','FP','FN','TN')]
        assert (n,d)==((2*t,2*t+p+g) if f1 else (p,p+z))
        val=F(n,d) if d else F(0)
        assert str(val)==r['value']==ref['f1' if f1 else 'fpr']
        if q==12:
            assert not any(r[k] for k in ('op','threshold','signed_margin','met','shortfall_fixed_denominator'))
            continue
        assert F(r['threshold'])==req[q]
        m=val-req[q] if f1 else req[q]-val
        assert F(r['signed_margin'])==m and int(r['met'])==int(m>=0)
        amount=max(0,math.ceil((req[q]*d-n)/2)) if f1 else max(0,math.ceil(n-req[q]*d))
        assert amount==int(r['shortfall_fixed_denominator'])
        row=checks.setdefault(key,{})
        assert q not in row;row[q]=m
    assert len(checks)==552
    for key,test in checks.items():
        assert len(test)==12
        r=by_scope[key+('iou',)]
        for q,name,pass_key in [(0,'D','pass_D'),(6,'M','pass_M1_M6')]:
            margin=min(test[k] for k in range(q,q+6))
            assert F(r['min_gap_'+name])==margin and r[pass_key]==str(margin>=0)
    return dict(summary_rows=len(table),thresholds=len(metrics),variants=len(checks)//24,
                checked_panels=len(checks),main=4215,open_train_only=True)
def main():
    proof=check()
    receipt=D/'RECEIPT.json'
    if not receipt.exists():
        items=sorted(p.relative_to(D).as_posix() for folder in ('','models','progress','local','core/spanver')
                     for p in (D/folder).iterdir() if p.is_file())
        assert 'HANDOFF.md' in items and 'PROJECTION.md' in items
        record=dict(audit=proof,files={p:sha(p) for p in items})
        with receipt.open('xb') as f:f.write((json.dumps(record,sort_keys=True,indent=2)+'\n').encode())
    record=read('RECEIPT.json')
    assert record['audit']==proof
    for p,h in record['files'].items():assert sha(p)==h,p
    print('XGI local receipt verified',len(record['files']),sha('RECEIPT.json'),proof)
if __name__=='__main__':main()
