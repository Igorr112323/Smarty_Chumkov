# Wave 69 — plan revision 4 (decoder and token model; gates unchanged)

Frozen 2027-01-01 UTC, before any revision-4 measurement. Facts recorded from revisions 2–3 (not used
to select a winner): the candidate ranker's own discrimination was candidate AUC 0.778–0.821 and
pair AUC 0.669–0.796 on the v7 folds, but at its selected θ it flagged 102/195 positive pairs and
produced a D1-positive span in only 4 of them: the arg-max of "probability that this candidate covers
half of a gold span" systematically prefers short, novel-dense candidates, while 62 % of gold spans
are the whole answer. A ranking objective alone therefore cannot express the metric; the decision rule
must trade covered gold tokens against covered non-gold tokens explicitly.

## Model (frozen)

1. **Token model**: per answer token, 20 frozen columns (`tokenmodel2.COLUMNS`): exact/stem/fuzzy
   document match, number match/missing, entity flag/missing, negation marker and document-side
   negation in the aligned window, uncertainty marker, previous/next stem-bigram support, single-offset
   alignment exact/near, relative position, log token length, log document tokens, content-word flag.
   L2 logistic, standardised per fold, λ = 1.0, 40 full-batch steps, class-balanced token weights.
   Training population per fold = three A folds of the core **plus** approved synthetic train rows
   whose `document_keys` do not intersect the T ∪ C document keys (same isolation as plan3).
2. **Candidate universe**: unchanged (`candmodel.candidate_set`: protocol clauses/adjacent clauses,
   whole answer, every union of 1–3 consecutive sentences).
3. **Decoder (expected token F1)**: with `p_t` from the token model, `G = Σ_t p_t`,
   `TP_c = Σ_{t∈c} p_t`, `FP_c = Σ_{t∈c}(1 − p_t)`, `FN_c = G − TP_c`,
   `EF1_c = 2·TP_c / (2·TP_c + FP_c + FN_c)`. Emit `argmax_c EF1_c` when it is ≥ θ, else abstain.
   θ chosen on C from `0.30…0.75` step 0.05 by the feasibility-first rule of plan3 (token FPR ≤ 0.30,
   answer FPR ≤ 0.30, then maximise `min(coverage_F1, token_F1, answer_F1)`).

## Variants (2, both measured; no extension after results)

| id | decoder |
|---|---|
| C1 | expected-F1 arg-max over the full universe |
| C2 | same, but restricted to candidates that touch an answer boundary (`start = 0` or `end = len−1`), reflecting the measured fact that 151 spans start at 0 and 162 end at the answer end |

## Gates — unchanged (plan.md §5)

Both schemes, every fold and the sum: coverage F1 ≥ 0.5, token FPR ≤ 0.4, answer FPR ≤ 0.4 in every
fold; sum beats rule53 on coverage F1 and token F1 with token FPR no worse; M1–M6 targets in every
fold. Otherwise rule53 stays the delivery and the remainder is reported. M7/M8, speed, size and
protected counters remain unmeasured; no success is claimed from open folds.
