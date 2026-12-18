# ФАЙЛ-ПЕРЕДАЧА ДЛЯ НОВОГО КУРАТОРА

**P57:** внешний замер не выполнен; проверенный parent TRAIN 2584 даёт ноль в доступных полях, но ответы VAL/HELD и AI250 не сверены. Исторический HELD потенциально раскрыт; сплит создан в середине разработки. [Итог](p57-final.md).


**P56 — финальный внешний замер не выполнен:** ни один рассмотренный набор не подтверждён по всем предзарегистрированным критериям; ограниченные результаты сверки не доказывают отсутствия пригодных наборов. Исторический HELD потенциально раскрыт, сплит создан в середине разработки. [Итог](p56-final.md).


**P55 — финальный внешний замер не выполнен:** на исследованном shortlist нет подтверждённо пригодного набора; неполный overlap не доказывает отсутствие наборов. Исторический HELD потенциально раскрыт, split создан в середине разработки. [Протокол и причины](external-final-measurement.md).


**P54:** угол смысловых правил проверен (v1+v2), закрыт; гибрид «правила+статистика» не исследовался. [Матрицы и ограничения](p54-factmap-v2-results.md).


## P50 — окончательное закрытие этапа 1

**ЭТАП 1 ЗАКРЫТ ПОЛНОСТЬЮ по решению заказчика:** задачи 1–5 ТЗ с доказательствами в [чек-листе](tz-checklist.md); исторические технические исключения и ограничения сохраняются, это не акт приёмки. Frozen TRAIN OOF: токены F1 **0,5526 ✅**, ответы F1 **0,516 ✅**, фрагменты F1 **0,369 ❌** при ориентире 0,50. Это TRAIN OOF, не HELD.

Слепой замер невозможен по p40/p41/p48: чистый остаток не установлен; внешний неслепой замер не выполнен по техническим причинам ([раскрытие p42–p49](held-external-measurement.md)). HELD исторически потенциально раскрыт, сплит создан в середине разработки. Инженерный тег `v1.0-stage1-final` фиксирует предшествующее состояние, не подтверждает качество HELD и не включает последующие документальные правки. Пункты 5 и 6 ТЗ — зона научрука/юридического сопровождения ([чек-лист](tz-checklist.md)); документы для Фонда — зона научрука. Нумерация пунктов не тождественна нумерации задач.

Утверждённая формулировка для отчётности без подмены: «работы выполнены в полном объёме (задачи 1–5 ТЗ), цель достигнута по двум уровням из трёх, по третьему фактическое значение 0.369».


**P48:** [единый отчёт](p48-final.md): внешний неслепой HELD-замер не выполнен, чисел нет; историческое потенциальное раскрытие и создание сплита в середине разработки исключают независимость. Существование чистого остатка не установлено; слепой замер невозможен — p40/p41/p48.


**P47:** [форензика остатка и готовность](p47-final.md): чистый слепой остаток не доказан; HELD-замер не выполнен, попытка цела. Историческое потенциальное раскрытие HELD и создание сплита в середине разработки исключают заявление независимости.


**P43:** внешняя проверка не выполнена, попытка цела. Выборка исторически раскрыта через CI-артефакт 47175887634 и ссылки в материалах, split создан в середине разработки; проверка не является независимой. Только synthetic пересчёт признаков проверен; полноценный трёхрукий runner не готов. AI250 использована в обучении/отборе V6 ([P41](ai250-lineage-forensic.json)); подтверждённой независимой контрольной выборки проекта нет ([P40](p40-forensic.json)/[P41](p41-final.md)). Формула не подменена. [Отчёт](p43-final.md).

**P42 — разрешён внешний замер, не выполнен:** выборка исторически раскрыта (CI-артефакт 47175887634 + ссылки в материалах), сплит создан в середине разработки; замер НЕ является слепой проверкой. Попытка цела; утверждённая формула не подменялась. AI250 использована в обучении/отборе V6 ([P41 forensic](ai250-lineage-forensic.json)); подтверждённых независимых контрольных выборок проекта не осталось ([P40](p40-forensic.json), [P41](p41-final.md)). Новое указание P42 разрешает внешний замер и в этой части заменяет решение P41; историческая фиксация P41 не стирается. [Итог P42](p42-final.md).

