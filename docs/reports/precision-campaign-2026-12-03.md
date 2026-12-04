## Precision 1.2a — числа: CI завершён, следующий этап — сущности

Source `f0d596c45ef4dd573c751a33da05998ab9b0a633`. Порядок соблюдён: [пять диагнозов опубликованы до runtime](https://github.com/Igorr112323/Smarty_Chumkov/issues/28#issuecomment-7395135410); независимый synthetic-dev28 зафиксирован в `458af84628b41acdb60c1ec5bb7ced8a0dab559a` до изменений. Acceptance32 и frozen evaluator не менялись; held не открывался.

| Шаг | Semantic (errors/clean) | Val SpanF1 | TokenFPR |
|---|---:|---:|---:|
| До precision | 25/32 (22/24; 3/8) | .36764705882352944 | .33381712626995647 |
| Числа | **26/32 (22/24; 4/8)** | **.373134328358209** | **.3251088534107402** |

[Semantic/dev CI 47225430210](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47225430210): dev19/28 (errors14/14; clean5/14), до этапа17/28 (14/14;3/14). [Полный frozen train/val CI 47225430208](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47225430208): raw refit/repeat и bundled reproduction успешны; исходный scalar sweep остаётся независимым; выбранный на val контекст ±5 tokens/Jaccard≥.5 воспроизведён в CI.

Raw TP/FP/FN/TN, train → val:
- span: `1729/330/211/null` → `25/60/24/null`;
- token: `36458/7081/7411/62984` → `963/1120/556/2325`;
- pair existence: `1791/268/17/508` → `40/45/6/59`;
- fragment (`audit-candidates-v1`, не изменён): `1698/320/2717/28742` → `25/56/60/1233`.

F1=`2TP/(2TP+FP+FN)`, tokenFPR=`FP/(FP+TN)`; spanTN/FPR=null. Это числа из CI, не локальные оценки. Semantic span matching и полный raw JSON сохранены в CI artifacts/Check evidence.

Цели **НЕ достигнуты**: clean4/8<7/8, errors22/24 сохранены, valF1 .3731<.42. Semantic/dev и metrics gates честно красные, обычный CI47225430179, ZIP47225430229 и Windows47225430198 зелёные. Не закрываю #28/M1–M7.

Далее строго по одному этапу: сущности → существенные добавления → явные инверсии, после каждого semantic+train/val CI; затем per-type thresholds+margin и эмпирическая span-confidence (M15/#22). M19/#26 остаётся CLOSED. M18/#25: подготовлено измерение Windows build/версии/standalone launch, но новый smoke ещё не проверен в Actions; actual Release/SHA не выдаю за выполненные. Model-smoke отложен до принятого head (M17/#24).

### Entity-stage implementation (next CI pending)

General abbreviation/spelling equivalences plus one-sided lexical support suppress an entity claim only if its predicate/content, operators and numeric facts are also supported. Finite multi-name role inversions are not licensed by name occurrence alone. No factual entity relations or acceptance IDs/text tables are added. Current `precision_config.json` enables `numbers, entities`; the independent raw scorer remains unchanged. The numbers in the table above remain the latest completed official evidence until this stage's Actions results are collected.
## Precision 1.2b — сущности: полный CI завершён

Source `a612dc84002a621df8b01aff64ffded06c36c099`. [Semantic/dev CI47227597600](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47227597600): **28/32 (errors22/24; clean6/8)**, независимый dev23/28 (14/14;9/14). [Frozen train/val CI47227597569](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47227597569): **valSpanF1=0.37593984962406013; tokenFPR=0.3213352685050798**. Raw refit/repeat/bundled runtime и precision-config recheck успешны; val product-gate остаётся красным. [Обычный CI47227597594](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47227597594) зелёный.

|Уровень (TP/FP/FN/TN)|Train|Val|
|---|---|---|
|span_level|`1729/325/211/null`|`25/59/24/null`|
|token_level|`36458/7006/7411/63059`|`963/1107/556/2338`|
|pair_existence|`1791/263/17/513`|`40/44/6/60`|
|fragment_candidate_level|`1698/316/2717/28746`|`25/55/60/1234`|

F1=2TP/(2TP+FP+FN); FPR=FP/(FP+TN). Убираются только доказанно поддержанные entity claims; совпадения имени недостаточно без содержания/операторов/чисел/ролей. RF/Россия и общие aliases — эквивалентность референта, не таблица фактов. Acceptance/oracle/evaluator не менялись.

**Минимум ещё не достигнут:** clean6/8<7, valF1 .37594<.42. Ошибки22/24 сохранены. Следующий отдельный этап — содержательные unsupported additions; после него снова полный semantic+train/val CI. Held не использовался; M19/#26 CLOSED.

### Unsupported-additions implementation (next CI pending)

Only a substantive assertion with at least two meaningful words and absent lexical support remains eligible as an unsupported addition. Generic discourse and document-information refusals are not new world facts; their full sentence context is retained, and subsequent positive assertions are not hidden with a refusal prefix. Explicit operator/argument inversions are exempt from the support veto. A 36-cell val-only grid selects the lexical-support cutoff; no acceptance labels enter selection. Internal support indexing now protects decimal dots (a separate-dev discovery), without changing product candidates, the boundary decoder, the protocol or the evaluator.

[Windows evidence and outstanding actual-Release condition](https://github.com/Igorr112323/Smarty_Chumkov/issues/25#issuecomment-7395747224): source a612dc8, 7,207,802 bytes, OS10.0.26100, version/standalone launch exit0, SHA256 ede82afd0c300a76efaea52daf744aadcafcdf57f578432a47bd02e0674d42b9. Model smoke deferred until M17 head. #25 remains OPEN.
## Precision 1.2c — содержательные добавления: полный CI завершён

Source `eaa4c181106caf6d920fc988ce519cc26a285677`. [Semantic/dev CI47229623495](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47229623495): **29/32 (errors22/24; clean7/8)**; независимый dev26/28 (14/14;12/14). **Семантический минимум сессии достигнут**, 32/32 ещё нет. [Полный train/val CI47229623502](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47229623502): valSpanF1=0.3902439024390244, tokenFPR=0.2934687953555878. **Val цель .42 ещё не достигнута.** Минимум≥2 meaningful words зафиксирован требованием; val выбрал cutoff1.0 в 36-cell grid. Raw refit/repeat/bundled reproduction и config recheck успешны; [обычный CI47229623530](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47229623530) зелёный.

|TP/FP/FN/TN|Train|Val|
|---|---|---|
|span_level|`1720/301/220/null`|`24/50/25/null`|
|token_level|`36363/6721/7506/63344`|`951/1011/568/2434`|
|pair_existence|`1783/238/25/538`|`39/35/7/69`|
|fragment_candidate_level|`1690/295/2725/28767`|`24/47/61/1242`|

F1=2TP/(2TP+FP+FN); FPR=FP/(FP+TN); spanTN/FPR=null. Убраны шаблонные вводные/отказы и полностью поддержанные утверждения; позитивное добавление после отказа не скрывается. Десятичные точки защищены только во внутреннем support-index (dev обнаружение), protocol/evaluator/boundary/candidates неизменны.

Следующий этап — только явные инверсии; лексическое отличие само по себе не станет contradiction. После него снова полный semantic+train/val CI. Held не используется. M19/#26 CLOSED, #28 OPEN.

### Explicit-contradiction implementation (next CI pending)

Only an aligned polarity/antonym/scope inversion or an explicit finite argument/directed cause inversion receives contradiction/scope evidence. A wording difference, reflexive/passive reorder or moved prepositional adjunct is not proof. Preserved negation and directed causal paraphrases can be supported using a local morphological comparison, without changing the fitted feature extractor or weights. This is not a general lexical NLI/entailment model. The alignment requirement is selected in a 108-cell train/val-only development grid; no acceptance labels enter that process. Per-type thresholds and empirical confidence are still the next step.
## Precision 1.2d — только явные инверсии: CI завершён

Source `b54a5ebbf6f6896f233467b3f254205e9a2bb575`. [Semantic/dev CI47233000437](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47233000437): **30/32 (errors22/24; clean8/8)**; независимый dev **28/28 (14/14;14/14)**. Все пять прежних clean false alarms устранены; требования/оракулы не менялись. Две ошибки acceptance всё ещё не пойманы, на них правила не настраивались.

[Полный train/val CI47233000389](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47233000389): valSpanF1=0.3902439024390244, tokenFPR=0.2934687953555878. На val этот этап дал **нулевой прирост** относительно unsupported-additions; это не скрываю. Raw refit/repeat/bundled runtime и 108-cell support-config recheck успешны; val gate честно красный. [Обычный CI47233000418](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47233000418) зелёный.

|TP/FP/FN/TN|Train|Val|
|---|---|---|
|span_level|`1718/302/222/null`|`24/50/25/null`|
|token_level|`36342/6731/7527/63334`|`951/1011/568/2434`|
|pair_existence|`1781/239/27/537`|`39/35/7/69`|
|fragment_candidate_level|`1690/296/2725/28766`|`24/47/61/1242`|

F1=2TP/(2TP+FP+FN); FPR=FP/(FP+TN). Только согласованная с фактом негация/антоним/квантор/модальность либо инверсия аргументов/причины даёт contradiction/scope. Перестановка слов/пассив/возвратный глагол сами по себе не доказательство. Сохранённые отрицания и направленная причинность проверяются локально; raw fitted features/weights не менялись.

**Семантический минимум выполнен с запасом по clean, но val .42 не достигнут и 32/32 нет.** Следом — per-type threshold+margin и эмпирическая span-confidence на train/val. Не выдаю незавершённую метрику за PASS; M19/#26 CLOSED, #28 OPEN.

### Per-type thresholds and empirical confidence (next CI pending)

The fresh default now uses `score >= threshold[precision_type] + margin`, with no scalar-threshold fallback. The raw scratch scorer, weights and original scalar replay remain intact. Joint selection uses frozen val confusion matrices; types with fewer than 10 observations or only one correctness class retain the previous val-derived pooled effective cut rather than an unsupported rare-type estimate. A positive common margin is stored explicitly; margin/base are not statistically separately identifiable on a finite score grid, so no separate gain or precision guarantee is claimed for the offset itself.

Default span-confidence is PAVA of observed val prediction correctness (unchanged greedy IoU matcher), with one total observation of measured train-precision prior spread over the val sample. Reports expose actual counts and raw empirical precision separately from the tiny prior mixture. This prevents exact zero/one claims from sparse bins; it does not manufacture high confidence. Calibration-only conditional LOO is not nested threshold selection or held/generalization acceptance. ai_share and the absent model head are unchanged. Historical explicit/model experiments get a clearly uncalibrated raw-score fallback, not the incompatible lexical calibration and not the legacy .98 transform. CI will independently reproduce the configs and compare actual default outputs to calibrated predictions.
