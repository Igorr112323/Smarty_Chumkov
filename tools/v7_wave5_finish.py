# SPDX-License-Identifier: MIT
"""Finish ONLY missing wave5 work; no completed fit or lost suffix replay.

The source dispatch is terminal. Its matrices/checkpoints/corpora are read only
in this scientific continuation. Historical20, boundary20 and all10 fitted
fusion heads are reused. VAL requires a NEW user command, never this workflow.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import v7_wave5 as w
from tools import v7_learning as l
from tools.protocol_common import provenance, sha256, write_json
from spanver.v7_inputs import digest, nested_graph, strict_json, valid_sha
from spanver import v7_system_fusion as fusion

PARENT = 48482146980
PARENT_SHA = 'f6218dc4089d512fb0ca5499ce698ff84be94a30'
REGISTRATION = 'data/v7_learning_wave5_finish_plan.json'
ORIGINAL_DOWNLOAD = w.download
ORIGINAL_PUBLIC = w.public


def public(report, name):
    """A failed aggregate HTTP POST may not discard already committed science.

    Safety/schema failures remain fatal. Only transport/OS failures are logged
    here; raw fit/fold/result files are written BEFORE every final publication.
    Progress has its own existing durable-first safeguard in the unchanged driver.
    """
    try:
        return ORIGINAL_PUBLIC(report, name)
    except (subprocess.SubprocessError, OSError) as error:
        path = w.OUT/'public'/f'{name}.json'
        write_json(w.OUT/'telemetry-failures'/f'{name}.json', {'aggregate_name': name,
            'exception_type': type(error).__name__, 'report_sha256': sha256(path) if path.is_file() else None,
            'transport_failure_not_training_failure': True, 'replay_authorized': False})
        print('Non-fatal aggregate transport failure; committed artifact retained; never replay a fit', flush=True)


def activate():
    w.REGISTRATION = REGISTRATION
    w.SOURCE_SHAS[PARENT] = PARENT_SHA
    w.download = download
    w.public = public


def download(name, directory, *, run=None):
    if run is None:
        current = int(os.environ['GITHUB_RUN_ID'])
        if current not in w._INVENTORIES: w._INVENTORIES[current] = w.b.artifacts(current)
        run = current if name in w._INVENTORIES[current] else PARENT
    if int(run) == PARENT:
        registered = l.read(ROOT/REGISTRATION)['parent_artifacts'][name]
        if PARENT not in w._INVENTORIES: w._INVENTORIES[PARENT] = w.b.artifacts(PARENT)
        actual = w._INVENTORIES[PARENT][name]
        if any(actual[key] != registered[key] for key in ('id', 'digest', 'size_in_bytes')):
            raise ValueError('exact registered original artifact ID/digest/size required')
    return ORIGINAL_DOWNLOAD(name, directory, run=run)


def commits(raw, *, start):
    """Validate actual durable commits, NOT job success or a scheduled count."""
    events = []; handoffs = []
    lines = raw.splitlines()
    for i, line in enumerate(lines):
        if not line.strip(): continue
        try: event = strict_json(line)
        except json.JSONDecodeError:
            if i != len(lines)-1 or raw.endswith(b'\n'): raise
            break  # Canceled final write cannot establish another commit.
        if event.get('phase') == 'cross_job_resumed_committed_state':
            if events or handoffs: raise ValueError('at most one pre-step explicit section handoff required')
            handoffs.append({k: v for k, v in event.items() if k not in {'created_utc', 'phase'}})
            continue
        if event.get('phase') != 'batch_committed': continue
        body = {k: v for k, v in event.items() if k not in {'created_utc', 'history_sha256'}}
        expected = start + len(events) + 1
        if (digest(body) != event['history_sha256'] or event['completed_batch'] != expected-1
                or event['committed_counts']['optimizer_updates'] != expected
                or event['increments']['optimizer_updates'] != 1
                or events and event['parent_history_sha256'] != events[-1]['history_sha256']):
            raise ValueError('actual continuous durable commit journal differs')
        events.append(event)
    if not events: raise ValueError('no durable optimizer commit in the actual journal')
    return {'commits': len(events), 'start_update': start, 'last_update': start+len(events),
            'first': events[0], 'last': events[-1], 'handoffs': handoffs,
            'journal_sha256': __import__('hashlib').sha256(raw).hexdigest()}


def fit_journal(directory):
    fit = l.read(directory/'fit/fit.json')
    proof = commits((directory/'fit/fit-journal.jsonl').read_bytes(), start=fit['section_start_batch'])
    if (proof['journal_sha256'] != fit['fit_journal_sha256'] or proof['last_update'] != fit['optimizer_updates']
            or proof['last_update'] != fit['section_end_batch'] or not fit['section_budget_completed']
            or proof['last']['committed_counts'] != fit['committed_counts']
            or proof['last']['history_sha256'] != fit['last_durable_batch_committed']['history_sha256']):
        raise ValueError('actual raw journal must bind completed fit report')
    if (fit['section_start_batch'] > 0 and (len(proof['handoffs']) != 1
            or not fit['cross_job_continuations']
            or proof['handoffs'][0] != fit['cross_job_continuations'][-1])
            or fit['section_start_batch'] == 0 and proof['handoffs']):
        raise ValueError('raw zero-step runtime handoff must match the completed fit report')
    return fit, proof


def trace_receipt(directory):
    """Only repository frame coordinates and exact known source constants public."""
    import ast
    import re
    path = directory/'failure/traceback.txt'
    if not path.exists(): path = directory/'traceback.txt'
    if not path.exists(): return {'trace_available': False}
    raw = path.read_bytes(); text = raw.decode(); last = text.rstrip().splitlines()[-1]
    constants = set()
    for name in ('tools/v7_wave5.py', 'spanver/v7_candidate_stacking.py', 'spanver/v7_budget_selection.py',
                 'spanver/v7_system_fusion.py', 'spanver/v7_token_labels.py', 'tools/v7_wave3_budget40.py',
                 'tools/v7_wave5_augmentation.py', 'spanver/v7_gold_paraphrase.py',
                 'tools/v7_wave5_finish.py', 'tools/v7_wave5_missing_augmentation.py'):
        for node in ast.walk(ast.parse((ROOT/name).read_text())):
            if isinstance(node, ast.Constant) and isinstance(node.value, str): constants.add(node.value)
    kind, _, message = last.partition(': ')
    frames = [{'source': m[2]+'/'+m[3], 'line': int(m[4]), 'function': m[5]} for m in
              re.finditer(r'File "([^"\n]*/)?(tools|spanver)/([A-Za-z0-9_]+\.py)", line (\d+), in ([A-Za-z0-9_]+)', text)]
    return {'trace_available': True, 'trace_sha256': sha256(path),
            'exception_type': kind if kind.isidentifier() else 'unknown',
            'known_source_constant': message if message in constants else None,
            'source_frames': frames, 'arbitrary_exception_message_published': False}


def link_journals(previous, following, *, checkpoint=None):
    """Authenticate the FROZEN zero-step CPU handoff, not raw hash equality.

    tools.v7_runtime_continuation.resume explicitly rekeys history on a new
    CPU/capability while preserving all numerical state. Its manifest-bound
    bridge is part of the journal, NOT an optimizer step or replay permission.
    """
    left, right = previous['last'], following['first']; expected = left['history_sha256']
    handoffs = following.get('handoffs', [])
    if handoffs:
        if len(handoffs) != 1 or checkpoint is None:
            raise ValueError('authenticated parent checkpoint required for explicit CPU history bridge')
        h = handoffs[0]
        if (h['schema'] != 'v7-explicit-stateful-runtime-handoff-v1'
                or h['parent_manifest_sha256'] != checkpoint['manifest_sha256']
                or h['parent_signature_sha256'] != checkpoint['manifest']['signature_sha256']
                or h['parent_history_sha256'] != expected
                or checkpoint['manifest']['history_sha256'] != expected
                or checkpoint['manifest']['next_batch'] != previous['last_update']
                or checkpoint['manifest']['committed_counts'] != left['committed_counts']
                or h['restored_next_batch'] != previous['last_update']
                or not h['handoff_has_no_optimizer_step'] or not h['all_numerical_state_unchanged']
                or not h['stateful_continuation_NOT_optimizer_restart']
                or h['explicit_source_only_transition'] is not None
                or set(h['changed_runtime_fields']) - {'CPU', 'torch_cpu_capability', 'torch_build'}
                or not valid_sha(h['numerical_state_sha256_before_and_after'])
                or not valid_sha(h['child_signature_sha256'])
                or bool(h['changed_runtime_fields']) != (h['child_signature_sha256'] != h['parent_signature_sha256'])):
            raise ValueError('exact accepted manifest-bound zero-step CPU handoff required')
        if h['changed_runtime_fields']:
            expected = digest(['v7-explicit-stateful-runtime-handoff-v1', checkpoint['manifest_sha256'],
                expected, h['child_signature_sha256'], previous['last_update']])
        if h['child_history_sha256'] != expected:
            raise ValueError('explicit CPU handoff history digest differs')
    if (previous['last_update'] != following['start_update']
            or expected != right['parent_history_sha256']
            or set(left['committed_counts']) != set(right['committed_counts'])
            or any(right['committed_counts'][k] != v + right['increments'][k]
                   for k, v in left['committed_counts'].items())):
        raise ValueError('one continuous actual commit history across sections required')


def checkpoint_files(directory, fitted):
    manifest = l.read(directory/'fit/checkpoint/manifest.json')
    state = directory/'fit/checkpoint/state.pt'
    if (sha256(directory/'fit/checkpoint/manifest.json') != fitted['checkpoint']['manifest_sha256']
            or manifest != fitted['checkpoint']['manifest']
            or state.stat().st_size != manifest['state_file']['bytes']
            or sha256(state) != manifest['state_file']['sha256']
            or manifest['next_batch'] != fitted['optimizer_updates']
            or manifest['committed_counts'] != fitted['committed_counts']
            or manifest['history_sha256'] != fitted['last_durable_batch_committed']['history_sha256']):
        raise ValueError('exact manifest-last state bytes bound to the last actual commit required')
    return manifest


def verify_meta(directory, *, variant, outer, registration):
    witness = l.read(directory/'actual-meta-fit.json'); head = l.read(directory/'head.json')
    pinned = registration['existing_meta_fits'][variant][str(outer)]
    if (witness != pinned or witness['phase'] != 'actual_meta_fit_completed'
            or witness['iterations_completed'] != 240 or witness['C_or_T_used_for_fit']
            or sha256(directory/'head.json') != witness['head_sha256']
            or sha256(directory/'A-inner-matrix.npz') != witness['matrix_sha256']
            or head['iterations_completed'] != 240 or head['variant'] != variant):
        raise ValueError('exact registered already fitted head/matrix required; no replacement meta fit')
    return witness, head


def prepare():
    registration = w.ci_scope()
    source = l.gh(f'actions/runs/{PARENT}')
    if (source['head_sha'] != PARENT_SHA or source['status'] != 'completed' or source['conclusion'] != 'failure'
            or source['run_attempt'] != 1 or source['event'] != 'workflow_dispatch'
            or source['head_branch'] != 'arena/a09b0669-smarty-chumkov'):
        raise ValueError('exact terminal original wave5 source required')
    original = l.read(download('v7-wave5-plan', w.OUT/'original-plan', run=PARENT)/'result.json')
    # Only the launcher is amended. All original numerical/verification code is
    # byte-identical; new work has its own current-source registration.
    for name, expected in original['registration']['files_sha256'].items():
        if name != '.github/workflows/v7-pilot-log-diagnostic.yml' and sha256(ROOT/name) != expected:
            raise ValueError('completed-wave5 numerical dependency changed: '+name)
    for name in registration['parent_artifacts']:
        if any(name.startswith('v7-wave5-'+lane+'-base-') for lane in ('aug', 'repeat')):
            raise ValueError('cached augmentation/control fit found: require per-fit reuse, never rerun this fit')
    gold, _ = l.load_gold(w.OUT/'inputs-gold'); graph = nested_graph(gold)
    if len(gold) != 551 or sum(len(r['spans']) for r in gold) != 213:
        raise ValueError('unchanged original TRAIN551pairs213spans graph required')
    evidence = {'schema': 'v7-wave5-actual-journal-audit-v1', 'provenance': provenance(), 'source_run_id': PARENT,
                'historical': [], 'boundary': [], 'meta_fits': [], 'base_sections': [],
                'TRAIN_graph_sha256': digest(graph), 'new_training_updates_in_audit': 0,
                'VAL_opened': False, 'held_opened': False}
    # Diagnose failures and saved240iteration heads before starting missing work.
    for key, artifact in [('start_end_fold4_failure', 'v7-wave5-context-small_meta-start-end-4'),
                          ('augmentation_failure', 'v7-wave5-context-augmentation')]:
        path = download(artifact, w.OUT/'audit'/key, run=PARENT)
        evidence[key] = trace_receipt(path)
    for variant in ('gbm-small', 'start-end'):
        for outer in range(5):
            path = download(f'v7-wave5-{variant}-outer-{outer}', w.OUT/'audit/meta', run=PARENT)
            witness, _ = verify_meta(path, variant=variant, outer=outer, registration=registration)
            evidence['meta_fits'].append({'variant': variant, 'outer_fold': outer, 'witness': witness,
                'fold_report_present': (path/'fold-result.json').is_file()})
            shutil.rmtree(path)
    w.public({'schema': 'v7-wave5-saved-fit-inspection-v1', 'provenance': provenance(), 'source_run_id': PARENT,
        'existing_meta_fits': evidence['meta_fits'], 'start_end_fold4_failure': evidence['start_end_fold4_failure'],
        'augmentation_failure': evidence['augmentation_failure'], 'actual_journal_audit_complete': False,
        'new_training_updates': 0, 'complete_wave5': False, 'VAL_opened': False, 'held_opened': False,
        'all_pass': True, 'PASS_means': 'saved heads/matrices and failure traces inspected, NOT schedule/wave completion'},
        'finish-saved-fit-inspection')
    for outer in range(5):
        for name in w.NODES:
            chain = graph['chains'][outer]
            node = chain['refit_A'] if name == 'refit-A' else chain['inner_OOF'][int(name[-1])]
            path = download(f'v7-wave5-historical-{outer}-{name}', w.OUT/'audit/historical', run=PARENT)
            report = l.read(path/'result.json'); record = l.read(path/'system-record.json')
            if sha256(path/'system-record.json') != report['system_record_sha256']: raise ValueError('historical record differs')
            if record['node'] != node: raise ValueError('same original own-A graph node required')
            fusion.indexed_records([record], system=True)
            ledgers = list(path.rglob('identities-and-exclusions.json'))
            if len(ledgers) != 12: raise ValueError('twelve own-A base/IDF/ancestor ledgers required')
            for file in ledgers:
                ledger = l.read(file)
                if (not set(node['excluded_gold_ids']) <= set(ledger['excluded_gold_ids'])
                        or set(ledger['fit_local_IDF_parent_ids']) & set(ledger['excluded_gold_ids'])
                        or ledger['parent']['known_parent_document_donor_overlap_after_exclusion']
                        or ledger['silver']['known_parent_document_donor_overlap_after_exclusion']):
                    raise ValueError('historical component/IDF own-C/T ancestor exclusion differs')
            witnesses = list(path.rglob('actual-fit.json'))
            if len(witnesses) != 37: raise ValueError('36 base components + actual historical system meta required')
            for file in witnesses:
                fitted = l.read(file)
                if (fitted['phase'] != 'actual_estimator_fit_completed' or fitted['C_or_T_used_for_fit']
                        or fitted['provenance']['sha'] != PARENT_SHA
                        or int(fitted['provenance']['run_id']) != PARENT
                        or sha256(file.parent/'matrix.npz') != fitted['matrix_sha256']
                        or sha256(file.parent/'model.json') != fitted['model_sha256']):
                    raise ValueError('actual historical estimator must bind its matrix/model')
            if report['system_meta_fit']['actual_iterations'] != 80: raise ValueError('full historical80iter fit required')
            evidence['historical'].append({'outer': outer, 'node': name, 'actual_components': 36,
                'actual_system_meta_iterations': 80, 'system_meta_post_fit': report['system_meta_fit']})
            shutil.rmtree(path)
            prefix_path = download(f'v7-wave5-boundary-base-{outer}-{name}-prefix', w.OUT/'audit/boundary-prefix', run=PARENT)
            prefix, prefix_proof = fit_journal(prefix_path); checkpoint_files(prefix_path, prefix)
            if prefix['section_start_batch'] != 0 or prefix['complete_schedule']:
                raise ValueError('exact original incomplete first half required')
            shutil.rmtree(prefix_path)
            path = download(f'v7-wave5-boundary-base-{outer}-{name}', w.OUT/'audit/boundary', run=PARENT)
            fitted, proof = fit_journal(path); packet = l.read(path/'base-result.json')
            membership = l.read(path/'fit/membership.json')
            fusion.indexed_records([packet['record']])
            if (packet['record']['node'] != node
                    or digest(membership['node']) != fitted['binding']['graph_node_sha256']
                    or digest(membership['phases']) != fitted['binding']['fit_membership_sha256']
                    or {m['pair_id'] for phase in membership['phases'] for m in phase['members'] if m['source'] == 'gold'} != set(node['fit_gold_ids'])):
                raise ValueError('actual boundary TRAIN membership must be exactly this own-A, never C/T')
            link_journals(prefix_proof, proof, checkpoint=prefix['checkpoint'])
            if (not fitted['complete_schedule'] or fitted['schedule'] != prefix['schedule']
                    or fitted['binding'] != prefix['binding']
                    or sha256(path/'fit/fit.json') != packet['summary']['fit_file_sha256']
                    or sha256(path/'base-emissions-and-membership.json') != packet['summary']['emissions_sha256']
                    or packet['record'] != l.read(path/'base-emissions-and-membership.json')
                    or fitted['completed_epochs_by_phase'] != {'high_weight_gold_with_synthetic_replay': 6}):
                raise ValueError('boundary must have actual complete6epoch schedule and exact saved emissions')
            evidence['boundary'].append({'outer': outer, 'node': name, 'optimizer_updates': fitted['optimizer_updates'],
                'completed_epochs': 6, 'actual_prefix_section_journal': prefix_proof,
                'actual_finish_section_journal': proof, 'fit_sha256': sha256(path/'fit/fit.json')})
            shutil.rmtree(path)
    last = None; last_checkpoint = None
    for section in (0, 1):
        path = download(f'v7-wave5-base-shared-{section}', w.OUT/'audit/base', run=PARENT)
        fitted, proof = fit_journal(path); checkpoint_files(path, fitted)
        if fitted['optimizer_updates'] != (section+1)*417 or fitted['complete_schedule']:
            raise ValueError('exact committed base section required, not a full5004schedule')
        if last is not None: link_journals(last, proof, checkpoint=last_checkpoint)
        last = proof; last_checkpoint = fitted['checkpoint']
        evidence['base_sections'].append({'section': section, 'journal': proof, 'checkpoint': fitted['checkpoint'],
                                         'training_seconds': fitted['training_seconds']})
        shutil.rmtree(path)
    path = download('v7-wave5-base-shared-2', w.OUT/'audit/interrupted-base', run=PARENT)
    partial = commits((path/'fit/fit-journal.jsonl').read_bytes(), start=834)
    link_journals(last, partial, checkpoint=last_checkpoint)
    has_manifest = (path/'fit/checkpoint/manifest.json').is_file()
    has_state = (path/'fit/checkpoint/state.pt').is_file()
    # Merely finding a file is NOT resumability. No state is loaded here and no
    # automatic restart exists for this lane, even if a candidate is found.
    evidence['interrupted_base'] = {'journal': partial, 'committed_checkpoint_manifest_present': has_manifest,
        'state_file_present': has_state, 'last_verified_checkpoint_update': 834,
        'committed_suffix_after_last_verified_checkpoint': [835, partial['last_update']],
        'resume_without_replaying_committed_updates_possible': False if not (has_manifest and has_state) else None,
        'candidate_state_requires_independent_exact_last_commit_validation': has_manifest and has_state,
        'automatic_resume_implemented': False, 'rollback_or_replay_authorized': False}
    shutil.rmtree(path)
    path = download('v7-wave5-gold-paraphrases', w.OUT/'audit/augmentation', run=PARENT)
    ledger = l.read(path/'parent-admission-ledger.json'); partial_children = l.read(path/'partial-children.json')
    counts = Counter(r['parent_pair_id'] for r in partial_children)
    if (len(ledger) != 551 or len({r['parent_pair_id'] for r in ledger}) != 551
            or any(counts[r['parent_pair_id']] != r['accepted_children'] for r in ledger)):
        raise ValueError('actual all551parent generation ledger and retained children must match')
    evidence['augmentation'] = {'parents_attempted': len(ledger), 'saved_children': len(partial_children),
        'children_count_distribution': dict(Counter(str(r['accepted_children']) for r in ledger)),
        'missing_parents': sum(r['accepted_children'] != 3 for r in ledger),
        'missing_children': 1653-len(partial_children), 'human_review_completed': False,
        'partial_file_sha256': sha256(path/'partial-children.json'),
        'generator_source_file_sha256': sha256(path/'paraphraser-source.json')}
    shutil.rmtree(path)
    evidence['base_full5004_complete'] = False
    evidence['base_automatically_restarted_from834'] = False
    evidence['all_pass'] = True
    evidence['PASS_means'] = 'actual journals/model/matrix byte audit completed, NOT full wave completion'
    plan = {**original, 'provenance': provenance(), 'registration': registration, 'source_run_id': PARENT,
            'source_plan_sha256': sha256(w.OUT/'original-plan/result.json'), 'audit': evidence,
            'VAL_by_new_user_command_only': True, 'VAL_opened': False, 'held_opened': False}
    write_json(w.OUT/'plan/result.json', plan); write_json(w.OUT/'plan/actual-journal-audit.json', evidence)
    w.public(evidence, 'finish-actual-journal-audit')


def finalize_endpoint_fold():
    """Reuse the EXISTING outer4 fitted head; ONLY C policy/predictions remain."""
    from spanver import v7_candidate_stacking as native
    from spanver.v7_budget_selection import select_policy
    registration = w.ci_scope(); plan = w.plan_source()
    outer = 4; variant = 'start-end'
    parent = download('v7-wave5-start-end-outer-4', w.OUT/'saved-meta', run=PARENT)
    if (parent/'fold-result.json').exists(): raise ValueError('fold already complete; no repeated work allowed')
    witness, head = verify_meta(parent, variant=variant, outer=outer, registration=registration)
    gold, _ = l.load_gold(w.OUT/'inputs-gold'); chain = nested_graph(gold)['chains'][outer]
    by_id = {r['pair_id']: r for r in gold}
    calibration = [by_id[i] for i in chain['C_calibration_ids']]
    targets = [by_id[i] for i in chain['outer_target_ids']]
    predicted = [by_id[i] for i in chain['refit_A']['predict_ids']]
    records = w.load_records('boundary', outer)
    fusion.indexed_records([records[f'inner-{i}'] for i in range(3)])
    fusion.indexed_records([records['refit-A']])
    record = records['refit-A']
    if (record['node'] != chain['refit_A']
            or head['meta_fit_pair_order_sha256'] != digest(chain['A_fit_ids'])):
        raise ValueError('saved endpoint model and head must retain exact own-A exclusions/order')
    scores = fusion.apply_meta(predicted, {'boundary': record['scores']['encoder']}, record['native_lexical'], None, head)
    directory = w.OUT/f'folds/{variant}/{outer}'; directory.mkdir(parents=True)
    for name in ('head.json', 'A-inner-matrix.npz', 'actual-meta-fit.json'): shutil.copyfile(parent/name, directory/name)
    w.v3.w.native_choose(calibration, scores, directory/'calibration'/variant, configs=native.CONFIGS)
    candidates, totals, order, hashes = w.b.cached_grid(directory, variant, 'native')
    if order != chain['C_calibration_ids']: raise ValueError('C-only calibration required')
    specs = w.arm_specs(variant); policies = {}; predictions = {}
    for arm, spec in specs.items():
        policy = select_policy(candidates, totals, geometry='native', family='no_unit_merge', budget=spec['calibration_budget'])
        policies[arm] = policy
        predictions[arm] = {r['pair_id']: native.decode_policy(r['model_output'], scores[r['pair_id']], policy) for r in targets}
    source = download(f'v7-wave3-budget40-gold-e6-tv0-outer-{outer}', w.OUT/'controls', run=w.old.BUDGET_RUN)
    control_report = l.read(source/'fold-result.json')
    if (control_report['outer_fold'] != outer or control_report['lane'] != 'gold-e6-tv0' or not control_report['all_pass']
            or int(control_report['provenance']['run_id']) != w.old.BUDGET_RUN
            or control_report['provenance']['sha'] != w.SOURCE_SHAS[w.old.BUDGET_RUN]):
        raise ValueError('same frozen control source and excluded target fold required')
    controls = l.read(source/'T-predictions.json')
    for name, old in w.old.CONTROLS.items():
        predictions[name] = controls[old]
        specs[name] = {'source': name, 'geometry': 'native', 'objective': 'fpr_budget', 'calibration_budget': .40,
            'category': 'frozen-control', 'eligible_for_final_ensemble': False, 'selection_role': 'control_only'}
    points = w.b.measure(targets, predictions, specs, directory/'metrics')
    for name, value in [('T-predictions.json', predictions), ('C-selected-policies.json', policies),
                        ('executed-DAG.json', chain), ('C-T-emissions.json', {variant: scores})]: write_json(directory/name, value)
    report = {'schema': 'v7-wave5-fold-v1', 'provenance': provenance(), 'lane': variant, 'outer_fold': outer,
        'arms': points, 'actual_meta_fit': witness, 'new_encoder_or_lexical_or_IDF_fits': 0, 'new_meta_fits': 0,
        'existing_meta_fit_source_run': PARENT, 'C_grid_files': {variant: hashes},
        'human_augmentation_review_completed': None, 'historical_GBM_reference': plan['historical_GBM_reference'],
        'historical_reference_is_not_paired': True,
        'VAL_opened': False, 'held_opened': False, 'all_pass': True}
    write_json(directory/'fold-result.json', report); w.public(report, 'finish-start-end-fold4')


def collect(only_endpoints=False):
    from tools.v7_wave5_collect import decision
    registration = w.ci_scope(); plan = w.plan_source()
    gold, _ = l.load_gold(w.OUT/'inputs-gold'); graph = nested_graph(gold)
    current = w.b.artifacts(os.environ['GITHUB_RUN_ID']); previous = w.b.artifacts(PARENT)
    parent_path = download('v7-wave5-OOF-wave5', w.OUT/'parent-OOF', run=PARENT)
    parent_report = l.read(parent_path/'result.json')
    if digest(parent_report) != registration['parent_oof_report_digest']:
        raise ValueError('same previously authenticated original OOF aggregate required')
    parent_summaries = {r['lane']: r for r in parent_report['summaries']}
    summaries = []; missing = []
    for variant in (('start-end',) if only_endpoints else fusion.VARIANTS):
        predictions = {}; specs = {}; folds = []; newly_completed = []
        for outer in range(5):
            name = f'v7-wave5-{variant}-outer-{outer}'
            source = int(os.environ['GITHUB_RUN_ID']) if name in current else PARENT
            if name not in (current if source != PARENT else previous): missing.append(name); continue
            path = download(name, w.OUT/f'collected/{variant}/{outer}', run=source)
            if not (path/'fold-result.json').exists(): missing.append(name+'/fold-result.json'); continue
            report = l.read(path/'fold-result.json'); fit = report['actual_meta_fit']
            expected_sha = PARENT_SHA if source == PARENT else os.environ['GITHUB_SHA']
            if (report['lane'] != variant or report['outer_fold'] != outer or not report['all_pass']
                    or report['provenance']['sha'] != expected_sha or int(report['provenance']['run_id']) != source
                    or l.read(path/'executed-DAG.json') != graph['chains'][outer]
                    or sha256(path/'head.json') != fit['head_sha256']
                    or sha256(path/'A-inner-matrix.npz') != fit['matrix_sha256']
                    or l.read(path/'actual-meta-fit.json') != fit
                    or fit['phase'] != 'actual_meta_fit_completed'
                    or fit['iterations_completed'] != 240 or fit['C_or_T_used_for_fit']):
                raise ValueError('exact original/adopted own-T predictions and actual fitted matrix/head required')
            if variant in registration['existing_meta_fits']:
                verify_meta(path, variant=variant, outer=outer, registration=registration)
            elif (int(fit['provenance']['run_id']) != source or fit['provenance']['sha'] != expected_sha):
                raise ValueError('new augmentation/control head must have exact current-source provenance')
            own_specs = {arm: p['specification'] for arm, p in report['arms'].items()}
            if specs and specs != own_specs: raise ValueError('same arm definitions across5folds')
            specs = own_specs; own = l.read(path/'T-predictions.json')
            if set(own) != set(specs): raise ValueError('all arms and controls required')
            for arm, values in own.items():
                merged = predictions.setdefault(arm, {})
                if set(values) != set(graph['chains'][outer]['outer_target_ids']) or set(merged) & set(values):
                    raise ValueError('one exact own-T prediction per original pair required')
                merged.update(values)
            folds.append(outer)
            if source != PARENT: newly_completed.append(outer)
        rows = [r for r in gold if predictions and r['pair_id'] in next(iter(predictions.values()))]
        if not newly_completed:
            previous_summary = parent_summaries[variant]
            if folds != previous_summary['completed_folds'] or len(rows) != previous_summary['OOF_pairs']:
                raise ValueError('unchanged lane must retain exact previously collected OOF coverage')
            points = previous_summary['arms']  # Reuse completed bootstrap/metrics; do NOT recompute them.
        else:
            points = w.b.measure(rows, predictions, specs, w.OUT/f'OOF/{variant}/metrics', bootstrap=True) if rows else {}
        write_json(w.OUT/f'OOF/{variant}/predictions.json', predictions)
        summaries.append({'lane': variant, 'complete_five_fold_OOF': folds == list(range(5)) and len(rows) == 551
            and sum(len(r['spans']) for r in rows) == 213,
            'completed_folds': folds, 'newly_completed_folds': newly_completed,
            'completed_parent_metrics_reused_without_recomputation': not newly_completed,
            'human_review_pending': variant == 'gold-augmentation',
            'OOF_pairs': len(rows), 'OOF_spans': sum(len(r['spans']) for r in rows), 'arms': points})
    selected = decision(summaries, scope='wave5') if not only_endpoints else {'complete': False, 'best': None}
    report = {'schema': 'v7-wave5-finish-OOF-v1', 'provenance': provenance(), 'summaries': summaries,
        'complete_wave5': selected['complete'] and plan['audit']['base_full5004_complete'],
        'complete_numeric_wave': selected['complete'], 'best_bounded_arm': selected['best'], 'missing': missing,
        'base_full5004_complete': plan['audit']['base_full5004_complete'],
        'parent_OOF_report_sha256': sha256(parent_path/'result.json'),
        'actual_journal_audit': plan['audit'],
        'historical_GBM_reference': plan['historical_GBM_reference'], 'historical_reference_is_NOT_paired': True,
        'previous_TV0_e6_stronger': plan['controls'],
        'main_metric': 'FULL5 SpanF1 at ACTUAL tokenFPR<=.40, primary Cbudget.40 ONLY',
        'base_replay_block': plan['audit']['interrupted_base'], 'human_augmentation_review_completed': False,
        'VAL_requires_new_user_command': True, 'VAL_authorized': False, 'VAL_opened': False, 'held_opened': False,
        'all_pass': True, 'PASS_means': 'collector completed, NOT that all four levers completed'}
    if not only_endpoints:
        by_lane = {r['lane']: r for r in summaries}
        a, c = by_lane['gold-augmentation'], by_lane['gold-repeat-control']
        def primary(summary):
            return next((p for p in summary['arms'].values() if p['specification']['source'] == summary['lane']
                and p['specification']['objective'] == 'fpr_budget'
                and p['specification']['calibration_budget'] == .40), None)
        left, right = primary(a), primary(c)
        both = a['complete_five_fold_OOF'] and c['complete_five_fold_OOF']
        report['augmentation_vs_schedule_matched_control'] = {'both_FULL5': both,
            'delta_SpanF1': left['SpanF1']-right['SpanF1'] if both and left and right else None,
            'actual_FPR_augmented': left['tokenFPR'] if left else None,
            'actual_FPR_repeat_control': right['tokenFPR'] if right else None,
            'human_review_pending_NOT_accepted_gold': True}
    write_json(w.OUT/'OOF/result.json', report)
    w.public(report, 'finish-start-end-OOF' if only_endpoints else 'finish-OOF')


def main():
    activate()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', required=True, choices=('prepare', 'endpoint-fold4', 'augmentation', 'base', 'fold', 'collect', 'endpoint-collect'))
    parser.add_argument('--lane', choices=('aug', 'repeat'))
    parser.add_argument('--fold', type=int, choices=range(5)); parser.add_argument('--node', choices=w.NODES)
    parser.add_argument('--shard', type=int, choices=range(8))
    parser.add_argument('--section', type=int, choices=(0, 1)); parser.add_argument('--variant', choices=('gold-augmentation', 'gold-repeat-control'))
    args = parser.parse_args()
    if args.stage == 'prepare': return prepare()
    if args.stage == 'endpoint-fold4': return finalize_endpoint_fold()
    if args.stage == 'augmentation':
        from tools.v7_wave5_missing_augmentation import run
        w.ci_scope(); return run(args.shard)
    if args.stage == 'base': return w.base(args.lane, args.fold, args.node, args.section)
    if args.stage == 'fold': return w.fold(args.variant, args.fold)
    return collect(args.stage == 'endpoint-collect')


if __name__ == '__main__':
    try: main()
    except BaseException:
        (w.OUT/'failure').mkdir(parents=True, exist_ok=True)
        (w.OUT/'failure/traceback.txt').write_text(traceback.format_exc())
        try:
            w.ci_scope()
            w.public({'schema': 'v7-wave5-finish-failure-v1', 'provenance': provenance(),
                'failure': trace_receipt(w.OUT), 'VAL_opened': False, 'held_opened': False,
                'complete_wave5': False, 'all_pass': False}, 'finish-failure')
        except Exception:
            pass  # Never replay a fit because a failure receipt could not be published.
        raise
