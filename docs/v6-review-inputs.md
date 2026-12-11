# V6 Part1 — какие готовые файлы нужны

Пользователь выбрал существующие независимые разметки. **Сейчас они не загружены.** Можно прислать исходные CSV/JSON/JSONL и прежний guide без предварительного преобразования: сначала фиксируются их hashes, формат и историческая процедура; затем делается явно описанный lossless adapter. Пример ниже — контракт нового валидатора, не свидетельство существования разметок и не требование задним числом изменить их историю.

## Запрашиваемые материалы

1. Pass A и pass B: привязка к approved `pair_id` или однозначному input, spans/типы/inclusive-or-exclusive convention, clean/abstain, rationale. Два раздельных полных прохода по одному cohort.
2. **Оригинальный** guide и состав выборки, фиксированные до их разметки; дата/commit/другая ссылка фиксации и правило отбора. Новое предложение `annotation-guide-v6.md` не подменяет их исторический протокол.
3. Псевдонимы рецензентов/метод и независимость: видели ли predictions/старый gold/другой проход; чем подтверждается seal до арбитража. Личные контакты/секреты не нужны. Декларации не равны независимой проверке истории доступа.
4. Если проведён — арбитраж: финальные labels, причины, какие sealed A/B рассматривались. Если не проведён — нельзя выдумывать решения; после сравнения будет выдан список требуемых решений.

Не присылайте held. Целевой input universe — только approved TRAIN/VAL data-v4.1.0; old-gold/text/membership SHA сверяются до любых исправлений. Нужны одинаковые правила в обоих splits; «правим только val» не принимается. Загрузка model-prediction файлов не нужна.

## Canonical bundle для CI

Маленькие metadata/annotation-delta файлы могут быть отдельно versioned в `data/reviews/v6/`; сырые документы/ответы не дублируются в Git. Крупные исходники остаются внешними artifacts с SHA. Никаких credentials для доставки файлов не требуется. Преобразование исходного формата описывается и пинится, не стирает оригинальный SHA.

`manifest.json`:

```json
{
  "schema": "v6-blind-gold-review-bundle-v1",
  "source_registry": {
    "approved_data_manifest_sha256": "sha256-оригинального-approved-freeze",
    "training_data_sha256": {"train.jsonl": "sha256", "val.jsonl": "sha256"}
  },
  "guide": {"file": "original-guide.md", "sha256": "sha256", "locked_before_review": true, "lock_reference": "исходная фиксация"},
  "cohort": {"file": "cohort.json", "sha256": "sha256", "locked_before_review": true, "lock_reference": "исходная фиксация"},
  "selection": {
    "same_rule_train_val": true,
    "uses_model_predictions": false,
    "basis": ["gold_geometry", "uniform_random"],
    "rule_definition": "исходное, заранее зафиксированное правило"
  },
  "reviewers": [
    {"reviewer_id": "reviewer-A", "method": "human", "file": "pass-a.jsonl", "sha256": "sha256", "guide_sha256": "sha256", "independent": true, "saw_model_predictions": false, "saw_other_pass": false, "completed_before_arbitration": true, "attestation_reference": "ссылка на декларацию/фиксацию"},
    {"reviewer_id": "reviewer-B", "method": "human", "file": "pass-b.jsonl", "sha256": "sha256", "guide_sha256": "sha256", "independent": true, "saw_model_predictions": false, "saw_other_pass": false, "completed_before_arbitration": true, "attestation_reference": "ссылка на декларацию/фиксацию"}
  ],
  "arbitration": null
}
```

Строки SHA выше — **не рабочие значения**, а обозначения полей. Валидатор требует настоящие64hex. `cohort.json` содержит `records` с `pair_id`, `split`, `input_sha256`, `before_gold_sha256`, `stratum` (`short_span`, `boundary`, `source_overlap`, `random_control`, `census`, `blind_manual_flag`). Input hash — SHA256 canonical JSON `{"document_text":...,"model_output":...}` с `sort_keys=True,ensure_ascii=False,separators=(',',':')`. Gold hash — тем же способом canonical spans `start/end/type/text`,отсортированные по координатам.

Каждая JSONL-строка pass: `{"pair_id":"...","input_sha256":"...","status":"complete","spans":[{"start":0,"end":4,"type":"number","text":"точный slice"}],"rationale":"..."}`. Пустые spans допустимы только при complete clean. `abstain`/incomplete не считаются clean; нужно разрешение до завершения. Дополнительные поля/подсказки модели не молча игнорируются. Индексы canonical — Unicode code points/inclusive-end; adapter другого исходного convention должен сохранять оригинальный SHA и явное правило conversion до agreement.

При наличии арбитража поле `arbitration` содержит `file/sha256/arbiter_id/method`, `sealed_passes_sha256` (оба pass SHA) и `used_model_predictions:false`, `after_independent_passes:true`, `attestation_reference`. Строка решения: `pair_id`, `input_sha256`, `before_gold_sha256`, `spans`, `reason_code`, `reason`. Журнал нужен на **все** A/B-разногласия и все изменения старого gold,даже если A=B. Без арбитража validator может опубликовать agreement и coverage,но **не** пишет proposed dataset и не завершает Part1. Выбор решения не выполняется автоматически по большинству/качеству модели.

## Регистрация metadata до импорта labels

Даже корректного self-reported manifest недостаточно: прежде `compare/propose` его SHA фиксируется в versioned `model_session_v6_plan.json` (state `registered_existing_review_bundle`, `review_bundle_manifest_sha256`, `registration_reference`). Сначала проверяются оригинальные guide/cohort/procedure metadata, без просмотра A/B labels. Это регистрация **перед новым импортом**,не фальшивая дата первоначальной разметки. Сейчас state `awaiting_external_review_bundle`,поэтому corpus modes до предоставления/проверки входов блокируются. Нельзя подменить pass/cohort после просмотра disagreement без новой явно описанной процедуры.

## Режимы и честный статус

- `preflight`: проверяет план/guide pins и approved public metadata, **не читает TRAIN/VAL тексты**, не считает agreement, не меняет registry. `gold_review_completed=false`,parts2–6blocked.
- `compare`: пинит metadata/два pass/cohort, читает только approved TRAIN/VAL, считает agreement и pending arbitration counts. Не обучает и не меняет approved data. Если данные неполны/не совпадают/процедура неслепая — отказ,а не отбрасывание неудобных строк.
- `propose`: требует полный арбитраж. Пишет новый train/val proposal, before/after manifest и change log. **Это ещё не approved freeze**; текущий loader обязан отвергнуть proposal до отдельного успешного CI approval/новой версии. Full registry human-reviewed не заявляется по подвыборке. Никакого auto-promotion/held/нового fit.

Corpus modes — только manual CI без protected/acceptance context; local authored tests проверяют механику. Файлы отсутствуют → критерий review **BLOCKED**, а не «agreement100%/0правок/данные чистые».
