"""Confirm XGG arithmetic and registrations from local numerical evidence only.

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
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xgg') and A==D/'audit'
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
    controls=[(-1,i,0,0,0,0,0,0) for i in range(11)]
    control_width=[(k,l,a,-1,1,2,0,1) for k,l,a in itertools.product(range(5),range(2),range(2))]
    return controls+control_width+list(itertools.product(*(range(n) for n in (5,2,2,3,4,5,3,2))))

def verify_calibration(lock):
    assert sys.byteorder=='little' and array.array('i').itemsize==4
    n=7231
    options=menu()
    assert len(options)==n==len(set(options))
    assert canonical(read('menu.json')['menu'])==canonical(options)
    for k,t in lock['definitions'].items():assert options[int(k)]==tuple(t)
    grid={}
    for s in ('v7','gkf'):
        raw=(D/'local'/('C_'+s+'.i4')).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==lock['grid'][s]
        assert raw==b''.join((D/'local'/('panel-'+s+str(k)+'.i4')).read_bytes() for k in range(5))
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
            for j in range(11,31):
                assert vector(s,k,j)[16:20]==vector(s,k,8+options[j][2])[16:20]
            for j in range(31,n,2):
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
    labels=['xz'+str(i) for i in (0,1,2,3,4,5,2901,5137)]+['xga159','xgd523','xga2281']
    expected={name:i for i,name in enumerate(labels)}
    expected['width_only']=choose(range(11,31))
    new=range(31,n)
    expected['new']=choose(new)
    for name,j,m in [('cost',0,5),('ridge',1,2),('anchor',2,2),('direction',6,3),('width',7,2)]:
        for q in range(m):expected[name+str(q)]=choose(i for i in new if options[i][j]==q)
    expected['external']=choose(i for i in new if options[i][0]>=2)
    expected['local']=choose(i for i in new if options[i][0]<2)
    def better(i,s):
        a=score(summarize(s,i))
        b=score(summarize(s,8+options[i][2]))
        return a[2]>b[2] and a[6]>b[6] and all(x<=y for x,y in zip(a[3:6],b[3:6]))
    allowed=[i for i in new if profiles[i][7]>=-F(3,10)]
    both=[i for i in allowed if profiles[i][5]>=F(13,20)]
    extra=[i for i in new if all(better(i,s) for s in grid)]
    if both:expected['M3_M5']=choose(both)
    if extra:expected['strict_answer_control']=choose(extra)
    if allowed:
        high=max(profiles[i][5] for i in allowed)
        expected['answer_max']=choose(i for i in allowed if profiles[i][5]==high)
    assert expected==lock['diagnostics'],(expected,lock['diagnostics'])
    totals=dict(target_joint=len(both),strict_and_answer_count=len(extra),under_answer_fpr=len(allowed),
                max_worst_answer_f1=str(high) if allowed else None)
    assert read('calibration.json')['diagnostics']==totals
    return dict(grid_rows=10*n,aggregate_rows=n,distinct_vectors=unique,eligible_filtered=len(conservative),
                paired_width=10*((n-31)//2+20),fixed=4,nested=20,diagnostic=len(expected),
                exact_ranking=True,**totals)

def verify_receipts():
    import zlib
    reg=read('registration.json')
    start=read('start.json');tf=read('training.json')
    freeze=read('lock.json');full=read('full.json')
    finish=read('complete.json')
    assert reg['plan']==sha('plan.md')==start['plan']=='a6261f12a2000505e7b6b89f93852da83fd17fb6413ebade09cdbb5a82923c1a'
    assert start['registration']==sha('registration.json')=='e25619378408c1ab4c567a7f1dfde72303de807e95726c76a9911be81e1f00fe'
    for key,file in {'base':'plan.md','review':'review/plan.md','qualification':'qualification/plan.md','registration':'registration.json',
                     'flow':'flow64.py','loader':'data64.py','xz':'xz/complete.json','xgd':'xgd/complete.json','xga':'xga/complete.json',
                     'xgb':'xgb/complete.json'}.items():
        assert reg[key]==sha(D.parent/file)
    for f,h in start['inputs'].items():assert sha(D.parent/f)==h
    assert sha('start.json')==tf['start']==freeze['start']==finish['start']=='953ec856b1bde66ba88ce2f2d3c95190e8e4003226c4c72016c5c1dfc3c8fb78'
    assert start['menu']==sha('menu.json') and start['count']==len(menu())==7231
    assert not start['val'] and not start['final']
    assert tf['core']==551 and tf['groups']==533 and tf['tokens']==20836
    for item in ('privileged','isolation','auxiliary'):
        assert finish[item]==tf[item]==sha(item+'.json') and read(item+'.json')['start']==sha('start.json')
    iso=read('isolation.json');aux=read('auxiliary.json')
    assert iso['intersections']==iso['over_limits']==0 and len(iso['folds'])==10
    for item in ('isolation.json','auxiliary.json'):
        prior=read(D.parent/'xz'/item)
        assert {k:v for k,v in read(item).items() if k!='start'}=={k:v for k,v in prior.items() if k!='start'}
    assert aux['fit_full_aux']==395 and aux['v19_used']==0 and aux['verified_documents']
    assert sha('training.json')==freeze['training']==read('calibration.json')['training']
    assert full['lock']==sha('lock.json') and full['training_only']
    assert finish['results']==full['results']==sha('results.json') and full['counts']==sha('counts.csv')
    assert finish['models']==sha('full.json') and finish['controls']==full['controls']==sha('controls.json')
    assert finish['exports']==full['export_manifest']==sha('exports.json') and finish['active']==sha('active/folds.json')
    assert finish['changes']==full['changes']==sha('changes.json')
    assert finish['cross_version'] and finish['splits']==['train'] and not finish['held_access'] and not finish['val_access']
    assert reg['utc'][:19]<=start['utc'][:19]<=tf['utc'][:19]<=freeze['utc'][:19]<=read('results.json')['utc'][:19]<=full['utc'][:19]<=finish['utc'][:19]
    info=read('privileged.json')
    assert info['input_only'] and not info['used_at_inference']
    for key,summary in info['summaries'].items():
        assert summary['twice'] and summary['columns']==10 and summary['input_only'] and summary['n']==551
        assert summary['dimension']=={'mnli':768,'mini':384}[key]
        prior=start['definition']['teacher'][key]
        assert not prior['serialized_to_product'] and prior['license']=='mit' and prior['receipt']==reg[key]
    controls=read('controls.json')
    assert controls['exact'] and len(controls['checks'])==12 and controls['total']==26448
    assert controls['state']==sha('lock.json') and controls['results']==sha('results.json')
    results=read('results.json')['metrics']
    for ref,item in controls['checks'].items():
        target=D.parent/item['family']/'results.json'
        assert sha(target)==item['source']
        old=read(target)['metrics']
        for side,items in results.items():
            assert old[side][str(item['index'])]==items[str(item['xgg'])]
            assert item['coords'][side]==old[side][str(item['index'])]['coords']
    assert len(tf['folds'])==10 and set(tf['folds'])==set(iso['folds'])
    old_train=read(D.parent/'xz'/'training.json')['folds']
    old_full=read(D.parent/'xz'/'full.json')['complete_train']
    fits={**tf['folds'],'full':full['complete_train']}
    max_replay=max_balance=max_gradient=max_explicit=0.
    cells=omitted=excluded=0
    for tag,t in fits.items():
        old=old_full if tag=='full' else old_train[tag]
        model=read('models/'+tag+'.json')
        assert read('proof/'+tag+'.json')==t and t['twice']
        assert t['sha256']==sha('models/'+tag+'.json')
        assert t['fit_rows']==old['fit_rows'] and t['n']==old['n']
        if tag!='full':assert t['fit_rows']==iso['folds'][tag]['A']['indices']
        evidence=t['details'];a=evidence['training']
        state=model.pop('gg')
        assert hashlib.sha256(canonical(model)+b'\n').hexdigest()==evidence['backbone']==old['sha256']
        assert evidence['xz_match'] and evidence['xz_details']==digest(old['details'])
        assert evidence['filters']==old['details']['localization']['ranks']
        assert evidence['filters']['intersection']==evidence['filters']['v19_used']==0
        assert a['weights']==digest(state) and a['n']==t['n']==sum(a['classes'])
        assert a['independent'] and a['indices']==t['fit_rows']
        if tag=='full':assert sum(a['classes'][1:])==195 and a['components']==533
        max_replay=max(max_replay,a['replay'])
        for aa,bb in zip(evidence['by_group'],old['details']['first_level'],strict=True):
            assert aa['validated'] and aa['overlap']==0 and aa['part']==bb['part']
            assert aa['excluded']==bb['excluded'] and aa['inside']==bb['inside'] and aa['xp_inner']==bb['parent']['sha']
            assert aa['rows']==bb['held']
            omitted+=aa['rows']
        center,scale,net=state
        assert len(center)==len(scale)==32 and min(scale)>=128 and len(net)==10
        for j,task in enumerate(('E','W','L')):
            new=a['objectives'][task]
            assert new['negative']==a['classes'][0] and new['positive']==[sum(a['classes'][1:]),*a['classes'][1:]][j]
            assert len(new['branches'])==10
            for k,z in enumerate(new['branches']):
                assert z['k']==k//2 and z['lam']==[4.,24.][k%2]
                assert z['weight']==digest(net[k][j]) and len(net[k][j])==32
                p=z['balances'];s=z['solver']
                assert p['connections']+p['excluded']==new['negative']*new['positive']
                assert s['initial']+1e-10>=s['final'] and s['final']>=0.
                max_balance=max(max_balance,p['error']);max_gradient=max(max_gradient,s['gradient'])
                max_explicit=max(max_explicit,s['independent'])
                excluded+=p['excluded'];cells+=1
    assert cells==330 and omitted==3857
    assert max_balance<1e-9 and max_gradient<1e-7 and max_explicit<1e-9 and max_replay<1e-9
    exports=read('exports.json')
    active=read('active/folds.json')
    assert active['lock']==sha('lock.json') and active['variant']==freeze['chosen']['M']
    assert set(full['models'])==set(exports)=={'XGG-'+str(i) for i in freeze['frozen']}
    def check_active(m,stored,j):
        item=menu()[j]
        assert stored['schema']=='xgg64.1' and tuple(stored['recipe'])==item
        assert not {'teacher','gg','dictionary','law_bank'}&stored.keys()
        assert stored['theta']==m['theta'] and stored['conditional']==m['conditional']
        if j>=11:
            mu,scale,weights=m['gg']
            e,w,l=weights[2*item[0]+item[1]]
            assert stored['projection']==[mu,scale,e,[a-b for a,b in zip(w,l)]]
            assert (item[2]==1)==('switch' in stored)
            if item[2]:assert stored['switch']==m['xz'][1]
        else:assert 'projection' not in stored
    all_weights=read('models/full.json')
    for name,h in full['models'].items():
        path='models/'+name+'.json'
        item=exports[name]
        data=(D/path).read_bytes()
        projection=read(path)
        check_active(all_weights,projection,item['index'])
        assert item['eligible']==(item['index'] in freeze['eligible'])
        assert item['bytes']==len(data) and item['zlib9']==len(zlib.compress(data,9))
        assert h==sha(path)==item['sha256']
        assert item['active']==digest({k:v for k,v in projection.items() if k not in ('schema','recipe')})
        assert item['theta']==digest(projection['theta'])
        if 'projection' in projection:
            assert item['projection']==digest(projection['projection']) and item['student_bytes']==len(canonical(projection['projection']))
    for tag,h in active['files'].items():
        assert h==sha('active/'+tag+'.json')
        check_active(read('models/'+tag+'.json'),read('active/'+tag+'.json'),active['variant'])
    obs=[]
    for ver in ('3.10.11','3.12.14'):
        record=read('standalone-'+ver+'.json')
        assert record==finish['standard_library'][ver]
        assert record['direct']==record['feature_calls']==2204 and record['tokens']==83344
        assert record['active_models']==record['tested']==record['equal']==2204*(len(freeze['frozen'])+2)
        assert record['full_active_models']==551*len(freeze['frozen']) and record['isolated']
        assert record['runtime']==sha('core/spanver/xgg64.py') and record['final_training_parity']==551
        obs.append(tuple(record[x] for x in ('coordinates','numeric_channels','numerical_features')))
    assert obs[0]==obs[1]
    return dict(double_fit=len(fits),repeated_inputs=omitted,priors_identical=True,
                solver_checks=cells,marginal=max_balance,gradient=max_gradient,explicit=max_explicit,
                replay=max_replay,same_component_exclusions_with_repetitions=excluded,controls=controls['total'],
                exported=len(exports),abi_parity=True,tested_per_abi=record['tested'],full_per_abi=record['full_active_models'],
                start=sha('start.json'),frozen=sha('lock.json'),complete=sha('complete.json'))

def verify_metrics(lock):
    report=read('results.json')
    assert report['local_coords']==sha('local/coords.json') and report['lock']==sha('lock.json')
    levels=report['levels']
    assert levels==['coverage','one','iou','tokens','answers','audit']
    source={}
    with (D/'counts.csv').open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            key=row['scheme']+'.'+row['part'],row['method'][4:],row['fold'],row['level']
            assert key not in source and row['method'].startswith('XGG-')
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
                        out.writerow(dict(method='XGG-'+label,scope=scope,fold=k,criterion=letter+str(j+1),
                            level=levels[ix],quantity='FPR' if rate else 'F1',TP=t,FP=p,FN=l,TN=n if ix>=3 else '',
                            outside=v[24] if ix==5 else '',rule='<=' if rate else '>=',threshold=threshold,
                            actual=actual,margin=margin,deficit=max(-margin,F()),passed=margin>=0))
                        nd+=1
            assert passes==stats['passed_folds']
    assert not source
    return dict(metric_rows=ne,criterion_rows=nd,fraction_comparison=True,counts=sha('counts.csv'),
        margins=save('margins.csv',result.getvalue().encode('utf-8-sig')))


def verify_changes():
    lock=read('lock.json');report=read('results.json');log=read('changes.json');coords=read('local/coords.json')
    splits=read('local/fold-indices.json')['splits']
    assert log['results']==sha('results.json') and log['lock']==sha('lock.json')
    observations=0;folds=0
    options=menu()
    for panel,rows in log['summaries'].items():
        scheme,part=panel.split('.')
        assigned=[(v-int(part=='C'))%5 for v in splits[scheme]]
        assert set(rows)==set(report['metrics'][panel])==set(coords[panel])
        for key,item in rows.items():
            found=report['metrics'][panel][key]
            assert digest(coords[panel][key])==found['coords']
            assert len(item['folds'])==5
            expected={t:sum(r[t] for r in item['folds']) for t in item['micro']}
            assert expected==item['micro'] and sum(expected.values())-expected['only_region']==551
            for k,row in enumerate(item['folds']):
                idx=lock['nested'][key[-1]][scheme][k] if key.startswith('nested') else int(key)
                rule=options[idx]
                baseline=idx if idx<11 else 8+rule[2]
                assert baseline==item['anchors'][k]
                t,p,m,n=report['metrics'][panel][str(baseline)]['folds'][k][16:20]
                assert min(row.values())>=0 and sum(row.values())-row['only_region']==t+p+m+n
                assert row['fixed_fn']<=m and row['fixed_fp']<=p and row['new_fp']<=n and row['new_fn']<=t
                u=row['fixed_fn']-row['new_fn']
                v=row['new_fp']-row['fixed_fp']
                assert [t+u,p+v,m-u,n-v]==found['folds'][k][16:20]
                if idx<31:assert row['same']==t+p+m+n
                if idx>=31 and rule[6]==1:assert row['fixed_fp']==row['new_fn']==0
                if idx>=31 and rule[6]==2:assert row['fixed_fn']==row['new_fp']==0
                before=coords[panel][str(baseline)];after=coords[panel][key]
                seq=[(a,b) for a,b,j in zip(before,after,assigned,strict=True) if j==k]
                assert row['same']==sum(bool(a)==bool(b) for a,b in seq)
                assert row['only_region']==sum(bool(a)==bool(b) and a!=b for a,b in seq)
                assert row['fixed_fp']+row['new_fn']==sum(bool(a) and not b for a,b in seq)
                assert row['fixed_fn']+row['new_fp']==sum(not a and bool(b) for a,b in seq)
                observations+=len(seq);folds+=1
    return dict(records=observations,folds=folds,digest=sha('changes.json'))
def main():
    lock=read('lock.json')
    info=verify_receipts()
    calibration=verify_calibration(lock)
    metrics=verify_metrics(lock)
    result=dict(receipts=info,calibration=calibration,metrics=metrics,changes=verify_changes(),
                audit_code=sha(Path(__file__)))
    h=save('verified.json',canonical(result)+b'\n')
    print('XGG independent verification',h)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
