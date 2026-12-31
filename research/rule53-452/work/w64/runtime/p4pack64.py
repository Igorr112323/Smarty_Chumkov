"""XP P4. Deterministic standard ZIP with two source-checked CPython caches."""
from pathlib import Path
import sys,struct
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import *
import p3pack64 as base,standard64 as size,asset64
from p3pack64 import fusion,logic64,merged64,xm,auditlt64
from budget128 import task_limits
PLAN=asset64.PLAN
VERSIONS=list(size.VERSIONS)
SRC=size.SRC
MODES=('P4',)
ASSET='spanver/'+asset64.ASSET
def check_plan():
    check()
    base.check_plan()
    asset64.require()
def stream(data):
    best=(len(data),0,0,0,0,data)
    for level in (8,9):
        for mem in (8,9):
            for strategy in (zlib.Z_DEFAULT_STRATEGY,zlib.Z_FILTERED):
                obj=zlib.compressobj(level,zlib.DEFLATED,-15,mem,strategy)
                packed=obj.compress(data)+obj.flush()
                assert zlib.decompress(packed,-15)==data
                best=min(best,(len(packed),8,level,mem,strategy,packed))
    return best
def standard_zip(files,cache):
    files=dict(files)
    assert 'SHA256SUMS.txt' not in files
    files['SHA256SUMS.txt']=listing(files)
    assert len(files)==len({n.casefold() for n in files})<65535
    body=bytearray()
    directory=bytearray()
    choices={}
    y,month,d,h,minute,s=STAMP
    dt=h<<11|minute<<5|s//2
    dd=(y-1980)<<9|month<<5|d
    for name,data in sorted(files.items()):
        assert name.isascii() and '..' not in name and '\\' not in name and ':' not in name and not name.startswith('/')
        b=name.encode('ascii')
        key=sha(data)
        if key not in cache:cache[key]=stream(data)
        length,method,level,mem,strategy,blob=cache[key]
        choices[name]=[method,length,level,mem,strategy]
        assert (zlib.decompress(blob,-15) if method==8 else blob)==data
        footer=(20,0,method,dt,dd,zlib.crc32(data),len(blob),len(data),len(b),0)
        start=len(body)
        body.extend(struct.pack('<IHHHHHIIIHH',0x04034b50,*footer)+b+blob)
        directory.extend(struct.pack('<IHHHHHHIIIHHHHHII',0x02014b50,(3<<8)|20,*footer,0,0,0,0o100644<<16,start)+b)
    last=struct.pack('<IHHHHIIH',0x06054b50,0,0,len(files),len(files),len(directory),len(body),0)
    raw=bytes(body)+bytes(directory)+last
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.namelist()==sorted(files) and z.testzip() is None
        for item in z.infolist():
            assert item.date_time==STAMP and item.compress_type in (0,8) and z.read(item)==files[item.filename]
    return raw,files,choices
def once(plugin,model,theta,name,root=SOURCE,demo=False,mode='P4'):
    check_plan()
    if mode not in MODES:raise ValueError(mode)
    prior,meta=base.once(plugin,model,list(theta),name,root,demo,'P3')
    assert meta['zip']==sha(prior) and not meta['training_graph']
    if demo and name=='TECH-XP-2982':assert meta['zip']==size.ZIP
    with zipfile.ZipFile(io.BytesIO(prior)) as z:
        assert z.testzip() is None
        files={k:z.read(k) for k in z.namelist() if k!='SHA256SUMS.txt' and not k.endswith('.pyc')}
    product,asset,details=asset64.combine(files[SRC].decode('utf8'))
    assert details['source']==meta['product'] and ASSET not in files
    files[SRC]=product
    files[ASSET]=asset
    previous=text_guide(name,['splits.json'],['3.10.11'],demo)
    assert files['README.txt'].startswith(previous)
    suffix=files['README.txt'][len(previous):]
    suffix+=('Ресурс runtime64.z содержит общие константы и таблицы шаблонов. При иной версии работает обычный re.compile.\n'
             'Кэш 3.12.14 создан с -X no_debug_ranges. Строки ошибок сохраняются без точных диапазонов.\n').encode('utf8')
    cp10=bytecode({SRC:product},VERSIONS[0])
    cp12=size.smaller(product)
    assert len(cp10)==len(cp12)==1 and not set(cp10)&set(cp12)
    cache={}
    graph=None
    attempts=[]
    omitted=['splits.json']
    for trim in (False,True):
        if trim:
            graph=auditlt64.audit(files,root)
            assert graph['isolated']
            omitted.extend(graph['removed'])
        selected={k:v for k,v in files.items() if not trim or k not in graph['removed']}
        selected.update(cp10)
        selected.update(cp12)
        selected['README.txt']=text_guide(name,omitted,VERSIONS,demo)+suffix
        raw,contents,strategy=standard_zip(selected,cache)
        attempts.append(dict(bytes=len(raw),omitted=list(omitted),bytecode=VERSIONS))
        if len(raw)<=CAP:break
    original=initial(root)
    assert all(contents['spanver/'+k]==original['spanver/'+k] for k in RESOURCES)
    assert all(contents[k]==v for k,v in files.items() if k!='README.txt' and k not in omitted)
    assert sha(contents['spanver/model64.json.z'])==meta['model_packed']
    code={k:sha(v) for k,v in contents.items() if k.endswith('.py')}
    programs=dict(meta['link_programs'])
    programs.update({f:shafile(HOME/f) for f in ('p4pack64.py','asset64.py','standard64.py')})
    meta.update(zip=sha(raw),zip_bytes=len(raw),zip_pass=len(raw)<=CAP,count=len(contents),
        expanded=sum(map(len,contents.values())),manifest=sha(contents['SHA256SUMS.txt']),
        product=sha(product),code=sha(json_bytes(code)),link=dict(meta['link'],mode=mode),
        base_form=dict(mode='P3',zip=meta['zip'],product=meta['product'],manifest=meta['manifest']),
        bytecode=VERSIONS,bytecode_no_debug_ranges=['3.12.14'],asset=details,shared_plan=PLAN,
        attempts=attempts,training_graph=graph,compression=strategy,link_programs=programs)
    return raw,meta
def make_zip(plugin,model,theta,name,root=SOURCE,demo=False,mode="P4"):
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
