# SPDX-License-Identifier: MIT
# Original V7 numerical diagnosis; LICENSE-V7. Corpus/model work is CI-only.
"""Frozen CE737 -> synthetic-dev, then excluded-C/T decoding diagnostics.

No synthetic generation, main-pretrain fit, VAL, held, runtime promotion or
change to the already-running wave. Aggregate-only publication; raw arrays,
coordinates, labels, scores and predictions remain in CI artifacts.
"""
from collections import Counter
import argparse
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import v7_learning as l
from tools.protocol_common import _append_access_record, provenance, require_acceptance, sha256, write_json
from spanver.v7_inputs import digest
from spanver.v7_decoding import BASE_DECODER, DECODER_GRID, decode_policy

OUT = ROOT / "out/v7-diagnostics"
SHARED = "data/v7_learning_shared_pretrain_001.json"
LONG_RECEIPT = "data/v7_learning_small_ce_001_receipt.json"
DIAG = "ce737-domain-FP-blend-001"
BINS = ("0", "1", "2", "3-5", "6-10", "11+")
SOURCES = {"DL": 0., "lexical50_DL50": .5, "lexical80_DL20": .8,
           "lexical90_DL10": .9, "lexical95_DL05": .95, "lexical_projection_only": 1.}
FAMILIES = {"raw": (BASE_DECODER,), "joint_span_grid": DECODER_GRID,
            "wordmean_min2_merge1": ({"pooling": "word_mean", "min_span_tokens": 2, "merge_gap_tokens": 1},)}


def public(report, name):
    from tools.stage1_evidence import publish
    write_json(OUT / "public" / (name + ".json"), report)
    publish(report)


def metadata():
    paths = {"tools/v7_diagnostics.py", "tests/test_v7_diagnostics.py", LONG_RECEIPT,
             "data/stage1_tradeoff_receipt.json", "docs/reports/stage1-evidence/tradeoff.json"}
    paths.update(f"docs/reports/v7-evidence/learning-small-ce-001/{name}.json"
                 for name in ("OOF", "outer-0", "outer-1", "outer-2", "outer-3", "outer-4"))
    return {**l.source_inventory(), **{name: sha256(ROOT / name) for name in sorted(paths)}}


def historical_reference():
    """Preserve, don't overwrite, the historical GBM ~.37 aggregate anchor.

    Same gold551 reference, different fold/procedure and already selected
    family. An adjacent reference is NOT a paired same-protocol improvement.
    No historical raw scores/labels/model weights are downloaded here.
    """
    receipt = l.read(ROOT / "data/stage1_tradeoff_receipt.json")
    path = ROOT / receipt["report_path"]; report = l.read(path)
    run = l.gh(f"actions/runs/{receipt['run_id']}")
    if (sha256(path) != receipt["report_sha256"] or run["head_sha"] != receipt["head_sha"]
            or run["run_attempt"] != 1 or run["status"] != "completed" or run["conclusion"] != "success"
            or run["path"] != ".github/workflows/stage1-consolidation.yml"
            or run["head_branch"] != "arena/a09b0669-smarty-chumkov" or run["event"] != "workflow_dispatch"
            or report["provenance"]["sha"] != run["head_sha"]
            or str(report["provenance"]["run_id"]) != str(run["id"])
            or report["gold_reference_sha256"] != l.GOLD_CONTRACT["reference_sha256"]
            or report["configuration"] != "stack_gbm"):
        raise ValueError("historical GBM reference source/unchanged gold differs")
    point = report["disjoint_policy_outer_points"]["0.35"]["metrics"]
    return {"label": "historical_stack_gbm_disjoint_policy_Cbudget0.35", "run_id": run["id"],
            "head_sha": run["head_sha"], "report_path": receipt["report_path"], "report_sha256": sha256(path),
            "SpanF1": point["span_level"]["f1"], "tokenFPR": point["token_level"]["fpr"],
            "span_TP_FP_FN": [point["span_level"][k] for k in ("tp", "fp", "fn")],
            "token_TP_FP_FN_TN": [point["token_level"][k] for k in ("tp", "fp", "fn", "tn")],
            "same_gold_reference": True, "same_fold_procedure_as_V7": False,
            "family_already_selected_using_outer_labels": True, "paired_superiority_claim": False}


