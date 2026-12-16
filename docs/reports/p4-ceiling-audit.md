# P4: аудит потолка — C-only dev, НЕ результат

## Доступность и provenance

Разрешённые W7 own-C members содержат порядки, gate, policy и seven-counts, но не собственную C candidate×gold IoU матрицу, C gold-границы или предсказанные spans. W7 A-inner-matrix содержит candidate coordinates и `qualities` как максимум IoU кандидата по всем gold; A-design содержит выбранный anchor на gold, а не все рёбра candidate×gold. Объединение по pair ID с cardinality из C не доказывает, что геометрия A — это candidate pool собственного C: источник и соответствие см. `tools/v7_ac_collect.py` (`load_C`, `A_facts`) и `spanver/v7_selection_repair.py`. Mixed C/T, VAL и held не открывались.

Следовательно **запрошенный C joint oracle не вычислен**: ни по фолдам, ни pooled. Аналогично настоящий C top-1, обе IoU-корзины и количественная оценка label noise недоступны. Seven-counts не восстанавливают привязку предсказаний или расстояния границ. Anchor не раскрывает полную IoU-матрицу; `qualities` нельзя подменять индивидуальным IoU каждого gold. Отсутствие данных в allowlist не доказывает их физическое отсутствие вне разрешённого объёма. Никакой новый gold или меняющийся протокол не использован.

## Доступный A-occurrence proxy, не C oracle

Связанные по pair ID A-occurrence факты сгруппированы по собственному C fold; числитель — число gold с индивидуальным anchor IoU≥.5 в A, знаменатель — число gold согласно C cardinality. Это **не** измерение C top-1 и не совместное оптимальное matching. Exact — число gold с exact A anchor. Идентичность A-представлений проверена существующим collector; не устанавливает равенство A и C пулов.

| C fold (группировка) | pairs | gold | A индивидуально ≥.5 | доля | A exact | без A anchor | C joint F1 | C top-1 | C IoU .5–.7 / ≥.7 |
|---:|---:|---:|---:|---:|---:|---:|---|---|---|
| 0 | 110 | 35 | 35 | 1.000 | 30 | 0 | N/A | N/A | N/A |
| 1 | 110 | 51 | 48 | .941 | 45 | 3 | N/A | N/A | N/A |
| 2 | 110 | 41 | 41 | 1.000 | 41 | 0 | N/A | N/A | N/A |
| 3 | 110 | 48 | 48 | 1.000 | 47 | 0 | N/A | N/A | N/A |
| 4 | 111 | 38 | 38 | 1.000 | 38 | 0 | N/A | N/A | N/A |
| pooled | 551 | 213 | 210 | .985915 | 201 | 3 | N/A | N/A | N/A |

CI [49808909878](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49808909878), job 153460412104 success, neutral check [153463558726](https://github.com/Igorr112323/Smarty_Chumkov/runs/153463558726), raw rows SHA-256 `92cfbaa71006ccbd3cc6a54158c6bb8769e3b9fd8804e7ec0a0b46d484dd9b7e`; core aggregate check 153461702868. Existing P1A3 aggregate also reports no pair with reused A anchor, but this does not establish C geometry, full edge set, or evaluator greedy matching. The A figures must not be promoted to a joint F1 ceiling.

## Noise и границы

Число не представленных A anchor (3) не является оценкой шума меток: возможны геометрия кандидатов и иные причины. Нет независимой повторной разметки или доступных C gold-границ; уровни шума и направления смещений неизвестны. Никакие записи не карантинизированы: критериев QC по сохранённым агрегатам недостаточно.
