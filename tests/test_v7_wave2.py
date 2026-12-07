# SPDX-License-Identifier: MIT
"""Authored small rows/probabilities only. Never campaign corpus/model IO."""
from copy import deepcopy
import json
from pathlib import Path
import pytest
from spanver.v7_inputs import nested_graph,digest
from spanver import v7_goldstyle as style
from spanver import v7_candidate_stacking as native
from tools import v7_wave2 as w
from tools.v7_wave2_recipes import SHARED,PROFILES,CHUNKS,CHUNK_UPDATES
from tools.v7_learning_recipes import recipe_for


def population():
    answer="Альфа верна. Бета неверна. Гамма верна."
    start=answer.index("Бета");end=start+len("Бета неверна.")-1
    return [{"pair_id":f"authored-wave2-{i}","doc_id":f"authored-wave2-doc-{i}","split":"train",
        "document_text":f"Авторский независимый документ {i}: Бета верна.","model_output":answer,
        "spans":[{"start":start,"end":end,"text":answer[start:end+1],"type":"contradiction"}]} for i in range(15)]


def scores(row):
    from spanver.claims import candidate_spans
    from spanver.evaluate import token_positions
    offsets=[(a,b+1) for a,b in token_positions(row["model_output"])]
    probabilities=[.8 if "неверна" in row["model_output"][a:b] else .2 for a,b in offsets]
    candidates=candidate_spans(row["model_output"])
    return {"offsets":offsets,"probabilities":probabilities},{"coordinates":[[a,b] for a,b,_ in candidates],
        "probabilities":[.8 if "неверна" in text else .1 for _,_,text in candidates]}


def records_fixture():
    rows=population();chain=nested_graph(rows)["chains"][0];by_id={r["pair_id"]:r for r in rows};records=[]
    for node in chain["inner_OOF"]:
        encoded={};lexical={};candidates={}
        for pid in node["predict_ids"]:
            encoded[pid],candidates[pid]=scores(by_id[pid]);lexical[pid]=deepcopy(encoded[pid])
        records.append({"inner_fold":node["inner_fold"],"node":deepcopy(node),
            "fit_gold_ids":{b:list(node["fit_gold_ids"]) for b in ("encoder","lexical","idf")},
            "shared_pretrain_gold_labels_used":False,"scores":{"encoder":encoded,"lexical":lexical},"native_lexical":candidates})
    return rows,chain,records


def test_eight_profiles_share_full20k2e_CE_and_explicit5_to6_gold_epochs():
    assert len(PROFILES)==8 and CHUNKS*CHUNK_UPDATES==5004
    shared=recipe_for(SHARED)
    assert shared["synthetic_train_pairs"]==20016 and shared["synthetic_epochs"]==2 and shared["gamma"]==0
    assert not shared["learned_meta_head"]
    for name in PROFILES:
        recipe=recipe_for(name)
        assert recipe["synthetic_train_pairs"]==20016 and recipe["synthetic_epochs"]==2
        assert recipe["learned_meta_head"] and recipe["require_completed_diagnostics"]
        assert recipe["pretrain_max_updates"] is None and recipe["gold_max_updates"] is None
        assert recipe["pretrain_training_seconds"] is None and recipe["gold_training_seconds"] is None
        assert recipe["gold_replay_epochs"] in (5,6) and recipe["gold_weight"] in (2.,4.)
        assert "shared_pretrain_receipt" not in recipe  # Never fall back to incomplete CE737.
    assert sum("focal" in name for name in PROFILES)==1
    assert {recipe_for(p)["gold_replay_epochs"] for p in PROFILES if "ce-w4" in p}=={5,6}


