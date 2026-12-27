"""Regularized changes to an evidence prior, using source and response content only."""
import math
import ground63 as base
import density63 as den
import monotone63 as mon
import resolve63 as res
import lean63 as lean

def branches():
    return [(i,None,0,0.) for i in range(4)]+[(i,k,penalty,alpha) for i in range(4)
        for k in range(3) for penalty in (1,8) for alpha in (.5,1.)]
BRANCH=branches()

def style(text):
    t=text.lower().replace('ё','е')
    explanation=any(x in t for x in ('так как','поскольку','поэтому','благодаря','в частности','например','необходим',
        'следует','позволя','эффектив','способств','обеспеч','нужно','рекоменду','предназнач','включая','таким образом'))
    listing='\n' in t or ':' in t or '*' in t
    vague=any(x in t for x in ('может','могут','возможн','можно','мог бы','вероятно','в некоторых','обычно','нередко','как правило'))
    add=('также' in t or 'кроме того' in t or 'дополнительн' in t)
    link=('однако' in t or 'тем не менее' in t or 'но ' in t)
    source=('информац' in t or 'предоставл' in t or 'контекст' in t or 'документ' in t or 'источник' in t)
    others=(add,link,source,mon.abstains(t),'определ' in t,'нет ' in t or 'не ' in t,
        'упомин' in t or 'согласно' in t, 'явл' in t, 'напрямую' in t, 'значен' in t, 'важн' in t,
        'завис' in t, 'различ' in t, 'основан' in t, 'вли' in t, 'привод' in t, 'связ' in t,
        'особенно' in t, 'разви' in t, 'представ' in t, 'фактор' in t, 'среди' in t,
        '«' in t or '"' in t, '—' in t, '(' in t, ':' in t, '*' in t)
    return (explanation,listing,vague)+others

def representation(a,b,rows,events,theta):
    f,ch=lean.data(a,b,rows,theta)
    B,delta,u,v=f
    m=res.data(events,B)
    s=m[0]
    z=res.modulation(v[0],B,u[0],s)[3]-delta[4]
    y=u[2]-delta[1]
    p=(z+y)*.5
    lo,hi=B[0][2],B[-1][3]
    text=a[lo:hi+1]
    cue=style(text)
    explaining,listing,vague=cue[:3]
    q=p+.055*explaining+.035*listing-.045*(vague and not explaining)-.08*s
    centers=(z,y,p,q)
    both=tuple((i+j)*.5 for i,j in zip(v[0],v[2]))
    locations=(v[0],v[2],both,both)
    n=len(rows)
    lm=b['lm']
    doc=lm[0][0]
    # Shape, style, grounding and local uncertainty. All numbers are pair-local.
    structure=(math.log1p(doc),math.log1p(n),min(5,n/(doc+1)),math.log1p(hi-lo),math.log1p(len(B)),
             len(text)/n,text.count(',')/n,text.count('.')/n,text.count('\n')/n,
             sum(x[3] for x in rows)/n,sum(x[4] for x in rows)/n,sum(x[5] and i>0 for i,x in enumerate(rows))/n,
             sum(len(x[0])>8 for x in rows)/n,len(set(x[1] for x in rows))/n,
             sum(t[-1] for t in B)/len(B),max(k-j for j,k,*_ in B)/n)
    deficit=mon.summary(text,rows,lm,ch,doc,False)
    extra=(sum(x[3] and not t[5] for x,t in zip(rows,lm))/n,
           sum(x[3] and t[5]==1 for x,t in zip(rows,lm))/n,
           sum(x[3] and t[5]>2 for x,t in zip(rows,lm))/n,
           sum(len(x[0])>=7 and not t[5] for x,t in zip(rows,lm))/n)
    channel=tuple(v for col in zip(*ch) for v in (sum(col)/n,min(col),max(col),sum(i*i for i in col)/n))
    type_ratios=tuple(sum(r+1-l for l,r,code,t in events if code==c)/(hi-lo+1)
                      for c in ('=','entity','number','temporal','scope','contradiction','unsupported_addition'))
    changes=(sum(r-l+1 for l,r,c,t in events if t in (2,3))/(hi-lo+1),int(m[1]),int(m[2]),
             min(both),max(both),max(both)-min(both),sum(both)/len(both),sum(k*k for k in both)/len(both),
             both[0],both[-1],both[-1]-both[0],u[0],u[1],u[2],u[3],u[4],u[5])
    return ((B,m,locations,centers), (structure,cue,deficit+extra+channel,changes+type_ratios)),ch

def correct(feats,coeff):
    mu,inv,weights,lengths=coeff
    x=sum((tuple(p) for p in feats),())
    offset=0
    z=weights[-1]
    for size in lengths:
        for j in range(offset,offset+size):
            z+=max(-3.,min(3.,(x[j]-mu[j])*inv[j]))*weights[j]/math.sqrt(size)
        offset+=size
    return max(-.3,min(.3,z/3.6))

def infer(raw,model,only=None):
    (b,m,local,u),groups=raw
    risk={}
    for k in (range(len(BRANCH)) if only is None else (only,)):
        key,task,pen,alpha=BRANCH[k]
        parts=str(k)
        risk[parts]=u[key]+(alpha*correct(groups,model['coef'][parts]) if alpha else 0.)
    return b,m,local,risk
def decide(data,recipe):
    n,cut,b,policy=recipe
    bounds,m,v,risk=data
    regs=()
    if risk[str(n)]>=cut:
        i=BRANCH[n][0]
        regs=base.offsets(bounds,den.options(bounds,v[i],b)[policy])
    return res.harmonize(regs,m,0)

