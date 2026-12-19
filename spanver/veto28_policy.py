"""Whole-answer veto. Risk features contain no labels, row keys, questions or fold numbers."""
import re,math
import numpy as np
from .support_windows import _HEADER
from .pivot_features import terms
from .cross23_align import DENIAL,TRANS

def moments(x):
    x=np.array(x,dtype=float)
    return np.concatenate([x.mean(0),x.std(0),x.min(0),x.max(0),x[0],x[-1],np.mean(x>.7,axis=0)])
def semantic(a,d,ground,nli,layers):
    """Combine source alignment and two independent entailment engines."""
    d=_HEADER.sub(' ',d)
    def parts(t):
        return [s.strip() for s in re.split(r'[.!?;\n]|(?<=\w),\s',t) if len(s.strip())>10] or [t]
    doc=parts(d);doc_terms=[set(terms(s)) for s in doc]
    vocab=set().union(*doc_terms)
    words=terms(d)
    allgrams=[set(zip(*(words[j:] for j in range(k)))) for k in (2,3,4)]
    aterms=terms(a);ids=set(aterms)
    def unit(s):
        x=terms(s);y=set(x)
        n=max(1,len(y))
        grams=[]
        for k,known in enumerate(allgrams,2):
            q=list(zip(*(x[j:] for j in range(k))))
            grams.append(sum(v in known for v in q)/max(1,len(q)))
        ranks=sorted([len(y&t)/n for t in doc_terms],reverse=True)
        names=re.findall(r'\b[А-ЯЁA-Z][\w-]{2,}|\d+(?:[.,]\d+)?',s)
        changed=sum(w.casefold() not in d.casefold() for w in names)
        return [len(x)/18,len(y&vocab)/n,ranks[0],ranks[1] if len(ranks)>1 else 0.,
                len(y&vocab)/n-ranks[0],*grams,len(names)/6,changed/max(1,len(names)),
                float(bool(DENIAL.search(s))),float(bool(TRANS.search(s)))]
    byline=moments([unit(s) for s in parts(a)])
    assign=[len(t&ids)/max(1,len(t)) for t in doc_terms]
    docs=[max(assign),np.mean(assign),np.std(assign),np.mean(np.array(assign)>.4),
          len(aterms)/max(1,len(words)),len(ids)/max(1,len(vocab))]
    g=np.array([r[-1] for r in ground],float)
    if not len(g):g=np.zeros(1)
    h=np.array(nli,float).reshape(-1,3)
    if not len(h):h=np.zeros((1,3))
    y=np.array(layers,float).reshape(-1,12)[:,2:]
    if not len(y):y=np.zeros((1,10))
    gstats=moments(np.column_stack([g,g-g[0],g>.95,g<.1]))
    joint=moments(np.column_stack([h,h[:,0]-h[:,2],h[:,1]-h[:,2],h[:,0]-h[:,1],h.max(1)-h.min(1)]))
    return np.r_[docs,unit(a),byline,gstats,joint,moments(y),gstats*int(len(a)<240),
                 joint*float(bool(DENIAL.search(a))),gstats*g[0],joint*h[0,0]]

def classify(xs,model):
    out=[]
    for keys,mu,sd,beta,bias in model['linear']:
        x=np.concatenate([xs[j] for j in keys])
        z=np.clip((x-mu)/sd,-3.,3.)
        out.append(float(np.clip(z@beta+bias,0,1)))
    feat=np.concatenate([xs[j] for j in model['tree_columns']]).astype('f4')
    votes=[]
    for tree in model['trees']:
        j=0
        while isinstance(tree[j],list):
            k,t,l,r=tree[j]
            j=l if float(feat[k])<=t else r
        votes.append(tree[j])
    return [*out,float(np.mean(votes)),float(np.std(votes))]

def risk(z,prob,raw):
    """Large values mean preserve a warning. Direct numeric evidence is protected."""
    if z['force']:return {}
    def value(k):
        t=raw[k]
        return .50*float(np.mean(t[:-2]))+.50*t[-2]
    basic=value('plain')
    hard=value('hard')
    mlm=value('mask')
    agree=np.mean([basic,hard,mlm])
    q=max(prob[2::2])
    token=max(prob[3::2])
    jury=np.mean([z['style'],z['prior'],z['topic'],z['b'],z['claim']])
    first=z['rate'].get('first',0.)
    strong=.30*prob[0]+.24*q+.14*token+.22*jury+.10*max(0.,z['margin'])
    # Uncertain or disputed cases move away from suppression.
    guard=.54*agree+.24*max(basic,hard,mlm)+.22*strong+.14*np.std([basic,hard,mlm])
    defense=max(guard,.42*strong+.35*agree+.23*max(z['b'],q))
    return dict(plain=basic,hard=hard,mask=mlm,consensus=guard,guard=defense,
                majority=float(np.median([basic,hard,mlm,strong,jury])),
                conservative=max(basic,hard,mlm,strong),shape=strong)
def suppress(pred,scores,cfg):
    return bool(pred and scores and cfg is not None and scores[cfg['method']]<=cfg['cut'])
def apply(pred,scores,cfg):
    return [] if suppress(pred,scores,cfg) else pred
