"""Deterministic, clean overlay. Build only from approved contents of the original delivery."""
from common63 import *
from factory63 import FACTORY, readmodel
import ast, io, zipfile, re
from functools import lru_cache

BASE='d914388828fe505412fc6b81494dea68148dbf34e2f8ea17903a2ea29a52b7ec'
VERSION='0.4.0'
STAMP=(2026,12,26,0,0,0)
FIRST=('A','B','C','D','E','F','PH','PA','PB','PC','PD','PE','PF','G','H','J','K','L')
FROZEN='compact63.1'
PRODUCT='product63.py'
ENTRY='entry63.py'
CPP='compiler63.py'
def rawhash(data):return hashlib.sha256(data).hexdigest()
def task(stage):
    return stage[1:] if stage.startswith('P') and stage!='PH' else stage
def fact(stage):return stage not in tuple('ABCDEF')
def book(stage):
    base=RUN/stage
    locked=read(base/'lock.json')
    assert sha(base/'lock.json')==read(base/'results.json')['lock']
    assert locked['start']==sha(base/'start.json') and locked['training']==sha(base/'training.json')
    return locked
def spec(stage,i):
    lock_=book(stage)
    name=stage+'-'+str(i)
    return dict(name=name,stage=stage,index=i,recipe=lock_['definitions'][str(i)],semantic=fact(stage))
def slate(stages=FIRST):
    return [spec(s,i) for s in stages for i in book(s)['frozen']]
@lru_cache(6)
def weights(st,key):
    return readmodel(st,key)
def take(model,keys):return {u:model[u] for u in keys}
def select(item,key):
    st=task(item['stage'])
    r=item['recipe']
    theta=weights('A',key)['theta']
    if st in ('F','G','L','PH'):return {'theta':theta}
    m=weights(st,key)
    if st=='E':m=m[r[1]]
    assert m['theta']==theta
    if st=='A':return {'theta':theta,**take(m,{'R':'R','E':'E','X':'ER'}[r[0]])}
    if st=='B':return {'theta':theta,**take(m,{'H':'H','F':'F','M':'HF','J':'HFE'}[r[0]])}
    if st=='C':return {'theta':theta,**take(m,r[0] if r[0] in 'GR' else '')}
    if st=='D':return {'theta':theta,'rank':m['rank'],**take(m,'LE' if r[2]=='J' else r[2])}
    if st=='E':return {'theta':theta,**take(m,'WS' if r[0]=='X' else r[0])}
    if st=='H':return {'theta':theta,'coef':take(m['coef'],[str(r[0])]) if r[0]>=4 else {}}
    if st=='J':return m
    if st=='K':return {'theta':theta,'local':take(m['local'],[str(r[0])])}
    raise ValueError(st)
def configuration(item,key):
    return dict(schema=FROZEN,name=item['name'],stage=item['stage'],recipe=item['recipe'],
                weights=select(item,key))
def encode(obj):return zlib.compress(jbytes(obj),9)
def decode(data):
    obj=json.loads(zlib.decompress(data))
    if task(obj['stage'])=='E':
        for k in ('W','S'):
            if k in obj['weights']:
                for h in obj['weights'][k]:h[-1]={int(n):t for n,t in h[-1].items()}
    return obj

def standard(text):
    return re.sub(r'(?m)^([ \t]*)import ([A-Za-z_]+63) as ',r'\1from . import \2 as ',text)
def modules(stage):
    common={'ground','lean','monotone','density'}
    selected=common|set({'A':[],'B':['witness'],'C':[],'D':['locate'],'E':['style'],'F':[],
        'G':['resolve'],'H':['resolve','residual'],'J':['chain','resolve'],'K':['local','resolve'],
        'L':['trace','resolve','residual'],'PH':[]}[task(stage)])
    if fact(stage):selected.add('facts')
    return sorted(selected)
def generated_entry(stage):
    text=(CODE/ENTRY).read_text('utf8')
    # Only the selected numeric branch is included, without changing any arithmetic.
    op=task(stage)
    reserved='_decode_'+op
    lines=text.splitlines(True)
    tree=ast.parse(text)
    wanted=[]
    for node in tree.body:
        if isinstance(node,ast.FunctionDef) and node.name.startswith('_decode_') and node.name!=reserved:continue
        wanted.append(''.join(lines[node.lineno-1:node.end_lineno]))
    emit=standard('\n'.join(wanted))
    assert 'def '+reserved+'(' in emit
    emit=emit.replace("globals()['_decode_'+op]",reserved)
    ast.parse(emit)
    return emit.encode()
def deployable(stage):
    baseline=baseline_files()
    extra={'spanver/product.py':(CODE/PRODUCT).read_bytes(),'spanver/entry63.py':generated_entry(stage)}
    for name in modules(stage):
        fname=name+'63.py'
        extra['spanver/'+fname]=standard((CODE/fname).read_text('utf8')).encode()
    for key,data in extra.items():
        compile(data,key,'exec')
    return extra

@lru_cache(1)
def baseline_files():
    p=Path(os.environ['W61_ZIP'])
    assert sha(p)==BASE
    with zipfile.ZipFile(p) as z:
        data={n:z.read(n) for n in z.namelist() if n.startswith('spanver/')}
    for n in ('web.py','evaluate.py','protocol_candidates.py','share_calibration.json','share_calibration.py',
              'module.py','russian_stem.py','answer_risk.py','api.py','cli.py'):
        assert data['spanver/'+n]==(ROOT/'spanver'/n).read_bytes(),n
    return data