**P41 — окончательное решение заказчика:** held-замер не выполнен: независимость не доказана — исторический CI-артефакт (run 47175887634) содержал текст и метки исходного сплита и был доступен обладателям прав, ссылки в материалах кампании; попытка замера не израсходована. Исход 2б закреплён без переопределений, новый слепой HELD замер отменён. **Утверждённая формула БЕЗ held-числа (не подменялась)**; TRAIN/VAL сохраняют прежние пометки. Инженерный тег `v1.0-stage1-final`: ZIP 367887 B с rollback и answer_risk; held-замер: не выполнен (см. раскрытие). [Итог](p41-final.md), [AI250 forensic](ai250-lineage-forensic.json).

**P40 — исход 2б / STOP:** [единый отчёт](p40-final.md); held-замер не выполнен: независимость не доказана; попытка цела. Сплит создан в середине разработки. Исторический structural freeze выгрузил защищённый HELD-артефакт; ссылки на run есть, преимущественно provenance, не доказательство использования содержимого. Финальный тег не создан.

**P39:** [единый итог](p39-final.md): held: замер не выполнен, попытка цела. Исторический structural freeze до V6 читал protected v3; quality steps в том run пропущены. Нулевой предшествующий доступ не доказан, действия после A2′ остановлены.

**P38:** [единый итог](p38-final.md). Held-замер не выполнен, попытка цела. STOP: точный созданный split v4 не имеет git-коммита создания; git-история предшествующего v3 источника показывает его появление после начала разработки. Новый финальный тег не создан.

**Актуализация P37:** [единый итог](p37-final.md) и [главная таблица](full-metrics-map.md): source hashes трёх рук exact, HELD не открыт и попытка не израсходована; CPU логический комплект 1450194068 B, полное использование диска не доказано; реестр проверен только ограниченно; final tag не создан. Ниже исторические сведения прежних этапов.


**P36:** [Текущий статус HELD и инженерных работ](p36-engineering.md) · [обновлённая карта](full-metrics-map.md). Единственный HELD санкционирован, но **не открывался**: преддоступные проверки не выполнены. Описанный в P28 старый ZIP/tag не содержит P36 update и answer_risk.


**P35:** [Полная карта метрик и дословная сверка](full-metrics-map.md) · [выдержки ТЗ](tz-excerpts-4-1-4-2.md) — внутренние материалы, не для Фонда.

