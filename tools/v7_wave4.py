# SPDX-License-Identifier: MIT
"""Conditional wave4 science, after COMPLETE bounded wave3; never a timer.

One new full20k*3 schedule, with one optimizer/scheduler/RNG stream across six
CI checkpoint sections. No 2+1 optimizer restart, architecture change or held
access. Low/incomplete wave3 branches do not execute this training program.
"""
import argparse
import gc
import json
import os
from pathlib import Path
import shutil
import sys
import traceback

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import v7_learning as l, v7_wave2 as w, v7_wave3 as v3
from tools import v7_wave3_budget40 as budget
from tools.protocol_common import provenance, sha256, write_json
from spanver.v7_inputs import isolate_fit, nested_graph, digest
from spanver.v7_budget_selection import bounded_candidates, winner_key

OUT = ROOT / 'out/v7-wave4'


def public(report, name):
    l.OUT = OUT; l.public(report, name)


def configure(*, shared=False):
    path = budget.download('v7-wave4-plan', OUT / 'plan')
    plan = l.read(path / 'wave4-plan.json')
    if not plan['wave4_training'] or not plan['wave3_complete']:
        raise ValueError('wave4 training is not authorized by complete bounded wave3')
    l.OUT = w.OUT = OUT
    l.RECIPE = plan['shared_recipe'] if shared else plan['recipe']
    l.ITERATION = 'wave4-global3e' if shared else 'wave4-best-combined'
    v3.ACTIVE_LANE = 'gold-e6-tv0' if plan['TV0_replay'] else 'wave4-original-replay'
    w.replay_for = v3.replay_for
    return plan


def progress(node, section=None, *, journal):
    def committed(point):
        report = {'schema': 'v7-wave4-committed-progress-v1', 'provenance': provenance(), 'node': node,
                  'section': section, 'optimizer_updates': point['optimizer_updates'], 'point': point,
                  'actual_committed_engine_step': True, 'VAL_opened': False, 'held_opened': False, 'all_pass': True}
        if point['optimizer_updates'] == point['section_start_batch'] + 1:
            # Read the engine's already-fsynced commit, not an intent/status.
            with Path(journal).open() as handle:
                commits = [event for line in handle if (event := json.loads(line)).get('phase') == 'batch_committed']
            report['first_new_durable_batch_committed'] = commits[-1]
            report['fit_journal_sha256_at_witness'] = sha256(journal)
        try:
            public(report, f'wave4-{node}-{section}-{point["optimizer_updates"]}')
        except Exception:
            pass
        print(json.dumps(report), flush=True)
    return committed


