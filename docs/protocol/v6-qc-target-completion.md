# V6 QC: explicitly authorized target-aware predicate-only completion

## Confirmed failures and the new curator decision

Both earlier terminal failures remain immutable:

- Original no-fit preflight47564905803/job145814341359@6262b27: missing
  `v6-auto-public/` artifact prefix before any TRAIN-key challenge.
- Separately authorized path-only completion47568258964/job145824907367@4172098:
  source TRAIN admission completed, but frozen preflight raised
  `all6000 R4b changed labels must actually reach pretraining` at
  `run_qc_ablation_v6.py:218`. No model fit/inference/OOF/bootstrap/VAL/held.

Read-only trace diagnosis47569672689/job145829361795@10ee29c SUCCESS,5zero-skip
fixtures, authenticates the original480byte single-trace archive. It proves an
identical matched pretraining binary-label fingerprint triggered the registered
inequality predicate; it does not export actual target-change counts or measure
a detector null effect. Neither failure is retroactively passed.

The curator selected **`authorize_target_aware_guard_completion`** in question
`qc_target_aware_preflight_completion`. This is a new, narrower-than-scientific-
redesign authorization: **change only that checking predicate**, independently
verify exact source corrections/derived targets, disclose equality and the
channels consumed by the unchanged learner; allow a genuine classifier-interface
no-op instead of manufacturing an effect. Formal before/after/reason and authored
regressions precede a distinct one-shot no-fit receipt. Already registered QC
OOF may run only after that success. No VAL/held/SELECT repeat.

[Authorization](../../data/v6_qc_target_completion_authorization.json),
[precise source-bound diagnosis](../../data/v6_qc_completion_failure_trace_receipt.json).

## Explicit waiver, not silent repinning

Original numerical registration `data/v6_qc_ablation_plan.json` remains
byte-identical, SHA256
`976e7f74259b1983d218d5e9de8518df18e24ceacfc7deff146b24630e9cc276`.
Every original source/test/workflow/protocol pin and both failure receipts and
execution markers also remain exact. The original protocol's execution-gate
clause **“nonidentical target labels” is explicitly waived only by this new
registration**; it is not claimed to have passed and is not silently edited.

**Before:** require unequal BEFORE/AFTER pretraining `labels` fingerprints.

**After:** independently rederive and verify BOTH exact target arrays, every
source-level correction, original numerical weights and input/candidate/order
identity. Report binary-label and IoU-quality differences, including zero, and
which channels the frozen learner consumes. Do not require a difference.

**Reason:** proof-bound span-boundary changes need not cross IoU≥.5. The frozen
sequential classifier reads vectors/binary labels/weights, not synthetic IoU
quality; its gold-only gate/head stages do not directly consume synthetic rows.
That source-level fact is pinned/AST-inspected, not an assumption of a measured
zero gain. Corrupted/missing QC must still fail independently of target equality.
Changing labels, .5 threshold, weights, learner, candidate universe or loss merely
to create a difference is prohibited. Any such different scientific arm would
need a different authorization/registration; none exists here.

## Independent no-fit target oracle and raw proof

The target oracle does NOT call `target_arrays`, `relabel` or evaluator `iou`.
For each original6000input pair, it independently regenerates only the existing
input-only candidate coordinates in the unchanged order; it derives maximum
inclusive interval intersection/union over the actual registered spans, binary
labels at **the same .5**, and original synthetic numerical weights
`.35/sqrt(max(1,candidate_count)) × (4 if BEFORE-label1 else1)`.
AFTER's actual numerical weights must equal the independently derived **BEFORE**
weights, exactly as preregistered, not corrected-target class reweighting.
Both actual binary-label/IoU-quality arrays must match their separate derivations
in every value and dtype. Finite/membership/geometry/exclusion safeguards remain.

Independently recheck the frozen controlled-template R4b oracle for every pair
and the exact1300span changes; preserve6000membership/inputs/lineage. Missing,
geometrically valid-but-wrong corrections, tampered arrays and equal-but-wrong
weights in both arms are refusals. Unchanged binary labels or even unchanged
candidate-level quality is not by itself a refusal if the complete source and
independent target proofs pass. This is not semantic certification of ambiguous
natural gold; all unresolved counts remain visible.

