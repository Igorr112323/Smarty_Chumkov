"""Check recorded XG metrics and choices only. No training data, model execution or network."""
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
assert start['registration']==sha('registration.json') and start['parameters']['grid_n']==reg['grid']==2550
assert reg['utc']<start['utc']<receipt['utc']<lock['utc']<results['utc']
assert receipt['masks']==sha('synthetic.json')
assert receipt['isolation']==sha('isolation.json')
isolation=read('isolation.json')
assert isolation['intersections']==isolation['over_limits']==0 and isolation['components']==533
assert isolation['pairs']==551 and isolation['spans']==213 and isolation['positive']==195
assert read('synthetic.json')['sequences']==363 and read('synthetic.json')['violations']==0
menu=read('menu.json')
assert menu['by_style']==510 and len(menu['menu'])==2550
assert menu['styles']==['joint','uniform','unpaired','no_long','control']
assert digest(menu['menu'])==start['parameters']['grid']
for label,option in lock['definitions'].items():assert option==menu['menu'][int(label)]
assert all(sha(name)==h for name,h in start['scripts'].items())
across=[]
for scheme in ('v7','gkf'):
    fn=f'grid/{scheme}-C.json'
    assert sha(fn)==receipt['grid'][scheme]
    grid=read(fn)
    assert len(grid)==5 and all(len(row)==2550 for row in grid)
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
print('Selections checked against all 25,500 calibration matrices')
print('Variants, nested choices, exported table rows, exact ratios:',lock['chosen'],20,len(raw),n)
print('SHA',sha('plan.md'),sha('lock.json'),sha('counts.csv'),sha('results.json'))


assert lock['modes']=={key:510*k+winner(joined[510*k:510*(k+1)],'M') for k,key in enumerate(menu['styles'])}
assert set(lock['frozen'])==set(m for m in list(lock['chosen'].values())+list(lock['modes'].values()) if m is not None)
for scope,items in results['metrics'].items():
    scheme,part=scope.split('.')
    assert len(items)==len(lock['frozen'])+2
    for label,item in items.items():
        expect=lock['nested'][label.split('_')[1]][scheme] if label.startswith('nested') else [int(label)]*5
        assert item['options']==expect
        assert item['masks']['rows']==551 and item['masks']['violations']==0
        assert len(item['fold_masks'])==5
        for member in ('rows','with_strong','with_clean','ordinary_only','mixed','violations'):
            assert item['masks'][member]==sum(f[member] for f in item['fold_masks'])
        for cls in ('clean','strong','ordinary'):
            assert item['masks']['units'][cls]==sum(f['units'][cls] for f in item['fold_masks'])
        assert item['passed_folds']==sum(merit(f)[1]>=0 for f in item['folds'])
        assert all(len(f)==25 for f in item['folds'])
full=read('full.json')
assert len(receipt['fits'])==10 and full['repeat'] and full['complete_train']
fitted={**receipt['fits'],'full':full['fit']}
steps=0
errors=[]
for name,row in fitted.items():
    assert row['repeat_exact'] and row==read('proof/'+name+'.json')
    model=read('models/'+name+'.json')
    assert digest(model)==row['sha'] and row['file']==name+'.json'
    assert digest(model['theta'])==row['theta'] and model['schema']=='xg64.1'
    experiment=row['policy']
    assert experiment['training']==row['n'] and experiment['scales']==digest(model['scales'])
    assert experiment['rounding']['heads_checked']==25
    assert all(a<b for a,b in zip(experiment['rounding']['max_error'],experiment['rounding']['limits']))
    assert len(experiment['details'])==len(model['heads'])==25
    if name=='full':assert row['n']==551
    else:
        fold=isolation['folds'][name]
        assert row['n']==fold['A']['rows'] and row['indices']==fold['A']['indices']
        assert sum(p['rows'] for p in fold.values())==551 and sum(p['components'] for p in fold.values())==533
    for key,entry in experiment['details'].items():
        assert entry['sha']==digest(model['heads'][key]) and entry['style']==menu['styles'][int(key)//5]
        if int(key)%5==4:assert entry['mean'] and entry['alpha']==.5
        else:
            assert entry['ok'] and entry['iterations']<=400
            assert len(entry['gradient_errors'])==2 and max(entry['gradient_errors'])<2e-6
            errors.extend(entry['gradient_errors'])
            steps+=1
assert steps==220 and len(errors)==440
print('Repeated policy fits, unique objectives, gradient checks and max error:',2*steps,steps,len(errors),max(errors))
assert results['utc']<full['utc']
for k,item in full['models'].items():
    assert item['sha']==sha('models/'+k+'.json')
    assert item['recipe']==read('menu.json')['menu'][item['index']]
    assert item['index'] in lock['frozen']
    model=read('models/'+k+'.json')
    assert digest(model['scales'])==item['scales'] and model['recipe']==item['recipe']
    assert set(model['heads'])=={str(item['recipe'][0])}
    assert digest(model['heads'])==item['numerical'] and digest(model['theta'])==item['theta']
    assert item['runtime']==sha('xg64.py') and len(model['heads'])==1
assert len(full['models'])==len(lock['frozen'])
assert full['lock']==sha('lock.json') and full['results']==sha('results.json')
record=read('complete.json')
assert record['models']==sha('full.json') and record['results']==sha('results.json')
assert record['cross_version'] and set(record['standard_library'])=={'3.10.11','3.12.14'}
assert not record['held_access'] and not record['val_access'] and record['splits']==['train']
assert record['start']==sha('start.json') and len({u['coordinates'] for u in record['standard_library'].values()})==1
for version,details in record['standard_library'].items():
    assert details==read('standalone-'+version+'.json') and details['runtime']==sha('xg64.py')
    for scope,variants in details['results'].items():
        for key,y in variants.items():
            assert y['matched']==551 and y['sha']==results['metrics'][scope][key]['coords']
    assert details['public_calls']==551*4
    assert details['equal']==details['tested']==551*4*(len(lock['frozen'])+2)
print('Ratios, CSV records, shared and public checks both versions:',n,len(raw),
       sum(r['equal'] for r in record['standard_library'].values()),
       sum(r['public_calls'] for r in record['standard_library'].values()))
for filename in ('start.json','training.json','full.json','complete.json','xg64.py'):
    print(filename,sha(filename))
for report,records in [(results,raw)]:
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