def test_arm_groups_do_not_hide_lexical_or_replace_stack_by_blend():
    arms=w.arm_specs();assert len(arms)==20
    assert {s["category"] for s in arms.values()}=={"stacking","blend-grid","lexical-only","DL-diagnostic","lexical-only-meta-ablation"}
    assert {s["lexical_weight"] for s in arms.values() if "lexical_weight" in s}=={0.,.5,.8,.9,.95,1.}
    assert "stack_token_inner_OOF__fpr_budget" in arms and "stack_native_inner_OOF_GBM__fpr_budget" in arms
    for arm,spec in arms.items():
        if spec["objective"]=="max_span_f1" or spec["category"]=="DL-diagnostic":assert not spec["eligible_for_final_ensemble"]
    assert "lexical_native_only__fpr_budget" in arms
    assert "stack_native_lexical_geometry_no_DL__fpr_budget" in arms


def test_gold_style_is_fitted_on_own_A_only_and_counterfactual_answers_remain_equal():
    from spanver.v7_synthetic import world_pairs
    rows=population();chain=nested_graph(rows)["chains"][0];by_id={r["pair_id"]:r for r in rows}
    base=world_pairs(771,0,split="train")
    for node in [chain["refit_A"],*chain["inner_OOF"]]:
        fitting=[by_id[i] for i in node["fit_gold_ids"]]
        result,audit=style.adapt_replay(base,fitting,admitted_gold=rows,excluded_ids=node["excluded_gold_ids"])
        assert len(result)==12 and audit["style_fit_A_pairs"]==len(fitting)
        from tools.data_quality import inspect_strict
        assert inspect_strict(result)["ok"]
        assert audit["source_lineage_isolation"]["excluded_source_lineage"]==0
        assert not audit["gold_text_copied"] and not audit["C_T_used_for_style_fit"]
        assert audit["same_answer_opposite_context_contrasts_checked"]
        by_arm={}
        for row in result:
            assert set(row["source_pair_ids"])-{p["pair_id"] for p in base}<=set(node["fit_gold_ids"])
            arm=row["provenance"]["arm"];by_arm.setdefault(arm,[]).append(row)
            for span in row["spans"]:assert span["text"]==row["model_output"][span["start"]:span["end"]+1]
        for pair in by_arm.values():
            assert pair[0]["model_output"]==pair[1]["model_output"] and bool(pair[0]["spans"])!=bool(pair[1]["spans"])
        changed=deepcopy(rows)
        for row in changed:
            if row["pair_id"] in node["excluded_gold_ids"]:row["spans"]=[]
        assert style.adapt_replay(base,fitting,admitted_gold=changed,excluded_ids=node["excluded_gold_ids"])==(result,audit)


def test_style_excluded_ancestor_cannot_enter_as_an_implicit_donor():
    from spanver.v7_synthetic import world_pairs
    rows=population();chain=nested_graph(rows)["chains"][0]
    # All style donors are excluded: must FAIL rather than quietly drop rows.
    with pytest.raises(ValueError,match="excluded C/T/inner"):
        style.adapt_replay(world_pairs(771,1),rows,admitted_gold=rows,excluded_ids=[r["pair_id"] for r in rows])
    with pytest.raises(ValueError):style.style_profile([{**rows[0],"split":"val"}])


def test_native_features_keep_label_free_geometry_and_lexical_ablation_has_no_DL():
    import numpy as np
    row=population()[0];encoder,candidates=scores(row)
    before=native.candidate_features(row,encoder,candidates)
    altered=deepcopy(row);altered["spans"]=[]
    assert np.array_equal(before,native.candidate_features(altered,encoder,candidates))
    assert before.shape[1]==len(native.BASE_FEATURES+native.DL_FEATURES)
    without=native.candidate_features(row,object(),candidates,include_DL=False)
    assert without.shape[1]==len(native.BASE_FEATURES) and np.array_equal(without,before[:,:len(native.BASE_FEATURES)])
    candidates["coordinates"][0]=[0,0]
    with pytest.raises(ValueError,match="label-free native candidate geometry"):
        native.candidate_features(row,encoder,candidates)


