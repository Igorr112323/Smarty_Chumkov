"""Require evidence for each assertion, including each one covered by the alert."""
import numpy as np
def risk(z,pred,record):
    if z['force'] or not pred:return {}
    l,r,lex,recall,ordered,longest,mismatch,ok,second,masked,changed,top=np.asarray(record,float).T
    active=np.asarray([any(x<=h and y>=a for a,h in pred) for x,y in zip(l,r)])
    if not active.any():active[:]=True
    length=np.sqrt(np.maximum(1.,r+1-l))
    exact=.38*lex+.28*recall+.22*ordered+.12*longest-.18*mismatch
    sem=.65*ok+.35*top
    diff=.5*(ok-changed)+.3*(ok-masked)+.2*(ok-second)
    proof=.46*sem+.32*exact+.22*diff
    def weak(v):
        return .4*v.min()+.3*v[active].min()+.3*np.average(v,weights=length)
    attested=weak(proof)
    near=weak(exact)
    nli=weak(sem)
    certainty=weak(diff)
    relevance=attested+.07*(np.max(changed)<.3)-.08*z['pure']
    guarded=.50*attested+.20*near+.30*(1-z['prior'])
    check=float(np.min(np.minimum(exact,sem)))
    # Convert support to risk. The risk need not be a normalised probability.
    return dict(lexical=1-near,semantic=1-nli,intervention=1-certainty,proof=1-attested,
       relevance=1-relevance,guarded=1-guarded,strict=1-check,whole=1-float(np.min(proof)),
       focus=1-float(np.mean(proof[active])),sufficient=1-weak(.65*ok+.35*(ok-masked)),
       alternative=1-weak(.65*ok+.35*(ok-changed)),literal=1-weak(.5*lex+.5*ordered))
