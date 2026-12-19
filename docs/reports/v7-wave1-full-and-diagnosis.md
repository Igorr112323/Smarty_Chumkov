<!-- SPDX-License-Identifier: MIT; original V7 aggregate/report scope: LICENSE-V7. -->
# V7 — wave1 полностью завершена; диагностика и решение для wave2

Реализация следующей волны и её отдельный статус: [wave2](v7-wave2.md). Приведённые ниже результаты относятся только к завершённой wave1/диагностике.

**Все6training runs SUCCESS; все30outer fits и6OOF collectors SUCCESS.** Каждый профиль: **551pairs /213spans**, five-fold A/C/T, полные заявленные3/4/5gold epochs, один общий CE737/5896 initializer. Повторов/рестартов текущей wave не было.
[42original aggregates + full receipts](../../data/v7_learning_wave1_001_receipt.json) · [7diagnostic originals + receipt](../../data/v7_learning_diagnostic_001_receipt.json). Все исходные reports скопированы без изменения; authenticated bot frames, source/run/job/artifact SHA bindings сохранены. Raw matrices/models/rows остались в CI; никаких локальных task fits/inference.

## 1. Полное5-fold OOF текущей волны

Все arms сохранены. SpanF1/tokenFPR — contractual evaluator, не pairFPR. GBM anchor — historical stack_gbm / disjoint C-budget.35, .3715596330/.3763392857; тот же ordered gold551, **другая fold/procedure**, family уже selected. Не paired causal superiority test. Приёмка по-прежнему .50/.40; DL-компонент не объявляется оправданным ниже пользовательской планки .372.

