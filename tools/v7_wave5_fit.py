# SPDX-License-Identifier: MIT
"""Wave5 driver for new base/data/head arms; no change to frozen fit/verifiers.

Uses the existing binary MILFitEngine unchanged for small/base membership.
The explicitly isolated BoundaryFitEngine substitutes only start/end loss.
Checkpoint/runtime continuation is the already accepted manifest-last path.
"""
import gc
import math
from pathlib import Path
import time

from spanver.v7_inputs import digest
from tools import v7_learning as l
from tools.protocol_common import provenance, sha256, write_json


def fit(model, encoded, phases, node, directory, *, recipe, upstream, inventory, input_identity,
        boundary=False, checkpoint=False, resume_from=None, max_new_updates=None, progress=None):
    import torch
    from spanver.v7_fit_engine import MILFitEngine, build_schedule
    from tools.v7_checkpoint import save_checkpoint
    from spanver.v7_boundary import BoundaryFitEngine
    directory = Path(directory); directory.mkdir(parents=True, exist_ok=False)
    model.train(); write_json(directory / 'membership.json', {'node': node, 'phases': phases})
    batches, schedule = build_schedule(phases, effective_batch_size=recipe['effective_batch_size'], seed=l.SEED)
    positive = negative = 0.
    for phase in phases:
        for member in phase['members']:
            _, labels = encoded(member['pair_id']); n = int((labels != -100).sum())
            if not n: raise ValueError('each complete pair must have active original answer labels')
            positive += phase['epochs'] * member['weight'] * int((labels == 1).sum()) / n
            negative += phase['epochs'] * member['weight'] * int((labels == 0).sum()) / n
    if not positive or not negative: raise ValueError('both fit-local token/endpoint classes required')
    positive_weight = min(20., max(1., negative / positive))
    initial_sha = l.tensor_sha(model.state_dict())
    probe_names = [next(n for n, p in model.named_parameters() if n.startswith(prefix) and p.ndim == 2)
                   for prefix in ('encoder.layers.0.', f'encoder.layers.{len(model.encoder.layers)-1}.', 'token_head.')]
    binding = {'numerical_plan_sha256': digest(recipe), 'source_inventory_sha256': digest(inventory),
        'initial_model_sha256': initial_sha,
        'tokenizer_sha256': digest({k: v for k, v in upstream['files'].items() if k.startswith(('tokenizer', 'special_tokens'))}),
        'data_admission_sha256': digest(input_identity), 'fit_membership_sha256': digest(phases), 'graph_node_sha256': digest(node)}
    optimizer = torch.optim.AdamW([
        {'params': list(model.encoder.parameters()), 'lr': recipe['encoder_lr']},
        {'params': list(model.token_head.parameters()), 'lr': recipe['token_head_lr']}],
        weight_decay=recipe['weight_decay'], foreach=False, fused=False, capturable=False, differentiable=False)
    warmup = max(1, math.ceil(len(batches) * .05))
    scheduler = torch.optim.lr_scheduler.SequentialLR(optimizer, schedulers=[
        torch.optim.lr_scheduler.LinearLR(optimizer, start_factor=.1, end_factor=1., total_iters=warmup),
        torch.optim.lr_scheduler.LinearLR(optimizer, start_factor=1., end_factor=.1, total_iters=max(1, len(batches)-warmup))], milestones=[warmup])
    engine = (BoundaryFitEngine if boundary else MILFitEngine)(model, optimizer, scheduler, phases,
        effective_batch_size=recipe['effective_batch_size'], seed=l.SEED, binding=binding, gamma=recipe['gamma'],
        positive_weight=positive_weight, max_grad_norm=recipe['max_grad_norm'])
    inherited, inherited_seconds, cross_job = {}, 0., []
    if resume_from is not None:
        from tools.v7_runtime_continuation import resume
        parent = resume_from['fit_report']; path = Path(resume_from['consumed_path'])
        if (parent['schedule'] != schedule or parent['binding'] != binding
                or sha256(path) != parent['consumed_file_sha256']):
            raise ValueError('same complete global model/data/optimizer schedule required across sections')
        inherited = l.read(path)
        if digest(inherited) != parent['consumed_identity_sha256']: raise ValueError('parent consumed ledger differs')
        continuation = resume(engine, resume_from['checkpoint_directory'],
            expected_manifest_sha256=parent['checkpoint']['manifest_sha256'],
            expected_parent_signature_sha256=parent['checkpoint']['manifest']['signature_sha256'])
        if engine.cursor != parent['optimizer_updates'] or inherited != {m.pair_id: m.source for b in batches[:engine.cursor] for m in b.members}:
            engine.abort(); raise ValueError('exact committed prefix required, not optimizer restart')
        cross_job = parent['cross_job_continuations'] + [continuation]; inherited_seconds = parent['training_seconds']
        l.append_fit_event(directory / 'fit-journal.jsonl', {'phase': 'cross_job_resumed_committed_state',
            'created_utc': provenance()['created_utc'], **continuation})
    before = {n: l.tensor_sha({n: dict(model.named_parameters())[n]}) for n in probe_names}
    start_cursor = engine.cursor
    if max_new_updates is not None and (type(max_new_updates) is not int or max_new_updates < 1):
        raise ValueError('positive explicit section budget required')
    section_end = len(batches) if max_new_updates is None else min(len(batches), start_cursor + max_new_updates)
    first_intent = []; first_commit = []
    def journal(event):
        stamp = provenance()['created_utc']; event = {'created_utc': stamp, **event}
        l.append_fit_event(directory / 'fit-journal.jsonl', event)
        if not first_intent and event['phase'] == 'batch_intent': first_intent.append(stamp)
        if not first_commit and event['phase'] == 'batch_committed': first_commit.append(event)
    start = time.monotonic(); consumed = dict(inherited); last = None
    while engine.cursor < section_end:
        batch = engine.next_batch()
        last = engine.step([(m.pair_id, *encoded(m.pair_id)) for m in batch.members], journal=journal)
        consumed.update({m.pair_id: m.source for m in batch.members})
        if progress is not None and (engine.cursor == start_cursor+1 or engine.cursor % 250 == 0 or engine.cursor == section_end):
            progress({'optimizer_updates': engine.cursor, 'scheduled_updates': len(batches),
                'section_start_batch': start_cursor, 'section_target_batch': section_end,
                'committed_counts': last['committed_counts'], 'section_training_seconds': time.monotonic()-start,
                'first_new_durable_batch_committed': first_commit[0], 'fit_journal_sha256_at_witness': sha256(directory/'fit-journal.jsonl')})
        if engine.cursor == start_cursor+1 or engine.cursor % 25 == 0 or engine.cursor == section_end:
            print({'node': node['name'], 'update': engine.cursor, 'scheduled_updates': len(batches),
                   'loss': last['weighted_pair_loss'], 'training_seconds': time.monotonic()-start}, flush=True)
    if last is None: raise ValueError('no actual committed DL update; no training/result claim')
    after = {n: l.tensor_sha({n: dict(model.named_parameters())[n]}) for n in probe_names}
    if any(before[n] == after[n] for n in before): raise ValueError('first/last encoder and head must actually change')
    saved = save_checkpoint(engine, directory / 'checkpoint') if checkpoint else None
    completed = {phase['phase']: sum(all(i < engine.cursor for i, b in enumerate(batches)
        if b.phase == phase['phase'] and b.epoch == epoch) for epoch in range(phase['epochs'])) for phase in phases}
    write_json(directory/'consumed-ids.json', consumed)
    report = {'schema': 'v7-wave5-actual-fit-v1', 'node': node, 'provenance': provenance(), 'recipe': recipe,
        'binding': binding, 'objective': 'explicit-start-end' if boundary else 'binary-membership',
        'schedule': schedule, 'optimizer_updates': engine.cursor, 'complete_schedule': engine.cursor == len(batches),
        'completed_epochs_by_phase': completed, 'first_batch_intent_utc': first_intent[0],
        'first_new_durable_batch_committed': first_commit[0], 'last_durable_batch_committed': {'created_utc': provenance()['created_utc'], **last},
        'training_seconds': inherited_seconds+time.monotonic()-start, 'section_start_batch': start_cursor,
        'section_end_batch': engine.cursor, 'section_budget_completed': engine.cursor == section_end,
        'cross_job_continuations': cross_job, 'committed_counts': last['committed_counts'],
        'positive_weight': positive_weight, 'class_weight_fit_mass': {'positive': positive, 'negative': negative},
        'initial_model_sha256': initial_sha, 'final_model_sha256': l.tensor_sha(model.state_dict()),
        'encoder_and_head_probe_changes': {n: {'before': before[n], 'after': after[n]} for n in before},
        'checkpoint': saved, 'checkpoint_selection_on_gold_or_VAL': False,
        'consumed_unique_gold_pairs': sum(v == 'gold' for v in consumed.values()),
        'consumed_unique_synthetic_pairs': sum(v == 'synthetic' for v in consumed.values()),
        'consumed_identity_sha256': digest(consumed), 'consumed_file_sha256': sha256(directory/'consumed-ids.json'),
        'fit_journal_sha256': sha256(directory/'fit-journal.jsonl'), 'VAL_opened': False, 'held_opened': False}
    write_json(directory/'fit.json', report); del engine, batches; gc.collect()
    return report
