"""Static and ordinary packaging with shared token features. Preserve original sources externally and expose callable plugin64."""
from pathlib import Path
import sys
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import *
import link64,portlink64,codec64,dispatch64
import fusion64 as fusion
import forest64,auditlt64,xmadapter64 as xm,logic64,merged64
import p6pack64 as web,fastxm64 as fast,project64,asset64,cut64,standard64 as size
from p4pack64 import standard_zip,VERSIONS,SRC,ASSET
PLAN='c259e6715dbe86421593ffadc8749eafd3ce69fd208693b9de1856b4f74bd1ee'
WEB=web.WEB
transform_page=web.transform_page
ORIGINAL='5b314f3086d17e121a0dde2dfbb24ea4ecd00e9ba843bb2181e80d8d0e431086'
from budget128 import task_limits
MODES=('M6',)
PUBLIC_PLUGIN=b'''"""Public XM interface. The implementation is assembled into product.py."""
def infer64(doc,answer,model):
    from .product import _linked_plugin64
    return _linked_plugin64().infer64(doc,answer,model)
def infer_channels64(doc,answer,model):
    from .product import _linked_plugin64
    return _linked_plugin64().infer_channels64(doc,answer,model)
'''

def target_only(history):
    from dispatch64 import patterns,SRE_HEAD,SRE_TAIL,tables,Redirect,pack64
    values=sorted(set(patterns(history))|{(v,0) for v in (r'\S+',r'(?m)^[ \t]*##[ \t]+\d+[ \t]*\r?(?:\n|$)',r'\d',r'\s+',r'[^.!?\n]+[.!?]?',r'[1-9]')})
    if not values:raise link64.Unsupported('No statically declared regular expressions')
    source=SRE_HEAD
    stamps={}
    for j,(sig,table) in enumerate(tables(values)[:1]):
        if sig[1]!=(3,10,11):raise ValueError('Wrong target')
        source+=('    if ' if j==0 else '    elif ')+'actual=='+repr(sig)+':\n'
        source+='        table='+repr(table)+'\n'
        stamps['.'.join(map(str,sig[1]))]=dict(signature=sig,rows=len(table),table_sha256=pack64.sha(pack64.json_bytes(table)))
    source+=SRE_TAIL
    for tree,_,_ in history.values():Redirect().visit(tree)
    return source,dict(static_expressions=len(values),patterns_sha256=pack64.sha(pack64.json_bytes(values)),
                       signatures=stamps,bytes=len(source.encode('utf8')))



SINGLE_STAMP="""def _stamp(path):
    import stat
    x=path.lstat()
    if stat.S_ISLNK(x.st_mode):raise ValueError('Недопустимая ссылка на файл модели.')
    if not stat.S_ISREG(x.st_mode):raise ValueError('Ожидается обычный файл модели.')
    return (x.st_size,x.st_mtime_ns,x.st_ctime_ns,x.st_ino)

"""

def transform64(product,sources,mode,entry):
    if mode not in MODES:raise ValueError(mode)
    source=link64.common(product)
    header=xm.header(sources)
    source=xm.exact(source,'def _stream(a,d,theta):','_XM_HEADER=re.compile('+repr(header)+')\n\ndef _stream(a,d,theta):')
    j=source.index('    src=[]',source.index('def _stream(a,d,theta):'))
    source=source[:j]+"    if len(a)<=4096 and len(d)<=65536:d=_XM_HEADER.sub('\\n',d)\n"+source[j:]
    linked={'mode':mode,'short_entry63_import':portlink64.e2_dependency(sources),
            'source_sha':sha(product),'regex':{'static_expressions':0}}
    if mode!='P0':
        sources,linked['xm']=fast.optimize(*xm.linked(sources,'U2'),True)
        history=portlink64.records(sources)
        extra=''
        if dispatch64.patterns(history):extra,linked['regex']=target_only(history)
        source=dispatch64.reuse(source)
        assert source.count('re.compile(')==4
        source=source.replace('re.compile(','_rt64_compile(')
        source=xm.exact(source,"import re, math\n","import re, math\n"+extra+
            "\n_space64=_rt64_compile(r'\\s+')\n_sentence64=_rt64_compile(r'[^.!?\\n]+[.!?]?')\n")
        source=xm.exact(source,"re.sub(r'\\s+', ' ', ","_space64.sub(' ', ")
        source=xm.exact(source,"re.finditer(r'[^.!?\\n]+[.!?]?', ","_sentence64.finditer(")
        source=xm.exact(source,'not all(math.isfinite(x) for x in values)',
                         'not ('+' and '.join('math.isfinite(values['+str(i)+'])' for i in range(5))+')')
        source=link64.union(source,history,'')
        linked['order']=list(history)
        linked['deps']={k:v[1] for k,v in history.items()}
        i=source.index('def _stamp(path):')
        j=source.index('def _verified(',i)
        source=source[:i]+SINGLE_STAMP+source[j:]
    if mode=='M6':source,linked['merged']=merged64.merged(source,entry)
    if mode in ('M6',):source,linked['sre_uint32']=fast.compact(source,mode=='M6')
    if mode=='M6':
        source,linked=cut64.derive(source,linked)
        linked.update(mode=mode,external_long=True)
        linked['merged']=dict(linked['merged'],short_copy_only=True,complete_long=False)
    compile(source,'spanver/product.py','exec',dont_inherit=True,optimize=0)
    return source.encode('utf8'),linked


