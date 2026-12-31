"""Static and ordinary packaging with shared token features. Always retain original plugin sources."""
from pathlib import Path
import sys
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import *
import link64

def check_plan():
    assert shafile(HOME/'plan-link.md')==link64.PLAN

def once(plugin,model,theta,name,root=SOURCE,demo=False,mode="P1",transform=link64.generate):
    check()
    files=initial(root)
    prior=sha(listing(files))
    extra=plugin_sources(plugin,files)
    cfg,raw,packed=compiled_config(model,theta,name)
    product=wrapper.generated(files['spanver/product.py'],sha(packed),sha(raw),name)
    check_plan()
    product,linked=transform(product,extra,mode)
    files['spanver/product.py']=product
    files['spanver/web.py']=web64.build(files['spanver/web.py'])
    files['spanver/__init__.py']=('__version__ = "'+VERSION+'"\n').encode('ascii')
    files['spanver/model64.json.z']=packed
    files.update(extra)
    acceleration={'spanver/product.py':product}
    if mode=='P0':acceleration.update(extra)
    generated={v:bytecode(acceleration,v) for v in CPYTHONS}
    versions=list(CPYTHONS)
    omitted=['splits.json']
    attempts=[]
    for drop in (None,*LEGACY,'3.12.14','3.10.11'):
        if drop in LEGACY:
            files.pop('spanver/'+drop)
            omitted.append(drop)
        elif drop:versions.remove(drop)
        selected=dict(files)
        for v in versions:selected.update(generated[v])
        selected['README.txt']=text_guide(name,omitted,versions,demo)
        payload,contents=archive(selected)
        attempts.append(dict(bytes=len(payload),omitted=list(omitted),bytecode=list(versions)))
        if len(payload)<=CAP:break
    manifest=contents['SHA256SUMS.txt']
    code={n:sha(v) for n,v in contents.items() if n.endswith('.py')}
    meta=dict(version=VERSION,name=name,demo=bool(demo),schema=cfg['schema'],zip=sha(payload),zip_bytes=len(payload),
              zip_limit=CAP,zip_pass=len(payload)<=CAP,expanded=sum(map(len,contents.values())),count=len(contents),
              manifest=sha(manifest),source_listing=prior,calibration=wrapper.CI,entry63=wrapper.E2_SOURCE,
              web_original=web64.BASE,web=sha(files['spanver/web.py']),source_original=wrapper.ORIGINAL,
              product=sha(product),code=sha(json_bytes(code)),model_packed=sha(packed),model_bytes=len(packed),
              model_json=sha(raw),theta=sha(json_bytes(cfg['theta'])),plugin_model=sha(json_bytes(cfg['model'])),
              long=cfg['long'],limits=wrapper.LIMITS,plugin={k:sha(v) for k,v in extra.items()},
              bytecode=list(versions),attempts=attempts,version_build=sys.version.split()[0],zlib=zlib.ZLIB_RUNTIME_VERSION,
              plans=PINS,sources={n:shafile(HOME/n) for n in ['bundle64.py','interface64.py','budget64.py','byte64.py','web64.py']})
    meta.update(link=linked,link_plan=link64.PLAN,link_programs={n:shafile(HOME/n) for n in ('pack64.py','link64.py')})
    return payload,meta

def make_zip(plugin,model,theta,name,root=SOURCE,demo=False,mode="P1",transform=link64.generate):
    """Return (zip_bytes, metadata). Inputs are an explicit filename map, dict, list and string."""
    args=(plugin,model,list(theta),name,root,demo,mode,transform)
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
    p.add_argument('--mode',choices=('P0','P1'),required=True)
    args=p.parse_args()
    model=json.loads(read(args.model.resolve()))
    t=json.loads(read(args.theta.resolve()))
    if isinstance(t,dict):t=t['theta']
    plugin=plugin_files(args.folder,args.files)
    payload,meta=make_zip(plugin,model,t,args.name,demo=args.demo,mode=args.mode)
    folder=emit(args.out,payload,meta)
    print('Identical ZIP',meta['zip'],meta['zip_bytes'],'pass',meta['zip_pass'],folder,read_usage())
if __name__=='__main__':main()
