# SPDX-License-Identifier: MIT
"""Direct-user-authorized fixture-only unblock, then the unchanged WAVE7 selection.

No old workflow rerun, legal repair, self retry, scientific provenance bypass or
new numerical recipe. Original plan bytes stay immutable. The compatible science
plan retains its historical descriptor; fixture_continuation separately binds
THIS workflow, authority, first attempt and native no-start audit.
"""
import argparse
from copy import deepcopy
import os
from pathlib import Path
import shutil
import sys
import traceback
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import v7_wave7_selection as science, v7_legal_prepare as a
from tools.protocol_common import provenance, sha256, write_json
from spanver.v7_inputs import digest, valid_sha

PLAN = 'data/v7_wave7_selection_fixture_plan.json'
BASE_PLAN = 'data/v7_wave7_selection_plan.json'
BASE_SHA = '5b3a1681714d981d48aa802150e78933b5b15d8f21ce7e2ae2bfad97d8811f0c'
AUTHORITY = 'data/v7_wave7_selection_fixture_authorization.json'
WORKFLOW = '.github/workflows/v7-wave7-selection-continue.yml'
TITLE = 'V7 WAVE7 selection fixture unblock / five unstarted folds / VAL CLOSED'
OUT = ROOT / 'out/v7-wave7-selection-continue'
REGISTRATION = 'v7-wave7-selection-fixture-unblock-001'
ADDED = {BASE_PLAN, AUTHORITY, WORKFLOW, 'tools/v7_wave7_selection_continue.py',
         'tools/v7_wave7_selection_test_context.py', 'tests/test_v7_wave7_selection_continue.py',
         'docs/protocol/v7-wave7-selection-fixture-continuation.md'}
EDITS = {
    'tests/test_v7_wave7_selection_integration.py': "    monkeypatch.setenv('SPANVER_SOURCE_SHA','a'*40)  # Authored fixture only; keep both synthetic provenance SHAs aligned.\n",
    'tests/test_v7_wave7_input_repairs.py': "    monkeypatch.setenv('SPANVER_SOURCE_SHA','a'*40)  # Authored fixtures only; never override real scientific provenance.\n",
}
FAILED_TESTS = {
    'test_actual_authored_fold_heads_and_gate_remain_identical_when_outer_T_gold_changes',
    'test_native_previous_coverage_QC_with_failed_old15_guard_flag_is_adopted_without_retokenization_or_regenerating_pool',
    'test_independent_input_terminal_does_not_turn_source_or_score_failures_into_weak_measured_models',
}
ERROR = 'ValueError: exact actual scientific run/head/attempt provenance required'


