# V5 Part2 — реальный paired verifier, отрицательный результат

[CI47485728162](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47485728162), source `57f6f8b92fe6123625595795559399d3f7c38f84`, artifact `15919467769` (`paired-verifier-candidate`,117089649B). Спецификация опубликована до fit: [#28/7432811538](https://github.com/Igorr112323/Smarty_Chumkov/issues/28#issuecomment-7432811538). Все качества и времена ниже — из этого CI; не локальные измерения.

## Фактическое обучение и воспроизведение

- Совместный `[CLS] document [SEP] candidate [SEP]` input, дообучен последний BERT block и свежая CLS classifier: **767497 trainable parameters**. Это не прежний frozen-encoder pooled MLP. Embeddings и первые2блока не изменились; последний блок изменился.
-8393original approved TRAIN candidates + TRAIN-derived synthetics,18428selected rows/18496windows до dedup;14678unambiguous joint inputs,6049positive.126conflicting identical encoded inputs quarantined. Label=max inclusiveIoU≥.5 к исходным TRAIN gold, **не независимая NLI-разметка**. Ни val,ни dev не участвуют в fit/epochs/sampling.
- AdamW2epochs/seed0/dropoutoff. Weighted TRAIN loss .5208612624905351 → .46859207293790356. Второй fit в свежем процессе повторил learned tensors **точно**: `5fd4fa82ac37f34881a91809228c7b7c82cb8a719ee931c541c7a6f247e5b47e`. TRAIN coordinates/encoded inputs/learned safetensors/compiled model сохранены в CI artifact,не Git.
- Eager/compiled max abs difference0; actual val runtime полностью повторил cached selection. Val candidate-label AUC .7497183458781734,logloss .4290219106372831,1750candidates/87positive; это не SpanF1,не NLI accuracy и не held.
- На val+declareddev обработаны1918surviving candidate rows/1934windows/1909unique joint inputs/228batch forwards. Это измеренные счётчики,не предположение о дешёвой обработке «десятков кандидатов».

## Все15свободно выбранных operating points при tokenFPR≤.35

Поиск без прежнего F1/dev-floor. Таблица — лучшие **наблюдаемые** cut policies каждого blend,не глобальный многомерный оптимум. Полные threshold curves/stability/Pareto и type tables сохранены в исходном `paired-training.json` и artifact; thresholds/полные матрицы всех15cells также в локальном CI receipt.

| α | β | Span TP/FP/FN | SpanF1 | Precision | Recall | TokenFPR | Dev old/multi |
|---:|---:|---|---:|---:|---:|---:|---|
|0.05|0.0|24/43/25|0.413793103|0.358208955|0.489795918|0.285050798|28/28 + 18/20|
|0.05|0.05|24/43/25|0.413793103|0.358208955|0.489795918|0.295210450|28/28 + 18/20|
|0.05|0.1|21/43/28|0.371681416|0.328125000|0.428571429|0.338461538|28/28 + 18/20|
|0.05|0.25|19/36/30|0.365384615|0.345454545|0.387755102|0.295500726|28/28 + 15/20|
|0.05|0.5|18/34/31|0.356435644|0.346153846|0.367346939|0.339912917|28/28 + 10/20|
|0.1|0.0|26/44/23|0.436974790|0.371428571|0.530612245|0.298403483|28/28 + 18/20|
|0.1|0.05|25/45/24|0.420168067|0.357142857|0.510204082|0.316400581|28/28 + 18/20|
|0.1|0.1|16/19/33|0.380952381|0.457142857|0.326530612|0.190711176|28/28 + 11/20|
|0.1|0.25|19/36/30|0.365384615|0.345454545|0.387755102|0.295500726|28/28 + 15/20|
|0.1|0.5|18/27/31|0.382978723|0.400000000|0.367346939|0.287082729|28/28 + 8/20|
|0.25|0.0|22/34/27|0.419047619|0.392857143|0.448979592|0.230769231|28/28 + 15/20|
|0.25|0.05|17/19/32|0.400000000|0.472222222|0.346938776|0.188679245|28/28 + 11/20|
|0.25|0.1|22/48/27|0.369747899|0.314285714|0.448979592|0.342525399|28/28 + 15/20|
|0.25|0.25|19/35/30|0.368932039|0.351851852|0.387755102|0.274020319|28/28 + 12/20|
|0.25|0.5|15/18/34|0.365853659|0.454545455|0.306122449|0.233671988|27/28 + 4/20|

**Решение:** лучший overall — α.1/β0,retained26/44/23,F1 .4369747899159664. Лучший β>0 — α.1/β.05,25/45/24,F1 .42016806722689076,tokenFPR .3164005805515239. Gain **−.016806722689075626** вместо требуемого≥+.015. Paired verifier **не принят**. `all_pass=true` обозначает завершение fit/repeat/export/search/runtime integrity,а не quality/semantic/speed/deployment acceptance.

## Действительная CI стоимость, исходные timers/gates

| Вариант | Warm1k max | Cold50k | Warm50k max | Warm both2M |
|---|---:|---:|---:|---:|
|Baseline HF|0.052134063s|1.744133526s|0.289434830s|9.882273655s|
|Paired HF+auxiliary|0.132293040s|1.953171629s|0.281442657s|10.563346003s|

У обоих warm1k≤.03 и cold50k≤1 **FAIL**; исходные .025/.8/45 gates не изменены. Ни один bad scenario не исключён. Это source57f6f8b **до** последующего fail-closed исправления a0020eb для auxiliary same-stat/membership invalidation; стоимость every-call auxiliary SHA этим двум warm-series ещё не приписывается. Part3CI47488751524 отдельно повторно измеряет **тот же fit** на current integrity code,не переобучает и не выбирает удачный timing.

После Part2 edits: **725CI regressions passed/0failed/0skipped**; четыре feature-meaning tests PASS. Отдельные reference/current instances:154pairs/8900tokens/3525candidates,byte exact,оба digest `eb242f7cb0033f57a0d6c5733458a1db4e4127773a7cce57f4d0d97a5ead4031`. Это same-run equality; не выдуманное доказательство побитовой переносимости между разным CI железом. Новый blind semantic32 ещё не запускался,held не открыт. Далее — Part3 по заранее опубликованной спецификации [#28/7433097710](https://github.com/Igorr112323/Smarty_Chumkov/issues/28#issuecomment-7433097710).

[Машиночитаемый срез](model-session-v5-part2-ci.json). В нём все15cells/численные matrix/policy,обе полные timing-series,fit/repeat/SHA и источники.
