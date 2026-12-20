"""Transportable pair and local-claim models, no learned words or origin flags."""
import numpy as np
from .readout38 import apply
from .grounds38 import within
from .statement38 import local,gates,bounded

def new_columns(mat,z):
    """Column order comes from the frozen model, not the current sample."""
    out={k:v for k,v in mat.items()if k not in ('X','U','names','unit_names')}
    for j,(key,which)in enumerate((('X','names'),('U','unit_names'))):
        named={'F_'+k:v for k,v in z[j].items()if not k.startswith(('external-','learned-','hypothesis-'))}
        names=sorted(named)
        out[key]=np.concatenate([mat[key],np.column_stack([named[k]for k in names]).astype('f4')],axis=1)
        out[which]=np.array(list(mat[which])+names)
        assert len(set(out[which]))==out[key].shape[1]
    return out

def predict(mat,z,model):
    return apply(new_columns(mat,z),model)

def hypotheses(mat,z,arms):
    """Combine calibrated decisions with evidence that can transfer to a new topic."""
    i=mat['I']
    n=np.bincount(i)
    x,u=z
    default=local(u,'agree')
    statement=local(u,'relative')
    linguistics=local(u,'language')
    base=gates(mat,z)
    risk=.41*base['strict']+.37*base['attested']+.22*base['half']
    trust=(1.-u['disc_nonassertion'])*(.46+.54*u['grant'])
    # Local fit is trained on true local errors and clean responses. Do not
    # use blanket whole-response positives as independent errors in this arm.
    floor=.1+.42*u['content_claim']+.48*trust
    for name,(pair,unit)in arms.items():
        any_error,whole,share,many,single=pair.T
        hit,cover,independent,dense,overlap=unit.T
        mass=.52*hit+.22*cover+.13*independent+.13*dense
        conditional=bounded(.46*hit+.18*cover+.36*independent)
        suspicious=bounded(.65*mass+.25*overlap+.10*cover)*floor
        unit_risk=bounded(suspicious*1.28)
        high=within(unit_risk,i)
        broad=bounded(.61*any_error+.24*whole+.15*share)
        any_model=bounded(.76*any_error+.24*high)
        overall=.4*broad+.6*any_model
        evidence=.6*base['attested']+.4*base['concrete']
        transfer=bounded(.49*overall+.36*risk+.15*evidence)
        posterior=bounded(.62*overall+.24*risk+.14*high)
        stems={
            'source':broad,
            'neutral':overall,
            'pair':.72*any_error+.28*base['half'],
            'blend':transfer,
            'guard':.40*overall+.25*risk+.35*base['remedy'],
            'gated':.48*overall+.30*base['strict']+.22*base['style'],
            'peaks':posterior,
            'symmetric':.24*overall+.38*base['strict']+.38*base['attested'],
            'universal':.29*overall+.31*base['dual']+.40*risk}
        for k,value in stems.items():x['learned-'+name+'-'+k]=bounded(value)
        for k,value in {'own':unit_risk,'joined':.54*unit_risk+.46*statement,
             'spare':.35*unit_risk+.44*default+.21*linguistics,
             'local':.36*conditional+.5*statement+.14*default}.items():
            u['external-'+name+'-'+k]=bounded(value)
        for k,value in zip(('any','whole','share','many','local'),pair.T):x['hypothesis-'+name+'-'+k]=value
        for k,value in zip(('hit','cover','local','dense','overlap'),unit.T):u['hypothesis-'+name+'-'+k]=value
    return z

def combined(arms,spec):
    return {name:tuple(sum(w*arms[k][j]for k,w in weights.items()) for j in range(2))for name,weights in spec.items()}
