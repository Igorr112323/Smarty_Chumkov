"""Preserve the failed first alignment run. Correct the export binding only."""
import os,sys,datetime,hashlib,ast,json,io
from pathlib import Path
W=Path(os.environ['WORK64'])
D=W/'xt';N=W/'xtb'
assert __debug__ and W==Path('F:/Smarty_Chumkov_work/work/w64')
def H(b):return hashlib.sha256(b).hexdigest()
def h(p):return H(p.read_bytes())
def j(p):return json.loads(p.read_bytes())
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def write(p,b):
    assert N in p.parents and p.resolve()==p
    p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists():
        with p.open('xb') as f:f.write(b)
    assert p.read_bytes()==b
def emit(p,x):write(p,(json.dumps(x,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode())
assert h(D/'CHECKPOINT.json')=='3ceb36640e64d47aa70db65d395c7cf3028dbc999ce0794561c3e398512e3397'
assert h(D/'start.json')=='6dbd2b8ee3d0a83cc11ccd05484544284b12165fcd857a6d556ce886ca9d1140'
assert h(D/'menu.json')==j(D/'start.json')['menu']=='ca355d9a83b0618dd8e59af77ff814ea97ba10a8db5fcfdac59604c0a5cc38f0'
assert h(D/'isolation.json')=='a18cc78a039c7153e3c95bf09dc2315371e0b21bf26d564ec607541776a7b917'
assert not any((D/p).exists() for p in ['models','training.json','results.json','lock.json'])
assert len(j(D/'CHECKPOINT.json')['files'])==23 and not (N/'start.json').exists()
patches={'base_xt.py':[("W/'xt'/","W/'xtb'/")],
 'check_xt.py':[("work/w64/xt'","work/w64/xtb'"),("models/XT-","models/XTB-")],
 'complete_xt.py':[("'xt/complete_xt.py'","'xtb/complete_xt.py'")],
 'fit_xt.py':[("assert D==W/'xt'","assert D==W/'xtb'"),("name='XT-'","name='XTB-'"),("vector_report('XT',","vector_report('XTB',")],
 'payload_xt.py':[("work/w64/xt'","work/w64/xtb'"),("'xt/payload_xt.py'","'xtb/payload_xt.py'")],
 'run_xt.ps1':[("Join-Path $env:WORK64 'xt'","Join-Path $env:WORK64 'xtb'")],
 'transport/spanver/acts64.py':[("from . import xm64 as xm","from . import xm64 as xm\nfrom .entry63 import _lib_ground as ground"),("xm.lean._norm(","ground._norm("),("xm.lean._segments(","ground._segments(")]}
records={}
for r in j(D/'CHECKPOINT.json')['files']:
    key=r['file'].replace('\\','/')
    p=D/key
    assert p.resolve()==p and D in p.parents and h(p)==r['sha256']
    b=p.read_bytes()
    for a,z in patches.get(key,[]):
        assert b.count(a.encode())==1,(key,a)
        b=b.replace(a.encode(),z.encode())
    if key.endswith('.py'):ast.parse(b)
    write(N/key,b)
    records[key]=dict(parent=h(p),current=h(N/key))
assert set(patches)=={k for k,t in records.items() if t['parent']!=t['current']}
assert h(N/'plan.md')==h(D/'plan.md')==j(N/'registration.json')['plan']
sys.path[:0]=[str(N),str(W)]
import fit_xt as fit
rt=fit.rt
assert json.loads(json.dumps(fit.MENU))==j(D/'menu.json')['menu']
import ground63
tests=['Город располагается к югу от реки.','## aa-8\nОднако зимой шёл дождь.','От 21,8 до 26 кг. На заводе 11 человек, в порту 64.','😀 Проект! «Завершён»? Новая разработка.','В июле назад вернулись пять голубей. '*48]
for doc in tests:
    text=rt.xm.clean_document(doc)
    seg=list(ground63._segments(text))
    cmp=list(rt.acts.ground._segments(text))
    assert seg==cmp and seg
    u={};v={}
    for loc,parts in seg:
        for _,_,raw in loc:assert ground63._norm(raw,u)==rt.acts.ground._norm(raw,v)
    assert rt.acts.Reference(doc).units
    r=rt.describe64(doc,tests[0],rt.prep64(doc,tests[0]))
    assert r
reg=dict(utc=utc(),plan=h(N/'plan.md'),repair=h(N/'repair.md'),source=h(Path(__file__)),menu=h(D/'menu.json'),failure=h(D/'start.json'),
         isolation_before_failure=h(D/'isolation.json'),checkpoint=h(D/'CHECKPOINT.json'),sources=records,compared=len(tests),count=6460,only_training=True)
emit(N/'repair.json',reg)
print('XTb compatibility checked',len(tests),'menu unchanged',reg['count'],h(N/'repair.json'),flush=True)