def pretrain(section):
    from safetensors.torch import load_file, save_file
    from tools.v7_engineering_pilot import offline
    plan = configure(shared=True)
    directory = OUT / f'shared/section-{section}'; directory.mkdir(parents=True)
    previous = budget.download(f'v7-wave4-shared-section-{section-1}', OUT / 'parent') if section else None
    parent = l.read(previous / 'section-result.json') if previous else None
    gold, gold_info = l.load_gold(OUT / 'inputs-gold')
    synthetic, _ = l.load_synthetic(OUT / 'generation', download=True, pairs=20016)
    retained, isolation = isolate_fit(gold + synthetic, [r['pair_id'] for r in synthetic], [r['pair_id'] for r in gold])
    model, tokenizer, upstream = l.provision_small()
    initial = directory / 'initial-model.safetensors'
    if previous:
        shutil.copyfile(previous / 'initial-model.safetensors', initial)
        model.load_state_dict(load_file(str(initial), device='cpu'), strict=True)
    else:
        save_file({n: t.detach().contiguous() for n, t in model.state_dict().items()}, str(initial))
    encoded = l.Encoded(retained, tokenizer, directory)
    phases = [{'phase': 'synthetic', 'epochs': 3,
               'members': [{'pair_id': r['pair_id'], 'source': 'synthetic', 'weight': 1.} for r in retained]}]
    identity = {'gold': gold_info, 'synthetic_isolation_from_all_gold': isolation,
                'generation_report_sha256': sha256(ROOT / l.SYNTHETIC_SOURCES[20016]['report'])}
    resume = None if not previous else {'fit_report': parent['fit'], 'consumed_path': previous / 'fit/consumed-ids.json',
                                       'checkpoint_directory': previous / 'fit/checkpoint'}
    with offline():
        fit = l.fit(model, encoded, phases, {'name': 'synthetic-pretrain', 'gold_fit_ids': []}, directory / 'fit',
                    seconds=None, input_identity=identity, checkpoint=True, resume_from=resume,
                    max_new_updates=1251, progress=progress('shared-global3e', section, journal=directory / 'fit/fit-journal.jsonl'))
    if fit['optimizer_updates'] != (section + 1) * 1251 or fit['committed_counts']['gold_pairs'] != 0:
        raise ValueError('all global3epoch section updates required, no gold or restarted prefix')
    report = {'schema': 'v7-wave4-pretrain-section-v1', 'provenance': provenance(), 'section': section,
              'fit': fit, 'recipe': l.RECIPE, 'initial_model_sha256': sha256(initial),
              'ONE_global_optimizer_scheduler_schedule': True, 'optimizer_reset_at_epoch2': False,
              'input_journal_sha256': w.copy_provenance(directory),
              'VAL_opened': False, 'held_opened': False, 'all_pass': True}
    write_json(directory / 'section-result.json', report); public(report, f'wave4-pretrain-{section}')
    if section == 5:
        if not fit['complete_schedule'] or fit['committed_counts']['synthetic_pairs'] != 60048:
            raise ValueError('full20016x3 global schedule required')
        final = OUT / 'shared-pretrain'; final.mkdir(parents=True)
        save_file({n: t.detach().contiguous() for n, t in model.state_dict().items()}, str(final / 'model.safetensors'))
        common = {**report, 'schema': 'v7-wave4-shared-pretrain-v1', 'upstream': upstream, 'inputs': identity,
                  'model_file': {'sha256': sha256(final / 'model.safetensors'), 'bytes': (final / 'model.safetensors').stat().st_size},
                  'actual_epochs': 3, 'actual_updates': 7506, 'unique_synthetic_pairs': 20016,
                  'actual_synthetic_presentations': 60048, 'gold_labels_used_for_synthetic_fit': False}
        write_json(final / 'pretrain.json', common); public(common, 'wave4-shared-pretrain')


def base(outer, node_name):
    plan = configure()
    directory = budget.download('v7-wave4-shared-pretrain', OUT / 'pretrain')
    pre = l.read(directory / 'pretrain.json')
    if sha256(directory / 'model.safetensors') != pre['model_file']['sha256']:
        raise ValueError('one shared full3epoch initializer required for every base')
    gold, _ = l.load_gold(OUT / 'inputs-gold')
    retained, _ = l.load_synthetic(OUT / 'generation', download=True, pairs=20016)
    retained, _ = isolate_fit(gold + retained, [r['pair_id'] for r in retained], [r['pair_id'] for r in gold])
    chain = nested_graph(gold)['chains'][outer]
    inner = None if node_name == 'refit-A' else int(node_name[-1])
    node = chain['refit_A'] if inner is None else chain['inner_OOF'][inner]
    fitting, _ = isolate_fit(gold, node['fit_gold_ids'], node['excluded_gold_ids'])
    style = None
    if l.RECIPE['goldstyle']:
        _, audit = w.replay_for(gold, retained, fitting, node['excluded_gold_ids'])
        style = {'style_views': [{'outer_fold': outer, 'inner_fold': inner, 'fit_A_pairs': len(fitting), 'style_audit_sha256': digest(audit)}]}
    unused, tokenizer, _ = l.provision_small(); del unused; gc.collect()
    directory = OUT / f'bases/{outer}/{node_name}'
    numerical_fit = l.fit
    def measured_fit(*args, **kwargs):
        kwargs['progress'] = progress(f'outer-{outer}-{node_name}', journal=directory / 'fit/fit-journal.jsonl')
        return numerical_fit(*args, **kwargs)
    l.fit = measured_fit
    record, summary = w.fit_base(gold, retained, chain, node, pre, tokenizer, directory, inner=inner, style_admission=style)
    write_json(directory / 'base-result.json', {'record': record, 'summary': summary,
        'input_journal_sha256': w.copy_provenance(directory)})
    public({'schema': 'v7-wave4-base-v1', 'provenance': provenance(), 'outer_fold': outer, 'base_node': node_name,
            'summary': summary, 'VAL_opened': False, 'held_opened': False, 'all_pass': True}, f'wave4-base-{outer}-{node_name}')


