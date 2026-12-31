"""Deterministic, file-local ZIP assembly for the approved 0.4.1 plugin interface."""
from pathlib import Path,PurePosixPath
import os,sys,hashlib,io,importlib.util,subprocess,json,zipfile,zlib,re,base64,argparse,math,types
HOME=Path(__file__).resolve().parent
if str(HOME) not in sys.path:sys.path.insert(0,str(HOME))
import interface64 as wrapper
from budget64 import local_env,task_limits
import web64

BASE=Path('F:/Smarty_Chumkov_work')
SOURCE=BASE/'outputs/wave63/source/compact'
CP310=BASE/'resources/build310/tools/python.exe'
CP312=Path('C:/UsersLocal/LOCAL_PROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe')
CPYTHONS={'3.10.11':CP310,'3.12.14':CP312}
VERSION='0.4.1'
PACKED='spanver-0.4.1.zip'
CAP=600_000
STAMP=(2026,12,27,0,0,0)
LEGACY=('ranker_weights_v26.zlib','model_head.json','ranker_weights.json')
RESOURCES=('boundary_config.json','decoder_config.json','multispan_config.json','precision_config.json',
           'share_calibration.json','span_confidence.json','type_thresholds.json',*LEGACY)
PINS={
    'plan.md':'ce0fc58982e2f9c8355ae5bc5f14cd94768d3df58598f2504c4fc96ededad1df',
    'plan-api.md':'a4a1af2e2e7dd65edb58998b14a2226b7bb610e1ae56da9ec7b6872a0a6b84aa'
}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def json_bytes(data):return (json.dumps(data,ensure_ascii=False,separators=(',',':'),sort_keys=True,allow_nan=False)+'\n').encode('utf8')
def receipt(data):return (json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)+'\n').encode('utf8')
def read(q):
    q=Path(q)
    if not q.is_file() or q.resolve(strict=True)!=q or q.is_symlink():
        raise ValueError(('Expected a regular file',q))
    return q.read_bytes()
def shafile(q):return sha(read(q))
def write(q,content):
    q=Path(q)
    if HOME not in q.resolve().parents or q.resolve()!=q:
        raise ValueError(('Outputs must be local to the runtime work directory',q))
    q.parent.mkdir(parents=True,exist_ok=True)
    with q.open('xb') as f:f.write(content)
    if read(q)!=content:raise IOError(q)
def check():
    if not __debug__ or sys.version.split()[0]!='3.10.11' or zlib.ZLIB_RUNTIME_VERSION!='1.2.13':
        raise RuntimeError('Build with CPython 3.10.11 and zlib 1.2.13 without -O')
    if Path(sys.executable).resolve()!=CP310.resolve():
        raise RuntimeError('Use the pinned CPython build executable')
    for n,d in PINS.items():
        if shafile(HOME/n)!=d:raise ValueError('Registration modified: '+n)

def json_value(v):
    if type(v) is dict:
        if not all(type(k) is str for k in v):
            raise ValueError('Only string model keys survive JSON round-trip unambiguously')
        return {k:json_value(x) for k,x in v.items()}
    if type(v) in (tuple,list):return [json_value(x) for x in v]
    if v is None or type(v) in (int,str,bool) or type(v) is float and math.isfinite(v):return v
    raise ValueError('Model must be a finite numeric JSON structure')

def listing(content):
    return ''.join(sha(v)+'  '+k+'\n' for k,v in sorted(content.items())).encode('ascii')
def initial(root):
    src=Path(root).resolve(strict=True)
    assert src==Path(root) and src.is_dir()
    wrapper.check_q(src/'Q-18651.json')
    tree=src/'spanver'
    files={}
    for q in sorted(tree.rglob('*.py')):
        n=q.relative_to(src).as_posix()
        if '__pycache__' in n or not n.isascii() or n.startswith('spanver/test'):
            raise ValueError('Unexpected source path: '+n)
        files[n]=read(q)
    for n in RESOURCES:files['spanver/'+n]=read(tree/n)
    if sha(files['spanver/share_calibration.json'])!=wrapper.CI or sha(files['spanver/entry63.py'])!=wrapper.E2_SOURCE:
        raise ValueError('Unexpected calibration or E2 source')
    if 'spanver/compact63.dat' in files or 'spanver/splits.json' in files:raise AssertionError('Unexpected resources')
    return files

def plugin_files(folder,filenames):
    folder=Path(folder).resolve(strict=True)
    out={}
    for name in filenames:
        if not re.fullmatch('[a-zA-Z_][a-zA-Z_0-9]*[.]py',name):raise ValueError(('Unexpected plugin filename',name))
        if name in out:raise ValueError('Duplicate plugin filename')
        out[name]=read(folder/name)
    return out
def plugin_sources(plugin,original):
    if 'plugin64.py' not in plugin:raise ValueError('plugin64.py is required')
    used={p.casefold() for p in original}
    mapped={}
    for name,body in sorted(plugin.items()):
        if type(body) is str:body=body.encode('utf8')
        if not re.fullmatch('[a-zA-Z_][a-zA-Z_0-9]*[.]py',name) or type(body) is not bytes:
            raise ValueError('Supply flat Python files as bytes or UTF-8 strings')
        key='spanver/'+name
        if key.casefold() in used:raise ValueError('Refusing to shadow package files')
        used.add(key.casefold())
        compile(body,key,'exec',dont_inherit=True,optimize=0)
        mapped[key]=body
    return mapped

