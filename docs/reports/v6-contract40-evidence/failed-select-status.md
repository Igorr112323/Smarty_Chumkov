# Contract40: исходный SELECT завершился FAIL, выбор пока не завершён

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

Подозреваемая техническая причина по source inspection: legacy head exporter записывает фиксированную width обычного head, а union-head обучается на расширенной матрице. Legacy `run_v6_next.execute_spec` уже имел matrix-width override; `run_oof_v6.execute_spec`, переиспользованный contract40, его не содержит. Точный incomplete fit и размеры ещё должны быть подтверждены **read-only CI artifact audit**, без новых corpus fits/metrics. Не ослаблять проверку индексов forest и не менять признаки/параметры.

Последовательность куратора соблюдается: QC-ablation, продолжение AI A/B и stacking стоят после полного пункта1; VAL/held не вызваны, Playwright-harness остаётся до freeze. Успешный QC — не измеренный F1-эффект.
