# V6-C/T — prospective numerical curriculum / per-type study

Noise **first**, now closed47518532150: control .436975 [95% pair CI
.317757,.548394],0/11Phase-S F1 losses Holm-significant. Nonsignificance is
not equivalence/ceiling. New preparation47520037661 separately closed; source
cohort/filter/gold-only SHA approved. This study is **not** a rerun of closed
Phase S, fixed MT.20, review200 or V5 control. PR50 draft, held remains closed.

## Fixed inputs, source roles, identical evaluation

- Unchanged approved parent and Phase-P coordinate sidecar; same corrected
  VAL150/49gold spans. Labels/input membership/evaluator/decoding universe fixed.
- Existing human-origin **gold-only551pairs/213spans** =549gold_v3+2safe existing
  mFAVA. C1/C1U/P1/proven-endpoint derivative, **not new semantic human review**;
  some stale source text/rights limitations remain disclosed. Other parent
  ru_clause/current-v26/derived-microclaims are NOT gold-only rows.
- Pretraining sources separately: V6synthetic6000; approved750RAGTruthMT weak;
  approved RuFacts classification weak; pooled allthree. RuFacts tiny units
  only anchor positive clauses/whole answer, not IoU/boundary gold; unknowns
  have zero weight, not implicit clean. MT is not human-verified Russian gold.
- Verified frozen five-channel TRAIN+400unit feature artifact47240687476,
  raw channel semantics unchanged. New sources train lexical scorer only;
  gold-only final head uses real cached human-origin rows, not invented0channels.
- No actual new human files available/used.250prepared tasks TRAIN-only,
  prior MT exposure explicitly retained, not independent evaluation. No new
  rights clearance or unrestricted redistribution is asserted.

All10arms fitted fresh and independently refitted from SHA-pinned matrices in
a second process. Single-thread/Haswell exact environment. Every arm selects
**own operating point** under tokenFPR≤.35; no inherited-F1/dev floor. No result-
dependent arm/checkpoint subset, favorable run retry, post-results policy tune,
new semantic/held probe, corpus label changes or product promotion.

##10prespecified arms, including3controls

| Arm | Training / purpose |
|---|---|
| `fresh_common_control` | Fresh original shared HGB lexical+gate+quality-head; original parent+1400unit lexical augmentation / TRAIN+400unit true-channel head. Original-policy full matrices must exactly reproduce closed Phase S; newly free gate means free selected point may differ |
| `matched_gold_only_HGB` | HGB on551gold-only, gold×4, gold-only gate/head; isolates filtering from dropping weak parent data |
| `matched_gold_only_GBT` | Same raw-logistic GBT capacity/schedule as curriculum, but initial120trees and all3continuation passes on gold-only; own gold-only gate/head |
| `curriculum_synthetic6000` |120trees pretrain6000synthetic, then3gold-only passes |
| `curriculum_MT750` |120trees pretrain approved750MT, then3gold-only passes |
| `curriculum_RuFacts` |120trees pretrain registered RuFacts weak candidate classification, then3gold-only passes |
| `curriculum_all_sources` |120trees on pooled three weak/synthetic sources, then3gold-only passes |
| `gold_heavy_filtered800` | Separate simultaneous **permitted** mixture: gold551+filtered800,80%effective gold candidate/pair weight, gold-only true-channel head |
| `common_union_features` | One shared HGB scorer+one shared head with union of all type-relevant features, same original TRAIN as main control; isolates feature information from model decomposition |
| `separate_type_scorers` | Four separately trained lexical models AND four separately trained quality heads, own feature projections and VAL cuts; same data as common-union arm |

Main adoption/reference comparison is always fresh_common_control. Diagnostic
matched controls disclosed even if they win; they are not relabeled silver or
type interventions. Minimum practical inclusion gain **+.005absolute F1** and
FPR≤.35. A point pass is a research candidate, **not** evidence sufficient for
product promotion or an independently significant/replicated generalization.

## Genuine sequential algorithm — never replace it with a mixture

The retained ranker is boosted trees, not a newly trainable transformer. A new
raw-threshold logistic Newton-tree implementation supports population changes
without histogram-bin warm-start corruption. It is intentionally accompanied
by a matched gold-only same-algorithm control, not called the old HGB model.

1. Initialize weighted log-odds and fit120raw-value CART trees exclusively on
   the arm's declared pretraining source. Synthetic existing weight.35, MT.20,
   RuFacts.20 with explicit unknowns ignored; positive target boost4/sqrt(n).
