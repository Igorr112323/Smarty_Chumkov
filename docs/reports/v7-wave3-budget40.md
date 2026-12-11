<!-- SPDX-License-Identifier: MIT; report scope: LICENSE-V7. -->
# V7 — wave3: budget40, bounded-OOF и автоматическое правило wave4

## Факты и применение правки

Состав wave3 принят пользователем и не меняется. Текущий **run48271491330@5a4afeb** обучает прежние bases; его source/пороги нельзя изменить push-ом. Он **не отменяется**, успешные fits/префиксы не повторяются. После него тот же CI concurrency slot выполняет отдельное **научное продолжение**, не auxiliary verification: переотбор из сохранённых C-counts/grids и frozen emissions, **0 encoder/lexical/IDF/meta refits**. Никаких таймеров/пуллеров/дополнительных code gates.

## Фактическая очередь

Научное продолжение **один раз** запущено: [run48278920323](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/48278920323), source **`5eda80d59a961c45f4733c786e1ffc27b1fe5ff5`**. API-снимок после dispatch: **pending,0jobs**. Группа `v7-learning-wave3-wave2-domain-001`, `cancel-in-progress:false`: ожидание исходной wave3, не повтор её training. В том же снимке исходный48271491330 не cancelled; последняя отдельная job-выборка исходного run:1success/10active/30queued/15skipped. Уже архивированные10update1-witnesses остаются доказательством исходного training, **не** выполнения этого продолжения.

**Новых budget40 OOF чисел/ветки wave4/VAL пока нет.** [Фактическая квитанция запуска](../../data/v7_learning_wave3_budget40_launch.json).

## Основная таблица и бюджет

- Главная метрика: **полный5-fold SpanF1 при фактическом tokenFPR≤0.40**. Unrestricted — только явно отделённая диагностика, не основание решения/VAL.
- C-only оптимизация на фиксированном прежнем grid при бюджете **0.40**; равный F1 предпочитает **C-FPR≤0.38**, затем меньший FPR. A/base/meta fits и C/T роли не меняются.
- Отдельно сохраняются **0.35 /0.38 /0.40** C-budget arms. **Основной отбор использует только C-budget0.40**;0.35/0.38 — sensitivity для того же source/meta/family, не запасной выбор порога по T при overshoot. При равном C-F1 запас≤0.38 предпочитается внутри .40-селектора; при равном OOF-F1 — меньший actual FPR.
- Для одного лучшего source/meta/decoder-family arm показываются **все три точки**. Бюджет C не гарантирует такой же T-FPR: фактический FPR всегда рядом, overshoot не считается контрактным результатом.
- Контроли: **wave2 best .354571/.303869 (64–84–149)**; **GBM .371560/.376339 (81–142–132)**, другая процедура; same-protocol lexical-only/native no-DL meta. Все80 обычных/сильных/merge/budget arms на основной lane и raw seven-count matrices/20k-component bootstrap сохраняются в CI.
- Дополнительно без новых fits: matched focal-e5/2epoch parent из wave2 для сравнения с focal-e5/2+1 depth lane. Это не измерение отсутствующего в wave3 full3epoch control.

|Один фиксированный лучший source/meta/decoder-family arm|SpanF1|actual tokenFPR|Span TP–FP–FN|Actual≤.40|
|---|---:|---:|---|---|
|C-budget0.35|ещё не измерено|—|—|—|
|C-budget0.38|ещё не измерено|—|—|—|
|C-budget0.40|ещё не измерено|—|—|—|

Пока training идёт, чисел новой калибровки нет. Эти пустые ячейки не подменяются wave2/partial результатами.

## VAL и wave4 — без новых вопросов, но не раньше полного OOF

Решение создаётся только после **всех5 необходимых lanes ×5folds** (551pairs/213spans каждый). Partial/failed/missing не означает «<.372»; такой случай блокирует выбор.

|Полный bounded SpanF1|Действие|
|---|---|
|**>0.40**|Лучшая конфигурация; усиленный новый full20k×3 global schedule и VAL. Если2+1 хуже matched2epoch parent при том же source/family/budget, это явно отмечается; новый full3 fit не объявляется заранее лучшим.|
|**[0.372,0.40]**|Объединить e10 + clause-merge + TV0 + сильный native stacking; full20k×3 pretrain.|
|**<0.372**|Анализ counts/FPR и source/merge/depth вкладов против lexical/no-DL/GBM; следующая гипотеза, без нового training/VAL.|

Ровно0.40 относится к combine, ровно0.372 — combine **без VAL**. VAL допускается **строго >.372 и actual FPR≤.40**, только для одного заранее замороженного кандидата. VAL не меняет рецепт/ветку wave4. Held всегда закрыт.

Full3epoch wave4 = **один7506-update optimizer/LR schedule**,20016unique×3=60048presentations. Шесть CI sections1251 сохраняют model/AdamW/scheduler/RNG/cursor; **никакого optimizer/scheduler reset после epoch2**, поэтому это не2+1. Это отдельно разрешённый новый schedule с native initialization, не повтор/перезапуск сохранённого wave2 fit. Общий final initializer один; bases max-parallel10; честные A-inner-OOF meta и C-only политики, raw CI-only. Архитектура/verification layer не меняются.

### Область VAL результата

До доступа к VAL фиксируются пять outer-model weights/heads/policies одного победившего arm. Один документ выбирает ровно один из этих models по **SHA256(document_text) mod5**, правило опубликовано до чтения labels. Полный VAL150/49 получает ровно одно prediction/pair, без дублей/поиска порогов/новых fits. Это подтверждение **замороженных OOF-sized fits**, **не несуществующий full551 refit**. Ранее использованный неизменный VAL не объявляется свежим независимым тестом. Единственный читаемый source-member — approved corrected registry/val.jsonl; sibling/held readers не вызываются.

[Machine-readable amendment](../../data/v7_learning_wave3_budget40_amendment.json). Continuation реально зарегистрирован и ожидает слот; pending не считается выполнением новых численных измерений. Локально: **95passed,1deselected**; исключён существовавший до этой правки stale-test старого wave2-DAG (оба его исходных файла неизменны), verification не ослаблен. Проверены authored grids/counts/VAL-only fake-ZIP/gates/schedule и DAG; реальный modern-encoder fit локально не запускался.
