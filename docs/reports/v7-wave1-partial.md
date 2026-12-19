<!-- SPDX-License-Identifier: MIT; aggregate/report metadata: LICENSE-V7. -->
# Wave1 — первые частичные OOF counts (НЕ полное5-fold OOF)

> **Обновление: prerequisite gate закрыт реальными результатами.** Все6profiles завершили полное5-fold OOF, диагностика1008dev/FP/unrestricted/blends завершена SUCCESS. [Полный актуальный отчёт и выбор domain-gap ветки](v7-wave1-full-and-diagnosis.md). Ниже сохранена история предыдущих snapshots; формулировки «queued / частично / ещё нет scores» относятся к тому моменту, не к текущему статусу.


Получено **8authenticated numeric fold reports** @ `17bf6e9b6483cbed808fa888ff7619017d0a0704`.
Это точная арифметика сумм span/token counts из CI aggregates; модели, тексты, scores, predictions и per-row matrices локально не открывались.
У каждого профиля — своё явно указанное неполное T-подмножество. Межпрофильного победителя по ним не выбираем. CI для этих partial sums отсутствуют: bootstrap этих subsets не запускался.
Численный fold-report может появиться перед окончанием upload/job. Ниже numeric-complete reports, а не утверждение, что столько же job уже terminal SUCCESS.

| Профиль / гипотеза | Numeric folds | T pairs/spans | Partial OOF SpanF1 | GBM historical F1† | Partial tokenFPR | GBM historical FPR† | Span TP/FP/FN | Token TP/FP/FN/TN |
|---|---|---:|---:|---:|---:|---:|---|---|
| `wave1-ce-w2-e3` / `small_ce_calibrated_spans` | 1,2,3,4 | 440/175 | **0.094595** | 0.371560 | **0.326763** | 0.376339 | 35/530/140 | 3225/3564/2791/7343 |
| `wave1-ce-w2-e3` / `small_ce_calibrated_spans_lexical_half` | 1,2,3,4 | 440/175 | **0.157143** | 0.371560 | **0.323095** | 0.376339 | 44/341/131 | 3283/3524/2733/7383 |
| `wave1-ce-w2-e3` / `small_ce_fixed_lexical_half` | 1,2,3,4 | 440/175 | **0.044757** | 0.371560 | **0.326213** | 0.376339 | 35/1354/140 | 3359/3558/2657/7349 |
| `wave1-ce-w2-e3` / `small_ce_tokens` | 1,2,3,4 | 440/175 | **0.023878** | 0.371560 | **0.333181** | 0.376339 | 25/1894/150 | 3319/3634/2697/7273 |
| `wave1-ce-w4-e4` / `small_ce_calibrated_spans` | 2,3 | 220/92 | **0.142857** | 0.371560 | **0.332096** | 0.376339 | 24/220/68 | 1606/1968/1604/3958 |
| `wave1-ce-w4-e4` / `small_ce_calibrated_spans_lexical_half` | 2,3 | 220/92 | **0.222222** | 0.371560 | **0.280796** | 0.376339 | 27/124/65 | 1488/1664/1722/4262 |
| `wave1-ce-w4-e4` / `small_ce_fixed_lexical_half` | 2,3 | 220/92 | **0.057416** | 0.371560 | **0.333277** | 0.376339 | 18/517/74 | 1657/1975/1553/3951 |
| `wave1-ce-w4-e4` / `small_ce_tokens` | 2,3 | 220/92 | **0.031026** | 0.371560 | **0.363989** | 0.376339 | 13/733/79 | 1745/2157/1465/3769 |
| `wave1-focal-w2-e4` / `small_focal_calibrated_spans` | 0,1 | 221/73 | **0.120755** | 0.371560 | **0.308674** | 0.376339 | 16/176/57 | 1160/1644/1047/3682 |
| `wave1-focal-w2-e4` / `small_focal_calibrated_spans_lexical_half` | 0,1 | 221/73 | **0.161616** | 0.371560 | **0.269808** | 0.376339 | 16/109/57 | 1048/1437/1159/3889 |
| `wave1-focal-w2-e4` / `small_focal_fixed_lexical_half` | 0,1 | 221/73 | **0.070330** | 0.371560 | **0.344724** | 0.376339 | 16/366/57 | 1346/1836/861/3490 |
| `wave1-focal-w2-e4` / `small_focal_tokens` | 0,1 | 221/73 | **0.020247** | 0.371560 | **0.298911** | 0.376339 | 9/807/64 | 1073/1592/1134/3734 |

