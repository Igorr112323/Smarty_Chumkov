# V6 — данные прежде модели: пререгистрация и порядок допуска

Исходный HEAD: `1d2b82a3f9941e3e11db5f0b08ffd3dbc0fe8142`. Это новая явно разрешённая пользователем кампания, а не продолжение подбора по единственному V5 blind-control. V5 сохранён как исследовательский отрицательный результат; его frozen source/receipts не переписываются. Новые качество, corpus counts, agreement и latency измеряются **только в CI**. Локально — authored toy mechanics.

**Текущее состояние: часть 1 ожидает существующие независимые разметки A/B, исходные guide/cohort locks и арбитраж.** Пользователь выбрал вариант «Есть независимые разметки», но файлы/пути пока не предоставлены. Подготовка инфраструктуры и зелёный preflight не означают проведённое ревью. Parts2–6 не запускаются до закрытия Part1.

## 1. Gold-review: ограничения, фиксируемые до новых просмотров

### Известная экспозиция

Координатор этой сессии в V5 уже анализировал val FN/FP, stages и локализацию, aggregate/confusion matrices и диагностические записи. Поэтому собственные повторные чтения координатора **не являются двумя независимыми слепыми проходами**. Нельзя ретроспективно удалить эту экспозицию или назвать неизменённый старый gold заново проверенным. Held остаётся закрыт; authored semantic32 — не held351 и не источник новых training examples.

Существующие внешние разметки допускаются только после проверки **их прежнего**, а не задним числом написанного guide и sample lock. Нужны исходный состав выборки и rationale без model-error selection, версии/SHA/ссылки фиксации, раздельные reviewer IDs (псевдонимы допустимы), метод (human/model-assisted/automated), декларации отсутствия model predictions и другой разметки на независимых проходах. Разные имена/два файла/SHA сами по себе не доказывают независимость; CI проверяет согласованность и фиксирует внешние декларации, а не удостоверяет историю человеческого доступа. Автоматические метки не называются human gold.

Если у прежних файлов нет pre-review guide/sample lock либо рецензенты видели model outputs, процедура не объявляется соответствующей blind-review. Требуется новая независимая разметка по заранее принятому протоколу либо отдельное явное согласование ограниченного аудита; никаких дорисованных agreement/дат/рецензентов.

### Одна процедура для TRAIN и VAL

- До чтения A/B фиксируются SHA **существующего** guide, cohort и обоих sealed passes. Сначала проверяется metadata; новые predictions не нужны и не принимаются как вход.
- Равные определения ошибок, типов и inclusive-end границ в обоих splits. Cohort должен включать TRAIN и VAL, с одинаковым правилом отбора. Допустимы gold-only short/boundary/source-overlap strata, blind-manual uncertainty, census и seed-fixed random controls. Нельзя выбирать состав по V5 FP/FN. Проценты/типы/strata публикуются раздельно, обзор спорных зон не экстраполируется на долю ошибок всего корпуса.
- Источники: только approved TRAIN/VAL `data-v4.1.0`, с прежними membership, IDs, строками document/answer и source provenance. Cohort явно пинит input SHA **и** исходный gold SHA. Все наблюдения идентичного input должны обрабатываться согласованно, не только один удобный val duplicate.
- Два полных независимых прохода на **одном** cohort. До их завершения нет перекрёстного просмотра. Публикуются exact typed/untyped span agreement, symmetric maximum-cardinality IoU≥.5 agreement, token/pair binary confusion и Cohen κ (вырожденный denominator — `null`, не выдуманная единица). Отдельно TRAIN/VAL/pooled и coverage. Это agreement аннотаций, **не качество модели**; matcher продукта не меняется.
- Арбитраж охватывает все A/B-разногласия **и каждую** предлагаемую правку исходного gold, даже когда A=B. Нужны final spans, pinned before-gold, reason code и содержательное обоснование без model predictions; после завершения независимых проходов. Неуверенность/пропуск разметки блокируют завершённость, не превращаются в clean.
- Журнал: pair/split/stratum, было/стало, SHA A/B/before/after, причина, counts removed-or-changed / added-or-changed / unchanged spans. Не скрывать объединения/разбиения одним числом «исправлено N».
- Результат сначала **proposal**, с before/after manifest и полными SHA/delta log. Не перезаписывает approved freeze/registry/held и не разрешает trainer обойти `load_registry`. Отдельное принятие доказанного CI proposal фиксирует новую версию train/val и lineage к старому freeze; held не открывается и не переаннотируется автоматически. Нельзя объявить весь registry human-reviewed по подвыборке.
- После принятия новой версии, ещё **в части1 до части2**, выполнить review-only fresh refit и независимый exact repeat. Показать retained baseline и review-only candidate на old/revised VAL, отделив эффект правки gold от обучения. Без этого замера переход к синтетике не объявлять завершением1.3. Пока входы отсутствуют, такого refit нет.

