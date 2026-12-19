# V6: parallel front while human A/B runs externally

## Scope, recorded before any new corpus audit or quality measurement

The new user authorization is **coordinate lineage → 6000 synthetic TRAIN pairs
→ TRAIN OOF hard mining → lexical interventions → RuFacts .1/.2/.3 → combined
fresh retrain, VAL selection and freeze**. Human A/B is not an execution gate
for this newly requested study, but remains unfinished and cannot be claimed
as completed. No held opening, inference, blind acceptance, product promotion,
MT .20 repeat, mFAVA-probe repeat or V5control repeat is authorized.

This is separate from the closed `auxiliary_experiment_v6_plan.json`. Its
historical measured pins and terminal receipt stay unchanged. All corpus reads,
fits and quality measurements are CI-only. Local tests use authored fixtures.

## Phase P: coordinate preparation FIRST, no model inference or fit

`data/levers_v6_plan.json` pins source code and existing public data SHAs before
manual CI dispatch. Raw independent supplied annotation text is tested against
inclusive and exclusive slices **before** C1U can overwrite `span.text`. When
present, `original_text/start/end` are counted separately. Current v26 is
regenerated from approved TRAIN and audited before and after C1U; the archived
512 exclusive rows are a distinct, non-admitted lineage.

Only exact one-character endpoint evidence can propose a correction:
- exclusive-only supplied-text equality: `end -= 1` once;
- supplied text exactly matches through `end+1`: `end += 1` once;
- missing text, other mismatches, ambiguous semantics: disclose, do not guess,
  fuzzy-relocate, delete or manufacture clean examples.

The same rule applies uniformly to approved TRAIN and VAL, independently of
predictions. The old parent is reproduced first and never overwritten. Pair
membership, order, inputs, types and split assignments remain unchanged;
source and normalized before/after coordinates/reason/SHA logs are archived.
C1U/P1 is rebuilt uniformly, with any union effect made visible. Protected
combined gold files remain metadata-only. Every permitted named raw gold
component is audited outside protected overlaps. Source-supplied text in these
old derivatives is not automatically an original-human boundary reference.

6000 newly authored fact-world pairs then cover legal, corporate, education and
science/technology domains, five answer styles, clean/easy/near-boundary and
2–3-error cases. Number, entity, contradiction, condition-omission and
unsupported fabrication families are explicit. No VAL text, predictions or
external language model is an input. All are **synthetic, not human gold**.

RuFacts `evidence/claim/claim_facts` uses the strict existing exclusive→inclusive
adapter and independent fact text. Unknown non-JSON strings reject the record;
empty boundary spans are NOT clean labels. A deterministic capped selection
prefers available fact units, balances pair classes and keeps one normalized
document per pair. Upstream val is TRAIN-only. Organizer rights restrictions
remain explicit; no unrestricted redistribution assertion.

All TRAIN outputs must have zero raw/normalized/component/document-ID/donor
and pair-ID overlaps with VAL/historical-held fingerprints. The known 102-ID
and historical-union21 regressions must reproduce. Exact current-held3 remains
unverified, not silently replaced by union21. Phase P uploads the separate
research registry and public coordinate/registry receipts. It performs **no
training**. Successful CI output SHAs require a separately committed approval
before Phase S; preparation's completed receipt blocks its repetition.

## Phase S: prospective experimental design (implementation pinned after P)

A new training plan will pin the successful P run, outputs, code and exact
controls **before the first fit**. The following design is fixed now:

1. Reproduce original fresh lexical candidate and pair gate exactly. Retain
   frozen five-token-channel features and reproduce the baseline head. Publish
   baseline raw metrics against both original and proposed coordinate labels,
   so label-only and learned effects are not confounded with `.436974789916`.
2. Refit corrected-coordinate same-data control; isolated +6000 synthesis
   (candidate weight .35, synthetic pair weight .1); isolated OOF mining arm.
3. OOF uses only TRAIN, deterministic document/donor connected-component folds;
   fresh lexical estimators and fold-only derived microclaims. No cached
   all-TRAIN fitted risk, token-head prediction or VAL example enters mining.
   Fixed .5 cut: top at most3 FP-like negatives per pair and top at most3
   missed-positive candidates, including a best-overlap candidate for a gold
   span missed at that cut. No new boundary gold is invented. Selected weights
   are multiplied by2 in a full fresh fit; unrepresentable gold is reported.
4. Separately measure four **lexical scoring** feature families (not just the
   ensemble's 10% token part): contextual number/entity compatibility, fuzzy
   entity forms/within-document abbreviations, clause/phrase coverage, and
   TRAIN-document IDF-weighted overlap. Measure the all-family combination as
   well. Baseline extraction/cache files remain unchanged. Each arm reports
   FN recovered, FN lost, FP added/removed and raw matrices. Acceptance is
   at least **+.005 absolute VAL SpanF1**, alone or in the declared combination.
5. RuFacts candidate/classification weak supervision at **.1/.2/.3** separately,
   never IoU boundary targets from short fact units. Pair label0 is explicit
   negative supervision; label1 selects containing-fact-unit clauses or the
   whole-answer classification candidate, never makes unrelated candidates
   negative. Only a positive observed contribution is eligible for combination.
6. After isolated arms, fresh combined fit contains coordinate corrections,
   expanded synthesis, OOF-weighted cases, accepted lexical families and
   RuFacts only if helpful. Also preserve a best measured noncombined fallback
   if mandatory synthesis/mining harms the mixture. Freeze the selected VAL
   operating point, matrices, models, source/encoder/data SHAs and complete
   contribution table. No held control is run.

Each compared learned arm has an exact independent-process refit, exported
stdlib parity and recorded effective source weights. All use the same original
candidate generator/evaluator/matcher/token universe and bounded VAL-only
free operating-point selector (token FPR≤.35, no inherited F1/dev floor).
Full observed search curves and original fixed-policy results are retained;
no hidden hyperparameter retry. The combined selected model is research-only,
not installed as product default. Target VAL F1≥.46; minimum is an honest
measured map, not a promise of improvement. Reused small VAL maxima are
optimistic/descriptive, not an independent generalization estimate. Negative
arms bound only tested interventions, not a universal architecture ceiling.
