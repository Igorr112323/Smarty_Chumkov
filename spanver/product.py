"""Public inference API shared by CLI and the loopback server."""
import time

def attach(result):
    spans = result.get('spans', [])
    value = max((float(s['risk']) for s in spans), default=0.0)
    result['answer_risk'] = round(max(0.0, min(1.0, value)), 4)
    return result

from pathlib import Path
HEAD_FILE = str(Path(__file__).with_name("model_head.json"))


LIMIT = 2_000_000
BACKENDS = ('compact','model','lexical')


import re
from functools import lru_cache
from .module import stem
_WORD = re.compile(r'\d+(?:[.,]\d+)?|[a-zа-яё]+',re.I)
_HEADER = re.compile(r'(?m)^##[ \t][^\n]*\n')
WEIGHTS=Path(__file__).with_name('evidence34.zlib')
from math import exp, fsum, log
import math
SCHEMA='compact-align65-whitespace-v1'

FILE = Path(__file__).with_name('share_calibration.json')
def predict(raw, backend='lexical', payload=None):
    value = max(0., min(1., raw))
    if payload is None:
        if not FILE.is_file():
            return round(value,4)
        payload = _payload65()['curves'][backend]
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
def estimate(answer, document):
    """The shipped contract estimator is lexical in BOTH product backends.

    The model-specific signal is deliberately not exposed as contract ai_share.
    Curve availability is distinct from CI validation acceptance and authorship.
    Empty/whitespace-only input remains zero regardless of fitted intercept.
    """
    raw = copy_novelty(answer, document)
    payload = _payload65() if FILE.is_file() else {}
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
def _payload65():
    raw = FILE.read_bytes()
    if raw == b'{\n  "schema": "source-mixture-share-v2",\n  "signal_schema": "sentence-copy-novelty-v1",\n  "contract_backend": "lexical",\n  "contract_applies_to": [\n    "lexical",\n    "ensemble"\n  ],\n  "scope": "Calibrated synthetic sentence-source mixture estimator; NOT proof of AI authorship",\n  "ai_origin_ground_truth": false,\n  "fit_split": "train",\n  "evaluation_split": "val",\n  "curves": {\n    "lexical": {\n      "method": "bounded-affine-least-squares-v1",\n      "slope": 1.0,\n      "intercept": 0.0,\n      "observations": 60\n    }\n  },\n  "validation_accepted": true,\n  "accepted_backends": {\n    "lexical": true,\n    "model": false\n  },\n  "model_share_status": "experimental_not_shipped",\n  "data_version": "data-v4.1.0",\n  "approved_data_manifest_sha256": "902f690f40c0a6ba8f30d935b30efddd682617fd66c20c85afab772c4edc2dcb",\n  "data_freeze_run_url": "https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47175887634",\n  "training_data_sha256": {\n    "train.jsonl": "9d435b3a0cf6663bf2b6b17d304dd3e3a87248446dba63dd140b7d54b46fa00a",\n    "val.jsonl": "d2f1bccdbbe822792b8c78ced7380c5ca4518c484d25b76d71b7a344f75016e6"\n  },\n  "registry_manifest_sha256": "5df3defdd81eef6e76c1e1e64cf1190fb62eaad32f23f6c4f1441aa52431e5b3",\n  "training_split": "train",\n  "selection_split": "val",\n  "protected_data_used_for_selection": false,\n  "source_mixtures_sha256": "3fdb53b44ac260efb102572989b1d9329a9c85f482dbc3c56100beeded4e0ae4",\n  "training_source": {\n    "created_utc": "2026-12-04T02:09:03.245764+00:00",\n    "run_url": "https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47249260028",\n    "run_id": "47249260028",\n    "run_attempt": "1",\n    "actor": "Igorr112323",\n    "event": "workflow_dispatch",\n    "sha": "d84899289b8d82132912bcc337e70c5bc71fc6a7",\n    "runner_sha": "d84899289b8d82132912bcc337e70c5bc71fc6a7",\n    "ref": "refs/heads/arena/a09b0669-smarty-chumkov"\n  }\n}\n':
        return {'signal_schema': 'sentence-copy-novelty-v1', 'accepted_backends': {'lexical': True, 'model': False}, 'curves': {'lexical': {'method': 'bounded-affine-least-squares-v1', 'slope': 1.0, 'intercept': 0.0, 'observations': 60}}}
    import io,json
    with io.TextIOWrapper(io.BytesIO(raw), encoding='utf-8') as source:
        return json.loads(source.read())


_RX68=re.compile(r'\d+(?:[.,]\d+)?|[^\W\d_]+|[%₽$€£¥°+−-]')
_S68=re.compile(r'[.!?…;]+[»"\')\]]*(?=\s|$)|[\r\n]+')
_BLOCK68=set('и или а но что как на под об его это этом в за к из с о по для же с без было была был быть уже он она они не до после'.split())
_NUM68={k:str(i)for i,row in enumerate(('ноль нуль','один одна одно одну','два две','три','четыре','пять','шесть','семь','восемь','девять','десять','одиннадцать','двенадцать','тринадцать','четырнадцать','пятнадцать','шестнадцать','семнадцать','восемнадцать','девятнадцать','двадцать'))for k in row.split()}
_UNIT68={v:k for k,row in (('кг','килограмм килограммов килограмма'),('руб','рублей рубль рубля ₽'),('%','процент процентов процента'),('км','километр километров километра'),('ч','час часа часов'),('мин','минута минуты минут'),('млн','миллион миллиона миллионов'),('тыс','тысяча тысячи тысяч'))for v in row.split()}
def _cut68(text):
    ranges=[];start=0
    for m in _S68.finditer(text):
        if m[0]=='.'and m.end()<len(text):
            t=re.search(r'(\w+)$',text[max(start,m.start()-8):m.start()])
            if t and(t[1].casefold()in ('г','гг','стр','ул','руб','млн','тыс','мин','кв','тел','п','см','им','ст','ч')or len(t[1])==1 and t[1].isupper()):continue
        ranges.append((start,m.end()));start=m.end()
    ranges.append((start,len(text)))
    out=[]
    for l,r in ranges:
        while l<r and text[l].isspace():l+=1
        while r>l and text[r-1].isspace():r-=1
        if r>l:out.append((l,r-1))
    return out
def _lex68(text,pos,cache):
    rows=[]
    for l,r in pos:
        row=[]
        for m in _RX68.finditer(text,l,r+1):
            s=m[0]
            if s not in cache:
                z=s.casefold().replace('ё','е')
                z=_UNIT68.get(z,_NUM68.get(z,z))
                if z[0].isdigit():
                    u,_,v=z.replace(',','.').partition('.')
                    z=(u.lstrip('0')or'0')+('.'+v.rstrip('0')if v.rstrip('0')else'')
                cache[s]=(z,stem(z)if z[0].isalpha()else z,z[0].isdigit(),s[0].isupper())
            row.append((*cache[s],m.start(),m.end()-1))
        rows.append(row)
    return rows
def _fact68(row):
    form=[];detail=[];n=0
    for z,y,num,upper,l,r in row:
        if num:
            form.append('#');detail.append((z,l,r,'number'))
        elif z=='не':detail.append((len(form),l,r,'contradiction'))
        else:
            n+=int(z[0].isalpha()and z not in _BLOCK68)
            form.append(z)
    return (tuple(form),n),detail
def _matches68(a,d,pos,rows,source):
    index={}
    for row in source:
        (key,n),detail=_fact68(row)
        if n:index.setdefault(key,set()).add(tuple((v,t)for v,_,_,t in detail))
    out=[]
    if '?'in a or '?'in d:return
    for row,(l,r) in zip(rows,pos):
        (key,n),detail=_fact68(row)
        options=index.get(key)
        if not options:return
        mark=tuple((v,t)for v,_,_,t in detail)
        if mark in options:continue
        if len(options)!=1:return
        ref=next(iter(options))
        old=[v for v,t in ref if t=='number']
        changed=[(x,y,'number')for u,(w,x,y)in zip(old,[(v,x,y)for v,x,y,t in detail if t=='number'])if w!=u]
        neg=[v for v,t in ref if t=='contradiction']
        current=[(v,x,y)for v,x,y,t in detail if t=='contradiction']
        if neg!=[v for v,x,y in current]:
            if not neg and len(current)==1:
                _,x,y=current[0];changed.append((x,y,'contradiction'))
            elif len(neg)==1 and not current:changed=[(l,r,'contradiction')]
            else:return
        out.extend((x,y,t,l,r)for x,y,t in sorted(changed))
    return out
def _view68(a,d):
    pos=_cut68(a);cache={}
    rows=_lex68(a,pos,cache);source=_lex68(d,_cut68(d),cache)
    fixed=[]if a.strip()==d.strip()else _matches68(a,d,pos,rows,source)
    return pos,rows,source,fixed
