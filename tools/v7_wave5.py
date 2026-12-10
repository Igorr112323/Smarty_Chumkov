# SPDX-License-Identifier: MIT
"""User-directed wave5: historical SYSTEM fusion, base, GOLD augmentation, endpoints.

All actual inputs/matrices/checkpoints remain CI-only. Eight historical jobs +
one shared base pretrain + one source-local generation job => at most10.
Completed small/lexical/IDF fits are reused, never replayed as recovery. There
is a NEW explicit schedule-matched repeat control for the augmentation lever.
"""
import argparse
from copy import deepcopy
import gc
import gzip
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import v7_learning as l, v7_wave3 as v3, v7_wave3_budget40 as b, v7_wave4_fusion as old
from tools.protocol_common import provenance, sha256, write_json, require_acceptance, _append_access_record
from spanver.v7_inputs import digest, nested_graph, isolate_fit, canonical
from spanver import v7_system_fusion as fusion
from spanver.v7_budget_selection import expand_specs, bounded_candidates, winner_key, select_policy

OUT = ROOT/'out/v7-wave5'
REGISTRATION = 'data/v7_learning_wave5_plan.json'
BASE_SECTION_UPDATES = 417
BASE_SECTIONS = 12  # 12*417 =5004, ONE uninterrupted20k*2 optimizer/LR schedule.
NODES = ('refit-A', 'inner-0', 'inner-1', 'inner-2')
NEW_LANES = ('aug', 'repeat', 'boundary', 'base')
SOURCE_SHAS = dict(old.SOURCE_SHAS)
SOURCE_SHAS.update({47914936641: '00f85a15f3a0f6a748fbf8400472835045669c65',
                    48474256338: '9a391d68039df5a416ada95ec05e9bef29b22b5a'})
_INVENTORIES = {}


def ci_scope(*, allow_val=False):
    if (os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch'
            or os.environ.get('GITHUB_RUN_ATTEMPT') != '1' or os.environ.get('GITHUB_REPOSITORY') != 'Igorr112323/Smarty_Chumkov'
            or os.environ.get('GITHUB_REF') != 'refs/heads/arena/a09b0669-smarty-chumkov'
            or not os.environ.get('GITHUB_RUN_ID') or not os.environ.get('GITHUB_SHA')
            or os.environ.get('SPANVER_SOURCE_SHA') != os.environ['GITHUB_SHA']):
        raise ValueError('first-attempt exact-source current-branch manual scientific CI only')
    require_acceptance('User-directed wave5 research; unchanged A/C/T, no held, strict bounded gate before VAL')
    registration = l.read(ROOT/REGISTRATION)
    for name, expected in registration['files_sha256'].items():
        if sha256(ROOT/name) != expected: raise ValueError('wave5 source differs from registration: '+name)
    l.OUT = OUT
    return registration


def inventory():
    return {**l.source_inventory(), **l.read(ROOT/REGISTRATION)['files_sha256']}


def public(report, name):
    l.OUT = OUT; l.public(report, name)


def download(name, directory, *, run=None):
    run = int(run or os.environ['GITHUB_RUN_ID']); directory = Path(directory)
    if run not in _INVENTORIES: _INVENTORIES[run] = b.artifacts(run)
    if name not in _INVENTORIES[run]: raise ValueError('missing completed artifact, not permission to repeat fitting: '+name)
    artifact = _INVENTORIES[run][name]; source = artifact['workflow_run']
    expected_sha = os.environ['GITHUB_SHA'] if run == int(os.environ['GITHUB_RUN_ID']) else SOURCE_SHAS[run]
    if (source['id'] != run or source['head_sha'] != expected_sha or source['head_branch'] != 'arena/a09b0669-smarty-chumkov'
            or artifact['expired'] or not artifact['digest'].startswith('sha256:')):
        raise ValueError('authenticated unexpired exact-source CI artifact required')
    _append_access_record(OUT/'input-access.jsonl', {'phase': 'intent_before_authenticated_artifact_download',
        **provenance(), 'artifact_id': artifact['id'], 'name': name, 'digest': artifact['digest'],
        'source_run_id': run, 'VAL_or_held_to_be_opened': False})
    subprocess.run(['gh', 'run', 'download', str(run), '--name', name, '--dir', str(directory)], check=True)
    write_json(directory/'wave5-downloaded-identity.json', artifact)
    return directory


def plan_source():
    report = l.read(download('v7-wave5-plan', OUT/'plan')/'result.json')
    if report['provenance']['sha'] != os.environ['GITHUB_SHA'] or report['provenance']['run_id'] != os.environ['GITHUB_RUN_ID']:
        raise ValueError('same scientific dispatch plan required')
    return report


