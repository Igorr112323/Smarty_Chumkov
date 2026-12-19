# P0B-GO-3: E-01 закрыт; Push2 остаётся заблокирован

**Статус: STOP до нового ограниченного решения по V6 и зелёной полной локальной проверке. Commit/push/dispatch не выполнялись.**

## 1. Что сделано и что НЕ объявляется готовым

- В `tests/test_v7_wave2.py` изменена только ожидаемая зависимость `shared_2.needs` в сравнении полного списка. Другие исторические V7-тесты, DAG, tools, планы и receipts не изменены.
- Текущий полный 14-файловый authored wave2 gate: **242/0/0/0** (PASS/FAIL/ERROR/SKIP) с реальным JUnit. Это новая локальная квалификация изменённого теста, **не** переименование исторических 242.
- Добавлены explicit whole-file registry/pre-collection selector, corpus-free diagnostics/count validators, отдельные current/historical jobs внутри `ci.yml`, разделение production4.44.2 и Modern4.53.3, metrics governance. Это непушенный рабочий patch, не обещание зелёного Actions run.
- Существующая provenance-first последовательность quality сохранена. Quality/data-freeze требуют настоящего ручного события и непустого reason; genuine manual `evaluate.yml -> workflow_call` не сломан. Schedule удалён, PR и push-main ограничены фактическим production/development closure.
- **V6 historical job не green.** Его unchanged authored refit fixture требует подлинный manual CI context. Нельзя превратить локальный/PR запуск в manual подменой `GITHUB_*`, обходом guard, skip или дополнительной правкой теста.
- Python3.10×clean/full здесь не квалифицированы. Конфигурация всех четырёх matrix cells сохранена; четыре PASS не заявляются.

## 2. Историческая и текущая wave2-квалификация — разные

| Роль | Source Git SHA | Факт / граница |
|---|---|---|
| [47875005039](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47875005039) | `1587a233253b034291441882539b5f770e825c2a` | historical authored242/0/0/0, до finish amendment |
| [47875391772](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47875391772) | `1587a233253b034291441882539b5f770e825c2a` | second historical242/0/0/0 по curator qualification; API подтверждает source/run/job, не новый JUnit |
| [47914936641](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47914936641) | `00f85a15f3a0f6a748fbf8400472835045669c65` | finish_existing: sections2/3 SUCCESS; **whole run FAILURE**, отдельный outer1; authored gate skipped |
| [48223495408](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/48223495408) | `fefd6870fada3910ea9ada4d364f79b7f664fc3d` | terminal missing-fold completion SUCCESS attempt1; не текущий code-gate |
| local current14 files | Git SHA=null; dirty tree на базе `d7726c0c3b3ffc5f9396a11c7f06108e5467c199` | **242/0/0/0**, [actual JUnit](p0b-evidence/wave2-current.xml), [selection/hashes](p0b-evidence/wave2-current-selection.json) |

`shared_0..3.needs` сравнивается целиком:

```json
["wave2_code_tests", ["wave2_code_tests", "shared_0", "style_preflight"], ["shared_1", "style_preflight"], "shared_2"]
```

| Файл | SHA-256 |
|---|---|
| unchanged workflow `v7-wave2.yml` | `31084b140a4577260ca6293e1cff94938c770f0cd5aef6b736b0b5fe175b75e5` |
| unchanged tool `v7_wave2.py` | `fb096fa6e8b7fa70cbfcc29a51fbc4244cf761b4cab740b10c0f1358975e9c27` |
| historical test | `77613d5e6f79ba406ac91140c52d11cdea8b7e8a82a529e26ae9af6a0da7eecf` |
| current authorized test | `9c519d2a761d0b5981aa69884106661db2492adf1cc0f9a578633cc671fc6518` |

Все14 prepatch test files совпадали с1587a233; после amendment отличается только разрешённый test_v7_wave2. Первые237pass/5fail в новом локальном env были compiler-child/corpus-guard конфликтом; guard сохранён, compiler threads=1 даёт полный242PASS. [Первый actual JUnit](p0b-evidence/wave2-first-compiler-guard.xml).

