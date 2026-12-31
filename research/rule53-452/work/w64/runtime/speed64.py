"""Static and ordinary packaging with shared token features. Always retain original plugin sources."""
from pathlib import Path
import sys
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import *
import link64,portlink64,decimals64 as codec64,dispatch64
import re
import e2cache64 as e2
MODES=('V1','V2','V3')


TRIM=('spanver/ranker_weights.json','spanver/model_head.json')
NOTICE=('В ranker_weights.json и model_head.json убраны только пробельные символы вне строк. '
        'Имена, типы, порядок, числовые и строковые значения сохранены.\n').encode('utf8')
# Byte tokenization is independent of Unicode width. JSON strings remain byte-identical.
LEX=re.compile(rb'"(?:[^"\\]|\\.)*"|-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?|true|false|null|[][{}:,]|[ \r\n\t]+')
def significant(raw):
    found=[]
    pos=0
    for m in LEX.finditer(raw):
        if pos!=m.start():raise ValueError('Unrecognized JSON character')
        pos=m.end()
        if raw[m.start()] not in b' \r\n\t':found.append(m.group())
    if pos!=len(raw):raise ValueError('Truncated JSON')
    return found
def trim_legacy(files):
    result={}
    for k in TRIM:
        raw=files[k]
        values=json.loads(raw)
        tokens=significant(raw)
        target=b''.join(tokens)
        if significant(target)!=tokens or codec64.exact_json(json.loads(target))!=codec64.exact_json(values):
            raise ValueError('Changing legacy parameters is forbidden')
        files[k]=target
        result[k]=dict(source=sha(raw),target=sha(target),source_bytes=len(raw),
           target_bytes=len(target),tokens=len(tokens),canonical_sha=sha(codec64.exact_json(values)))
    return result

SINGLE_STAMP="""def _stamp(path):
    import stat
    x=path.lstat()
    if stat.S_ISLNK(x.st_mode):raise ValueError('Недопустимая ссылка на файл модели.')
    if not stat.S_ISREG(x.st_mode):raise ValueError('Ожидается обычный файл модели.')
    return (x.st_size,x.st_mtime_ns,x.st_ctime_ns,x.st_ino)

"""

def transform64(product,sources,mode):
    if mode not in MODES:raise ValueError(mode)
    source=link64.common(product)
    linked={'mode':mode,'short_entry63_import':portlink64.e2_dependency(sources),
            'source_sha':sha(product),'regex':{'static_expressions':0}}
    if mode!='U0':
        history=portlink64.records(sources)
        extra=''
        if dispatch64.patterns(history):extra,linked['regex']=dispatch64.regex_program(history)
        source=dispatch64.reuse(source)
        source=link64.union(source,history,extra)
        linked['order']=list(history)
        linked['deps']={k:v[1] for k,v in history.items()}
        i=source.index('def _stamp(path):')
        j=source.index('def _verified(',i)
        source=source[:i]+SINGLE_STAMP+source[j:]
    if mode=='S2':
        helper=read(HOME/'decimals64.py').decode('utf8')
        helper=helper[helper.index('def _unpack64('):helper.index('def encode(')]
        for a,b in [('json.loads(zlib.decompress(payload))','_unpack64(zlib.decompress(payload))'),
                    ('_check_config(json.loads(raw))','_check_config(_unpack64(raw))')]:
            assert source.count(a)==1
            source=source.replace(a,b)
        source=source.replace('model64.json.z','model64.bin.z')
        source+='\n'+helper
    compile(source,'spanver/product.py','exec',dont_inherit=True,optimize=0)
    return source.encode('utf8'),linked


def check_plan():
    assert shafile(HOME/'plan-link.md')==link64.PLAN
    assert shafile(HOME/'plan-technical.md')==dispatch64.PLAN
    assert shafile(HOME/'plan-universal.md')==codec64.PLAN
    assert shafile(HOME/'plan-size.md')==codec64.SIZE_PLAN
    assert shafile(HOME/'plan-speed.md')==e2.PLAN

