# SPDX-License-Identifier: MIT
"""Pure, preregistered pseudo-label admission. No IO, gold repair or evaluation.

Teachers are the two *saved synthetic-only* small/base5004 initializers. Inner
own-A gold-trained teacher weights were not retained; reconstructing those fits
would be an unauthorized replay. Neither teacher has seen gold/C/T. All raw
scores, rejections and actual selected IDs stay in native CI artifacts.
"""
from collections import Counter, defaultdict
from copy import deepcopy
import math
import re

from spanver.v7_inputs import digest, input_keys, isolate_fit, opaque_isolation
from spanver.v7_span_style import length_statistics, compare_statistics
from tools.data_quality import document_keys, inspect_strict, pair_key

CONFIG = {
    "schema": "v7-wave6-confidence-agreement-self-training-v1",
    "teachers": ["small_synthetic_only_5004", "base_synthetic_only_5004"],
    "teacher_gold_presentations": 0,
    "teacher_refits": 0,
    "minimum_token_confidence": 0.90,
    "minimum_mean_token_confidence": 0.95,
    "character_positive_masks_must_agree_exactly": True,
    "confidence_thresholds_fitted_on_C_or_T": False,
    "minimum_isolated_unlabeled_pool": 2048,
    "minimum_selected_per_own_A": 512,
    "minimum_selected_positive_and_clean_each": 32,
    "maximum_selected_per_own_A": 16000,
    "sampling": "largest_feasible_own_A_class_and_coarse_span_length_quotas_then_confidence_and_fixed_hash",
    "maximum_positive_pair_prevalence_delta": 0.02,
    "maximum_full_span_length_histogram_TV": 0.10,
    "pseudo_pair_weight_range": [0.05, 0.25],
    "pseudo_passes": 1,
    "baseline_gold_passes": 6,
    "baseline_TV0_replay_passes": 6,
    "matches_legal_total_steps_or_supplemental_count": False,
    "pad_repeat_relax_or_T_tune_if_infeasible": False,
}


def validate_config(value):
    if value != CONFIG: raise ValueError("exact preregistered pseudo-label recipe required")
    return digest(value)


def isolate_unlabeled(rows, gold, fingerprints):
    """Exclude protected fingerprints and ALL551 gold sources before teachers.

    The input rows carry no human annotations. Placeholder empty spans exist
    only for the encoder's shared input interface and are never clean targets.
    """
    blocked_docs, blocked_ids = set(), set()
    for role in fingerprints["roles"].values():
        blocked_docs.update(role["document_keys"]); blocked_ids.update(role["pair_ids"])
    for row in gold:
        blocked_docs.update(document_keys(row)); blocked_ids.add(row["pair_id"])
    kept, rejected, seen = [], Counter(), set()
    for row in rows:
        input_keys(row)
        if row.get("label_source") != "unlabeled" or row.get("unlabeled_NOT_negative") is not True or row.get("spans") != []:
            raise ValueError("only original unannotated document-answer rows may enter the pool")
        if row["pair_id"] in blocked_ids or document_keys(row) & blocked_docs:
            rejected["protected_or_original_gold_source"] += 1; continue
        key = pair_key(row)
        if key in seen: rejected["duplicate_document_answer"] += 1; continue
        seen.add(key); kept.append(deepcopy(row))
    proof = opaque_isolation(kept, fingerprints) if kept else None
    return kept, {"input_unlabeled_rows": len(rows), "isolated_rows": len(kept),
                  "rejection_counts": dict(rejected), "all_original_gold_sources_excluded": True,
                  "opaque_protected_isolation": proof, "VAL_or_held_labels_opened": False}


