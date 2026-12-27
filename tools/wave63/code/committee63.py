"""AI. Stability of evidence from independently estimated complementary samples."""
import math
import latent63 as ah
import temporal63 as af
import quadratic63 as ag
import dual63 as du
import proof63 as pr
import resolve63 as res
def moments(items):
    avg=math.fsum(items)/len(items)
    return avg,math.sqrt(math.fsum((v-avg)**2 for v in items)/len(items))
def vote(proposals,m):
    a,b,c=proposals
    if a==b or a==c:return a
    if b==c:return b
    diff={}
    for locations in proposals:
        for l,r in locations:
            diff[l]=diff.get(l,0)+1
            diff[r+1]=diff.get(r+1,0)-1
    start=0;inside=0;items=[]
    for p,n in sorted(diff.items()):
        if inside<2<=inside+n:start=p
        if inside>=2>inside+n:items.append((start,p-1))
        inside+=n
    return res.harmonize(items,m,0)
def collect(a,b,w,e,model):
    branch,ch=ah.collect(a,b,w,e,model)
    state=branch[0]
    decision=ah.apply(branch,model)
    # The AG residual is trained by its own protocol and receives the shared AF events here.
    polynomial,_=ag.collect(a,b,w,e,model)
    key=ag.code(1,1,5)
    effect=ag.corrections(polynomial,model)[key]
    base=state[2]
    x=base[0]-.015*state[6],base[2]+state[7][5],polynomial[1][1]+.25*effect
    original=du.statistic(du.ratio(b['lm'],model['conditional']),b['lm'],w)
    levels=[du.statistic(du.ratio(b['lm'],law),b['lm'],w) for law in model['halves']]
    z2,s2=moments([r[2] for r in levels])
    z3,s3=moments([r[3] for r in levels])
    rates=x[0]-.1*(original[3]-z3),x[1]-.1*(original[2]-z2),x[2]-.1*(original[2]-z2)
    avg,std=moments(rates)
    median=sorted(rates)[1]
    sigma=.5*(s2+s3)+std
    variants=[]
    for j in (0,2):
        raw=af.action(state,j,0,0,True)
        on=af.action(state,j,1,0,True)
        one=ah.prefer(decision,j,1,.25)[0]
        two=ah.prefer(decision,j,2,.75)[0]
        variants.append((raw,on,one,two,one if sigma>=.10 else on,vote([raw,on,one],state[1])))
    return (rates+(avg,median),sigma,variants,decision[0]),ch
def criterion(signals,j,v):
    estimates=signals[0]
    return (1-v)*estimates[j]+v*estimates[-1]
def decide(signals,r):
    j,v,k,c,f=r
    estimates,sigma,variants,off=signals
    return variants[int(j in (1,2))][f] if criterion(signals,j,v)-k*sigma>=c else off
