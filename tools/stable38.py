"""Nested document calibration for fixed, annotation-independent neural channels.
For each evaluation fold even the choice of threshold and geometry is made
from other groups only. No supervised gold readout is allowed as a sensor.
"""
import argparse,time
from tools.scoreboard38 import *
from tools.channels38 import Sweep
from tools.blend38 import get_groups
from tools.anchortest38 import grid_score
from spanver.anchors38 import infer
from spanver.fact38 import checksum

GATES=['document','half','strict','corroborated','union','verify']
CUTS=np.arange(.33,.741,.01).round(5)
PROFILES={
 'primary':(.58,.34,.08,.0),'transfer':(.41,.26,.33,.0),
 'neutral':(.49,.29,.22,.0),'novel':(.26,.24,.50,.0)
}

def variations():
    yield dict(anchor=1.,margin=.0,style='whole',minimum=.0)
    for anchor in (.50,.65,.76,.84,.90,.96):
        for style in ('multi','strong','together','single'):
            for margin,floor in ((.12,.47),(.25,.46),(.38,.54)):
                yield dict(anchor=anchor,margin=margin,style=style,minimum=floor)

def utility(m,extra=False):
    s,t,a,u,v,w=np.moveaxis(rates(m),-1,0)
    def pos(x):return np.maximum(x,0.)
    penalty=1.4*(pos(.5-t)+pos(.5-a))+1.45*(pos(u-.37)+pos(v-.37)+pos(w-.37))
    extra_cost=.34*pos(.55-t)+.21*pos(.65-a)+.32*(pos(u-.33)+pos(v-.33))
    if extra:return 1.10*s+.32*t+.12*a-1.30*(pos(u-.36)+pos(v-.36))
    return s+.22*t+.08*a-penalty-extra_cost

def calibrate(stats,weights):
    # Estimate one common decision, and two fits using a single validation half.
    train,warm,auth,aux=stats
    a,b,c,d=weights
    tr=utility(train)
    known=utility(warm)
    profile=a*tr+b*known+c*utility(auth)
    if d:profile+=d*utility(aux,True)
    robust=.70*profile+.30*np.minimum(tr,known)
    pad=np.pad(robust,[(0,0),(0,0),(2,2)],mode='edge')
    sm=sum(w*pad[:,:,i:i+len(CUTS)]for i,w in enumerate([.09,.21,.40,.21,.09]))
    g,s,j=np.unravel_index(np.argmax(sm),sm.shape)
    return float(sm[g,s,j]),(int(g),int(s),int(j))

def run(tag,challenge=False):
    start=time.monotonic()
    sets=['authored']+(['challenge']if challenge else [])
    worlds,f=get_groups('top-224n',sets,[],True,False)
    train=[np.where(f==j)[0]for j in range(5)]
    probes={k:Sweep(rows,train if k=='train'else halves)for k,(rows,m,z,halves)in worlds.items()}
    shapes=list(variations())
    profiles=PROFILES if not challenge else {
       'primary':(.52,.31,.08,.09),'transfer':(.34,.23,.20,.23),
       'neutral':(.39,.25,.17,.19),'novel':(.22,.21,.31,.26)}
    best={}
    selected_scores={}
    for channel in ('hybrid','evidence','sensitive','facts'):
        cube={k:grid_score(worlds[k][1],worlds[k][2],p,channel,shapes,GATES,CUTS)for k,p in probes.items()}
        train_all=cube['train'].sum(0)
        warm=[*cube['val'],cube['val'].sum(0)]
        auth=cube['authored'].sum(0)
        aux=cube['challenge'].sum(0)if challenge else None
        for fold in range(6):
            fit=train_all-cube['train'][fold]if fold<5 else train_all
            for letter,val in zip('TCM',warm):
                for label,weights in profiles.items():
                    score,idx=calibrate((fit,val,auth,aux),weights)
                    g,s,k=idx
                    spec=dict(heuristic=channel,gate=GATES[g],shape=shapes[s],threshold=float(CUTS[k]))
                    key=label+'/'+letter+'/'+str(fold)
                    obj=dict(objective=score,policy=spec,fit=totals(fit[idx]),validation=totals(val[idx]),authored=totals(auth[idx]))
                    if challenge:obj['challenge']=totals(aux[idx])
                    if key not in best or score>best[key]['objective']:best[key]=obj
                    if fold==5:selected_scores[key+'/'+channel]=obj
        print(tag,channel,round(time.monotonic()-start,1),flush=True)
    selection=dict(tag=tag,profiles=profiles,choices=best,controls=selected_scores,axes=dict(shapes=shapes,gates=GATES,cuts=CUTS.tolist()),
                   source={p:checksum(p)for p in ['tools/stable38.py','tools/anchortest38.py','spanver/anchors38.py']})
    lock=export(REPORT/(tag+'-selection.json'),selection)
    print('locked',lock,flush=True)
    results={}
    for profile in profiles:
        guide={}
        for letter in 'TCM':
            key=profile+'/'+letter+'/'
            cached={}
            for k,(rows,m,z,h)in worlds.items():
                if k=='train':
                    boxes=[None]*len(rows)
                    for ix,idx in enumerate(train):
                        policy=best[key+str(ix)]['policy']
                        all_boxes=infer(m,z,policy)[1]
                        for j in idx:boxes[j]=all_boxes[j]
                    cached[k]=report(rows,boxes,f)
                else:
                    boxes=infer(m,z,best[key+'5']['policy'])[1]
                    cached[k]=report(rows,boxes,domains=False)
                    if k!='val' or letter=='M':
                        assert cached[k]['total']==best[key+'5']['validation'if k=='val'else k]
            print(profile,letter,concise(cached['train']['total']),
              [round(v['total']['span']['f1'],4)for k,v in cached.items()if k!='train'],flush=True)
            guide[letter]=cached
        results[profile]=guide
    export(REPORT/(tag+'.json'),dict(selection=lock,profiles=results))
    print('complete',tag,round(time.monotonic()-start,1),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('tag')
    p.add_argument('--challenge',action='store_true')
    run(**vars(p.parse_args()))
