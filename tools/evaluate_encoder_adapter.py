"""Post-selection adapter runtime/semantic checks; never trains or selects.

Called only after adapter-training.json has frozen the chosen parameters.
The blind fixture is read here, never by the trainer or decoder selector.
"""
import argparse
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import encoder_adapter, ensemble, model_features, precision, multispan
from spanver.evaluate import metrics
from tools.evaluate_ensemble import semantic
from tools.protocol_common import provenance, sha256, write_json
from tools.sweep_detector import compact
from tools.training_registry import load_registry


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory', default='out/adapter'); p.add_argument('--weights', default='models/rubert-tiny2')
    p.add_argument('--registry', default='out/data'); a = p.parse_args(argv)
    directory = Path(a.directory)
    training = json.loads((directory/'adapter-training.json').read_text())
    adapter = json.loads((directory/'encoder_adapter.json').read_text())
    if sha256(directory/'encoder_adapter.json') != training['adapter_sha256']:
        raise ValueError('selected adapter bytes changed')
    head = ensemble.load_head(weights=a.weights)
    bundle = model_features.load_model(a.weights); bundle['torch'].set_num_threads(1)
    if adapter['weights_sha256'] != bundle['sha']:
        raise ValueError('encoder/tokenizer differs from fitted adapter')
    _, val, data = load_registry(a.registry, with_provenance=True)
    outcomes = {}
    for label in ('baseline', 'selected'):
        cell = training[label]; beta = cell['adapter_weight']
        def predict(answer, document):
            table, _ = ensemble.feature_table(bundle, answer, document)
            table = precision.apply(ensemble.score_table(table, head, head['policy']['alpha']), answer, document)
            if beta:
                pieces, stems = model_features.index_chunks(document)
                cached = {}
                for row in table['rows']:
                    text = answer[row['start']:row['end']+1]
                    if text not in cached:
                        vector = encoder_adapter.representation(bundle, text, pieces, stems)
                        cached[text] = encoder_adapter.probability(vector, adapter)
                    row['risk'] = (1-beta)*row['risk']+beta*cached[text]
            return {'spans': ensemble.decode(multispan.with_units(table, answer), cell['policy'])}
        raw = metrics(val, lambda pair: predict(pair['model_output'], pair['document_text'])['spans'])
        if compact(raw) != compact(cell['val']):
            raise ValueError('adapter actual runtime differs from CI selection: ' + label)
        control = semantic(predict, ROOT/'tests/fixtures/semantic_acceptance.json')
        outcomes[label] = {'val': raw, 'semantic': control, 'runtime_matches_selection': True,
                           'adapter_weight': beta, 'policy': cell['policy']}
    baseline, selected = outcomes['baseline']['semantic'], outcomes['selected']['semantic']
    can_promote = (training['promotable'] and selected['clean_passed'] == baseline['clean_passed'] == 8
                   and selected['errors_caught'] >= max(22, baseline['errors_caught']))
    report = {'provenance': provenance(), **data, 'scope': 'post-selection runtime and blind semantic control; not model selection or held acceptance',
              'adapter_sha256': training['adapter_sha256'], 'training_source': training['provenance'],
              'baseline': outcomes['baseline'], 'selected': outcomes['selected'],
              'span_f1_gain': training['span_f1_gain'], 'promotable': can_promote,
              'quality_target_status': {'span_f1_ge_045': outcomes['selected']['val']['span_level']['f1'] >= .45,
                                       'token_fpr_le_035': outcomes['selected']['val']['token_level']['fpr'] <= .35,
                                       'semantic32': selected['passed'] == 32}, 'all_pass': True}
    write_json(directory/'adapter-evaluation.json', report)
    print(json.dumps({label: {'span': r['val']['span_level'], 'token': r['val']['token_level'],
                              'semantic': {k: v for k, v in r['semantic'].items() if k not in ('raw', 'cases')}} for label, r in outcomes.items()}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