Save actual BEFORE/AFTER matrices (vectors, labels, quality, weights, candidate
coordinates, offsets), independent oracle target matrices, row order and array
fingerprints in the private CI numerical archive. Only counts/SHAs/interface
metadata are public. The audit checks it did not mutate either pool. Raw ZIP/
NPZ container hashes may differ across invocations; before-fit equality uses
canonical array/count/interface fingerprints, not compression timestamps.
The measured target-channel statistics are not OOF metrics or a QC uplift.

## Scope identity and frozen numerical code

New plan `data/v6_qc_target_completion_plan.json` and workflow
`v6-qc-target-completion.yml` give this predicate-only completion a separate
run/head/plan-bound identity. Exact reader root remains
`out/qc-source/v6-auto-public`; no fallback/re-encryption/source reconstruction.

The adapter AST-checks that `preflight` differs from the frozen function by
**only removal of the exact declared inequality if/raise**. Every other matrix/
weight/order/IDF/exclusion check and all18population preparations are unchanged.
The new independent audit runs before a valid receipt can be emitted.
`pools_for`, `signature`, `replay` and `seal_private` are direct frozen aliases;
`fit_bundle`/`selection` have exactly identical full ASTs. Self-spawn `__file__`
resolves to this entrypoint only for correct separate receipt gating, not a
numerical change. All6000/1300/9/200 identities, folds, seeds, weights, features,
learners, curricula, reference, selection and uncertainty rules remain fixed.

Transport uses an isolated instance of the unchanged four-TRAIN-key engine,
setting only workflow and plan-binding constants. The already CI-tested local
HTTP adapter resolves global `/user` correctly and retains the original
**authenticated dispatch-actor equality** and bot/run/head/nonce/20minute-expiry/
ciphertext/header checks. Source private RSA key stays private; only four random
AES keys are forwarded encrypted to the one live recipient. CI alone opens
TRAIN; no source packet is decrypted in the workspace. No VAL/AI/ledger key.

## Sequential execution and no-repeat gates

1. Corpus-free push CI: all existing QC/path/transport/trace regressions plus
   independent-oracle/no-op/refusal/one-predicate-AST/history/receipt tests.
   Zero failures/errors/skips and a source-bound archived receipt first.
2. One distinct manual **no-fit preflight**: exact prior source artifact metadata
   and both earlier histories/FAILs before downloads. Four-TRAIN-key exchange,
   unchanged source admission,18matrix signatures, independent target audit and
   encrypted raw proof. No estimator, inference, policy/quality/bootstrap.
3. Only a successful new source/plan-bound no-fit receipt unlocks the **already
   registered** QC OOF run. Recheck independent target audit before the first fit;
   require each fit's exact successful preflight matrix fingerprint. Still
   **18fresh +18independent exact refits**, even if the two interfaces prove
   identical: no unregistered reuse/fit skipping. Retained SELECT winner gets
   zero refits. Four reported arms/three admission candidates/six contrasts,
  20kdraws/seed20261206 and QC-reference primary/old-reference sensitivity remain.
   Report an actual zero/negative contrast honestly; do not infer its point/CI
   before executing the registered OOF study.
4. Archive complete raw matrices/models/predictions/row order/draw weights and
   measured point+CI/decomposition before proceeding to AI silver250. Use the
   original shared QC OOF execution/terminal marker names so old/new entrypoints
   cannot run a second numerical study. Target-aware no-fit execution/receipt
   names are distinct from both preserved failed predecessors.

First attempts only; pending/dangling/failed/terminal markers and live API
history forbid implicit retries. Any new failure is terminal and preserved.
No full-TRAIN fit, VAL/held access, product promotion, SELECT/QCprepare repeat,
parallel silver/stacking, intermediate CONFIRM or browser repair is authorized.
Strict subsequent order and protocol§9.1/speed-red/exposed-VAL qualifications
remain in force. F1≥.50 is still the contractual target, not achieved by counts,
engineering PASS or an assumed null effect.
