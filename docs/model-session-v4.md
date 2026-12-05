# PR50: кампания против val-плато — декларация до новых результатов

Контроль: runtime `03fa9ec3170b51cd9d61a0b6c0fc839476e4f289`, документация `623f0c4`. По явному решению пользователя **GATE 31.01 выполнен**: semantic 32/32 обоих backend, ensemble val SpanF1 0.4369747899159664 ≥ 0.40 и token FPR 0.2984034833091437 ≤ 0.40. Это не меняет protocol 1.0.0, исходные targets issues или более строгую цель новой сессии: F1 ≥ .47 (желательно .50), token FPR ≤ .35, recall ≥ .60, warm1k ≤ .03 s, cold50k ≤ 1 s.

## Контроль и причины нового эксперимента

Все baseline числа — [CI47360184877](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47360184877) и [CI47360198535](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47360198535), не локальная оценка. Ensemble span26/44/23/null, token1085/1028/434/2417; новые dev18/20,40TP/0FP/2FN, старые28/28. Baseline head/config/learned weights сохраняются в истории; ни один новый кандидат не подменяет их до проверки и явного freeze.

Baseline stage audit: FN23 =18below-cut +4selection +1filtered +**0missing raw candidates**; все49val gold достижимы. FP44 =32addition +11number +1entity. Поэтому отсутствие recall НЕ объявляется отсутствием generation. Расширение candidate types допускается только если новый CI-audit найдёт реальный gap. Val/dev — навигация, не независимая финальная оценка; held не открывается.

## Порядок class-wise кампании

1. Повторить raw → precision → score/cut → decoder → IoU audit по всем gold types. Сохранить полные span/token/pair matrices и FN/FP-by-type для текущего контроля.
2. Изолированно проверить понижение ТОЛЬКО number, затем ТОЛЬКО entity cut для двух residual multi-error dev. Остальная политика фиксирована; вывести все Pareto operating points и отдельный ответ «есть ли улучшение dev без роста val FP». Нельзя скрыть отрицательный ответ общим пересчётом.
3. Последовательно исследовать number, entity, contradiction, scope, unsupported_addition: точные наблюдаемые val score breakpoints, один type cut за шаг. Нужны неизменные old28 и не хуже baseline new-dev TP/complete cases, tokenFPR≤.35. Новый основной критерий — val SpanF1, затем recall/precision/tokenF1, а не максимум dev прежде val. После КАЖДОГО класса — полная таблица и причина принятия/отказа; отклонённый шаг не меняет следующий контроль.
4. Для localization FN отдельно исследовать type-specific primary-length preference и per-type secondary strength; это общая геометрия класса, не ID/text rules. При отсутствии выигрыша оставить baseline. Для FP-addition исследовать уже определённые support/content evidence; не добавлять справочники фактов/acceptance guardrails. Все диапазоны заданы до измерений, raw counts всех stages сохраняются.
5. Новая train-only синтетика: только approved train documents, детерминированные numeric/entity/operator mutations и разнесённые multi-error units с точными inclusive coordinates. Проверить `answer[start:end+1] == span.text`, provenance каждого donor, поддержку clean context, отсутствие val/dev/held imports. Не называть синтетические labels ручной разметкой. Старый генератор/feature cache остаются неизменными для честного контроля.
6. Свежие head fits только в CI: три прежние HGB grids, alpha .1/.25/.5, неизменные пять per-token каналов/encoder/registry. Сравнить same-data refit с расширенной синтетикой на тех же val/dev. Выбранный forest повторить с нуля в независимом процессе, веса byte-exact, export/sklearn parity≤1e-10, зафиксировать pins/BLAS/seed. Новые weights выбираются по val/dev, не acceptance.

Результат каждого шага может быть отрицательным. Не обещается глобальный optimum или гарантированный F1. Обобщение ограничено малым многократно использованным val; цели нельзя объявить выполненными из-за тренировочных/synthetic метрик.

## RAGTruth_ru: обязательное решение о допуске

