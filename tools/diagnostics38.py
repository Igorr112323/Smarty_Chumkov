"""Development-only study: adjust no test based on these results.
Unit comparisons ignore answers labelled as entirely erroneous and study
which evidence signals transfer to another training source.
"""
from collections import Counter
import argparse
from tools.worlds38 import groups
from tools.fit38 import targets
from tools.scoreboard38 import *
from spanver.fact38 import checksum
from spanver.mixed38 import unit_map,gate_map
from spanver.grounds38 import within

def description(values,positive):
    p=values[positive];n=values[~positive]
    m=len(p)*len(n)
    if not m:return None
    n=np.sort(n)
    hits=np.searchsorted(n,p,side='left')
    ties=np.searchsorted(n,p,side='right')-hits
    high=int(hits.sum());tie=int(ties.sum())
    return dict(positive=len(p),negative=len(n),mean_positive=float(p.mean()),mean_negative=float(n.mean()),
        ordered=high,tied=tie,inverted=m-high-tie,auc=(2*high+tie)/(2*m))

def main():
    worlds,f=groups([])
    rows,m,z,_=worlds['train']
    x,u=z
    pair,units=targets(rows,m)
    i=m['I']
    domains=np.array([row['domain']for row in rows])
    mask=pair[:,0]>.5
    error=units[:,0]>.5
    any_change=units[:,4]>.5
    unlabelled=(~mask|((pair[:,2]<.91)&(pair[:,4]>.5)))[i]
    areas={'any':mask,'whole':(pair[:,1]>.5),
        'local':error,'unambiguous':error,'adjusted':any_change,'within_answer':error}
    summaries={}
    vocab=set(['guard','semantic','novelty','absent','contradiction','grounded','hybrid','quantity','transfer',
        'content_claim','asserted_fact','asserted_shift','assumption','modifier','asserted','detail_mass','slot_gap',
        'disc_miss','disc_ungrounded','disc_contrast','disc_introduced_view','disc_nonassertion','disc_carried','disc_after_refusal',
        'disc_new_force','disc_introduced_example','slot_risk','slot_missing','lift_adjective','lift_added','lift_reported',
        'grant','detail','connected','asserted','fact_count','unchanged','whole_list','longest','grounding'])
    local={'factor_'+k:v for k,v in unit_map(m,z).items()}
    local.update({k:v for k,v in u.items()if k in vocab})
    fields={'factor_'+k:v for k,v in gate_map(m,z).items()}
    fields.update({k:v for k,v in x.items()if k in vocab})
    for k,v in local.items():
        for group in ('max','min','mean'):fields[group+'_'+k]=within(v,i,group)
    for which,y in areas.items():
        main=which in ('any','whole')
        result={}
        signals=fields if main else local
        for source in ('sberquad','ruscibench'):
            selected=domains==source
            if not main:
                selected=selected[i]
                if which!='local':selected&=unlabelled
                if which=='within_answer':selected&=mask[i]
            result[source]={k:description(v[selected],y[selected])for k,v in signals.items()}
        # Domain-wise min AUC uses a single direction for both sources.
        score={k:[v[k]['auc']for v in result.values()]for k in signals if all(v[k]for v in result.values())}
        prominent=sorted(score,key=lambda k:max(min(score[k]),1.-max(score[k])),reverse=True)[:8]
        print(which,[(k,*[round(a,3)for a in score[k]])for k in prominent[:6]],flush=True)
        summaries[which]=dict(auc=result,consistent=prominent)
    export(REPORT/'transfer-diagnostic.json',dict(data='551 training pairs only, two major sources',
        caution='Signal diagnostics, not predictions. Descriptive in-sample AUC, unit counts vary by filter.',
        auc='(2 ordered + tied)/(2 positive negative)',groups=summaries,script=checksum(__file__)))

if __name__=='__main__':main()