def _vector68(a,d,view,means):
    pos,rows,src,_=view
    words=set();bi=set();grams=set();index={};freq={};nums=set()
    for i,row in enumerate(src):
        keys=[]
        for q,w,m,_,_,_ in row:
            words.add(q);freq[w]=freq.get(w,0)+1
            if m:nums.add(q)
            if q not in _BLOCK68:
                index.setdefault(w,set()).add(i)
                keys.append(w)
        bi.update(zip(keys,keys[1:]));grams.update(zip(keys,keys[1:],keys[2:]))
    inv={k:1/(v+1) for k,v in freq.items()}
    ntokens=max(1,sum(freq.values()));nlines=max(1,len(src))
    def avg(u):return sum(u)/max(1,len(u))
    def rowfeat(s):
        keys=[];quant=[];upper=[];miss=raw=neg=0;bag=[0]*nlines
        for j,(q,w,num,cap,l,r)in enumerate(s):
            neg+=q=='не'
            if q in _BLOCK68:continue
            if num:quant.append(q not in nums)
            if j and cap:upper.append(w not in freq)
            keys.append(w);raw+=q in words;miss+=w not in freq
            for i in index.get(w,()):bag[i]+=1
        n=len(keys);k=n or 1
        return [math.log1p(len(s)),math.log1p(n),n/ntokens,len(set(keys))/k,
          raw/k,miss/k,math.log1p(miss),sum([x in bi for x in zip(keys,keys[1:])])/max(1,n-1),
          sum([p in grams for p in zip(keys,keys[1:],keys[2:])])/max(1,n-2),max(bag)/k,(nlines-bag.count(0))/nlines,
          sum([inv.get(x,1.)for x in keys])/k,math.log1p(len(quant)),avg(quant),float(any(quant)),
          math.log1p(len(upper)),avg(upper),float(any(upper)),neg/k]
    whole=rowfeat([x for s in rows for x in s])
    group=[rowfeat(s)for s in rows]
    context=list(means)+[math.log1p(len(group)),len(a)/max(1,len(d)),math.log1p(len(d)),math.log1p(len(a))]
    features=whole+context
    for col in zip(*group):features.extend((min(col),avg(col),max(col)))
    loc=[row+context+[i/len(rows),(i+1)/len(rows),float(i==0),float(i==len(rows)-1)] for i,row in enumerate(group)]
    return features,loc
def _linear68(x,w):
    mu,sd,beta,bias=w
    t=math.fsum(c*(-5. if q < -5 else 5. if q>5 else q) for v,u,z,c in zip(x,mu,sd,beta) for q in ((v-u)/z,))
    return 1/(1+math.exp(-max(-60.,min(60.,bias+t))))
def _placement68(points,probs,mode):
    n=len(points)
    if mode==2:return 0,n-1
    if mode==0:return max(((i,i)for i in range(n)),key=lambda ij:(probs[ij[0]],points[ij[0]][0]-points[ij[1]][1],-ij[0]))
    best=None
    for i in range(n):
        score=0.
        for j in range(i,n):
            score+=probs[j]-.30
            key=score/math.sqrt(j+1-i),points[i][0]-points[j][1],-i
            if best is None or key>best:best=key;win=i,j
    return win
def _direct68(fixed,broad):
    result=[]
    for x,y,t,l,r in fixed:
        if broad:x,y=l,r
        if result and x<=result[-1]['end']:continue
        result.append(dict(start=x,end=y,type=t,risk=.95,confidence=.95))
    return result
def _estimate68(features,w):
    row,parts=features
    l=_linear68(row,w['L']);q=_linear68(row,w['D'])
    return (l,.7*l+.3*q),[_linear68(x,w['S'])for x in parts]
def _output68(view,features,scores,point):
    h,t,mode,expand=point
    pos,_,_,fixed=view
    if fixed is not None:return _direct68(fixed,expand)
    risk=scores[0][h]
    if risk<t:return []
    i,j=_placement68(pos,scores[1],mode)
    types=[(14,'number'),(17,'entity'),(18,'contradiction')]
    kind=next((name for k,name in types if any(row[k]>0 for row in features[1][i:j+1])),'unsupported_addition')
    return [dict(start=pos[i][0],end=pos[j][1],type=kind,risk=round(risk,7),confidence=round(risk,7))]
def _infer68(a,d,means,w,point,view=None):
    if a.strip()==d.strip():return []
    if view is None:view=_view68(a,d)
    if view[-1] is not None:return _direct68(view[-1],point[-1])
    features=_vector68(a,d,view,means)
    row,parts=features
    if point[0]==0:
        score=_linear68(row,w['L'])
        if score<point[1]:return []
        return _output68(view,features,((score,),[_linear68(x,w['S'])for x in parts]),point)
    return _output68(view,features,_estimate68(features,w),point)

def _means68(rows):
    n=len(rows)
    if not n:return (0.,)*5
    blocks=[tuple(map(fsum,zip(*rows[i:i+256])))for i in range(0,n,256)]
    return tuple(fsum(col)/n for col in zip(*blocks))

def _quick_summary68(answer: str, document: str) -> dict:
    words=_WORD.findall(_HEADER.sub('',document).casefold().replace('ё','е'))
    index={};roots={};prefix={};pairs=set()
    prev=None
    for w in words:
        row=index.get(w)
        if row is None:row=index[w]=[0,stem(w)]
        row[0]+=1
        k=row[1]
        if prev is not None:pairs.add((prev,k))
        prev=k
    for count,k in index.values():
        roots[k]=roots.get(k,0)+count
        prefix[k[:4]]=prefix.get(k[:4],0)+count
    a9,a6,a3=exp(9),exp(6),exp(3)
    n=len(words)
    def vector(u,v,z):
        a,c,d,e=u*a9,(v-u)*a6,(z-v)*a3,n-z
        total=a+c+d+e+a6
        return (log(total)-(9*a+6*c+3*d+6*a6)/total,1-a6/total,1. if u else 2/3 if v else 1/3 if z else 0.,int(v==0))
    last=None;cache={};rows=[]
    absent=(*vector(0,0,0),0)
    for token in answer.split():
        readings=[]
        for part in _WORD.findall(token):
            w=part.casefold().replace('ё','е')
            if w not in cache:
                u,k=index[w] if w in index else (0,stem(w))
                cache[w]=k,vector(u,roots.get(k,0),prefix.get(k[:4],0))
            k,f=cache[w]
            readings.append((*f,int((last,k)in pairs)))
            last=k
        rows.append(absent if not readings else readings[0] if len(readings)==1 else _means68(readings))
    return {'tokens':len(rows),'token_feature_means':list(_means68(rows)),'token_feature_schema':SCHEMA}


def fast_route(answer, document):
    # Comparable lengths make overlapping D1 windows expensive.
    return 5*len(answer) >= 2*len(document)
