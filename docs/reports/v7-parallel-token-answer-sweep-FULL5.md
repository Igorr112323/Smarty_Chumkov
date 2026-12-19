# Token / answer sweep — фактический FULL5 результат

**SUCCESS**, [run49176255194](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49176255194), attempt1, source`0b77a6928666095b2fa75ef42e7247cee60a4f35`. Это реальный отдельный workflow_dispatch, не registration echo.
Новая прямая команда сняла только ожидание complete-wave6; legal/self исполняются независимо. Исходная неисполненная пререгистрация и все219 inherited source pins оставлены byte-identical.

## Факты и границы

- Все551 TRAIN-пара /213 gold-spans, outer0–4, исходные A/C/T. Token-positive/negative7396/13440; answer195/356. Исключено строк:0. Обучение и model/generator inference:0.
- Исходные frozen C40 политики воспроизведены точно. Новые own-C token/answer thresholds durably locked до нового измерения на own-T. Pooled TRAIN-OOF development selection — отдельный оптимистичный development-режим, не blind confirmation.
- Четыре полные кривые содержат все точные unrounded thresholds, включая suppressed-candidate breakpoints, 0,1 и abstain. В CSV для каждой цели сохранены **все** точки с actual FPR≤.40, не только Pareto/frontier или победитель.
- Публичны только aggregate11 counters/threshold, таблицы и графики. Исходные scores, raw per-pair events/матрицы, membership/журналы, C-locks и bootstrap draws — только в native artifact.

## Отдельные цели — одна FPR не заменяет другую

|Профиль|Honest own-C token F1 @ tokenFPR|TRAIN-development token F1 @ tokenFPR|Honest own-C answer F1 @ answer FPR|TRAIN-development answer F1 @ answer FPR|
|---|---:|---:|---:|---:|
|frozen-TV0-e6|0.549570648 @ 0.348288690|0.555228362 @ 0.380580357|0.566893424 @ 0.339887640|0.571428571 @ 0.393258427|
|lexical-native-frozen|0.468642041 @ 0.307217262|0.512249183 @ 0.398586310|0.564655172 @ 0.387640449|0.588983051 @ 0.387640449|
|mixed-gbm-small-base-boundary|0.494076999 @ 0.357738095|0.483181178 @ 0.370684524|0.521531100 @ 0.320224719|0.570806100 @ 0.373595506|
|mixed-gbm-base-boundary|0.499115044 @ 0.269940476|0.515621330 @ 0.390029762|0.538461538 @ 0.359550562|0.553648069 @ 0.398876404|

**Официальная исходная token-подпись остаётся 0.5525626636737748 @0.3133184523809524**, TP/FP/FN/TN4431/4211/2965/9229. Она не заменена development-выбранным максимумом.
Среди новых own-C token-профилей цель≥.50/≤.40 достигнута frozen0.549570648@0.348288690. Lexical0.468642041, mixed-small-base0.494076999 и mixed-base0.499115044 — ниже. Порог.50 не округляется до успеха.
У development mixed-small-base token maximum при FPR≤.40 равен0.483181178: подходящего **единого pooled threshold** здесь нет. Его исходная per-fold C40 точка0.493046621 тоже ниже цели; это не противоречие.
Answer-цель выполнена всеми четырьмя honest-C профилями. Лучший observed development answer — lexical0.588983051@answerFPR0.387640449, но tokenFPR этой точки0.568080357: это **не допустимая token-точка** и не SpanF1-rescue.

## Полные кривые и все точки FPR≤.40

