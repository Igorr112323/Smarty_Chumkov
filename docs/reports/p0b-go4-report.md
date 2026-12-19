# P0B-GO-4 — финальная локальная квалификация перед Push2

**Локальные обязательные gates пройдены. Actions ещё не квалифицированы этим отчётом. Push2 разрешён только после commit-parent/staged-scope/fast-forward проверки.**

## 1. V6:27 replay и74 sealed — не101 новых PASS

- Новый локальный whole-file historical replay: `tests/test_final_campaign_v6.py`, source `e49ccc244afaa1634d7d8bd66f9b88228e1041e3`, **27/0/0/0**. [Actual JUnit](p0b-go4-evidence/v6-core-replay.xml). В CI команда включает ровно этот целый файл, без `-k`, skip или xfail.
- Целый numerical test file имеет тип **sealed-evidence**, source `8fc22109274ddcf9f567cb73053baf1890b4234e`, [run47654571802](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47654571802), terminal **74/0/0/0**. Это существующая историческая qualification, не выполненные в Push2 тесты. Initial69 остаётся историей и не складывается с74.
- Реально исполняемый `ci.yml::v6-historical-fixtures` guard проверяет111 Python import-closure files наowner8fc/e49/current, планы и recursive declared requirements, exact terminal receipt/report/run/artifact, source-segment hashes `require_numeric_ci`/`exact_fit`/`repeat` и ровно3V6drift. [Guard result](p0b-go4-evidence/v6-sealed-qualification.json). Scientific module при этом не импортируется, numeric pytest не вызывается, новыхV6fits=0.
- Artifact15990225657 `v6-final-numerical-fixtures-public`: `sha256:6037c5cdbc6dcb5308cad0b0ce7f16ddf3505b92d0c70d559770a8a37a92dbbb`; reportSHA256=`1c23c3f040e84351db448e108fe07ccb8bfdc93f882fc1b60cbbc6699a22bdbb`; numerical-planSHA256=`db9538b2494091c8899398653fe2ae56c6ebee3bd6f97932333b53828096ca38`.
- Собственный старый core-fixture owner: source `057793af4189c9ef7a2c20e7594f6fb305b87dfe`, [run47645642945](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47645642945), push/attempt1/SUCCESS/27. Artifact15985273734, core reportSHA256=`bbca6d6a58062cae590b14fac310c51c109c83df59877115f8520019c5d2e7f8`, core-planSHA256=`0ed429927132f629257e0aaee88a1cbc583d0b56e7248fd5b344c6836b274a7a`.
- ТриV6drift: protocol supersession; отсутствующий active workflow с byte-exact retired archive; поздний `build_package.py` с current whole-file product owner. Четвёртый drift → FAIL; это проверяется отдельной отрицательной governance fixture. Архив не восстановлен как active workflow.
- Старый GO3 combined100PASS/1manual-contextFAIL сохранён как first-cause evidence, не переименован вPASS. V6VAL receipt не используется как unit-fixture owner.

## 2. Wave2: historical242 → current243

- Добавлен ровно один node: `test_finish_existing_without_manual_ci_refuses_before_campaign_io`. Finish flag=1, recovery env очищен, `GITHUB_ACTIONS` удалён; API/acceptance callbacks завершают fixture через pytest.fail при достижении. Отказ требует точный before-IO manual-CI diagnostic.
- Сравнение полного DAG unchanged кроме разрешённого `shared_2.needs=[shared_1,style_preflight]`. Scientific workflow/tool/recovery code не менялись.
- Actual whole14 historical replay source `1587a233253b034291441882539b5f770e825c2a`: **242/0/0/0**. Это новый local replay с собственным JUnit, отдельно от [47875005039](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47875005039) и [47875391772](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47875391772).
- Actual whole14 current dirty-tree: **243/0/0/0**. [Node-ID delta](p0b-go4-evidence/wave2-node-delta.json): ровно+1, removed0; старые node IDs сохранены.
- **Final new_test_sha256=`e41929bb8e5959ad560fd5e3c912a949240c8c8a8f3c29fed0b013977410eebf`**. В final registry и новой supersession evidence промежуточный hash версии242 не оставлен как final.
- Finish amendment chronology сохранена: workflow current bytes@`00f85a15f3a0f6a748fbf8400472835045669c65`, tool current bytes@`fefd6870fada3910ea9ada4d364f79b7f664fc3d`. [47914936641](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47914936641) остаётся overallFAILURE при успешных sections2/3, не whole-runSUCCESS.

