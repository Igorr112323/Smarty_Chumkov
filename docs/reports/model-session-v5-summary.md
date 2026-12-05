# V5 — сравнительное решение, без продвижения

Кампания выполнена в порядке **selector/all-head → genuine paired fit → selective recall/localization → exact runtime repair**. Статус ниже основан только на указанных CI,не на локальных corpus runs. Это development на многократно использованном val150/49gold,не независимая валидация и не held351. Frozen matcher,token universe,labels,inclusive coordinates,исходные SHA/coverage guards и timers не менялись.

## Все вмешательства и отрицательные результаты

| Вмешательство | Лучший наблюдавшийся val SpanF1 | Span TP/FP/FN | TokenFPR | Решение / ограничение |
|---|---:|---|---:|---|
| Native lexical control,корректные собственные cuts | .440677966 | 26/43/23 | .285050798 | Прежний результат воспроизведён;не новый выигрыш |
| Устранение selector F1/dev barrier;original forest0/1/2 | .436974790 | 26/44/23 | .298403483 |3head переоценены;плато не устранено |
| Все3expanded-TRAIN forest heads,включая прежний .423728814 | .426229508 | 26/47/23 | .320464441 | Бounded free search лучше прежнего augmented на .002500695,но хуже retained |
| Все3replacement177M heads | .436974790 | 26/44/23 | .291436865 | Archived score recheck,не новая поставка;speed/license blockers остаются |
| Original pooled MLP adapter | .436974790 при β=0 | 26/44/23 | .298403483 | Лучший β>0=.410256410;не новый cross-encoder fit |
| Anchored pooled MLP adapter | .436974790 при β=0 | 26/44/23 | .298403483 | Лучший β>0=.400000000;отклонён |
| Genuine joint tiny2 last-block+CLS,лучший β=0control | .436974790 | 26/44/23 | .298403483 | Реально обучено767497параметров,но auxiliary выключен |
| Тот же genuine fit,лучший **β>0** | .420168067 | 25/45/24 | .316400581 | Gain **−.016806723**,не≥+.015;не принят |
| Conditional number+context,оба backend | .436974790 baseline / .420168067 paired | 26/44/23 и25/45/24 | .298403483 / .316400581 | Лучшие клетки no-op;активная moderate δ=.2добавила3FP/0FN |
| Conditional entity+high-lexical,оба backend | .436974790 / .420168067 | те же | те же | Лучшие no-op;moderate δ=.2добавила3FP/0FN |
| Conditional operator+context,оба backend | .436974790 / .420168067 | те же | те же | Strict no-op;moderate baseline+1FP/0FN |
| Conditional novel-clause,оба backend | .436974790 / .420168067 | те же | те же |0below-cut rows удовлетворили corroboration;не объявляется решением addition FN |
|16subsets independently best rules,оба backend | .436974790 / .420168067 | те же | те же | Нет восстановленных FN;tie выбрал исходную policy без правил |
| Type-aware clause boundaries,3slacks | .436974790 / .420168067 | те же | те же | Baseline exact-IoU17→18,но0FN восстановлено;3/7/10FP перемещены,не устранены |
| Numeric/entity atom boundaries,3slacks | .436974790 / .420168067 | те же | те же | Не исправлены4selection FN |
| Combined boundary modes,3slacks | .436974790 / .420168067 | те же | те же | Нет SpanF1/recall улучшения;не приняты |
| Compiled specialization forests | .436974790 | 26/44/23 | .298403483 |202pair byte-exact,скорость ниже целей |
| Compiled equal-length batches+request-local tokenization | .436974790 | 26/44/23 | .298403483 |202pair byte-exact,все исходные neural inputs;скорость ниже целей |
| Combined exact repair | .436974790 | 26/44/23 | .298403483 |202pair byte-exact;только functional-control candidate,не promotion |

Per-head все12строк,все blend cells,policies,полные span/token/pair/fragment matrices,dev,curves/stability и явный inventory исключений: [Part1](model-session-v5-part1.md),[CI47484044178](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47484044178),[native-control correction47484708744](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47484708744).9forests повторены независимым свежим fit;две разные MLP сохранены обе. Pre-clean v15–v29 не стали eligible deployment families:старые загрязнённые lineage не легитимизируются переоценкой. Replacement/MLP архивные таблицы не выдаются за новый рабочий runtime.

Подлинность обучения,independent-process tensor equality,TRAIN coordinate labels,126conflict quarantine и все15blend cells: [Part2](model-session-v5-part2.md),[CI47485728162](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47485728162). Такие labels — не независимый NLI gold. Ни beta0,ни успешный fit/export не считаются выполнением≥1.5pp adoption criterion.

Все106unique selective policies,изолированные **FN recovered/TP lost/FP added/FP removed**,IoU и actual-runtime parity: [Part3](model-session-v5-part3.md),[CI47488751524](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47488751524). Ни в одной измеренной клетке FN не восстановлен;18below-cut+4selection+1filter остаются. Это отрицательный результат заданного bounded набора,не теорема о любых будущих правилах. Evaluator не подменялся exact-IoU.

## Скорость: честная попытка,цели незакрыты

Все числа — из одного завершённого [CI47489396680](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47489396680);по одному unchanged benchmark на вариант,без rerun ради удачного шума.

