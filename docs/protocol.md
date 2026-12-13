# Протокол оценки SpanVer

**Версия протокола:** `1.0.0`
**Зафиксирован:** 2026-12-03, до изменений детектора и порогов.
**Обязательный идентификатор в каждом отчёте:** `protocol_version=1.0.0`.

Изменять протокол ради улучшения результата запрещено. Любое методическое изменение требует новой версии, отдельного PR и повторного расчёта всех сравниваемых baseline-значений тем же evaluator.

## 1. Данные и допустимые вычисления

- Все решения о весах, архитектуре, признаках, декодере, калибровке и порогах принимаются только на `train` и `val`.
- `test301`, `extra` и `held351_v3` являются protected evaluation data. Их предсказания и метрики разрешены только в GitHub Actions workflow `metrics.yml`, job `held-acceptance`, по расписанию или через ручной `workflow_dispatch`.
- Каждый protected run пишет dataset SHA-256, config/source SHA-256, actor, run URL, причину запуска и время. До любого открытия данных, в том числе для SHA, журнал `protected-access-v2` обязан сохранить `intent` через flush/fsync. После записи хешей — `authorized`; при любой ошибке разрешение не выдаётся. Старый журнал с записью только после SHA не подтверждает это требование задним числом. Результаты protected runs не используются для настройки.
- Структурная пересборка train/held с целью устранения утечек выполняется только в acceptance/data workflow. Она не вычисляет предсказания и качество; обращение к held фиксируется в access log.
- PR-вычисления качества ограничены train/val. Unit-тесты используют только маленькие синтетические fixtures.

## 2. Координаты и сопоставление фрагментов

Координаты символьные, Python Unicode code points, нумерация с нуля, `start` и `end` **включительно**. Корректный span удовлетворяет `0 <= start <= end < len(answer)`, а его текст равен `answer[start:end+1]`.

Для predicted span `p` и gold span `g`:

```text
intersection = min(p.end,g.end)-max(p.start,g.start)+1
union        = max(p.end,g.end)-min(p.start,g.start)+1
IoU          = intersection/union, если intersection>0, иначе 0
match        = IoU >= 0.5
```

Сопоставление однозначное и детерминированное. Predicted spans обрабатываются в порядке выдачи; каждый выбирает ещё не занятый gold с **максимальным IoU**. При равенстве IoU выбирается gold с минимальным исходным индексом, как в независимом baseline-аудите. Если подходящего gold нет, predicted span становится FP. Невыбранные gold становятся FN. Тип не влияет на TP и учитывается отдельно в `type_accuracy`.

Это тот же алгоритм, которым независимый аудит получил baseline. Для произвольного span detection метрическое TN не существует: множество всех возможных интервалов не является конечным набором аннотированных сущностей. Поэтому `span_level.tn=null` и `span_level.fpr=null`; это не заменяется нулём.

## 3. Токены

Токенизатор фиксирован регулярным выражением Python:

```python
TOKEN_RE = re.compile(r"\S+")
```

Токен имеет inclusive-границы `(match.start(), match.end()-1)`. Он покрыт интервалом, если **хотя бы один его конец** лежит внутри интервала:

```text
interval.start <= token.start <= interval.end
или
interval.start <= token.end   <= interval.end
```

Для каждого ответа строятся множества gold-covered и predicted-covered токенов, затем суммируются по микро-усреднению:

- TP: оба множества;
- FP: predicted, но не gold;
- FN: gold, но не predicted;
- TN: ни gold, ни predicted.

`token_fpr = FP/(FP+TN)`; при нулевом знаменателе результат `0` и `denominator=0` публикуется явно.

## 4. Ответы: pair-existence

Для M3/M5 используется **pair-existence**, а не исторический repository `pair_level`:

- actual positive: в gold есть хотя бы один span;
- predicted positive: детектор вернул хотя бы один span;
- TP/FP/FN/TN: стандартная бинарная матрица этих двух условий;
- `pair_fpr = FP/(FP+TN)`, то есть доля чистых ответов с любым флагом.

Совпадение координат не требуется для pair-existence TP. Исторический `pair_level`, где positive TP требует matched span, сохраняется только как `legacy_pair_level` для сопоставимости старых экспериментов и не используется для M3/M5.

## 5. Fragment-candidate FPR

Для M6 конечное множество задаётся **замороженным** `spanver.protocol_candidates.candidate_spans(answer)` (`audit-candidates-v1`): это неизменённая копия baseline `spanver.module.candidate_spans`, выделенная до изменений детектора. Regex предложений `[^.!?\n]+[.!?]*`, клауз `[^,;:]+[,;:]?`, минимум 10 символов после strip; для ответов до 20000 символов добавляются пары соседних клауз и весь ответ. Координаты уникализируются. Последующее расширение candidate generation детектора не должно менять знаменатель M6. Для каждого кандидата:

