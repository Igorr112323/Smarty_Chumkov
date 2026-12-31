"""Linear table for the rule53 developer. No project imports, no fixture access."""
import csv,sys,io,json,hashlib
from pathlib import Path
assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
a=Path(__file__).resolve().parent.parent
z=a.parents[1]/'outputs/wave66'
assert a==Path('F:/Smarty_Chumkov_work/work/w66')and z.resolve()==z
def read(p):return p.read_text(encoding='utf-8-sig')
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def seal():
 place=z/'ordered/e1'
 src=place/'complete.json'
 assert h(src)=='78195c549e86af31984f306cb1683d9ec4fdce3ebb18b95560c1e5b2ea377c70'
 record=json.loads(src.read_bytes())
 for file in ['folds.csv','counts.csv','targets.csv']:
  p=place/file
  assert p.resolve()==p and h(p)in json.dumps(record)
def readtab(d,n):
 return list(csv.DictReader(read(z/d/(n+'.csv')).splitlines()))
def summary():
 directory='ordered/e1'
 metrics=readtab(directory,'folds')
 counts=readtab(directory,'counts')
 criteria=readtab(directory,'targets')
 def key(r):return r['part'],r['scheme'],r['fold'],r['method']
 def place(data,type_):return {(*key(r),r[type_]):r for r in data}
 mat=place(counts,'unit'); req=place(criteria,'criterion')
 assert len(mat)==len(counts)==len(metrics)*6 and len(req)==len(criteria)==len(metrics)*14
 axes=['coverage','one','iou','tokens','answers','audit']
 display=('fixed-all','nested-all','fixed-statement','rule53-vessel-2','rule53','raw')
 labels={'fixed-all':'452','nested-all':'nested','fixed-statement':'statement-1','rule53-vessel-2':'vessel-2','rule53':'rule53','raw':'raw'}
 output=[]
 for r in metrics:
  if r['method']not in display:continue
  unit=key(r)
  for axis in axes:
   rec=mat[unit+(axis,)]
   rates=[(i,req[unit+(i,)])for i in 'D1 1:1 IoU D2 D3 D4 D5 D6 M1 M2 M3 M4 M5 M6'.split()]
   for id_,t in rates:
    if t['unit'].removesuffix('_fpr')!=axis:continue
    rate='f1'if t['sense']=='min'else'fpr'
    assert t['value']==rec[rate]
    output.append(dict(part=r['part'],scheme=r['scheme'],fold=r['fold'],method=labels[r['method']],choice=r['choice'],pairs=r['pairs'],
      metric=id_,unit=axis,rate=rate,relation='>='if rate=='f1'else'<=',target=t['threshold'],
      TP=rec['TP'],FP=rec['FP'],FN=rec['FN'],TN=rec['TN'],precision=rec['precision'],recall=rec['recall'],
      exact=rec[rate],numerator=t['numerator'],denominator=t['denominator'],margin=t['margin'],pass_limit=t['passed'],
      missing_units=t['needed_at_same_denominator'],unit_change=t['unit_needed'],source=directory+'/counts.csv'))
 assert len(output)==len(display)*14*24
 return output

if __name__=='__main__':
 seal();rows=summary()
 t=io.StringIO()
 wr=csv.DictWriter(t,fieldnames=list(rows[0]),lineterminator='\n');wr.writeheader();wr.writerows(rows)
 data=t.getvalue().encode('utf-8-sig')
 target=z/'METRICS.csv'
 if sys.argv[1:]==['write']:
  with target.open('xb')as f:f.write(data)
 else:assert sys.argv[1:]==['check']
 assert target.read_bytes()==data and target.resolve(strict=True)==target
 print(len(rows),h(target))
