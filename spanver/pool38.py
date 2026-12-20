"""Fuse heterogeneous evidence scores and decide whether to localize a claim.
The calibration table is a fixed distribution from validation only, never
the user's batch. Each response is scored without access to its neighbours.
"""
import numpy as np
from .grounds38 import within,saturate

RANKS=np.linspace(.0,1.,41)


def calibration(reference):
    """Equal weight per validation source regardless of corpus size."""
    table=[]
    for i in range(2):
        item={}
        for name in sorted(reference[0][i]):
            samples=[]
            for record in reference:
                vals=record[i][name]
                samples.extend(np.quantile(vals,(np.arange(400)+.5)/400.).tolist())
            knots=np.quantile(np.array(samples),RANKS)
            xs,start,size=np.unique(knots,return_index=True,return_counts=True)
            item[name]=(xs.tolist(),((start+(size-1)*.5)/40.).tolist())
        table.append(item)
    return table


def normalize(sensors,table,method):
    channels=[]
    for i,z in enumerate(sensors):
        unit={}
        for name,value in z.items():
            if name not in table[i]:continue
            xs,ys=table[i][name]
            ordinal=np.interp(value,xs,ys)
            if method=='rank':
                risk=ordinal
            elif method=='raw':
                risk=value
            elif method=='soft':
                risk=.65*ordinal+.35*value
            elif method=='tail':
                risk=.65*(ordinal**2)+.35*value
            else:raise ValueError('evidence scale')
            unit[name]=risk
        channels.append(unit)
    return channels


def vote(values,mix):
    if not mix or min(mix.values())<0 or sum(mix.values())<=0:raise ValueError('blend')
    return sum(values[name]*w for name,w in mix.items())/sum(mix.values())


def evidence(mat,sensors,table,design):
    v=normalize(sensors,table,design['normalization'])
    whole=vote(v[0],design['pair'])
    local=vote(v[1],design['claim'])
    # Abstentions, evidence-seeking questions and exact repeated passages
    # have a smaller contribution to a factual risk decision.
    z=sensors[1]
    credit=design.get('support',0.)
    if credit:
        local=local*(1.-credit*(1.-z['scale']))
        whole=whole*(1.-credit*.65*(1.-sensors[0]['scale']))
    force=design.get('contradiction',0.)
    if force:
        checks=np.maximum(z['quantity'],z['contradiction'])
        local=np.maximum(local,force*checks*z['scale'])
    I=mat['I']
    high=within(local,I)
    mean=within(local,I,'mean')
    low=within(local,I,'min')
    lengths=np.bincount(I)
    steps=np.r_[0,np.cumsum(lengths)]
    return whole,local,high,low,mean,lengths,steps


def ordering(evidence,gate):
    x,u,peak,low,mean,n,steps=evidence
    if gate=='whole':p=x
    elif gate=='max':p=peak
    elif gate=='joint':
        p=.44*x+.44*peak+.12*mean-.027*np.log2(n)
    elif gate=='union':
        p=np.maximum(.92*x,.22*x+.78*peak-.033*np.log2(n))
    elif gate=='local':
        p=.16*x+.77*peak+.07*mean-.046*np.log2(n)
    elif gate=='stability':
        p=.42*x+.53*peak+.05*low-.052*np.log2(n)
    elif gate=='veto':
        p=np.minimum(.84*x+.16*peak,.26*x+.74*peak-.025*np.log2(n))
    else:raise ValueError(gate)
    return saturate(p)


def decisions(mat,signals,policy):
    x,u,peak,low,mean,n,steps=signals
    geometry=policy['geometry']
    gap=policy.get('gap',0.)
    band=policy.get('band',0.)
    floor=policy.get('floor',0.)
    boxes=[]
    for i,(begin,end)in enumerate(zip(steps,steps[1:])):
        all_text=[tuple(map(int,mat['F'][i]))]
        if n[i]==1 or geometry=='whole':
            boxes.append(all_text)
            continue
        difference=peak[i]-low[i]
        local=u[begin:end]
        k=int(local.argmax())
        strongest=begin+k
        if geometry=='best':
            indexes=[strongest]
        elif geometry=='all':
            indexes=list(range(begin,end))
        else:
            threshold=min(peak[i],max(floor,peak[i]-band))
            indexes=[j for j in range(begin,end)if u[j]>=threshold]
        if geometry in ('auto','single','balanced','contiguous'):
            few=difference<gap
            if geometry=='balanced':
                few=few or (x[i]>.65 and mean[i]>peak[i]-.6*gap)
            if few or (len(indexes)==n[i] and geometry!='auto'):
                boxes.append(all_text)
                continue
            if geometry=='single':
                indexes=[strongest]
        if geometry=='contiguous':
            regions=[]
            for j in indexes:
                if regions and j==regions[-1][1]+1:
                    regions[-1]=(regions[-1][0],j)
                else:regions.append((j,j))
            out=[(int(mat['B'][a,0]),int(mat['B'][b,1]))for a,b in regions]
        else:
            out=[tuple(map(int,mat['B'][j]))for j in indexes]
        boxes.append(out)
    return boxes


def infer(mat,sensors,config,cut=None):
    values=evidence(mat,sensors,config['calibration'],config['design'])
    p=ordering(values,config['gate'])
    boxes=decisions(mat,values,config['policy'])
    cut=config['threshold']if cut is None else cut
    return p,[b if t>=cut else []for t,b in zip(p,boxes)],values[1]
