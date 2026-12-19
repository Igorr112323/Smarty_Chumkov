# SPDX-License-Identifier: MIT
"""Explicit new authority for parallel saved-score measurement, not model fits.

The old unexecuted prerequisite and all original code/registrations are kept
byte-for-byte. Only this new scoped entry point accepts the user's amendment.
No simulated wave6 completion, verification edit or VAL permission is invented.
"""
import argparse
import csv
from copy import deepcopy
import io
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import v7_next_product_sweep as base
from tools import v7_legal_prepare as a, v7_next_common_wave as c
from tools.protocol_common import provenance, sha256, write_json
from spanver import v7_product_sweep as s
from spanver.v7_inputs import digest, valid_sha

PLAN = 'data/v7_parallel_product_sweep_plan.json'
AUTHORITY = 'data/v7_wave6_finish_user_amendment.json'
WORKFLOW = '.github/workflows/v7-parallel-token-answer-sweep.yml'
TITLE = 'V7 parallel token-answer sweep / user amendment / no training or VAL'
OUT = ROOT / 'out/v7-parallel-token-answer-sweep'
_PUBLISH = c.publish


def validate(plan, *, root=ROOT):
    root = Path(root)
    authority = a.read(root / AUTHORITY)
    original = a.read(root / plan['original_preregistration_path'])
    if (plan.get('execution_sealed') is not True or plan.get('schema') != 'v7-parallel-token-answer-sweep-plan-v1'
            or authority.get('parallel_token_answer_sweep_without_complete_wave6_authorized') is not True
            or authority.get('maximum_parallel_saved_score_sweep_dispatches') != 1
            or sha256(root / AUTHORITY) != plan['authority_sha256']
            or sha256(root / plan['original_preregistration_path']) != plan['original_preregistration_sha256']):
        raise ValueError('explicit sealed user amendment required before parallel measurement IO')
    inherited = {}
    for name, expected in original['immutable_plans_sha256'].items():
        if sha256(a.regular(root / a.policy.safe_path(name))) != expected:
            raise ValueError('executed registrations may not be rewritten')
        previous = a.read(root / name)
        for key in ('files_sha256', 'frozen_verification_files_sha256', 'recovery_files_sha256'):
            inherited.update(previous.get(key, {}))
    if (inherited != original['frozen_source_files_sha256']
            or plan['workflow'] != WORKFLOW or plan['run_title'] != TITLE
            or plan['branch'] != a.BRANCH):
        raise ValueError('full original inventories and fixed parallel workflow required')
    # Preserve every scientific choice, not merely the scores and objectives.
    for key in ('profiles', 'profile_order', 'original_FULL5_metrics', 'targets', 'frozen_source_files_sha256',
                'threshold_grid', 'geometry', 'honest_threshold_selection', 'selection_tie_order', 'bootstrap',
                'original_five_fold_A_C_T_preserved', 'required_pairs', 'required_gold_spans',
                'token_positive_negative_denominators', 'answer_positive_negative_denominators'):
        if plan[key] != original[key]:
            raise ValueError('same preregistered scores, original policy geometries and objectives only')
    if plan['targets'] != s.TARGETS or any(plan.get(k) is not False for k in ('VAL_authorized', 'held_authorized', 'new_fits_authorized')):
        raise ValueError('saved-score measurement does not authorize fitting or VAL')
    for name, h in {**original['frozen_source_files_sha256'], **original['files_sha256'], **plan['files_sha256']}.items():
        if not valid_sha(h) or sha256(a.regular(root / a.policy.safe_path(name))) != h:
            raise ValueError('original frozen/preregistered or parallel execution source changed: ' + name)
    return authority


