"""Read-only, standard-library audit. No model inference, dataset or network."""
from pathlib import Path
from fractions import Fraction as F
import csv,hashlib,json,sys

if not __debug__ or sys.version_info < (3,10):
    raise SystemExit('CPython >=3.10, optimizations disabled')
BASE=Path(__file__).resolve().parent.parent
PRIMARY=833
LEVELS=['coverage','one','iou','tokens','answers','audit']
C_MIN=(F(1,2),)*3
C_MAX=(F(2,5),)*3
M_MIN=(F(11,20),F(29,50),F(13,20))
M_MAX=(F(7,20),F(3,10),F(1,5))
def load(path):
    p=BASE/path
    assert p.is_file() and p.resolve(strict=True)==p and BASE in p.parents
    return p.read_bytes()
def read(path):
    return json.loads(load(path))
def sha(path):
    return hashlib.sha256(load(path)).hexdigest()
def digest(x):
    data=json.dumps(x,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':')).encode()
    return hashlib.sha256(data).hexdigest()

def plus(rows):
    return [sum(z) for z in zip(*rows,strict=True)]
def fraction(a,b):
    return F(a,b) if b else F(0)
def measures(row):
    tp,fp,fn,tn=row
    return [fraction(tp,tp+fp),fraction(tp,tp+fn),fraction(2*tp,2*tp+fp+fn),fraction(fp,fp+tn)]
def metrics(row):
    assert len(row)==25 and all(type(n) is int and n>=0 for n in row)
    assert [row[v] for v in (3,7,11)]==[0,0,0]
    m=[measures(row[j:j+4]) for j in range(0,24,4)]
    c,o,i,t,a,f=[x[2] for x in m]
    r,p,k=[x[3] for x in m[3:]]
    D=[c-F(1,2),t-F(1,2),a-F(1,2),F(2,5)-r,F(2,5)-p,F(2,5)-k]
    M=[i-F(11,20),t-F(29,50),a-F(13,20),F(7,20)-r,F(3,10)-p,F(1,5)-k]
    return m,D,M,(c,t,a,r,p,k,i,o)
def rank(row):
    m,d,v,z=metrics(row)
    c,t,a,r,p,k,i,o=z
    return (sum(min(u,0) for u in d),min(d),3*c+4*t+a+2*i+o-r-p,i,o,a,-r,-p,
            sum(min(u,0) for u in v),min(v))
def winners(grids):
    def evaluate(i):
        return tuple(map(min,zip(*(rank(g[i]) for g in grids),strict=True)))
    scores=[evaluate(i) for i in range(PRIMARY)]
    key={'M':(0,8,9,2,1),'S':(0,1,2,3,4,5,6,7),'W':(0,2,1,3,6,7),'filtered':(0,1,2,3,4,5,6,7)}
    def argmax(policy):
        ids=range(PRIMARY)
        if policy=='filtered':ids=[i for i,v in enumerate(scores) if v[6]>=-F(7,20) and v[7]>=-F(3,10)]
        return max(ids,key=lambda i:tuple(scores[i][k] for k in key[policy]),default=None)
    return {name:argmax(name) for name in key}

