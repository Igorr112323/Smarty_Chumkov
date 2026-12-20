"""Deterministic, explicitly allowlisted, local quality profile package.
No source examples, scorer receipts, frozen data, model weights or web edits.
"""
import argparse,hashlib,io,json,re,zipfile,zlib
from pathlib import Path
from tools.build_package import collect
from tools.scoreboard38 import REPORT,ROOT,LEVELS
from spanver.fact38 import ASSETS,checksum
from spanver.support38 import GUARD
from tools.vectors38 import FILES,NATIVE
from tools.float38 import ASSET

EXTRAS=['fact38','levels38','floating38','native38','grounds38','guard38','support38','readout38',
        'lattice38','regions38','pool38','anchors38','serve38']
VERSION='0.3.8'
DOC="""Spanver 0.3.8, локальный профиль проверки по документу

Распакуйте пакет. Профиль проверки поставляется с отдельным каталогом весов.
Проверяйте SHA-256 до запуска. Рекомендуется протестированная среда Python 3.12 x64.

python -m spanver verify --backend model --weights weights --answer-file answer.txt --document-file doc.txt
python -m spanver serve --backend model --weights weights --port 8765
from spanver.product import verify
result = verify(answer, document, backend='model', weights='weights')

Интерфейс доступен по адресу http://localhost:8765. Первое и последнее
смещения start и end включены и считаются с нуля по символам Unicode.
Поле confidence содержит оценку модели, не гарантию правильности. Доля
не скопированных предложений сама по себе не доказывает авторство ИИ.

Обычный компактный режим сохранён. Метрики профиля с весами относятся
только к указанному запуску с --backend model и каталогом весов.
Поддержка длинных текстов свыше 20 000 знаков в ответе или 200 000 знаков
в документе обеспечивается существующим поточным алгоритмом.

Зависимости профиля
numpy==2.3.5
onnxruntime==1.23.2
tokenizers==0.21.4
"""


def head(name):
    if name.startswith('region-'):
        record=REPORT/(name+'-fit.json')
    else:
        record=REPORT/('export-'+name+'.json')
    block=(ROOT/'experts'/(name+'.z')).read_bytes()
    require=hashlib.sha256(block).hexdigest()
    if json.loads(record.read_bytes())['model']!=require:raise ValueError('expert mismatch '+name)
    return block


def read_decision(tag):
    if not re.fullmatch('[a-z][a-z0-9-]{1,44}',tag):raise ValueError('invalid release name')
    p=REPORT/'decisions'/(tag+'.json')
    plan=json.loads(p.read_bytes())
    if plan['id']!=tag:raise ValueError('wrong plan')
    return plan


def proof(plan):
    record=REPORT/plan['validation_file']
    if record.parent!=REPORT or checksum(record)!=plan['validation_digest']:raise ValueError('validation file')
    value=json.loads(record.read_bytes())
    for key in plan['validation_keys']:value=value[key]
    if value['n']!=150:raise ValueError('need full validation')
    return {k:{f:value[k][f]for f in ('tp','fp','fn','tn','precision','recall','f1','fpr')}for k in LEVELS}


