# PR50 model head / ensemble experiment v1 (before fit)

D4 #31 / M9 #16 / D5 #32 / M17 #24. Train **only in CI**, approved registry train/val; no held or semantic labels in trainer. Frozen evaluator/protocol/candidate generator unchanged.

Frozen, offline assembled rubert-tiny2 architecture bundle, bound including tokenizer/config and full SHA. Encoder is not refitted or passed off as a clean-from-scratch semantic model. Fresh head uses original train plus 400 approved-train-derived microclaim source units, same declared synthetic transformations as lexical training, weight .35/sqrt(candidates) (original1/sqrt(candidates)), positives×4. No acceptance examples.

Every encoder answer subword gets exactly five channels with original inclusive offsets: document attention share; normalized entropy of attention over retrieved document tokens; cosine to mean document hidden vector; **whole-word exact document overlap**; **lexical epistemic cue membership**. Last two are explicitly lexical, not transformer outputs, number_missing or stem_support. All answer windows128 tokens are processed; document retrieval selects up to2 chunks1000chars, up to256 document tokens/chunk. This bounded context can miss distant evidence and is not full-document entailment.

Candidate vectors contain fresh lexical features, mean/max/min/std of each of these five channels, plus the unchanged lexical raw score. No feature cache from older schemas accepted. Head grid: HGBClassifier100×15 and140×31; HGBRegressor140×15 for expected max gold IoU. lr .08, L2=5, minleaf25, seed0, no early stopping, pinned sklearn1.5.2/NumPy1.26.4, single-thread Haswell BLAS. Export parity ≤1e-10. Selected head is refit by a separate process, without warm start, exact exported weights must match.

Val only: lexical/model score weights alpha0/.1/.25/.5/.75. Alpha0 control visible; a promoted ensemble must have both components nonzero. Positive margin .01, per-type thresholds selected by deterministic three-round coordinate search over at most32 observed score quantile breakpoints/type plus fixed coarse cuts; **not exhaustive joint optimum**. Max1, max2 with secondary cut .7/.85/.95, max3 with .85; risk-first NMS IoU .1. No sentence-only forcing, no compound-span reinterpretation. Objective frozen val SpanF1 then tokenF1/pairF1, subject tokenFPR≤.35. Semantic evaluated only after selection; minimum clean8/8/errors≥22/24, target32/32.

Head ships only after evidence review, not automatic promotion by workflow. Raw train/val matrices, source/data/environment SHA and repeat proof published. Per-span empirical confidence separately fit on emitted ensemble val spans; never reuse lexical PAVA on a different distribution. ai_share gets a separate source-mixture experiment, not mean hallucination risk.


## Synthetic ai_share experiment v1 (before measured fit)

Remove the five hard-coded points. Use bounded affine least-squares curves fit **only on train mixtures**, one curve per backend. Twelve train source groups and six disjoint val source groups, each with40 sentences at five requested source ratios0/.25/.5/.75/1; fixed SHA order/group allocation and sampling seeds. All groups have disjoint source pair IDs across roles. Sources are document vs response-source sentences, **not true AI/human labels**. Response copying and topic/length effects are disclosed, not filtered using detector errors.

Lexical raw = existing character-weighted sentence overlap deficit. Model raw = .8 lexical raw + .2 mean((1-token cosine)/2), fixed in advance; not mean head risk. Separate train-fitted curves, val max error, leave-one-train-mixture-out max and stricter leave-one-entire-source-group-out max must all be≤.15. Missing configs expose bounded raw diagnostics, never legacy hard-coded calibration. The mixture texts/counts/source pair IDs are published as CI artifacts, along with exact errors. This is a calibration task on synthetic sources, not validated real AI-origin share.

## Val-selection correction (after first measured candidate, before promotion)

First CI selected nonzero model weight but the coarse coordinate/quantile max1 control underperformed the already committed lexical point. It is not an adequate control. Add the existing exact joint eligible-type max1 breakpoint selector as a mandatory baseline for each head/weight, with margin .01; retain the declared coarse multi-span search as an explicitly non-exhaustive alternative. No new semantic-dependent decoder rule. Refit is CI-only; feature cache reuse requires exact original bytes, registry/encoder/augmentation/source hashes and identical extraction AST functions, not an arbitrary legacy cache. Two independent selected-head fits still required.

Synthetic group sampling uses at most40 available complete sentences per source, rounded down to a multiple of4, with actual source counts/targets recorded for every mixture. A short source pool is not silently returned as an incorrectly labelled40-sentence mixture; groups with fewer than4 complete sentences fail. This count-only mechanical adaptation is independent of model predictions/errors; all six val source groups are retained.

## Measured outcome and next encoder decision

See [CI-backed model-session results](reports/model-session-results.md) for the exact independent fits, shipped-head/runtime identity, raw train/val matrices, all15 head/weight cells, recall table, failed source-mixture calibration and publication blocker. The delivered ensemble improves SpanF1 only from.403361 to.416667; it does **not** meet the.45 session goal or demonstrate a trajectory toward.50. A task-adapted encoder/adapter is the concrete next experiment, not a claim that encoder Plan B has already been trained. No additional lexical exceptions, forced multi-span semantic fixes, candidate-generator changes or held selection are authorized by this result.
