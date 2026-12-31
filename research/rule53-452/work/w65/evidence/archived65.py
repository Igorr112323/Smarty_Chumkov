"""Reconstruct the old public claims from already published summary files, without rerunning or inspecting any input."""
from evidence65 import *
import quality65 as checks
from decimal import Decimal
HERE=Path(__file__).resolve()
BASE=F/'outputs/wave63/tables'
PINS={'semantic':'a97a51229c0de31768c68da7131f95d4d28beb6515125b30ef881625c87577c6',
      'metrics':'53fbf976fc65ec1080984d2e57a5d494dc52eb4dc3ce93257959755d38479aa9',
      'timing030':'a8601392d77f3808149d5a3ea9e14d67a7e3c22a83294d8675859cb4d0816b7c'}
def load(name):
    p=check(BASE/(name+'.csv'),PINS[name])
    with p.open(encoding='utf-8-sig',newline='')as f:yield from csv.DictReader(f)
def summarize(rows,n):
    assert len(rows)==6
    z={x['level']:x for x in rows}
    v=[]
    for level in checks.LEVELS:
        obs=z[level]
        a,b,c=map(int,[obs['TP'],obs['FP'],obs['FN']])
        d=int(obs['TN'])if obs['TN']else None
        assert (d is None)==(level in ('coverage','iou','one'))
        for label,(num,den) in [('precision',(a,a+b)),('recall',(a,a+c)),('f1',(2*a,2*a+b+c))]:
            assert (int(obs[label+'_numerator']),int(obs[label+'_denominator']))==(num,den)
            if den:assert Q(obs[label])==Q(num,den)
        if d is not None and b+d:assert Q(obs['fpr'])==Q(b,b+d)
        v.extend([a,b,c,d or 0])
    v.append(int(z['audit']['outside']))
    assert sum(v[16:20])==n
    return dict(total=v,pairs=n)
def main():
    validate()
    ledger=checks.Evidence('archived')
    rows=[x for x in load('metrics') if x['method']=='D-P-25858'and x['part']=='val'and x['scheme']=='public'and x['fold']=='micro'and x['pairs']=='150']
    record=summarize(rows,150)
    assert record['total']==[25,17,24,0,25,17,24,0,14,28,35,0,959,1097,560,2348,26,16,20,88,14,27,71,1262,1]
    ledger.add('D-P-25858','archive-val','micro',PINS['metrics'],record)
    names=('D-P-25858','rule53','zip023','Q-18651','legacy_module')
    groups={name:[]for name in names}
    for r in load('semantic'):
        assert r['scope']=='M7'and int(r['cases'])==32
        groups[r['method']].append(r)
    fields=('cases','passed','failed','schema_ok','semantic_ok','clean','clean_ok','other','other_ok','type_match','matched')
    semantic=[]
    for name,rows in groups.items():
        c=summarize(rows,32);s={key:int(rows[0][key])for key in fields}
        assert all(all(int(x[k])==s[k]for k in fields)for x in rows)
        assert s['clean']==8 and s['other']==24 and s['passed']+s['failed']==32
        assert s['passed']==s['clean_ok']+s['other_ok']and s['matched']==c['total'][8]
        c.update(type_correct=s['type_match'],type_denominator=s['matched'])
        ledger.add(name,'archive-M7','micro',PINS['semantic'],c,False)
        semantic.append(dict(method=name,**s,meets=s['passed']==32))
    assert [x['passed']for x in semantic]==[25,8,9,29,32]
    times=[x for x in load('timing030') if x['scenario']=='distinct-document-1000']
    assert len(times)==1
    x=times[0]
    assert x['zip030']=='3fd853931158bc83710c85508dcbf4de94d0e42f99730d8b28490091f98869e5'
    assert x['answer']==x['document']=='1000'and not x['previous_limit_s']and not x['previous_warm_flag']
    assert x['previous_max_s']=='0.26247079999302514' and x['ref_max_s']=='0.21337800001492724'
    delta={k:format(Decimal(x[k])-Decimal('.030'),'f')for k in ('previous_cold_s','previous_max_s','ref_cold_s','ref_max_s')}
    assert all(Decimal(v)>0 for v in delta.values())
    ledger.finish(dict(generation='prior reports only',source=PINS,recount=sha(HERE),no_rerun=True,
      m7=save(ledger.folder/'semantic.csv',table(semantic)),timing=save(ledger.folder/'timing.csv',table(times)),over_30ms_seconds=delta))
if __name__=='__main__':main()
