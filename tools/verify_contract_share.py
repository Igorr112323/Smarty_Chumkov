"""CI verification of the SHIPPED lexical contract field in both real backends.

No fit and no protected text. Original fit/LOO evidence is SHA-verified via
public CI Checks; all source-disjoint val mixtures are regenerated unchanged.
"""
import argparse
import ast
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import ensemble, share_calibration
from spanver.module import verify
from tools.calibrate_ai_share import mixtures
from tools.fetch_ci_evidence import fetch
from tools.protocol_common import provenance, sha256, write_json
from tools.training_registry import load_registry


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--registry', default='out/data'); p.add_argument('--weights', default='models/rubert-tiny2')
    p.add_argument('--out', default='out/model-delivery/contract-share-verification.json')
    a = p.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('SPANVER_ACCEPTANCE'):
        p.error('real contract verification is CI-only, no protected context')
    config = json.loads(share_calibration.FILE.read_text())
    source = config['training_source']; run = int(source['run_id'])
    evidence_dir = ROOT/'out/contract-original-evidence'
    fetch(run, evidence_dir)
    reports = list((evidence_dir/str(run)).rglob('share-calibration.json'))
    if len(reports) != 1:
        raise ValueError('exactly one original calibration report required')
    original = json.loads(reports[0].read_text())
    checks = {'exact_ci_config': original['candidate_config'] == config,
              'config_sha': original['config_sha256'] == sha256(share_calibration.FILE),
              'original_source': all(original['provenance'][key] == source[key] for key in ('sha', 'run_id', 'run_url', 'run_attempt', 'event')),
              'independent_fits': original['independent_repeat_exact_match'] is True and original['independent_repeat_process'] is True,
              'lexical_only_contract': config['contract_backend'] == 'lexical' and set(config['curves']) == {'lexical'},
              'no_ai_origin_claim': config['ai_origin_ground_truth'] is False,
              'model_estimator_not_shipped': config['model_share_status'] == 'experimental_not_shipped' and config['accepted_backends']['model'] is False}
    response = json.loads(subprocess.check_output(['gh', 'api', f"repos/Igorr112323/Smarty_Chumkov/contents/spanver/share_calibration.py?ref={source['sha']}"]))
    old = base64.b64decode(response['content'])
    checks['original_signal_source_sha'] = hashlib.sha256(old).hexdigest() == original['source_code_sha256']['spanver/share_calibration.py']
    def signal_functions(text):
        return {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(text).body
                if isinstance(n, ast.FunctionDef) and n.name in ('copy_novelty', 'fit', 'predict')}
    checks['signal_fit_prediction_ast_unchanged'] = signal_functions(old) == signal_functions(share_calibration.FILE.with_suffix('.py').read_text())
    _, val, data = load_registry(a.registry, with_provenance=True)
    checks['approved_data_sha'] = data['training_data_sha256'] == config['training_data_sha256']
    predictor = ensemble.Predictor(a.weights)
    rows = []
    for row in mixtures(val, 'val'):
        text = '\n'.join(c['text'] for c in row['components'])
        lexical = verify(text, row['document'])
        model = predictor(text, row['document'])
        raw = share_calibration.copy_novelty(text, row['document'])
        rows.append({'group': row['group'], 'target': row['share'], 'raw': raw,
                     'lexical': lexical['ai_share'], 'model_contract': model['ai_share'],
                     'lexical_error': abs(lexical['ai_share']-row['share']),
                     'model_contract_error': abs(model['ai_share']-row['share']),
                     'accepted': lexical['meta']['ai_share_validation_accepted'] and model['meta']['ai_share_validation_accepted'],
                     'model_status': model['meta']['model_ai_share_status']})
    expected = original['backends']['lexical']
    checks['same_val_raw_and_predictions_as_original_ci'] = [(r['group'], r['target'], r['raw'], r['lexical']) for r in rows] == [(r['group'], r['target'], r['raw'], r['predicted']) for r in expected['validation']]
    checks['both_backends_same_lexical_contract'] = all(r['lexical'] == r['model_contract'] and r['accepted'] and r['model_status'] == 'experimental_not_shipped' for r in rows)
    checks['val_max_error'] = max(r['lexical_error'] for r in rows) <= .15
    checks['model_contract_max_error'] = max(r['model_contract_error'] for r in rows) <= .15
    for field in ('leave_one_mixture_out', 'leave_one_source_group_out'):
        checks[field] = bool(expected[field]) and max(r['absolute_error'] for r in expected[field]) <= .15
    checks['empty_both_backends'] = verify('', 'Учебный документ.')['ai_share'] == predictor('', 'Учебный документ.')['ai_share'] == 0.
    report = {'provenance': provenance(), **data, 'scope': config['scope'], 'checks': checks,
              'config_sha256': sha256(share_calibration.FILE), 'calibration_source': source,
              'contract_estimator': 'lexical', 'model_estimator_status': 'experimental_not_shipped',
              'val_max_error': max(r['lexical_error'] for r in rows),
              'model_contract_max_error': max(r['model_contract_error'] for r in rows),
              'loo_max_error': expected['loo_max_error'], 'source_group_loo_max_error': expected['source_group_loo_max_error'],
              'validation': rows, 'all_pass': all(checks.values())}
    write_json(a.out, report); print(json.dumps({k: v for k, v in report.items() if k != 'validation'}, indent=2))
    return int(not report['all_pass'])


if __name__ == '__main__':
    raise SystemExit(main())