def _teacher_mask(answer, score):
    offsets, probabilities = score["offsets"], score["probabilities"]
    if not offsets or len(offsets) != len(probabilities): raise ValueError("complete teacher offsets/scores required")
    mask, coverage, confidence = set(), set(), []
    previous = 0
    for (a, b), p in zip(offsets, probabilities):
        if (type(a) is not int or type(b) is not int or not 0 <= a < b <= len(answer) or a < previous
                or isinstance(p, bool) or not isinstance(p, (int, float)) or not math.isfinite(p) or not 0 <= p <= 1):
            raise ValueError("finite ordered untruncated teacher answer-token scores required")
        previous = b
        active = {i for i in range(a, b) if not answer[i].isspace()}
        coverage.update(active)
        if not active: continue
        confidence.append(max(p, 1 - p))
        if p >= .5: mask.update(active)
    expected = {i for i, char in enumerate(answer) if not char.isspace()}
    if coverage != expected or not confidence: raise ValueError("every nonwhite answer character needs teacher coverage")
    return mask, min(confidence), sum(confidence) / len(confidence)


def confidence_label(row, teacher_scores):
    if set(teacher_scores) != set(CONFIG["teachers"]): raise ValueError("both immutable synthetic-only teachers required")
    if row.get("label_source") != "unlabeled" or row.get("unlabeled_NOT_negative") is not True:
        raise ValueError("pseudo labels cannot replace a gold annotation")
    values = [_teacher_mask(row["model_output"], teacher_scores[t]) for t in CONFIG["teachers"]]
    if values[0][0] != values[1][0]: return None, "teacher_character_mask_disagreement"
    minimum, mean = min(v[1] for v in values), min(v[2] for v in values)
    if minimum < CONFIG["minimum_token_confidence"]: return None, "token_confidence"
    if mean < CONFIG["minimum_mean_token_confidence"]: return None, "mean_confidence"
    answer, positive = row["model_output"], values[0][0]
    # Join positive characters across whitespace only, not across a supported
    # token. Boundaries are teacher token boundaries, never snapped to gold.
    intervals = []
    for i in sorted(positive):
        if intervals and not answer[intervals[-1][1] + 1:i].strip(): intervals[-1][1] = i
        else: intervals.append([i, i])
    spans = [{"start": a, "end": b, "text": answer[a:b+1], "type": "unsupported_addition"} for a, b in intervals]
    result = deepcopy(row)
    result.update(pair_id="v7wave6-pseudo-" + digest([row["pair_id"], spans, CONFIG]),
                  parent_pair_id=row["pair_id"], spans=spans, clean=not spans,
                  label_source="ensemble_pseudo_NOT_human_gold", unlabeled_NOT_negative=False)
    low, high = CONFIG["pseudo_pair_weight_range"]
    weight = max(low, min(high, low + (high - low) * (mean - .90) / .10))
    result["pseudo_label"] = {"recipe_sha256": digest(CONFIG), "teachers": list(CONFIG["teachers"]),
        "minimum_token_confidence": minimum, "mean_token_confidence": mean, "pair_weight": weight,
        "both_teacher_scores_sha256": digest(teacher_scores), "teacher_gold_presentations": 0,
        "type_is_placeholder_NOT_inferred_semantic_error_type": True}
    if not inspect_strict([result])["ok"]: raise ValueError("teacher label geometry failed strict original TRAIN QC")
    return result, "admitted"


def stratum(row):
    if not row["spans"]: return "clean"
    n = sum(len(re.findall(r"\S+", s["text"])) for s in row["spans"])
    return "1-2" if n <= 2 else "3-10" if n <= 10 else "11+"


def span_lengths(rows):
    return [len(re.findall(r"\S+", s["text"])) for row in rows for s in row["spans"]]