def validate(files_only=False):
    first=read('start.json')
    reg=read('registration.json')
    fit=read('training.json')
    chosen=read('lock.json')
    results=read('results.json')
    full=read('full.json')
    iso=read('isolation.json')
    menu=read('menu.json')['menu']
    assert len(menu)==1666 and digest(menu)==first['menu_sha']
    assert first['registration']==sha('registration.json') and first['plan']==reg['plan_sha256']==sha('plan.md')
    assert chosen['start']==fit['start']==iso['start']==sha('start.json')
    assert chosen['menu']==sha('menu.json') and chosen['training']==sha('training.json')
    assert results['lock']==full['lock']==sha('lock.json') and full['results']==sha('results.json')
    assert results['csv']==sha('counts.csv') and results['Q_exact']==2204
    assert results['levels']==LEVELS
    assert iso['intersections']==iso['over_limits']==0 and iso['components']==533 and iso['pairs']==551
    for name,ref in first['scripts'].items():assert sha(name)==ref
    if not files_only:
        for name,ref in first['transport'].items():assert sha('transport/spanver/'+name)==ref
        assert sha('local/fold-indices.json')==iso['indices']
        assert sha('local/coords.json')==results['local_coords']
    for name,rec in {**fit['fits'],'full':full['fit']}.items():
        assert rec['repeat_exact']
        assert sha('models/'+name+'.json')==rec['sha']
        assert read('proof/'+name+'.json')==rec
        m=read('models/'+name+'.json')
        for key in ['gate','gate0','boundary']:assert rec[key]['parameters']==digest(m[key])
        assert digest(m['theta'])==rec['theta']
        if name!='full':assert rec['indices']==iso['folds'][name]['A']['indices']
    assert set(full['models'])=={'XS-'+str(n) for n in chosen['frozen']}
    for name,rec in full['models'].items():
        assert sha('models/'+name+'.json')==rec['sha']
        m=read('models/'+name+'.json')
        assert m.pop('recipe')==menu[rec['index']]
        assert digest(m)==full['fit']['sha']
    print('Verified provenance, 11 repeated fits and',len(full['models']),'exports.')
    g={s:read('grid/'+s+'-C.json') for s in ['v7','gkf']}
    for s in g:
        assert sha('grid/'+s+'-C.json')==fit['grid'][s]
        assert len(g[s])==5 and all(len(x)==len(menu) for x in g[s])
        for k,data in enumerate(g[s]):
            decisions=winners([data])
            for key in ('M','S'):assert chosen['nested'][key][s][k]==decisions[key]
    totals={s:[plus([fold[i] for fold in g[s]]) for i in range(len(menu))] for s in g}
    assert winners(list(totals.values()))==chosen['chosen']
    for s in g:
        for idx in chosen['frozen']:assert chosen['C'][s][str(idx)]==totals[s][idx]
    fixed=list(dict.fromkeys(chosen['chosen'][p] for p in ['M','S','W','filtered'] if chosen['chosen'][p] is not None))
    assert chosen['eligible']==fixed
    eligible=list(dict.fromkeys(fixed+[0]))
    assert chosen['frozen']==eligible+[n+PRIMARY for n in eligible]
    print('Selection independently reproduced for M, S, W, filtered and 20 nested picks.')
    rows=list(csv.DictReader(load('counts.csv').decode('utf8').splitlines()))
    index={(r['scheme']+'.'+r['part'],r['method'],r['fold'],r['metric']):r for r in rows}
    assert len(index)==len(rows)==4*6*6*(len(chosen['frozen'])+2)
    coords={} if files_only else read('local/coords.json')
    for scope,variants in results['metrics'].items():
        s,part=scope.split('.')
        for label,record in variants.items():
            assert len(record['folds'])==5 and plus(record['folds'])==record['total']
            assert sum(min(metrics(t)[1])>=0 for t in record['folds'])==record['passed_folds']
            if not files_only:assert record['coords']==digest(coords[scope][label])
            opts=chosen['nested'][label[7:]][s] if label.startswith('nested_') else [int(label)]*5
            assert record['options']==opts
            if part=='C':
                for k,no in enumerate(opts):assert record['folds'][k]==g[s][k][no]
            for k,t in enumerate(record['folds']+[record['total']]):
                m,d,v,z=metrics(t)
                for j,name in enumerate(LEVELS):
                    r=index[scope,label,str(k) if k<5 else 'micro',name]
                    for u,field in enumerate(('TP','FP','FN','TN')):
                        assert r[field]==('' if j<3 and u==3 else str(t[4*j+u]))
                    assert r['outside']==(str(t[24]) if j==5 else '')
                    for u,field in enumerate(('precision','recall','f1','fpr')):
                        assert r[field]==('' if j<3 and u==3 else str(m[j][u]))
                    assert r['D']==str(min(d)>=0)
                    assert r['M1_M6']==str(min(v)>=0)
    print('Verified all',len(rows),'CSV count rows and exact rates.')
    complete=read('complete.json')
    assert complete['models']==sha('full.json') and complete['results']==sha('results.json')
    assert complete['splits']==['train'] and not complete['val_access'] and not complete['held_access']
    assert complete['cross_version'] and set(complete['standard_library'])=={'3.10.11','3.12.14'}
    for v,q in complete['standard_library'].items():
        assert q==read('standalone-'+v+'.json')
        assert q['relative_imports'] and q['tested']==q['equal']==2204*(len(chosen['frozen'])+2)
        assert q['transport']==first['transport'] and q['coordinates']==digest(q['groups'])
        for scope,table in q['groups'].items():
            for label,ref in table.items():
                assert ref['matched']==551 and ref['sha']==results['metrics'][scope][label]['coords']
    print('Verified the records of both isolated interpreters. No new inference.')
    return results,chosen

if __name__=='__main__':
    assert sys.argv[1:] in ([],['--aggregates'])
    validate(files_only='--aggregates' in sys.argv)
