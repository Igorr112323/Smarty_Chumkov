# Wave7 — actual FULL5 saved-prediction error analysis and next levers

Run [49180295461](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49180295461), source `f22e3d77d9f69e50590e25756297770a2fabbe89`, attempt1, **SUCCESS**. This is a completed error audit, **not a new model fit**; wave6 and the product sweep were not replayed.

## Same original551 pairs /213 gold spans, all5 outer folds

|Profile, original C40 policy|SpanF1|actual tokenFPR|TP / FP / FN|FN no native IoU≥.5|FN representable|FP on clean answer|
|---|---:|---:|---|---:|---:|---:|
|frozen-TV0-e6|0.369230769|0.313318452|72 / 105 / 141|3|138|81|
|lexical-native-frozen|0.332493703|0.373139881|66 / 118 / 147|3|144|83|
|mixed-gbm-base-boundary|0.358839050|0.317633929|68 / 98 / 145|3|142|77|
|mixed-gbm-small-base-boundary|0.334177215|0.364806548|66 / 116 / 147|3|144|86|

Best same-partition frozen control remains0.369230769@0.313318452; best new wave6 mixed arm0.358839050@0.317633929 is separately labelled. No eligible point>.372. Historical3fold GBM is not paired.

## Deterministic next-lever decision from actual errors

```json
{
  "future_new_fits_require_complete_source_bound_execution_registration_NOT_renewed_user_consent": true,
  "future_threshold_and_model_selection_only_on_own_A_C": true,
  "observed_basis_NOT_causal_proof": "most observed unmatched gold is candidate-representable; examine A-only ranking/localization rather than replaying finished encoders",
  "prioritized_new_levers": [
    "OWN_A_LOCALIZATION_AND_HARD_NEGATIVE_HEAD_OBJECTIVE_ON_SAVED_EXCLUDED_FEATURES",
    "OWN_A_CLEAN_ANSWER_GATE_FROM_INNER_CROSSFITTED_FEATURES"
  ],
  "same_tested_encoder_fusion_or_favorable_seed_replay": false,
  "source_of_lever_choice": "explicit TRAIN-development error analysis, NOT new blind evidence"
}
```

This chooses a TRAIN-development hypothesis, not causal proof of a data bottleneck or a human annotation ceiling. Future own-A fitting and own-C selection must retain all original exclusions; own-T is not a rescue selector. A new model/seed, fit, threshold sweep, corpus intake or annotation has **not** been executed by this audit. Implementation/sealing of genuinely new fits remains the next stage, without renewed user consultation.

## Exhaustive false-positive and IoU error classes

### frozen-TV0-e6

```json
{
  "FP_classes": {
    "FP_boundary_overlap_below_IoU_0_5": 22,
    "FP_duplicate_of_already_matched_gold": 0,
    "FP_gold_clean_answer": 81,
    "FP_no_overlap_with_any_gold": 2
  },
  "matched_prediction_IoU_histogram": {
    "IoU_1": 50,
    "IoU_ge0_50_lt0_75": 19,
    "IoU_ge0_75_lt1": 3
  },
  "unmatched_gold_best_native_candidate_IoU_histogram": {
    "IoU_1": 129,
    "IoU_ge0_25_lt0_50": 2,
    "IoU_ge0_50_lt0_75": 4,
    "IoU_ge0_75_lt1": 5,
    "IoU_gt0_lt0_25": 1
  },
  "missed_gold_type_counts": {
    "contradiction": 18,
    "entity": 10,
    "number": 27,
    "omission": 4,
    "scope": 5,
    "temporal": 3,
    "unsupported_addition": 74
  }
}
```

### lexical-native-frozen

```json
{
  "FP_classes": {
    "FP_boundary_overlap_below_IoU_0_5": 30,
    "FP_duplicate_of_already_matched_gold": 0,
    "FP_gold_clean_answer": 83,
    "FP_no_overlap_with_any_gold": 5
  },
  "matched_prediction_IoU_histogram": {
    "IoU_1": 50,
    "IoU_ge0_50_lt0_75": 14,
    "IoU_ge0_75_lt1": 2
  },
  "unmatched_gold_best_native_candidate_IoU_histogram": {
    "IoU_1": 135,
    "IoU_ge0_25_lt0_50": 2,
    "IoU_ge0_50_lt0_75": 4,
    "IoU_ge0_75_lt1": 5,
    "IoU_gt0_lt0_25": 1
  },
  "missed_gold_type_counts": {
    "contradiction": 18,
    "entity": 10,
    "number": 30,
    "omission": 5,
    "scope": 7,
    "temporal": 3,
    "unsupported_addition": 74
  }
}
```

