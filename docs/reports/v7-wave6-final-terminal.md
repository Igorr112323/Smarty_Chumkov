# WAVE6 — terminal accounting after ONE final independent-branch run

WAVE6 CLOSED; accepted FULL5 only; legal=FAILED; self_training=FAILED; best eligible=0.35883905013192613@0.3176339285714286; START_NEXT_LEVERS_FROM_ACTUAL_ERROR_ANALYSIS__NO_RENEWED_CONSULTATION; VAL/held CLOSED.

**Closure is administrative; each accepted model below is actual FULL5. Failed branches have no invented metrics.**

|Arm, primary C.40|SpanF1|actual tokenFPR|TP / FP / FN|Status|
|---|---:|---:|---|---|
|lexical_native_frozen|0.332493703|0.373139881|66 / 118 / 147|original frozen FULL5|
|lexical_projection_frozen|0.344303797|0.388318452|68 / 114 / 145|original frozen FULL5|
|wave3_best_frozen|0.369230769|0.313318452|72 / 105 / 141|original frozen FULL5|
|mixed-gbm-small-base-boundary__fpr_budget|0.334177215|0.364806548|66 / 116 / 147|FULL5|
|mixed-gbm-base-boundary__fpr_budget|0.358839050|0.317633929|68 / 98 / 145|FULL5|
|legal|—|—|—|FAILED TECHNICAL_FAIL; not a measured negative|
|self_training|—|—|—|FAILED QC_OR_EXECUTION_FAIL; not a measured negative|

## Separate automated gold-consistency proxy — not human agreement or ceiling

|Comparison|Span IoU≥.5 F1|Token kappa|
|---|---:|---:|
|gold_vs_rule|0.000000000|0.004527431680537901|
|gold_vs_frozen_model|0.369230769|0.275358442780107|
|gold_vs_paraphrased_document_model|0.346253230|0.2502369628663668|
|frozen_model_vs_paraphrase_model|0.894586895|0.8816514542380857|

