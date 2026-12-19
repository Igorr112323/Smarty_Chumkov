# PR #50 — диагноз двух оставшихся semantic failures до runtime-изменений

Исходный engine `0a7f9de18422195daf2f21b0502b3896fff31d35` (report-only HEAD `a500a67e4f15071a73df733de03643be9098e922`). Официальный CI [47235671470](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47235671470): 30/32, clean8/8, errors22/24; оба failures имеют один matched из двух gold. Oracle, frozen evaluator и candidate audit universe не меняются. Ниже — трасса существующего runtime, не новые quality measurements и не training data.

| Случай | Тип | Генерация и фильтры | Где ломается |
|---|---|---|---|
| `two_contradictions` (#10) | Неверная сущность + число в двух предложениях | Оба полных sentence candidates существуют, проходят precision; raw risks .860031476197358 (entity) и .9836094673250754 (number), выше соответствующих effective cuts .6375751605034461/.3018548712561147. Pair gate .9623770443673738 > .0029193536361599454. | **max_spans=1**, не порог/негенерация. Более высокий numeric candidate занимает единственное место. |
| `invented_details` (#27) | Два неподтверждённых утверждения: дата и покупка | Отдельные sentence candidates существуют: .8505395805546744 (number), .9340299730388655 (addition); оба проходят precision/порог. Составной candidate 26..78 получает .994419624616397; pair gate .993908681187553. | **Ranking + granularity + max1/NMS**. Составной span перекрывает два gold, но frozen greedy one-to-one matcher может засчитать его только одному. Простое max2 не устраняет предпочтение составного span. |

Это общий класс **несколько независимых ошибок в одном ответе / preference for compound candidates**, а не два новых семантических словаря. Лексика уже распознаёт оба утверждения; новые regex/факты/ID-правила здесь не нужны. Нельзя объявлять составной span двумя TP или менять evaluator.

## План перед обучением

1. Исправить D4: пять честно определённых признаков на каждый answer-token с offset mapping. `doc_overlap` — token-specific document lexical overlap, `uncertainty` — token-specific epistemic cue (не stem support); attention share/entropy/cosine вычисляются из frozen encoder. Lexical channels не называются model-derived.
2. Новая versioned feature schema инвалидирует старые heads/caches. Чистая head обучается **только в CI** на approved train registry, val выбирает модель/ensemble/пороги. Два независимых fit, pinned sklearn/NumPy/BLAS; encoder/tokenizer/schema bound by SHA.
3. Ensemble использует неизменённый lexical score плюс model-head score, не подменяет первый вторым. Val-only selection сравнит positive-margin per-type operating points и multi-span decoding; составные spans не переинтерпретируются. Semantic32 — только последующий контроль, не критерий выбора весов.
4. Если val-selected multi-span/ranking не исправит оба failures без clean регрессий, сохранить честный failure и план, не навязывать max2 или sentence-only ради acceptance.
5. Recall table по val: unreachable gold / reachable but filtered / score or selection misses. Это диагностика следующего цикла, **не candidate-generator правки этой сессии**.

Отдельно: M17 — **#24**, M8 ai_share — **#15**, M9 features — **#16**, D4 — #31. Модельный путь и synthetic source-mixture calibration не дают разрешения на held. M19/#26 остаётся CLOSED. Release M18/#25 требует реально опубликованного exe/паспорта; existing full-product release gate не будет незаметно ослаблен.
