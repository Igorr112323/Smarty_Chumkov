"""Answer-level suppression based on pairwise rankings and local class density."""
import numpy as np

METHODS=('uniform','tail','weighted','views','nearest','density','local','joint','protect')

def risk(z,pred,signals):
    if not pred or z['force']:return {}
    assert len(signals)==10 and all(0<=s<=1 for s in signals)
    baseline,tail,hard,a,b,c,first,several,density,frac=signals
    views=(a+b+c)/3
    local=.25*(first+several+density+frac)
    ranking=.35*hard+.30*tail+.35*views
    return dict(uniform=baseline,tail=tail,weighted=hard,views=views,nearest=several,density=density,
                local=local,joint=.60*ranking+.40*local,protect=max(ranking,local,baseline))