## Branch failure reasons
```json
{
  "legal": {
    "completed_raw_audited_fits": {
      "gold_repeat_control": 0,
      "legal": 0,
      "legal_clean_control": 0
    },
    "failed_or_missing_lane_metrics": null,
    "failure_is_NOT_a_negative_quality_measurement": true,
    "failure_kind": "TECHNICAL_FAIL",
    "failure_reasons": [
      {
        "VAL_opened": false,
        "all_pass": false,
        "exception_class": "ValueError",
        "exception_type": "ValueError",
        "failed_branch_metrics_are_missing_NOT_zero": true,
        "held_opened": false,
        "known_constant_error_message": "XML source member exceeds registered resource budget",
        "lane": null,
        "node": null,
        "outer": null,
        "plan_sha256": "5664ba527940c53e8bb4aed2bd96fcf714257923d961cb9884a06bef9df296cf",
        "provenance": {
          "actor": "Igorr112323",
          "created_utc": "2026-12-13T23:31:54.909104+00:00",
          "event": "workflow_dispatch",
          "ref": "refs/heads/arena/a09b0669-smarty-chumkov",
          "run_attempt": "1",
          "run_id": "49178696806",
          "run_url": "https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49178696806",
          "runner_sha": "70788cc03fb6556db094b442e959bd3d15f09982",
          "sha": "70788cc03fb6556db094b442e959bd3d15f09982"
        },
        "raw_traceback_published": false,
        "reason_code": "FINAL_STAGE_FAILED__SEE_EXACT_NATIVE_DIAGNOSIS",
        "repository_frames": [
          {
            "function": "main",
            "line": 297,
            "repository_path": "tools/v7_wave6_finish.py"
          },
          {
            "function": "run",
            "line": 268,
            "repository_path": "tools/v7_wave6_finish.py"
          },
          {
            "function": "source",
            "line": 266,
            "repository_path": "tools/v7_next_common_wave.py"
          },
          {
            "function": "source_job",
            "line": 280,
            "repository_path": "tools/v7_legal_python_archive.py"
          },
          {
            "function": "source_job",
            "line": 212,
            "repository_path": "tools/v7_legal_transport.py"
          },
          {
            "function": "listing",
            "line": 195,
            "repository_path": "tools/v7_legal_python_archive.py"
          },
          {
            "function": "archive_members",
            "line": 152,
            "repository_path": "tools/v7_legal_transport.py"
          }
        ],
        "schema": "v7-wave6-final-stage-failure-v1",
        "section": null,
        "shard": null,
        "stage": "legal-source",
        "traceback_sha256": "3114eeaa7f86db62bf4a028fc02fda4189ebb9e8e42e1f1fa40d7b518e642e9f",
        "unknown_error_message_published": false
      }
    ],
    "lanes": [
      "legal",
      "gold_repeat_control",
      "legal_clean_control"
    ],
    "status": "FAILED"
  },
  "self_training": {
    "completed_raw_audited_fits": {
      "self_training": 0
    },
    "failed_or_missing_lane_metrics": null,
    "failure_is_NOT_a_negative_quality_measurement": true,
    "failure_kind": "QC_OR_EXECUTION_FAIL",
    "failure_reasons": [
      {
        "VAL_opened": false,
        "all_pass": false,
        "exception_class": "Failure",
        "exception_type": "unknown",
        "failed_branch_metrics_are_missing_NOT_zero": true,
        "held_opened": false,
        "known_constant_error_message": "SELF_OTHER_ORIGINAL_SHARD_CAUSE_NOT_COVERAGE__NO_BLIND_RETRY",
        "lane": null,
        "node": null,
        "outer": null,
        "plan_sha256": "5664ba527940c53e8bb4aed2bd96fcf714257923d961cb9884a06bef9df296cf",
        "provenance": {
          "actor": "Igorr112323",
          "created_utc": "2026-12-13T23:30:33.727568+00:00",
          "event": "workflow_dispatch",
          "ref": "refs/heads/arena/a09b0669-smarty-chumkov",
          "run_attempt": "1",
          "run_id": "49178696806",
          "run_url": "https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49178696806",
          "runner_sha": "70788cc03fb6556db094b442e959bd3d15f09982",
          "sha": "70788cc03fb6556db094b442e959bd3d15f09982"
        },
        "raw_traceback_published": false,
        "reason_code": "SELF_OTHER_ORIGINAL_SHARD_CAUSE_NOT_COVERAGE__NO_BLIND_RETRY",
        "repository_frames": [
          {
            "function": "main",
            "line": 297,
            "repository_path": "tools/v7_wave6_finish.py"
          },
          {
            "function": "run",
            "line": 272,
            "repository_path": "tools/v7_wave6_finish.py"
          },
          {
            "function": "input_admission",
            "line": 117,
            "repository_path": "tools/v7_wave6_finish_self.py"
          }
        ],
        "schema": "v7-wave6-final-stage-failure-v1",
        "section": null,
        "shard": null,
        "stage": "self-admit",
        "traceback_sha256": "3396a88ddff0da7e5f27f11235664765d7fa9cd7a91f38a16f19fe455e1937a6",
        "unknown_error_message_published": false
      }
    ],
    "lanes": [
      "self_training"
    ],
    "status": "FAILED"
  }
}
```

Native raw collector retains all missing entries, partial journals/matrices and separate .35/.38 sensitivities/unrestricted rows. Missing legal/self quality is unknown, not zero.
Human augmentation/legal review: not performed. Verbatim quotation is not free paraphrase.
**VAL requires a new direct command after complete eligible SpanF1>.372@actual tokenFPR≤.40. Held stays closed.**

## Actual native execution identity

Run [49178696806](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49178696806), source`70788cc03fb6556db094b442e959bd3d15f09982`, attempt1; overall native conclusion **failure**. A successful terminal collector does not hide failed legal/self jobs.

The raw verification/checkpoint/evaluation code and executed source registrations were not rewritten.

## Actual input-only self QC

Original isolated rows **2605**, eligible **2604**, quarantined **1**. Original16 causes all coverage-class: **False**. Min eligible unchanged **2048**.

Exact omitted codepoint occurrence counts (not guessed characters):

```json
{
  "base/document_text/U+0306": 2,
  "small/document_text/U+0306": 2
}
```

Shard6 aggregate:

```json
{
  "omitted_codepoint_counts": {
    "base/document_text/U+0306": 2,
    "small/document_text/U+0306": 2
  },
  "original_rows": 156,
  "quarantined_rows": 1
}
```

