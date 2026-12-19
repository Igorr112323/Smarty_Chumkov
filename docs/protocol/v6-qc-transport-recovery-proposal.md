# V6 QC: storage-first transport recovery — proposal, NOT execution authority

## 1. Granted scope and present stop

Decision `qc_original_transport_key_recovery` →
**`authorize_transport_recovery_feasibility_plan`** authorizes only read-only
feasibility/access/source review and this design. It does **not** authorize key
generation, secret/configuration writes, private-key retrieval, packet opening
or reconstruction, repeating QCprepare, annotation, preflight or models.
Publishing public audit evidence and saving this proposal does not grant any of
those operations. The audit workflow has no manual/corpus/recovery entrypoint.

Original missing resource: `.private/v6-auto/transport-private.pem` and the
private campaign directory are absent in the current workspace. An external
protected backup has **unknown** existence; irrevocable loss is not established.
The exact original public-key PEM SHA256 remains
`0835120127eea502dcb2da8c76d27e693075c04a85e940273f1dc8e2fdf3ba72`.
A newly generated key cannot decrypt the old envelopes. Never replace that PEM,
repin an old plan, delete a terminal marker, or call a new key the original.

The authenticated session can read the public repository and run CI, but its
Actions Secrets **public-key metadata** request returns403, `Resource not
accessible by integration`; no secret value was requested. The repository admin
flag is not evidence of this integration's Secrets API scope. No environments
were listed. CI-token probes are reported **separately**: their permissions do
not establish session-token or future provisioning permissions. No protected
store, external backup, write/read capability or restart persistence has been
proved. No connected external store has been identified in this audit.

The current state is **STOP before dispatch**, not a third failed preflight and
not a measured QC null. Target-aware authored CI47625684995 passed235zero-skip
regressions. Original47564905803 and path-completion47568258964 stay FAIL; their
receipts, source pins and histories remain immutable. Silver/stacking/final VAL
stay paused behind mandatory QC ablation.

## 2. Two different routes — never conflate them

### A. Restore the exact original key (preferred if a backup exists)

A separate approval must name the protected store/custodian and a narrowly
scoped retrieval mechanism, not send material through chat or Git. Verify store
identity, access policy and the backup's authenticity before making it usable.
Derive the public SubjectPublicKeyInfo PEM in a private isolated process and
require its exact original SHA above. Wrong key/format/provenance → stop; do not
try the key against datasets to discover its identity.

Store and restore-test the exact original key durably **before** resuming any
recipient. The existing four-TRAIN-only forwarding design can then remain
source/ciphertext-identical. This route does not permit local source plaintext
reads, VAL/held/AI/ledger decryption or resumption of silver ahead of QC.
An original-key identity check alone is not a source-bound no-fit receipt.

### B. Conditional exact-payload TRAIN-only recovery (not yet proved feasible)

This is **not key restoration**, and cannot be called a retry of QCprepare.
Only a separately approved, newly registered transport overlay could be
considered. Old ciphertexts/headers/public key and all old receipts stay exact.
The adapter and its new recovery artifacts would have a distinct identity.

Candidate TRAIN-only inputs are the approved front registry from47511311367
(artifact15928673606) and next preparation47520037661
(artifact15932751322). Existing TRAIN-only readers demonstrate an access
pattern, not lossless reconstruction. Original QC receipt47551713243/
artifact15945932359 records the required outputs; API availability/digests do
not prove that their plaintext can be recovered without its key.

**The old `run_auto_label_qc_v6.prepare` and `freeze_data.prepare_development`
MUST NOT be reused.** They consume paired TRAIN/VAL and the former also consumes
blind-AI/lineage dependencies and creates `val-qc`. Repeating them is prohibited,
even with an output filter that discards VAL afterward. No raw mixed-source
loader may be relabelled TRAIN-only merely because its final output is TRAIN.

C1U's `source_spans` and P1's `original_observation_spans` are possible sources of
independent pre-normalization annotation evidence. Their implementation does
**not** prove complete provenance for every relevant TRAIN observation. C1U can
union spans and normalize supplied text; P1 can pool complementary observations
before deduplication. Missing/discarded observations, nested provenance, source
metadata and ordering may prevent exact reversal. Reapplying endpoint rules to
normalized output slices would invent the independent evidence that R1 needs.
No completeness test or reverse adapter has been run/authored as part of this
feasibility-only audit; feasibility remains **unestablished**, including for the
four-payload set as a whole.

Future authorization, if granted, must require the following sequence:

1. Provision and cold-restore-test protected escrow (§3) using authored data
   **before** opening any TRAIN input. Pin an independent recovery source tree,
   plan, workflow, dependency versions and a one-use intent/terminal receipt.
2. Test the proposed adapter on authored fixtures first: C1U/P1 overlaps and
   duplicate observations, lost provenance, nested metadata/order, wrong source
   SHA, wrong split, path/symlink aliases and forbidden VAL/held/AI/ledger access.
   Negative or ambiguous evidence must fail closed; no fit/inference/metrics.
3. In isolated approved CI only, validate exact run/head/artifact digest/manifest
   and per-file byte identity **before** reading explicit TRAIN-only members.
   Do not open VAL references, VAL cache payloads, blind250, annotations or the
   full private QC ledger. Opaque approved exclusion fingerprints may be used.
   Transport archives may contain other members; reading/extracting their
   payloads is not permitted by this TRAIN-only scope.
4. Establish lossless source provenance and original order; prove that the
   unchanged old TRAIN baseline is reproduced **before** applying the exact
   already registered R1/R4 rules. Do not guess missing source strings, invent
   independent annotations, edit surviving normalized labels in their place,
   reweight/reorder, regenerate candidates or add scientific arms.
5. Serialize each entire original payload with the same canonical JSON function
   (including schema, dataset_name, every row's metadata/provenance and list
   order). Require **all four** exact original plaintext SHA256 values and byte
   lengths below, not just6000/1300/9/200counts or normalized label equality.
   One mismatch/missing provenance → terminal STOP; no approximate fallback or
   new scientific source. Keep mismatching details private, publish only
   classifications/counts/SHAs. No OOF is unlocked by a partial match.
6. Only if all identity checks pass, seal the exact payloads under the separately
   approved escrow-backed transport identity, emit a source-bound recovery
   receipt and retain both old and new ciphertext identities. This operation
   requires explicit execution approval; nothing here implements it.

Original contracts (not newly recovered measurements):

| Dataset | Canonical bytes | Original canonical payload SHA256 |
|---|---:|---|
| `train-qc` | 12492552 | `081fc2963d10f6546b1fa4d73f5756886be3b2b0c0dcc95bffc6931cc9dc4d53` |
| `gold-qc` | 3215123 | `346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9` |
| `authored6000-qc` | 15808671 | `66aee6dbf3514a57be5044b1d19319701bf347d690b8e6daf2fae116f1f3d23d` |
| `filtered800-qc` | 2054922 | `fcf72e8382eb52f6d2cd59e01b1c09188d4465e239d7e714969aed9921698f9a` |

Source: original QC receipt and authenticated readonly-diagnosis TRAIN headers;
`val-qc` is explicitly excluded. Fresh metadata audit cannot replace byte proof.

### Separate output-evidence dependency

`run_qc_ablation_v6.seal_private`, aliased by both completions, encrypts new raw
matrices/oracles/models/predictions to the **old** public PEM. Reconstructing
inputs under a new key while leaving that path unchanged would create evidence
that is still inaccessible with the currently absent original key. Existing
source-admission checks also require the original ciphertext/header identity.
Therefore routeB requires explicit transport-only overlay approval covering
**both input admission and output sealing/readback**, with authored regressions
and a separate new no-fit source receipt before any OOF. Do not silently change
`data/v6_auto_transport.pub.pem`, the frozen sealer or other pinned helpers.
The numerical functions, original6000/1300/9/200, pre-QC weights, features,
folds, learners, thresholds, selection, CIs and18fresh+18exact-refit requirement
remain unchanged. A transport overlay is not authorized by the target-predicate
waiver or by approval of this feasibility plan.

RouteB would not restore the old key, encrypted QC ledger, old raw traces,
blind250 or historical20unsealed-A drafts. It cannot by itself unblock stage3
or establish feasibility of completing all V6. Any later recovery of those
resources needs its own prediction-blind scope and approval, **after QC**.

## 3. Required durable storage protocol — design only

### Store/authority gate

- Name the real protected backend, owner, resource/version and access policy;
  never put keys, tokens or secret values in chat, Git, issues, workflow inputs,
  command arguments, logs, caches or public artifact paths. Public metadata may
  include a nonsecret key-version identifier and public-key fingerprint only.
- Use a versioned protected secret manager/escrow with auditable least-privilege
  provisioning and reader identities, an independently protected recovery copy,
  and documented retention/deletion/revocation responsibility. No available
  backend or permissions are assumed. Do not bypass the observed403.