## 3. Все доступные финальные локальные lanes (Python3.11)

Local current `tested_source_sha=null`, base=`d7726c0c3b3ffc5f9396a11c7f06108e5467c199`; local Actions URL/PR-trigger=null. Historical tested SHA явный и не подменяет PR-trigger. Все selected-file/harness/registry bytes сверены с финальными входами; после проверок добавлялись только публичные отчёты. Суммировать перекрывающиеся scopes нельзя.

| Scope | Source | PASS | FAIL/ERROR/SKIP | Actual JUnit |
|---|---|---:|---|---|
| clean-py311 | `local current / GitSHA=null` | 1854 | 0/0/0 | [JUnit](p0b-go4-evidence/clean-py311.xml) |
| full-py311 | `local current / GitSHA=null` | 2311 | 0/0/0 | [JUnit](p0b-go4-evidence/full-py311.xml) |
| wave2-current | `local current / GitSHA=null` | 243 | 0/0/0 | [JUnit](p0b-go4-evidence/wave2-current.xml) |
| wave2-historical | `1587a233253b034291441882539b5f770e825c2a` | 242 | 0/0/0 | [JUnit](p0b-go4-evidence/wave2-historical.xml) |
| training-current | `local current / GitSHA=null` | 167 | 0/0/0 | [JUnit](p0b-go4-evidence/training-current.xml) |
| training-historical | `291680ae315fb29f543cea355d400c7641f329bf` | 180 | 0/0/0 | [JUnit](p0b-go4-evidence/training-historical.xml) |
| integrity-historical | `1683d263c3d57172a9ce45976353242eb078b3d5` | 53 | 0/0/0 | [JUnit](p0b-go4-evidence/integrity-historical.xml) |
| modern-current | `local current / GitSHA=null` | 39 | 0/0/0 | [JUnit](p0b-go4-evidence/modern-current.xml) |
| sealed-v7-historical | `d7726c0c3b3ffc5f9396a11c7f06108e5467c199` | 381 | 0/0/0 | [JUnit](p0b-go4-evidence/sealed-v7-historical.xml) |
| v6-core-replay | `e49ccc244afaa1634d7d8bd66f9b88228e1041e3` | 27 | 0/0/0 | [JUnit](p0b-go4-evidence/v6-core-replay.xml) |

Governance **216/0/0/0**, [JUnit](p0b-go4-evidence/governance-final.xml). Current training167 включает ModernBERT streaming; historical controller —13 случаев `1+7+1+3+1`, **167+13=180**, не skip/deselect.

**Python3.10=NOT_RUN_LOCAL / delegated_to_PR_matrix.** Обязательна реальная Actions matrix3.10/3.11×clean/full. Локальная недоступность3.10 поGO4 неSTOP и неPASS. Локальные PyPI Torch wheels CUDA variants, а не canonical runner+cpu; wheel RECORD equivalence не заявляется. ProductionTransformers4.44.2 отделён отModern4.53.3.

`TORCHINDUCTOR_COMPILE_THREADS=1` оставлен только в7Modern jobs. Corpus guard/sitecustomize не менялись. [Начальный actual237PASS/5FAIL](p0b-evidence/wave2-first-compiler-guard.xml) и последующий [GO3 serial242PASS](p0b-evidence/wave2-current.xml) сохранены отдельно; конечный GO4 current243 имеет новый JUnit.

## 4. Ownership204 и TypeD

Исходные202: **{'A': 157, 'D': 27, 'C': 6, 'B': 12}**, A split={'clean': 123, 'full': 34}. Дополнительные policy files=2, всего204. Counts вычислены из файлового census, не сохранены искусственно. Unregistered/orphan/unresolved/fictitious owners=0. [Полный registry census](p0b-go4-evidence/test-ownership-202.json).

