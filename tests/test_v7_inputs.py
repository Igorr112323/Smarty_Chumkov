"""Authored temporary byte packets/lineages only; no real TRAIN/VAL data."""
import copy
import hashlib
import pytest
from spanver import v7_inputs as m


def row(pid, doc=None):
    answer = "📎 итог 12; ещё 12."
    start = answer.rindex("12")
    return {"pair_id": pid, "split": "train", "document_text": doc or "Авторский факт " + pid,
            "model_output": answer, "spans": [{"start": start, "end": start + 1, "text": "12", "type": "number"}], "clean": False}


def packet(rows):
    raw = m.canonical({"schema": "v6-auto-QC-candidate-dataset-v1", "dataset_name": "gold-qc", "items": rows})
    return raw, contract(raw, rows)


def contract(raw, rows):
    return {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw), "pairs": len(rows),
            "spans": sum(len(r["spans"]) for r in rows), "reference_sha256": m.digest(rows)}


def test_original_order_metadata_repeats_inclusive_unicode_are_never_repaired_or_deduplicated():
    rows = [row("b", "Тот же исходный документ"), row("a", "Тот же исходный документ")]
    raw, c = packet(rows); actual, qc = m.decode_gold(raw, c)
    assert actual == rows and [r["pair_id"] for r in actual] == ["b", "a"]
    assert qc["ok"] and qc["spans"] == 2 and qc["normalized_input_repeats"] == 1
    assert qc["evaluation_membership_preserved"] is True
    assert m.canonical({"schema": "v6-auto-QC-candidate-dataset-v1", "dataset_name": "gold-qc", "items": actual}) == raw


def test_byte_contract_is_checked_before_json_parser(monkeypatch):
    raw, c = packet([row("a")])
    def refuse(_): raise AssertionError("parser must not be called on wrong bytes")
    monkeypatch.setattr(m, "strict_json", refuse)
    with pytest.raises(ValueError, match="before parsing"): m.decode_gold(raw + b" ", c)


@pytest.mark.parametrize("change", ["role", "schema", "name", "extra", "order", "bounds", "boolean", "text", "overlap", "clean", "type"])
def test_geometry_role_order_and_metadata_fail_closed(change):
    rows = [row("b"), row("a")]; raw, original = packet(rows)
    body = m.strict_json(raw)
    if change == "role": body["items"][0]["split"] = "val"
    elif change == "schema": body["schema"] = "mixed-registry"
    elif change == "name": body["dataset_name"] = "train-qc"
    elif change == "extra": body["val"] = []
    elif change == "order": body["items"].reverse()
    elif change == "bounds": body["items"][0]["spans"][0]["end"] = 1000
    elif change == "boolean": body["items"][0]["spans"][0]["start"] = True
    elif change == "text": body["items"][0]["spans"][0]["text"] = "repair forbidden"
    elif change == "overlap": body["items"][0]["spans"] *= 2
    elif change == "clean": body["items"][0]["clean"] = True
    else: body["items"][0]["spans"][0]["type"] = "new-type"
    damaged = m.canonical(body)
    c = {**original, "sha256": hashlib.sha256(damaged).hexdigest(), "bytes": len(damaged)}
    if change not in {"order", "role", "schema", "name", "extra"}:
        c["reference_sha256"] = m.digest(body["items"]); c["spans"] = sum(len(r["spans"]) for r in body["items"])
    with pytest.raises(ValueError): m.decode_gold(damaged, c)