def select_packet(pseudo, fitting, *, config=CONFIG):
    """Fit ONLY own-A distribution, never C/T. Infeasibility is a hard FAIL.

    A pure function can use reduced authored-fixture minima; the real runner
    separately requires CONFIG byte-for-byte. No score/threshold/quota retry.
    """
    if not fitting or any(r.get("split") != "train" for r in fitting + pseudo): raise ValueError("nonempty own-A TRAIN required")
    if any(r.get("label_source") != "ensemble_pseudo_NOT_human_gold" for r in pseudo): raise ValueError("audited pseudo labels only")
    if len({r["pair_id"] for r in pseudo}) != len(pseudo): raise ValueError("unique pseudo rows, no quota padding")
    reference = Counter(stratum(r) for r in fitting); buckets = defaultdict(list)
    for row in pseudo: buckets[stratum(row)].append(row)
    for key in reference:
        if not buckets[key]: raise ValueError("FAIL: own-A pseudo drift stratum infeasible; never lower confidence or pad")
    total = min(config["maximum_selected_per_own_A"],
                min(len(buckets[k]) * len(fitting) // count for k, count in reference.items()))
    if total < config["minimum_selected_per_own_A"]: raise ValueError("FAIL: not enough high-confidence agreement examples")
    quotas = {k: total * count // len(fitting) for k, count in reference.items()}
    for key in sorted(reference, key=lambda k: (-(total * reference[k] % len(fitting)), k))[:total - sum(quotas.values())]:
        quotas[key] += 1
    selected = []
    for key in sorted(quotas):
        ordered = sorted(buckets[key], key=lambda r: (-r["pseudo_label"]["mean_token_confidence"], digest(["wave6-pseudo-tie", r["pair_id"]])))
        if len(ordered) < quotas[key]: raise ValueError("FAIL: fixed pseudo quotas infeasible; no replacement")
        selected.extend(ordered[:quotas[key]])
    positive = sum(bool(r["spans"]) for r in selected)
    if min(positive, len(selected) - positive) < config["minimum_selected_positive_and_clean_each"]:
        raise ValueError("FAIL: both actual pseudo classes required, not a clean-only training arm")
    delta = abs(positive / len(selected) - sum(bool(r["spans"]) for r in fitting) / len(fitting))
    comparison = compare_statistics(length_statistics(span_lengths(selected)), length_statistics(span_lengths(fitting)))
    if delta > config["maximum_positive_pair_prevalence_delta"] or comparison["histogram_total_variation"] is None or comparison["histogram_total_variation"] > config["maximum_full_span_length_histogram_TV"]:
        raise ValueError("FAIL: preregistered pseudo drift bound exceeded; no T-selected rescue")
    qc = inspect_strict(selected)
    if not qc["ok"]: raise ValueError("FAIL: strict original QC rejects selected pseudo packet")
    return selected, {"schema": "v7-wave6-own-A-pseudo-admission-v1", "selected": len(selected),
        "positive": positive, "clean": len(selected) - positive, "own_A_stratum_counts": dict(reference),
        "selected_stratum_counts": dict(quotas), "positive_prevalence_delta": delta,
        "span_length_comparison": comparison, "packet_sha256": digest(selected),
        "confidence_or_drift_policy_fitted_on_C_T": False, "padding_or_duplicate_draws": 0,
        "human_annotation_claimed": False, "all_pass": True}


def slot_plan(fit_ids, replay_ids, selected, *, node_identity):
    from spanver import v7_common_schedule as slots
    draws = {lane: [r["pair_id"] for r in selected] for lane in slots.LANES}
    plan = slots.slot_plan(fit_ids, replay_ids, draws, node_identity=node_identity)
    weights = {r["pair_id"]: r["pseudo_label"]["pair_weight"] for r in selected}
    for slot in plan["slots"]:
        if slot["role"] == "supplemental": slot["weight"] = weights[plan["mapping"]["legal"][slot["pair_id"]]]
    plan["phases"][0]["members"] = [{k: slot[k] for k in ("pair_id", "source", "weight")} for slot in plan["slots"]]
    from spanver.v7_fit_engine import build_schedule
    _, plan["schedule"] = build_schedule(plan["phases"], effective_batch_size=slots.CONFIG["effective_batch_size"], seed=slots.CONFIG["seed"])
    plan["self_training_recipe_sha256"] = digest(CONFIG)
    plan["self_training_NOT_matched_to_legal_steps_or_draws"] = True
    return plan


def materialize(plan, population, *, excluded_ids):
    from spanver import v7_common_schedule as slots
    aliases, audit = slots.materialize(plan, "legal", population, excluded_ids=excluded_ids)
    for row in aliases: row["provenance"]["common_slot"]["lane"] = "self_training"
    audit.update(lane="self_training", alias_payload_sha256=digest(aliases),
                 matches_legal_total_steps_or_supplemental_count=False)
    return aliases, audit