def once(plugin,model,theta,name,root=SOURCE,demo=False,mode="V3"):
    check()
    files=initial(root)
    prior=sha(listing(files))
    details={}
    if mode in ('V2','V3'):
        files['spanver/entry63.py'],details=e2.generate(files['spanver/entry63.py'])
    if mode=='V3':
        if set(plugin)!={'plugin64.py','xs64.py','sem64.py'} or list(model['recipe'])!=[1,0,0.,0.,None,-1]:
            raise ValueError('Expected the declared XS-0 module set and recipe')
        plugin=dict(plugin)
        plugin['plugin64.py']=e2.ADAPTER
    extra=plugin_sources(plugin,files)
    cfg=wrapper.configuration64(json_value(model),theta,name)
    if 'theta' in cfg['model'] and cfg['model']['theta']!=cfg['theta']:
        raise ValueError('Plugin model theta differs from this fold')
    container='C' if mode=='S2' else 'J'
    canonical,raw,packed=codec64.encode(cfg,container)
    product=wrapper.generated(files['spanver/product.py'],sha(packed),sha(raw),name)
    check_plan()
    product,linked=transform64(product,extra,mode)
    files['spanver/product.py']=product
    files['spanver/web.py']=web64.build(files['spanver/web.py'])
    files['spanver/__init__.py']=('__version__ = "'+VERSION+'"\n').encode('ascii')
    files['spanver/model64.bin.z' if mode=='S2' else 'spanver/model64.json.z']=packed
    files.update(extra)
    acceleration={'spanver/product.py':product,'spanver/entry63.py':files['spanver/entry63.py']}
    if mode=='U0':acceleration.update(extra)
    generated={v:bytecode(acceleration,v) for v in CPYTHONS}
    versions=list(CPYTHONS)
    omitted=['splits.json']
    attempts=[]
    for drop in (None,):
        if drop in LEGACY:
            files.pop('spanver/'+drop)
            omitted.append(drop)
        elif drop:versions.remove(drop)
        selected=dict(files)
        compacted=trim_legacy(selected)
        for v in versions:selected.update(generated[v])
        selected['README.txt']=text_guide(name,omitted,versions,demo)
        if linked['short_entry63_import']:
            selected['README.txt']+='В короткой ветви этот модуль явно использует внутренние функции E2.\n'.encode('utf8')
        selected['README.txt']+=('Формат числовых данных '+container+'.\n').encode('utf8')
        assert all('spanver/'+k in selected for k in ('ranker_weights.json','model_head.json','entry63.py'))
        selected['README.txt']+=NOTICE
        if details:
            selected['README.txt']+='Заголовок entry63.py содержит проверяемые таблицы для двух ABI Python. Формулы E2 сохранены.\n'.encode('utf8')
        if mode=='V3':
            selected['README.txt']+='XS-0 передаёт пять уже вычисленных каналов в общий расчёт.\n'.encode('utf8')
        payload,contents=archive(selected)
        attempts.append(dict(bytes=len(payload),omitted=list(omitted),bytecode=list(versions)))
        if len(payload)<=CAP:break
    manifest=contents['SHA256SUMS.txt']
    code={n:sha(v) for n,v in contents.items() if n.endswith('.py')}
    meta=dict(version=VERSION,name=name,demo=bool(demo),schema=cfg['schema'],zip=sha(payload),zip_bytes=len(payload),
              zip_limit=CAP,zip_pass=len(payload)<=CAP,expanded=sum(map(len,contents.values())),count=len(contents),
              manifest=sha(manifest),source_listing=prior,calibration=wrapper.CI,entry63=sha(files['spanver/entry63.py']),original_entry63=wrapper.E2_SOURCE,
              web_original=web64.BASE,web=sha(files['spanver/web.py']),source_original=wrapper.ORIGINAL,
              product=sha(product),code=sha(json_bytes(code)),model_packed=sha(packed),model_bytes=len(packed),
              model_json=sha(canonical),content_sha=sha(raw),container=container,theta=sha(json_bytes(cfg['theta'])),plugin_model=sha(json_bytes(cfg['model'])),
              long=cfg['long'],limits=wrapper.LIMITS,plugin={k:sha(v) for k,v in extra.items()},
              bytecode=list(versions),attempts=attempts,version_build=sys.version.split()[0],zlib=zlib.ZLIB_RUNTIME_VERSION,
              plans=PINS,sources={n:shafile(HOME/n) for n in ['bundle64.py','interface64.py','budget64.py','byte64.py','web64.py']})
    meta.update(legacy_json=compacted,speed_plan=e2.PLAN,e2_cache=details,size_plan=codec64.SIZE_PLAN,link=linked,link_plan=link64.PLAN,dispatch_plan=dispatch64.PLAN,universal_plan=codec64.PLAN,
        link_programs={n:shafile(HOME/n) for n in ('speed64.py','e2cache64.py','link64.py','portlink64.py','dispatch64.py','sre64.py','decimals64.py','pack64.py')})
    return payload,meta

def make_zip(plugin,model,theta,name,root=SOURCE,demo=False,mode="V3"):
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
