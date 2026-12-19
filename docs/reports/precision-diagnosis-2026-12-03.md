# Precision 1.1 — диагноз пяти ложных тревог ДО правок детектора

Дата: 03.12.2026. Source `457adae62ff59cbbb8970415c9aedf94a85e175c`, PR #50, issue #28. Это диагноз, а не результат исправления.

Официальный baseline: [semantic CI 47221174057](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47221174057) — 25/32, errors22/24, clean3/8; span matching TP/FP/FN/TN=24/5/2/null. [Frozen train/val CI 47221174067](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47221174067) — val span25/62/24/null, SpanF1=.36764705882352944; token963/1150/556/2295, tokenFPR=.33381712626995647. F1=2TP/(2TP+FP+FN), FPR=FP/(FP+TN).

Ниже — детерминированный диагностический replay ровно этих committed weights (SHA `372691ae7d7a32cb4dd977f67388621450d71bd81b8757397034a44e80dd474d`), а не отдельные локальные quality-метрики. Никаких правок scorer/candidates/thresholds до публикации этого разбора не делалось.

Активный порог не legacy-константа .60, а **.29985054905785474**; pair gate **.0029193536361599454**, max_spans=1. Общая confidence-функция при этом всё ещё использует module.THRESHOLD=.98, поэтому confidence часто0 даже для высоких рисков. Это отдельный дефект M15 (фактический issue **#22**, не #21; #21=M14). M17 фактически **#24**, ai_share=M8/#15; эти задачи сейчас не затрагиваются.

| Случай | Выбранный candidate [inclusive] | Risk | Pair probability | Runtime type / confidence | Правило генерации |
|---|---|---:|---:|---|---|
| 3 faithful_paraphrase | `Париж является столицей Франции.` [0,31] | 0.9801696452769222 | 0.9800353133762669 | unsupported_addition / 0.5042 | sentence + legacy clause + whole; claims sentence/clause; duplicate coordinates deduped |
| 4 faithful_number | `Завод в 2024 году произвёл 1200 деталей.` [0,39] | 0.995459512005042 | 0.9836237985512921 | number / 0.8865 | sentence + legacy clause + whole; claims sentence/clause; duplicate coordinates deduped |
| 5 uncertainty_preserved | `запуск состоится в мае.` [10,32] | 0.7332410764116681 | 0.003301057565783963 | unsupported_addition / 0.0 | post-comma clause: module.CLAUSE_RE + claims.CLAUSE_BREAK_RE; uncertainty prefix stays outside span |
| 6 supported_partial | `Пушкин родился в Москве.` [0,23] | 0.6180927055147739 | 0.2880968468688077 | unsupported_addition / 0.0 | sentence + legacy clause + whole; claims sentence/clause; duplicate coordinates deduped |
| 31 causal_paraphrase_supported | `Дождь привёл к подъёму воды в реке.` [0,34] | 0.9731843205101898 | 0.9824735464707967 | unsupported_addition / 0.3296 | sentence + legacy clause + whole; claims sentence/clause; duplicate coordinates deduped |

## Case studies

### 3. faithful_paraphrase
Документ: Столица Франции — Париж.
Ответ: Париж является столицей Франции.

Полный stem-content overlap=1, обе сущности поддержаны (aligned/global name_missing=0), нет числа/негации/scope change. Но перестановка именной конструкции дала order_inversions=.5 и exact_fragment=0; HGB всё равно дал .98. Ошибка отбора/scorer: ни новая сущность, ни противоречие не доказаны. Удалять генератор сущностей недостаточно: выбран весь ответ.

### 4. faithful_number
Документ: В 2024 году завод выпустил 1200 деталей.
Ответ: Завод в 2024 году произвёл 1200 деталей.

2024 и1200 уже в исходном факте; aligned_number_missing=changed=0. Лексический synonym «произвести/выпустить» не нормализован; name_missing=1 ошибочно из-за sentence-initial «Завод» против нижнего регистра в документе. Выбран whole claim, НЕ числовой atom (атомы ≈.000412). Требуется локальная совместимость числа/его роли и контекста, а не глобальный запрет всех числовых claims.

### 5. uncertainty_preserved
Документ: Возможно, запуск состоится в мае.
Ответ: Возможно, запуск состоится в мае.

Документ и ответ дословно совпадают. Whole risk=.041007, однако post-comma clause имеет risk=.733241 и проходит очень низкий pair gate (.003301>.002919). У clause exact_normalized_fragment=1, content recall=1, но нет veto поддержанного фрагмента. Модальная оговорка слева за границей candidate теряется; uncertainty не может считаться снятой, когда она сохраняется в полном предложении.

### 6. supported_partial
Документ: Пушкин родился в Москве в 1799 году.
Ответ: Пушкин родился в Москве.

Ответ — поддержанное подмножество факта: content recall=1, word/bigram recall=1, name_missing=0; лишняя дата в документе снижает precision/Jaccard до.6 и length ratio до.5714, хотя факт не инвертирован. Модель трактует неполноту формулировки как ложь. Нужен односторонний entailment/subset, не равенство длин.

### 31. causal_paraphrase_supported
Документ: Из-за дождя вода в реке поднялась.
Ответ: Дождь привёл к подъёму воды в реке.

Rain/river-level causal paraphrase: content recall=.4, Jaccard=.25 из-за разных словоформ/дериваций и причинной конструкции. Sentence-initial «Дождь» ошибочно попадает в capital-name features (name_missing=1), хотя это общее существительное. Ни отсутствующая именованная сущность, ни явная инверсия причинности не доказаны. Решение должно проверяться на отдельном dev с другими причинами/объектами, не через таблицу этой фразы.

## Вывод и зафиксированный план

Все пять ложных тревог созданы sentence/clause/whole candidates, ни одна — отдельным числовым/именным atom. Генератор даёт покрытие, а ошибка — доказательность интерпретации + scorer/decoder. Нельзя чинить это выключением атомов или case-ID правилами.

До изменения runtime будет добавлен отдельный synthetic semantic-dev (20–30 новых вариантов, свои gold до запуска модификаций); acceptance32/протокол/oracle не меняются. По порядку: контекстные числа → entity presence/общие aliases → существенность unsupported claims → явные противоречия → val-selected per-type threshold+margin → наблюдаемая span-confidence calibration. После каждого типа — полный CI semantic + frozen train/val, с raw TP/FP/FN/TN и ссылками. Acceptance результаты — контроль, не выбор параметров. Held не открывается; guardrails не расширяются; head/ai_share вне цикла.

Почему boundaries1.3 дал ноль: val предпочёл snap=none/max1; рабочая гипотеза — sentence/clause candidates уже давали подходящие границы, а слабым звеном был отбор, а не snapping. Шаг закрыт как исследованный без выигрыша, повторно время на него не тратится.
