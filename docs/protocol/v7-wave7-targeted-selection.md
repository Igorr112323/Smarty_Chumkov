# WAVE7 — targeted selection repair on saved emissions

This is a **new** direct-user-authorized experiment after accepted wave6 and the
actually completed error audit49180295461. It is NOT a second final-wave6 run,
a repeat of that audit/product sweep, or permission for VAL/held. Historical
registrations and their complete executed source/reader/verification inventories
remain byte-identical. Authority: `data/v7_wave7_selection_user_amendment.json`.
Execution registration: `data/v7_wave7_selection_plan.json`.

## 1. Primary and secondary hypotheses

The frozen-TV0/e6 audit observed129 exact native candidates among141 unmatched
gold spans and81 false-positive spans on clean answers among105 total FP. These
**outer-T TRAIN-development diagnostics motivate the objective only**. Their
identities/coordinates are not imported as training examples for that fold.
No causal bottleneck, independently verified annotation ceiling or blind
confirmation is claimed. New models must actually complete original FULL5.

For each ORIGINAL outer0–4, use its original A/C/T source exclusions and3 own-A
inner models. Authenticate the complete source mixed-fold ZIP by Actions
run/head/artifactID/size/ZIP digest and original run/head/plan handoff. Reconstruct
its saved excluded own-A matrix without any fit, using the frozen reader. Validate
the small encoder/lexical/IDF original3-inner and refit-A exclusions. The new
16-column design is exactly the saved fusion design's lexical8+small8 prefix;
coordinates, labels and pair weights must also match. No completed encoder,
lexical, IDF, teacher, historical-system or old meta fit is replayed.

### New ranker: one fit per outer A

- Label-free original native candidates only; no invented boundary, gold snapping,
  pruning or T-dependent example mining. Keep every supplied own-A answer,
  including unrepresentable gold and all its negative candidates.
- Features: original lexical probability/logit and6 input-only geometry features;
  original small DL mean/max/min/start/end/std/above-half/difference features.
- Score = fixed half lexical-logit + half DL-mean-logit residual anchor, plus a
  new24-hidden-unit tanh MLP residual. Last layer starts at0. Score probabilities
  use stable sigmoid. Fixed probability-to-logit epsilon1e-12; this is selection
  feature construction, NOT a repair/clipping of self teacher scores.
- One highest-IoU own-A native positive anchor per supplied gold span if IoU≥.5;
  stable original candidate index breaks ties. No positive invented for a gold
  span without a representable candidate. Candidate BCE labels are IoU≥.5,
  with positive weight4 and total weight1 per answer.
- Each update mines the4 highest-current-scoring same-answer negatives below
  IoU.5 to **every** gold span, with stable original index tie breaks. Pairwise
  softplus loss has margin.5. It does not penalize a valid candidate for another
  gold span as a background negative.
- For exact-boundary anchors (IoU1), a separate localization softplus term prefers
  that anchor to lower-IoU competitors for that gold, margin.25, weight.5. Valid
  competing candidates belonging to a different gold are excluded from this
  localization term. This is a localization **training bonus**, not evaluation
  boundary normalization. The frozen IoU≥.5 matcher is unchanged.
- On clean own-A answers, include the8 highest-current-scoring candidates in a
  hard-negative softplus term. BCE/pairwise/clean terms each have weight1.
  Anchor-comparison weights sum to1 per answer; all terms divide by own-A answer
  count. L2 penalty.001 over all new ranker parameters, including biases.

### New answer gate: one fit per outer A

Predict answer error existence vs clean from mean/max/min/std of the same raw
16 features plus log candidate count/log answer length. These are original
**base-excluded A-inner-OOF features**; no fitted ranker output or in-sample old
meta score is a gate training feature. Standardization uses only original A.
A new linear logit head uses answer-class-balanced BCE and L2.01. Applying the
new gate to independent refit-A C/T features requires no encoder inference.

This is a gate fitted on excluded first-level features, not a false claim of
nested second-level gate-OOF predictions. No in-sample gate/ranker predictions
are used to fit another head. This architecture avoids needing unavailable
nested encoder refits while retaining honest own-A-only training and C/T exclusion.

