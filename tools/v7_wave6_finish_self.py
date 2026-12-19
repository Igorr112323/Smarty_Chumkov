# SPDX-License-Identifier: MIT
"""Diagnose all original failures, then explicit input QC and saved teachers.

The immutable pool and original16 parent shards stay accounted. Only rows
quarantined by a separately journaled, label-independent native-coverage class
are not scored. No normalized text, invented teacher scores or weakened quotas.
"""
from collections import Counter
import gc
import os
from pathlib import Path
import shutil

from tools import v7_next_common_wave as c, v7_legal_prepare as a, v7_wave6_self as old
from tools import v7_wave6_readonly_trace as trace
from tools.protocol_common import provenance, sha256, write_json
from spanver import v7_self_input_qc as qc, v7_self_training as p
from spanver.v7_inputs import digest

QC_NAME = 'v7-finish-self-input-QC'


class Failure(ValueError):
    def __init__(self, code):
        self.reason_code = code
        super().__init__(code)


def original_failures(plan, directory):
    results = {}
    for shard in range(old.SHARDS):
        spec = plan['original_self_failures'][str(shard)]
        job = a.gh('actions/jobs/' + str(spec['job_id']))
        if (job['id'] != spec['job_id'] or job['run_id'] != plan['parent_run_id'] or job['status'] != 'completed'
                or job['conclusion'] != 'failure' or job['head_sha'] != plan['parent_head_sha']
                or not job['name'].endswith(f'confidence and exact-mask agreement ({shard})')):
            raise Failure('SELF_ORIGINAL_FAILED_JOB_IDENTITY_DIFFERS')
        actual = a.gh('actions/artifacts/' + str(spec['artifact']['id']))
        path = c.fetch(actual, directory / str(shard), run_id=plan['parent_run_id'],
            source_sha=plan['parent_head_sha'], registered=spec['artifact'])
        found = {}
        for name in ('traceback.txt', 'context.json'):
            candidates = list(path.rglob(name))
            if len(candidates) != 1: raise Failure('SELF_ORIGINAL_FAILURE_CONTEXT_AMBIGUOUS')
            found[name] = candidates[0]
        raw, ctx = found['traceback.txt'].read_bytes(), a.read(found['context.json'])
        c.provenance_check(ctx, run_id=plan['parent_run_id'], source_sha=plan['parent_head_sha'])
        if (ctx['stage'] != 'self-label' or ctx['all_pass'] is not False
                or ctx['traceback_sha256'] != sha256(found['traceback.txt'])):
            raise Failure('SELF_ORIGINAL_FAILURE_CONTEXT_DIFFERS')
        diagnosis = trace.safe_trace(raw)
        results[str(shard)] = {'shard': shard, 'job_id': job['id'], 'artifact_id': actual['id'], **diagnosis}
    return results


def tokenizers(directory):
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer
    from tools import v7_learning as l
    specs = a.read(c.ROOT / l.MODEL_AUDIT)['models']
    result, identities = {}, {}
    required = {'config.json', 'tokenizer.json', 'tokenizer_config.json', 'special_tokens_map.json'}
    for slot in ('small', 'base'):
        spec = specs[slot]; folder = directory / slot
        c.journal('intent_before_original_pinned_tokenizer_only_download', slot=slot,
            model_id=spec['model_id'], revision=spec['revision'], files=sorted(required), model_weights_to_be_opened=False)
        snapshot_download(repo_id=spec['model_id'], revision=spec['revision'], local_dir=str(folder), allow_patterns=sorted(required))
        files = {}
        for name in required:
            file = a.regular(folder / name)
            files[name] = {'sha256': sha256(file), 'bytes': file.stat().st_size}
            if files[name] != spec['files'][name]: raise Failure('SELF_PINNED_TOKENIZER_BYTES_DIFFER')
        result[slot] = AutoTokenizer.from_pretrained(str(folder), local_files_only=True, trust_remote_code=False)
        identities[slot] = {'model_id': spec['model_id'], 'revision': spec['revision'], 'files': files,
                            'model_weights_downloaded_or_opened': False}
    return result, identities


