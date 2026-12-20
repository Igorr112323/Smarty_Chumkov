"""Protocol-certified selection of document or claim-level evidence rules.
All curves evaluated with TP/FP/FN/TN only from development validation.
"""
import argparse,gzip,collections
import numpy as np
from tools.scoreboard38 import *
from tools.compare38 import priority,pool_key,read_scores
from tools.corpus38 import get
from tools.encode38 import load
from spanver.grounds38 import pick,scores,activate
from spanver.fact38 import checksum


def subset(mat,ids):
    ids=np.asarray(ids)
    assert np.array_equal(np.unique(ids),ids)
    pos=np.isin(mat['I'],ids)
    dest={k:mat[k][ids]for k in ('X','F')}
    dest.update({k:mat[k][pos]for k in ('U','B')})
    dest.update(names=mat['names'],unit_names=mat['unit_names'],I=np.searchsorted(ids,mat['I'][pos]))
    return dest


def part_scores(p,mat,ids):
    return {k:(x[ids],u[np.isin(mat['I'],ids)]) for k,(x,u)in p.items()}


class Sweep:
    """Update all threshold statistics in one sort per evidence channel."""
    def __init__(self,rows,halves=None):
        self.rows=rows
        self.obs=[CounterRow(x)for x in rows]
        self.clean=np.array([o.counts([]) for o in self.obs])
        self.base=self.clean.sum(0)
        self.lookup={}
        self.halves=halves
        if halves is not None:
            self.h=np.empty(len(rows),dtype=int)
            for k,ids in enumerate(halves):
                self.h[ids]=k
            self.reference=np.array([self.clean[v].sum(0)for v in halves])

    def count(self,i,b):
        key=i,tuple(b)
        if key not in self.lookup:self.lookup[key]=np.array(self.obs[i].counts(b))
        return self.lookup[key]

    def at(self,regions):
        return np.array([self.count(i,b)if b else self.clean[i]for i,b in enumerate(regions)])

    def curve(self,mat,s,regions,method,grid):
        assert self.halves is not None
        owner=mat['I'] if method in ('local','blend','delta','gain')else np.arange(len(s))
        delta=np.zeros((2,len(grid),17),dtype=np.int64)
        empty=[[]for _ in self.obs]
        current=self.clean.copy()
        cuts=np.searchsorted(grid,s,side='right')-1
        for q in np.argsort(-s,kind='stable'):
            stop=cuts[q]
            if stop<0:break
            i=owner[q]
            b=empty[i]
            b.append(tuple(map(int,regions[q])));b.sort()
            after=self.count(i,b)
            delta[self.h[i],stop]+=after-current[i]
            current[i]=after
        return self.reference[:,None,:]+delta[:,::-1,:].cumsum(axis=1)[:,::-1,:]


def calibrate(curve,grid):
    values=priority(rates(curve))
    # Small, prespecified smoothing window to avoid accidental threshold ties.
    pad=np.pad(values,[(0,0),(1,1)],mode='edge')
    flat=.25*pad[:,:-2]+.50*pad[:,1:-1]+.25*pad[:,2:]
    idx=flat.argmax(1)
    allcuts=curve.sum(0)
    center=int(np.argmin(abs(grid-np.mean(grid[idx]))))
    cross=curve[0,idx[1]]+curve[1,idx[0]]
    score=.7*pool_key(rates(allcuts[idx]))+.3*priority(rates(cross))
    return dict(score=float(score),cuts=grid[idx].tolist(),chosen=float(grid[center]),
        T=totals(allcuts[idx[0]]),C=totals(allcuts[idx[1]]),merged=totals(allcuts[center]),cross=totals(cross))


def getdata(view,groups,models):
    train,val,f,h=data()
    mats={}
    for g in ['gold']+groups:
        rows=train+val if g=='gold' else get(g)
        mat=load(g,[view],rows)
        pred={label:read_scores(tag,g,arms)for label,(tag,arms)in models.items()}
        if g=='gold':
            for name,ix in [('train',np.arange(len(train))),('val',np.arange(len(train),len(rows)))]:
                matrix=subset(mat,ix)
                values=part_scores(pred,mat,ix)
                mats[name]=([rows[i] for i in ix],matrix,scores(matrix,values))
        else:
            mats[g]=(rows,mat,scores(mat,pred))
    return mats,f,h


BASE=['semantic','contradiction','gap','novelty','quantity','phrase','entity','nli',
      'minority','transfer','grounded','scope']
OPTIONS=['whole','max','auto','local','blend','delta','gain']
EXTERNAL=dict(aux=('parallel-full-top-224-3800',dict(linear=.34,extra=.33,rf=.33)),
              paired=('mixture-lex-3800',dict(linear=.4,extra=.6)))


def run(view,groups,external=False,suffix=''):
    name='signals-'+view+('-all'if external else '')+suffix
    models=EXTERNAL if external else {}
    mats,f,h=getdata(view,groups,models)
    val,m,channels=mats['val']
    ctrl=Sweep(val,h)
    grid=np.arange(.01,1.,.01).round(6)
    record={}
    cube={}
    for kind in BASE+list(models):
        trials={}
        for method in OPTIONS:
            s,boxes=pick(m,channels,kind,method)
            curve=ctrl.curve(m,s,boxes,method,grid)
            cube[kind+'_'+method]=curve
            trials[method]=calibrate(curve,grid)
        record[kind]=dict(trials=trials,winner=max(trials,key=lambda j:trials[j]['score']))
    np.savez_compressed(ROOT/(name+'.npz'),grid=grid,**cube)
    best=max(record,key=lambda k:record[k]['trials'][record[k]['winner']]['score'])
    config=dict(view=view,external=models,selection=record,pick=best,
        source={p:checksum(p)for p in (__file__ if not Path(__file__).is_absolute()else 'tools/channels38.py','spanver/grounds38.py')})
    lock=export(REPORT/(name+'-selection.json'),config)
    print('lock',lock,best,flush=True)
    results={}
    for kind,row in record.items():
        method=row['winner']
        rule=row['trials'][method]
        summary={}
        for k,(rows,mat,cc)in mats.items():
            cuts=rule['cuts']+[rule['chosen']]if k=='train' else [rule['chosen']]
            values={}
            for j,cut in enumerate(cuts):
                boxes=activate(mat,cc,kind,method,cut)
                measure=report(rows,boxes,f if k=='train'else None,domains=k=='train')
                if k=='val':assert measure['total']==rule['merged']
                values['TCM'[j]if len(cuts)>1 else 'M']=measure
            summary[k]=values
        results[kind]=summary
        print(kind,method,rule['cuts'],concise(summary['train']['M']['total']),[round(summary[k]['M']['total']['span']['f1'],3)for k in ['val']+groups],flush=True)
    export(REPORT/(name+'.json'),dict(selection=lock,results=results,pick=best))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--view',default='top-224')
    p.add_argument('--groups',nargs='*',default=['authored','challenge'])
    p.add_argument('--external',action='store_true')
    p.add_argument('--suffix',default='')
    run(**vars(p.parse_args()))
