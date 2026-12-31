"""Check recorded XC metrics and choices only. No training data, model execution or network."""
import os
if not __debug__:raise SystemExit('Use Python 3.10+ without -O')
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])
import json,hashlib,csv
from fractions import Fraction as F
def read(path):return json.loads(Path(path).read_bytes())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()
def ratio(a,b):return F(a,b) if b else F(0)
def merit(x):
    def f1(i):return ratio(2*x[i],2*x[i]+x[i+1]+x[i+2])
    def fpr(i):return ratio(x[i+1],x[i+1]+x[i+3])
    f,b,j,g,h=[f1(i) for i in [0,4,8,12,16]]
    q,r,s=[fpr(i) for i in [12,16,20]]
    d=(f-F(1,2),g-F(1,2),h-F(1,2),F(2,5)-q,F(2,5)-r,F(2,5)-s)
    m=(j-F(11,20),g-F(29,50),h-F(13,20),F(7,20)-q,F(3,10)-r,F(1,5)-s)
    return (sum(min(a,0) for a in d),min(d),3*f+4*g+h+2*j+b-q-r,j,b,h,-q,-r,
            sum(min(a,0) for a in m),min(m),int(20*q<=7 and 10*r<=3))
def combined(x):return [min(c) for c in zip(*x)]
def rank(x,k):
    ix={'M':(0,8,9,2,1),'S':(0,1,2,3,4,5,6,7),'W':(0,2,1,3,6,7),'filtered':(0,1,2,3,4,5,6,7)}
    return tuple(x[i] for i in ix[k])
def winner(scores,k):
    choices=[i for i,x in enumerate(scores) if k!='filtered' or x[-1]]
    return max(choices,key=lambda i:rank(scores[i],k)) if choices else None
def total(fold):return list(map(sum,zip(*fold)))
reg=read('registration.json'); start=read('start.json')
lock=read('lock.json'); receipt=read('training.json'); results=read('results.json')
assert reg['plan_sha256']==sha('plan.md')==start['plan']==results['plan']
assert lock['start']==receipt['start']==sha('start.json')
assert lock['training']==sha('training.json') and results['lock']==sha('lock.json')
assert results['csv']==sha('counts.csv') and lock['menu']==sha('menu.json')
assert len(results['local_coords'])==64
assert all(sha(name)==h for name,h in start['scripts'].items())
across=[]
for scheme in ('v7','gkf'):
    fn=f'grid/{scheme}-C.json'
    assert sha(fn)==receipt['grid'][scheme]
    grid=read(fn)
    assert len(grid)==5 and all(len(row)==3120 for row in grid)
    for k,arr in enumerate(grid):
        scored=[merit(z) for z in arr]
        for name in ('M','S'):
            assert lock['nested'][name][scheme][k]==winner(scored,name)
        assert sha('models/'+scheme+str(k)+'.json')==receipt['fits'][scheme+str(k)]['sha']
    sums=[total(cols) for cols in zip(*grid)]
    for opt,mat in lock['C'][scheme].items():assert mat==sums[int(opt)]
    across.append([merit(z) for z in sums])
    for part in 'CT':
        for label,z in results['metrics'][scheme+'.'+part].items():
            assert len(z['folds'])==5 and total(z['folds'])==z['total']
            if part=='C':
                for k,opt in enumerate(z['options']):assert z['folds'][k]==grid[k][opt]
joined=[combined(t) for t in zip(*across)]
assert lock['chosen']=={name:winner(joined,name) for name in ('M','S','W','filtered')}
raw=list(csv.DictReader(Path('counts.csv').open(encoding='utf8')))
assert len(raw)==4*(len(lock['frozen'])+2)*36
assert all(row['TN']==row['fpr']=='' for row in raw if row['metric'] in ['coverage','one','iou'])
n=0
for row in raw:
    t,p,m=[int(row[k]) for k in ['TP','FP','FN']]
    assert F(row['precision'])==ratio(t,t+p)
    assert F(row['recall'])==ratio(t,t+m)
    assert F(row['f1'])==ratio(t*2,t*2+p+m)
    n+=3
    if row['TN']:
        assert F(row['fpr'])==ratio(p,p+int(row['TN']))
        n+=1
print('Selections checked against all 31,200 student calibration matrices')
print('Variants, nested choices, exported table rows, exact ratios:',lock['chosen'],20,len(raw),n)
print('SHA',sha('plan.md'),sha('lock.json'),sha('counts.csv'),sha('results.json'))

assert [i*1040+winner(joined[i*1040:(i+1)*1040],'M') for i in range(3)]==lock['student_blend']
assert len(receipt['fits'])==10
assert sum(len(row['inner']) for row in receipt['fits'].values())==30
for record in receipt['fits'].values():
    assert record['repeat_exact'] and sum(q['size'] for q in record['inner'])==record['n']
    assert len(record['inner'])==3
    assert all(q['fit']['n']+q['size']==record['n'] for q in record['inner'])
    assert all(q['intersection']==0 for q in record['inner'])
    assert set(record['teachers'])==set('LBX')
    assert set(record['students'])==set('012')
