# P28-FINISH — проверка истории репозитория

## P30 — уточнение семи числовых совпадений

Семь путей из P29 проверены точечно в [CI 50172906573](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50172906573), job 154725399463; checkout ограничен двумя скриптами и двумя документами. Вывод содержит только имена полей, число цифр в совпадении и метку, без самих значений. Все семь путей отнесены к идентификаторам: поле `*_ids` / `annotation_id` либо идентификатор SHA-256. Совпавшие 11-значные последовательности во всех случаях **продолжаются буквенно-цифровыми символами**, то есть это не самостоятельное значение строго из 11 цифр. SHA-256 здесь трактуется как хеш-идентификатор, а не телефон. Для `v6-next-prepare.json` найдены два поля. Ничего не удалялось.

| Путь | Поле | Цифр в совпадении | Метка |
|---|---|---:|---|
| `data/v7_learning_wave5_verification_receipt.json` | `payload_sha256` | 11 | идентификатор |
| `docs/reports/v6-next-evidence/v6-next-prepare.json` | `annotation_id` | 11 | идентификатор |
| `docs/reports/v6-next-evidence/v6-next-prepare.json` | `input_sha256` | 11 | идентификатор |
| `docs/reports/v6-oof-evidence/human-allocation-proposal.json` | `reserved_never_TRAIN_ids` | 11 | идентификатор |
| `docs/reports/v6-oof-evidence/v6-human-proposal.json` | `reserved_never_TRAIN_ids` | 11 | идентификатор |
| `docs/reports/v7-evidence/learning-wave2-005/first-train-updates-39.json` | `history_sha256` | 11 | идентификатор |
| `docs/reports/v7-evidence/learning-wave2-005/first-train-updates-40.json` | `history_sha256` | 11 | идентификатор |
| `docs/reports/v7-evidence/learning-wave3-complete/actual-durable-journals-all80-plus-reused20.json` | `history_sha256` | 11 | идентификатор |

[Машинная сводка без значений](p30-fields.json). Для двух документов проверены в CI точные семь путей, полные совпадения и маски: в [досье](stage1-handover-dossier.md) и [чек-листе](tz-checklist.md) попаданий нет. Это проверка именно данных P30, а не всеобъемлющая проверка персональных данных.

Первоначальный технический pass [50172711214](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50172711214) ошибочно присвоил числовому фрагменту SHA метку контакта и не распознал множественное `ids`, поскольку не учитывал продолжение значения. До записи итогов это исправлено: повторный разрешённый sparse CI установил контекст ID/SHA и признак продолжения. Подтверждённых контактов среди семи нет.

Ниже — сохранённые разделы P29/P28 с прежним статусом на момент выполнения; для этих семи путей действует результат P30 выше. Остальные ограничения denylist сохраняются.

## P29 — классификация 27 разрешённых путей

По санкции заказчика точечная обработка только контекста email/телефонных совпадений в CI [50163078978](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50163078978), job 154690991086. Классификация эвристическая, не устанавливает личность; значения не публикуются и в git не сохраняются. Возможно личное включает неоднозначные числовые совпадения, которые могут быть идентификаторами или числами. Из 28 исходных путей 27 просмотрены, `data/v6_ai250/blind-input.json` **исключён и не сканировался**; val-/held-/blind/payload также исключены. [Машинная сводка без масок](p29-classification.json). Ничего не удалялось; переписывания истории нет.

Первый CI [50162844319](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50162844319) отменён во время обычного checkout, до шага классификации: нет достоверного подтверждения, успел ли checkout материализовать запрещённые файлы. Повтор использовал sparse checkout только двух управляющих файлов; данные исключённых путей в рабочее дерево этим шагом не выгружались. Это ограничение не скрывается.

