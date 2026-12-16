# P5: two-head candidate ranker — регистрация реализации

Предрегистрация `dceb263` неизменна. До нового T-измерения: own-A input16 features и saved per-candidate best-IoU, shared 24 tanh, binary BCE + sigmoid-quality MSE с 1:1 и сохранёнными pair-normalized весами; Adam .01, β=(.9,.999), ε=1e-8, 400 шагов, seed 20261203+fold, float64, без остановки. Реализация на NumPy: RandomState uniform ±.25 для первого слоя и ±1/√24 для голов, bias ноль; Adam без weight decay. Сохранённый C grid 12 configurations, thresholds .00…1.00 и abstain; C F1 при tokenFPR≤.40, исходный tie-break ≤.38 / меньшая FPR / abstain / индекс. Финальная оценка только binary head. Никаких новых encoder/lexical/IDF fit; A/C/T раздельны по исходному DAG. Это **candidate IoU-quality supervision**, а не отрицательный boundary head для предсказания отдельных границ.

После pooled C-аудита P4 все 551 TRAIN pair уже участвовали в aggregate geometry audit как C других folds; FULL5 здесь — adaptive TRAIN development, не новый слепой тест. Frozen и GBM+small — сохранённые same-pair FULL5 controls.

На момент регистрации новый FULL5 не выполнен; metrics и paired contrasts отсутствуют. Held закрыт; VAL по команде только при выполнении условия >.372 @ tokenFPR≤.40.
