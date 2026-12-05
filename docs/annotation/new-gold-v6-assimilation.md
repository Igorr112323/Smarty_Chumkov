# V6 — подготовка новых250 human TRAIN pairs и план ассимиляции

## Граница выполненного

Подготовка/фиксация cohort, guide, blank A/B templates, strict validator,
agreement/arbitration importer и offline annotation UI — не человеческая
разметка. Reviewer identities/independence и agreement остаются null до файлов.
Новая инструкция не backdated guide старого review200. Никаких model spans,
risks/confidences/weak labels в reviewer packages. Ни held, ни VAL mining.

## Cohort до первого human pass

250новых input pairs:125controlled variations из разрешённых human-origin
TRAIN documents,125natural upstream generated RAG answers из **approved750
RAGTruth-RU MT weak slice**. Это естественно сгенерированные ответы после MT,
не250native human-written Russian answers. Controlled strata:25each exact-clean,
number,entity,negation,scope. Страта не даётся reviewer как подсказка.

Источник документа, transformed answer, fingerprints, rights, membership SHA
и known exposure сохраняются в curator ledger. Полный current-parent input
set исключён, чтобы это были новые annotation tasks, а не переименование
старого review. Document/donor overlap с разрешённым TRAIN допустим только с
раскрытием: новые human labels **TRAIN-only**, не независимый evaluation.
Исторический cohort200 не предоставлен: его точная identity не выдумывается;
исключение всех current-parent inputs покрывает review из этого parent, но не
неизвестные внешние cohort variants. Все VAL/historical-held normalized,
component/document-ID/donor collisions исключаются до экспорта.

Raw texts идут только в CI private artifact с двумя готовыми reviewer folders.
Public report — opaque annotation IDs/input hashes, aggregate composition и
checksums. Для каждого reviewer:items.jsonl,annotations.template.jsonl,guide,
metadata template,offline HTML. Разные порядки A/B не меняют состав.

## Будущий импорт: fail closed

1. Каждый pass покрывает полный SHA-locked cohort, фиксирует реальный human
   method/independence/no-model/no-other-pass attestations; оба имеют отдельный
   reviewer_id и SHA. Pending/uncertain не считаются clean и не допускаются в
   final compare/train; ни один неудобный случай не удаляется.
2. Exact Unicode inclusive bounds/text/types, nonoverlap, evidence coordinates,
   duplicate IDs/JSON keys/nonfinite/aliases проверяются без clipping/normalizing/
   find relocation. Guide/cohort/input SHA неизменны. Browser selections
   переводятся из UTF-16 в code points, затем независимо проверяются Python.
3. На двух полных passes CI: symmetric exact/IoU.5 typed/untyped span agreement,
   token/pair Cohen κ, counts по типам и uncertainties/denominators. Это не
   новый model–human или held quality. Неопределённые величины остаются null.
4. Арбитраж только после sealed A/B, все disagreements с pinned A/B/final SHA,
   reason и реальным arbiter_id. Согласованные labels сохраняются. Import
   создаёт quarantine/proposal, manifest и полный before/after/reason audit, но
   не даёт автоматического допуска по одному пути/флагу. Новое обязательное
   [followup-дополнение](new-gold-v6-allocation-proposal.md) различает exact old
   human/weak/new-input reference; без решения куратора все250 unassigned.
5. Новый CI QC повторяет source/rights/coordinate/input/protected isolation;
   отдельное committed approval разрешает research TRAIN. Полный guide/source/
   reviewer/pass/arbitration/exposure ledger сохраняется. Модель не правит gold.

## Как TRAIN изменится после приёмки людьми

Приоритет **новый reviewed human gold > original-human mFAVA > silver > synthetic**.
Если human sidecar совпадает по input с weak/synthetic данными, human labels
заменяют lower-priority training target в новом **versioned** TRAIN; обе версии
и причина/bytes/SHA остаются в audit, не безмолвный merge противоречивых labels.
Document/donor components сохраняются в одном TRAIN OOF fold. Валидные reviewed
кейсы не отбираются по model confidence, сложности или удобному типу.

После решения куратора/допуска предварительно зарегистрировать fresh same-data
control, +разрешённые human TRAIN (предложено150, не reserved100) и отдельную
learning-curve ablation с фиксированными proportions/seed/refit. Новые humans
не используются для подбора VAL/held состава или ручных исключений. Publish
all raw matrices, exact refits, matched per-pair bootstrap CIs, FN recovered /
TP lost /FP added /removed. Human TRAIN прирост не измеряется на том же TRAIN.

**Текущий VAL150/49 остаётся тем же**: новые250 сейчас TRAIN-source tasks без
нового допуска; предложено100exposed audit/150TRAIN-candidate, не дополнительные
«бесплатные» validation spans. Сравнение до/после — на одной reference и тех
же inputs. Если отдельное старое review200 докажет label correction VAL,
сначала label-only rescoring старых predictions, затем отдельный fresh refit;
не приписывать смену reference обучению. Для независимой оценки расширять
только prospectively locked non-TRAIN evaluation с разрешённым правовым статусом.

Point+CI reporting использовать из `docs/templates/stage2-quality-with-ci.md`.
Held по-прежнему не читать. Product promotion только после доказанного прироста,
полного frozen runtime parity и отдельной приёмки; PR50 остаётся draft.


## Новое предложение100/150 не меняет старые source locks

См. [обоснование и расширенный handback](new-gold-v6-allocation-proposal.md).
100exposed items нельзя превратить в independent evaluation резервированием;
для настоящего independent100 нужны другие unexposed документы и prospective
quarantine. Allocation **не применена**. Даже после genuine A/B+arbitration
pipeline строит лишь data/refit proposal: никакого automatic TRAIN admission
или model refit. Новый reviewed human TRAIN после отдельного допуска имеет
наивысший data priority; reserved100 никогда не входит в TRAIN proposal.