def prepare():
    registration = ci_scope()
    receipt = l.read(ROOT/'data/v7_learning_wave4_fusion_complete_receipt.json')
    if receipt['run_id'] != 48474256338 or not receipt['complete_both5fold']:
        raise ValueError('accepted completed wave4 required; never re-run its finished fits')
    for run_id, expected_sha in SOURCE_SHAS.items():
        actual = l.gh(f'actions/runs/{run_id}')
        expected_conclusion = 'failure' if run_id == 47914936641 else 'success'
        if (actual['head_sha'] != expected_sha or actual['status'] != 'completed' or actual['conclusion'] != expected_conclusion
                or actual['head_branch'] != 'arena/a09b0669-smarty-chumkov' or actual['event'] != 'workflow_dispatch'
                or actual['run_attempt'] != 1):
            raise ValueError('exact already-accepted source run required; run47914936641 retains its proven full5004 initializer despite one later gold-job failure')
    from tools.v7_wave5_augmentation import resolve_source
    try:
        generator_source = resolve_source(); generator_failure = None
    except (OSError, ValueError, TimeoutError) as error:
        # Generator admission cannot suppress the higher-priority independent
        # historical/base/head experiments. No unpinned generation is allowed.
        generator_source = None; generator_failure = {'type': type(error).__name__, 'message': str(error)}
    original = l.read(download('v7-wave3-decision', OUT/'original-decision', run=old.PARENT)/'result.json')
    recipe = original['lanes']['gold-e6-tv0']['recipe']
    if recipe['gold_replay_epochs'] != 6 or recipe['gold_weight'] != 2. or not recipe['goldstyle'] or recipe['gamma'] != 0.:
        raise ValueError('same TV0/e6/CE/w2 recipe, not a newly invented base recipe')
    plan = {'schema': 'v7-wave5-executed-plan-v1', 'provenance': provenance(), 'registration': registration,
        'recipes': {}, 'variants': fusion.VARIANTS, 'conditional_next_wave': fusion.MIXED_VARIANTS,
        'small_initializer': {'run_id': 47914936641, 'artifact': 'v7-wave2-shared-pretrain', 'updates': 5004, 'epochs': 2},
        'base_common_pretrain': {'new_fits': 1, 'epochs': 2, 'pairs': 20016, 'updates': 5004,
            'sections': BASE_SECTIONS, 'section_updates': BASE_SECTION_UPDATES, 'one_optimizer_and_LR_schedule': True},
        'new_historical_system_nodes': 20, 'historical_bases_per_node': 12, 'historical_meta_per_node': 1,
        'new_DL_fits_by_lane': {lane: 20 for lane in NEW_LANES}, 'new_lexical_or_IDF_fits_for_DL': 0,
        'reused_previous_small_fits': 20, 'augmentation_matched_control': 'same parent/alias IDs, schedule/epochs/weights/initializer/seed, but original texts',
        'controls': l.read(ROOT/'data/v7_learning_wave3_complete_receipt.json')['best_bounded_primaryC40'],
        'historical_GBM_reference': l.read(ROOT/'data/v7_learning_wave2_results.json')['GBM_historical_reference'],
        'primary_C_budget': .40, 'sensitivities_not_fallback': [.35, .38], 'verification_frozen': True,
        'paraphraser_source': generator_source, 'paraphraser_source_admission_failure': generator_failure,
        'human_augmentation_review_completed': False, 'augmentation_final_eligibility': False,
        'max_parallel': 10, 'VAL_opened': False, 'held_opened': False, 'all_pass': True}
    for lane in NEW_LANES:
        r = deepcopy(recipe); r['measurement_scope'] = 'wave5-'+lane
        if lane == 'base':
            r['model'] = 'base'
        if lane in {'aug', 'repeat'}:
            r['gold_descendants_per_parent'] = 3
            r['per_parent_gold_weight_held_constant'] = True
        if lane == 'boundary': r['loss'] = 'explicit-start-end-pair-normalized-CE'
        plan['recipes'][lane] = r
    plan['recipes']['small'] = deepcopy(recipe)
    write_json(OUT/'plan/result.json', plan); public(plan, 'wave5-plan')


def historical_population():
    from tools import final_numeric_v6 as n
    parameters = l.read(ROOT/'data/v6_final_numerical_plan.json')
    for name, spec in parameters['sources'].items():
        n.verify_source(spec)  # Old artifact identity only; NOT its closed stage guard/main.
        folder = n.source_folder(name)
        _append_access_record(OUT/'input-access.jsonl', {'phase': 'intent_before_original_historical_system_TRAIN_source',
            **provenance(), 'source': spec, 'VAL_or_held_to_be_opened': False})
        subprocess.run(['gh', 'run', 'download', str(spec['run_id']), '--name', spec['artifact_name'], '--dir', str(folder)], check=True)
    population, _, _, _, _, admission = n.load_population(parameters)
    write_json(OUT/'historical-admission.json', admission)
    return population, parameters


