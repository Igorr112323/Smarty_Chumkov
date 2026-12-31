"""N66.1. Compare static CP310 code objects, graph and resources. Never invoke an embedded program."""
from source452 import *
from types import CodeType
import dis,marshal,zlib
MINIMUM={'spanver.relation66','spanver.local66','spanver.claim66','spanver','spanver.api','spanver.cli','spanver.product','spanver.module','spanver.web','spanver.rule53',
         'spanver.feat65','spanver.evidence34','spanver.answer_risk','spanver.share_calibration',
         'spanver.model_features','spanver.model_score','spanver.ranker','spanver.update'}
MANDATORY_ASSETS={'spanver/learn66.json','spanver/ranker_weights.json','spanver/model_head.json',
                  'spanver/share_calibration.json','spanver/ranker_weights_v26.zlib'}
def compile_bytes(src,filename):
    return compile(src,filename,'exec',dont_inherit=True,optimize=0)
def nested(co):
    yield co
    for q in co.co_consts:
        if type(q) is CodeType:yield from nested(q)
def normalized(x):
    if type(x) is CodeType:
        return ('code',x.co_name,x.co_argcount,x.co_posonlyargcount,x.co_kwonlyargcount,x.co_nlocals,
                x.co_stacksize,x.co_flags,x.co_code,x.co_names,x.co_varnames,x.co_freevars,x.co_cellvars,
                x.co_firstlineno,x.co_linetable,normalized(x.co_consts))
    if type(x) is tuple:return ('tuple',tuple(normalized(v) for v in x))
    if type(x) is frozenset:return ('frozenset',tuple(sorted((normalized(v) for v in x),key=repr)))
    if type(x) is float:return ('float',x.hex())
    if type(x) is complex:return ('complex',x.real.hex(),x.imag.hex())
    if x is Ellipsis:return ('ellipsis',)
    need(x is None or type(x) in (int,bool,str,bytes),'unexpected constant')
    return type(x).__name__,x
def fingerprint(x):
    return H(repr(normalized(x)).encode('utf8'))
def marshal_one(data):
    # Only current local, double-pinned builder output and internal synthetic fixtures.
    buf=io.BytesIO(data)
    result=marshal.load(buf)
    need(not buf.read(1),'trailing marshal data')
    return result
def same(data,src,name):
    got=marshal_one(data)
    need(type(got) is CodeType,'expected code object')
    expected=compile_bytes(src,name)
    need(normalized(got)==normalized(expected),'embedded code mismatch '+name)
    return dict(source=name,sha256=H(src),compiled=H(data),normalized=fingerprint(got),objects=sum(1 for q in nested(got)))
def module_name(path):
    return (path[:-12] if path.endswith('/__init__.py') else path[:-3]).replace('/','.')
def dependencies(co,owner,units):
    # IMPORT_NAME is taken from compiled bytecode including function bodies. Never call their code.
    found=set()
    def collect(name):
        while name:
            if name in units:found.add(name)
            name=name.rpartition('.')[0]
    collect(owner)
    for function in nested(co):
        ops=[op for op in dis.get_instructions(function) if op.opname!='EXTENDED_ARG']
        for j,op in enumerate(ops):
            if op.opname!='IMPORT_NAME':continue
            need(j>=2 and ops[j-2].opname==ops[j-1].opname=='LOAD_CONST','unexpected CP310 import sequence')
            level,items=ops[j-2].argval,ops[j-1].argval
            dest=importlib.util.resolve_name('.'*level+op.argval,owner) if level else op.argval
            if dest!='spanver' and not dest.startswith('spanver.'):continue
            need(dest in units,'missing local module '+dest)
            collect(dest)
            for child in items or ():
                if child!='*':collect(dest+'.'+child)
    return found
def program_map(files,entry):
    src={n:b for n,b in files.items() if n.startswith('spanver/') and n.endswith('.py')}
    units={module_name(n):n for n in src}
    need(len(units)==len(src) and MINIMUM<=set(units),'package code inventory')
    resources={n:H(b) for n,b in files.items() if n.startswith('spanver/') and n not in src}
    need(MANDATORY_ASSETS<=set(resources) and all(n.endswith(('.json','.zlib')) for n in resources),'package resource inventory')
    entry_code=compile_bytes(entry,'exe_entry.py')
    pending=dependencies(entry_code,'',units)
    need('spanver.cli' in pending,'entry route')
    links={'exe_entry':sorted(pending)}
    code={}
    while pending:
        mod=pending.pop()
        if mod in code:continue
        k=units[mod]
        module=compile_bytes(src[k],k)
        owner=mod if k.endswith('/__init__.py') else mod.rpartition('.')[0]
        deps=dependencies(module,owner,units)-{mod}
        links[mod]=sorted(deps)
        pending|=deps-set(code)
        code[mod]=fingerprint(module)
    need(MINIMUM<=set(code),'missing required link')
    return dict(sources=units,required=sorted(code),entry=fingerprint(entry_code),linked=code,edges=links,resources=resources)
