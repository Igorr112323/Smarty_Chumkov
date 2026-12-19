import pytest

from tools.experiment_silver_v6 import append_weak_candidates, fnfp_table
from tools.probe_mfava_v6 import comparable_metrics


def test_weak_weights_and_iou_targets_are_explicit_and_fixed():
    matrix = {key: [] for key in ("vectors", "labels", "quality", "weights")}
    pair = {"split": "train", "supervision_role": "MT_weak_TRAIN_only_never_evaluation_gold",
            "spans": [{"start": 0, "end": 3}]}
    table = {"rows": [{"start": 0, "end": 3, "head_vector": [1.]},
                      {"start": 5, "end": 7, "head_vector": [2.]}]}
    append_weak_candidates(matrix, pair, table)
    assert matrix["labels"] == [1, 0] and matrix["quality"] == [1., 0.]
    assert matrix["weights"][0] == pytest.approx(.2 / 2 ** .5 * 4.)
    assert matrix["weights"][1] == pytest.approx(.2 / 2 ** .5)


def test_rufacts_units_and_val_cannot_be_boundary_training_targets():
    for pair in [{"split": "val", "supervision_role": "MT_weak_TRAIN_only_never_evaluation_gold"},
                 {"split": "train", "supervision_role": "weak_candidate_classification_only_NOT_boundary_gold"}]:
        with pytest.raises(ValueError):
            append_weak_candidates({}, pair, {})


def test_probe_no_examples_is_unmeasured_not_f1_zero():
    r = comparable_metrics([], {}, source_human=True)
    assert not r["measured"] and r["raw"] is None


def test_human_type_ontology_is_not_falsely_compared_but_frozen_span_counts_preserved():
    p = {"pair_id": "toy", "document_text": "Д", "model_output": "А Б",
         "spans": [{"start": 0, "end": 0, "type": "relation"}]}
    predictions = {"toy": [{"start": 0, "end": 0, "type": "contradiction"}]}
    raw = comparable_metrics([p], predictions, source_human=True)["raw"]
    assert raw["span_level"]["tp"] == 1 and raw["span_level"]["f1"] == 1.
    assert raw["type_accuracy"] is None and raw["type_correct"] is None
    assert raw["span_level"]["tn"] is None and raw["tokenization"]["pattern"] == r"\S+"


def test_fnfp_tables_count_prediction_order_duplicate_matches():
    p = {"pair_id": "toy", "model_output": "А Б В", "document_text": "Д",
         "spans": [{"start": 0, "end": 0, "type": "entity"},
                   {"start": 4, "end": 4, "type": "number"}]}
    preds = {"toy": [{"start": 0, "end": 0, "type": "entity"},
                      {"start": 0, "end": 0, "type": "entity"}]}
    r = fnfp_table([p], preds)
    assert r["by_gold_type"] == {"entity": {"tp": 1}, "number": {"fn": 1}}
    assert r["FP_by_prediction_type"] == {"entity": 1}
    assert len(r["cases_coordinates_only"]) == 2


@pytest.fixture
def frozen_probe(tmp_path, monkeypatch):
    """Whole probe orchestration uses a fake predictor and authored text only."""
    import copy
    from types import SimpleNamespace
    import tools.probe_mfava_v6 as probe
    from tools.protocol_common import sha256

    monkeypatch.setenv('GITHUB_ACTIONS', 'true')
    monkeypatch.setenv('GITHUB_EVENT_NAME', 'workflow_dispatch')
    monkeypatch.setenv('GITHUB_RUN_ATTEMPT', '1')
    monkeypatch.delenv('SPANVER_ACCEPTANCE', raising=False)
    lock = {'outside_all_gold1200_pair_ids': ['outside-toy'],
            'paired_historical_training_pair_ids': ['historical-toy'],
            'independent_probe_pairs': 0, 'independence_limitation': 'authored exposure fixture'}
    for name, key in [('spanver/model_head.json', 'head_sha256'),
                      ('spanver/evaluate.py', 'evaluator_sha256'),
                      ('spanver/protocol_candidates.py', 'candidate_universe_sha256'),
                      ('tools/auxiliary_adapters_v6.py', 'adapter_sha256')]:
        p = tmp_path / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text('authored fixture\n')
        lock[key] = sha256(p)
    pair = {'pair_id': 'outside-toy', 'model_output': 'А Б', 'document_text': 'Д',
            'spans': [{'start': 0, 'end': 0, 'type': 'entity'}]}
    historical = dict(pair, pair_id='historical-toy')
    groups = {'mfava_probe.jsonl': [pair], 'mfava_paired_human.jsonl': [historical],
              'mfava_paired_our_gold.jsonl': [copy.deepcopy(historical)]}
    plan = {'policy': {'alpha': .1}, 'estimator_parameters': {'kind': 'fixture'}}
    monkeypatch.setattr(probe, 'ROOT', tmp_path)
    monkeypatch.setattr(probe, 'deny_protected_opens', lambda: None)
    monkeypatch.setattr(probe, 'check_plan', lambda: plan)
    monkeypatch.setattr(probe, 'load_auxiliary_registry', lambda *a, **k: (groups, {'probe_lock': lock}))
    monkeypatch.setattr(probe, 'provenance', lambda: {'run_id': 'fixture'})
    calls = []
    class Predictor:
        head = {**plan, 'model_parameters': plan['estimator_parameters'], 'weights_sha256': 'fixture-encoder'}
        def __call__(self, answer, document):
            calls.append((answer, document))
            return {'spans': [{'start': 0, 'end': 0, 'type': 'number'}]}
    def factory(weights, head_path):
        assert weights == 'authored-weights'
        assert head_path == tmp_path / 'spanver/model_head.json'
        return Predictor()
    monkeypatch.setattr(probe.model_runtime, 'ensemble_predictor', factory)
    args = SimpleNamespace(weights='authored-weights', auxiliary_registry=tmp_path / 'sidecar', out='out/toy')
    return probe, args, groups, lock, calls


