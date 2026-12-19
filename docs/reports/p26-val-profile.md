# P26 VAL profile — pre-VAL C rule

From saved [P25 own-C](p25-c-selection.json), choose pooled micro span F1 maximum under pooled tokenFPR ≤ .38 over the common-threshold grid 0 to 1 by .05 plus off; tie lower FPR then higher threshold. No T or VAL values were used. Source SHA256 `af8fb0cb69c3985480ab0ba0ef02395dbe2015ba12e2945a7e7aa42839195ffb`.

**t* = .65**. Own-C span **73/107/140**, token **4398/4920/2998/8520**, F1 **0.371501272**, tokenFPR **0.366071429**. Apply threshold >=.65 to existing GBM+small decoder only when frozen emits no span; otherwise retain frozen. Off competed but did not win. Selected threshold is not the P25 fold-specific policy vector.

[Machine-readable profile](p26-val-profile.json). Full model/decoder and VAL source binding requires a separate pre-access source audit: a common threshold alone does not identify a single model or frozen decoder. Do not read VAL or infer a model arbitrarily. VAL was previously reused (historical .44 is not a fresh result), and held remains closed.

## Source-only preflight (after profile selection, before VAL)

CI `50131717596` job `154580557854` succeeded. [Authenticated inventory](p26-source-preflight.json) confirms all five historical refit encoder/lexical artifacts, stronger native heads, GBM+small heads and historical system component model members are present, with artifact and member hashes, as are the approved VAL and feature-cache **metadata**. The audit opened no VAL member and no C/T score member. Historical VAL implementation `tools/v7_frozen_val.py` uses SHA256(document_text) mod 5 routing, but P26 has not yet bound and validated a complete paired frozen + GBM inference and evaluation pipeline against the saved C emissions. The historical separate wave3 and wave5 VAL implementations each presuppose different frozen dispatch objects, not the P26 composite. Checking member presence is not execution parity, and does not establish that the selected .65 fallback can actually be evaluated against VAL without a failure after opening it.

**Status: incomplete, no P26 VAL attempt was dispatched.** No VAL raw matrix, paired delta or verdict exists. A single source-pinned composite pipeline with historical routing, exact model/feature-cache identity, selected-only access and a C-only score parity rehearsal is required before the single non-repeatable VAL attempt. The historical routing is evidence of an existing mechanism, not a claim it has already been registered or tested for P26. Held remains closed. No new numerical campaign result is implied by this source audit.

## Fixed single-run implementation (before VAL)

The shared paired decoder/evaluator `tools/p26_paired.py` SHA256 `e43ce8b2bc6946b60ce9724c2a6128102fa0dbca86b8e868e739f63792531524` exactly reproduces five C folds and pooled P25 P26/frozen span/token/answer counts, and P24 GBM fallback-on-empty counts; [receipt](p26-c-reproduction.json), CI 50134324390 job 154589703700. Full GBM C arm is computed but lacks a saved independent full-arm C aggregate; the available GBM-on-empty comparison is exact.

The separate source inference pipeline `tools/p26_inference.py` SHA256 `038566abaef96a748213459337c66ac0a779578ce753d0c2f5008919a646c332` exactly reproduces both model scores and all three outputs on one original C pair per fold (not all C), [receipt](p26-inference-c-check.json) CI 50136200515 job 154596305769. First C-only attempt 50135166209 stopped before VAL because inherited `HF_HUB_OFFLINE=1` blocked public immutable model provisioning; a targeted environment fix allowed the successful C-only check, [phase receipt](p26-inference-first-failure.json). No VAL attempt was made in either.

For this single profile, use the historically registered frozen V7 VAL routing `SHA256(document_text) mod 5`, identical fold mapping for frozen and GBM+small, original own-C selected frozen/GBM decoders, threshold .65 for fallback only. One paired computation of P26, frozen, and GBM+small; no refit, searches, or other policy. Bind the model artifact and member hashes from [preflight](p26-source-preflight.json) and the C receipts before the sole VAL member read. Reused VAL is not blind. Held closed.

## Authorized single VAL completed

The earlier pending status is superseded: [VAL results](p26-val-results.md) CI 50136890721 job 154598739880, P26 F1 .306122449 at FPR .353265602, below .372. One run, no repeat or tuning; held closed. VAL is historically reused/exposed, not independent blind evidence.
