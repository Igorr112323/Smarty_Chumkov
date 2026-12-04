"""Val-only per-type threshold + positive margin selection, frozen evaluator.

Exhaustive joint search over the eligible types' observed score breakpoints.
Rare/one-class types retain the previously val-selected pooled cut.
No semantic fixture (acceptance OR dev) or held labels are read here.
"""
import argparse
import itertools
import math
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import ranker, precision, boundaries
from spanver.evaluate import metrics, confusion, FORMULAS
from tools.protocol_common import provenance, sha256, write_json
from tools.training_registry import load_registry
from tools.sweep_detector import LEVELS, compact

FAMILIES = ('number', 'entity', 'unsupported_addition', 'contradiction', 'scope')
MIN_TYPE_OBSERVATIONS = 10
MARGINS = (.01, .025, .05)


def decoded(pair, table, thresholds, margin):
    decoder, boundary = ranker.decoder_config(), boundaries.config()
    spans = ranker.decode_candidates(table, threshold=0.0, gate=decoder['gate'],
                                     type_thresholds=thresholds, margin=margin,
                                     max_spans=boundary['max_spans'], nms_iou=.1)
    return boundaries.apply(spans, pair['model_output'], **{k:boundary[k] for k in ('snap_mode','merge_gap_tokens','min_tokens')})


def counts(report):
    return tuple(report[level][k] or 0 for level in LEVELS for k in ('tp','fp','fn','tn'))


def raw_from_counts(values):
    result={}
    for i,level in enumerate(LEVELS):
        tp,fp,fn,tn=values[i*4:i*4+4]
        result[level]=confusion(tp,fp,fn,None if level=='span_level' else tn)
    return result


def objective(raw):
    return (raw['span_level']['f1'],raw['token_level']['f1'],raw['pair_existence']['f1'],
            -raw['token_level']['fpr'],-raw['pair_existence']['fpr'])


