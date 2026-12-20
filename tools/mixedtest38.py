"""Calibrate response and statement risks separately, compare to either one alone.

Pooling raw counts across corpora would silently change precision and the
relative importance of long documents. Each calibration source contributes
its own rates. Gold train and source-transfer estimates remain unseen until
the calibration record has been committed to disk.
"""
from __future__ import annotations
import argparse,collections,itertools,json,time
from tools.scoreboard38 import *
from tools.worlds38 import groups
from tools.readtest38 import include,recipes
from tools.channels38 import Sweep
from spanver import mixed38,jury38,fusion38,course38,stage38,council38
from spanver.mixed38 import decode
from spanver.fact38 import checksum

BG=np.arange(.32,.741,.025).round(4)
UG=np.arange(.3375,.79,.025).round(4)
PROFILES={
    'single':{'val':1.},
    'general':{'val':.50,'authored':.12,'challenge':.15,'contrast':.23},
    'equal':{'val':.34,'authored':.15,'challenge':.19,'contrast':.32},
    'claims':{'val':.22,'authored':.15,'challenge':.22,'contrast':.41},
}

def grid(rows,m,z,halves,model):
    sw=Sweep(rows,halves)
    short=model.boundaries(m,z)
    screen=model.gate_map(m,z)
    local=model.unit_map(m,z)
    gates=model.routes(m,z)
    # Store the full response difference for each interval policy. The
    # decision matrix and per-policy differences can be reduced by fold.
    response=np.array([sw.at(b)-sw.clean for b in short.values()],dtype='i4')
    active=np.stack([v[:,None]>=BG[None,:]for v in screen.values()])
    q1=(active[:,None,:,:,None]*response[None,:,:,None,:]).reshape(-1,len(rows),len(BG),17)
    q2=np.array([[sw.at(decode(m,s,t))-sw.clean for t in UG]for s in local.values()],dtype='i4')
    return dict(a=q1,b=q2.transpose(0,2,1,3),switch=gates,halves=halves,zero=sw.clean,
        names=list(itertools.product(screen.keys(),short.keys())),local=list(local))

def scores(world,key):
    base=[]
    sub=[]
    for h in world['halves']:
        p=world['switch'][key][h]
        l=h[~p];r=h[p]
        base.append(world['a'][:,l].sum(axis=1,dtype='i4')+world['zero'][l].sum(axis=0,dtype='i4'))
        sub.append(world['b'][:,r].sum(axis=1,dtype='i4')+world['zero'][r].sum(axis=0,dtype='i4'))
    return np.stack(base),np.stack(sub)

def criterion(p,q):
    # (#response options, #unit options, #response thresholds, #unit thresholds)
    def counter(k):
        return p[:,None,:,None,k]+q[None,:,None,:,k]
    def ratio(a,b):
        return a/np.maximum(b,1).astype('f8')
    def f(j):
        a=2*counter(j);return ratio(a,a+counter(j+1)+counter(j+2))
    def fpr(j):
        fp=counter(j+1);return ratio(fp,fp+counter(j+3))
    def pos(x):return np.maximum(x,0.)
    s,t,a,u,v,w=f(0),f(4),f(8),fpr(4),fpr(8),fpr(12)
    return s+.30*t+.12*a+.40*np.minimum(s,.52)-1.95*(pos(u-.36)+pos(v-.36)+pos(w-.36))-.56*pos(.53-t)-.22*pos(.60-a)

def smooth(x):
    # Small threshold perturbations should not radically change the result.
    out=x.copy()
    for axis in (-1,-2):
        idx=np.arange(x.shape[axis])
        out=.58*out+.21*np.take(out,idx-1,mode='clip',axis=axis)+.21*np.take(out,idx+1,mode='clip',axis=axis)
    return out

def curves(tables,switch):
    count={k:scores(tbl,switch)for k,tbl in tables.items()}
    qualities={}
    for k,(p,q)in count.items():
        a,b=criterion(p[0],q[0]),criterion(p[1],q[1])
        m=criterion(p.sum(axis=0),q.sum(axis=0))
        qualities[k]=(a,b,.68*m+.32*np.minimum(a,b))
    return count,qualities

def choose(forms,screen,qualities,tables):
    chosen={}
    for role,coeff in forms.items():
        values=sum(qualities[k][2]*w for k,w in coeff.items())
        values=smooth(values)
        idx=np.unravel_index(np.argmax(values),values.shape)
        fit=float(values[idx])
        a,b,t,j=idx
        settings={}
        for letter,h in zip('TCM',range(3)):
            if h<2:
                score=sum(w*qualities[k][h][a,b] for k,w in coeff.items())
                tt,jj=np.unravel_index(np.argmax(smooth(score)),score.shape)
            else:tt,jj=t,j
            gate,shape=tables['val']['names'][a]
            name=tables['val']['local'][b]
            opts=dict(response=dict(gate=gate,shape=shape,threshold=float(BG[tt])),
                units=dict(score=name,threshold=float(UG[jj])),switch=screen)
            settings[letter]=opts
        chosen[role]=dict(fitness=fit,index=[int(v)for v in idx],params=settings)
    return chosen