| Профиль / гипотеза | V7 SpanF1 | GBM F1 | V7 tokenFPR | GBM tokenFPR | Span TP/FP/FN | Token TP/FP/FN/TN |
|---|---:|---:|---:|---:|---|---|
| `wave1-ce-w2-e3` / `small_ce_calibrated_spans` | 0.094701 | 0.371560 | 0.326339 | 0.376339 | 42/632/171 | 3868/4386/3528/9054 |
| `wave1-ce-w2-e3` / `small_ce_calibrated_spans_lexical_half` | 0.156295 | 0.371560 | 0.336384 | 0.376339 | 54/424/159 | 4123/4521/3273/8919 |
| `wave1-ce-w2-e3` / `small_ce_fixed_lexical_half` | 0.042932 | 0.371560 | 0.321652 | 0.376339 | 41/1656/172 | 3968/4323/3428/9117 |
| `wave1-ce-w2-e3` / `small_ce_tokens` | 0.024662 | 0.371560 | 0.336533 | 0.376339 | 31/2270/182 | 4041/4523/3355/8917 |
| `wave1-ce-w2-e4` / `small_ce_calibrated_spans` | 0.146341 | 0.371560 | 0.320982 | 0.376339 | 54/471/159 | 3896/4314/3500/9126 |
| `wave1-ce-w2-e4` / `small_ce_calibrated_spans_lexical_half` | 0.198083 | 0.371560 | 0.318973 | 0.376339 | 62/351/151 | 3960/4287/3436/9153 |
| `wave1-ce-w2-e4` / `small_ce_fixed_lexical_half` | 0.056022 | 0.371560 | 0.307143 | 0.376339 | 40/1175/173 | 3720/4128/3676/9312 |
| `wave1-ce-w2-e4` / `small_ce_tokens` | 0.042150 | 0.371560 | 0.330357 | 0.376339 | 40/1645/173 | 4013/4440/3383/9000 |
| `wave1-ce-w2-e5` / `small_ce_calibrated_spans` | 0.185535 | 0.371560 | 0.328869 | 0.376339 | 59/364/154 | 4052/4420/3344/9020 |
| `wave1-ce-w2-e5` / `small_ce_calibrated_spans_lexical_half` | 0.214905 | 0.371560 | 0.327381 | 0.376339 | 62/302/151 | 4202/4400/3194/9040 |
| `wave1-ce-w2-e5` / `small_ce_fixed_lexical_half` | 0.075731 | 0.371560 | 0.331473 | 0.376339 | 44/905/169 | 4165/4455/3231/8985 |
| `wave1-ce-w2-e5` / `small_ce_tokens` | 0.059574 | 0.371560 | 0.340476 | 0.376339 | 42/1155/171 | 4184/4576/3212/8864 |
| `wave1-ce-w4-e4` / `small_ce_calibrated_spans` | 0.129199 | 0.371560 | 0.287946 | 0.376339 | 50/511/163 | 3505/3870/3891/9570 |
| `wave1-ce-w4-e4` / `small_ce_calibrated_spans_lexical_half` | 0.195122 | 0.371560 | 0.294345 | 0.376339 | 56/305/157 | 3892/3956/3504/9484 |
| `wave1-ce-w4-e4` / `small_ce_fixed_lexical_half` | 0.050068 | 0.371560 | 0.308854 | 0.376339 | 37/1228/176 | 3900/4151/3496/9289 |
| `wave1-ce-w4-e4` / `small_ce_tokens` | 0.031424 | 0.371560 | 0.321503 | 0.376339 | 31/1729/182 | 3959/4321/3437/9119 |
| `wave1-focal-w2-e4` / `small_focal_calibrated_spans` | 0.134266 | 0.371560 | 0.289955 | 0.376339 | 48/454/165 | 3555/3897/3841/9543 |
| `wave1-focal-w2-e4` / `small_focal_calibrated_spans_lexical_half` | 0.201389 | 0.371560 | 0.306771 | 0.376339 | 58/305/155 | 3752/4123/3644/9317 |
| `wave1-focal-w2-e4` / `small_focal_fixed_lexical_half` | 0.059211 | 0.371560 | 0.360342 | 0.376339 | 45/1262/168 | 4357/4843/3039/8597 |
| `wave1-focal-w2-e4` / `small_focal_tokens` | 0.025796 | 0.371560 | 0.321503 | 0.376339 | 32/2236/181 | 3830/4321/3566/9119 |
| `wave1-focal-w4-e4` / `small_focal_calibrated_spans` | 0.138667 | 0.371560 | 0.303423 | 0.376339 | 52/485/161 | 3772/4078/3624/9362 |
| `wave1-focal-w4-e4` / `small_focal_calibrated_spans_lexical_half` | 0.205479 | 0.371560 | 0.347470 | 0.376339 | 60/311/153 | 4208/4670/3188/8770 |
| `wave1-focal-w4-e4` / `small_focal_fixed_lexical_half` | 0.065377 | 0.371560 | 0.356101 | 0.376339 | 49/1237/164 | 4278/4786/3118/8654 |
| `wave1-focal-w4-e4` / `small_focal_tokens` | 0.027926 | 0.371560 | 0.331696 | 0.376339 | 34/2188/179 | 4065/4458/3331/8982 |

**Коррекция предварительного лидерства:** best full OOF point у CE×2/5epochs +C joint span decoder +lexical50:50: **.214905 / .327381**. CE×4/4epochs: **.195122/.294345**. Focal×4/4epochs: **.205479/.347470**. Ни один не выше .372. Различия между gold-профилями небольшие относительно conditional CIs: статистическая победа loss/weight не заявлена. CE×4/5–6epochs остаётся явно запрошенной гипотезой, не признанным победителем.
Все30fits завершили полный schedule: 3epochs→171updates/1350–1353presentations;4→228/1800–1804;5→285/2250–2255. Gold unique330–331/fold, replay unique120/fold; actual counts и source-component conditional20k-bootstrap CI — в originals. Focal менял только gold/replay loss, не synthetic pretrain.

## 2. Решающая проверка synthetic-dev1008

[Frozen exact CE737 original](v7-evidence/learning-diagnostic-001/synthetic-dev.json), 84whole worlds /638gold spans. **0новых optimizer updates**. Проверены точные original dev bytes и model SHA. Labels→BPE→span ORACLE roundtrip **1.000000**, это не model score.

