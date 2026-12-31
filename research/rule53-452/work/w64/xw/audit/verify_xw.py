"""Confirm XW arithmetic and registrations from local numerical evidence only.

No text inputs, model inference, fitting, new decisions, NumPy or network.
Recomputes exact rational rankings exhaustively to check flow64's choices.
Outputs are deterministic and cannot replace an existing, different file.
"""
import sys,hashlib,json,array,csv,io,itertools,math
from fractions import Fraction as F
from pathlib import Path
if not __debug__:raise RuntimeError('Assertions required')
A=Path(__file__).resolve().parent
D=A.parent
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xw') and A==D/'audit'
def canonical(x):
    return json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':'),sort_keys=True).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def sha(path):return hashlib.sha256((D/path).read_bytes()).hexdigest()
def read(path):return json.loads((D/path).read_bytes())
def save(name,payload):
    path=A/name
    assert path.parent==A and path==path.resolve()
    if not path.exists():
        with path.open('xb') as f:assert f.write(payload)==len(payload)
    assert path.read_bytes()==payload
    return hashlib.sha256(payload).hexdigest()

def ratio(n,d):return F(n,d) if d else F(0)
def measures(row):
    t,p,m,n=row
    return ratio(t,t+p),ratio(t,t+m),ratio(2*t,2*t+p+m),ratio(p,p+n) if n is not None else None
def score(v):
    def f(offset):
        t,p,m=v[offset:offset+3]
        return ratio(2*t,2*t+p+m)
    def q(offset):return ratio(v[offset+1],v[offset+1]+v[offset+3])
    return f(0),f(12),f(16),q(12),q(16),q(20),f(8),f(4)

HALF=F(1,2);MAX_FPR=F(2,5)
D_LIMIT=(HALF,HALF,HALF,MAX_FPR,MAX_FPR,MAX_FPR)
M_LIMIT=(F(11,20),F(29,50),F(13,20),F(7,20),F(3,10),F(1,5))
def gaps(z):
    core=z[:6]
    target=(z[6],*z[1:6])
    def margin(actual,threshold):
        return tuple((p-t if j<3 else t-p) for j,(p,t) in enumerate(zip(actual,threshold)))
    return margin(core,D_LIMIT),margin(target,M_LIMIT)
def profile(v):
    z=score(v)
    f,g,h,q,r,s,j,b=z
    d,m=gaps(z)
    def lack(vec):return sum((x for x in vec if x<0),F())
    return lack(d),min(d),3*f+4*g+h+2*j+b-q-r,j,b,h,-q,-r,lack(m),min(m)
def ranking(a,which):
    return tuple(a[k] for k in {'S':(0,1,2,3,4,5,6,7),'M':(0,8,9,2,1),'W':(0,2,1,3,6,7)}[which])
def menu():
    return list(itertools.product((12,15),range(22),[x/100. for x in range(62,79)],range(12)))