The two omitted codepoints occur in **one physical source row**, and each fixed tokenizer independently reports the same two `U+0306` omissions; this is not four corpus characters. One whole original row was explicitly quarantined before either teacher; no normalized bytes, altered gold, relaxed coverage or fabricated scores. Exact examples/positions/UTF8 byte witnesses remain native-only in `v7-finish-self-native-diagnosis` (artifact16703422322) and `v7-finish-self-input-QC` (artifact16703790271).

All16 original causes are now authenticated. Shard6 is the strict coverage error. The other **15 shards** report `finite ordered untruncated teacher answer-token scores required` (original traceback SHA `657ec600a5998a130157fa08a496cded4a10baa4d35d4ad4d769e80aae907fcc`). The saved context establishes that shared score/offset guard, **not which predicate disjunct failed**; NaN, ordering and truncation are not individually diagnosed. A coverage-only input fix is not a repair of that different failure, so no blind teacher rerun was attempted. Actual new teacher/student fits and model inference in this final self-admission stage: **0**. Self quality remains unknown, not zero.

## Legal technical failure — exact scope, not an invented archive diagnosis

Python alternative intake passed original-volume metadata/hash intake and reached the unchanged `archive_members` XML allowlist. It failed at `tools/v7_legal_transport.py:152`, guard **`1 <= XML bytes <= 33554432` AND `preceding XML count < 400000`**, message `XML source member exceeds registered resource budget`. This proves the shared registered resource check failed; it **does not establish** whether an empty member, an oversized member or the XML-count cap caused it. The offending inventory item was not persisted before that exception. No corruption, wrong header, exact oversized-file size, rights failure or data-quota infeasibility is inferred.

The saved pre-parse volume observation is in native artifact `v7-finish-legal-alternative-transport-evidence` (16702479051). The same-content decompressed SHA stage, manifest-before-XML seal, XML parsing, legal packet construction and all60 legal/control fits were **not reached**. No limit was raised, subset substituted, source changed or legal-data minimum lowered. This branch is an explicit **TECHNICAL FAIL**, not a negative model-quality result.

## Automatic successor — actual orchestration gap and scoped continuation

The terminal collector job151288052762 **succeeded**, but the workflow itself ended `failure` because its legal/self jobs failed. Successor job151288842125 was **skipped**, not run: its job condition inherited Actions' transitive default `success()` after ancestor failures. The original executed workflow/pins are not rewritten and the sole final wave6 run is exhausted.

The separately sealed [next-wave error-navigation successor](../protocol/v7-wave7-error-navigation.md) **actually completed SUCCESS**, run [49180295461](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49180295461), attempt1, source`f22e3d77d9f69e50590e25756297770a2fabbe89`. Its independent job has no failed-ancestor dependency. It reads only saved predictions/original policies and exact native terminal/diagnostic evidence. This is **not another final wave6 run**, another product sweep or a completed model fit; the original skipped job is not retroactively called executed.

[Actual all-four-profile FULL5 error audit](v7-wave7-error-navigation-FULL5.md): frozen control **141 FN = 3 no native candidate at IoU≥.5 +138 representable but unmatched**; **129** of the FN have a native candidate with exact gold boundaries. **81/105 FP** are on clean answers. Deterministic next levers are an own-A localization/hard-negative head objective and a crossfitted own-A clean-answer gate, not another completed encoder-fusion replay. This is an observed TRAIN-development diagnosis, not a causal data-bottleneck or human-ceiling proof. Actual new fits in the audit: **0**; genuinely new fit implementation/sealing remains the next stage without renewed consultation.

The actual pre-parse source magic is **`504b0708504b`**, consistent with the split-ZIP path of the Python reader, not py7zr/7z. Five original-volume SHA observations were authenticated from the small saved diagnostic artifact; this does not authenticate an upstream signature or establish decompressed XML SHA parity that was never reached.

## Parallel product curves — complete, independent

[Actual token/answer FULL5 report](v7-parallel-token-answer-sweep-FULL5.md), full curves/all FPR≤.40 points in protocol§12 and A7; original token signature0.552562664@0.313318452 retained separately.

[All run/job/artifact and SHA-frame bindings](v7-evidence/learning-wave6-final/terminal-authentication.json). Raw journals/matrices/emissions/review text stay in native CI artifacts; public aggregate telemetry is not a substitute for those raw artifacts.
