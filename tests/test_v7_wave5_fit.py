# SPDX-License-Identifier: MIT
"""Authored native tiny encoder + driver, no source/model/campaign IO."""
from copy import deepcopy

import pytest
import torch
from transformers import ModernBertConfig, ModernBertModel

from spanver.v7_boundary import build_boundary_classifier
from spanver.v7_token_model import build_token_classifier
from spanver.v7_inputs import digest
from tools import v7_wave5_fit as driver
from v7_authored_training import plan, deterministic_runtime


def tiny(boundary):
    config = ModernBertConfig(vocab_size=64, hidden_size=16, intermediate_size=32, num_hidden_layers=2,
        num_attention_heads=2, max_position_embeddings=128, local_attention=8, global_attn_every_n_layers=2,
        reference_compile=False, pad_token_id=0, cls_token_id=1, sep_token_id=2,
        attention_dropout=.1, embedding_dropout=.1, mlp_dropout=.1)
    config._attn_implementation = 'eager'
    return (build_boundary_classifier if boundary else build_token_classifier)(ModernBertModel(config))


def inputs(boundary):
    p = plan(); binary = torch.tensor([0, 1, 0, 1, 0])
    endpoints = torch.tensor([[0, 0], [1, 0], [0, 0], [0, 1], [0, 0]])
    def encoded(pid): return p, endpoints if boundary else binary
    phases = [{'phase': 'AUTHORED-NOT-CAMPAIGN', 'epochs': 2, 'members':
        [{'pair_id': 'a', 'source': 'gold', 'weight': 2.}, {'pair_id': 'b', 'source': 'synthetic', 'weight': 1.}]}]
    recipe = {'effective_batch_size': 2, 'encoder_lr': .001, 'token_head_lr': .002,
              'weight_decay': .01, 'gamma': 0., 'max_grad_norm': 1.}
    upstream = {'files': {'tokenizer.json': {'sha256': 'b'*64}, 'special_tokens_map.json': {'sha256': 'c'*64},
                          'model.safetensors': {'sha256': 'd'*64}}}
    return encoded, phases, {'recipe': recipe, 'upstream': upstream, 'inventory': {'AUTHORED': 'a'*64},
                            'input_identity': {'AUTHORED': True}, 'boundary': boundary}


@pytest.mark.parametrize('boundary', [False, True])
def test_actual_authored_driver_full_schedule_and_correct_tokenizer_binding(tmp_path, deterministic_runtime, boundary):
    torch.manual_seed(55); model = tiny(boundary)
    encoded, phases, kwargs = inputs(boundary); progress = []
    report = driver.fit(model, encoded, phases, {'name': 'AUTHORED', 'gold_fit_ids': ['a']}, tmp_path/'fit',
                        progress=progress.append, **kwargs)
    assert report['optimizer_updates'] == report['schedule']['total_optimizer_updates'] == 2
    assert report['complete_schedule'] and report['completed_epochs_by_phase'] == {'AUTHORED-NOT-CAMPAIGN': 2}
    assert report['committed_counts']['gold_pairs'] == report['committed_counts']['synthetic_pairs'] == 2
    assert report['first_new_durable_batch_committed']['committed_counts']['optimizer_updates'] == 1
    assert report['last_durable_batch_committed']['committed_counts']['optimizer_updates'] == 2
    assert report['binding']['tokenizer_sha256'] == digest({k: v for k, v in kwargs['upstream']['files'].items() if k.startswith(('tokenizer', 'special_tokens'))})
    assert report['objective'] == ('explicit-start-end' if boundary else 'binary-membership')
    assert all(v['before'] != v['after'] for v in report['encoder_and_head_probe_changes'].values())
    assert progress[0]['first_new_durable_batch_committed']['phase'] == 'batch_committed'
    assert not report['VAL_opened'] and not report['held_opened']


@pytest.mark.parametrize('boundary', [False, True])
def test_two_driver_sections_keep_original_model_adamw_LR_RNG_and_complete_schedule(tmp_path, monkeypatch, deterministic_runtime, boundary):
    from tools import v7_runtime_continuation as continuation
    from tools.v7_checkpoint import load_checkpoint
    # SAME-host authored test uses the STRICT existing reader. Heterogeneous
    # CPU adapter coverage stays in the unmodified established test suite.
    def strict_same_host(engine, directory, *, expected_manifest_sha256, expected_parent_signature_sha256):
        assert engine.signature_sha256 == expected_parent_signature_sha256
        load_checkpoint(engine, directory, expected_manifest_sha256=expected_manifest_sha256)
        return {'AUTHORED_same_host_strict_restore': True, 'restored_next_batch': engine.cursor}
    monkeypatch.setattr(continuation, 'resume', strict_same_host)
    torch.manual_seed(71); continuous = tiny(boundary); original = deepcopy(continuous.state_dict())
    encoded, phases, kwargs = inputs(boundary); node = {'name': 'AUTHORED', 'gold_fit_ids': ['a']}
    torch.manual_seed(92)
    full = driver.fit(continuous, encoded, phases, node, tmp_path/'full', **kwargs)
    torch.manual_seed(71); first = tiny(boundary); first.load_state_dict(original)
    torch.manual_seed(92)
    prefix = driver.fit(first, encoded, phases, node, tmp_path/'prefix', checkpoint=True, max_new_updates=1, **kwargs)
    assert not prefix['complete_schedule'] and prefix['optimizer_updates'] == 1
    second = tiny(boundary); second.load_state_dict(original)
    resumed = driver.fit(second, encoded, phases, node, tmp_path/'resumed', resume_from={
        'fit_report': prefix, 'consumed_path': tmp_path/'prefix/consumed-ids.json',
        'checkpoint_directory': tmp_path/'prefix/checkpoint'}, **kwargs)
    assert resumed['complete_schedule'] and resumed['optimizer_updates'] == 2
    assert full['binding'] == resumed['binding'] == prefix['binding']
    assert full['final_model_sha256'] == resumed['final_model_sha256']
    assert full['committed_counts'] == resumed['committed_counts']
    assert resumed['section_start_batch'] == 1 and resumed['first_new_durable_batch_committed']['completed_batch'] == 1
