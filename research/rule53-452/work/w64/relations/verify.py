"""Read-only audit and optional exact functional replay. Never runs project data."""
import pathlib,sys,collections,hashlib,json
P0=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(P0))
from prepare import P,h,read,module
assert P0==P and len(sys.argv) in (2,3)
replay=len(sys.argv)==3
if replay:assert sys.argv.pop()=='--replay'
target=sys.argv[1]
assert target in ('r3','r4')
D=P/target
expected={'r3':'8d21e1721b14bfe9d484e4f6abfe2f165df28b0a1a674c399d6ce0da1d338648',
          'r4':'95e74eb7f22de5d1b53e5ecc00b2918e488b1b59bb738c487ccf8792d22e6efe'}
assert h(D/'summary.json')==expected[target]
summary=read(D/'summary.json')
assert h(D/'pin.json')==summary['pin']
pin=read(D/'pin.json')
for key,digest in pin['files'].items():
    part=P.parent/key
    assert part.resolve().is_relative_to(P.parent) and h(part)==digest,(part,digest)
assert h(D/'relation64.py')==pin['code']
for name,digest in summary['source'].items():
    assert h(D/name)==digest
run=module(D/'run.py')
assert run.verify()==summary['pin']
logs={v:read(D/('measurement-'+v+'.json')) for v in run.VERS}
if replay:
    mod=module(D/'relation64.py')
    base=module(run.CONTROL)
a,b=logs.values()
tot=collections.Counter()
control=collections.Counter()
for name,p in run.DIRS.items():
    data=read(p/'synthetic.json')
    cases=data['cases']
    for i,q in enumerate(cases):q['idx']=i
    work=a['series'][name]
    other=b['series'][name]
    for k in ('scope','invalid','invalid_scope','predictions','scores','order_independent'):
        assert work[k]==other[k],(name,k)
    pred=work['predictions']
    for key,seq in pred.items():
        scores=run.scores(cases,seq)
        assert scores==work['scores'][key]
        assert scores['overall']==summary['series'][name]['metrics'][key]
        run.independent(cases,seq,scores['overall'])
    for i,(op,scope,sem) in enumerate(zip(pred['relation'],work['scope'],pred['sem'])):
        assert pred['route'][i]==(op if scope else sem)
        assert pred['priority'][i]==(op if op[0]!='keep' else sem)
        assert pred['fallback'][i]==(sem if sem[0]!='keep' else op)
        if replay:
            q=cases[i]
            d,t=q['doc'],q['answer']
            z,f=mod.probe64(d,t)
            assert z==mod.inspect64(d,t)
            assert list(z)==op and f==scope and list(base.inspect64(d,t))==sem,(name,i)
    if replay:
        assert [list(mod.inspect64(d,t)) for d,t in data['invalid']]==work['invalid']
    r=work['scores']['relation']['overall']
    for key in ('TP','FP','FN','TN','exact_add','exact_clear','n_clear','false_clear','N'):
        tot[key]+=r[key]
        control[key]+=work['scores']['sem']['overall'][key]
    print(name,r['N'],[r[x] for x in ('TP','FP','FN','TN')],r['F1']['exact'],r['exact_clear'],r['false_clear'])
if target=='r4':
    t=a['tech']
    assert t==b['tech']
    assert t['reverse_ok'] and t['no_filter_loss'] and not t['outside_bad'] and not t['shift_mismatches']
    if replay:
        reproduced=run.mechanical(read(D/'synthetic.json'),mod,base.inspect64)
        assert reproduced==t
    print('technical',len(t['mechanical']),t['shifted'],len(t['outside']),t['outputs_sha'])
print('total',dict(tot))
print('sem64_control',dict(control))
print('verified',target,run.VER,summary['pin'],pin['code'],'inference_replay' if replay else 'counters_only')