def study(tag,extras,members,spec=None,worlds=None,f=None,engine='mixed',local=None):
    model={'mixed':mixed38,'jury':jury38,'fusion':fusion38,'course':course38,'stage':stage38,'council':council38}[engine]
    start=time.monotonic()
    if worlds is None:worlds,f=groups(extras)
    if members:
        spec=recipes(members)
        if engine in ('stage','council') and not local:raise ValueError('conditional experts required')
        if local:spec['local']=recipes(local)['mix']
        from tools.probeworld38 import extend
        extend(worlds,spec)
        include(worlds,spec)
    tables={k:grid(*worlds[k],model) for k in ['val']+list(extras)}
    forms={}
    profiles=PROFILES
    if 'workshop'in extras:
        profiles={
            'single':{'val':1.},
            'general':{'val':.35,'workshop':.25,'authored':.06,'contrast':.16,'challenge':.18},
            'conservative':{'val':.55,'workshop':.08,'authored':.04,'contrast':.09,'challenge':.24},
            'claims':{'val':.22,'workshop':.25,'authored':.08,'contrast':.27,'challenge':.18},
        }
    if 'notesval' in extras:
        profiles={
            'single':{'val':1.},
            'general':{'val':.38,'workshop':.11,'authored':.05,'contrast':.15,'challenge':.15,'notesval':.16},
            'transfer':{'val':.24,'workshop':.12,'authored':.07,'contrast':.15,'challenge':.18,'notesval':.24},
            'conservative':{'val':.56,'workshop':.05,'authored':.03,'contrast':.08,'challenge':.15,'notesval':.13},
            'manual':{'val':.35,'challenge':.12,'notesval':.21,'manualval':.20,'russianval':.12},
        }
    for key,val in profiles.items():
        denom=sum(val.get(k,0.)for k in tables)
        forms[key]={k:val[k]/denom for k in tables if k in val}
    results={}
    for switch in tables['val']['switch']:
        count,qualities=curves(tables,switch)
        all_params=choose(forms,switch,qualities,tables)
        for name,obj in all_params.items():
            t,u,i,j=obj['index']
            obj['calibration']={k:totals(p[:,t,i].sum(0)+q[:,u,j].sum(0))for k,(p,q)in count.items()}
            results[name+'-'+switch]=obj
        print(tag,switch,round(time.monotonic()-start,1),flush=True)
    selected={r:max([k for k in results if k.startswith(r+'-')],key=lambda k:results[k]['fitness'])for r in forms}
    # Fixed non-adaptive, interpretable controls alongside the winners.
    for control in ('flat','unified','prose','extended','independent','distinct') + (('marked','evidence','conditional','plural','coherent') if engine=='fusion' else ('evidence','conditional','plural','direct','clear','related','length')if engine=='course'else ('context','passage','plural','claims','local','sparse','trigger','agreement','certain') if engine=='stage'else ('context','evidence','local','long','claims','language','style','assertions','selective')if engine=='council'else ()):
        selected['control-'+control]='general-'+control
    trials=sorted(set(selected.values()))
    document=dict(tag=tag,selected=selected,sources=forms,readouts=spec,options=results,engine=engine,model=checksum(model.__file__),
        response_grid=BG.tolist(),claim_grid=UG.tolist(),gates=tables['val']['names'],scores=tables['val']['local'],
        sources_sha={p:checksum(p)for p in ['tools/mixedtest38.py','spanver/mixed38.py','spanver/explain38.py','spanver/statement38.py']})
    lock=export(REPORT/(tag+'-selection.json'),document)
    print('locked',lock,selected,flush=True)
    table={}
    for arm in trials:
        record={}
        for k,(rows,m,z,h)in worlds.items():
            modes={}
            for letter,policy in results[arm]['params'].items():
                if letter!='M' and k!='train':continue
                b=model.infer(m,z,policy)
                stat=report(rows,b,f if k=='train'else None,domains=k in ('train','domain'))
                if k in tables:
                    assert stat['total']==results[arm]['calibration'][k]
                modes[letter]=stat
            record[k]=modes
        print(arm,concise(record['train']['M']['total']),[round(record[k]['M']['total']['span']['f1'],3)for k in worlds if k!='train'],flush=True)
        table[arm]=record
    export(REPORT/(tag+'.json'),dict(tag=tag,selection=lock,selected=selected,results=table))
    print('done',tag,round(time.monotonic()-start,1),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('tag')
    p.add_argument('--extras',nargs='*',choices=['authored','challenge','contrast','workshop','russianval','manualval','notesval'],default=['authored','challenge'])
    p.add_argument('--members',nargs='*',default=[])
    p.add_argument('--local',nargs='*',default=[])
    p.add_argument('--engine',choices=['mixed','jury','fusion','course','stage','council'],default='mixed')
    study(**vars(p.parse_args()))