def historical(outer, name):
    from tools.v7_wave5_historical import system
    ci_scope(); plan_source()
    gold, _ = l.load_gold(OUT/'inputs-gold'); chain = nested_graph(gold)['chains'][outer]
    node = chain['refit_A'] if name == 'refit-A' else chain['inner_OOF'][int(name[-1])]
    population, parameters = historical_population()
    if population.gold != gold: raise ValueError('unchanged exact QC gold551/213 required in both systems')
    directory = OUT/f'historical/{outer}/{name}'
    record = system(population, node, directory, parameters)
    report = {'schema': 'v7-wave5-historical-system-complete-v1', 'provenance': provenance(),
        'outer_fold': outer, 'base_node': name, 'new_base_bundles': record['new_base_bundles'],
        'new_base_components': record['new_base_components'], 'new_historical_system_meta_fits': 1,
        'system_record_sha256': sha256(directory/'system-record.json'), 'system_meta_fit': record['system_meta_post_fit'],
        'own_A_ancestor_exclusions_checked': True, 'full551_old_OOF_used_as_features': False,
        'VAL_opened': False, 'held_opened': False, 'all_pass': True}
    write_json(directory/'result.json', report); public(report, f'wave5-historical-{outer}-{name}')


def provision(slot, *, boundary=False):
    from tools.v7_engineering_pilot import provision as fetch, load_native
    from spanver.v7_token_model import build_token_classifier
    from spanver.v7_boundary import build_boundary_classifier
    spec = l.read(ROOT/l.MODEL_AUDIT)['models'][slot]
    folder = OUT/('upstream-'+slot)
    identity = fetch(spec, folder); encoder, tokenizer, _ = load_native(folder)
    return (build_boundary_classifier if boundary else build_token_classifier)(encoder).train(), tokenizer, identity


def configure(lane, plan):
    l.OUT = OUT; l.RECIPE = plan['recipes'][lane]; l.ITERATION = 'wave5-'+lane
    v3.ACTIVE_LANE = 'gold-e6-tv0'
    return l.RECIPE


def progress(lane, outer=None, name=None, section=None):
    def emit(point):
        report = {'schema': 'v7-wave5-training-committed-v1', 'provenance': provenance(), 'lane': lane,
            'outer_fold': outer, 'base_node': name, 'section': section, 'optimizer_updates': point['optimizer_updates'],
            'phase': 'observed_durable_batch_committed', 'point': point, 'actual_optimizer_step': True,
            'quality_result': None, 'VAL_opened': False, 'held_opened': False, 'all_pass': True}
        write_json(OUT/f'progress/{lane}-{outer}-{name}-{section}.json', report)
        try: public(report, f'wave5-train-{lane}-{outer}-{name}-{section}-{point["optimizer_updates"]}')
        except (subprocess.SubprocessError, OSError): pass  # Already durable; NEVER reset training for telemetry.
    return emit


def base_pretrain(section):
    import torch
    from safetensors.torch import load_file, save_file
    from tools.v7_engineering_pilot import configure_cpu, offline
    from tools.v7_wave5_fit import fit
    ci_scope(); plan = plan_source(); recipe = configure('base', plan); configure_cpu(recipe['CPU'])
    directory = OUT/f'base-shared/{section}'; directory.mkdir(parents=True)
    previous = download(f'v7-wave5-base-shared-{section-1}', OUT/'parent-shared') if section else None
    parent = l.read(previous/'result.json') if previous else None
    gold, gold_info = l.load_gold(OUT/'inputs-gold')
    synthetic, _ = l.load_synthetic(OUT/'generation', download=True, pairs=20016)
    retained, isolated = isolate_fit(gold+synthetic, [r['pair_id'] for r in synthetic], [r['pair_id'] for r in gold])
    if len(retained) != 20016: raise ValueError('full exact20k synthetic pretrain, no gold or prefix substitute')
    model, tokenizer, upstream = provision('base')
    initial_head = directory/'initial-head.safetensors'
    if previous:
        if sha256(previous/'initial-head.safetensors') != parent['initial_head_sha256']:
            raise ValueError('same original shared initial head required across all sections')
        shutil.copyfile(previous/'initial-head.safetensors', initial_head)
        model.token_head.load_state_dict(load_file(str(initial_head), device='cpu'), strict=True)
    else: save_file(dict(model.token_head.state_dict()), str(initial_head))
    phases = [{'phase': 'synthetic', 'epochs': 2,
               'members': [{'pair_id': r['pair_id'], 'source': 'synthetic', 'weight': 1.} for r in retained]}]
    resume = None if previous is None else {'fit_report': parent['fit'], 'consumed_path': previous/'fit/consumed-ids.json',
                                           'checkpoint_directory': previous/'fit/checkpoint'}
    with offline():
        trained = fit(model, l.Encoded(retained, tokenizer, directory), phases,
            {'name': 'synthetic-pretrain', 'gold_fit_ids': []}, directory/'fit', recipe=recipe, upstream=upstream,
            inventory=inventory(), input_identity={'gold': gold_info, 'synthetic_isolation': isolated},
            checkpoint=True, resume_from=resume, max_new_updates=BASE_SECTION_UPDATES, progress=progress('base-shared', section=section))
    if trained['optimizer_updates'] != (section+1)*BASE_SECTION_UPDATES or trained['committed_counts']['gold_pairs'] != 0:
        raise ValueError('exact committed base section, same global optimizer schedule required')
    report = {'schema': 'v7-wave5-base-common-section-v1', 'provenance': provenance(), 'section': section,
        'fit': trained, 'upstream': upstream, 'initial_head_sha256': sha256(initial_head),
        'one_optimizer_LR_schedule': True, 'gold_labels_used_for_synthetic_fit': False,
        'VAL_opened': False, 'held_opened': False, 'all_pass': True}
    write_json(directory/'result.json', report); public(report, f'wave5-base-common-{section}')
    if section == BASE_SECTIONS-1:
        if not trained['complete_schedule'] or trained['committed_counts']['synthetic_pairs'] != 40032:
            raise ValueError('full20k*2 base task schedule required, not preflight evidence')
        final = OUT/'base-common'; final.mkdir()
        save_file({k: v.detach().contiguous() for k, v in model.state_dict().items()}, str(final/'model.safetensors'))
        write_json(final/'pretrain.json', {**report, 'model_file': {'sha256': sha256(final/'model.safetensors'),
            'bytes': (final/'model.safetensors').stat().st_size}, 'actual_synthetic_epochs': 2, 'actual_synthetic_updates': 5004})


