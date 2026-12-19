"""Small synthetic regression fixtures only; never open protected repository data."""
import copy

import pytest

from tools.build_gold1200_v2 import select_document_disjoint
from tools.build_gold1200_v3 import remove_protected_training
from tools.convert_labels_v3 import convert_pair
from tools.data_quality import document_keys, inspect_strict, repair_text_and_union, split_integrity
from tools.freeze_data import VERSION, fingerprint, prepare_development
from tools.protocol_common import require_acceptance
from tools.synth_rushallu_v26 import generate


def pair(ident="p", doc="Документ один.", answer="Ответ содержит ошибку.", spans=None, split="train"):
    return {"pair_id": ident, "document_text": doc, "model_output": answer, "spans": spans or [], "split": split, "clean": not spans}


def span(text, start, end):
    return {"text": text, "start": start, "end": end, "type": "unsupported_addition"}


def test_converter_updates_text_preserves_source_and_is_idempotent():
    original = pair(answer="В городе открыт новый музей, который работает ежедневно.", spans=[span("новый", 17, 21)])
    before = copy.deepcopy(original)
    converted = convert_pair(original)
    assert original == before
    for item in converted["spans"]:
        assert item["text"] == converted["model_output"][item["start"]:item["end"] + 1]
        assert item["original_text"] == "новый"
    assert convert_pair(converted) == converted


@pytest.mark.parametrize("start,end", [(-1, 0), (0, 99), (True, 2), (1, 0)])
def test_converter_rejects_invalid_source_not_silent_clipping(start, end):
    with pytest.raises(ValueError, match="invalid inclusive"):
        convert_pair(pair(answer="abc", spans=[span("x", start, end)]))


def test_union_removes_nested_overlap_and_keeps_provenance():
    original = pair(answer="abcdefgh", spans=[span("stale", 0, 4), span("cd", 2, 3), span("efg", 4, 6)])
    repaired = repair_text_and_union(original)
    assert len(repaired["spans"]) == 1
    assert repaired["spans"][0]["text"] == "abcdefg"
    assert len(repaired["spans"][0]["source_spans"]) == 3
    assert repair_text_and_union(repaired) == repaired
    assert inspect_strict([repaired])["ok"]
    assert not inspect_strict([original])["ok"]


@pytest.mark.parametrize("bad", [span("abc", True, 2), span("abc", 0, 3), span("wrong", 0, 2)])
def test_strict_qc_rejects_wrong_coordinate_or_slice(bad):
    assert not inspect_strict([pair(answer="abc", spans=[bad])])["ok"]


def test_strict_qc_rejects_overlap_and_duplicate_content():
    item = pair(answer="abcd", spans=[span("abc", 0, 2), span("bc", 1, 2)])
    assert "overlapping_or_nested_spans" in inspect_strict([item])["errors"]
    assert "duplicate_document_answer" in inspect_strict([pair(), pair("other")])["errors"]


def test_doc_identity_uses_text_not_row_ids_and_normalizes_unicode_whitespace():
    first = pair(doc="  РЕКА\u00a0течёт\nна север. ")
    second = pair("other", doc="река течёт на север.")
    assert document_keys(first) & document_keys(second)
    component = pair(doc="## A\nПервый документ.\n## B\nВторой документ.")
    assert document_keys(component) & document_keys(pair(doc="второй документ."))
    assert not split_integrity({"train": [first], "held": [second]})["ok"]


def test_embedded_training_copy_is_filtered_as_well_as_standalone():
    held = [pair("held", doc="тот же документ", split="extra")]
    embedded = [pair("leak", doc="ТОТ ЖЕ ДОКУМЕНТ", split="train_extra"), pair("safe", split="train_extra"), held[0]]
    assert [row["pair_id"] for row in remove_protected_training(embedded, held)] == ["safe", "held"]


