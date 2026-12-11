"""Post-selection model runtime checks and recall analysis; never tunes a model.

Semantic fixtures are read ONLY in this evaluator, after trainer subprocesses
have finished. Frozen protocol counters and matching are imported unchanged.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from spanver import ensemble, precision, ranker
from spanver.evaluate import metrics, match_spans, iou, FORMULAS
from tools.training_registry import load_registry
from tools.protocol_common import provenance, sha256, write_json
from tools.sweep_detector import compact


def semantic(predictor, path):
    cases=json.loads(path.read_text())['cases']
    outcomes=[];pairs=[];predictions={}
    for c in cases:
        predicted=predictor(c['answer'],c['document'])['spans'];gold=c['oracle_spans']
        tp,_,_=match_spans(predicted,gold)
        pid=str(c['id']);predictions[pid]=predicted
        pairs.append({'pair_id':pid,'model_output':c['answer'],'document_text':c['document'],'spans':gold})
        outcomes.append({'id':c['id'],'name':c.get('name',c.get('family')),'passed':tp==len(gold)==len(predicted),
                         'gold':len(gold),'predicted':len(predicted),'matched':tp})
    clean=[r for r in outcomes if not r['gold']];errors=[r for r in outcomes if r['gold']]
    return {'passed':sum(r['passed'] for r in outcomes),'total':len(cases),
            'clean_passed':sum(r['passed']for r in clean),'clean_total':len(clean),
            'errors_caught':sum(r['passed']for r in errors),'error_total':len(errors),
            'fixture_sha256':sha256(path),'raw':metrics(pairs,lambda p:predictions[p['pair_id']]),'cases':outcomes}


def recall(val, predictions):
    totals=Counter();types={};details=[]
    for p in val:
        raw=ranker.score_candidates(p['model_output'],p['document_text'])
        filtered=precision.apply(raw,p['model_output'],p['document_text'])
        _,used,_=match_spans(predictions[p['pair_id']],p.get('spans',[]))
        for i,g in enumerate(p.get('spans',[])):
            family=g.get('type',g.get('label','unspecified'))
            reached=any(iou(r['start'],r['end'],g['start'],g['end'])>=.5 for r in raw['rows'])
            survives=any(iou(r['start'],r['end'],g['start'],g['end'])>=.5 for r in filtered['rows'])
            stage='matched' if i in used else 'no_candidate' if not reached else 'filtered' if not survives else 'score_gate_or_selection'
            totals[stage]+=1;types.setdefault(family,Counter())[stage]+=1
            if i not in used:
                details.append({'pair_id':p['pair_id'],'type':family,'start':g['start'],'end':g['end'],'stage':stage,
                                'best_candidate_iou':max((iou(r['start'],r['end'],g['start'],g['end']) for r in raw['rows']),default=0.)})
    return {'provenance':provenance(),'scope':'val diagnostic only; no candidate generator changes in this session',
            'total_gold':sum(totals.values()),'stages':dict(totals),'by_gold_type':{k:dict(v)for k,v in types.items()},'unmatched':details}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registry',default='out/data');parser.add_argument('--weights',default='models/rubert-tiny2')
    parser.add_argument('--head',default=str(ensemble.DEFAULT_HEAD));parser.add_argument('--out',default='out/model-eval')
    args=parser.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('SPANVER_ACCEPTANCE'):
        parser.error('quality/control evaluation is CI-only, never local/held context')
    _,val,data=load_registry(args.registry,with_provenance=True)
    predictor=ensemble.Predictor(args.weights,args.head)
    predictions={p['pair_id']:predictor(p['model_output'],p['document_text'])['spans'] for p in val}
    val_raw=metrics(val,lambda p:predictions[p['pair_id']])
    head_training=Path(args.head).with_name('model-head-training.json')
    matches=None
    if head_training.is_file():
        expected=json.loads(head_training.read_text())['val']
        matches=compact(val_raw)==compact(expected)
        if not matches:raise ValueError('actual model runtime differs from fitted selection metrics')
    if matches is None:
        evidence=json.loads((ROOT/'data/model_head_evidence.json').read_text())
        if evidence['head_sha256']!=sha256(args.head):raise ValueError('bundled head differs from measured CI evidence')
        matches=compact(val_raw)==compact(evidence['val'])
        if not matches:raise ValueError('bundled head actual runtime differs from measured CI selection')
    # Blind control is aggregate-only; never expose case identities for a
    # follow-up policy selection. All head/config bytes must already be frozen.
    acceptance={k:v for k,v in semantic(predictor,ROOT/'tests/fixtures/semantic_acceptance.json').items()if k!='cases'}
    multi=semantic(predictor,ROOT/'tests/fixtures/multierror_dev_v3.json')
    dev=semantic(predictor,ROOT/'tests/fixtures/semantic_dev_v1.json')
    checks={'clean8':acceptance['clean_passed']==8,'errors_at_least22':acceptance['errors_caught']>=22,
            'actual_runtime_matches_selection':matches is not False,'model_nonzero_weight':0.<predictor.head['policy']['alpha']<1.}
    report={'provenance':provenance(),'scope':'model/ensemble development; not held acceptance','protocol_version':'1.0.0','formulas':FORMULAS,
            **data,'head_sha256':sha256(args.head),'weights_sha256':predictor.bundle['sha'],
            'feature_schema_version':predictor.head['feature_schema_version'],'policy':predictor.head['policy'],
            'val':val_raw,'semantic':acceptance,'semantic_dev':dev,'multierror_dev':multi,'checks':checks,'all_pass':all(checks.values()),
            'session_targets':{'span_f1_ge_047':val_raw['span_level']['f1']>=.47,'token_fpr_le_035':val_raw['token_level']['fpr']<=.35,
                               'semantic32':acceptance['passed']==32,'multierror_dev20':multi['passed']==20}}
    write_json(Path(args.out)/'model-eval-report.json',report)
    write_json(Path(args.out)/'recall-analysis.json',recall(val,predictions))
    print(json.dumps({'val':compact(val_raw),'semantic':{k:v for k,v in acceptance.items()if k not in ('cases','raw')},'checks':checks},indent=2),flush=True)
    return int(not report['all_pass'])


if __name__=='__main__':raise SystemExit(main())