def fold(outer):
    import numpy as np
    from spanver.v7_stacking import validate_exclusions, fit_meta, apply_meta
    from spanver import v7_candidate_stacking as native
    plan = configure(); v3.STRONG = True
    gold, _ = l.load_gold(OUT / 'inputs-gold'); chain = nested_graph(gold)['chains'][outer]
    directory = OUT / f'folds/{outer}'; directory.mkdir(parents=True)
    bases = {}
    for name in ('refit-A', 'inner-0', 'inner-1', 'inner-2'):
        path = budget.download(f'v7-wave4-base-{outer}-{name}', OUT / f'bases/{outer}/{name}')
        bases[name] = l.read(path / 'base-result.json')
    refit = bases['refit-A']['record']; records = [bases[f'inner-{i}']['record'] for i in range(3)]
    valid = validate_exclusions(gold, chain, records, {k: v for k, v in refit.items() if k in ('fit_gold_ids', 'shared_pretrain_gold_labels_used', 'scores')})
    by_id = {r['pair_id']: r for r in gold}
    fitting = [by_id[i] for i in chain['A_fit_ids']]
    calibration = [by_id[i] for i in chain['C_calibration_ids']]
    targets = [by_id[i] for i in chain['outer_target_ids']]
    predicted = [by_id[i] for i in chain['refit_A']['predict_ids']]
    head, matrix = fit_meta(fitting, records)
    write_json(directory / 'token-meta-head.json', head)
    np.savez_compressed(directory / 'token-A-inner-matrix.npz', **matrix)
    sources = {'stack_token_inner_OOF': apply_meta(refit['scores']['encoder'], refit['scores']['lexical'], head),
               'lexical_native_only': refit['native_lexical']}
    original_parameters = native.PARAMETERS
    for source, include_DL, parameters in (('stack_native_inner_OOF_GBM', True, original_parameters),
            ('stack_native_lexical_geometry_no_DL', False, original_parameters),
            ('stack_native_stronger_inner_OOF', True, v3.STRONGER)):
        try:
            native.PARAMETERS = parameters
            head, matrix = native.fit_meta(fitting, records, include_DL=include_DL)
            write_json(directory / (source + '-head.json'), head)
            np.savez_compressed(directory / (source + '-A-inner-matrix.npz'), **matrix)
            sources[source] = native.apply_meta(predicted, refit['scores']['encoder'], refit['native_lexical'], head)
        finally:
            native.PARAMETERS = original_parameters
    for spec in v3.specs().values():
        source = spec['source']
        if source in sources:
            continue
        weight = spec['lexical_weight']
        sources[source] = {pid: {'offsets': score['offsets'], 'probabilities': [(1-weight)*a+weight*b for a, b in
            zip(score['probabilities'], refit['scores']['lexical'][pid]['probabilities'])]} for pid, score in refit['scores']['encoder'].items()}
    v3.calibrate(fitting, calibration, targets, sources, refit['scores']['encoder'], directory)
    specs, policies, predictions, receipts = budget.reselect_frozen(directory, targets, sources, v3.specs(), chain['C_calibration_ids'])
    points = budget.measure(targets, predictions, specs, directory / 'metrics')
    write_json(directory / 'T-predictions.json', predictions); write_json(directory / 'C-selected-policies.json', policies)
    write_json(directory / 'executed-DAG.json', chain)
    report = {'schema': 'v7-wave4-fold-v1', 'provenance': provenance(), 'outer_fold': outer, 'lane': 'wave4-best',
              'arms': points, 'actual_base_counts': {k: b['summary'] for k, b in bases.items()}, 'graph_validation': valid,
              'C_grid_files': receipts, 'input_journal_sha256': w.copy_provenance(directory), 'VAL_opened': False, 'held_opened': False, 'all_pass': True}
    write_json(directory / 'fold-result.json', report); public(report, f'wave4-outer-{outer}')