def validate(plan, *, root=ROOT):
    root = Path(root)
    if sha256(root / BASE_PLAN) != BASE_SHA:
        raise ValueError('the executed original WAVE7 plan must not be resealed')
    base = a.read(root / BASE_PLAN)
    if set(plan) != set(base) | {'fixture_continuation'} or any(
            plan[k] != v for k, v in base.items() if k != 'files_sha256'):
        raise ValueError('no scientific descriptor, recipe, source, threshold, seed or scope change')
    execution = plan['fixture_continuation']
    authority = a.read(root / AUTHORITY)
    if (execution['schema'] != 'v7-wave7-selection-fixture-continuation-execution-v1'
            or execution['registration'] != REGISTRATION or execution['workflow'] != WORKFLOW
            or execution['run_title'] != TITLE or execution['base_plan_sha256'] != BASE_SHA
            or execution['authority_sha256'] != sha256(root / AUTHORITY)
            or execution['FULL5'] != list(range(5)) or execution['new_head_updates'] != {'ranker': 400, 'gate': 400}
            or authority['fixture_only_source_changes_authorized'] is not True
            or authority['new_selection_fold_execution_authorized_after_native_no_started_fit_audit'] is not True
            or authority['legal_TECHNICAL_FAIL_accepted_final'] is not True
            or authority['self_existing_run_not_cancelled_or_retried'] is not True
            or any(authority[k] is not False for k in ('scientific_provenance_checks_may_be_bypassed',
                'completed_encoder_lexical_IDF_teacher_or_head_replays_authorized',
                'legal_retries_cap_increases_or_source_substitution_authorized', 'VAL_authorized', 'held_authorized'))):
        raise ValueError('exact new direct fixture-only authority and CLOSED data required')
    if set(plan['files_sha256']) != set(base['files_sha256']) | ADDED:
        raise ValueError('complete explicit continuation inventory required')
    replacements = {}
    for name, line in EDITS.items():
        raw = a.regular(root / name).read_bytes(); inserted = line.encode()
        if raw.count(inserted) != 1 or __import__('hashlib').sha256(raw.replace(inserted, b'', 1)).hexdigest() != base['files_sha256'][name]:
            raise ValueError('only the single synthetic-SHA alignment line is authorized: ' + name)
        replacements[name] = {'before_sha256': base['files_sha256'][name], 'after_sha256': sha256(root / name)}
    if execution['fixture_replacements'] != replacements:
        raise ValueError('exact old/new fixture hashes required')
    for name, expected in base['files_sha256'].items():
        if name not in EDITS and plan['files_sha256'].get(name) != expected:
            raise ValueError('all original non-fixture verification/science pins immutable')
    for name, expected in plan['files_sha256'].items():
        if not valid_sha(expected) or sha256(a.regular(root / a.policy.safe_path(name))) != expected:
            raise ValueError('exact continuation source pin differs: ' + name)
    parent = execution['parent_run']
    if (parent['id'] != 49186112424 or parent['head_sha'] != 'fe9a5f3b665cd805e4c72913870d09973def1b58'
            or parent['run_attempt'] != 1 or parent['path'] != science.WORKFLOW
            or parent['display_title'] != science.TITLE or parent['event'] != 'workflow_dispatch'
            or parent['head_branch'] != a.BRANCH or parent['status'] != 'completed' or parent['conclusion'] != 'failure'
            or set(execution['parent_failure_artifacts']) != {str(i) for i in range(5)}):
        raise ValueError('exact completed parent and all five native failure packets required')
    for outer in range(5):
        artifact = execution['parent_failure_artifacts'][str(outer)]
        science.c.artifact_identity(artifact, run_id=parent['id'], source_sha=parent['head_sha'])
        if artifact['name'] != f'v7-wave7-native-selection-{outer}' or artifact['size_in_bytes'] > 1024**2:
            raise ValueError('only the exact bounded prior fixture failure artifact')
    terminal = execution['parent_input_terminal']
    science.c.artifact_identity(terminal, run_id=parent['id'], source_sha=parent['head_sha'])
    if terminal['name'] != 'v7-wave7-input-repairs-terminal':
        raise ValueError('adopt actual existing self/legal terminal, no branch retry')
    # This is the original, unmodified validator and all original numerical/source
    # checks. Only the separately authorized fixture hashes differ in THIS file.
    science.validate(plan, root=root)
    return base


def guard(plan, *, root=ROOT, api=a.gh):
    from tools.v7_wave6_common import context
    context()
    if os.environ.get('SPANVER_WAVE7_SELECTION_CONTINUATION_PLAN_SHA256') != sha256(Path(root) / PLAN):
        raise ValueError('exact new continuation plan binding required before API/payload IO')
    validate(plan, root=root)
    current = api('actions/runs/' + os.environ['GITHUB_RUN_ID'])
    if (current['path'] != WORKFLOW or current['display_title'] != TITLE
            or current['head_sha'] != os.environ['GITHUB_SHA'] or current['head_branch'] != a.BRANCH
            or current['event'] != 'workflow_dispatch' or current['run_attempt'] != 1):
        raise ValueError('new source-bound first-attempt selection-only continuation required')
    history = api('actions/workflows/' + Path(WORKFLOW).name + '/runs?event=workflow_dispatch&per_page=100')
    own = [r for r in history['workflow_runs'] if r['head_branch'] == a.BRANCH and r['display_title'] == TITLE]
    if history['total_count'] > 100 or len(own) != 1 or str(own[0]['id']) != os.environ['GITHUB_RUN_ID']:
        raise ValueError('one authorized unblock, no favorable or completed-fit rerun')
    expected = plan['fixture_continuation']['parent_run']
    parent = api('actions/runs/' + str(expected['id']))
    if any(parent.get(k) != v for k, v in expected.items()):
        raise ValueError('exact unchanged native parent run required')
    artifacts = science.c.artifacts(expected['id']) if api is a.gh else api('parent-artifacts')
    if any(science.fold_name(i) in artifacts for i in range(5)):
        raise ValueError('completed original selection work must be adopted, never refitted')
    for registered in [*plan['fixture_continuation']['parent_failure_artifacts'].values(), plan['fixture_continuation']['parent_input_terminal']]:
        actual = artifacts.get(registered['name'])
        if actual is None:
            raise ValueError('missing registered parent diagnostic/terminal is not permission to refit')
        science.c.artifact_identity(actual, run_id=parent['id'], source_sha=parent['head_sha'], registered=registered)