12 test-only pin-checking files неизменны и целиком выполнены вd772 replay16files/381PASS. [Исполняемый supersession guard](p0b-go4-evidence/v7-test-supersession.json) проверяет их current Python import-closure противd772: всё совпадает, либо отличается только разрешённый final test_v7_wave2 с current243 owner. Старый test не копировался вPR-tree.

[Текущая negative diagnosis](p0b-go4-evidence/pin-supersession-current-diagnostic.txt) намеренно остановилась в неизменённом общем precollection context на `tests/test_v7_wave2.py`; collection/JUnit отсутствуют, это не нулевые tests и неPASS. Per-file evidence объединяет эту единственную новую pin-причину, unchanged plans/source closure и реальный positive historical whole-file JUnit.

13 retained owners имеют конкретные successful historical job/step IDs, exact test bytes и recursive requirements; original-wheel RECORD неизвестен=null.11 команд explicit whole-file,2 — старые global commands с unrelated semantic exclusion, не новый selector. Новые CI selectors выполняют только перечисленные whole files до collection. Numeric whole file — единственное новое sealed-evidence disposition с обязательным исполняемым guard.

| № | Исходный файл | Class/env | Реальный owner |
|---:|---|---|---|
| 1 | `tests/test_api.py` | A/clean | `clean` |
| 2 | `tests/test_assertions.py` | A/clean | `clean` |
| 3 | `tests/test_auto_label_qc_plan_v6.py` | D/amended/historical | `retained-auto_label_qc_plan_v6` |
| 4 | `tests/test_auto_v6_evidence.py` | A/clean | `clean` |
| 5 | `tests/test_auxiliary_adapters_v6.py` | A/clean | `clean` |
| 6 | `tests/test_auxiliary_census_v6.py` | A/clean | `clean` |
| 7 | `tests/test_auxiliary_experiment_v6.py` | A/clean | `clean` |
| 8 | `tests/test_auxiliary_qc_v6.py` | A/clean | `clean` |
| 9 | `tests/test_auxiliary_registry_v6.py` | A/clean | `clean` |
| 10 | `tests/test_bootstrap_v6.py` | A/full | `full` |
| 11 | `tests/test_calibration.py` | A/clean | `clean` |
| 12 | `tests/test_campaign_augmentation.py` | A/clean | `clean` |
| 13 | `tests/test_candidates.py` | A/clean | `clean` |
| 14 | `tests/test_checkout_resources.py` | A/clean | `clean` |
| 15 | `tests/test_ci_evidence.py` | A/clean | `clean` |
| 16 | `tests/test_cli.py` | A/clean | `clean` |
| 17 | `tests/test_compiled_encoder.py` | A/clean | `clean` |
| 18 | `tests/test_contract40_completion_v6.py` | D/amended/historical | `retained-contract40_completion_v6` |
| 19 | `tests/test_contract40_existing_audit_v6.py` | D/amended/historical | `retained-contract40_existing_audit_v6` |
| 20 | `tests/test_contract40_reporting_v6.py` | D/amended/historical | `retained-contract40_reporting_v6` |
| 21 | `tests/test_contract40_v6.py` | D/amended/historical | `retained-contract40_v6` |
| 22 | `tests/test_contract_share.py` | A/clean | `clean` |
| 23 | `tests/test_convert_rufacts.py` | A/clean | `clean` |
| 24 | `tests/test_coordinate_signatures_v6.py` | A/clean | `clean` |
| 25 | `tests/test_data_freeze.py` | A/clean | `clean` |
| 26 | `tests/test_decode.py` | A/clean | `clean` |
| 27 | `tests/test_detector.py` | A/clean | `clean` |
| 28 | `tests/test_detector_boundaries.py` | A/clean | `clean` |
| 29 | `tests/test_detector_candidates.py` | A/clean | `clean` |
| 30 | `tests/test_detector_gate_sweep.py` | A/full | `full` |
| 31 | `tests/test_detector_thresholds.py` | A/clean | `clean` |
| 32 | `tests/test_encoder_adapter.py` | A/full | `full` |
| 33 | `tests/test_encoder_swap_training.py` | A/clean | `clean` |
| 34 | `tests/test_encoder_training.py` | A/full | `full` |
| 35 | `tests/test_engine_speed.py` | A/clean | `clean` |
| 36 | `tests/test_ensemble.py` | A/clean | `clean` |
| 37 | `tests/test_entity_support.py` | A/clean | `clean` |
| 38 | `tests/test_evaluate.py` | A/clean | `clean` |
| 39 | `tests/test_exact_runtime_accelerators.py` | A/full | `full` |
| 40 | `tests/test_exe_metadata.py` | A/clean | `clean` |
| 41 | `tests/test_fast_features.py` | A/full | `full` |
| 42 | `tests/test_final_campaign_v6.py` | C/sealed-historical | `v6-historical` |
| 43 | `tests/test_final_numeric_v6.py` | C/sealed-evidence | `v6-numerical-sealed-evidence` |
| 44 | `tests/test_fnfp_campaign.py` | A/clean | `clean` |
| 45 | `tests/test_fresh_ranker.py` | A/full | `full` |
| 46 | `tests/test_human_handback_observability_v6.py` | A/clean | `clean` |
| 47 | `tests/test_label_qc_auto_v6.py` | A/clean | `clean` |
| 48 | `tests/test_levers_learning_v6.py` | A/full | `full` |
| 49 | `tests/test_levers_preparation_v6.py` | A/clean | `clean` |
| 50 | `tests/test_levers_receipt_v6.py` | A/clean | `clean` |
| 51 | `tests/test_levers_registry_v6.py` | A/clean | `clean` |
| 52 | `tests/test_levers_runtime_v6.py` | A/full | `full` |
| 53 | `tests/test_lexfeat.py` | A/full | `full` |
| 54 | `tests/test_locate.py` | A/clean | `clean` |
| 55 | `tests/test_logic_support.py` | A/clean | `clean` |
| 56 | `tests/test_lt.py` | A/full | `full` |
| 57 | `tests/test_model_dashboard.py` | A/clean | `clean` |
| 58 | `tests/test_model_evaluation_guard.py` | A/clean | `clean` |
| 59 | `tests/test_model_features.py` | A/full | `full` |
| 60 | `tests/test_model_head_binding.py` | A/full | `full` |
| 61 | `tests/test_model_runtime_cache.py` | A/clean | `clean` |
| 62 | `tests/test_model_score.py` | A/full | `full` |
| 63 | `tests/test_model_token_semantics.py` | A/full | `full` |
| 64 | `tests/test_module.py` | A/clean | `clean` |
| 65 | `tests/test_multierror_selection.py` | A/clean | `clean` |
| 66 | `tests/test_multispan.py` | A/clean | `clean` |
| 67 | `tests/test_negative_results_dossier.py` | A/clean | `clean` |
| 68 | `tests/test_new_human_transport_v6.py` | A/clean | `clean` |
| 69 | `tests/test_new_human_v6.py` | A/clean | `clean` |
| 70 | `tests/test_new_human_v6_browser.py` | B/browser | `annotation-browser` |
| 71 | `tests/test_new_human_v6_entrypoint.py` | A/clean | `clean` |
| 72 | `tests/test_new_human_v6_followup.py` | A/clean | `clean` |
| 73 | `tests/test_normalize_exact.py` | A/clean | `clean` |
| 74 | `tests/test_oof_v6.py` | A/full | `full` |
| 75 | `tests/test_operating_point.py` | A/clean | `clean` |
| 76 | `tests/test_package.py` | A/clean | `clean` |
| 77 | `tests/test_pair_verifier.py` | A/clean | `clean` |
| 78 | `tests/test_paired_runtime_cache.py` | A/clean | `clean` |
| 79 | `tests/test_precision.py` | A/clean | `clean` |
| 80 | `tests/test_prepare_v6_next.py` | A/clean | `clean` |
| 81 | `tests/test_protected_access.py` | A/clean | `clean` |
| 82 | `tests/test_protocol.py` | A/clean | `clean` |
| 83 | `tests/test_qc.py` | A/clean | `clean` |
| 84 | `tests/test_qc_ablation_v6.py` | A/full | `full` |
| 85 | `tests/test_qc_completion_failure_trace_v6.py` | A/clean | `clean` |
| 86 | `tests/test_qc_forward_global_actor_v6.py` | A/clean | `clean` |
| 87 | `tests/test_qc_ordinary_v6.py` | D/amended/historical | `retained-qc_ordinary_v6` |
| 88 | `tests/test_qc_plaintext_rebuild_v6.py` | A/clean | `clean` |
| 89 | `tests/test_qc_preflight_completion_v6.py` | D/amended/historical | `retained-qc_preflight_completion_v6` |
| 90 | `tests/test_qc_preflight_diagnosis_v6.py` | A/clean | `clean` |
| 91 | `tests/test_qc_target_completion_v6.py` | D/amended/historical | `retained-qc_target_completion_v6` |
| 92 | `tests/test_qc_train_transport_v6.py` | A/clean | `clean` |
| 93 | `tests/test_qc_transport_feasibility_v6.py` | A/clean | `clean` |
| 94 | `tests/test_quantized_encoder.py` | A/full | `full` |
| 95 | `tests/test_ragtruth.py` | A/clean | `clean` |
| 96 | `tests/test_ranker.py` | A/clean | `clean` |
| 97 | `tests/test_regression_summary.py` | A/clean | `clean` |
| 98 | `tests/test_report.py` | A/clean | `clean` |
| 99 | `tests/test_review_gold_v6.py` | A/clean | `clean` |
| 100 | `tests/test_ru_clause_gen_v19.py` | A/clean | `clean` |
| 101 | `tests/test_runtime_exact_reuse.py` | A/clean | `clean` |
| 102 | `tests/test_runtime_provenance.py` | A/clean | `clean` |
| 103 | `tests/test_runtime_repair_ci.py` | A/clean | `clean` |
| 104 | `tests/test_selective_recall_ci.py` | A/clean | `clean` |
| 105 | `tests/test_selective_refinement.py` | A/clean | `clean` |
| 106 | `tests/test_semantic_acceptance.py` | B/semantic | `semantic` |
| 107 | `tests/test_semantic_dev_fixture.py` | A/clean | `clean` |
| 108 | `tests/test_session_v5_control.py` | A/clean | `clean` |
| 109 | `tests/test_snap.py` | A/clean | `clean` |
| 110 | `tests/test_span_confidence.py` | A/clean | `clean` |
| 111 | `tests/test_span_coordinates.py` | A/clean | `clean` |
| 112 | `tests/test_span_detector.py` | A/full | `full` |
| 113 | `tests/test_span_sampler.py` | A/clean | `clean` |
| 114 | `tests/test_split.py` | A/clean | `clean` |
| 115 | `tests/test_splits.py` | A/clean | `clean` |
| 116 | `tests/test_stage1_modern_encoder.py` | D/amended/historical | `retained-stage1_modern_encoder` |
| 117 | `tests/test_stage1_report.py` | A/clean | `clean` |
| 118 | `tests/test_stage1_tradeoff.py` | A/full | `full` |
| 119 | `tests/test_stage_train.py` | A/full | `full` |
| 120 | `tests/test_token_ranges.py` | A/clean | `clean` |
| 121 | `tests/test_training_evidence.py` | A/clean | `clean` |
| 122 | `tests/test_training_registry.py` | A/full | `full` |
| 123 | `tests/test_translation_bundle_v6.py` | A/clean | `clean` |
| 124 | `tests/test_types.py` | A/clean | `clean` |
| 125 | `tests/test_unit_data_guard.py` | A/clean | `clean` |
| 126 | `tests/test_v26_runtime.py` | A/clean | `clean` |
| 127 | `tests/test_v6_next_experiment_receipt.py` | A/clean | `clean` |
| 128 | `tests/test_v6_next_learning.py` | A/full | `full` |
| 129 | `tests/test_v6_next_noise_receipt.py` | A/clean | `clean` |
| 130 | `tests/test_v6_oof_receipts.py` | A/clean | `clean` |
| 131 | `tests/test_v7_budget_selection.py` | A/full | `full` |
| 132 | `tests/test_v7_checkpoint.py` | B/modern | `v7-training-current` |
| 133 | `tests/test_v7_clause_decoding.py` | A/clean | `clean` |
| 134 | `tests/test_v7_common_artifacts.py` | A/clean | `clean` |
| 135 | `tests/test_v7_common_collect.py` | A/full | `full` |
| 136 | `tests/test_v7_common_fit.py` | B/modern | `v7-modern-current` |
| 137 | `tests/test_v7_common_schedule.py` | A/full | `full` |
| 138 | `tests/test_v7_decoding.py` | A/clean | `clean` |
| 139 | `tests/test_v7_diagnostics.py` | A/full | `full` |
| 140 | `tests/test_v7_engineering_pilot.py` | C/sealed-historical | `retained-v7_engineering_pilot` |
| 141 | `tests/test_v7_engineering_pilot_002.py` | C/sealed-historical | `retained-v7_engineering_pilot_002` |
| 142 | `tests/test_v7_fit_engine.py` | B/modern | `v7-wave2-current` |
| 143 | `tests/test_v7_goldstyle_histogram.py` | A/clean | `clean` |
| 144 | `tests/test_v7_inputs.py` | A/clean | `clean` |
| 145 | `tests/test_v7_integrity.py` | C/sealed-historical | `v7-integrity-historical` |
| 146 | `tests/test_v7_learning.py` | B/modern | `v7-wave2-current` |
| 147 | `tests/test_v7_learning_recipes.py` | A/clean | `clean` |
| 148 | `tests/test_v7_legal_distortions.py` | A/clean | `clean` |
| 149 | `tests/test_v7_legal_prepare.py` | D/amended/historical | `v7-sealed-historical` |
| 150 | `tests/test_v7_legal_python_archive.py` | A/clean | `clean` |
| 151 | `tests/test_v7_legal_source_policy.py` | A/clean | `clean` |
| 152 | `tests/test_v7_legal_transport.py` | A/clean | `clean` |
| 153 | `tests/test_v7_multiview_stacking.py` | A/full | `full` |
| 154 | `tests/test_v7_next_product_sweep.py` | D/amended/historical | `v7-sealed-historical` |
| 155 | `tests/test_v7_parallel_product_results.py` | A/clean | `clean` |
| 156 | `tests/test_v7_parallel_product_sweep.py` | D/amended/historical | `v7-sealed-historical` |
| 157 | `tests/test_v7_preparation.py` | D/amended/historical | `retained-v7_preparation` |
| 158 | `tests/test_v7_product_sweep.py` | A/clean | `clean` |
| 159 | `tests/test_v7_runtime_continuation.py` | B/modern | `v7-wave2-current` |
| 160 | `tests/test_v7_selection_repair.py` | A/full | `full` |
| 161 | `tests/test_v7_self_input_qc.py` | A/clean | `clean` |
| 162 | `tests/test_v7_self_score_qc.py` | A/clean | `clean` |
| 163 | `tests/test_v7_span_mechanism_diagnostic.py` | A/clean | `clean` |
| 164 | `tests/test_v7_stacking.py` | B/modern | `v7-wave2-current` |
| 165 | `tests/test_v7_streaming_mil.py` | B/modern | `v7-training-current` |
| 166 | `tests/test_v7_synthetic.py` | A/clean | `clean` |
| 167 | `tests/test_v7_token_labels.py` | A/clean | `clean` |
| 168 | `tests/test_v7_token_model.py` | B/modern | `v7-modern-current` |
| 169 | `tests/test_v7_train_inputs.py` | A/clean | `clean` |
| 170 | `tests/test_v7_training_infrastructure.py` | C/sealed-historical | `v7-training-historical` |
| 171 | `tests/test_v7_wave2.py` | A/full | `full` |
| 172 | `tests/test_v7_wave2_handoff_diagnostic.py` | A/clean | `clean` |
| 173 | `tests/test_v7_wave2_recovery.py` | A/clean | `clean` |
| 174 | `tests/test_v7_wave5.py` | D/amended/historical | `v7-sealed-historical` |
| 175 | `tests/test_v7_wave5_augmentation.py` | A/clean | `clean` |
| 176 | `tests/test_v7_wave5_boundary.py` | B/modern | `v7-modern-current` |
| 177 | `tests/test_v7_wave5_close.py` | D/amended/historical | `v7-sealed-historical` |
| 178 | `tests/test_v7_wave5_finish.py` | D/amended/historical | `v7-sealed-historical` |
| 179 | `tests/test_v7_wave5_fit.py` | B/modern | `v7-modern-current` |
| 180 | `tests/test_v7_wave5_last_close.py` | D/amended/historical | `v7-sealed-historical` |
| 181 | `tests/test_v7_wave5_last_close_bootstrap.py` | A/clean | `clean` |
| 182 | `tests/test_v7_wave5_mechanical_close.py` | D/amended/historical | `v7-sealed-historical` |
| 183 | `tests/test_v7_wave6_archive_diagnostic.py` | A/clean | `clean` |
| 184 | `tests/test_v7_wave6_common.py` | D/amended/historical | `v7-sealed-historical` |
| 185 | `tests/test_v7_wave6_diagnostics.py` | A/clean | `clean` |
| 186 | `tests/test_v7_wave6_finish.py` | D/amended/historical | `v7-sealed-historical` |
| 187 | `tests/test_v7_wave6_legal_metadata.py` | A/clean | `clean` |
| 188 | `tests/test_v7_wave6_readonly_trace.py` | A/clean | `clean` |
| 189 | `tests/test_v7_wave6_recovery.py` | D/amended/historical | `v7-sealed-historical` |
| 190 | `tests/test_v7_wave6_self_training.py` | A/full | `full` |
| 191 | `tests/test_v7_wave7_error_navigation.py` | D/amended/historical | `v7-sealed-historical` |
| 192 | `tests/test_v7_wave7_error_results.py` | D/amended/historical | `v7-sealed-historical` |
| 193 | `tests/test_v7_wave7_input_repairs.py` | A/full | `full` |
| 194 | `tests/test_v7_wave7_legal_resources.py` | A/clean | `clean` |
| 195 | `tests/test_v7_wave7_selection.py` | D/amended/historical | `v7-sealed-historical` |
| 196 | `tests/test_v7_wave7_selection_continue.py` | D/amended/historical | `v7-sealed-historical` |
| 197 | `tests/test_v7_wave7_selection_integration.py` | A/full | `full` |
| 198 | `tests/test_v7_wave8_fixed_policy_gate.py` | D/amended/historical | `v7-sealed-historical` |
| 199 | `tests/test_v7_window_scope.py` | D/amended/historical | `retained-v7_window_scope` |
| 200 | `tests/test_v7_windows.py` | A/full | `full` |
| 201 | `tests/test_weights.py` | A/clean | `clean` |
| 202 | `tests/test_windows_passport.py` | A/clean | `clean` |