### mixed-gbm-base-boundary

```json
{
  "FP_classes": {
    "FP_boundary_overlap_below_IoU_0_5": 17,
    "FP_duplicate_of_already_matched_gold": 0,
    "FP_gold_clean_answer": 77,
    "FP_no_overlap_with_any_gold": 4
  },
  "matched_prediction_IoU_histogram": {
    "IoU_1": 46,
    "IoU_ge0_50_lt0_75": 17,
    "IoU_ge0_75_lt1": 5
  },
  "unmatched_gold_best_native_candidate_IoU_histogram": {
    "IoU_1": 136,
    "IoU_ge0_25_lt0_50": 2,
    "IoU_ge0_50_lt0_75": 2,
    "IoU_ge0_75_lt1": 4,
    "IoU_gt0_lt0_25": 1
  },
  "missed_gold_type_counts": {
    "contradiction": 19,
    "entity": 9,
    "number": 30,
    "omission": 5,
    "scope": 6,
    "temporal": 3,
    "unsupported_addition": 73
  }
}
```

### mixed-gbm-small-base-boundary

```json
{
  "FP_classes": {
    "FP_boundary_overlap_below_IoU_0_5": 23,
    "FP_duplicate_of_already_matched_gold": 0,
    "FP_gold_clean_answer": 86,
    "FP_no_overlap_with_any_gold": 7
  },
  "matched_prediction_IoU_histogram": {
    "IoU_1": 47,
    "IoU_ge0_50_lt0_75": 15,
    "IoU_ge0_75_lt1": 4
  },
  "unmatched_gold_best_native_candidate_IoU_histogram": {
    "IoU_1": 137,
    "IoU_ge0_25_lt0_50": 2,
    "IoU_ge0_50_lt0_75": 3,
    "IoU_ge0_75_lt1": 4,
    "IoU_gt0_lt0_25": 1
  },
  "missed_gold_type_counts": {
    "contradiction": 19,
    "entity": 10,
    "number": 29,
    "omission": 5,
    "scope": 6,
    "temporal": 3,
    "unsupported_addition": 75
  }
}
```

## Actual saved legal transport observation

```json
{
  "CLI_7z_called": false,
  "XML_parsed": false,
  "exact_violated_shared_guard": "1<=XML_bytes<=33554432 AND preceding_XML_count<400000",
  "first_six_archive_bytes_hex": "504b0708504b",
  "new_source_intake_extraction_or_retry": false,
  "observed_original_volume_sha256": {
    "corpus_xml_lite.z01": "64e689fa33e7c6b2e8a2f9abe2b586d064218d237ab86e32dba08ad26b426855",
    "corpus_xml_lite.z02": "badf2133d0b607fdff55f1f34a52a8c86b4315c3e6465ca1fb9f8a106abf9e34",
    "corpus_xml_lite.z03": "4ce4da244327c1b36b89cb0d59777f342b22a5cca320795e299ea46d5b91c9ae",
    "corpus_xml_lite.z04": "910822d972ceeebee3d60f186a9dd5061315bf5e03ddbebc7252ce33ab53fc4f",
    "corpus_xml_lite.zip": "74e96da186a98cb95d39b114b140d0f598cac2e27796da59b836ac644839e03e"
  },
  "observed_volume_SHA_is_NOT_upstream_authentication": true,
  "original_observation_file_sha256": "e1cadc80cba428f80082b66b43d45f7e15de9c455a2bdcbf0dabf7c526d80ca4",
  "same_content_output_SHA_not_reached": true,
  "source_bytes_mutated": false,
  "which_disjunct_failed_not_recorded_in_native_observation": true
}
```

Only the original small saved diagnostic artifact was opened. The exact shared resource guard is known; its failed disjunct is not recorded. No source was fetched, XML extracted, manifest manufactured, size/count limit changed or legal retry performed.

## Evidence and boundaries

[Source-bound aggregate](v7-evidence/wave7-error-navigation/result.json), [native run/job/artifact and SHA-frame authentication](v7-evidence/wave7-error-navigation/authentication.json), [wave6 terminal](v7-wave6-final-terminal.md), [already-complete product curves](v7-parallel-token-answer-sweep-FULL5.md). Exact private examples/offset journals and all original matrices/scores/policies remain native-only.

**VAL requires NEW direct user command after complete eligible SpanF1>.372@actual tokenFPR≤.40; held remains closed. Human legal/annotation review has not occurred.**
