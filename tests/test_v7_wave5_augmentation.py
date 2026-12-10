# SPDX-License-Identifier: MIT
"""Invented strings only; structural tests are never human semantic review."""
from copy import deepcopy
import re

import pytest

from spanver import v7_gold_paraphrase as g
from spanver.v7_inputs import isolate_fit
from tools import v7_wave5 as w


def parent(i=0, positive=True):
    answer = 'Тут лежит неверный предмет и ещё три простых слова.'
    a = answer.index('неверный'); b = a+len('неверный предмет')-1
    return {'pair_id': 'AUTHORED-GOLD-'+str(i), 'split': 'train', 'document_text': 'Тут дан выдуманный учебный документ с номером '+str(i)+'.',
        'model_output': answer, 'spans': [{'start': a, 'end': b, 'text': answer[a:b+1], 'type': 'contradiction'}] if positive else []}


def edits(p, after='Сейчас тут'):
    return [{'start': 0, 'end': 3, 'before': 'Тут', 'after': after}]


def children(rows):
    return [g.descendant(p, document_edits=[{'start': 4, 'end': 7, 'before': 'дан', 'after': word}],
                         answer_edits=edits(p), variant=v) for p in rows for v, word in enumerate(('изложен', 'приведён', 'описан'))]


def test_exact_boundary_transport_is_not_fuzzy_span_rediscovery():
    p = parent(); child = children([p])[0]; gold = p['spans'][0]; moved = child['spans'][0]
    assert moved['start'] == gold['start']+len('Сейчас тут')-3
    assert moved['end'] == gold['end']+len('Сейчас тут')-3
    assert child['model_output'][moved['start']:moved['end']+1] == gold['text']
    assert moved['text'] == gold['text'] and moved['type'] == gold['type']
    assert child['parent_pair_id'] == p['pair_id']
    assert not child['augmentation']['human_review_completed']
    with pytest.raises(ValueError, match='protected gold'):
        g.descendant(p, document_edits=[], answer_edits=[{'start': gold['start'], 'end': gold['end']+1,
            'before': gold['text'], 'after': 'чужой факт'}], variant=0)
    with pytest.raises(ValueError, match='NOT paraphrases'):
        g.descendant(p, document_edits=[], answer_edits=[], variant=0)


def test_full_corpus_has_exactly_three_distinct_children_each_and_TV0_NOT_human_review():
    rows = [parent(), parent(1, False)]; own = children(rows); audit = g.audit_collection(rows, own)
    assert audit['combined_pairs'] == 8 and audit['children_per_parent'] == 3
    assert audit['span_style_comparison']['histogram_total_variation'] == 0
    assert audit['span_style_comparison']['quantile_delta_words'] == {k: 0. for k in ('p10','p25','p50','p75','p90','p95','p99')}
    assert audit['sourcewise_type_and_positive_pair_distribution_TV'] == 0.
    assert not audit['human_sample_review_completed'] and not audit['semantic_equivalence_or_zero_label_noise_proven']
    assert audit['new_human_gold_labels'] == 0
    with pytest.raises(ValueError, match='EVERY parent'): g.audit_collection(rows, own[:-1])
    changed = deepcopy(own); changed[0]['spans'][0]['end'] -= 1
    with pytest.raises(ValueError, match='recorded edit replay'): g.audit_collection(rows, changed)


def test_C_T_parent_and_all_descendants_are_excluded_and_control_is_schedule_matched():
    rows = [parent(), parent(1), parent(2)]; own = children(rows)
    fitting, audit = w.fit_population(rows, rows[:1], own, 'aug')
    control, _ = w.fit_population(rows, rows[:1], own, 'repeat')
    assert [r['pair_id'] for r in fitting] == [r['pair_id'] for r in control]
    assert len(fitting) == len(control) == 4
    assert any(r['model_output'] != rows[0]['model_output'] for r in fitting)
    assert all(r['model_output'] == rows[0]['model_output'] for r in control)
    admitted, _ = isolate_fit(rows+own, [r['pair_id'] for r in fitting], [r['pair_id'] for r in rows[1:]])
    assert {r['pair_id'] for r in admitted} == {r['pair_id'] for r in fitting}
    rejected, exclusion = isolate_fit(rows+own, [own[-1]['pair_id']], [rows[-1]['pair_id']])
    assert rejected == [] and exclusion['excluded_source_lineage'] == 1


def test_rewrite_filter_preserves_literals_but_does_not_claim_equivalence():
    assert g.acceptable_rewrite('Маша не взяла 12 книг вчера.', 'Маша не взяла вчера 12 книг.')
    assert not g.acceptable_rewrite('Маша не взяла 12 книг вчера.', 'Маша взяла вчера 12 книг.')
    assert not g.acceptable_rewrite('Маша не взяла 12 книг вчера.', 'Маша не взяла вчера 13 книг.')
    assert not g.acceptable_rewrite('Маша не взяла 12 книг вчера.', 'Петя не взяла вчера 12 книг.')
    assert not g.acceptable_rewrite('Маша не взяла 12 книг вчера.', 'Маша не взяла 12 книг вчера.')
    _, mapping = g.apply_edits('abcdef', [{'start': 1, 'end': 4, 'before': 'bcd', 'after': 'XYZW'}])
    assert 2 not in mapping and mapping[4] == 5


def test_generator_source_is_immutable_license_checked_metadata_only_not_remote_instructions():
    from tools.v7_wave5_augmentation import source_spec, MODEL
    metadata = {'id': MODEL, 'sha': 'a'*40, 'cardData': {'license': 'apache-2.0'}, 'siblings':
        [{'rfilename': name} for name in ('config.json', 'spiece.model', 'pytorch_model.bin', 'model.safetensors', 'README.md', 'malicious.py')]}
    spec = source_spec(metadata)
    assert spec['revision'] == 'a'*40 and 'main' not in spec.values()
    assert 'model.safetensors' in spec['download_files']
    assert not set(spec['download_files']) & {'pytorch_model.bin', 'malicious.py'}
    for key, value in [('sha', 'main'), ('cardData', {'license': 'unknown'}), ('id', 'different-source')]:
        with pytest.raises(ValueError): source_spec({**metadata, key: value})