@pytest.mark.parametrize("include_DL",[True,False])
def test_native_GBM_meta_fits_A_inner_predictions_and_no_outer_rows(include_DL):
    rows,chain,records=records_fixture();by_id={r["pair_id"]:r for r in rows}
    fitting=[by_id[i] for i in chain["A_fit_ids"]]
    head,matrix=native.fit_meta(fitting,records,include_DL=include_DL)
    assert head["fit_A_pairs"]==len(fitting) and head["meta_fitted_on_A_inner_OOF_only"]
    assert not head["C_or_T_used_for_meta_fit"] and head["includes_DL"]==include_DL
    assert matrix["weights"].sum()==pytest.approx(len(fitting))
    targets=[by_id[i] for i in chain["refit_A"]["predict_ids"]]
    encoder={};candidates={}
    for row in targets:encoder[row["pair_id"]],candidates[row["pair_id"]]=scores(row)
    out=native.apply_meta(targets,encoder,candidates,head)
    assert set(out)==set(chain["refit_A"]["predict_ids"])
    assert all(out[k]["coordinates"]==candidates[k]["coordinates"] for k in out)
    with pytest.raises(ValueError,match="complete A-inner-OOF"):
        native.fit_meta(rows,records,include_DL=include_DL)
    records[0]["fit_gold_ids"]["idf"].append(chain["outer_target_ids"][0])
    with pytest.raises(ValueError,match="actually excluded inner"):
        native.fit_meta(fitting,records,include_DL=include_DL)


def test_native_policy_C_only_unrestricted_is_separate_and_counts_are_contractual(tmp_path):
    from tools.v7_diagnostics import fast_counts
    row=population()[0];encoder,candidates=scores(row)
    clean=deepcopy(row);clean["pair_id"]="authored-clean";clean["spans"]=[]
    scores_C={row["pair_id"]:candidates,clean["pair_id"]:{**deepcopy(candidates),"probabilities":[.95]*len(candidates["probabilities"])},
              "authored-T-unread":object()}
    choices=w.native_choose([row,clean],scores_C,tmp_path/"C")
    assert choices["fpr_budget"]["calibration_tokenFPR"]<=.35
    assert choices["fpr_budget"]["calibration_budget"]==.35
    assert choices["max_span_f1"]["calibration_budget"] is None
    assert not choices["max_span_f1"]["target_labels_used_for_policy"]
    assert (tmp_path/"C/C-counts.npz").is_file() and (tmp_path/"C/C-grid.json").is_file()
    predicted=native.decode_policy(row["model_output"],candidates,choices["max_span_f1"])
    assert len(fast_counts(row,predicted))==7
    assert any(p["decoder"]["min_span_tokens"]==1 for p in native.policy_candidates([.5,None]))
    assert native.decode_policy(row["model_output"],candidates,{"threshold":None,"decoder":dict(native.CONFIGS[0])})==[]


def test_pinned_predecessor_bytes_verified_before_any_JSON_parse(tmp_path,monkeypatch):
    path=tmp_path/"parent.json";path.write_text("DO NOT PARSE")
    monkeypatch.setattr(w.l,"read",lambda _:pytest.fail("untrusted parent parsed before SHA check"))
    with pytest.raises(ValueError,match="externally pinned"):w.pinned_file(tmp_path,"parent.json","0"*64)


def test_local_campaign_scope_refuses_before_api_or_payload(monkeypatch):
    monkeypatch.delenv("GITHUB_ACTIONS",raising=False)
    monkeypatch.setattr(w.l,"gh",lambda _:pytest.fail("local execution reached network"))
    with pytest.raises(ValueError,match="manual CI required before campaign IO"):w.ci_scope()


def test_workflow_eight_way_parallelism_and_four_stateful_sections_not_eight_pretrains():
    import yaml
    root=Path(__file__).resolve().parent.parent
    doc=yaml.safe_load((root/".github/workflows/v7-wave2.yml").read_text())
    jobs=doc["jobs"]
    assert jobs["outer"]["strategy"]["max-parallel"]==8
    assert jobs["outer"]["strategy"]["matrix"]["profile"]==list(PROFILES)
    assert jobs["outer"]["strategy"]["matrix"]["fold"]==list(range(5))
    assert [jobs[f"shared_{i}"]["needs"] for i in range(4)]==["wave2_code_tests","shared_0","shared_1","shared_2"]
    assert jobs["outer"]["needs"]=="shared_3"
    assert all(jobs[f"shared_{i}"]["timeout-minutes"]<360 for i in range(4))
    assert "receipt_sha256" in jobs["shared_3"]["outputs"]
    parent=yaml.safe_load((root/".github/workflows/v7-pilot-log-diagnostic.yml").read_text())
    assert parent["jobs"]["wave2"]["uses"]=="./.github/workflows/v7-wave2.yml"


