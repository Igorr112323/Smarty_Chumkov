# Wave 69 — pre-registered plan (train-only, open data), frozen before any search run

Frozen: 2027-01-01 UTC, before the first candidate measurement of wave 69.
Scope: open train only (`out/data/train.jsonl`, SHA `9d435b3a…fa00a`, core = gold_v3+mfava_train_v3,
551 pairs / 213 spans / 533 document components). No val150, no M7/M8 measurement, no protected/held
pair, no CI, no network, no threshold/variant change after seeing a fold result.

## 1. Baseline to beat (measured once, no tuning)

Delivered rule53 post-processing applied to the frozen 0.2.3 raw detector, same folds
(`work/w69/baseline69.py`, raw cache `out/raw_cache.json`):

scheme v7 (sum): coverage 272/473=0.575053, 1:1 131/234, IoU 55/117, tokens 10306/17289=0.596102,
token FPR 773/2223=0.347728, answers 145/221, answer FPR 51/178, candidates 63/2671.
scheme gkf (sum, identical — the rule is fold-independent): same rows, different fold split.

## 2. Hypothesis

The delivered pipeline scores *pre-frozen clause candidates* and then applies whole-answer
expansion heuristics. The defect is fragment localisation, not document matching: a token-level
alignment model can localise the unsupported interval better. New detector = answer-token
alignment → token probability → contiguous-run decoding → one span.

## 3. Frozen components

- Tokenizer: `spanver.module.TOKEN_RE` on `normalize(answer)`; document tokens by the same regex
  (no ad-hoc tokenizer changes between variants).
- Alignment similarity s(a,d) for answer token a and document token d, all label-blind:
  - `1.0` if normalized strings equal; `0.9` if stems equal (`spanver.module.stem`);
  - char-3gram Jaccard of the two words otherwise;
  - doc scan limited to the same word, its stem, and words sharing a 4-char prefix (inverted index
    built per fold), so cost stays linear in answer length.
- Candidate span generator (only used for *decoding*, never for the M6 denominator):
  contiguous runs of flagged tokens, gaps of `{0,1,2}` unflagged tokens tolerated; run must contain
  at least one token with `p ≥ 0.5`; at most one span per pair; no minimum length beyond the run.
- Feature vector per candidate run (12 frozen columns, all computable at inference without gold):
  `[bias, mean_p, max_p, flagged_frac, uncovered_number_frac, uncovered_entity_frac,
    negation_mismatch, uncertainty_flag, doc_overlap_mean, run_token_frac, run_position,
    log1p(run_chars)]`.
- Scorer: L2 logistic regression, numpy conjugate-gradient, class-balanced token weights
  (`w_pos = N/(2*N_pos)`, `w_neg = N/(2*N_neg)`), λ ∈ {0.1, 1, 10} selected **inside** each fold by
  3-fold document-grouped inner CV on the A partition only; then refit on all of A.
- Threshold: chosen on the calibration partition C (never T) from the fixed grid
  `0.30, 0.35, …, 0.75` by maximising `min(coverage_F1 − 0.50, token_F1 − 0.50)` subject to
  `token_FPR ≤ 0.32` and `answer_FPR ≤ 0.28`; first index wins ties.
- Gap tolerance g ∈ {0,1,2} and run-selection rule `argmax mean_p` are chosen on C with the same
  criterion. Nothing is chosen on T.

## 4. Variants measured (3, no extensions after results)

| id | decoder | feature set |
|---|---|---|
| A1 | token model, g chosen on C | 12 frozen columns |
| A2 | as A1 + sentence-boundary snapping of the chosen run (expand left/right to the enclosing `[^.!?\n]+` boundaries) | 12 columns |
| B1 | delivered rule53 unchanged | — (baseline row) |

A2 exists because gold spans are sentence-shaped (median 163 chars).

## 5. Evaluation and acceptance (frozen)

Two document-isolated schemes, both reported with every individual fold and the sum:
v7 (`spanver.v7_inputs.nested_graph`, seed 20261203, digest `7d06ee0c…76e3`) and
gkf (frozen sklearn GroupKFold(5) assignment, `work/w69/gkf_scheme.json`, digest `cff2afb9…e524`).

A variant may be promoted to a *candidate delivery* only if, on **both** schemes:
1. every fold passes the aligned reading of D: coverage F1 ≥ 0.5, token FPR ≤ 0.4, answer FPR ≤ 0.4;
2. the sum beats the baseline on coverage F1 **and** token F1 with no worse token FPR;
3. protocol §8 targets M1–M6 are met on every fold (M1 ≥0.55, M2 ≥0.58, M3 ≥0.65, M4 ≤0.35,
   M5 ≤0.30, M6 ≤0.20) — reported, not silently relaxed.

If no variant satisfies 1–3, the wave records the exact remainder and rule53 stays the delivery;
no promotion on the strength of a sum alone. Success is never declared from these folds: M7, M8,
speed, package size and the protected/held counters remain unmeasured after this wave.