def test_v2_document_split_replaces_leaks_without_moving_held(monkeypatch):
    monkeypatch.setattr("tools.build_gold1200_v2.MFAVA_IN_SET", 4)
    monkeypatch.setattr("tools.build_gold1200_v2.MFAVA_HELD", 2)
    rows = [pair("leak", doc="shared"), pair("ok", doc="train"), pair("h1", doc="shared"), pair("h2", doc="held"), pair("reserve", doc="reserve")]
    train, held = select_document_disjoint(rows)
    assert [item["pair_id"] for item in held] == ["h1", "h2"]
    assert [item["pair_id"] for item in train] == ["ok", "reserve"]
    assert split_integrity({"train": train, "held": held})["ok"]


def test_training_registry_blocks_all_historical_held_and_val():
    historical = pair("oldheld", doc="historical document", split="extra")
    val = pair("val", doc="validation document", split="val")
    safe = pair("safe", doc="training document")
    duplicate = pair("leak", doc="HISTORICAL DOCUMENT", split="train_extra")
    fingerprints = fingerprint({"historical_held": [historical], "validation": [val]}, {})
    train, validation, quarantine = prepare_development(([safe, val], [duplicate], []), fingerprints)
    assert fingerprints["version"] == VERSION
    assert [item["pair_id"] for item in train] == ["safe"]
    assert [item["pair_id"] for item in validation] == ["val"]
    assert quarantine[0]["pair_id"] == "leak"


def test_generator_inclusive_coordinates_all_three_styles_without_ml_dependencies():
    documents = [
        "В прибрежном поселении археологи обнаружили древнейшую керамическую мастерскую, украшенную сложными орнаментами.",
        "Сотрудники обсерватории зарегистрировали необычное излучение далёкой галактики, расположенной возле созвездия Ориона.",
        "Экспериментальная лаборатория разработала особую технологию восстановления повреждённых нервных волокон у животных.",
    ]
    rows = [pair(str(index), doc=doc, answer="Исходный ответ достаточно длинный для генератора синтетических примеров. Второе предложение для вставки.") for index, doc in enumerate(documents)]
    generated = generate(rows, 3)
    assert len(generated) == 3
    assert {item["source_style"] for item in generated} == {"whole", "clause", "short"}
    assert inspect_strict(generated)["ok"]
    for item in generated:
        assert item["donor_document_sha256"]
        assert item["spans"][0]["end"] < len(item["model_output"])


def test_generator_empty_pool_is_not_random_range_error():
    assert generate([pair()], 5) == []


def test_environment_flag_alone_cannot_enable_local_held(monkeypatch):
    monkeypatch.setenv("SPANVER_ACCEPTANCE", "1")
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    with pytest.raises(SystemExit, match="workflow"):
        require_acceptance("testing local rejection")


def test_synthetic_insertion_never_drops_preexisting_gold():
    answer = "Ошибка уже присутствует в исходном ответе. Второе предложение достаточно длинное для генератора."
    rows = [pair(str(index), doc=("Совершенно посторонняя длинная информация о музейных экспонатах, расположенных в старинном кирпичном здании. " if index % 2 else "Астрономы наблюдали необыкновенное скопление ярчайших галактик, удалённых на огромное расстояние от обсерватории. "), answer=answer, spans=[span("Ошибка", 0, 5)]) for index in range(3)]
    generated = generate(rows, 3)
    assert all(item["source_style"] == "short" for item in generated)


def test_frozen_evaluation_repeats_cannot_be_deleted_or_change_weight_silently():
    first = pair('first', spans=[span('Ответ', 0, 4)])
    repeated = dict(first, pair_id='repeat')
    report = inspect_strict([first, repeated], preserve_evaluation_membership=True)
    assert report['ok']
    assert report['pairs'] == 2  # source observations/weights are retained
    assert report['normalized_input_repeats'] == 1
    assert report['repeated_pair_ids'] == ['repeat']
    assert not inspect_strict([first, repeated])['ok']  # never allowed in active train
    conflicting = dict(first, pair_id='conflict', spans=[], clean=True)
    report = inspect_strict([first, conflicting], preserve_evaluation_membership=True)
    assert not report['ok']
    assert report['errors']['conflicting_annotations_for_identical_input'] == 1


