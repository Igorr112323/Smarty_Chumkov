"""Read-only, standard-library audit. No model inference, dataset or network."""
from pathlib import Path
from fractions import Fraction as F
import csv,hashlib,json,sys

if not __debug__ or sys.version_info < (3,10):
    raise SystemExit('CPython >=3.10, optimizations disabled')
BASE=Path(__file__).resolve().parent.parent
PRIMARY=2310
OFFSET=2387
import struct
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
def winners(grids,count=PRIMARY):
    def evaluate(i):
        return tuple(map(min,zip(*(rank(g[i]) for g in grids),strict=True)))
    scores=[evaluate(i) for i in range(count)]
    key={'M':(0,8,9,2,1),'S':(0,1,2,3,4,5,6,7),'W':(0,2,1,3,6,7),'filtered':(0,1,2,3,4,5,6,7)}
    def argmax(policy):
        ids=range(count)
        if policy=='filtered':ids=[i for i,v in enumerate(scores) if v[6]>=-F(7,20) and v[7]>=-F(3,10)]
        return max(ids,key=lambda i:tuple(scores[i][k] for k in key[policy]),default=None)
    return {name:argmax(name) for name in key}

def raw_grid(s):
    payload=load('local/C_'+s+'.i4')
    rows=[list(v) for v in struct.iter_unpack('<25i',payload)]
    n=OFFSET*2
    assert len(rows)==5*n
    return [rows[i*n:(i+1)*n] for i in range(5)]