@pytest.mark.parametrize("raw", [b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":Infinity}'])
def test_duplicate_or_nonfinite_json_fails(raw):
    with pytest.raises(ValueError): m.strict_json(raw)


def test_transitive_ancestor_and_both_sides_exclusion_removes_siblings_not_just_target_id():
    parent, other = row("parent"), row("other")
    target, sibling, child = row("target"), row("sibling"), row("grandchild")
    target["source_pair_id"] = "parent"; sibling["donor_pair_id"] = "parent"; child["base_pair_id"] = "target"
    admitted = [parent, target, sibling, child, other]
    lineage = m.lineage_index(admitted)
    assert lineage["parent"] < lineage["target"] < lineage["grandchild"]
    kept, audit = m.isolate_fit(admitted, ["other", "sibling", "grandchild", "parent"], ["target"])
    assert [r["pair_id"] for r in kept] == ["other"] and audit["excluded_source_lineage"] == 3
    assert audit["transitive_closure_on_fit_and_target_sides"] and not audit["gold_partition_changed"]
    assert sorted(map(len, m.components(admitted))) == [1, 4]


@pytest.mark.parametrize("change", ["missing", "cycle", "duplicate", "parent_type", "list_type", "hash", "empty_hash", "doc_ids", "role"])
def test_incomplete_or_invalid_lineage_is_not_invented(change):
    rows = [row("a"), row("b")]
    if change == "missing": rows[1]["source_pair_id"] = "unknown"
    elif change == "cycle": rows[0]["source_pair_id"] = "b"; rows[1]["source_pair_id"] = "a"
    elif change == "duplicate": rows[1]["pair_id"] = "a"
    elif change == "parent_type": rows[0]["source_pair_id"] = ["b"]
    elif change == "list_type": rows[0]["ancestor_pair_ids"] = "b"
    elif change == "hash": rows[0]["donor_document_sha256"] = "bad"
    elif change == "empty_hash": rows[0]["source_document_sha256"] = ""
    elif change == "doc_ids": rows[0]["doc_ids"] = "not-a-list"
    else: rows[1]["split"] = "synthetic_dev"
    with pytest.raises(ValueError): m.lineage_index(rows)


def test_document_normalization_header_id_and_explicit_donor_keys_join_sources():
    a, b, c, d = row("a", "## doc-A\nФакт ё"), row("b", " ФАКТ Ё "), row("c"), row("d")
    c["doc_ids"] = ["doc-A"]; d["donor_document_sha256"] = hashlib.sha256(c["document_text"].encode()).hexdigest()
    assert len(m.components([a, b, c, d])) == 1


@pytest.mark.parametrize("kind", ["id", "normalized", "ancestor", "donor"])
def test_opaque_protected_fingerprints_exclude_without_opening_text_or_labels(kind):
    parent, child = row("parent"), row("child"); child["source_pair_id"] = "parent"
    protected = {"roles": {"opaque-held-union": {"pair_ids": [], "document_keys": []}}}
    role = protected["roles"]["opaque-held-union"]
    if kind == "id": role["pair_ids"] = ["child"]
    elif kind == "ancestor": role["pair_ids"] = ["parent"]
    elif kind == "normalized": role["document_keys"] = [next(k for k in m.input_keys(child) if k.startswith("norm:"))]
    else:
        child["donor_document_sha256"] = "d" * 64; role["document_keys"] = ["raw:" + "d" * 64]
    with pytest.raises(ValueError, match="protected fingerprint"): m.opaque_isolation([parent, child], protected)
    assert not m.opaque_isolation([row("safe")], protected)["protected_texts_or_labels_opened"]


def population():
    return [row(f"component-{i}-answer-{j}", f"Авторский непересекающийся документ {i}") for i in range(30) for j in range(2)]


def test_proposed_five_by_three_DAG_has_whole_source_targets_separate_calibration_and_no_label_partition():
    rows = population(); graph = m.nested_graph(rows)
    assert graph["encoder_gold_fit_nodes"] == 20 and graph["lexical_gold_fit_nodes"] == 20 and graph["meta_fit_nodes"] == 5
    assert graph["model_fitting_authorized_by_graph"] is False
    all_ids = {r["pair_id"] for r in rows}; seen = set()
    for chain in graph["chains"]:
        a, c, t = (set(chain[k]) for k in ("A_fit_ids", "C_calibration_ids", "outer_target_ids"))
        assert a | c | t == all_ids and not (a & c or a & t or c & t or seen & t)
        seen |= t; inner_seen = set()
        for node in chain["inner_OOF"]:
            fit, pred, excluded = (set(node[k]) for k in ("fit_gold_ids", "predict_ids", "excluded_gold_ids"))
            assert fit == a - pred and pred <= a and excluded == t | c | pred and not inner_seen & pred
            inner_seen |= pred
        assert inner_seen == a and set(chain["refit_A"]["fit_gold_ids"]) == a
        assert set(chain["policy_fit_ids"]) == c and set(chain["meta_fit_ids"]) == a
        for group in graph["source_component_indices"]:
            assert len({graph["outer_assignment"][rows[i]["pair_id"]] for i in group}) == 1
    assert seen == all_ids and m.validate_nested_graph(rows, graph)
    changed = copy.deepcopy(rows)
    for r in changed: r["spans"] = []; r["clean"] = True
    assert m.nested_graph(changed) == graph
    graph["chains"][0]["refit_A"]["fit_gold_ids"] += graph["chains"][0]["C_calibration_ids"]
    with pytest.raises(ValueError): m.validate_nested_graph(rows, graph)


def test_auxiliary_bridge_is_excluded_not_used_to_move_frozen_gold_folds():
    rows = population(); original = m.nested_graph(rows); chain = original["chains"][0]
    target = chain["outer_target_ids"][0]; fit = chain["A_fit_ids"][0]
    bridge = row("new-auxiliary-bridge"); bridge["parent_pair_ids"] = [target, fit]
    kept, _ = m.isolate_fit(rows + [bridge], chain["A_fit_ids"] + [bridge["pair_id"]], chain["outer_target_ids"] + chain["C_calibration_ids"])
    assert [r["pair_id"] for r in kept] == chain["A_fit_ids"]
    assert m.nested_graph(rows) == original


def test_too_few_independent_components_stops_instead_of_reducing_number_of_folds():
    with pytest.raises(ValueError, match="not enough independent"): m.nested_graph([row(str(i), "один документ") for i in range(50)])
