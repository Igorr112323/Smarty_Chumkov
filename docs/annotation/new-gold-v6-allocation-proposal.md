# Human100/150: предложение куратору, не применённое разбиение

## Что возможно и чего нельзя обещать

Желаемая цель — **100 новых независимых human-eval пар, никогда TRAIN**, и150
human TRAIN пар после QC/arbitration. Но существующий sealed new250 cohort
**не удовлетворяет первой части цели**:125 controlled новых ответов используют
уже exposed gold TRAIN документы;125 natural ответов — уже использованный MT
weak TRAIN источник. Human reannotation улучшает supervision, но не стирает
прежнюю экспозицию моделей/документов. Original packet/source manifests прямо
фиксируют TRAIN-only/NOT independent evaluation; они остаются неизменными.

Подготавливаемая100/150 allocation имеет смысл только как:

- proposed reserved100 **exposed reannotation audit**, никогда в предлагаемом
  новом TRAIN; **не** новый independent evaluation и не VAL/held;
- proposed150 human TRAIN candidates, только после двух sealed human passes,
  QC/arbitration, curator decision и отдельного TRAIN admission approval;
- сейчас `applied=false`, curator decision отсутствует, reviews0, agreement/κ
  **null**. Все250 сохраняют прежние immutable locks, никаких новых ролей им
  автоматически не присвоено. Даже готовый proposed split не переучивает модель.

Для настоящего independent100 нужна **другая** prospectively quarantined
когорта на никогда не использованных документах/inputs, с проверкой доступной
training/source/donor истории до любого fit. Новые ответы на старые документы
или обещание «больше не обучать на них» этой независимости не создают. Нужны
отдельные rights/source/cohort/guide approvals; существующий пакет не подменять.
Куратор решает: принять только exposed audit proposal, изменить allocation или
собрать действительно свежую evaluation когорту. Это не выдуманное согласование.

## Почему100/150 — разумная стартовая квота, но не power-доказательство

При фиксированном бюджете250 double-human cases,100(40%) оставляют сопоставимый
резерв для аудита и150(60%) — больше новых **человеческих меток**, приоритетных
над weak/synthetic после допуска. Резервируется50controlled+50natural; в каждой
из пяти controlled механических strata10reserved/15TRAIN, natural50/75.
Strata — происхождение/намерение генератора, **не** будущие human error types.
Шесть stratum quotas не подбираются по моделям, разногласиям или будущим labels.
Сохраняются целые известные document components, SHA tie break фиксирован.

**Техническое уточнение до первого fit (инцидент47530028098):** разные полные
документы могут иметь общую component/source identity и оказаться в разных
механических strata. Прежний код отдельных subset sums остановился, не разрезав
компонент. Теперь квоты решаются **совместно** по целым компонентам: same-stratum
subset sums + label-blind SHA-ordered mixed-component search. Исходные квоты,
SHA salt, `document_keys`, cohort/guide/source locks не изменены. Никаких labels,
моделей, disagreement или качества в выборе нет. Search budget200000 состояний;
исчерпание даёт **unknown feasibility**, а не «невозможно» и не approximate split.
Если exact quotas невыполнимы/не разрешены в budget, ID lists обеих ролей пусты,
все250 явно unassigned, публикуются component IDs/strata и запрос куратору.
Только человек может отдельно предложить другой whole-component100/150 вариант
или новые данные/approval; автоматического ослабления квот/locks нет.

Для простой независимой Bernoulli-доли worst-case normal95% half-width при
n=100 примерно9.8п.п.; при150 —8.0п.п. Это лишь масштаб для pair proportions,
**не F1 power calculation**: F1 зависит от количества positive spans, FP/FN,
кластеров и paired covariance. Внутри strata с10reserved cases неопределённость
ещё больше. Общие документы/экспозиция снижают полезность наивной независимой
формулы. Ни100cases, ни gold551 не гарантируют различимость +.01F1 или сужение
интервалов. Для подтверждающей independent evaluation нужен prospective power/
precision расчёт после доступного независимого пилота, не обещание результата.

## Неизменяемые файлы и CI

`tools/prepare_human_followup_v6.py` работает только manual CI/attempt1 над
**уже** sealed packet250 и approvals, не запускает повторный cohort export.
Он проверяет original A/B inputs, guide/cohort SHA, source-lineage relationships,
и создаёт новые файлы, не редактируя original archive/guide/templates:

- `human-allocation-proposal.json`: exact100/150 opaque IDs **только если**
  fixed quotas feasible; иначе structured unresolved proposal и250unassigned.
  Whole-component ledger, feasibility/search status, source lock, exposed status,
  `applied=false`, independent-eligible0; это не curator decision;
- `reference-snapshot.PRIVATE.json`: exact input labels **только для куратора**,
  никогда в reviewer packet. Current human-origin gold, MT weak и programmatic
  references различены. Новый ответ не наследует spans старого parent answer;
  conflicting exact references остаются incomparable, не union по удобству;
