# WAVE7 selection — actual complete FULL5, negative quality verdict

[Run49262227885, attempt1](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49262227885)
completed **SUCCESS** at head `749166a9ae0a29ca1f3b2ee45af86a45306c3669`.
This means audited execution, **not a positive scientific result**.
Plan SHA256: `5ef263b3c915399f4e95ce98780575ab1688c6e93b76fc3627fa056fdff135e4`.
GitHub/native execution timestamps explicitly use2026-12-14; the earlier
preflight authored date is not represented as the execution clock.

## Completed, not merely scheduled

- Native audit of all five original failure ZIPs confirmed exactly the90-case
  JUnit packet and the three synthetic-SHA failures, with no prior scientific
  head work. This confirms the former local-only diagnosis using native evidence.
- One-line SHA alignment in each of two authored fixture helpers; no scientific
  provenance bypass. Both inherited-SHA modes pass90/90;26 continuation regressions
  pass. The executed original plan is unchanged, not silently resealed.
- **Five actual rankers and five actual gates,400 committed Adam updates each:
  4000 actual new head updates.** No encoder/lexical/IDF/teacher/old-meta refit.
- All551 original TRAIN pairs/all213 gold spans, original outer0–4 A/C/T.
  Independent collector rebuilt sources/A/actual committed heads/every C count
  vector/gate mask/policy and original T predictions/raw seven-count matrices.
- The always-run common collector adopted the original legal/self terminal
  without either branch being repeated. No local native raw-payload download.

## Primary C.40 results

|Arm/control|SpanF1|Actual tokenFPR|Span TP/FP/FN|
|---|---:|---:|---|
|Pairwise/localization ranker|0.303191489|0.324702381|57/106/156|
|Frozen + clean-answer gate|**0.327455919**|0.356547619|65/119/148|
|Ranker + clean-answer gate|0.318181818|0.382291667|63/120/150|
|Frozen TV0/e6, paired FULL5 control|0.369230769|0.313318452|72/105/141|
|GBM+small fusion, paired FULL5 control|0.366492147|0.307738095|70/99/143|
|Lexical-native, paired FULL5 control|0.332493703|0.373139881|66/118/147|
|Matched rebuilt GBM system, paired FULL5 control|0.325102881|0.350520833|79/194/134|
|Historical GBM, **different three-fold, unpaired**|0.371559633|0.376339286|reference only|

All three primary new arms meet the actual FPR ceiling, but **none exceeds.372**
and all underperform the two requested strong paired controls. Best new arm is
frozen+gate `.327455919`; the existing frozen champion `.369230769` is unchanged.
`.35/.38` sensitivities and unrestricted diagnostics remain separate in the
JSON; they do not rescue the primary decision.

For the best new arm, conditional whole-source-component paired bootstrap
(20,000 draws/seed20261203;12 registered primary contrasts):

|Control|SpanF1 delta|Marginal paired95% CI|Simultaneous Bonferroni95% CI|Holm p|
|---|---:|---|---|---:|
|Frozen TV0/e6|-0.041774850|[-0.072938260,-0.012040272]|[-0.088033145,0.000624576]|0.094795260|
|GBM+small|-0.039036227|[-0.088956223,0.010656574]|[-0.111951718,0.034292790]|0.872156392|

Intervals are conditional on fitted heads/C policies and observed repeatedly
used TRAIN, not selection-corrected or independent blind evidence. No superiority,
universal bottleneck or annotation-ceiling claim follows from this experiment.

## Actual errors and next wave, without renewed consultation

Best new arm:148 FN, of which145 have a native candidate reaching IoU≥.5 and
136 have an exact candidate;119 FP, including86 spans on gold-clean answers.
Only3 FN lack native IoU≥.5 support. Boundary-overlap-below-.5 accounts for27 FP;
there are0 duplicate-of-already-matched-gold FP. These are diagnosis, **not a
shared set of outer-T examples for training**.

Notably frozen+gate has MORE FP/tokenFPR than the unchanged frozen baseline.
A gate at an identical base decoder policy can only delete whole answers. The
completed WAVE7 arm jointly reselected the base decoder/threshold and gate on C;
therefore this comparison does not isolate the gate's incremental effect.
No causal attribution is made. The next separately registered decision-layer
wave isolates **fixed original frozen policy + C-only gate threshold**, adopting
these actual fitted gates without fitting any head again. It preserves the
original base threshold/NMS/count/min-length policy and must prove per-answer
prediction subset and non-increasing FP/tokenFPR. This is a new constrained
policy-selection hypothesis, not a new fit or a rescue of WAVE7's failed verdict.

### Next wave actually completed, not only proposed

[WAVE8 fixed-policy gate FULL5](v7-wave8-fixed-policy-gate-FULL5.md) was separately
registered and executed once in run 49266076106, attempt 1, **SUCCESS**. No new fits
or encoder inference: the five completed gates were adopted. Its actual primary
result is **SpanF1 0.360313316 / tokenFPR 0.307366071 / TP 69 FP 101 FN 144**.
Versus the unchanged frozen baseline it removes 4 FP but also 3 TP, so it still
does not improve SpanF1 or pass 0.372. Both requested strong controls remain
better. This follow-up does not rewrite WAVE7's negative verdict or grant VAL;
the frozen champion remains `0.369230769`. Full paired uncertainty/raw audit
bindings are in the linked report.

## Original input branches, now terminal

Legal's amended256MiB attempt is an accepted final **TECHNICAL FAIL**. No larger
cap, subset or alternate corpus; quality stays `null`.

Self completed its original16 teacher-score shards. New literal-score diagnosis:
2605 parents,1 coverage exclusion,2604 scored;2016 rows have forbidden
`TEACHER_OFFSETS_OVERLAP_OR_UNORDERED`,588 are valid/finite,6 pseudo rows pass
confidence/agreement before own-A checks. No nonfinite/incomplete quarantine
was used; **0 new student/teacher fits**. The offset errors were not silently
dropped or reinterpreted as NaN. Original historical15 causes are not retroactively
claimed to have been proven. Self quality and quality verdict remain `null`,
not0 or a measured weak student. No self retry was performed.

## Evidence

- [Actual selection result](v7-evidence/wave7-selection/fixture-continuation/selection-result.json).
- [Actual common terminal](v7-evidence/wave7-selection/fixture-continuation/campaign-terminal.json).
- [Run/jobs/artifacts and SHA-framed publication authentication](v7-evidence/wave7-selection/fixture-continuation/authentication.json).
- [Fixture-unblock preflight](v7-evidence/wave7-selection/fixture-unblock-preflight.json).
- [Original input terminal and score-class totals](v7-evidence/wave7-selection/parent-terminal/summary.json).
- [Source-bound scientific receipt](v7-evidence/wave7-selection/fixture-continuation-start-receipt.json).

**VAL/held CLOSED.** No eligible new winner passed the strict gate, and there
is no new direct VAL command in any event. Human annotation/legal review has
not been performed. Actual five-way parameters are preserved natively, not
refitted on all551 and not represented as a validated production routing policy.