def documentation(item,omit):
    return (f"""SpanVer {VERSION}   ·   {item['name']}   ·   экспериментальная локальная сборка

Распакуйте архив целиком. Нужен Python версии 3.10 или новее.
Из папки распаковки запустите проверку в UTF-8
python -B -m spanver verify --answer-file answer.txt --document-file document.txt --json

Команда для локального веб-интерфейса и HTTP API
python -B -m spanver serve --host localhost --port 8765
Откройте http://localhost:8765 на этом компьютере. Для остановки нажмите Ctrl+C.
POST /verify с Content-Type application/json принимает строки answer и document.
При импорте используйте spanver.product.verify(answer, document). Для пяти числовых
признаков и оценки риска каждого токена есть spanver.product.iter_tokens(answer, document).

Режим compact проверяет до 2 000 000 знаков каждого входа, без внешних сервисов.
Нумерация идёт с нуля по кодовым точкам Unicode, конечный символ входит в интервал.
Риск и уверенность — оценки модели. Сверяйте выделения с первоисточником.
Доля ai_share измеряет долю неповторённых предложений в синтетической модели смеси.
Авторство текста алгоритм не устанавливает. Не используйте результат как санкцию.

До запуска сравните SHA-256 архива с контрольной суммой в отчёте.
Контрольные суммы внутренних файлов содержатся в SHA256SUMS.txt.
Не заменяйте действующую копию до проверки новой. Сохраните старую в отдельной папке.
Фоновая установка, изменение реестра и подключение к Интернету не требуются.
Дополнительные архивные режимы не входят в проверку нового алгоритма.
Команда evaluate исходного модуля относится к прежней модели. Для воспроизведения
эксперимента compact используйте комплект исследования и его инструкцию.
Не включённые прежние необязательные ресурсы — {', '.join(omit) if omit else 'нет'}.
""").encode()
def manifest(files):
    return ''.join(rawhash(v)+'  '+n+'\n' for n,v in sorted(files.items())).encode('ascii')
def zipped(files):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as z:
        for n,v in sorted(files.items()):
            assert n.isascii() and '..' not in n and not n.startswith('/') and '\\' not in n,n
            info=zipfile.ZipInfo(n,STAMP)
            info.compress_type=zipfile.ZIP_DEFLATED
            info.external_attr=0o100644<<16
            info.create_system=3
            z.writestr(info,v,compresslevel=9)
    return buf.getvalue()
def product(item,key='full'):
    obj=configuration(item,key)
    resource=encode(obj)
    assert jbytes(decode(resource))==jbytes(obj)
    code=dict(baseline_files())
    code.update(deployable(item['stage']))
    code['spanver/__init__.py']=('__version__ = "'+VERSION+'"\n').encode()
    code['spanver/compact63.dat']=resource
    labels=dict(MODEL_SHA=rawhash(resource),CALIBRATION_SHA=rawhash(code['spanver/share_calibration.json']),NAME=item['name'])
    code['spanver/release63.py']=''.join(k+' = '+repr(v)+'\n' for k,v in labels.items()).encode()
    omit=[]
    for name in (None,'splits.json','ranker_weights_v26.zlib','model_head.json','ranker_weights.json'):
        if name is not None:
            omit.append(name)
            code.pop('spanver/'+name)
        code['README.txt']=documentation(item,omit)
        code.pop('SHA256SUMS.txt',None)
        code['SHA256SUMS.txt']=manifest(code)
        archive=zipped(code)
        if len(archive)<=600000:break
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        assert not z.testzip()
        assert len(code)==len(z.namelist()) and all(z.read(n)==v for n,v in code.items())
    meta=dict(item,sha256=rawhash(archive),bytes=len(archive),name=item['name'],version=VERSION,
            estimator=FROZEN,raw_weights=digest(obj['weights']),theta=digest(obj['weights']['theta']),
            configuration_sha256=digest({k:v for k,v in obj.items() if k!='weights'}),
            numerical_config_sha256=digest(obj),model_sha256=labels['MODEL_SHA'],model_bytes=len(resource),
            code=digest({n:rawhash(v) for n,v in code.items() if n.endswith('.py')}),
            internal_bytes=sum(map(len,code.values())),calibration=labels['CALIBRATION_SHA'],
            original=BASE,web=rawhash(code['spanver/web.py']),omitted_legacy=omit,zip_ok=len(archive)<=600000,
            files=len(code),compiler=sha(CODE/CPP))
    return archive,meta
def write_once(path,raw):
    p=Path(path)
    if p.exists():
        if p.read_bytes()!=raw:raise FileExistsError(p)
    else:
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:
            f.write(raw);f.flush();os.fsync(f.fileno())
def extract(raw,target):
    root=Path(target).resolve()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert not z.testzip()
        for name in z.namelist():
            file=root/name
            assert name.isascii() and '..' not in name and not file.is_symlink() and root in file.resolve().parents
            write_once(file,z.read(name))
    check_directory(root)
def check_directory(root):
    lines=(root/'SHA256SUMS.txt').read_text('ascii').splitlines()
    for line in lines:
        h,k=line.split('  ',1)
        assert not (root/k).is_symlink() and root.resolve() in (root/k).resolve().parents and h==sha(root/k),k
    return len(lines)
def env_clean():
    return {k:v for k,v in os.environ.items() if k.upper() not in ('PYTHONPATH','PYTHONHOME')}

