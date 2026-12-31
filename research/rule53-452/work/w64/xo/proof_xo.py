"""Write the aggregate XO handoff and validate the fractions without the training stack."""
from pathlib import Path
from fractions import Fraction as F
import csv,json,io,hashlib,itertools,math,sys
D=Path(__file__).resolve().parent
assert __debug__ and D.name=='xo' and D.parent.name=='w64'
def read(name):
    return json.loads((D/name).read_bytes())
def digest(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def sha(name):return hashlib.sha256((D/name).read_bytes()).hexdigest()
def write(file,data):
    p=D/file
    if not p.exists():
        with p.open('xb') as fp:fp.write(data)
    assert p.read_bytes()==data
    return sha(file)
def frac(x,y):return F(x,y) if y else F(0)
def r(n,d):return f'{n}/{d}' if d else '0 (знаменатель 0)'
def yes(b):return 'да' if b else 'нет'
def signed(q):return ('+' if q>0 else '')+str(q)
LEVELS=('coverage','one','iou','token','pair','audit')
def rates(v,i):
    tp,fp,fn,tn=v[i*4:i*4+4]
    return (frac(tp,tp+fp),frac(tp,tp+fn),frac(2*tp,2*tp+fp+fn),frac(fp,fp+tn) if i>=3 else None)
def pres(v,i):
    tp,fp,fn,tn=v[i*4:i*4+4]
    return '/'.join(map(str,(tp,fp,fn,tn if i>=3 else '—')))
def measures(v):
    res=[]
    for i in (0,1,2,3,4):
        tp,fp,fn,_=v[4*i:4*i+4]
        res.append((2*tp,2*tp+fp+fn))
    for i in (3,4,5):
        _,fp,_,tn=v[4*i:4*i+4]
        res.append((fp,fp+tn))
    return res
TARGETS=[
   ('D_F1_coverage',0,F(1,2)),('D_F1_token',3,F(1,2)),('D_F1_pair',4,F(1,2)),
   ('D_FPR_token',5,F(2,5)),('D_FPR_pair',6,F(2,5)),('D_FPR_audit',7,F(2,5)),
   ('M1',2,F(11,20)),('M2',3,F(29,50)),('M3',4,F(13,20)),
   ('M4',5,F(7,20)),('M5',6,F(3,10)),('M6',7,F(1,5)),
   ('alt_F1_one',1,F(1,2)),('alt_F1_iou',2,F(1,2))]
def gaps(v):
    pairs=measures(v)
    for target,ix,threshold in TARGETS:
        n,d=pairs[ix]
        value=frac(n,d)
        if ix<5:
            delta=value-threshold
            missing=max(0,math.ceil(threshold*d/2)-n//2)
        else:
            delta=threshold-value
            missing=max(0,n-math.floor(threshold*d))
        if d:assert (missing==0)==(delta>=0)
        yield (target,'>=' if ix<5 else '<=',str(threshold),n,d,str(value),signed(delta),int(delta>=0),
               'additional_TP' if ix<5 else 'excess_FP',missing if d else None)
def conclusions(v):
    outcome=list(gaps(v))
    return all(t[7] for t in outcome[:6]),all(t[7] for t in outcome[6:12])
def gapcsv(result):
    rows=[]
    for name,arms in sorted(result['metrics'].items()):
        for j,stats in arms.items():
            for k,v in [*enumerate(stats['folds']),('micro',stats['total'])]:
                for line in gaps(v):rows.append([name,'XO-'+j,k,*line])
    dest=io.StringIO()
    f=csv.writer(dest,lineterminator='\n')
    f.writerow(['scope','method','fold','target','sign','threshold','numerator','denominator','exact','margin','passed','count_type','count_fixed_denominator'])
    f.writerows(rows)
    return write('gaps.csv',dest.getvalue().encode('utf-8-sig')),len(rows)
def proof():
    assert sha('start.json')=='2e7df5737e0a864e27cc1bfa390b29c352161ed4267ce999f720e20df4b26069'
    assert sha('lock.json')=='129fc0d846e479706503912995f38a3646a36f81dd5d354414cd577154a6d598'
    assert sha('results.json')=='6d40bc6c1e85290a6855f27e54a431db4724e89213570762b9591440fdecd262'
    locked=read('lock.json');full=read('full.json');result=read('results.json');menu=read('menu.json')['menu']
    assert locked['chosen']==dict(M=1579,S=3105,W=1580,filtered=3105)
    assert locked['diagnostics']['paired_no_shift']==locked['diagnostics']['paired_no_B']==1579
    assert menu[1579]==[12,0,.7,1] and menu[3105]==[15,0,.69,3] and menu[1580]==[12,0,.7,2]
    assert menu[1681]==[12,1,.7,1]
    assert sha('models/XO-1579.json')=='e86cdf9ffa838c21873a203f84e2cdee81fd8da9d8b427632988ab77a90419f2'
    old=read('../xm/models/XM-3127.json');new=read('models/XO-1579.json')
    assert old.pop('recipe')==[12,.7,7] and new.pop('recipe')==[12,0,.7,1] and old==new
    assert read('../xm/models/XM-3129.json')['recipe']==[12,.7,9]
    assert result['lock']==sha('lock.json') and result['local_coords']==sha('local/coords.json')
    assert sha('complete.json')=='86832506c447f65bd367ffbf7a10da4be2f9588b38eda1b7eede1ee3f7e271f8'
    assert sha('audit.json')=='d61afbe73d881923dbc95436e00e8abe347f2ddb29b0e5f12d0fe51445e45311'
    assert sha('review.json')=='2869a592783bb8c0f91bab64454fa4db9f570aeb51aa8010caf9e73c749ddf07'
    complete=read('complete.json');audit=read('audit.json');review=read('review.json')
    assert complete['cross_version'] and complete['models']==sha('full.json')
    assert complete['results']==full['results']==sha('results.json')
    assert audit['complete']==sha('complete.json') and audit['program']==sha('audit_xo.py')
    assert review['start']==sha('review-start.json') and read('review-start.json')['inputs']['code']==sha('review_xo.py')
    assert review['groups']['file']==sha('c-groups.csv')
    assert all(sha('../'+file)==h for file,h in read('start.json')['inputs'].items())
    assert review['groups']['distinct']==2 and audit['recount']['counts']==sha('with-control.csv')
    log=read('training.json');r=read('replays/initial/verified.json')
    assert r['program']==sha('replay_xo.py') and r['mode']=='all' and r['verified'] and r['refits_per_model']==2
    assert r['complete']==sha('complete.json') and r['grid']==locked['grid']
    assert r['coordinates']=={s:digest(z) for s,z in read('local/coords.json').items()}
    assert all(h==sha('models/'+f+'.json')==sha('replays/initial/models/'+f+'.json') for f,h in r['hashes'].items())
    assert len(r['hashes'])==11+len(locked['frozen'])
    versions=complete['standard_library']
    saved=None
    for version,item in versions.items():
        assert item['equal']==item['compact']==item['tested']==2204*(len(locked['frozen'])+2)
        assert item['direct']==2204
        if saved is not None:assert item['coordinates']==saved
        saved=item['coordinates']
    assert set(versions)=={'3.10.11','3.12.14'}
    original=read('../xm/results.json')
    for side,data in result['metrics'].items():
        assert data['1579']==original['metrics'][side]['3127']
        assert data['1580']==original['metrics'][side]['3129']
        for j,stat in data.items():
            assert stat['total']==list(map(sum,zip(*stat['folds'])))
            assert stat['passed_folds']==sum(conclusions(x)[0] for x in stat['folds'])
            assert stat['total'][0]+stat['total'][2]==213
            assert stat['total'][12]+stat['total'][14]==7498
            assert stat['total'][13]+stat['total'][15]==13338
            assert stat['total'][16]+stat['total'][18]==195
            assert stat['total'][17]+stat['total'][19]==356
            assert stat['total'][21]+stat['total'][23]==5342
    group_count=len(result['metrics']['v7.C'])*24
    assert audit['recount']['verified_slices']==group_count+24
    assert sha('counts.csv')==full['counts']
    with (D/'counts.csv').open(encoding='utf-8-sig',newline='') as fp:
        rows=list(csv.DictReader(fp))
    assert len(rows)==6*group_count
    levels=tuple(result['levels'])
    for row in rows:
        stats=result['metrics'][row['scheme']+'.'+row['part']][row['method'].split('-',1)[1]]
        v=stats['total'] if row['fold']=='micro' else stats['folds'][int(row['fold'])]
        ix=levels.index(row['level'])
        assert [int(row[n]) for n in ('TP','FP','FN')]==v[4*ix:4*ix+3]
        assert row['TN']==(str(v[4*ix+3]) if ix>=3 else '')
        assert tuple(row[k] for k in ('precision','recall','f1','fpr'))==tuple(str(t) if t is not None else '' for t in rates(v,ix))
        if ix==5:assert int(row['outside'])==v[24]
    gp,n=gapcsv(result)
    assert n==group_count*len(TARGETS)
    return locked,result,full,review,audit,log,r,versions,menu,len(rows),n
