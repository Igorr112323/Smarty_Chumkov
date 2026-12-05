# Contract40: исторический исходный FAIL сохранён; отдельное technical completion закрыто

> Текущий результат: разрешённое technical completion47558515498 **SUCCESS**,
> все19arms/CIs закрыты, point-winner `lexical_fuzzy_entities`.
> [Полная таблица/raw matrices/parity](completed-selection-results.md).
> Ниже сохраняется именно исходный FAIL, не переписанный в SUCCESS.

CI[47545219874](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47545219874), attempt1, source `64e0530ee77b4c2e22593f2a497cadd83b3dff64`, job145752264792.

**Это не отсутствие допустимых точек.** 18 из19 arm завершили outer OOF; missing `common_union_features`. Ошибка: `ValueError: exact forest feature index out of bounds`. До общего bootstrap/выбора/full-fit выполнение не дошло. Winner не фиксируется по неполной таблице. Исходный SELECT закрыт без повторного запуска.

Ниже **только уже вычисленные в исходном CI точки и raw counts**. CI-интервалы не подставлены из других исследований, не рассчитаны локально и не заменены нулями.

| Arm | Span TP/FP/FN | Outer OOF F1 | tokenFPR | 95% CI |
|---|---|---|---|---|
| `common_control` | 80/161/133 | 0.352423 | 0.381092 | не рассчитан: interrupted before bootstrap |
| `native_lexical` | 83/161/130 | 0.363239 | 0.443545 | не рассчитан: interrupted before bootstrap |
| `gold_hgb_w1` | 82/141/131 | 0.376147 | 0.458689 | не рассчитан: interrupted before bootstrap |
| `gold_gbt_w1` | 90/176/123 | 0.375783 | 0.476458 | не рассчитан: interrupted before bootstrap |
| `gold_gbt_w4` | 93/181/120 | 0.381930 | 0.495427 | не рассчитан: interrupted before bootstrap |
| `synthetic800_gold_w1` | 85/141/128 | 0.387244 | 0.423902 | не рассчитан: interrupted before bootstrap |
| `synthetic800_gold_w4` | 88/151/125 | 0.389381 | 0.438522 | не рассчитан: interrupted before bootstrap |
| `rufacts_gold_w1` | 85/180/128 | 0.355649 | 0.520843 | не рассчитан: interrupted before bootstrap |
| `rufacts_gold_w4` | 93/218/120 | 0.354962 | 0.561404 | не рассчитан: interrupted before bootstrap |
| `rufacts_synthetic800_gold_w1` | 95/171/118 | 0.396660 | 0.501499 | не рассчитан: interrupted before bootstrap |
| `rufacts_synthetic800_gold_w4` | 83/144/130 | 0.377273 | 0.441970 | не рассчитан: interrupted before bootstrap |
| `MT750_gold_w4` | 97/177/116 | 0.398357 | 0.527665 | не рассчитан: interrupted before bootstrap |
| `all_sources800_gold_w4` | 87/159/126 | 0.379085 | 0.455915 | не рассчитан: interrupted before bootstrap |
| `lexical_context_compatibility` | 85/169/128 | 0.364026 | 0.436122 | не рассчитан: interrupted before bootstrap |
| `lexical_fuzzy_entities` | 82/145/131 | 0.372727 | 0.398785 | не рассчитан: interrupted before bootstrap |
| `lexical_phrase_coverage` | 69/121/144 | 0.342432 | 0.349678 | не рассчитан: interrupted before bootstrap |
| `lexical_idf_overlap` | 75/117/138 | 0.370370 | 0.372395 | не рассчитан: interrupted before bootstrap |
| `lexical_all_four` | 83/135/130 | 0.385151 | 0.414080 | не рассчитан: interrupted before bootstrap |
| `common_union_features` | не завершено | — | — | не рассчитан |

## Read-only audit закрыт; куратор отдельно разрешил узкое technical completion

