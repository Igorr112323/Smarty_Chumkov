# SPDX-License-Identifier: MIT
"""Label-blind automated views, explicitly NOT human agreement/annotation ceiling."""
from collections import Counter
import re

from spanver.evaluate import match_spans, token_positions, covered_tokens
from spanver.v7_inputs import digest

CONFIG = {"schema": "v7-wave6-gold-consistency-diagnostic-v1", "gold_relabeling": False,
    "rules": "answer_numeric_literals_absent_from_document__NOT_entailment",
    "model": "frozen_TV0_e6_stronger_original_FULL5_C40_predictions",
    "paraphrase": "same_excluded_refit_model_lexical_IDF_head_and_C_policy_on_document_only_RuT5_rewrite",
    "paraphrase_gold_used_to_choose_units": False, "paraphrase_units_attempted_per_pair": 2,
    "paraphrase_beams": 4, "paraphrase_max_new_tokens": 160,
    "paraphrase_semantic_validity_human_reviewed": False,
    "output_is_human_human_agreement": False, "output_is_proven_annotation_ceiling": False,
    "hypothesized_0_45_to_0_50_ceiling_is_measured": False,
    "training_or_model_selection_gate": False, "new_model_fits": 0}


def rule_predictions(row):
    """A precision-oriented independent literal check, not a semantic annotator.

    It will miss paraphrastic contradictions and can flag supported arithmetic.
    This limitation is visible in every diagnostic report; no gold is repaired.
    """
    document_numbers = set(re.findall(r"(?<!\w)\d+(?:[.,]\d+)?(?!\w)", row["document_text"]))
    return [{"start": m.start(), "end": m.end()-1, "text": m.group(), "type": "number"}
            for m in re.finditer(r"(?<!\w)\d+(?:[.,]\d+)?(?!\w)", row["model_output"]) if m.group() not in document_numbers]


def agreement(rows, left, right):
    ids = {r["pair_id"] for r in rows}
    if set(left) != ids or set(right) != ids: raise ValueError("complete same unchanged row coverage required")
    counts, exact, pair_agree, span_tp, span_fp, span_fn = Counter(), 0, 0, 0, 0, 0
    for row in rows:
        pid = row["pair_id"]; answer = row["model_output"]
        for values in (left[pid], right[pid]):
            for s in values:
                if not 0 <= s["start"] <= s["end"] < len(answer) or s["text"] != answer[s["start"]:s["end"]+1]:
                    raise ValueError("unchanged inclusive answer coordinates required, no boundary repair")
        a = covered_tokens(answer, [(s["start"], s["end"]) for s in left[pid]])
        b = covered_tokens(answer, [(s["start"], s["end"]) for s in right[pid]])
        universe = set(range(len(token_positions(answer))))
        counts.update(tp=len(a & b), fp=len(a - b), fn=len(b - a), tn=len(universe - (a | b)))
        exact += sorted((s["start"], s["end"]) for s in left[pid]) == sorted((s["start"], s["end"]) for s in right[pid])
        pair_agree += bool(left[pid]) == bool(right[pid])
        matched = match_spans(left[pid], right[pid])[0]
        span_tp += matched; span_fp += len(left[pid]) - matched; span_fn += len(right[pid]) - matched
    n = sum(counts.values()); observed = (counts['tp'] + counts['tn']) / n if n else None
    expected = (((counts['tp'] + counts['fp']) * (counts['tp'] + counts['fn']) +
                 (counts['fn'] + counts['tn']) * (counts['fp'] + counts['tn'])) / n**2) if n else None
    denominator = 2*span_tp + span_fp + span_fn
    return {"pairs": len(rows), "token_binary_counts": dict(counts), "token_observed_agreement": observed,
        "token_Cohen_kappa_automated_views_only": (observed - expected) / (1 - expected) if expected is not None and expected < 1 else None,
        "pair_positive_existence_agreement": pair_agree / len(rows) if rows else None,
        "exact_boundary_set_agreement": exact / len(rows) if rows else None,
        "span_IoU_0_5_TP_FP_FN": [span_tp, span_fp, span_fn],
        "span_IoU_0_5_F1": 2*span_tp / denominator if denominator else 0.,
        "human_human_agreement": False, "annotation_ceiling_estimated": False}


def summary(rows, model, paraphrase, *, changed):
    gold = {r["pair_id"]: r["spans"] for r in rows}; rule = {r["pair_id"]: rule_predictions(r) for r in rows}
    if set(changed) != set(gold): raise ValueError("explicit changed/unchanged status for every original pair required")
    return {"gold_vs_rule": agreement(rows, rule, gold), "gold_vs_frozen_model": agreement(rows, model, gold),
        "gold_vs_paraphrased_document_model": agreement(rows, paraphrase, gold),
        "rule_vs_frozen_model": agreement(rows, rule, model), "frozen_model_vs_paraphrase_model": agreement(rows, model, paraphrase),
        "paraphrase_changed_pairs": sum(changed.values()), "paraphrase_unchanged_pairs": len(rows)-sum(changed.values()),
        "original_gold_reference_sha256": digest(gold), "original_gold_spans_retained": sum(len(r['spans']) for r in rows),
        "human_human_agreement": None, "proven_annotation_ceiling": None,
        "ceiling_0_45_to_0_50_supported_by_this_analysis": False,
        "interpretation": "automated consistency/error-navigation only; blind independent human double annotation needed for human agreement/ceiling; disagreement is not a gold error"}