def activate():
    science.PLAN = PLAN
    science.OUT = OUT
    science.activate(a.read(ROOT / PLAN))


def inspect_parent_packet(path, outer):
    """No raw source/science is read: verify old native packet is ONLY unit XML."""
    path = Path(path); files = [p for p in path.rglob('*') if p.is_file()]
    if len(files) != 1 or files[0].name != 'unit.xml' or files[0].stat().st_size > 8 * 1024**2:
        raise ValueError('prior native work beyond the unit fixture packet exists; preserve/adopt, NEVER restart it')
    raw = files[0].read_bytes()
    if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():
        raise ValueError('bounded authored JUnit only')
    xml = ET.fromstring(raw); cases = list(xml.iter('testcase')); failed = {}
    if len(cases) != 90 or any(c.find('error') is not None or c.find('skipped') is not None for c in cases):
        raise ValueError('exact original90 fixture cases required before any scientific head')
    for case in cases:
        failure = case.find('failure')
        if failure is not None:
            if case.get('name') in failed:
                raise ValueError('unique authored failures required')
            failed[case.get('name')] = failure.get('message')
    if set(failed) != FAILED_TESTS or any(m != ERROR for m in failed.values()):
        raise ValueError('exact three native synthetic-SHA conflicts required; no speculative scientific restart')
    return {'schema': 'v7-wave7-native-before-science-fixture-failure-audit-v1', 'outer_fold': outer,
            'original_JUnit_sha256': sha256(files[0]), 'original_fixture_cases': 90, 'fixture_failures': 3,
            'only_authored_JUnit_in_prior_failure_packet': True,
            'original_bash_e_stopped_before_scientific_fold_command': True,
            'original_scientific_head_fits_or_updates_to_replay': 0, 'all_pass': True}


def fold(plan, outer):
    if type(outer) is not int or outer not in range(5):
        raise ValueError('original outer0-4 only')
    execution = plan['fixture_continuation']; parent = execution['parent_run']
    artifact = execution['parent_failure_artifacts'][str(outer)]
    path = science.c.fetch(artifact, OUT / 'prior-unit-packet', run_id=parent['id'], source_sha=parent['head_sha'], registered=artifact)
    audit = inspect_parent_packet(path, outer)
    audit.update(provenance=provenance(), parent_run_id=parent['id'], parent_artifact_id=artifact['id'], plan_sha256=sha256(ROOT / PLAN))
    write_json(OUT / 'prior-work-audit.json', audit); science.c.publish(audit, f'wave7-native-no-started-heads-{outer}')
    result = science.fold(plan, outer)
    return result