class EndpointEncoded(l.Encoded):
    def __call__(self, pid):
        import torch
        from spanver.v7_boundary import boundary_labels
        plan, _ = super().__call__(pid)
        row = self.rows[pid]
        labels = boundary_labels(row['model_output'], plan.answer.offsets, row['spans'])
        # Binary membership labels in the parent's input journal are explicitly
        # auxiliary input audit only; these are the ACTUAL fit endpoint targets.
        endpoint_path = self.path.with_name('actual-endpoint-targets.jsonl.gz')
        if not hasattr(self, 'endpoint_written'): self.endpoint_written = set()
        if pid not in self.endpoint_written:
            with gzip.open(endpoint_path, 'ab') as handle: handle.write(canonical({'pair_id': pid, 'start_end_labels': labels})+b'\n')
            self.endpoint_written.add(pid)
        return plan, torch.tensor(labels, dtype=torch.long)


def infer_endpoint(model, encoded, rows):
    from spanver.v7_boundary import aggregate_boundary
    import torch
    model.eval(); scores = {}
    with torch.inference_mode():
        for row in rows:
            plan, _ = encoded(row['pair_id']); probabilities = torch.sigmoid(aggregate_boundary(model, plan))
            scores[row['pair_id']] = {'offsets': list(plan.answer.offsets), 'start_probabilities': probabilities[:, 0].tolist(),
                'end_probabilities': probabilities[:, 1].tolist(), 'window_accounting': plan.audit()}
    return scores


def small_record(outer, name, directory):
    # Exact20 completed TV0/e6 encoder+lexical+IDF fits; their actual journals
    # were ALREADY audited in accepted wave4. Never fit or replay them here.
    path = download(f'v7-wave3-gold-e6-tv0-base-{outer}-{name}', directory, run=old.PARENT)
    packet = l.read(path/'base-result.json'); summary = packet['summary']
    if (not summary['complete_schedule'] or sha256(path/'fit/fit.json') != summary['fit_file_sha256']
            or sha256(path/'base-emissions-and-membership.json') != summary['emissions_sha256']
            or packet['record'] != l.read(path/'base-emissions-and-membership.json')):
        raise ValueError('same actually completed TV0/e6 encoder/lexical/IDF and emissions required')
    return packet['record']


def small_records(outer, directory):
    return {name: small_record(outer, name, Path(directory)/name) for name in NODES}


def fit_population(gold, fitting, children, lane):
    """Strict source-local descendants, plus matched same-ID repeated-text control."""
    if lane not in {'aug', 'repeat'}: return fitting, []
    from spanver.v7_gold_paraphrase import audit_collection
    own = [r for r in children if r['parent_pair_id'] in {p['pair_id'] for p in fitting}]
    audit = audit_collection(fitting, own)
    if lane == 'repeat':
        by_id = {r['pair_id']: r for r in fitting}; repeated = []
        for child in own:
            row = deepcopy(by_id[child['parent_pair_id']]); row['pair_id'] = child['pair_id']
            row.update(parent_pair_id=child['parent_pair_id'], source_dataset='wave5_schedule_matched_original_text_alias_NOT_new_data')
            repeated.append(row)
        own = repeated
    return fitting+own, audit


