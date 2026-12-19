# P9 — document-grounded pair-existence: предрегистрация

P8 `.264264264 @ .370610119` — отрицательный candidate-head результат. Отдельный новый рычаг: **pair-level classifier**, а не новый кандидатный ranker: A targets — наличие gold span, по одному весу на пару, признаки mean и max 24 candidate features из P8 + log1p количества кандидатов (49 значений), в том числе прямой document lexical grounding. Logistic BCE, A-only standardization, L2=.001, Adam .01 на 400 deterministic шагах, zero init, float64. Это не повтор W7 66-feature gate: 49 признаков включают direct candidate-document отношения и иные агрегаты, другой optimizer target weighting и не suppress-only policy; детектор `.694/.304` остаётся неаутентифицированным.

Граница: один новый A-fit на fold; own-C проверяет именно forced emission для **неизменного frozen decoder/scorer**: если frozen output пуст и новая pair probability≥t, вернуть его top-1 с threshold 0; остальные ответы untouched. Grid `None,.1,.2,...,.9`, F1-max @ tokenFPR≤.40; tie-break отсутствие forcing, меньшая tokenFPR, больший threshold. Все C choices до T, train/VAL/held не пересекаются. FULL5 551/213, raw metrics и paired controls; adaptive TRAIN development, не blind. Не использовать этот результат как оценку неизвестного detector `.694/.304`.

## P9 FULL5 — результат

[CI 49842468392](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49842468392), job `153579520913`, [Checks 153580451205](https://github.com/Igorr112323/Smarty_Chumkov/runs/153580451205), head `4c6ec64a4c21be8551a7a3f59220f7e21a7d1f32`, SHA-256 `c7ce84703d425c8e7cfdcd630a96e30a248bb71944db5908d1efa165de742e32`; 413 passed/3 expected xfail. Generic заголовок check ошибочно P5; payload P9. Пять fit; C choices до T.

| fold | arm | pairs | span TP/FP/FN | token TP/FP/FN/TN | answer TP/FP/FN/TN | SpanF1 | tokenFPR |
|---:|---|---:|---|---|---|---:|---:|
| 0 | P9 | 111 | 16/20/22 | 883/975/497/1558 | 21/15/15/60 | 0.432432432 | 0.384919068 |
| 0 | frozen-TV0-e6 | 111 | 16/20/22 | 883/975/497/1558 | 21/15/15/60 | 0.432432432 | 0.384919068 |
| 0 | GBM-plus-small-fusion-FULL5 | 111 | 19/17/19 | 987/776/393/1757 | 23/13/13/62 | 0.513513514 | 0.306356099 |
| 1 | P9 | 110 | 8/26/27 | 484/1194/343/1599 | 15/19/17/59 | 0.231884058 | 0.427497315 |
| 1 | frozen-TV0-e6 | 110 | 5/18/30 | 365/755/462/2038 | 9/14/23/64 | 0.172413793 | 0.270318654 |
| 1 | GBM-plus-small-fusion-FULL5 | 110 | 7/29/28 | 458/1206/369/1587 | 14/22/18/56 | 0.197183099 | 0.431793770 |
| 2 | P9 | 110 | 15/18/36 | 1146/878/795/1788 | 20/13/27/50 | 0.357142857 | 0.329332333 |
| 2 | frozen-TV0-e6 | 110 | 15/18/36 | 1146/878/795/1788 | 20/13/27/50 | 0.357142857 | 0.329332333 |
| 2 | GBM-plus-small-fusion-FULL5 | 110 | 16/21/35 | 1087/918/854/1748 | 25/12/22/51 | 0.363636364 | 0.344336084 |
| 3 | P9 | 110 | 14/32/27 | 690/1268/579/1992 | 20/26/15/49 | 0.321839080 | 0.388957055 |
| 3 | frozen-TV0-e6 | 110 | 14/25/27 | 654/896/615/2364 | 18/21/17/54 | 0.350000000 | 0.274846626 |
| 3 | GBM-plus-small-fusion-FULL5 | 110 | 15/21/26 | 709/815/560/2445 | 18/18/17/57 | 0.389610390 | 0.250000000 |
| 4 | P9 | 110 | 22/24/26 | 1383/707/596/1481 | 28/18/17/47 | 0.468085106 | 0.323126143 |
| 4 | frozen-TV0-e6 | 110 | 22/24/26 | 1383/707/596/1481 | 28/18/17/47 | 0.468085106 | 0.323126143 |
| 4 | GBM-plus-small-fusion-FULL5 | 110 | 13/11/35 | 970/421/1009/1767 | 18/6/27/59 | 0.361111111 | 0.192413163 |
| pooled | P9 | 551 | 75/120/138 | 4586/5022/2810/8418 | 104/91/91/265 | 0.367647059 | 0.373660714 |
| pooled | frozen-TV0-e6 | 551 | 72/105/141 | 4431/4211/2965/9229 | 96/81/99/275 | 0.369230769 | 0.313318452 |
| pooled | GBM-plus-small-fusion-FULL5 | 551 | 70/99/143 | 4211/4136/3185/9304 | 98/71/97/285 | 0.366492147 | 0.307738095 |

`.367647059 @ .373660714`; Δ vs frozen F1 `−.001583710`, FPR `+.060342262`; vs GBM+small F1 `+.001154912`, FPR `+.065922619`. Парные pooled point differences, не confidence intervals; нового стабильного прироста относительно frozen не показано. C thresholds `None/.6/.8/.6/.7`; T forced `0/11/0/7/0`. Общее условие >.372 не выполнено, следующий рычаг.
