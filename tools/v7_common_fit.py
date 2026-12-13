# SPDX-License-Identifier: MIT
"""Common-wave driver around the UNCHANGED MIL engine/checkpoint readers.

The treatment and two controls share the baseline-only loss class weight,
initializer, RNG seed, all slot positions/weights and the global LR schedule.
Actual answer-token/window counters are retained, not asserted equal. Sections
are durable handoffs of ONE fit, never resets or checkpoint/metric selection.
This low-level numerical driver is not a task authorization/CLI.
"""
import gc
import math
from pathlib import Path
import time

from spanver import v7_common_schedule as slots
from spanver.v7_inputs import digest
from tools.protocol_common import provenance, sha256, write_json


def fit(model, encoded, slot_plan, node, directory, *, recipe, upstream, inventory, input_identity,
        reference, rng_seed, resume_from=None, max_new_updates=128, progress=None):
    import torch
    from spanver.v7_fit_engine import MILFitEngine, build_schedule
    from tools import v7_learning as l
    from tools.v7_checkpoint import save_checkpoint
    slots.validate_config(recipe['common_schedule'])
    if (reference.get('supplemental_labels_used') is not False
            or reference.get('shared_across_all_new_lanes') is not True
            or type(reference.get('positive_weight')) not in (int, float)
            or not 1 <= reference['positive_weight'] <= 20
            or type(max_new_updates) is not int or max_new_updates < 1 or type(rng_seed) is not int):
        raise ValueError('shared baseline-only class weight and explicit common section budget required')
    phases = slot_plan['phases']
    batches, schedule = build_schedule(phases, effective_batch_size=slots.CONFIG['effective_batch_size'], seed=slots.CONFIG['seed'])
    if schedule != slot_plan['schedule']:
        raise ValueError('exact common matched slot schedule required')
    directory = Path(directory); directory.mkdir(parents=True, exist_ok=False)
    model.train(); write_json(directory / 'membership.json', {'node': node, 'phases': phases})
    initial_sha = l.tensor_sha(model.state_dict())
    probe_names = [next(n for n, p in model.named_parameters() if n.startswith(prefix) and p.ndim == 2)
                   for prefix in ('encoder.layers.0.', f'encoder.layers.{len(model.encoder.layers)-1}.', 'token_head.')]
    binding = {'numerical_plan_sha256': digest(recipe), 'source_inventory_sha256': digest(inventory),
        'initial_model_sha256': initial_sha,
        'tokenizer_sha256': digest({k: v for k, v in upstream['files'].items() if k.startswith(('tokenizer', 'special_tokens'))}),
        'data_admission_sha256': digest(input_identity), 'fit_membership_sha256': digest(phases), 'graph_node_sha256': digest(node)}
    opt = slots.CONFIG['optimizer']; lr = slots.CONFIG['scheduler']
    optimizer = torch.optim.AdamW([
        {'params': list(model.encoder.parameters()), 'lr': opt['encoder_lr']},
        {'params': list(model.token_head.parameters()), 'lr': opt['token_head_lr']}],
        weight_decay=opt['weight_decay'], foreach=False, fused=False, capturable=False, differentiable=False)
    warmup = max(1, math.ceil(len(batches) * lr['warmup_fraction']))
    scheduler = torch.optim.lr_scheduler.SequentialLR(optimizer, schedulers=[
        torch.optim.lr_scheduler.LinearLR(optimizer, start_factor=lr['warmup_start_factor'], end_factor=1., total_iters=warmup),
        torch.optim.lr_scheduler.LinearLR(optimizer, start_factor=1., end_factor=lr['final_factor'], total_iters=max(1, len(batches)-warmup))], milestones=[warmup])
    engine = MILFitEngine(model, optimizer, scheduler, phases, effective_batch_size=slots.CONFIG['effective_batch_size'],
        seed=slots.CONFIG['seed'], binding=binding, gamma=slots.CONFIG['gamma'], positive_weight=reference['positive_weight'],
        max_grad_norm=opt['max_grad_norm'])
    consumed, inherited_seconds, continuations, lr_trace = {}, 0., [], []
    if resume_from is not None:
        from tools.v7_runtime_continuation import resume
        parent = resume_from['fit_report']; path = Path(resume_from['consumed_path'])
        if (parent['schedule'] != schedule or parent['binding'] != binding
                or parent['reference_class_weight'] != reference or parent['rng_seed'] != rng_seed
                or sha256(path) != parent['consumed_file_sha256']):
            raise ValueError('unchanged common global model/data/class-weight/optimizer/LR lifecycle required')
        consumed = l.read(path)
        lr_trace = l.read(Path(resume_from['lr_trace_path']))
        if (digest(consumed) != parent['consumed_identity_sha256']
                or digest(lr_trace) != parent['actual_LR_trace_sha256'] or len(lr_trace) != parent['optimizer_updates']):
            raise ValueError('parent common consumed/LR ledgers differ')
        continuation = resume(engine, resume_from['checkpoint_directory'],
            expected_manifest_sha256=parent['checkpoint']['manifest_sha256'],
            expected_parent_signature_sha256=parent['checkpoint']['manifest']['signature_sha256'])
        if engine.cursor != parent['optimizer_updates'] or consumed != {m.pair_id: m.source for b in batches[:engine.cursor] for m in b.members}:
            engine.abort(); raise ValueError('exact committed alias prefix required; never restart optimizer')
        continuations = parent['cross_job_continuations'] + [continuation]
        inherited_seconds = parent['training_seconds']
        l.append_fit_event(directory / 'fit-journal.jsonl', {'phase': 'cross_job_resumed_committed_state',
            'created_utc': provenance()['created_utc'], **continuation})
    start_cursor = engine.cursor; section_end = min(len(batches), start_cursor + max_new_updates)
    if start_cursor >= len(batches): raise ValueError('completed fit must be ADOPTED, never stepped again')
    before = {n: l.tensor_sha({n: dict(model.named_parameters())[n]}) for n in probe_names}
    first_intent, first_commit = [], []
    def journal(event):
        stamp = provenance()['created_utc']; event = {'created_utc': stamp, **event}
        l.append_fit_event(directory / 'fit-journal.jsonl', event)
        if not first_intent and event['phase'] == 'batch_intent': first_intent.append(stamp)
        if event['phase'] == 'batch_committed':
            if not first_commit: first_commit.append(event)
            lr_trace.append([event['learning_rates_used'], event['next_learning_rates']])
    start = time.monotonic(); last = None
    while engine.cursor < section_end:
        batch = engine.next_batch()
        last = engine.step([(m.pair_id, *encoded(m.pair_id)) for m in batch.members], journal=journal)
        consumed.update({m.pair_id: m.source for m in batch.members})
        if progress is not None and (engine.cursor == start_cursor + 1 or engine.cursor % 64 == 0 or engine.cursor == section_end):
            progress({'optimizer_updates': engine.cursor, 'scheduled_updates': len(batches),
                'section_start_batch': start_cursor, 'section_target_batch': section_end,
                'committed_counts': last['committed_counts'], 'section_training_seconds': time.monotonic() - start,
                'first_new_durable_batch_committed': first_commit[0], 'fit_journal_sha256_at_witness': sha256(directory / 'fit-journal.jsonl')})
    after = {n: l.tensor_sha({n: dict(model.named_parameters())[n]}) for n in probe_names}
    if last is None or any(before[n] == after[n] for n in before):
        raise ValueError('actual first/last encoder and head changes required')
    saved = save_checkpoint(engine, directory / 'checkpoint')
    complete = engine.cursor == len(batches)
    gold_passes = sum(all(s['pair_id'] in consumed for s in slot_plan['slots']
                          if s['role'] == 'baseline_gold' and s['pass_index'] == epoch) for epoch in range(slots.CONFIG['gold_passes']))
    actual_supplemental = sum(s['pair_id'] in consumed for s in slot_plan['slots'] if s['role'] == 'supplemental')
    write_json(directory / 'consumed-ids.json', consumed); write_json(directory / 'actual-LR-trace.json', lr_trace)
    report = {'schema': 'v7-common-actual-fit-v1', 'node': node, 'provenance': provenance(), 'recipe': recipe,
        'binding': binding, 'objective': 'binary-membership', 'schedule': schedule,
        'optimizer_updates': engine.cursor, 'complete_schedule': complete,
        'completed_epochs_by_phase': {slots.PHASE: int(complete)},
        'actual_completed_baseline_gold_passes': gold_passes, 'supplemental_presentations': actual_supplemental,
        'first_batch_intent_utc': first_intent[0], 'first_new_durable_batch_committed': first_commit[0],
        'last_durable_batch_committed': {'created_utc': provenance()['created_utc'], **last},
        'training_seconds': inherited_seconds + time.monotonic() - start, 'section_start_batch': start_cursor,
        'section_end_batch': engine.cursor, 'section_budget_completed': engine.cursor == section_end,
        'cross_job_continuations': continuations, 'committed_counts': last['committed_counts'],
        'reference_class_weight': reference, 'positive_weight': reference['positive_weight'], 'rng_seed': rng_seed,
        'initial_model_sha256': initial_sha, 'final_model_sha256': l.tensor_sha(model.state_dict()),
        'baseline_gold_positions_sha256': slot_plan['baseline_gold_positions_sha256'],
        'matched_schedule_binding_sha256': digest(slots.CONFIG), 'actual_LR_trace_sha256': digest(lr_trace),
        'encoder_and_head_probe_changes': {n: {'before': before[n], 'after': after[n]} for n in before},
        'checkpoint': saved, 'checkpoint_selection_on_gold_or_VAL': False,
        'consumed_unique_gold_pairs': sum(v == 'gold' for v in consumed.values()),
        'consumed_unique_synthetic_pairs': sum(v == 'synthetic' for v in consumed.values()),
        'unique_aliases_are_NOT_unique_source_rows': True,
        'consumed_identity_sha256': digest(consumed), 'consumed_file_sha256': sha256(directory / 'consumed-ids.json'),
        'fit_journal_sha256': sha256(directory / 'fit-journal.jsonl'), 'token_or_window_exposure_matched': False,
        'VAL_opened': False, 'held_opened': False}
    write_json(directory / 'fit.json', report); del engine, batches; gc.collect()
    return report