- actual positive: кандидат имеет IoU≥0,5 хотя бы с одним gold span;
- predicted positive: его **точные** `(start,end)` присутствуют среди выданных spans;
- по этим условиям строятся TP/FP/FN/TN и `fragment_fpr=FP/(FP+TN)`.

Predicted span, не входящий в candidate universe, остаётся FP в `span_level`, но не добавляется в candidate confusion matrix; их число обязательно раскрывается как `out_of_universe_predictions`. Это осознанное определение candidate-classification FPR, а не универсальная вероятность ложного интервала.

## 6. Формулы

Для каждого уровня:

```text
precision = TP/(TP+FP)
recall    = TP/(TP+FN)
F1        = 2*TP/(2*TP+FP+FN)
FPR       = FP/(FP+TN), если TN определён
```

Нулевой знаменатель precision/recall/F1/FPR даёт `0`; сырые знаменатели сохраняются. Усреднение микро: сначала суммируются счётчики всех ответов, затем вычисляются показатели. В JSON публикуются TP/FP/FN/TN, precision/recall/F1/FPR, число пар и формулы. Округление только для представления; сравнение gate использует значения из того же JSON.

## 7. Semantic acceptance

Файл `tests/fixtures/semantic_acceptance.json` содержит 8 clean и 24 error cases. Oracle-координаты записаны заранее и не вычисляются из предсказания.

- Clean case проходит только при `spans=[]`.
- Error case проходит, если каждый oracle span однозначно сопоставлен по §2 и нет дополнительных unmatched predicted spans.
- Тип сообщается отдельно и не входит в semantic pass/fail.
- Для всех результатов проверяются inclusive-координаты, диапазоны risk/confidence и допустимый тип.
- Каждый fixture — отдельный pytest ID. Цель M7: **32/32**.

Semantic acceptance — независимый функциональный контроль, не часть train/val и не источник обучающих примеров или эвристик под конкретный ID.

## 8. Целевые gate

| Метрика | Цель |
|---|---:|
| M1 span F1 | ≥0,55 |
| M2 token F1 | ≥0,58 |
| M3 pair-existence F1 | ≥0,65 |
| M4 token FPR | ≤0,35 |
| M5 pair-existence FPR | ≤0,30 |
| M6 fragment-candidate FPR | ≤0,20 |
| M7 semantic | 32/32 |
| M8 calibration max / LOO | ≤0,15 / ≤0,15 |

Окончательное закрытие M1–M6 возможно только на protected acceptance. Val-значения являются development gate и не подменяют held-результат.

## 9. Методика времени обработки: cold и warm (публикация существующей методики)

Этот раздел публикуется по явному запросу пользователя. Он **не меняет** версию1.0.0, данные, evaluator, сценарии, выбор образцов или численные gates. Исполняемый источник методики — `tools/benchmark_protocol.py`; фактический прогон и SHA исходников записываются в каждом `bench.json`.

### Что именно измеряется

- Для каждого backend/сценария запускается **отдельный Python worker**. Входы синтетические, длина в Unicode-символах точная; ответ1k/10k/50k/2M, документ до5k, дополнительно document2M+answer1k и оба2M. Текст повторяющийся: результат не является доказательством worst-case скорости на любом уникальном2M тексте.
- `cold_seconds` — `perf_counter` от первой обработки в worker до получения готового результата `verify`/`verify_model`. Он включает загрузку/разбор ранее не инициализированного ranker/head, проверку SHA артефактов, загрузку tokenizer/encoder и необходимых отложенных ML-imports, токенизацию, retrieval/все answer windows, извлечение пяти признаков, risk/precision/decoding, confidence и contractual ai_share. Для lexical ML-веса/torch не загружаются.
- Точный исторический cold timer начинается **после** `from spanver.module import verify` и подготовки входных строк; для model импорт `spanver.model_score` происходит **внутри** timer. Запуск интерпретатора, этот предварительный module-import и генерация fixture не входят в `cold_seconds`. Нельзя называть это полным shell-to-response временем.
- `process_wall_seconds` в родителе включает запуск worker, его cold **и все warm вызовы**, импорты/fixtures и завершение. Это не отдельная single-request latency и не подмена cold.
- Cold здесь означает отсутствие Python/model-resource cache в **новом процессе**, а не гарантированно очищенный файловый/page cache ОС. Предварительная проверка наличия/совместимости head/weights выполняется родителем до запуска workers и может прогреть файловый cache ОС. Disk-cold/reboot latency этим протоколом не установлена.
- После первого вызова выполняются **5** обработок при максимальной длине<2M, **1** при2M. Публикуются все `samples_seconds`, median и **max**. Gates проверяют **каждый** прогретый образец через `max_seconds`, не лучший/median. Каждый warm результат обязан иметь те же spans, что и первый.
- В `max_seconds` входят и повторная проверка membership/stat/symlink неизменяемых ресурсов, и ВСЯ обработка нового запроса. Допустим reuse уже SHA-проверенного неизменяемого encoder/head. Пользовательский текст/ответы между запросами не кэшируются; bounded memoization одинаковых encoder-input IDs существует только внутри одного запроса. Длина ответа, окна и retrieval ради скорости не сокращаются.