def test_positive_annotation_pooling_keeps_all_source_observations_and_provenance():
    from tools.data_quality import reconcile_positive_annotations

    a = pair('annotation-a', answer='abcdefghij', spans=[span('abc', 0, 2)])
    b = pair('annotation-b', answer='abcdefghij', spans=[span('hij', 7, 9)])
    pooled = reconcile_positive_annotations([a, b])
    assert [item['pair_id'] for item in pooled] == ['annotation-a', 'annotation-b']
    assert all([(s['start'], s['end']) for s in item['spans']] == [(0, 2), (7, 9)] for item in pooled)
    assert pooled[0]['annotation_reconciliation']['original_observation_spans'] == a['spans']
    assert pooled[1]['annotation_reconciliation']['original_observation_spans'] == b['spans']
    assert inspect_strict(pooled, preserve_evaluation_membership=True)['ok']
    clean = pair('clean', answer='abcdefghij')
    unresolved = reconcile_positive_annotations([a, clean])
    assert unresolved == [a, clean]
    assert not inspect_strict(unresolved, preserve_evaluation_membership=True)['ok']


def test_frozen_output_pin_detects_data_drift_without_reading_held(tmp_path):
    import json
    from tools.freeze_data import frozen_integrity

    data = tmp_path / 'data'
    data.mkdir()
    approved = {'version': VERSION, 'all_pass': True, 'protected_fingerprints_sha256': 'fp', 'outputs': {'train.jsonl': {'sha256': 'approved'}}}
    (data / 'frozen_manifest.json').write_text(json.dumps(approved))
    assert frozen_integrity(tmp_path, {'train.jsonl': {'sha256': 'approved'}}, 'fp', acceptance=False)['ok']
    assert not frozen_integrity(tmp_path, {'train.jsonl': {'sha256': 'modified'}}, 'fp', acceptance=False)['ok']
    assert not frozen_integrity(tmp_path, {'train.jsonl': {'sha256': 'approved'}}, 'stale', acceptance=False)['ok']


def test_development_builder_reproduces_approved_train_val_without_any_protected_open(tmp_path, monkeypatch):
    import json
    import tools.freeze_data as builder
    from tools.protocol_common import sha256
    from tools.training_registry import load_registry

    gold = [pair('train'), pair('val', doc='Отдельный документ проверки.', answer='Другая проверочная строка.', split='val')]
    sources = [gold, [], []]
    for name, rows in zip(builder.DEVELOPMENT_SOURCES, sources):
        builder.write_jsonl(tmp_path / name, rows)
    shas = {name: sha256(tmp_path / name) for name in builder.DEVELOPMENT_SOURCES}
    fp = builder.fingerprint({'historical_held': [], 'validation': [gold[1]]}, shas)
    directory = tmp_path / 'data'
    directory.mkdir()
    fp_path = directory / 'protected_fingerprints.json'
    builder.write_json(fp_path, fp)
    train, val, _ = builder.prepare_development(sources, fp)
    expected = {'version': VERSION, 'all_pass': True, 'protected_fingerprints_sha256': sha256(fp_path), 'outputs': {}}
    for role, rows in [('train', train), ('val', val)]:
        path = tmp_path / 'expected' / f'{role}.jsonl'
        builder.write_jsonl(path, rows)
        expected['outputs'][path.name] = {'sha256': sha256(path)}
    builder.write_json(directory / 'frozen_manifest.json', expected)
    builder.write_json(directory / 'freeze_evidence.json', {
        'conclusion': 'success', 'event': 'workflow_dispatch',
        'run_url': 'https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/123',
        'files_sha256': {'frozen_manifest.json': sha256(directory / 'frozen_manifest.json')},
    })
    original = builder.read_jsonl
    opened = []
    def guarded(path):
        assert path.relative_to(tmp_path).as_posix() in builder.DEVELOPMENT_SOURCES
        opened.append(str(path))
        return original(path)
    monkeypatch.setattr(builder, 'read_jsonl', guarded)
    manifest = builder.build(tmp_path / 'out', fingerprint_path=fp_path, root=tmp_path)
    assert manifest['all_pass'] and len(opened) == 3
    loaded_train, loaded_val = load_registry(tmp_path / 'out', root=tmp_path)
    assert loaded_train == train and loaded_val == val
    (tmp_path / 'out/train.jsonl').write_text('{}\n')
    with pytest.raises(ValueError, match='SHA mismatch'):
        load_registry(tmp_path / 'out', root=tmp_path)


