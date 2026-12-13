> **Historical observation only — superseded.** The source close later terminated with
> 60 completed new encoder fits and19 meta/fold reports (base4/5).
> The second/last authorized close49154917208 then failed before scientific
> stages. Wave5 is still incomplete; wave6 has NOT started. See
> [current four-point report](v7-wave5-observed-results-after-last-close.md)
> and `data/v7_wave5_last_close_execution_receipt.json` for the current facts.
> The6–10h estimate and unused-second-launch statement below apply only to
> the earlier575-report snapshot, not to the present state.

# Wave5 evidence check and unsealed wave6 readiness

This is an engineering observation, **not** a FULL5 verdict or execution registration.
The source run remains `48683635483`, attempt 1, at
`989ae52a186e0f5e4ab06dcc39af4aafca999314`. No new scientific dispatch was made.

## Evidence, not the DAG

- 575 aggregate payloads were reconstructed from `github-actions[bot]` comments:
  exact run/head/attempt, frame bounds, payload sizes and SHA-256 checked.
- 115 CI journal audits were checked for endpoint event hashes, counters, cursors,
  canonical checkpoint-manifest hashes and frozen zero-step continuation links.
  This does **not** mean independently downloading all raw journals or tensor bytes.
- The final base-pretrain journal event is update **5004/5004**,
  `2026-12-13T04:11:42.643056+00:00`. Checkpoint cursor is also 5004.
  The authorized 388 recovery repeats remain disclosed; physical total is 5392,
  not another fitted seed or a metric-selected restart.
- Augmentation: **20/20 completed six-epoch own-A fits, 5/5 meta/fold reports**.
  Matched repeat control: the same **20/20 and 5/5**.
- ModernBERT-base: **20/20 first-half sections**, **0/20 complete six-epoch fits**
  and **0/5 completed outer-fold results** at this observation.
- GBM+small+base: **0/5 completed fold results** at this observation.
- Eight distinct base own-A nodes have actual new commits after resuming their
  second half. Latest captured commit: outer 0 / refit-A, update **172/342**,
  `2026-12-13T11:27:21.842258+00:00`. This proves those commits, not live execution
  at every instant after that timestamp. The unchanged driver publishes the
  first commit, each global 250th update, and section end, not a per-step heartbeat.
- No complete wave5 collector/table/verdict was observed. A second closing
  dispatch is not justified by the current evidence and was not used.

Direct artifact ZIP and job-log downloads were attempted. The API authenticated
metadata, but the subsequent Actions blob-storage connections failed with EOF
in this workspace. This is a local retrieval limitation, not evidence that the
CI fit or checkpoint failed. No access bypass or auxiliary workflow was used.

Persisted aggregate-only evidence:

- `v7-evidence/learning-wave5-close/989ae52-actual-CI-base5004-journal-audit.json`
- `v7-evidence/learning-wave5-close/989ae52-observed-base5004-and-own-A-first-halves.json`

Conditional wave5 ETA at that observation: **6–10 remaining hours**. Basis:
20 first halves took about 7.1 hours at maximum parallelism 8; second halves
started around 11:26 UTC, followed by the required meta/fold/OOF audits.
Queue, CPU, data-transport and audit failures can change this estimate.

## Wave6: not yet launch-ready

The source/successor consent remains granted; no new user approval is needed.
Engineering gates are still real gates, not another consent ceremony.

Implemented as source code and tested on authored fixtures:

- quotation-distortion generator, rights/source policy and original XML loader;
- pinned five-volume transport, bounded extraction and same-job pre-parse source seal;
- matched supplemental slot/alias design;
- **native Actions artifact** inter-job handoff, bound to run/head/plan/name,
  authenticated ZIP identity and per-file hashes. No external store, workspace
  key broker or extra secret is required by the common orchestrator anymore.

Native artifacts inherit **repository Actions read access**. They are not
application-encrypted or a confidential vault. Do not commit raw source/TRAIN,
generated-pair or review text, or put it in public issue comments/step summaries.
Raw failure tracebacks remain CI-local; only fixed-schema failure context is
staged for upload. Earlier broker/encryption prototypes are dormant and are
not imported by the active common-wave scaffolds.

Current authored regression check: **366 passed, 0 failed, 2.64 seconds**,
including 25 native-artifact fixtures and legal/slot/source/closure guards.
The first check exposed stale hashes in the mutable legal engineering amendment;
only its two changed engineering pins were refreshed, then the check passed.
This is not an end-to-end scientific validation or a full repository test run.
The numerical common-fit driver has not been tested in a real model/data run.

Still required before launch:

1. Implement and test `tools/v7_common_collect.py`, including actual raw
   journal/checkpoint/matrix/ancestry/LR-ledger verification and FULL5 selection.
2. Complete and audit the common numerical plan and workflow. Neither
   `data/v7_next_common_wave_plan.json` nor
   `.github/workflows/v7-next-common-wave.yml` exists yet. The draft 19×128
   continuation design is not a sealed production registration.
3. Validate all predecessor source identities and reuse any completed mixed
   combinations instead of retraining encoders or refitting saved heads.
4. Exercise the integrated source → packet → fit/meta → collector path under
   the existing source/data guards. No real RusLawOD archives, generated legal
   packets, legal fits or OOF outputs have been produced.
5. Authenticate the actual wave5 FULL5 collector; persist the complete table
   and explicit best / 0.372 / 0.45 verdict; then seal and dispatch the already
   authorized common wave6. An incomplete plan or a green DAG cannot substitute.

Verified unchanged: all **146** current wave5 execution pins, **7** frozen
verification pins, and **135** original numerical pins other than the already
registered historical launcher exception. Immutable inventories were not
refreshed. VAL/held remain closed; VAL still requires the eligible FULL5
threshold and the previously required new user command.