Both heads:400 actual CPU float64 Adam updates, lr.01, betas.9/.999, epsilon1e-8,
no optimizer weight decay, no early stopping, seed20261203+outer (+1000 gate).
Ranker standardization is own-A pair-balanced; gate standardization is answer
balanced. Zero variance scale1. No hyperparameter/seed/T-selected retry.
Every update has an atomic model+Adam+RNG+cursor packet, hash-chained event and
COMMITTED hashes, fsynced before directory commit. Crash recovery adopts exact
committed packets without replaying a completed step; interrupted uncommitted
packets are explicitly journalled. Completed fits cannot be invoked again.

## 2. Predeclared arms, C-only policies and controls

Three new arms:

1. **pairwise-localization** (new ranker, no answer gate) — primary lever;
2. **frozen-plus-clean-gate** (unchanged frozen strong TV0/e6 scores, new gate);
3. **pairwise-plus-clean-gate** (new ranker and same new gate).

Every source uses the original12 native NMS/count/min-length configurations,
101 thresholds0…1 step.01 plus explicit abstain. Gate axis is
`None,.1,.2,.3,.4,.5,.6,.7,.8,.9` for gated arms, `None` for the ranker ablation.
A score below the gate threshold abstains on the **whole answer**. No span is
modified when it passes. Store raw C base-policy×answer×seven-count matrices,
empty-answer counts, gate probabilities/masks, expanded totals/grid/row order.
Check every selected factorized total against actual frozen decoder/evaluator
counts. Stable grid order: gateNone first, then ascending gate thresholds;
original native configuration/threshold order within each block.

Select maximum C SpanF1 at **primary Cbudget.40**, original tie preference
CtokenFPR≤.38, then lower FPR, abstain, earlier grid index. Keep `.35/.38`
sensitivities and unrestricted maximum-C-SpanF1 separate. They cannot rescue an
overshooting primary policy on T. Actual FULL5 tokenFPR≤.40 is mandatory.

Frozen controls are adopted from actual saved policies/predictions, not refitted
or recalibrated. Verify exact original fold/aggregate count parity:

|Control|Already measured original FULL5 SpanF1 / tokenFPR|Meaning|
|---|---|---|
|TV0/e6 strong, no unit merge|.369230769 / .313318452|primary frozen control|
|Lexical-only native|.332493703 / .373139881|original lexical control|
|Matched rebuilt historical GBM system|.325102881 / .350520833|own-A matched-system FULL5 control, NOT the old≈.372|
|GBM+small fusion|.366492147 / .307738095|separate completed fusion, NOT historical GBM alone|

Historical GBM `.371559633 / .376339286` is retained alongside as a **different
three-fold, unpaired reference**, never labelled an already paired FULL5 control.
It does not supply same-fold selection features or a paired superiority claim.

All551 original pairs/all213 gold spans must appear once in the union of the
original five own-T sets; original source components and token denominators
remain unchanged. Save raw per-pair seven-count matrices, all C policies, raw
scores/coordinates, complete new fit journals/heads and predictions native CI-only.
The collector independently authenticates the saved sources again, reconstructs
every own-A label/anchor/weight/feature statistic, compares portable heads with
the actual committed tensors, reconstructs **every saved per-policy/per-pair C
seven-count vector**, checks gate masks/expanded choices, and reconstructs all
saved own-T predictions and raw per-pair counts. Input/transport access journals
accompany the native artifacts. This is an audit, not another fit or T fallback.
Use frozen evaluator and original20,000 whole-source-component bootstrap,
seed20261203. Paired contrasts:3 primary new arms×4 frozen FULL5 controls,
12 predeclared contrasts; marginal95%, Bonferroni simultaneous intervals and
Holm p over SpanF1 contrasts are conditional on fixed fitted heads/C policies,
NOT selection-corrected or independent blind evidence. Do not use them to tune.

## 3. Independent, newly amended legal/self inputs

These jobs do not gate selection folds/collector/successor. Original wave6 final
and failed branch metrics remain untouched. New quality requires actual new
FULL5 raw-audited fits, not an input fix or successful job graph.

### Legal:256MiB internal member cap, no other scientific/resource relaxation