def test_data_readme_uses_only_pinned_public_ci_evidence(tmp_path):
    import json
    import shutil
    from pathlib import Path
    from tools.summarize_data_release import main

    source = Path(__file__).resolve().parent.parent / 'data'
    names = ('freeze_evidence.json', 'frozen_manifest.json', 'protected_fingerprints.json', 'qc.json', 'access_evidence.json', 'access-audit.json', 'training_evidence.json', 'lexical_candidate_verification.json', 'encoder_evidence.json', 'encoder_candidate_verification.json')
    for name in names:
        shutil.copyfile(source / name, tmp_path / name)
    main(['--directory', str(tmp_path)])
    text = (tmp_path / 'README.md').read_text(encoding='utf-8')
    audit = json.loads((tmp_path / 'access-audit.json').read_text(encoding='utf-8'))
    assert audit['provenance']['run_url'] in text
    assert f"intent **{audit['intent_count']}**" in text
    training = json.loads((tmp_path / 'lexical_candidate_verification.json').read_text(encoding='utf-8'))
    assert training['provenance']['run_url'] in text and training['weights_sha256'] in text
    assert f"{training['val']['span_level']['f1']:.6f}" in text
    encoder = json.loads((tmp_path / 'encoder_candidate_verification.json').read_text(encoding='utf-8'))
    assert encoder['provenance']['run_url'] in text and encoder['weights_sha256'] in text
    assert f"{encoder['validation']['candidate_confusion']['f1']:.6f}" in text and 'не contract Span F1' in text
    (tmp_path / 'encoder_candidate_verification.json').write_text('{}\n', encoding='utf-8')
    with pytest.raises(ValueError, match='encoder evidence SHA'):
        main(['--directory', str(tmp_path)])
    shutil.copyfile(source / 'encoder_candidate_verification.json', tmp_path / 'encoder_candidate_verification.json')
    encoder_pin = json.loads((tmp_path / 'encoder_evidence.json').read_text(encoding='utf-8'))
    encoder_pin['files_sha256'] = {'../held-never-open.jsonl': '0' * 64}
    (tmp_path / 'encoder_evidence.json').write_text(json.dumps(encoder_pin), encoding='utf-8')
    with pytest.raises(ValueError, match='only public encoder'):
        main(['--directory', str(tmp_path)])
    shutil.copyfile(source / 'encoder_evidence.json', tmp_path / 'encoder_evidence.json')
    (tmp_path / 'lexical_candidate_verification.json').write_text('{}\n', encoding='utf-8')
    with pytest.raises(ValueError, match='training evidence SHA'):
        main(['--directory', str(tmp_path)])
    shutil.copyfile(source / 'lexical_candidate_verification.json', tmp_path / 'lexical_candidate_verification.json')
    (tmp_path / 'access-audit.json').write_text('{}\n', encoding='utf-8')
    with pytest.raises(ValueError, match='access evidence SHA'):
        main(['--directory', str(tmp_path)])
    approval = json.loads((tmp_path / 'freeze_evidence.json').read_text(encoding='utf-8'))
    approval['files_sha256']['../held-never-open.jsonl'] = '0' * 64
    (tmp_path / 'freeze_evidence.json').write_text(json.dumps(approval), encoding='utf-8')
    with pytest.raises(ValueError, match='allowlisted public'):
        main(['--directory', str(tmp_path)])
