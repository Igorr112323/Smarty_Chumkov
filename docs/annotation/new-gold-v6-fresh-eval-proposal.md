# Куратору: exposed250 для TRAIN+audit и50–100новых independent-eval пар

**Предложение, не решение куратора и не разрешение сбора/обучения.** Настоящих
A/B возвратов пока0; κ=null. Исходные250packets, source/cohort/guide/UI locks
не меняются. Held не открывается. Два варианта не взаимоисключающие.

## Решение, которое предлагается утвердить

Рекомендуется **сохранить exposed250 как human TRAIN-candidate+audit cohort и
отдельно заказать100новых пар**, если доступно≈19–33человеко-часа. При меньшем
бюджете50новых пар≈10–18ч — пилот независимого контроля, не подтверждение F1≥.50.
Промежуточный50→100extension согласовать **заранее по ресурсу**, а не после
просмотра первой метрики. По умолчанию один финальный анализ после полного
утверждённого объёма; никаких optional stopping/довыборов «до хорошего F1».

### Вариант A: закончить имеющиеся250

-125controlled new answers построены на уже TRAIN-exposed gold documents;
 125natural MT inputs уже использовались как weak TRAIN. Все250source-exposed.
-Имеется только **неприменённое100reserved audit/150TRAIN-candidate предложение**.
 Куратор выбирает partition до labels, whole-document components не делятся.
 После утверждения reserved100 **никогда не TRAIN**, но и не independent eval.
 Нельзя называть все250автоматически admitted или отменять reservation скриптом.
-Два независимых prediction-free прохода + полный post-seal arbitration дают
 ценный training/audit материал. После отдельного TRAIN admission новые human
 labels — приоритет выше старого gold/weak/synthetic; текущие источники не
 перезаписываются без before/after/reason и rebuild approval.
-Ровно125имеют comparable **MTweak** exact-input reference;125других —
 **«нет эталона»**. Discrepancy измеряет расхождение weak labels с adjudicated
 human на этих125, **не ошибку human gold551** и не irreducible noise floor.
-Преимущество: уже готовы packets/lineage/инструмент, direct label audit и TRAIN
 прирост. Недостаток: **0новых независимых evaluation pairs**, сколь бы велико
 ни было agreement. Резервирование post-exposure не создаёт независимость.

### Вариант B: отдельные50–100реально новых пар

1. Куратор разрешает конкретный **уже одобренный источник** и использование
   новых документов в рамках его лицензии/условий (например, ещё не взятые
   документы того же разрешённого RusHallu/организаторского корпуса).
   Это не автоматическое расширение прав на redistribution и не новые
   внешние корпуса без source approval.
2. До генерации/выбора ответов — source-level census и TRAIN-exposure checks:
   raw/normalized document, source/document/pair IDs, parent/donor components,
   known fragments/duplicates. Existing TRAIN/VAL/exposed250 и запрещённые
   opaque fingerprints исключаются **без открытия held text**. Неизвестная
   historical donor exposure → quarantine/непригодность, а не «совпадений нет».
3. Sample label/prediction-blind; предпочтительно **одна пара на новый документ**,
   фиксированные source strata, seed и порядок. Не выбирать ошибки текущей
   модели/«интересные» предсказания. Самостоятельно фиксировать происхождение
   ответов и target population; controlled mutations не выдавать за natural RAG.
4. Новый registry role **`fresh_eval_quarantine`**. До любого task-model доступа
   фиксируются IDs/text hashes, источник/rights, disjointness ledger, объём,
   annotation guide/version, analysis и split-role. **Никогда не TRAIN**, не
   использовать для IDF, mining, выборки, обучения, выбора policy/recipe.
5. Новый prediction-free A/B packet, genuine разные reviewers, sealed passes,
   полный post-seal arbitration и audit. Арбитр не видит модели; все uncertain
   cases закрываются или весь контроль явно остаётся incomplete, без dropping.
6. До раскрытия labels исследователю: freeze одного candidate и заранее
   разрешённого comparator, модель/encoder/evaluator/policy SHA. Единственный
   финальный CI анализ с point+CI и paired differences. После оценки cohort
   становится exposed; его повторное использование — только descriptive audit.