def build_archive(plan):
    settings=plan['settings']
    tag=plan['id']
    files={}
    for p in collect():
        key='spanver/'+p.relative_to(Path('spanver').resolve()).as_posix()
        files[key]=p.read_bytes()
    for label in EXTRAS:
        p=Path('spanver')/(label+'.py')
        files[p.as_posix()]=p.read_bytes()
    if settings.get('advanced'):
        for module in ['slots38','discourse38','meaning38','statement38','explain38']:
            p=Path('spanver')/(module+'.py')
            files[p.as_posix()]=p.read_bytes()
        if settings['mode'] in ('mixed','jury','fusion','course','stage','council'):
            files['spanver/mixed38.py']=Path('spanver/mixed38.py').read_bytes()
        if settings['mode']in ('jury','fusion','course','stage','council'):
            files['spanver/jury38.py']=Path('spanver/jury38.py').read_bytes()
        if settings['mode']in ('fusion','course','stage','council'):
            files['spanver/fusion38.py']=Path('spanver/fusion38.py').read_bytes()
        files['spanver/core38.py']=files['spanver/serve38.py']
        files['spanver/serve38.py']=Path('spanver/advanced38.py').read_bytes().replace(
            b'from .serve38 import Verifier as BaseVerifier',b'from .core38 import Verifier as BaseVerifier')
        if settings['mode']=='jury':
            files['spanver/serve38.py']=files['spanver/serve38.py'].replace(
                b"['mode']=='mixed'",b"['mode']=='jury'").replace(b'from .mixed38 import classify',b'from .jury38 import classify')
        if settings['mode']=='fusion':
            files['spanver/serve38.py']=files['spanver/serve38.py'].replace(
                b"['mode']=='mixed'",b"['mode']=='fusion'").replace(b'from .mixed38 import classify',b'from .fusion38 import classify')
        if settings['mode']=='course':
            files['spanver/course38.py']=Path('spanver/course38.py').read_bytes()
            files['spanver/serve38.py']=files['spanver/serve38.py'].replace(
                b"['mode']=='mixed'",b"['mode']=='course'").replace(b'from .mixed38 import classify',b'from .course38 import classify')
        if settings['mode']=='stage':
            files['spanver/stage38.py']=Path('spanver/stage38.py').read_bytes()
            files['spanver/serve38.py']=files['spanver/serve38.py'].replace(
                b"['mode']=='mixed'",b"['mode']=='stage'").replace(b'from .mixed38 import classify',b'from .stage38 import classify')
        if settings['mode']=='council':
            files['spanver/council38.py']=Path('spanver/council38.py').read_bytes()
            files['spanver/serve38.py']=files['spanver/serve38.py'].replace(
                b"['mode']=='mixed'",b"['mode']=='council'").replace(b'from .mixed38 import classify',b'from .council38 import classify')
        if settings.get('refine'):
            for module in ('narrow38','refiner38'):
                path=Path('spanver')/(module+'.py')
                files[path.as_posix()]=path.read_bytes()
            code=files['spanver/serve38.py']
            key=b'            return classify(mat,z,policy)'
            assert code.count(key)==1
            files['spanver/serve38.py']=code.replace(key,
                b"            from .refiner38 import adjust\n            return adjust(a,src,mat,z,classify(mat,z,policy),self.config['refine'],self.models)")
        if settings.get('alignment'):
            for module in ['alignment38','probe38','latent38']:
                p=Path('spanver')/(module+'.py')
                files[p.as_posix()]=p.read_bytes()
            files['spanver/core38.py']=files['spanver/core38.py'].replace(
                b'self.net=Native(self.home,graph,self.config',b'from .latent38 import loaded\n            self.net=loaded(self.home,graph,self.config')
            files['spanver/serve38.py']=files['spanver/serve38.py'].replace(
                b'    def augmented(self,a,d):',b'    def features(self,a,d):\n        from .latent38 import features\n        return features(self,a,d)\n\n    def augmented(self,a,d):')
        if settings.get('masked'):
            files['spanver/surprise38.py']=Path('spanver/surprise38.py').read_bytes()
            key='spanver/serve38.py'
            files[key]=files[key].replace(b'        signals(a,d,src,m,z)',
                b"        from .surprise38 import Russian,extend\n        if not hasattr(self,'russian'):self.russian=Russian(self.home)\n        m=extend(m,self.russian.rows(a,src))\n        signals(a,d,src,m,z)")
    files['spanver/__init__.py']=f'__version__ = "{VERSION}"\n'.encode()
    original=files['spanver/product.py'].decode('utf8')
    old='        result = verify_model(answer,document,weights,head)'
    updated="""        from pathlib import Path
        if (Path(weights)/'embedding8.data').is_file() or (Path(weights)/'model_quantized.onnx').is_file():
            from .serve38 import verify_frozen
            result = verify_frozen(answer,document,weights)
        else:
            result = verify_model(answer,document,weights,head)"""
    if original.count(old)!=1:raise ValueError('unexpected product source')
    files['spanver/product.py']=original.replace(old,updated).encode('utf-8')
    for p in ['web','cli','api','protocol_candidates','evaluate']:
        name='spanver/'+p+'.py'
        assert Path(name).read_bytes()==files[name]
    assets=dict({'native':FILES,'signed':ASSETS,'embed8':ASSET}[settings['encoder']])
    if settings.get('guard'):assets.update(GUARD)
    if settings.get('masked'):
        from spanver.surprise38 import ASSETS as RUSSIAN
        assets.update(RUSSIAN)
    names=list(settings.get('experts',[]))+['region-'+r for r in settings.get('regions',[])]+list(settings.get('heads',[]))
    heads={}
    for name in names:
        data=head(name)
        heads[name]=hashlib.sha256(data).hexdigest()
        files['spanver/heads38/'+name+'.z']=data
    spec=dict(id=tag,version=VERSION,protocol='1.0.0',assets=assets,settings=settings,heads=heads,
        expanded=NATIVE if settings['encoder']=='native'else None,validation=proof(plan))
    files['spanver/release38.json']=json.dumps(spec,ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(',',':')).encode()
    files['README.txt']=DOC.encode('utf8')
    target=io.BytesIO()
    with zipfile.ZipFile(target,mode='w',compression=zipfile.ZIP_DEFLATED,compresslevel=9)as ar:
        for key in sorted(files):
            meta=zipfile.ZipInfo(key,date_time=(2026,1,1,0,0,0))
            meta.create_system=3
            meta.external_attr=0o100644<<16
            ar.writestr(meta,files[key],compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    return target.getvalue()


def main(tag):
    plan=read_decision(tag)
    block=build_archive(plan)
    assert block==build_archive(plan)
    name=ROOT/'bundles'/(tag+'.zip')
    name.parent.mkdir(exist_ok=True,parents=True)
    if name.exists():
        if block!=name.read_bytes():raise ValueError('use another trial name')
    else:
        with name.open('xb')as f:f.write(block)
    print(tag,len(block),checksum(name))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('tag')
    main(**vars(p.parse_args()))