Дополнительные files: `tests/test_ci_policy.py`, `tests/test_metrics_governance.py`; оба current clean/full owners.

## 5. Git восстановление и безопасность Push2

[Machine-check](p0b-go4-evidence/git-recovery-verification.json): локальныйHEAD, origin tracking и опубликованный branch ref перед commit — именно`d7726c0c3b3ffc5f9396a11c7f06108e5467c199`, не первоначальная sandbox-note базаb3b97f4. Все157 восстановленных файлов существуют с точными origin blob bytes. Все13обычных backup записей совпали с original manifest SHA; отдельно verified retired workflow+3supplemental backups. Реальные backup/out/temp trees вcommit не включаются.

Commit должен иметь единственного непосредственного parentd772; post-staging scope/deletion и post-commit parent/fast-forward guards выполняются перед push. Только текущая ветка `arena/a09b0669-smarty-chumkov`, без force, merge/release/tag. На момент этого pre-push документа использован1/3 push; Push2 ещё не выдан за выполненный.

## 6. Plan census, metrics и неизменные границы

**61plans /58mapped /83maps**; все plan bytes неизменны. Текущие46drift-plans/144map-path/141unique-plan-path/55paths; исходныйd772 scan36/126/125/55. Ровно18новых map-path occurrences толькоfinal test_v7_wave2; научныеpins/receipts не repin. [Полный inventory](p0b-go4-evidence/plan-pin-inventory.json).

