"""Read-only C65.3 format checks. No archive member imports or client startup."""
import sys,ast,hashlib
from pathlib import Path
TOP=Path(__file__).resolve().parent
if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode and sys.flags.no_site and sys.flags.utf8_mode):
    raise RuntimeError('Use -I -B -S -X utf8')
if TOP!=Path('F:/Smarty_Chumkov_work/work/w65/clients/c653'):raise RuntimeError('root')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if sha(TOP/'run65.py')!='86cc4815dce2b88e001e45ebddf4d5583fa2ec827676584c09cd6a2f2cb2037b':raise RuntimeError('controller')
def values(text,field):
    return next(ast.literal_eval(n.value) for n in ast.parse(text).body if isinstance(n,ast.Assign) and n.targets[0].id==field)
pins=values((TOP/'run65.py').read_bytes(),'PIN')
for file,h in pins.items():
    p=TOP/file
    if p.resolve()!=p or p.stat().st_nlink!=1 or sha(p)!=h:raise RuntimeError(file)
for file in ('run65.py','static65.py',*[p for p in pins if p.endswith('.py')]):
    src=(TOP/file).read_bytes()
    compile(src,file,'exec',dont_inherit=True)
    ast.parse(src,filename=file,feature_version=(3,10))
sys.path.insert(0,str(TOP))
from integrity65 import *
from tape65 import *
import copy
from probe65 import exact_public,expected_result,compare,stale_controls,stable
def main():
    sys.addaudithook(net_guard)
    need(sys.version_info[:3] in ACTUAL.values() and H(Path(sys.executable).read_bytes()) in PY.values(),'interpreter')
    need(sha(TOP.parent/'c652/run65.py')==read(TOP/'registration.json')['prior'],'historic controller')
    original=strict(local(HERE/'members65.json',REGISTERED))
    need(len(original)==96,'origin')
    names=[INDEX,'README.txt','spanver/logic65.py','spanver/tight65.py','spanver/frame65.py','spanver/gate65b.py',
           'spanver/dual65.py',FEATURE,'spanver/product.py','spanver/evidence34.py','spanver/ranker_weights_v26.zlib',
           'spanver/model_head.json','spanver/_rules53/rule53.py','spanver/_rules53/map65.json','spanver/_rules53/vector65.zlib']
    # Deliberately synthetic strings, not hashes derived from a candidate.
    changes={k:('%064x'%(v+1)) for v,k in enumerate(names)}
    test='c'*64
    plan=dict(schema='client-delta.2',baseline=BASE_SHA,zip=test,files=changes)
    expanded,diff=exact_delta(original,plan,test)
    need(diff==changes and set(expanded)==set(original)|set(changes),'positive names')
    exact_names(list(expanded),expanded)
    failures=[]
    def deny(label,fn):
        try:fn()
        except ValueError as e:
            failures.append([label,str(e)])
            return
        raise AssertionError('bad declaration accepted '+label)
    def edit(files):
        return exact_delta(original,dict(plan,files=files),test)
    for name in sorted(LOCKED):
        deny('immutable '+name,lambda:edit({**changes,name:'9'*64}))
    for omit in (INDEX,FEATURE,'spanver/product.py'):
        deny('missing '+omit,lambda:edit({k:v for k,v in changes.items() if k!=omit}))
    for bad in ('spanver/*.py','spanver/_rules53/other/file.py','spanver/other/a.py','spanver/model.pkl','spanver/z.pyc',
                'spanver/splits.json','unexpected.json','../out.py','spanver/CON.py','spanver/CLI.py','spanver/over.csv','spanver/token.py:alt'):
        deny('forbidden declaration '+bad,lambda:edit({**changes,bad:'7'*64}))
    for i,bad in enumerate([None,'',0,'ABC','B'*64,'9'*63,'9'*65]):
        deny('bad sha '+str(i),lambda:edit({**changes,FEATURE:bad}))
    deny('unchanged hash',lambda:edit({**changes,INDEX:original[INDEX]}))
    deny('wrong approved zip',lambda:exact_delta(original,plan,'d'*64))
    deny('wrong baseline',lambda:exact_delta(original,dict(plan,baseline='b'*64),test))
    deny('extra name',lambda:exact_names([*expanded,'spanver/unapproved.py'],expanded))
    deny('omitted name',lambda:exact_names([k for k in expanded if k!=FEATURE],expanded))
    deny('duplicate name',lambda:exact_names([*expanded,FEATURE],expanded))
    deny('repeated key',lambda:strict('{"files":{},"files":{}}'))
    sample='👁\tЛист\r\n12–34'
    fake=[(m.start(),m.end()-1,(1.,.5,1./3.,0,1)) for m in re.finditer(r'\S+',sample)]
    io1=io.BytesIO()
    demo=paired_tokens(sample,fake,io1)
    need(demo==check_tape(io1.getvalue(),sample,demo) and demo['tokens']==3,'row serialization')
    deny('wrong end',lambda:paired_tokens(sample,[(0,1,fake[0][2]),*fake[1:]]))
    deny('missing row',lambda:paired_tokens(sample,fake[:-1]))
    deny('missing channel',lambda:paired_tokens(sample,[(0,0,(1.,)*4),*fake[1:]]))
    deny('nonfinite channel',lambda:paired_tokens(sample,[(0,0,(float('nan'),)*5),*fake[1:]]))
    deny('wrong means',lambda:check_tape(io1.getvalue(),sample,dict(demo,token_feature_means=[0.]*5)))
    deny('wrong schema',lambda:validate_features(dict(demo,token_feature_schema='other'),sample))
    need(call_order(['select','transform','estimate','route','attach','summary']),'valid order')
    need(not call_order(['select','estimate','route','attach','transform','summary']),'invalid order')
    # Additions for C65.3. No import of spanver, no execution of candidate text.
    inherited=len(failures)
    need(inherited==41,'inherited controls')
    variant='demo-rotation-17'
    src="NAME='demo-rotation-17'\ndef transform():\n    return NAME\n"
    need(rule_name(src)==variant,'variant from literal')
    for label,body in [('missing NAME','def other():pass'),('repeated NAME',src+"NAME='demo-rotation-17'"),
                       ('nested change',src+"if True: NAME='demo-rotation-17'"),('deleted NAME',src+'del NAME'),
                       ('nonliteral NAME',"NAME='demo'+suffix"),('blank NAME',"NAME=' '"),
                       ('numeric NAME','NAME=11'),('indirect NAME',"ALIAS=NAME='other'"),
                       ('trailing space NAME',"NAME='demo-rotation-17 '")]:
        deny(label,lambda:rule_name(body))
    a,d=sample,'Лист'
    route='forest'
    fields=dict(demo,ai_share_raw=.125)
    spans=[dict(start=0,end=0,risk=.25,confidence=.75,type='example')]
    expected=expected_result(a,d,spans,.125,route,variant,fields)
    check=copy.deepcopy(expected)
    check['meta']['elapsed_ms']=4.0
    reference=dict(stable=stamp(expected),route=route,meta_path=route,rule_variant=variant)
    need(exact_public(check,a,d,route,variant,expected,spans)==stamp(expected),'positive public fields')
    need(compare(check,reference,a,d)['rule_variant']==variant,'client variant')
    need(compare(check,reference,a,d)['meta_path']==route,'client path')
    need(stale_controls(check,a,d,[],route,variant)==['n_spans','answer_risk','reliability'],'stale controls')
    missing=copy.deepcopy(check)
    del missing['meta']['path'],missing['meta']['rule_variant']
    need(stamp(stable(missing))!=stamp(expected),'old two-field omission cannot match')
    deny('both fields missing',lambda:exact_public(missing,a,d,route,variant,expected,spans))
    deny('source overwrites path',lambda:expected_result(a,d,spans,.125,route,variant,dict(fields,path=route)))
    deny('source overwrites variant',lambda:expected_result(a,d,spans,.125,route,variant,dict(fields,rule_variant=variant)))
    for name in ('path','rule_variant'):
        item=copy.deepcopy(check)
        del item['meta'][name]
        deny('missing meta.'+name,lambda:exact_public(item,a,d,route,variant,expected,spans))
        deny('missing client meta.'+name,lambda:compare(item,reference,a,d))
    for item_name,override in [
        ('different path',dict(path='alignment')),('different method',dict(method='ranker')),
        ('different route and path',dict(path='alignment',method='alignment')),('different NAME',dict(rule_variant='demo-rotation-16')),
        ('numeric path',dict(path=0)),('nullable variant',dict(rule_variant=None)),
        ('other metadata field',dict(new_flag=True)),('modified calibrated signal',dict(ai_share_raw=.5)),
        ('modified feature',dict(token_feature_means=[0.]*5)),('stale count',dict(n_spans=0)),('bad elapsed',dict(elapsed_ms=-1))]:
        item=copy.deepcopy(check)
        item['meta'].update(override)
        deny('direct '+item_name,lambda:exact_public(item,a,d,route,variant,expected,spans))
        deny('client '+item_name,lambda:compare(item,reference,a,d))
    deny('wrong independent route',lambda:exact_public(check,a,d,'ranker',variant,expected,spans))
    deny('wrong approved variant',lambda:exact_public(check,a,d,route,'demo-change',expected,spans))
    deny('wrong reference path',lambda:compare(check,dict(reference,meta_path='ranker'),a,d))
    deny('wrong client variant',lambda:compare(check,dict(reference,rule_variant='another'),a,d))
    deny('wrong transformed spans',lambda:exact_public(check,a,d,route,variant,expected,[]))
    alternate=copy.deepcopy(check)
    alternate['meta']['elapsed_ms']=17.25
    need(exact_public(alternate,a,d,route,variant,expected,spans)==reference['stable'],'only elapsed removed')
    need(strict_nonfeature(alternate)==strict_nonfeature(check),'ABI timing exclusion')
    for field in ('path','rule_variant'):
        alternate=copy.deepcopy(check)
        alternate['meta'][field]='other'
        need(strict_nonfeature(alternate)!=strict_nonfeature(check),'strict ABI fields')
    need(not any(x=='spanver' or x.startswith('spanver.') for x in sys.modules),'archive execution')
    record=dict(static=True,python='.'.join(map(str,sys.version_info[:3])),
        inherited=inherited,added=len(failures)-inherited,static_public_fields=['path','rule_variant'],
        proposed_names=len(names),negative=len(failures),rejections=failures,feature_width=5,position_controls=len(fake),
        source_count=len(pins)+2,programs=len([p for p in pins if p.endswith('.py')])+2,real_executions=0)
    print(js(record).decode())
if __name__=='__main__':main()