def guard(plan, *, root=ROOT, api=a.gh):
    # No dataset/source/model/archive access from a local or unrelated job.
    from tools.v7_wave6_common import context
    context()
    if os.environ.get('SPANVER_PRODUCT_PARALLEL_PLAN_SHA256') != sha256(Path(root) / PLAN):
        raise ValueError('actual parallel plan digest required')
    validate(plan, root=root)
    run = api('actions/runs/' + os.environ['GITHUB_RUN_ID'])
    if (run['path'] != WORKFLOW or run['display_title'] != TITLE or run['head_sha'] != os.environ['GITHUB_SHA']
            or run['head_branch'] != a.BRANCH or run['event'] != 'workflow_dispatch' or run['run_attempt'] != 1):
        raise ValueError('one exact first-attempt parallel measurement workflow required')
    history = api('actions/workflows/' + Path(WORKFLOW).name + '/runs?event=workflow_dispatch&per_page=100')
    own = [x for x in history['workflow_runs'] if x['head_branch'] == a.BRANCH and x['display_title'] == TITLE]
    if history['total_count'] > 100 or len(own) != 1 or str(own[0]['id']) != os.environ['GITHUB_RUN_ID']:
        raise ValueError('one parallel measurement dispatch, no favorable metric reruns')


def verify_adopted(plan):
    spec = plan['actual_raw_audited_FULL5_source']
    path = base.downloaded(spec)
    actual = a.read(path / 'adopted-audit.json')
    expected = a.read(ROOT / plan['adopted_report_path'])
    c.provenance_check(actual, run_id=spec['run_id'], source_sha=spec['head_sha'])
    if (sha256(ROOT / plan['adopted_report_path']) != plan['adopted_report_sha256'] or actual != expected
            or actual['all_pass'] is not True or actual['new_encoder_meta_or_diagnostic_fits'] != 0
            or actual['diagnostic_completed_folds'] != list(range(5))
            or len(actual['mixed_summaries']) != 2
            or any(not x['complete_five_fold_OOF'] or x['completed_folds'] != list(range(5))
                   or x['OOF_pairs'] != 551 or x['OOF_spans'] != 213 for x in actual['mixed_summaries'])):
        raise ValueError('actual raw-audited completed FULL5 sources required, not full wave6 success')
    proof = {'schema': 'v7-parallel-product-source-admission-v1', 'provenance': provenance(),
        'native_adopted_report_sha256': sha256(path / 'adopted-audit.json'),
        'decoded_report_sha256': plan['adopted_report_sha256'], 'structural_identity_checked': True,
        'whole_wave6_complete_claimed': False, 'new_user_amendment_permits_independent_measurement': True,
        'new_fits': 0, 'VAL_opened': False, 'held_opened': False, 'all_pass': True}
    write_json(OUT / 'source-admission.json', proof)
    _PUBLISH(proof, 'parallel-product-source-admission')
    return actual


def public_tables(thresholds, totals, *, profile):
    """Only aggregate numerical rows/plots; no IDs, coordinates or raw matrices."""
    if profile not in base.PROFILE_ORDER or len(thresholds) != len(totals):
        raise ValueError('fixed registered profile and aligned full aggregate curve required')
    points = [{'threshold': t, 'metrics': s.measured(c), 'counts': c} for t, c in zip(thresholds, totals)]
    if thresholds[0] is not None or 0. not in thresholds or 1. not in thresholds:
        raise ValueError('full exact curve, including abstain and endpoints, required')
    columns = ['threshold', *[level + '_' + key for level, key in s.COLUMNS],
               *[level + '_' + key for level in s.LEVELS for key in ('f1', 'fpr')]]
    result = {}
    for level in (None, *s.TARGETS):
        selected = points if level is None else [p for p in points if p['metrics'][level]['fpr'] <= .40]
        name = 'all-thresholds' if level is None else level + '-all-FPR-le-0_40'
        buffer = io.StringIO(newline='')
        writer = csv.DictWriter(buffer, fieldnames=columns, lineterminator='\n')
        writer.writeheader()
        for p in selected:
            writer.writerow({'threshold': 'abstain' if p['threshold'] is None else repr(p['threshold']),
                **{l + '_' + k: p['metrics'][l][k] for l, k in s.COLUMNS},
                **{l + '_' + k: p['metrics'][l][k] for l in s.LEVELS for k in ('f1', 'fpr')}})
        result[name + '.csv'] = buffer.getvalue()
    for level in s.TARGETS:
        path = ' '.join(f"{70+720*p['metrics'][level]['fpr']:.3f},{420-360*p['metrics'][level]['f1']:.3f}" for p in points)
        result[level + '-F1-FPR.svg'] = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="920" height="510" viewBox="0 0 920 510">'
            '<rect width="100%" height="100%" fill="white"/><rect x="70" y="60" width="288" height="180" fill="#d5f5e3"/>'
            '<path d="M70 60 V420 H790" stroke="#111" fill="none"/>'
            f'<polyline points="{path}" stroke="#1769aa" stroke-width="2" fill="none"/>'
            f'<text x="70" y="30" font-family="sans-serif">{profile}: {level} F1 / actual FPR</text>'
            '<text x="70" y="455" font-family="sans-serif">X: FPR 0..1; Y: micro F1 0..1. Green: F1&gt;=.50, FPR&lt;=.40.</text>'
            '<text x="70" y="485" font-family="sans-serif">TRAIN OOF development curve; not blind confirmation. No interpolated gate points.</text></svg>\n')
    return result