†GBM anchor — archived historical stack_gbm, disjoint-policy C-budget.35, full551/213: span81/142/132, token4298/5058/3098/8382. Другая fold/procedure и chosen-family uncertainty; не сопоставимый paired partial-subset тест.

## Фактически завершённые gold schedules на готовых folds

| Профиль | Fold | A/C/T | Gold unique | Gold presentations | Synthetic replay presentations | Updates | Полные epochs |
|---|---:|---|---:|---:|---:|---:|---|
| `wave1-ce-w2-e3` | 1 | 331/110/110 | 331 | 993 | 360 | 171 | {'high_weight_gold_with_synthetic_replay': 3} / complete=true |
| `wave1-ce-w2-e3` | 2 | 331/110/110 | 331 | 993 | 360 | 171 | {'high_weight_gold_with_synthetic_replay': 3} / complete=true |
| `wave1-ce-w2-e3` | 3 | 331/110/110 | 331 | 993 | 360 | 171 | {'high_weight_gold_with_synthetic_replay': 3} / complete=true |
| `wave1-ce-w2-e3` | 4 | 330/111/110 | 330 | 990 | 360 | 171 | {'high_weight_gold_with_synthetic_replay': 3} / complete=true |
| `wave1-ce-w4-e4` | 2 | 331/110/110 | 331 | 1324 | 480 | 228 | {'high_weight_gold_with_synthetic_replay': 4} / complete=true |
| `wave1-ce-w4-e4` | 3 | 331/110/110 | 331 | 1324 | 480 | 228 | {'high_weight_gold_with_synthetic_replay': 4} / complete=true |
| `wave1-focal-w2-e4` | 0 | 330/110/111 | 330 | 1320 | 480 | 228 | {'high_weight_gold_with_synthetic_replay': 4} / complete=true |
| `wave1-focal-w2-e4` | 1 | 331/110/110 | 331 | 1324 | 480 | 228 | {'high_weight_gold_with_synthetic_replay': 4} / complete=true |

Общий pretrain по-прежнему **CE737/5896**, 0новых synthetic optimizer updates в этих6runs; это не full10k/20k pretrain.
Joint span arms выбирали threshold/pooling/minimum/merge только на C **при budget.35**. Это ещё НЕ новая unrestricted диагностика. Изменилось несколько decoder knobs одновременно: улучшение не приписывается исключительно min-length/merge или loss.
Внутри одного профиля и того же T-набора сравнение raw vs joint decoder имеет одинаковые fits/targets; counts реальны, но статистическая/каузальная component-specific победа не заявлена.

## Проверяемые originals

[Manifest + authenticated bot frames/raw artifact bindings](../../data/v7_learning_parallel_wave_001.json) · [Machine-readable partial counts](../../data/v7_learning_wave1_partial_counts_001.json).

| Профиль | Fold | Original aggregate |
|---|---:|---|
| `wave1-ce-w2-e3` | 1 | [original](v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e3-outer-1.json) |
| `wave1-ce-w2-e3` | 2 | [original](v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e3-outer-2.json) |
| `wave1-ce-w2-e3` | 3 | [original](v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e3-outer-3.json) |
| `wave1-ce-w2-e3` | 4 | [original](v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e3-outer-4.json) |
| `wave1-ce-w4-e4` | 2 | [original](v7-evidence/learning-parallel-wave-001/wave1-ce-w4-e4-outer-2.json) |
| `wave1-ce-w4-e4` | 3 | [original](v7-evidence/learning-parallel-wave-001/wave1-ce-w4-e4-outer-3.json) |
| `wave1-focal-w2-e4` | 0 | [original](v7-evidence/learning-parallel-wave-001/wave1-focal-w2-e4-outer-0.json) |
| `wave1-focal-w2-e4` | 1 | [original](v7-evidence/learning-parallel-wave-001/wave1-focal-w2-e4-outer-1.json) |

Полных новых5-fold OOF пока0; дополнительные subsets/CI и выбор gold profiles — только после CI collector. No restart/duplicate/current-wave changes. Обязательные [synthetic-dev/FP/unrestricted diagnostics](v7-diagnostics.md) идут отдельным run; следующая full20k×2–3epoch training wave не отправлена.