|Профиль|Всего thresholds|Token≤.40, все точки|Answer≤.40, все точки|Полная кривая|SVG token / answer|
|---|---:|---|---|---|---|
|frozen-TV0-e6|9106|[315 CSV](v7-evidence/parallel-token-answer-sweep/frozen-TV0-e6/token_level-all-FPR-le-0_40.csv)|[531 CSV](v7-evidence/parallel-token-answer-sweep/frozen-TV0-e6/pair_existence-all-FPR-le-0_40.csv)|[CSV](v7-evidence/parallel-token-answer-sweep/frozen-TV0-e6/all-thresholds.csv) / [JSON](v7-evidence/parallel-token-answer-sweep/frozen-TV0-e6/aggregate-curve.json)|[token](v7-evidence/parallel-token-answer-sweep/frozen-TV0-e6/token_level-F1-FPR.svg) / [answer](v7-evidence/parallel-token-answer-sweep/frozen-TV0-e6/pair_existence-F1-FPR.svg)|
|lexical-native-frozen|7759|[263 CSV](v7-evidence/parallel-token-answer-sweep/lexical-native-frozen/token_level-all-FPR-le-0_40.csv)|[445 CSV](v7-evidence/parallel-token-answer-sweep/lexical-native-frozen/pair_existence-all-FPR-le-0_40.csv)|[CSV](v7-evidence/parallel-token-answer-sweep/lexical-native-frozen/all-thresholds.csv) / [JSON](v7-evidence/parallel-token-answer-sweep/lexical-native-frozen/aggregate-curve.json)|[token](v7-evidence/parallel-token-answer-sweep/lexical-native-frozen/token_level-F1-FPR.svg) / [answer](v7-evidence/parallel-token-answer-sweep/lexical-native-frozen/pair_existence-F1-FPR.svg)|
|mixed-gbm-small-base-boundary|9932|[316 CSV](v7-evidence/parallel-token-answer-sweep/mixed-gbm-small-base-boundary/token_level-all-FPR-le-0_40.csv)|[564 CSV](v7-evidence/parallel-token-answer-sweep/mixed-gbm-small-base-boundary/pair_existence-all-FPR-le-0_40.csv)|[CSV](v7-evidence/parallel-token-answer-sweep/mixed-gbm-small-base-boundary/all-thresholds.csv) / [JSON](v7-evidence/parallel-token-answer-sweep/mixed-gbm-small-base-boundary/aggregate-curve.json)|[token](v7-evidence/parallel-token-answer-sweep/mixed-gbm-small-base-boundary/token_level-F1-FPR.svg) / [answer](v7-evidence/parallel-token-answer-sweep/mixed-gbm-small-base-boundary/pair_existence-F1-FPR.svg)|
|mixed-gbm-base-boundary|9874|[309 CSV](v7-evidence/parallel-token-answer-sweep/mixed-gbm-base-boundary/token_level-all-FPR-le-0_40.csv)|[494 CSV](v7-evidence/parallel-token-answer-sweep/mixed-gbm-base-boundary/pair_existence-all-FPR-le-0_40.csv)|[CSV](v7-evidence/parallel-token-answer-sweep/mixed-gbm-base-boundary/all-thresholds.csv) / [JSON](v7-evidence/parallel-token-answer-sweep/mixed-gbm-base-boundary/aggregate-curve.json)|[token](v7-evidence/parallel-token-answer-sweep/mixed-gbm-base-boundary/token_level-F1-FPR.svg) / [answer](v7-evidence/parallel-token-answer-sweep/mixed-gbm-base-boundary/pair_existence-F1-FPR.svg)|

Все curve CSV/SVG bytes сверены с SHA/size, опубликованными CI. Для всех4 профилей из aggregate counters восстановлен **точный native curve.json SHA**, а не только семантически похожий график. [Authentication](v7-evidence/parallel-token-answer-sweep/authentication.json) содержит terminal run/head/attempt, native artifact identity и bot-comment SHA frames.

## Счётчики, пороги и conditional uncertainty

Полная таблица20 строк со всеми TP/FP/FN/TN: [RESULTS](v7-evidence/parallel-token-answer-sweep/RESULTS.md). Unrounded pooled threshold, пять own-C thresholds, frozen decoder/source hashes, conditional CI и paired deltas: [result.json](v7-evidence/parallel-token-answer-sweep/result.json).

|Frozen профиль / цель / режим|F1 CI95|FPR CI95|Threshold(s)|
|---|---|---|---|
|token_level / honest|[0.4747202041056221, 0.6185749080211452]|[0.2869964941603486, 0.40880539579449715]|`{'0': 0.5824216765284478, '1': 0.7101926018875208, '2': 0.5413893778476608, '3': 0.4497153258311288, '4': 0.42970208561452095}`|
|token_level / development|[0.48101875513350256, 0.623695812477267]|[0.32038202068333244, 0.4402472553169444]|`0.5069516394812122`|
|pair_existence / honest|[0.5096130952380952, 0.6208428347747501]|[0.2905027932960894, 0.3904494382022472]|`{'0': 0.5065877251802273, '1': 0.38685904066596283, '2': 0.397537855068734, '3': 0.406790307475844, '4': 0.42970208561452095}`|
|pair_existence / development|[0.5159914712153518, 0.6235294117647059]|[0.34187853107344635, 0.4450871340114234]|`0.3435872090647594`|

Bootstrap:20000 whole-source draws, seed20261203, paired original frozen comparator. CI условны на моделях и выбранных policies, marginal, **не selection-corrected**, не simultaneous и не повторное обучение; budget по observed point не гарантирует population-FPR.

## Решение

Token-цель и answer-цель на измеренном FULL5 существуют, но основной SpanF1-вердикт wave6 этот sweep не меняет. Сохраняется официальная frozen token-подпись; новые точки — раздельные honest/development candidates. Неаутентифицированный reference0.694@0.304 не подтверждён этим sweep и не приписывается ни одному уровню.
**VAL закрыт: только complete eligible SpanF1>.372@actual tokenFPR≤.40 И новая прямая команда. Held закрыт.** Нет разрешения на произвольный production route/full551 refit/release. Human semantic/legal review не проводился; дословная цитата ≠ свободный пересказ.