| Frozen CE737 / synthetic-dev | SpanF1 | tokenFPR | Span TP/FP/FN | Token TP/FP/FN/TN |
|---|---:|---:|---|---|
| `crosscal_raw_maxSpanF1` | **0.995305** | 0.00005486 | 636/4/2 | 851/2/1/36456 |
| `fixed_raw_tau_0.5` | **0.978495** | 0.00049372 | 637/27/1 | 852/18/0/36440 |
| `fixed_wordmean_tau_0.5` | **0.989130** | 0.00153601 | 637/13/1 | 852/56/0/36402 |

Cross-calibration: каждый world исключён из подбора своего порога, 2folds по504pairs; выбран tau.99 на обеих calibration halves. Fixed tau.5 вовсе не использует dev labels для operating point. **Высокий synthetic-dev подтверждён уже fixed.5 arm**: модель научилась ограниченному synthetic target; версия «совсем не обучается / labels не работают» этой проверкой не поддержана. Это сильно согласуется с domain/target-style gap, **не доказывает единственную причину**. Больше исходного short-span pretrain само по себе не показано лекарством от gap.

## 3. FP lengths и target-style mismatch

| Распределение, word tokens touched | 0 | 1 | 2 | 3–5 | 6–10 | 11+ |
|---|---:|---:|---:|---:|---:|---:|
| Synthetic-dev gold | 0 | 383 | 255 | 0 | 0 | 0 |
| Gold551 gold | 0 | 0 | 2 | 12 | 21 | 178 |
| Original CE gold FP | 0 | 976 | 384 | 411 | 205 | 188 |
| Original CE gold TP | 0 | 0 | 1 | 6 | 7 | 19 |

**1360/2164=62.85% FP касаются1–2слов**, при этом **178/213=83.57% gold spans длиннее10слов**. Synthetic gold: все638спанов касаются1–2слов. Это измеренный mismatch, не прежняя гипотеза. Оси BPE / Unicode / word-touch / contract-covered сохранены отдельно; фрагмент внутри слова может покрывать0contract tokens и касаться1word.

## 4. Unrestricted maxSpanF1 vs contractual budget и blend-сетка

Original long gold scores (не новые wave1 fits), exact full-OOF baseline parity. Вес lexical зафиксирован до T; threshold/decoder выбираются только на C. Все38arms, включая плохие outcomes:

