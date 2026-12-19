"""CI-only Part4: exact compiled repair after completed Part3, no task fitting.

One fresh-process unchanged benchmark per declared variant, not noise retries.
CProfile is separate attribution, never substituted for original wall timers.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import compiled_encoder, ensemble, fast_features, model_features
from spanver.evaluate import metrics
from tools.compare_compiled_runtime import export, canonical
from tools.protocol_common import provenance, sha256, write_json
from tools.select_multierror import development
from tools.training_registry import load_registry

VARIANTS = {
    'specialized-forests': ['specialized-forests'],
    'equal-length-batches': ['equal-length-batches'],
    'combined': ['specialized-forests', 'equal-length-batches'],
}


def completed_selection(receipt, run_id):
    if (str(receipt.get('provenance', {}).get('run_id')) != str(run_id) or receipt.get('all_pass') is not True
            or set(receipt.get('backends', {})) != {'retained-ensemble', 'paired-positive'}
            or any(r.get('actual_runtime_matches_selection') is not True for r in receipt['backends'].values())):
        raise ValueError('Part4 requires completed Part3 rule accounting and actual-runtime parity')


def benchmark(weights, head, out):
    result = subprocess.run([sys.executable, str(ROOT/'tools/benchmark_protocol.py'), '--backend', 'model',
                             '--weights', str(weights), '--head', str(head), '--output', str(out)], check=False)
    if not out.exists(): return {'all_pass': False, 'command_returncode': result.returncode, 'error': 'no gate report'}
    report = json.loads(out.read_text()); report['command_returncode'] = result.returncode
    return report


def initialization(weights, head):
    # Minimal separate worker, not this module's already-imported parent. Its
    # pre-timer imports match benchmark_protocol.worker; no text/model forward.
    code = """import json,sys,time