def compare_resources(actual,graph):
    need(actual==graph['resources'],'missing or modified application resource')
def compare_codes(found,graph):
    need(set(graph['required'])<=set(found) and set(found)<=set(graph['sources']),'missing or unknown application module')
    for k,h in graph['linked'].items():
        need(found[k]['normalized']==h and found[k]['source']==graph['sources'][k],'incorrect linked code '+k)
def archive_path(name):
    k=name.replace('\\','/')
    p=PurePosixPath(k)
    need(k and k!='.' and p.as_posix()==k and not p.is_absolute() and '..' not in p.parts and ':' not in k and '\0' not in k,
         'invalid embedded path')
    need(k.split('/')[0].split('.')[0].lower() not in EXCLUDED,'excluded embedded dependency')
    return k
def desc(data):
    return dict(bytes=len(data),sha256=H(data))
def ctable(raw,reader):
    # Validate every wire entry before consulting the reader's dictionary, which collapses duplicate keys.
    pos=0
    names={}
    opts=[]
    while pos<len(raw):
        size,off,packed,length,flag,kind=struct.unpack_from(reader._TOC_ENTRY_FORMAT,raw,pos)
        need(size>reader._TOC_ENTRY_LENGTH and size%16==0 and pos+size<=len(raw) and flag in (0,1),'CArchive TOC sizes')
        field=raw[pos+reader._TOC_ENTRY_LENGTH:pos+size]
        need(field.endswith(b'\0'),'CArchive name termination')
        name=field.rstrip(b'\0').decode('utf8')
        need(name and '\0' not in name,'CArchive name')
        typ=kind.decode('ascii')
        if typ=='o':
            opts.append(name)
        else:
            need(name not in names,'CArchive duplicated name')
            names[name]=(off,packed,length,flag,typ)
        pos+=size
    need(len(names)==len({archive_path(n).casefold() for n in names}),'case-insensitive name collision')
    return names,opts
def header(raw,reader):
    need(raw[:2]==b'MZ' and 1024<len(raw)<=EXE_MAX,'PE bounds')
    start=struct.unpack_from('<I',raw,0x3c)[0]
    need(raw[start:start+6]==b'PE\0\0d\x86' and raw[start+24:start+26]==b'\x0b\x02','AMD64 Windows PE32+')
    magic,size,offset,length,abi,library=struct.unpack(reader._COOKIE_FORMAT,raw[-reader._COOKIE_LENGTH:])
    dll=library.rstrip(b'\0').decode('ascii')
    pos=len(raw)-size
    need(magic==reader._COOKIE_MAGIC_PATTERN and abi==310 and dll.lower()=='python310.dll','CP310 cookie')
    need(size==offset+length+reader._COOKIE_LENGTH and pos>start+26 and length>0,'CArchive layout')
    toc,opts=ctable(raw[pos+offset:pos+offset+length],reader)
    need(all(s+p<=offset for s,p,_,_,_ in toc.values()),'CArchive member extent')
    need(sum(v[-1]=='z' for v in toc.values())==1,'exactly one PYZ')
    return pos,toc,opts,dll
def embedded_toc(data):
    need(data[:8]==b'PYZ\0'+importlib.util.MAGIC_NUMBER and len(data)>=17,'CP310 embedded PYZ')
    end=struct.unpack_from('!i',data,8)[0]
    need(17<=end<len(data),'PYZ position')
    rows=marshal_one(data[end:])
    need(type(rows) is list and len(rows)>0,'PYZ directory')
    toc=dict(rows)
    need(len(toc)==len(rows),'duplicate PYZ entry')
    for mod,(kind,off,amount) in toc.items():
        need(type(mod) is str and mod and mod.split('.')[0].lower() not in EXCLUDED and
             kind in (0,1,3) and 17<=off<=off+amount<=end,'PYZ member extent or dependency')
    return toc