| Гипотеза / objective | SpanF1 | GBM F1 | tokenFPR | GBM FPR | Span TP/FP/FN | Token TP/FP/FN/TN |
|---|---:|---:|---:|---:|---|---|
| `DL__joint_span_grid__fpr_budget` | 0.109215 | 0.371560 | 0.337500 | 0.376339 | 48/618/165 | 4033/4536/3363/8904 |
| `DL__joint_span_grid__max_span_f1` | 0.345286 | 0.371560 | 0.940476 | 0.376339 | 130/410/83 | 7296/12640/100/800 |
| `DL__raw__fpr_budget` | 0.027386 | 0.371560 | 0.340997 | 0.376339 | 33/2164/180 | 4026/4583/3370/8857 |
| `DL__raw__max_span_f1` | 0.353403 | 0.371560 | 1.000000 | 0.376339 | 135/416/78 | 7396/13440/0/0 |
| `DL__wordmean_min2_merge1__fpr_budget` | 0.103448 | 0.371560 | 0.326414 | 0.376339 | 48/667/165 | 3849/4387/3547/9053 |
| `DL__wordmean_min2_merge1__max_span_f1` | 0.352480 | 0.371560 | 0.999330 | 0.376339 | 135/418/78 | 7396/13431/0/9 |
| `lexical50_DL50__joint_span_grid__fpr_budget` | 0.161932 | 0.371560 | 0.346057 | 0.376339 | 57/434/156 | 4181/4651/3215/8789 |
| `lexical50_DL50__joint_span_grid__max_span_f1` | 0.359050 | 0.371560 | 0.841667 | 0.376339 | 121/340/92 | 7077/11312/319/2128 |
| `lexical50_DL50__raw__fpr_budget` | 0.051068 | 0.371560 | 0.358408 | 0.376339 | 49/1657/164 | 4277/4817/3119/8623 |
| `lexical50_DL50__raw__max_span_f1` | 0.349288 | 0.371560 | 0.999107 | 0.376339 | 135/425/78 | 7396/13428/0/12 |
| `lexical50_DL50__wordmean_min2_merge1__fpr_budget` | 0.166220 | 0.371560 | 0.350372 | 0.376339 | 62/471/151 | 4348/4709/3048/8731 |
| `lexical50_DL50__wordmean_min2_merge1__max_span_f1` | 0.350217 | 0.371560 | 0.844420 | 0.376339 | 121/357/92 | 7087/11349/309/2091 |
| `lexical80_DL20__joint_span_grid__fpr_budget` | 0.195857 | 0.371560 | 0.336384 | 0.376339 | 52/266/161 | 3874/4521/3522/8919 |
| `lexical80_DL20__joint_span_grid__max_span_f1` | 0.340694 | 0.371560 | 0.758780 | 0.376339 | 108/313/105 | 6382/10198/1014/3242 |
| `lexical80_DL20__raw__fpr_budget` | 0.103516 | 0.371560 | 0.348735 | 0.376339 | 53/758/160 | 4009/4687/3387/8753 |
| `lexical80_DL20__raw__max_span_f1` | 0.290038 | 0.371560 | 0.840179 | 0.376339 | 115/465/98 | 6583/11292/813/2148 |
| `lexical80_DL20__wordmean_min2_merge1__fpr_budget` | 0.187251 | 0.371560 | 0.327902 | 0.376339 | 47/242/166 | 3838/4407/3558/9033 |
| `lexical80_DL20__wordmean_min2_merge1__max_span_f1` | 0.336000 | 0.371560 | 0.749851 | 0.376339 | 105/307/108 | 6348/10078/1048/3362 |
| `lexical90_DL10__joint_span_grid__fpr_budget` | 0.275701 | 0.371560 | 0.302455 | 0.376339 | 59/156/154 | 3805/4065/3591/9375 |
| `lexical90_DL10__joint_span_grid__max_span_f1` | 0.363636 | 0.371560 | 0.749702 | 0.376339 | 108/273/105 | 6363/10076/1033/3364 |
| `lexical90_DL10__raw__fpr_budget` | 0.160237 | 0.371560 | 0.323065 | 0.376339 | 54/407/159 | 3782/4342/3614/9098 |
| `lexical90_DL10__raw__max_span_f1` | 0.327613 | 0.371560 | 0.739360 | 0.376339 | 105/323/108 | 6288/9937/1108/3503 |
| `lexical90_DL10__wordmean_min2_merge1__fpr_budget` | 0.276850 | 0.371560 | 0.307292 | 0.376339 | 58/148/155 | 3854/4130/3542/9310 |
| `lexical90_DL10__wordmean_min2_merge1__max_span_f1` | 0.363316 | 0.371560 | 0.672247 | 0.376339 | 103/251/110 | 6239/9035/1157/4405 |
| `lexical95_DL05__joint_span_grid__fpr_budget` | 0.285714 | 0.371560 | 0.300000 | 0.376339 | 56/123/157 | 3672/4032/3724/9408 |
| `lexical95_DL05__joint_span_grid__max_span_f1` | 0.356902 | 0.371560 | 0.757143 | 0.376339 | 106/275/107 | 6243/10176/1153/3264 |
| `lexical95_DL05__raw__fpr_budget` | 0.242545 | 0.371560 | 0.331250 | 0.376339 | 61/229/152 | 4016/4452/3380/8988 |
| `lexical95_DL05__raw__max_span_f1` | 0.346972 | 0.371560 | 0.743676 | 0.376339 | 106/292/107 | 6286/9995/1110/3445 |
| `lexical95_DL05__wordmean_min2_merge1__fpr_budget` | 0.294840 | 0.371560 | 0.323586 | 0.376339 | 60/134/153 | 3955/4349/3441/9091 |
| `lexical95_DL05__wordmean_min2_merge1__max_span_f1` | 0.365554 | 0.371560 | 0.741815 | 0.376339 | 104/252/109 | 6181/9970/1215/3470 |
| `lexical_projection_only__joint_span_grid__fpr_budget` | 0.306849 | 0.371560 | 0.329464 | 0.376339 | 56/96/157 | 3710/4428/3686/9012 |
| `lexical_projection_only__joint_span_grid__max_span_f1` | 0.363309 | 0.371560 | 0.726414 | 0.376339 | 101/242/112 | 6001/9763/1395/3677 |
| `lexical_projection_only__raw__fpr_budget` | 0.306849 | 0.371560 | 0.329464 | 0.376339 | 56/96/157 | 3710/4428/3686/9012 |
| `lexical_projection_only__raw__max_span_f1` | 0.364964 | 0.371560 | 0.707738 | 0.376339 | 100/235/113 | 5988/9512/1408/3928 |
| `lexical_projection_only__wordmean_min2_merge1__fpr_budget` | 0.306849 | 0.371560 | 0.329464 | 0.376339 | 56/96/157 | 3710/4428/3686/9012 |
| `lexical_projection_only__wordmean_min2_merge1__max_span_f1` | 0.364964 | 0.371560 | 0.707738 | 0.376339 | 100/235/113 | 5988/9512/1408/3928 |
| `original_small_ce_fixed_lexical_half` | 0.051068 | 0.371560 | 0.358408 | 0.376339 | 49/1657/164 | 4277/4817/3119/8623 |
| `original_small_ce_tokens` | 0.027386 | 0.371560 | 0.340997 | 0.376339 | 33/2164/180 | 4026/4583/3370/8857 |