Integrity exact2, training exact3 иV6exact3 contracts сохранены, не объединены. Integrity1683 иtraining291680 — разные tested sources; V6checkpoint/train_inputs не добавлены вV6 allowlist.

`metrics=quality-open`, `benchmarks=speed-open`: production gates не ослаблены. Schedule удалён, protected quality/data-freeze требуют настоящий manual event+nonempty reason. Provenance/access/acceptance/targets retained, genuine manual evaluate→workflow_call поддержан. Automatic development paths —122 literal paths из actual import/input closure; docs/tests/V7 research не открываютVAL.

Новые research fits/optimizer updates/encoder-generator-teacher inference/search/replay=0; новыеV6 authored refits=0; manualVAL/test301/held351=0; dispatch/release/merge/tag/watchers/collectors/successors=0. Authored toy optimizer-update count=null, не0. Не заявляется literal0 corpus-byte reads: source-pin SHA256 scan не является semantic corpus evaluation.

Primary SpanF1/FPR, M1–M20, production runtime/config/weights/MLpins/evaluator, historical requirements/plans/receipts не менялись. P1 EVIDENCE-BLOCKED / NO NEW FIT AUTHORIZED; lineage=null иspeed0.0608849900s>0.025s остаются. ReusedVAL150 не independent held acceptance. A/C-only saved-score diagnostic не запускался.