def validate(files_only=False):
    first=read('start.json')
    reg=read('registration.json')
    fit=read('training.json')
    chosen=read('lock.json')
    results=read('results.json')
    full=read('full.json')
    iso=read('isolation.json')
    measured=read('measure.json')
    menu=read('menu.json')['menu']
    assert len(menu)==4774 and first['count']==len(menu) and first['menu']==sha('menu.json')
    assert all(y[1:]==x[1:] and y[0]==0 and x[0]==1 for x,y in zip(menu[:OFFSET],menu[OFFSET:],strict=True))
    assert first['registration']==sha('registration.json') and first['plan']==reg['plan']==sha('plan.md')
    assert first['val']==first['final']==False and first['definition']['runtime']==sha('xf64.py')
    assert chosen['start']==fit['start']==iso['start']==sha('start.json')
    assert chosen['grid']==fit['grid'] and chosen['training']==sha('training.json')
    assert fit['isolation']==sha('isolation.json')
    assert results['lock']==full['lock']==sha('lock.json') and full['results']==measured['results']==sha('results.json')
    assert measured['csv']==sha('counts.csv')
    assert results['levels']==LEVELS
    assert iso['intersections']==iso['over_limits']==0 and iso['components']==533 and iso['pairs']==551
    for name,ref in first['inputs'].items():
        if name.startswith('xf/') and not (files_only and '/xfportable/' in name):assert sha(name[3:])==ref
    if not files_only:
        assert sha('local/fold-indices.json')==iso['indices']
        assert sha('local/coords.json')==results['local_coords']
    assert len(fit['fits'])==10 and full['fit']['classes']==[356,195]
    for name,rec in {**fit['fits'],'full':full['fit']}.items():
        assert rec['repeat_exact']
        assert sha('models/'+name+'.json')==rec['sha']
        assert read('proof/'+name+'.json')==rec
        m=read('models/'+name+'.json')
        for key in ['gate','span']:
            assert rec[key]['parameters']==digest(m[key])
            assert max(rec[key]['tree_error'],rec[key]['lin_error'])<1e-9
            assert rec[key]['trees']==len(m[key][1])==40
        assert digest(m['theta'])==rec['theta']
        if name!='full':assert rec['indices']==iso['folds'][name]['A']['indices']
    assert set(full['models'])=={'XF-'+str(n) for n in chosen['frozen']}
    for name,rec in full['models'].items():
        p='models/'+name+'.json'
        assert sha(p)==rec['sha'] and len(load(p))==rec['bytes']
        m=read(p)
        assert m.pop('recipe')==menu[rec['index']]
        assert digest(m)==full['fit']['sha']
        assert (rec['index'] in chosen['eligible'])==rec['eligible']
    print('Verified provenance, 11 repeated fits and',len(full['models']),'exports.')
    fixed=list(dict.fromkeys(chosen['chosen'][p] for p in ['M','S','W','filtered'] if chosen['chosen'][p] is not None))
    assert chosen['eligible']==fixed and all(0<=j<PRIMARY for j in fixed)
    assert set(chosen['frozen'])==set(fixed)|set(chosen['diagnostics'].values())
    if not files_only:
        g={s:raw_grid(s) for s in ['v7','gkf']}
        for s in g:
            assert sha('local/C_'+s+'.i4')==fit['grid'][s]
            for k,data in enumerate(g[s]):
                decisions=winners([data])
                for key in ('M','S'):assert chosen['nested'][key][s][k]==decisions[key]
        totals={s:[plus([fold[i] for fold in g[s]]) for i in range(len(menu))] for s in g}
        assert winners(list(totals.values()))==chosen['chosen']
        for s in g:
            for idx in chosen['frozen']:assert chosen['C'][s][str(idx)]==totals[s][idx]
        ab=chosen['diagnostics']
        assert winners([x[PRIMARY:OFFSET] for x in totals.values()],OFFSET-PRIMARY)['M']+PRIMARY==ab['best_full']
        assert winners([x[OFFSET:] for x in totals.values()])['M']+OFFSET==ab['best_no_semantic']
        m=chosen['chosen']['M']
        assert ab['matched_no_semantic']==m+OFFSET and menu[ab['matched_full']]==menu[m][:4]+[-1,-1,0.]
        print('Independent exact M, S, W, filtered, 20 nested and four diagnostic checks.')
    rows=list(csv.DictReader(load('counts.csv').decode('utf-8-sig').splitlines()))
    index={(r['scheme']+'.'+r['part'],r['method'],r['fold'],r['level']):r for r in rows}
    assert len(index)==len(rows)==4*6*6*(len(chosen['frozen'])+2)
    coords={} if files_only else read('local/coords.json')
    for scope,variants in results['metrics'].items():
        s,part=scope.split('.')
        for label,trial in variants.items():
            assert len(trial['folds'])==5 and plus(trial['folds'])==trial['total']
            assert sum(min(metrics(t)[1])>=0 for t in trial['folds'])==trial['passed_folds']
            if not files_only:assert trial['coords']==digest(coords[scope][label])
            opts=chosen['nested'][label[7:]][s] if label.startswith('nested_') else [int(label)]*5
            if part=='C' and not files_only:
                for k,no in enumerate(opts):assert trial['folds'][k]==g[s][k][no]
            for k,t in enumerate(trial['folds']+[trial['total']]):
                m,d,v,z=metrics(t)
                for j,name in enumerate(LEVELS):
                    r=index[scope,'XF-'+label,str(k) if k<5 else 'micro',name]
                    for u,field in enumerate(('TP','FP','FN','TN')):
                        assert r[field]==('' if j<3 and u==3 else str(t[4*j+u]))
                    assert r['outside']==(str(t[24]) if j==5 else '')
                    for u,field in enumerate(('precision','recall','f1','fpr')):
                        assert r[field]==('' if j<3 and u==3 else str(m[j][u]))
                    assert r['pass_D']==str(min(d)>=0) and r['pass_M1_M6']==str(min(v)>=0)
                    assert r['min_gap_D']==str(min(d)) and r['min_gap_M']==str(min(v))
                    assert r['pass_if_one']==str(min(d[1:]+[z[7]-F(1,2)])>=0)
                    assert r['pass_if_iou']==str(min(d[1:]+[z[6]-F(1,2)])>=0)
    print('Verified all',len(rows),'CSV count rows and exact rates.')
    complete=read('complete.json')
    assert complete['models']==sha('full.json') and complete['results']==sha('results.json')
    assert complete['splits']==['train'] and not complete['val_access'] and not complete['held_access']
    assert complete['cross_version'] and set(complete['standard_library'])=={'3.10.11','3.12.14'}
    for v,q in complete['standard_library'].items():
        assert q==read('standalone-'+v+'.json')
        assert q['relative_imports'] and q['tested']==q['equal']==2204*(len(chosen['frozen'])+2)
        assert q['transport']==first['definition']['package'] and q['coordinates']==digest(q['groups'])
        assert q['unique_calls']<=q['tested']
        for scope,table in q['groups'].items():
            for label,ref in table.items():
                assert ref['matched']==551 and ref['sha']==results['metrics'][scope][label]['coords']
    print('Verified the records of both isolated interpreters. No new inference.')
    probe=read('probes/results.json')
    stage=read('probes/stage.json')
    reg2=read('probes/registration.json')
    assert probe['stage']==sha('probes/stage.json') and stage['registration']==sha('probes/registration.json')
    assert reg2['xf_plan']==sha('plan.md') and stage['name']=='XF-'+str(chosen['chosen']['M'])
    assert stage['model']==full['models'][stage['name']]['sha']
    for f in ('fixtures.txt','plan.md','probe.py'):assert sha('probes/'+f)==reg2[f]
    assert len(probe['detail'])==64
    stats=probe['totals']
    for f,value in stats.items():assert value==sum(g[f] for g in probe['groups'].values())
    assert stats['N']==64 and stats['errors']==32
    assert stats['TP']+stats['TN']==stats['correct_binary']
    print('Verified registered synthetic report.')
    return results,chosen
if __name__=='__main__':
    assert sys.argv[1:] in ([],['--aggregates'])
    validate(files_only='--aggregates' in sys.argv)
