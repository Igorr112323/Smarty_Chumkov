"""SpanVer public local interface, CPU inference and verified model loading."""
from pathlib import Path
from functools import lru_cache
import hashlib
import json
import time
import zlib
from .answer_risk import attach
from . import share_calibration as _share
from .release63 import MODEL_SHA, CALIBRATION_SHA, NAME

LIMIT=2_000_000
BACKENDS=('compact','model','lexical')
HEAD_FILE=str(Path(__file__).with_name('model_head.json'))
_MODEL=Path(__file__).with_name('compact63.dat')

def validate(answer,document,question=None):
    for k,v in (('Ответ',answer),('Документ',document),('Вопрос',question)):
        if v is None and k=='Вопрос':continue
        if not isinstance(v,str) or not v.strip():raise ValueError(k+' должен содержать текст.')
        if len(v)>LIMIT:raise OverflowError(k+' длиннее 2 000 000 знаков.')
        if '\x00' in v:raise ValueError('Вход содержит нулевой байт. Проверьте кодировку UTF-8.')
        try:v.encode('utf-8')
        except UnicodeError:raise ValueError('Требуется корректный текст UTF-8.') from None

def _stamp(path):
    if path.is_symlink():raise ValueError('Недопустимая ссылка на файл модели.')
    x=path.stat()
    return (x.st_size,x.st_mtime_ns,x.st_ctime_ns,x.st_ino)

def _verified(path,expected):
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=expected:
        raise ValueError('Контрольная сумма модели не совпадает.')
    return data

def decode(payload):
    obj=json.loads(zlib.decompress(payload))
    if obj['schema']!='compact63.1':raise ValueError('Неизвестная версия модели.')
    if obj['stage'] in ('E','PE'):
        m=obj['weights']
        for key in ('W','S'):
            if key in m:
                for head in m[key]:
                    head[-1]={int(k):v for k,v in head[-1].items()}
    return obj

@lru_cache(maxsize=1)
def _load(model_id,cal_id):
    _verified(_share.FILE,CALIBRATION_SHA)
    cfg=decode(_verified(_MODEL,MODEL_SHA))
    if cfg['name']!=NAME:raise ValueError('Сборка и параметры имеют разные имена.')
    return cfg
def _resources():
    return _load(_stamp(_MODEL),_stamp(_share.FILE))

def iter_tokens(answer,document):
    """Yield Unicode-inclusive token coordinates, five numerical values and bounded risk."""
    validate(answer,document)
    from .entry63 import tokens
    return tokens(answer,document,_resources()['weights']['theta'])

def _compact(answer,document,model,fold=False):
    from .entry63 import analyze
    spans,stats=analyze(answer,document,model)
    if fold:
        share=round(_share.copy_novelty(answer,document),4)
        meta=dict(ai_share_raw=share,ai_share_calibrated=False,ai_share_estimator='mechanical-fold')
    else:
        share,meta=_share.estimate(answer,document)
        if not meta.get('ai_share_validation_accepted'):raise ValueError('Калибровка смеси не подтверждена.')
    return attach(dict(spans=spans,ai_share=share,meta=dict(answer_len=len(answer),doc_len=len(document),
           n_spans=len(spans),backend='compact',**stats,**meta)))

def verify(answer,document,*,backend='compact',weights=None,head=HEAD_FILE,question=None):
    start=time.perf_counter()
    validate(answer,document,question)
    if backend=='compact':
        result=_compact(answer,document,_resources())
    elif backend=='model':
        from .model_features import ModelUnavailable
        from .model_score import verify_model
        if not weights:raise ModelUnavailable('Укажите каталог локальных весов через --weights.')
        result=verify_model(answer,document,weights,head)
    elif backend=='lexical':
        from .module import verify as historical
        result=historical(answer,document,question=question)
    else:raise ValueError('Неизвестный режим.')
    result['meta'].update(elapsed_ms=round((time.perf_counter()-start)*1000,3),
                          offsets='unicode-zero-based-inclusive',
                          reliability=round(1-result['answer_risk'],6),
                          ai_share_definition='noncopy_sentence_fraction',
                          ai_authorship_verified=False)
    return result