def verify_calibration(lock):
    assert sys.byteorder=='little' and array.array('i').itemsize==4
    n=8976
    grid={}
    for s in ('v7','gkf'):
        raw=(D/'local'/('C_'+s+'.i4')).read_bytes()
        a=array.array('i');a.frombytes(raw)
        assert len(a)==5*n*25 and min(a)>=0
        grid[s]=a
    def vector(s,k,i):
        start=(k*n+i)*25
        return tuple(grid[s][start:start+25])
    def summarize(s,i):
        return tuple(map(sum,zip(*(vector(s,k,i) for k in range(5)))))
    unique=0
    for s in grid:
        for k in range(5):
            cache={}
            decisions=[]
            for i in range(n):
                v=vector(s,k,i)[:24]
                if v not in cache:cache[v]=profile(v)
                decisions.append(cache[v])
            unique+=len(cache)
            for key in ('M','S'):
                chosen=max(range(n),key=lambda j:ranking(decisions[j],key))
                assert chosen==lock['nested'][key][s][k],(s,k,key,chosen)
    profiles=[]
    pool={}
    for i in range(n):
        row=[]
        for s in grid:
            v=summarize(s,i)
            if i in lock['frozen']:assert list(v)==lock['C'][s][str(i)]
            code=v[:24]
            if code not in pool:pool[code]=profile(code)
            row.append(pool[code])
        profiles.append(tuple(min(x,y) for x,y in zip(*row)))
    unique+=len(pool)
    def choose(indices,strategy='M'):
        return max(indices,key=lambda i:ranking(profiles[i],strategy),default=None)
    for key in ('M','S','W'):
        assert choose(range(n),key)==lock['chosen'][key]
    conservative=[i for i,p in enumerate(profiles) if p[6]>=-M_LIMIT[3] and p[7]>=-M_LIMIT[4]]
    assert choose(conservative,'S')==lock['chosen']['filtered']
    options=menu()
    expected={'XM-3127':97,'XP-2982':98,'XM-3860':4572}
    def group(test):
        return choose(i for i,(_,a,c,b) in enumerate(options) if test((a+2)//3,b))
    for j,name in enumerate(('A','B','J','H','pooled','consensus','direct'),1):
        expected[name]=group(lambda a,b:a==j)
    expected['gate_only']=group(lambda a,b:a>0 and b<4)
    expected['width_only']=group(lambda a,b:a==0 and b in (4,5))
    expected['tilt_only']=group(lambda a,b:a==0 and b in (6,7))
    expected['width_and_tilt']=group(lambda a,b:a==0 and b>=8)
    expected['new_gate_and_boundary']=group(lambda a,b:a>0 and b>=4)
    responses=[i for i,p in enumerate(profiles) if p[5]>=M_LIMIT[2] and p[7]>=-M_LIMIT[4]]
    if responses:expected['M3_M5']=choose(responses)
    assert expected==lock['diagnostics']
    return dict(grid_rows=10*n,aggregate_rows=n,unique_vectors_per_panel_then_global=unique,
                eligible_filtered=len(conservative),eligible_M3_M5=len(responses),fixed=4,nested=20,
                diagnostic=len(expected),exact_ranking=True)

def verify_receipts():
    start=read('start.json');reg=read('registration.json');finish=read('complete.json')
    freeze=read('lock.json');full=read('full.json')
    assert start['plan']==reg['plan']==sha('plan.md')=='919ad135419217bc67a5d2dcbbaf79fbd906cfca86dce442943668b4cafc47ae'
    assert start['registration']==sha('registration.json')=='e1a33d3e27e9bfba63a96d942f5d00f4fe28bd4b3f1e8877400011d928e9f8c9'
    for tag,file in {'base':'plan.md','review':'review/plan.md','registration':'registration.json',
                     'flow':'flow64.py','loader':'data64.py'}.items():
        assert reg[tag]==sha(D.parent/file)
    for file,h in start['inputs'].items():assert sha(D.parent/file)==h
    train=read('training.json')
    assert train['start']==freeze['start']==finish['start']==sha('start.json')
    assert train['isolation']==finish['isolation']==sha('isolation.json')
    assert train['core']==551 and train['groups']==533 and train['tokens']==20836
    iso=read('isolation.json')
    assert iso['intersections']==iso['over_limits']==0 and len(iso['folds'])==10
    assert start['count']==len(menu())==8976
    assert start['menu']==sha('menu.json') and canonical(menu())==canonical(read('menu.json')['menu'])
    assert freeze['training']==sha('training.json') and full['lock']==sha('lock.json')
    assert finish['results']==full['results']==sha('results.json') and full['counts']==sha('counts.csv')
    assert finish['models']==sha('full.json') and finish['controls']==sha('controls.json')
    assert finish['exports']==full['export_manifest']==sha('exports.json')
    assert finish['active']==sha('active/folds.json') and finish['capacity']==sha('capacity.json')
    assert finish['cross_version'] and finish['splits']==['train'] and not finish['val_access'] and not finish['held_access']
    assert read('capacity.json')['lock']==sha('lock.json')
    refs=read('controls.json')
    assert refs['count']==6612 and refs['all_coordinates'] and refs['fold_counts']
    assert refs['results']==sha('results.json')
    for name,fprint in refs['complete'].items():assert sha(D.parent/name/'complete.json')==fprint
    assert len(train['folds'])==10 and set(train['folds'])==set(iso['folds'])
    fullfit={**train['folds'],'full':full['complete_train']}
    max_gradient=max_replay=0.
    for tag,fit in fullfit.items():
        assert fit==read('proof/'+tag+'.json')
        path='models/'+tag+'.json'
        assert fit['twice'] and fit['sha256']==sha(path)
        model=read(path);details=fit['details']
        assert digest(model)==details['full_digest']
        assert digest(model['laws'])==details['laws']['hash'] and digest(model['xw'])==details['xw']['weights']
        for name in ('xm','xp'):
            archive=D.parent/name
            prior=read(archive/'full.json')['complete_train'] if tag=='full' else read(archive/'training.json')['folds'][tag]
            fields=('theta','conditional','whole','heads','hist')+(('forest',) if name=='xp' else ())
            old={field:model[field] for field in fields}
            assert hashlib.sha256(canonical(old)+b'\n').hexdigest()==prior['sha256']==details[name]
            assert prior['fit_rows']==fit['fit_rows']
        if tag!='full':
            assert iso['folds'][tag]['A']['indices']==fit['fit_rows']
        assert len(details['first_level'])==(5 if tag=='full' else 3)
        for entry in details['first_level']:
            assert entry['overlap']==0 and entry['inside']==entry['parent']['laws']['rows']
            assert all(layer['overlap']==0 for layer in entry['parent']['inner'])
        for head,info in details['xw']['models'].items():
            assert digest(model['xw'][head])==info['weights'] and info['success']
            max_gradient=max(max_gradient,*info['finite_difference'])
            max_replay=max(max_replay,info['replay'])
    assert max_gradient<1.e-5 and max_replay<1.e-9
    metadata=read('exports.json')
    assert set(full['models'])==set(metadata)=={'XW-'+str(i) for i in freeze['frozen']}
    for name,h in full['models'].items():
        path='models/'+name+'.json'
        model=read(path)
        assert sha(path)==h==metadata[name]['sha256']
        assert digest({k:v for k,v in model.items() if k not in ('schema','recipe')})==metadata[name]['active']
        assert (D/path).stat().st_size==metadata[name]['bytes']
        assert metadata[name]['eligible']==(metadata[name]['index'] in freeze['eligible'])
    obs=[]
    for ver in ('3.10.11','3.12.14'):
        record=read('standalone-'+ver+'.json')
        assert record==finish['standard_library'][ver]
        assert record['direct']==record['feature_calls']==2204 and record['tokens']==83344
        assert record['active_models']==record['tested']==record['equal']==2204*(len(freeze['frozen'])+2)
        assert record['full_active_models']==551*len(freeze['frozen']) and record['isolated']
        obs.append(tuple(record[x] for x in ('coordinates','numeric_channels','numerical_features')))
    assert obs[0]==obs[1]
    return dict(retrained_twice=len(fullfit),verified_baseline_models=len(fullfit)*2,max_fd_error=max_gradient,
                max_scalar_error=max_replay,controls=refs['count'],exported=len(metadata),abi_parity=True,
                start=sha('start.json'),frozen=sha('lock.json'),complete=sha('complete.json'))

def verify_metrics(lock):
    report=read('results.json')
    assert report['local_coords']==sha('local/coords.json') and report['lock']==sha('lock.json')
    levels=report['levels']
    assert levels==['coverage','one','iou','tokens','answers','audit']
    source={}
    with (D/'counts.csv').open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            key=row['scheme']+'.'+row['part'],row['method'][3:],row['fold'],row['level']
            assert key not in source and row['method'].startswith('XW-')
            source[key]=row
    result=io.StringIO(newline='')
    fields='method scope fold criterion level quantity TP FP FN TN outside rule threshold actual margin deficit passed'.split()
    out=csv.DictWriter(result,fieldnames=fields,lineterminator='\n');out.writeheader()
    nd=0;ne=0
    for scope,runs in report['metrics'].items():
        assert set(runs)==set(map(str,lock['frozen']))|{'nested_M','nested_S'}
        for label,stats in runs.items():
            assert len(stats['folds'])==5 and list(map(sum,zip(*stats['folds'])))==stats['total']
            passes=0
            for k,v in list(enumerate(stats['folds']))+[('micro',stats['total'])]:
                assert len(v)==25 and all(type(t)==int and t>=0 for t in v)
                if k=='micro':
                    assert all(v[j]+v[j+2]==213 for j in (0,4,8))
                    assert v[12]+v[14]==7498 and v[13]+v[15]==13338
                    assert v[16]+v[18]==195 and v[17]+v[19]==356
                    assert v[20]+v[22]==412 and v[21]+v[23]==5342
                z=score(v);d,m=gaps(z)
                d1=min(d[1:])>=0 and z[7]>=HALF
                diou=min(d[1:])>=0 and z[6]>=HALF
                if k!='micro' and min(d)>=0:passes+=1
                for j,level in enumerate(levels):
                    row=source.pop((scope,label,str(k),level))
                    t,p,l,n=v[j*4:j*4+4]
                    counters=(t,p,l,n if j>=3 else None)
                    def show(x):return '' if x is None else str(x)
                    assert [row[a] for a in ('TP','FP','FN','TN')]==list(map(show,counters))
                    assert [row[a] for a in ('precision','recall','f1','fpr')]==list(map(show,measures(counters)))
                    assert row['outside']==(str(v[24]) if j==5 else '')
                    assert row['pass_D']==str(min(d)>=0) and row['pass_M1_M6']==str(min(m)>=0)
                    assert row['min_gap_D']==str(min(d)) and row['min_gap_M']==str(min(m))
                    assert row['pass_if_one']==str(d1) and row['pass_if_iou']==str(diou)
                    ne+=1
                for letter,req,limits,index in [('D',d,D_LIMIT,(0,3,4,3,4,5)),('M',m,M_LIMIT,(2,3,4,3,4,5))]:
                    for j,(margin,threshold,ix) in enumerate(zip(req,limits,index)):
                        t,p,l,n=v[ix*4:ix*4+4]
                        rate=j>=3
                        actual=ratio(p,p+n) if rate else ratio(2*t,2*t+p+l)
                        assert margin==(threshold-actual if rate else actual-threshold)
                        out.writerow(dict(method='XW-'+label,scope=scope,fold=k,criterion=letter+str(j+1),
                            level=levels[ix],quantity='FPR' if rate else 'F1',TP=t,FP=p,FN=l,TN=n if ix>=3 else '',
                            outside=v[24] if ix==5 else '',rule='<=' if rate else '>=',threshold=threshold,
                            actual=actual,margin=margin,deficit=max(-margin,F()),passed=margin>=0))
                        nd+=1
            assert passes==stats['passed_folds']
    assert not source
    return dict(metric_rows=ne,criterion_rows=nd,fraction_comparison=True,counts=sha('counts.csv'),
        margins=save('margins.csv',result.getvalue().encode('utf-8-sig')))

def main():
    lock=read('lock.json')
    receipts=verify_receipts()
    calibration=verify_calibration(lock)
    metrics=verify_metrics(lock)
    result=dict(receipts=receipts,calibration=calibration,metrics=metrics,audit_code=sha(Path(__file__)))
    h=save('verified.json',canonical(result)+b'\n')
    print('XW independent verification',h)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