**P31: QA досье: пройден.** Дословный вид формулы и две пометки согласованы; числовые результаты не менялись. [Досье](stage1-handover-dossier.md), [запись QA](p29-hygiene.md#p31--финальная-вычитка-досье).

**P30: гигиена P29/P30 закрыта, досье готово к передаче научруку, этап 1 — материалы собраны, ожидание решений заказчика.** Семь совпадений — идентификаторы с контекстом [P30](repo-cleanliness.md#p30--уточнение-семи-числовых-совпадений). Политика required checks **не изменена**: для проверки/изменения нужны права администратора; это не блокирует материалы этапа 1, слияние веток — отдельный несрочный вопрос.

**P29: гигиена закрыта, досье готово, ожидание решений заказчика.** [Запись CI и ограничения](p29-hygiene.md), [техническое досье](stage1-handover-dossier.md). Документы для Фонда готовит научрук.

**P28-CLOSE:** этап 1 готов к передаче научруку; подготовка и отправка документов Фонда — его зона. Исключения тестов, границы privacy-скана и model 1k — в [чек-листе](tz-checklist.md) и [отчёте](p28-laboratory.md).

**Актуализация P28:** задачи 1–4 закрыты отчётами по сверке заказчика; задача 5 закрыта с исключениями P28-CLOSE. [Чек-лист](tz-checklist.md), [P28](p28-laboratory.md). Метрические волны закрыты, VAL/held не открывать; формулировку применять с документированными исключениями P28-CLOSE.

**Внутренний материал, не для отправки.**
## Проект: грант «УМНИК» — Smarty_Chumkov

Если ты читаешь этот файл — ты стал куратором проекта. Читай ВЕСЬ файл до действий.

## 1. ПРАВИЛА ЗАКАЗЧИКА (САМОЕ ВАЖНОЕ)
1. Никаких разговоров с Фондом ни при каком случае (даже п. 4.7 — не отправлять без прямого разрешения).
2. Решение «сдаться» принимает ТОЛЬКО заказчик. Не предлагай остановиться. Работаем до его слова «стоп».
3. Объясняй простыми словами (анalogии: оценки в школе, черновик/блоканк).
4. Заказчик ничего не делает сам — вся работа на ИИ-исполнителе и кураторе.
5. Тема «сдаться и договориться с Фондом» закрыта полностью.

## 2. УЧАСТНИКИ
- ИИ-исполнитель: coding-агент, доступ к публичному GitHub, вся техработа. Дисциплинированный, честный, любит guard-ы (ограничивать вовремя).
- Научрук заказчика: все документы для Фонда (НТО, акты, бизнес-план, преакселерация, РИД). Не лезть в его зону.

## 3. ДОГОВОР: ОБЯЗАТЕЛЬНОЕ vs НЕТ
Договор проекта: 12 мес.; детали договора проверяются по оригиналу вне публичного репозитория. Этап 1 — отчёт до ~24.03.2027, этап 2 — до ~23.09.2027.
Формальный результат гранта (п. 4.2–4.3 + Прил. № 1) — «Завершенный проект» (0/1): обязательства исполнены + отчётность принята.
«Целевой ориентир F1 ≥ 0,50» — НЕ жёсткое требование, а цель в паспорте изделия (ТЗ 4.1). Санкции за «F1 ниже» в договоре НЕТ. Возвращают за: несдачу отчётности (8.3а), нарушение обязательств (8.3б), нецелевое (4.4/8.4), НЕДОСТОВЕРНОСТЬ (8.5 — худший сценарий), отказ от работ (8.2). Непринятие отчёта → доработки (6.7), не возврат.
Правовая позиция (юр. меморандум): грант гражданину — ГП отношения; Фонд судится только по жёстким основаниям (70+ дел, дел «за метрики» нет); ВС РФ № 310-ЭС26-5793 (возврат — за умысел; формальное отклонение при выполненных работах — не основание); А50-34779/2018 (53% показателей → отказ во взыскании); АС СЗО А56-48791/2018 (технические показатели и правовые обязательства требуют раздельной оценки); ст. 769/775/777 ГК (рисковый характер НИР). Задача 4 ТЗ — «ОЦЕНИТЬ качество» — измерить, а не достичь.
ФОРМУЛИРОВКИ ОТЧЁТА: задача 5 закрыта с документированными исключениями P28-CLOSE. Выбирать точную и проверяемую терминологию. Правовые выводы и условия договора подлежат проверке специалистом по оригиналу; достоверность отчёта обязательна.

## 4. МЕТРИКИ (итог P2–P7)

- Ответы: `.694/.304` — переданный reference, **требует подтверждения научрука**; источник, профиль, метрика и выборка пока не аутентифицированы. Для frozen TV0/e6 pair-existence отдельно: F1 `.516129032`, FPR `.227528090`, `96/81/99/275`.
- Токены frozen TV0/e6: F1 `.552562664`, FPR `.313318452`, `4431/4211/2965/9229`.
- Фрагменты frozen TV0/e6: SpanF1 `.369230769 @ tokenFPR .313318452`, TRAIN FULL5 outer-OOF, 551 пара/213 gold, span `72/105/141`.
- Потолок текущего пула: C-only gold-aware joint oracle `.992907801 @ .009672619`, top-1 oracle `.948148148`, 210/213 gold с IoU≥.5; не качество модели и не outer-OOF.
- First-loss own-C: 145 FN = 110 пустой вывод / 33 threshold / 2 ложный лидер / 0 cap; gate был выключен. Это не 141 FN outer-T.
- P7: `.361858191 @ .384895833`, `74/122/139`; W7 gate не доказан тождественным detector `.694/.304`. P5–P7 — adaptive TRAIN development, не blind test. Held/VAL закрыты.

Согласование полноты задач 1–5, применимости уровней и формулировки о двух уровнях — у научрука; TRAIN OOF не является отложенной приёмкой. [Итог кампании](campaign-final-2026-12.md).

## 5. ИСТОРИЯ (не повторять!)
Кампании V6–V7, ~15 волн, потолок 0,369 через ДВЕ парадигмы. Отрицательно/нулево: 11 head, адаптеры, кросс-энкодер, замены энкодера, синтетика 6–20k, серебро, аугментация gold, fusion, stacking, per-type, boundary/start-end heads, hard-negative ranker, clean-gate, self-training, чинка 1300 меток.
Диагноз error-audit: 138/141 пропусков имеют кандидата (129 exact) — проблема в выборе; 81/105 FP на чистых ответах. Контрфакт: удаление всех clean FP даёт лишь 0,443 (own-C) — нужны и возвраты FN.
Контроли: frozen TV0/e6 = 0.36923@0.31332 (парный); GBM+small = 0.36649. Рекорды на reused-VAL (0,44) НЕ считать результатом.

## 6. ДИСЦИПЛИНА (нарушать нельзя)
Held закрыт (только финальный замер). VAL — только по отдельной команде заказчика для frozen-профиля; авто VAL-gate/sweeps в CI запрещены. Без cherry-picking (crash-recovery с записью). Цифры только из CI с raw TP/FP/FN/TN. Протокол заморожен ([protocol.md](http://protocol.md)). OOF-отбор, scope различать (reused VAL ≠ OOF ≠ held). Честность важнее метрик (п. 8.5!). Верификационный слой заморожен (косметику упрощать). Репозиторий публичный — не класть приватное. Лицензии в provenance.

## 7. ДИСЦИПЛИНА ПРОДОЛЖЕНИЯ

Новые волны и доступы не запускаются автоматически из этого документа. Инициатива и разрешение на продолжение — только у заказчика; held закрыт, VAL только по отдельной команде. Новый план при наличии решения должен явно различать исходные данные, development и приёмку.

## 8. СОСТОЯНИЕ (16.12.2026)

Кампания P2–P7 закрыта; затем заказчик разрешил P8–P10, три новые проверки выполнены без улучшения frozen ([raw](p8-p10-program-summary.md)). Программа P8–P10 завершена, консолидация выполнена, ожидание решения заказчика; возможные направления за рамками текущих классов: новые размеченные данные (вне бюджета НИР), иное — по решению заказчика. Это не отказ от дальнейшей работы и не решение о её прекращении. В проверенных классах рычагов с правдоподобным EV не осталось; это вывод о проверенной кампании, не доказательство невозможности улучшения вне неё.

## 9. ССЫЛКИ
Репозиторий: [github.com/Igorr112323/Smarty_Chumkov](http://github.com/Igorr112323/Smarty_Chumkov) (ветка arena/a09b0669-smarty-chumkov, PR #50 draft). Договор: оригинал вне публичного репозитория. Юрмеморандум: docs/reports/[legal-memo-target-benchmark.md](http://legal-memo-target-benchmark.md). Протокол: docs/[protocol.md](http://protocol.md). Отчёты: docs/reports/ ([v6-final-campaign.md](http://v6-final-campaign.md), v7-wave*.md, [p1a3-curator-diagnosis.md](http://p1a3-curator-diagnosis.md), [current-research-ledger.md](http://current-research-ledger.md), [negative-results.md](http://negative-results.md)).

## 10. ПЕРЕДАЧА И ПРОВЕРКА

Основной итог — [campaign-final-2026-12.md](campaign-final-2026-12.md), внутренний черновик — [stage1-span-metrics-draft.md](stage1-span-metrics-draft.md). Перед любым внешним использованием научрук подтверждает source `.694/.304`, применимость формулировок ТЗ и проверяет исходные документы. Решение о продолжении только за заказчиком.

### Final P20 / P19b / P21b engineering repairs

See [campaign addendum](campaign-final-2026-12.md#final-engineering-repair-campaign-addendum-p20-p19b-p21b) and raw fold reports [P20](p20-recovered-results.md), [P19b](p19b-results.md), [P21b](p21b-results.md). Adaptive TRAIN FULL5: P20 .042105/.066592; P19b and P21b .000/.000 (all C abstain). P20 has a disclosed nonblind targeted shard replay; P21b full-document presentation is 551/551 T, but training retains 96-token EN prefixes. The P21b coarse score bins do not prove absence of within-bin class separation. No new >.372@≤.40 winner, no new VAL, held closed. Stop new classes without separate authorization.

### P22–P23 gate-only addendum

[P22](p22-gate-results.md): token AUC .529564, answer AUC .650591 after 256/256 full-document EN chunk training; preregistered joint C gate fails. Answer-level separation exists in this exploratory statistic; no P22 T. [P23](p23-gate-results.md): emitted frozen TP/FP 68/93; best pooled candidate AUC .557559 (P9), so **complementarity gate failed**, no P23 T or veto evaluation. Both are adaptive TRAIN and neither is evidence about all related approaches. CI 50095230864 and 50106294451; no new VAL, held closed. [Campaign consolidation](campaign-final-2026-12.md#p22p23-gate-addendum).

### P24 C-only continuation pending

See [P24 report](p24-c-gates-results.md). Gate A passed with 8 near-boundary own-C FP, but C-selected token snap did not increase span F1; no T was opened in view of the explicit T ban in the request. Conditional FULL5 needs clarification. Upstream frozen encoder own-C token probabilities are stored with provenance; they are not the final native GBM posterior. No P24 scientific negative is asserted.

### P24-A authorization resolved; fixed-policy FULL5 closed

User provided T authorization. [FULL5](p24a-results.md), CI 50127498305 job 154565627221: 0 T spans changed; 72/105/141 and .369230769/.313318452, equal to frozen. No winner, VAL/held closed. The earlier pending-authorization note is superseded. Remaining P24 P3 N/A is not a negative finding; no further classes without separate authorization.

### P25 — numeric TRAIN winner, VAL still closed

P25 conservative policy [results](p25-results.md), [fold-pinned research configuration](p25-conservative-config.json), [access journal](p25-access-journal.json): F1 .375 @ FPR .327158 (75/112/138) adaptive TRAIN, two preregistered vectors; C/T CI 50129067370 / 50129653542. The prior P2–P24 closure is not a P25 negative. Explicit VAL prohibition conflicts with conditional authorization in same request; no VAL was read. Before proceeding resolve permission and predefine one frozen VAL profile (five fold thresholds are not a single deployment policy), without selecting it on T. Held closed.

### P26 pending single VAL attempt

[Profile and pre-access status](p26-val-profile.md), commit e66efa7: common C-only threshold .65, F1 .371501272, FPR .366071429. CI 50131717596 source-only preflight found required model members, but no composite inference/paired evaluator or C replay has yet been validated. No P26 VAL attempt or result; held closed. Old VAL is reused, not blind. Continue with one source-pinned composite pipeline, selected-only C/VAL access and C-only parity before the one authorized VAL opening; no policy changes or retries after a VAL result.

### P26 one-shot VAL complete; prior pending note superseded

[Report and matrices](p26-val-results.md); CI 50136890721 job 154598739880, [journal](p26-val-access-journal.jsonl). P26 .65 gives span 15/34/34, .306122449/.353265602; below .372, no second VAL profile/replay or tuning. Frozen .25/.299274311, GBM+small .343434343/.381712627. C evaluator exact P25 P26/frozen and P24 GBM-empty; separate inference parity one C pair/fold. P25 .375 remains adaptive TRAIN, historical VAL reused (≈.44 is old), held closed; further decision is the user's.

### P27 closure / proposed final report

[Pre-registration](p27-variance-prereg.md), [FULL5 matrices and dispersion](p27-results.md), CI 50142737613 / 50143410344. Seed-bag is identical to frozen because all three native heads were deterministic; pooled .369230769/.313318452. Regularized .331460674/.284375; five-fold SD .090657 vs frozen .102124 is descriptive only. No P27 candidate >.372. No new VAL/held; no new classes without specific authorization.

For scientific-supervisor review: frozen TV0/e6 `.369` external TRAIN OOF; P25 `.375` adaptive TRAIN outer-OOF; P26 `.306` — однократный исторически использованный VAL, иной профиль. Референс `.694/.304` требует подтверждения научрука. Итоговая внутренняя формулировка и исключения — [чек-лист](tz-checklist.md), [черновик](stage1-span-metrics-draft.md); blind acceptance не заявляется, held закрыт.


### P35 — сверка предоставленных выдержек

Основной показатель ответов frozen pair-existence: P 0,542373 / R 0,492308 / F1 0,516129 / FPR 0,227528, TRAIN OOF не held, порог на этом профиле выполнен; [reproduction exact](p35-answer-reproduction.json). `.694/.304` — отдельный reference, требует подтверждения научрука. Режим без весов: ZIP 364425 B < 100 MB; с весами: ZIP+encoder/config 120734164 B < 1,5 GB; ZIP < 0,6 MB. Размеры зависимостей не измерены. [Полная сверка включая непроверенные положения](full-metrics-map.md#3-главная-таблица--дословная-сверка-п4142); [дословные выдержки](tz-excerpts-4-1-4-2.md).


## ФИНАЛЬНЫЙ ВНЕШНИЙ ЗАМЕР — P58

Замер не проведён: доступные hash-overlap сравнения нулевые, но prereg P55 требует доказанных lineage, прав и совместимого gold; полное покрытие AI250 claims тоже не установлено. Открытие только для хеш-экспорта (P58), содержимое не отображалось; VAL/HELD/AI250: 150/351/250. Матриц внешнего замера нет; нельзя заявлять доказанное неиспользование. Исторический HELD потенциально раскрыт, split создан в середине разработки; влияние на обучение не доказано. [Полная квитанция и таблица](p58-final.md). Строка научрука: работы выполнены в полном объёме (задачи 1–5 ТЗ), цель достигнута по двум уровням из трёх, по третьему фактическое значение 0.369.