assert receipt['alignment']==sha('alignment.json')
b=read('alignment.json')
assert b['source']['used_copy']==1 and b['passes'][0]['digest']==b['passes'][1]['digest']
assert b['passes'][0]['units']==b['passes'][1]['units']==1891
prior=read('teacher-results.json')
assert prior['diagnostic'] and not results['diagnostic']
assert prior['lock']==sha('lock.json') and prior['csv']==sha('teacher-counts.csv')
for name in ('L','B','X'):
    teacher=lock['teachers'][name]
    lines=[]
    for scheme in ['v7','gkf']:
        path='grid/'+name+'-'+scheme+'-C.json'
        assert receipt['teacher_grid'][scheme][name]==sha(path)
        grid=read(path)
        assert len(grid)==5 and all(len(a)==1040 for a in grid)
        for k,arr in enumerate(grid):
            z=[merit(m) for m in arr]
            assert teacher['nested_M'][scheme][k]==winner(z,'M')
        sums=[total(cols) for cols in zip(*grid)]
        assert teacher['C'][scheme]==sums[teacher['fixed_M']]
        lines.append([merit(row) for row in sums])
        for side in 'CT':
            for label in [name+'-M','nested_'+name+'-M']:
                rec=prior['metrics'][scheme+'.'+side][label]
                assert rec['total']==total(rec['folds']) and len(rec['folds'])==5
                opts=[teacher['fixed_M']]*5 if not label.startswith('nested') else teacher['nested_M'][scheme]
                assert opts==rec['options']
                if side=='C':assert rec['folds']==[grid[k][opt] for k,opt in enumerate(opts)]
    assert teacher['fixed_M']==winner([combined(x) for x in zip(*lines)],'M')
print('Selections checked against 31,200 additional teacher calibrations and 30 teacher nested decisions.')
trows=list(csv.DictReader(Path('teacher-counts.csv').open(encoding='utf8')))
assert len(trows)==4*6*36
for row in trows:
    t,p,m=[int(row[k]) for k in ['TP','FP','FN']]
    assert F(row['precision'])==ratio(t,t+p)
    assert F(row['recall'])==ratio(t,t+m)
    assert F(row['f1'])==ratio(t*2,t*2+p+m)
    n+=3
    if row['TN']:
        assert F(row['fpr'])==ratio(p,p+int(row['TN']))
        n+=1
full=read('full.json')
assert full['repeat'] and full['fit']['repeat_exact'] and full['fit']['teachers']=={}
assert len(full['fit']['inner'])==5 and sum(q['size'] for q in full['fit']['inner'])==551
for k,item in full['models'].items():
    assert item['sha']==sha('models/'+k+'.json')
    assert item['recipe']==read('menu.json')['menu'][item['index']]
    assert item['index'] in lock['frozen']
    model=read('models/'+k+'.json')
    assert digest(model['heads'])==item['numerical'] and digest(model['theta'])==item['theta']
    assert item['runtime']==sha('xc64.py') and len(model['heads'])==1
assert len(full['models'])==len(lock['frozen'])
assert sha('alignment.json')==receipt['alignment']
assert full['lock']==sha('lock.json') and full['results']==sha('results.json')
assert full['complete_train'] and all(i['intersection']==0 for i in full['fit']['inner'])
assert lock['utc'] < min(results['utc'],prior['utc']) and reg['utc']<start['utc']<lock['utc']
record=read('complete.json')
assert record['models']==sha('full.json') and record['results']==sha('results.json')
assert record['cross_version'] and set(record['standard_library'])=={'3.10.11','3.12.14'}
assert not record['held_access'] and not record['val_access'] and record['splits']==['train']
assert record['start']==sha('start.json') and len({u['coordinates'] for u in record['standard_library'].values()})==1
for version,details in record['standard_library'].items():
    assert details==read('standalone-'+version+'.json') and details['runtime']==sha('xc64.py')
    for scope,variants in details['results'].items():
        for key,y in variants.items():
            assert y['matched']==551 and y['sha']==results['metrics'][scope][key]['coords']
    assert details['equal']==details['tested']==551*4*(len(lock['frozen'])+2)
print('All ratios',n,'CSV rows',len(raw)+len(trows),'standard library matches',
       sum(r['equal'] for r in record['standard_library'].values()))
for file in ['full.json','complete.json','teacher-counts.csv','teacher-results.json','alignment.json','start.json','xc64.py']:
    print(file,sha(file))

for report,records in [(results,raw),(prior,trows)]:
    uniq=set()
    for z in records:
        scope=z['scheme']+'.'+z['part']
        trial=report['metrics'][scope][z['method']]
        idx=report['levels'].index(z['metric'])
        sig=(scope,z['method'],z['fold'],idx)
        assert sig not in uniq
        uniq.add(sig)
        if z['fold']=='micro':
            a=trial['total']
            assert a[8]+a[10]==213 and a[12]+a[14]==7498
            assert a[16]+a[18]==195 and sum(a[16:20])==551
            assert a[13]+a[15]==13338 and a[21]+a[23]==5342
        else:
            k=int(z['fold'])
            a=trial['folds'][k]
            assert int(z['option'])==trial['options'][k]
        assert all(int(z[col])==a[idx*4+j] for j,col in enumerate(('TP','FP','FN')))
        if idx<3:assert z['TN']==z['fpr']==''
        else:assert int(z['TN'])==a[idx*4+3]
        if idx==5:assert int(z['outside'])==a[-1]
        else:assert not z['outside']
        decision=merit(a)
        assert str(decision[1]>=0)==z['D']
        assert str(decision[9]>=0)==z['M1_M6']
print('Every reported counter, mask, threshold and denominator matched the recorded fold totals.')