### Договорное «время обработки» и границы вывода

Исходные frozen gates steady-state сервиса:1k≤.025с,50k≤.8с,2M≤45с; пользовательские дополнительные:1k≤.03с,50k≤1с,2M≤60с.10k остаётся диагностикой. Их нельзя переписать или исключить проваленный сценарий ради приёмки.

Warm трактуется как время обработки запроса **уже запущенным сервисом с инициализированными неизменяемыми ресурсами**. Это полезная эксплуатационная характеристика, но она **не отменяет** startup/первый запрос. Поэтому оба числа обязательны; новый сессионный запрос cold50k≤1с проверяется по `cold_seconds` отдельно, а не объявляется выполненным после переноса загрузки за timer. При превышении честный статус cold остаётся FAIL/незакрытым даже при зелёном warm. Lexical cold публикуется отдельно, без приписывания ему стоимости model weights.

Например, [CI47255498718](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47255498718), frozen9033527: model50k cold1.458654306с / worst-warm.310860399с — warm PASS, **cold≤1 FAIL**; model1k worst-warm.042210481с — FAIL даже после инициализации. Lexical50k cold.077102859с / warm.059254084с, lexical1k cold.153927102с / warm.024467138с. Это значения данного CI, не гарантии для другого железа. Нельзя объяснить уже warm1k провал только стартом/imports без профиля. Следующие оптимизации должны сохранять обе серии, сценарии/сэмплирование и публиковать реальные CI результаты, а не экстраполяцию.


### 9.1. V5: реальная попытка compiled repair и незакрытые ограничения

[CI47489396680](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47489396680),source `40cf4484ac28fb1245ab99acf78f73fed4ea487f`: после profile реально реализованы specialization обоих numeric forests,батчинг совместимых одинаковой длины unpadded forwards и request-local dedup токенизации документа. Все4варианта сохранили byte-exact token/features/scored tables и исходные unique neural inputs на202val/dev/synthetic парах. Task fit,gold/evaluator/timer/limits не менялись; каждая variant-series измерена один раз,не повторялась ради удачного шума.

| Вариант | Отдельный init-only | Cold50k, исходный gate timer | Warm1k max, initialized processing | Warm50k max |
|---|---:|---:|---:|---:|
|baseline-frozen|1.455012999с|1.721245700с|0.058492194с|0.320596084с|
|specialized-forests|1.562566236с|1.837962929с|0.048824949с|0.309792824с|
|equal-length-batches|1.378508430с|1.684034226с|0.053516942с|0.334387399с|
|combined|1.614074415с|1.822888524с|0.048671961с|0.317932572с|

Init-only — дополнительный **отдельный fresh worker**,с тем же предварительным `from spanver.module import verify`,timer включает отложенные imports/SHA/model load,но не получает текста и не делает forward. Это не вычитание cold−warm и не hidden prewarm benchmark worker. Число нельзя заменить им `cold_seconds`; обычный cold по-прежнему включает первый полный запрос и может иметь другой page-cache/host noise.

Warm processing включает повторные artifact guards и всю работу запроса уже инициализированного сервиса. Это полезная эксплуатационная характеристика отдельно от startup,однако **все4варианта FAIL и warm1k≤.03,и cold50k≤1**; исходный1k≤.025 также FAIL. Никакое переименование processing/initialization не закрывает эти gates. Combined уменьшил warm1k58.492→48.672мс,но увеличил cold50k1.721→1.823с: он не продвигается как non-regressing runtime. Предыдущие31.7мс/.9327с другого CI не подставляются вместо этих значений.

Отдельный cProfile после repair (overhead,не gate) показывает warm1k cumulative neural forward23.546мс,precision16.381мс,lexical scorer13.977мс. Эти вложенные времена не складываются как независимые затраты и не доказывают нижнюю границу,но опровергают объяснение прогретого48.672мс только startup/imports. В1k profile один forward: batching не может объединить то,чего нет. Реальная ограниченная repair-попытка закончилась без PASS,не доказана невозможность любых будущих оптимизаций. Требование скорости остаётся **незакрытым**,а initialization/processing различаются лишь для прозрачной эксплуатации,не для смягчения приёмки.

[Полные4×6сценариев/все5или1warm samples/профили/SHA](reports/model-session-v5-part4-ci.json). Ни длины/окна/retrieval/признаки,ни исходные .025/.8/45 и дополнительные .03/1/60+cold1 gates не сокращались. Held/новый blind-контроль не использовались для repair.

## 10. Новый исследовательский отбор: `gold551-oof-v1` (пререгистрация)

