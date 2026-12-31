"""Produce reversible ZIP files from the fixed W65 fold packs and W66 reservations."""
from control66 import *
import ast,zipfile,zlib,importlib.util
PIN='0abcc39cb6714c43b0f6466fbd1e031db6208f5c90d337dcf7e530e5518394cf'
ROLL='2ee6a48217857873b76fe4f9245e84205ce2106ce16f9ebeac801fb1a90c2a0b'
CODE='7d5d60c40c37591d2622bb38a52e18f07cb2114899e2dff277a2bf03aceed2dc'
POST='8b4727f1a46f564051452d3cb86dc49bac6a27a479cd65fb9a3c0109c2daf116'
POLICY='c8bcf9507bbfc0c26c4ff5521c932e86164bb04453e281c680f05a3c51060637'
TECH='1ac6264fa6acc3f86da294c8086ff7a2171bcbb20a437aca3a936e7ee3dacd67'
RUNTIME='deb1f6a0da2e97a0bc3534ac988754e10dac40137d10690c704e6f38c9e49a34'
pin(R/'materials66.py',PIN);pin(R/'search66.py',CODE)
import materials66 as pkg
import search66 as study
from materials66 import ARCHIVE,MANIFEST,SHIP,WEB,PAGE,PL,zip_bytes,manifest,index,H
def base(label):
    fixed=read(SHIP/'check1.json',ROLL)
    assert fixed['setup']==PL and fixed['script']==PIN
    raw,info=pkg.prepare(label)
    assert info==fixed['records'][label]['proof']and H(zip_bytes(raw))==fixed['records'][label]['digest']
    return raw,info
def compiled(path):
    content=pin(path[0],path[1]).read_bytes()
    return content.decode()
def render_source():
    pin(R/'relation/plan.md',POLICY);pin(R/'relation/transfer/plan.md',TECH)
    rel=compiled((R/'relation/relation66b.py',POST))
    first=rel[:rel.index('if __package__')]
    rest=rel[rel.index('def norm('):]
    # Resolve only the constant vocabulary. Equality with the previous module is asserted below.
    data=pin(BASE/'spanver/facts65.py','bc335eb5de2f9f5838695af4ace898bd27bb8fbc09abd3fdc58184f50be49ad8').read_bytes()
    wanted=set(node.attr for node in ast.walk(ast.parse(rel))if isinstance(node,ast.Attribute)and isinstance(node.value,ast.Name)and node.value.id=='bank')
    assert wanted=={'_MONTHS','_LOC','_DAYS','_CARD','_UNITS','_PAIRS'}
    literal='class bank:\n'+''.join('    '+key+'='+repr(pkg.assignment(data,key))+'\n'for key in sorted(wanted))
    unit=first+literal+rest
    tree=ast.parse(unit)
    cl,=[n for n in tree.body if isinstance(n,ast.ClassDef)]
    assert {n.targets[0].id:ast.literal_eval(n.value)for n in cl.body}=={key:pkg.assignment(data,key)for key in wanted}
    assert [ast.dump(n)for n in tree.body if isinstance(n,ast.FunctionDef)]==[ast.dump(n)for n in ast.parse(rel).body if isinstance(n,ast.FunctionDef)]
    score=compiled((R/'learn/local66.py',study.LOCAL))
    thin=score[:score.index('if __package__')]+'from . import claim66\n'+score[score.index('LEX='):]
    assert [ast.dump(n)for n in ast.parse(thin).body if isinstance(n,ast.FunctionDef)]==[ast.dump(n)for n in ast.parse(score).body if isinstance(n,ast.FunctionDef)]
    return {'spanver/relation66.py':unit.encode(),'spanver/local66.py':thin.encode(),'spanver/claim66.py':
            pin(R/'judgment/claim66.py',study.ft.CS).read_bytes()}
