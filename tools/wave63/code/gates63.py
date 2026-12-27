"""Validate retained public signal diagnostics and the training provenance of every fixed Q fold."""
from pathlib import Path
import sys,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import *
def canonical(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()).hexdigest()
def check_gates(ev,source):
    folder=ev/'audit-gates'
    rec=read(folder/'checked.json')
    notice=ensure(folder/'registration.json',rec['registration'])
    assert filehash(folder/'plan.md')==notice['plan']==rec['plan']=='2db83ff4772df89c1104002a5232e165476db619a52f8661d631d4190d8d6186'
    assert filehash(source/'code/whyq63.py')==rec['program']
    frozen=ensure(ev/'frozen.json',rec['freeze'])
    assert notice['freeze']==rec['freeze'] and frozen['primary']==rec['name']=='Q-18651'
    it=frozen['item']
    assert it['recipe']==[1,3,3,.7,.25,3]
    unc=ensure(ev/'uncertainty.json',notice['bootstrap'])
    sat([frozen['utc'],notice['utc'],rec['utc']])
    assert rec['full_weights']==it['raw_weights']==read(ev/'Q/full.json')['model']
    assert rec['full_theta']==it['theta']
    net=read(ev/'Q/training.json')
    base=ensure(ev/'A/training.json',net['predecessor'])
    assert rec['coordinates']==read(ev/'certificates/counts/Q.json')['checksums']['coords.z']
    assert rec['signals']==net['signals']
    groups=rec['groups']
    assert len(groups)==rec['distinct']==len({v['theta'] for v in groups.values()})==len({v['index'] for v in groups.values()})==10
    assert rec['full_theta'] not in {v['theta'] for v in groups.values()}
    pairs=[]
    for s in SCHEMES:
        sizes=net['schemes'][s]['sizes']
        assert sum(sizes)==551
        for i in range(5):
            key=s+str(i)
            b=base['training'][key]
            hold=sizes[i];cal=sizes[(i+1)%5]
            g=groups[key];q=net['training'][key]
            assert b['fit_rows']==g['index']==q['index']
            assert g['n_pairs']==b['n_pairs']==q['n_pairs']==551-hold-cal
            assert canonical(b['theta'])==g['theta']==q['theta']
            assert q['parent']==b['sha'] and len(b['theta'])==10
            pairs.append(dict(scheme=s,fold=i,A=g['n_pairs'],C=cal,T=hold,fit_index=g['index'],theta_sha256=q['theta'],
                 activation_C=q['C'],activation_T=q['T'],**{'theta_'+str(j):x for j,x in enumerate(b['theta'])}))
    d=rec['diagnostics']
    assert set(d['other'].values())=={0} and len(d['other'])==6
    assert d['raw_changes']==d['final_changes']==d['full_changes']==0
    metrics=[]
    for (name,n,cut) in [('blocks',551,.70),('segments',1533,.25),('eligible',1434,.25)]:
        entry=d[name]
        assert entry['flips']==0 and entry['first']==entry['second']<=entry['n']==n and entry['changed']<=n
        assert entry['max_abs']>=entry['mean_abs']>0 and n>=entry['possible']>=0 and entry['cut']==cut
        assert entry['closest_first']>0 and entry['closest_second']>0
        if name=='blocks':assert entry['possible']==0 and min(entry['closest_first'],entry['closest_second'])>entry['max_abs']
        metrics.append(dict(subset=name,**entry))
    for s in SCHEMES:
        a=d[s]
        assert a['pair_count']==d['blocks']['n'] and a['copied']==d['segments']['n']-d['eligible']['n']
        assert a['block_calls']==d['blocks']['first'] and a['raw_calls']<=a['block_calls']
        assert a['all_out']==a['raw_calls']+a['forced']-a['empty_by_rule']
        assert a['coordinates']==unc['scopes'][s+'.T']['results'][rec['name']]['coordinates']
    assert d['v7']==d['gkf']
    return {'gates.csv':metrics,'theta.csv':pairs}
if __name__=='__main__':
    from collect63 import w,k,ev,copy,put
    assert __debug__
    for n in ('plan.md','registration.json','checked.json'):
        copy(w/'publication/audit-gates'/n,ev/'audit-gates'/n)
    for name,data in check_gates(ev,w).items():
        put(k/'tables'/name,csvbytes(data))
        print(name,len(data))
    copy(w/'code/gates63.py',k/'tools/gates63.py')
