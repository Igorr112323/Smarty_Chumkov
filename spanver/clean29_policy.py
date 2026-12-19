"""Estimate the probability of error conditional on a warning actually being emitted."""
import re,math
import numpy as np
from .support_windows import _HEADER
from .cross23_align import DENIAL,TRANS
from .pivot_features import terms
from .veto28_policy import apply

CUES=[r'\b(?:вопрос\w*|ответ\w*|текст\w*|контекст\w*|документ\w*|информац\w*|сведени\w*)\b',
      r'\b(?:можно|возможн\w*|вероятн\w*|способ\w*|часто|обычно|вправе|мог\w+|мож\w+)\b',
      r'\b(?:также|например|однако|кроме|помимо|включа\w*|но|либо|или)\b',
      r'\b(?:котор\w+|где|когда|если|что|потому|как|чтобы|чем)\b',
      r'\b(?:вс\w{1,3}|единствен\w*|сам\w{1,4}|только|именно|основн\w*|исключ\w*)\b',
      r'\b(?:не|ни|без|нет|отсутств\w+|невозможн\w+)\b',r'\b[А-ЯЁA-Z][а-яёa-z]{2,}\b',
      r'\b[А-ЯЁA-Z]{2,}\b',r'\b[0-9]{3,}\b',r'\d+(?:[.,]\d+)?',r'[«»"()]',r'[\n;:*]',
      r'\b(?:перв\w*|послед\w*|друг\w*|таки\w*|подобн\w*)\b']
def profile(a,d):
    d=_HEADER.sub(' ',d)
    def lines(t):return [s for s in re.split(r'[.!?;\n]',t) if len(s.strip())>6] or [t]
    phrases=lines(a);sources=lines(d)
    aw=terms(a);dw=terms(d);x=set(aw);y=set(dw)
    def log(v):return math.log(1+v)
    def share(x,y):return len(x&y)/max(1,len(x))
    style=[log(len(a)),log(len(d)),log(len(aw)),log(len(dw)),log(len(phrases)),log(len(sources)),
         len(a)/max(1,len(d)),len(a)/max(1,len(phrases))/200,share(x,y),share(y,x),
         len(x)/max(1,len(aw)),len(y)/max(1,len(dw)),float(bool(DENIAL.search(a))),
         float(bool(TRANS.search(a))),float('?' in a),float(len(phrases)==1)]
    def mark(s):
        out=[]
        for j,pattern in enumerate(CUES):
            hits=re.findall(pattern,s if j in [6,7] else s.lower())
            out.extend([float(bool(hits)),len(hits)*100/max(50,len(s))])
        return np.array(out)
    freq=mark(a);doc=mark(d)
    compact=[len(a)/400,len(d)/4000,float(len(d)>1600),float(len(a)<160),
        float(len(a)<230),float(len(a)>400),float(len(a)>600),float(len(d)>3500),
        float(bool(re.search(r'\n\s*(?:\*|\d+[.)]|-)',a))),float(len(phrases)>=3),
        float(a.startswith(('Да','Нет'))),float('контекст' in a.lower() or 'документ' in a.lower()),
        float(bool(DENIAL.search(a)) and bool(TRANS.search(a))),share(x,y),share(y,x)]
    compact=np.r_[compact,np.asarray(compact)*float(len(d)>1600)]
    fine=np.r_[style,compact,freq,doc,freq-doc,mark(phrases[0]),mark(phrases[-1])]
    return [compact,fine]
def response(xs,model):
    results=[]
    for fields,mu,scale,coef,b in model:
        x=np.concatenate([xs[j] for j in fields])
        results.append(float(np.clip(b+np.clip((x-mu)/scale,-3.,3.)@coef,0,1)))
    return results
def risk(z,x):
    if z['force']:return {}
    # Heads trained directly against actual alerts, followed by a larger proxy set.
    a,b,c,d,e,f,g,h,i,j=x
    direct=.38*a+.24*b+.20*c+.18*d
    transfer=.20*e+.25*f+.20*g+.18*h+.17*i
    union=.5*(direct+transfer)
    protected=max(union,.4*max(a,e)+.6*union)
    return dict(direct=direct,style=a,fine=b,evidence=c,transfer=transfer,
                compact=e,agreement=protected,miss=j,consensus=.7*union+.3*j,
                corroborate=max(direct,transfer),appearance=.5*(a+e))
