# Precision-кампания: пять ложных тревог устранены, полная цель ещё не достигнута

Проект 117812, УМНИК, договор №20478ГУ/2026. Кампания начата 03.12.2026; точные UTC timestamps находятся в provenance Actions.
Проверенный engine source **`0a7f9de18422195daf2f21b0502b3896fff31d35`**, [draft PR #50](https://github.com/Igorr112323/Smarty_Chumkov/pull/50), рабочая ветка `arena/a09b0669-smarty-chumkov`. Только PR/Actions; merge в main и публикация Release не выполнялись.

## Итог без подмены приёмки

- **Semantic 30/32: errors22/24, clean8/8** ([47235671470](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47235671470)). Все пять прежних clean false alarms исчезли, пойманные 22 ошибки сохранены. Минимум clean≥7/8 при errors≥22/24 выполнен; **две ошибки остаются, 32/32 нет**.
- Val **SpanF1=0.40336134453781514**, **tokenFPR=0.2775036284470247** ([47235671285](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47235671285)). **Цель сессии SpanF1≥.42 НЕ достигнута**, хотя FPR≤.35 выполнен. До .42 не хватает 0.016638655462184848 абсолютного F1; это не округляется в успех. Val TP:25→24, FP:62→46 — снижение FP не было бесплатным по recall, один прежний val TP потерян.
- Независимый synthetic-dev **28/28**, clean14/14 + errors14/14, отдельный enforced CI job. Это development/rule set, не доказательство обобщения и не acceptance32.
- Span-confidence default теперь эмпирическая, монотонная, без нулей при risk≥.7; configs и actual runtime сверены независимым CI. Это **не ai_share** и не принятая transformer/model-head calibration.
- Обычный [CI](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47235671395) и [ZIP](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47235671374) зелёные. Semantic/val/overall benchmarks остаются честно красными; product gates и targets не ослаблялись. M19/#26 **CLOSED**, остальные issues не закрывались по unit/policy green.

## Обязательный порядок и независимость данных

1. Пять case studies опубликованы в [#28 ДО runtime-правок](https://github.com/Igorr112323/Smarty_Chumkov/issues/28#issuecomment-7395135410), исходный [диагноз](precision-diagnosis-2026-12-03.md) зафиксирован в `458af84628b41acdb60c1ec5bb7ced8a0dab559a`.
2. В том же pre-runtime commit заранее зафиксированы **28 новых synthetic-dev вариаций**, 14 clean/14 error, и gold raw offsets. SHA `b8e8a0d933e2878dbb220abee7548091ac2364d08ae5c4e0120b4ddf35a91707`; [fixture](https://github.com/Igorr112323/Smarty_Chumkov/blob/458af84628b41acdb60c1ec5bb7ced8a0dab559a/tests/fixtures/semantic_dev_v1.json). Они не входят в ranker training.
3. По одному типу: числа → сущности → существенные добавления → явные инверсии. **Полный semantic + frozen train/val CI завершался и разбирался после каждого типа, до следующего engine push**. Затем thresholds+margin/confidence. Никаких acceptance-ID правил или fact tables не добавлено.
4. Все model/threshold/hyperparameter решения — train/val; новый semantic-dev разрешён только для разработки правил. Acceptance32 — неизменный контроль, не tuning data. Held не открывался: held-acceptance jobs skipped. Head и ai_share оставлены на следующую сессию.

Approved data-v4.1.0: train2584/val150; train SHA `9d435b3a0cf6663bf2b6b17d304dd3e3a87248446dba63dd140b7d54b46fa00a`, val SHA `d2f1bccdbbe822792b8c78ced7380c5ca4518c484d25b76d71b7a344f75016e6`. Acceptance oracle SHA `d1609096e8d5cc03b9073f114dd6ba0e50ba35d7a14a91de17011f0c2be6f32e`. Protocol1.0.0, evaluator, acceptance fixture, `audit-candidates-v1` и boundary config не изменены.

## Шаг → semantic → SpanF1 → tokenFPR

Все performance figures ниже — соответствующие CI reports, не локальные оценки. Предыдущий цикл подробно описан [отдельно](d1-engine-2026-12-03.md).

| Шаг / source | Semantic (errors; clean) | Val span TP/FP/FN/TN | Val SpanF1 | TokenFPR | Semantic / train-val Actions |
|---|---|---|---:|---:|---|
| Исходный baseline `55692b8` | 8/32 (0/24;8/8) | 18/45/31/null | .32142857142857145 | .30217706821480406 | [47205743123](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47205743123) / [47205743218](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47205743218) |
| Предыдущая сессия `87d0151` | 25/32 (22/24;3/8) | 25/62/24/null | .36764705882352944 | .33381712626995647 | [47219504561](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47219504561) / [47219504824](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47219504824) |
| До precision `458af84` | 25/32 (22/24;3/8) | 25/62/24/null | 0.36764705882352944 | 0.33381712626995647 | [47224942746](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47224942746) / [47224942795](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47224942795) |
| 1.2a Числа `f0d596c` | 26/32 (22/24;4/8) | 25/60/24/null | 0.373134328358209 | 0.3251088534107402 | [47225430210](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47225430210) / [47225430208](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47225430208) |
| 1.2b Сущности `a612dc8` | 28/32 (22/24;6/8) | 25/59/24/null | 0.37593984962406013 | 0.3213352685050798 | [47227597600](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47227597600) / [47227597569](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47227597569) |
| 1.2c Содержательные добавления `eaa4c18` | 29/32 (22/24;7/8) | 24/50/25/null | 0.3902439024390244 | 0.2934687953555878 | [47229623495](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47229623495) / [47229623502](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47229623502) |
| 1.2d Явные инверсии `b54a5eb` | 30/32 (22/24;8/8) | 24/50/25/null | 0.3902439024390244 | 0.2934687953555878 | [47233000437](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47233000437) / [47233000389](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47233000389) |
| 1.3–1.4 Per-type + confidence `0a7f9de` | 30/32 (22/24;8/8) | 24/46/25/null | 0.40336134453781514 | 0.2775036284470247 | [47235671470](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47235671470) / [47235671285](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47235671285) |

Итого SpanF1 к предыдущей сессии **+0.0357142857142857**, к исходному baseline **+0.08193277310924368**. На этапе явных инверсий val-прирост нулевой — это раскрыто, а не подменено semantic улучшением. Пер-type point дополнительно убрал val FP, но .42 не достигнут.

### Отдельный dev/control, без смешения знаменателей

| Шаг | Synthetic-dev (errors;clean) | Semantic span TP/FP/FN/TN |
|---|---|---|
|До precision|17/28 (14/14;3/14)|24/5/2/null|
|1.2a Числа|19/28 (14/14;5/14)|24/4/2/null|
|1.2b Сущности|23/28 (14/14;9/14)|24/2/2/null|
|1.2c Содержательные добавления|26/28 (14/14;12/14)|24/1/2/null|
|1.2d Явные инверсии|28/28 (14/14;14/14)|24/0/2/null|
|1.3–1.4 Per-type + confidence|28/28 (14/14;14/14)|24/0/2/null|

## Raw matrices каждого этапа

`F1=2TP/(2TP+FP+FN)`, `FPR=FP/(FP+TN)`. SpanTN/FPR=null. Pair — именно `pair_existence`, не legacy localization-aware score. Fragment — неизменный candidate universe `audit-candidates-v1`. Ни один FP не исчез из evaluator: меняются только product predictions.

| Шаг | Split | Уровень | TP/FP/FN/TN | F1 | FPR |
|---|---|---|---|---:|---:|
|До precision|train|span_level|1729/332/211/null|0.8642839290177455|null|
|До precision|train|token_level|36458/7101/7411/62964|0.8340119870064511|0.10134874759152215|
|До precision|train|pair_existence|1791/270/17/506|0.9258206254846213|0.3479381443298969|
|До precision|train|fragment_candidate_level|1698/321/2717/28741|0.5278209511967672|0.011045351317872135|
|До precision|val|span_level|25/62/24/null|0.36764705882352944|null|
|До precision|val|token_level|963/1150/556/2295|0.5302863436123348|0.33381712626995647|
|До precision|val|pair_existence|40/47/6/57|0.6015037593984962|0.4519230769230769|
|До precision|val|fragment_candidate_level|25/58/60/1231|0.2976190476190476|0.04499612102404965|
|1.2a Числа|train|span_level|1729/330/211/null|0.8647161790447612|null|
|1.2a Числа|train|token_level|36458/7081/7411/62984|0.8342028189639392|0.10106329836580319|
|1.2a Числа|train|pair_existence|1791/268/17/508|0.9262994569433669|0.34536082474226804|
|1.2a Числа|train|fragment_candidate_level|1698/320/2717/28742|0.5279030001554484|0.011010942123735462|
|1.2a Числа|val|span_level|25/60/24/null|0.373134328358209|null|
|1.2a Числа|val|token_level|963/1120/556/2325|0.5347029428095502|0.3251088534107402|
|1.2a Числа|val|pair_existence|40/45/6/59|0.6106870229007634|0.4326923076923077|
|1.2a Числа|val|fragment_candidate_level|25/56/60/1233|0.30120481927710846|0.04344453064391001|
|1.2b Сущности|train|span_level|1729/325/211/null|0.8657986980470707|null|
|1.2b Сущности|train|token_level|36458/7006/7411/63059|0.8349192172489208|0.09999286376935702|
|1.2b Сущности|train|pair_existence|1791/263/17/513|0.9274987053340238|0.3389175257731959|
|1.2b Сущности|train|fragment_candidate_level|1698/316/2717/28746|0.5282314512365842|0.010873305347188769|
|1.2b Сущности|val|span_level|25/59/24/null|0.37593984962406013|null|
|1.2b Сущности|val|token_level|963/1107/556/2338|0.5366397325160212|0.3213352685050798|
|1.2b Сущности|val|pair_existence|40/44/6/60|0.6153846153846154|0.4230769230769231|
|1.2b Сущности|val|fragment_candidate_level|25/55/60/1234|0.30303030303030304|0.04266873545384019|
|1.2c Содержательные добавления|train|span_level|1720/301/220/null|0.8684675586972986|null|
|1.2c Содержательные добавления|train|token_level|36363/6721/7506/63344|0.836382873506377|0.09592521230286163|
|1.2c Содержательные добавления|train|pair_existence|1783/238/25/538|0.9313136589187777|0.30670103092783507|
|1.2c Содержательные добавления|train|fragment_candidate_level|1690/295/2725/28767|0.528125|0.01015071227031863|
|1.2c Содержательные добавления|val|span_level|24/50/25/null|0.3902439024390244|null|
|1.2c Содержательные добавления|val|token_level|951/1011/568/2434|0.546394714162597|0.2934687953555878|
|1.2c Содержательные добавления|val|pair_existence|39/35/7/69|0.65|0.33653846153846156|
|1.2c Содержательные добавления|val|fragment_candidate_level|24/47/61/1242|0.3076923076923077|0.03646237393328161|
|1.2d Явные инверсии|train|span_level|1718/302/222/null|0.8676767676767677|null|
|1.2d Явные инверсии|train|token_level|36342/6731/7527/63334|0.8360056129373605|0.09606793691572112|
|1.2d Явные инверсии|train|pair_existence|1781/239/27/537|0.9305120167189133|0.3079896907216495|
|1.2d Явные инверсии|train|fragment_candidate_level|1690/296/2725/28766|0.5280424933604124|0.010185121464455302|
|1.2d Явные инверсии|val|span_level|24/50/25/null|0.3902439024390244|null|
|1.2d Явные инверсии|val|token_level|951/1011/568/2434|0.546394714162597|0.2934687953555878|
|1.2d Явные инверсии|val|pair_existence|39/35/7/69|0.65|0.33653846153846156|
|1.2d Явные инверсии|val|fragment_candidate_level|24/47/61/1242|0.3076923076923077|0.03646237393328161|
|1.3–1.4 Per-type + confidence|train|span_level|1708/295/232/null|0.8663454222673092|null|
|1.3–1.4 Per-type + confidence|train|token_level|36325/6675/7544/63390|0.836316752811705|0.09526867908370798|
|1.3–1.4 Per-type + confidence|train|pair_existence|1773/230/35/546|0.9304644450275519|0.2963917525773196|
|1.3–1.4 Per-type + confidence|train|fragment_candidate_level|1681/288/2734/28774|0.5266290726817042|0.009909847911361916|
|1.3–1.4 Per-type + confidence|val|span_level|24/46/25/null|0.40336134453781514|null|
|1.3–1.4 Per-type + confidence|val|token_level|947/956/572/2489|0.5534774985388662|0.2775036284470247|
|1.3–1.4 Per-type + confidence|val|pair_existence|38/32/8/72|0.6551724137931034|0.3076923076923077|
|1.3–1.4 Per-type + confidence|val|fragment_candidate_level|24/44/61/1245|0.3137254901960784|0.03413498836307215|

Final out-of-universe predictions: train34, val2; они отдельно раскрыты и всё равно учтены в span/token/pair. Semantic final matched24/predicted24/gold26, span24/0/2/null — не 32/32 case acceptance.

## Пять false-alarm case studies: ДО исправления

Ниже воспроизведён обязательный предварительный разбор, а не дополнительный acceptance tuning. Все пять были sentence/clause/whole candidates, не numeric/entity atoms. Исторические risks — diagnostic replay прежних committed weights; текущие quality counts находятся только в CI-таблицах выше.

| Случай | Выбранный candidate [inclusive] | Risk | Pair probability | Runtime type / confidence | Правило генерации |
|---|---|---:|---:|---|---|
| 3 faithful_paraphrase | `Париж является столицей Франции.` [0,31] | 0.9801696452769222 | 0.9800353133762669 | unsupported_addition / 0.5042 | sentence + legacy clause + whole; claims sentence/clause; duplicate coordinates deduped |
| 4 faithful_number | `Завод в 2024 году произвёл 1200 деталей.` [0,39] | 0.995459512005042 | 0.9836237985512921 | number / 0.8865 | sentence + legacy clause + whole; claims sentence/clause; duplicate coordinates deduped |
| 5 uncertainty_preserved | `запуск состоится в мае.` [10,32] | 0.7332410764116681 | 0.003301057565783963 | unsupported_addition / 0.0 | post-comma clause: module.CLAUSE_RE + claims.CLAUSE_BREAK_RE; uncertainty prefix stays outside span |
| 6 supported_partial | `Пушкин родился в Москве.` [0,23] | 0.6180927055147739 | 0.2880968468688077 | unsupported_addition / 0.0 | sentence + legacy clause + whole; claims sentence/clause; duplicate coordinates deduped |
| 31 causal_paraphrase_supported | `Дождь привёл к подъёму воды в реке.` [0,34] | 0.9731843205101898 | 0.9824735464707967 | unsupported_addition / 0.3296 | sentence + legacy clause + whole; claims sentence/clause; duplicate coordinates deduped |



### 3. faithful_paraphrase
Документ: Столица Франции — Париж.
Ответ: Париж является столицей Франции.

Полный stem-content overlap=1, обе сущности поддержаны (aligned/global name_missing=0), нет числа/негации/scope change. Но перестановка именной конструкции дала order_inversions=.5 и exact_fragment=0; HGB всё равно дал .98. Ошибка отбора/scorer: ни новая сущность, ни противоречие не доказаны. Удалять генератор сущностей недостаточно: выбран весь ответ.

### 4. faithful_number
Документ: В 2024 году завод выпустил 1200 деталей.
Ответ: Завод в 2024 году произвёл 1200 деталей.

2024 и1200 уже в исходном факте; aligned_number_missing=changed=0. Лексический synonym «произвести/выпустить» не нормализован; name_missing=1 ошибочно из-за sentence-initial «Завод» против нижнего регистра в документе. Выбран whole claim, НЕ числовой atom (атомы ≈.000412). Требуется локальная совместимость числа/его роли и контекста, а не глобальный запрет всех числовых claims.

### 5. uncertainty_preserved
Документ: Возможно, запуск состоится в мае.
Ответ: Возможно, запуск состоится в мае.

Документ и ответ дословно совпадают. Whole risk=.041007, однако post-comma clause имеет risk=.733241 и проходит очень низкий pair gate (.003301>.002919). У clause exact_normalized_fragment=1, content recall=1, но нет veto поддержанного фрагмента. Модальная оговорка слева за границей candidate теряется; uncertainty не может считаться снятой, когда она сохраняется в полном предложении.

### 6. supported_partial
Документ: Пушкин родился в Москве в 1799 году.
Ответ: Пушкин родился в Москве.

Ответ — поддержанное подмножество факта: content recall=1, word/bigram recall=1, name_missing=0; лишняя дата в документе снижает precision/Jaccard до.6 и length ratio до.5714, хотя факт не инвертирован. Модель трактует неполноту формулировки как ложь. Нужен односторонний entailment/subset, не равенство длин.

### 31. causal_paraphrase_supported
Документ: Из-за дождя вода в реке поднялась.
Ответ: Дождь привёл к подъёму воды в реке.

Rain/river-level causal paraphrase: content recall=.4, Jaccard=.25 из-за разных словоформ/дериваций и причинной конструкции. Sentence-initial «Дождь» ошибочно попадает в capital-name features (name_missing=1), хотя это общее существительное. Ни отсутствующая именованная сущность, ни явная инверсия причинности не доказаны. Решение должно проверяться на отдельном dev с другими причинами/объектами, не через таблицу этой фразы.


Нынешние обобщённые механизмы: локальный numeric fact support; entity aliases/поддержанное подмножество без fact tables; сохранённый модальный контекст и substantiveness; морфология/направленная причинность вместо capital-word и bag-of-words инверсий. После каждого — CI, а не исправление acceptance строк.

**D1.3 закрыт как исследованный без выигрыша:** val выбрал snap=none/max1; вероятно, sentence/clause candidates уже давали подходящие границы, а узким местом был отбор, не snapping, поэтому повторного тюнинга границ не было.

## Правила и per-type operating point

- Число должно совпасть в совместимом локальном окне и с поддержанным нечисловым predicate/arguments/operators; одного глобального вхождения цифр недостаточно. N/overlap выбраны val, изменённые числа/единицы не лицензируются совпадением других цифр.
- Сущность должна встречаться в документе или быть тем же referent в общей аббревиатуре/написании (РФ/Россия и т.п.). Имя само по себе не доказывает всё утверждение; направленные role swaps не подавляются.
- Unsupported addition требует ≥2 meaningful words и недостаточной lexical support. Вводные/эпистемические отказы не world assertions; отдельная позитивная фраза после отказа остаётся кандидатом. Decimal protection касается только внутреннего evidence index, не frozen tokenization/candidates/boundaries.
- Contradiction/scope — только согласованная с фактом негация, антоним, квантор/модальность либо явная инверсия аргументов/причины; различие формулировок, возвратный глагол или moved adjunct сами по себе не доказательство.

Default fresh decision: **`score >= threshold[type] + margin`**, затем прежний risk-first NMS/max1; общего scalar fallback в этом режиме нет. Raw ranker/scalar sweep сохранены отдельно для воспроизведения. Val exhaustive joint search — по наблюдаемым score breakpoints допускаемых типов; для <10/одноклассовых наблюдений сохраняется ранее val-selected pooled effective cut, а не выдуманный rare-type estimate.

| Precision type | Base threshold | Margin | Effective cut | Val observations / correct / learned |
|---|---:|---:|---:|---|
|number|0.2918548712561147|0.01|0.3018548712561147|43 / 12 / True|
|entity|0.6275751605034461|0.01|0.6375751605034461|23 / 5 / True|
|unsupported_addition|0.2898505490578547|0.01|0.2998505490578547|86 / 14 / True|
|contradiction|0.28985054905785473|0.01|0.29985054905785474|0 / 0 / False|
|scope|0.28985054905785473|0.01|0.29985054905785474|0 / 0 / False|

Margin и base не раздельно статистически идентифицируемы на конечной val score grid: не приписываем offset отдельный прирост или гарантию precision. Дополнительные параметры/порог не подбирались по acceptance32. Recheck `committed_config_verified=True`; raw scratch refit/repeat/bundled reproduction `True/True/True`. Raw weight SHA `372691ae7d7a32cb4dd977f67388621450d71bd81b8757397034a44e80dd474d`, pair gate .0029193536361599454.

Среда CI: Python `3.11.18 (main, Oct 26 2026, 02:48:47) [GCC 11.4.0]`, platform `Linux-6.8.0-1073-azure-x86_64-with-glibc2.35`. Config SHA256: precision `1f05c166c6386f17ec39634c7fc43b7971dfed78982d543a7f393f0f1103b6d3`, per-type `f77904102fa2a81f9ec943be997679bf7cde7b980ee27215f5282e9b8f5ff7dd`, confidence `531fc9d2b4ace375ef9271da8eaaecad4de1f6b1fb7ad54c91c6a31a72d22179` (canonical JSON из воспроизведённого CI payload).

## Эмпирическая span-confidence (M15/#22)

[47235671285](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47235671285) воспроизвёл PAVA по correctness **выданных val spans**, где label берётся prefix-delta неизменного greedy IoU matcher. Actual default runtime совпал с выбранным point и confidence (`runtime_matches=True`). Monotonic=True, risk≥.7 nonzero=True, committed calibration verified=True.

Raw score остаётся модельным ранжирующим score, не обещанием вероятности. Confidence — наблюдаемая span precision, поэтому она может быть существенно ниже risk. Для sparse bins используется всего **одно** prior observation измеренной train precision, распределённое по val sample; raw counts/unsmoothed precision показаны отдельно. Ручных calibration points нет; legacy .98 transform удалён. Исторические explicit/model experiments получают помеченный в коде uncalibrated raw-score fallback, не неподходящую им lexical calibration. Отсутствующая head не объявлена принятой.

| Risk range | Correct / n | Empirical precision | Confidence after tiny train prior |
|---|---|---:|---:|
|0.2999–0.9379|19/60|0.31666666666666665|0.32421672655336237|
|0.9401–0.9799|3/6|0.5|0.5049679002622827|
|0.9813–0.9966|2/4|0.5|0.5049679002622827|

| Brier diagnostic | Значение |
|---|---:|
|train_raw|0.0741239412031953|
|train_calibrated|0.27695906146779853|
|val_raw|0.4121816557142857|
|val_calibrated_in_sample|0.2212426914285712|
|val_conditional_loo|0.2432221802857142|

Train Brier после val calibration хуже: fitted scorer оптимистичен на своём train; это не скрывается. Val in-sample Brier не независимая приёмка. Conditional LOO удаляет только calibration observation, НЕ повторяет threshold/model selection; ни это, ни synthetic-dev не заменяет held. ai_share (M8/#15) не тронут, head (M17/#24) — следующая сессия.

## Поставка / M18

- [Python ZIP CI](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47235671374): **277383 bytes ≤600000**, 60 entries, pin/CRC/determinism/smoke green; SHA256 **`64b70fddf529178ea6011454d5ee722cedfe9430644f19c7ae29c76d596e9dcf`**. Удалённых baseline entries: 0. CLI/web/API/model-features/scoring сохранены; inventory accepted_head_available=False, M9_quality_accepted=False. Наличие файлов не подменяет принятые пять transformer channels/head.
- [Windows-latest CI](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47235671375): **7219420 bytes ≤9000000**, две byte-identical сборки; SHA256 **`060fa34aa3892533e20ed9b7a279529da648f5a1d93eb631d7f4a6de84378626`**. Измерено OS **Windows 10.0.26100**, AMD64, build26100; `--version` → `spanver 0.2.0` exit0; standalone verify вне checkout с очищенным Python environment → exit0. `windows-exe` artifact содержит exe.json с stdout/stderr/OS/version/launch и SHA256SUMS.
- **M18/#25 не закрыт:** actual Release не опубликован, условие SHA256 именно в Release ещё не выполнено. Release-notes formatter теперь выводит реальные file/bytes/SHA256 и прикладывает SHA256SUMS, но existing same-SHA all-M1–M20 release gate не ослаблен и не обходился частичным релизом.
- **Model-mode smoke явно отложен до принятого model_head (M17/#24)**; `model_backend_verified=False`. Windows runner не выдаётся за ручной прогон на клиентской Windows10.

### Два speed gates, не один

[47235671355](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47235671355): lexical=True, model=False; model не измерен из-за missing/incompatible head, не «прошёл». Метод — отдельный процесс, cold отдельно, gate по max warmed sample; 10k диагностический.

| Scenario | Lexical cold, s | Lexical warmed max, s | Limit, s | Model |
|---|---:|---:|---:|---|
|answer-1000|0.043513626999981625|0.01912830999998505|0.025|missing_or_incompatible_artifact|
|answer-10000|0.14620147300001918|0.14470395899996902|null|missing_or_incompatible_artifact|
|answer-50000|0.08836605400000508|0.07290628599997717|0.8|missing_or_incompatible_artifact|
|answer-2000000|2.761876921999999|2.7084409489999643|45.0|missing_or_incompatible_artifact|
|document-2000000-short-answer|2.310351345000015|2.3171988709999596|45.0|missing_or_incompatible_artifact|
|document-2000000-answer-2000000|5.0437206849999825|5.005395139000029|45.0|missing_or_incompatible_artifact|

## Честные статусы всех #8–#27

Val — development, не held acceptance M1–M6. Зелёные unit/policy/packaging не закрывают качество продукта.

| Issue / метрика | Факт этого CI snapshot | Статус |
|---|---|---|
|[#8](https://github.com/Igorr112323/Smarty_Chumkov/issues/8) M1|val SpanF1 0.40336134453781514 <.55; также <.42 сессии|OPEN, не принято|
|[#9](https://github.com/Igorr112323/Smarty_Chumkov/issues/9) M2|val tokenF1 0.5534774985388662; target≥.58|OPEN, val не held|
|[#10](https://github.com/Igorr112323/Smarty_Chumkov/issues/10) M3|val pairF1 0.6551724137931034; target≥.65|OPEN, val не held|
|[#11](https://github.com/Igorr112323/Smarty_Chumkov/issues/11) M4|val tokenFPR 0.2775036284470247 ≤.35|OPEN, val only|
|[#12](https://github.com/Igorr112323/Smarty_Chumkov/issues/12) M5|val pairFPR 0.3076923076923077; target≤.30|OPEN, val only|
|[#13](https://github.com/Igorr112323/Smarty_Chumkov/issues/13) M6|val fragmentFPR 0.03413498836307215 ≤.20|OPEN, val only|
|[#14](https://github.com/Igorr112323/Smarty_Chumkov/issues/14) M7|30/32 = errors22/24 + clean8/8|OPEN, 32/32 нет|
|[#15](https://github.com/Igorr112323/Smarty_Chumkov/issues/15) M8|ai_share calibration не менялась|OPEN, NEXT SESSION|
|[#16](https://github.com/Igorr112323/Smarty_Chumkov/issues/16) M9|Пять model-derived channels сохранены в коде; accepted head/semantic quality отсутствуют|OPEN|
|[#17](https://github.com/Igorr112323/Smarty_Chumkov/issues/17) M10|Lexical1k pass; model timing отсутствует|OPEN, нужны оба backend|
|[#18](https://github.com/Igorr112323/Smarty_Chumkov/issues/18) M11|Lexical50k pass; model timing отсутствует|OPEN, нужны оба backend|
|[#19](https://github.com/Igorr112323/Smarty_Chumkov/issues/19) M12|Все lexical2M scenarios pass; model timing отсутствует|OPEN, нужны оба backend|
|[#20](https://github.com/Igorr112323/Smarty_Chumkov/issues/20) M13|2M+1 / controlled4xx здесь не исправлялись|OPEN|
|[#21](https://github.com/Igorr112323/Smarty_Chumkov/issues/21) M14|Wrong-type HTTP controlled4xx здесь не исправлялся|OPEN|
|[#22](https://github.com/Igorr112323/Smarty_Chumkov/issues/22) M15|Empirical default lexical confidence воспроизведена CI; не ai_share/model acceptance|OPEN, product PR не весь green|
|[#23](https://github.com/Igorr112323/Smarty_Chumkov/issues/23) M16|ZIP277383 bytes, pin/smoke green; full model runtime/retrain ещё не принят|OPEN, partial delivery|
|[#24](https://github.com/Igorr112323/Smarty_Chumkov/issues/24) M17|Нет принятого clean model_head|OPEN, NEXT SESSION|
|[#25](https://github.com/Igorr112323/Smarty_Chumkov/issues/25) M18|Windows size/OS/version/standalone launch+SHA доказаны; actual Release отсутствует|OPEN, model smoke deferred|
|[#26](https://github.com/Igorr112323/Smarty_Chumkov/issues/26) M19|Согласованные QC/frozen SHA/registry/guards/clean pipelines/encoder repeat приняты ранее|CLOSED, не переоткрывался|
|[#27](https://github.com/Igorr112323/Smarty_Chumkov/issues/27) M20|README/STATUS только CI-generated; confidence evidence добавлено в generator; product not all accepted|OPEN|

## Решение и остаток работы

**Кампания частично успешна, не завершённая продуктовая приёмка:** precision semantic minimum достигнут, все пять clean FP устранены без потери 22 пойманных ошибок; val улучшен, но .42 и 32/32 НЕ получены. #28 остаётся OPEN. Гейт 31.01.2027 неизменён: semantic32/32 и valSpanF1≥.40/tokenFPR≤.40, иначе int8 ruBERT-base-class switch; сейчас весь гейт НЕ пройден из-за semantic30/32. Официальный M1=.55 не заменён ни .42, ни .40.

Не расширялись guardrails/provenance perimeter, не расследовались legacy weights, не открывался held. Нет изменений main/Release. Следующий запланированный отдельный цикл — accepted head (M17/#24) и честная ai_share calibration (M8/#15); это не основание объявить текущую недостигнутую precision цель выполненной. Сроки этапного отчёта24.03.2027 и финала23.09.2027 сохранены.
