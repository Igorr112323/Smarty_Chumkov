# Wave 69 — plan revision 7 (learned subword veto; gates unchanged)

Frozen 2027-01-01 UTC, before any revision-7 measurement. Facts from revisions 5–6 (recorded, not used
to pick a winner): widening the span raises coverage 0.5751 → 0.6709 but token FPR 0.3477 → 0.4992; the
hand-written canonicalised-support veto (F1/F2) removes 7 clean-answer flags and 12 true flags, i.e. it
is not discriminative. The FPR budget is spent on the 102 clean answers the delivered rule53 flags.

## Hypothesis

A *learned* subword model separates faithful paraphrases (flagged clean answers) from genuinely
unsupported answers better than hand-written support thresholds, because it can weigh which character
n-grams of new content are typical of a paraphrase. It is used only as a veto; spans stay rule53's.

## Model (frozen)

* Per answer token: `novel` = document stem set does not contain the token stem and char-3-gram
  Jaccard against same-prefix document words < 0.80.
* Feature vector: hashed (mod 2^16) char-4-gram counts of the token, accumulated in two namespaces —
  `N:` for novel tokens and `S:` for supported tokens — plus 6 scalars (novel fraction, novel token
  count, answer tokens, log doc tokens, unmatched-number count, unmatched-capitalised count).
* L2 logistic on hashed features, class-balanced row weights, λ = 1.0, 30 full-batch gradient steps,
  standardisation not applied to sparse features (scalars divided by their train-fold means).
* Training population per fold: A folds of the 551-row core + approved synthetic train rows whose
  `document_keys` do not intersect the T ∪ C document keys (isolation as in plan3).

## Variants (measured, no extension after results)

| id | rule |
|---|---|
| G0 | delivered rule53 unchanged |
| G1 | veto rule53's flag when `p_model < v` |
| G2 | G1, then sentence-snap the surviving span |

Grid `v ∈ {0.10, 0.20, …, 0.60}` chosen on C by the feasibility-first rule of plan3 (token FPR ≤ 0.30,
answer FPR ≤ 0.30, then maximise `min(coverage F1, token F1, answer F1)`), applied unchanged to T.
Gates/folds/schemes/reporting: unchanged (plan.md §5). Val, held, M7, M8 stay unmeasured.