[`annotation-guide-v6.md`](annotation-guide-v6.md) — предлагаемый guide для нового прохода при необходимости. Он не выдается за исторический guide уже существующих файлов. Контракт импорта и список требуемых входов: [`v6-review-inputs.md`](v6-review-inputs.md).

## 2. Только после review/арбитража/нового approved registry: 5–10k синтетики

Заранее фиксируются ровно выбранные объём и recipe до fit. TRAIN donors и approved provenance, без VAL/held доноров. Правовые, корпоративные, учебные, научно-технические стили; числа/сущности/противоречия/локализуемые пропуски/выдумки и multi-error combinations. Программные corruption checks, exact spans и сохранение clean исходной части; явные synthetic/method/source/donor/error labels, не human gold. Лёгкие и hard/boundary strata фиксируются по общей таксономии контролируемых искажений,не по прежним индивидуальным VAL ошибкам и без преждевременного OOF mining из части3; не по индивидуальным VAL ошибкам. Duplicates/conflicts/quarantine и все исключения видны. Два fresh независимых refit с exact learned-weight equality. Никакого исполнения этой части до Part1 receipt и нового одобренного freeze.

## 3. После части 2: TRAIN OOF mining

Document/donor-group folds фиксируются до scoring, обучающие статистики/IDF считаются внутри fold. Искать FP-like negatives и missed-gold positives на отложенных TRAIN folds, не in-sample fit и не VAL. Сохранять fold assignment/source SHA/counts/label conflict audit; hard не означает новую автоматически истинную метку. Разрешённые пользователем dev20+28 могут поставлять hard cases, но после их использования их результаты — **training-contaminated diagnostics**, не независимый dev gate. Authored blind32 и held не добываются.

## 4. После mining: изолированные lexical interventions

Пять per-token model channels/coverage/evaluator неизменны. Минимум два отдельных CI эксперимента: (A) number/entity context compatibility; (B) fuzzy entity matching; далее при заранее объявленном бюджете phrase/clause coverage и TRAIN-only IDF overlap. Одна семья признаков за эксперимент, fresh comparable fit, полный raw token/span/pair/fragment report и FP added/removed, FN recovered/TP lost. Нулевой/отрицательный результат сохраняется. Никакой общей «кухни» без абляций. Не обещается, что признаки обязательно дадут положительный gain.

## 5. После 1–4: retrain и свободный operating point

Fresh ranker/ensemble, исправленный floor-free selector; train-derived feature statistics, VAL только selection. Два exact refit/реальный runtime parity и прежние tests/feature guards. **Обязательны четыре клетки**: retained baseline и новый candidate на старом VAL gold и на revised VAL gold. .440677966 на старой разметке не выдается за честный new-gold baseline; отдельно разложить изменение метрики из-за gold и из-за обучения/признаков. Сохраняются sample membership/evaluator и отрицательные policy cells. Target ≥.48 (ориентир .50+), tokenFPR≤.35; минимум — честный измеренный сдвиг/объяснение, не автоматический PASS при любой новой цифре.

## 6. Последняя попытка скорости и честный итог

После retrain: int8/TorchScript/combined и только совместимые candidate batches, startup/load profiling, без сокращения токенов/окон/retrieval/guards и без favorable-noise retry. Int8 **не byte-exact FP32**: раскрыть численный drift, actual val/runtime parity и качество; не выдавать quantized values за exact original five-channel bytes. Warm1k≤.03, original≤.025, cold50k<1; original scenarios/timers/samples сохраняются. При FAIL — оба измеренных initialization/processing числа, режимы и лимиты в protocol, без переименования провала.

### Заморозка / единственный контроль

Порядок 1→2→3→4→5→6 соблюдается. Есть staging-вопрос перед частями5/6: пользователь упомянул control в5, но6может изменить runtime (особенно int8). Не разрешено менять финальный candidate после blind и затем приписать новому runtime старый32/32. **До достижения части5 нужно явно согласовать**: quality-parameter freeze в5, окончательный runtime freeze после6 и только затем один aggregate-only semantic32, либо после control в5 принимать в6только доказанно exact сериализацию/не продвигать неэквивалентный int8. Сейчас этот выбор не сделан и не блокирует подготовку Part1; ни одного нового blind-control не запускать заранее.

Held закрыт, PR50 draft/no merge, #25 paused/no retry, #15/#26 closures не переоткрывать. Generated README/STATUS вручную не править. Полный провал кампании/разговор по п.4.7 не объявляются до измерений всех разрешённых частей; сейчас **BLOCKED по входам Part1**, не отрицательный исследовательский результат V6.