- public `v6-human-proposal.json`: SHA/coverage/counts, no texts/old labels/model
  predictions, no invented people/agreement. Terminal source/artifact identity
  фиксируется в `data/v6_human_proposal_receipt.json` только после реального CI.

Куратор может отдельно предоставить small pinned decision
`schema=v6-human-allocation-curator-decision-v1`: original cohort/guide,
`proposal_sha256` (canonical digest JSON proposal), `method=human`, реальная
identity/attestation, `chosen_before_label_inspection=true`,
`uses_model_predictions=false`, `independent_evaluation_claimed=false`,
exhaustive disjoint100reserved/150TRAIN ID lists. Можно выбрать другой grouped
100/150 вариант; known document component нельзя разрезать между ролями.
Отсутствие decision не интерпретируется как согласие с предложением.

## Handback: фактические файлы → отчёты → proposal, никогда auto-admission

Транспорт прежний: small reviewed record → **явно supplied**, SHA-pinned same-repo
successful first-attempt handback artifact. Никаких latest-artifact guesses,
credentials в чате, моделей вместо людей или dropped hard cases. Original
bundle schema/packet/cohort/guide/input locks, independent human attestations,
полнота250, Unicode inclusive coordinates/text/type/evidence, разные reviewers
и post-seal arbitration сохраняются. Транспортный purpose остаётся TRAIN research
candidate only и **не** даёт прав independent evaluation.

В `mode=propose` bundle теперь обязательно дополняется `followup`:

```text
followup.reference_snapshot = {file: contained original snapshot, sha256: actual bytes}
followup.allocation_proposal = {file: contained original proposal, sha256: actual bytes}
followup.curator_decision = {file: actual human decision, sha256: actual bytes}  # optional
```

Не копировать этот текст как валидный manifest: реальные paths/SHA/attestations
должны прийти от людей и successful preparation. Importer проверяет их против
committed human-proposal receipt, не доверяет произвольному старому эталону.
Original independent passes не редактируются после compare:

1. Полный A/B sealed import → automatic `agreement.json`: **Cohen κ** для
   pair-presence и token coverage, typed span agreement/IoU, by-type metrics.
   Undefined κ при вырожденном marginal — `null`, не1. Attestation фиксирует
   заявления людей, а не математически доказывает независимость.
2. Все разногласия требуют третьего post-seal human arbiter, pin обоих before
   span hashes, reason code/text и final spans. Пока arbitration неполна,
   agreement сохраняется, proposal rebuild **блокируется**, TRAIN пуст.
3. После arbitration automatic exact-input diff к **до handback sealed** reference
   snapshot: `observed-annotation-discrepancy.json`, explicit compared-pair/token
   denominators, changed counts/fractions, κ/span diagnostics отдельно по
   existing-human /MT-weak /programmatic reference. New/no-reference и ambiguous
   inputs считаются отдельно, не в знаменателе «ошибок старого gold».
4. `before-after-reason.json` содержит private before_A/before_B/after spans,
   SHA и human reason для каждой пары; old-reference diff имеет отдельные
   reference-kind/input/SHA записи. Без curator allocation **все250** пишутся
   только в `all_new_human_quarantined.jsonl`, `split=unassigned`; TRAIN candidate
   file пуст. С решением — только150 в `candidate_TRAIN150_NOT_admitted.jsonl`,
  100 в `candidate_reserved100_audit_NEVER_TRAIN.jsonl`; reserved ID никогда не
   допускается в TRAIN proposal. `admitted=false`, data/VAL/held/product untouched.
5. `candidate-manifest.json` автоматически перестраивается с SHA всех outputs,
   отдельным дальнейшим rights/isolation/TRAIN approval и prospectively registered
   OOF-refit plan. **Ни fit, ни admission не выполняются автоматически**.

## Что считать «шумом» в будущем отчёте

Exact-reference discrepancy — наблюдаемая разница, не универсальная частота
ошибок. Например,30из120сопоставимых MT weak inputs —25% **weak-label discrepancy**,
а не «25% ошибок gold551» и не30/250. У оставшихся новых inputs нет before-gold.
Даже исправленная арбитром gold не доказывает, что все остальные метки истинны.
A/B κ измеряет agreement с поправкой на prevalence/chance, не truth/error floor.
Для pair discrepancy публикуется Wilson95% с явным допущением независимых пар;
токены внутри ответа зависимы, naive token binomial CI не обещается. Нулевая
coverage даёт rate=null/denominator0. Irreducible annotation-noise floor и
current-gold error rate остаются неидентифицированными без репрезентативного
сопоставимого blind audit; sampling uncertainty модели — отдельный источник.

Весь путь проверяется authored fixtures в CI: exposed split, mixed-stratum whole
components, exact/infeasible/search-limit quota cases, exhaustive small-solver
comparison, missing/changed
locks, exact/no/ambiguous references, κ и degenerate κ, Unicode intersection,
all250 quarantine, explicit curator partition, full arbitration audit, отказ
от wrong snapshot SHA. Fixtures не являются поступившими human labels.