7. Это **новый отдельный контроль**, не текущий held и не разрешение его открыть.
   Его результаты не объединяются автоматически с многократно использованным
   VAL150 в «independent n250».

Upstream encoder/pretraining exposure без доказательств не объявляется
отсутствующим. Claim — known task-TRAIN-unexposed по доступной provenance,
не абсолютная гарантия отсутствия любой мировой data contamination.

## Человеко-часы: прозрачные допущения

Оценка **человеко-часов**, не календарного срока. На пару:4–6мин **каждому** из
двух reviewers;20–35%пар требуют6–10мин третьего арбитра; QC+seals10–15%от
двух проходов;2–4чsetup/координация/registry. Повторная MT/лицензирование/
подготовка недоступного источника не включены и могут увеличить бюджет.
Существующий UI не переписывается; setup здесь не цена нового UI.

| Cohort | Два прохода | Арбитраж | QC | Setup | Всего человеко-часов | Новых independent-eval пар |
|---|---:|---:|---:|---:|---:|---:|
| exposed250 |33.3–50.0|5.0–14.6|3.3–7.5|2–4|**43.7–76.1**|**0**|
| fresh50 |6.7–10.0|1.0–2.9|0.7–1.5|2–4|**10.3–18.4**|50, только после QC/exposure approval|
| fresh100 |13.3–20.0|2.0–5.8|1.3–3.0|2–4|**18.7–32.8**|100, только после QC/exposure approval|

Добавление второй50к заранее одобренным50: ориентировочно8.3–14.4ч без повторного
setup. Рост disagreement/длины документов увеличивает цену; первые5–10authored
training cases используются для обучения reviewers, **не** включаются в eval.
При100новых cost≈.19–.33ч/пара, при50≈.21–.37; это не цена за гарантированный
процент F1. Existing250лучше отвечает training/noise-audit вопросу, fresh100 —
вопросу переносимости frozen detector; полезность не ранжируется одним n.

## Количественная точность: benefit при явных предпосылках, не обещание F1 CI

Для иллюстративной **Bernoulli pair-level доли**, при независимых документах,
normal95%half-width≈`1.96√(p(1−p)/n)`:

| Independent n | Half-width приp=.50 | Приp=.20 |
|---:|---:|---:|
|50|±.139|±.111|
|100|±.098|±.078|
|250, **если бы** они были независимыми|±.062|±.050|

50→100уменьшает такую half-width примерно на**29.3%**(×.707). Контрфактическая
строка250 **не применима** к exposed250как независимому контролю. Здесь нет
измеренного p, F1 или обещания будущей CI width. SpanF1 — ratio с переменным
количеством ошибок/предсказаний, tokenFPR — token-weighted ratio; binomial формула
не даёт их CI. При≈30%error-positive pairs ожидалось бы лишь15/30positive pairs
в50/100, а реальное число неизвестно. Paired-model precision зависит от
prediction disagreement/covariance; заранее установленной мощности на+.01нет.

Если в документе mпар и intraclass correlationρ, illustrative design effect
`1+(m−1)ρ`; effective n уменьшается. Поэтому primary bootstrap — whole document
components, pair sensitivity отдельно; не resample отдельные spans/tokens как
независимые наблюдения. Публикуются actual n/components/gold/predicted counts,
point+CI и pairedΔ; интервалы условны на fixed models/policies/observed labels.

Арифметика фиксированных предположений проверяется authored CI fixtures
(`tools/fresh_eval_budget_v6.py`); это не corpus experiment, оценка F1 или одобрение.

## Требуемые подписи и граница автоматизации

- [ ] Curator: источник/rights, новый объём50или100, target population и resource.
- [ ] Data steward: lineage/exposure/quarantine registry before model access.
- [ ] Human coordinator: два real independent reviewers, arbiter и seals.
- [ ] Evaluator owner: prospective analysis/model+policy freeze до labels/доступа.
- [ ] Отдельное TRAIN admission для допустимых exposed human TRAIN-candidates;
  fresh eval и reserved audit туда не попадают.

Ни одна подпись здесь не проставлена агентом. Speed warm1k/cold50k **red/frozen**,
PR50 draft, held/product untouched; annotation approval не является model promotion.