def input_admission(plan):
    directory = c.OUT / 'self-input-QC'; directory.mkdir(parents=True, exist_ok=False)
    failures = original_failures(plan, c.OUT / 'original-self-failures')
    write_json(directory / 'original16-failure-diagnosis.json', failures)
    source_dir = c.current_artifact(plan, old.POOL_NAME, c.OUT / 'unlabeled-input')
    source = a.read(source_dir / 'result.json'); c.provenance_check(source)
    whole = c.read_jsonl(source_dir / 'unlabeled.jsonl')
    if (sha256(source_dir / 'unlabeled.jsonl') != source['pool_file_sha256'] or digest(whole) != source['pool_sha256']
            or len(whole) != 2605):
        raise Failure('SELF_ORIGINAL_FULL_ISOLATED_POOL_DIFFERS')
    fixed, identity = tokenizers(c.OUT / 'QC-tokenizers')
    eligible, decisions, report = qc.quarantine(whole, fixed)
    write_json(directory / 'eligible-input-ids.json', [row['pair_id'] for row in eligible])
    c.write_jsonl(directory / 'input-admissibility-decisions.jsonl', decisions)
    # Native-only exact examples; no source/review text goes into public JSON.
    by_id = {row['pair_id']: row for row in whole}
    examples = []
    for shard in range(old.SHARDS):
        bad = [d for d in decisions if d['decision'] == qc.CLASS and shard_for(d['input_id']) == shard]
        examples.extend({'original_row': by_id[d['input_id']], 'decision': d} for d in bad[:3])
    c.write_jsonl(directory / 'native-only-QC-examples.jsonl', examples)
    report.update(provenance=provenance(), original_pool_artifact=plan['adopted_current_artifacts'][old.POOL_NAME]['artifact']['id'],
        original_shard_failures=failures, tokenizers=identity,
        per_shard={str(shard): {'original_rows': sum(shard_for(d['input_id']) == shard for d in decisions),
            'quarantined_rows': sum(shard_for(d['input_id']) == shard and d['decision'] == qc.CLASS for d in decisions),
            'omitted_codepoint_counts': dict(Counter(slot+'/'+value['field']+'/'+value['codepoint']
                for d in decisions if shard_for(d['input_id']) == shard
                for slot, values in d['diagnosis'].items() for value in values))} for shard in range(old.SHARDS)},
        new_teacher_or_student_fits=0, model_inference_calls=0, VAL_opened=False, held_opened=False)
    all_coverage = all(d['known_constant_error_message'] == qc.ERROR and d['exception_type'] == 'ValueError'
                       for d in failures.values())
    report['all16_old_failures_are_diagnosed_coverage_class'] = all_coverage
    report['minimum_eligible_unlabeled_pool_unchanged'] = p.CONFIG['minimum_isolated_unlabeled_pool']
    report['all_pass'] = all_coverage and len(eligible) >= p.CONFIG['minimum_isolated_unlabeled_pool']
    report['files'] = {f.name: {'sha256': sha256(f), 'bytes': f.stat().st_size} for f in directory.iterdir() if f.is_file()}
    write_json(directory / 'result.json', report)
    c.seal(plan, directory, QC_NAME)
    c.publish({k: v for k, v in report.items() if k != 'files'}, 'finish-self-actual-input-QC')
    if not all_coverage: raise Failure('SELF_OTHER_ORIGINAL_SHARD_CAUSE_NOT_COVERAGE__NO_BLIND_RETRY')
    if not report['all_pass']: raise Failure('SELF_ELIGIBLE_POOL_BELOW_UNCHANGED_MINIMUM')
    return report


def shard_for(pid):
    return int(digest(['wave6-self-shard', pid]), 16) % old.SHARDS


def eligible_shard(plan, shard):
    if type(shard) is not int or shard not in range(old.SHARDS): raise ValueError('original16 shard required')
    path = c.current_artifact(plan, QC_NAME, c.OUT / 'QC-input')
    proof = a.read(path / 'result.json'); c.provenance_check(proof)
    if not proof['all_pass'] or proof['policy'] != qc.POLICY: raise Failure('SELF_FULL_INPUT_QC_NOT_ADMITTED')
    for name, spec in proof['files'].items():
        if sha256(path / a.policy.safe_path(name)) != spec['sha256']: raise Failure('SELF_QC_DECISION_BYTES_DIFFER')
    source_dir = c.current_artifact(plan, old.POOL_NAME, c.OUT / 'unlabeled-input')
    source = a.read(source_dir / 'result.json'); c.provenance_check(source)
    whole = c.read_jsonl(source_dir / 'unlabeled.jsonl')
    if (digest(whole) != source['pool_sha256'] or digest(whole) != proof['original_pool_sha256']
            or sha256(source_dir / 'unlabeled.jsonl') != source['pool_file_sha256']):
        raise Failure('SELF_ORIGINAL_POOL_DIFFERS_AFTER_QC')
    decisions = c.read_jsonl(path / 'input-admissibility-decisions.jsonl')
    if digest(decisions) != proof['complete_decision_journal_sha256']:
        raise Failure('SELF_QC_DECISION_JOURNAL_DIFFERS')
    by_id = {d['input_id']: d for d in decisions}
    if set(by_id) != {row['pair_id'] for row in whole}: raise Failure('SELF_QC_MUST_ACCOUNT_FOR_ALL2605_INPUTS')
    eligible = a.read(path / 'eligible-input-ids.json')
    if eligible != [row['pair_id'] for row in whole if by_id[row['pair_id']]['decision'] != qc.CLASS]:
        raise Failure('SELF_QC_ELIGIBLE_ROWS_DIFFER')
    if digest([row for row in whole if row['pair_id'] in set(eligible)]) != proof['eligible_unchanged_rows_sha256']:
        raise Failure('SELF_QC_ELIGIBLE_CONTENT_DIFFERS')
    parents = [row for row in whole if shard_for(row['pair_id']) == shard]
    if any(by_id[row['pair_id']]['input_sha256'] != digest(row) for row in parents):
        raise Failure('SELF_QC_PARENT_BYTES_DIFFER')
    return parents, [row for row in parents if row['pair_id'] in set(eligible)], by_id, proof


