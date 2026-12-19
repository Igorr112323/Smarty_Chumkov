"""Explicit user-authorized diagnosis of the TWO frozen misses; never selection.

This file is not imported by trainers/selectors. It may read the named blind
cases only to explain the already-frozen baseline, BEFORE a class-wide fix.
"""
import argparse
import json
import os
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import ensemble, fast_features, multispan, precision
from spanver.evaluate import iou, match_spans, metrics
from tools.protocol_common import provenance, sha256, write_json

IDS = {10, 27}


def trace(case, raw, scored, policy):
    gold = case['oracle_spans']; answer = case['answer']
    predicted = ensemble.decode(scored, policy)
    tp, used, _ = match_spans(predicted, gold)
    rows = []
    kept = {(r['start'], r['end']): r for r in scored['rows']}
    eligible = []
    for r in raw['rows']:
        key = (r['start'], r['end']); item = kept.get(key)
        row = {'start': key[0], 'end': key[1], 'text': answer[key[0]:key[1]+1],
               'raw_risk': r['risk'], 'gold_ious': [iou(*key, g['start'], g['end']) for g in gold],
               'precision_survived': item is not None, 'selected': any((s['start'],s['end']) == key for s in predicted)}
        if item:
            cut = policy['thresholds'][item['precision_type']] + policy['margin']
            allowed = multispan.evidence_allowed(item, policy)
            row.update(risk=item['risk'], lexical_risk=item.get('lexical_risk'), model_risk=item.get('model_risk'),
                       candidate_type=item['precision_type'], type_threshold=policy['thresholds'][item['precision_type']],
                       margin=policy['margin'], effective_cut=cut, above_cut=item['risk'] >= cut,
                       decoder_evidence_allowed=allowed, unit_aligned=key in scored['atomic_spans'],
                       evidence=item.get('precision_evidence'))
            if allowed and item['risk'] >= cut: eligible.append(item)
        rows.append(row)
    primary = max(eligible, key=lambda r: (r['risk']*(r['end']-r['start']+1)**policy['primary_length_power'], r['risk'], -r['start'], -r['end'])) if eligible else None
    stages = []
    for index, g in enumerate(gold):
        raw_match = [r for r in rows if r['gold_ious'][index] >= .5]
        surviving = [r for r in raw_match if r['precision_survived']]
        allowed = [r for r in surviving if r['decoder_evidence_allowed']]
        strong = [r for r in allowed if r['above_cut']]
        stage = ('matched' if index in used else 'generation' if not raw_match else 'precision_filter' if not surviving
                 else 'pair_gate' if scored['gate_probability'] < policy['gate'] else 'decoder_evidence' if not allowed
                 else 'per_type_cut' if not strong else 'decoder_selection')
        stages.append({'gold_index': index, 'gold': g, 'stage': stage, 'raw_reachable': bool(raw_match),
                       'eligible_candidates': len(strong), 'best_raw_iou': max((r['gold_ious'][index] for r in rows), default=0.)})
    pair = {'pair_id': str(case['id']), 'model_output': answer, 'document_text': case['document'], 'spans': gold}
    return {'id': case['id'], 'name': case['name'], 'answer': answer, 'document': case['document'],
            'policy': policy, 'pair_gate_probability': scored['gate_probability'],
            'primary': {k:primary[k] for k in ('start','end','risk','precision_type')} if primary else None,
            'predictions': predicted, 'matched': tp, 'gold_count': len(gold), 'stages': stages, 'candidates': rows,
            'prediction_gold_iou_matrix': [[iou(s['start'],s['end'],g['start'],g['end']) for g in gold] for s in predicted],
            'raw_metrics': metrics([pair], lambda _:predicted)}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--weights', default='models/rubert-tiny2'); p.add_argument('--out', default='out/multierror-diagnosis')
    a = p.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('SPANVER_ACCEPTANCE'):
        p.error('named baseline diagnosis is CI-only, never held context')
    predictor = ensemble.Predictor(a.weights)
    if sha256(ensemble.DEFAULT_HEAD) != 'a3d67752906efac00914c67ea4e6ac4882aea5970f46e26dacd39370ddce76fe':
        raise ValueError('named diagnosis requires the frozen pre-fix head')
    fixture = ROOT/'tests/fixtures/semantic_acceptance.json'
    cases = [c for c in json.loads(fixture.read_text())['cases'] if c['id'] in IDS]
    result = {'provenance': provenance(), 'scope': 'User-authorized TWO frozen baseline misses; diagnostic only, NEVER selection input',
              'head_sha256': sha256(ensemble.DEFAULT_HEAD), 'weights_sha256': predictor.bundle['sha'],
              'fixture_sha256': sha256(fixture), 'cases': []}
    for case in cases:
        table, _ = fast_features.feature_table(predictor.bundle, case['answer'], case['document'])
        scored = multispan.with_units(precision.apply(ensemble.score_table(table, predictor.head, predictor.head['policy']['alpha']), case['answer'], case['document']), case['answer'])
        result['cases'].append(trace(case, table, scored, predictor.head['policy']))
    write_json(Path(a.out)/'multierror-diagnosis.json', result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__': raise SystemExit(main())
