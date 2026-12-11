# V7 — юридические искажения: дополнение к следующей общей волне

## Статус и границы изменения

Регистрация: `data/v7_legal_next_wave_plan.json`, `v7-next-common-legal-001`.
**Источник разрешён решением пользователя в указанном ниже scope.**
Подробное решение — `data/v7_legal_source_resolution.json`, разрешение общей
wave6 — `data/v7_wave6_authorization.json`. Повторного согласования перехода
после фактической FULL5 wave5 **не требуется**.

- Пользователь назначил `LICENSE.txt` (CC BY 4.0) авторитетным уведомлением
  корпуса для этого проекта; BY-NC в русском README сохраняется в provenance
  и относится к исключённым прочим материалам. Это ограниченный project scope,
  не утверждение, что один файл всегда отменяет любые чужие права.
- Реальные тексты пока **не скачивались и не открывались**. Пока нет реальной
  генерации 8k, новых training/OOF результатов и нового dispatch.
- Текущий snapshot wave5 `989ae52a186e0f5e4ab06dcc39af4aafca999314` и его
  146 execution / 7 frozen pins **не меняются**. Crash-recovery остаётся ровно
  в ранее разрешённых границах; уже завершённые fit/матрицы не переигрываются.
- Порядок: фактическая FULL5 wave5 → полная таблица/однозначный вердикт →
  **одна общая wave6: legal + оставшиеся комбинации**, без нового consent.
  Уже завершённые в текущем run комбинации, если такие появятся, следует
  аутентифицировать и принять, а не заново обучать те же heads/encoders.
- Отдельный legal-only/code-gate/monitoring workflow не разрешён. Common
  numerical recipe, source transport и workflow ещё требуют инженерной
  сборки/заморозки; это **не ожидание нового разрешения пользователя**.
- Зелёный DAG сам по себе не доказывает FULL5. Collector должен связать
  реальные journals, checkpoints и matrices с исходными A/C/T/frozen pins.
  Пока этот gate не выполнен, wave6 не запускается досрочно.

## 1. Источник, версия, ограниченный допуск

