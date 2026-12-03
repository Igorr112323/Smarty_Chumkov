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