## 3. Блокер интеграции — не product DAG regression

| ID | Exact source / команда | Actual | First cause / разрешённое действие |
|---|---|---|
| V6-authentic-manual-context | `e49ccc244afaa1634d7d8bd66f9b88228e1041e3`; whole `tests/test_final_numeric_v6.py tests/test_final_campaign_v6.py` | **100PASS,1FAIL,0ERROR,0SKIP** | `test_true_independent_subprocess_exact_refit_uses_only_authored_numeric_matrix` → `exact_fit()` → `require_numeric_ci()` требует GITHUB_ACTIONS=true + настоящий workflow_dispatch + attempt1 + registered branch. На PR такое неизменённое условие не выполняется. |

[Неизменённый тест](../../tests/test_final_numeric_v6.py) и scientific guard не редактировались. [Лог first-cause](p0b-evidence/v6-historical-blocked.txt), [полный JUnit101](p0b-evidence/v6-historical-blocked.xml). Нет xfail/skip/deselect, подмены event/SHA/run/attempt, source-overlay или fake PASS.

Нужно отдельное решение куратора о совместимости manual-only V6 fixture с обязательным PR CI. Ни обход guard, ни изменение исторического теста, ни удаление job этим отчётом не предлагаются как уже разрешённые действия. Пока этот конфликт не решён, Push2 не разрешён. Это известный hard blocker, **не заявление, что будущий CI проверен и других проблем быть не может**.

## 4. Реальные локальные результаты

Все результаты ниже: Python3.11.2; JUnit измерен, а не задан константой. Source/trigger разделены. У локальных current runs Git source и Actions URL=null; base SHA и hashes есть в selection/execution.

| Scope | Source | PASS | FAIL | ERROR | SKIP | JUnit |
|---|---|---:|---:|---:|---:|---|
| clean-py311 | current dirty tree / GitSHA=null | 1839 | 0 | 0 | 0 | [actual](p0b-evidence/clean-py311.xml) |
| full-py311 | current dirty tree / GitSHA=null | 2295 | 0 | 0 | 0 | [actual](p0b-evidence/full-py311.xml) |
| wave2-current | current dirty tree / GitSHA=null | 242 | 0 | 0 | 0 | [actual](p0b-evidence/wave2-current.xml) |
| training-current | current dirty tree / GitSHA=null | 167 | 0 | 0 | 0 | [actual](p0b-evidence/training-current.xml) |
| modern-current | current dirty tree / GitSHA=null | 39 | 0 | 0 | 0 | [actual](p0b-evidence/modern-current.xml) |
| training-historical | `291680ae315fb29f543cea355d400c7641f329bf` | 180 | 0 | 0 | 0 | [actual](p0b-evidence/training-historical.xml) |
| integrity-historical | `1683d263c3d57172a9ce45976353242eb078b3d5` | 53 | 0 | 0 | 0 | [actual](p0b-evidence/integrity-historical.xml) |
| v7-sealed-historical | `d7726c0c3b3ffc5f9396a11c7f06108e5467c199` | 381 | 0 | 0 | 0 | [actual](p0b-evidence/v7-sealed-historical.xml) |
| v6-historical-blocked | `e49ccc244afaa1634d7d8bd66f9b88228e1041e3` | 100 | 1 | 0 | 0 | [actual](p0b-evidence/v6-historical-blocked.xml) |

Governance/evidence/provenance checks: **201PASS**, [JUnit](p0b-evidence/governance-current.xml). Training controller — целый отдельный файл13 случаев `1+7+1+3+1`; **167+13=180**, current167 включает ModernBERT streaming. Historical53 и180 не подменяют current167.

После broad reruns registry дополнен retained command/env metadata, затем исправлена metrics routing. Governance201 проверяет окончательную governance-логику; остальные результаты не названы полным повторным прогоном последнего дерева. Совпадение registry/harness/selected-test hashes отражено для каждого запуска в JSON.