def select(val, tables, *, margins=MARGINS):
    boundary=boundaries.config()
    if boundary['max_spans'] != 1:
        raise ValueError('cached per-type selector requires the committed max_spans=1; no protocol change')
    prior=ranker.decoder_config()['threshold']
    pairs=[]
    observations={f:[] for f in FAMILIES}
    for pair in val:
        table=tables[pair['pair_id']]
        tops={}
        if table['gate_probability'] >= ranker.decoder_config()['gate']:
            for order,row in enumerate(sorted(table['rows'],key=lambda r:(-r['risk'],r['start']))):
                tops.setdefault(row['precision_type'],(order,row))
        empty=counts(metrics([pair],lambda _:[]))
        variants={}
        for family,(order,row) in tops.items():
            isolated=dict(table,rows=[row])
            spans=decoded(pair,isolated,{f:0.0 for f in FAMILIES},0.0)
            report=metrics([pair],lambda _:spans)
            variants[family]=(row['risk'],order,counts(report))
            observations[family].append((row['risk'],int(report['span_level']['tp'] > 0)))
        pairs.append((empty,variants))
    eligible={f:len(observations[f])>=MIN_TYPE_OBSERVATIONS and len({y for _,y in observations[f]})==2 for f in FAMILIES}
    import numpy as np  # training-only dependency; never imported by the product
    learnable=[f for f in FAMILIES if eligible[f]]
    score=np.full((len(pairs),len(FAMILIES)), -np.inf)
    order=np.full((len(pairs),len(FAMILIES)), 1_000_000, dtype=np.int32)
    matrices=np.empty((len(pairs),len(FAMILIES)+1,16),dtype=np.int32)
    for i,(empty,variants) in enumerate(pairs):
        matrices[i,:,:]=empty
        for j,f in enumerate(FAMILIES):
            if f in variants:
                score[i,j],order[i,j],matrices[i,j,:]=variants[f]
    indices=np.arange(len(pairs))[None,:]
    curve=[]
    best=None
    total_points=0
    for margin in margins:
        prior_base=prior-margin
        # Offset and base are not statistically separately identifiable on a
        # finite score grid. Store the positive margin explicitly; do not claim
        # it caused a separate validation gain or is a precision guarantee.
        grids={f:sorted({0.0,1.0}|{max(0.0,math.nextafter(risk-margin,-math.inf))for risk,_ in observations[f]}) for f in learnable}
        points=math.prod(len(grids[f])for f in learnable)
        total_points+=points
        product=iter(itertools.product(*(grids[f]for f in learnable)))
        margin_best=None
        while True:
            block=list(itertools.islice(product,512))
            if not block:
                break
            cuts=np.full((len(block),len(FAMILIES)),prior_base)
            for j,f in enumerate(learnable):
                cuts[:,FAMILIES.index(f)]=[row[j]for row in block]
            passes=score[None,:,:] >= cuts[:,None,:]+margin
            ranked=np.where(passes,order[None,:,:],1_000_000)
            chosen=ranked.argmin(axis=2)
            chosen[~passes.any(axis=2)]=len(FAMILIES)
            summed=matrices[indices,chosen,:].sum(axis=1)
            raw=summed.reshape(len(block),len(LEVELS),4)
            tp,fp,fn,tn=(raw[:,:,i]for i in range(4))
            f1=np.divide(2*tp,2*tp+fp+fn,out=np.zeros_like(tp,dtype=float),where=(2*tp+fp+fn)!=0)
            fpr=np.divide(fp,fp+tn,out=np.zeros_like(fp,dtype=float),where=(fp+tn)!=0)
            feasible=np.flatnonzero(fpr[:,1]<=.35)
            if not len(feasible):
                continue
            sums=cuts.sum(axis=1)
            ranked_cells=np.lexsort((sums[feasible],-fpr[feasible,2],-fpr[feasible,1],f1[feasible,2],f1[feasible,1],f1[feasible,0]))
            i=int(feasible[ranked_cells[-1]])
            thresholds={f:float(cuts[i,j])for j,f in enumerate(FAMILIES)}
            report=raw_from_counts(tuple(int(x)for x in summed[i]))
            key=objective(report)+(float(sums[i]),margin)
            cell={'margin':margin,'thresholds':thresholds,'effective_cuts':{f:thresholds[f]+margin for f in FAMILIES},'raw':compact(report)}
            if margin_best is None or key>margin_best[0]:
                margin_best=(key,cell)
            if best is None or key>best[0]:
                best=(key,cell)
        curve.append({'margin':margin,'joint_points':points,'best':margin_best[1]if margin_best else None})
    curve.append({'total_joint_points':total_points})
    if best is None:
        raise ValueError('no per-type operating point satisfies tokenFPR<=.35')
    selected=best[1]
    recheck=metrics(val,lambda p:decoded(p,tables[p['pair_id']],selected['thresholds'],selected['margin']))
    if compact(recheck)!=selected['raw']:
        raise ValueError('cached confusions differ from the unchanged full frozen evaluator')
    return selected,recheck,curve,{f:{'n':len(observations[f]),'correct':sum(y for _,y in observations[f]),'learned':eligible[f]}for f in FAMILIES}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registry',default='out/data')
    parser.add_argument('--out',default='out/metrics/types')
    parser.add_argument('--write-config')
    parser.add_argument('--verify-config')
    args=parser.parse_args(argv)
    _,val,data=load_registry(args.registry,with_provenance=True)
    tables={p['pair_id']:precision.apply(ranker.score_candidates(p['model_output'],p['document_text']),p['model_output'],p['document_text'])for p in val}
    chosen,result,curve,observations=select(val,tables)
    payload={'schema':'per-type-thresholds-v1','selection_split':'val','training_data_sha256':data['training_data_sha256'],
             'ranker_sha256':sha256(ROOT/'spanver/ranker_weights.json'),'precision_sha256':sha256(ROOT/'spanver/precision_config.json'),
             'parameters':{k:chosen[k]for k in ('thresholds','margin')}}
    if args.write_config:
        write_json(args.write_config,payload)
    verified=json.loads(Path(args.verify_config).read_text())==payload if args.verify_config else None
    report={'provenance':provenance(),'python':sys.version,'formulas':FORMULAS,'selection':'val max SpanF1 under tokenFPR<=.35; exhaustive joint eligible-type score-breakpoint grid; no semantic/held',
            'minimum_type_observations':MIN_TYPE_OBSERVATIONS,'one_class_fallback':'previous val-selected pooled effective cut, not an unsupported rare-type estimate',
            'observations':observations,'chosen':payload,'val':result,'margin_summaries':curve,'committed_config_verified':verified,'all_pass':verified is not False}
    write_json(Path(args.out)/'type-threshold-selection.json',report)
    print(json.dumps({'chosen':payload,'observations':observations,'span':result['span_level'],'token':result['token_level'],'verified':verified},ensure_ascii=False,indent=2))
    return int(verified is False)


if __name__=='__main__':
    raise SystemExit(main())