def campaign(plan):
    """Join actual selection with the unchanged original self/legal terminal."""
    from tools.v7_wave6_recovery import open_registered_parent
    execution = plan['fixture_continuation']; parent = execution['parent_run']
    artifact = execution['parent_input_terminal']
    raw = science.c.fetch(artifact, OUT / 'parent-terminal-transport', run_id=parent['id'], source_sha=parent['head_sha'], registered=artifact)
    spec = {'run_id': parent['id'], 'head_sha': parent['head_sha'], 'plan_sha256': BASE_SHA, 'artifact': artifact}
    path = open_registered_parent(raw, OUT / 'parent-input-terminal', spec=spec, name=artifact['name'])
    terminal = a.read(path / 'result.json')
    if (terminal['schema'] != 'v7-wave7-independent-input-amendments-terminal-v1' or terminal['all_pass'] is not True
            or terminal['plan_sha256'] != BASE_SHA
            or any(terminal[k] for k in ('VAL_authorized', 'VAL_opened', 'held_authorized', 'held_opened'))
            or terminal['branches']['legal']['status'] != 'FAILED'
            or terminal['branches']['legal']['failure_kind'] != 'TECHNICAL_FAIL'
            or terminal['branches']['legal']['quality'] is not None):
        raise ValueError('actual closed legal/self terminal, not input-fix quality success')
    available = science.c.artifacts(os.environ['GITHUB_RUN_ID']); selected = None
    if science.RESULT_NAME in available:
        source = science.current(plan, science.RESULT_NAME, OUT / 'campaign-selection-input')
        selected = a.read(source / 'result.json'); science.c.provenance_check(selected)
        if selected['plan_sha256'] != sha256(ROOT / PLAN):
            raise ValueError('same actual selection plan required')
        if selected['complete_selection_FULL5']:
            if selected['completed_folds'] != list(range(5)) or any(selected[k] != v for k, v in science.verdict(selected['arms'], complete=True).items()):
                raise ValueError('actual complete selection quality verdict required')
    report = {'schema': 'v7-wave7-selection-and-adopted-inputs-campaign-terminal-v1', 'provenance': provenance(),
        'plan_sha256': sha256(ROOT / PLAN), 'selection': selected, 'adopted_original_input_terminal': terminal,
        'self_legal_source_run_id': parent['id'], 'self_legal_terminal_artifact_id': artifact['id'],
        'legal_final_TECHNICAL_FAIL_accepted_no_retry': True, 'self_retried_or_cancelled': False,
        'selection_complete_FULL5': bool(selected and selected['complete_selection_FULL5']),
        'selection_quality_verdict': selected['next_step'] if selected else None,
        'next_wave_without_renewed_consultation': True,
        'VAL_authorized': False, 'VAL_opened': False, 'held_authorized': False, 'held_opened': False,
        'all_pass': bool(selected and selected['complete_selection_FULL5']),
        'PASS_means': 'selection complete and actual input outcomes joined, NOT positive quality, legal/self success or VAL consent'}
    target = OUT / 'campaign-terminal'; write_json(target / 'result.json', report)
    science.retain_access(target); science.c.seal(plan, target, 'v7-wave7-selection-campaign-terminal')
    science.c.publish(report, 'wave7-selection-and-original-self-legal-terminal')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=('guard', 'fold', 'collect', 'assemble', 'campaign'), required=True)
    parser.add_argument('--outer', type=int, choices=range(5))
    args = parser.parse_args(); plan = a.read(ROOT / PLAN); guard(plan)
    if args.stage == 'guard':
        return
    activate()
    try:
        if args.stage == 'fold': return fold(plan, args.outer)
        if args.stage == 'collect': return science.collect(plan)
        if args.stage == 'assemble': return science.assemble(plan, args.outer)
        if args.stage == 'campaign': return campaign(plan)
    except BaseException as error:
        directory = OUT / 'failure'; directory.mkdir(parents=True, exist_ok=True)
        (directory / 'traceback.txt').write_text(traceback.format_exc())
        report = {'schema': 'v7-wave7-selection-or-input-stage-failure-v1', 'provenance': provenance(),
            'plan_sha256': sha256(ROOT / PLAN), 'stage': args.stage, 'outer_fold': args.outer,
            'exception_class': type(error).__name__, 'reason_code': 'SELECTION_FIXTURE_CONTINUATION_FAILED_NATIVE_CONTEXT_RETAINED',
            'traceback_sha256': sha256(directory / 'traceback.txt'), 'unknown_exception_message_published': False,
            'failed_quality': None, 'VAL_opened': False, 'held_opened': False, 'all_pass': False}
        write_json(directory / 'context.json', report); science.retain_access(directory)
        science.c.publish(report, 'wave7-selection-continuation-stage-failure')
        raise SystemExit('Selection continuation failed; exact context retained native-only. No blind replay.') from None


if __name__ == '__main__':
    main()