Локальные PyPI Torch wheels — CUDA variants2.2.2+cu121 /2.6.0+cu124, а не original runner +cpu; numerical version pins и historical requirements не изменены. Wheel RECORD identity неизвестна=null. Не заявляется битовая идентичность историческому runner image. Сбой одного повторного прогона из-за заполнения диска сохранён как infrastructure diagnostic; неполные результаты не использованы, полный прогон повторён после удаления только disposable authored temp/build scratch.

## 5. Ownership всех202, без тихих исключений

Сохранённая сводка завершённого GO-2: A169(clean130/full39),B11,C6,D15,E1. Новый registry не меняет этот прошлый результат задним числом. GO-3: **A157(clean123/full34),B12,C6,D27,E0; unclassified0**, плюс2 новых clean governance files.

- E1→A: точная wave2 assertion и полный текущий242PASS.
- A12→D: неизменяемые source-pin проверки продолжают ожидать старые bytes test_v7_wave2. Их полные файлы проверены в отдельном `d772` checkout вместе с4 уже historical files:16files/381PASS. Не было подстановки исторического теста в PR-tree и repin планов.
- A1→B: checkpoint требует transitive Torch2.6 MIL API (`torch.is_autocast_enabled("cpu")`); весь файл непосредственно выполняется current167, а не маскируется production dependency upgrade.
- Семантические32 и browser suite остались собственными product/specialized whole-file owners. Product→research relabel нет.
- Все13 retained owners сопоставлены с конкретными successful job ID и successful step из saved API metadata;11 имеют explicit whole-file argv,2 — исторический global command с несвязанным semantic exclusion (не новая команда selector). Test bytes и recursive declared environments идентичны; старый contract40 whole-job1172 с4SKIP не назван zero-skip current PASS. Оригинальный durable GO-2 bundle отсутствует: его hashes здесь null; новая сводка не выдаётся за тот оригинал.

[Машинный реестр](../../data/ci_test_ownership.json), [полная evidence таблица](p0b-evidence/test-ownership-202.json). A — current ordinary; B — actual specialized; C — exact sealed history; D — explicit amendment/historical source. **Ownership unresolved0 не означает green CI integration**.

