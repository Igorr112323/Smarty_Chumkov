# После V6: укрепление доказательств и отчётность этапа 1

## Границы разрешения

V6 принят пользователем как **завершённый отрицательный результат**. SELECT,
QC/replay, AI250 A/B/seals/arbitration, silver, nested stack, freeze и финальный
VAL не повторяются. Их планы/числа/квитанции не редактируются. Нет нового VAL,
held, merge, release или runtime promotion. Все новые численные операции —
только manual CI этой ветки, attempt 1; никаких локальных corpus fits/метрик.

Очередь работ: (1) OOF trade-off; (2) единый технический отчёт с реестром
экспериментов и полной матрицей ТЗ; (3) один отдельно ограниченный современный
encoder-трек; (4) документация скорости, release-readiness без публикации и
синхронизация текущих статусов из CI. Этот документ сам не разрешает произвольные
новые архитектуры, данные, label changes или настройку по VAL.

## 1. Предварительная регистрация кривой, до первого её расчёта

**Frozen winner = финальный `stack_gbm`** из freeze CI47663197437, не более ранняя
база с историческим именем `winner`. Configuration SHA
`a6a0c181f63ac44d62b31921043fe796f841cd2621693a529db08f35a5743b1e`,
policy SHA `10fe9e2acc620c388fda93abda2ed7af196d6891108565b688a3c8d290f743e8`.
Ни эти bytes, ни обученные модели не меняются. Исходники/артефакты/методика
закреплены в [машинном плане](../../data/stage1_tradeoff_plan.json).

### 1.1. Что означает «полная кривая»

Публикуется **весь заранее заданный однопараметрический путь**, а не четыре
удачные точки: λ=−1.000001, затем −1…+1 с шагом .001, затем +1.000001.
К каждому из пяти type thresholds добавляется одно и то же λ; разности
между типами сохраняются. Pair gate, margin, score values, features, candidates,
ranking, structured split/novelty/secondary rules не меняются. Крайний строгий
порог обязан вернуть пустые spans. Фиксированный pair gate может ограничивать
даже наиболее мягкий край. Нельзя монотонизировать фактические точки: decoder
может менять primary/split intervals при повышении порога.

Это **полная конечная сетка из 2003 точек**, не математический supremum по всем
вещественным порогам, не глобальный optimum всех class/gate/decoder policies и
не новый accepted operating point. CSV содержит F1, реализованный tokenFPR,
семь span/token counts и обе серии CI **для каждой точки**; SVG показывает
несглаженный путь и pointwise F1 limits. Сетка и её разрешение остаются видимыми.

### 1.2. Две разные интерпретации, которые нельзя смешать

**A. Кривая frozen-policy OOF-development.** Только сохранённые внешние scores
`stack_gbm`, исходные corrected TRAIN551/213 labels и frozen full-OOF policy.
Точки для бюджетов .20/.30/.35/.40 — максимум F1 на этой сетке при
**реализованном** tokenFPR≤бюджета; при равенстве: меньший FPR, больший recall,
precision, меньше FP, меньший |λ|, затем меньший λ. Никакой интерполяции в
несуществующую ровно .20/.30/.35/.40 точку. Показываются фактический FPR, F1 и
потеря против лучшего F1 **на том же пути**. Поскольку full-OOF policy, семейство
и бюджетный максимум выбраны с использованием этих же OOF labels, это
**selection-optimistic development**, а не независимая оценка достижимости.

**B. Отдельные disjoint-policy outer points.** Для каждого старого внешнего
fold f берутся сохранённые inner whole-chain scores на calibration fold
(f+1)%3 и **его собственная** ранее сохранённая inner-policy, не full-OOF policy.
Та же сетка и то же правило выбирают λ под каждый бюджет только по calibration
labels; затем frozen λ применяется к сохранённым outer scores. Никаких новых
model fits/inference и никаких outer labels для выбора λ. Whole-chain exclusion
DAG остаётся прежним. Реализованный внешний FPR может превысить calibration
budget; это не скрывается и не исправляется новым подбором.

Эти точки честны **в отношении per-fold policy calibration**, но семейство
`stack_gbm` уже выбрано по всем outer labels. Они условны на chosen family,
не полностью selection-corrected unbiased estimate и не новая held-оценка.

### 1.3. Неопределённость и исходники

20 000 общих для всех точек bootstrap draws: primary — целые исходные
raw/normalized/document/source components, seed20261204; sensitivity — целые
пары, seed20261203. Spans/tokens не ресемплируются отдельно. Для каждой точки
даны percentile95% CI обоих endpoints. Это **pointwise**, не simultaneous band,
не уверенность, что истинный FPR≤бюджета, и не учёт refitting/annotation/adaptive
selection variance. Нельзя назвать узкие conditional CI доказательством gains.

До расчёта обязательна точная репродукция full frozen development metrics при
λ=0 и полного старого honest-policy anchor из сохранённых predictions. JSON
roundtrip input-only units восстанавливаются тем же helper, без добавления
кандидатов/рисков/меток. Сохраняются исходные fold assignment, gold SHA и raw
manifest SHA. Скачиваются только stack/freeze raw и прежний TRAIN plaintext
artifact; читается лишь его `gold-qc` payload. VAL/held payloads запрещены audit
hooks. Новая curve policy не записывается поверх frozen policy.

## 2. Следующие части

Технический отчёт различает независимые исследования, конфигурации/ablation
arms, переоценки и exact refits: нельзя назвать 50 повторов 50 независимыми
подтверждениями. Исторические 42 архитектуры остаются **18 mapped / 24 unmeasured**;
сводный каталог не исправляет этот пробел задним числом.

Современный encoder-трек требует отдельного frozen протокола до task data:
максимум 2–3 кандидата 2025–2026, candidate-CE/те же features, OOF-only selection,
independent refits, minimum +.005 absolute F1, actual int8 weight budget530MB.
До metadata/license/int8/offline compatibility preflight задача не считается
выполненной. Отсутствие работоспособного/помещающегося pretrained artifact тоже
отрицательный результат, а не повод незаметно заменить модель на старый ruBERT.

§9/9.1 [основного протокола](../protocol.md#91-v5-реальная-попытка-compiled-repair-и-незакрытые-ограничения)
и все timers/scenarios/gates сохраняются. #25 — **ждёт permissions**, без попытки
публикации/ретрая 403. Подготовка release notes/checklist не является разрешением
изменить Release, tag, published assets или закрыть issue.

### Техническая регистрация workflow (без численных операций)

Первый dispatch `curve-fixtures` с b3078c8 вернул404: новый YAML ещё не был
зарегистрирован GitHub. Никакой run/корпусный расчёт не начался. Добавлен
push-trigger **только corpus-free fixtures**, чтобы GitHub зарегистрировал
workflow; curve остаётся manual-only. Параметры/сетка/CIs/sources не изменены.
Начальная регистрация сохраняется в Git b3078c8; source pins обновлены до
первого CI-теста/корпусного расчёта. Legacy automatic PR jobs на этой
регистрационной отправке отменяются отдельно, не используются как evidence.
