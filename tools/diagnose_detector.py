"""Train/val-only candidate reachability and a synthetic numeric-path trace."""
import argparse
from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver.claims import candidate_spans, reasons
from spanver.evaluate import iou
from spanver.module import document_context, feature_vector, score, verify
from spanver.ranker import FeatureContext, score_candidates
from tools.training_registry import load_registry
from tools.protocol_common import provenance, source_manifest, write_json


def coverage(pairs):
    total = reached = 0
    candidates = 0
    families = Counter()
    for pair in pairs:
        pool = candidate_spans(pair['model_output'])
        candidates += len(pool)
        for _start, _end, text in pool:
            families.update(reasons(text))
        for gold in pair.get('spans') or []:
            total += 1
            reached += any(iou(start, end, gold['start'], gold['end']) >= .5 for start, end, _ in pool)
    return {'pairs': len(pairs), 'gold_spans': total, 'reachable_gold_spans': reached,
            'unreachable_gold_spans': total - reached, 'candidates': candidates, 'candidate_families': dict(families)}


def numeric_trace():
    # Not a semantic fixture and not a model-head result. The accepted head is
    # absent, so the historical model risk cannot honestly be reproduced.
    document, answer = 'Цех изготовил 38 насосов.', 'Цех изготовил 64 насоса.'
    context = document_context(document)
    per_pair = FeatureContext(answer, document, context)
    default_scores = {(item['start'], item['end']): item['risk'] for item in score_candidates(answer, document)['rows']}
    traces = []
    for start, end, fragment in candidate_spans(answer):
        whole = start == 0 and end == len(answer) - 1
        values, _support = feature_vector(fragment, len(answer), context[0], whole, context[1], context[2], start, len(document))
        features = per_pair.vector(fragment, start, end)
        traces.append({'start': start, 'end': end, 'text': fragment, 'whole': whole,
                       'shared_number_missing': values[4], 'default_number_missing': features[4],
                       'legacy_lexical_risk': score(values),
                       'default_candidate_risk_before_gate': default_scores.get((start, end))})
    return {'input': {'document': document, 'answer': answer}, 'candidates': traces, 'default_result': verify(answer, document),
            'model_inference_run': False,
            'finding': 'Default and model candidate ranking consume the same number_missing signal, but different fitted scorers, whole-answer feature and pair/mode decoders. Local mode formerly deleted every whole-answer candidate, including a single sentence; D1 keeps that sentence. Historical model risk .9368 is NOT reproducible without the missing head and is not reported as current inference.'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registry', default=None)
    parser.add_argument('--output', default='out/metrics/detector-diagnostic.json')
    args = parser.parse_args(argv)
    train, val, data = load_registry(args.registry, with_provenance=True)
    report = {'provenance': provenance(), 'source_sha256': source_manifest(), **data,
              'candidate_coverage': {'train': coverage(train), 'val': coverage(val)}, 'numeric_trace': numeric_trace(),
              'acceptance_oracle_used_for_training_or_selection': False}
    write_json(args.output, report)
    import json
    print(json.dumps(report['candidate_coverage'], ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
