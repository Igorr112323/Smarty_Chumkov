"""CI-only prospective lexical source-count calibration; no model/held/semantic.

Retains all original source groups, quarter labels and short-pool adaptation.
Newline unit boundaries fix the unit-count serialization mismatch. This
estimates synthetic source mixtures, never verified AI/human authorship.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import share_calibration
from tools.calibrate_ai_share import mixtures, errors, GROUPS, COUNT
from tools.protocol_common import provenance, sha256, write_json
from tools.training_registry import load_registry


def run(args):
    train, val, data = load_registry(args.registry, with_provenance=True)
    groups = {'train': mixtures(train, 'train'), 'val': mixtures(val, 'val')}
    for rows in groups.values():
        for row in rows:
            row['text'] = '\n'.join(c['text'] for c in row['components'])
            row['serialization'] = 'newline preserves every sampled source unit, including punctuation-free terminals'
            row['lexical'] = share_calibration.copy_novelty(row['text'], row['document'])
    observations = [(r['lexical'], r['share']) for r in groups['train']]
    curve = share_calibration.fit(observations)
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    write_json(out/'observations.json', observations)
    subprocess.run([sys.executable, __file__, '--repeat', str(out/'observations.json'),
                    '--out', str(out/'repeat')], check=True)
    repeated = json.loads((out/'repeat/curve.json').read_text())
    if curve != repeated:
        raise ValueError('independent calibration fit differs')
    validation = errors(groups['val'], curve, 'lexical')
    loo, group_loo = [], []
    for i, row in enumerate(groups['train']):
        loo.extend(errors([row], share_calibration.fit(observations[:i]+observations[i+1:]), 'lexical'))
        without = [(r['lexical'], r['share']) for r in groups['train'] if r['group'] != row['group']]
        group_loo.extend(errors([row], share_calibration.fit(without), 'lexical'))
    maximum, loo_max, group_max = [max(r['absolute_error'] for r in rows) for rows in (validation, loo, group_loo)]
    accepted = maximum <= .15 and loo_max <= .15 and group_max <= .15
    result = {'val_max_error': maximum, 'loo_max_error': loo_max, 'source_group_loo_max_error': group_max,
              'validation': validation, 'leave_one_mixture_out': loo, 'leave_one_source_group_out': group_loo,
              'all_pass': accepted}
    with (out/'source-mixtures.jsonl').open('w', encoding='utf-8') as handle:
        for split, rows in groups.items():
            for row in rows:
                handle.write(json.dumps(dict(row, split=split), ensure_ascii=False)+'\n')
    config = {'schema': 'source-mixture-share-v2', 'signal_schema': 'sentence-copy-novelty-v1',
              'contract_backend': 'lexical', 'contract_applies_to': ['lexical', 'ensemble'],
              'scope': 'Calibrated synthetic sentence-source mixture estimator; NOT proof of AI authorship',
              'ai_origin_ground_truth': False, 'fit_split': 'train', 'evaluation_split': 'val',
              'curves': {'lexical': curve}, 'validation_accepted': accepted,
              'accepted_backends': {'lexical': accepted, 'model': False},
              'model_share_status': 'experimental_not_shipped', **data,
              'source_mixtures_sha256': sha256(out/'source-mixtures.jsonl'), 'training_source': provenance()}
    write_json(out/'share_calibration.json', config)
    report = {'provenance': provenance(), 'scope': config['scope'], **data,
              'parameters': {'groups': GROUPS, 'max_units_per_mixture': COUNT, 'shares': [0., .25, .5, .75, 1.],
                             'signal': config['signal_schema'], 'unit_serialization': 'newline; no error-based source filtering'},
              'contract_backends': ['lexical'], 'independent_repeat_exact_match': True,
              'independent_repeat_process': True, 'ai_origin_ground_truth': False,
              'curves': config['curves'], 'backends': {'lexical': result}, 'all_pass': accepted,
              'config_sha256': sha256(out/'share_calibration.json'), 'candidate_config': config,
              'source_code_sha256': {name: sha256(ROOT/name) for name in ('spanver/share_calibration.py', 'tools/calibrate_contract_share.py', 'tools/calibrate_ai_share.py')}}
    write_json(out/'share-calibration.json', report)
    print(json.dumps({k: v for k, v in result.items() if not isinstance(v, list)}, indent=2), flush=True)
    return int(not accepted)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--registry', default='out/data'); p.add_argument('--out', default='out/contract-share')
    p.add_argument('--repeat')
    a = p.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('SPANVER_ACCEPTANCE'):
        p.error('source curve fitting is CI-only; no protected context')
    if a.repeat:
        observations = json.loads(Path(a.repeat).read_text())
        write_json(Path(a.out)/'curve.json', share_calibration.fit(observations))
        return 0
    return run(a)


if __name__ == '__main__':
    raise SystemExit(main())