**Unrestricted diagnostic не стал рабочей победой:** DL raw .353403 при **FPR1.000000** (практически whole-answer flag), joint .345286 при .940476. Это демонстрация tradeoff/длинной gold annotation, а не достижение контракта. .50/.40 не смягчались.
**DL пока не добавил измеренной пользы к lexical:** contractual lexical token projection-only **.306849/.329464**;95:5 +forced wordmean/min2/merge1 **.294840/.323586**;90:10 **.276850/.307292**;80:20 joint **.195857/.336384**. Это свежая projection, **не historical stack_gbm .371560**. Сильный anchor не удалён/не заменён и исходные модели не изменены.

## 5. Решение: domain-gap ветка wave2

- Prerequisites полностью выполнены; нет таймера/ожидания суток и нет перезапуска wave1.
- Один общий **full20,016 TRAIN ×2полных epochs**; CE737 остаётся сравнительным prefix, не final pretrain. Shared pretrain остаётся **gold-free**. Если нужны несколько CI sections из-за6h hosted-runner limit — это один непрерывный optimizer/scheduler/RNG/cursor stream с authenticated state handoff, не несколько повторных pretrains; heterogeneous CPU continuation не называется bitwise-equivalent.
- **Gold-подобная synthetic replay — fit-local:** boundary/length/type-style статистика вычисляется только на A конкретного base fit, а для inner node — только на его inner-A. Нельзя оценить global gold551 histogram, встроить его в общий pretrain и затем назвать T исключённым. Никакой gold text copy или C/T-derived style fit.
- Восемь заранее фиксированных profile lanes: CE×2/5epochs minimal vs goldstyle; CE×4/5 minimal vs goldstyle; CE×4/6 minimal vs goldstyle; CE×2/6 goldstyle; focal×4/5 goldstyle. Focal — один exploratory slot по полному point, не доказанная победа над CE.
- **Stacking обязателен:**3real inner base fits внутри A, meta только на A-inner-OOF; отдельные строки token/native-candidate stacking, blend50/80/90/95 и lexical-only. По возможности native candidate geometry сохраняется: слабая token projection не выдаётся за сильный исторический lexical anchor.
- `.372` — минимальный user added-value benchmark; сравнение со свежим same-protocol lexical-only control и paired source-component uncertainty тоже показывается. Всё это development OOF, не независимый held. Contract target .50/.40 остаётся.
- Raw matrices, memberships, journals, C grids, exact predictions/weights остаются CI-only; held/VAL закрыты; runtime/release promotion нет.

Реализация/dispatch wave2 фиксируются отдельно. Этот report закрывает измерительный gate, но сам по себе не утверждает, что новый pretrain/stacking уже обучен или превысил anchor.