| № | Исходный test file | Class / env | Primary whole-file owner |
|---:|---|---|---|
| 1 | `tests/test_api.py` | A / clean | `clean` |
| 2 | `tests/test_assertions.py` | A / clean | `clean` |
| 3 | `tests/test_auto_label_qc_plan_v6.py` | D / amended/historical | `retained-auto_label_qc_plan_v6` |
| 4 | `tests/test_auto_v6_evidence.py` | A / clean | `clean` |
| 5 | `tests/test_auxiliary_adapters_v6.py` | A / clean | `clean` |
| 6 | `tests/test_auxiliary_census_v6.py` | A / clean | `clean` |
| 7 | `tests/test_auxiliary_experiment_v6.py` | A / clean | `clean` |
| 8 | `tests/test_auxiliary_qc_v6.py` | A / clean | `clean` |
| 9 | `tests/test_auxiliary_registry_v6.py` | A / clean | `clean` |
| 10 | `tests/test_bootstrap_v6.py` | A / full | `full` |
| 11 | `tests/test_calibration.py` | A / clean | `clean` |
| 12 | `tests/test_campaign_augmentation.py` | A / clean | `clean` |
| 13 | `tests/test_candidates.py` | A / clean | `clean` |
| 14 | `tests/test_checkout_resources.py` | A / clean | `clean` |
| 15 | `tests/test_ci_evidence.py` | A / clean | `clean` |
| 16 | `tests/test_cli.py` | A / clean | `clean` |
| 17 | `tests/test_compiled_encoder.py` | A / clean | `clean` |
| 18 | `tests/test_contract40_completion_v6.py` | D / amended/historical | `retained-contract40_completion_v6` |
| 19 | `tests/test_contract40_existing_audit_v6.py` | D / amended/historical | `retained-contract40_existing_audit_v6` |
| 20 | `tests/test_contract40_reporting_v6.py` | D / amended/historical | `retained-contract40_reporting_v6` |
| 21 | `tests/test_contract40_v6.py` | D / amended/historical | `retained-contract40_v6` |
| 22 | `tests/test_contract_share.py` | A / clean | `clean` |
| 23 | `tests/test_convert_rufacts.py` | A / clean | `clean` |
| 24 | `tests/test_coordinate_signatures_v6.py` | A / clean | `clean` |
| 25 | `tests/test_data_freeze.py` | A / clean | `clean` |
| 26 | `tests/test_decode.py` | A / clean | `clean` |
| 27 | `tests/test_detector.py` | A / clean | `clean` |
| 28 | `tests/test_detector_boundaries.py` | A / clean | `clean` |
| 29 | `tests/test_detector_candidates.py` | A / clean | `clean` |
| 30 | `tests/test_detector_gate_sweep.py` | A / full | `full` |
| 31 | `tests/test_detector_thresholds.py` | A / clean | `clean` |
| 32 | `tests/test_encoder_adapter.py` | A / full | `full` |
| 33 | `tests/test_encoder_swap_training.py` | A / clean | `clean` |
| 34 | `tests/test_encoder_training.py` | A / full | `full` |
| 35 | `tests/test_engine_speed.py` | A / clean | `clean` |
| 36 | `tests/test_ensemble.py` | A / clean | `clean` |
| 37 | `tests/test_entity_support.py` | A / clean | `clean` |
| 38 | `tests/test_evaluate.py` | A / clean | `clean` |
| 39 | `tests/test_exact_runtime_accelerators.py` | A / full | `full` |
| 40 | `tests/test_exe_metadata.py` | A / clean | `clean` |
| 41 | `tests/test_fast_features.py` | A / full | `full` |
| 42 | `tests/test_final_campaign_v6.py` | C / sealed-historical | `v6-historical` |
| 43 | `tests/test_final_numeric_v6.py` | C / sealed-historical | `v6-historical` |
| 44 | `tests/test_fnfp_campaign.py` | A / clean | `clean` |
| 45 | `tests/test_fresh_ranker.py` | A / full | `full` |
| 46 | `tests/test_human_handback_observability_v6.py` | A / clean | `clean` |
| 47 | `tests/test_label_qc_auto_v6.py` | A / clean | `clean` |
| 48 | `tests/test_levers_learning_v6.py` | A / full | `full` |
| 49 | `tests/test_levers_preparation_v6.py` | A / clean | `clean` |
| 50 | `tests/test_levers_receipt_v6.py` | A / clean | `clean` |
| 51 | `tests/test_levers_registry_v6.py` | A / clean | `clean` |
| 52 | `tests/test_levers_runtime_v6.py` | A / full | `full` |
| 53 | `tests/test_lexfeat.py` | A / full | `full` |
| 54 | `tests/test_locate.py` | A / clean | `clean` |
| 55 | `tests/test_logic_support.py` | A / clean | `clean` |
| 56 | `tests/test_lt.py` | A / full | `full` |
| 57 | `tests/test_model_dashboard.py` | A / clean | `clean` |
| 58 | `tests/test_model_evaluation_guard.py` | A / clean | `clean` |
| 59 | `tests/test_model_features.py` | A / full | `full` |
| 60 | `tests/test_model_head_binding.py` | A / full | `full` |
| 61 | `tests/test_model_runtime_cache.py` | A / clean | `clean` |
| 62 | `tests/test_model_score.py` | A / full | `full` |
| 63 | `tests/test_model_token_semantics.py` | A / full | `full` |
| 64 | `tests/test_module.py` | A / clean | `clean` |
| 65 | `tests/test_multierror_selection.py` | A / clean | `clean` |
| 66 | `tests/test_multispan.py` | A / clean | `clean` |
| 67 | `tests/test_negative_results_dossier.py` | A / clean | `clean` |
| 68 | `tests/test_new_human_transport_v6.py` | A / clean | `clean` |
| 69 | `tests/test_new_human_v6.py` | A / clean | `clean` |
| 70 | `tests/test_new_human_v6_browser.py` | B / browser | `annotation-browser` |
| 71 | `tests/test_new_human_v6_entrypoint.py` | A / clean | `clean` |
| 72 | `tests/test_new_human_v6_followup.py` | A / clean | `clean` |
| 73 | `tests/test_normalize_exact.py` | A / clean | `clean` |
| 74 | `tests/test_oof_v6.py` | A / full | `full` |
| 75 | `tests/test_operating_point.py` | A / clean | `clean` |
| 76 | `tests/test_package.py` | A / clean | `clean` |
| 77 | `tests/test_pair_verifier.py` | A / clean | `clean` |
| 78 | `tests/test_paired_runtime_cache.py` | A / clean | `clean` |
| 79 | `tests/test_precision.py` | A / clean | `clean` |
| 80 | `tests/test_prepare_v6_next.py` | A / clean | `clean` |
| 81 | `tests/test_protected_access.py` | A / clean | `clean` |
| 82 | `tests/test_protocol.py` | A / clean | `clean` |
| 83 | `tests/test_qc.py` | A / clean | `clean` |
| 84 | `tests/test_qc_ablation_v6.py` | A / full | `full` |
| 85 | `tests/test_qc_completion_failure_trace_v6.py` | A / clean | `clean` |
| 86 | `tests/test_qc_forward_global_actor_v6.py` | A / clean | `clean` |
| 87 | `tests/test_qc_ordinary_v6.py` | D / amended/historical | `retained-qc_ordinary_v6` |
| 88 | `tests/test_qc_plaintext_rebuild_v6.py` | A / clean | `clean` |
| 89 | `tests/test_qc_preflight_completion_v6.py` | D / amended/historical | `retained-qc_preflight_completion_v6` |
| 90 | `tests/test_qc_preflight_diagnosis_v6.py` | A / clean | `clean` |
| 91 | `tests/test_qc_target_completion_v6.py` | D / amended/historical | `retained-qc_target_completion_v6` |
| 92 | `tests/test_qc_train_transport_v6.py` | A / clean | `clean` |
| 93 | `tests/test_qc_transport_feasibility_v6.py` | A / clean | `clean` |
| 94 | `tests/test_quantized_encoder.py` | A / full | `full` |
| 95 | `tests/test_ragtruth.py` | A / clean | `clean` |
| 96 | `tests/test_ranker.py` | A / clean | `clean` |
| 97 | `tests/test_regression_summary.py` | A / clean | `clean` |
| 98 | `tests/test_report.py` | A / clean | `clean` |
| 99 | `tests/test_review_gold_v6.py` | A / clean | `clean` |
| 100 | `tests/test_ru_clause_gen_v19.py` | A / clean | `clean` |
| 101 | `tests/test_runtime_exact_reuse.py` | A / clean | `clean` |
| 102 | `tests/test_runtime_provenance.py` | A / clean | `clean` |
| 103 | `tests/test_runtime_repair_ci.py` | A / clean | `clean` |
| 104 | `tests/test_selective_recall_ci.py` | A / clean | `clean` |
| 105 | `tests/test_selective_refinement.py` | A / clean | `clean` |
| 106 | `tests/test_semantic_acceptance.py` | B / semantic | `semantic` |
| 107 | `tests/test_semantic_dev_fixture.py` | A / clean | `clean` |
| 108 | `tests/test_session_v5_control.py` | A / clean | `clean` |
| 109 | `tests/test_snap.py` | A / clean | `clean` |
| 110 | `tests/test_span_confidence.py` | A / clean | `clean` |
| 111 | `tests/test_span_coordinates.py` | A / clean | `clean` |
| 112 | `tests/test_span_detector.py` | A / full | `full` |
| 113 | `tests/test_span_sampler.py` | A / clean | `clean` |
| 114 | `tests/test_split.py` | A / clean | `clean` |
| 115 | `tests/test_splits.py` | A / clean | `clean` |
| 116 | `tests/test_stage1_modern_encoder.py` | D / amended/historical | `retained-stage1_modern_encoder` |
| 117 | `tests/test_stage1_report.py` | A / clean | `clean` |
| 118 | `tests/test_stage1_tradeoff.py` | A / full | `full` |
| 119 | `tests/test_stage_train.py` | A / full | `full` |
| 120 | `tests/test_token_ranges.py` | A / clean | `clean` |
| 121 | `tests/test_training_evidence.py` | A / clean | `clean` |
| 122 | `tests/test_training_registry.py` | A / full | `full` |
| 123 | `tests/test_translation_bundle_v6.py` | A / clean | `clean` |
| 124 | `tests/test_types.py` | A / clean | `clean` |
| 125 | `tests/test_unit_data_guard.py` | A / clean | `clean` |
| 126 | `tests/test_v26_runtime.py` | A / clean | `clean` |
| 127 | `tests/test_v6_next_experiment_receipt.py` | A / clean | `clean` |
| 128 | `tests/test_v6_next_learning.py` | A / full | `full` |
| 129 | `tests/test_v6_next_noise_receipt.py` | A / clean | `clean` |
| 130 | `tests/test_v6_oof_receipts.py` | A / clean | `clean` |
| 131 | `tests/test_v7_budget_selection.py` | A / full | `full` |
| 132 | `tests/test_v7_checkpoint.py` | B / modern | `v7-training-current` |
| 133 | `tests/test_v7_clause_decoding.py` | A / clean | `clean` |
| 134 | `tests/test_v7_common_artifacts.py` | A / clean | `clean` |
| 135 | `tests/test_v7_common_collect.py` | A / full | `full` |
| 136 | `tests/test_v7_common_fit.py` | B / modern | `v7-modern-current` |
| 137 | `tests/test_v7_common_schedule.py` | A / full | `full` |
| 138 | `tests/test_v7_decoding.py` | A / clean | `clean` |
| 139 | `tests/test_v7_diagnostics.py` | A / full | `full` |
| 140 | `tests/test_v7_engineering_pilot.py` | C / sealed-historical | `retained-v7_engineering_pilot` |
| 141 | `tests/test_v7_engineering_pilot_002.py` | C / sealed-historical | `retained-v7_engineering_pilot_002` |
| 142 | `tests/test_v7_fit_engine.py` | B / modern | `v7-wave2-current` |
| 143 | `tests/test_v7_goldstyle_histogram.py` | A / clean | `clean` |
| 144 | `tests/test_v7_inputs.py` | A / clean | `clean` |
| 145 | `tests/test_v7_integrity.py` | C / sealed-historical | `v7-integrity-historical` |
| 146 | `tests/test_v7_learning.py` | B / modern | `v7-wave2-current` |
| 147 | `tests/test_v7_learning_recipes.py` | A / clean | `clean` |
| 148 | `tests/test_v7_legal_distortions.py` | A / clean | `clean` |
| 149 | `tests/test_v7_legal_prepare.py` | D / amended/historical | `v7-sealed-historical` |
| 150 | `tests/test_v7_legal_python_archive.py` | A / clean | `clean` |
| 151 | `tests/test_v7_legal_source_policy.py` | A / clean | `clean` |
| 152 | `tests/test_v7_legal_transport.py` | A / clean | `clean` |
| 153 | `tests/test_v7_multiview_stacking.py` | A / full | `full` |
| 154 | `tests/test_v7_next_product_sweep.py` | D / amended/historical | `v7-sealed-historical` |
| 155 | `tests/test_v7_parallel_product_results.py` | A / clean | `clean` |
| 156 | `tests/test_v7_parallel_product_sweep.py` | D / amended/historical | `v7-sealed-historical` |
| 157 | `tests/test_v7_preparation.py` | D / amended/historical | `retained-v7_preparation` |
| 158 | `tests/test_v7_product_sweep.py` | A / clean | `clean` |
| 159 | `tests/test_v7_runtime_continuation.py` | B / modern | `v7-wave2-current` |
| 160 | `tests/test_v7_selection_repair.py` | A / full | `full` |
| 161 | `tests/test_v7_self_input_qc.py` | A / clean | `clean` |
| 162 | `tests/test_v7_self_score_qc.py` | A / clean | `clean` |
| 163 | `tests/test_v7_span_mechanism_diagnostic.py` | A / clean | `clean` |
| 164 | `tests/test_v7_stacking.py` | B / modern | `v7-wave2-current` |
| 165 | `tests/test_v7_streaming_mil.py` | B / modern | `v7-training-current` |
| 166 | `tests/test_v7_synthetic.py` | A / clean | `clean` |
| 167 | `tests/test_v7_token_labels.py` | A / clean | `clean` |
| 168 | `tests/test_v7_token_model.py` | B / modern | `v7-modern-current` |
| 169 | `tests/test_v7_train_inputs.py` | A / clean | `clean` |
| 170 | `tests/test_v7_training_infrastructure.py` | C / sealed-historical | `v7-training-historical` |
| 171 | `tests/test_v7_wave2.py` | A / full | `full` |
| 172 | `tests/test_v7_wave2_handoff_diagnostic.py` | A / clean | `clean` |
| 173 | `tests/test_v7_wave2_recovery.py` | A / clean | `clean` |
| 174 | `tests/test_v7_wave5.py` | D / amended/historical | `v7-sealed-historical` |
| 175 | `tests/test_v7_wave5_augmentation.py` | A / clean | `clean` |
| 176 | `tests/test_v7_wave5_boundary.py` | B / modern | `v7-modern-current` |
| 177 | `tests/test_v7_wave5_close.py` | D / amended/historical | `v7-sealed-historical` |
| 178 | `tests/test_v7_wave5_finish.py` | D / amended/historical | `v7-sealed-historical` |
| 179 | `tests/test_v7_wave5_fit.py` | B / modern | `v7-modern-current` |
| 180 | `tests/test_v7_wave5_last_close.py` | D / amended/historical | `v7-sealed-historical` |
| 181 | `tests/test_v7_wave5_last_close_bootstrap.py` | A / clean | `clean` |
| 182 | `tests/test_v7_wave5_mechanical_close.py` | D / amended/historical | `v7-sealed-historical` |
| 183 | `tests/test_v7_wave6_archive_diagnostic.py` | A / clean | `clean` |
| 184 | `tests/test_v7_wave6_common.py` | D / amended/historical | `v7-sealed-historical` |
| 185 | `tests/test_v7_wave6_diagnostics.py` | A / clean | `clean` |
| 186 | `tests/test_v7_wave6_finish.py` | D / amended/historical | `v7-sealed-historical` |
| 187 | `tests/test_v7_wave6_legal_metadata.py` | A / clean | `clean` |
| 188 | `tests/test_v7_wave6_readonly_trace.py` | A / clean | `clean` |
| 189 | `tests/test_v7_wave6_recovery.py` | D / amended/historical | `v7-sealed-historical` |
| 190 | `tests/test_v7_wave6_self_training.py` | A / full | `full` |
| 191 | `tests/test_v7_wave7_error_navigation.py` | D / amended/historical | `v7-sealed-historical` |
| 192 | `tests/test_v7_wave7_error_results.py` | D / amended/historical | `v7-sealed-historical` |
| 193 | `tests/test_v7_wave7_input_repairs.py` | A / full | `full` |
| 194 | `tests/test_v7_wave7_legal_resources.py` | A / clean | `clean` |
| 195 | `tests/test_v7_wave7_selection.py` | D / amended/historical | `v7-sealed-historical` |
| 196 | `tests/test_v7_wave7_selection_continue.py` | D / amended/historical | `v7-sealed-historical` |
| 197 | `tests/test_v7_wave7_selection_integration.py` | A / full | `full` |
| 198 | `tests/test_v7_wave8_fixed_policy_gate.py` | D / amended/historical | `v7-sealed-historical` |
| 199 | `tests/test_v7_window_scope.py` | D / amended/historical | `retained-v7_window_scope` |
| 200 | `tests/test_v7_windows.py` | A / full | `full` |
| 201 | `tests/test_weights.py` | A / clean | `clean` |
| 202 | `tests/test_windows_passport.py` | A / clean | `clean` |

