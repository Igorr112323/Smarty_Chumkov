"""Freeze all intervals, then count improvements without modifying the thresholds."""
from tools.features36 import *
from tools.base35 import box,coords,read,iou,diagnose
from tools.experiment35 import splitval,deltas
from tools.replay34 import summarize,short
from spanver.measurement import match
from spanver.evidence34 import direct
from spanver.support_windows import _HEADER
import hashlib,csv
from statistics import median

STEPS=['start','veto','hard','recover','coverage']
frozen_files=['tools/features36.py','tools/train36.py','tools/trial36.py','docs/reports/release36/plan.md',
     'out/series36/heads.npz','out/series36/signals.npz','out/series35/locked.json','spanver/measurement.py']
def hashes():
    return {s:hashlib.sha256(Path(s).read_bytes()).hexdigest()for s in frozen_files+['out/series36/paths.json']}
def guard(a,d):
    # Only literal disagreements in a closely matching frame. A refusal is not
    # by itself evidence that the question can be answered from the source.
    text=_HEADER.sub('',d)
    if a.strip() in text:return False
    special=direct(a,text)
    if special and any(s['type']in {'number','contradiction'} and s['risk']>=.90 for s in special):
        return True
    return False
def metric(s):
    a,b,c,g,h=s
    return .23*a+.17*b+.28*c+.16*g+.16*h

def fit(z,ids,ys,base=None):
    # Each distribution uses only calibration examples. Do not use the target fold.
    sub=z[ids]
    y=ys[ids]
    assert np.isfinite(sub).all() and y[:,0].min()==0 and y[:,0].max()==1
    pos=sub[y[:,0]==1,:,0]
    negs=sub[y[:,0]==0,:,0]
    prior=np.array([.34,.33,.31,.31,.29])
    low=.55*prior+.45*np.quantile(pos,.175,axis=0)
    high=.45*np.array([.48,.49,.485,.485,.445])+.55*np.quantile(negs,.855,axis=0)
    # Veto bands use the harder tree as a second check. Low cuts are shrunk away from noisy tails.
    joint=lambda xx: np.asarray([metric(x) for x in xx])
    gate=float(.5*.296+.5*np.quantile(joint(pos),.16))
    seek=float(.50*.425+.5*np.quantile(joint(negs),.845))
    full=sub[(y[:,0]==1)&(y[:,1]==0),:,2]
    spread=.45 if len(full)<3 else .65*.425+.35*np.quantile([metric(v)for v in full],.64)
    return np.r_[low,high,gate,seek,spread]