def test_complete_probe_orchestration_passes_explicit_head_and_reuses_paired_predictions(frozen_probe):
    import json
    probe, args, _, _, calls = frozen_probe
    assert probe.run(args) == 0
    assert len(calls) == 2  # outside + historical, not a third inference for alternative labels
    report = json.loads((probe.ROOT / args.out / 'mfava-human-probe.json').read_text())
    assert report['probe_frozen_before_inference'] and report['independent_probe_pairs'] == 0
    assert report['gold_review_AB_agreement'] is None
    assert all(c['raw']['span_level']['tp'] == 1 for c in report['cohorts'].values())


@pytest.mark.parametrize('change', ['outside-membership', 'paired-membership', 'paired-text', 'head-sha', 'attempt'])
def test_changed_frozen_probe_fails_before_any_prediction(frozen_probe, monkeypatch, change):
    probe, args, groups, lock, calls = frozen_probe
    if change == 'outside-membership':
        lock['outside_all_gold1200_pair_ids'] = ['other']
    elif change == 'paired-membership':
        lock['paired_historical_training_pair_ids'] = ['other']
    elif change == 'paired-text':
        groups['mfava_paired_our_gold.jsonl'][0]['model_output'] = 'Подмена'
    elif change == 'head-sha':
        lock['head_sha256'] = '0' * 64
    else:
        monkeypatch.setenv('GITHUB_RUN_ATTEMPT', '2')
    with pytest.raises(ValueError):
        probe.run(args)
    assert calls == []


@pytest.mark.parametrize('bad_flag', [None, 'silver_weight', 'threshold_or_alpha_search', 'held_access_authorized', 'probe_once_only'])
def test_shared_plan_guard_pins_code_and_research_scope(tmp_path, bad_flag):
    import json
    from tools.auxiliary_experiment_plan_v6 import check_plan
    from tools.protocol_common import sha256
    source = tmp_path / 'only-authored-source.py'; source.write_text('# fixture\n')
    plan = {'schema': 'v6-parallel-auxiliary-experiment-plan-v1', 'silver_weight': .2,
            'threshold_or_alpha_search': False, 'probe_once_only': True,
            'final_campaign_training_authorized': False, 'held_access_authorized': False,
            'default_promotion_authorized': False, 'files_sha256': {source.name: sha256(source)}}
    p = tmp_path / 'data/auxiliary_experiment_v6_plan.json'; p.parent.mkdir()
    if bad_flag:
        plan[bad_flag] = False if bad_flag == 'probe_once_only' else True
    p.write_text(json.dumps(plan))
    if bad_flag:
        with pytest.raises(ValueError, match='preregistration'):
            check_plan(root=tmp_path)
    else:
        assert check_plan(root=tmp_path) == plan
        source.write_text('# changed fixture\n')
        with pytest.raises(ValueError, match='source changed'):
            check_plan(root=tmp_path)


@pytest.mark.parametrize('kind', ['regular-file', 'dangling-symlink'])
def test_completed_frozen_cell_fails_before_plan_or_any_model_or_corpus_open(tmp_path, monkeypatch, kind):
    from pathlib import Path
    from tools.auxiliary_experiment_plan_v6 import check_plan
    p = tmp_path / 'data/auxiliary_experiment_v6_receipt.json'
    p.parent.mkdir()
    if kind == 'regular-file':
        p.write_text('{}\n')
    else:
        p.symlink_to(tmp_path / 'missing-receipt')
    def forbidden(*args, **kwargs):
        raise AssertionError('completed-cell guard must precede every open, even plan reads')
    monkeypatch.setattr(Path, 'open', forbidden)
    with pytest.raises(ValueError, match='already completed'):
        check_plan(root=tmp_path)
