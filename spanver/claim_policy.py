"""Localize an error only when its evidence contrasts with the rest of the answer."""
from .compact_claims import span
from .protocol_candidates import candidate_spans

def overlap(a,b):
    common = max(0,min(a[1],b[1])-max(a[0],b[0])+1)
    return common/(max(a[1],b[1])-min(a[0],b[0])+1)

def localize(a,parts):
    if len(parts)<2:
        return None,0.
    # Unsupported claims with high support in the rest are plausible local mistakes.
    risks = [min(1.,1-entail+.15*contradict) for l,r,entail,contradict,neutral in parts]
    best = max(range(len(parts)),key=lambda j:risks[j])
    left,right = parts[best][:2]
    contrast = risks[best] - (sum(risks)-risks[best])/(len(parts)-1)
    pool = [(l,r) for l,r,s in candidate_spans(a)]
    if not pool:
        return None,0.
    strength,(lo,hi) = max((overlap((left,right),c),c) for c in pool)
    if strength<.8:
        return None,0.
    return span(lo,hi,risks[best]),contrast

def proposal(a,base,p,policy,claims=()):
    """Return candidate spans and a single answer-level acceptance score."""
    _,small,large = map(float,p)
    gate = small+large
    spans = base
    if policy in ('contrast','contrast_add'):
        best,contrast = localize(a,claims[1:])
        if best and contrast>=.55 and small>=.7*large:
            if spans or policy=='contrast_add':
                spans = [best]
    if policy in ('align','rescue','expand','risk','cost','risk_cost','rescue_cost') and base:
        broad = 2*max(s['end']-s['start']+1 for s in base)>=len(a)
        risk = max(s['risk'] for s in base)
        if policy=='expand' and not broad and large>2.5*small and large>.32:
            spans = [span(0,len(a)-1,large)]
        if policy in ('risk','risk_cost'):
            gate = .76*gate+.24*risk
        if policy in ('align','rescue','rescue_cost'):
            if (small if not broad else large)>(large if not broad else small) and risk>=.8:
                gate += .08
            if policy=='align' and (small if broad else large)>2*(large if broad else small):
                gate -= .085
        if policy in ('cost','risk_cost','rescue_cost'):
            # Error cost is proportional to the number of marked tokens.
            mass = sum(len(a[s['start']:s['end']+1].split()) for s in spans)
            gate -= min(.16,.002*max(0,mass-22))
    if policy in ('recover','recover_cost') and not base and large>.46 and large>2*small and len(a)>=10:
        spans = [span(0,len(a)-1,large)]
        gate = large
    return spans,gate