2. **Three full gold-only continuation passes.** At each, compute gold residuals,
   update the intercept and **all existing leaf values** using only gold551,
   then fit40new trees only on gold. This is actual parameter adaptation of
   the pretrained forest, not a frozen pretrain score mixed with a gold score.
   Gold base weight×4 and positive factor4; regularized leaf updates retain its
   meaning with L2. No silver/synthetic/OOF/microclaims rows replayed here.
3. Gold-only gate and gold-only true-five-channel head freshly fitted on gold551
   using the final lexical risk. No validation-selected pass/epoch: use final
   pass3/240trees. Publish per-stage changed-old-leaf counts and before/afterSHA.

These are precisely defined boosting **passes**, not neural SGD epochs.
Raw-value depth3/≤15leaves, min25samples, shrinkage.08, leaf-update rate.08,
L2=5, clipped Newton delta±3, seed0. CART's explicit float32-input conversion
is serialized; stdlib probabilities parity-checked at every stage. No hidden
histogram remapping when datasets change. Matched scratch control gets the
same240trees/leaf-update schedule on gold only.

Purified800filter is fixed **before any model results**: reconstruct full
controlled-world clean/easy-single(number/entity/contradiction) propositions,
10per80domain/style/kind cells;200clean+600errors. It is mechanical type/boundary
purity, not human semantic screening or a model-confidence best800. Mixed
recipe normalizes candidate and gate source mass to80%gold/20%filtered;
head remains gold-only. The direct matched comparison is gold-only HGB.

## Four genuine scorer families and diagnostics

Decision-time router=`precision.Context` evidence, never gold type/labels/IDs:
number, entity, unsupported_addition, contradiction (scope child→contradiction
model). Original5precision-type cuts stay free: scope retains its existing
child cut, not a fifth model. Common-union arm has the same evidence inputs
and threshold freedom, but1model/head. Each routed matrix must independently
support positive/negative learning; no silent shared-forest fallback.

- Number:57base +6numeric-context features +3logical support/operator/alignment.
- Entity:57base +10entity/fuzzy-context +4logical role/missing/support/alignment.
- Unsupported additions:57base +16phrase/IDF +4support/novelty/refusal features.
- Contradiction/scope:57base +8phrase +13logical inversion/role/support features.
- Common union102features. Head=own lexical projection +actual20channel
  statistics +own refreshed lexical risk. Four separate heads are fitted, not
  four thresholds around one pooled head. Existing shared pair-existence gate
  is freshly refitted; not four invented pair-label targets.

Publish per-type and overall raw **all four** matrices on identical VAL150,
FP/FN by actual gold and predicted type, policies and FN-recovered/TP-lost/
FP-added/removed ledger. Typed diagnostic mapping: temporal→number,
omission→unsupported_addition,scope→contradiction; also keep original seven
FN/FP labels. One-vs-rest typed F1 is not an additive decomposition of the
unchanged type-agnostic product SpanF1, and does not change its matcher.

## Free per-arm operating point and post-selection uncertainty

Fixed90/10lexical/head blend and original structured decoder. Every arm runs
the same unconstrained two-sided full-range/type/coupled-cut selector(cap32,
global96,2passes) at gate0 and inherited gate; sweeps **all own observed pair-
gate breakpoints** on both resulting policies, redoes type selection at the
best gate and one final gate frontier. Includes no-op/inherited observations,
not constrained by old bestF1/dev. Bounded alternating search, **not** a claim
of exhaustive global joint optimization. Curves/stability/raw predictions kept.

20 000whole-pair draws, seed20261203, shared weights for all models;95%points/
paired-difference percentile CI and MDE.131known-document-component sensitivity
uses seed+1. Primary **15planned F1 comparisons**:9arms vs main control,
4curricula vs matched gold-only GBT, filtered vs gold-only HGB, separate-type
vs common-union. Holm15 separately for secondary tokenFPR, plus Bonferroni
simultaneous intervals. No unregistered post-hoc comparison masquerading as
primary. Practical +.005 is not a promise of power on49spans.

All intervals conditional on final trained/VAL-selected policies/gold, **not**
nested selection/training/annotation/domain uncertainty or independent held.
Nonsignificance does not prove equivalence/no effect/ceiling. If recipes do
not help, publish honest negative technical outcomes and next-session campaign
report/options; do not predeclare architecture exhaustion. The noise and
[stage2 point+CI template](templates/stage2-quality-with-ci.md) remain intact.