Этот **отдельный selection protocol** фиксируется до первого нового corpus-fit.
Evaluator, формулы и его `protocol_version=1.0.0` (§2–8) **не меняются**;
в новых отчётах дополнительно обязателен
`selection_protocol_version=gold551-oof-v1`. Закрытые Phase S/P,
MT/probe, noise и curriculum/type studies остаются терминальными: их планы,
числа, правила +.005 на VAL и receipts не переопределяются этим разделом.
Новая методика и новые baseline-fit зарегистрированы отдельно в
[data/v6_oof_plan.json](../data/v6_oof_plan.json) и
[плане исполнения](v6-oof-plan.md), в текущем исследовательском draft PR50.
Этот раздел сужает разрешённый в §1 train/val development: **в данной стадии
выбор рецепта/порогов только на TRAIN, VAL — один финальный confirmation**.

### 10.1. Эталон, популяция и утечки

- Scoring population OOF: **ровно существующие gold-only551 пары /213 spans**
  (`549 gold_v3 +2 safe mfava_train_v3`), не новые human A/B labels.
  Все варианты оцениваются по одному уже исправленному C1/C1U/P1 + exact
  endpoint эталону. Старая метка используется только как training ablation,
  не как альтернативный scoring reference. Ни VAL, ни held не переобозначаются.
- Три внешних фолда: label-blind connected full raw/normalized/component
  documents, document IDs и доступные source links; largest-first, SHA tie
  break, наименее заполненный fold. Все551 получают ровно одно внешнее OOF
  предсказание. Публикуются размеры, компоненты, SHA allocation и exclusions.
- Из **каждого** fit удаляются и проверяемые gold, и любые TRAIN/weak/synthetic
  строки с их документами, известными source parents или donor hashes.
  `derived_from_pair_id`/`source_pair` разрешаются транзитивно: короткий
  fragment не становится независимым от большого родительского документа.
  Неизвестная явная связь/цикл — fail closed. Aux-bridge удаляется из fit,
  а не используется для искусственного слияния всех gold в один компонент.
- В контроле этой новой стадии консервативно исключён **весь historical
  ru_clause_gen_v19**: corpus name не устанавливает donor-document lineage.
  Поэтому новый leakage-adapted common control **не объявляется точным
  повторением** старого2584-parent control. Новые точки сравниваются с новым
  OOF control, плюс отдельный жёсткий исторический VAL guard ниже.
- Microclaims и весь replacement vocabulary заново строятся **только из
  fit-подмножества**. Не генерировать на full TRAIN с последующей фильтрацией.
  Никаких all-TRAIN fitted scores, IDF, cached heads/gates или calibration.
  IDF и новые lexical families в данном common-base исследовании **не нужны и
  не используются**. Все supervised lexical/gate/head компоненты fresh.
- Разрешены только exact SHA-pinned **input-only** признаки старого cache:
  pure lexical vectors и20 статистик пяти каналов неизменного pretrained
  encoder. Все old risks/configs/head/gate outputs удаляются; lexical-score
  column создаётся новым fit. В новом control head **нет generated microclaims**:
  даже отбор по availability старого cache не должен зависеть от глобального
  vocabulary/unit selection. Head использует только safe parent rows, candidate
  lexical scorer — fit-only regenerated microclaims с fresh pure extraction.
  Отсутствующие нейроканалы не выдумываются; gold/parent имеют настоящие каналы.
  Это не доказательство отсутствия upstream pretraining/парафразной экспозиции.

### 10.2. Пороги тоже вне внешнего фолда

Для внешнего fold `f` внутренний calibration fold — `(f+1)%3`; inner-model
обучается без **обоих** этих фолдов и их lineage. Только inner-model scores
и gold внутреннего calibration fold выбирают его operating point. Затем
новый outer-model fit на остальных двух фолдах получает **уже frozen** policy
и предсказывает fold `f`. Внешняя gold не участвует ни в fit, ни в выборе его
порогов. Это трёхфолдовый nested calibration с одним фиксированным внутренним
holdout, не полный inner3-CV и не подбор удачного разбиения.

Начальные type cuts=.5, pair gate=0 — новые label-independent constants.
Декодер `structured-independent-v4` и blend90/10 остаются исторически fixed
для всех; их прошлый VAL selection честно оговаривается. Selector:
прежний bounded multistart type-cut search (cap32/global96/passes2), собственный
pair-gate frontier, ещё один type search/frontier; objective SpanF1, затем
recall/precision/−tokenFPR/−FP, бюджет tokenFPR≤.35. Ни old-F1/dev floor, ни
выбор checkpoint, ни VAL rescue. Legacy helper JSON field `val` в внутренних
search traces означает переданную TRAIN calibration population, не доступ к VAL.

### 10.3. Заранее заданная цепочка агрегата

Предыдущий RuFacts→gold-only уже содержал endpoints и gold×4. Поэтому их нельзя
«прибавить снова». Новая цепочка явно **декомпозирует** этот рецепт:

1. Fresh leakage-adapted common HGB control; одинаковая схема five-channel head.
2. RuFacts(.2 weak classification, UNKNOWN weights0)120 raw Newton trees →
   три **gold-only** passes (bias/all old leaves update +40 новых trees каждый),
   training gold **до** endpoint proposal, multiplier1.
