# V6 Part1 — инфраструктура готова, фактическое gold-review ожидает файлы

**Статус кампании: BLOCKED по входам части1. Это не проведённое ревью и не отрицательный результат V6.** Пользователь выбрал существующие независимые разметки; A/B,оригинальные guide/cohort locks и арбитраж ещё не переданы. Нельзя сообщать «agreement100%»,«0ошибок разметки» или сдвиг valF1 без этих данных. `agreement=null`, `gold_changes=null` — неизвестно,не ноль.

## Что реально завершено

Пререгистрация [#28/7434086008](https://github.com/Igorr112323/Smarty_Chumkov/issues/28#issuecomment-7434086008),[source7d620a1](https://github.com/Igorr112323/Smarty_Chumkov/commit/7d620a16321060332a08f3cfee35b00bee1ad4c9). [CI47493736883](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47493736883) **SUCCESS**:

- **866mechanical CI tests passed,0failed,0errors,0skipped**,включая55новых authored review-guard tests. Четыре прежних feature-meaning tests PASS. Это инженерная проверка,не agreement аннотаторов и не product-quality evidence.
- Проверены только public approved metadata и SHA плана/протоколов. Новый preflight **не читает реальные TRAIN/VAL corpus texts**,не читает внешние разметки,не выполняет model inference/fit/quality/timing/новый blind-control/held.
- Plan SHA `a6f1d8b1a670f877e2a81e470711866850a9152904558203a7bb42eb71ec4ce7`,parent approved freeze SHA `902f690f40c0a6ba8f30d935b30efddd682617fd66c20c85afab772c4edc2dcb` (data-v4.1.0).
- Artifact **15921467930**,`v6-gold-review`,18623B;[полный CI receipt](model-session-v6-part1-preflight-ci.json).

Зелёный workflow означает только успешный **preflight**. Сам review report явно содержит `all_pass=false`, `gold_review_completed=false`, `review_approved=false`, `proposal_written=false`, `training_authorized=false`, `next_parts_blocked=[2,3,4,5,6]`. Ни одного рабочего reviewer результата не создано этим инструментом.

## Подготовленная часть1

[`tools/review_gold_v6.py`](../../tools/review_gold_v6.py) и manual CI dispatcher:

1. Регистрация SHA исходного review manifest в versioned плане **до нового импорта labels**;оригинальные guide/cohort locks проверяются как исторические входы,не заменяются предложенным сейчас guide.
2. Только source-bound TRAIN/VAL,неизменённые тексты/IDs/splits и original-gold SHA;обе роли по одному правилу,closure для идентичных inputs. Нет доступа к predictions/held через CLI. Symlink/hardlink/traversal/duplicate/nonfinite/schema/offset guards fail closed.
3. Два полных sealed passes;явные reviewer/method/blindness declarations. Agreement typed/untyped exact и maximum-cardinality IoU≥.5,token/pair raw matrices и Cohenκ по TRAIN/VAL/pooled. Вырожденный κ=null. Product evaluator не меняется.
4. Арбитраж всех разногласий **и всех** предлагаемых правок старого gold,даже A=B≠old. `abstain` не превращается в clean;потерянные/лишние строки,подмена source и задним числом новый guide блокируют импорт. Решения арбитра не угадываются автоматически.
5. При полном арбитраже — только детерминированный **proposal**,полные before/after manifests и change log «было/стало/причина»,по обоим splits и с учётом removed/added/changed spans. Active approved registry сам не меняется;loader не получает обхода. Явное принятие новой версии и review-only fresh refit/independent repeat — ещё впереди,до части2.

Проверки независимости — аудит внешних деклараций/версий,**не** криптографическое доказательство того,что человек/сервис не видел другой проход. Совпадение двух файлов отдельно помечается и не доказывает независимость;разные имена тоже её не доказывают. Automated/model-assisted labels не называются human gold. Семантическое качество файла не удостоверяется структурным тестом.

## Экспозиция и сравнимость — зафиксированные ограничения

Координатор в V5 уже анализировал val FN/FP/stages/localization и диагностические записи. Поэтому два его самостоятельных прохода не заявляются blind/independent. Нужна история независимости готовых внешних разметок. Если они делались по model errors либо без прежнего fixed guide/cohort,условие1.4не объявляется выполненным задним числом.

Для последующих measurements требуется retained baseline и новый candidate на **old и revised VAL** бок о бок. Новый F1 после правки gold нельзя напрямую сравнивать с прежними.4407и приписывать изменение модели. Исходные snapshots сохраняются. Обзор спорных зон не экстраполируется на error prevalence всего корпуса. Dev20+28после разрешённого mining будут training-contaminated diagnostics,не независимой валидацией. Placement единственного контроля относительно возможного int8 runtime change части6надо согласовать до части5;старый32/32не переносится на изменённый runtime.

## Что требуется сейчас

Прикрепить исходные файлы либо указать их пути:

- **A и B** с labels/offset convention/clean/abstain/rationale;
- **оригинальный guide и состав выборки**,с версией/датой/commit фиксации до разметки и правилом отбора;
- псевдонимы рецензентов/метод,видели ли predictions/старый gold/другой проход,seal до арбитража;
- арбитраж,если уже есть;если нет — сначала сравнение и реальный арбитраж,не выдуманные решения.

CSV/JSON/JSONL могут остаться исходными:после фиксации original SHA будет описан lossless adapter. Переразмечать/подгонять данные под шаблон сейчас не требуется. **Не присылать held.** [Подробный контракт](../v6-review-inputs.md),[предлагаемый,не ретроактивный guide](../annotation-guide-v6.md),[план всей кампании](../model-session-v6.md).

| Этап | Текущий статус |
|---|---|
|1.Протокол/инфраструктура | Подготовлено,CI-preflight866PASS |
|1.Два реальных прохода/κ/арбитраж/число правок | **BLOCKED:ожидаются существующие входы** |
|1.New approved registry/review-only refit | Не выполнялись |
|2.Синтетика5–10k | Не запускалась |
|3.TRAIN OOF mining | Не запускался |
|4.≥2lexical feature ablations | Не запускались |
|5.Final retrain/val/контроль | Не запускались |
|6.Финальное ускорение/методика | Не запускались |

Gold,active registry,default model,пять token features,evaluator,timers,`docs/protocol.md` и package pin **не изменены**. Held закрыт,PR50 **OPEN/DRAFT**,merge не выполнялся,#25paused/no retry,#15/#26не переоткрывались. Никакого вывода о чистоте gold,достигнутом потолке V6или разговоре по п.4.7до полного разрешённого замера кампании.