- If Actions storage is chosen, provisioning access must first be made available
  by the authorized account/integration without sharing credentials. In this
  **public** repository a broad repository secret is not sufficient evidence of
  constrained access. Require a protected environment/branch and pinned trusted
  workflow/head controls for key consumers, no untrusted PR/fork execution, no
  source-controlled arbitrary commands with ambient key access, no debug shell
  tracing or uploaded runner-state/cache. Such controls are **not configured or
  proved today**; repository writers who can change a privileged workflow must
  be inside the explicitly accepted trust boundary.
- CI should receive only a narrowly scoped reader capability (prefer a short-
  lived federated identity where supported), never management credentials in
  the checkout. Separate key provisioning from source/model jobs. A runtime
  private file, if needed, must be nonlinked/exclusive, mode0600 in a restricted
  mode0700 temporary directory, cleaned on failure; the durable escrow, not
  that file, is authoritative. Best-effort cleanup is not proof of secure erase.

### Cold-restart proof, before corpus access

After **separate storage/key-generation approval**, use an authored, non-corpus
canary. Provision the intended key/version securely; seal the canary and record
only public identity/ciphertext/SHA metadata. End the provisioning context and
remove its temporary key material. A genuinely fresh independent CI context
must retrieve from the named escrow alone, derive the exact expected public
fingerprint and authenticate/decrypt the canary. Independently exercise the
recovery-copy route too; listing a secret or reading the still-live local file
is not a persistence/restore test. No canary private key or secret is generated
by the current feasibility workflow/tests.

Archive a public source-bound PASS/FAIL receipt with producer/consumer run/head,
backend/version identity, expected/derived public SHA, authored-canary identity,
access-audit event references, and explicit zero-corpus/zero-model flags. Keep
private access metadata appropriately protected. Missing/inaccessible store,
wrong key, wrong version, failed secondary restore, or an unproved workflow trust
boundary → STOP before source access or recipient dispatch.

### Data/evidence identity and retention

A future recovery manifest must map original QC run/head/plan and each original
payload/ciphertext SHA to the **distinct** new ciphertext SHA, new public-key
fingerprint/version and recovery source/plan/receipt. It must not reuse the
original receipt to authenticate newly encrypted bytes. AEAD/SHA integrity is
necessary but does not authenticate CI authorship: verify bot/actor, exact
workflow, run/head/first attempt, artifact metadata and current one-use binding
separately. Reject stale/replayed/terminal recipients. The RSA private key never
travels through the public challenge/response route.

Only encrypted raw numerical archives may leave future private CI scratch.
Verify escrow-backed readback of output evidence too, not only input opening.
Keep original artifacts/FAILs and negative results; artifact expiry is a
retention deadline, **not key backup or indefinite availability**. Before expiry,
separately approve durable encrypted-archive retention with checksum/readback
and a distinct protected key recovery copy. No source ZIPs or large artifacts
are added to Git by this design. No retention/configuration writes occur now.

## 4. Formal before / after / reason and approval ladder

| Concern | Before | Required after a separately approved implementation | Reason / refusal |
|---|---|---|---|
| Key durability | Original key only historically present in ephemeral private workspace; external backup unknown | Named versioned protected escrow + independent backup; fresh-context dual restore proof | Ignored workspace path is not durable protected escrow |
| Recovery authority | Target-predicate approval does not authorize reconstruction/rekey | Separate transport execution decision, exact source/overlay/receipt | Never turn an engineering blocker into silent dataset replacement |
| TRAIN-only access | Closed preparation uses VAL/AI dependencies | Distinct allowlisted TRAIN-only adapter, provenance proof and all-four byte SHA gates | Output filtering cannot undo forbidden input reads |
| Output evidence | Frozen sealer targets old key | Exact-original-key restore, or separately authorized input **and** output overlay | Accessible inputs alone do not preserve auditable raw proof |
| Scientific claim | Counts/fixture PASS; QC effect unknown | Successful new no-fit receipt, then unchanged registered QC OOF point+CI/raw matrices | No fabricated null/uplift, retry or promotion |

Current code implements **only an audit** of public source/metadata/contracts,
with authored refusal/scope tests. It does not implement the future gates above
or prove storage security/reconstruction. The result must keep
`execution_ready=false` even when the audit itself succeeds.

Next approval is **not** the already answered feasibility question. First choose
a real protected original-key backup route, or approve **storage-only** setup
and authored cold-restore testing once a backend can be accessed. That approval
would still exclude TRAIN recovery, QCprepare, preflight, models, annotation and
VAL/held. Actual TRAIN recovery and any input/output overlay require a later
explicit source-bound protocol approval after storage proof. No recipient is
dispatched merely to test whether a missing key might be available.