3. Тот же рецепт с independently evidenced endpoint corrections. Из14raw
   corrections7TRAIN и5VAL пар изменились после rebuild; в OOF меняется только
   TRAIN-часть, evaluation reference уже fixed. Исправления **обязательны по
   качеству данных**, даже если marginal OOF point не улучшится: не возвращать
   доказанную ошибку метки ради F1. Отдельный refit/Δ показывает эффект обучения,
   не переписывание эталона. Это не добавляет14новых gold pairs.
4. К последнему retained рецепту добавить **ровно fixed filtered800**, не6000:
   только в pretraining вместе с RuFacts, с20% effective pretraining mass
   (synthetic weight sum=.25×RuFacts sum); tree budget прежний120.
   **Все три финальные passes остаются исключительно gold551 subset**,
   head/gate — только gold. Никакой одновременной gold+silver финальной смеси.
5. К retained после шага4 добавить gold×4 во всех финальных candidate/gate/head
   weights при неизменном L2. Это ослабляет относительное regularization,
   а не добавляет gold или меняет positive×4 внутри существующего target rule.

Шаги4/5 сохраняются только при **строго большем primary outer OOF SpanF1**
против предыдущего retained рецепта и OOF tokenFPR≤.35; tie сохраняет простой
вариант. Не принятый слой не попадает в следующий. Каждая из пяти arms имеет
собственные3inner+3outer fits, каждый с independent-process exact refit.
Ещё2full-data fits (control/selected) также refit exact: **32 fit bundles,
64 с повторениями, по3 supervised components**. Независимый exact refit —
проверка воспроизводимости, не независимая выборка и не новая human truth.

Contradiction specialist из прошлой стадии:0VAL candidates —
**«непроверенный сценарий»**. Новых specialist/route экспериментов здесь нет.

### 10.4. Точки, интервалы, freeze и единственный VAL

- Для **каждой** arm: полные raw matrices и primary outer OOF point+95% CI.
  20 000 whole-document/source-component bootstrap draws, seed20261204;
  whole-pair sensitivity20 000/seed20261203 сохраняет всю пару целиком.
  В sensitivity нельзя пересобирать отдельные spans/tokens как независимые.
- Заранее family7:4candidate-vs-control +endpoint-vs-before +synthetic-vs-previous
  +weight-vs-previous. Paired ΔCI, Bonferroni simultaneous CI и Holm для SpanF1;
  tokenFPR — отдельная family7. Point retention/gate не подменяется p-value.
- Эти CI условны на fitted inner/outer models, их policies и observed labels.
  Bootstrap не повторяет обучение, overlapping fold training и adaptive recipe
  selection; winner interval не является полностью selection-corrected.
  OOF551 **не устраняет annotation noise** и не гарантирует более узкий CI,
  чем VAL150: важны число error spans, document dependence и домен.
- После OOF freeze выбирается одна final recipe. Её и control final policies
  **однократно** подбираются на их TRAIN OOF raw score tables; это отдельная
  development selection, не primary honest outer OOF. Два full TRAIN fits,
  policies и SHA сохраняются **до любого VAL inference**. Другим кандидатам
  full model для VAL не создаётся. Selection CI заканчивается без VAL inference.
- Только после terminal successful selection receipt и committed choice
  отдельный `confirm` CI загружает эти bytes и измеряет **одного** финального
  кандидата плюс control на неизменной исправленной VAL150. Ни fit, ни поиск
  порога, ни выбор другой arm после этого. VAL многократно использована раньше:
  confirmation описательный, не новый независимый контроль.
- `research-candidate v2` только при primary **OOF ΔF1≥+.01 absolute** и VAL F1
  не хуже нового control. Дополнительная защита от ослабления нового control:
  final VAL≥**.4369747899159664**, прежний fresh-common point. Все points/CI
  публикуются независимо от PASS. Это **не product promotion**, не лицензия на
  held, не доказательство значимости/эквивалентности/достигнутого ceiling.
- Никаких favorable repeats. Infrastructure/fixture failure до corpus-fit
  регистрируется отдельно; любой corpus-stage failure/partial fit требует
  явного нового решения, а не молчаливого перезапуска. Старые studies закрыты.


## 11. Новые prospective studies: honest primary / contract40-v1

Исторические версии§10/gold551-oof-v1 и их receipts immutable/closed. Для новых
исследований primary metric — **honest outer TRAIN OOF** с thresholds из inner
TRAIN CV; никакого threshold fitting по outer labels. После recipe selection
frozen full-TRAIN model/policy проверяются на VAL единожды, только winner и
заранее объявленный comparator. Pooled OOF policy-selection maximum — отдельная
optimistic development metric, не primary honest outer OOF.

Contract: **F1≥.50, tokenFPR≤.40**. Selection: максимум измеренного honest OOF F1
среди points FPR≤.40; .35—soft preference только при exactF1tie, не veto для
более высокогоF1в(.35;.40]. Point feasibility не гарантирует population budget;
CI обеих метрик и paired differences обязательны. Research-v2/продукт не
переименовываются по одному relaxed budget; старые receipts/gates неизменны.

