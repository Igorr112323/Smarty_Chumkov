# V6 · mandatory QC OOF ablation — preregistered, not yet measured

## Current evidence boundary

Stage1 is genuinely closed by authorized technical completion
[47558515498](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47558515498),
not by relabelling the original failed run as SUCCESS. [All19arms, CIs and raw
matrices](v6-contract40-evidence/completed-selection-results.md).

**Stage2 quality effects remain unmeasured.** The source proof-only QC counts
(1300synthetic changes,9endpoint fixes) are not model F1 gains. Corpus-free CI47564754764 **SUCCESS**,140tests/0failures/errors/skips;
[receipt](../../data/v6_qc_ablation_fixtures_receipt.json). The first authored
run47564584704 failed one exception-class assertion before corpus access;
[before/after/reason](../../data/v6_qc_ablation_authored_incident.json), strict
file guard and numerical plan unchanged. The single no-fit preflight **47564905803**, attempt1@6262b27,
job145814341359, is **FAIL** before any authenticated TRAIN-key challenge:
`FileNotFoundError`. [Terminal receipt](../../data/v6_qc_ablation_preflight_receipt.json),
[exact public failure](v6-qc-evidence/preflight-failure.json). No source AES keys
were forwarded, no QC dataset was decrypted, and no model/inference/OOF metric/
bootstrap ran. The curator explicitly authorized read-only diagnosis and,
**only for a confirmed path cause**, a separately registered no-fit completion.
Read-only CI **47567374088/job145822098463@7fbe627 SUCCESS**, seven authored
zero-skip regressions, confirmed all four exact TRAIN ciphertexts below
`v6-auto-public/`; the authenticated original encrypted traceback was privately
recovered and proves the missing unprefixed path in `checked_headers → stat`.
[Diagnosis receipt](../../data/v6_qc_preflight_diagnosis_receipt.json),
[unchanged ciphertext/layout evidence](v6-qc-evidence/preflight-readonly-diagnosis.json).
Only the trace, not any TRAIN/VAL source packet, was decrypted locally.

[Separate path-only technical completion](../protocol/v6-qc-preflight-path-completion.md)
is now registered: exact reader root `out/qc-source/v6-auto-public`, own
workflow/plan/fixtures/receipt, no recursive fallback. Original numerical plan,
source pins, failed receipt and execution markers remain byte-identical; numeric
functions are frozen aliases/verbatim AST-guarded copies. Completion authored
CI **47568125174/job145824478976@05a4af6 SUCCESS**,182tests/0failures/errors/skips;
[separate fixture receipt](../../data/v6_qc_ablation_path_completion_fixtures_receipt.json).
The single separate no-fit completion **47568258964/job145824907367@4172098**
terminated **FAIL/ValueError** at21:07:53Z in its CI record;
[separate terminal receipt](../../data/v6_qc_ablation_preflight_completion_receipt.json),
[exact public failure](v6-qc-evidence/preflight-path-completion-failure.json).
Both original FAIL and completion FAIL/execution markers are permanent.
A local-only forwarding HTTP-path error (`/repos/…/user` instead of global
`/user`) had been caught before private-key read/response; a [route-only adapter
and before/after/reason](../../data/v6_qc_forward_global_actor_plan.json) passed
[CI47568571537:6zero-skip tests](../../data/v6_qc_forward_global_actor_fixtures_receipt.json).
The **same** CI recipient continued, not a retry: bot challenge7445246519 →
dispatch-actor response7445285852, four random TRAIN AES keys only, no source RSA
key or local dataset decryption. The exact new `ValueError` is still encrypted;
CI source-plaintext-opening status is not inferred from elapsed time. A separate
read-only existing-error-ciphertext export is registered, with **no TRAIN packet
access or preflight/model execution**. No further completion is authorized.
Numerical OOF remains blocked; no fits/inference/metrics/bootstrap/full-TRAIN/
VAL/held occurred in either no-fit preflight. Any execution beyond the original
path-only scope needs a separately justified curator decision. Stage1 complete19arm result
is unaffected. No new QC fit/quality/bootstrap has started; silver A/B and
stacking remain paused. No full-TRAIN fit, new-campaign VAL or held.

[Source-pinned numerical registration](../../data/v6_qc_ablation_plan.json),
[complete prospective protocol](../protocol/v6-qc-ablation.md).

## Required principal contribution (fill from CI only)

| Quantity | Point /95%CI | Status |
|---|---|---|
| all6000old-label model, same QC gold reference | — | not measured |
| all6000corrected-label model, same QC gold reference | — | not measured |
| **1300synthetic-fix isolated paired ΔF1 /ΔtokenFPR** | — | **principal requested QC result, pending** |
| retained winner vs9endpoint-QC training/calibration, same reference | — | not measured |
| frozen predictions on old vsQC reference, not another fit | — | not measured |

The matched6000contrast holds inputs/order/feature vectors/**numerical row
weights**/learner/curriculum fixed. Only proof-bound labels and IoU quality
targets differ. This avoids substituting the200changes in the old800subset for
the requested1300. Before is a diagnostic faulty-label counterfactual, never a
new deployment candidate. Endpoint changes and their reference/training effects
are disclosed separately rather than attributed to the synthetic correction.

The eventual session/NTO contribution must report this Δ with CI, including a
zero/negative result. Until then there is no measured QC uplift to claim.

## Non-negotiable residuals

- Natural raw mismatch59=58gold+1mFAVA and32overlap/type-conflict **records**
  remain unchanged; these counts do not estimate gold-label error prevalence.
- Controlled-template reconstruction proves only its exact false first entity
  conjunct; generic comma clipping or model-vote relabelling is not allowed.
- Donor395and microclaim replay/geometry are not human semantic truth. Existing
  human infrastructure is retained, but no external annotation/κ handback is
  awaited. Future AI250 stays `ai_assisted`, not human or independent evaluation.
- Historical42/18mapped/24unmeasured, targetF1≥.50, speed-red and protocol§9.1
  remain explicit. Browser repair is still after freeze/in a separate PR.
- No intermediate CONFIRM; only final new-campaign VAL after silver/nested
  selection and a single final retrain/freeze. Reused VAL is not untouched.