## 6. Полный plan scan и точные supersessions

Все61 научных plan files byte-identical baseline. Текущий полный source-map scan: **{'plans': 61, 'plans_with_maps': 58, 'maps': 83, 'drift_plans': 46, 'map_path_drift_occurrences': 144, 'unique_plan_path_drift_pairs': 141, 'distinct_drift_paths': 55}**. Исторический GO-2 счётчик36plans/126map-path/125plan-path/55paths сохранён отдельно; новая test-only drift не скрыта и не repin. [Все83maps](p0b-evidence/plan-pin-inventory.json).


Повторный baseline scan тем же алгоритмом даёт исходные36drift-plans/126map-path/125unique-plan-path/55paths. Разница с текущим деревом — ровно18 добавленных map-path occurrences только `tests/test_v7_wave2.py`; ни одной removed drift и ни одного нового научного source change. Все27D имеют отдельные dispositions с historical test hash, whole-file job/JUnit и ссылками на соответствующие changed-Python bindings. Source equality и static call locators отдельно помечены как не являющиеся новым измерением branch coverage. Полная evidence closure остаётся **false**.

- Integrity exact2: reused controller + protocol, source1683d263; local load_plan до deps/direct streaming+integrity pytest53. Не training controller.
- Training exact3: reused controller + checkpoint + train_inputs, source291680ae; same-process load_plan/install_io_guard/all SIX TEST_FILES180. Current PR five whole functional files167, без historical controller13, acceptance отсутствует, durable outputs вm.OUT.
- V6 exact3: protocol + отсутствующий active workflow с byte-exact retired archive + build_package; sourcee49ccc. Четвёртая drift запрещена. Новый context blocker — не четвёртая source drift.
- `.github/workflows/v6-final-campaign.yml` не восстановлен. Archive SHA256=`fa4d7e635bccea9c4cc113302eb4e15656b15666364f94990b96248b398090a4`.

