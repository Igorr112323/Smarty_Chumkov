"""Fixed inference paths shared by calibration, external scoring and deployment."""
from . import fresh_ranker as fr, precision, multispan
from .claim_policy import proposal
from .compact_claims import span

def raw_table(a,d,reference):
    return precision.annotate(fr.score_candidates(a,d,reference),a,d,precision.config())

def vote(a,d,table,models):
    votes, probabilities = [], []
    for model in models:
        items = [dict(r,risk=fr.predict_candidate(model['candidate'],r['vector'])) for r in table['rows']]
        probabilities.append(fr.logistic(fr.pair_features(items,a,d),model['pair'],len(fr.PAIR_FEATURE_NAMES)))
        votes.append([r['risk'] for r in items])
    return probabilities, votes

def blend(a,table,prob,votes):
    rows = [dict(r,risk=sum(x)/len(x)) for r,x in zip(table['rows'],zip(*votes),strict=True)]
    updated = dict(table,rows=rows,gate_probability=sum(prob)/len(prob))
    return multispan.with_units(precision.filter_annotated(updated,precision.config()),a)

def decide(a,t,p,method):
    policy = multispan.lexical_config()['policy']
    base = multispan.decode(t,policy)
    if method in ('prior','balanced','wide','wide_cost','both'):
        _,small,large = map(float,p)
        active = small+large
        if not base and method in ('wide','both') and large>=.46 and large>2*small and len(a)>=10:
            return [span(0,len(a)-1,large)],large
        if not base:
            return [],0.
        s = base[0]
        broad = 2*(s['end']-s['start']+1)>=len(a)
        if len(base)==1 and not broad and large>small and (large>.24 or method=='prior'):
            supported = any(r['start']==0 and r['end']==len(a)-1 and r['risk']>.2 for r in t['rows'])
            if supported or method in ('prior','both'):
                base = [span(0,len(a)-1,large)]
                broad = True
        gate = active
        if method in ('balanced','both'):
            gate = .65*active+.21*max(x['risk'] for x in base)+.14*(large if broad else small)
        if method=='wide_cost':
            gate -= .12*max(0.,min(1.,(len(a.split())-30)/60)) if broad else 0.
        return base,gate
    return proposal(a,base,p,method)