def read_pyz(data,embedded,files,graph):
    toc=embedded_toc(data)
    need(toc==embedded.toc,'reader PYZ discrepancy')
    all_units={}
    app={}
    for mod,(typ,off,packed) in sorted(toc.items()):
        buf=embedded.extract(mod,raw=True)
        need(type(buf) is bytes and zlib.decompress(data[off:off+packed])==buf,'PYZ decompression')
        all_units[mod]=dict(**desc(buf),kind=typ,packed=packed)
        if mod=='spanver' or mod.startswith('spanver.'):
            need(mod in graph['sources'],'unapproved package module')
            relative=graph['sources'][mod]
            need(typ==int(relative.endswith('/__init__.py')),'package versus module')
            app[mod]=same(buf,files[relative],relative)
    compare_codes(app,graph)
    return all_units,app
def read_baselib(data):
    found={}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for item in z.infolist():
            name=archive_path(item.filename)
            need(name not in found and name.split('/')[0].split('.')[0].lower()!='spanver','base library shadow')
            found[name]=desc(z.read(item))
    need(len(found)>0,'empty base_library.zip')
    return found
def examine_payload(package,toc,dll,files,graph,entry,dll_sha):
    names={}
    resources={}
    wire=graph['wire']
    need(set(wire)==set(graph['resources']) and set(wire.values())<=set(('x','b')),'resource wire inventory')
    main=modules=core=base=None
    for name,(off,packed,out,flag,typ) in sorted(toc.items()):
        k=archive_path(name)
        need(k not in names and out<512_000_000 and typ not in ('n','d'),'unexpected CArchive member')
        content_bytes=package.extract(name)
        need(len(content_bytes)==out,'CArchive size mismatch')
        names[k]=dict(**desc(content_bytes),kind=typ,compressed=flag,packed=packed)
        if k.startswith('spanver/'):
            need(k in graph['resources'] and typ==wire[k] and files[k]==content_bytes,'unverified application resource')
            resources[k]=H(content_bytes)
        elif k=='spanver' or k.lower().startswith('spanver.'):
            raise ValueError('application code outside PYZ')
        if typ=='z':
            need(flag==0 and modules is None,'one uncompressed PYZ container')
            modules,core=read_pyz(content_bytes,package.open_embedded_archive(name),files,graph)
        if k=='exe_entry':
            need(typ=='s','entry kind')
            main=same(content_bytes,entry,'exe_entry.py')
            need(main['normalized']==graph['entry'],'entry source mismatch')
        if k=='base_library.zip':
            base=read_baselib(content_bytes)
    compare_resources(resources,graph)
    need(main and modules and core and base and dll in names and names[dll]['kind']=='b'
         and names[dll]['sha256']==dll_sha,'runtime components')
    return dict(carchive=names,pyz=modules,base_library=base,resources=resources,core=core,entry=main,
         omitted_sources=sorted(set(graph['sources'])-set(core)),required=graph['required'],
         counts=dict(carchive=len(names),pyz=len(modules),base_library=len(base),core=len(core),
                     required=len(graph['required']),resources=len(resources),source_total=len(graph['sources'])))
def inventory(path,digest_exe,files,graph,reader):
    need(path.parent.name=='dist' and path.name=='spanver.exe' and path.parent.parent.name in ('build-1','build-2')
          and path.parent.parent.parent.parent==HERE,'only local double build output')
    raw=local(path,digest_exe,EXE_MAX)
    pos,toc,opts,dll=header(raw,reader)
    archive=reader(str(path))
    need(archive._start_offset==pos and archive.toc==toc and archive.options==opts,'CArchive reader discrepancy')
    src=path.parent.parent/'src'
    content(SITE/'PyInstaller/building/api.py','1f445adea889cf7e14b7654175465705e8e4973a6a4629c55344eedacc80b950')
    wire={}
    for k,h in sorted(graph['resources'].items()):
        need(local(src/k,h)==files[k],'resource origin')
        wire[k]='b' if os.access(src/k,os.X_OK) else 'x'
    stat=examine_payload(archive,toc,dll,files,dict(graph,wire=wire),content(ENTRY,pinned(ENTRY)),pinned(CP.parent/'python310.dll'))
    need(H(local(path,digest_exe,EXE_MAX))==digest_exe,'EXE changed')
    stat.update(schema='native66.inventory.1',resource_types=wire,collector='1f445adea889cf7e14b7654175465705e8e4973a6a4629c55344eedacc80b950',machine='AMD64',version=310,dll=dll,exe=digest_exe,bytes=len(raw),
             source_manifest=H(files[INDEX]),options=opts,loader_sha=H(raw[:pos]),graph=stamp(graph),
             excludes=list(EXCLUDED),code_executed=False,semantic_validation=False)
    return stat
