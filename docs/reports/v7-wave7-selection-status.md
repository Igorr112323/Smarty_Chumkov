# WAVE7 — actual dispatch: selection incomplete; legal technical failure; self pending

**This is an interim execution snapshot, not a completed experiment or a final
workflow verdict. No new WAVE7 SpanF1 result has been established.**

- [Sole scientific run49186112424, attempt1](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49186112424).
- Executed head: `fe9a5f3b665cd805e4c72913870d09973def1b58`.
- Executed plan SHA256:
  `5b3a1681714d981d48aa802150e78933b5b15d8f21ce7e2ae2bfad97d8811f0c`.
- Exactly one new scientific dispatch; **no rerun or continuation dispatch**.
  The252 inherited and21 new executed pins still validate byte-for-byte. Neither
  the executed plan nor its tests/workflows/readers have been modified or resealed.
- GitHub reports run creation `2026-12-14T00:36:22Z`; native publications below
  also report December14. The preflight's authored date, December3, is **not**
  represented as the native execution clock.

## Observed outcomes

|Branch/stage|Actual observation|Scientific interpretation|
|---|---|---|
|Selection outer0–4|All five jobs failed in `Execute separately scoped WAVE7 stage`|Not five measured weak models; complete original FULL5 is absent|
|Selection collector151311148725|Published authenticated incomplete result: `completed_folds=[]`, `complete_selection_FULL5=false`; job failed|Quality/verdict unavailable; no eligible new winner established|
|Selection parameter assembly|Skipped|No assembled winner or VAL eligibility claim|
|Amended legal source151310055692|Failed; authenticated reason `LEGAL_256MiB_SAME_SOURCE_REPAIR_TERMINAL_TECHNICAL_FAIL`|Terminal **TECHNICAL FAIL**, not a quality measurement; legal packet/fit/meta jobs skipped|
|Self coverage admission151310055388|Succeeded by adoption:2605 original parents,1 coverage quarantine,2604 unchanged eligible;0 inference/fits **in this admission stage**|Coverage admission only; not score-QC, student-training or quality success|
|New self teacher-score/QC shards|At this snapshot, shards0–2 active and13 other shards queued; no complete new score-shard aggregate yet|Inference/score-QC, student feasibility, actual fit counts and FULL5 quality remain pending|
|Independent input terminal|Not yet published|Do not promote admission success to complete science or assign missing quality0|

The native workflow API still reports `status=queued`, `conclusion=null` despite
active jobs. [Saved authentication](v7-evidence/wave7-selection/parent/authentication.json)
contains all29 materialized job records and12 artifact metadata records at this
snapshot. No native raw artifact payload was downloaded locally.

### Selection failure: reproduced fixture defect, not a native XML inspection

The immutable workflow runs the90 authored tests before invoking the actual
selection fold. Its environment exports the real `SPANVER_SOURCE_SHA`.
Three authored fixtures replace `GITHUB_SHA` with a synthetic forty-character
`a` value but fail to replace an inherited `SPANVER_SOURCE_SHA`.
`provenance()` prefers the latter, while the unchanged `provenance_check()`
compares with the former. Correct provenance enforcement therefore rejects
those **synthetic fixture packets**.

The exact same six immutable test modules were executed locally under the
corpus guard, offline, with separate temporary directories:

|Local authored-only environment|Passed|Failed|Time|
|---|---:|---:|---:|
|Real inherited source SHA `fe9a5f3…`|87|3|8.418s|
|Source SHA aligned with the fixtures' synthetic `aaaa…`|90|0|8.890s|

Only the source-SHA environment value changed between these cases. The three
failures report the same message:
`ValueError: exact actual scientific run/head/attempt provenance required`.
They cover the selection integration fixture, previous-coverage adoption fixture,
and independent input-terminal fixture. This qualifies the earlier90/90 local
preflight result: it did **not** establish compatibility with an inherited real
CI source SHA.

[Machine-readable local reproduction](v7-evidence/wave7-selection/local-CI-environment-diagnosis.json)
binds the test source hashes and JUnit hashes. The tiny-tensor fixtures perform
only authored updates/forward passes, not real scientific fits or corpus access.

[Actual check annotations](v7-evidence/wave7-selection/selection-job-annotations.json)
confirm all five jobs exited1 and uploaded neither a successful fold packet nor
a `failure/context.json`. Their small native failure artifacts remain in CI.
**Those artifacts' XML has not been inspected here:** the local reproduction is
not represented as exact remote failure-packet verification. Absent success
artifacts also do not independently establish how many real optimizer steps
were attempted.

A narrowly scoped future test-only correction would bind **both** SHA variables
inside those synthetic fixtures using `monkeypatch`. A synthetic SHA must
**never** be applied to a real scientific process or used to weaken the source
guard. No such correction has been applied to executed files. Any separately
registered continuation must first audit the original native work and adopt,
not replay, anything already committed. **No continuation has been dispatched.**

### Legal technical failure, without inventing a disjunct

The new failure publication records native traceback SHA256
`3d116ad7743b48dc0f509c9acb05d7aad0ca74cda078916df46a2b0cf7ee300b`.
The precise underlying exception/resource disjunct and exact member inventory
remain native-only; the public reason code does not identify them. No claim is
made that a particular member exceeded256MiB, the400000-file count or16GiB total.
The40,271,569-byte resource-evidence artifact was inspected by **metadata only**.
No further cap increase, partial corpus, substitute source or blind legal retry
has been attempted.

## Evidence and ongoing observation

- [Started-run receipt](v7-evidence/wave7-selection/start-receipt.json).
- [Machine-readable nonterminal status](v7-evidence/wave7-selection/observed-status.json).
- [SHA-framed public aggregate authentication](v7-evidence/wave7-selection/parent/authentication.json):
  exact run/head/attempt, publication payload hashes, comment URLs, jobs/artifacts.
- [Actual incomplete selection result](v7-evidence/wave7-selection/parent/selection-result.json).
- [Read-only evidence validation](v7-evidence/wave7-selection/interim-evidence-validation.json):
  all273 immutable pins, four reauthenticated public payloads, saved report
  structure, five check-annotation sets and single-dispatch identity checked.
  This validation PASS means evidence consistency, **not scientific success**.
- [Registered scope and outcome rules](../protocol/v7-wave7-targeted-selection.md).

A local **read-only** observer continues watching the same native run. Live
scratch observations are under `out/v7-wave7-selection/parent-live/`; this report
and its saved evidence are explicitly a fixed earlier snapshot, not a promise
that active jobs have finished. The observer performs no dispatch, cancellation,
fit, native raw download or closed-data access. Existing useful self work has
not been cancelled or restarted.

**VAL and held remain CLOSED.** Complete eligible SpanF1 strictly>.372 at actual
tokenFPR≤.40 has not been established; even such a result would additionally
require a NEW direct user command before VAL. No human annotation/legal review
or annotation-ceiling result is claimed.
