# V7 wave6 — единая TRAIN-only волна трёх ветвей

Registration: `v7-next-common-three-branch-001`. Запуск — единственный
`stage=wave6-common` зарегистрированного `v7-data-preparation.yml` на активной
ветви. Это successor registration, **не переписывание** исполненных wave5 plans.
Условия входа — фактический mechanical collector49159935438, его FULL5,
полная таблица и вердикт. Декодированная JSON-копия аутентифицированного comment
transport структурно сверяется с native artifact; SHA этих двух сериализаций
не объявляются одинаковыми. Все завершённые fits принимаются без повторения.

## Ветви одной волны

1. **Legal и matched controls.** Ровно8k тонких искажений цитаты +8k парных
   clean, восемь типов по1000, TV span-length histogram относительно только
   своего A≤.05. Исходный RusLawOD revision
   `bb7469fad96be0ccbef44d2f22f03f0745948ee0`, прежние approval/resolution,
   оба notices и шесть точных исключений неизменны. LICENSE.txt CC BY4.0 —
   приоритетный notice; BY-NC other materials исключены. Внутренний CI/TRAIN
   scope при консервативном NC прочтении не является универсальным правовым
   заключением. Дословная цитата ≠ свободный пересказ и ≠ проверка действующего
   права. Ручного semantic review не было; blind packet и ключ — только CI.
   Три lane: legal, extra-gold-repeat, legal-clean-repeat. Идентичны initializer,
   шесть полных baseline gold/replay passes, позиции/веса slots, reference-only
   class weight, RNG seed, AdamW и глобальный LR. Число answer tokens/windows
   не объявляется равным. Frozen no-legal control не называется matched.
2. **Self-training.** Полный исходный двухдоменный RusHallu-RAG pair-pool:
   SberQuAD Git blob и ruSciBench exact Git LFS target. **Открытая корректировка
   ещё не исполненного draft:** опубликованный census сообщает1626 SberQuAD
   строк; один этот файл заведомо меньше preregistered minimum2048. До первого
   чтения пула/teacher inference зарегистрированы оба исходных домена, а не
   уменьшен минимум. ruSciBench pointer/OID/53,301,312 bytes зафиксированы;
   число его строк и пригодность не предполагаются. Оба объекта обязательны;
   недоступность LFS, недостаточный объём/QC/isolation → FAIL, без подмены,
   padding или генерации дополнительных ответов. Старые spans/clean targets
   отсутствуют: пустые `spans` — интерфейсная заглушка **unlabeled**, не negative.
   Upstream Apache badge не трактуется как clearance underlying texts;
   rights retained, raw redistribution не разрешается.

   Два уже сохранённых **synthetic-only5004** small/base teacher, ноль gold
   presentations и ноль teacher refits. Поэтому C/T и inner targets не входят
   в teacher gold fit. Сохранённые inner gold-trained weights отсутствуют;
   их переобучение для восстановления teacher не производится. До inference
   исключаются все551 gold source documents и opaque protected fingerprints.
   Обязательны exact character-mask agreement, min token confidence.90,
   min mean.95; это некалиброванные модельные вероятности, не гарантия истины.
   Выборка fit только по своему A:512–16000, не менее32 positive/32 clean,
   prevalence delta≤.02, полный span histogram TV≤.10, fixed tie hash.
   Псевдо-метки не human gold; пара получает вес.05–.25 и один pseudo pass
   поверх шести baseline passes. Общие gold/TV0 reference-only class weights.
   Self-training **не** называется matched к legal по числу шагов/примеров.
3. **Annotation consistency diagnostic.** Все исходные gold строки и границы
   сохранены. Независимое numeric-literal правило; original frozen FULL5
   TV0/e6 stronger model; тот же excluded encoder/lexical/IDF/head/C-policy
   на document-only frozen RuT5 paraphrase. Ответы/gold не переписываются,
   units выбираются без gold. Failed/unchanged paraphrases явно подсчитываются.
   Модельные и rule agreement, token kappa и span F1 — **автоматические proxies**,
   не human-human agreement, не удостоверенная ошибка gold и не доказанный
   потолок.45–.50. Blind review inputs подготовлены, независимых human reviews0.
   Диагностика не выбирает данные, thresholds, encoder checkpoint или winner.

## Оставшиеся комбинации и числа

`mixed-gbm-small-base-boundary`, `mixed-gbm-base-boundary`: только действительно
неисполненные meta/fold nodes. Полные именные API inventories predecessor runs
закреплены до запуска и повторно сверяются при admission. Сохранённый head
принимается даже без готового fold; полный fold принимается целиком. Ноль
encoder/lexical/IDF refits для combinations. У текущих terminal predecessors
артефактов этих двух mixed variants нет; это metadata observation, не новый fit.

Зарегистрировано, **не объявлено выполненным**:60 legal/control +20 self student
own-A fits;20 single-view meta +10 действительно отсутствующих mixed meta.
В каждой ветви original5 outer folds ×(3 inner A + refit A). Один fit имеет до
19 stateful sections, ≤128 новых updates в каждой. Завершённый fit прекращает
цепочку; model/AdamW/LR/RNG/cursor не обнуляются. Необходимые raw journals,
original checkpoint manifests и точные links наследуются в final artifact;
полные tensor states также остаются в оригинальных section artifacts. Нельзя
выдавать запланированные matrix jobs/epochs за фактически завершённые fits.

## Collector и границы решения

Unchanged verification/evaluation/checkpoint readers и146+7 historical pins.
Collector читает actual journals/checkpoints/membership/slot plans, пересобирает
исключённые A-inner matrices **без нового fit**, сверяет frozen own-C policies
и сохранённые own-T emissions/predictions, затем FULL5/551/213, actual tokenFPR
и TP/FP/FN. Primary только C.40 с **actual** tokenFPR≤.40; C.35/.38 — sensitivity
того же arm, не T-selected rescue; unrestricted — отдельно. Controls: frozen
TV0/e6, lexical-only, historical GBM reference (другая процедура, не paired).
Неполная ветвь делает общую волну incomplete FAIL, не отрицательным quality
экспериментом. Полезная параллельная работа не отменяется из-за другой ветви.

При complete eligible best>.372 — сохранить собранную frozen configuration,
**VAL только по новой команде пользователя**. Иначе — wave7 hypothesis по
ошибкам/consistency diagnostics. Held закрыт в обоих случаях. Общие слабости
и data-signal bottleneck — проверяемая гипотеза, не причинный вывод из плато.

Научные payloads, raw inputs, matrices и review text — только native CI artifacts
с repository Actions read access, не application-encrypted vault. Ни новых
секретов, ни брокера ключей, ни внешнего хранилища. В Git/comments/summary —
только aggregate metadata. Старые encryption drafts не используются/не входят
в scientific registration. Условная прежняя60–90h оценка не возобновляется:
новый объём/очередь/реальная пропускная способность ещё не измерены.