| Путь | Результат |
|---|---|
| `data/v6_ai250/blind-input.json` | исключено: denylist |
| `data/v7_learning_wave2_001_handoff_diagnostic_receipt.json` | служебное |
| `data/v7_learning_wave2_results.json` | код-false-positive |
| `data/v7_learning_wave5_verification_receipt.json` | возможно личное |
| `data/v7_preparation_registration_PR_scope_audit.json` | служебное |
| `docs/reports/p0b-go4-evidence/v6-core-run-metadata.json` | служебное |
| `docs/reports/p0b-go4-evidence/v6-numerical-run-metadata.json` | служебное |
| `docs/reports/v6-next-evidence/v6-next-prepare.json` | возможно личное |
| `docs/reports/v6-oof-evidence/human-allocation-proposal.json` | возможно личное |
| `docs/reports/v6-oof-evidence/v6-human-proposal.json` | возможно личное |
| `docs/reports/v6-qc-evidence/plaintext-authored-saved-JUnit-run.json` | служебное |
| `docs/reports/v7-evidence/learning-wave2-005/first-train-updates-39.json` | возможно личное |
| `docs/reports/v7-evidence/learning-wave2-005/first-train-updates-40.json` | возможно личное |
| `docs/reports/v7-evidence/learning-wave3-complete/actual-durable-journals-all80-plus-reused20.json` | возможно личное |
| `docs/reports/v7-evidence/learning-wave6-final/execution-start-receipt.json` | служебное |
| `docs/reports/v7-evidence/learning-wave6-final/terminal-authentication.json` | служебное |
| `docs/reports/v7-evidence/learning-wave6-recovery/actual-recovery-aggregates.json` | служебное |
| `docs/reports/v7-evidence/learning-wave6-recovery/new-legal-archive-diagnosis-authentication.json` | служебное |
| `docs/reports/v7-evidence/learning-wave6-recovery/readonly-diagnosis-authentication.json` | служебное |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/authentication.json` | служебное |
| `docs/reports/v7-evidence/wave7-error-navigation/authentication.json` | служебное |
| `docs/reports/v7-evidence/wave7-selection/fixture-continuation-start-receipt.json` | служебное |
| `docs/reports/v7-evidence/wave7-selection/fixture-continuation/authentication.json` | служебное |
| `docs/reports/v7-evidence/wave7-selection/parent-terminal/authentication.json` | служебное |
| `docs/reports/v7-evidence/wave7-selection/parent/authentication.json` | служебное |
| `docs/reports/v7-evidence/wave7-selection/start-receipt.json` | служебное |
| `docs/reports/v7-evidence/wave8-fixed-policy-gate/authentication.json` | служебное |
| `docs/reports/v7-evidence/wave8-fixed-policy-gate/start-receipt.json` | служебное |

Ниже — сохранённая история P28; формулировки о 28 неклассифицированных путях описывают состояние **до** P29 и не отменяют классификацию выше.

**Внутренний материал, не отправлять. Полной чистоты не подтверждаем.** `git log --all --patch --no-ext-diff --no-textconv` в текущем clone: анализ строк patch по сигнатурам приватных ключей, GitHub-токенов, AWS access ID, email и российских телефонных кандидатов; без сохранения значений совпадений. Проанализировано 620 коммитов с изменениями в выбранных путях, 2399766 строк; всего в доступных refs 662 коммита на момент запуска. Исключены Dataset/, artifacts/, out/, weights/, models/ и расширения jsonl/csv/tsv/parquet/bin/zip/gz. Поэтому это **не полный content scan всей истории**. Содержимое исключённых путей и ссылки, отсутствующие в данном clone, не квалифицированы. Commit author metadata не включена.

Результат: private key — 0, GitHub token — 0, AWS access ID — 0; email-кандидаты: 11 разных замаскированных значений в 157 путях; кандидаты телефонов: 4 разных замаскированных значений в 9 путях. Это совпадения по паттернам, а не подтверждённые секреты/персональные данные: среди них могут быть служебные адреса и случайные последовательности цифр. Значения не публикуются. Список путей ниже; цифра — число различных совпадений в соответствующем файле за историю, не число людей. Ключи по другим форматам, бинарные данные и иные персональные данные не исключены. История не переписывалась, никакие находки не удалялись.

## Важное ограничение доступа

В сканирование ошибочно попал исторический patch `data/v6_ai250/blind-input.json` (prediction-free AI250): его сырой текст прошёл через локальный процесс сканирования в памяти, хотя ранее действовало ограничение raw payload только в CI. Сам текст, совпавшие значения и ID не выводились и не сохранялись; в отчёт попало только имя пути и счётчик. По проектной документации AI250 — отдельная ai-assisted разметка, не held-выборка; выводы об иных защищённых данных не делаются. Сканирование остановлено, повторно этот файл не открывался. Patch-поток также включал файлы исторических метаданных `data/v6_final_campaign/val-execution.json` и `val-receipt.json`: они машинно обработаны как текст; дополнительно для одного из них считано число байтов. Повторного расчёта, отбора или публикации содержимого не было. VAL/held исходные наборы в исключённых каталогах специально не открывались, но по этой выборке путей нельзя доказать, что все возможные защищённые исторические payload-файлы исключены.

## Найденные пути

### Email-кандидаты

- `.github/workflows/recover_ragtruth.yml` — 1
- `.github/workflows/translate_ragtruth.yml` — 1
- `data/v7_learning_wave2_001_handoff_diagnostic_receipt.json` — 2
- `data/v7_preparation_registration_PR_scope_audit.json` — 2
- `docs/reports/p0b-go4-evidence/v6-core-run-metadata.json` — 2
- `docs/reports/p0b-go4-evidence/v6-numerical-run-metadata.json` — 2
- `docs/reports/v6-qc-evidence/plaintext-authored-saved-JUnit-run.json` — 2
- `docs/reports/v7-evidence/learning-wave6-final/execution-start-receipt.json` — 1
- `docs/reports/v7-evidence/learning-wave6-final/terminal-authentication.json` — 1
- `docs/reports/v7-evidence/learning-wave6-recovery/actual-recovery-aggregates.json` — 1
- `docs/reports/v7-evidence/learning-wave6-recovery/new-legal-archive-diagnosis-authentication.json` — 1
- `docs/reports/v7-evidence/learning-wave6-recovery/readonly-diagnosis-authentication.json` — 1
- `docs/reports/v7-evidence/parallel-token-answer-sweep/authentication.json` — 1
- `docs/reports/v7-evidence/wave7-error-navigation/authentication.json` — 1
- `docs/reports/v7-evidence/wave7-selection/fixture-continuation-start-receipt.json` — 1
- `docs/reports/v7-evidence/wave7-selection/fixture-continuation/authentication.json` — 1
- `docs/reports/v7-evidence/wave7-selection/parent-terminal/authentication.json` — 1
- `docs/reports/v7-evidence/wave7-selection/parent/authentication.json` — 1
- `docs/reports/v7-evidence/wave7-selection/start-receipt.json` — 1
- `docs/reports/v7-evidence/wave8-fixed-policy-gate/authentication.json` — 1
- `docs/reports/v7-evidence/wave8-fixed-policy-gate/start-receipt.json` — 1
- `tests/test_auto_label_qc_plan_v6.py` — 2
- `tests/test_auto_v6_evidence.py` — 2
- `tests/test_auxiliary_adapters_v6.py` — 1
- `tests/test_auxiliary_experiment_v6.py` — 2
- `tests/test_auxiliary_registry_v6.py` — 2
- `tests/test_calibration.py` — 2
- `tests/test_campaign_augmentation.py` — 1
- `tests/test_checkout_resources.py` — 1
- `tests/test_ci_evidence.py` — 2
- `tests/test_ci_policy.py` — 1
- `tests/test_compiled_encoder.py` — 1
- `tests/test_contract40_completion_v6.py` — 1
- `tests/test_contract40_existing_audit_v6.py` — 1
- `tests/test_data_freeze.py` — 1
- `tests/test_detector_boundaries.py` — 1
- `tests/test_detector_candidates.py` — 1
- `tests/test_encoder_training.py` — 2
- `tests/test_exact_runtime_accelerators.py` — 1
- `tests/test_fast_features.py` — 1
- `tests/test_final_campaign_v6.py` — 2
- `tests/test_final_numeric_v6.py` — 2
- `tests/test_fnfp_campaign.py` — 1
- `tests/test_label_qc_auto_v6.py` — 2
- `tests/test_levers_learning_v6.py` — 1
- `tests/test_levers_preparation_v6.py` — 1
- `tests/test_levers_receipt_v6.py` — 1
- `tests/test_levers_registry_v6.py` — 2
- `tests/test_lt.py` — 1
- `tests/test_metrics_governance.py` — 1
- `tests/test_model_dashboard.py` — 1
- `tests/test_model_features.py` — 1
- `tests/test_model_head_binding.py` — 2
- `tests/test_model_runtime_cache.py` — 2
- `tests/test_model_score.py` — 1
- `tests/test_multierror_selection.py` — 1
- `tests/test_new_human_v6_browser.py` — 1
- `tests/test_new_human_v6_entrypoint.py` — 1
- `tests/test_operating_point.py` — 1
- `tests/test_pair_verifier.py` — 1
- `tests/test_paired_runtime_cache.py` — 1
- `tests/test_protected_access.py` — 2
- `tests/test_protocol.py` — 1
- `tests/test_qc_ablation_v6.py` — 1
- `tests/test_qc_completion_failure_trace_v6.py` — 1
- `tests/test_qc_forward_global_actor_v6.py` — 1
- `tests/test_qc_ordinary_v6.py` — 1
- `tests/test_qc_plaintext_rebuild_v6.py` — 2
- `tests/test_qc_preflight_completion_v6.py` — 1
- `tests/test_qc_target_completion_v6.py` — 1
- `tests/test_qc_train_transport_v6.py` — 2
- `tests/test_qc_transport_feasibility_v6.py` — 2
- `tests/test_review_gold_v6.py` — 2
- `tests/test_ru_clause_gen_v19.py` — 3
- `tests/test_runtime_exact_reuse.py` — 1
- `tests/test_runtime_provenance.py` — 2
- `tests/test_runtime_repair_ci.py` — 1
- `tests/test_selective_recall_ci.py` — 1
- `tests/test_selective_refinement.py` — 1
- `tests/test_semantic_acceptance.py` — 2
- `tests/test_session_v5_control.py` — 2
- `tests/test_span_coordinates.py` — 1
- `tests/test_span_detector.py` — 1
- `tests/test_stage1_modern_encoder.py` — 1
- `tests/test_stage1_report.py` — 2
- `tests/test_stage1_tradeoff.py` — 1
- `tests/test_training_evidence.py` — 2
- `tests/test_training_registry.py` — 2
- `tests/test_translation_bundle_v6.py` — 2
- `tests/test_unit_data_guard.py` — 1
- `tests/test_v7_ac_saved_evidence.py` — 3
- `tests/test_v7_budget_selection.py` — 1
- `tests/test_v7_checkpoint.py` — 1
- `tests/test_v7_clause_decoding.py` — 1
- `tests/test_v7_common_artifacts.py` — 2
- `tests/test_v7_common_collect.py` — 1
- `tests/test_v7_common_schedule.py` — 1
- `tests/test_v7_decoding.py` — 1
- `tests/test_v7_diagnostics.py` — 1
- `tests/test_v7_engineering_pilot.py` — 1
- `tests/test_v7_engineering_pilot_002.py` — 1
- `tests/test_v7_fit_engine.py` — 1
- `tests/test_v7_greedy_set_spec.py` — 1
- `tests/test_v7_inputs.py` — 1
- `tests/test_v7_integrity.py` — 1
- `tests/test_v7_learning.py` — 1
- `tests/test_v7_learning_recipes.py` — 1
- `tests/test_v7_legal_distortions.py` — 1
- `tests/test_v7_legal_prepare.py` — 1
- `tests/test_v7_legal_python_archive.py` — 1
- `tests/test_v7_legal_source_policy.py` — 1
- `tests/test_v7_legal_transport.py` — 1
- `tests/test_v7_multiview_stacking.py` — 1
- `tests/test_v7_next_product_sweep.py` — 2
- `tests/test_v7_parallel_product_results.py` — 1
- `tests/test_v7_parallel_product_sweep.py` — 1
- `tests/test_v7_preparation.py` — 1
- `tests/test_v7_product_sweep.py` — 1
- `tests/test_v7_runtime_continuation.py` — 1
- `tests/test_v7_selection_repair.py` — 1
- `tests/test_v7_self_input_qc.py` — 1
- `tests/test_v7_self_score_qc.py` — 1
- `tests/test_v7_span_mechanism_diagnostic.py` — 1
- `tests/test_v7_stacking.py` — 1
- `tests/test_v7_streaming_mil.py` — 1
- `tests/test_v7_synthetic.py` — 1
- `tests/test_v7_token_labels.py` — 1
- `tests/test_v7_token_model.py` — 1
- `tests/test_v7_train_inputs.py` — 1
- `tests/test_v7_training_infrastructure.py` — 1
- `tests/test_v7_wave2.py` — 2
- `tests/test_v7_wave2_recovery.py` — 1
- `tests/test_v7_wave5.py` — 1
- `tests/test_v7_wave5_boundary.py` — 1
- `tests/test_v7_wave5_close.py` — 1
- `tests/test_v7_wave5_finish.py` — 1
- `tests/test_v7_wave5_fit.py` — 1
- `tests/test_v7_wave5_last_close.py` — 1
- `tests/test_v7_wave5_mechanical_close.py` — 1
- `tests/test_v7_wave6_finish.py` — 1
- `tests/test_v7_wave6_legal_metadata.py` — 1
- `tests/test_v7_wave6_readonly_trace.py` — 1
- `tests/test_v7_wave6_recovery.py` — 1
- `tests/test_v7_wave6_self_training.py` — 1
- `tests/test_v7_wave7_error_navigation.py` — 1
- `tests/test_v7_wave7_error_results.py` — 1
- `tests/test_v7_wave7_input_repairs.py` — 1
- `tests/test_v7_wave7_legal_resources.py` — 1
- `tests/test_v7_wave7_selection.py` — 1
- `tests/test_v7_wave7_selection_continue.py` — 1
- `tests/test_v7_wave8_fixed_policy_gate.py` — 1
- `tests/test_v7_window_scope.py` — 1
- `tests/test_v7_windows.py` — 1
- `tests/test_weights.py` — 1
- `tests/v7_authored_training.py` — 1
- `tools/cand_train_v25.py` — 1
- `tools/v7_wave2.py` — 1

### Телефонные кандидаты

- `data/v6_ai250/blind-input.json` — 1
- `data/v7_learning_wave2_results.json` — 1
- `data/v7_learning_wave5_verification_receipt.json` — 1
- `docs/reports/v6-next-evidence/v6-next-prepare.json` — 1
- `docs/reports/v6-oof-evidence/human-allocation-proposal.json` — 1
- `docs/reports/v6-oof-evidence/v6-human-proposal.json` — 1
- `docs/reports/v7-evidence/learning-wave2-005/first-train-updates-39.json` — 1
- `docs/reports/v7-evidence/learning-wave2-005/first-train-updates-40.json` — 1
- `docs/reports/v7-evidence/learning-wave3-complete/actual-durable-journals-all80-plus-reused20.json` — 1


## P28-CLOSE: разрешённая область и denylist

Заказчик принял инцидент предыдущего сканирования и разрешил обследовать только незащищённые файлы. Для последующей классификации исключены:

- `Dataset/**`, `artifacts/**`, `out/**`, `weights/**`, `models/**` — корпуса, mixed payload, бинарные результаты и веса;
- `data/v6_ai250/**`, включая `data/v6_ai250/blind-input.json` — raw AI250;
- `data/v6_final_campaign/val-*.json`, и любые имена с `val`, `held`, `blind`, `payload`, `ai250` — закрытые материалы или их метаданные;
- `data/**` и `docs/reports/**` из классификационного повтора целиком — предосторожность от нераспознанных raw/исторических payload;
- везде `*.jsonl`, `*.csv`, `*.tsv`, `*.parquet`, `*.bin`, `*.zip`, `*.gz` — возможные корпуса/бинарные данные.

Это область сканирования, а не новый runtime guard. Сопоставление 138 ранее отмеченных путей исходного кода/workflow без значений: [сводка](p28-identity-classification.json). Публичная/служебная provenance-идентичность обнаружена в историческом `.github/workflows/translate_ragtruth.yml`. Другие срабатывания на рассмотренных исходниках — выражения/декораторы программного кода; среди текущих безопасных файлов личных данных не подтверждено. В архивной классификации остаются 28 непроверенных путей, включая ниже; нельзя назвать их содержимое личными данными без проверки, равно как и гарантировать обратное. В частности, прежние телефонные кандидаты находятся в исключённых data/receipt путях; их значения не перечитывались. Никакие персональные значения не публикуются и историю не переписываем.

### Не классифицировано из-за ограничений доступа

- `data/v6_ai250/blind-input.json`
- `data/v7_learning_wave2_001_handoff_diagnostic_receipt.json`
- `data/v7_learning_wave2_results.json`
- `data/v7_learning_wave5_verification_receipt.json`
- `data/v7_preparation_registration_PR_scope_audit.json`
- `docs/reports/p0b-go4-evidence/v6-core-run-metadata.json`
- `docs/reports/p0b-go4-evidence/v6-numerical-run-metadata.json`
- `docs/reports/v6-next-evidence/v6-next-prepare.json`
- `docs/reports/v6-oof-evidence/human-allocation-proposal.json`
- `docs/reports/v6-oof-evidence/v6-human-proposal.json`
- `docs/reports/v6-qc-evidence/plaintext-authored-saved-JUnit-run.json`
- `docs/reports/v7-evidence/learning-wave2-005/first-train-updates-39.json`
- `docs/reports/v7-evidence/learning-wave2-005/first-train-updates-40.json`
- `docs/reports/v7-evidence/learning-wave3-complete/actual-durable-journals-all80-plus-reused20.json`
- `docs/reports/v7-evidence/learning-wave6-final/execution-start-receipt.json`
- `docs/reports/v7-evidence/learning-wave6-final/terminal-authentication.json`
- `docs/reports/v7-evidence/learning-wave6-recovery/actual-recovery-aggregates.json`
- `docs/reports/v7-evidence/learning-wave6-recovery/new-legal-archive-diagnosis-authentication.json`
- `docs/reports/v7-evidence/learning-wave6-recovery/readonly-diagnosis-authentication.json`
- `docs/reports/v7-evidence/parallel-token-answer-sweep/authentication.json`
- `docs/reports/v7-evidence/wave7-error-navigation/authentication.json`
- `docs/reports/v7-evidence/wave7-selection/fixture-continuation-start-receipt.json`
- `docs/reports/v7-evidence/wave7-selection/fixture-continuation/authentication.json`
- `docs/reports/v7-evidence/wave7-selection/parent-terminal/authentication.json`
- `docs/reports/v7-evidence/wave7-selection/parent/authentication.json`
- `docs/reports/v7-evidence/wave7-selection/start-receipt.json`
- `docs/reports/v7-evidence/wave8-fixed-policy-gate/authentication.json`
- `docs/reports/v7-evidence/wave8-fixed-policy-gate/start-receipt.json`
