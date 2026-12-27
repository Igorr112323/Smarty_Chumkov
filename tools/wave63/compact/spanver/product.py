"""SpanVer public local interface, CPU inference and verified model loading."""
from pathlib import Path
from functools import lru_cache
import hashlib
import json
import time
import zlib
"""Deterministic descriptive aggregation; it is not a calibrated probability."""


def attach(result):
    spans = result.get('spans', [])
    value = max((float(s['risk']) for s in spans), default=0.0)
    result['answer_risk'] = round(max(0.0, min(1.0, value)), 4)
    return result

_CFILE=Path(__file__).with_name('share_calibration.json')
MODEL_SHA='c4f423bdf6770f60173b84e69f80e45d4490629fa8a34c813f8b377cc5d87513'
CALIBRATION_SHA='865679b355195426643a8158e924076a28a68992e9b8acc2851b14e43b73d9e9'
NAME='Q-18651'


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
    calibration=json.loads(_verified(_CFILE,CALIBRATION_SHA))
    cfg=decode(_verified(_MODEL,MODEL_SHA))
    if cfg['name']!=NAME:raise ValueError('Сборка и параметры имеют разные имена.')
    cfg['_mixture']=calibration
    return cfg
def _resources():
    return _load(_stamp(_MODEL),_stamp(_CFILE))

def iter_tokens(answer,document):
    """Yield Unicode-inclusive token coordinates, five numerical values and bounded risk."""
    validate(answer,document)
    from .entry63 import tokens
    return tokens(answer,document,_resources()['weights']['theta'])

def _compact(answer,document,model,fold=False):
    text=_HDR.sub('\n',document)
    if answer.strip() in text:
        spans,stats=_citation(answer,text,model['weights']['theta'],model['name'])
    else:
        from .entry63 import analyze
        spans,stats=analyze(answer,document,model)
    if fold:
        share=round(copy_novelty(answer,document),4)
        meta=dict(ai_share_raw=share,ai_share_calibrated=False,ai_share_estimator='mechanical-fold')
    else:
        share,meta=estimate(answer,document,model['_mixture'])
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


import re, math
from .module import stem
_TOK = re.compile(r'\S+')

_HDR = re.compile(r'(?m)^[ \t]*##[ \t]+\d+[ \t]*\r?(?:\n|$)')

_DEC = re.compile(r'\d')

_STOP = frozenset(('это этою как так что этот того этом этом того тот для при его их ее от или когда если есть был были было была будет '
 'чтобы только уже более также мог этом как могут после быть она они из где может между над ещё но как который которая которое которые '
 'эти этом среди также по через такого может который при этом например либо какой ничего даже своих тех них тем том этот всех другой '
 'части его ее был стать чего там того может этом значит может даже стало всё него том они при этом тоже можно даже через особенно таких '
 'является находится имеет этом только еще при этом также таких какой некоторых другими случае виде более того').split())

_PUN = "–-—_.,:;?!…«»[](){}“”\\\"'*=<>|/~+•●"

def _norm(token,cache):
    cached=cache.get(token)
    if cached is not None:
        return cached
    clean=token.strip(_PUN)
    name=int(bool(clean) and clean[0].isupper() and len(clean)>1)
    lower=clean.lower().replace('ё','е')
    digit=bool(_DEC.search(lower))
    if digit: lower=lower.replace(',','.')
    key=stem(lower) if len(lower)>3 and not digit else lower
    h=zlib.crc32((key or token).encode())&65535
    out=(lower,key,h,int(len(lower)>2 and lower not in _STOP or digit),int(digit),name)
    if len(cache)<16000 and len(token)<=256:cache[token]=out
    return out

