# V6 Phase S — prospective contribution study after successful coordinate CI

This protocol is committed before the first new fit/quality measurement. It
implements the design in `v6-parallel-levers-plan.md`, not a re-opening of the
completed MT/probe. Coordinate Phase P47511311367@8d33ca1 succeeded without
inference/fits. Its terminal receipt and separately committed approval
`levers_v6_registry_approval.json`@1147d1b pin every prepared output. No held
access, human A/B completion, product promotion or speed certification.

## Exact data/model controls and scope of learning

- Original approved parent is rebuilt and verified; proposed TRAIN2584/1940 and
  VAL150/49 keep the same inputs, order, IDs and types. Only the evidenced P
  endpoint proposal is used. Old original-reference labels remain available
  for same-prediction rescoring, not mining or a second selection objective.
- Reproduce the original lexical forest AND pair gate exactly using original
  TRAIN+1400-unit microclaims. Reproduce the original token-head forest exactly
  from the original five-channel feature cache; fixed-policy F1 must be exactly
  `.4369747899159664`. All independent-process repeats must be byte-canonical
  exact. Original cache run47240687476, artifact15791293536, code0c7dfce,
  cacheSHA22629ff8…dade4d, matrixSHA8012050d…630a91.
- Lexical classifier: original140 iterations/31 leaves, lr.08/l2=5/minleaf25.
  Pair classifier: original StandardScaler+LogisticRegression(C1,max2000).
  Head: original140 iterations/15-leaf quality regressor, other params same.
  Seeds0, single-thread CPU and OpenBLAS Haswell. No model/hyperparameter grid.
- **New auxiliary data trains the 90% lexical scorer and the pair classifier.**
  This is deliberately not a tiny 10%-only head experiment. The token head is
  also freshly refit for each arm, on the exact original TRAIN+400-unit cached
  five-channel examples, corrected targets, refreshed lexical-score channel
  and optional OOF weights. We do **not** invent five-channel vectors for new
  synthetic/RuFacts examples, or pretend those rows trained the token head.
  The five actual per-token model channels and their original summary schema
  remain unchanged. A frozen runtime will extract them from the real encoder.
- New synthetic6000 candidate weight.35/√candidates (positive×4), pair weight.1.
  Original microclaims retain the same weights. Existing approved legacy
  source weights are unchanged. All effective weights and raw numerical
  candidate/head/gate matrices are archived, including ignored weak rows.

## Predeclared arms and sequence:13–15 full arms, not favorable retries

1. `original_reference`: fresh exact original forests/gate; original labels;
   fixed policy and the same free selector are both visible.
2. Same original predictions rescore on corrected VAL (label-only effect).
3. `coordinate_control`: corrected TRAIN, fresh lexical/gate/head, corrected
   VAL. This arm's freely selected result is the comparison for isolated levers.
4. `plus_synthetic6000`: the complete 6000 P-pinned pairs, no subsample search.
5. Three-fold TRAIN OOF mining, then `plus_TRAIN_OOF_mining`:
   - raw/normalized/component/ID/available-donor connected components stay in
     one fold; deterministic greedy balance; imbalance/missing fragment lineage
     disclosed. Every original TRAIN pair predicted exactly once, never VAL.
   - Fold model uses only pure baseline lexical vectors and fold-only generated
     microclaims (including fold-only vocabulary/donors). No all-TRAIN fitted
     lexical-risk channel/token head/IDF feature leaks into that predictor.
   - At fixed probability.5, at most3 highest-risk gold-negative FP-like rows
     and3 best-overlap candidates for gold missed at that cut are retained per
     pair. Existing IoU≥.5 targets only, weights×2. Unrepresentable gold stays
     reported, not given invented boundaries. The full candidate universe and
     all original pairs remain in the fresh refit.
6. Four separate lexical arms on corrected base TRAIN: context compatibility
   of numbers/entities; fuzzy forms and within-document abbreviations;
   clause/phrase coverage; TRAIN-document IDF-weighted overlap. Baseline57
   features and all baseline extraction/cache source files stay unchanged;
   additional32 lexical features have a separate explicit schema.
7. `lexical_all_four`. Acceptance≥+.005 absolute free-selected VAL F1 vs
   coordinate control. If this combination qualifies, accept it. Otherwise
   accept individually qualifying families; if their union differs and has
   >1 family, measure that union once. If union fails.005, retain the strongest
   qualifying individual. This deterministic conditional arm is predeclared.
8. RuFacts candidate/classification-only arms at exactly **.1,.2,.3**. Explicit
   label0 supervises negative candidates. Label1 supervises whole-answer
   classification or ≥4-token clauses containing a supplied claim anchor;
   other rows remain UNKNOWN with weight0, never clean negatives. Tiny units
   are not matched with IoU to train boundary gold. Best weight: max VAL F1,
   lower weight breaks ties. Organizer rights restrictions remain explicit.
9. `combined_without_RuFacts`: corrected conventions + all6000 synthesis + OOF
   reweighting + accepted lexical families, freshly fit and selected.
10. Only if the strongest isolated RuFacts arm improves over coordinate
    control, measure `combined_with_selected_RuFacts` at that one fixed weight.
    Include it in the final combined freeze only if it strictly improves F1
    over the same combination without it. Otherwise freeze the no-RuFacts
    combination. No post-combination weight search or selective data deletion.

Each full arm has new lexical/gate/head fits and one exact independent-process
repeat from its separately hashed raw matrices. Each OOF fold forest also has
an independent exact refit. Exported/compiled stdlib parity against sklearn is
required. No unsafe pickle, global Torch/HF monkeypatch or user-text cache.

## Selection, reporting and freeze

Every arm uses **the same** VAL-only free operating-point search: alpha.1 is
fixed (genuine lexical+five-channel ensemble); full-range two-sided global and
per-type cut search, cap32/global96/passes2, final full per-type breakpoint
refinement, tokenFPR≤.35. No inherited quality/dev floor and no dev fixtures in
the objective. This is a bounded selector, not an exhaustive global proof.
Fixed-policy metrics and the full observed search curve are archived too.

FN recovered /TP lost /FP added /FP removed are counted with the unchanged
matcher, on the same coordinate reference, with opaque IDs/coordinates only.
All four raw confusion matrices, denominators and source-weight details remain
available. Contributions are isolated observed differences, not additive
causal estimates of a hypothetical unseen distribution.

Freeze the actual combined candidate's lexical forest, pair gate, head, IDF,
feature schema, source/encoder/data SHAs, policy and raw VAL result. Afterwards
only full-VAL **implementation parity** is checked through the real offline
five-channel runtime; no tuning follows freeze. This is NOT blind/held control.
Keep the best observed noncombined arm visible as a fallback rather than
pretending mandatory synthesis/mining must help. Product defaults remain
unchanged even if a research arm improves.

Target combined VAL SpanF1≥.46; minimum deliverable is a numerical lever map
against `.436975`, with label-only changes separated. Repeatedly reused small
VAL maxima are optimistic/descriptive. All-negative tested arms do not prove
that all possible data or architectures have been exhausted, or that .50 is
universally unattainable. Human review/gold expansion remains a distinct route.

All corpus reads and quality/performance measurements occur in CI. Authored
mechanical tests may run locally, never as quality evidence. The study's first
manual CI attempt is the registered execution; terminal receipt closes it.
Infrastructure failures must preserve any partial observations and require an
explicit non-result-dependent protocol amendment, not a hidden quality retry.
