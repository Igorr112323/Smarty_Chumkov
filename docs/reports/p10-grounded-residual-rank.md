# P10 — grounded residual pairwise ranking: предрегистрация

После отрицательных P8 (candidate BCE `.26426`) и P9 (pair-existence `.36765`, ниже frozen) третья гипотеза: сохранить frozen candidate logits как основу и обучить **pairwise relative ranking** на A с direct document features. Это иная цель и архитектура, чем P5 binary+quality MLP, P8 absolute BCE и W7 pairwise head без direct document signals. Новый 24-мерный linear residual к frozen logit; кандидаты/координаты unchanged. 16 исходных A-inner-OOF features плюс восемь P8 document features, A-only weighted mean/std. Для каждой положительной A пары — до 4 кандидатов с IoU≥.5 (сортировка по best-IoU и индексу) и до 8 IoU<.5 жёстких negatives (по lexical input score и индексу), все кросс-пары, равный суммарный вес каждой исходной пары. Минимизировать logistic pairwise loss + L2=.001, Adam(.01,.9,.999,1e-8), 400 шагов, zero init; 5 A-only fits, T не участвует.

Селекция own-C: score sigmoid(logit(frozen score) + β × residual logit), β∈`0,.25,.5,1`; thresholds `.00…1.00` и abstain, исходный decoder frozen max1; max C SpanF1 при tokenFPR≤.40, tie-break меньшая β, меньшая FPR, abstain, ранний threshold. Все пять C choices до оценки T. β=0 — полноценный контроль без нового влияния ranker, включая собственный C threshold. Frozen candidate scores взяты из прежних source-bound emissions; никакого переобучения encoder/teacher, новых данных или protected доступа. FULL5 adaptive TRAIN development, raw и парные point differences, не blind.

## P10 FULL5 — результат

[CI 49843853244](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49843853244), job `153584400347`, [Checks 153585101349](https://github.com/Igorr112323/Smarty_Chumkov/runs/153585101349), head `4688aa9d9bfcce4d5fbcd53de00dd1d8f46f3d5f`, SHA-256 `db520b882689403a6aa7bc0cfc312c10db3a90670b50739787307932f355ac58`. Generic заголовок check ошибочно P5; payload — P10. В CI 413 passed, 3 исторических ожидаемых xfail, 0 skip/deselection; пять A-only fit, все C policies до T.

| fold | arm | pairs | span TP/FP/FN | token TP/FP/FN/TN | answer TP/FP/FN/TN | SpanF1 | tokenFPR |
|---:|---|---:|---|---|---|---:|---:|
| 0 | P10 | 111 | 16/20/22 | 883/975/497/1558 | 21/15/15/60 | 0.432432432 | 0.384919068 |
| 0 | frozen-TV0-e6 | 111 | 16/20/22 | 883/975/497/1558 | 21/15/15/60 | 0.432432432 | 0.384919068 |
| 0 | GBM-plus-small-fusion-FULL5 | 111 | 19/17/19 | 987/776/393/1757 | 23/13/13/62 | 0.513513514 | 0.306356099 |
| 1 | P10 | 110 | 6/21/29 | 403/881/424/1912 | 11/16/21/62 | 0.193548387 | 0.315431436 |
| 1 | frozen-TV0-e6 | 110 | 5/18/30 | 365/755/462/2038 | 9/14/23/64 | 0.172413793 | 0.270318654 |
| 1 | GBM-plus-small-fusion-FULL5 | 110 | 7/29/28 | 458/1206/369/1587 | 14/22/18/56 | 0.197183099 | 0.431793770 |
| 2 | P10 | 110 | 13/20/38 | 1134/1077/807/1589 | 21/12/26/51 | 0.309523810 | 0.403975994 |
| 2 | frozen-TV0-e6 | 110 | 15/18/36 | 1146/878/795/1788 | 20/13/27/50 | 0.357142857 | 0.329332333 |
| 2 | GBM-plus-small-fusion-FULL5 | 110 | 16/21/35 | 1087/918/854/1748 | 25/12/22/51 | 0.363636364 | 0.344336084 |
| 3 | P10 | 110 | 14/31/27 | 875/1503/394/1757 | 20/25/15/50 | 0.325581395 | 0.461042945 |
| 3 | frozen-TV0-e6 | 110 | 14/25/27 | 654/896/615/2364 | 18/21/17/54 | 0.350000000 | 0.274846626 |
| 3 | GBM-plus-small-fusion-FULL5 | 110 | 15/21/26 | 709/815/560/2445 | 18/18/17/57 | 0.389610390 | 0.250000000 |
| 4 | P10 | 110 | 22/24/26 | 1383/707/596/1481 | 28/18/17/47 | 0.468085106 | 0.323126143 |
| 4 | frozen-TV0-e6 | 110 | 22/24/26 | 1383/707/596/1481 | 28/18/17/47 | 0.468085106 | 0.323126143 |
| 4 | GBM-plus-small-fusion-FULL5 | 110 | 13/11/35 | 970/421/1009/1767 | 18/6/27/59 | 0.361111111 | 0.192413163 |
| pooled | P10 | 551 | 71/116/142 | 4678/5143/2718/8297 | 101/86/94/270 | 0.355000000 | 0.382663690 |
| pooled | frozen-TV0-e6 | 551 | 72/105/141 | 4431/4211/2965/9229 | 96/81/99/275 | 0.369230769 | 0.313318452 |
| pooled | GBM-plus-small-fusion-FULL5 | 551 | 70/99/143 | 4211/4136/3185/9304 | 98/71/97/285 | 0.366492147 | 0.307738095 |

Выбранные own-C `(β,threshold)` по fold: `(0,.56)/(.5,.95)/(.25,.70)/(1,.94)/(0,.42)`. Pooled `.355000000 @ .382663690`; Δ vs frozen F1 `−.014230769`, FPR `+.069345238`; vs GBM+small F1 `−.011492147`, FPR `+.074925595`. Точечные paired differences, не доверительный интервал. Строгое условие >.372 не выполнено; без VAL/held.