def candidate(a,local,sem,proposed,full):
    n=len(a)
    if n<=110 or full>.39:return (0,n-1)
    boxes=[b[0]for b in proposed if b]
    if boxes:
        return tuple(max(boxes,key=lambda b:sum(iou(b,k)for k in boxes)))
    if not local:return 0,n-1
    left,right,conf=max(local,key=lambda s:s[2])
    if conf<.06:return 0,n-1
    if right-left+1>=n*.5:return left,right
    w=math.ceil(n*.51)
    l=max(0,min(n-w,(left+right-w+1)//2))
    return l,l+w-1

def cover(a,region,local,sem,mass,threshold):
    if not region:return region
    l,r=region[0]
    n=len(a)
    old=r-l+1
    if old<.5*n or old>.95*n or n<65:return region
    # Retain the original boundaries when a single local proposition is plausible.
    related=[(u,v,prob)for u,v,prob in local if min(v,r)>=max(l,u)]
    focus=max([z for x,y,z in related]+[0.])
    if focus>.11 and mass<threshold+.07:return region
    if mass<threshold-.075:return region
    goal=min(.9,max(.5,.54+1.2*(mass-threshold+.075)))
    width=max(old,round(n*goal))
    if width<=old:return region
    parts=claims(a)
    # Keep high-confidence internal edges aligned when widening is asymmetric.
    if l<.09*n:
        left=l
    elif n-1-r<.09*n:
        left=r+1-width
    else:
        left=max(0,min(n-width,l-(width-old)//2))
    right=left+width-1
    left=max(0,left)
    right=min(n-1,right)
    if right-left+1<old:return region
    while left>0 and a[left].isalnum() and a[left-1].isalnum():left-=1
    while right<n-1 and a[right].isalnum() and a[right+1].isalnum():right+=1
    return [(min(l,left),max(r,right))]

def decode(a,d,initial,values,raw,old,suggestions,cuts):
    low,high=cuts[:5],cuts[5:10]
    gate,seek,threshold=cuts[10:]
    x=values[:,0]
    q=metric(x)
    mass=metric(values[:,2])
    full=metric(values[:,1])
    votes=sum(x[:3]<=low[:3])
    up=sum(x[:3]>=high[:3])
    literal=guard(a,d)
    sem=raw[0][2]
    current=initial
    history=[current]
    # Two distinct trees must vote clean. Disagreement with a literal contradiction blocks the veto.
    protect=literal or (sem>.92 and x[0]>.39) or (x[2]>.51 and x[1]>.42)
    if current and not protect and votes>=2 and q<gate-.035 and x[3]<low[3]:
        current=[]
    history.append(current)
    if current and not protect and votes>=2 and x[4]<=low[4] and q<=gate+.026:
        current=[]
    history.append(current)
    # Recover strong predictions from two separate evidence sources.
    local=old[1]
    if not initial and (literal or
               (q>=seek and up>=2 and x[4]>=low[4]) or
               (q>=seek-.052 and sum(bool(s)for s in suggestions)>=2 and
                (x[2]>=high[2] or x[0]>=high[0]) and x[1]>=low[1]) or
               (x[2]>.54 and x[0]>.50 and sem>.7 and not NOTICE.search(a))):
        current=[candidate(a,local,raw,suggestions,full)]
    history.append(current)
    history.append(cover(a,current,local,raw,mass,threshold))
    return history

def freeze():
    rows,v,fold,sets,study,sem=loadset()
    rowsall=rows+v
    z=np.load(CACHE/'heads.npz')
    heads=[z[str(i)]for i in range(5)]
    halves=splitval(rows,v)
    n=len(rows)
    val=list(range(n,n+len(v)))
    y=np.asarray([[int(bool(row['spans'])),int(any(s['start']==0 and s['end']==len(row['model_output'])-1 for s in row['spans']))]for row in rowsall])
    prev=read('out/series35/locked.json')
    result={}
    cuts={}
    for label in ['separate-t','separate-c','pooled-t','pooled-c']:
        role=label[-1]
        rev=int(role=='c')
        dual=label.startswith('pooled')
        allsteps=[[None]*n for _ in STEPS]
        cuts[label]=[]
        for k in range(5):
            train=(k-rev)%5
            if dual:
                scores=.5*(heads[k]+heads[(k-1)%5])
                params=fit(scores,halves[rev],y)
            else:
                scores=heads[train]
                cal=[i for i,ff in enumerate(fold)if ff==(train+1-rev)%5]
                assert k not in {fold[i]for i in cal}
                params=.65*fit(scores,val,y)+.35*fit(scores,cal,y)
            cuts[label].append([round(float(x),8)for x in params])
            for i,ff in enumerate(fold):
                if ff!=k:continue
                assert np.isfinite(scores[i]).all()
                row=rows[i]
                initial=prev[label]['outputs'][0][i]
                if not dual:assert initial==sets[0][role][i]
                props=[s[t][i]for s in sets[1:]for t in ('tc'if dual else role)]
                choices=decode(row['model_output'],row['document_text'],initial,scores[i],sem[i],study[1][train][i],props,params)
                for j,spans in enumerate(choices):allsteps[j][i]=spans
        result[label]=allsteps
    dump(CACHE/'paths.json',result)
    dump(OUT/'lock.json',dict(sources=hashes(),thresholds=cuts))
    print('locked',hashes()['out/series36/paths.json'],flush=True)

def score():
    cert=read(OUT/'lock.json')
    assert hashes()==cert['sources']
    rows,v,f,sets,study,sem=loadset()
    original=read(PREVIOUS/'results.json')
    report={}
    for label,steps in read(CACHE/'paths.json').items():
        report[label]={}
        prior=steps[0]
        for name,spans in zip(STEPS,steps,strict=True):
            preds=list(map(coords,spans))
            z=summarize(rows,preds,f)
            if name=='start':assert z['total']==original[label]['original']['total']
            z['delta']=deltas(rows,prior,spans)
            z['clean_fp']=sum(len(b) for row,b in zip(rows,spans) if not row['spans'])
            z['delta']['clean_removed']=sum(len(a)for row,a,b in zip(rows,prior,spans)if not row['spans'] and not b)
            z['delta']['clean_added']=sum(len(b)for row,a,b in zip(rows,prior,spans)if not row['spans'] and not a)
            report[label][name]=z
            if name in ('start','coverage'):
                causes,errors=diagnose(rows,f,preds)
                with (OUT/(label+'-'+name+'.csv')).open('w',newline='',encoding='utf-8-sig') as fp:
                    csv.writer(fp).writerows([['dev_index','fold','error','cause','start','end','length','best_iou',
                                    'refusal','meta','transition','reference_count','prediction_count']]+errors)
                z['errors']=causes
            print(label,name,short(z['total']),z['clean_fp'],z['delta'],flush=True)
            prior=spans
    dump(OUT/'results.json',report)
if __name__=='__main__':
    import sys
    {'freeze':freeze,'score':score}[sys.argv[1]]()