from spanver.module import verify
started=time.perf_counter()
from spanver.model_runtime import ensemble_predictor
predictor=ensemble_predictor(sys.argv[1],sys.argv[2])
print(json.dumps({'initialization_seconds':time.perf_counter()-started,'initialized':predictor is not None,'scope':'fresh worker, same pre-timer base import as gate; imports/SHA/model load, no text or neural forward'}))
"""
    result = subprocess.run([sys.executable, '-c', code, str(weights), str(head)],
                            text=True, capture_output=True, check=False)
    if result.returncode: return {'error': result.stderr[-2500:], 'returncode': result.returncode}
    return dict(json.loads(result.stdout.splitlines()[-1]), worker_code_sha256=hashlib.sha256(code.encode()).hexdigest())


def profile(weights, head, out):
    result = subprocess.run([sys.executable, str(ROOT/'tools/profile_runtime.py'), '--weights', str(weights),
                             '--head', str(head), '--out', str(out)], check=False)
    return {'returncode': result.returncode, 'report_sha256': sha256(out) if out.exists() else None,
            'scope': 'instrumented attribution; not comparable to unprofiled wall-clock gates'}


def bind_head(source_path, weights, target):
    payload = json.loads(source_path.read_text()); original = payload['weights_sha256']
    payload['weights_sha256'] = model_features.weights_sha(weights)
    payload['runtime_serialization_source'] = {'original_encoder_sha256': original, **provenance()}
    if 'pair_verifier' in payload:
        folder = payload['pair_verifier']['directory']
        shutil.copytree(source_path.parent/folder, target.parent/folder, dirs_exist_ok=True)
    write_json(target, payload)
    return payload


def references(weights, pairs):
    bundle = model_features.load_model(weights); bundle['torch'].set_num_threads(1)
    forward = bundle['forward']; inputs = Counter(); total = 0
    def counted(ids):
        inputs[hashlib.sha256(canonical(ids)).hexdigest()] += 1
        return forward(ids)
    bundle['forward'] = counted
    tables, covered = {}, {}; digest = hashlib.sha256()
    for pair in pairs:
        inputs.clear(); pid = pair['pair_id']
        tables[pid] = ensemble.feature_table(bundle, pair['model_output'], pair['document_text'])
        covered[pid] = set(inputs); total += sum(inputs.values())
        digest.update(pid.encode()+b'\0'+canonical(tables[pid])+b'\n')
    return tables, covered, {'encoder_sha256': bundle['sha'], 'feature_digest_sha256': digest.hexdigest(),
                             'forward_calls': total, 'pairs': len(pairs),
                             'tokens': sum(len(value[1]) for value in tables.values()),
                             'candidates': sum(len(value[0]['rows']) for value in tables.values())}


def proof(predictor, source_head, pairs, expected, covered):
    bundle = predictor.bundle; single = bundle['forward']; batch = bundle.get('forward_batch')
    inputs = Counter(); batch_sizes = Counter(); calls = Counter()
    def counted(ids):
        calls['single_forwards'] += 1; inputs[hashlib.sha256(canonical(ids)).hexdigest()] += 1
        return single(ids)
    bundle['forward'] = counted
    if batch is not None:
        def counted_batch(items):
            calls['batch_forwards'] += 1; batch_sizes[len(items)] += 1
            for ids in items: inputs[hashlib.sha256(canonical(ids)).hexdigest()] += 1
            return batch(items)
        bundle['forward_batch'] = counted_batch
    first_feature = first_score = first_input = None
    observed_hash, score_left, score_right = hashlib.sha256(), hashlib.sha256(), hashlib.sha256()
    for pair in pairs:
        pid = pair['pair_id']; inputs.clear()
        actual = fast_features.feature_table(bundle, pair['model_output'], pair['document_text'])
        left, right = canonical(expected[pid]), canonical(actual)
        observed_hash.update(pid.encode()+b'\0'+right+b'\n')
        if left != right and first_feature is None: first_feature = pid
        if set(inputs) != covered[pid] and first_input is None: first_input = pid
        original = ensemble.score_table(expected[pid][0], source_head, source_head['policy']['alpha'])
        optimized = ensemble.score_table(actual[0], predictor.head, predictor.head['policy']['alpha'], predictor.model_predictor)
        a, b = canonical(original), canonical(optimized)
        score_left.update(pid.encode()+b'\0'+a+b'\n'); score_right.update(pid.encode()+b'\0'+b+b'\n')
        if a != b and first_score is None: first_score = pid
    return {'feature_byte_exact': first_feature is None, 'scored_table_byte_exact': first_score is None,
            'every_unique_original_neural_input_present': first_input is None,
            'first_val_dev_synthetic_feature_mismatch': first_feature,
            'first_val_dev_synthetic_score_mismatch': first_score, 'first_neural_input_mismatch': first_input,
            'feature_digest_sha256': observed_hash.hexdigest(), 'reference_scored_sha256': score_left.hexdigest(),
            'runtime_scored_sha256': score_right.hexdigest(), 'forward_calls': dict(calls),
            'forward_batch_size_histogram': dict(batch_sizes),
            'coverage_note': 'every original token/window/retrieval retained; only exact request-local repeated inputs may share outputs'}


def speed_checks(report):
    rows = {r['scenario']: r for r in report.get('scenarios', [])}
    small = rows.get('answer-1000', {}); large = rows.get('answer-50000', {})
    return {'warm1k_session_le_003': small.get('session_passed') is True,
            'cold50k_le_1': large.get('status') == 'measured' and large.get('cold_seconds', float('inf')) <= 1.,
            'all_original_warm_gates': report.get('all_pass') is True,
            'all_session_warm_gates': report.get('session_all_pass') is True}


def run(a):
    source = Path(a.selective_directory); prior = json.loads((source/'selective-recall.json').read_text())
    completed_selection(prior, a.selective_run)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    report = {'provenance': provenance(), 'scope': 'Part4 exact compiled repair AFTER completed Part3; no task fitting/blind/held',
              'selective_source': prior['provenance'], 'selective_receipt_sha256': sha256(source/'selective-recall.json'),
              'all_pass': False, 'runtime_promoted': False, 'blind_read': False, 'held_read': False, 'bases': {}}
    write_json(out/'runtime-repair.json', report)
    variants = export(a.weights, out/'export', strategies=('frozen',))
    baseline_bundle = Path(variants['frozen']['bundle'])
    report['source_export'] = variants['frozen']
    variant_bundles = {'baseline-frozen': baseline_bundle}
    for name, accelerators in VARIANTS.items():
        target = out/name/'bundle'; shutil.copytree(baseline_bundle, target, dirs_exist_ok=True)
        config = json.loads((target/'config.json').read_text())
        config[compiled_encoder.MARKER]['exact_accelerators'] = accelerators
        config[compiled_encoder.MARKER]['repair_source'] = provenance()
        write_json(target/'config.json', config); variant_bundles[name] = target
    _, val, data = load_registry(a.registry, with_provenance=True); dev = development()
    synthetic = [
        {'pair_id': 'repair-empty-answer', 'model_output': '', 'document_text': 'Учебный документ.'},
        {'pair_id': 'repair-empty-document', 'model_output': 'Учебный ответ.', 'document_text': ''},
        {'pair_id': 'repair-unicode', 'model_output': 'Скорее всего деталь 87 готова. Неисправный насос заменён.',
         'document_text': 'Деталь 42 готова. Насос исправен.'},
        {'pair_id': 'repair-multiwindow', 'model_output': 'Первый учебный блок. Другой блок с деталью 87. '*150,
         'document_text': 'Первый учебный блок. '+'Документ содержит запись о детали 42. '*200}]
    pairs = val+dev+synthetic
    expected, covered, reference = references(a.weights, pairs)
    report.update(**data, reference=reference)
    # Always repair the no-paired path; additionally time paired only if its
    # combined Part3 quality meets the preregistered >=1.5pp numerical criterion.
    bases = ['retained-ensemble']
    paired_quality = prior['backends']['paired-positive']['selected']['val']['span_level']['f1']
    if paired_quality >= .4369747899159664+.015: bases.append('paired-positive')
    else: report['paired_speed_repair_exclusion'] = 'Part3 paired quality gain<.015; current-code full paired timing retained by Part3, not silently omitted'
    for base in bases:
        source_head = source/base/'model_head.json'
        if sha256(source_head) != prior['backends'][base]['head_sha256']: raise ValueError('Part3 source head SHA differs')
        uncompiled = ensemble.load_head(source_head, a.weights)
        result = {'source_head_sha256': sha256(source_head), 'quality': prior['backends'][base]['selected']['val'], 'variants': {}}
        report['bases'][base] = result
        for name, weights in variant_bundles.items():
            folder = out/name/base; target = folder/'model_head.json'
            bind_head(source_head, weights, target)
            candidate = {'bundle': str(weights), 'head': str(target), 'bundle_sha256': model_features.weights_sha(weights),
                         'head_sha256': sha256(target), 'accelerators': VARIANTS.get(name, [])}
            result['variants'][name] = candidate
            if name == 'baseline-frozen':
                candidate['before_profile'] = profile(weights, target, folder/'before-profile/runtime-profile.json')
            predictor = ensemble.Predictor(weights, target)
            candidate['proof'] = proof(predictor, uncompiled, pairs, expected, covered)
            proven = all(candidate['proof'][field] for field in (
                'feature_byte_exact', 'scored_table_byte_exact', 'every_unique_original_neural_input_present'))
            candidate['exactness_passed'] = proven
            if not proven:
                candidate['benchmark_skipped_reason'] = 'changed exact features/coverage/scored table; cannot benchmark as an equivalent repair'
            else:
                actual = metrics(val, lambda p: predictor(p['model_output'], p['document_text'])['spans'])
                candidate['actual_val'] = actual; candidate['actual_val_exact'] = actual == result['quality']
                if not candidate['actual_val_exact']: raise ValueError('compiled repair changed complete val matrices')
                candidate['benchmark'] = benchmark(weights, target, folder/'bench.json')
                candidate['checks'] = speed_checks(candidate['benchmark'])
                candidate['initialization_only'] = initialization(weights, target)
                candidate['session_runtime_pass'] = (candidate['checks']['warm1k_session_le_003']
                    and candidate['checks']['cold50k_le_1'] and candidate['checks']['all_session_warm_gates'])
                candidate['original_runtime_pass'] = candidate['checks']['all_original_warm_gates'] and candidate['checks']['cold50k_le_1']
            write_json(out/'runtime-repair.json', report)
        # Profile residual work of the fixed combined repair if exact, else the
        # fixed forest-only repair. Never select/repeat profiling for lucky noise.
        after_name = 'combined' if result['variants']['combined']['exactness_passed'] else 'specialized-forests'
        after = result['variants'][after_name]
        if after['exactness_passed']:
            after['after_profile'] = profile(after['bundle'], after['head'], out/after_name/base/'after-profile/runtime-profile.json')
        eligible = [(name, c) for name, c in result['variants'].items() if name != 'baseline-frozen' and c.get('session_runtime_pass')]
        if eligible:
            # Predeclared priority, not fastest noisy sample among equivalents.
            priority = {'combined': 3, 'specialized-forests': 2, 'equal-length-batches': 1}
            result['session_runtime_candidate'] = max(eligible, key=lambda item: priority[item[0]])[0]
        else: result['session_runtime_candidate'] = None
        write_json(out/'runtime-repair.json', report)
    report.update(all_pass=True, all_pass_scope='export/exactness tests/completed single benchmark attempts; explicit speed checks authoritative; NOT deployment')
    write_json(out/'runtime-repair.json', report)
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--weights', default='models/rubert-tiny2')
    p.add_argument('--registry', default='out/data'); p.add_argument('--selective-directory'); p.add_argument('--selective-run')
    p.add_argument('--out', default='out/runtime-repair'); a = p.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch' or os.environ.get('SPANVER_ACCEPTANCE'):
        p.error('CI workflow_dispatch only, before any local/protected IO')
    if not a.selective_directory or not a.selective_run: p.error('completed Part3 source receipt required')
    try: return run(a)
    except Exception as error:
        import traceback
        path = Path(a.out)/'runtime-repair.json'
        report = json.loads(path.read_text()) if path.exists() else {'provenance': provenance()}
        report.update(all_pass=False, error_type=type(error).__name__, error=str(error), traceback=traceback.format_exc()[-7000:])
        write_json(path, report); raise


if __name__ == '__main__': raise SystemExit(main())