Authenticate the SAME five RusLawOD original volumes against the prior native
SHA256 observation as well as pinned Git metadata/URL/MD5 integrity. Revision
`bb7469fad96be0ccbef44d2f22f03f0745948ee0`, rights resolution, both notices and
six exact conflicting exclusions remain mandatory; no other materials used.
Observed SHA256 bindings are not an upstream signature/universal rights waiver.

Raise only the per-XML-member engineering guard32→256MiB in this separately
registered process, consistently across archive validation and source parsing.
Source extraction remains streamed and SHA-matched from archive member to output.
Retain full exact member inventory **before** extraction, bytes/count/cumulative
bytes and precise failing disjunct, privately. Public aggregate includes only
counts/sizes/hash of offending path and engineering rationale. Old source did
not record which disjunct failed; do not retroactively invent it. File-count
400,000, complete XML bytes16GiB, compressed limits, safe paths, UTF8/noDTD/entities,
act/textIPS schema and all scientific minima remain unchanged. No subset corpus.

If the amended source is still blocked, terminal **TECHNICAL FAIL**, no blind
retry/more cap raises/source substitution. If admitted, original legal packet
rules remain:8k distorted+8k paired clean,1000/type for8 types, source grouping,
own-A TV≤.05, same matched treatment/repeat/clean schedules and60 genuinely
unstarted own-A fits only. Human legal review has NOT happened.
**Verbatim quotation ≠ free paraphrase; no entailment/current-law assurance.**

### Self: classify actual score failures, whole-row quarantine only

Adopt the immutable original2605-parent pool and actual previous native coverage
QC (2604 unchanged eligible,1 row with two U+0306 occurrences). Do not falsely
reinterpret the old failed-admission all_pass flag as a passed self model. The
remaining15 historical compound guards are NOT assumed NaN.

Use the two saved synthetic-only small/base5004 teacher weights without any
teacher fit. New inference is needed because original failed jobs did not retain
complete raw score payloads. Save literal raw floats (including NaN/inf) to
native binary packets **before strict-JSON logging or confidence admission**.
Classify all rows, each teacher, counters and native exact examples:

- NaN/+inf/−inf probability → documented whole-parent nonfinite quarantine;
- empty/misaligned/incomplete/truncated probability/coverage stream → documented
  whole-parent incomplete-score quarantine;
- unknown schema, nonnumeric probability, finite out-of-range probability or
  unordered/overlapping/out-of-bounds offsets → separate precise diagnosis and
  **FAIL**, not secretly another authorized quarantine class.

No clipping, imputation, score/text normalization, row replacement, invented
scores or silent exception swallowing. A quarantined row is never relabelled
clean. Keep all original16-shard parents/decisions, including exclusions. Valid
scored pool≥2048; original confidence≥.90/mean≥.95, exact mask agreement,
own-A selected512…16000, each class≥32, prevalenceΔ≤.02, histogramTV≤.10 and
weights.05….25 remain unchanged. Infeasible/weak branch honestly FAIL. Only if
all admission gates pass can20 genuinely unstarted self-student own-A fits run,
using original frozen numerical/checkpoint machinery and no teacher replay.

## 4. Automatic outcome, failure accounting and closed data

Push is echo-only. A new first-attempt manual WAVE7 dispatch is authenticated by
exact source/plan/run/workflow before payload access. No old workflow redispatch,
cancellation of useful training or favorable retry. New source/optimizer/data
access and crash adoption have durable native journals.

The selection collector runs with explicit `always()` independently of legal/self
failures. Complete primary eligible SpanF1 **strictly>.372** at actual tokenFPR≤.40
→ freeze heads/policies and automatically assemble actual saved encoder/lexical/
head parameters; **VAL remains pending a NEW direct user command**. Otherwise
immediately execute actual error decomposition for all new primary arms and the
next-lever analysis, without consultation. No completed objective/encoder is
blindly replayed as a successor. Technical amendments have their own always-run
truthful terminal collector: partial/failed quality is null, not0 or a claimed
negative model measurement. Keep useful partial raw work for exact recovery.

No VAL/held argument or access route exists. Formal evaluator/M1–M8 and accepted
token/answer product results are unchanged. Raw TRAIN/legal/generated/review
text, identities, examples, predictions, per-pair matrices and score packets
stay in native CI artifacts; Git/issues receive aggregate results and hashes only.