@pytest.mark.parametrize("fault",[None,"prefix","focal-pretrain","wrong-model-bytes","gold-style-common"])
def test_full_shared_receipt_is_required_and_consumers_never_fit_synthetic_again(tmp_path,monkeypatch,fault):
    from tools.protocol_common import write_json,sha256
    from tools import v7_learning as l
    pre_dir=tmp_path/"pretrain";pre_dir.mkdir();(pre_dir/"fit").mkdir()
    model=pre_dir/"model.safetensors";model.write_bytes(b"AUTHORED-BYTES-NOT-A-REAL-MODEL")
    write_json(pre_dir/"fit/consumed-ids.json",{"AUTHORED-ONLY":"synthetic"})
    source={"AUTHORED-SOURCE":"a"*64};provenance={"run_id":"123","sha":"c"*40,"run_attempt":"1"}
    actual={"complete_schedule":True,"optimizer_updates":5004,"completed_epochs_by_phase":{"synthetic":2},
        "consumed_unique_synthetic_pairs":20016,"consumed_unique_gold_pairs":0,
        "committed_counts":{"synthetic_pairs":40032,"gold_pairs":0},"cross_job_continuations":[{},{},{}]}
    pre={"schema":"v7-wave2-shared-pretrain-v1","provenance":provenance,"source_sha256":source,
        "recipe":recipe_for(SHARED),"iteration":SHARED,"fit":actual,"gold_labels_used_for_synthetic_fit":False,
        "gold_style_statistics_in_common_pretrain":False,"VAL_or_held_opened":False,"all_pass":True,
        "model_file":{"sha256":sha256(model),"bytes":model.stat().st_size}}
    if fault=="prefix":actual["optimizer_updates"]=737
    elif fault=="focal-pretrain":pre["recipe"]["gamma"]=2.
    elif fault=="gold-style-common":pre["gold_style_statistics_in_common_pretrain"]=True
    write_json(pre_dir/"pretrain.json",pre)
    receipt={"schema":"v7-wave2-shared-pretrain-receipt-v1","wave":w.WAVE,"provenance":provenance,
        "pretrain_report_sha256":sha256(pre_dir/"pretrain.json"),"source_sha256":source,"shared_fit_count":1,
        "shared_by_profiles":list(PROFILES),"model_file":pre["model_file"],
        "consumed_file_sha256":sha256(pre_dir/"fit/consumed-ids.json"),"VAL_or_held_opened":False,"all_pass":True}
    write_json(pre_dir/"shared-receipt.json",receipt)
    monkeypatch.setattr(w,"OUT",tmp_path);monkeypatch.setattr(w.l,"source_inventory",lambda:source)
    monkeypatch.setattr(w,"download",lambda name,path:{"id":789,"name":name,"AUTHORED-metadata-only":True})
    monkeypatch.setenv("SPANVER_V7_PRETRAIN_RECEIPT_SHA256",sha256(pre_dir/"shared-receipt.json"))
    monkeypatch.setenv("GITHUB_RUN_ID","123");monkeypatch.setenv("GITHUB_SHA","c"*40)
    monkeypatch.setattr(l,"fit",lambda *a,**k:pytest.fail("shared initializer consumer re-fitted synthetic"))
    if fault=="wrong-model-bytes":model.write_bytes(b"ALTERED-AUTHORED-BYTES")
    if fault is None:
        got,identity=w.verify_shared()
        assert got==pre and identity["new_synthetic_updates_in_consumer"]==0 and identity["common_pretrain_count"]==1
    else:
        with pytest.raises(ValueError,match="complete common20k/2epoch initializer/receipt required"):
            w.verify_shared()