def base(lane, outer, name, section):
    import torch
    from safetensors.torch import load_file, save_file
    from tools.v7_engineering_pilot import configure_cpu, offline
    from tools.v7_wave5_fit import fit
    from spanver.v7_fit_engine import build_schedule
    ci_scope(); plan = plan_source(); recipe = configure(lane, plan); configure_cpu(recipe['CPU'])
    gold, gold_info = l.load_gold(OUT/'inputs-gold'); chain = nested_graph(gold)['chains'][outer]
    node = chain['refit_A'] if name == 'refit-A' else chain['inner_OOF'][int(name[-1])]
    fitting, isolated = isolate_fit(gold, node['fit_gold_ids'], node['excluded_gold_ids'])
    by_id = {r['pair_id']: r for r in gold}; targets = [by_id[i] for i in node['predict_ids']]
    synthetic, _ = l.load_synthetic(OUT/'generation', download=True, pairs=20016)
    retained, _ = isolate_fit(gold+synthetic, [r['pair_id'] for r in synthetic], [r['pair_id'] for r in gold])
    replay, style = v3.replay_for(gold, retained, fitting, node['excluded_gold_ids'])
    children = []
    if lane in {'aug', 'repeat'}:
        augmented = download('v7-wave5-gold-paraphrases', OUT/'augmentation')
        generation = l.read(augmented/'result.json')
        if sha256(augmented/'children.json') != generation['children_file_sha256'] or generation['human_review_completed']:
            raise ValueError('same provisional source-local augmentation cache; no fabricated human review')
        children = l.read(augmented/'children.json')
    fit_rows, augmentation_audit = fit_population(gold, fitting, children, lane)
    # Original gold + descendants must exclude EVERY C/T ancestor. No global
    # augmentation/IDF/style fit can smuggle those parents back into a node.
    own_ids = {r['pair_id'] for r in fit_rows}; universe = gold+[r for r in fit_rows if r['pair_id'] not in by_id]
    admitted, descendant_isolation = isolate_fit(universe, sorted(own_ids), node['excluded_gold_ids'])
    if {r['pair_id'] for r in admitted} != own_ids: raise ValueError('descendant ancestor crossed own-A boundary')
    fit_rows = sorted(fit_rows, key=lambda r: r['pair_id'])
    gold_weight = recipe['gold_weight']/(4 if lane in {'aug', 'repeat'} else 1)
    phases = [{'phase': 'high_weight_gold_with_synthetic_replay', 'epochs': 6, 'members':
        [{'pair_id': r['pair_id'], 'source': 'gold' if r['pair_id'] in by_id else 'synthetic', 'weight': gold_weight} for r in fit_rows]
        + [{'pair_id': r['pair_id'], 'source': 'synthetic', 'weight': 1.} for r in replay]}]
    pre_path = download('v7-wave5-base-common', OUT/'pretrain') if lane == 'base' else download(
        'v7-wave2-shared-pretrain', OUT/'pretrain', run=47914936641)
    pre = l.read(pre_path/'pretrain.json')
    if sha256(pre_path/'model.safetensors') != pre['model_file']['sha256'] or not pre['fit']['complete_schedule'] or pre['fit']['optimizer_updates'] != 5004:
        raise ValueError('one FULL matching-sized20k2e initializer, not small weights in a base model')
    boundary = lane == 'boundary'; model, tokenizer, upstream = provision('base' if lane == 'base' else 'small', boundary=boundary)
    state = load_file(str(pre_path/'model.safetensors'), device='cpu')
    if boundary:
        encoder_state = {k[len('encoder.'):]: v for k, v in state.items() if k.startswith('encoder.')}
        model.encoder.load_state_dict(encoder_state, strict=True)
    else:
        model.load_state_dict(state, strict=True)
        if l.tensor_sha(model.state_dict()) != pre['fit']['final_model_sha256']: raise ValueError('exact common initializer weights required')
    del state; gc.collect()
    directory = OUT/f'bases/{lane}/{outer}/{name}/section-{section}'; directory.mkdir(parents=True)
    previous = download(f'v7-wave5-{lane}-base-{outer}-{name}-prefix', OUT/'parent-base') if section else None
    if boundary:
        initial_head = directory/'initial-head.safetensors'
        if previous:
            parent = l.read(previous/'prefix-result.json')
            if sha256(previous/'initial-head.safetensors') != parent['initial_head_sha256']: raise ValueError('same start/end head initialization required')
            shutil.copyfile(previous/'initial-head.safetensors', initial_head)
            model.token_head.load_state_dict(load_file(str(initial_head), device='cpu'), strict=True)
        else: save_file(dict(model.token_head.state_dict()), str(initial_head))
    torch.manual_seed(l.SEED+100*outer+(0 if name == 'refit-A' else int(name[-1])+1))
    encoded = (EndpointEncoded if boundary else l.Encoded)(gold+[r for r in fit_rows if r['pair_id'] not in by_id]+replay, tokenizer, directory)
    _, schedule = build_schedule(phases, effective_batch_size=recipe['effective_batch_size'], seed=l.SEED)
    parent = l.read(previous/'prefix-result.json') if previous else None
    resume = None if previous is None else {'fit_report': parent['fit'], 'consumed_path': previous/'fit/consumed-ids.json',
                                           'checkpoint_directory': previous/'fit/checkpoint'}
    identity = {'gold': gold_info, 'pretrain_model': pre['model_file'], 'own_A_isolation': isolated,
        'descendant_isolation': descendant_isolation, 'fit_input_sha256': digest(fit_rows), 'style_sha256': digest(style)}
    with offline():
        fitted = fit(model, encoded, phases, {'name': f'wave5-{lane}-{outer}-{name}', **node}, directory/'fit',
            recipe=recipe, upstream=upstream, inventory=inventory(), input_identity=identity, boundary=boundary,
            checkpoint=section == 0, resume_from=resume, max_new_updates=math.ceil(schedule['total_optimizer_updates']/2) if section == 0 else None,
            progress=progress(lane, outer, name, section))
        write_json(directory/'style-audit.json', style); write_json(directory/'actual-replay.json', replay)
        write_json(directory/'augmentation-audit.json', augmentation_audit)
        if section == 0:
            prefix = {'fit': fitted, 'initial_head_sha256': sha256(directory/'initial-head.safetensors') if boundary else None,
                      'complete_schedule': False, 'new_fit_count': 1, 'not_a_quality_result': True}
            write_json(directory/'prefix-result.json', prefix)
            return
        if not fitted['complete_schedule'] or fitted['consumed_unique_gold_pairs'] != len(fitting):
            raise ValueError('complete six own-A gold epochs, never a successful prefix as a full fit')
        encoder = infer_endpoint(model, encoded, targets) if boundary else l.infer(model, encoded, targets)
        lexical_record = small_record(outer, name, OUT/'small-source')
        if lexical_record['node'] != node: raise ValueError('reused lexical/IDF must match exact own-A fit node')
        if name == 'refit-A': save_file({k: v.detach().contiguous() for k, v in model.state_dict().items()}, str(directory/'refit-model.safetensors'))
    record = {'inner_fold': None if name == 'refit-A' else int(name[-1]), 'node': node,
        'fit_gold_ids': {k: node['fit_gold_ids'] for k in ('encoder', 'lexical', 'idf')},
        'shared_pretrain_gold_labels_used': False, 'scores': {'encoder': encoder, 'lexical': lexical_record['scores']['lexical']},
        'native_lexical': lexical_record['native_lexical'], 'new_lexical_or_IDF_fits': 0,
        'descendant_ancestor_exclusions': descendant_isolation, 'augmentation_audit': augmentation_audit}
    write_json(directory/'base-emissions-and-membership.json', record)
    summary = {'complete_schedule': True, 'optimizer_updates': fitted['optimizer_updates'],
        'completed_epochs_by_phase': fitted['completed_epochs_by_phase'], 'final_model_sha256': fitted['final_model_sha256'],
        'first_actual_commit': parent['fit']['first_new_durable_batch_committed'],
        'first_actual_commit_after_handoff': fitted['first_new_durable_batch_committed'],
        'last_actual_commit': fitted['last_durable_batch_committed'], 'fit_file_sha256': sha256(directory/'fit/fit.json'),
        'emissions_sha256': sha256(directory/'base-emissions-and-membership.json'), 'augmentation_human_review_completed': False if lane == 'aug' else None,
        'new_lexical_or_IDF_fits': 0, 'same_global_gold_schedule_across_two_sections': True}
    write_json(directory/'base-result.json', {'record': record, 'summary': summary})
    public({'schema': 'v7-wave5-base-complete-v1', 'provenance': provenance(), 'lane': lane, 'outer_fold': outer,
        'base_node': name, 'summary': summary, 'VAL_opened': False, 'held_opened': False, 'all_pass': True}, f'wave5-base-{lane}-{outer}-{name}')


