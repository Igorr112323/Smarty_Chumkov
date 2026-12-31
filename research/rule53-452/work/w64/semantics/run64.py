"""Run the preregistered, invented examples once. Standard library only.

Usage: python -I -B -S -X utf8 run64.py NEW_OUTPUT_DIRECTORY
The directory must be a new child of this source directory. Its presence
is the first checkpoint. Never reads a corpus, evaluator or other program.
"""
import collections
import datetime
import hashlib
import json
from pathlib import Path
import sys
import time

HERE=Path(__file__).resolve().parent
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()
def commit(dst,obj):
    data=(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('utf8')
    with dst.open('xb') as f:
        assert f.write(data)==len(data)
    assert dst.read_bytes()==data
    return digest(dst)
def main():
    assert __debug__ and sys.version_info[:3]==(3,10,11)
    assert sys.dont_write_bytecode and sys.flags.isolated and sys.flags.no_site
    assert len(sys.argv)==2 and sys.argv[1].isascii() and sys.argv[1].isalnum()
    folder=HERE/sys.argv[1]
    assert folder.resolve()==folder and not folder.exists()
    meta=HERE/'registration.json'
    reg=json.loads(meta.read_bytes())
    files=reg['input_sha256']
    assert set(files)=={'plan.md','sem64.py','checks64.py','run64.py'}
    for name,sha in files.items():
        p=HERE/name
        assert p.resolve()==p and digest(p)==sha
    folder.mkdir()
    before=dict(utc=now(),py=sys.version,registration=digest(meta),input_sha256=files,synthetic_only=True)
    commit(folder/'start.json',before)
    sys.path.insert(0,str(HERE))
    import checks64
    tasks=list(checks64.samples())
    durations=list(checks64.workloads())
    assert all(len(row)==6 for row in tasks)
    groups=collections.Counter((v[0],v[3]) for v in tasks)
    for group in ('quantity','relations','scope','polarity','identity'):
        assert min(groups[group,'add'],groups[group,'clear'])>=4
    for group,doc,ans,op,l,r in tasks:
        assert (op=='add' and 0<=l<r<=len(ans)) or op in ('keep','clear') and not l and not r
    assert len(set(tasks))==len(tasks)
    commit(folder/'synthetic.json',dict(cases=tasks,timing=durations))
    t0=time.perf_counter_ns()
    import sem64
    ns_import=time.perf_counter_ns()-t0
    assert Path(sem64.__file__).resolve()==HERE/'sem64.py'
    timing=dict(import_ns=ns_import,rows=[])
    for tag,doc,ans in durations:
        measure=time.perf_counter_ns
        length=len(doc)+len(ans)
        t0=measure()
        expected=sem64.inspect64(doc,ans)
        ns_first=measure()-t0
        for _ in range(10):
            assert sem64.inspect64(doc,ans)==expected
        samples=[]
        for _ in range(100):
            t0=measure()
            action=sem64.inspect64(doc,ans)
            ns=measure()-t0
            assert action==expected
            samples.append(ns)
        order=sorted(samples)
        med2=order[49]+order[50]
        timing['rows'].append(dict(tag=tag,characters=length,first_ns=ns_first,action=expected,
            samples_ns=samples,median_ns_x2=med2,p95_ns=order[94],max_ns=order[-1],
            median_ns_per_1000=[med2*1000,2*length],within_2ms_per_1000=med2*1000<=4_000_000*length))
        print('Timing',tag,length,'first ns',ns_first,'median ns',med2/2,'p95 ns',order[94],
              'peak ns',order[-1],'median per 1k ns',med2*500/length,flush=True)
    commit(folder/'timing.json',timing)
    summary=collections.defaultdict(collections.Counter)
    rows=[]
    for index,(group,doc,ans,op,l,r) in enumerate(tasks,1):
        expected=(op,l,r)
        actual,vector=sem64.inspect_features64(doc,ans)
        assert actual==sem64.inspect64(doc,ans) and vector==sem64.features64(doc,ans)
        assert len(vector)==8 and all(isinstance(f,float) and 0<=f<=1 for f in vector)
        tag,a,b=actual
        assert (tag=='add' and 0<=a<b<=len(ans)) or tag in ('keep','clear') and a==b==0
        truth=op=='add'
        pred=tag=='add'
        match=truth and pred
        intersection=max(0,min(r,b)-max(l,a)) if match else 0
        union=(r-l)+(b-a)-intersection
        hit=match and 2*intersection>=union
        clean=(not truth and not pred)
        exact=expected==actual
        counts=dict(cases=1,exact=int(exact),correct_op=int(tag==op),positive=int(truth),
            TP=int(match),FP=int(pred and not truth),FN=int(truth and not pred),TN=int(clean),
            iou_TP=int(hit),iou_FP=int(pred and not hit),iou_FN=int(truth and not hit),
            strict_case=int(hit or clean),wrong_clear=int(tag=='clear' and op!='clear'),
            preserved=int(tag=='keep'),add=int(pred),clear=int(tag=='clear'))
        for part in ('all',group):
            summary[part].update(counts)
        rows.append(dict(index=index,group=group,expected=expected,actual=actual,exact=exact,
            features=vector,intersection=intersection,union=union,iou_hit=hit))
    commit(folder/'decisions.json',dict(features=sem64.FEATURES64,rows=rows))
    for g,c in sorted(summary.items()):
        assert c['TP']+c['FP']+c['FN']+c['TN']==c['cases']
        assert c['TP']+c['FN']==c['iou_TP']+c['iou_FN']==c['positive']
        c['f1_num']=2*c['TP']
        c['f1_den']=2*c['TP']+c['FP']+c['FN']
        c['fpr_num']=c['FP']
        c['fpr_den']=c['FP']+c['TN']
        print(g,c['exact'],c['cases'],'TP FP FN TN',c['TP'],c['FP'],c['FN'],c['TN'],
              'IoU hits',c['iou_TP'],'strict cases',c['strict_case'],'keep',c['preserved'],flush=True)
    for name,sha in files.items():assert digest(HERE/name)==sha
    out=dict(utc=now(),totals=summary,registration=digest(meta),
        sha256={name:digest(folder/name) for name in ('start.json','synthetic.json','timing.json','decisions.json')},
        timing_pass=sum(r['within_2ms_per_1000'] for r in timing['rows']),timing_cases=len(timing['rows']),
        synthetic_only=True,products_tested=0)
    print('Result SHA256',commit(folder/'result.json',out),flush=True)
if __name__=='__main__':
    main()
