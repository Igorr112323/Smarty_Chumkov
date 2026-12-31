"""Delay unused components and retain literal rule53 returns. No change to selector, matching or timing."""
from system65 import *
D=U/'lazy'
REGR='9ef1056c6b3489bc144d5929212297bec3b3df220ca889a674d28b6a49c46eca'
PRG=Path(__file__).resolve()
def verify():
    checkcache()
    assert sha(D/'registration.json')==REGR
    r=read(D/'registration.json')
    for n,h in r['pins'].items():assert sha(U/n)==h
    assert r['plan']==sha(D/'plan.md') and r['registration']==sha(U/'registration.json')
    return dict(source=sha(PRG),registration=REGR,pins=r['pins'],previous=deps())
def subset(data,names):
    source=data.decode('utf8')
    tree=ast.parse(source)
    table={s.name:s for s in tree.body if isinstance(s,(ast.FunctionDef,ast.ClassDef))}
    for s in tree.body:
        if isinstance(s,ast.Assign) and len(s.targets)==1 and isinstance(s.targets[0],ast.Name):
            table[s.targets[0].id]=s
    return '\n'.join(ast.get_source_segment(source,table[t])for t in names)+'\n'
def change(value,old,new):
    assert value.count(old)==1,old
    return value.replace(old,new)
def lean_evidence(files):
    code=files['spanver/evidence34.py'].decode('utf8')
    definitions=subset(files['spanver/support_windows.py'],('_WORD','_HEADER'))
    definitions+=subset(files['spanver/claim_inference.py'],('CLAIM','claims'))
    code=change(code,'from .claim_inference import claims\n',definitions)
    code=change(code,'from .compact_claims import align\n',
        'def align(answer,document):\n    from .compact_claims import align as shared_align\n    return shared_align(answer,document)\n')
    code=change(code,'from .support_windows import _HEADER, _SIGNALS, _WORD, divide, run\n','')
    target='def shape(answer, document, semantic=None):\n'
    code=change(code,target,target+'    from .support_windows import _SIGNALS, divide, run\n')
    code+='''\ndef __getattr__(name):
    if name in ('_SIGNALS','divide','run'):
        from . import support_windows
        return getattr(support_windows,name)
    raise AttributeError(name)
'''
    feat=files['spanver/feat65.py'].decode()
    feat=change(feat,'from .support_windows import _HEADER, _WORD','from .evidence34 import _HEADER, _WORD')
    return code.encode(),feat.encode()
def early_rule(files):
    spans=files['spanver/_rules53/rule53.py']
    frame=files['spanver/frame65.py']
    pre=subset(frame,('canon','is_word','literal'))
    pre+=subset(spans,('MERGE_G','MERGE_B','merge_adjacent'))
    direct=subset(frame,('distinct',))
    direct=direct[:direct.index('    parts=ev.claims(')]+'    return None\n'
    assert direct.count('    if ')==4
    direct=change(direct,'fix.rule53.merge_adjacent(','merge_adjacent(')
    direct=change(direct,'def distinct(raw,answer,document):',
                'def _direct(raw,answer,document):\n    from . import evidence34 as ev')
    prefix='\n'+pre+direct+'\n'
    source=files['spanver/rule53.py'].decode('utf8')
    args='def transform(spans,answer,document,*,after=None):\n'
    check='    immediate=_direct(spans,answer,document)\n    if immediate is not None:\n        return immediate if after is None else after(immediate,answer,document)\n'
    return change(source,args,prefix+args+check).encode('utf8')
def apply(files,meta):
    assert meta['route']=='index+request'
    rule=meta['family']
    before={p:H(v)for p,v in files.items()}
    files['spanver/evidence34.py'],files['spanver/feat65.py']=lean_evidence(files)
    if rule in ('width','style','focus','pair') and meta['index']!=0:
        files['spanver/rule53.py']=early_rule(files)
    delta={p:dict(before=before[p],after=H(v))for p,v in files.items()if before[p]!=H(v)}
    return files,dict(meta,route=meta['route']+'+lazy1',lazy=dict(code=sha(PRG),changes=delta))
def stage(files,meta):
    return apply(*request_scoped(files,meta))
def extra_data():
    orig=fiction()
    rows=[]
    for k in range(12):
        a=f'На верфи работают {31+k} человек. Баркас доставляет грузы в порт. Проезд на территорию открыт.'
        for new in [a,a.upper(),a.replace(' ', '  \n'),a.replace('открыт','закрыт'),a.replace('31', '31,0'),
           a.replace(str(31+k),str(90+k)),a.replace('в порт','по городу'),a+' В воскресенье море спокойное.',
           'Сведения приведены частично.','Эксперты не включили этот проект в доклад.']:
            rows.append((new,a))
    rows.extend([('17.','117.'),('2','2.5%'),('Работы не начаты.','Работы начаты.'),
                 ('Москва','Москва-река'),('с. 4','с. 42'),('Новости. '*100,'Выпуск. '*100),
                 ('Пункт согласован. '*250,'В версии договора нет такого пункта. '*201)])
    return orig+rows
def build(tag):
    assert re.fullmatch('l1[a-z0-9]*',tag)
    start=verify();out=D/tag
    old=CACHE/'i2';box=old/'copy-1'
    previous=read(old/'complete.json')['receipt']
    assert previous==read(box/'receipt.json') and previous['zip']==sha(box/'spanver-0.2.3+rule53.zip')
    pairs=extra_data()
    launch=once(out/'start.json',dict(utc=now(),control=start,baseline=previous['zip'],synthetic=True,cases=len(pairs),data=digest(pairs)))
    new=two_copies(out,'width',347,'index',stage)
    assert all(new['recipe'][n]==previous['recipe'][n]for n in ('method','index','settings','fold','model','D1','gate','fast','history'))
    assert new['web']==previous['web']
    results={};values={}
    for ver in VERSIONS:
        actual=candidate(out/'copy-1',ver,pairs,new)
        ref=candidate(box,ver,pairs,previous)
        x=actual.pop('outputs');y=ref.pop('outputs')
        assert actual['scalar_features']==ref['scalar_features']
        assert jbytes(x)==jbytes(y) and actual['paths']==ref['paths']
        results[ver]=once(out/(ver+'.json'),dict(utc=now(),input=launch,pre=ref,post=actual,digest=digest(x),equal=True))
        values[ver]=x
        print('Verified L1',ver,len(x),digest(x),flush=True)
    paired=compare_env(values)
    assert verify()==start
    print('Proof',once(out/'complete.json',dict(utc=now(),receipt=new,start=launch,proof=results,comparison=paired)),paired,flush=True)
if __name__=='__main__':build(*sys.argv[1:])