def augmentation():
    from tools.v7_wave5_augmentation import generate
    ci_scope(); plan = plan_source()
    if plan['paraphraser_source'] is None:
        raise ValueError('generator immutable-source/license admission failed BEFORE gold IO: '+str(plan['paraphraser_source_admission_failure']))
    gold, _ = l.load_gold(OUT/'inputs-gold')
    report = generate(gold, OUT/'augmentation', OUT/'paraphraser-source', plan['recipes']['aug']['CPU'], plan['paraphraser_source'])
    public(report, 'wave5-gold-paraphrases')


def load_records(view, outer):
    if view == 'small': return small_records(outer, OUT/f'records/{view}/{outer}')
    result = {}
    for name in NODES:
        path = download(f'v7-wave5-{view}-base-{outer}-{name}', OUT/f'records/{view}/{outer}/{name}')
        packet = l.read(path/'base-result.json'); summary = packet['summary']
        if (not summary['complete_schedule'] or sha256(path/'fit/fit.json') != summary['fit_file_sha256']
                or sha256(path/'base-emissions-and-membership.json') != summary['emissions_sha256']
                or packet['record'] != l.read(path/'base-emissions-and-membership.json')):
            raise ValueError('same actually completed new-arm fit and emissions required')
        result[name] = packet['record']
    return result