def publish_curve(profile):
    directory = OUT / profile / 'pooled-OOF-development'
    points = a.read(directory / 'curve.json')
    thresholds, totals = [p['threshold'] for p in points], [p['counts'] for p in points]
    files = public_tables(thresholds, totals, profile=profile)
    public = OUT / 'aggregate-curves' / profile
    public.mkdir(parents=True, exist_ok=False)
    for name, content in files.items():
        (public / name).write_text(content, encoding='utf-8')
    report = {'schema': 'v7-parallel-token-answer-complete-aggregate-curve-v1', 'provenance': provenance(),
        'profile': profile, 'thresholds': thresholds, 'eleven_count_columns': [list(x) for x in s.COLUMNS],
        'aggregate_curve_totals': totals, 'all_exact_threshold_points_retained': True,
        'all_FPR_le_0_40_points_exported_for_each_objective': True,
        'population': {'TRAIN_pairs': 551, 'gold_spans': 213, 'outer_folds': list(range(5)),
                       'positive_negative_tokens': [7396, 13440], 'positive_negative_answers': [195, 356]},
        'public_files': {name: {'sha256': sha256(public / name), 'bytes': (public / name).stat().st_size} for name in files},
        'native_full_curve_json_sha256': sha256(directory / 'curve.json'),
        'raw_per_pair_matrices_only_in_native_artifact': True,
        'selection_scope': 'explicit TRAIN-OOF product development, NOT blind confirmation',
        'VAL_opened': False, 'held_opened': False, 'all_pass': True}
    write_json(public / 'aggregate-curve.json', report)
    # The reporter receives only aggregate numbers; never raw rows or NPx11 matrices.
    from tools.stage1_evidence import publish
    publish(report)


def decorated_publish(report, name):
    if report.get('schema') == 'v7-next-wave-token-answer-product-sweep-result-v1':
        report['parallel_user_amendment'] = {'authority_path': AUTHORITY, 'authority_sha256': sha256(ROOT / AUTHORITY),
            'original_preregistration_unchanged': True, 'whole_wave6_completion_NOT_required_for_this_measurement': True}
        write_json(OUT / 'result.json', report)
    return _PUBLISH(report, name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--guard', action='store_true')
    args = parser.parse_args()
    plan = a.read(ROOT / PLAN)
    guard(plan)
    if args.guard:
        return
    base.PLAN, base.OUT, c.OUT = PLAN, OUT, OUT
    base.guard, base.verify_complete_wave6 = guard, verify_adopted
    c.publish = decorated_publish
    base.run(plan)
    for profile in plan['profile_order']:
        publish_curve(profile)


if __name__ == '__main__':
    main()
