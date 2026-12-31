"""Exact deficits at existing denominators. Reads aggregate JSON records only."""
from pathlib import Path
from fractions import Fraction as F
import csv, io, sys, json, hashlib
if not __debug__:raise RuntimeError("Use Python without -O")
base=Path(__file__).resolve().parents[1]
def load(name):return json.loads((base/name).read_bytes())
def ceil(a):return -(-a.numerator//a.denominator)
names=['coverage','one','iou','tokens','answers','audit']
limits=(
    ('D1',0,0,F(1,2)),('D2',3,0,F(1,2)),('D3',4,0,F(1,2)),
    ('D4',3,1,F(2,5)),('D5',4,1,F(2,5)),('D6',5,1,F(2,5)),
    ('M1',2,0,F(11,20)),('M2',3,0,F(29,50)),('M3',4,0,F(13,20)),
    ('M4',3,1,F(7,20)),('M5',4,1,F(3,10)),('M6',5,1,F(1,5)))
writer_buffer=io.StringIO(newline='')
writer=csv.writer(writer_buffer,lineterminator='\n')
writer.writerow(['table','scheme','part','variant','fold','id','level','stat','direction','threshold',
                 'TP','FP','FN','TN','value','signed_margin','pass','denom','boundary','needed_change','missing_units'])
n=0
for table in ('results','teacher-results'):
    if table!='results' and not (base/(table+'.json')).is_file():continue
    report=load(table+'.json')
    assert report['levels']==names
    for scope,records in report['metrics'].items():
        scheme,part=scope.split('.')
        for label,x in records.items():
            assert x['total']==list(map(sum,zip(*x['folds'])))
            for k,raw in enumerate([*x['folds'],x['total']]):
                for key,idx,is_fpr,cut in limits:
                    t,p,m,z=raw[idx*4:idx*4+4]
                    if is_fpr:
                        den=p+z
                        value=F(p,den) if den else F(0)
                        bound=int(cut*den)
                        need=max(0,p-bound)
                        margin=cut-value
                    else:
                        den=2*t+p+m
                        value=F(2*t,den) if den else F(0)
                        bound=ceil(cut*den/2) if den else ''
                        need=max(0,bound-t) if den else ''
                        margin=value-cut
                    if den:assert (need==0)==(margin>=0)
                    writer.writerow([table,scheme,part,label,k if k<5 else 'micro',key,names[idx],
                                     'FPR' if is_fpr else 'F1','<=' if is_fpr else '>=',cut,
                                     t,p,m,z if idx>=3 else '',value,margin,margin>=0,den,bound,
                                     'remove_FP' if is_fpr else 'add_TP',need])
                    n+=1
data=writer_buffer.getvalue().encode('utf8')
target=Path(__file__).resolve().with_name('shortfalls.csv')
if target.exists():
    assert target.is_file() and target.read_bytes()==data
else:
    assert target.parent.resolve()==base/'audit'
    with target.open('xb') as f:assert f.write(data)==len(data)
assert target.read_bytes()==data
print('Fixed-denominator deficits',n,hashlib.sha256(data).hexdigest())
