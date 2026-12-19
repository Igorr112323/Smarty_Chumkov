# V7 · full-coverage windows и support bags — только authored mechanics

Этот addendum **не меняет** зарегистрированные preparation/pilot-001 plans,
их исходные файлы, закрытый V6 или продолжающийся stage1 OOF.
`data/v7_window_mechanics_plan.json` разрешает только authored CI fixtures:
нет corpus/pretrained provisioning, task fit, calibration, OOF, VAL/held или
contract-speed acceptance. Продуктовый runtime не меняется.

## Почему отдельный механизм

Luna/AlignScore различают документ и окно: отсутствие evidence в одном окне
не означает отсутствие support во всём документе. Нельзя независимо обучать
каждое обрезанное окно с исходными whole-document negative labels. Механика
ниже — наша проверяемая архитектурная гипотеза, не заимствованные code/weights.
Источники/ограничения приведены в [обзоре](../research/v7-deep-learning.md).

## Зафиксированные свойства authored реализации

1. `native_pair_streams` получает **один полный untruncated fast encoding**
   исходных context+answer. Проверяет actual `sequence_ids`, attention/special
   masks и точный native шаблон `CLS context SEP answer SEP`. Другой шаблон,
   guessed boundary, пустой ответ и unmapped nonspace characters — ошибка.
2. Context и answer windows собираются из исходных token IDs/offsets. Нет
   re-tokenization строковых срезов, нормализации ответа, `.find()` первого
   вхождения или перетаскивания разметки. Все offsets — original end-exclusive
   Unicode code points; выходной decoder остаётся inclusive Unicode.
3. Размеры/overlaps задаёт caller. Одновременно должны помещаться context,
   answer и три special tokens. Это **не sealed numerical hyperparameters**;
   конкретные бюджеты будущего fit фиксируются до task execution.
4. Offset-overlap groups (например, byte fallback нескольких tokens одного
   emoji) не разрезаются. Если группа не помещается — stop, не truncation.
   Реальный overlap может быть меньше requested, чтобы сохранить целую группу.
5. Для каждой answer chunk выполняется **весь cross product** с context chunks.
   Нет top-k/cap/random window drop и answer-only routing. Cost в отчёте —
   фактические model windows и tokens, включая overlaps/specials, а не число
   исходных pairs. Это может оказаться слишком дорого; менять схему можно лишь
   новым доизмерительным recipe с раскрытием quality/coverage trade-off.
6. У каждого исходного answer token ровно один owner answer chunk. Выбирается
   максимальный минимальный token-margin до границ, при tie — ранний chunk.
   Все pieces одной offset-group принадлежат одному owner. Labels в выборе
   windows/owners не участвуют; overlap не увеличивает вес pair.
7. Для owner tokens объединяются **min hallucination log-odds** по ВСЕМ context
   chunks, что эквивалентно max support probability. Затем один original-order
   двухклассовый output на answer token, pair-normalized CE/focal один раз.
   Native encoder/head экспортируется отдельно; aggregation снаружи graph.
   Все shape/finite/device/dtype/complete-bag проверки fail closed.

Градиент min-bag проходит через winning context для каждого token; это **не**
заявление о gradient по каждому окну. Неоднозначные ties разрешаются фиксированным
порядком. Full-encoder trainability проверяется отдельно; механизм не превращает
frozen feature extraction в fine-tuning. Для большой training bag ещё нужны
измеренные memory/compute и, если потребуется, корректный checkpoint/recompute
без detach. Ни trainer, ни допустимый размер полного CPU epoch этим не объявлены.

## Что этим НЕ решено

- Несколько необходимых фактов могут находиться в разных context chunks, а
  отдельное окно не доказывает составной claim. Max support MIL не является
  гарантией multi-hop reasoning. Нужны authored multi-hop regressions и затем
  независимые fit-local gold diagnostics, а не ложные window-local gold labels.
- Случайная поддержка/противоречивые источники и много chunks могут повышать FN;
  сохраняются length/support/contradiction diagnostics и отдельная OOF проверка.
- Answer chunk может потерять дальнюю кореференцию или область отрицания.
  Overlap/ownership не являются semantic proof; нельзя утверждать parity с
  неограниченным full-context encoder по одному coverage count.
- Binary token supervision не умеет разделить два соседних positive gold spans,
  если decoder соединяет whitespace. Authored `12 34` даёт perfect token-F1,
  но при двух gold spans объединённый span имеет IoU .4 с каждым и zero SpanTP.
  Это явный bottleneck для последующего start/end или BIO решения, не основание
  менять evaluator после OOF или заранее утверждать gain boundary-aware loss.
- Наш контрактный evaluator использует whitespace `\S+` tokens и правило
  **either token endpoint inside inclusive span**, не произвольный character
  overlap и не native subwords. В authored `x12y` inner span `12` — точный gold,
  но не покрывает endpoints whitespace token. Правило не изменяется и не
  эксплуатируется. Task reports обязаны сохранять оба уровня/raw denominators.

## Проверка и статус

`tests/test_v7_windows.py`: authored Unicode/repeated substrings, native pair
sequence IDs, полный cross product, owner accounting, byte fallback, evidence
в позднем окне, differentiable bag reduction, отказ при missing/NaN/shape/window
order и отдельные fixed-evaluator boundary counterexamples.

Manual controller `.github/workflows/v7-pilot-log-diagnostic.yml`, stage
`windows`, включает только `authored-windows`; его другие stages — отдельные
корпус-free engineering scopes, не task fits. Original reference workflow
и immutable initial plan сохранены. Entry поправлен **до любого execution**
после404 bootstrap; [amendment](../../data/v7_manual_dispatch_bootstrap_amendment.json)
проверяет неизменность всех полей плана кроме заявленного source inventory.
Service push с `[skip ci]` подавляет legacy auto workflows, не заменяет
обязательный явный CI — см. [operational isolation](v7-ci-isolation.md).

Пока это **написанные fixtures, не выполненный результат**. Фактический JUnit
и authenticated CI receipt появятся отдельно. Ни эти тесты, ни green QC не
заменяют независимый blind semantic admission большого synthetic TRAIN, отдельный
numerical plan или одну final VAL после freeze.