Исторические VAL-selected показатели всегда рядом с ярлыком
**`selection-inflated`**. Historical.437vsnew.343не causal threshold-only ablation:
менялись control TRAIN population/augmentation/head mechanics. Нельзя выводить
будущий held.38–.42или architecture ceiling из этих точек. Состав и ограничения
rebaseline42rows явные; missing honest architecture results не подменяются
полным supervised model на собственном TRAIN.

[Contract40 preregistration](v6-contract40-plan.md),
[human readiness](annotation/new-gold-v6-handback-readiness.md),
[fresh50–100eval proposal](annotation/new-gold-v6-fresh-eval-proposal.md).
Future held требует отдельного разрешения и policy/model freeze **до** доступа;
ни tuning, ни выбор model/checkpoint на held. Speed warm1k/cold50k red/frozen,
PR50 draft, no automatic promotion/TRAIN admission. Отчёт использует
[honest-primary template](templates/stage2-quality-with-ci.md).

## 12. Токенный рабочий профиль продукта и обязательный next-wave sweep

Это отдельная продуктовая постановка по прямой команде пользователя: **micro token F1≥0.50 при actual tokenFPR≤0.40**. Она не меняет evaluator `1.0.0`, токенизацию `\S+`, endpoint coverage, gold, denominators, A/C/T, старые M1–M8 и основной SpanF1-вердикт wave5/wave6. В частности, дополнительный порог продукта .50 не переписывает формальный M2≥.58 из §8.

### 12.1. Уже существующая допустимая FULL5 точка

Рабочий эмпирический токенный профиль **`frozen-TV0-e6-C40-token-product-OOF-v1`** зафиксирован по уже исполненному frozen TV0/e6 control, а не получен новым подбором порога:

|Уровень|F1|FPR|TP / FP / FN / TN|
|---|---:|---:|---|
|**Token — рабочий дополнительный профиль**|**0.552563**|**0.313318**|**4431 / 4211 / 2965 / 9229**|
|Answer pair-existence той же конфигурации|0.516129|0.227528|96 / 81 / 99 / 275|
|Span той же конфигурации|0.369231|не определён|72 / 105 / 141 / —|

Все **551 TRAIN-пара /213 gold-spans**, пять исходных outer folds. Token-positive denominator7396, negative13440. Политики — исходные own-C budget.40, arm `stack_native_stronger_inner_OOF__no_unit_merge__fpr_budget`; энкодеры/lexical/IDF/head не переобучались. Источник — actual closure [49159935438](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49159935438), adopted control `wave3_best_frozen`; точные native artifact identities и per-fold components в [машиночитаемом профиле](../data/v7_working_token_product_profile.json). Native collector проверен в admission wave6; decoded/native JSON не выдаются за один byte-identical файл.

**Смысл рабочего профиля:** на измеренном TRAIN FULL5 OOF имеется токенная точка, удовлетворяющая дополнительной продуктовой цели. Это не доказательство гарантированной population-FPR, не VAL/held confirmation, не готовый production release и не улучшение SpanF1>0.372. Профиль требует ровно сохранённых пяти моделей/heads/C-policies и явно зафиксированной маршрутизации; измерена исходная own-T allocation, не произвольный document-hash production route. Нельзя заменить их одним full551 refit или назвать текущую OOF-точку подтверждённым качеством такого нового refit/route.

Указанный пользователем reference0.694@0.304 здесь ещё не аутентифицирован по source/profile/metric scope. Его уровень не угадывается: он не заменяет pair-existence0.516129@0.227528 у данного frozen профиля и не переносится на токены.

### 12.2. Полная кривая: исполнена параллельно по новой прямой команде

**Прежнее ожидание complete-wave6 отменено новой прямой командой пользователя.** Отдельный registered **token F1/tokenFPR sweep** и **answer-existence F1/FPR sweep** фактически выполнен параллельно, [run49176255194](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49176255194), attempt1, source `0b77a6928666095b2fa75ef42e7247cee60a4f35`, **SUCCESS**. Все пять folds и raw matrices; ноль encoder/lexical/IDF/meta refits и model/generator inference. Исходная неисполненная пререгистрация не переписана: новое основание и scoped entry point — в [parallel amendment](protocol/v7-parallel-token-answer-amendment.md). Успех sweep не объявляет legal/self ветви complete.

