"""CI proof: optimized actual runtime features equal the frozen full extractor.

All approved val pairs plus synthetic multi-window/empty cases; no fit, tuning,
blind fixtures or held. Equality is byte-exact canonical JSON, not a tolerance
or an agreement of final F1 alone. Reference source identity is verified first.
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
from spanver import ensemble, fast_features, model_features, model_runtime
from tools.protocol_common import provenance, sha256, write_json
from tools.training_registry import load_registry

REFERENCE = 'c4ef7881a27bcda09519d87f0e32994c394797e0'


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--registry', default='out/data'); p.add_argument('--weights', default='models/rubert-tiny2')
    p.add_argument('--out', default='out/model-delivery/feature-equivalence.json')
    a = p.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('SPANVER_ACCEPTANCE'):
        p.error('full feature equality proof is CI-only, never protected context')
    _, val, data = load_registry(a.registry, with_provenance=True)
    checks, sources = {}, {}
    for name in ('spanver/model_features.py', 'spanver/fresh_ranker.py', 'spanver/claims.py', 'spanver/ensemble.py'):
        response = json.loads(subprocess.check_output(['gh', 'api', f'repos/Igorr112323/Smarty_Chumkov/contents/{name}?ref={REFERENCE}']))
        old = base64.b64decode(response['content']); current = (ROOT/name).read_bytes()
        sources[name] = {'reference': hashlib.sha256(old).hexdigest(), 'current': hashlib.sha256(current).hexdigest()}
        if name.endswith('/ensemble.py'):
            def functions(text):
                return {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(text).body
                        if isinstance(n, ast.FunctionDef) and n.name in ('feature_table', 'token_summary')}
            checks['reference_ensemble_extractor_ast'] = functions(old) == functions(current)
        else:
            checks['reference_' + name] = old == current
    bundle = model_features.load_model(a.weights); bundle['torch'].set_num_threads(1)
    runtime_bundle = model_runtime.load_bundle(a.weights); runtime_bundle['torch'].set_num_threads(1)
    if bundle['sha'] != runtime_bundle['sha']: raise ValueError('runtime/reference encoder bytes differ')
    report = {'provenance': provenance(), **data, 'reference_commit': REFERENCE, 'reference_source_sha256': sources,
              'runtime_source_sha256': {name: sha256(ROOT/name) for name in ('spanver/fast_features.py', 'spanver/token_ranges.py', 'spanver/model_runtime.py')},
              'encoder_sha256': bundle['sha'], 'feature_schema_version': model_features.FEATURE_SCHEMA_VERSION,
              'scope': 'Exact actual optimized-runtime/reference features on all approved val and synthetic cases; no statistical selection or held',
              'checks': checks, 'all_pass': False, 'pairs_compared': 0}
    write_json(a.out, report)
    if not all(checks.values()):
        raise ValueError('reference extraction source changed; cannot claim optimization-only equality')
    synthetic = [('', 'Учебный документ.'), ('Учебный ответ.', ''),
                 ('Скорее всего деталь 87 готова. Неисправный насос заменён.', 'Деталь 42 готова. Насос исправен.'),
                 ('Первый учебный блок. Другой блок с деталью 87. '*150, 'Первый учебный блок. '+ 'Документ содержит запись о детали 42. '*200)]
    pairs = [(pair['pair_id'], pair['model_output'], pair['document_text']) for pair in val]
    pairs += [(f'synthetic-{i}', answer, document) for i, (answer, document) in enumerate(synthetic)]
    first_hash, second_hash = hashlib.sha256(), hashlib.sha256()
    token_count, candidate_count = 0, 0
    for pid, answer, document in pairs:
        expected = ensemble.feature_table(bundle, answer, document)
        actual = fast_features.feature_table(runtime_bundle, answer, document)
        left, right = canonical(expected), canonical(actual)
        first_hash.update(pid.encode()+b'\0'+left+b'\n'); second_hash.update(pid.encode()+b'\0'+right+b'\n')
        if left != right:
            report['failed_pair_id'] = pid
            write_json(a.out, report)
            raise ValueError('optimized runtime changed exact token/candidate features for ' + pid)
        report['pairs_compared'] += 1
        token_count += len(actual[1]); candidate_count += len(actual[0]['rows'])
    checks['all_val_and_synthetic_exact'] = report['pairs_compared'] == len(pairs)
    checks['canonical_feature_digest_exact'] = first_hash.hexdigest() == second_hash.hexdigest()
    report.update(all_pass=all(checks.values()), val_pairs=len(val), synthetic_pairs=len(synthetic),
                  answer_tokens=token_count, candidates=candidate_count,
                  reference_features_sha256=first_hash.hexdigest(), runtime_features_sha256=second_hash.hexdigest(),
                  separate_original_and_optimized_model_instances=True)
    write_json(a.out, report); print(json.dumps(report, indent=2))
    return int(not report['all_pass'])


if __name__ == '__main__':
    raise SystemExit(main())
