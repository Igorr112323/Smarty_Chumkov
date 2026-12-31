"""Cross-check saved synthetic records; never import the evaluated source."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import os
import re
import sys
ROOT = Path(__file__).resolve().parent
assert ROOT == Path('F:/Smarty_Chumkov_work/work/w65/factcheck')
assert Path(os.environ['TMP']).resolve() == ROOT / 'scratch'
assert sys.flags.no_site and sys.flags.isolated and sys.flags.utf8_mode and sys.dont_write_bytecode
assert not sys.flags.optimize and len(sys.argv)==2 and re.fullmatch('[a-z][a-z0-9]{1,16}',sys.argv[1])
def get(f):
    return json.loads((ROOT/f).read_bytes())
def sha(f):
    return hashlib.sha256((ROOT/f).read_bytes()).hexdigest()

reg=get('registration_b.json')
former=get('registration.json')
assert sha('registration_b.json')=='34a1334608ea6d2b1ea90e12456b7aa1f0aeba08686d82402fbe7b3d4a08b3e0'
assert sha('registration.json')=='3d601b3cc6b3e5695f2cb5924a1acc861d2f277cc02f5b96c8942a17a7acf343'
assert reg['sha']==former['sha'] and reg['source']==former['source']
for registration in (reg,former):
    for f,ref in registration['local'].items():
        assert sha(f)==ref
oracle=get('oracle.json')
batch=Path('runs')/sys.argv[1]
names={'observations':'rows.json','csv':'comparison.csv','aggregates':'counts.json'}
roots=[]
receipts={}
for abi in ('3.10.11','3.12.14'):
    base=batch/abi
    receipt=get(base/'complete.json')
    assert receipt['abi']==abi and receipt['synthetic'] and receipt['valid']==len(oracle)
    assert receipt['failures']==0 and receipt['begin']==sha(base/'begin.json')
    assert get(base/'begin.json')=={'abi':abi,'reg':sha('registration_b.json')}
    for key,f in names.items():
        assert sha(base/f)==receipt[key]
    for file,key in reg['source'].items():
        assert sha(base/'src'/'spanver'/file)==reg['sha'][key]
    roots.append(base)
    receipts[abi]=sha(base/'complete.json')
for name in names.values():
    assert (ROOT/roots[0]/name).read_bytes()==(ROOT/roots[1]/name).read_bytes()
counts=get(roots[0]/names['aggregates'])
records=get(roots[0]/names['observations'])
assert len(records)==len(oracle)==99
assert [r['id']for r in records]==[x['id']for x in oracle]
assert [(r['expected'],r['family'])for r in records]==[(x['expected'],x['family'])for x in oracle]
assert counts['attempted']==counts['valid']==99 and not counts['failures']
def view(r,k='A',profile='empty'):
    return r['profiles'][profile]['values'][k]
def row(r,k='A',profile='empty'):
    return view(r,k,profile)['spans']
def exact(r,k='A',profile='empty'):
    return row(r,k,profile)==r['expected']
def overlap(want,got):
    return bool(got and len(want)==len(got) and all(
        t==u and 2*len(set(range(i,j+1)).intersection(range(a,b+1)))>=j+1-i
        for (i,j,t),(a,b,u) in zip(want,got)))
def summarize(items,stage='A',profile='empty'):
    spans=[x for x in items if x['expected']]
    n=sum(exact(x,stage,profile) for x in items)
    z=sum(exact(x,stage,profile) for x in spans)
    half=sum(overlap(x['expected'],row(x,stage,profile))for x in spans)
    return dict(n=len(items),exact=n,positive=len(spans),positive_exact=z,positive_half=half)
def compare(items,k='D',s='A',a='empty',b='empty'):
    diff=[x for x in items if row(x,k,a)!=row(x,s,b)]
    return {key:[x['id']for x in diff if (exact(x,k,a),exact(x,s,b))==condition]
            for key,condition in [('gained',(False,True)),('lost',(True,False)),('different_both_miss',(False,False))]}
def split(items):
    z={}
    for x in items:z.setdefault(x['family'],[]).append(x)
    return {k:summarize(v)for k,v in z.items()}
def by_status():
    out={}
    for x in records:
        out.setdefault(view(x)['status'],[]).append(x['id'])
    return out
for x in records:
    for k in ('weak','strong'):
        assert x['profiles'][k]['values']==x['profiles']['empty']['values']
    assert ('evdirect' in x['profiles'])==bool(x['direct'])
direct=[x for x in records if x['direct']]
summary={}
for profile,counts_one in counts['profiles'].items():
    items=direct if profile=='evdirect' else records
    summary[profile]={}
    for stage,total in counts_one['summary'].items():
        ans=summarize(items,stage,profile)
        assert (ans['n'],ans['exact'],ans['positive'],ans['positive_half'])==(total['count'],total['exact'],total['marked_oracles'],total['typed_half'])
        summary[profile][stage]=ans
    assert all(view(x,'P',profile)==view(x,'A',profile) for x in items)
common={f:sha(roots[0]/f) for f in names.values()}
num=Counter('uncertain' if r['expected'] is None else ('error' if r['expected'] else 'supported') for r in records)
report=dict(scope='new authored synthetic direct-function checks only',run=sys.argv[1],sha256=common,completion=receipts,
            input_receipt=sha('registration_b.json'),plan=sha('plan.md'),oracle=sha('oracle.json'),stages=summary,
            classes=dict(num),intervals=sum(len(x['expected'] or [])for x in records),families=split(records),
            literal_ids=[x['id']for x in records if x['literal']],profile_deltas=compare(direct,'A','A','empty','evdirect'),
            direct_subset_empty=summarize(direct),D_to_A=compare(records),L_to_P=compare(records,'L','P'),
            A_to_F=compare(records,'A','F'),A_empty_by_status=by_status(),
            semantic_guard_equal_A_all_profiles=True,source_count_per_abi=len(reg['source']))
out=ROOT/batch/'report.json'
with out.open('xb') as f:
    f.write((json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode('utf8'))
print('report.json',sha(out))
print('stages',summary['empty'])
print('families',report['families'])
print('subset',report['direct_subset_empty'])
print('classes',dict(num))