- Полная threshold-кривая содержит все точные score breakpoints, inclusive `score≥threshold`, endpoints и явный abstain. Используются неизменные frozen decoder geometry/count/NMS/min-length, исходные token и answer знаменатели. Никакого округления scores до выбора точки.
- Honest comparative profile выбирает threshold только по каждому own-C с соответствующим token или answer objective; затем один раз измеряется на own-T и агрегируется FULL5. Это сохраняет основной A/C/T смысл.
- Pooled outer-OOF кривая и её эмпирическая допустимая точка могут использоваться для **явно разрешённого development-выбора продуктового порога**. Это легитимная отдельная цель, но такой TRAIN-selected профиль маркируется как development-selected, а не выдаётся за независимый blind confirmation и не спасает основной wave6 SpanF1-вердикт.
- Публикуются CSV/JSON, F1–FPR SVG, token/answer raw TP/FP/FN/TN, source/policy/matrix SHAs, выбор порога и точный recheck неизменённым evaluator. Existence-point и honest-C point различаются в отчёте; при отсутствии допустимой точки честный ответ — «нет», без нормализации/отбрасывания данных или снижения минимума.
- При существовании нового подходящего профиля — обновить эту секцию и [юридический меморандум A7](reports/legal-memorandum.md#a7) с точными данными и ограничениями. Текущая уже измеренная frozen точка не отменяет обязательства построить полную кривую.

Пререгистрация: [v7-next-wave-token-product-sweep](protocol/v7-next-wave-token-product-sweep.md). **VAL по-прежнему только при допустимом полном SpanF1 winner>0.372@tokenFPR≤.40 и новой прямой команде; held закрыт.** Автоматическая gold-consistency — отдельный proxy в отчёте, не human-human agreement и не доказанный потолок разметки.


### 12.3. Фактические FULL5 curve-результаты

|Режим frozen-TV0/e6|Token F1 @ tokenFPR|Answer F1 @ answer FPR|
|---|---:|---:|
|**Исходная принятая C40 подпись (не переизбрана)**|**0.552562664 @ 0.313318452**|0.516129032 @ 0.227528090|
|Новый own-C выбор **token** objective|0.549570648 @ 0.348288690|0.525773196 @ 0.255617978|
|Новый own-C выбор **answer** objective|0.544584463 @ 0.468005952|0.566893424 @ 0.339887640|
|Pooled TRAIN-development, **token** objective|0.555228362 @ 0.380580357|0.535000000 @ 0.275280899|
|Pooled TRAIN-development, **answer** objective|0.536493374 @ 0.517931548|0.571428571 @ 0.393258427|

Новый честный own-C token-профиль проходит ≥.50/≤.40; официальный исходный профиль остаётся отдельной принятой точкой. Answer-selected строки могут превышать **tokenFPR .40**: их admissibility относится только к answer-цели. Лучший observed answer-development среди четырёх — lexical F1 **0.588983051 @ answerFPR 0.387640449**, с **tokenFPR 0.568080357**, поэтому это не токенный профиль.

**Все точки FPR≤.40, а не выборка Pareto/winner:**

|Профиль|Полных thresholds|Token≤.40 CSV|Answer≤.40 CSV|Полная CSV|SVG token / answer|
|---|---:|---|---|---|---|
|frozen-TV0-e6|9106|[315 точек](reports/v7-evidence/parallel-token-answer-sweep/frozen-TV0-e6/token_level-all-FPR-le-0_40.csv)|[531 точка](reports/v7-evidence/parallel-token-answer-sweep/frozen-TV0-e6/pair_existence-all-FPR-le-0_40.csv)|[9106](reports/v7-evidence/parallel-token-answer-sweep/frozen-TV0-e6/all-thresholds.csv)|[token](reports/v7-evidence/parallel-token-answer-sweep/frozen-TV0-e6/token_level-F1-FPR.svg) / [answer](reports/v7-evidence/parallel-token-answer-sweep/frozen-TV0-e6/pair_existence-F1-FPR.svg)|
|lexical-native-frozen|7759|[263](reports/v7-evidence/parallel-token-answer-sweep/lexical-native-frozen/token_level-all-FPR-le-0_40.csv)|[445](reports/v7-evidence/parallel-token-answer-sweep/lexical-native-frozen/pair_existence-all-FPR-le-0_40.csv)|[7759](reports/v7-evidence/parallel-token-answer-sweep/lexical-native-frozen/all-thresholds.csv)|[token](reports/v7-evidence/parallel-token-answer-sweep/lexical-native-frozen/token_level-F1-FPR.svg) / [answer](reports/v7-evidence/parallel-token-answer-sweep/lexical-native-frozen/pair_existence-F1-FPR.svg)|
|mixed-gbm-small-base-boundary|9932|[316](reports/v7-evidence/parallel-token-answer-sweep/mixed-gbm-small-base-boundary/token_level-all-FPR-le-0_40.csv)|[564](reports/v7-evidence/parallel-token-answer-sweep/mixed-gbm-small-base-boundary/pair_existence-all-FPR-le-0_40.csv)|[9932](reports/v7-evidence/parallel-token-answer-sweep/mixed-gbm-small-base-boundary/all-thresholds.csv)|[token](reports/v7-evidence/parallel-token-answer-sweep/mixed-gbm-small-base-boundary/token_level-F1-FPR.svg) / [answer](reports/v7-evidence/parallel-token-answer-sweep/mixed-gbm-small-base-boundary/pair_existence-F1-FPR.svg)|
|mixed-gbm-base-boundary|9874|[309](reports/v7-evidence/parallel-token-answer-sweep/mixed-gbm-base-boundary/token_level-all-FPR-le-0_40.csv)|[494](reports/v7-evidence/parallel-token-answer-sweep/mixed-gbm-base-boundary/pair_existence-all-FPR-le-0_40.csv)|[9874](reports/v7-evidence/parallel-token-answer-sweep/mixed-gbm-base-boundary/all-thresholds.csv)|[token](reports/v7-evidence/parallel-token-answer-sweep/mixed-gbm-base-boundary/token_level-F1-FPR.svg) / [answer](reports/v7-evidence/parallel-token-answer-sweep/mixed-gbm-base-boundary/pair_existence-F1-FPR.svg)|

Полные11-count JSON, точные пороги и paired conditional CI: [фактический отчёт](reports/v7-parallel-token-answer-sweep-FULL5.md), [20 строк TP/FP/FN/TN](reports/v7-evidence/parallel-token-answer-sweep/RESULTS.md), [result.json](reports/v7-evidence/parallel-token-answer-sweep/result.json). [Authentication](reports/v7-evidence/parallel-token-answer-sweep/authentication.json): шесть bot-authenticated SHA-framed CI-payloads, native artifact `16702620341`, ZIP SHA `0ae768c0a2c235641f213e96080fb7b38b8a3436c06531bc9d5129c7de531be4`; все4 native curve.json byte-SHA восстановлены из публичных aggregate counters. Raw source/per-pair matrices остаются в native artifact, не в Git/comments.

Минимумы/знаменатели не менялись. Pooled curve выбирает единый threshold при исходных per-fold geometries, в отличие от исходных пяти C40 thresholds. Mixed-small-base не достигает token .50 ни в новом own-C, ни в pooled-development; mixed-base own-C **.499115044 — FAIL**, не округляется до .50. Все4 honest answer-профиля проходят свою отдельную цель. CI — marginal conditional на фиксированных моделях/policies, не selection-corrected и не гарантия population budget. Основной wave6 SpanF1-вердикт и все VAL/held ограничения неизменны.

### 12.4. ONE final wave6: terminal closure, not complete legal/self science

По новой прямой команде выполнен ровно один amended final run
[49178696806](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49178696806),
attempt1, source`70788cc03fb6556db094b442e959bd3d15f09982`.
**WAVE6 CLOSED: mixed FULL5 .334177215@.364806548 и .358839050@.317633929;
legal TECHNICAL FAIL; self-training FAIL; >.372 нет; VAL/held CLOSED.**
Сборщик/terminal accounting успешен; native workflow `failure` из-за честно
сохранённых падений ветвей. Неполные legal/self метрики — **null, не нули**.
Исходный frozen FULL5 TV0/e6 .369230769@.313318452 остаётся выше новых mixed
arms; native поле best.358839 относится только к новым wave6 arms. Исторический
GBM .37156 — другая3fold популяция, не paired FULL5 winner.

Реальный input-only QC:2605→2604 допустимых/1 целая quarantined строка, два
`U+0306` в документе shard6; оба фиксированных tokenizer независимо видят те
же два пропуска. Минимум2048 не снижен. Остальные15 старых shard failures
аутентифицированы как иной общий score/offset guard; coverage repair его не
устраняет, слепого teacher retry не было. Python legal-reader дошёл до прежнего
общего XML size/count guard и честно завершился TECHNICAL FAIL; конкретный
подслучай этого guard в native evidence не сохранён и не угадывается.

[Полная terminal таблица, причины и proxy](reports/v7-wave6-final-terminal.md),
[неизменённый native verdict aggregate](reports/v7-evidence/learning-wave6-final/terminal-verdict.json),
[run/job/artifact authentication](reports/v7-evidence/learning-wave6-final/terminal-authentication.json).
Raw matrices/emissions/journals и точные byte/QC examples — только native CI.
Первоначальный автоматический successor оказался skipped из-за transitive
Actions `success()`. [Отдельный scoped next-wave successor](protocol/v7-wave7-error-navigation.md)
без failed-ancestor dependency **фактически завершился SUCCESS**:
[49180295461](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49180295461),
attempt1, source`f22e3d77d9f69e50590e25756297770a2fabbe89`.
[Реальный FULL5 error audit](reports/v7-wave7-error-navigation-FULL5.md): у frozen
**141 FN=3 unrepresentable+138 representable**, из них129 с exact native boundary;
**81/105 FP на clean answers**. Следующие рычаги — own-A localization/hard-negative
objective и crossfitted clean-answer gate, не расширение почти полного candidate
lattice и не повтор encoder-fusion. Это TRAIN-development navigation, **не новое
обучение** (actual new fits0), не causal proof и не blind confirmation. Human
agreement/annotation ceiling остаются неизвестны; product sweep выше завершён
независимо. **VAL требует НОВУЮ прямую
команду после допустимого полного SpanF1>.372@actual tokenFPR≤.40; held закрыт.**