def collect():
    plan = configure(); gold, _ = l.load_gold(OUT / 'inputs-gold')
    available = budget.artifacts(os.environ['GITHUB_RUN_ID']); predictions = {}; policies = {}; completed = []; specs = None
    for outer in range(5):
        name = f'v7-wave4-outer-{outer}'
        if name not in available:
            continue
        path = budget.download(name, OUT / f'collected/{outer}')
        if not (path / 'fold-result.json').is_file():
            continue
        report = l.read(path / 'fold-result.json'); specs = {a: p['specification'] for a, p in report['arms'].items()}
        completed.append(outer); policies[str(outer)] = l.read(path / 'C-selected-policies.json')
        for arm, values in l.read(path / 'T-predictions.json').items():
            current = predictions.setdefault(arm, {})
            if set(current) & set(values):
                raise ValueError('duplicate outer targets cannot count as full OOF')
            current.update(values)
    evaluated = [r for r in gold if predictions and r['pair_id'] in predictions[next(iter(predictions))]]
    points = budget.measure(evaluated, predictions, specs or {}, OUT / 'OOF/metrics', bootstrap=True) if evaluated else {}
    summary = {'lane': 'wave4-best', 'complete_five_fold_OOF': completed == list(range(5)) and len(evaluated) == 551,
               'OOF_pairs': len(evaluated), 'OOF_spans': sum(len(r['spans']) for r in evaluated), 'arms': points}
    eligible = bounded_candidates([summary], allowed=lambda s: s['source'] == plan['primary_source']
        and s.get('decoder_family', 'joint') == plan['primary_decoder_family'])
    best = max(eligible, key=winner_key) if eligible else None
    authorize = summary['complete_five_fold_OOF'] and best is not None and best['SpanF1'] > .372 and best['tokenFPR'] <= .40
    report = {'schema': 'v7-wave4-OOF-v1', 'provenance': provenance(), 'summary': summary, 'best_bounded_arm': best,
              'wave3_best_control': plan['wave3_best_bounded'],
              'wave2_best_control': l.read(ROOT / 'data/v7_learning_wave2_results.json')['profiles']['wave2-ce-w2-e6-goldstyle']['arms']['stack_native_inner_OOF_GBM__fpr_budget'],
              'GBM_anchor': l.read(ROOT / 'data/v7_learning_wave2_results.json')['GBM_historical_reference'],
              'VAL_authorized': bool(authorize), 'VAL_opened': False, 'held_opened': False, 'all_pass': True}
    write_json(OUT / 'OOF/result.json', report); write_json(OUT / 'OOF/OOF-predictions.json', predictions)
    freeze = {'schema': 'v7-wave4-frozen-VAL-candidate-v1', 'provenance': provenance(), 'complete_wave3': summary['complete_five_fold_OOF'],
              'VAL_authorized': bool(authorize), 'winner': best, 'source_run_id': int(os.environ['GITHUB_RUN_ID']),
              'policies': {fold: values[best['arm']] for fold, values in policies.items()} if best else {},
              'recipe': plan['recipe'], 'wave': 'wave4', 'VAL_selection_or_tuning': False, 'held_authorized': False,
              'routing': 'sha256(document_text) modulo5; frozen five outer models; NOT full551 refit'}
    write_json(OUT / 'OOF/VAL-freeze.json', freeze)
    lines = ['# V7 — wave4 / полные3эпохи, один optimizer schedule', '',
             '|Scope|Arm|SpanF1|actual tokenFPR|Span TP–FP–FN|FPR≤.40|', '|---|---|---:|---:|---|---|']
    lines.append(budget.table_row('Wave3 best control', plan['wave3_best_bounded']['arm'], plan['wave3_best_bounded']))
    for arm, p in points.items():
        lines.append(budget.table_row('FULL5' if summary['complete_five_fold_OOF'] else 'PARTIAL', arm, p))
    (OUT / 'OOF/RESULTS.md').write_text('\n'.join(lines) + '\n')
    w.output('VAL_authorized', 'true' if authorize else 'false'); public(report, 'wave4-OOF')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage', choices=('pretrain', 'base', 'fold', 'collect'), required=True)
    p.add_argument('--section', type=int, choices=range(6)); p.add_argument('--fold', type=int, choices=range(5))
    p.add_argument('--node', choices=('refit-A', 'inner-0', 'inner-1', 'inner-2'))
    args = p.parse_args()
    try:
        if args.stage == 'pretrain': return pretrain(args.section)
        if args.stage == 'base': return base(args.fold, args.node)
        if args.stage == 'fold': return fold(args.fold)
        return collect()
    except BaseException:
        (OUT / 'failure').mkdir(parents=True, exist_ok=True)
        (OUT / 'failure/traceback.txt').write_text(traceback.format_exc()); raise


if __name__ == '__main__':
    main()