def _next_counts(doc,rows,history):
    """Return exact mass cardinalities and position-specific context cosine.

    Positions of the same group share a logit. Group expansion is analytical.
    Projections in the aligned five-slot contexts use (offset, word bucket)
    coordinates. Causal gate sizes use no current or future answer symbol.
    """
    text,words,roots,pre,seq,dc,db,dt,anchors,before,after,signs,parts=doc
    n=len(seq)
    tail1=seq[-1] if n else -1
    tail2=(seq[-2]<<16|seq[-1]) if n>1 else -1
    hist,pairs,total,prev,older=history
    keys=[u[2] for u in rows]
    size=len(rows)
    lm=[]
    links=[]
    for i,h in enumerate(keys):
        pb=older<<16|prev
        p=prev<<16|h
        q=pb<<16|h
        dn=dc.get(prev,0)-(prev==tail1) if prev>=0 else 0
        tn=db.get(pb,0)-(pb==tail2) if pb>=0 else 0
        an=hist.get(prev,0)-1 if prev>=0 else 0
        hits=dc.get(h,0)
        du=db.get(p,0)
        dv=dt.get(q,0)
        j=-1
        cosine=0.
        part=-1
        if hits:
            if dv:
                j,part=after[q]
            elif du:
                j,part=before[p]
            elif i+1<size and (h<<16|keys[i+1]) in before:
                k,part=before[h<<16|keys[i+1]]
                j=k-1
            else:
                j,part=anchors[h]
            al = (i if i < 2 else 2) + (size-i-1 if i+3>size else 2) + 1
            dl = (j if j < 2 else 2) + (n-j-1 if j+3>n else 2) + 1
            equal=1
            if i and j and seq[j-1]==keys[i-1]:equal+=1
            if i>1 and j>1 and seq[j-2]==keys[i-2]:equal+=1
            if i+1<size and j+1<n and seq[j+1]==keys[i+1]:equal+=1
            if i+2<size and j+2<n and seq[j+2]==keys[i+2]:equal+=1
            cosine=equal/math.sqrt(al*dl)
        links.append((j,part))
        count=hist.get(h,0)
        joint=pairs.get(p,0)
        lm.append((n,dn,tn,total,an,hits,du,dv,count,joint,cosine))
        hist[h]=count+1
        if prev>=0:pairs[p]=joint+1
        older,prev=prev,h
        total+=1
    history[2:]=[total,prev,older]
    return lm,links

def channels(lm,theta):
    log=math.log;exp=math.exp
    o0,o1,o2,o3,o4=theta[:5]
    s0,s1,s2,s3,s4=theta[5:10]
    n0=lm[0][0] if lm else 0
    # The document token count is invariant across a single answer block.
    if n0:
        z=o0+s0/(1+n0)
        w0=exp(z)
        h0=w0*(log(n0)-z)
    else:w0=h0=0.
    features=[]
    for row in lm:
        assert row[0]==n0
        norm=1.+w0
        mass=w0
        pd=w0*row[5]/n0 if n0 else 0.
        pa=1./65536
        entropy=h0
        outputs=1+n0
        n=row[1]
        if n:
            z=o1+s1/(1+n)
            weight=exp(z)
            norm+=weight
            entropy+=weight*(log(n)-z)
            outputs+=n
            mass+=weight
            pd+=weight*row[6]/n
        n=row[2]
        if n:
            z=o2+s2/(1+n)
            weight=exp(z)
            norm+=weight
            entropy+=weight*(log(n)-z)
            outputs+=n
            mass+=weight
            pd+=weight*row[7]/n
        n=row[3]
        if n:
            z=o3+s3/(1+n)
            weight=exp(z)
            norm+=weight
            entropy+=weight*(log(n)-z)
            outputs+=n
            pa+=weight*row[8]/n
        n=row[4]
        if n:
            z=o4+s4/(1+n)
            weight=exp(z)
            norm+=weight
            entropy+=weight*(log(n)-z)
            outputs+=n
            pa+=weight*row[9]/n
        l=log(norm)
        total=pd+pa
        features.append(((l+entropy/norm)/log(outputs) if outputs>1 else 0.,mass/norm,row[10],-log(total/norm),pd/total))
    return features

NAMES=('attention_entropy_normalized','document_attention_mass','context_cosine',
       'surprisal_nats','posterior_document_mass')

def token_risk(ch):
    a,b,c,d,e=ch
    return max(0.,min(1.,.14*a+.06*(1.-b)+.28*(1.-c)+.25*min(1.,d/14.)+.27*(1.-e)))

