"""Fit/reproduce monotone span precision on frozen train/val, never semantic/held."""
import argparse
import json
import platform
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from spanver import ranker, precision, span_confidence, multispan
from spanver.evaluate import match_spans, metrics, FORMULAS
from tools.protocol_common import provenance, sha256, write_json
from tools.training_registry import load_registry
from tools.tune_type_thresholds import decoded
from tools.sweep_detector import compact


def observe(pairs, parameters):
    observations=[]
    results={}
    for pair in pairs:
        table=precision.apply(ranker.score_candidates(pair['model_output'],pair['document_text']),pair['model_output'],pair['document_text'])
        if parameters.get('decoder'):
            spans=multispan.decode(multispan.with_units(table,pair['model_output']),parameters)
        else:
            spans=decoded(pair,table,parameters['thresholds'],parameters['margin'])
        results[pair['pair_id']]=spans
        previous=0
        # Prefix deltas identify the matched prediction without copying or
        # changing the frozen, prediction-order greedy matcher.
        for i,span in enumerate(spans):
            matched,_,_=match_spans(spans[:i+1],pair.get('spans',[]))
            observations.append((span['risk'],int(matched>previous)))
            previous=matched
    report=metrics(pairs,lambda p:results[p['pair_id']])
    if sum(y for _,y in observations)!=report['span_level']['tp']:
        raise ValueError('calibration observations disagree with frozen evaluator')
    return observations,report


def brier(observations, payload=None):
    return sum(((risk if payload is None else span_confidence.probability(risk,payload))-correct)**2 for risk,correct in observations)/len(observations)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registry',default='out/data')
    parser.add_argument('--threshold-config',default='spanver/type_thresholds.json')
    parser.add_argument('--joint-decoder',action='store_true',help='Reproduce the ACTIVE joint decoder confidence, not the historical max1 control')
    parser.add_argument('--out',default='out/metrics/span-confidence')
    parser.add_argument('--write-config')
    parser.add_argument('--verify-config')
    args=parser.parse_args(argv)
    train,val,data=load_registry(args.registry,with_provenance=True)
    joint=multispan.lexical_config() if args.joint_decoder else None
    if args.joint_decoder and joint is None:
        parser.error('--joint-decoder requires the delivered multispan_config.json')
    parameters=joint['policy'] if joint else json.loads(Path(args.threshold_config).read_text())['parameters']
    train_obs,train_metrics=observe(train,parameters)
    val_obs,val_metrics=observe(val,parameters)
    prior=min(1.-1e-12,max(1e-12,sum(y for _,y in train_obs)/max(1,len(train_obs))))
    payload=span_confidence.fit(val_obs,prior)
    if not joint:
        payload.update(training_data_sha256=data['training_data_sha256'],
                       ranker_sha256=sha256(ROOT/'spanver/ranker_weights.json'),
                       precision_sha256=sha256(ROOT/'spanver/precision_config.json'),
                       type_thresholds_sha256=sha256(args.threshold_config))
    if args.write_config:
        write_json(args.write_config,payload)
    verified=None
    if args.verify_config:
        expected=json.loads(Path(args.verify_config).read_text())
        verified=(expected==joint and expected['span_calibration']==payload) if joint else expected==payload
    probe=[span_confidence.probability(i/10000,payload)for i in range(10001)]
    monotonic=all(a<=b for a,b in zip(probe,probe[1:]))
    high_nonzero=all(value>0 for value in probe[7000:])
    loo=[]
    for i,(risk,y) in enumerate(val_obs):
        without=span_confidence.fit(val_obs[:i]+val_obs[i+1:],prior)
        loo.append((span_confidence.probability(risk,without)-y)**2)
    runtime_matches=True
    runtime_results={}
    for pair in val:
        actual=ranker.select_spans(pair['model_output'],pair['document_text'])
        runtime_results[pair['pair_id']]=actual
        for span in actual:
            if span['confidence']!=span_confidence.probability(span['risk'],payload):
                runtime_matches=False
    runtime_matches = runtime_matches and compact(metrics(val,lambda p:runtime_results[p['pair_id']])) == compact(val_metrics)
    report={'provenance':provenance(),'runtime_matches':runtime_matches,'python':sys.version,'platform':platform.platform(),'formulas':FORMULAS,'scope':'development span-confidence only; not ai_share/head; raw risks/coordinates unchanged',
            'decoder_policy':parameters if joint else 'historical max1/type-cut control',
            'joint_decoder_active':bool(joint),
            'method':'val PAVA + one total train-precision prior observation spread over val sample; step extrapolation to nearest observed end block',
            'conditional_loo_note':'calibration-only LOO, operating-point selection is not nested; not held/generalization acceptance',
            'monotonic':monotonic,'high_risk_nonzero':high_nonzero,'committed_config_verified':verified,
            'train':train_metrics,'val':val_metrics,'calibration':payload,
            'brier':{'train_raw':brier(train_obs),'train_calibrated':brier(train_obs,payload),
                     'val_raw':brier(val_obs),'val_calibrated_in_sample':brier(val_obs,payload),'val_conditional_loo':sum(loo)/len(loo)},
            'all_pass':bool(monotonic and high_nonzero and runtime_matches and verified is not False)}
    write_json(Path(args.out)/'span-calibration.json',report)
    print(json.dumps({'monotonic':monotonic,'high_risk_nonzero':high_nonzero,'verified':verified,'bins':len(payload['blocks']),'brier':report['brier']},indent=2))
    return int(not report['all_pass'])


if __name__=='__main__':
    raise SystemExit(main())