def bytecode(sources,version):
    args=[str(CPYTHONS[version]),'-B','-S','-X','utf8',str(HOME/'byte64.py'),version]
    payload=json_bytes({k:base64.b64encode(v).decode('ascii') for k,v in sorted(sources.items())})
    p=subprocess.run(args,env=local_env(),input=payload,cwd=HOME,capture_output=True,timeout=90)
    if p.returncode:raise RuntimeError(p.stderr.decode('utf8','replace')[-1800:])
    output={k:base64.b64decode(v,validate=True) for k,v in json.loads(p.stdout).items()}
    assert len(output)==len(sources)
    assert all(v[4:8]==b'\x03\0\0\0' for v in output.values())
    return output

def compiled_config(model,theta,name):
    cfg=wrapper.configuration64(json_value(model),theta,name)
    raw=json_bytes(cfg)
    packed=zlib.compress(raw,9)
    assert json.loads(zlib.decompress(packed))==cfg
    return cfg,raw,packed

def text_guide(name,omitted,byte_versions,demo):
    note='Демонстрационная сборка с искусственным плагином для тестов. Не оценивает качество.' if demo else 'Исследовательская версия. Для приёмки требуется отдельное подтверждение.'
    return (f"""SpanVer {VERSION} · {name}
{note}

Распаковать в отдельную папку. Поддерживается локальный Python 3.10 или новее.
Запуск из неё для файлов UTF-8
python -B -m spanver verify --answer-file answer.txt --document-file document.txt --json
Локальная страница и API
python -B -m spanver serve --host localhost --port 8765
Для POST /verify нужен Content-Type application/json со строками answer и document.

В Python используйте spanver.product.verify(answer,document) и
spanver.product.iter_tokens(answer,document). Позиции в ответе задаются
кодовыми точками Unicode от нуля с включительным последним индексом.
Каждое поле принимает до 2 000 000 знаков. При ответе свыше 4096 или документе
свыше 65 536 кодовых точек применяется явный путь E2/Q с весами этой сборки.
В остальных случаях используется plugin64. Активный путь записан в meta.path.
Риск и уверенность описательные. Доля неповторённых предложений не доказывает
авторство. Проверяйте отмеченные места по исходному источнику.
Модель compact не загружает данные с внешних сайтов. Файлы модели и калибровки
проверяются по SHA-256. Сравните весь ZIP с доверенным хешем до запуска.
Состав есть в SHA256SUMS.txt. Историческая команда evaluate не оценивает compact.
Режим model требует отдельных, уже полученных локальных библиотек и весов.
Для развития старых режимов могут понадобиться ресурсы, отсутствующие в ZIP.
В поставку не включены {', '.join(omitted)}.
Версии PEP 552 с проверкой исходников — {', '.join(byte_versions) or 'нет'}.
""").encode('utf8')

def archive(content):
    src=dict(content)
    src['SHA256SUMS.txt']=listing(content)
    keys=sorted(src)
    assert len(keys)==len({k.casefold() for k in keys})
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w') as z:
        for n in keys:
            assert n.isascii() and '..' not in n and '\\' not in n and ':' not in n and not n.startswith('/')
            info=zipfile.ZipInfo(n,STAMP)
            info.compress_type=zipfile.ZIP_DEFLATED
            info.external_attr=0o100644<<16
            info.create_system=3
            z.writestr(info,src[n],compresslevel=9)
    raw=out.getvalue()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.namelist()==keys and not z.testzip()
        assert all(z.read(k)==v for k,v in src.items())
    return raw,src

def once(plugin,model,theta,name,root=SOURCE,demo=False):
    check()
    files=initial(root)
    prior=sha(listing(files))
    extra=plugin_sources(plugin,files)
    cfg,raw,packed=compiled_config(model,theta,name)
    product=wrapper.generated(files['spanver/product.py'],sha(packed),sha(raw),name)
    files['spanver/product.py']=product
    files['spanver/web.py']=web64.build(files['spanver/web.py'])
    files['spanver/__init__.py']=('__version__ = "'+VERSION+'"\n').encode('ascii')
    files['spanver/model64.json.z']=packed
    files.update(extra)
    acceleration={'spanver/product.py':product,**extra}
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
    return payload,meta

def make_zip(plugin,model,theta,name,root=SOURCE,demo=False):
    """Return (zip_bytes, metadata). Inputs are an explicit filename map, dict, list and string."""
    args=(plugin,model,list(theta),name,root,demo)
    a,meta=once(*args)
    b,repeat=once(*args)
    assert a==b and meta==repeat
    return a,dict(meta,identical_rebuild=True)

def emit(destination,payload,meta):
    """Write a new, separate archive with a checked extraction and a JSON receipt."""
    area=Path(destination).resolve()
    assert HOME in area.parents and not area.exists() and sha(payload)==meta['zip']
    area.mkdir(parents=True,exist_ok=False)
    write(area/PACKED,payload)
    target=area/'app'
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        assert z.testzip() is None
        files={n:z.read(n) for n in z.namelist()}
        manifest=files.pop('SHA256SUMS.txt')
        assert listing(files)==manifest and sha(manifest)==meta['manifest']
        files['SHA256SUMS.txt']=manifest
        for n,body in files.items():
            loc=(target/n).resolve()
            assert target in loc.parents
            write(loc,body)
    assert len(files)==meta['count']
    write(area/'receipt.json',receipt(meta))
    return target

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
    args=p.parse_args()
    model=json.loads(read(args.model.resolve()))
    t=json.loads(read(args.theta.resolve()))
    if isinstance(t,dict):t=t['theta']
    plugin=plugin_files(args.folder,args.files)
    payload,meta=make_zip(plugin,model,t,args.name,demo=args.demo)
    folder=emit(args.out,payload,meta)
    print('Identical ZIP',meta['zip'],meta['zip_bytes'],'pass',meta['zip_pass'],folder,read_usage())
if __name__=='__main__':main()