"""Exact quotation case. Every answer token still has five learned signals and a risk."""
def _citation(a,text,theta,name):
    src=[]
    dc,db,dt={}, {}, {}
    positions,pairs,triples={},{},{}
    prev=older=-1
    cache={}
    for match in _TOK.finditer(text):
        key=_norm(match.group(),cache)[2]
        pos=(len(src),0)
        src.append(key)
        dc[key]=dc.get(key,0)+1
        positions[key]=pos
        if prev>=0:
            pair=prev<<16|key
            db[pair]=db.get(pair,0)+1
            pairs[pair]=pos
            if older>=0:
                triple=older<<32|pair
                dt[triple]=dt.get(triple,0)+1
                triples[triple]=pos
        older,prev=prev,key
    index=(None,None,None,None,src,dc,db,dt,positions,pairs,triples,None,None)
    history=[{},{},0,-1,-1]
    sums=[0.]*5
    count=0
    risk=0.
    hits=_TOK.finditer(a)
    while True:
        items=[]
        for m in hits:
            items.append(_norm(m.group(),cache))
            if len(items)==256:break
        if not items:break
        signals=channels(_next_counts(index,items,history)[0],theta)
        for t in signals:
            sums[0]+=t[0];sums[1]+=t[1];sums[2]+=t[2];sums[3]+=t[3];sums[4]+=t[4]
            risk+=token_risk(t)
        count+=len(items)
    if not count:raise ValueError('Ответ не содержит токенов.')
    return [],dict(tokens=count,token_feature_means=[round(x/count,10) for x in sums],
        mean_token_risk=round(risk/count,10),token_features=NAMES,path='literal',
        attention='conditional-copy-lm-v1',method=name,score_is_probability=False,confidence_calibrated=False)


def predict(raw, backend='lexical', payload=None):
    value = max(0., min(1., raw))
    if payload is None:
        if not _CFILE.is_file():
            return round(value,4)
        payload = json.loads(_CFILE.read_text(encoding='utf-8'))['curves'][backend]
    return round(max(0., min(1., payload['intercept']+payload['slope']*value)),4)
def copy_novelty(answer, document):
    """Fraction of sentence units not copied from document units (NOT AI origin).

    Unit-count weighting matches the declared synthetic source-count target;
    unlike a support deficit it does not call supported paraphrases copies.
    Unicode/case/whitespace normalization does not rewrite facts or offsets.
    """
    import re
    import unicodedata
    def units(text):
        return [re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', m.group()).casefold()).strip()
                for m in re.finditer(r'[^.!?\n]+[.!?]?', text or '') if m.group().strip()]
    source = set(units(document))
    response = units(answer)
    return sum(unit not in source for unit in response) / len(response) if response else 0.
def estimate(answer, document, payload):
    """The shipped contract estimator is lexical in BOTH product backends.

    The model-specific signal is deliberately not exposed as contract ai_share.
    Curve availability is distinct from CI validation acceptance and authorship.
    Empty/whitespace-only input remains zero regardless of fitted intercept.
    """
    raw = copy_novelty(answer, document)

    calibrated = payload.get('signal_schema') == 'sentence-copy-novelty-v1' and 'lexical' in payload.get('curves', {})
    value = predict(raw, payload=payload['curves']['lexical']) if calibrated else round(raw, 4)
    if not (answer or '').strip():
        value = 0.
    accepted = calibrated and payload.get('accepted_backends', {}).get('lexical') is True
    return value, {'ai_share_raw': raw, 'ai_share_calibrated': calibrated,
                   'ai_share_validation_accepted': accepted, 'ai_share_estimator': 'lexical',
                   'ai_share_signal_schema': 'sentence-copy-novelty-v1',
                   'ai_share_scope': 'Calibrated synthetic sentence-source mixture; NOT proof of AI authorship' if accepted else 'UNCALIBRATED synthetic sentence-copy novelty; NOT proof of AI authorship',
                   'model_ai_share_status': 'experimental_not_shipped'}
