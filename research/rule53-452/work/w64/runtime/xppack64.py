"""Static and ordinary packaging with shared token features. Preserve original sources externally and expose callable plugin64."""
from pathlib import Path
import sys
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import *
import link64,portlink64,codec64,dispatch64
import fusion64 as fusion
import forest64,auditlt64,xpadapter64 as xm,logic64,merged64
from budget128 import task_limits
MODES=('P0','P1','P2')
PUBLIC_PLUGIN=b'''"""Public XP interface. The implementation is assembled into product.py."""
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
        sources,linked['xp']=xm.linked(sources,mode)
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
    if mode=='P2':source,linked['merged']=merged64.merged(source,entry)
    if mode in ('P1','P2'):source,linked['sre_uint32']=xm.fast.compact(source,mode=='P2')
    if mode=='P2':
        source,linked=xm.cut64.derive(source,linked)
        linked.update(mode=mode,external_long=True)
        linked['merged']=dict(linked['merged'],short_copy_only=True,complete_long=False)
    compile(source,'spanver/product.py','exec',dont_inherit=True,optimize=0)
    return source.encode('utf8'),linked


def check_plan():
    assert shafile(HOME/'plan-link.md')==link64.PLAN
    assert shafile(HOME/'plan-technical.md')==dispatch64.PLAN
    assert shafile(HOME/'plan-universal.md')==codec64.PLAN
    fusion.require()
    xm.require()
    assert shafile(HOME/'plan-compact.md')==forest64.PLAN

def once(plugin,model,theta,name,root=SOURCE,demo=False,mode="P1"):
    check()
    files=initial(root)
    prior=sha(listing(files))
    extra=plugin_sources(plugin,files)
    smaller,reduction=xm.check(json_value(model),mode)
    cfg=wrapper.configuration64(smaller,theta,name)
    if 'theta' in cfg['model'] and cfg['model']['theta']!=cfg['theta']:
        raise ValueError('Plugin model theta differs from this fold')
    container='J'
    canonical,raw,packed=codec64.encode(cfg,container)
    product=wrapper.generated(files['spanver/product.py'],sha(packed),sha(raw),name)
    check_plan()
    product,linked=transform64(product,extra,mode,files['spanver/entry63.py'])
    files['spanver/product.py']=product
    files['spanver/web.py']=web64.build(files['spanver/web.py'])
    files['spanver/__init__.py']=('__version__ = "'+VERSION+'"\n').encode('ascii')
    files['spanver/model64.json.z']=packed
    duplicates={n:sha(b) for n,b in extra.items()}
    if mode!='P0':extra={'spanver/plugin64.py':PUBLIC_PLUGIN}
    files.update(extra)
    acceleration={'spanver/product.py':product}
    if linked['short_entry63_import'] and mode!='P2':acceleration['spanver/entry63.py']=files['spanver/entry63.py']
    if mode=='P0':acceleration.update(extra)
    versions=['3.10.11']
    generated={v:bytecode(acceleration,v) for v in versions}
    omitted=['splits.json']
    attempts=[]
    graph=None
    for trim in (False,True):
        if trim:
            graph=auditlt64.audit(files,root)
            omitted.extend(graph['removed'])
        selected={k:v for k,v in files.items() if not trim or k not in graph['removed']}
        for v in versions:selected.update(generated[v])
        selected['README.txt']=text_guide(name,omitted,versions,demo)
        if linked['short_entry63_import']:
            selected['README.txt']+='В короткой ветви этот модуль явно использует внутренние функции E2.\n'.encode('utf8')
        selected['README.txt']+=('Формат числовых данных '+container+'.\n').encode('utf8')
        assert all('spanver/'+k in selected for k in ('ranker_weights.json','model_head.json','entry63.py'))
        if 'xp' in linked:
            selected['README.txt']+='Исходные функции объединены в product.py. Публичный вызов plugin64.infer64 сохранён.\n'.encode('utf8')
            selected['README.txt']+='XP-2982 использует все линейные головы E/H/R, whole, hist, theta, conditional, дополнительный forest.W и Q для длинных запросов.\n'.encode('utf8')
        if mode=='P2':selected['README.txt']+='Для длинного ввода применяется полный entry63.py. В коротком пути используются его необходимые функции.\n'.encode('utf8')
        assert selected['spanver/ranker_weights_v26.zlib']==files['spanver/ranker_weights_v26.zlib']
        assert sha(selected['spanver/ranker_weights.json'])==json.loads(selected['spanver/multispan_config.json'])['ranker_sha256']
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
              model_json=sha(canonical),content_sha=sha(raw),container=container,theta=sha(json_bytes(cfg['theta'])),plugin_model=sha(json_bytes(cfg['model'])),
              long=cfg['long'],limits=wrapper.LIMITS,plugin={k:sha(v) for k,v in extra.items()},
              bytecode=list(versions),attempts=attempts,version_build=sys.version.split()[0],zlib=zlib.ZLIB_RUNTIME_VERSION,
              plans=PINS,sources={n:shafile(HOME/n) for n in ['bundle64.py','interface64.py','budget64.py','byte64.py','web64.py']})
    meta.update(merged_plan=merged64.PLAN,logic_plan=logic64.PLAN,xp_plan=xm.PLAN,xp_link=xm.LINK,cut_plan=xm.cut64.PLAN,xm_plan=xm.xm.PLAN,fast_plan=xm.fast.PLAN,reduction=reduction,compact_plan=forest64.PLAN,training_graph=graph,assembly_inputs=duplicates,xd_plan=fusion.PLAN,correction=fusion.NOTE,link=linked,link_plan=link64.PLAN,dispatch_plan=dispatch64.PLAN,universal_plan=codec64.PLAN,
        link_programs={n:shafile(HOME/n) for n in ('xppack64.py','xpadapter64.py','cut64.py','xnpack64.py','xnadapter64.py','fastxm64.py','xmadapter64.py','logicadapter64.py','merged64.py','logic64.py','special64.py','compute64.py','budget128.py','forest64.py','auditlt64.py','fusion64.py','link64.py','portlink64.py','dispatch64.py','sre64.py','codec64.py','pack64.py')})
    return payload,meta

def make_zip(plugin,model,theta,name,root=SOURCE,demo=False,mode="P1"):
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
