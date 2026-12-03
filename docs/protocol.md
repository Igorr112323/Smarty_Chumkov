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
