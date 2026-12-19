"""Independent frozen deep probe for whole-answer suppression."""
import numpy as np

METHODS=('attend','align','deep','mixed','hard','forest','inside','mass','supported','unanimous')

def risk(z,pred,signals):
    if not pred or z['force']:return {}
    heads,lr,token=signals
    vote=np.asarray(heads)
    assert vote.shape==(7,2) and np.isfinite(vote).all()
    token=np.asarray(token);lr=np.asarray(lr)
    assert len(lr)==len(token)>0 and np.isfinite(token).all()
    selected=np.zeros(len(token),bool)
    for start,end in pred:
        selected|=(lr[:,0]<=end)&(lr[:,1]>start)
    if not np.any(selected):return {}
    relevant=token[selected]
    local=.65*relevant.mean()+.35*np.quantile(relevant,.85)
    global_risk=.5*token.mean()+.5*np.quantile(token,.9)
    p=vote[:,0];size=vote[:,1]
    deep=.5*(p[2]+p[3])
    mixed=.25*deep+.2*p[0]+.15*p[1]+.1*p[4]+.15*p[5]+.15*p[6]
    support=.55*mixed+.30*local+.15*global_risk
    return dict(attend=p[0],align=p[1],deep=deep,mixed=mixed,hard=p[5],forest=p[6],
                inside=local,mass=.6*size.mean()+.4*global_risk,supported=support,
                unanimous=max(mixed,local,p[5],p[6],global_risk))
