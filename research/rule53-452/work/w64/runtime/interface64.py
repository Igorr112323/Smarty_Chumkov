"""Product adapter generator. It never evaluates customer inputs."""
import hashlib
from pathlib import Path

ORIGINAL='96fccf31d31e24bb5884f4f21bf6d1a5f80780cbd8f52cd9fa4d60bd15335c19'
E2_SOURCE='df8664e0a535644f78a84ef103f3b9bc32e7fbe43d77676cd0d84d50a1159f10'
Q_ORIGINAL='d398c3acaa8d500b5368f9f957982f22bbf2ca37776b72d139003c02c3dbc970'
CI='865679b355195426643a8158e924076a28a68992e9b8acc2851b14e43b73d9e9'
LONG=dict(name='Q-18651',stage='Q',schema='compact63.1',recipe=[1,3,3,0.7,0.25,3])
FEATURES=10
SCHEMA='compact64.1'
LIMITS=(4096,65536)

def check_q(p):
    import json
    assert hashlib.sha256(p.read_bytes()).hexdigest()==Q_ORIGINAL
    q=json.loads(p.read_bytes())
    weights=q.pop('weights')
    assert q==LONG and set(weights)=={'theta'} and len(weights['theta'])==FEATURES


def configuration64(model,theta,name):
    import math
    if not isinstance(name,str) or not name or not isinstance(model,dict):
        raise ValueError('Expected a nonempty name and a JSON object for the model')
    theta=list(theta)
    if len(theta)!=FEATURES or not all(type(x) in (float,int) and math.isfinite(x) for x in theta):
        raise ValueError('Expected a fresh ten-coefficient theta for this fold or final model')
    return dict(name=name,model=model,theta=theta,long=dict(LONG,recipe=list(LONG['recipe'])),schema=SCHEMA)


def generated(old,model_sha,json_sha,name):
    """Retain the exact numeric operations and interface from the published source."""
    assert hashlib.sha256(old).hexdigest()==ORIGINAL
    old=old.decode('utf8')
    def before(start,end):
        i=old.index(start)
        return old[i:old.index(end,i)]
    header=before('"""SpanVer','MODEL_SHA=')
    checks=before('LIMIT=','def decode').replace('compact63.dat','model64.json.z')
    public=before('def verify(','import re, math')
    math=before('import re, math','"""Exact quotation')
    mixture=old[old.index('def predict(raw,'):]
    stamp=dict(MODEL_SHA=model_sha,NUMERIC_SHA=json_sha,CALIBRATION_SHA=CI,NAME=name,LONG=LONG,
               ACTIVE_VERSION=SCHEMA,ROUTE_LIMITS=LIMITS)
    constants=''.join(k+' = '+repr(v)+'\n' for k,v in stamp.items())
    source='\n'.join((header,constants,checks,math,WORKER,public,mixture))
    assert 'from .entry63 import analyze' in source
    assert '_citation' not in source and 'compact63.dat' not in source
    compile(source,'spanver/product.py','exec')
    return source.encode('utf8')


