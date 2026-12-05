"""Empirical monotone span correctness, scoped to the fresh lexical default.

The file is fitted on frozen train/val predictions with protocol IoU matching.
It is NOT ai_share calibration or an accepted transformer's probability model.
"""
from bisect import bisect_right
import json
from pathlib import Path

_CONFIG = None


def fit(observations, prior_precision):
    """PAVA over equal-risk groups; one total train-derived prior observation.

    The tiny global mixture avoids an unjustified exact probability zero/one
    from a small validation bin. No calibration point is hand-written.
    """
    if not observations or not 0 < prior_precision < 1:
        raise ValueError('calibration needs observed val spans and a nondegenerate train precision')
    grouped={}
    for risk,correct in observations:
        total,hits=grouped.get(float(risk),(0,0))
        grouped[float(risk)]=(total+1,hits+int(correct))
    blocks=[]
    for risk,(total,correct) in sorted(grouped.items()):
        blocks.append({'risk_min':risk,'risk_max':risk,'total':total,'correct':correct})
        while len(blocks)>1 and blocks[-2]['correct']*blocks[-1]['total'] > blocks[-1]['correct']*blocks[-2]['total']:
            right,left=blocks.pop(),blocks.pop()
            blocks.append({'risk_min':left['risk_min'],'risk_max':right['risk_max'],
                           'total':left['total']+right['total'],'correct':left['correct']+right['correct']})
    n=len(observations)
    for block in blocks:
        block['empirical_precision']=block['correct']/block['total']
        block['confidence']=(n*block['empirical_precision']+prior_precision)/(n+1)
    return {'schema':'span-confidence-v1','scope':'fresh lexical default; not model/ai_share',
            'fit_split':'val','prior_split':'train','prior_precision':prior_precision,
            'total_prior_observations':1,'val_observations':n,'blocks':blocks}


def config():
    global _CONFIG
    if _CONFIG is None:
        from .multispan import lexical_config
        joint=lexical_config()
        _CONFIG=joint['span_calibration'] if joint is not None else json.loads(Path(__file__).with_name('span_confidence.json').read_text(encoding='utf-8'))
    return _CONFIG


def probability(risk, payload=None):
    payload=config()if payload is None else payload
    blocks=payload['blocks']
    index=max(0,bisect_right([b['risk_min']for b in blocks],risk)-1)
    return round(blocks[index]['confidence'],4)


def apply(spans):
    return [dict(span,confidence=probability(span['risk']))for span in spans]
