"""Confirm XZ arithmetic and registrations from local numerical evidence only.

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
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xz') and A==D/'audit'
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
    base=[(-1,j,0,0,0,0,int(j in (3,5))) for j in range(6)]
    return base+list(itertools.product(range(5),range(3),range(6),range(5),range(3),range(3),range(2)))

def verify_calibration(lock):
    assert sys.byteorder=='little' and array.array('i').itemsize==4
    n=8106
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
            for j in range(2,n,2):
                assert vector(s,k,j)[16:20]==vector(s,k,j+1)[16:20]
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
    expected={'XM-3127':0,'XM-3860':1,'XP-2982':2,'XX-1208':3,'XW-3974':4,
              'XW_XX':5,'speed':options.index((2,1,2,3,0,1,1))}
    def group(test):
        return choose(i for i,r in enumerate(options) if i>=6 and test(r))
    for k in range(5):expected['model_'+str(k)]=group(lambda r:r[0]==k)
    for j,key in enumerate(('both','only_on','only_off')):
        expected[key]=group(lambda r:r[4]==j)
    expected['answer_gain']=group(lambda r:r[3]==0)
    expected['guarded']=group(lambda r:r[3]!=0)
    expected['xp_new']=group(lambda r:r[-1]==0)
    expected['xx_new']=group(lambda r:r[-1]==1)
    official=choose(range(n))
    if official>=2:expected['partner_M']=official^1
    allowed=[i for i,p in enumerate(profiles) if p[7]>=-M_LIMIT[4]]
    responses=[i for i in allowed if profiles[i][5]>=M_LIMIT[2]]
    if responses:expected['M3_M5']=choose(responses)
    if allowed:
        peak=max(profiles[i][5] for i in allowed)
        index=choose(i for i in allowed if profiles[i][5]==peak)
        expected['answer_max']=index
        if index>=2:expected['partner_answer_max']=index^1
    assert expected==lock['diagnostics']
    return dict(grid_rows=10*n,aggregate_rows=n,unique_vectors_per_panel_then_global=unique,
                eligible_filtered=len(conservative),eligible_M3_M5=len(responses),eligible_M5=len(allowed),
                min_F1_answers_max_under_M5=str(peak) if allowed else None,
                pairs_equal=10*(n//2-1),fixed=4,nested=20,diagnostic=len(expected),exact_ranking=True)

def verify_receipts():
    start=read('start.json');reg=read('registration.json');finish=read('complete.json')
    freeze=read('lock.json');full=read('full.json')
    assert start['plan']==reg['plan']==sha('plan.md')=='56a445cabc5405e2aca65360ae0de2b48ec2150ad7566190e1c93434d9107b67'
    assert start['registration']==sha('registration.json')=='a28389b4c15838139a9c5fa40bdfc60d4bc0b95d3d7b9cf004255168aa0fb150'
    for tag,file in {'base':'plan.md','review':'review/plan.md','registration':'registration.json',
                     'flow':'flow64.py','loader':'data64.py','xx_plan':'xx/plan.md',
                     'xx_complete':'xx/complete.json','xw_complete':'xw/complete.json'}.items():
        assert reg[tag]==sha(D.parent/file)
    for file,h in start['inputs'].items():assert sha(D.parent/file)==h
    train=read('training.json')
    assert train['start']==freeze['start']==finish['start']==sha('start.json')
    assert train['isolation']==finish['isolation']==sha('isolation.json')
    assert train['core']==551 and train['groups']==533 and train['tokens']==20836
    iso=read('isolation.json')
    assert iso['intersections']==iso['over_limits']==0 and len(iso['folds'])==10
    assert start['count']==len(menu())==8106
    assert start['menu']==sha('menu.json') and canonical(menu())==canonical(read('menu.json')['menu'])
    assert freeze['training']==sha('training.json') and full['lock']==sha('lock.json')
    assert finish['results']==full['results']==sha('results.json') and full['counts']==sha('counts.csv')
    assert finish['models']==sha('full.json') and finish['controls']==sha('controls.json')
    assert finish['exports']==full['export_manifest']==sha('exports.json')
    assert finish['active']==sha('active/folds.json')
    assert finish['changes']==full['changes']==sha('changes.json')
    assert finish['auxiliary']==train['auxiliary']==sha('auxiliary.json')
    aux=read('auxiliary.json')
    old_aux=read(D.parent/'xx/isolation.json')
    assert aux['start']==sha('start.json')
    assert {k:v for k,v in aux.items() if k!='start'}=={k:v for k,v in old_aux.items() if k!='start'}
    assert aux['fit_full_aux']==395 and aux['v19_used']==0 and aux['verified_documents']
    assert finish['cross_version'] and finish['splits']==['train'] and not finish['val_access'] and not finish['held_access']
    assert read('changes.json')['lock']==sha('lock.json')
    refs=read('controls.json')
    assert refs['count']==11020 and refs['all_coordinates'] and refs['fold_counts']
    assert refs['results']==sha('results.json')
    for name,fprint in refs['complete'].items():assert sha(D.parent/name/'complete.json')==fprint
    assert len(train['folds'])==10 and set(train['folds'])==set(iso['folds'])
    fullfit={**train['folds'],'full':full['complete_train']}
    max_error=max_replay=0.
    switch_inputs=xx_sub=xx_deep=0
    for tag,fit in fullfit.items():
        assert fit==read('proof/'+tag+'.json')
        path='models/'+tag+'.json'
        assert fit['twice'] and fit['sha256']==sha(path)
        model=read(path);details=fit['details']
        assert digest(model)==details['full_digest']
        assert digest(model['law'])==details['law']['hash'] and digest(model['xz'])==details['xz']['weights']
        for name in ('xm','xp','xx'):
            archive=D.parent/name
            prior=read(archive/'full.json')['complete_train'] if tag=='full' else read(archive/'training.json')['folds'][tag]
            fields=('theta','conditional','whole','heads','hist')+(('forest',) if name!='xm' else ())+(('locator',) if name=='xx' else ())
            old={field:model[field] for field in fields}
            assert hashlib.sha256(canonical(old)+b'\n').hexdigest()==prior['sha256']==details[name]
            assert prior['fit_rows']==fit['fit_rows']
        if tag!='full':
            assert iso['folds'][tag]['A']['indices']==fit['fit_rows']
            expected=aux['schemes'][tag[:-1]][int(tag[-1])]
            assert details['localization']['ranks']['allowed']==expected['aux']
            assert details['localization']['ranks']['kept']==expected['ids']
        else:
            assert details['localization']['ranks']['allowed']==395
        reference=read(D.parent/'xw/full.json')['complete_train'] if tag=='full' else read(D.parent/'xw/training.json')['folds'][tag]
        assert details['law']==reference['details']['laws']['tasks']['E']
        assert details['localization']['models']==digest(model['locator'])
        assert details['localization']['ranks']['v19_used']==0
        assert details['localization']['ranks']['intersection']==0
        assert fit['n']==details['xz']['total']==details['xz']['switchable']+details['xz']['blocked']
        assert len(details['first_level'])==(5 if tag=='full' else 3)
        for entry in details['first_level']:
            p=entry['parent']
            loc=p['auxiliary'];log=loc['ranks']
            assert p['unchanged_labels'] and p['compared']==entry['held']
            assert entry['overlap']==0 and entry['inside']==log['ids']==p['indices']
            assert all(layer['overlap']==0 for layer in p['inner'])
            assert log['v19_used']==log['intersection']==0
            old=next(r for r in reference['details']['first_level'] if r['part']==entry['part'])
            assert p['law']==old['parent']['laws']['tasks']['E']
            assert p['width']==old['parent']['width'] and entry['excluded']==old['excluded']
            switch_inputs+=p['compared']
            xx_sub+=1
            for inner in loc['inner']:
                further=inner['rank']
                assert further['core_n']+inner['excluded_n']==log['core_n']
                assert further['intersection']==further['v19_used']==0
                assert further['allowed']<=log['allowed']
                xx_deep+=1
        for j,info in enumerate(details['xz']['heads']):
            assert digest(model['xz'][j])==info['weights']
            assert info['rows']==info['on']+info['off']==details['xz']['switchable']
            assert info['index']==j and info['columns']==[22,52,66,52,14][j]
            assert all(v<=u+1.e-10 for v,u in zip(info['final'],info['initial']))
            max_error=max(max_error,info['residual'])
            max_replay=max(max_replay,info['replay'])
    assert xx_sub==35 and xx_deep==80 and switch_inputs==3857
    assert max_error<1.e-8 and max_replay<1.e-8
    metadata=read('exports.json')
    assert set(full['models'])==set(metadata)=={'XZ-'+str(i) for i in freeze['frozen']}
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
    return dict(retrained_twice=len(fullfit),verified_baseline_models=len(fullfit)*3,max_residual=max_error,
                separately_verified_E=len(fullfit),inner_pairs=switch_inputs,inner_xx=xx_sub,deep_xx=xx_deep,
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
            assert key not in source and row['method'].startswith('XZ-')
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
                        out.writerow(dict(method='XZ-'+label,scope=scope,fold=k,criterion=letter+str(j+1),
                            level=levels[ix],quantity='FPR' if rate else 'F1',TP=t,FP=p,FN=l,TN=n if ix>=3 else '',
                            outside=v[24] if ix==5 else '',rule='<=' if rate else '>=',threshold=threshold,
                            actual=actual,margin=margin,deficit=max(-margin,F()),passed=margin>=0))
                        nd+=1
            assert passes==stats['passed_folds']
    assert not source
    return dict(metric_rows=ne,criterion_rows=nd,fraction_comparison=True,counts=sha('counts.csv'),
        margins=save('margins.csv',result.getvalue().encode('utf-8-sig')))

def verify_changes():
    lock=read('lock.json')
    rep=read('results.json')
    log=read('changes.json')
    assert log['results']==sha('results.json') and log['lock']==sha('lock.json')
    observations=0;folds=0
    options=menu()
    for panel,rows in log['summaries'].items():
        scheme=panel.split('.')[0]
        assert set(rows)==set(rep['metrics'][panel])
        for key,item in rows.items():
            found=rep['metrics'][panel][key]
            assert len(item['folds'])==5
            expected={t:sum(r[t] for r in item['folds']) for t in item['micro']}
            assert expected==item['micro'] and sum(expected.values())==551
            for k,row in enumerate(item['folds']):
                idx=lock['nested'][key[-1]][scheme][k] if key.startswith('nested') else int(key)
                rule=options[idx]
                baseline=idx if idx<6 else 2+2*int(rule[0]==3)+rule[-1]
                assert baseline==item['anchors'][k]
                t,p,m,n=rep['metrics'][panel][str(baseline)]['folds'][k][16:20]
                assert min(row.values())>=0 and sum(row.values())==t+p+m+n
                assert row['corrected_fn']<=m and row['corrected_fp']<=p and row['new_fp']<=n and row['new_fn']<=t
                u=row['corrected_fn']-row['new_fn']
                v=row['new_fp']-row['corrected_fp']
                assert [t+u,p+v,m-u,n-v]==found['folds'][k][16:20]
                if idx<6:assert row['same']==sum(row.values())
                if idx>=6 and rule[4]==1:assert row['corrected_fp']==row['new_fn']==0
                if idx>=6 and rule[4]==2:assert row['corrected_fn']==row['new_fp']==0
                observations+=sum(row.values());folds+=1
    return dict(records=observations,folds=folds,digest=sha('changes.json'))

def verify_timing():
    out={}
    for version in ('3.10.11','3.12.14'):
        path='timing-'+version+'.json'
        obs=read(path)
        assert obs['complete']==sha('complete.json') and obs['version']==version
        assert obs['chars']==[1000,1000] and obs['source']==sha('timing_xz.py')
        assert [x['label'] for x in obs['measurements']]==['XP','XX','M','preassigned']
        expected=[2,3,read('lock.json')['chosen']['M'],read('start.json')['definition']['speed']]
        assert [x['index'] for x in obs['measurements']]==expected
        for entry in obs['measurements']:
            t=sorted(entry['raw_ns'])
            assert entry['sha256']==sha('models/XZ-'+str(entry['index'])+'.json')
            assert entry['first_after_load_ns']>0 and entry['warmup']==5 and len(t)==entry['count']==31
            assert t[0]==entry['min_ns'] and t[15]==entry['median_ns'] and t[-1]==entry['max_ns']
            assert sum(t)==entry['sum_ns'] and sum(x<=30000000 for x in t)==entry['within_30ms']
        out[version]=dict(file=sha(path),pair=obs['pair'],measurements=4*31)
    assert len({d['pair'] for d in out.values()})==1
    return out

def main():
    lock=read('lock.json')
    receipts=verify_receipts()
    calibration=verify_calibration(lock)
    metrics=verify_metrics(lock)
    result=dict(receipts=receipts,calibration=calibration,metrics=metrics,changes=verify_changes(),
                synthetic_timing=verify_timing(),audit_code=sha(Path(__file__)))
    h=save('verified.json',canonical(result)+b'\n')
    print('XZ independent verification',h)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