## 7. Metrics governance и неизменённые scientific gates

- Schedule удалён. Quality/data-freeze только genuine manual event + explicit nonblank reason; до protected IO остаются original runtime provenance, freeze/access journal, acceptance и `--enforce-targets` gates. Manual reusable caller сохранён.
- PR и push-main используют **122 literal paths**:84 recursive production/development Python imports + production assets + actual approved inputs/requirements/lineage metadata, с объяснёнными read edges. Не blanket spanver/** /tools/** /data/**. [Closure](../../data/ci_metrics_inputs.json).
- Docs/tests/V7 research и protected raw data paths не могут вызвать automatic development/VAL run; dispatch-development и workflow_call сохранены. Работа в ветке не объявлена deployment наmain: merge не выполнялся.
- 0 новых research fits/optimizer updates/encoder-generator-teacher inference/search/replay; 0 manual VAL/test301/held351,0 quality/data-freeze dispatches,0 collectors/watchers/successors. Authored toy optimizer-update count неизвестен=null, не0.
- Primary SpanF1/FPR иM1–M20, production runtime/config/weights/pins/evaluator, historical plans/receipts и scientific gates не изменены. P1: EVIDENCE-BLOCKED / NO NEW FIT AUTHORIZED. Долги lineage=null и speed0.0608849900s>0.025s остаются; reused VAL150 не independent acceptance.

## 8. Evidence и push budget

- [Preflight/STOP](p0b-evidence/ownership-preflight.json), [actual local validation](p0b-evidence/local-validation.json), [source qualification](p0b-evidence/source-qualification.json).
- Read-only API reverified **35existing runs:32SUCCESS+3whole-runFAILURE**, с полной job pagination; successful steps внутриfailed runs не переименованы вoverall success. [Metadata](p0b-evidence/actions-metadata-verification.json). Нет новых Actions executions/dispatches от этой работы.
- Ветка `arena/a09b0669-smarty-chumkov`; опубликованный base/HEAD `d7726c0c3b3ffc5f9396a11c7f06108e5467c199`. Локальный Git был восстановлен к опубликованной базе после sandbox checkout mismatch; различавшиеся файлы сначала сохранены вignored backup, reset --hard/add -A не применялись.
- **Push budget: использован1/3; Push2 иPush3 не использованы.** Ни отдельного report-only push, ни commit, ни manual native/research dispatch, ни merge/release/tag не было.
- Не выполнены: Python3.10 clean/full, настоящий PR Actions запуск новых jobs, решение strict manual-context конфликта V6. Поэтому P0B не объявлен завершённым и Push2 не выполнен.
