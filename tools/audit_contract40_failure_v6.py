"""Read-only CI audit of the exact failed contract40 artifact, not a new SELECT.

No datasets, estimator, scoring, bootstrap, model repair or fitting is imported.
The private numerical artifact is opened in CI only; publication contains file
hashes/counts/shapes and original public provenance, never rows or predictions.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance, write_json

RECEIPT = 'data/v6_contract40_selection_receipt.json'
PLAN = 'data/v6_contract40_plan.json'
SOURCE_RUN = 47545219874
SOURCE_SHA = '64e0530ee77b4c2e22593f2a497cadd83b3dff64'
ARTIFACT_ID = 15946694085
ARTIFACT_DIGEST = 'sha256:427676607ac7928b202fc08ee52fe62848d49f702b29830cd994ccc24bc4d880'
MISSING_ARM = 'common_union_features'


def regular(path):
    path = Path(path).absolute()
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError('linked artifact file/parent forbidden')
    s = path.stat()
    if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1:
        raise ValueError('regular unlinked artifact file required')
    return path


def digest(path):
    h = hashlib.sha256()
    with regular(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def load(path):
    def unique(pairs):
        out = {}
        for k, v in pairs:
            if k in out:
                raise ValueError('duplicate artifact JSON key')
            out[k] = v
        return out
    def invalid(_):
        raise ValueError('nonfinite artifact JSON constant')
    return json.loads(regular(path).read_bytes(), object_pairs_hook=unique, parse_constant=invalid)


def matrix_shape(path):
    import numpy as np
    with np.load(regular(path), allow_pickle=False) as m:
        if not {'vectors', 'labels', 'weights'} <= set(m.files):
            raise ValueError('explicit numerical matrix fields required')
        x = m['vectors']
        if x.ndim != 2 or min(x.shape) < 1 or x.dtype.kind not in 'iuf':
            raise ValueError('bounded nonempty numeric matrix required')
        for name in ('labels', 'weights', 'quality'):
            if name in m.files and (m[name].shape != (len(x),) or m[name].dtype.kind not in 'iuf'):
                raise ValueError('matrix rows or numeric types differ')
        return {'rows': int(x.shape[0]), 'features': int(x.shape[1]), 'sha256': digest(path)}


def specs_matrices(spec):
    return spec['stages'] if spec['kind'] == 'sequential' else [spec]


def audit_bundle(folder, expected_fit, source_sha, plan_sha):
    folder = Path(folder)
    fit = load(folder / 'fit-result.json')
    if canonical(fit) != canonical(expected_fit):
        raise ValueError('retained completed fit differs from original public report')
    if digest(folder / 'models.json') != fit['model_sha256']:
        raise ValueError('retained completed model SHA differs')
    models, repeat = load(folder / 'models.json'), load(folder / 'independent-repeat/models.json')
    if canonical(models) != canonical(repeat):
        raise ValueError('original independent refit model differs')
    if canonical(load(folder / 'trace.json')) != canonical(load(folder / 'independent-repeat/trace.json')):
        raise ValueError('original independent refit trace differs')
    proof = load(folder / 'refit-proof.json')
    if (proof.get('schema') != 'v6-contract40-exact-refit-v1'
            or proof.get('source_sha') != source_sha or proof.get('plan_sha256') != plan_sha
            or digest(folder / 'refit-proof.json') != fit['refit']['proof_sha256']
            or canonical(proof['components']) != canonical(fit['refit']['components'])
            or fit['refit'].get('independent_process_exact_match') is not True):
        raise ValueError('original refit proof identity differs')
    dimensions = {}
    for kind, spec in proof['components'].items():
        for m in specs_matrices(spec):
            name = m['matrix']
            if Path(name).name != name or not name.endswith('.npz'):
                raise ValueError('contained numerical matrix basename required')
            shape = matrix_shape(folder / name)
            if shape['sha256'] != m['sha256']:
                raise ValueError('retained original fit matrix SHA differs')
            if kind in {'lexical', 'head'} and models[kind]['n_features'] != shape['features']:
                raise ValueError('completed model/matrix feature width differs')
            dimensions[kind] = shape['features']
    regular(folder / 'matrix-row-identities.json')
    if digest(folder / 'idf.json') != fit['idf_sha256']:
        raise ValueError('retained fit-local IDF SHA differs')
    return dimensions


def audit_incomplete(folder, ordinary_head_width):
    folder = Path(folder)
    files = {p.name for p in folder.iterdir()}
    if files != {'lexical.npz', 'gate.npz', 'head.npz'}:
        raise ValueError('unexpected abandoned bundle layout; do not infer recovery permission')
    dimensions = {n: matrix_shape(folder / (n + '.npz')) for n in ('lexical', 'gate', 'head')}
    if (dimensions['head']['features'] != dimensions['lexical']['features'] + 21
            or dimensions['head']['features'] <= ordinary_head_width):
        raise ValueError('expected projected head width mismatch not reproduced by retained shapes')
    return {'relative_bundle': 'fits/' + MISSING_ARM + '/outer-0-inner', 'matrices': dimensions,
            'serialized_models_present': False, 'independent_refit_proof_present': False,
            'legacy_exported_head_width_from_completed_control': ordinary_head_width,
            'projected_head_matrix_wider_than_legacy_export_width': True,
            'completed_bundle': False,
            'estimator_invocation_count_not_recoverable_from_matrices_alone': True}


def audit_archive(directory, receipt, plan):
    directory = Path(directory)
    report = load(directory / 'v6-contract40-selection.json')
    failure = load(directory / 'v6-contract40-failure.json')
    if (digest(directory / 'v6-contract40-selection.json') != receipt['report_sha256']
            or digest(directory / 'v6-contract40-failure.json') != receipt['failure_report_sha256']
            or report['plan_sha256'] != receipt['plan_sha256']
            or report['provenance']['sha'] != receipt['head_sha']
            or int(report['provenance']['run_id']) != receipt['run_id']
            or report.get('all_pass') is not False or report.get('VAL_inference_performed') is not False
            or report.get('held_opened') is not False or 'uncertainty' in report or 'winner' in report
            or failure['error'] != 'exact forest feature index out of bounds'):
        raise ValueError('exact failed original public report identity required')
    arms = plan['arms']
    completed = receipt['completed_arms']
    if (list(report['OOF_arms']) != completed or completed != arms[:-1]
            or arms[-1] != MISSING_ARM or receipt['not_completed_arms'] != [MISSING_ARM]):
        raise ValueError('expected exact 18 completed/one missing arm registration required')
    retained = load(directory / 'gold-folds.json')
    if len(retained['assignment']) != report['gold_pairs'] or len(retained['groups']) != report['folds']['gold_document_source_components']:
        raise ValueError('retained folds/groups differ from original report')
    count, ordinary_width, fit_paths = 0, None, set()
    for name in completed:
        arm = report['OOF_arms'][name]
        if arm['recipe'] != plan['recipes'][name] or len(arm['fits']) != 3:
            raise ValueError('original completed arm recipe/fold count differs')
        for f, r in enumerate(arm['fits']):
            if r['outer_fold'] != f or r['inner_calibration_fold'] != (f + 1) % 3 or r['outer_labels_used_for_fit_or_policy'] is not False:
                raise ValueError('original outer/inner isolation differs')
            for suffix, key in (('-inner', 'inner_fit'), ('', 'outer_fit')):
                relative = f'fits/{name}/outer-{f}{suffix}'
                dims = audit_bundle(directory / relative, r[key], receipt['head_sha'], receipt['plan_sha256'])
                if name == 'common_control':
                    if ordinary_width is not None and ordinary_width != dims['head']:
                        raise ValueError('ordinary head width changed across original folds')
                    ordinary_width = dims['head']
                fit_paths.add(relative)
                count += 1
            policy = directory / f'policies/{name}/outer-{f}.json'
            if hashlib.sha256(canonical(load(policy))).hexdigest() != r['policy_sha256']:
                raise ValueError('original retained policy differs')
            regular(directory / f'policies/{name}/outer-{f}-TRAIN-calibration-search.json')
        regular(directory / f'predictions/{name}.json')
    missing = directory / 'fits' / MISSING_ARM / 'outer-0-inner'
    incomplete = audit_incomplete(missing, ordinary_width)
    actual_fits = {p.parent.relative_to(directory).as_posix() for p in (directory / 'fits').rglob('*.npz')}
    if actual_fits != fit_paths | {missing.relative_to(directory).as_posix()} or (directory / 'full').exists():
        raise ValueError('unexpected fit layout/full fits in original failed artifact')
    if {p.stem for p in (directory / 'predictions').glob('*.json')} != set(completed):
        raise ValueError('unexpected retained arm predictions')
    manifest = []
    for p in sorted(directory.rglob('*')):
        if p.is_symlink():
            raise ValueError('artifact link forbidden')
        if p.is_file():
            manifest.append({'path': p.relative_to(directory).as_posix(), 'bytes': p.stat().st_size, 'sha256': digest(p)})
    return {'source_run': receipt['run_id'], 'source_head_sha': receipt['head_sha'],
            'source_artifact_id': receipt['artifact_id'], 'source_artifact_digest_from_GitHub': receipt['artifact_digest_from_GitHub'],
            'original_plan_sha256': receipt['plan_sha256'], 'original_report_sha256': receipt['report_sha256'],
            'artifact_file_manifest_sha256': hashlib.sha256(canonical(manifest)).hexdigest(), 'artifact_file_count': len(manifest),
            'completed_arms': completed, 'missing_arms': [MISSING_ARM], 'complete_fresh_bundles_retained': count,
            'complete_independent_exact_refit_bundles_retained': count, 'retained_outer_policies': len(completed) * 3,
            'retained_arm_prediction_files': len(completed), 'abandoned_bundle': incomplete,
            'full_TRAIN_fits_present': False, 'original_CIs_present': False,
            'failure_is_no_feasible_arm_evidence': False, 'winner': None,
            'model_operations_performed_in_audit': False, 'quality_metrics_recomputed_in_audit': False,
            'corpus_source_registries_opened_in_audit': False, 'VAL_inference_performed': False,
            'held_opened': False, 'retry_authorized': False,
            'completion_only_recovery_registered_or_executed_by_audit': False, 'all_pass': True}


def check_pins(root=ROOT):
    root = Path(root)
    receipt, plan = load(root / RECEIPT), load(root / PLAN)
    if (receipt['run_id'] != SOURCE_RUN or receipt['head_sha'] != SOURCE_SHA
            or receipt['artifact_id'] != ARTIFACT_ID or receipt['artifact_digest_from_GitHub'] != ARTIFACT_DIGEST
            or receipt['conclusion'] != 'failure' or receipt['run_attempt'] != 1 or receipt['repeat_authorized'] is not False
            or digest(root / PLAN) != receipt['plan_sha256']):
        raise ValueError('exact terminal failed selection receipt required')
    for name, expected in plan['files_sha256'].items():
        if Path(name).is_absolute() or '..' in Path(name).parts or digest(root / name) != expected:
            raise ValueError('original source pins changed')
    audit_plan = load(root / 'data/v6_contract40_failure_audit_plan.json')
    if (audit_plan.get('schema') != 'v6-contract40-existing-selection-audit-plan-v1'
            or audit_plan.get('source_receipt_sha256') != digest(root / RECEIPT)
            or audit_plan.get('model_operations_authorized') is not False
            or audit_plan.get('corpus_reconstruction_authorized') is not False):
        raise ValueError('read-only audit registration differs')
    for name, expected in audit_plan['files_sha256'].items():
        if Path(name).is_absolute() or '..' in Path(name).parts or digest(root / name) != expected:
            raise ValueError('authored audit source pin changed')
    return receipt, plan


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', required=True)
    p.add_argument('--junit', required=True)
    p.add_argument('--out', default='out/contract40-failure-audit/v6-contract40-fixtures.json')
    args = p.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_RUN_ATTEMPT') != '1' or os.environ.get('SPANVER_ACCEPTANCE'):
        raise ValueError('first-attempt CI read-only audit required')
    receipt, plan = check_pins()
    cases = list(ET.parse(regular(args.junit)).getroot().iter('testcase'))
    if not cases or any(c.find(k) is not None for c in cases for k in ('failure', 'error', 'skipped')):
        raise ValueError('successful nonempty zero-skip authored audit fixtures required')
    report = {'schema': 'v6-contract40-existing-selection-audit-v1', 'provenance': provenance(),
              'authored_tests': len(cases), 'scope': 'READ ONLY retained artifact inventory/hash/shape audit; no fit, scoring, bootstrap or repair'}
    report.update(audit_archive(args.source, receipt, plan))
    write_json(args.out, report)
    print('EXISTING SELECT ARTIFACT AUDIT: complete bundles', report['complete_fresh_bundles_retained'],
          'missing arm', MISSING_ARM, 'no model operation', flush=True)


if __name__ == '__main__':
    main()