def label_shard(plan, shard):
    import torch
    from safetensors.torch import load_file
    from tools import v7_learning as l, v7_wave5 as w
    from tools.v7_engineering_pilot import configure_cpu, offline
    parents, rows, input_decisions, qc_proof = eligible_shard(plan, shard)
    configure_cpu(plan['recipe']['CPU'])
    directory = c.OUT / 'self-labels'; directory.mkdir(parents=True, exist_ok=False)
    raw_scores, identities = {}, {}
    for slot, teacher in zip(('small', 'base'), p.CONFIG['teachers']):
        parent = c.external(plan, 'initializer' if slot == 'small' else 'base_initializer', c.OUT / (slot+'-teacher-source'))
        pre = a.read(parent / 'pretrain.json')
        if (not pre['fit']['complete_schedule'] or pre['fit']['optimizer_updates'] != 5004
                or pre['fit']['committed_counts']['gold_pairs'] != 0
                or sha256(parent / 'model.safetensors') != pre['model_file']['sha256']):
            raise Failure('SELF_EXACT_SAVED_SYNTHETIC_ONLY_TEACHER_REQUIRED')
        model, tokenizer, _ = w.provision(slot)
        model.load_state_dict(load_file(str(parent / 'model.safetensors'), device='cpu'), strict=True)
        if l.tensor_sha(model.state_dict()) != pre['fit']['final_model_sha256']: raise Failure('SELF_TEACHER_STATE_DIFFERS')
        encoded = l.Encoded(rows, tokenizer, directory / (teacher+'-inputs'))
        with offline(), torch.inference_mode(): scores = l.infer(model, encoded, rows) if rows else {}
        write_json(directory / (teacher+'-raw-emissions.json'), scores)
        if set(scores) != {row['pair_id'] for row in rows}: raise Failure('SELF_ALL_ELIGIBLE_TEACHER_EMISSIONS_REQUIRED')
        raw_scores[teacher] = scores
        identities[teacher] = {'model_file': pre['model_file'], 'model_state_sha256': pre['fit']['final_model_sha256'],
            'gold_presentations': 0, 'new_teacher_optimizer_updates': 0,
            'emissions_sha256': sha256(directory / (teacher+'-raw-emissions.json'))}
        del model, tokenizer, encoded; gc.collect(); shutil.rmtree(parent)
    admitted, decisions, counts = [], [], Counter()
    for row in parents:
        if input_decisions[row['pair_id']]['decision'] == qc.CLASS:
            child, reason = None, qc.CLASS
        else:
            child, reason = p.confidence_label(row, {teacher: raw_scores[teacher][row['pair_id']] for teacher in p.CONFIG['teachers']})
        counts[reason] += 1
        decisions.append({'input_id': row['pair_id'], 'input_sha256': digest(row), 'decision': reason,
                          'pseudo_id': child['pair_id'] if child else None})
        if child: admitted.append(child)
    c.write_jsonl(directory / 'source-parents.jsonl', parents); c.write_jsonl(directory / 'pseudo.jsonl', admitted)
    write_json(directory / 'admission-decisions.json', decisions)
    report = {'schema': 'v7-wave6-actual-pseudo-label-shard-v1', 'provenance': provenance(), 'shard': shard,
        'shards': old.SHARDS, 'input_pool_sha256': qc_proof['original_pool_sha256'], 'input_rows': len(parents),
        'teacher_eligible_rows': len(rows), 'explicit_input_QC_exclusions': len(parents)-len(rows),
        'input_admissibility_policy': qc.POLICY, 'input_admissibility_proof_sha256': digest(qc_proof),
        'admitted_before_own_A_drift_control': len(admitted), 'decision_counts': dict(counts), 'teachers': identities,
        'recipe_sha256': digest(p.CONFIG), 'threshold_or_teacher_tuning': False, 'warnings': [old.WARNING],
        'new_teacher_or_student_fits': 0, 'human_labels_created': 0, 'VAL_opened': False, 'held_opened': False,
        'files': {f.name: {'sha256': sha256(f), 'bytes': f.stat().st_size} for f in directory.iterdir() if f.is_file()}, 'all_pass': True}
    write_json(directory / 'result.json', report); c.seal(plan, directory, old.label_name(shard))
    c.publish({k: v for k, v in report.items() if k != 'files'}, f'finish-self-labels-{shard}')
    return report