| Compiled runtime | Init-only,отдельный worker | Cold50k | Warm1k max | Warm50k max | .03s / cold1s | Исходный .025s |
|---|---:|---:|---:|---:|---|---|
| Baseline frozen |1.455012999s|1.721245700s|.058492194s|.320596084s|FAIL / FAIL|FAIL|
| Forest specialization |1.562566236s|1.837962929s|.048824949s|.309792824s|FAIL / FAIL|FAIL|
| Exact batches |1.378508430s|1.684034226s|.053516942s|.334387399s|FAIL / FAIL|FAIL|
| Combined |1.614074415s|1.822888524s|.048671961s|.317932572s|FAIL / FAIL|FAIL|

770механических CI tests,202pairs/9381tokens/3760candidates byte-exact full features+scored tables и все original unique neural inputs. Warm50k и2M проходят исходные .8/45gates;1k не проходит даже ослабленный session .03. Combined warm улучшился,но cold ухудшился относительно same-job baseline;не non-regressing speed winner. Все warm samples/сценарии/профили/SHA сохранены в [Part4](model-session-v5-part4.md). **`all_pass` экспериментального runner — exactness/completion,не quality/speed acceptance.**

Current-code paired overhead тоже не скрыт: [Part3](model-session-v5-part3.md) baseline warm1k .055426271s/cold50k1.945707370s,paired .260384727s/2.499700955s. Это те же обученные tensors после every-call auxiliary-integrity repair,не повторная подгонка обучения и не замена более ранних timings.

После реальной попытки и только после неё [`docs/protocol.md`§9.1](../protocol.md#91-v5-реальная-попытка-compiled-repair-и-незакрытые-ограничения) фиксирует initialization отдельно от initialized processing и cold first request. Ничего не вычитается/не выносится за gate timer. Warm48.67мс нельзя объяснить startup:отдельный instrumented profile показывает neural/precision/lexical residual cost,не нижнюю границу. В рамках этой попытки gates остались **FAIL/незакрыты**,а не «обоснованно пройдены».

## Решение по качеству и данным

- Лучший наблюдавшийся SpanF1 **.4406779661016949**;лучший learned ensemble **.4369747899159664**,precision .37142857142857144,recall **.5306122448979592**. Цели≥.46/target.48 и recall≥.58 **не достигнуты**;tokenFPR≤.35 соблюдается. Многократно использованный val даёт оптимистичную оценку,глобальный optimum не доказан.
- **«точечные рычаги исчерпаны, рекомендуется кампания по данным»** — практический вывод этой кампании,не утверждение о невозможности будущего улучшения.
- [План следующей отдельной кампании](model-session-v5-part3.md#решение-после-частей13):независимая двойная adjudication спорного gold с неизменяемым исходным snapshot;5–10kprovenance-bound TRAIN-only synthetics с проверенным evidence/error label;TRAIN hard-negative mining/paraphrases/числовые роли/отношения;donor-group isolation,дедупликация/conflict audit;новый независимый dev. Candidate generation пересматривать по новым gap-данным:сейчас49/49gold raw-reachable,а не автоматически расширять universe. Порядок,бюджет и критерии новой кампании пререгистрировать.
- План не разрешает сейчас переписывать val/held gold,удалять неудобные FP,менять evaluator или начинать ещё одно обучение. Ни frozen labels,ни held не изменены.

## Final functional freeze и один blind control

Выбран **не passing runtime** (такого нет),а полный exact `combined` artifact для функциональной проверки всей выполненной repair с прежней quality policy. Никакой новой paired/rule/boundary policy;никакого default promotion. Связь freeze→source→artifact→head→bundle→registry→package зафиксирована в [`data/model_session_v5_freeze.json`](../../data/model_session_v5_freeze.json).

Перед единственным aggregate-only semantic32 CI обязан проверить завершённый source run/receipt,все component SHA,полный actual val,пакет и clean-extraction offline CLI с запрещённой сетью. Используется **реальный `verify_model` entry point**,включая обычные guards. Held не открывается. Механический suite исключает semantic inference и collection этого модуля,но сохраняет прежние тесты структуры/reachability authored fixture:они не вызывают нового candidate. Исторический `pytest -m 'not semantic'` сам по себе также импортировал authored fixture при collection без candidate semantic inference;поэтому утверждение «ни одного byte-read fixture» не делается. Новый freeze pin взят из прежнего CI aggregate,не из local candidate evaluation.

**На момент этого документа новый candidate semantic32 ещё не измерен.** После freeze — один aggregate-only control,без case IDs/texts/outcomes в публикации и без последующей настройки/выбора другого head. Результат будет только добавлен в заключительный раздел. Даже32/32 не закрывает val quality/speed и не означает held/full-product proof. PR50 остаётся **OPEN/DRAFT**,merge не разрешён,#25publication paused без retry,#15/#26scoped closures не переоткрывались. Generated README/STATUS вручную не изменены.


### До dispatch: поправка совместимости CLI,не новое измерение

Первичный freeze0986dce не был отправлен в candidate CI:локальный pre-dispatch listing отверг не поддерживаемые gh2.23 flags `run list --commit/--event` **до записи dispatch-intent и до workflow dispatch**. REST lookup подтвердил0manual runs на том source. Guard переведён на эквивалентный GitHub REST filter и снова проверен authored tests;runtime/head/bundle/policy/evaluator/protocol/package не менялись. Обновлён только control-source pin в окончательном freeze. Это исправление delivery plumbing до единственного контроля,не повтор контроля или tuning на его исходах.