def dense(answer, document):
    return (sum(answer.count(c) for c in '.!?;\n') > 48 or
            sum(document.count(c) for c in '.!?;\n') > 160 or
            answer.count(' ') > max(300, len(answer)//3))
def _count68(a):
    # Same segmentation as evidence34.claims. Avoid importing its full model for a count.
    return sum(bool(m[0].strip()) for m in re.finditer(r'.+?(?:[.!?;](?=\s|$)|\n|$)',a))
def route(answer,document):
    if len(answer)>3500 or len(document)>24000:
        return 'stream'
    if WEIGHTS.is_file():
        return 'forest'
    # Limit the cost of pairwise candidate generation for multi-claim inputs.
    if dense(answer,document) or (not fast_route(answer,document) and _count68(answer)>=15):
        return 'alignment'
    return 'ranker'




_NAME68='rule53-scope-107'
_W68={k:[list(map(float,v.split()))for v in entries[:3]]+[entries[3]]for k,entries in {'D': [b'3.372083 3.18818 0.1839613 0.9261974 0.6692216 0.2802389 1.692029 0.4904052 0.373593 0.5352553 0.6469374 0.5651767 0.4221684 0.101771 0.1270417 1.044237 0.2080899 0.3284936 0.00446889 1.41399 0.79627 0.7516135 0.2564381 0.4670847 1.145885 0.2237576 7.218342 5.372899 2.422131 2.666861 2.924602 2.260795 2.493697 2.740634 0.08693413 0.09977545 0.1145799 0.957765 0.9774985 0.9868548 0.5580532 0.6618266 0.7720775 0.186764 0.2893974 0.3914562 0.8001709 1.081512 1.388627 0.4021043 0.4894715 0.6069281 0.3028066 0.3762598 0.4868952 0.5091226 0.6092326 0.7227136 0.4078008 0.4950756 0.5940448 0.5013411 0.5712077 0.6373598 0.1801357 0.2414039 0.3253896 0.01603146 0.05671396 0.1212946 0.01814882 0.06046673 0.1270417 0.4117043 0.5163816 0.6897746 0.03728303 0.06412362 0.1201626 0.05989111 0.09050982 0.1524501 0.001833464 0.004843044 0.01123004', b'0.8089162 0.798023 0.1801453 0.1 0.2988291 0.2719659 1.3446 0.3315093 0.3378441 0.3121844 0.2020467 0.1621456 0.6371588 0.2822608 0.3330197 0.744411 0.3466571 0.4696654 0.1 0.9528962 0.1783349 0.227454 0.2345979 0.3048288 0.5544007 0.2157198 0.984885 0.9022763 0.7029417 0.4897272 0.4718194 0.6581941 0.4647025 0.4572472 0.1 0.1 0.1 0.1 0.1 0.1 0.3759392 0.3040042 0.2798562 0.2474254 0.2792959 0.360765 0.8529667 0.8705112 1.040508 0.3798728 0.3390064 0.3271366 0.3659392 0.3460433 0.3617261 0.3625213 0.3016067 0.286927 0.2573004 0.1977556 0.1868601 0.1649251 0.1667439 0.2100429 0.38344 0.3895973 0.467777 0.1221369 0.1747568 0.3225076 0.1334895 0.185121 0.3330197 0.6197811 0.6036983 0.6786516 0.1657576 0.1880156 0.305169 0.237285 0.2540549 0.3594566 0.1 0.1 0.1', b'0.003813562 0.04335336 -0.06332409 -0.0504918 -0.02956384 0.03172562 -0.005285522 -0.02235953 -0.01016835 -0.03633083 0.02665155 0.03606631 0.06532839 0.05072542 -0.03576023 -0.1350532 0.006779377 0.04481655 -0.008933167 -0.05267821 0.01714446 -0.002811086 -0.01764616 -0.03094165 -0.02456424 -0.005013363 0.07125461 0.09705066 -0.04573144 0.01207161 0.0137636 0.01204775 0.07497206 0.09045378 -0.03091841 -0.02163564 -0.03624988 -0.1199163 -0.06222828 -0.05575649 -0.03207068 -0.01718265 -0.007951943 -0.008756871 -0.009725188 -0.01435533 -0.004452668 0.02019571 0.04773629 -0.0766237 -0.03189983 -0.1007216 -0.08511147 -0.04586201 -0.07830881 -0.009658698 -0.006034407 -0.1074792 0.04175185 0.05648045 0.0007373641 -0.007826156 -0.02846068 -0.04430719 -0.1522783 0.03227692 0.1667427 -0.04257813 0.06788536 0.02041833 -0.08690827 -0.01544513 -0.03576023 -0.07093134 -0.03688724 -0.007348005 -0.03457336 0.06472932 0.07088044 0.06587555 0.08545473 0.06076935 -0.01497775 -0.01458174 -0.0474415', -1.134695], 'L': [b'3.372083 3.18818 0.1839613 0.9261974 0.6692216 0.2802389 1.692029 0.4904052 0.373593 0.5352553 0.6469374 0.5651767 0.4221684 0.101771 0.1270417 1.044237 0.2080899 0.3284936 0.00446889 1.41399 0.79627 0.7516135 0.2564381 0.4670847 1.145885 0.2237576 7.218342 5.372899 2.422131 2.666861 2.924602 2.260795 2.493697 2.740634 0.08693413 0.09977545 0.1145799 0.957765 0.9774985 0.9868548 0.5580532 0.6618266 0.7720775 0.186764 0.2893974 0.3914562 0.8001709 1.081512 1.388627 0.4021043 0.4894715 0.6069281 0.3028066 0.3762598 0.4868952 0.5091226 0.6092326 0.7227136 0.4078008 0.4950756 0.5940448 0.5013411 0.5712077 0.6373598 0.1801357 0.2414039 0.3253896 0.01603146 0.05671396 0.1212946 0.01814882 0.06046673 0.1270417 0.4117043 0.5163816 0.6897746 0.03728303 0.06412362 0.1201626 0.05989111 0.09050982 0.1524501 0.001833464 0.004843044 0.01123004', b'0.8089162 0.798023 0.1801453 0.1 0.2988291 0.2719659 1.3446 0.3315093 0.3378441 0.3121844 0.2020467 0.1621456 0.6371588 0.2822608 0.3330197 0.744411 0.3466571 0.4696654 0.1 0.9528962 0.1783349 0.227454 0.2345979 0.3048288 0.5544007 0.2157198 0.984885 0.9022763 0.7029417 0.4897272 0.4718194 0.6581941 0.4647025 0.4572472 0.1 0.1 0.1 0.1 0.1 0.1 0.3759392 0.3040042 0.2798562 0.2474254 0.2792959 0.360765 0.8529667 0.8705112 1.040508 0.3798728 0.3390064 0.3271366 0.3659392 0.3460433 0.3617261 0.3625213 0.3016067 0.286927 0.2573004 0.1977556 0.1868601 0.1649251 0.1667439 0.2100429 0.38344 0.3895973 0.467777 0.1221369 0.1747568 0.3225076 0.1334895 0.185121 0.3330197 0.6197811 0.6036983 0.6786516 0.1657576 0.1880156 0.305169 0.237285 0.2540549 0.3594566 0.1 0.1 0.1', b'0.05452703 0.1054713 -0.03408776 -0.08061052 0.01177334 -0.01531377 0.05679939 -0.01964885 -0.02860835 -0.04189783 -0.005372154 0.003448582 0.008012373 0.05885299 -0.01550774 -0.179526 0.005829891 0.01306595 -0.01882739 -0.09454481 0.02222443 0.02024533 -0.02936359 -0.01133307 0.02040224 -0.002998632 0.06251841 0.1485196 -0.03949247 0.006655349 -0.009912483 0.01032569 0.07919286 0.09980744 -0.06306627 -0.03396652 0.0002057092 -0.1375006 -0.1049262 -0.08780945 -0.06363213 0.002132365 0.01776224 0.00663555 -0.04862485 0.01036549 0.02306716 0.03531201 0.06104691 -0.1001765 -0.05749631 -0.09004129 -0.1277447 -0.08549028 -0.07693454 -0.04838805 0.000331397 -0.08747113 0.03768888 0.03434154 -0.03386013 -0.002780773 -0.06618124 -0.01099641 -0.1280441 0.03291394 0.1657217 -0.02625272 0.02236586 0.07161874 -0.07096456 -0.05159974 -0.01550774 -0.07699196 -0.04986141 0.01146456 -0.03124815 0.06000444 0.03843265 0.08293981 0.1270625 0.02453984 -0.0132038 -0.03255021 -0.07250449', -0.7958363], 'S': [b'2.431117 2.279463 0.06586267 0.9812049 0.5543681 0.3900099 1.192403 0.3527614 0.2573702 0.496904 0.3996691 0.6158033 0.2132213 0.1226554 0.1254061 0.3075394 0.05812841 0.07147498 0.004576499 1.982784 0.78151 0.6876861 0.325496 0.3648957 1.697519 0.2601303 7.767573 6.018427 0.3209877 0.6790123 0.3580247 0.3580247', b'0.834383 0.7735668 0.1 0.1 0.3656763 0.3543685 0.9231782 0.3672138 0.3464442 0.3539812 0.2600999 0.2230933 0.3792678 0.3261751 0.3311788 0.5486635 0.2226583 0.2576166 0.1 1.071282 0.1742261 0.2122041 0.2194074 0.2701949 0.6905571 0.2746206 1.101824 0.8374821 0.299576 0.299576 0.4794195 0.4794195', b'-0.02242787 0.08808984 -0.09842905 -0.2297088 -0.04041713 -0.01328686 0.05893553 -0.1012829 -0.129411 -0.008763869 0.06839534 -0.03987613 0.1139222 0.06265193 -0.06732931 -0.1423038 0.02744139 0.1934763 -0.03732355 -0.07637275 -0.01052681 -0.08820537 0.0202472 -0.2251601 -0.1135932 0.006108238 0.1740175 0.2975818 0.05096255 0.03474305 0.02377396 0.004513746', -0.716779]}.items()}
_POINT68=(0, 0.44, 1, 0)
# Source-relative evidence for compact inference. No state from previous calls.
def _anchor104(item):
    word,root,number,upper=item[:4]
    return number or len(word)>2 and word.isalpha() and word not in _BLOCK68 and word not in (
        'при','для','уже','был','была','были','лишь','также','только','все','этого','можно','если','чем')

def _edit104(row,ref,left,right,rel):
    """Return the smallest assertable change, a verified copy or an abstention."""
    if not ref or not row:return
    n,m=len(row),len(ref)
    lo=0
    while lo<min(n,m) and row[lo][0]==ref[lo][0]:lo+=1
    if lo==n==m:return []
    tail=0
    while tail<min(n,m)-lo and row[n-1-tail][0]==ref[m-1-tail][0]:tail+=1
    end=n-tail
    old=ref[lo:m-tail];new=row[lo:end]
    anchors=sum(map(_anchor104,row[:lo]))+sum(map(_anchor104,row[end:]))
    if not anchors:return
    # A missing restriction changes the meaning of the entire remaining statement.
    if not new:
        if old[0][0] in ('только','лишь','если','кроме','исключая','когда') or [x[0] for x in old[:2]] in (
            ['при','наличии'],['при','условии'],['в','случае'],['за','исключением']):
            return [(left,right,'omission')]
        if len(old)==1 and old[0][0]=='не' and tail:
            return [(row[end][4],row[end][5],'contradiction')]
        return
    l,r=new[0][4],new[-1][5]
    if not old:
        word=new[0][0]
        if len(new)==1 and word=='не':return [(l,r,'contradiction')]
        if len(new)==1 and word in ('всегда','только','все','исключительно','никогда','каждый','лишь'):
            return [(l,r,'scope')]
        if word in ('также','и','но','а','причем','затем','либо','кроме') and anchors>=2 and any(
            rel.verbal(x[0]) for x in new[1:]) and any(_anchor104(x) for x in new[1:]):
            return [(l,r,'unsupported_addition')]
        if anchors>=2 and (new[0][2] or any(x[2] for x in new) or
            len(new)<=3 and new[-1][3] and (lo or len(new)>1)):
            return [(l,r,'number' if any(x[2] for x in new) else 'entity')]
        return
    # A single common stem may be an agreement change, not a new fact.
    if len(new)==len(old) and all(x[1]==y[1] for x,y in zip(new,old)):return []
    if len(new)==len(old)==1:
        a,b=new[0],old[0];x,y=a[0],b[0]
        if a[2] and b[2]:return [(l,r,'number')]
        if x in rel.TIME and y in rel.TIME:return [(l,r,'temporal')]
        if x in rel.OPP and rel.OPP[x]==rel.OPP.get(y):return [(l,r,'contradiction')]
        if x in ('до','после','выше','ниже','больше','меньше','все','некоторые','каждый','часть') and y in (
            'до','после','выше','ниже','больше','меньше','все','некоторые','каждый','часть'):
            return [(l,r,'scope')]
        if x in ('кг','г','м','см','км','ч','мин','млн','тыс','руб','%','млрд','дней','лет','суток') and lo and row[lo-1][2]:
            return [(l,r,'number')]
        if a[3] and b[3] and (lo or anchors>=2 or any(rel.verbal(t[0]) for t in row[1:])):
            if x.rstrip('аеёиоуыэюяйь')==y.rstrip('аеёиоуыэюяйь'):return
            return [(l,r,'entity')]
        if anchors>=2 and _anchor104(a) and _anchor104(b) and not (rel.verbal(x) or rel.verbal(y)):
            if x[:4]!=y[:4] and len(x)>3 and len(y)>3:
                return [(l,r,'unsupported_addition')]
    if anchors>=2 and max(len(new),len(old))<=4:
        if all(t[3] for t in new+old):return [(l,r,'entity')]
        if all(t[2] or t[0] in rel.TIME for t in new+old):
            return [(l,r,'temporal' if any(t[0] in rel.TIME for t in new+old) else 'number')]
    # Shared subject or verb and an inflection change beside a changed quantity.
    if len(new)==len(old):
        change=[(x,y) for x,y in zip(new,old) if x[1]!=y[1]]
        if change and all(x[2] and y[2] for x,y in change):
            return [(x[4],x[5],'number') for x,y in change]

def _local104(a,view,rel):
    pos,rows,source,_=view
    doc={t[1] for line in source for t in line}
    result=[];unresolved=[];supported=0
    numeric={t[0] for line in source for t in line if t[2]}
    for row,(l,r) in zip(rows,pos):
        if not row:continue
        changes=set()
        for ref in source:
            found=_edit104(row,ref,l,r,rel)
            if found is None:continue
            if not found:
                changes={()};break
            changes.add(tuple(found))
        if len(changes)>1:return
        if changes:
            answer=next(iter(changes))
            if not answer:supported+=1
            result.extend(answer)
            continue
        roots={t[1] for t in row if _anchor104(t) and not t[2]}
        numbers=[t for t in row if t[2]]
        missing=[t for t in numbers if t[0] not in numeric]
        # Recover quantities even when the answer restates its source.
        if len(numbers)==1 and missing and numeric and len(roots&doc)>=2 and len(roots-doc)<=1:
            near=[line for line in source if len(roots&{t[1] for t in line})>=2 and sum(t[2] for t in line)==1]
            if len(near)==1:
                other=next(t for t in near[0] if t[2])
                if other[0]!=numbers[0][0]:
                    result.append((*missing[0][4:6],'number'))
                    continue
        unresolved.append((row,l,r,roots))
    for row,l,r,roots in unresolved:
        if not roots or roots&doc or len(roots)<(2 if supported else 3):return
        if not any(rel.verbal(t[0]) for t in row if t[0].isalpha()):return
        if any(t[0] in ('если','кроме','поэтому','нет','не','никто','ничего') for t in row):return
        result.append((l,r,'unsupported_addition'))
    if not result and not supported:return
    return [dict(start=x,end=y,type=k,risk=.9,confidence=.9) for x,y,k in sorted(result)]

def _ground104(a,d,spans,view=None):
    if max(len(a),len(d))>1536 or not a.strip() or not d.strip():return spans
    if a.strip()==d.strip():return []
    if '?' in a or '?' in d:return spans
    if view is None:view=_view68(a,d)
    _,rows,source,exact=view
    if exact==[]:return []
    na=sum(map(len,rows));nd=sum(map(len,source))
    if not na or not nd or na*nd>8192 or len(rows)*len(source)>256:return spans
    from . import relation66 as rel
    if re.search(rel.BLOCK,rel.norm(a)) or re.search(rel.BLOCK,rel.norm(d)):return spans
    resolved=rel.resolve(a,d)
    if resolved is not None:return resolved
    if exact:return _direct68(exact,False)
    if any(re.search(r',\s*(?:а|но|зато|однако)\s',t) and re.search(r'\bне\b',t)
           for t in (rel.norm(a),rel.norm(d))):return spans
    local=_local104(a,view,rel)
    return spans if local is None else local

def _cascade68(a,d,means):
    if a.strip()==d.strip():return []
    view=_view68(a,d)
    resolved=_ground104(a,d,None,view)
    if resolved is not None:return resolved
    return _infer68(a,d,means,_W68,_POINT68,view)

def select(answer,document,head=None,semantic=None):
    from .evidence34 import select as call
    return call(answer,document,head,semantic)
def _dispatch68(a,d):
    if max(len(a),len(d))<=1536:
        token_meta=_quick_summary68(a,d)
        return _cascade68(a,d,token_meta['token_feature_means']),token_meta,route(a,d)
    from . import evidence34 as ev
    from .rule53 import transform
    with ev.alignment_scope(a,d):
        spans=transform(ev.select(a,d),a,d)
        return spans,ev.summary(a,d),ev.route(a,d)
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
        from .model_features import ModelUnavailable
        from .model_score import verify_model
        if not weights:
            raise ModelUnavailable('Укажите каталог локальных весов через --weights.')
        result = verify_model(answer,document,weights,head)
    elif backend=='lexical':
        from .module import verify as historical
        result = historical(answer,document,question=question)
    elif backend=='compact':
        spans,old_meta,method = _dispatch68(answer,document)
        spans = _scope107(answer,document,spans,_SCOPE107)
        spans,token_meta = _risk105(answer,document,spans)
        token_meta['selector_means']=old_meta['token_feature_means']
        share,meta = estimate(answer,document)
        result = attach(dict(spans=spans,ai_share=share,meta=dict(
            answer_len=len(answer),doc_len=len(document),n_spans=len(spans),
            backend='compact',method=method,**meta)))
        result['meta'].update(token_meta)
        result['meta'].update(path=method,rule_variant=_NAME68)
    else:
        raise ValueError('Неизвестный режим.')
    result['meta'].update(elapsed_ms=round((time.perf_counter()-start)*1000,3),
                          offsets='unicode-zero-based-inclusive',
                          reliability=round(1-result['answer_risk'],6),
                          ai_share_definition='noncopy_sentence_fraction',
                          ai_authorship_verified=False)
    return result

# Conditional copy/generate LM. A symbol is a fixed morphological class of a whitespace token.
_V105=19
_TRIM105='.,:;!?…()[]{}"«»“”\'—-'
_GR105={k:i for i,s in enumerate(('в во на за над под у к ко от для без по со с до через по о об из при','или и но а что как если чтобы так когда где','ни не нет без никогда','это этих он она оно они мы его их который была было был были есть будет'),1)for k in s.split()}
def _class105(s):
    w=s.strip(_TRIM105)
    if not w:return 0
    z=w.casefold()
    i=_GR105.get(z)
    if i:return i
    if w[0].isdigit():return 5 if len(w)<4 else 6
    if w[0].isupper():return 7
    if w.isascii():return 8
    if len(z)<=3:return 9
    if z.endswith(('ть','ет','ют','ит','ат','ла','ли','ся')):return 10
    if z.endswith(('ого','ый','ая','ое','ые','ых','ой','ий')):return 11
    return 12 if z[-1] in 'ая' else 13 if z[-1] in 'иы' else 14 if z[-1] in 'еу' else 15 if z[-1]=='о' else 16 if len(w)<6 else 17 if len(w)<10 else 18

def _unpack105(data):
    v=_V105
    it=iter(map(float,data.split()))
    def take(m,n):return [tuple(next(it) for _ in range(n))for _ in range(m)]
    q=take(v+1,8);kt=take(8,v);z,e,g=(take(v+1,v)for _ in range(3))
    w=tuple(it)
    assert len(w)==6
    return q,kt,z,e,g,w
@lru_cache(maxsize=1)
def _net105():
    return _unpack105(_LM105)
def _rows105(a,d,net):
    q,kt,z,e,g,w=net
    doc=d.split();n=len(doc);freq=[0]*_V105;cache={};lex=set()
    for s in doc:
        pair=cache.get(s)
        if pair is None:
            pair=cache[s]=(_class105(s),s.casefold())
            lex.add(pair[1])
        freq[pair[0]]+=1
    del doc
    norm=math.log1p(n) or 1.
    prev=_V105;state={};seen={}
    for m in _WS105.finditer(a):
        s=m[0];pair=cache.get(s)
        if pair is None:pair=cache[s]=(_class105(s),s.casefold())
        y,raw=pair
        novel=int(raw not in lex)
        key=prev,y,novel
        row=seen.get(key)
        if row is None:
            item=state.get(prev)
            if item is None:
                t=[c*p for c,p in zip(freq,e[prev])]
                total=sum(t);den=1+total
                ent=(log(den)-_dot105(t,z[prev])/den)/norm
                h=[_dot105(t,col)for col in kt];u=q[prev]
                cosine=_dot105(u,h)/max(1.e-30,math.sqrt(_dot105(u,u)*_dot105(h,h)))
                item=state[prev]=((ent,total/den,cosine),t,den,g[prev])
            first,t,den,gen=item
            prob=(t[y]+gen[y])/den
            x=(*first,1.-prob,novel)
            risk=1./(1.+exp(-max(-50.,min(50.,_dot105(x,w)+w[5]))))
            row=seen[key]=x,risk,prob
        yield m.start(),m.end()-1,row
        prev=y
_WS105=re.compile(r'\S+')
def _dot105(a,b):
    return sum(x*y for x,y in zip(a,b))
def token_evidence(answer,document):
    """Inclusive offsets, five model features, supervised token risk and class probability."""
    for l,r,(x,p,g) in _rows105(answer,document,_net105()):
        yield l,r,x,p,g

def _risk105(a,d,spans):
    # Score the original spans without moving, suppressing or adding predictions.
    order=sorted(range(len(spans)),key=lambda j:spans[j]['start'])
    acc=[[0.,0] for _ in spans];i=0;active=[]
    hist={};n=0
    for l,r,row in _rows105(a,d,_net105()):
        n+=1;key=id(row);cell=hist.get(key)
        if cell is None:hist[key]=[row,1]
        else:cell[1]+=1
        while i<len(order) and spans[order[i]]['start']<=r:
            active.append(order[i]);i+=1
        if active:
            active=[j for j in active if spans[j]['end']>=l]
            for j in active:
                acc[j][0]+=row[1];acc[j][1]+=1
    cells=hist.values()
    means=[fsum(row[0][j]*c for row,c in cells)/n for j in range(5)]
    result=[dict(s) for s in spans]
    for t,(p,c) in zip(result,acc):
        if c:t['risk']=round(.8*t['risk']+.2*p/c,7)
    return result,dict(tokens=n,token_feature_schema='attn-copy-lm105-v1',token_feature_means=means,
                       token_risk_mean=fsum(row[1]*c for row,c in cells)/n,token_model_sha256=_LMSHA105)

_LMSHA105='71c906072917f80a09f2e7bd60f1b855505b26717d56b511372c0faa57faac56'
_LM105='-0.7155041164448304 0.5353167267961886 0.03029834396351653 0.3023107426712358 0.034483678805313084 0.02812493662492419 0.9873156643342027 1.3247626998986863 1.9680958441288907 1.1347554435106888 -0.6688780567287084 -2.0168103765015712 -0.8824433423671052 -0.83830778365767 -0.003487430950828955 1.0112377645557826 0.0371472208751717 -0.16221829125601872 -0.17780190590266537 -0.34583729554836384 -0.45765974521367864 -1.0490607750451022 0.9438627309723386 0.31141632159951105 -0.16135423354182482 0.06101593750807749 -0.1417290322100571 1.2280188126457474 -2.4643039287500264 -1.8965249330457514 0.15756939557608346 0.030955023557733538 0.6797168907957108 -0.32906565637785984 0.14599259940844397 0.22230328596864354 -1.0342414191310259 -1.9666688898317146 0.809220755471187 -1.3228231942230166 1.3979193994560264 -1.1158903427304736 0.8042377934282415 -0.019044293101961526 1.3778893081944568 0.509802323943442 -0.5735047503256989 0.3115833373276525 0.41001467497237315 0.08230042749346175 -2.5019289141305037 0.5574074334909651 0.5807440707027296 -0.49501511511898594 1.2146857978817847 0.6643132416978821 0.0574239654302092 -0.3513079704144682 0.6538629636749871 0.2846133441165318 -0.01172986673187264 -0.03447307202984275 -0.6050601948453216 0.12139251577585067 -0.19409912316394307 -0.6097485774934478 -0.16306634833703773 -1.0194763012732708 0.14121664966984002 -0.3291703149780395 0.06220996314375864 0.5034168795367439 -0.6988976768891211 0.42864065302678145 0.16754054399081292 0.11966970616309452 0.314754722499864 0.4610116210537001 0.13872039824613658 -0.3786952161088643 -0.8485140157690947 0.5384703127104713 -0.4847306574643524 0.8833981091406141 -0.17480493948159362 0.23224880209562404 1.117144176178986 0.02504093975554108 -0.20526043910451136 0.716122939508674 -1.285519990396557 0.23959662213986171 0.3058697343973252 -0.4694265799160018 -0.2501159967306875 -0.8777748945820484 -0.7055299816459026 0.6107220004107529 0.6960359562393558 0.1844421696701424 0.3412526958817243 0.16299826659972183 -0.854880657518073 -0.4342565669248703 -0.5670055303114572 0.2813362102456841 0.07227285459325998 0.5859983979104891 -0.18525878560275463 0.4434227352689041 -0.9953235204176129 -0.42642772279594077 -0.6974251750678845 0.25466849967927296 0.23957734026310748 -0.1311438636069772 -0.5789010177500055 0.16045844281582475 -0.30116572471496184 -0.07995860449025274 -0.5690814382251207 -0.5179890909176261 0.6980989159892368 0.9842009599872072 0.16909459783330916 -0.6984840513192505 1.2117939104462794 -0.6373106448768062 -0.4807295700360477 -0.28705163549300017 0.8875789063436248 0.1832587530882241 0.6952836056608993 0.11139242327267443 0.49985870117470654 -0.6582662606635514 -0.8449861937648294 0.19981010259145882 -0.08744239590788773 0.023605982544008183 0.2826940055599092 0.1397040590448361 -0.4662054227819916 -0.08636980193683744 -0.2802476119096955 0.5753950646577294 -0.08944168455849885 -0.2200649365604298 0.14863441472767586 1.118971483697447 1.056814247556913 -0.5112638597174852 -0.0451347544786078 -1.6943229405628963 1.3423440009036354 1.7494009696083996 2.116437477859865 1.8278473719828414 -1.8218393957313566 2.5386957188654 -0.2379661925511802 -1.4966541171493009 -1.4424469446201935 -0.07204712952479973 -0.19374684976845924 -0.0564827774549123 0.7608668700308663 1.325738191662317 -0.24215007662261628 1.3899552391027814 0.007878745833175127 -0.4682861781443441 0.7851110443676305 0.01022821468302622 0.8194450171738675 0.6250067464849753 1.4068788927271851 1.0789213938777245 0.601476040306888 0.057248429691893025 -0.8283431205394385 -0.15115046885684275 -0.9029436637462847 0.620776225284604 0.26879521175380455 1.1852846438096216 -0.9198421685825228 -0.5250786929761306 0.16453783017473078 -1.0405873035431958 0.5953430990937748 0.07357967851813721 0.9056804572338757 0.34483458549124385 -0.3575153312628319 0.506515240063119 0.7724374923885244 1.1873548077004306 0.40708666378630287 0.0709305703551572 0.3896424780468293 0.28131685380414084 0.5270585330134241 1.2053273217097804 0.8900692255164542 0.9254601208520581 1.0601701434951092 -0.33033989290921884 1.042130830163777 0.4047666386793569 -0.627267517912104 -1.0223254415005807 -1.1650095204326876 0.724588138825375 -0.7594400789172879 -0.511302290641416 -0.31139794778945445 0.0032404189042354037 1.669647010555328 0.9651149119807642 0.22947073497258694 0.2556040336160869 -0.2680172285168743 -1.5176358260451972 -0.35624318203456434 -0.0995241893763683 -1.0050434582220744 0.9349392350100427 -1.2660313083592885 0.08434565628841614 -0.13893274684693532 -0.6482917202465104 1.0074758857016324 -0.040229672691957534 -1.0011524201633697 -1.3955839744517153 0.016991319304996262 1.3835631474877137 0.4988890500330556 -0.7000008970033305 -0.5078759997290735 -0.3129065910557165 -0.7774539742981991 1.190540637856616 0.11136482958336075 0.4103587330167051 -0.717100696573634 -1.0730627092340868 -0.1738914377611856 -1.8883976125176285 -0.8168239076765885 -1.4789510373566805 -0.009595958476573515 0.12373407348301031 -0.38739992428990266 0.7925230113483728 1.1966906268796265 0.7834586899037691 -0.04576686436634325 0.052012143454767006 0.4508620578009133 0.023659314559407674 1.103265336928343 1.102890958969851 -0.152229127528448 -1.2299188164260813 -0.9240063314398957 -1.2037251146143586 -0.9810347587842752 -0.4714246126294108 -0.5116182794442485 -0.0031274428086902834 -0.37662511971535956 -0.5208340332661576 -0.7004003865831424 -0.6505485543908566 -0.8386811574859229 0.2435093866877758 -0.23002973977259833 -0.2481195864280466 -0.39114106621387157 -1.3765177428915938 -0.6637841646550439 0.14447059278883456 1.031337958780934 -0.2237598325910302 -0.679705731852458 -0.7934236505337198 1.2403925518638967 0.2575892009616763 0.007881110855999286 0.442914448953361 0.6792231817711357 -0.023823283073188557 1.1272125132662114 -1.365532466514776 0.06321716595337201 0.6671226911446071 2.2900756289243533 0.9988882171322586 1.781074762019512 0.050559293548545 0.842052608685794 -1.0694817790283933 -0.34965678022880536 -0.6254902298502608 -0.42046092595090506 0.6802047143723732 -0.6291150858384328 -0.23669422417284583 -1.1742446656921561 -0.8903612660244402 -4.766290220529571 -3.124076668825709 -4.434360421394632 -3.783006831352192 -3.6573022383960994 -2.261191607102443 -4.245572728606079 -3.6921257205875655 -4.971002023015315 -4.517177999665349 -3.7701167514799447 -3.8864557463115497 -4.396634709160704 -4.15020357320444 -3.2505966525889667 -4.109808286508821 -4.102156729856798 -4.4141934993084035 -4.091192966136411 -5.083515666536655 -6.818352706480276 -6.679200276309775 -4.1517813897355955 -3.8940877454637817 -2.53961851412353 -1.9770431921998455 -3.005038623119062 -5.639532649996108 -2.488142719391959 -4.640872171353282 -2.5185247395590156 -2.8176839206548014 -2.344673206668234 -1.6811859845205257 -3.982075777177126 -2.41170678546923 -2.229273937819417 -1.901715653658514 -5.159913374711174 -4.796227765068867 -4.913815534374975 -3.5399411700759784 -4.126219056201902 -3.3036952400375093 -4.2787258430436905 -4.343236625670721 -5.408462693388341 -4.25059994949913 -2.8418137071531513 -3.230229392460693 -3.4558132200164144 -3.3987548873949764 -2.824396998890097 -3.465883776526487 -3.7000626442020605 -3.514747495117662 -3.306923644128838 -5.184141515406527 -5.097657681549601 -4.502641488411756 -3.0385055595369095 -3.572147588710743 -3.4834788278211604 -4.517531690003405 -5.664443657670967 -5.704713129807218 -5.267802195230759 -1.694361137151552 -2.714667307960805 -2.7311608481358847 -1.5224007913356554 -2.9218074486309193 -1.7748046546537615 -3.7618687602852807 -4.07473768327062 -3.705594626362235 -5.3835692543079325 -6.034481622460367 -4.521087752503131 -3.3153201737675055 -4.383024124723133 -4.642092192940687 -4.7864587329685575 -5.517585333980517 -5.7092454684979375 -4.71190366343388 -1.3574998195943895 -2.8485070167732958 -2.5169328498112 -2.6108653460024263 -3.0547746243150735 -2.1987802347667884 -3.365988318360394 -2.8204872752262524 -2.8262440332242402 -4.32842499797974 -3.112948630189995 -4.1046226500622724 -3.756099035798789 -4.3936965783237385 -2.855305271019895 -4.460232210407589 -0.9958665544546004 -3.9550995548251997 -3.763225150515156 -3.7138885746937573 -4.747615936491559 -3.722612270036604 -5.410781483490402 -4.481129951873282 -4.056649580179597 -3.474510442690672 -3.914270507218003 -4.59015552179391 -5.428359291562032 -3.7695179224567603 -5.0430571577933385 -4.020131005861679 -4.56461237462794 -4.128505305769778 -5.485591652840695 -4.378588884680948 -6.18903024871534 -3.862923975785037 -4.027366196164016 -4.617398793634501 -3.2463447368196774 -3.537319757610689 -2.1248873231195686 -4.385077359527214 -2.892533171332347 -3.3377592121261026 -3.605083707464415 -4.372901200874787 -3.4306361200403823 -3.6736437994788425 -3.6106052103581847 -3.9374237365573004 -2.9329807213990264 -4.396071289384016 -2.861910280630689 -4.312262743533268 -4.698387144635258 -3.304548779308692 -3.7911683445672018 -3.6657010774694063 -3.977684026056087 -4.351492293855655 -3.515372472211508 -3.9471590664014746 -4.21140347822464 -4.344675548448448 -4.72615091972279 -4.06325391581112 -4.526028479273512 -3.6758449515055833 -4.244040325177583 -2.9901975009325854 -4.131249221202987 -3.133554938956197 -4.7617288596127745 -4.092357039688429 -3.7540052567853675 -3.3988754762936124 -3.7287792739717553 -3.945884975660972 -3.43102975436642 -4.262949422686566 -3.910956903222781 -3.776831178488643 -3.699959110340931 -4.402840137603625 -3.3694440043748792 -3.2371660715635424 -3.938042373639664 -4.047918412395076 -3.4626579894361535 -4.702281756107281 -3.9546033235866376 -4.546219296670159 -4.999470422833437 -3.6652410366692854 -3.7802965303030365 -4.051505012050236 -4.070930878542634 -4.208358013724283 -4.045794862823877 -4.008494061092091 -3.868215121444301 -3.84308748884057 -4.793760471853598 -3.288364528896861 -3.6307475958238564 -3.7540856251329173 -3.9667402785500663 -3.5408123946432237 -5.171625124032745 -4.887299173752508 -5.156041364558957 -5.150348656432616 -3.266241196209621 -4.034454258439333 -4.119703334512409 -3.7663394856237216 -3.4390133468845097 -3.6911306542937186 -3.928118306948721 -4.053064461561376 -3.916773375583913 -4.807820623410706 -4.187962704820556 -3.5665727255807345 -4.204561219090678 -4.380172932752799 -4.593086823080519 -5.098448964436016 -4.798971372307834 -5.471540351929741 -4.732723416248097 -3.8115931214328063 -3.6633471005044616 -2.980844040474973 -2.945859927615135 -3.592175632673565 -4.054036730083234 -3.2812878675898864 -3.1113657306457507 -3.2803482673879083 -4.159289414518176 -3.274507077933383 -2.905035927770359 -4.026701681833356 -3.845701982405946 -3.234402183884562 -4.388200739620581 -3.508681439812494 -4.266611661540704 -5.124286550723411 -3.7345340462018437 -3.521457376581009 -3.787622142782323 -3.834199637704059 -4.8276924403431805 -3.9498936646783753 -4.119888880141227 -4.03116679248009 -4.028073276464515 -4.1568035589894645 -3.1334238355693333 -2.884316863187779 -3.8406877058507147 -3.8944629911255997 -3.4507299526533317 -4.731465552033722 -3.630259371079568 -4.3435404607592005 -5.241534111824605 -3.7526785681745856 -3.7644454220275847 -3.6623858779436036 -3.4409443216757296 -4.617228103992742 -3.684361397457498 -3.947772050172946 -4.183272492519394 -4.282063273498437 -4.379575524205109 -3.809599271734588 -3.5589490680774123 -3.700887303567958 -3.834269517692072 -3.093335846359129 -4.208083913192191 -3.9333700400281617 -4.52202919672038 -4.9751677051433605 -3.573687085544942 -3.2594881663294077 -3.856579479873379 -3.3604679873787298 -4.014218330328766 -3.6792242089971445 -4.077552221215885 -4.03138900822142 -3.8219116134776714 -4.944880709116813 -3.5489605594425826 -3.4248935160494196 -3.3748235798639548 -4.231017119252042 -3.8832764743194326 -5.570362315354442 -4.719864076607806 -4.927463999123152 -5.340818386540557 -1.805163568880573 -3.9309570363793176 -3.8302459297342235 -4.370965381481155 -4.059127718453568 -3.012444655741299 -4.2417897917503815 -4.055713121634368 -4.12529156976161 -4.514726174644185 -3.375954222046957 -3.1911254589553018 -3.7020244575831094 -4.250089019576077 -3.5900796209341217 -5.007240968810152 -3.7200088022137976 -4.375476784102672 -5.031341772924173 -2.822064724612594 -3.9166412584855643 -4.066916955183502 -4.755231134707794 -4.504039226053616 -3.740671616246333 -4.1988812208386825 -3.8972994733259427 -4.020794263279295 -4.374877516946157 -3.184217981575852 -3.2747551026790127 -3.926836788494833 -4.026335662595358 -3.338963930962468 -4.673152637853178 -3.6803357555138554 -4.562784311801436 -4.95188679180792 -3.8904258530056093 -3.668917469349039 -3.824886871715529 -3.788763923921457 -4.283710646687091 -4.19391994905974 -4.07799305380359 -4.081045063545145 -4.068475043595989 -4.515336357980938 -3.907822158015503 -3.6651173921597016 -3.9421332094127397 -4.1869818229095745 -3.5990067767415 -4.549357004041723 -4.1909625957212695 -4.661487439873324 -4.686551177524523 -3.7841481596448583 -3.9115930096793012 -4.3457331254812805 -4.26798858377481 -3.5764039105565755 -4.077733839704404 -3.6866531769037536 -3.3978063309318127 -3.332732739026629 -3.475132026164784 0.9710853751750896 -2.869933152007834 -3.5994932342130745 -3.6432724500095497 -0.7786033349196955 -5.103195706232847 1.3041352268614492 -2.7089038915023558 -4.561779940158442 -4.779960496026114 -6.232360371142549 -5.003685565821369 -6.81372577912682 -6.041534203364968 -4.768292016318002 -4.6593324983567745 -6.609220196778047 -7.416381746362962 0.00851189892786317 0.04397752069869709 0.01186265057939613 0.022754170508020467 0.02580202663498211 0.10422621403163063 0.014327525544985342 0.024918974923808623 0.006936194325086938 0.010919795896187776 0.02304937208182517 0.02051793809739133 0.012318726322184666 0.015761207598707246 0.038751080000560365 0.016410920419575016 0.016536971133985227 0.012104312325813146 0.016719276126433025 0.0061980802837093354 0.0010935207891276206 0.0012567826496351724 0.015736358913295414 0.02036194125232145 0.07889649194782467 0.13847808565384956 0.04953684102418639 0.003554529227346988 0.0830640967354791 0.00964927813248329 0.08057839322341627 0.059744154794994134 0.09587852947552829 0.18615307041001994 0.01864689234303206 0.08966212987937545 0.10760653081179658 0.1493122312732177 0.005742197083591137 0.008260850215656026 0.0073444119459793985 0.02901503398423288 0.016143802385233535 0.03674712675057892 0.013860311052059244 0.012994402051664763 0.004478519780058552 0.014255678655626677 0.05831979495473942 0.039548425637108836 0.03156162736985849 0.03341484931954495 0.05934443080012177 0.031245379287688134 0.02472197773326174 0.029755315368002973 0.036628683470491606 0.00560474613877269 0.006111043825314388 0.011079690974813268 0.047906429331305136 0.028095451369670475 0.03070042355755405 0.0109159343528213 0.003467076117462481 0.0033302325925805873 0.005154927656693677 0.18371656122974908 0.0662269825322146 0.06514362390402023 0.21818743515058855 0.05383629297521892 0.16951656053653247 0.02324026927677352 0.016996672603816883 0.024585593778091608 0.004591404757679422 0.0023947375838303466 0.010877185545443585 0.03632241723024373 0.012487537590982178 0.009637512983186164 0.008341946196265798 0.004015532414673296 0.003315173003909954 0.008987651822635894 0.2573032780486239 0.05793074597522386 0.08070676729305723 0.07347093846383629 0.04713334228266748 0.11093839466413655 0.03452787471696824 0.0595769052849031 0.05923492076442481 0.013188302744471789 0.04446963731614528 0.016496242520122936 0.023374746803572273 0.012354973575374488 0.057538253678227576 0.011559678698083725 0.36940319782187087 0.019156761306684162 0.02320876777158346 0.024382525416924882 0.008672346000565677 0.024170744791417547 0.004468147063444629 0.011320614175719522 0.01730690749190368 0.03097699512609574 0.019955100439024653 0.010151279505399596 0.004390293087645186 0.023063178848327606 0.0064539872698785245 0.017950613149913735 0.01041391512222078 0.016106935783191192 0.004146081312679439 0.01254304582290697 0.0020518155395617267 0.0210064871767281 0.017821205755809377 0.009878458579302352 0.03891619711195691 0.029091194135972383 0.11944642635919828 0.012461924048489958 0.05543560670754623 0.03551645346002916 0.027185169116231825 0.012614589968884623 0.03236634534211235 0.025383807722573634 0.027035479761689084 0.019498383065716707 0.05323811342377858 0.012325668891825051 0.057159465287264954 0.01340318728079091 0.009109958304308781 0.036715775016665626 0.022569217818278416 0.025586227066980834 0.018728964942684813 0.01288756618757858 0.029736724787426436 0.019309480879646033 0.014825546398396651 0.01297571755656632 0.008860510303226512 0.01719298347638829 0.010823576885555729 0.025327995550830654 0.014349497925228012 0.050277505888648495 0.016062800293231618 0.043562659068985585 0.00855081345509092 0.016699824982762776 0.023423739630051236 0.03341082010261171 0.024022142399909376 0.019334098589706746 0.03235360734479827 0.014080711136322725 0.02002133341388651 0.022895127167984815 0.024724537427576458 0.012242520038346685 0.03440876314782425 0.03927504018922119 0.019486324373267867 0.017458678610430593 0.03134633296882645 0.009074547556498664 0.019166269849096987 0.010607231466237647 0.006741516206967776 0.02559800048327109 0.02281592480879156 0.017396173477195444 0.017061498929739852 0.014870765895888191 0.01749579237241723 0.01816072359447449 0.020895632326492688 0.02142734243025826 0.008281257320148285 0.037314826840216114 0.026496368428260596 0.023421857178449506 0.01893505565152963 0.02898976638228239 0.0056753381923040375 0.007541763987312366 0.005764474029442895 0.005797383079529436 0.03814955460295421 0.01769533455802214 0.016249334343661364 0.023136600326419787 0.03209633766190596 0.024943783296773377 0.01968067071388423 0.017369066164706817 0.019905217900151675 0.00816563631629508 0.015177173780432497 0.028252517068731383 0.014927334461696801 0.012523192763607487 0.010121566616714836 0.006106210173562446 0.008238216750071895 0.004204750371813405 0.00880246558833931 0.022112922309960172 0.025646527401070346 0.05074998074470597 0.05255684529581846 0.027538351863160563 0.017352186975302736 0.037579827786547074 0.044540084025108374 0.037615154394170444 0.015618652365356584 0.03783551459363681 0.05474682363484869 0.01783305213803321 0.02137139395168985 0.0393837421396839 0.012423061445925148 0.029936361318860936 0.014029238518944215 0.005950461194645132 0.02388429745547032 0.029556329062810836 0.022649394896815882 0.021618634287566003 0.00800497192003243 0.019256749339155242 0.016246319630394784 0.017753603093454657 0.017808609186206234 0.015657526376259064 0.0435683706555263 0.055892959035366355 0.02147882515111185 0.02035430195559644 0.031722472022032204 0.008813544861450914 0.02650930776935728 0.012990454496100968 0.005292131883071637 0.023454836261852866 0.02318046404606037 0.025671191273652288 0.032034420242717236 0.009880144873770785 0.025113206961571235 0.019297648108250208 0.015248525143314874 0.013814130333175748 0.012530676461198724 0.022157056136922457 0.028468727693162898 0.02470159892672224 0.021617123630444098 0.045350419764348136 0.014874842539412413 0.019577584013321752 0.01086695010081795 0.006907360442441049 0.02805223178797213 0.038408051521451006 0.021140186427435353 0.03471900708508473 0.018057063694728558 0.02524255018437772 0.0169489020813393 0.017749658401684507 0.02188592345402864 0.007119763936336485 0.02875451273264822 0.032552747149673655 0.03422415560928856 0.01453759655672839 0.0205832740086033 0.0038091000870987914 0.008916390412108316 0.007244852957597716 0.004791947439851694 0.1644475558745286 0.0196248818369423 0.021704277246307156 0.012639033187984686 0.017264071680497622 0.04917132474698687 0.014381828316639733 0.01732312228437147 0.016158782488888232 0.010946602173714329 0.03418548220229158 0.041125559753770316 0.024673525369326522 0.014262964169460293 0.027596133105878176 0.006689333950210896 0.024233754534063786 0.012582141846890908 0.006530042855026271 0.0594829998172549 0.01990784789351236 0.01713012010677551 0.008606555189744807 0.011064215291669554 0.02373815484588822 0.0150123629475701 0.020296649144639457 0.017938711220049256 0.012589684170966196 0.04141061700733584 0.0378261316134077 0.019705908024174483 0.017839580572881448 0.03547369188255571 0.009342768682498954 0.025214507503906587 0.010432969824624204 0.007070056611595405 0.020436641179503296 0.02550406393925323 0.021820903952845767 0.022623549002894868 0.013791392039610237 0.015087028424907275 0.016941432099602676 0.01688980550630576 0.0171034506472159 0.01093992477689918 0.020084193666811957 0.025601165731165897 0.019406771849533086 0.015192068099243311 0.027350874485721943 0.010574001238502615 0.015131712138986035 0.009452392075051342 0.009218424103750237 0.022728215343942555 0.02000860176420538 0.01296200198960665 0.014009934641518802 0.02797612221802465 0.016945824126876403 0.025055718930133378 0.03344656022824866 0.035695425379888325 0.030957746320837094 2.640809173146989 0.05670271691593351 0.02733757268411697 0.026166574896463672 0.45904669828223177 0.0060772942530090785 3.6845014577230915 0.0666097782593222 0.010443453667624267 0.00839633064936676 0.001964808741157063 0.006713159557850675 0.0010985921537487466 0.0023779079193177364 0.008494876887446441 0.009472783390319442 0.0013478828230676242 0.0006013209457819019 0.028543117171376673 0.06873570867008634 0.028543117171376673 0.02850603305399292 0.32320864186572595 0.03305227094324623 0.03317685491594589 0.03650225698677397 0.03255437728735401 0.028543117171376673 0.04214962181628543 0.03718065686553829 0.04074836977678916 0.04241907653030834 0.03759128118283606 0.03504968926535959 0.031187029621738936 0.06136285252268455 0.030945927181204463 0.009184221546422783 0.009776672941360665 0.009184221546422783 0.009589242522269953 0.047964264022634616 0.03702854263399905 0.0229519956873303 0.17166053533443182 0.010137001325472083 0.07412364103231248 0.012366263425695941 0.12072580276721318 0.0319571378490855 0.0916900704347388 0.1007699514750693 0.012724258218527552 0.037190309183375556 0.08100473032989516 0.10997113772374224 0.010258949103697143 0.13449344397967417 0.025868063901397186 0.04669513221358889 0.06813000361814216 0.014072678414599662 0.013733688709404283 0.031361481347507464 0.010452964308532297 0.0272776179347596 0.1025317809785287 0.16305549312574127 0.059879466829589466 0.04766438234303617 0.10137835055146716 0.023543113444898102 0.01870858071124385 0.060010582603422256 0.04088422588077031 0.03545437404379916 0.0503128210261373 0.038996967839780766 0.03576938873936288 0.048250309621456884 0.03545437404379916 0.03545437404379916 0.03545437404379916 0.03545437404379916 0.03545437404379916 0.055253087194375584 0.0454858569679088 0.044778351034765386 0.26821801931889494 0.03729877944426248 0.037961900615819735 0.04923858417961452 0.04025531571102661 0.03545437404379916 0.027607206407435973 0.04264350402116731 0.027607206407435973 0.045207034268868504 0.027607206407435973 0.027607206407435973 0.027607206407435973 0.0312727856528104 0.027607206407435973 0.047999174461577816 0.09195152788190827 0.041438006458698516 0.05392979759234044 0.041488791768793255 0.038509402691551564 0.12053842055728255 0.05659842950103328 0.180640080589134 0.042139806110218295 0.02435419768653787 0.028246609304279215 0.05445488044336818 0.02435419768653787 0.02435419768653787 0.070180004710881 0.02435419768653787 0.08066795902371776 0.03674614148226894 0.27541294238251895 0.032881886568350616 0.03024748626111985 0.04118886822758806 0.030521425167866423 0.038167256406773216 0.0380615607255052 0.0688096551758409 0.03577547933158728 0.041221054042183 0.02417203010844491 0.028229751712440868 0.028994028345179963 0.02417203010844491 0.02417203010844491 0.024457111704090477 0.02417203010844491 0.02511674463243708 0.02417203010844491 0.16188870585338963 0.02417203010844491 0.025251023040825372 0.3295876095773172 0.029334831132154456 0.09405883437139732 0.025791917629970827 0.03264595588157371 0.02439776934381107 0.025213536124742614 0.06613240828166073 0.04472322390671098 0.08523271064390943 0.01476678516857872 0.038969338087137595 0.0464223673308821 0.015153815204471935 0.1443412933315038 0.046431606288042826 0.023882531277530282 0.11283648283021826 0.0336377562914272 0.024121385525506203 0.05168897534351941 0.0598909346747466 0.03401683217808136 0.054491751547166206 0.07421237081272317 0.029047431276183262 0.0713470725463534 0.053835835501508 0.027243319709572816 0.027174881164968114 0.027174881164968114 0.027174881164968114 0.027174881164968114 0.03631206330739363 0.32283429873805175 0.09557672353721859 0.03171887293695144 0.03290798490465193 0.03440896766866125 0.03137305039559035 0.030052505866618548 0.02839220297945068 0.03135953646140943 0.03564101102132186 0.028297029765373807 0.05500463337985208 0.04353219753156653 0.12616951258610512 0.026395659434321588 0.04531893381174963 0.037781587251376314 0.030940896463225304 0.0432775928540255 0.03212156326093418 0.08419295019425235 0.04847009422781342 0.050723593640604143 0.0874580276285021 0.033386843597382775 0.06138810357737906 0.038879775030633876 0.07037021045579996 0.04461328082153116 0.03997454425294495 0.014950003638417978 0.11857382409297428 0.04272994547131552 0.018088181597443805 0.01299053132412375 0.035088134391131565 0.01065460341233555 0.022245592366966764 0.010410449100300683 0.03366325791608525 0.054289570950942105 0.17041343880428303 0.043848178675626695 0.07588044278159312 0.09835731145358373 0.034195487196683555 0.030624697853292568 0.11921214525577105 0.053784203717129116 0.012277375708045091 0.1119306478876264 0.028628057499974494 0.009505584595327235 0.013718972917719188 0.03773816801186867 0.007733316091456781 0.012553562215151347 0.010072845287922903 0.023236121364673363 0.043366857969377684 0.17261915431809757 0.09781097714473815 0.09862796282995191 0.030132038892099644 0.03165385194011831 0.07081323463625157 0.07980142506569765 0.10777984562390204 0.02995632084239097 0.12766028872319438 0.05477224335233879 0.03674877826987476 0.11181387887219132 0.06719135442108345 0.01819783175837707 0.0682374565769927 0.017902432368902793 0.017882694251942312 0.07822422412375654 0.09899088512355411 0.06305384514911933 0.04104263713286261 0.024921551562993388 0.03861956273027413 0.04241133736552471 0.03221154067373782 0.030161136700888713 0.027565138599426324 0.12973064336728948 0.06254691110236749 0.010415643530939687 0.03315239664061916 0.08933519056103974 0.008560838788539148 0.11158452629644357 0.01933208672309764 0.009622600066050759 0.08327790860037157 0.08088582290824861 0.09002951109594007 0.11701630856916477 0.019317425401534423 0.03668195896378757 0.025208267526508166 0.019995085252349956 0.025741736006281865 0.03087140205595016 0.08351499408602149 0.06215877178851187 0.049899501481140994 0.013743938176559327 0.05856777168760149 0.020141144769313876 0.11131576537069535 0.01683980204641588 0.025070024447009984 0.033190361339244495 0.07332718444303749 0.14333445014758492 0.06853988795433677 0.03370695068065653 0.03036385089138889 0.0430155460617474 0.07266273040314322 0.029735922169639772 0.026089851050640586 0.0656502819753572 0.05034249001407175 0.02572297615805484 0.044806973916046204 0.08218790512064214 0.02319581028846424 0.03800226519902843 0.022354260393684978 0.04861488097806758 0.12079513136296835 0.06811853808132755 0.05334974734649423 0.05725134154575059 0.05758255047577124 0.034921461269236176 0.040386216116584224 0.08274876907781935 0.05787854962999029 0.021878008848787957 0.10340013515877299 0.10894240305442209 0.02137320401698869 0.05121645869879655 0.03732123471791989 0.019037268646567733 0.027989526151096778 0.02442006520433267 0.049569271849589105 0.09430592052967808 0.06982313619208827 0.062227265864667335 0.07460177305598836 0.04364704488447919 0.02465865286240064 0.05721826898502373 0.06908882038732991 0.03928154089106992 0.029604145347994555 0.07250012481180283 0.057782839274824596 0.011581288774241716 0.044466929607627194 0.0684104741285575 0.011184667318976023 0.027394565712135457 0.010551469004314423 0.03509094192781305 0.07449004324501396 0.03868489476732097 0.06320538550689832 0.03927359320767486 0.11682296085647009 0.019964445034419187 0.0536642702830683 0.18507062438248367 0.04025633680836335 0.038786253589638935 0.09186945395408797 0.05602797681596233 0.23677965241665083 0.017756589363090984 0.040051346848569654 0.011095331728081116 0.038910764597139984 0.014738511126835349 0.021587762378487037 0.032791566312700825 0.04170992244546463 0.043440563414390065 0.08350928735761091 0.06487759942582409 0.03352570193434074 0.02423253409160726 0.07177117711325946 0.036538005086257624 0.02974971095485849 0.19271041566533537 0.030797795022839632 0.02974971095485849 0.02974971095485849 0.08279473175628013 0.02974971095485849 0.24745139323266752 0.02974971095485849 0.02974971095485849 0.02974971095485849 0.02974971095485849 0.02974971095485849 0.02974971095485849 0.02974971095485849 0.02974971095485849 0.02974971095485849 0.02974971095485849 0.02974971095485849 1.1910670469617222 1.266394714936079 -0.1598809516019188 0.053539178666554145 0.5725131039794785 -2.9328391105480316'

# Separate a statement about missing evidence from an affirmative factual assertion.
def _uncertain107(text,wide):
    absent=r'\b(?:нет|отсутству\w+|не\s+(?:было|наш\w+|найден\w+|имеется|имеются|содерж\w+))\s+(?:(?:прям\w+|конкретн\w+|точн\w+|необходим\w+|достаточн\w+|подробн\w+|никак\w+|явн\w+|так\w+)\s+){0,3}(?:информаци\w*|данны\w*|сведени\w*|упоминани\w*|ответ\w*|указани\w*|описани\w*)\b'
    source=r'\b(?:текст\w*|фрагмент\w*|документ\w*|материал\w*|контекст\w*|источник\w*|отрыв\w*|данны\w*|сведени\w*|информаци\w*)\b'
    missing=r'\bне\s+(?:указ\w*|сообщ\w*|упомин\w*|сказ\w*|говор\w*|уточн\w*|привод\w*|приведен\w*|представл\w*|содерж\w*|опис\w*|раскры\w*)\b'
    if re.search(absent,text) or re.search(source,text)and re.search(missing,text):return True
    if not wide:return False
    return bool(re.search(r'\b(?:недостаточ\w*|не\s+хватает)\s+(?:информаци\w*|данны\w*|сведени\w*)\b',text) or
         re.search(r'\b(?:не\s+могу|невозможно|нельзя|не\s+представляется\s+возможным|затрудняюсь)\b.{0,45}\b(?:ответ\w*|сказ\w*|определ\w*|вывод\w*|установ\w*|назвать|утвержд\w*)\b',text) or
         re.search(missing,text)and re.search(r'\b(?:про|о|об|кто|где|как|когда|како\w*|сколько|что|конкретно)\b',text))
def _parts107(a):
    bounds=[]
    for l,r in _cut68(a):
        start=l
        for m in re.finditer(r'[,—:]\s+(?=(?:но|однако|зато|а\s+вот|тем\s+не\s+менее|можно\s+предположить|предположительно|возможно|например)\b)',a[l:r+1],re.I):
            stop=l+m.start()-1
            if stop>=start:bounds.append((start,stop))
            start=l+m.end()
        if start<=r:bounds.append((start,r))
    return bounds
def _scope107(a,d,spans,cfg):
    if not spans or not cfg or len(a)>2500 or len(d)>24000:return spans
    both,wide,policy=cfg
    if not both and max(len(a),len(d))>1536:return spans
    text=a.casefold().replace('ё','е')
    if not ('не' in text or 'отсутств' in text or 'затрудня' in text):return spans
    if not _uncertain107(text,wide):return spans
    parts=_parts107(a)
    if not parts:return spans
    src=d.casefold().replace('ё','е')
    digits=set(re.findall(r'\d+(?:[,.]\d+)?',src))
    def extra(t):return any(x not in digits for x in re.findall(r'\d+(?:[,.]\d+)?',t))
    def clean(t):return t.casefold().replace('ё','е')
    keep=[(i,j)for i,j in parts if not _uncertain107(clean(a[i:j+1]),wide)or extra(a[i:j+1])]
    if len(keep)==len(parts) or policy==1 and keep:return spans
    if policy==3 and keep:
        roots={stem(x) for x in _WORD.findall(src)}
        def confirmed(s):
            if extra(s) or re.search(r'\b(?:не|никто|никогда|нет|лишь|всегда|все)\b',s):return False
            if s.strip(' .,!?:')in src:return True
            ws=[stem(x)for x in _WORD.findall(s) if len(x)>2 and x not in _BLOCK68]
            return len(ws)>=3 and 5*sum(x in roots for x in ws)>=4*len(ws)
        keep=[(i,j)for i,j in keep if not confirmed(clean(a[i:j+1]))]
    out=[]
    for p in spans:
        l,r=p['start'],p['end']
        if r-l<10 or extra(a[l:r+1]) or p['type'] in ('number','entity','temporal','contradiction') and p['confidence']>=.90:
            out.append(p);continue
        hits=[(x,y)for x,y in keep if x<=r and l<=y]
        if hits:out.append(dict(p,start=max(l,hits[0][0]),end=min(r,hits[-1][1])))
    return out

_SCOPE107=(0, 0, 3)
