"""Check each published XM numeric table and SHA-256 against its source."""
from pathlib import Path
import hashlib,json
from fractions import Fraction as F
D=Path(__file__).resolve().parent
assert __debug__ and D==Path('F:/Smarty_Chumkov_work/work/w64/xm')
def read(path):return json.loads((D/path).read_bytes())
def sha(path):return hashlib.sha256((D/path).read_bytes()).hexdigest()
def canonical(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()
out=read('results.json')['metrics']
audit=read('audit.json')
text=(D/'HANDOFF.md').read_text(encoding='utf8')
seen=set()
model=read('models/XM-3127.json')
special={'Канонический JSON XM-3127':canonical(model),
         'Канонический JSON XM-3127 без recipe':canonical({k:v for k,v in model.items() if k!='recipe'}),
         'Канонический JSON recipe':canonical(model['recipe']),'Канонический JSON theta':canonical(model['theta'])}
nsha=ncounts=nscores=ngaps=0
for raw in text.splitlines():
    if not raw.startswith('|'):continue
    cells=[t.strip() for t in raw.strip('|').split('|')]
    if not cells or cells[0].startswith('---') or cells[0] in ('Режим','Файл или объект'):continue
    if len(cells)==2:
        k,h=cells
        assert k not in seen
        seen.add(k)
        if k in special:expected=special[k]
        else:
            assert D in (D/k).resolve().parents
            expected=sha(k)
        assert h=='`'+expected+'`'
        nsha+=1
        continue
    label,key=cells[:2]
    name=label.replace('XM-','').replace('Вложенный ','nested_')
    row=out[key][name];v=row['total']
    if len(cells)==10:
        def fmt(j):
            return '/'.join('—' if i==3 and j<12 else str(v[i+j]) for i in range(4))
        assert cells[2:8]==[fmt(j) for j in range(0,24,4)]
        assert int(cells[8])==v[-1]
        assert cells[9]==str(row['passed_folds'])+'/5'
        ncounts+=1
    elif len(cells)==14:
        if cells[2]!='Сумма':v=row['folds'][int(cells[2])]
        f1=[F(2*v[i],2*v[i]+v[i+1]+v[i+2]) for i in (0,4,8,12,16)]
        fpr=[F(v[i+1],v[i+1]+v[i+3]) for i in (12,16,20)]
        assert list(map(F,cells[3:11]))==f1+fpr
        assert int(cells[11])==v[-1]
        d=min(f1[i] for i in (0,3,4))>=F(1,2) and max(fpr)<=F(2,5)
        m=f1[2]>=F(11,20) and f1[3]>=F(29,50) and f1[4]>=F(13,20) and all(x<=y for x,y in zip(fpr,[F(7,20),F(3,10),F(1,5)]))
        assert cells[12:]==['да' if flag else 'нет' for flag in (d,m)]
        nscores+=1
    else:
        assert len(cells)==8
        target=audit['recount']['values'][key][name]['M']
        assert list(map(F,cells[2:]))==list(map(F,target))
        ngaps+=1
assert ncounts==16 and nscores==56 and ngaps==16 and nsha>=24
assert not any(x in text for x in ('undefined','NaN','````'))
print(json.dumps(dict(count_rows=ncounts,score_rows=nscores,gap_rows=ngaps,hashes=nsha,report=sha('HANDOFF.md'))))