def load_development(directory):
    """Exact unchanged1,008-pair DEV member only; never a broad registry."""
    directory = Path(directory); directory.mkdir(parents=True, exist_ok=False)
    receipt, report, artifact = l.generation_source(10008)
    name = "synthetic_dev.jsonl"; expected = report["outputs"][name]
    _append_access_record(directory / "access.jsonl", {"phase": "intent_before_synthetic_development_download",
        **provenance(), "operation": "user-directed-frozen-CE737-synthetic-development-diagnosis",
        "generation_run_id": receipt["run_id"], "artifact_id": artifact["id"], "member": name,
        "expected": expected, "other_members_decoded": False, "VAL_or_held_opened": False})
    archive = directory / "source.zip"
    with archive.open("xb") as target:
        subprocess.run(["gh", "api", f"repos/Igorr112323/Smarty_Chumkov/actions/artifacts/{artifact['id']}/zip"],
                       stdout=target, check=True)
    path = directory / name
    with zipfile.ZipFile(archive) as packet:
        entries = [entry for entry in packet.infolist() if entry.filename == name]
        if len(entries) != 1 or entries[0].file_size != expected["bytes"]:
            raise ValueError("one exact synthetic-dev member required")
        with packet.open(entries[0]) as incoming, path.open("xb") as target:
            target.write(incoming.read(expected["bytes"] + 1))
    archive.unlink()
    if path.stat().st_size != expected["bytes"] or sha256(path) != expected["sha256"]:
        raise ValueError("original synthetic-development bytes differ")
    rows = [l.strict_json(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(rows) != 1008 or any(row["split"] != "synthetic_dev" for row in rows):
        raise ValueError("exact whole synthetic-development role required")
    from spanver.v7_synthetic import validate_collection
    from tools.v7_prepare_synthetic import check_opaque_isolation
    qc = validate_collection(rows, expected_worlds=84)
    isolation = check_opaque_isolation(rows, l.read(ROOT / "data/protected_fingerprints.json"))
    return rows, {"generation_run_id": receipt["run_id"], "artifact_id": artifact["id"], "member": name,
                  "payload": expected, "worlds": qc["source_worlds"], "opaque_isolation": isolation}


def ensure_shared_model():
    reference = l.shared_pretrain_source(reference_path=SHARED)
    directory = l.OUT / "pretrain"
    _append_access_record(OUT / "model-access.jsonl", {"phase": "intent_before_shared_model_download",
        **provenance(), "operation": "user-directed-frozen-model-diagnosis", "source": reference,
        "new_optimizer_updates": 0})
    subprocess.run(["gh", "run", "download", str(reference["run"]["id"]), "--name", reference["artifact"]["name"],
                    "--dir", str(directory)], check=True)
    pre = l.read(directory / "pretrain.json")
    if (digest(pre) != reference["report_canonical_sha256"]
            or sha256(directory / "model.safetensors") != reference["model_file"]["sha256"]):
        raise ValueError("exact shared report/model bytes required")
    return pre, reference


def fast_counts(row, predicted):
    """Exact contractual seven counts, without unused candidate-universe work."""
    from spanver.evaluate import match_spans, covered_tokens, token_positions
    answer, gold = row["model_output"], row["spans"]
    tp, _, _ = match_spans(predicted, gold)
    actual = covered_tokens(answer, [(s["start"], s["end"]) for s in gold])
    flagged = covered_tokens(answer, [(s["start"], s["end"]) for s in predicted])
    return [tp, len(predicted) - tp, len(gold) - tp, len(actual & flagged),
            len(flagged - actual), len(actual - flagged), len(token_positions(answer)) - len(actual | flagged)]


def policy_predictions(row, scored, candidates):
    """Exact decoder geometries, reusing pool/threshold/merge work on C.

    Equality against decode_policy for every grid point is regression-tested.
    Avoid recomputing token validation/character pooling six times per tau.
    """
    from spanver.v7_decoding import postprocess_spans
    raw, merged = {}, {}
    words = [match.span() for match in re.finditer(r"\S+", row["model_output"])]
    for policy in candidates:
        threshold, config = policy["threshold"], policy["decoder"]
        if threshold is None:
            yield []
            continue
        key = config["pooling"], threshold
        if key not in raw:
            raw[key] = decode_policy(row["model_output"], scored,
                {"threshold": threshold, "decoder": {**BASE_DECODER, "pooling": config["pooling"]}})
        geometry_config={**config,"min_span_tokens":1}
        merge_key = key + (digest(geometry_config),)
        if merge_key not in merged:
            spans = postprocess_spans(row["model_output"],raw[key],geometry_config)
            merged[merge_key] = [(span, sum(a <= span["end"] and b > span["start"] for a, b in words)) for span in spans]
        yield [span for span, length in merged[merge_key] if length >= config["min_span_tokens"]]


def select_policies(candidates, totals, *, budgets=(None, .35), families=None):
    from tools.bootstrap_v6 import rates
    points = rates(totals)
    masks = {"joint": None} if families is None else families
    selected = {}
    for family, configs in masks.items():
        accepted = [i for i, policy in enumerate(candidates)
                    if configs is None or policy["decoder"] in configs or policy["threshold"] is None]
        choices = {}
        for budget in budgets:
            eligible = [i for i in accepted if budget is None or points[i, 1] <= budget]
            winner = max(eligible, key=lambda i: (points[i, 0], -points[i, 1], candidates[i]["threshold"] is None,
                -(i // 101), -1. if candidates[i]["threshold"] is None else candidates[i]["threshold"], -i))
            choices["max_span_f1" if budget is None else "fpr_budget"] = {**candidates[winner],
                "grid_index": winner, "calibration_SpanF1": float(points[winner, 0]),
                "calibration_tokenFPR": float(points[winner, 1]), "calibration_budget": budget,
                "objective": "max_C_SpanF1_unrestricted" if budget is None else "max_C_SpanF1_subject_to_FPR",
                "target_labels_used_for_policy": False, "per_type_thresholds": False,
                "family": family, "family_grid_size": len(accepted), "grid_sha256": digest(candidates)}
        selected[family] = choices
    return selected["joint"] if families is None else selected


def choose(rows, scores, directory, name, *, configs=None, budgets=(None, .35), families=None):
    """One fixed C-grid, separate unrestricted maxSpanF1 and contractual arms.

    No model/meta fit, target labels, development-test labels, or global outer
    metric enters selection. An unrestricted arm NEVER lowers acceptance FPR.
    """
    import numpy as np
    configs = tuple(DECODER_GRID if configs is None else configs)
    candidates = [{"threshold": threshold, "decoder": dict(config)} for config in configs
                  for threshold in l.THRESHOLDS if threshold is not None]
    candidates.append({"threshold": None, "decoder": dict(BASE_DECODER)})
    counts = np.empty((len(candidates), len(rows), 7), dtype=np.int64)
    for j, row in enumerate(rows):
        cache = {}
        for i, predicted in enumerate(policy_predictions(row, scores[row["pair_id"]], candidates)):
            geometry = tuple((s["start"], s["end"]) for s in predicted)
            if geometry not in cache:
                cache[geometry] = fast_counts(row, predicted)
            counts[i, j] = cache[geometry]
    selected = select_policies(candidates, counts.sum(axis=1), budgets=budgets, families=families)
    directory = Path(directory); directory.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(directory / (name + "-C-counts.npz"), counts=counts)
    write_json(directory / (name + "-C-grid.json"), candidates)
    write_json(directory / (name + "-C-order.json"), [r["pair_id"] for r in rows])
    return selected


def bin_length(n):
    return str(n) if n <= 2 else "3-5" if n <= 5 else "6-10" if n <= 10 else "11+"


def length_histograms(rows, scores, predictions=None):
    """All / exact-contract TP / FP lengths; source text/rows never published."""
    from spanver.evaluate import match_spans, token_positions, covered_tokens
    result = {group: {axis: Counter({b: 0 for b in BINS}) for axis in
              ("unicode_characters", "word_tokens_touched", "contract_covered_tokens", "BPE_tokens_touched")}
              for group in ("all", "TP", "FP")}
    for row in rows:
        answer, gold = row["model_output"], row["spans"]
        predicted = gold if predictions is None else predictions[row["pair_id"]]
        previous = 0
        for index, span in enumerate(predicted):
            matched = index + 1 if predictions is None else match_spans(predicted[:index + 1], gold)[0]
            group = "TP" if matched > previous else "FP"; previous = matched
            a, b = span["start"], span["end"]
            lengths = {"unicode_characters": b - a + 1,
                "word_tokens_touched": sum(x <= b and y >= a for x, y in token_positions(answer)),
                "contract_covered_tokens": len(covered_tokens(answer, [(a, b)])),
                "BPE_tokens_touched": sum(x <= b and y > a for x, y in scores[row["pair_id"]]["offsets"])}
            for key, n in lengths.items():
                result["all"][key][bin_length(n)] += 1
                result[group][key][bin_length(n)] += 1
    return {group: {axis: dict(counts) for axis, counts in axes.items()} for group, axes in result.items()}


def summarize(rows, predictions, directory, *, source_groups=None):
    import numpy as np
    from spanver.evaluate import metrics
    from spanver.v7_inputs import components
    from tools.bootstrap_v6 import rates, weights
    directory = Path(directory); directory.mkdir(parents=True, exist_ok=True)
    groups = components(rows) if source_groups is None else source_groups
    draws = weights(len(groups), 20000, l.SEED)
    np.savez_compressed(directory / "bootstrap-weights.npz", weights=draws)
    arms, arrays = {}, {}
    for arm, predicted in predictions.items():
        metric = metrics(rows, lambda row: predicted[row["pair_id"]])
        counts = np.asarray([fast_counts(row, predicted[row["pair_id"]]) for row in rows], dtype=np.int64)
        # Parity with the unchanged authoritative evaluator, not a weaker metric.
        if counts.sum(axis=0).tolist() != [metric["span_level"][k] for k in ("tp", "fp", "fn")] + [metric["token_level"][k] for k in ("tp", "fp", "fn", "tn")]:
            raise ValueError("diagnostic counter differs from contractual evaluator")
        interval = np.quantile(rates(draws @ np.asarray([counts[g].sum(axis=0) for g in groups])), [.025, .975], axis=0)
        arms[arm] = {"metrics": metric, "SpanF1": metric["span_level"]["f1"], "tokenFPR": metric["token_level"]["fpr"],
            "conditional_CI95": {key: interval[:, i].tolist() for i, key in enumerate(("SpanF1", "tokenFPR"))},
            "contract_point_met": metric["span_level"]["f1"] >= .50 and metric["token_level"]["fpr"] <= .40}
        arrays[arm] = counts
    np.savez_compressed(directory / "seven-counts.npz", **arrays)
    write_json(directory / "row-order.json", {"pair_ids": [row["pair_id"] for row in rows], "source_components": groups})
    write_json(directory / "predictions.json", predictions)
    return arms


def development():
    from safetensors.torch import load_file
    from tools.v7_engineering_pilot import offline
    directory = OUT / "development"; directory.mkdir(parents=True, exist_ok=False)
    rows, source = load_development(directory / "inputs")
    pre, reference = ensure_shared_model()
    model, tokenizer, upstream = l.provision_small()
    model.load_state_dict(load_file(str(l.OUT / "pretrain/model.safetensors"), device="cpu"), strict=True)
    initial = l.tensor_sha(model.state_dict())
    if initial != pre["fit"]["final_model_sha256"]:
        raise ValueError("exact frozen upstream parameter state required")
    encoded = l.Encoded(rows, tokenizer, directory)
    started = time.monotonic()
    with offline():
        scores = l.infer(model, encoded, rows)
    elapsed = time.monotonic() - started
    if l.tensor_sha(model.state_dict()) != initial or any(p.grad is not None for p in model.parameters()):
        raise ValueError("development diagnosis must not update the frozen model")
    predictions = {"fixed_raw_tau_0.5": {}, "fixed_wordmean_tau_0.5": {}, "crosscal_raw_maxSpanF1": {}}
    oracle, labels = {}, Counter()
    for row in rows:
        pid = row["pair_id"]; scored = scores[pid]
        predictions["fixed_raw_tau_0.5"][pid] = l.decode(row["model_output"], scored, .5)
        predictions["fixed_wordmean_tau_0.5"][pid] = decode_policy(row["model_output"], scored,
            {"threshold": .5, "decoder": {**BASE_DECODER, "pooling": "word_mean"}})
        plan, target = encoded(pid)
        labels.update(int(v) for v in target.tolist())
        oracle[pid] = l.decode(row["model_output"], {"offsets": scored["offsets"],
            "probabilities": [float(v == 1) for v in target.tolist()]}, .5)
    worlds = sorted({r["source_group"] for r in rows}, key=lambda g: digest([DIAG, l.SEED, g]))
    assignment = {world: i % 2 for i, world in enumerate(worlds)}
    policies = []
    for fold in range(2):
        calibration = [r for r in rows if assignment[r["source_group"]] != fold]
        targets = [r for r in rows if assignment[r["source_group"]] == fold]
        choice = choose(calibration, scores, directory / "crosscal", f"fold-{fold}",
                        configs=(BASE_DECODER,), budgets=(None,))["max_span_f1"]
        for row in targets:
            predictions["crosscal_raw_maxSpanF1"][row["pair_id"]] = decode_policy(row["model_output"], scores[row["pair_id"]], choice)
        policies.append({"target_fold": fold, "calibration_pairs": len(calibration), "target_pairs": len(targets), "policy": choice})
    groups = [[i for i, row in enumerate(rows) if row["source_group"] == world] for world in worlds]
    arms = summarize(rows, predictions, directory / "metrics", source_groups=groups)
    oracle_result = summarize(rows, {"gold_label_roundtrip_ORACLE_NOT_model": oracle}, directory / "label-roundtrip", source_groups=groups)
    write_json(directory / "scores.json", scores)
    write_json(directory / "crosscal-membership.json", {"world_to_fold": assignment})
    report = {"schema": "v7-learning-diagnostic-synthetic-dev-v1", "iteration": DIAG, "provenance": provenance(),
        "source_sha256": metadata(), "input": source, "shared_model_source": reference,
        "evaluated_pairs": len(rows), "evaluated_spans": sum(len(r["spans"]) for r in rows), "source_worlds": len(worlds),
        "frozen_synthetic_optimizer_updates": pre["fit"]["optimizer_updates"],
        "frozen_synthetic_unique": pre["fit"]["consumed_unique_synthetic_pairs"], "inference_seconds_not_speed_gate": elapsed,
        "arms": arms, "label_roundtrip_ORACLE_NOT_model": oracle_result,
        "BPE_label_counts": {str(k): v for k, v in sorted(labels.items())},
        "gold_span_length_distribution": length_histograms(rows, scores),
        "prediction_length_distributions": {arm: length_histograms(rows, scores, pred) for arm, pred in predictions.items()},
        "crosscal_policies": policies, "crosscal_note": "2whole-world folds inside synthetic-dev; every evaluated row excluded from its threshold calibration. No model fit on dev. Fixed0.5arm uses no dev labels for policy.",
        "diagnostic_direction": "high_crosscal_dev_domain_gap_consistent_not_proven" if arms["crosscal_raw_maxSpanF1"]["SpanF1"] >= .5 else "low_dev_check_optimization_label_pipeline_and_calibration_not_automatic_bug_proof",
        "decision_is_not_a_causal_proof": True, "new_optimizer_updates": 0, "VAL_or_held_opened": False,
        "resamples": 20000, "CI_limits": "conditional on frozen model and calibration policies; whole source worlds, not independent rows",
        "all_pass": True, "PASS_means": "measurement completed, NOT task quality acceptance"}
    write_json(directory / "result.json", report); public(report, "synthetic-dev")
    print(json.dumps({"synthetic_dev_pairs": len(rows), "arms": {a: {k:r[k] for k in ("SpanF1", "tokenFPR")} for a,r in arms.items()},
                      "oracle_is_not_model": oracle_result["gold_label_roundtrip_ORACLE_NOT_model"]["SpanF1"]}), flush=True)
    return report



def fetch_long_fold(fold_index, directory):
    """Authenticate original run/archive, then decode only4 named members.

    Scores had no standalone hash in the first source report: the exact saved
    ZIP digest is therefore verified locally IN CI, before parsing scores.
    No checkpoint/model tensor or sibling fold is extracted from the packet.
    """
    directory = Path(directory); directory.mkdir(parents=True, exist_ok=False)
    receipt = l.read(ROOT / LONG_RECEIPT); expected_run = receipt["run"]
    run = l.gh(f"actions/runs/{expected_run['id']}")
    expected = next(a for a in receipt["all_artifacts"] if a["name"] == f"v7-small-ce-001-outer-{fold_index}")
    artifact = l.gh(f"actions/artifacts/{expected['id']}")
    if (any(run[k] != expected_run[k] for k in ("id", "head_sha", "head_branch", "path", "event", "run_attempt"))
            or run["status"] != "completed" or run["conclusion"] != "success"
            or artifact["digest"] != expected["digest"] or artifact["expired"]
            or artifact["workflow_run"]["id"] != run["id"]
            or artifact["workflow_run"]["head_sha"] != run["head_sha"]):
        raise ValueError("successful original long fold artifact differs")
    names = ("scores.json", "predictions.json", "fold-result.json", "fit/membership.json")
    _append_access_record(directory / "access.jsonl", {"phase": "intent_before_original_C_T_emission_download",
        **provenance(), "run_id": run["id"], "artifact_id": artifact["id"], "artifact_digest": artifact["digest"],
        "outer_fold": fold_index, "members_to_decode": list(names), "model_weights_decoded": False})
    archive = directory / "source.zip"
    with archive.open("xb") as handle:
        subprocess.run(["gh", "api", f"repos/Igorr112323/Smarty_Chumkov/actions/artifacts/{artifact['id']}/zip"],
                       stdout=handle, check=True)
    if "sha256:" + sha256(archive) != artifact["digest"]:
        raise ValueError("original saved score/archive bytes differ from pinned GitHub digest")
    member_hashes = {}
    with zipfile.ZipFile(archive) as packet:
        for name in names:
            entries = [entry for entry in packet.infolist() if entry.filename == f"{fold_index}/{name}"]
            if len(entries) != 1 or entries[0].file_size > 64 * 1024 * 1024:
                raise ValueError("one bounded exact original fold member required")
            target = directory / name; target.parent.mkdir(parents=True, exist_ok=True)
            with packet.open(entries[0]) as incoming, target.open("xb") as handle:
                handle.write(incoming.read(64 * 1024 * 1024 + 1))
            member_hashes[name] = {"sha256": sha256(target), "bytes": target.stat().st_size}
    archive.unlink()
    saved = l.read(directory / "fold-result.json")
    original_path = f"docs/reports/v7-evidence/learning-small-ce-001/outer-{fold_index}.json"
    spec = next(r for r in receipt["reports"] if r["path"] == original_path)
    original = l.read(ROOT / original_path)
    if (sha256(ROOT / original_path) != spec["sha256"] or any(saved[k] != v for k, v in original.items())
            or saved["outer_fold"] != fold_index or saved["provenance"]["sha"] != run["head_sha"]
            or str(saved["provenance"]["run_id"]) != str(run["id"])):
        raise ValueError("original fold aggregate and saved raw report differ")
    return saved, {"run_id": run["id"], "head_sha": run["head_sha"], "artifact_id": artifact["id"],
                   "artifact_digest": artifact["digest"], "archive_bytes_verified_before_score_parse": True,
                   "member_hashes": member_hashes, "no_optimizer_or_weight_payload_parsed": True}


def blend(encoder, lexical, weight):
    if set(encoder) != set(lexical) or not 0 <= weight <= 1:
        raise ValueError("matched excluded base emissions and explicit lexical blend weight required")
    result = {}
    for pid, scored in encoder.items():
        other = lexical[pid]
        if scored["offsets"] != other["offsets"] or len(scored["probabilities"]) != len(other["probabilities"]):
            raise ValueError("identical answer-token geometry required for score blending")
        result[pid] = {"offsets": scored["offsets"], "probabilities": [
            (1. - weight) * a + weight * b for a, b in zip(scored["probabilities"], other["probabilities"])]}
    return result


def gold_fold(fold_index):
    from spanver.evaluate import metrics
    from spanver.v7_inputs import nested_graph
    directory = OUT / "gold-folds" / str(fold_index); directory.mkdir(parents=True, exist_ok=False)
    gold, gold_info = l.load_gold(directory / "inputs-gold")
    graph = nested_graph(gold); chain = graph["chains"][fold_index]; by_id = {r["pair_id"]: r for r in gold}
    saved, source = fetch_long_fold(fold_index, directory / "saved")
    fitting = chain["A_fit_ids"]; calibration = [by_id[i] for i in chain["C_calibration_ids"]]
    targets = [by_id[i] for i in chain["outer_target_ids"]]
    membership = l.read(directory / "saved/fit/membership.json")
    if (saved["node"] != {"name": f"outer-{fold_index}-refit-A", **chain["refit_A"]}
            or membership["node"] != saved["node"]
            or sorted(member["pair_id"] for phase in membership["phases"] for member in phase["members"]
                      if member["source"] == "gold") != fitting):
        raise ValueError("exact original A fit with excluded C/T required; no refitting here")
    scores = l.read(directory / "saved/scores.json")
    expected_scores = set(chain["C_calibration_ids"] + chain["outer_target_ids"])
    if set(scores) != {"encoder", "lexical", "fixed_blend"} or any(set(v) != expected_scores for v in scores.values()):
        raise ValueError("complete original C/T only emissions required")
    if blend(scores["encoder"], scores["lexical"], .5) != scores["fixed_blend"]:
        raise ValueError("original half blend emissions must be reproduced exactly")
    original_predictions = l.read(directory / "saved/predictions.json")
    predictions, results, histograms, policies, c_policies = {}, {}, {}, {}, {}
    for old_arm, source_name in (("small_ce_tokens", "encoder"), ("small_ce_fixed_lexical_half", "fixed_blend")):
        predicted = original_predictions[old_arm]
        if (set(predicted) != set(chain["outer_target_ids"])
                or any(l.decode(row["model_output"], scores[source_name][row["pair_id"]],
                                saved["arms"][old_arm]["policy"]["threshold"]) != predicted[row["pair_id"]] for row in targets)
                or metrics(targets, lambda row: predicted[row["pair_id"]]) != saved["arms"][old_arm]["outer_metrics"]):
            raise ValueError("original long baseline exact prediction/count parity failed")
        arm = "original_" + old_arm; predictions[arm] = predicted
        results[arm] = {"metrics": saved["arms"][old_arm]["outer_metrics"], "policy": saved["arms"][old_arm]["policy"]}
        histograms[arm] = length_histograms(targets, scores[source_name], predicted)
    print(json.dumps({"fold": fold_index, "saved_baselines_exactly_reproduced": True,
                      "calibration_pairs": len(calibration), "targets": len(targets)}), flush=True)
    for source_name, weight in SOURCES.items():
        scored = blend(scores["encoder"], scores["lexical"], weight)
        selections = choose(calibration, scored, directory / "C-grids", source_name, families=FAMILIES)
        for family, choices in selections.items():
            for objective, policy in choices.items():
                arm = source_name + "__" + family + "__" + objective
                predicted = {r["pair_id"]: decode_policy(r["model_output"], scored[r["pair_id"]], policy) for r in targets}
                predictions[arm] = predicted; policies[arm] = policy
                results[arm] = {"metrics": metrics(targets, lambda row: predicted[row["pair_id"]]), "policy": policy,
                    "lexical_weight": weight, "DL_weight": 1. - weight, "score_source": source_name}
                histograms[arm] = length_histograms(targets, scored, predicted)
        c_policies[source_name] = selections
        print(json.dumps({"fold": fold_index, "score_source": source_name,
            "C_raw_unconstrained": selections["raw"]["max_span_f1"],
            "C_joint_unconstrained": selections["joint_span_grid"]["max_span_f1"]}), flush=True)
    write_json(directory / "predictions.json", predictions)
    write_json(directory / "C-policies.json", c_policies)
    write_json(directory / "membership.json", chain)
    report = {"schema": "v7-learning-diagnostic-gold-fold-v1", "iteration": DIAG, "outer_fold": fold_index,
        "provenance": provenance(), "source_sha256": metadata(), "source": source,
        "roles": {"A": len(fitting), "C": len(calibration), "T": len(targets)},
        "gold_contract": l.GOLD_CONTRACT, "gold_access": gold_info, "arms": results,
        "predicted_span_length_histograms": histograms, "gold_span_length_histograms": length_histograms(targets, scores["encoder"]),
        "policies_chosen_only_on_C": True, "T_labels_used_for_policy_or_weight_selection": False,
        "blending_weights_fixed_before_T": SOURCES, "new_encoder_fits": 0, "new_lexical_fits": 0,
        "saved_baseline_prediction_and_count_parity": True, "VAL_or_held_opened": False,
        "runtime_promoted": False, "all_pass": True, "PASS_means": "measurement integrity, NOT contractual quality"}
    write_json(directory / "result.json", report); public(report, f"gold-fold-{fold_index}")
    return report


def add_histograms(histograms):
    result = {}
    for histogram in histograms:
        for group, axes in histogram.items():
            for axis, bins in axes.items():
                target = result.setdefault(group, {}).setdefault(axis, {})
                for name, n in bins.items(): target[name] = target.get(name, 0) + n
    return result


def gold_collect():
    from spanver.v7_inputs import nested_graph
    directory = OUT / "gold-OOF"; directory.mkdir(parents=True, exist_ok=False)
    gold, gold_info = l.load_gold(directory / "inputs-gold")
    graph = nested_graph(gold); folds, predictions, histograms, policies, sources, arm_names = {}, {}, {}, {}, [], None
    for path in sorted((OUT / "downloaded-gold-folds").rglob("result.json")):
        own = l.read(path); fold_index = own["outer_fold"]
        if (fold_index in folds or own["schema"] != "v7-learning-diagnostic-gold-fold-v1"
                or own["provenance"]["sha"] != os.environ["GITHUB_SHA"]
                or own["provenance"]["run_id"] != os.environ["GITHUB_RUN_ID"]
                or own["source_sha256"] != metadata() or own["gold_contract"] != l.GOLD_CONTRACT
                or not own["all_pass"] or own["VAL_or_held_opened"]):
            raise ValueError("complete unique same-run diagnostic fold required")
        scored = l.read(path.parent / "predictions.json")
        if arm_names is None: arm_names = set(scored)
        if set(scored) != arm_names: raise ValueError("same preregistered arms required across folds")
        for arm, predicted in scored.items():
            if set(predicted) != set(graph["chains"][fold_index]["outer_target_ids"]):
                raise ValueError("exact full frozen outer membership required")
            predictions.setdefault(arm, {}).update(predicted)
            histograms.setdefault(arm, []).append(own["predicted_span_length_histograms"][arm])
            policies.setdefault(arm, []).append({"outer_fold": fold_index, **own["arms"][arm]["policy"]})
        folds[fold_index] = own; sources.append(own["source"])
    if set(folds) != set(range(5)) or any(set(p) != {r["pair_id"] for r in gold} for p in predictions.values()):
        raise ValueError("all5complete disjoint OOF folds required; partial diagnostics never pass the next-wave gate")
    arms = summarize(gold, predictions, directory / "metrics")
    original = l.read(ROOT / "docs/reports/v7-evidence/learning-small-ce-001/OOF.json")
    for old_arm in ("small_ce_tokens", "small_ce_fixed_lexical_half"):
        if arms["original_" + old_arm]["metrics"] != original["arms"][old_arm]["metrics"]:
            raise ValueError("full original OOF baseline parity failed")
    reference = historical_reference()
    report = {"schema": "v7-learning-diagnostic-gold-OOF-v1", "iteration": DIAG, "provenance": provenance(),
        "source_sha256": metadata(), "sources": sources, "gold_contract": l.GOLD_CONTRACT,
        "gold_access": gold_info, "OOF_pairs": len(gold), "OOF_spans": sum(len(r["spans"]) for r in gold),
        "completed_outer_folds": sorted(folds), "complete_five_fold_OOF": True,
        "arms": arms, "GBM_historical_reference": reference, "policies_by_outer_fold": policies,
        "predicted_span_length_histograms": {arm: add_histograms(h) for arm, h in histograms.items()},
        "gold_span_length_histograms": add_histograms([f["gold_span_length_histograms"] for f in folds.values()]),
        "unconstrained_diagnostics_do_not_relax_contract": {"SpanF1_min": .50, "tokenFPR_max": .40},
        "original_OOF_exact_prediction_count_parity": True,
        "new_encoder_fits": 0, "new_lexical_fits": 0, "inner_OOF_nodes_executed": 0, "learned_stacking_performed": False,
        "OOF_stacking_cannot_be_fit_on_saved_C_T_or_naively_pooled_other_outer_predictions": True,
        "lexical_projection_is_not_the_historical_GBM_winner": True,
        "blending_weights_fixed_before_T": SOURCES, "resamples": 20000,
        "CI_limits": "conditional on original trained fits and each C policy; whole-source components, no training/selection bootstrap",
        "comparison_is_development_not_independent_test": True, "all_arm_outcomes_retained": True,
        "VAL_or_held_opened": False, "runtime_promoted": False, "all_pass": True,
        "PASS_means": "diagnostic measurement complete, NOT product-quality acceptance"}
    write_json(directory / "result.json", report)
    summary = ["# Frozen V7 diagnostics — no new model fitting", "",
        "Historical reference is adjacent, NOT same-fold paired causal evidence. Lexical token projection is a different model.", "",
        "| Hypothesis / C-only policy | V7 OOF SpanF1 | GBM historical SpanF1 | V7 tokenFPR | GBM historical tokenFPR | Span TP/FP/FN | Token TP/FP/FN/TN |",
        "|---|---:|---:|---:|---:|---|---|"]
    for arm, result in arms.items():
        span, token = result["metrics"]["span_level"], result["metrics"]["token_level"]
        summary.append(f"| {arm} | {result['SpanF1']:.6f} | {reference['SpanF1']:.6f} | {result['tokenFPR']:.6f} | {reference['tokenFPR']:.6f} | "
                       + "/".join(str(span[k]) for k in ("tp", "fp", "fn")) + " | "
                       + "/".join(str(token[k]) for k in ("tp", "fp", "fn", "tn")) + " |")
    summary += ["", "MaxSpanF1 arms have NO tokenFPR eligibility limit. Budgeted arms retain C-FPR≤.35; outer acceptance remains SpanF1≥.50/tokenFPR≤.40.",
                "Raw C grids, row-order, seven-count matrices, frozen predictions, policies and separate Unicode/word/BPE FP/TP length histograms: CI artifacts.",
                "No historical winner overwritten; no runtime/VAL/held promotion. No inner-OOF stacking claim without separately executed excluded base fits."]
    text = "\n".join(summary) + "\n"; (directory / "summary.md").write_text(text, encoding="utf-8")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as handle: handle.write(text)
    public(report, "gold-OOF")
    print(json.dumps({"OOF_pairs": len(gold), "original_baseline_parity": True,
        "reference_GBM": reference, "results": {a:{k:r[k] for k in ("SpanF1", "tokenFPR")} for a,r in arms.items()}}), flush=True)
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--part", choices=("development", "gold-fold", "gold-collect"), required=True)
    parser.add_argument("--fold", type=int, choices=range(5))
    args = parser.parse_args()
    require_acceptance("User-directed V7 frozen synthetic-dev/gold diagnostic; approved sources only, VAL/held closed")
    if (os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch" or os.environ.get("GITHUB_RUN_ATTEMPT") != "1"
            or os.environ.get("GITHUB_REF") != "refs/heads/arena/a09b0669-smarty-chumkov"
            or os.environ.get("GITHUB_REPOSITORY") != "Igorr112323/Smarty_Chumkov"
            or os.environ.get("SPANVER_SOURCE_SHA") != os.environ.get("GITHUB_SHA")):
        raise ValueError("exact-source first-attempt manual diagnostic CI only")
    try:
        if args.part == "development": development()
        elif args.part == "gold-fold" and args.fold is not None: gold_fold(args.fold)
        elif args.part == "gold-collect": gold_collect()
        else: raise ValueError("gold-fold requires an explicit fold")
    except BaseException as error:
        import traceback
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "failure-traceback.txt").write_text(traceback.format_exc(), encoding="utf-8")
        report = {"schema": "v7-learning-diagnostic-failure-v1", "iteration": DIAG, "provenance": provenance(),
            "part": args.part, "outer_fold": args.fold, "error_type": type(error).__name__, "quality_result": None, "all_pass": False}
        try: public(report, "failure-" + args.part)
        except Exception: pass
        raise


if __name__ == "__main__":
    main()