def check_plan():
    assert shafile(HOME/'plan-link.md')==link64.PLAN
    assert shafile(HOME/'plan-technical.md')==dispatch64.PLAN
    assert shafile(HOME/'plan-universal.md')==codec64.PLAN
    web.check_plan()
    cut64.require()
    fast.require()
    assert shafile(HOME/'plan-m6.md')==PLAN
    fusion.require()
    xm.require()
    assert shafile(HOME/'plan-compact.md')==forest64.PLAN

def optimize(source,asset):
    raw=zlib.decompress(asset)
    values,keys,bind=json.loads(raw[4:4+int.from_bytes(raw[:4],'little')])
    text=source.decode('utf8')
    filtered,detail=project64.freeze(values,text)
    combined,proof=project64.common(filtered,keys,bind)
    reduced=project64.projection(combined)
    compile(reduced,'spanver/product.py','exec',dont_inherit=True,optimize=0)
    return reduced.encode('utf8'),dict(source=sha(source),signature=proof,freeze=detail,max_projection_tokens=256,
        inside_request=True,checked_rows=True,table=sha(asset))
def once(plugin,model,theta,name,root=SOURCE,demo=False,mode='M6'):
    check_plan()
    if mode not in MODES:raise ValueError(mode)
    files=initial(root)
    prior=sha(listing(files))
    extra=plugin_sources(plugin,files)
    smaller,reduction=xm.check(json_value(model))
    assert not reduction['omitted'] and reduction['active']==reduction['full']
    if set(extra)!={'spanver/'+k for k in (*xm.SOURCES,'plugin64.py')}:raise ValueError('Unexpected module')
    if extra['spanver/plugin64.py']!=b'from .xm64 import infer64\n':raise ValueError('Wrong XM wrapper')
    cfg=wrapper.configuration64(smaller,theta,name)
    if cfg['model']['theta']!=cfg['theta']:raise ValueError('Inconsistent parameters')
    container='J'
    canonical,raw,packed=codec64.encode(cfg,container)
    product=wrapper.generated(files[SRC],sha(packed),sha(raw),name)
    input_source,linked=transform64(product,extra,mode,files['spanver/entry63.py'])
    shared,asset,details=asset64.combine(input_source.decode('utf8'))
    product,projection=optimize(shared,asset)
    if demo and name=='TECH-XM-3127':
        assert sha(packed)=='8b8f2f0ba05e8aa485cb9cc124787157ee7ab4607bf8112b10d2858704b60cca'
        assert sha(canonical)=='e5a11f2c36545eeeb07c855306912d3fbd8550b8f5b51ab53508ac518c920570'
    files[SRC]=product
    files[ASSET]=asset
    files[WEB],browser=transform_page(web64.build(files[WEB]))
    files['spanver/__init__.py']=('__version__ = "'+VERSION+'"\n').encode('ascii')
    files['spanver/model64.json.z']=packed
    sources={'spanver/plugin64.py':PUBLIC_PLUGIN}
    files.update(sources)
    cp10=bytecode({SRC:product},VERSIONS[0])
    cp12=size.smaller(product)
    assert len(cp10)==len(cp12)==1 and not set(cp10)&set(cp12)
    cache={}
    attempts=[]
    omitted=['splits.json']
    graph=None
    for trim in (False,True):
        if trim:
            graph=auditlt64.audit(files,root)
            assert graph['isolated']
            omitted.extend(graph['removed'])
        selected={k:v for k,v in files.items() if not trim or k not in graph['removed']}
        selected.update(cp10)
        selected.update(cp12)
        selected['README.txt']=text_guide(name,omitted,VERSIONS,demo)
        selected['README.txt']+=('XM-3127 использует все веса E/H/R, whole, hist, theta и conditional. '
           'В короткой ветви выполняются функции E2 в product.py. В длинной ветви используется Q в entry63.py.\n'
           'Сохранён публичный вызов plugin64.infer64. Формат числовых данных J.\n'
           'Ресурс runtime64.z содержит общие константы и таблицы шаблонов. При иной версии работает обычный re.compile.\n'
           'Кэш 3.12.14 создан с -X no_debug_ranges. Строки ошибок сохраняются без точных диапазонов.\n').encode('utf8')
        payload,contents,strategy=standard_zip(selected,cache)
        attempts.append(dict(bytes=len(payload),omitted=list(omitted),bytecode=list(VERSIONS)))
        if len(payload)<=CAP:break
    original=initial(root)
    assert all(contents['spanver/'+k]==original['spanver/'+k] for k in RESOURCES)
    assert all(contents[k]==v for k,v in files.items() if k not in omitted)
    assert sha(contents['spanver/ranker_weights.json'])==json.loads(contents['spanver/multispan_config.json'])['ranker_sha256']
    manifest=contents['SHA256SUMS.txt']
    code={n:sha(v) for n,v in contents.items() if n.endswith('.py')}
    meta=dict(version=VERSION,name=name,demo=bool(demo),schema=cfg['schema'],zip=sha(payload),zip_bytes=len(payload),
        zip_limit=CAP,zip_pass=len(payload)<=CAP,expanded=sum(map(len,contents.values())),count=len(contents),
        manifest=sha(manifest),source_listing=prior,calibration=wrapper.CI,entry63=wrapper.E2_SOURCE,
        web_original=web64.BASE,web=sha(files[WEB]),source_original=wrapper.ORIGINAL,
        product=sha(product),code=sha(json_bytes(code)),model_packed=sha(packed),model_bytes=len(packed),
        model_json=sha(canonical),content_sha=sha(raw),container=container,theta=sha(json_bytes(cfg['theta'])),plugin_model=sha(json_bytes(cfg['model'])),
        long=cfg['long'],limits=wrapper.LIMITS,plugin={k:sha(v) for k,v in sources.items()},
        bytecode=list(VERSIONS),attempts=attempts,version_build=sys.version.split()[0],zlib=zlib.ZLIB_RUNTIME_VERSION,
        plans=PINS,sources={n:shafile(HOME/n) for n in ['bundle64.py','interface64.py','budget64.py','byte64.py','web64.py']})
    meta.update(merged_plan=merged64.PLAN,logic_plan=logic64.PLAN,xm_link=xm.LINK,cut_plan=cut64.PLAN,xm_plan=xm.PLAN,
        fast_plan=fast.PLAN,reduction=reduction,compact_plan=forest64.PLAN,training_graph=graph,assembly_inputs={n:sha(b) for n,b in extra.items()},
        xd_plan=fusion.PLAN,correction=fusion.NOTE,link=linked,link_plan=link64.PLAN,dispatch_plan=dispatch64.PLAN,
        universal_plan=codec64.PLAN,bytecode_no_debug_ranges=['3.12.14'],asset=details,shared_plan=asset64.PLAN,
        projection=projection,projection_plan=project64.PLAN,compression=strategy,browser=browser,reader_plan=web.PLAN,
        m6_plan=PLAN,link_programs={n:shafile(HOME/n) for n in ('m6pack64.py','p6pack64.py','p5pack64.py','project64.py',
        'p4pack64.py','asset64.py','standard64.py','p3pack64.py','p3adapter64.py','cut64.py','fastxm64.py','xmadapter64.py',
        'logicadapter64.py','merged64.py','logic64.py','special64.py','compute64.py','budget128.py','forest64.py','auditlt64.py',
        'fusion64.py','link64.py','portlink64.py','dispatch64.py','sre64.py','codec64.py','pack64.py')})
    return payload,meta
def make_zip(plugin,model,theta,name,root=SOURCE,demo=False,mode="M6"):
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