WORKER=r'''
def _check_config(cfg):
    if (not isinstance(cfg,dict) or cfg.get('schema')!=ACTIVE_VERSION or
        cfg.get('long')!=LONG or not isinstance(cfg.get('name'),str) or not cfg['name'] or
        not isinstance(cfg.get('model'),dict)):
        raise ValueError('Сборка не соответствует формату compact64.1.')
    t=cfg.get('theta')
    if not isinstance(t,(tuple,list)) or len(t)!=10 or not all(type(v) in (int,float) and math.isfinite(v) for v in t):
        raise ValueError('Ожидается десять числовых весов для этого обучения.')
    return cfg

def decode(payload):
    """Decode a local envelope, including a supplied development fold if requested."""
    try:
        obj=json.loads(zlib.decompress(payload))
    except (ValueError,zlib.error,TypeError,UnicodeError):
        raise ValueError('Ошибочный формат модели.') from None
    return _check_config(obj)

@lru_cache(maxsize=1)
def _load(model_id,cal_id):
    # Verify loaded bytes before decoding and do not depend on file names for identity.
    payload=_verified(_MODEL,MODEL_SHA)
    raw=zlib.decompress(payload)
    if hashlib.sha256(raw).hexdigest()!=NUMERIC_SHA:
        raise ValueError('Повреждены параметры модели.')
    cfg=_check_config(json.loads(raw))
    if cfg['name']!=NAME:
        raise ValueError('Сборка и параметры имеют разные имена.')
    cfg['_mixture']=json.loads(_verified(_CFILE,CALIBRATION_SHA))
    return cfg

def _resources():
    return _load(_stamp(_MODEL),_stamp(_CFILE))

def _stream(a,d,theta):
    """Inclusive coordinates and E2 conditional attention on blocks of 256 tokens."""
    src=[]
    one,two,three={},{},{}
    positions,pairs,triples={},{},{}
    prev=older=-1
    cache={}
    for match in _TOK.finditer(_HDR.sub('\n',d)):
        key=_norm(match.group(),cache)[2]
        pos=(len(src),0)
        src.append(key)
        one[key]=one.get(key,0)+1
        positions[key]=pos
        if prev>=0:
            pair=prev<<16|key
            two[pair]=two.get(pair,0)+1
            pairs[pair]=pos
            if older>=0:
                triple=older<<32|pair
                three[triple]=three.get(triple,0)+1
                triples[triple]=pos
        older,prev=prev,key
    index=(None,None,None,None,src,one,two,three,positions,pairs,triples,None,None)
    history=[{},{},0,-1,-1]
    hits=_TOK.finditer(a)
    while True:
        rows=[]
        coords=[]
        for m in hits:
            rows.append(_norm(m.group(),cache))
            coords.append((m.start(),m.end()-1))
            if len(rows)==256:break
        if not rows:break
        for (left,right),vector in zip(coords,channels(_next_counts(index,rows,history)[0],theta),strict=True):
            yield left,right,vector,token_risk(vector)

def iter_tokens(answer,document):
    validate(answer,document)
    theta=_resources()['theta']
    return (dict(start=l,end=r,features=v,risk=x) for l,r,v,x in _stream(answer,document,theta))

def _bounds(left,right,length):
    if type(left) is not int or type(right) is not int or not (0<=left<=right<length):
        raise ValueError('Недопустимые координаты фрагмента.')

def _describe(answer,intervals,events,lefts,rights,risks):
    from .module import predict_type
    result=[]
    for l,r,kind in events:
        _bounds(l,r,len(answer))
        if not isinstance(kind,str):
            raise ValueError('Неизвестная метка события.')
    first=0
    for l,r in intervals:
        _bounds(l,r,len(answer))
        if result and l<=result[-1]['end']:
            raise ValueError('Пересекающиеся или неупорядоченные интервалы.')
        tag=''
        overlap=0
        for u,v,name in events:
            shares=min(r,v)+1-max(l,u)
            if shares>overlap and name and name!='=':
                tag=name
                overlap=shares
        while first<len(rights) and rights[first]<l:first+=1
        j=first
        acc=0.0
        while j<len(lefts) and lefts[j]<=r:
            acc+=risks[j]
            j+=1
        risk=0.50+0.44*acc/max(1,j-first)
        if tag:
            risk=max(0.80,risk)
        else:
            tag=predict_type(answer[l:r+1],0.0)
        result.append(dict(start=l,end=r,type=tag,risk=round(risk,8),confidence=round(0.45+0.5*risk,8)))
    return result

def _short(a,d,cfg):
    from . import plugin64
    if hasattr(plugin64,'analyze64'):
        intervals,events=plugin64.analyze64(d,a,cfg['model'])
    else:
        intervals=plugin64.infer64(d,a,cfg['model'])
        events=()
    intervals=tuple(intervals)
    events=tuple(events)
    totals=[0.0]*5
    risk=0.0
    count=0
    lefts=[]
    rights=[]
    risks=[]
    for l,r,t,v in _stream(a,d,cfg['theta']):
        totals[0]+=t[0]
        totals[1]+=t[1]
        totals[2]+=t[2]
        totals[3]+=t[3]
        totals[4]+=t[4]
        count+=1
        risk+=v
        if intervals:
            lefts.append(l)
            rights.append(r)
            risks.append(v)
    if not count:raise ValueError('Ответ не содержит токенов.')
    items=_describe(a,intervals,events,lefts,rights,risks)
    meta=dict(tokens=count,token_feature_means=[round(x/count,10) for x in totals],
              mean_token_risk=round(risk/count,10),token_features=NAMES,
              path='plugin64',detector=cfg['name'],attention='conditional-copy-lm-v1',
              method=cfg['name'],score_is_probability=False,confidence_calibrated=False)
    return items,meta

def _long(a,d,cfg):
    # Remaining parameters of Q are fixed. Never use historical theta or historical fold files.
    from .entry63 import analyze
    q=dict(LONG,weights={'theta':cfg['theta']})
    items,stats=analyze(a,d,q)
    stats.update(detector=LONG['name'],path='E2-'+stats['path'],method=cfg['name'])
    return items,stats

def _compact(answer,document,model,fold=False):
    if fold:_check_config(model)
    if len(answer)>ROUTE_LIMITS[0] or len(document)>ROUTE_LIMITS[1]:
        spans,stats=_long(answer,document,model)
    else:
        spans,stats=_short(answer,document,model)
    if fold:
        share=round(copy_novelty(answer,document),4)
        meta=dict(ai_share_raw=share,ai_share_calibrated=False,ai_share_estimator='mechanical-fold')
    else:
        share,meta=estimate(answer,document,model['_mixture'])
        if not meta.get('ai_share_validation_accepted'):
            raise ValueError('Калибровка смеси не подтверждена.')
    return attach(dict(spans=spans,ai_share=share,meta=dict(answer_len=len(answer),doc_len=len(document),
                  n_spans=len(spans),backend='compact',**stats,**meta)))

def verify_fold(answer,document,cfg):
    """Use only weights supplied by the caller. No access to full model or CI curve."""
    validate(answer,document)
    return _compact(answer,document,cfg,True)
'''