[CI47556127857](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47556127857),
attempt1, source`a9bec813f9b4c0fd7a18a93bcc2cca75472eea81`, job145786651983:
**SUCCESS**,17authored tests/0failure/0skip. [Receipt](../../../data/v6_contract40_failure_audit_receipt.json),
[точный aggregate](failed-select-retained-audit.json). Аудит не обучал/не исправлял
модели, не вычислял quality/bootstrap, не реконструировал corpus source registries.
Оригинальный389MB artifact остался в CI; локально извлечён только public aggregate.

- **108 завершённых fresh bundles +108 independent exact refits**: source/proof/
  matrix/model/trace/IDF hashes проверены,18predictions files и54outer policies сохранены.
- `fits/common_union_features/outer-0-inner` содержит только lexical/gate/head matrices:
  **62673×102 /6937×70 /4269×123**. Serialized models иrefit proof отсутствуют.
  Это abandoned incomplete bundle, **не109-й completed fit**; количество фактически
  вызванных estimator.fit нельзя восстановить только по матрицам.
- Обычный head width78; union head matrix width123 (102+20+1). Source inspection
  подтверждает фиксированный legacy export width78 и отсутствующий override в
  reused `run_oof_v6.execute_spec`; аналогичный override есть в старом union-runner.
  Не ослаблять bounds/forest checks. Нет сохранённой union-модели, у которой можно
  только поправить header и продолжить без fitting.
- Full-TRAIN fits, общих CIs и all19winner в исходном artifact **нет**.

Для численного завершения всех19arms потребуется **отдельный CI run**: только
6незавершённых union inner/outer bundles (включая восстановление одного abandoned
unserialized bundle), тот же recipe/данные/folds/seed/selector, independent exact
refits; затем общий preregistered bootstrap30contrasts по18сохранённым+1новому arm.
108готовых bundles не повторять. Сам audit этого не разрешает; после его архива
куратор **явно разрешил ровно такое technical completion**, с дополнительным
обязательным условием: до первого нового fit переэкспортировать один готовый
bundle без refit и доказать семантическое совпадение. [Отдельная регистрация](../../protocol/v6-contract40-technical-completion.md),
[authorization](../../../data/v6_contract40_completion_authorization.json).
Authored declaration/parity/isolation prerequisite47558381600: **SUCCESS**,
57tests/0failure/0skip; [receipt](../../../data/v6_contract40_completion_fixtures_receipt.json).
Разрешённое единственное technical completion
[47558515498](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47558515498),
attempt1@`e80373c668ad484415434a102d857cadaaf3c298`, job145794170119: **SUCCESS**.
Сначала реальный no-fit re-export parity4269rows, max|Δ|=0, identical modelSHA;
затем6missing bundles+6exact refits и прежний all19bootstrap.108completed
bundles не переобучались. Union F1 .361386 [.297870;.424390], tokenFPR .361673
[.299462;.422696]. Все19arms закрыты; [полная таблица](completed-selection-results.md),
[отдельный terminal receipt](../../../data/v6_contract40_completion_receipt.json).
Original terminal FAIL receipt не переписан. Теперь только QC-ablation следующая;
AI A/B/stacking остаются последующими этапами. Full-TRAIN fitting остаётся до финального шага5; VAL/held
сейчас не открываются, intermediate CONFIRM запрещён.

Первый authored audit prerequisite47555846351 остановился до artifact read:
1из17tests ошибочно искал подстроку`f1` внутри arbitrary SHA hex. Read-only
JUnit diagnostic47555986312 сохранил trace; schema-key assertion исправлен,
[incident ledger](../../../data/v6_contract40_failure_audit_incident.json).
Это test-only false positive, не качество детектора/не numerical retry.

Последовательность куратора соблюдается: QC-ablation, продолжение AI A/B и stacking стоят после полного пункта1; VAL/held не вызваны, Playwright-harness остаётся до freeze. Успешный QC — не измеренный F1-эффект.
