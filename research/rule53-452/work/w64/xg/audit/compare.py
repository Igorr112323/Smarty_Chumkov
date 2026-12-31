"""Read-only cross-family comparison. Writes only new aggregate tables alongside this script."""
import csv,json,hashlib,io
from fractions import Fraction as F
from pathlib import Path
if not __debug__:raise RuntimeError('Use Python without -O')
folder=Path(__file__).resolve().parent
base=folder.parents[1]
def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def make():
    stream=io.StringIO(newline='')
    return stream,csv.writer(stream,lineterminator='\n')
def save(name,stream):
    path=folder/name
    assert path.resolve()==path and path.parent==folder
    data=stream.getvalue().encode('utf8')
    if path.exists():assert path.read_bytes()==data
    else:
        with path.open('xb') as f:assert f.write(data)==len(data)
    assert path.read_bytes()==data
    print(name,sha(path))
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

levels=['coverage','one','iou','tokens','answers','audit']
global_key=None
risk={'C':{},'T':{}}
headers=[lev+'_'+counter for lev in levels for counter in ('TP','FP','FN','TN')]
totals,writer=make()
writer.writerow(['family','variant','status','scheme','part','D','M1_M6','folds_D',
                 'coverage_F1','one_F1','iou_F1','token_F1','answer_F1','token_FPR','answer_FPR','audit_FPR',*headers,'outside'])
ranks,w=make()
w.writerow(['part','rank','family','variant','is_choice','model_sha256','M_t','M_tm','M_em','M_w','M_e','S_t','S_e','S_w','S_j','S_b','S_h','S_negQ','S_negR'])
digests={}
summary={}
for family in ('XA','XC','XG'):
    home=base/family.lower()
    meta=read(home/'start.json')
    lock=read(home/'lock.json')
    results=read(home/'results.json')
    complete=read(home/'complete.json')
    fit=read(home/'full.json')
    assert meta['plan']==sha(home/'plan.md')==results['plan']
    assert meta['registration']==sha(home/'registration.json')
    assert lock['start']==sha(home/'start.json')==complete['start']
    assert lock['training']==sha(home/'training.json')
    assert results['lock']==sha(home/'lock.json')
    assert results['csv']==sha(home/'counts.csv')
    assert fit['results']==sha(home/'results.json')==complete['results']
    assert complete['models']==sha(home/'full.json') and complete['cross_version']
    assert not complete['held_access'] and not complete['val_access'] and complete['splits']==['train']
    assert all(q['tested']==q['equal'] for q in complete['standard_library'].values())
    assert results['levels']==levels and lock['utc']<results['utc']
    isolation=read(home/'isolation.json')
    assert isolation['intersections']==0 and isolation['pairs']==551
    key=(meta['global_plan'],meta['global_registration'],meta['source'],meta['evaluator'],
         meta['parameters']['source_train'],meta['parameters']['assignments'],isolation['folds'])
    if global_key is not None:assert key==global_key
    else:global_key=key
    for variant in lock['frozen']:
        name=family+'-'+str(variant)
        entry=fit['models'][name]
        assert entry['sha']==sha(home/'models'/(name+'.json'))
        assert entry['runtime']==sha(home/(family.lower()+'64.py'))
        digests[family,variant]=entry['sha']
    summary[family]=dict(plan=meta['plan'],lock=results['lock'],results=complete['results'],full=complete['models'],
                         complete=sha(home/'complete.json'),n=len(lock['frozen']),main=lock['chosen']['M'])
    for variant in [*lock['frozen'],'nested_M','nested_S']:
        for part in ('C','T'):
            data=[]
            for scheme in ('v7','gkf'):
                row=results['metrics'][scheme+'.'+part][str(variant)]
                raw=row['total']
                assert raw==list(map(sum,zip(*row['folds'])))
                if type(variant) is int and part=='C':assert raw==lock['C'][scheme][str(variant)]
                if type(variant) is int:assert row['options']==[variant]*5
                else:assert row['options']==lock['nested'][variant.split('_')[1]][scheme]
                z=merit(raw)
                data.append(z)
                f=[ratio(2*raw[k],2*raw[k]+raw[k+1]+raw[k+2]) for k in (0,4,8,12,16)]
                p=[ratio(raw[k+1],raw[k+1]+raw[k+3]) for k in (12,16,20)]
                ints=['' if i in (3,7,11) else v for i,v in enumerate(raw)]
                status='nested' if type(variant) is str else 'M' if lock['chosen']['M']==variant else 'frozen'
                writer.writerow([family,variant,status,scheme,part,z[1]>=0,z[9]>=0,row['passed_folds'],*f,*p,*ints])
            if type(variant) is int:
                merged=combined(data)
                risk[part][family,variant]=rank(merged,'M')+rank(merged,'S')
for part,entries in risk.items():
    order=sorted(sorted(entries),key=entries.get,reverse=True)
    print('Among XA/XC/XG only',part,'first',order[0],'size',len(order))
    for i,(family,index) in enumerate(order,1):
        chosen=index==summary[family]['main']
        w.writerow([part,i,family,index,chosen,digests[family,index],*entries[family,index]])
for key,value in summary.items():
    print(key,'choice',value['main'],'completion',value['complete'])
save('family-summary.csv',totals)
save('family-ranking.csv',ranks)