[irlcode/RusLawOD](https://github.com/irlcode/RusLawOD), версия 3.1;
revision на cutoff 2026-12-03:
`bb7469fad96be0ccbef44d2f22f03f0745948ee0` (2026-11-21).
SHA-256, Git blob identity и размеры просмотренных metadata/license файлов
закреплены в `data/v7_legal_source_approval.json`.

**Решение пользователя, не новый незакрытый licensing blocker:**

1. Использовать строго исходный `body/textIPS` нормативных актов как источник
   для генератора; TRAIN-only, реальные данные/расчёты только в CI.
2. Не использовать прочие материалы корпуса, `taggedTextIPS`, частные договоры,
   коммерческие комментарии или придуманные моделью «реальные законы».
   Техническая идентификация issuer/date/number нужна только для provenance и
   source-family isolation; в learned features она не попадает.
3. Корпусные тексты и тексты производных пар **не публиковать в Git/issue**.
   Производные ответы и labels создаёт наш генератор, но это не обнуляет
   исходную атрибуцию и не даёт blanket redistribution grant на исходный текст.
   Пользователь также принял именно внутреннее CI/TRAIN использование без
   продажи/перераспространения корпуса даже при консервативном прочтении NC.
   Это записано как его ограниченное решение, не общая оценка NC-compliance.
   Между CI jobs нельзя открыто перепубликовывать plaintext corpus cache:
   транспорт должен быть ограничен CI/защищённым cache, либо зашифрован.
4. **Оба уведомления** сохранять в source, positive, clean и control provenance:
   CC BY 4.0 из `LICENSE.txt` и BY-NC для исключённых прочих материалов из
   `README_RUS.md`. Ни одно не скрывается. Binding содержит SHA обоих файлов,
   source approval, scope resolution и exclusion registry.
5. Индивидуальные файлы с явно конфликтующими уведомлениями **исключаются
   по точному имени + SHA + причине до генерации**. Квоты и labels для них
   не «исправляются»; нехватка после исключения — FAIL, не повод обойти запрет.

`data/v7_legal_source_exclusions.json` поимённо исключает из corpus inputs
шесть уже известных metadata/notice файлов, в том числе `README_RUS.md`.
Новые реально обнаруженные XML exclusions записываются CI adapter в
`named-file-exclusions.json`. Registry не выдумывает имён ещё не прочитанных
XML и не заявляет, будто реальный per-file scan уже выполнен. Консервативный
filter исключает явные BY-NC, no-derivatives и all-rights-reserved notices;
точные names/hash остаются даже если следующий QC/квоты завершатся ошибкой.

Атрибуция: Saveliev, Denis; Kuchakov, Ruslan (2024), *The Russian Legislative
Corpus*, arXiv:2406.04855; RusLawOD; ИПС «Законодательство России».
Это первоначальные редакции, **не гарантия действующего законодательства**.
Синтетические ошибки не следует выдавать за настоящие редакции актов.

Upstream metadata для пяти lite volumes содержит MD5, не SHA-256. MD5
**не выдаётся за криптографическую аутентификацию**. Common source job должен
связать фактические SHA-256 volumes/XML/source manifest с своим CI identity
до XML processing. Транспортный producer ещё не реализован/не исполнялся
этой поправкой; подставлять произвольные XML из интернета или `Dataset/`
вместо закреплённого источника нельзя.

## 2. Что именно известно генератору

`spanver/v7_legal_distortions.py` не выдаёт словарную замену за юридический
semantic oracle. Например, «обязан → вправе» может не быть ложным свободным
утверждением. Даже изменение числа внутри неравенства иногда даёт следствие,
а не hallucination.

Поэтому первый реализованный, строго конструктивный task — **точность
дословного воспроизведения данного юридического фрагмента**. Каждый ответ
имеет одинаковую для clean/bad форму:

> Дословная формулировка приведённого фрагмента: «…»

**Дословная цитата ≠ свободный пересказ.**

Oracle доказывает: bad quote отличается от исходного source unit ровно
зарегистрированной операцией; clean quote совпадает. Он **не доказывает**
истинность/ложность этой формулировки как действующей нормы или её логическое
следование из всего законодательства. Удалять task frame и переносить эти
labels на legal entailment запрещено проверкой. Это ограничение доменного
auxiliary arm, а не заявление, что общая задача детектора заменена quote matching.

Для свободного юридического пересказа нужен отдельный semantic admission:
контекстные утверждения/условия и доказательство, что выбранное преобразование
действительно неподтверждено; текущая реализация такого допуска не даёт.

## 3. Объём, операции, координаты

Цель **8 000 искажённых примеров**, по 1 000 каждого вида:

| `distortion_type` | Операция | Существующий span type |
|---|---|---|
| day_basis | рабочие ↔ календарные дни, согласованные формы | temporal |
| bound_quantifier | не менее ↔ не более | scope |
| relative_time | до ↔ после временного события/даты | temporal |
| modality | вправе ↔ обязан, может ↔ должен, допускается ↔ запрещается | contradiction |
| exception_omission | удаление конечного исключения/оговорки | omission |
| deadline | изменение явно выраженного числом срока | temporal |
| article_reference | подмена числовой ссылки на статью | scope |
| amount | изменение суммы с сохранением числового согласования | number |

Плюс **8 000 парных clean** для эксперимента/контроля — они не скрываются в
числе «8k искажений». 16k строк не называются 16k независимых исходных актов.
Числа — preregistered targets, **не фактически уже сгенерированные counts**.

Операции ограничены явным синтаксисом: дни, временные события, мужской
единственный субъект для выбранных personal modals, полные конечные оговорки,
точные article/amount/deadline конструкции. Сложные вложенные оговорки,
инструкции поправок и неоднозначный парсинг не «ремонтируются». Для чисел
сохраняется класс русского согласования и разделитель тысяч. Полнота поддержки
всех возможных юридических формулировок не заявляется.

В каждом примере сохраняются:

- исходный XML SHA, SHA исходного текста и quotation unit, act/family identity;
- source edit `[start, end_exclusive)` и answer edit `[start, end_exclusive)`;
- точный inclusive Unicode span ответа и `distortion_type` **в самой label**;
- фиксированный `annotation_scope`, версия, координаты unit в исходном тексте.

Source unit/phrase/minimal-literal annotation назначается hash-правилом **до**
gold histogram fit. Source-unit label — явно целая частично неподтверждённая
единица цитирования, может содержать поддержанные слова; это не подмена
минимальных edit boundaries. Оба распределения длин публикуются отдельно.

У omission edit anchor в ответе zero-width, но **положительный span всегда
непустой**: сохранившаяся ошибочно приписанная дословная формулировка. Удалённому
исходному тексту не выдумываются координаты в ответе. Ни `.find()` первого
совпадения, ни byte-offset relocation, ни clipping/исправление gold не нужны.

## 4. own-A histogram/QC/isolation

- Whole-act family: issuer + signature date + act number; mutable portal ND
  не служит доказательством независимости разных редакций.
- Не более 8 исходных unit-кандидатов на акт; минимум 1 000 act groups в
  выбранном 8k pack. Exact/normalized clean-mate duplicates снимаются
  детерминированно **в candidate pool до quota selection**, с подсчётом причин.
- Для **каждого** refit-A/inner-A профиль длин строится заново только по его
  собственным gold spans. Ни global551, ни C/T/inner-target labels не задают
  генератору форму. Профиль и все own-A IDs входят в lineage.
- Bins — существующие `v7_span_style.BINS`, ось — whitespace tokens touched.
  Largest-remainder integer quotas; малый integral max-flow одновременно
  обеспечивает exact 1 000/type и общую гистограмму.
- Actual annotation histogram должен равняться integer quotas;
  `TV(annotation, own-A gold) ≤ 0.05`. Точное нулевое TV не обещается заранее.
- При нехватке реальных type/bin candidates — **FAIL**, не padding,
  переаннотация, обрезка tail, перенос примеров между folds, снижение 8k,
  выпадение типа, новый seed или favourable retry.
- `isolate_fit` проверяет transitive closure legal parent + own-A profile
  ancestors против исключённых C/T/inner targets. Strict merged geometry,
  normalized duplicates/conflicts и source/donor fingerprints обязательны.
  Exact fingerprints не доказывают отсутствие всех семантических/частичных
  совпадений; непрозрачные protected fingerprints применяет source/common
  admission без открытия VAL/held.
- Model inputs: только `document_text`, `model_output`. Metadata, type,
  edit position, clean и source/review flags в features не попадают.

Отдельный blind review: 6 контрастов/type × 8 × 2 = 96 строк, ключ отдельно
в CI artifacts. Создание packet/автопроверки не означают human review. В текущем
инженерном receipt `human_semantic_review_completed=false` и
`dataset_admitted_for_training=false`: реального pack/admission ещё не было.
Пользователь явно допустил bounded constructive-quotation arm в общую wave6;
это самостоятельное разрешение текущего scope, не молчаливое наследование
исключения wave5. Human review не заявляется, ограничения oracle и
экспериментальное предупреждение обязательны во всех реальных отчётах.

## 5. Контроли и допуск по OOF

В той же следующей общей волне preregister до T-results:

1. `legal`: исходный gold own-A + legal bad/paired clean.
2. `gold_repeat_control`: тот же schedule без новых legal labels, own-A gold
   repeat вместо дополнительных legal draws.
3. `legal_clean_control`: те же legal sources, только clean цитаты с повторами
   **в draw schedule**, а не duplicate JSONL data rows.
4. `no_legal_frozen`: неизменённая конфигурация без нового рычага, её уже
   завершённые weights/predictions/матрицы использовать, а не переобучать.

Также сохранить отчётные frozen references: исторический GBM ≈.372 (другая
процедура, не paired), TV0/e6/stronger ≈.369 и lexical-only. Никаких новых
fits для повторного получения их чисел.

Library задаёт равные **row draw counts**, но не выдаёт это за равенство
optimizer updates, LR, gold weights/exposures, token/window counts или времени.
Полный common numerical recipe ещё должен зафиксировать initialization, seed,
число updates, LR и фактические draw aliases для matched controls. Оmission
меняет длину: остаточную разницу tokens/windows надо измерить и раскрыть.
Training recipe/compute budget в этом дополнении **не изобретается**.

Требуются все 5 outer folds, по 3 inner + refit-A, собственные A/C/T,
реальные fit journals и raw matrices. Основной primary:
**SpanF1 при actual tokenFPR≤.40, policy на own-C с Cbudget=.40**;
TP/FP/FN обязательны. Чувствительности .35/.38 и unrestricted — отдельно,
не T-selected fallback. В таблице нужны отдельные lever/combination rows.

`compare_primary_oof` пересчитывает counts и необходимый gain gate: legal
строго лучше всех трёх зарегистрированных controls, одинаковые original
551 targets/213 spans и per-fold denominators, все primary actualFPR≤.40.
Отдельно показывает >.372 и >.45. SHA строки в arithmetic helper **не
аутентифицируют** raw evidence: это обязанность настоящего common collector.
Даже PASS этой арифметики оставляет `configuration_admitted=false`.

Окончательная конфигурация — только после источникового/QC/admission gate,
полного измеренного OOF gain и проверки frozen files. VAL требует результата
выше .372@actualFPR≤.40 **и новой команды пользователя**; held остаётся закрыт.

## 6. Что ещё реально не выполнено

Фактическая FULL5 closure текущей wave5; common numerical recipe/workflow,
source transport/SHA manifest в CI; реальный legal catalog, per-file scan,
8k + clean packs и review packet; hook в каждый own-A/inner-A fit; новые
FULL5 OOF и итоговый выбор. Scope источника и переход к wave6 **уже разрешены**,
новый licensing/consent запрос для этих границ не нужен. Unit tests не
подменяют ни генерацию корпуса, ни training/OOF. `tools/v7_legal_prepare.py`
по-прежнему отказывает до payload IO без actual closure и полного CI binding.

Условная оценка 60–90ч текущего дозакрывающего run принята пользователем,
но это не подтверждение фактического checkpoint1112/5004 или гарантия срока.
VAL требует отдельной новой команды после полного допустимого победителя;
разрешение wave6 **не** открывает VAL/held.
