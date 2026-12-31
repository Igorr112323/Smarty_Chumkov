"""Standard 0.4.1 archive with the reviewed bounded Unicode reader; XP example P6."""
from pathlib import Path
import sys,ast,importlib.util
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import *
from budget128 import task_limits
import p5pack64 as base
from p5pack64 import logic64,merged64,xm,fusion,auditlt64,project64,VERSIONS
from p4pack64 import standard_zip
PLAN='156e2234331be47fc2dcd9a0fda5286aefbd3268165403cd89c3a538fa513101'
P5='85adc920bda932c299584aaf0542e026418f110faacaa9a1b0ea82fae62d5159'
PARENT='7908603b33208a0871cf653bf10961e2e7c2398b824cf6c5f92eb0fdca0d6944'
RESULT='0eaefdc4466b3dc37241bd7691a7e7c863ba4a2b35d8d6083ca0459ecf1d6605'
CONVERTER='32c3a852b74623828e2ee95d12aedec46efc837da71baaf4fb690a75091fb597'
WEB='spanver/web.py'
COMPAT=HOME.parent/'webcompat'
SCRIPT=COMPAT/'build64.py'
MODES=('P6',)
def check_plan():
    check()
    base.check_plan()
    assert shafile(HOME/'plan-p6.md')==PLAN
    assert shafile(HOME/'p5pack64.py')=='df3ba3cbc18c8e9e480fb059dacfb9a428871c8b2b5157182c46d3e612d8aa74'
    assert shafile(SCRIPT)==CONVERTER and shafile(COMPAT/'web.py')==RESULT
def transform_page(source):
    check_plan()
    assert sha(source)==PARENT
    spec=importlib.util.spec_from_file_location('local_browser64',SCRIPT)
    adapter=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adapter)
    assert adapter.PARENT==PARENT and adapter.ORIGINAL==web64.BASE
    changed=adapter.build(source)
    assert sha(changed)==RESULT and changed==read(COMPAT/'web.py')
    assert changed==adapter.build(source)
    first=adapter.page(source)
    second=adapter.page(changed)
    def html(s):
        a,b=s.split('<script>')
        c,d=b.split('</script>')
        return a,d
    def program(raw):
        tree=ast.parse(raw)
        page,=[node for node in tree.body if isinstance(node,ast.Assign) and getattr(node.targets[0],'id','')=='PAGE']
        page.value=ast.Constant(value='')
        return ast.dump(tree)
    assert html(first)==html(second)
    assert program(source)==program(changed)
    assert all(x in second for x in ('points=Array.from(answer)',"points.slice(span.start,span.end+1).join('')",
        'if(answer.length<=4096)','const source=pointReader(answer)','const points=spanReader(answer)'))
    return changed,dict(original=web64.BASE,prior=PARENT,result=RESULT,converter=CONVERTER,
        html=sha(json_bytes(html(first))),delta=len(changed)-len(source),bytes=len(changed),page=sha(second.encode()))
def repackage(prior,meta,mode,root=SOURCE):
    """Recheck a locally built archive; replace only the reviewed JS and its digest."""
    assert meta['zip']==sha(prior) and meta['web']==PARENT
    with zipfile.ZipFile(io.BytesIO(prior)) as z:
        assert z.testzip() is None and len(z.namelist())==meta['count']
        before={k:z.read(k) for k in z.namelist()}
    files={k:v for k,v in before.items() if k!='SHA256SUMS.txt'}
    assert listing(files)==before['SHA256SUMS.txt'] and sha(listing(files))==meta['manifest']
    files[WEB],change=transform_page(files[WEB])
    packed,contents,choices=standard_zip(files,{})
    assert set(contents)==set(before)
    affected=sorted(k for k in before if before[k]!=contents[k])
    assert affected==['SHA256SUMS.txt',WEB]
    assert before['SHA256SUMS.txt'].replace((PARENT+'  '+WEB+'\n').encode(),(RESULT+'  '+WEB+'\n').encode())==contents['SHA256SUMS.txt']
    if meta['training_graph']:
        original=initial(root)
        graph=auditlt64.audit({**files,**{n:original[n] for n in auditlt64.LT}},root)
        assert graph==meta['training_graph']
    code={k:sha(v) for k,v in contents.items() if k.endswith('.py')}
    programs=dict(meta['link_programs'])
    programs['p6pack64.py']=shafile(HOME/'p6pack64.py')
    step=dict(bytes=len(packed),omitted=list(meta['attempts'][-1]['omitted']),bytecode=list(meta['bytecode']))
    new=dict(meta,zip=sha(packed),zip_bytes=len(packed),zip_pass=len(packed)<=CAP,
        expanded=sum(map(len,contents.values())),manifest=sha(contents['SHA256SUMS.txt']),
        web=RESULT,code=sha(json_bytes(code)),link=dict(meta['link'],mode=mode),
        without_reader=dict(mode=meta['link']['mode'],zip=meta['zip'],manifest=meta['manifest'],attempts=meta['attempts']),
        browser=change,reader_plan=PLAN,attempts=[step],compression=choices,link_programs=programs)
    new.pop('identical_rebuild',None)
    return packed,new
def once(plugin,model,theta,name,root=SOURCE,demo=False,mode='P6'):
    check_plan()
    if mode not in MODES:raise ValueError(mode)
    prior,meta=base.once(plugin,model,list(theta),name,root,demo,'P5')
    if demo and name=='TECH-XP-2982':assert meta['zip']==P5
    return repackage(prior,meta,mode,root)
def make_zip(plugin,model,theta,name,root=SOURCE,demo=False,mode="P6"):
    """Return (zip_bytes, metadata). Inputs are an explicit filename map, dict, list and string."""
    args=(plugin,model,list(theta),name,root,demo,mode)
    a,meta=once(*args)
    b,repeat=once(*args)
    assert a==b and meta==repeat
    return a,dict(meta,identical_rebuild=True)


def main():
    read_usage=task_limits()
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--folder',required=True,type=Path)
    p.add_argument('--files',nargs='+',required=True)
    p.add_argument('--model',required=True,type=Path)
    p.add_argument('--theta',required=True,type=Path)
    p.add_argument('--name',required=True)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--demo',action='store_true')
    p.add_argument('--mode',choices=MODES,required=True)
    args=p.parse_args()
    model=json.loads(read(args.model.resolve()))
    t=json.loads(read(args.theta.resolve()))
    if isinstance(t,dict):t=t['theta']
    plugin=plugin_files(args.folder,args.files)
    payload,meta=make_zip(plugin,model,t,args.name,demo=args.demo,mode=args.mode)
    folder=emit(args.out,payload,meta)
    print('Identical ZIP',meta['zip'],meta['zip_bytes'],'pass',meta['zip_pass'],folder,read_usage())
if __name__=='__main__':main()
