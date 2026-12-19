"""Public inference API shared by CLI and the loopback server."""
import time

from .answer_risk import attach
from .evidence34 import select, route
from .model_features import ModelUnavailable
from .model_score import HEAD_FILE, verify_model
from .share_calibration import estimate

LIMIT = 2_000_000
BACKENDS = ('compact','model','lexical')


def validate(answer, document, question=None):
    for name,value in (('Ответ',answer),('Документ',document),('Вопрос',question)):
        if name == 'Вопрос' and value is None:
            continue
        if not isinstance(value,str) or not value.strip():
            raise ValueError(name + ' должен содержать текст.')
        if len(value)>LIMIT:
            raise OverflowError(name + ' длиннее 2 000 000 знаков.')
        if '\x00' in value:
            raise ValueError('Вход содержит нулевой байт. Проверьте кодировку UTF-8.')
        try:
            value.encode('utf-8')
        except UnicodeError:
            raise ValueError('Требуется корректный текст UTF-8.') from None


def verify(answer, document, *, backend='compact', weights=None, head=HEAD_FILE, question=None):
    start = time.perf_counter()
    validate(answer,document,question)
    if backend=='model':
        if not weights:
            raise ModelUnavailable('Укажите каталог локальных весов через --weights.')
        result = verify_model(answer,document,weights,head)
    elif backend=='lexical':
        from .module import verify as historical
        result = historical(answer,document,question=question)
    elif backend=='compact':
        spans = select(answer,document)
        share,meta = estimate(answer,document)
        method = route(answer,document)
        result = attach(dict(spans=spans,ai_share=share,meta=dict(
            answer_len=len(answer),doc_len=len(document),n_spans=len(spans),
            backend='compact',method=method,**meta)))
    else:
        raise ValueError('Неизвестный режим.')
    result['meta'].update(elapsed_ms=round((time.perf_counter()-start)*1000,3),
                          offsets='unicode-zero-based-inclusive',
                          reliability=round(1-result['answer_risk'],6),
                          ai_share_definition='noncopy_sentence_fraction',
                          ai_authorship_verified=False)
    return result
