"""XP P5. Deterministic standard ZIP with two source-checked CPython caches."""
from pathlib import Path
import sys,struct
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import *
import p4pack64 as base,standard64 as size,asset64,project64
from p3pack64 import fusion,logic64,merged64,xm,auditlt64
from budget128 import task_limits
PLAN=project64.PLAN
VERSIONS=list(size.VERSIONS)
SRC=size.SRC
MODES=('P5',)
ASSET='spanver/'+asset64.ASSET
def check_plan():
    check()
    base.check_plan()
    project64.require()
def once(plugin,model,theta,name,root=SOURCE,demo=False,mode='P5'):
    check_plan()
    if mode not in MODES:raise ValueError(mode)
    prior,meta=base.once(plugin,model,list(theta),name,root,demo,'P4')
    assert meta['zip']==sha(prior)
    example=demo and name=='TECH-XP-2982'
    if example:assert meta['zip']==project64.ZIP
    with zipfile.ZipFile(io.BytesIO(prior)) as z:
        assert z.testzip() is None
        files={k:z.read(k) for k in z.namelist() if k!='SHA256SUMS.txt' and not k.endswith('.pyc')}
    product,details=project64.transform(files[SRC],files[ASSET],example)
    assert details['source']==meta['product'] and sha(files[ASSET])==meta['asset']['payload']
    files[SRC]=product
    cp10=bytecode({SRC:product},VERSIONS[0])
    cp12=size.smaller(product)
    assert len(cp10)==len(cp12)==1 and not set(cp10)&set(cp12)
    cache={}
    graph=None
    attempts=[]
    omitted=['splits.json']
    original=initial(root)
    old=meta['attempts'][-1]['omitted']
    previous=text_guide(name,old,VERSIONS,demo)
    assert files['README.txt'].startswith(previous)
    suffix=files['README.txt'][len(previous):]
    if meta['training_graph']:
        assert set(meta['training_graph']['removed'])==set(auditlt64.LT)
        files.update({n:original[n] for n in auditlt64.LT})
    for trim in (False,True):
        if trim:
            graph=auditlt64.audit(files,root)
            assert graph['isolated']
            omitted.extend(graph['removed'])
        selected={k:v for k,v in files.items() if not trim or k not in graph['removed']}
        selected.update(cp10)
        selected.update(cp12)
        selected['README.txt']=text_guide(name,omitted,VERSIONS,demo)+suffix
        raw,contents,strategy=base.standard_zip(selected,cache)
        attempts.append(dict(bytes=len(raw),omitted=list(omitted),bytecode=VERSIONS))
        if len(raw)<=CAP:break
    assert all(contents['spanver/'+k]==original['spanver/'+k] for k in RESOURCES)
    assert all(contents[k]==v for k,v in files.items() if k!='README.txt' and k not in omitted)
    assert sha(contents['spanver/model64.json.z'])==meta['model_packed']
    code={k:sha(v) for k,v in contents.items() if k.endswith('.py')}
    programs=dict(meta['link_programs'])
    programs.update({f:shafile(HOME/f) for f in ('p5pack64.py','project64.py')})
    meta.update(zip=sha(raw),zip_bytes=len(raw),zip_pass=len(raw)<=CAP,count=len(contents),
        expanded=sum(map(len,contents.values())),manifest=sha(contents['SHA256SUMS.txt']),
        product=sha(product),code=sha(json_bytes(code)),link=dict(meta['link'],mode=mode),
        input_form=dict(mode='P4',zip=meta['zip'],product=meta['product'],manifest=meta['manifest']),
        projection=details,projection_plan=PLAN,attempts=attempts,training_graph=graph,
        compression=strategy,link_programs=programs)
    return raw,meta
def make_zip(plugin,model,theta,name,root=SOURCE,demo=False,mode="P5"):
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