def make(raw,payload,variant):
    opt=tuple(payload['choice'])
    assert opt in study.MENU and opt[0]in ('base','L','D')
    assert (opt[0]=='base')==(payload['heads']is None)
    assert re.fullmatch('[a-z0-9-]+',variant)
    f=dict(raw)
    f.update(render_source())
    weights=encode(payload)+b'\n'
    f['spanver/learn66.json']=weights
    name='rule53-'+variant
    old=f[pkg.RULEMOD].decode('utf-8')
    arm=old.replace("NAME = 'rule53-vessel-2'","NAME = "+repr(name)).replace('def transform(spans,answer,document,*,after=None):','def _vessel66(spans,answer,document,*,after=None):')
    arm+='\nOPTION66='+repr(opt)+'\nMODEL66='+repr(H(weights))+'\n'+compiled((SHIP/'entry66.part',RUNTIME))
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
    meta=dict(plan=PL,version='0.2.3',code=sha(Path(__file__)),material=PIN,source=ROLL,origin=BASESHA,
        recipe=rec,method=pkg.assignment(files[pkg.RULEMOD],'NAME'),fold=info['label'],base=info['zip'],control=info['input'],
        web=WEB,relation=POST,claim=study.ft.CS,local=study.LOCAL,driver=CODE,hook=RUNTIME,mode='claim+relation',
        option=payload['choice'],model=members['spanver/learn66.json'],manifest=members[MANIFEST],config=members[pkg.RULEMOD],
        files=len(files),bytes=len(blob),zip=sign,members=mhash,approved=approval,expanded=sum(len(x)for x in files.values()),
        limit=600000,zip_ok=len(blob)<=600000,compiler=sys.version.split()[0],zlib=zlib.ZLIB_RUNTIME_VERSION)
    seal(folder/'receipt.json',meta)
    assert meta['zip_ok']
    return meta
def dry(label,number):
    assert re.fullmatch('s[0-9]{2}',number)and label in ['full','v70','gkf2']
    from synthetic66 import fake
    g,rows,_=fake()
    heads,_=study.train(g,rows,list(range(len(g))))
    raw,info=base(label)
    for code in ['O','V']:
        choice=('D',36,code,.25,.36,.65,3)
        fake_model=dict(choice=choice,heads=heads['D36'])
        rec=dict(mode='synthetic',test=True,full=False,fold=label,signed=H(encode(fake_model)))
        parent=SHIP/'synthetic'/number/(label+code)
        copies=[publish(parent/str(i),rec,raw,info,fake_model,'illustration-'+code.lower())for i in (1,2)]
        assert copies[0]==copies[1]
        print(label,code,copies[0]['zip'],copies[0]['bytes'],sha(parent/'1/receipt.json'))
def choose_payload(dec,weights,s,k,mode):
    pos=dec['fixed']['portable']if mode=='fixed'else dec['nested'][s]['portable'][k]
    assert mode in ('fixed','nested')and pos in study.POOLS['portable']
    par=study.MENU[pos];label=study.safe_idx(s,k)
    heads=weights[label][study.model_key(*par[:2])]if par[0]!='base'else None
    return pos,dict(choice=par,heads=heads)
def folds(sig,key):
    assert re.fullmatch('w[0-9]+',key)
    d=study.locked(sig);weights=study.load(d)
    rows={}
    for s in study.SC:
        for k in range(5):
            label=study.safe_idx(s,k)
            raw,info=base(label)
            for mode in ('fixed','nested'):
                tag=label+'-'+mode
                j,payload=choose_payload(d,weights,s,k,mode)
                path=SHIP/'folds'/key/tag
                rec=dict(mode=mode,test=False,full=False,fold=label,decision=sig,weights=d['weights'][label],index=j)
                meta=publish(path,rec,raw,info,payload,'statement-'+str(j))
                rows[tag]=dict(receipt=sha(path/'receipt.json'),zip=meta['zip'],bytes=meta['bytes'],weights=meta['model'],label=label)
            print('Fold ZIP',label,now(),flush=True)
    print('All folds',seal(SHIP/'folds'/key/'proof.json',dict(program=sha(Path(__file__)),decision=sig,releases=rows,utc=now())))
def full(sig,claim,package):
    assert re.fullmatch('p[0-9]+',package)
    d=study.locked(sig)
    manifest=read(study.L/'full.json',claim)
    assert manifest['decision']==sig and manifest['program']==study.setup()
    payload=read(study.L/'portable.json',manifest['portable'])
    j=d['fixed']['portable']
    assert list(study.MENU[j])==payload['choice']
    recipe=dict(mode='fixed',test=False,full=True,fold='full',decision=sig,weights=manifest['weights'],
        confirmation=manifest['study'],learned=claim,portable=manifest['portable'],index=j)
    folder=SHIP/'full'/package
    copies=[]
    for i in (1,2):
        raw,info=base('full')
        copies.append(publish(folder/str(i),recipe,raw,info,payload,'statement-'+str(j)))
    assert copies[0]==copies[1]and (folder/'1'/ARCHIVE).read_bytes()==(folder/'2'/ARCHIVE).read_bytes()
    assert sha(folder/'1/receipt.json')==sha(folder/'2/receipt.json')
    print('Full ZIP',seal(folder/'proof.json',dict(code=sha(Path(__file__)),utc=now(),decision=sig,full=claim,
        receipt=sha(folder/'1/receipt.json'),identical=True,package=package,info=copies[0])),copies[0]['zip'],copies[0]['bytes'])
if __name__=='__main__':
    command,*args=sys.argv[1:]
    {'dry':dry,'folds':folds,'full':full}[command](*args)
