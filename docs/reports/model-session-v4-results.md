# PR50: class-wise плато, TRAIN refit и same-weight runtime — CI v4

**Кампания завершена: плато не пробито, новые quality/speed цели не приняты. Post-freeze контроль выполнен — semantic32/32 обоих backend и704CI regressions.** Контроль — `03fa9ec`; GATE31.01 (.40/.40 и semantic32) остаётся выполненным, но новые F1≥.47 / recall≥.60 / precision≥.45 и model1k ещё не закрыты. Ни head, ни lexical config, ни compiled bundle не продвинуты. PR50 draft; held не открывался.

[Предварительная декларация](../model-session-v4.md) · [точные raw matrices/пороги/samples/hash receipts](model-session-v4-ci.json) · [статусы #8–#27](gate-31-01-status.md). В JSON сохранена точность CI; округления в таблицах — только для чтения.

## 1. Class-by-class: измеренный отрицательный результат

[CI47476575345](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47476575345), source `2b1a396e67494a7a6dd5f3d0d91fe1d03bd75a4b`. Frozen-control parity проверена до поиска. Исходный run47476012282 упал при сравнении enriched fragment metadata с reconstructed confusion; исправлен только формат сравнения, evaluator, сетки и численные пороги не менялись. Исправленный run успешен.

Проверены отдельные cuts number → entity → contradiction → scope → addition; затем per-type localization power/secondary strength и bounded support/content/addition-cut grid. **Ни один шаг не принят**: все12 stage policies обоих backend побайтно равны своему входному control. Поэтому следующие type-таблицы и четыре raw matrices контроля применимы **к каждому из12 stages**, а не только к последнему. Полные raw matrices и dev48 для каждого stage — в JSON/CI evidence #28. Это ограниченный поиск, не доказательство глобального оптимума.


| Backend / stage | Adopted | Val span TP/FP/FN/TN | F1 / precision / recall | Token TP/FP/FN/TN | Token FPR | Old / multi dev |
|---|---|---|---|---|---|---|
| lexical / control | False | 26/43/23/null | 0.440677966 / 0.376811594 / 0.530612245 | 1085/982/434/2463 | 0.285050798 | 28/28 + 17/20 |
| lexical / type-cut:number | False | 26/43/23/null | 0.440677966 / 0.376811594 / 0.530612245 | 1085/982/434/2463 | 0.285050798 | 28/28 + 17/20 |
| lexical / type-cut:entity | False | 26/43/23/null | 0.440677966 / 0.376811594 / 0.530612245 | 1085/982/434/2463 | 0.285050798 | 28/28 + 17/20 |
| lexical / type-cut:contradiction | False | 26/43/23/null | 0.440677966 / 0.376811594 / 0.530612245 | 1085/982/434/2463 | 0.285050798 | 28/28 + 17/20 |
| lexical / type-cut:scope | False | 26/43/23/null | 0.440677966 / 0.376811594 / 0.530612245 | 1085/982/434/2463 | 0.285050798 | 28/28 + 17/20 |
| lexical / type-cut:unsupported_addition | False | 26/43/23/null | 0.440677966 / 0.376811594 / 0.530612245 | 1085/982/434/2463 | 0.285050798 | 28/28 + 17/20 |
| lexical / localization:unsupported_addition | False | 26/43/23/null | 0.440677966 / 0.376811594 / 0.530612245 | 1085/982/434/2463 | 0.285050798 | 28/28 + 17/20 |
| lexical / localization:number | False | 26/43/23/null | 0.440677966 / 0.376811594 / 0.530612245 | 1085/982/434/2463 | 0.285050798 | 28/28 + 17/20 |
| lexical / localization:entity | False | 26/43/23/null | 0.440677966 / 0.376811594 / 0.530612245 | 1085/982/434/2463 | 0.285050798 | 28/28 + 17/20 |
| lexical / FP:unsupported_addition-support-content-cut | False | 26/43/23/null | 0.440677966 / 0.376811594 / 0.530612245 | 1085/982/434/2463 | 0.285050798 | 28/28 + 17/20 |
| lexical / FP:final-cut:number | False | 26/43/23/null | 0.440677966 / 0.376811594 / 0.530612245 | 1085/982/434/2463 | 0.285050798 | 28/28 + 17/20 |
| lexical / FP:final-cut:entity | False | 26/43/23/null | 0.440677966 / 0.376811594 / 0.530612245 | 1085/982/434/2463 | 0.285050798 | 28/28 + 17/20 |
| ensemble / control | False | 26/44/23/null | 0.436974790 / 0.371428571 / 0.530612245 | 1085/1028/434/2417 | 0.298403483 | 28/28 + 18/20 |
| ensemble / type-cut:number | False | 26/44/23/null | 0.436974790 / 0.371428571 / 0.530612245 | 1085/1028/434/2417 | 0.298403483 | 28/28 + 18/20 |
| ensemble / type-cut:entity | False | 26/44/23/null | 0.436974790 / 0.371428571 / 0.530612245 | 1085/1028/434/2417 | 0.298403483 | 28/28 + 18/20 |
| ensemble / type-cut:contradiction | False | 26/44/23/null | 0.436974790 / 0.371428571 / 0.530612245 | 1085/1028/434/2417 | 0.298403483 | 28/28 + 18/20 |
| ensemble / type-cut:scope | False | 26/44/23/null | 0.436974790 / 0.371428571 / 0.530612245 | 1085/1028/434/2417 | 0.298403483 | 28/28 + 18/20 |
| ensemble / type-cut:unsupported_addition | False | 26/44/23/null | 0.436974790 / 0.371428571 / 0.530612245 | 1085/1028/434/2417 | 0.298403483 | 28/28 + 18/20 |
| ensemble / localization:unsupported_addition | False | 26/44/23/null | 0.436974790 / 0.371428571 / 0.530612245 | 1085/1028/434/2417 | 0.298403483 | 28/28 + 18/20 |
| ensemble / localization:number | False | 26/44/23/null | 0.436974790 / 0.371428571 / 0.530612245 | 1085/1028/434/2417 | 0.298403483 | 28/28 + 18/20 |
| ensemble / localization:entity | False | 26/44/23/null | 0.436974790 / 0.371428571 / 0.530612245 | 1085/1028/434/2417 | 0.298403483 | 28/28 + 18/20 |
| ensemble / FP:unsupported_addition-support-content-cut | False | 26/44/23/null | 0.436974790 / 0.371428571 / 0.530612245 | 1085/1028/434/2417 | 0.298403483 | 28/28 + 18/20 |
| ensemble / FP:final-cut:number | False | 26/44/23/null | 0.436974790 / 0.371428571 / 0.530612245 | 1085/1028/434/2417 | 0.298403483 | 28/28 + 18/20 |
| ensemble / FP:final-cut:entity | False | 26/44/23/null | 0.436974790 / 0.371428571 / 0.530612245 | 1085/1028/434/2417 | 0.298403483 | 28/28 + 18/20 |

### Остальные raw-матрицы (не заменять span-FPR на pair-FPR)

| Backend | Val pair TP/FP/FN/TN | Val candidate TP/FP/FN/TN | Old dev span | Multi dev span | Multi dev token |
|---|---|---|---|---|---|
| lexical | 38/31/8/73 | 26/43/59/1246 | 14/0/0/null | 39/0/3/null | 172/7/4/15 |
| ensemble | 38/32/8/72 | 26/44/59/1245 | 14/0/0/null | 40/0/2/null | 172/7/4/15 |

### Где теряются49 gold (одинаково у обоих backend и после каждого rejected stage)

| Gold type | Всего | TP | Below cut | Precision filtered | Decoder / localization selection | Missing raw |
|---|---:|---:|---:|---:|---:|---:|
| number | 9 | 8 | 0 | 0 | 1 | 0 |
| entity | 5 | 3 | 2 | 0 | 0 | 0 |
| contradiction | 9 | 3 | 5 | 0 | 1 | 0 |
| unsupported_addition | 21 | 10 | 8 | 1 | 2 | 0 |
| scope | 1 | 0 | 1 | 0 | 0 | 0 |
| temporal | 3 | 1 | 2 | 0 | 0 | 0 |
| omission | 1 | 1 | 0 | 0 | 0 | 0 |

FN23 =18below-cut +4selection +1precision-filter; **missing raw=0, все49 gold достижимы с IoU≥.5**. Четыре selection потери не объявляются ошибкой evaluator: final prediction конкурирует по геометрии/декодеру; IoU matcher и координаты не менялись. Добавление новых candidate classes без gap evidence не выполнено.

### FP-by-predicted-type (одни и те же на каждом stage)

| Backend / predicted type | FP | На clean / error pairs | No overlap / localization |
|---|---:|---|---|
| lexical / unsupported_addition | 31 | 20 / 11 | 24 / 7 |
| lexical / entity | 1 | 1 / 0 | 1 / 0 |
| lexical / number | 11 | 10 / 1 | 10 / 1 |
| ensemble / unsupported_addition | 32 | 21 / 11 | 25 / 7 |
| ensemble / entity | 1 | 1 / 0 | 1 / 0 |
| ensemble / number | 11 | 10 / 1 | 10 / 1 |

## 2. Обязательная изолированная проверка residual number/entity cuts

**Ответ: нет, улучшения multi-error dev без роста val FP не найдено ни для одного из двух cuts.** Каждый probe понижает только один cut; остальные параметры фиксированы. Все cuts (включая эквивалентные metric cells), полный val/dev span/token/pair/candidate raw — в JSON. В строке ниже показана ячейка с минимальным valFP среди дающих dev-gain; это демонстрация trade-off, **не выбранный порог**.

| Backend / cut | Проверено cuts / разных matrices | Representative effective cut (с margin) | Val span | Val token | Token FPR | Multi dev | Решение |
|---|---|---:|---|---|---:|---|---|
| lexical / number | 153 / 15 | 0.048400354704 | 26/54/23/null | 1105/1344/414/2101 | 0.390130624 | 18/20; 40/0/2/null | reject: FP↑ |
| lexical / entity | 93 / 16 | 0.286243895718 | 26/47/23/null | 1089/1037/430/2408 | 0.301015965 | 18/20; 40/0/2/null | reject: FP↑ |
| ensemble / number | 186 / 17 | 0.046244334099 | 26/55/23/null | 1105/1390/414/2055 | 0.403483309 | 19/20; 41/0/1/null | reject: FP↑ |
| ensemble / entity | 111 / 18 | 0.293292661512 | 26/48/23/null | 1089/1083/430/2362 | 0.314368650 | 19/20; 41/0/1/null | reject: FP↑ |

Для ensemble number даёт19/20 ценой55FP вместо44; entity —19/20 ценой48FP. Это не разрешает совместно опустить оба cuts или подогнать правило под оставшиеся acceptance cases.

## 3. RAGTruth_ru: проверен и не допущен

[CI audit](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47476575345) фактических JSONL:6000 positive pairs /7830 spans +1500 clean pairs. Bounds совместимы с inclusive-end, invalid=0; opaque protected/val document overlap=0. Но во всех7830 spans отсутствует независимый `span.text`: nonempty slicing не доказывает перенос семантической метки. README описывает Google Translate и перенос английских annotations, а не manual-RU review. Source отсутствует в approved registrydata-v4.1.0; registry не расширялся. [Однострочный отказ #28](https://github.com/Igorr112323/Smarty_Chumkov/issues/28#issuecomment-7431545280). Обучения на нём не было.

## 4. Расширенная approved-TRAIN synthetic supervision и свежий refit

[Первый CI47477213404](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47477213404), source `3291e72`, **выполнен**: исходный same-data fresh estimator точно воспроизвёл frozen learned forest; затем новые estimator fits, независимый process repeat выбранной head, stdlib/sklearn parity≤1e-10 и actual-runtime val verification. Это новые веса, не переименование старого checkpoint. **Ни одна ячейка не проходит floor**: best .410256410, span24/44/25/null, token1023/1028/496/2417, old28/28/new17/20. All9 cells/full raw matrices сохранены в JSON, не только winner.

### Что реально добавлено к supervision

| Данные / construction | Объём / проверка |
|---|---|
| Approved base TRAIN | 2584pairs, неизменный registrydata-v4.1.0 |
| Старый400-unit generator | 2001synthetic pairs, исходные generator/cache/matrix bytes сохранены |
| Новые240 TRAIN sentence units | **1114дополнительных пар/711spans**, каждый donor из approved TRAIN |
| Новые конструкции | 480exact clean (240single+240multi),233foreign-support additions,77two-independent-error pairs,324single/local typed mutations |
| Gold types новых spans | number119, entity285, contradiction34, scope40, addition233 |
| Итоговая train matrix | 5699pairs,99333candidates/10826positive; исходный cache reused после SHA/data/encoder/AST checks |
| Offset/provenance | Все inclusive slices exact, список каждого TRAIN donor, deterministic SHA `1718ebbe2a620dc2df5765c9d2c3f6064c6d230812ef46d851a79a7a8d202733` |

Это сконструированные labels, не human gold и не расширение candidate generator.1114 — число добавленных generated rows, **не1114независимо размеченных/ранее не встречавшихся inputs**: взаимная input-дедупликация со старым генератором не выполнялась, добавление может также повысить вес повторных clean/mutation inputs. Отрицательный результат относится к проверенной смеси/весам, а не ко всем возможным стратегиям синтетики. Более осторожная negation mutation ставится у явно перечисленного предиката, entity donors фиксируются отдельно; старую supervision не переписываем задним числом. Каждая новая synthetic row получает прежний вес .35/√(числа кандидатов), positive×4. Новые данные не включают val/dev/blind/held или RAGTruth.

### Исправление ограничения threshold search — тоже с отрицательным итогом

[Декларация #28/7431729938](https://github.com/Igorr112323/Smarty_Chumkov/issues/28#issuecomment-7431729938) опубликована **до** правки. Первый selector не мог пройти к новому operating point через промежуточную точку ниже старого floor: все thresholds новых heads оставались исходными. Для isolated lab включены2классовых прохода с tentative улучшениями; production floor не ослаблен. После каждого класса — полные raw matrices **и** val/dev type-stage tables. Ни одно такое tentative принятие не означает deployment.

[CI47477945796](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47477945796), source `3c2bbfa`, повторяет **те же** generator/matrix/fresh-fit grids/alpha, независимо refits winner и проверяет actual runtime. Все3×3 результата:

| Head / trees-leaves | Alpha | Val span TP/FP/FN/TN | SpanF1 | Token TP/FP/FN/TN | TokenFPR | Old/new dev | Final feasible |
|---|---:|---|---:|---|---:|---|---|
| classifier / 100-15 | 0.1 | 25/48/24/null | 0.409836066 | 1070/1061/449/2384 | 0.307982583 | 28/28 + 16/20 | False |
| classifier / 100-15 | 0.25 | 24/50/25/null | 0.390243902 | 1057/1111/462/2334 | 0.322496372 | 28/28 + 14/20 | False |
| classifier / 100-15 | 0.5 | 24/53/25/null | 0.380952381 | 1061/1150/458/2295 | 0.333817126 | 28/28 + 13/20 | False |
| classifier / 140-31 | 0.1 | 25/48/24/null | 0.409836066 | 1070/1072/449/2373 | 0.311175617 | 28/28 + 17/20 | False |
| classifier / 140-31 | 0.25 | 22/38/27/null | 0.403669725 | 969/945/550/2500 | 0.274310595 | 28/28 + 12/20 | False |
| classifier / 140-31 | 0.5 | 16/25/33/null | 0.355555556 | 841/754/678/2691 | 0.218867925 | 28/28 + 9/20 | False |
| quality_regression / 140-15 | 0.1 | 25/44/24/null | 0.423728814 | 1070/1010/449/2435 | 0.293178520 | 28/28 + 16/20 | False |
| quality_regression / 140-15 | 0.25 | 25/46/24/null | 0.416666667 | 1070/1122/449/2323 | 0.325689405 | 28/28 + 16/20 | False |
| quality_regression / 140-15 | 0.5 | 22/37/27/null | 0.407407407 | 1085/1108/434/2337 | 0.321625544 | 28/28 + 14/20 | False |

**Не продвигать:** best .423728813559322 <.4369747899159664; newdev16/20 (38TP/0FP/4FN) хуже18/20 (40/0/2). Old28/28 сохранены. Recall .510204082 и precision .362318841 также не достигают .60/.45. Эта проверка сняла ограничение маршрута поиска, но не пробила плато. Ограниченные grids не доказывают глобальную невозможность; генерация остаётся полной на текущем val.

У best augmented candidate FN24 =19below-cut+4selection+1filtered,0missing raw. По типам TP/below-cut/selection/filter: number8/0/1/0,entity3/2/0/0,contradiction3/5/1/0,addition9/9/2/1,scope0/1/0/0,temporal1/2/0/0,omission1/0/0/0. FP44 имеют те же type counts32addition/11number/1entity, как у контроля. Значит эта supervision не дала нужного val FP suppression, а добавление reachability не было причиной выигрыша. Все126записей stages (включая controls) не смешиваются с accepted product: точное количество и каждый stage/raw/type table заданы массивами JSON.

## 5. Реальная попытка speed repair, без переноса таймера

[CI47476500663](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47476500663), source `c170e06f74f9133b772b6fba8e635631695d0493`: traced и frozen TorchScript **тех же tensors**; прямой serialized tokenizer вместо HF wrapper. Экспорт до task-data access, без quantization/fitting. Проверка на ВСЕХ150val+48declareddev+4synthetic =202pairs,9381answer tokens/3760candidates: отдельные reference/runtime instances, byte-exact у обоих вариантов. Digest `1788030ca73fab3f5c82eb68c604bedd3cc4539c103616d5589c26918b2dd1b1`. Raw val matrices неизменны.

Baseline уже содержал mask-present padding/Dynamo guard, inference_mode, точную Unicode normalization и request-local reuse; они **не выдаются за новое исправление**. В proof reference268/runtime267 forwards против3760 candidates: encoder работает на answer windows/retrieved docs, не на каждый span; разница1 — существующий exact request-local reuse. Ни текст, ни окна, ни pooler compute не выброшены. Compiled path не импортирует Transformers или torch._dynamo в fresh worker; SHA покрывает archive/config/tokenizer, symlink/stat/membership invalidation не ослаблены.

### Одно и то же CI job: matched baseline против двух вариантов (секунды)

| Scenario | Baseline cold / worst warm | Traced cold / worst warm | Frozen cold / worst warm |
|---|---|---|---|
| answer-1000 | 0.942320375 / 0.032723068 | 0.806731983 / 0.032366024 | 0.784634665 / 0.031709676 |
| answer-10000 | 1.075727730 / 0.183141107 | 0.949841447 / 0.180882502 | 0.925430665 / 0.152218861 |
| answer-50000 | 1.092839616 / 0.226986108 | 0.938347405 / 0.211255100 | 0.932703559 / 0.202551687 |
| answer-2000000 | 5.715674787 / 4.928713021 | 5.386978522 / 4.819859719 | 5.412884125 / 4.840682691 |
| document-2000000-short-answer | 2.691549641 / 1.803154314 | 2.710815365 / 1.917916408 | 2.697875079 / 1.934704641 |
| document-2000000-answer-2000000 | 7.478237916 / 6.890903839 | 7.533015762 / 6.517333373 | 7.287546070 / 6.715198968 |

**Cold50k≤1s у экспериментальных bundles в этом CI выполнен** (.938347405 traced / .932703559 frozen). **Warm1k всё ещё FAIL** обоих gates: frozen .031709676 >.03 и>.025; traced .032366024. Поэтому ни один bundle не promotable; production control не заменён. Это выполненная попытка, а не полное закрытие speed tails. В сравнении с matched baseline выигрыш warm1k невелик; исторические .056003322/1.967544986 из другого CI нельзя приписывать этой оптимизации целиком.

Методика неизменна: отдельные scenario workers, cold=первый predict включая imports/load/hash/tokenizer, warm=max5 при<2M/1при2M, исходные .025/.8/45 и session .03/1/60 показаны отдельно. Process start/initial tool import/fixture generation вне cold по frozen protocol; скрытого prewarm или cache-clear нет. Repeated-text2M не доказывает worst-case для произвольного unique текста. Утверждения про latency ограничены конкретным CI runner; новое hardware-independent обещание не делается.

## 6. Границы и сохранённые регрессии

- `tests/fixtures/multierror_dev_v3.json` остаётся тем же preselection freeze:20пар/42gold; отдельный SHA regression запрещает незаметную замену. Старые28dev сохраняются. Новые synthetic unit tests проверяют donors/negation/independent spans и отказ trainer до IO, но локально не измеряют качество.
- Полный CI nonsemantic suite: class run668passed; runtime run667passed (точные counts — feature-semantics receipts). `all_pass` кампании означает завершённый поиск/non-regression, не F1.47; у speed report — завершённый эксперимент, не прохождение всех gates.
- Селекторы и TRAIN tools blind/held не открывали. Автоматические PR semantic jobs могут выполняться при push, но их case outcomes не разбирались и не использовались при выборе. Контрольной квитанцией является первый post-freeze PR run; благоприятного redispatch не было. После freeze только публикация агрегатов, без обратной подгонки.
- #25 paused403: retries/publication не запускались; #15/#26 не переоткрывались. README/STATUS не редактировались.

## 7. Решение и freeze до renewed control

Обучение и поиск закончены. **Ни один augmented head или compiled bundle не проходит требования продвижения**, поэтому остаются исходные head `8a57d1a10d3ffc7449f7a96cd8864f099d0494d099e45825cfb46afc7c5b99fe`, lexical config `f5389afb3728a3074f59b12ce45054d0772ecb880abf0c405b0ce90ecf8fee24`, encoder `0c9bc782f0395f436c3de02adf16e91db3d2ae4240831b1bcf59af3f62862cf0`, alpha.1. Экспериментальные loader/selector опции не активируются для исходных artifacts; причины opt-in runtime edits — зарегистрированный speed experiment. В compiled reader дополнительно fail-closed проверяется наличие точной Torch version; это validation guard, не ещё одна измеренная оптимизация.

Нынешний package **347825bytes**, SHA `22030e4cd7a23c96815063b5998f4eca2176cbc3445949aae649b9a09bb58390`; сборка механическая, не quality/performance evidence.20dev/42gold bytes сохранены;22дополнительных unit guards проверяют fixture integrity и обязательность Torch version, без подгонки labels. Локальные661passed/20skipped/32deselected — только mechanics, не CI приёмка. Ошибочный test command с временным каталогом внутри guarded repository out был исправлен без ослабления corpus-access guard; финальный CI исполнил704tests без skips.

Freeze source — **`4777b5c0aadac894cbb2cdcc22bf637705bd0c35`**; [опубликован в #28 до контроля](https://github.com/Igorr112323/Smarty_Chumkov/issues/28#issuecomment-7431845616). Взяты первые post-freeze PR semantic/benchmark runs, без ручного повтора; отдельно выполнен один actual model-delivery. После контроля меняется только эта документация/публикация, не runtime/head/config/gates. Blind case details не разбирались, held не открывался. Непрохождение нового quality/speed target не прячется за зелёным mechanical workflow. [Материалы этапа1](stage1-materials.md) уже подготовлены; процента оригинальности/неизмеренного held качества они не удостоверяют.

## 8. Полученные post-freeze CI receipts — не новый поиск

| Проверка | Квитанция | Итог |
|---|---|---|
| Actual model + package/offline CLI + meaning/reference equality + M8 | [47478725241](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47478725241) | **SUCCESS**,704passed/0failed/errors/skipped; semantic32/32,actual val без изменений |
| Первый PR lexical semantic | [47478628397](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47478628397) | **SUCCESS**,8clean+24complete errors=32/32,olddev28/28; опубликованы только aggregates |
| Первый PR benchmarks, без redispatch | [47478628248](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47478628248) | **FAIL**,model1k; lexical все gates PASS,model50k/2M warm PASS; cold50k отдельно FAIL |
| Package pin/CRC/stdlib smoke | [47478628147](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47478628147) | **SUCCESS**,347825B/SHA22030e4c… |

Настоящий ensemble alpha.1 сохранён. Зелёный delivery проверяет regression floor и совместимость, **не** targetF1.47: `session_targets.span_f1_ge_047=false`, `multierror_dev20=false`. Нельзя назвать весь PR/новую сессию зелёными: benchmark красный и val/recall/precision цели по-прежнему ниже требований.

### Actual runtime raw matrices

| Набор / backend | Span TP/FP/FN/TN | SpanF1 | Token TP/FP/FN/TN | TokenFPR | Pair TP/FP/FN/TN |
|---|---|---:|---|---:|---|
| val / ensemble | 26/44/23/null | 0.436974790 | 1085/1028/434/2417 | 0.298403483 | 38/32/8/72 |
| val / lexical | 26/43/23/null | 0.440677966 | 1085/982/434/2463 | 0.285050798 | 38/31/8/73 |
| blind semantic / ensemble | 26/0/0/null | 1.000000000 | 122/0/0/67 | 0.000000000 | 24/0/0/8 |
| newdev20 / ensemble | 40/0/2/null | 0.975609756 | 172/7/4/15 | 0.318181818 | 20/0/0/0 |

Val precision .371428571 /recall .530612245 у ensemble: не .45/.60. Span TN/FPR остаются null; candidate-level confusion matrices и все знаменатели — в JSON, не подменены pair-FPR. Старыеdev28/28 и новые18/20 повторены actual model runtime; никакого «класс полностью закрыт» при2FN нет.

Default runtime/reference equality на ВСЕХ150val+4synthetic:154pairs/8900tokens/3525candidates, отдельные reference/runtime instances, оба streams SHA `eb242f7cb0033f57a0d6c5733458a1db4e4127773a7cce57f4d0d97a5ead4031` **в этом CI**. Между разными runner environments одинаковый hash не предполагается. Все4meaning tests и empty-answer intercept PASS. Offline CLI из извлечённого ZIP вне checkout при запрещённой сети совпал с runtime. M8:17/17checks, все30withheld synthetic mixtures, maxerror .050000000000000044, mixture/source-group LOO0; это lexical source-mixture contract, не AI authorship и не принятый model estimator.

### Замороженный default, cold / worst warm (секунды)

| Scenario | Lexical cold / warm | Model cold / warm | Frozen/session warm gates |
|---|---|---|---|
| answer-1000 | 0.042680548 / 0.012455073 | 2.097728033 / 0.051736018 | FAIL / FAIL (model) |
| answer-10000 | 0.092972442 / 0.082661918 | 1.700671076 / 0.227772885 | diagnostic (model) |
| answer-50000 | 0.058367069 / 0.042373249 | 1.767607933 / 0.314745577 | PASS / PASS (model) |
| answer-2000000 | 1.587705169 / 1.566524792 | 8.302298748 / 6.727659792 | PASS / PASS (model) |
| document-2000000-short-answer | 1.799619859 / 1.800759723 | 4.761424286 / 3.201309461 | PASS / PASS (model) |
| document-2000000-answer-2000000 | 3.386024744 / 3.295790496 | 11.397876005 / 9.874351792 | PASS / PASS (model) |

**Доставленный model warm1k .051736018s и cold50k1.767607933s — FAIL.** Экспериментальный compiled cold≤1s из§5 не объявляется свойством доставленного default: bundle не продвинут из-за warm1k. Полные5warm samples/one2M, отдельные backend receipts и оба набора неизменённых gates сохранены в JSON. Причина остановки — измеренная неготовность кандидатов, не изменение таймера, отказ от model path или доказанная аппаратная нижняя граница.

Model delivery artifact: **15915538146**,110362015B,expires2027-03-05T04:27:16Z; это package/head/external weights delivery, **не** Windows publication. #25 остаётся paused403, retained EXE/SHA/passport не заменены и публикация не повторялась. [Статусы #8–#27 по GATE31.01 и исходным требованиям](gate-31-01-status.md) сохранены; #15/#26 не переоткрыты. **PR50 draft, main merge нет; held quality не измерена.**
