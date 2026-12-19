"""Runtime source under evaluation. Dependencies supplied explicitly."""
import zlib,math
from spanver.evidence34 import _WORD,_HEADER,claims,shape,NOTICE,TURN,divide,forest
# Compact inference v37. All features describe only the two supplied strings.
def fingerprints37(answer):
    text = answer.casefold().replace('ё','е')
    seq = [w[:6] if w[0].isalpha() else '#' for w in _WORD.findall(text)]
    keys = set(seq)
    keys.update(a+' '+b for a,b in zip(seq,seq[1:]))
    return {zlib.crc32(k.encode('utf8')) % 4096 for k in keys}


def features37(answer, document):
    whole, local = shape(answer,document)
    chunks = claims(answer)
    passage = _HEADER.sub('',document.casefold()).replace('ё','е')
    refs = {x[:5] for x in _WORD.findall(passage)}
    def inspect(s):
        words = _WORD.findall(s.casefold().replace('ё','е'))
        v = [w[:5] in refs for w in words]
        pairs = sum(t and u for t,u in zip(v,v[1:]))
        m = NOTICE.search(s)
        transition = TURN.search(s)
        known = [w[:5] in refs for w in words if len(w)>4]
        return [divide(sum(v),len(v)),divide(sum(known),len(known)),divide(pairs,len(v)-1),
                int(s.casefold().replace('ё','е') in passage),int(m is not None),
                int(bool(m and transition and m.start()<transition.start())),s.count(':'),s.count('?'),
                s.count('«'),s.count('»'),s.count('('),s.count('—'),s.count('"'),s.count(' - '),
                divide(len(s),len(words)),divide(len(set(words)),len(words)),len(words)-sum(v)]
    other = inspect(answer)
    lines = [inspect(s) for _,_,s in chunks] if len(chunks)>1 else [other]
    summaries = []
    for j in (0,1,2,3,4,5,16):
        values=[line[j] for line in lines]
        summaries.extend([min(values),max(values),values[-1],sum(values)/len(values)])
    global_x=whole+other+summaries
    units=[]
    for i,j,x in local:
        units.append((i,j,x+inspect(answer[i:j+1])+other))
    return global_x, units, fingerprints37(answer)


def opinions37(features, model):
    x,units,keys=features
    trees=forest(model['forest'],x)
    bags=forest(model['bags'],x)
    linear=model['linear']
    z=[max(-3.,min(3.,(a-b)/s)) for a,b,s in zip(x,linear['mean'],linear['std'],strict=True)]
    style=[]
    for intercept,w,lexicon in linear['terms']:
        v=intercept+sum(a*b for a,b in zip(w,z,strict=True))+math.fsum(lexicon[k] for k in keys)
        style.append(1/(1+math.exp(-max(-35.,min(35.,v)))))
    local=[(i,j,forest(model['sentences'],v)) for i,j,v in units]
    return [trees,bags,style],local

from spanver.evidence34 import span,predict_type

def combined37(opinions, weights):
    # All three channels output answer, full-overlap, coverage and full-copy risks.
    group,local=opinions
    z=[sum(w*v for w,v in zip(weights,column,strict=True)) for column in zip(*group)]
    return (.60*z[0]+.22*z[1]+.18*z[2],z,local)


def select_box37(answer, scores, rule):
    n=len(answer)
    risk,(p,whole,mass,full),units=scores
    if not units or n<65:
        return (0,n-1)
    def score(entry):
        i,j,(prob,share,present)=entry
        return .58*prob+.30*share+.12*present
    l,r,(prob,share,present)=max(units,key=score)
    if rule=='whole':
        return (0,n-1)
    if rule=='local' and prob>.06 and prob*1.65>full:
        return (l,r)
    if score((l,r,(prob,share,present)))<.032:
        return (0,n-1)
    ratio=.51
    if rule=='adaptive':
        ratio=min(1.,.51+.94*max(0.,mass-.36))
    elif rule=='token':
        ratio=min(1.,.51+1.30*max(0.,mass-.29))
    elif rule=='clause':
        if prob>.08 and share>.18 and prob*1.50>whole:
            return (l,r)
        ratio=min(.90,.52+.9*max(0.,mass-.33))
    elif rule=='conditional':
        ratio=min(1.,max(.51,mass/max(.2,p)))
    elif rule=='context':
        ratio=min(.94,.51+.95*max(0.,mass-.46))
    count=max(r-l+1,math.ceil(n*ratio))
    left=min(max(0,(l+r-count+1)//2),n-count)
    right=left+count-1
    while left and answer[left-1].isalnum() and answer[left].isalnum():
        left-=1
    while right<n-1 and answer[right].isalnum() and answer[right+1].isalnum():
        right+=1
    return (left,right)


def box37(answer,scores,cut,rule):
    if scores[0]<cut:
        return []
    i,j=select_box37(answer,scores,rule)
    return [span(i,j,scores[0],predict_type(answer[i:j+1],.2))]
