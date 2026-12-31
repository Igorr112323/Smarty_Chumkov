"""Ordered 452 only. Controls and the first preregistered release remain independent."""
from control66 import *
import ast,zipfile,zlib
PLAN='663fb55fc77262265381aec907b52a238f59c0e15063f539e6117ed89f087c94'
PACK=R/'ordered/shipping'
DRIVER='f028c42e85667f7989123db077f34f1c9e2b3154249e8da395900ef588c7fe7b'
PRIMARY='ae2f7ff978e4cc026ec0caefde6dd6d3af5c51cc47cabe54bbcd5d850a837dd8'
RUNTIME='bb406c0135dcb65ecfcd2d841c78a2698d46b39d12acf99822b43b10a63c6239'
REDUCE='8aa8f9d4db574bebbf0f874cbec869bbb68b5aefbb44acd545701e8e052e30ac'
SEG='9aaf0dc3f66ddf919e9970cfa8e8dec5dd0a3606a019ad043be18659739c6045'
OPTION=(1,'V',.36,2,.44,0)
DKEY='ace15e3b26a0ff75318a52d4cdcd8f7b21467ee47b7b2e70700022a41638653d'
REFREL='a939cd7fec5c857b75480ded5f264d2a9e85c6c4477cbb7c70e5ea7e8b41341d'
TRAINKEY='6926662bd133dba78c31b3e4cb2973f989e32f8d772b8b97425c8a10e8137689'
BEFORE='520b3e3f12e6680b074537fdab55a7469777db176ed08fcb47548c7b73f0141d'
CHECK='5957ef6bfd875b0f60ea9f0ef56a8ee024383799df244dea72aa81800353a50b'
MAP='9698f07f6192e78bedb423db216017537e9901d5d2030813a8afb5bbdfad4b40'
pin(PACK/'plan.md',PLAN);pin(R/'orderstudy66.py',DRIVER);pin(R/'make66.py',PRIMARY)
import make66 as core
from make66 import ARCHIVE,MANIFEST,SHIP,WEB,PAGE,PL,zip_bytes,manifest,index,H,pkg,study,ROLL,PIN,POST
import orderstudy66 as order
W=order.D
assert order.st is study and order.alg.RUNTIME==SEG and core.study is study
def render_source():
    raw=core.render_source()
    src=core.compiled((W/'segments66.py',SEG))
    # Only the constant package import and the selected decision path differ.
    compact=src[:src.index('if __package__')]+ 'from . import claim66 as c\n'+src[src.index('LOG='):]
    compact=compact[:compact.index('def linear(')]+compact[compact.index('def forest('):compact.index('def scores(')]+compact[compact.index('def iou('):compact.index('def decode(')]
    compact+=core.compiled((PACK/'reduce66.part',REDUCE))
    def fn(x):return {n.name:ast.dump(n)for n in ast.parse(x).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
    initial=fn(src);active=fn(compact)
    assert set(initial)-set(active)=={'scores','linear'}and set(active)<=set(initial)
    assert all(initial[k]==value for k,value in active.items()if k!='decode')
    raw['spanver/local66.py']=compact.encode()
    return raw
def loadset(sig):
    assert sig==DKEY
    record=read(W/'decision.json',sig)
    assert record['core']==REFREL and record['registration']==BEFORE and not record['T_used']
    assert encode(record['program'])==encode(order.spec()) and record['assembly']['build']and record['assembly']['complete_on_C']
    assert record['fixed']['all']==record['assembly']['choice']==452
    assert tuple(record['params']['all'])==order.alg.MENU[452]==OPTION
    assert read(OUT/'selection/c1/complete.json',CHECK)['arguments']==['c1',TRAINKEY,DKEY]
    basis=read(SHIP/'folds/w1/proof.json',MAP)
    assert basis['decision']==TRAINKEY and len(basis['releases'])==20
    assert read(R/'relation/freeze.json',REFREL)['decision']==TRAINKEY
    return record,basis
def reduce(w):
    q=w['E'];r=w['rank']
    assert len(q)==96 and len(r)==2 and len(r[0])==102
    assert all(len(t)>0 and all(len(y)in(1,4) for y in t)for t in q)
    return dict(choice=list(OPTION),heads=dict(E=q,rank=[r[0]]))
def registration():
    loadset(DKEY)
    files=render_source()
    pin(PACK/'path66.part',RUNTIME)
    return dict(utc_plan=PLAN,selection=DKEY,driver=DRIVER,basis=PRIMARY,reference=REFREL,zipbook=MAP,
       checker=CHECK,fragments=index(files),path=RUNTIME,reduction=REDUCE,source=SEG,product='rule53-ordered-452',
       parameter=list(OPTION),position=452,script=sha(Path(__file__)))
def authorized(code):
    a=read(PACK/'before.json',code)
    assert a==registration()
def register():
    print('Ordered 452 code lock',seal(PACK/'before.json',registration()))
def make(raw,payload,variant):
    opt=tuple(payload['choice'])
    assert opt==OPTION and variant=='ordered-452'
    assert len(payload['heads']['E'])==96 and len(payload['heads']['rank'])==1
    assert re.fullmatch('[a-z0-9-]+',variant)
    f=dict(raw)
    f.update(render_source())
    weights=encode(payload)+b'\n'
    f['spanver/learn66.json']=weights
    name='rule53-'+variant
    old=f[pkg.RULEMOD].decode('utf-8')
    arm=old.replace("NAME = 'rule53-vessel-2'","NAME = "+repr(name)).replace('def transform(spans,answer,document,*,after=None):','def _vessel66(spans,answer,document,*,after=None):')
    arm+='\nOPTION66='+repr(opt)+'\nMODEL66='+repr(H(weights))+'\n'+core.compiled((PACK/'path66.part',RUNTIME))
    f[pkg.RULEMOD]=arm.encode('utf-8')
    note='Исследовательская сборка '+name+'. Для локальной проверки.\\nЧисла риска для точных правил отражают уверенность алгоритма. Договорная проверка на финальной выборке не проводилась.\\n'
    f['README.txt']=note.replace('\\n','\n').encode('utf-8')+raw['README.txt'].split(b'\n',1)[1]
    for n in (pkg.RULEMOD,'spanver/relation66.py','spanver/local66.py','spanver/claim66.py'):
        ast.parse(f[n],n)
    assert pkg.assignment(f[pkg.RULEMOD],'NAME')==name and pkg.assignment(f[pkg.RULEMOD],'OPTION66')==opt
    assert pkg.assignment(f[pkg.RULEMOD],'MODEL66')==H(weights)
    assert len(f)==126
    f[MANIFEST]=manifest(f)
    return f
def publish(folder,rec,raw,info,payload,variant):
    assert not folder.exists()and SHIP in folder.parents and folder.resolve()==folder
    files=make(raw,payload,variant)
    assert H(files[PAGE])==WEB and pkg.essential(files)==files
    members=index(files)
    diffs={k:v for k,v in members.items()if info['runtime'].get(k)!=v}
    assert set(diffs)=={MANIFEST,'README.txt',pkg.RULEMOD,'spanver/learn66.json','spanver/claim66.py','spanver/local66.py','spanver/relation66.py'}
    blob=zip_bytes(files);sign=save(folder/ARCHIVE,blob)
    mhash=seal(folder/'members.json',members)
    approval=seal(folder/'approval.json',dict(archive=sign,source=ROLL,label=info['label'],delta=diffs,deleted=[]))
    expanded=folder/'expanded'
    with zipfile.ZipFile(folder/ARCHIVE)as z:
        for k in z.namelist():assert save(expanded/k,z.read(k))==members[k]
    assert set(p.relative_to(expanded).as_posix()for p in expanded.rglob('*')if p.is_file())==set(members)
    assert all(pin(expanded/k,d)for k,d in members.items())
    meta=dict(ordered_plan=PLAN,plan=PL,version='0.2.3',code=sha(Path(__file__)),material=PIN,source=ROLL,origin=BASESHA,
        recipe=rec,method=pkg.assignment(files[pkg.RULEMOD],'NAME'),fold=info['label'],base=info['zip'],control=info['input'],
        web=WEB,relation=POST,claim=study.ft.CS,local=SEG,driver=DRIVER,reduction=REDUCE,hook=RUNTIME,mode='ordered+relation',
        option=payload['choice'],model=members['spanver/learn66.json'],manifest=members[MANIFEST],config=members[pkg.RULEMOD],
        files=len(files),bytes=len(blob),zip=sign,members=mhash,approved=approval,expanded=sum(len(x)for x in files.values()),
        limit=600000,zip_ok=len(blob)<=600000,compiler=sys.version.split()[0],zlib=zlib.ZLIB_RUNTIME_VERSION)
    seal(folder/'receipt.json',meta)
    assert meta['zip_ok']
    return meta

def twin(folder,old,signature,meta):
    root=read(old/'receipt.json',signature)
    assert root['code']==PRIMARY and root['base']==meta['base'] and root['fold']==meta['fold']
    assert root['config']!=meta['config']and root['control']==meta['control']
    prev=read(old/'members.json',root['members'])
    active=read(folder/'members.json',meta['members'])
    assert set(active)==set(prev)and len(active)==126
    assert {k for k,v in prev.items()if v!=active[k]}=={MANIFEST,'README.txt',pkg.RULEMOD,'spanver/learn66.json','spanver/local66.py'}
    for name,token in prev.items():pin(old/'expanded'/name,token)
    return dict(source=signature,configuration=root['config'],files=len(prev),unchanged=121)
def folds(sig,code,key):
    assert re.fullmatch('o[0-9]+',key)
    authorized(code);dec,material=loadset(sig)
    weights=order.verified(dec)
    rows={}
    for s in study.SC:
        for k in range(5):
            label=study.safe_idx(s,k);target=label+'-fixed'
            raw,info=core.base(label)
            heads=reduce(weights[label])
            rec=dict(mode='fixed',test=False,full=False,fold=label,decision=sig,weights=dec['weights'][label],index=452,
                primary=TRAINKEY,binding=code)
            path=SHIP/'folds'/key/target
            meta=publish(path,rec,raw,info,heads,'ordered-452')
            anchor=material['releases'][target]
            control=twin(path,SHIP/'folds/w1'/target,anchor['receipt'],meta)
            rows[target]=dict(receipt=sha(path/'receipt.json'),zip=meta['zip'],bytes=meta['bytes'],weights=meta['model'],
                    label=label,base=control,trained=dec['weights'][label])
            print('Packed',label,meta['bytes'],now(),flush=True)
    assert len(rows)==10
    print('Independent folds',seal(SHIP/'folds'/key/'proof.json',dict(program=sha(Path(__file__)),decision=sig,lock=code,
                 releases=rows,utc=now())))
def portable(dec,study_sha,full_sha):
    x=read(W/'full.json',full_sha)
    assert x['selection']==DKEY and x['receipt']==study_sha and tuple(x['options'])==OPTION
    assert x['program']==dec['program']
    report=read(W/'complete.json',study_sha)
    assert report['selection']==DKEY and not any(report[k]for k in ('val','M7','M8','held'))
    data=read(W/'weights/full0.json',x['weights'])
    assert data['parameters']==H(encode(data['weights']))and data['selection']==BEFORE
    part=data['partition'];assert part['s']=='full'and part['sizes']==[551,0,0]and not part['intersections']
    assert data['start']==dec['start']
    return x,reduce(data['weights'])
def full(sig,code,study_sha,full_sha,confirm,package):
    assert re.fullmatch('p[2-9][0-9]*',package)
    authorized(code)
    dec,report=loadset(sig)
    old=read(SHIP/'full/p1/proof.json',confirm)
    assert old['decision']==TRAINKEY and old['identical']and old['code']==PRIMARY
    selected,small=portable(dec,study_sha,full_sha)
    data=study.ensure(PACK/'portable.json',small)
    recipe=dict(mode='fixed',test=False,full=True,fold='full',decision=sig,weights=selected['weights'],confirmation=study_sha,
            learned=full_sha,portable=data,index=452,binding=code,primary=TRAINKEY,anchor=confirm)
    folder=SHIP/'full'/package
    copies=[];twins=[]
    for i in (1,2):
        raw,info=core.base('full')
        dst=folder/str(i)
        copies.append(publish(dst,recipe,raw,info,small,'ordered-452'))
        twins.append(twin(dst,SHIP/'full/p1'/str(i),old['receipt'],copies[-1]))
        assert copies[-1]['model']==data
    assert twins[0]==twins[1]and copies[0]==copies[1]and (folder/'1'/ARCHIVE).read_bytes()==(folder/'2'/ARCHIVE).read_bytes()
    assert sha(folder/'1/receipt.json')==sha(folder/'2/receipt.json')
    print('Ordered full ZIP',seal(folder/'proof.json',dict(code=sha(Path(__file__)),utc=now(),decision=sig,full=full_sha,
           receipt=sha(folder/'1/receipt.json'),identical=True,package=package,info=copies[0],anchor=twins[0],lock=code)),
           copies[0]['zip'],copies[0]['bytes'])
if __name__=='__main__':
    cmd,*args=sys.argv[1:]
    {'register':register,'folds':folds,'full':full}[cmd](*args)
