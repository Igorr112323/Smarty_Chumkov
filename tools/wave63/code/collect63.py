"""Allowlist-only export. No raw input, protected receipt, validation events or example-level output."""
from pathlib import Path
import sys,os,re,hashlib,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import *
from tables63 import counter_tables
w=Path(os.environ['WORK63']).resolve()
k=Path(os.environ['KIT63']).resolve()
b=Path(os.environ['BASE62']).resolve()
r=Path(os.environ['ROOT_PROJECT']).resolve()
assert k!=w and k.is_relative_to(b) and w.drive.upper()==k.drive.upper()=='F:'
code=w/'code';plans=w/'plans';ev=k/'evidence'
history='22bac6b3983abcc6d0bf717c2d82078c7bb3d1cb033800140f6949db3e9652ce'
tools=('exact63','gridtables63','tables63','proofkit63','allgrids63','portable63','nativebuild63')
forbidden=(b'"document_text":',b'"model_output":',b'"pair_id":',b'"gold_spans":',b'"user_id":',b'protected_fingerprints.json',b'"api_key":',b'"tokenizer_password":')
def put(p,blob):
    assert type(blob)==bytes and k in p.resolve().parents and not p.is_symlink()
    if p.is_file():
        assert p.read_bytes()==blob,('different',p)
        return
    p.parent.mkdir(exist_ok=True,parents=True)
    with p.open('xb') as f:
        f.write(blob)
    assert p.read_bytes()==blob
def jot(p,obj):
    put(p,json.dumps(obj,sort_keys=True,ensure_ascii=False,indent=2,allow_nan=False).encode()+b'\n')
def copy(p,q):
    assert p.is_file() and not p.is_symlink()
    data=p.read_bytes()
    if p.suffix in ('.csv','.md','.json'):
        assert not any(token in data for token in forbidden),p
        assert not re.search(rb'(?i)C:[/\\]+Users[/\\]+',data),p
    put(q,data)
def publish(relpaths):
    for rel in relpaths:
        p=listed(w,rel);q=listed(ev,rel)
        assert p.suffix in ('.json','.g63') and (p.name!='isolation.json')
        copy(p,q)
def stage_names():
    return sorted((d.parent.name for d in w.glob('*/grid.g63')),key=lambda x:read(plans/phase(x)/'registration.json')['utc'])
def area(s):
    address='ship'+suffix(s)+'/'+s
    replay='cross'+suffix(s)+'/'+s
    verify=('status.json','3.10.11.json','3.12.14.json')
    paths=[s+'/'+n for n in META]
    paths.extend('certificates/'+f+'/'+s+'.json' for f in ('grids','counts'))
    paths.append(address+'/index.json')
    index=read(w/address/'index.json')
    paths.extend('preflight/'+s+'/'+it['name']+'.json' for it in index['items'])
    paths.extend(replay+'/'+n for n in verify)
    paths.extend(x for x in (s+'/full.json',address+'/start.json',address+'/linkage.json') if (w/x).is_file())
    return paths
def post_area(s):
    proof='unicode/proofs/'+s+'.json'
    path='unicode/releases/'+s+'/index.json'
    rows=[proof,path]
    rows.extend('unicode/cross/'+s+'/'+n for n in ('status.json','3.10.11.json','3.12.14.json'))
    rows.extend('unicode/technical/'+s+'/'+it['name']+'.json' for it in read(w/path)['items'])
    return rows
def bases():
    stages=stage_names()
    assert len(stages)==39
    for s in stages:publish(area(s))
    for p in [plans/'registration.json',*sorted(plans.glob('*/registration.json'))]:
        for f in (p,p.with_name('plan.md')):
            copy(f,k/'source'/f.relative_to(w))
    for name in tools:
        p=name+'.py';copy(code/p,k/'tools'/p)
    copy(r/'tools/exe_entry.py',k/'tools/exe_entry.py')
    copy(w/'publication/REQUIREMENTS.md',k/'REQUIREMENTS.md')
    assert filehash(b/'evidence/history.csv')==history
    copy(b/'evidence/history.csv',ev/'history.csv')
    copy(b/'evidence/history.csv',k/'tables/history.csv')
    publish(['certificates/controls.json','certificates/open150_previous.json','facts/start.json','AG/axis.json',
        'S/ablation/results.json','Y/auc.json','unicode/initial.json','engineering/extra_cases.json','ship/start.json',
        'factory/start.json','factory/ready.json',*['factory/'+u+'.json' for u in 'ABCDEHJK']])
    publish(['audit/'+n+'.json' for n in ('hardware','reference','replica62','replay62','environmentF',
            'baseline','comparison','resolution')]+['numeric/comparison.json'])
    iso=w/'audit/isolation.json'
    obj=ensure(iso,'d2768bcba4c6e1ea8e17606cc1329770dee97b3b8a291049732af38a0c56e7f5')
    core={x:obj[x] for x in ('protocol_version','utc','components','isolation','receipt','schemes','training_sources','val_components','val_intersections','versions')}
    pins={n:obj['pins'][n] for n in ('data/frozen_manifest.json','spanver/evaluate.py','spanver/protocol_candidates.py',
              'tools/rule39.py','tools/rule53.py','tools/data_quality.py')}
    assert all(filehash(r/n)==v for n,v in pins.items())
    jot(ev/'audit/open.json',dict(core,approved=pins,receipt_file=filehash(iso)))
    units={'children-attempt-1':'children/attempt-kz216add','children':'children/attempt-vz2xjc8w',
           'runtime':'runtime/attempt-6me08t5e','regression':'regression/attempt-gihvep2k','junction':'junction-5nlylye9'}
    for key,rel in units.items():
        f=w/'unit'/rel/'receipt.json'
        rec=read(f)
        if key!='junction':assert filehash(f.with_name('tests.xml'))==rec['xml']
        copy(f,ev/'unit'/(key+'.json'))
    print('Ready',len(stages),'base reports',flush=True)
def slate_inputs():
    d=read(w/'slate.json')
    publish(['slate.json','certificates/nested.json','certificates/nested_lock.json'])
    for s in d['plan_stage_order']:publish(['certificates/packages/'+s+'.json'])
    for s in d['errata']:publish(post_area(s))
    print('Full release slate',len(d['candidates']),'packages',flush=True)
def accepted():
    d=read(w/'slate.json')
    publish(['rankings.json','frozen.json','validation/start.json','validation/complete.json'])
    for it in d['candidates']:publish(['validation/receipts/'+it['name']+'/'+n for n in ('start.json','verified.json')])
    stats,files,f,rank=rebuild(ev,code,k/'source/plans')
    extra=counter_tables(ev,k/'source/plans',stats,f,rank,tab.get_history(ev/'history.csv'))
    for name,rows in {**files,**extra}.items():
        put(k/'tables'/name,csvbytes(rows))
        print('Recounted',name,len(rows),flush=True)
    print('Rows',len(stats),'chosen',f['primary'],'frozen',filehash(ev/'frozen.json'),flush=True)
if __name__=='__main__':
    if not __debug__:raise SystemExit('need asserts')
    for arg in sys.argv[1:]:
        {'base':bases,'slate':slate_inputs,'open':accepted}[arg]()