## 7. Actions — ещё не результат этого local документа

После разрешённого fast-forward Push2 будут отдельно указаны actual newHEAD/parent, PR run URLs,3.10/3.11 matrix JUnits, остальные jobs и protected quality/speed debts. Sealed74 останется historical row, не новым executed total. Никакого нового dispatch или автоматической scientific continuation.


## Дополнительная машинная проверка перед commit

[12 per-file sole-new-pin-cause proofs](p0b-go4-evidence/twelve-file-sole-new-pin-cause.json): **291 actual historical cases в12 whole files**, все0F/E/S, как часть381-case replay. Для каждого файла опубликованы реальные node IDs, полный current Python import map, exact d772 identity либо current243 owner, unchanged common context/corpus guards/requirements и дополнительный относительноd772 plan-map drift ровно `tests/test_v7_wave2.py`. Negative current precollection refusal не считается per-file pytest execution.

[Переходы исходных202](p0b-go4-evidence/ownership-transitions.json): GO2 `A169/B11/C6/D15/E1` → GO4 `A157/B12/C6/D27`: A12→D — разрешённая final test-only pin supersession; A1→B — реальная transitive Torch2.6 MIL API; E1→A — исправленная DAG assertion и ровно один новый refusal test. Sealed numerical owner C→C, но исполняемый тип теперь sealed-evidence, не pytest. Дополнительные policy files=2.

[Final bundle review](p0b-go4-evidence/final-bundle-review.json): historical wave2 job проверен отдельно — именно source1587, unchanged stage1-modern dependencies, whole14/242, без inherited wave7 plugin/16-file sealed command. YAML3.10/3.11×clean/full и синтаксис всех shell steps проверены; protected metrics schedule отсутствует,122literal paths совпадают с actual closure.

Git whitespace review: code/policy/registry и остальные reports проходят `diff --check`; два byte-exact raw237PASS/5FAIL output files (`wave2-first-compiler-guard.txt/.xml`) сохранены с исходными pytest trailing spaces. Оба проверены `cmp` с original captured GO3 outputs; это не ослабление test/CI gates и не нормализация отрицательной evidence.
