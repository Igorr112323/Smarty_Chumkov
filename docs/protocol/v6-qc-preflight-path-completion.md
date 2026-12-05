# V6 QC: separately authorized path-only preflight completion

## Authority, confirmed cause, immutable failure

The curator selected `authorize_narrow_qc_preflight_completion`: read-only
inspection of the saved layout/trace first; only a confirmed path error permits
a separately registered no-fit technical completion. Original preflight
**47564905803/job145814341359@6262b27 remains FAIL**, with its execution marker,
receipt, public failure and original plan/source files byte-identical. It must
never be redispatched or represented as successful.

Read-only CI **47567374088/job145822098463@7fbe627 SUCCESS** ran seven authored
zero-skip regressions, downloaded only the two exact existing artifacts, and
proved:

- QC artifact15945932359 has the member prefix `v6-auto-public/`;
- all four registered TRAIN ciphertexts have their original byte lengths and
  encrypted/payload SHAs under that prefix; no source packet was decrypted;
- the failed artifact15951457113 contains the original one encrypted trace
  chunk. Its source identity was verified in CI; only that trace was then
  privately opened using the retained key, AEAD/plaintext/chunk/archive SHA and
  single-member bounded archive checks. The trace ends at
  `checked_headers → regular → stat`, missing the unprefixed
  `out/qc-source/registry/train-qc.encrypted.json`, before any challenge.

[Diagnosis receipt](../../data/v6_qc_preflight_diagnosis_receipt.json),
[source-bound public inventory/opaque trace](../reports/v6-qc-evidence/preflight-readonly-diagnosis.json),
[formal before/after/reason](../../data/v6_qc_preflight_path_repair.json).

## Exact repair rule — no fallback

**Before:** `--qc-source out/qc-source`.

**After:** `--qc-source out/qc-source/v6-auto-public`.

Only this exact observed reader root is accepted. The same four-name
registry-relative allowlist, ciphertext/payload hashes, geometry/proof checks,
6000/1300/9/200 memberships, numeric row weights, folds, features, learner,
calibration, selection and bootstrap remain unchanged. No recursive glob to
choose a convenient dataset, copying/re-encryption, reconstruction, new labels,
source admission or re-filtering is allowed. VAL packet ciphertext may be present
in the closed source artifact but its key is never forwarded and its payload is
never opened. The two-directory source artifact is not rebuilt.

The numerical registration stays byte-identical:
`data/v6_qc_ablation_plan.json`, SHA256
`976e7f74259b1983d218d5e9de8518df18e24ceacfc7deff146b24630e9cc276`.
All its original pinned sources/tests/workflow/protocol also remain unchanged.
No silent revision of the old plan or replacement of the failed receipt occurs.

## Separate execution identity, identical numerical execution

`data/v6_qc_preflight_completion_plan.json` pins only this technical adapter,
regressions, workflow, proof of cause and the original numerical registration.
The separate workflow is `v6-qc-preflight-completion.yml`, not a second dispatch
of `v6-qc-ablation.yml` preflight. For compatibility with the unchanged transport
engine, the stage run-title remains `V6 QC OOF ablation / preflight|select`;
**workflow path + plan digest + run/head/nonce/expiration distinguish recipients**.

The adapter loads an isolated instance of the **unchanged** transport source,
setting only its workflow and plan-binding constants to the new registered
identity. It does not mutate the old module, relax its four-TRAIN-key allowlist,
20-minute expiration, bot/dispatch-actor authentication, crypto or packet checks.
The source private key never leaves the ignored private workspace; only four
random AES keys are forwarded under the live recipient's run-bound encryption.
No source TRAIN plaintext is decrypted locally.

`pools_for`, `signature`, `preflight`, `replay` and `seal_private` are direct
aliases of the frozen functions. The two self-spawning functions `fit_bundle`
and `selection` are verbatim copies: blocking AST equality verifies **every
statement/call** against the immutable runner. Their `__file__` resolves to the
separate entrypoint solely so a child independent replay uses the successful
completion receipt instead of pretending that the original failed preflight
succeeded. No numeric implementation, parameter, schedule, scoring/reference,
policy or uncertainty change is permitted. Proofs retain the original numerical
plan SHA and the actual new run source SHA.

## Sequential gates and exact scope

1. Corpus-free push CI runs all existing140 QC/completion regressions, seven
   diagnostic regressions and new path/identity/receipt/history regressions.
   Require source-bound zero-failure/error/**skip** receipt first. Passing
   authored fixtures is not a successful source integration or quality result.
2. **One** separately identified manual `preflight` completion: exact prior
   artifact metadata, original-failure/diagnosis/source guards before download;
   four-key exchange; frozen TRAIN-only input admission and18 pre-fit matrix
   fingerprints. **Zero fits, inference, OOF metrics or bootstrap.** New execution
   marker and terminal receipt are separate from the permanent original FAIL.
   Any new failure is terminal; no implicit retry or non-path rescue.
3. Only after a committed/source-verified successful no-fit completion receipt:
   the **already registered** isolated QC OOF `select`, not another SELECT or a
   revised QC study. Retain prior winner without refit,18new+18exact independent
   bundles, four reported arms/three admission candidates/six contrasts,20k
   draws/seed20261206, QC-reference primary and old-reference sensitivity. The
   faulty-label BEFORE arm remains diagnostic only. Use the original QC OOF
   execution/terminal marker names so there cannot be a second numerical study
   through either entrypoint. Before each fit require exact successful preflight
   matrix/pool fingerprint. No numeric results are claimed by this document.

Push never downloads corpus artifacts or executes study models. One dispatch
per separate stage, attempt1 only; original preflight history must contain only
47564905803 and no old-entrypoint OOF dispatch. Dangling and failed markers also
block repeat. Successful receipts must bind both the original numerical plan
and the separate completion plan. Public aggregates are source-bot/SHA-framed;
private matrices/row order/models/predictions/draw weights remain encrypted CI
artifacts. A preflight has no quality statistics to publish.

No full-TRAIN fit, VAL/held reference or inference, product promotion, SELECT
repeat, QCprepare repeat, silver annotation/admission or stacking is authorized
by this repair. The session's strict QC→silver→nested stacking→single final
retrain/freeze/VAL→mandatory curator report order and protocol§9.1 remain in force.
Geometry is not semantic truth; count1300 is not a measured F1 contribution.
