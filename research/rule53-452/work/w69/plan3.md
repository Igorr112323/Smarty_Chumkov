# Wave 69 — plan revision 3 (training population, feature set and θ rule; gates unchanged)

Frozen 2027-01-01 UTC, before any revision-3 measurement. What revision 2 measured (recorded, not
used to select anything): the candidate ranker fitted on the 551-row core only reached pair-level
AUC 0.7225 and, at the frozen θ grid, could not satisfy its own feasibility constraints on C
(`crit None` in every fold) — i.e. the criterion was infeasible, and its sums were worse than the
rule53 baseline. Reasons: (i) training used 21 057 of the 78 000+ available approved train tokens;
(ii) the ranker had no access to the delivered support model's own 16 features.

## Changes (model class, not measurement)

1. **Training population per fold**: the three A folds of the 551-row core **plus** every approved
   synthetic train row (`ru_clause_gen_v19`, `rushallu_style_v26_regenerated`) whose
   `tools.data_quality.document_keys` set does not intersect the union of the T and C document keys.
   Isolation is applied per fold; the retained synthetic count is reported per fold (0 exclusions
   expected: measured id-level overlap of synthetic rows with core documents is 0/2033).
2. **Features**: revision-2's 24 columns **plus** the delivered model's 16 `spanver.module`
   MODEL_FEATURES evaluated on the candidate text (support, stem_support, ngram, number_missing,
   entity_missing, numbers_absent, entities_absent, uncertainty, negation, refusal, log_tokens,
   relative_length, whole_answer, position, doc_coverage, bias) = 40 frozen columns.
3. **λ fixed a priori at 1.0** (standardised features, 40 full-batch gradient steps). No λ search:
   the inner CV of revision 2 is dropped to keep the run affordable; this is a declared
   simplification, not a result-driven choice.
4. **θ rule = feasibility first** (replaces revision-2's unbounded-criterion rule, which was
   infeasible): θ grid 0.05…0.95 step 0.05; keep θ with `token_FPR ≤ 0.30` and `answer_FPR ≤ 0.30` on
   C; among them maximise `min(coverage_F1, token_F1, answer_F1)`; ties → smaller θ. If no θ is
   feasible, take θ minimising `max(token_FPR − 0.30, answer_FPR − 0.30)` and record the fact.

## Variants (2, both measured; no extension after results)

| id | candidate set | decision |
|---|---|---|
| B1 | revision-2 candidate universe | argmax, abstain below θ |
| B2 | B1 ∪ {delivered rule53 span} | argmax over the enlarged set, abstain below θ |

## Gates (identical to plan.md §5 and plan2.md)

Both schemes (v7, gkf), every fold and the sum: coverage F1 ≥ 0.5, token FPR ≤ 0.4, answer FPR ≤ 0.4
in every fold; sum beats rule53 baseline on coverage F1 and token F1 with token FPR no worse;
M1–M6 targets (0.55/0.58/0.65/0.35/0.30/0.20) in every fold. Otherwise rule53 stays the delivery and
the remainder is reported. M7/M8, speed, size, protected counters: unmeasured in this wave.
