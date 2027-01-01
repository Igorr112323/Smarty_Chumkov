# Wave 69 — plan revision 2 (replaces the model class of plan.md §3–§4; gates of §5 unchanged)

Frozen 2027-01-01 UTC, after data-shape analysis on **train labels only** and before any candidate
measurement. Facts used (train core, allowed data): 213 gold spans, gold/answer length ratio median
1.0, 133/213 equal the whole answer, 151 start at 0, 162 end at the answer end, candidate universe
(protocol `audit-candidates-v1` ∪ whole answer ∪ every union of 1–3 consecutive sentences) contains a
≥half-cover for **213/213** gold spans. No metric value of any variant was seen before this revision.

Reason for the revision: plan.md's token-run decoder cannot represent the observed shapes — a run of
flagged tokens is a short interior interval, while gold fragments are mostly sentence-shaped or the
whole answer. The defect is *candidate ranking*, not token localisation. The measurement protocol,
folds, criterion and acceptance gates are unchanged.

## Model (frozen)

1. Candidates: `work/w69/candmodel.candidate_set` (label-blind, 13.2 per pair on average).
2. Features: the 24 frozen columns of `candmodel.CAND_COLUMNS` (global novelty, single-offset local
   window support, number/entity/negation/uncertainty evidence, length/shape/position, answer- and
   document-level context). All label-blind; nothing is fitted outside a fold.
3. Ranker: L2 logistic regression, per-fold standardisation, 80 full-batch gradient steps, λ ∈ {1, 10}
   chosen inside A by 3-fold document-grouped candidate-level log-loss.
4. Decision: score every candidate, emit `argmax`; abstain (empty list) when the best score < θ.
   θ chosen on C from `0.30, 0.35, …, 0.75` by the frozen criterion
   `min(coverage_F1 − 0.50, token_F1 − 0.50)`, subject to `token_FPR ≤ 0.32`, `answer_FPR ≤ 0.28`.

## Variants (2, both measured; no extension after results)

| id | rule |
|---|---|
| A1 | ranker as above |
| A2 | A1, plus hard number gate: if the answer contains a number absent from the document and the ranker abstains, emit the candidate that contains the first such number |

## Acceptance — unchanged from plan.md §5

Both schemes (v7 digest `7d06ee0c…76e3`, gkf digest `cff2afb9…e524`), every fold and the sum:
D gates (coverage F1 ≥ 0.5, token FPR ≤ 0.4, answer FPR ≤ 0.4) in **every** fold; sum beats rule53
baseline on coverage F1 and token F1 with token FPR no worse; protocol §8 M1–M6 targets met in every
fold. Otherwise the wave records the remainder and rule53 stays the delivery. M7/M8, speed, size and
protected counters stay unmeasured; no success is claimed from these folds.
