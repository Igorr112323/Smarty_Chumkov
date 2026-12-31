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
    assert sha('start.json')=='53a8e9e4a92e7ca185fa955c63fa706f53b3d8076589be30e2bf4cdc9cb3d004'
    assert sha('plan.md')=='b8941126d6ece810817ed1415150c97cbad8f0cee7b2104948a81d443976fb52'
    assert sha('registration.json')=='430fe8a9c31a4d6ca7f492626dbdeb86d0f6877ce378e78b76dddf3229519995'
    assert sha('synthetic.json')=='38d46e5b8e1180c0168adfcaed05b32df29a74319786798fb2be31904135b7c2'
    manifest=read('start.json')
    for p,h in manifest['inputs'].items():
        if p.startswith('xgn/'):assert sha(p[4:])==h
    for p,h in read('summary.json')['files'].items():assert sha(p)==h,p
    status=read('complete.json')
    audit=read('audit.json')
    assert sha('complete.json')==audit['complete'] and sha('results.json')==status['results']==audit['results']
    assert sha('full.json')==status['models']
    assert status['cross_version'] and not status['held_access'] and not status['val_access']
    chosen=read('lock.json')['chosen']['M']
    variants=len(read('lock.json')['frozen'])+2
    full=read('full.json')
    for name,h in full['models'].items():assert sha('models/'+name+'.json')==h
    models=dict(read('training.json')['folds'],full=full['complete_train'])
    assert len(models)==11
    for name,j in models.items():
        assert j['twice'] and read('progress/'+name+'.json')==j and sha('models/'+name+'.json')==j['sha256']
    for version in ('3.10.11','3.12.14'):
        check=read('standalone-'+version+'.json')
        assert check==status['standard_library'][version]
        assert check['equal']==check['tested']==2204*variants and check['direct']==2204
    x=read('integration.json')
    for k,f in [('status','STATUS.md'),('thresholds','thresholds.csv'),('summary','summary.json')]:
        assert sha(f)==x[k]
    assert x['entries']==2204*variants and sum(x['methods'].values())==variants and x['methods']['nested']==2
    assert read('compare.json')['entries']==2204*variants
    table=rows('counts.csv');metrics=rows('thresholds.csv')
    by_scope={(r['method'],r['scheme']+'.'+r['part'],r['fold'],r['level']):r for r in table}
    assert len(by_scope)==len(table)==variants*144 and len(metrics)==variants*312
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
    assert len(checks)==variants*24
    for key,test in checks.items():
        assert len(test)==12
        r=by_scope[key+('iou',)]
        for q,name,pass_key in [(0,'D','pass_D'),(6,'M','pass_M1_M6')]:
            margin=min(test[k] for k in range(q,q+6))
            assert F(r['min_gap_'+name])==margin and r[pass_key]==str(margin>=0)
    return dict(summary_rows=len(table),thresholds=len(metrics),variants=len(checks)//24,
                checked_panels=len(checks),main=chosen,open_train_only=True)
def main():
    proof=check()
    receipt=D/'RECEIPT.json'
    if not receipt.exists():
        items=sorted(p.relative_to(D).as_posix() for folder in ('','models','progress','local','core/spanver')
                     for p in (D/folder).iterdir() if p.is_file())
        assert 'HANDOFF.md' in items and 'REPORT.md' in items and 'STATUS.md' in items
        record=dict(audit=proof,files={p:sha(p) for p in items})
        with receipt.open('xb') as f:f.write((json.dumps(record,sort_keys=True,indent=2)+'\n').encode())
    record=read('RECEIPT.json')
    assert record['audit']==proof
    for p,h in record['files'].items():assert sha(p)==h,p
    print('XGN local receipt verified',len(record['files']),sha('RECEIPT.json'),proof)
if __name__=='__main__':main()
