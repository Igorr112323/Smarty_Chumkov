"""Authored-only preparation/filter/no-repeat tests; never actual cohorts."""
import copy
from pathlib import Path

import pytest

from tools import prepare_v6_next as p
from tools.filter_synthetic_v6_next import purity, select
from tools.synthetic_front_v6 import generate


def test_filter_is800_balanced_predetermined_cells_not_risk_or_val_selection():
    rows, _ = generate(6000)
    chosen, report = select(rows)
    assert len(chosen) == 800 and report['clean'] == 200 and report['positive'] == 600
    assert len(report['strata']) == 80 and all(s['selected'] == 10 for s in report['strata'].values())
    assert all(r['synthetic_regime'] in {'clean', 'easy_single'} for r in chosen)
    assert {s['type'] for r in chosen for s in r['spans']} == {'number', 'entity', 'contradiction'}
    changed = [dict(r, risk=1.-(i % 10)/10.) for i, r in enumerate(reversed(rows))]
    again, _ = select(changed)
    assert [r['pair_id'] for r in again] == [r['pair_id'] for r in chosen]
    assert report['model_predictions_or_VAL_used'] is False and report['human_semantic_review_completed'] is False


def test_filter_rejects_modified_boundaries_world_type_or_nontrain():
    rows, _ = generate(20)
    positive = next(r for r in rows if r['synthetic_regime'] == 'easy_single')
    for changed in (dict(positive, split='val'), dict(positive, model_output=positive['model_output']+'!'),
                    dict(positive, synthetic=False)):
        with pytest.raises(ValueError): purity(changed)
    bad = copy.deepcopy(positive); bad['spans'][0]['end'] -= 1
    with pytest.raises(ValueError): purity(bad)
    assert purity(next(r for r in rows if r['synthetic_regime'] == 'multi_error'))[0] is None
    with pytest.raises(ValueError, match='insufficient'): select(rows)


def fixtures(n=12):
    result = []
    for i in range(n):
        doc = f'Компания Альфа{i} изготовила {i+20} специальных деталей в этом цехе. Некоторые инженеры иногда испытывают новый прибор номер {i+100}. Отдел не допускает передачу материалов подрядчикам без письменного разрешения.'
        result.append({'pair_id': f'fixture-{i}', 'split': 'train', 'source_dataset': 'gold_v3',
                       'document_text': doc, 'model_output': doc + ' Исходный ответ.', 'spans': [], 'clean': True})
    return result


def test_new_cohort_stable_quotas_unique_docs_no_parent_inputs_or_prediction_fields():
    train = fixtures()
    natural = [{'pair_id': f'mt-{i}', 'split': 'train', 'source_dataset': 'MT', 'source_path': 'Dataset/RAGTruth_ru/ragtruth_ru.jsonl',
                'supervision_role': 'MT_weak_TRAIN_only_never_evaluation_gold', 'document_text': f'Уникальный учебный документ {i}.',
                'model_output': f'Естественный учебный ответ {i}.', 'spans': [{'secret_weak_gold': True}], 'risk': .99} for i in range(4)]
    rows, ledger, stats = p.choose_cohort(train, natural, train, per_stratum=1, natural_n=2)
    assert len(rows) == 7 and stats['unique_normalized_documents'] == 7
    assert set(rows[0]) == {'annotation_id', 'document_text', 'model_output', 'question_text'}
    assert {c['intended_mechanical_stratum_NOT_human_gold'] for c in ledger if c['origin'] == 'controlled_new_answer'} == set(p.STRATA)
    assert p.choose_cohort(list(reversed(train)), list(reversed(natural)), train, per_stratum=1, natural_n=2)[0] == rows
    assert not ({p.pair_key(r) for r in rows} & {p.pair_key(r) for r in train})
    assert stats['selection_uses_model_or_gold_labels'] is False


def test_protected_normalized_document_id_and_known_donor_blocks_export():
    row = fixtures(1)[0]
    for keys, ids, own in [({*p.document_keys(row)}, set(), row), (set(), {row['pair_id']}, row),
                           ({'raw:'+'a'*64}, set(), dict(row, donor_document_sha256='a'*64)),
                           (set(), set(), dict(row, split='val'))]:
        with pytest.raises(ValueError, match='protected/VAL'): p.ensure_safe(own, keys, ids)


def test_gold_only_slice_excludes_declared_synthesis_and_discloses_old_human_origin():
    train = fixtures(2); train[1]['source_dataset'] = 'mfava_train_v3'
    other = dict(fixtures(3)[2], source_dataset='v6_front_authored_synthetic_6000')
    assert p.gold_only(train+[other]) == train


def test_preparation_refuses_local_retry_acceptance_before_data(monkeypatch):
    for variable, value in [('GITHUB_ACTIONS', 'false'), ('GITHUB_RUN_ATTEMPT', '2'), ('SPANVER_ACCEPTANCE', '1')]:
        monkeypatch.setenv('GITHUB_ACTIONS', 'true'); monkeypatch.setenv('GITHUB_EVENT_NAME', 'workflow_dispatch')
        monkeypatch.setenv('GITHUB_RUN_ATTEMPT', '1'); monkeypatch.delenv('SPANVER_ACCEPTANCE', raising=False)
        monkeypatch.setenv(variable, value)
        with pytest.raises(ValueError, match='first-attempt'): p.context()


def test_new_preparation_receipt_dangling_symlink_stops_before_plan(tmp_path):
    f = tmp_path / 'data/v6_next_preparation_approval.json'; f.parent.mkdir(); f.symlink_to(tmp_path / 'missing')
    with pytest.raises(ValueError, match='cannot be repeated'): p.check_plan(root=tmp_path)