def arm_specs(variant):
    eligible = variant not in {'gold-augmentation', 'gold-repeat-control'}
    return expand_specs({variant+'__'+objective: {'source': variant, 'geometry': 'native', 'objective': objective,
        'category': 'new-wave5-lever', 'decoder_family': 'no_unit_merge',
        'eligible_for_final_ensemble': eligible and objective == 'fpr_budget',
        'human_review_pending': variant == 'gold-augmentation'} for objective in ('fpr_budget', 'max_span_f1')})


def fold(variant, outer):
    import numpy as np
    from spanver.v7_stacking import validate_exclusions
    from spanver import v7_candidate_stacking as native
    ci_scope(); plan = plan_source(); spec = fusion.ALL_VARIANTS[variant]
    gold, _ = l.load_gold(OUT/'inputs-gold'); chain = nested_graph(gold)['chains'][outer]; by_id = {r['pair_id']: r for r in gold}
    fitting = [by_id[i] for i in chain['A_fit_ids']]; calibration = [by_id[i] for i in chain['C_calibration_ids']]
    targets = [by_id[i] for i in chain['outer_target_ids']]; predicted = [by_id[i] for i in chain['refit_A']['predict_ids']]
    records = {view: load_records(view, outer) for view in spec['views']}; refits = {view: r['refit-A'] for view, r in records.items()}
    validations = {}
    for view, values in records.items():
        # Endpoint emissions have no invented membership probabilities; validate
        # the SAME fit/IDF/lexical memberships, separately from their score type.
        if view != 'boundary':
            validations[view] = validate_exclusions(gold, chain, [values[f'inner-{i}'] for i in range(3)],
                {k: v for k, v in values['refit-A'].items() if k in ('fit_gold_ids', 'shared_pretrain_gold_labels_used', 'scores')})
        else:
            fusion.indexed_records([values[f'inner-{i}'] for i in range(3)])
            validations[view] = {'explicit_endpoint_memberships_checked': True}
    systems = None
    if spec['system']:
        systems = {}
        for name in NODES:
            path = download(f'v7-wave5-historical-{outer}-{name}', OUT/f'system-records/{outer}/{name}')
            report = l.read(path/'result.json')
            if sha256(path/'system-record.json') != report['system_record_sha256']: raise ValueError('full historical system record bytes differ')
            systems[name] = l.read(path/'system-record.json')
            if systems[name]['node'] != (chain['refit_A'] if name == 'refit-A' else chain['inner_OOF'][int(name[-1])]):
                raise ValueError('full historical system must share current exact5x3 own-A exclusions')
    directory = OUT/f'folds/{variant}/{outer}'; directory.mkdir(parents=True)
    head, matrix = fusion.fit_meta(fitting, {v: [r[f'inner-{i}'] for i in range(3)] for v, r in records.items()},
                                 [systems[f'inner-{i}'] for i in range(3)] if systems else None, variant)
    write_json(directory/'head.json', head); np.savez_compressed(directory/'A-inner-matrix.npz', **matrix)
    fit_witness = {'schema': 'v7-wave5-meta-post-fit-v1', 'provenance': provenance(), 'variant': variant, 'outer_fold': outer,
        'phase': 'actual_meta_fit_completed', 'iterations_completed': head['iterations_completed'],
        'fit_A_pairs': head['fit_A_pairs'], 'fit_candidates': head['fit_candidates'], 'head_sha256': sha256(directory/'head.json'),
        'matrix_sha256': sha256(directory/'A-inner-matrix.npz'), 'C_or_T_used_for_fit': False,
        'historical_full_system_included': spec['system'], 'new_encoder_updates_in_meta_job': 0, 'all_pass': True}
    write_json(directory/'actual-meta-fit.json', fit_witness); public(fit_witness, f'wave5-meta-{variant}-{outer}')
    scores = fusion.apply_meta(predicted, {v: r['scores']['encoder'] for v, r in refits.items()},
        refits[spec['views'][0]]['native_lexical'], systems['refit-A']['system_scores'] if systems else None, head)
    specs = arm_specs(variant); predictions = {}; policies = {}; grid_receipts = {}
    source_scores = {variant: scores}
    if variant == 'gbm-small':
        source_scores['historical-rebuilt-risk-native-decoder-only'] = systems['refit-A']['system_scores']
        specs.update(expand_specs({'historical-rebuilt-risk-native-decoder-only__fpr_budget': {'source': 'historical-rebuilt-risk-native-decoder-only',
            'geometry': 'native', 'objective': 'fpr_budget', 'category': 'matched-system-control',
            'decoder_family': 'no_unit_merge', 'eligible_for_final_ensemble': False}}))
    for source, values in source_scores.items():
        v3.w.native_choose(calibration, values, directory/'calibration'/source, configs=native.CONFIGS)
        candidates, totals, order, hashes = b.cached_grid(directory, source, 'native')
        if order != chain['C_calibration_ids']: raise ValueError('C ONLY selects policy, never A/T/VAL')
        grid_receipts[source] = hashes
        for arm, description in specs.items():
            if description['source'] != source: continue
            policy = select_policy(candidates, totals, geometry='native', family='no_unit_merge', budget=description['calibration_budget'])
            policies[arm] = policy
            predictions[arm] = {r['pair_id']: native.decode_policy(r['model_output'], values[r['pair_id']], policy) for r in targets}
    controls = download(f'v7-wave3-budget40-gold-e6-tv0-outer-{outer}', OUT/f'controls/{outer}', run=old.BUDGET_RUN)
    control_report = l.read(controls/'fold-result.json')
    if (control_report['outer_fold'] != outer or control_report['lane'] != 'gold-e6-tv0' or not control_report['all_pass']
            or str(control_report['provenance']['run_id']) != str(old.BUDGET_RUN)
            or control_report['provenance']['sha'] != SOURCE_SHAS[old.BUDGET_RUN]):
        raise ValueError('unchanged exact-source completed previous-best and lexical controls required')
    old_predictions = l.read(controls/'T-predictions.json')
    for name, control in old.CONTROLS.items():
        predictions[name] = old_predictions[control]
        specs[name] = {'source': name, 'geometry': 'native', 'objective': 'fpr_budget', 'calibration_budget': .40,
            'category': 'frozen-control', 'eligible_for_final_ensemble': False, 'selection_role': 'control_only'}
    points = b.measure(targets, predictions, specs, directory/'metrics')
    write_json(directory/'T-predictions.json', predictions); write_json(directory/'C-selected-policies.json', policies)
    write_json(directory/'executed-DAG.json', chain); write_json(directory/'C-T-emissions.json', source_scores)
    report = {'schema': 'v7-wave5-fold-v1', 'provenance': provenance(), 'lane': variant, 'outer_fold': outer,
        'arms': points, 'actual_meta_fit': fit_witness, 'graph_validations': validations, 'C_grid_files': grid_receipts,
        'human_augmentation_review_completed': False if variant == 'gold-augmentation' else None,
        'historical_GBM_reference': plan['historical_GBM_reference'], 'historical_reference_is_not_paired': True,
        'VAL_opened': False, 'held_opened': False, 'all_pass': True}
    write_json(directory/'fold-result.json', report); public(report, f'wave5-fold-{variant}-{outer}')