Повторный CI-audit фактических файлов, README/producer/provenance, inclusive-end/text equality и opaque fingerprints. Предыдущее число6000pairs/7830transferredspans+1500negativepairs не заменяется предположением «12k ручных русских spans». `verified` алгоритма alignment не означает ручную semantic verification. Если нет доказанного допуска, одной строкой фиксируется отказ в #28; не изменять approved registry задним числом. Held тексты для overlap не нужны. Новая approved-train synthetic augmentation — отдельный разрешённый эксперимент.

## Скорость: сначала реальная попытка

Padding-warning instance guard, `inference_mode`, точная Unicode normalization и request-local reuse УЖЕ входят в `03fa9ec` и его .056003322/1.967544986 s; нельзя выдать их за ещё не измеренное исправление. Runtime уже извлекает токеновые признаки один раз на answer-window/retrieved document, не forward на каждый candidate span. Проверить и измерить это, а не вводить фиктивный «batch кандидатов».

Новый эксперимент: CI-only export того же frozen encoder в TorchScript, прямой tokenizer backend без AutoModel/Transformers import в request path, возможная пакетная обработка независимых равнодлинных sequences. Никакой квантизации/замены encoder/изменения пяти каналов. Все tokens/retrieval/windows/порядок сохраняются; численное равенство проверяется на ВСЕХ150val+synthetic до доверия скорости. При drift — эксперимент отклонить, не менять допуски. Compiled artifact должен быть связан с исходным encoder и всем содержимым SHA; никаких unsafe pickle fallbacks и ослабления cache invalidation.

Сравнение original/candidate в CI, те же шесть сценариев, отдельные workers, worst5warm при<2M/1при2M, cold включает первый predict/load. Публиковать cold lexical/model и оба frozen/session gate. Даже если cold импорт torch не удастся уложить в1s, это остаётся явным ограничением; таймер не переносится за load, profile не заменяет gate timing.

## Freeze, regression и финальный контроль

Новые20dev уже находятся в `tests/fixtures/multierror_dev_v3.json`, immutable SHA из исходного freeze0ca523c; дополнить механические regression проверки типового поведения, не менять gold под predictions. Все selection/fit tools должны отказывать локально и в protected context до registry/model/blind IO. Только CI quality/performance; локально допустимы unit/regression mechanics.

После выбора фиксируются точные head/config/compiled bundle/pin и provenance. Затем ОДИН renewed aggregate-only semantic control, без последующего tuning по его исходам; при отрицательном результате остановиться и сообщить. Пока поиск идёт, acceptance32 не открывается ни selector, ни trainer. Held остаётся финальным независимым судьёй за пределами этой сессии.

Stage1 dossier в `docs/reports/stage1-materials.md` отделяет исторические v15–v17 неуправляемые результаты от новых clean-CI измерений; не выдумывает held experiments или гарантированный процент оригинальности. #25 publication/retries на паузе; #26 структурно не переоткрывается; PR50 draft, main merge не выполняется. README/STATUS вручную не редактируются.


## Дополнение до повторного TRAIN-policy поиска

[Опубликовано в #28/7431729938](https://github.com/Igorr112323/Smarty_Chumkov/issues/28#issuecomment-7431729938) после отрицательного CI47477213404 и **до следующей правки**. Все9 augmented head/blend cells сохранены; best .410256410 не проходит floor .436974790/newdev18. Исходный same-data fresh fit и новый independent repeat точны. Обнаруженное ограничение selector: он отвергал любое промежуточное улучшение новой head, пока одна ось сразу не восстановит все baseline floors; поэтому thresholds всех новых heads остались исходными. Это не доказательство глобального отсутствия gain.

Только для новой isolated augmented head lab: `explore_infeasible=True`, **два** прохода number→entity→contradiction→scope→addition по прежним≤32val breakpoints, затем прежняя localization grid. Улучшение внутри search path может быть ниже floor; каждый такой class stage получает raw span/token/pair/candidate + val/dev type-stage tables и пометку feasible. Это НЕ promotion и не ослабление финальной feasibility. Старый frozen-score campaign сохраняет strict default/один проход. Данные, generator, три head grids, alpha .1/.25/.5, независимый повтор, evaluator и final promotion floors не меняются; blind/held остаются вне поиска. После renewed blind нового отбора не будет.