def collect(scope):
    from tools.v7_wave5_collect import collect as execute
    ci_scope(); execute(scope)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=('prepare', 'historical', 'base-pretrain', 'augmentation', 'base', 'fold', 'collect', 'val-fold', 'val-collect'), required=True)
    parser.add_argument('--lane', choices=NEW_LANES); parser.add_argument('--fold', type=int, choices=range(5))
    parser.add_argument('--node', choices=NODES); parser.add_argument('--section', type=int, choices=range(BASE_SECTIONS))
    parser.add_argument('--variant', choices=tuple(fusion.ALL_VARIANTS)); parser.add_argument('--scope', choices=('first', 'wave5', 'mixed'), default='wave5')
    args = parser.parse_args()
    try:
        if args.stage == 'prepare': return prepare()
        if args.stage == 'historical': return historical(args.fold, args.node)
        if args.stage == 'base-pretrain': return base_pretrain(args.section)
        if args.stage == 'augmentation': return augmentation()
        if args.stage == 'base': return base(args.lane, args.fold, args.node, args.section)
        if args.stage == 'fold': return fold(args.variant, args.fold)
        if args.stage == 'collect': return collect(args.scope)
        from tools.v7_wave5_val import fold as val_fold, collect as val_collect
        ci_scope(allow_val=True)
        return val_fold(args.fold) if args.stage == 'val-fold' else val_collect()
    except BaseException:
        (OUT/'failure').mkdir(parents=True, exist_ok=True)
        (OUT/'failure/traceback.txt').write_text(traceback.format_exc()); raise


if __name__ == '__main__': main()
