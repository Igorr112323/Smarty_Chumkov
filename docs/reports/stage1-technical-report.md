# Технический отчёт · этап 1 · проект 117812

**Назначение:** содержательная основа мартовского НТО для научного руководителя.
Это технический отчёт о выполненных работах и ограничениях, а не акт полной
приёмки. Численные таблицы и матрица требований ниже автоматически собраны CI
из закреплённых первичных отчётов. Исторический поставляемый runtime,
исследовательский V6 и новый ограниченный encoder-трек не смешиваются.

Stage1 snapshot от 06.12.2026 дополнен отдельным **post-stage1 V7 addendum за
07–14.12.2026**; этот snapshot не описывает весь текущий HEAD как V6.
[Текущий research ledger](current-research-ledger.md) отдельно фиксирует V7 FULL5
WAVE1–WAVE8, reused VAL150, V6 final VAL и ModernBERT 3-fold OOF. Общего рейтинга
между ними и independent held acceptance нет. После WAVE8 исследования остановлены.

Сборка: [CI49294477927](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49294477927), report-source `5c88dac789306cfd734c9001b71d67a89f75d11f`. Это SHA **редакционной сборки**, не единый заново квалифицированный model/runtime SHA. У каждой таблицы свой исходный CI scope.

## Реферат

Разработан локальный модуль проверки согласованности русскоязычного ответа с
документом-источником. Модуль выделяет интервалы потенциально неподдержанных
утверждений, оценивает риск и возвращает структурированный результат. Изучены
лексическое и трансформерное представления, candidate cross-encoder, способы
обучения/расширения TRAIN, типовые scorers, декодирование нескольких ошибок,
калибровка и end-to-end исполнение. Каталог содержит более пятидесяти
**измеренных конфигураций в разных протоколах**, включая отрицательные
результаты; это не пятьдесят независимых подтверждений и не доказательство
исчерпания архитектур.

Финальная V6 завершена и принята как отрицательный исследовательский результат.
Совместная цель качества не достигнута. Held не измерялся в этой кампании;
повторно используемый VAL не называется независимым тестом. Отдельная OOF-кривая
показывает цену ограничения ложных срабатываний, но не заменяет приёмку и не
меняет frozen модель. Современный encoder-трек имеет собственный ограниченный
статус ниже. Продукт, protected evaluation и выпуск не продвигаются автоматически.

## 1. Цель, объект и проверяемая постановка

Объект — пара «документ — ответ». Проверяется поддержка утверждений **данным
документом**, не истинность в открытом мире и не авторство текста. Ошибками
могут быть подмена числа, сущности, времени, полярности, области действия,
добавление неподдержанного утверждения или искажающее опущение. Тема и высокая
косинусная близость не доказывают entailment. Вопрос помогает установить
контекст, но не заменяет документ как источник доказательства.

Цель исследования — получить воспроизводимый локальный detector с символьными
интервалами, управляемым FPR и проверяемой стоимостью CPU-инференса. Практическая
ценность этапа — также в разделении причин пропуска: нет кандидата, низкий
score, precision filter, threshold или joint interval selection. Публикация
неудачных вмешательств предотвращает повторение уже проверенных вариантов.

Исходные M1–M20, договорная цель .50/.40 и более поздние исследовательские
критерии — **разные уровни требований**. Ни принятый ранее scoped GATE31.01,
ни технически зелёный run не означают выполнения всех уровней. Нормативные
значения сохраняются в полной матрице ниже, не ослабляются ради итогов.

## 2. Метод: генерация, представление, обучение и декодирование

Pipeline: input-only candidate generation → lexical/encoder evidence → learned
candidate scorer и pair gate → precision evidence → structured multi-span
selection → confidence/ответ API. Разделение генератора и ranking позволяет
не выдавать увеличение числа интервалов за улучшение семантики.

### 2.1. Представление признаков

Лексические признаки описывают совпадения слов, чисел/сущностей, контекстную
совместимость, покрытие фраз и локальные операторы. IDF, если используется,
оценивается **только на разрешённой fit-популяции**. Общие словари/доноры,
созданные на полном TRAIN перед fold split, не являются fit-local.

Текущая схема `token-five-v2` содержит пять каналов каждого токена ответа:
долю внимания к документу, нормированную энтропию документного внимания,
косинусную близость к документному представлению, поддержку своего слова
документом и локальный маркер неопределённости. Первые три transformer-derived,
последние два lexical; называть все пять «нейронным вниманием» неверно.
Для интервала вычисляются mean/max/min/std. Обрабатываются **все** окна ответа;
поддержка subword не подменяется substring match, неопределённость не
распространяется константой на предложение.

Meaning fixtures и reference/runtime parity проверяют реализацию признаков,
а не причинный вклад каждого канала в F1. Чистая leave-one-channel-out абляция
в этой схеме не выполнена; проценты «важности» не заявляются. Attention/cosine
— сигналы поддержки, а не вероятности истинности.

### 2.2. Обучение и отрицательные архитектурные проверки

Pooled MLP-adapter обучал новую головку при frozen tiny2, а не весь encoder.
Замена frozen encoder на исторический большой ruBERT проверялась отдельно с
matched control, размером, offline reload и speed/license blockers. Настоящий
joint document–candidate CE в V5 действительно изменял последний BERT block и
CLS classifier; его нельзя описывать ни как неосуществлённый fit, ни как
успешную замену по одному снижению TRAIN loss. Ни один из этих результатов
не доказывает бесполезность всех transformer-архитектур.

Phase S изучала data/feature interventions; C/T — gold-only continuation и
отдельные типовые scorers. Последующие OOF-протоколы меняли методику отбора и
контроль утечек, поэтому их F1 нельзя складывать с историческим VAL gain или
ранжировать как один общий leaderboard. Все arms и отрицательные outcomes
сохранены в каталоге, а различие новых fits и переоценок раскрыто.

Structured decoder сохраняет исходные intervals, сравнивает совместимость и
может разделять составное утверждение при достаточных независимых основаниях.
Принудительное возвращение лишних spans, снятие precision gate и перенос
загрузки encoder за timer не являются допустимыми способами достижения gates.

## 3. Данные, аннотации, координаты и изоляция

| Frozen роль | Пар | Spans | Допустимый scope |
|---|---|---|---|
|train.jsonl|2584|1940|обучение/fit-local derivatives|
|val.jsonl|150|49|исторически reused development; не независимый test|
|held351_v4.jsonl|351|248|только structural manifest metadata; новая оценка не открыта|

V6 evaluation reference: **551 existing human-origin TRAIN pairs / 213 spans**. Консервативно исключено 1638 parent rows с неполной donor lineage. Silver: 250 pairs / 352 spans; genuine new human labels=0. Точно 125 weak duplicates retired; оставшиеся625 не добавлялись к winner. Original silver relative weight .2, source/donor/ancestor exclusions и unchanged human-origin QC reference сохранены. Это TRAIN admission, не расширение evaluation gold.

Интервалы — Python Unicode code points исходной строки ответа, индексация с
нуля, обе границы включительны. Обязательно `answer[start:end+1] == span.text`.
UTF-8 bytes, нормализованная строка и исходный Unicode-текст невзаимозаменяемы;
CRLF/нормализацию нельзя менять после фиксации SHA и offsets.

C1/C1U/P1 и endpoint reconciliation — документированные механические правила,
не новая тотальная экспертная разметка. Машинный перевод RAGTruth и перенос
spans не называются human-RU gold. Исторический запрет на его исходную
неподтверждённую gold-версию не стирает позднее отдельно разрешённое ограниченное
MT-weak TRAIN использование; эти статусы относятся к разным источникам/ролям.

Новые AI250 размечены в двух последовательных проходах **одним ассистентом** с
seals и source-based arbitration. Это не два независимых человека, human κ
не существует, descriptive agreement не оценивает accuracy. Silver использован
только для обучения с зафиксированным пониженным весом; он не добавляет gold
к оценочному эталону. Дубликаты weak наблюдений заменялись, а не удваивались.

Каждый fold исключает target и calibration components и известные transitive
parents/donors из всей цепочки. Для stack meta-training нужны дальнейшие
base crossfits; pooled OOF с in-sample meta scoring запрещён. Строки с неполной
исторической donor lineage консервативно исключались, а не объявлялись чистыми.
Opaque fingerprints защищают VAL/held без чтения закрытых текстов. Отсутствие
известного overlap не доказывает отсутствие upstream pretraining/парафразной
экспозиции. Уменьшенный leakage-adapted control не является точным повтором
старого полного parent control.

## 4. Методика оценки и границы статистических выводов

Evaluator `protocol_version=1.0.0`: inclusive IoU≥.5; predicted-order greedy
one-to-one match к свободному gold с максимальным IoU и исходным index tie-break.
Тип не влияет на общий span TP; type accuracy сообщается отдельно. Token
universe — `\S+`, с неизменным endpoint-coverage rule. Микроусреднение сначала
суммирует counts. Span TN/FPR **не определены (null)**; tokenFPR=FP/(FP+TN),
legacy pair, pair-existence и finite-fragment-candidate FPR не смешиваются.

Primary OOF uncertainty — whole document/source components; whole-pair
bootstrap публикуется как sensitivity. CIs условны на наблюдённых labels,
уже fitted модели и policies. Refitting, annotation noise и adaptive model
selection внутри bootstrap не повторяются. Overlapping fold training также
не превращается в независимые выборки. Holm корректирует заранее обозначенное
семейство сравнений, не всю историю исследовательского выбора.

Исторические VAL-selected points — selection-optimistic. У nested OOF policy
не подбирается по внешнему fold, но выбранная по всем outer points модель
всё ещё имеет chosen-arm selection uncertainty. Повторно использованный VAL
не «новый независимый тест»; последний V6 VAL — не первая историческая экспозиция.
Совпадающие predictions или CI, включающий ноль, не доказывают эквивалентность.

## 5. Итоги V6 и цена ограничения FPR

| Конфигурация / протокол | Span TP/FP/FN | F1 [95% component CI] | tokenFPR [95% component CI] |
|---|---|---|---|
|honest disjoint-policy outer OOF · baseline|87/165/126|0.374194 [0.312775; 0.433841]|0.435640 [0.376534; 0.493859]|
|honest disjoint-policy outer OOF · winner|86/157/127|0.377193 [0.315784; 0.438182]|0.415848 [0.357304; 0.473324]|
|honest disjoint-policy outer OOF · silver|86/183/127|0.356846 [0.296942; 0.415094]|0.422247 [0.363288; 0.478633]|
|honest disjoint-policy outer OOF · stack_average|83/168/130|0.357759 [0.296804; 0.418103]|0.404762 [0.346582; 0.462997]|
|honest disjoint-policy outer OOF · stack_logistic|82/179/131|0.345992 [0.286316; 0.405567]|0.429762 [0.371331; 0.487162]|
|honest disjoint-policy outer OOF · stack_gbm|89/163/124|0.382796 [0.321838; 0.443548]|0.434896 [0.373804; 0.493478]|
|selected freeze OOF-development — selection-optimistic|87/141/126|0.394558 [0.331095; 0.456763]|0.375893 [0.315390; 0.434641]|
|sole final reused VAL — NOT independent held|19/49/30|0.324786 [0.207547; 0.440678]|0.452830 [0.343919; 0.556159]|

Final VAL token TP/FP/FN/TN: **1083/1560/436/1885**; span precision 0.279412, recall 0.387755. Run [47663928832](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47663928832), source `e49ccc244afaa1634d7d8bd66f9b88228e1041e3`. **Обе договорные point цели FAIL.** `all_pass=true` у stage означает корректное исполнение/архивирование, не выполнение целей. Chosen family и development operating point не являются независимой outer оценкой. Никакого rescue после VAL, переобучения по его ошибкам или held-прогона не выполнено.

### 5.1. Полная зарегистрированная OOF-кривая frozen winner

Анализ: [47667187734](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47667187734), **2003 точек**. Модель — финальный `stack_gbm`, не историческая база `winner`. Только сохранённые TRAIN OOF scores; uniform shift всех type cuts, остальные knobs фиксированы. Разрешение .001; это весь зарегистрированный конечный путь, не глобальный optimum всех decoder policies.

![OOF development trade-off](stage1-evidence/frozen-winner-curve.svg)

[Все точки, counts и обе серии CI — CSV](stage1-evidence/frozen-winner-curve.csv). В таблице — максимум F1 при реализованном FPR≤бюджета **на этом пути**, без интерполяции.

| Бюджет | Development F1 [95% CI] | Фактический FPR [95% CI] | λ | Потеря F1 к best того же пути |
|---|---|---|---|---|
|0.2|0.311765 [0.243590; 0.379208]|0.193750 [0.144451; 0.245791]|0.136000|0.089029|
|0.3|0.366925 [0.299728; 0.433155]|0.258185 [0.204842; 0.312940]|0.080000|0.033869|
|0.35|0.382775 [0.317618; 0.447060]|0.338542 [0.279359; 0.397732]|0.040000|0.018019|
|0.4|0.395402 [0.331731; 0.458797]|0.366071 [0.306310; 0.424338]|0.009000|0.005391|

Лучшая F1-точка **этого же** scalar path: F1 0.400794 [0.341085; 0.459203], tokenFPR 0.518080 [0.459183; 0.574114], λ=-0.100000. Она не проходит FPR≤.40. Потери в таблице — абсолютная разность F1 с этой точкой, не причинный эффект и не отличие от глобально лучшего возможного decoder. Отдельный selection-corrected CI разности не рассчитан.

**Selection-optimistic:** frozen full-OOF policy и бюджетные максимумы используют те же OOF labels. Это описательная достижимость на development сетке, не обещание внешнего качества.

| Calibration budget | Disjoint-policy outer F1 [95% CI] | Реализованный outer tokenFPR [95% CI] |
|---|---|---|
|0.2|0.323450 [0.259819; 0.388889]|0.259747 [0.204857; 0.316255]|
|0.3|0.366667 [0.303030; 0.429952]|0.346354 [0.287447; 0.404522]|
|0.35|0.371560 [0.308663; 0.434580]|0.376339 [0.317397; 0.434673]|
|0.4|0.382796 [0.321838; 0.443548]|0.434896 [0.373804; 0.493478]|

Вторая таблица выбирает λ только на сохранённых inner whole-chain calibration scores и их own inner policies, не на full-OOF policy. Calibration и outer components исключены из соответствующих fits всей цепочки. **Calibration budget не гарантирует outer FPR.** Само семейство stack_gbm уже выбрано по всем outer labels, поэтому даже эта таблица chosen-family conditional, не полностью selection-corrected. Все интервалы pointwise; не simultaneous bands, не model/annotation-selection uncertainty и не population FPR guarantee.

Новый cutoff не принят и не применён к VAL/held. Кривая объясняет observed
trade-off; она не смягчает FPR≤.40 и не превращает максимум на тех же OOF labels
в независимое подтверждение качества. Приёмка .50/.40 остаётся незакрытой.

## 6. Каталог выполненных конфигураций: положительные и отрицательные результаты

В каталоге **64 измеренных protocol-scoped конфигураций**, из них 11 controls/references. Это arms и явно обозначенные blend cells, **не** столько независимых studies/архитектур. Одна гипотеза может повторяться под другим split/контролем; exact process refits не добавляются к этому числу. Исторические unmeasured позиции не включены. Полный machine-readable каталог: [experiments.json](stage1-evidence/experiments.json).

| ID | Протокол / конфигурация | Span TP/FP/FN | SpanF1 [95%CI] | tokenFPR [95%CI] | Решение |
|---|---|---|---|---|---|
|E001|phaseS: `original_reference`|26/44/23|0.436975 [0.317757; 0.548394]|0.298403 [0.220394; 0.384908]|control/reference|
|E002|phaseS: `coordinate_control`|26/44/23|0.436975 [0.317757; 0.548394]|0.298403 [0.220394; 0.384908]|control/reference|
|E003|phaseS: `plus_synthetic6000`|21/45/28|0.365217 [0.247423; 0.480769]|0.256894 [0.187535; 0.334138]|измерено; не product promotion|
|E004|phaseS: `plus_TRAIN_OOF_mining`|22/44/27|0.382609 [0.264151; 0.500000]|0.343977 [0.255363; 0.437826]|измерено; не product promotion|
|E005|phaseS: `lexical_context_compatibility`|18/29/31|0.375000 [0.246575; 0.500000]|0.205515 [0.130407; 0.289283]|измерено; не product promotion|
|E006|phaseS: `lexical_fuzzy_entities`|17/17/32|0.409639 [0.266667; 0.541176]|0.155298 [0.082849; 0.237191]|измерено; не product promotion|
|E007|phaseS: `lexical_phrase_coverage`|25/48/24|0.409836 [0.292683; 0.521739]|0.283309 [0.210700; 0.365051]|измерено; не product promotion|
|E008|phaseS: `lexical_idf_overlap`|17/31/32|0.350515 [0.222222; 0.475248]|0.242380 [0.157172; 0.332580]|измерено; не product promotion|
|E009|phaseS: `lexical_all_four`|20/37/29|0.377358 [0.252427; 0.500000]|0.215675 [0.147511; 0.291545]|измерено; не product promotion|
|E010|phaseS: `RuFacts_weak_0.1`|25/53/24|0.393701 [0.279070; 0.506667]|0.330044 [0.248832; 0.419401]|измерено; не product promotion|
|E011|phaseS: `RuFacts_weak_0.2`|25/55/24|0.387597 [0.274809; 0.496644]|0.338752 [0.259624; 0.424436]|измерено; не product promotion|
|E012|phaseS: `RuFacts_weak_0.3`|21/40/28|0.381818 [0.260870; 0.500000]|0.300145 [0.213055; 0.392772]|измерено; не product promotion|
|E013|phaseS: `combined_without_RuFacts`|22/44/27|0.382609 [0.262295; 0.503817]|0.308273 [0.222892; 0.398187]|измерено; не product promotion|
|E014|curriculum: `fresh_common_control`|26/44/23|0.436975 [0.317757; 0.548394]|0.298403 [0.220394; 0.384908]|control/reference|
|E015|curriculum: `matched_gold_only_HGB`|21/35/28|0.400000 [0.274510; 0.520833]|0.199129 [0.135426; 0.272214]|control/reference|
|E016|curriculum: `matched_gold_only_GBT`|20/47/29|0.344828 [0.227642; 0.460177]|0.314078 [0.224147; 0.409629]|control/reference|
|E017|curriculum: `curriculum_synthetic6000`|21/34/28|0.403846 [0.277778; 0.523364]|0.335849 [0.229968; 0.440914]|измерено; не product promotion|
|E018|curriculum: `curriculum_MT750`|19/34/30|0.372549 [0.247423; 0.491525]|0.323077 [0.221856; 0.425990]|измерено; не product promotion|
|E019|curriculum: `curriculum_RuFacts`|24/35/25|0.444444 [0.321429; 0.560748]|0.302177 [0.210540; 0.401670]|historical research inclusion only; not significant / not product|
|E020|curriculum: `curriculum_all_sources`|20/36/29|0.380952 [0.255814; 0.503823]|0.333527 [0.229603; 0.438658]|измерено; не product promotion|
|E021|curriculum: `gold_heavy_filtered800`|18/32/31|0.363636 [0.236559; 0.486957]|0.326270 [0.220598; 0.430712]|измерено; не product promotion|
|E022|curriculum: `common_union_features`|18/20/31|0.413793 [0.275862; 0.545455]|0.207837 [0.116039; 0.302705]|измерено; не product promotion|
|E023|curriculum: `separate_type_scorers`|18/37/31|0.346154 [0.222222; 0.468085]|0.203483 [0.139713; 0.274282]|измерено; не product promotion|
|E024|oof: `common_control`|75/129/138|0.359712 [0.297482; 0.421053]|0.385290 [0.324184; 0.446004]|control/reference|
|E025|oof: `rufacts_before_endpoints_w1`|77/163/136|0.339956 [0.278761; 0.400844]|0.456140 [0.395251; 0.516606]|измерено; не product promotion|
|E026|oof: `rufacts_endpoints_w1`|77/164/136|0.339207 [0.278049; 0.400000]|0.453291 [0.392152; 0.513705]|измерено; не product promotion|
|E027|oof: `plus_filtered800`|80/147/133|0.363636 [0.301703; 0.425056]|0.457940 [0.396411; 0.518923]|измерено; не product promotion|
|E028|oof: `plus_gold_weight4`|82/166/131|0.355748 [0.295652; 0.416486]|0.474059 [0.412963; 0.533729]|измерено; не product promotion|
|E029|contract: `common_control`|80/161/133|0.352423 [0.291219; 0.413223]|0.381092 [0.325027; 0.436938]|control/reference|
|E030|contract: `native_lexical`|83/161/130|0.363239 [0.301980; 0.423983]|0.443545 [0.382885; 0.502626]|control/reference|
|E031|contract: `gold_hgb_w1`|82/141/131|0.376147 [0.312634; 0.438356]|0.458689 [0.396849; 0.517434]|измерено; не product promotion|
|E032|contract: `gold_gbt_w1`|90/176/123|0.375783 [0.315789; 0.435348]|0.476458 [0.415476; 0.536473]|измерено; не product promotion|
|E033|contract: `gold_gbt_w4`|93/181/120|0.381930 [0.322440; 0.440750]|0.495427 [0.436236; 0.553010]|измерено; не product promotion|
|E034|contract: `synthetic800_gold_w1`|85/141/128|0.387244 [0.324201; 0.449544]|0.423902 [0.363291; 0.485227]|измерено; не product promotion|
|E035|contract: `synthetic800_gold_w4`|88/151/125|0.389381 [0.328018; 0.449244]|0.438522 [0.376268; 0.499635]|измерено; не product promotion|
|E036|contract: `rufacts_gold_w1`|85/180/128|0.355649 [0.297240; 0.415254]|0.520843 [0.460594; 0.579478]|измерено; не product promotion|
|E037|contract: `rufacts_gold_w4`|93/218/120|0.354962 [0.298448; 0.410649]|0.561404 [0.503233; 0.617679]|измерено; не product promotion|
|E038|contract: `rufacts_synthetic800_gold_w1`|95/171/118|0.396660 [0.336066; 0.457256]|0.501499 [0.439895; 0.561724]|измерено; не product promotion|
|E039|contract: `rufacts_synthetic800_gold_w4`|83/144/130|0.377273 [0.314351; 0.439817]|0.441970 [0.380028; 0.502539]|измерено; не product promotion|
|E040|contract: `MT750_gold_w4`|97/177/116|0.398357 [0.338530; 0.458051]|0.527665 [0.465346; 0.585997]|измерено; не product promotion|
|E041|contract: `all_sources800_gold_w4`|87/159/126|0.379085 [0.318386; 0.440002]|0.455915 [0.391242; 0.517638]|измерено; не product promotion|
|E042|contract: `lexical_context_compatibility`|85/169/128|0.364026 [0.302186; 0.424893]|0.436122 [0.377183; 0.493639]|измерено; не product promotion|
|E043|contract: `lexical_fuzzy_entities`|82/145/131|0.372727 [0.309795; 0.434968]|0.398785 [0.336511; 0.458989]|измерено; не product promotion|
|E044|contract: `lexical_phrase_coverage`|69/121/144|0.342432 [0.279302; 0.404093]|0.349678 [0.286824; 0.411376]|измерено; не product promotion|
|E045|contract: `lexical_idf_overlap`|75/117/138|0.370370 [0.306603; 0.432692]|0.372395 [0.308355; 0.435634]|измерено; не product promotion|
|E046|contract: `lexical_all_four`|83/135/130|0.385151 [0.321242; 0.447894]|0.414080 [0.351351; 0.473653]|измерено; не product promotion|
|E047|contract: `common_union_features`|73/118/140|0.361386 [0.297870; 0.424390]|0.361673 [0.299462; 0.422696]|измерено; не product promotion|
|E048|qc: `retained_SELECT_winner`|81/146/132|0.368182 [0.306604; 0.429908]|0.397024 [0.335399; 0.457462]|control/reference|
|E049|qc: `synthetic6000_after_R4`|64/118/149|0.324051 [0.261728; 0.387097]|0.367188 [0.304829; 0.427486]|измерено; не product promotion|
|E050|qc: `synthetic6000_before_R4`|64/118/149|0.324051 [0.261728; 0.387097]|0.367188 [0.304829; 0.427486]|измерено; не product promotion|
|E051|qc: `winner_endpoint_QC`|75/133/138|0.356295 [0.294736; 0.417978]|0.375893 [0.313875; 0.436379]|измерено; не product promotion|
|E052|final_silver: `baseline`|87/165/126|0.374194 [0.312775; 0.433841]|0.435640 [0.376534; 0.493859]|control/reference|
|E053|final_silver: `silver`|86/183/127|0.356846 [0.296942; 0.415094]|0.422247 [0.363288; 0.478633]|не улучшил point vs winner; не принят|
|E054|final_silver: `winner`|86/157/127|0.377193 [0.315784; 0.438182]|0.415848 [0.357304; 0.473324]|control/reference|
|E055|final_stack: `stack_average`|83/168/130|0.357759 [0.296804; 0.418103]|0.404762 [0.346582; 0.462997]|все honest point gates FAIL; GBM выбран лишь development freeze|
|E056|final_stack: `stack_gbm`|89/163/124|0.382796 [0.321838; 0.443548]|0.434896 [0.373804; 0.493478]|все honest point gates FAIL; GBM выбран лишь development freeze|
|E057|final_stack: `stack_logistic`|82/179/131|0.345992 [0.286316; 0.405567]|0.429762 [0.371331; 0.487162]|все honest point gates FAIL; GBM выбран лишь development freeze|
|E058|V2 adapter: `anchored active beta=0.1`|20/50/29|0.336134|0.280987|active blend не принят|
|E059|V2 adapter: `anchored active beta=0.25`|18/37/31|0.346154|0.196226|active blend не принят|
|E060|V2 adapter: `anchored active beta=0.5`|17/72/32|0.246377|0.334107|active blend не принят|
|E061|V3 encoder: `DeepPavlov/rubert-base-cased, frozen 177M historical`|26/45/23|0.433333|0.280987|не принят: нет gain, speed/rights blockers|
|E062|V5 genuine CE: `best active last-block+CLS verifier (not beta0)`|25/45/24|0.420168|0.316401|не принят; TRAIN learning и exact repeat не равны downstream gain|
|E063|modern candidate CE: `deepvk/RuModernBERT-base / base`|88/159/125|0.382609 [0.321041; 0.443478]|0.440699 [0.380300; 0.498788]|не прошёл inclusion; сохранён отрицательный point|
|E064|modern candidate CE: `deepvk/RuModernBERT-small / small`|89/162/124|0.383621 [0.322314; 0.444874]|0.444717 [0.384796; 0.502922]|не прошёл inclusion; сохранён отрицательный point|

Phase S/C/T: conditional **pair** intervals, repeatedly reused/selected VAL; document sensitivity остаётся в первичных JSON. OOF/contract/QC/final: conditional **document/source-component** intervals. У исторических adapter/encoder/CE собственные CI здесь не рассчитывались: отсутствие скобок означает «не рассчитан», не нулевую uncertainty. Для всех строк raw token/pair/fragment matrices и provenance сохранены в machine-readable каталоге/источниках.

### 6.1. Что следует из отрицательных результатов

Неудача augmentation/head/encoder может быть совместима с domain shift,
неточными supervision targets, слабой локализацией и несовпадением objective.
Настоящий причинный вклад каждого фактора этими опытами не изолирован.
Корректный fit и exact repeat не гарантируют обобщение. Низкая мощность
не превращает отрицательный point в положительный и не доказывает отсутствие
вреда. Малый положительный исторический curriculum point сохраняется вместе
с широким CI и последующим отрицательным OOF/VAL результатом, не замалчивается.

Исторический инвентарь «42 архитектуры» имеет только 18 mapped и 24 unmeasured
позиции. Эти 24 не называются провалившимися и не включаются в число измеренных
конфигураций по одному факту существования имени. Каталог выше scoped по
протоколам; repeated controls и exact refits не являются новыми архитектурами.
Формулировки «все ресурсы исчерпаны» и «архитектурный потолок доказан» не следуют.

## 7. Единственный ограниченный трек современных русских encoders

Ограниченный modern-encoder трек завершён:2terminal исхода, из них измерено 2. Ни один кандидат не включён в research pipeline. Technical infeasible не означает F1=0 или невозможность будущего улучшения. VAL/held не открывались.

[Итоговый CI47671179178](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47671179178), source `3f5bba46fa42d81ba65abc6c8d2b508138921f6b`. [Протокол](../protocol/modern-encoder-stage1.md); [preflight aggregate](stage1-evidence/modern-preflight.json).

Intervention: native Russian ModernBERT в joint document–candidate CE;2epochs, trainable last block + новая CLS head, до1024unique encoded TRAIN windows/fit. Остальной encoder frozen. Fixed β=.10 к сохранённым stack_gbm risks; candidate coordinates, lexical/five-channel features, evidence и decoder не менялись. Это двухветочная CE-добавка, **не** замена всех пяти каналов новым encoder и не полноразмерное fine-tuning.

| Slot / модель | Immutable pretrained SHA | Terminal scope | Task fit invocations completed/started | Max actual combined weight bytes |
|---|---|---|---|---|
|base · `deepvk/RuModernBERT-base`|`8aee6f818db9070b635a549580dc64dcfa03e39a`|measured|12/12|392988121|
|small · `deepvk/RuModernBERT-small`|`cdfe49388e1f5261c69e4b1c8c41fa9e60b9ebef`|measured|12/12|220209137|

Int8 означает dynamic qint8 Linear; embeddings/norms остаются float. Лимит **530000000decimal bytes** применяется к новому CE state плюс фактические существующие tiny2/frozen-base inference assets; config/tokenizer bytes раскрыты отдельно в preflight. Номинальные parameters не заменяют export measurement; RAM и новые speed gates не измерялись.

| Измеренный кандидат | Span TP/FP/FN | SpanF1 [95% component CI] | ΔF1 vs frozen stack [paired95%CI] | tokenFPR [95% component CI] | Inclusion |
|---|---|---|---|---|---|
|base|88/159/125|0.382609 [0.321041; 0.443478]|-0.000187 [-0.030486; 0.030407]|0.440699 [0.380300; 0.498788]|False|
|small|89/162/124|0.383621 [0.322314; 0.444874]|0.000825 [-0.029372; 0.030702]|0.444717 [0.384796; 0.502922]|False|

base: token TP/FP/FN/TN=4563/5923/2833/7517; fresh fits=6, independent-process refits=6, all exact=True; Holm family2 p(F1)=1.000000, p(FPR)=1.000000.


small: token TP/FP/FN/TN=4601/5977/2795/7463; fresh fits=6, independent-process refits=6, all exact=True; Holm family2 p(F1)=1.000000, p(FPR)=1.000000.


Primary20000bootstrap resamples whole document/source components, seed20261204; whole-pair sensitivity seed20261203 в JSON. Shared draws и paired comparisons к тому же frozen honest-policy stack control. Holm family=2 на каждом metric; infeasible slots не сокращают multiplicity. Практическое inclusion: ΔF1≥+.005 absolute и outer tokenFPR≤.40, все refit/int8/offline/bytes gates; p-value сам по себе не заменяет это правило. CI conditional, не включают refit/annotation/adaptive-selection uncertainty. Chosen stack family ранее выбрана по тем же outer labels; это не independent held.

**Новых full-TRAIN/base fits, VAL inference/rescue, held, runtime promotion или Release не выполнялось.** `all_pass=true` означает завершённую фиксацию исходов, не product acceptance. Ограниченный трек на этом закрыт; третьего кандидата, расширения сетки или благоприятного ретрая нет.

**Сохранённый corpus-free технический инцидент:** first authored CI47669905938 имел 2 failures. Upstream ModernBertConfig.to_dict не сохраняет reference_compile; исправлено явным manifest-bound CPU/eager loader до любого pretrained/task доступа, не сменой параметров/кандидатов. [Неудачные проверки и их saved diagnostic](stage1-evidence/modern-authored-failure-diagnostic.json), [техническая поправка с неизменными scientific knobs](../../data/stage1_modern_encoder_technical_amendment.json).
После поправки: authored tests=31, failures=0, errors=0, skipped=0; [CI47670532191](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47670532191). Это synthetic mechanics, не pretrained/task quality.

## 8. Скорость, воспроизводимость и поставка

Таймеры/сценарии/gates [§9/9.1](../protocol.md#9-методика-времени-обработки-cold-и-warm-публикация-существующей-методики)
не меняются. Cold начинается после предварительного `spanver.module` import
и создания fixture, но включает model import/load/SHA/первый полный запрос;
это не shell-to-response и не гарантированный disk-cold. Warm — **max всех**
зарегистрированных прогонов, не лучший/median. Init-only worker — дополнительная
диагностика, его время не вычитается из cold. OS page cache не гарантированно
сброшен. User-text caching между запросами и усечение окон ради скорости
не разрешены; повторяющийся 2M fixture не даёт worst-case гарантии на любой текст.

Ниже — конкретная историческая compiled-repair серия, **не текущая квалификация V6/modern**. Все варианты сохранили feature equality, но не закрыли model warm1k/cold50k. Более поздний известный failed speed gate не заменён этой таблицей и не объявлен исправленным.

| Вариант | Cold50k, gate timer | Worst warm1k | Worst warm50k |
|---|---|---|---|
|baseline-frozen|1.721246с|0.058492с|0.320596с|
|specialized-forests|1.837963с|0.048825с|0.309793с|
|equal-length-batches|1.684034с|0.053517с|0.334387с|
|combined|1.822889с|0.048672с|0.317933с|

[Полные scenarios/samples/profiles/SHA](model-session-v5-part4-ci.json), [CI47489396680](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47489396680). Неизменённые исходные warm gates: .025/.8/45с; дополнительные .03/1/60с и cold50k≤1с. Ни benchmark rerun, ни новая speed-оптимизация в отчётной фазе не выполнялись.

Исторические feature parity, semantic authored controls и offline CLI
относятся к указанным source/head/bundle, не автоматически к V6 stack или
новому encoder. Browser CSP harness failure сохраняется как незакрытый
инженерный дефект; поздний diagnostic green не исправляет исходный harness.
Никакой scientific failure не стирается техническим статусом SUCCESS.

#25: **ждёт permissions**. Подготовлены release notes, перечень доказательств
и безопасная последовательность будущей публикации в
[release-readiness](../releases/windows-publication-readiness.md). Никакого
повтора403, создания tag/release, загрузки активов или изменения protected
release state в этой фазе нет. Lexical preview не становится полной модельной
поставкой. Даже восстановление permissions само по себе не закрывает остальные
совокупные quality/speed/browser/provenance gates.

## 9. Полная матрица «пункт ТЗ → статус → доказательство»

| Пункт / требование | Статус и scope | Доказательство / что не закрыто |
|---|---|---|
|**ТЗ1** Локальный CPU/offline модуль; stdlib lexical core|**SCOPED PASS**|Историческая offline CLI поставка; не переносится на исследовательские модели автоматически.<br>[v5_control](model-session-v5-control-ci.json), [CI47491083237](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47491083237) / `9aee30fda4`|
|**ТЗ2** spans/ai_share/meta, inclusive Unicode offsets, допустимые типы|**SCOPED PASS**|Контракт runtime и authored regressions; type schema не означает type accuracy.<br>[v5_control](model-session-v5-control-ci.json), [CI47491083237](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47491083237) / `9aee30fda4`; [data](../../data/frozen_manifest.json)|
|**ТЗ3** Пять честных per-token признаков и meaning tests|**SCOPED PASS**|Три transformer-derived + два lexical канала; не доказан отдельный causal gain каждого.<br>[v5_repair](model-session-v5-part4-ci.json), [CI47489396680](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47489396680) / `40cf4484ac`; [phaseS](v6-parallel-evidence/v6-front-study.json), [CI47513062018](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47513062018) / `6291d025bf`|
|**ТЗ4** Доля участия ИИ [0;1], калибровка шагом .25 · [#15](https://github.com/Igorr112323/Smarty_Chumkov/issues/15) tracker:closed|**CLOSED SCOPED**|Принятое #15: synthetic source-mixture estimator, не детектор реального авторства; model-specific вариант не поставлен.<br>[gate31](gate-31-01-status.md)|
|**ТЗ5** P/R/F1/FPR на раздельных уровнях; IoU≥.5|**IMPLEMENTED / SCOPED**|Span TN/FPR=null; token/pair-existence/finite-candidate denominators отдельны; метод не доказывает качество.<br>[final_val](v6-final-evidence/val.json), [CI47663928832](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47663928832) / `e49ccc244a`; [final_stack](v6-final-evidence/stack.json), [CI47656167404](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47656167404) / `72fc14b483`|
|**ТЗ6** Span F1≥.50 и tokenFPR≤.40 на финальном тесте|**FAIL / NOT ACCEPTED**|Финальный reused VAL V6 не прошёл обе point цели; held этой кампании не измерен. Pair F1 не заменяет span F1.<br>[final_val](v6-final-evidence/val.json), [CI47663928832](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47663928832) / `e49ccc244a`|
|**ТЗ7** Скорость 1k/50k/2M и отдельный cold50k|**FAIL**|Все исходные и дополнительные gates сохранены; известны warm1k/cold50k FAIL. V6/современным моделям timing старого bundle не присвоен.<br>[v5_repair](model-session-v5-part4-ci.json), [CI47489396680](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47489396680) / `40cf4484ac`|
|**ТЗ8** CLI, HTTP, локальный веб|**PARTIAL**|CLI и API имеют scoped evidence; исходный browser CSP harness failure не закрыт diagnostic green.<br>[v5_control](model-session-v5-control-ci.json), [CI47491083237](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47491083237) / `9aee30fda4`; [browser](../../data/v6_authored_browser_incident.json)|
|**ТЗ9** Малый детерминированный source ZIP; отдельные веса и Windows EXE · [#25](https://github.com/Igorr112323/Smarty_Chumkov/issues/25) tracker:open|**PARTIAL / AWAITS PERMISSIONS**|Исторический ZIP/CLI подтверждены; #25 ждёт permissions,403 не повторяется; совокупная release acceptance не пройдена.<br>[v5_control](model-session-v5-control-ci.json), [CI47491083237](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47491083237) / `9aee30fda4`; [release](../releases/windows-publication-readiness.md)|
|**Э1** Материалы этапа1/НТО, методика и 50+ измеренных конфигураций|**REPORTING CI**|Сводный каталог scoped по протоколам, без подсчёта exact refits как новых опытов. Не удостоверяет антиплагиат ≥80%.<br>[phaseS](v6-parallel-evidence/v6-front-study.json), [CI47513062018](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47513062018) / `6291d025bf`; [curriculum](v6-next-evidence/v6-next-experiment.json), [CI47521087736](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47521087736) / `a838d57ed9`; [oof](v6-oof-evidence/v6-oof-selection.json), [CI47531723018](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47531723018) / `544bb929e0`; [contract](v6-contract40-evidence/completed-selection.json), [CI47558515498](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47558515498) / `e80373c668`; [qc](v6-qc-evidence/ordinary-completed-selection.json), [CI47638961113](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47638961113) / `e274889dda`; [final_silver](v6-final-evidence/silver.json), [CI47654004154](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47654004154) / `ae59756758`; [final_stack](v6-final-evidence/stack.json), [CI47656167404](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47656167404) / `72fc14b483`|
|**Э2** Современные русские encoders2025–2026, max2–3; +.005 OOF|**COMPLETED LIMITED TRACK / NO INCLUSION**|Ровно два зафиксированных кандидата имеют terminal measured/infeasible исходы. Technical infeasible не называется отрицательным F1; нет третьего кандидата/VAL rescue/product promotion.<br>[modern](stage1-evidence/modern-encoder.json), [CI47671179178](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47671179178) / `3f5bba46fa`|
|**Э3** Реальный budget530MB int8 inference weights|**ACTUAL WEIGHTS CHECKED / SCOPED**|Фактические combined inference weights: deepvk/RuModernBERT-base: 392988121 B; deepvk/RuModernBERT-small: 220209137 B. Strict offline reload и float embeddings/norms раскрыты в §7/preflight. Byte budget <530000000 B не означает прохождение качества, tokenFPR, RAM/speed или договорного ориентира.<br>[modern](stage1-evidence/modern-encoder.json), [CI47671179178](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47671179178) / `3f5bba46fa`|
|**M1** Span F1≥.55 · [#8](https://github.com/Igorr112323/Smarty_Chumkov/issues/8) tracker:open|**FAIL / HELD NOT MEASURED**|V6 final VAL ниже цели; independent held acceptance отсутствует.<br>[final_val](v6-final-evidence/val.json), [CI47663928832](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47663928832) / `e49ccc244a`|
|**M2** Token F1≥.58 · [#9](https://github.com/Igorr112323/Smarty_Chumkov/issues/9) tracker:open|**NOT ACCEPTED**|Исторические VAL PASS не закрывают held и не переносятся на V6.<br>[v5_control](model-session-v5-control-ci.json), [CI47491083237](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47491083237) / `9aee30fda4`; [final_val](v6-final-evidence/val.json), [CI47663928832](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47663928832) / `e49ccc244a`|
|**M3** Pair-existence F1≥.65 · [#10](https://github.com/Igorr112323/Smarty_Chumkov/issues/10) tracker:open|**NOT ACCEPTED**|Используется pair-existence, не legacy pair; held acceptance отсутствует.<br>[v5_control](model-session-v5-control-ci.json), [CI47491083237](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47491083237) / `9aee30fda4`; [final_val](v6-final-evidence/val.json), [CI47663928832](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47663928832) / `e49ccc244a`|
|**M4** Token FPR≤.35 · [#11](https://github.com/Igorr112323/Smarty_Chumkov/issues/11) tracker:open|**FAIL / HELD NOT MEASURED**|Новый final VAL V6 выше лимита; прежние scoped VAL points отдельно.<br>[final_val](v6-final-evidence/val.json), [CI47663928832](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47663928832) / `e49ccc244a`; [v5_control](model-session-v5-control-ci.json), [CI47491083237](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47491083237) / `9aee30fda4`|
|**M5** Pair-existence FPR≤.30 · [#12](https://github.com/Igorr112323/Smarty_Chumkov/issues/12) tracker:open|**NOT ACCEPTED**|Не закрывается низким finite-candidate FPR или старым lexical point.<br>[final_val](v6-final-evidence/val.json), [CI47663928832](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47663928832) / `e49ccc244a`; [v5_control](model-session-v5-control-ci.json), [CI47491083237](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47491083237) / `9aee30fda4`|
|**M6** Finite fragment-candidate FPR≤.20 · [#13](https://github.com/Igorr112323/Smarty_Chumkov/issues/13) tracker:open|**SCOPED DEVELOPMENT**|Конечный audit-candidates-v1 universe; не span FPR и не held acceptance.<br>[final_val](v6-final-evidence/val.json), [CI47663928832](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47663928832) / `e49ccc244a`; [v5_control](model-session-v5-control-ci.json), [CI47491083237](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47491083237) / `9aee30fda4`|
|**M7** Authored semantic32/32 · [#14](https://github.com/Igorr112323/Smarty_Chumkov/issues/14) tracker:open|**SCOPED PASS**|Исторический frozen control; не human corpus quality и не повторён для V6/нового encoder.<br>[v5_control](model-session-v5-control-ci.json), [CI47491083237](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47491083237) / `9aee30fda4`|
|**M8** AI-share max/LOO error≤.15/.15 · [#15](https://github.com/Igorr112323/Smarty_Chumkov/issues/15) tracker:closed|**CLOSED SCOPED**|Принятое закрытие #15 сохраняется; только обозначенный synthetic mixture scope.<br>[gate31](gate-31-01-status.md)|
|**M9** Пять per-token features + meaning tests · [#16](https://github.com/Igorr112323/Smarty_Chumkov/issues/16) tracker:open|**SCOPED PASS**|Смысл и equality подтверждены для указанного extractor/bundle, не будущих weights.<br>[v5_repair](model-session-v5-part4-ci.json), [CI47489396680](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47489396680) / `40cf4484ac`; [phaseS](v6-parallel-evidence/v6-front-study.json), [CI47513062018](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47513062018) / `6291d025bf`|
|**M10** Warm1k≤.025с (дополнительно≤.03с) · [#17](https://github.com/Igorr112323/Smarty_Chumkov/issues/17) tracker:open|**FAIL**|Worst-sample model timing остаётся красным; init-only не оправдывает warm failure.<br>[v5_repair](model-session-v5-part4-ci.json), [CI47489396680](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47489396680) / `40cf4484ac`|
|**M11** Warm50k≤.8с (дополнительно≤1с); cold50k≤1с отдельно · [#18](https://github.com/Igorr112323/Smarty_Chumkov/issues/18) tracker:open|**PARTIAL / COLD FAIL**|Старые warm PASS не закрывают cold; никакого переноса загрузки за timer.<br>[v5_repair](model-session-v5-part4-ci.json), [CI47489396680](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47489396680) / `40cf4484ac`|
|**M12** Все 2M сценарии≤45с (дополнительно≤60с) · [#19](https://github.com/Igorr112323/Smarty_Chumkov/issues/19) tracker:open|**SCOPED PASS / NOT REQUALIFIED**|Повторяющийся fixture; не worst-case bound для любого текста и не timing нового stack.<br>[v5_repair](model-session-v5-part4-ci.json), [CI47489396680](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47489396680) / `40cf4484ac`|
|**M13** Document/answer 2M boundary, +1→4xx · [#20](https://github.com/Igorr112323/Smarty_Chumkov/issues/20) tracker:open|**SCOPED PASS**|Механические API regressions указанного runtime; не новое испытание текущего HEAD.<br>[gate31](gate-31-01-status.md)|
|**M14** Wrong-type/malformed HTTP→controlled4xx · [#21](https://github.com/Igorr112323/Smarty_Chumkov/issues/21) tracker:open|**SCOPED PASS**|Исторические регрессии; сетевой bind/CSP и совместная приёмка остаются отдельными.<br>[gate31](gate-31-01-status.md)|
|**M15** Монотонная confidence, без legacy threshold .98 · [#22](https://github.com/Igorr112323/Smarty_Chumkov/issues/22) tracker:open|**SCOPED PASS**|Matching runtime calibration; не ECE/held coverage/AI-authorship guarantee.<br>[gate31](gate-31-01-status.md)|
|**M16** ZIP≤600000B, deterministic SHA/pin и retrain chain · [#23](https://github.com/Igorr112323/Smarty_Chumkov/issues/23) tracker:open|**PARTIAL**|Исторический ZIP/offline delivery PASS; новые research fits не поставлены.<br>[v5_control](model-session-v5-control-ci.json), [CI47491083237](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47491083237) / `9aee30fda4`|
|**M17** Head и clean/offline model CLI в поставке · [#24](https://github.com/Igorr112323/Smarty_Chumkov/issues/24) tracker:open|**SCOPED PASS**|Указанный historical head/bundle, не V6/новые encoders; общий quality gate не закрыт.<br>[v5_control](model-session-v5-control-ci.json), [CI47491083237](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47491083237) / `9aee30fda4`|
|**M18** Windows EXE≤9000000B, deterministic smoke, публикация · [#25](https://github.com/Igorr112323/Smarty_Chumkov/issues/25) tracker:open|**ЖДЁТ PERMISSIONS**|Сборка lexical preview ранее подтверждена;403 hold, публикация/ретрай не выполнялись.<br>[release](../releases/windows-publication-readiness.md)|
|**M19** Strict QC и disjoint frozen data · [#26](https://github.com/Igorr112323/Smarty_Chumkov/issues/26) tracker:closed|**CLOSED STRUCTURAL**|Принятое #26 сохраняется. Не тотальная human semantic verification и не отсутствие всей pretraining exposure.<br>[data](../../data/frozen_manifest.json); [qc](v6-qc-evidence/ordinary-completed-selection.json), [CI47638961113](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47638961113) / `e274889dda`|
|**M20** README/STATUS/compliance: каждый quantitative claim из CI · [#27](https://github.com/Igorr112323/Smarty_Chumkov/issues/27) tracker:open|**CI-GENERATED SNAPSHOT**|Генератор сводит scoped evidence и явно оставляет незакрытое; не удостоверяет автоматически все исторические docs.<br>[curve](stage1-evidence/tradeoff.json), [CI47667187734](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47667187734) / `5d10226f31`; [final_val](v6-final-evidence/val.json), [CI47663928832](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47663928832) / `e49ccc244a`; [v5_control](model-session-v5-control-ci.json), [CI47491083237](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47491083237) / `9aee30fda4`|
|**D1** Детектор не пропускает очевидную ложь · [#28](https://github.com/Igorr112323/Smarty_Chumkov/issues/28) tracker:open|**PARTIAL**|Исторический authored semantic PASS не доказывает corpus качество; V6 отрицателен.<br>[v5_control](model-session-v5-control-ci.json), [CI47491083237](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47491083237) / `9aee30fda4`; [final_val](v6-final-evidence/val.json), [CI47663928832](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47663928832) / `e49ccc244a`|
|**D2** span.text/inclusive bounds · [#29](https://github.com/Igorr112323/Smarty_Chumkov/issues/29) tracker:open|**CLOSED STRUCTURAL / LIMITED**|QC принят; исторические unresolved source strings не объявляются исправленными догадкой.<br>[data](../../data/frozen_manifest.json); [qc](v6-qc-evidence/ordinary-completed-selection.json), [CI47638961113](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47638961113) / `e274889dda`|
|**D3** TRAIN/held leakage · [#30](https://github.com/Igorr112323/Smarty_Chumkov/issues/30) tracker:open|**SCOPED ISOLATION**|Известные источники/parents/donors исключены; incomplete lineage удалена, upstream exposure неизвестна.<br>[contract](v6-contract40-evidence/completed-selection.json), [CI47558515498](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47558515498) / `e80373c668`; [final_silver](v6-final-evidence/silver.json), [CI47654004154](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47654004154) / `ae59756758`|
|**D4** doc_overlap/uncertainty semantics · [#31](https://github.com/Igorr112323/Smarty_Chumkov/issues/31) tracker:open|**SCOPED PASS**|Meaning fixtures/parity, а не доказанный downstream feature gain.<br>[phaseS](v6-parallel-evidence/v6-front-study.json), [CI47513062018](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47513062018) / `6291d025bf`; [v5_repair](model-session-v5-part4-ci.json), [CI47489396680](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47489396680) / `40cf4484ac`|
|**D5** Model head/CLI availability · [#32](https://github.com/Igorr112323/Smarty_Chumkov/issues/32) tracker:open|**SCOPED PASS**|См. M17; research model не подменяет поставленный bundle.<br>[v5_control](model-session-v5-control-ci.json), [CI47491083237](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47491083237) / `9aee30fda4`|
|**D6** Legacy confidence floor · [#33](https://github.com/Igorr112323/Smarty_Chumkov/issues/33) tracker:open|**SCOPED PASS**|См. M15; risk и confidence различаются.<br>[gate31](gate-31-01-status.md)|
|**D7** Batching/tokenization reuse · [#34](https://github.com/Igorr112323/Smarty_Chumkov/issues/34) tracker:open|**IMPLEMENTED / SPEED FAIL**|Exact batching/request-local reuse проверены; скорость всё равно FAIL.<br>[v5_repair](model-session-v5-part4-ci.json), [CI47489396680](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47489396680) / `40cf4484ac`|
|**D8** HTTP limits/type/bind · [#35](https://github.com/Igorr112323/Smarty_Chumkov/issues/35) tracker:open|**PARTIAL**|API scoped regressions есть; общий browser harness defect открыт.<br>[gate31](gate-31-01-status.md); [browser](../../data/v6_authored_browser_incident.json)|
|**D9** Offline/safe weights loader · [#36](https://github.com/Igorr112323/Smarty_Chumkov/issues/36) tracker:open|**SCOPED PASS**|Network-denied CLI; для нового encoder отдельный int8/offline preflight.<br>[v5_control](model-session-v5-control-ci.json), [CI47491083237](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47491083237) / `9aee30fda4`; [modern](stage1-evidence/modern-encoder.json), [CI47671179178](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47671179178) / `3f5bba46fa`|
|**D10** Package pin/retrain chain · [#37](https://github.com/Igorr112323/Smarty_Chumkov/issues/37) tracker:open|**PARTIAL**|Historical package SHA существует; текущая research цепочка не продвинута.<br>[v5_control](model-session-v5-control-ci.json), [CI47491083237](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47491083237) / `9aee30fda4`|
|**D11** Устаревшие README/STATUS/compliance · [#38](https://github.com/Igorr112323/Smarty_Chumkov/issues/38) tracker:open|**CI-GENERATED SNAPSHOT**|Старый held/pair-based partial claim не используется как современная приёмка.<br>[final_val](v6-final-evidence/val.json), [CI47663928832](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47663928832) / `e49ccc244a`; [curve](stage1-evidence/tradeoff.json), [CI47667187734](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47667187734) / `5d10226f31`|
|**D12** Threshold sweep/clean pytest collection · [#39](https://github.com/Igorr112323/Smarty_Chumkov/issues/39) tracker:open|**SCOPED / NOT GLOBAL PASS**|Free selector исправлен; mechanical passes не стирают browser failure и FAIL качества.<br>[contract](v6-contract40-evidence/completed-selection.json), [CI47558515498](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47558515498) / `e80373c668`; [browser](../../data/v6_authored_browser_incident.json)|
|**I1** Frozen evaluator/protocol · [#40](https://github.com/Igorr112323/Smarty_Chumkov/issues/40) tracker:open|**IMPLEMENTED**|Evaluator1.0.0 и исходные gates сохранены.<br>[final_val](v6-final-evidence/val.json), [CI47663928832](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47663928832) / `e49ccc244a`|
|**I2** clean/full Python3.10/3.11 CI · [#41](https://github.com/Igorr112323/Smarty_Chumkov/issues/41) tracker:open|**SCOPED**|Старые mechanical receipts; новый общий PR green не заявляется.<br>[contract](v6-contract40-evidence/completed-selection.json), [CI47558515498](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47558515498) / `e80373c668`; [browser](../../data/v6_authored_browser_incident.json)|
|**I3** 32 semantic fixtures · [#42](https://github.com/Igorr112323/Smarty_Chumkov/issues/42) tracker:open|**SCOPED PASS**|Отдельный historical frozen control, не quality corpus.<br>[v5_control](model-session-v5-control-ci.json), [CI47491083237](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47491083237) / `9aee30fda4`|
|**I4** TRAIN/VAL и отдельный protected acceptance · [#43](https://github.com/Igorr112323/Smarty_Chumkov/issues/43) tracker:open|**IMPLEMENTED / HELD CLOSED**|Held запускается только по новой явной команде пользователя, не этим отчётом.<br>[final_val](v6-final-evidence/val.json), [CI47663928832](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47663928832) / `e49ccc244a`|
|**I5** End-to-end benchmark scenarios · [#44](https://github.com/Igorr112323/Smarty_Chumkov/issues/44) tracker:open|**IMPLEMENTED / FAIL OPEN**|Методика и samples сохранены, численные gates не ослаблены.<br>[v5_repair](model-session-v5-part4-ci.json), [CI47489396680](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47489396680) / `40cf4484ac`|
|**I6** Детерминированный ZIP и SHA · [#45](https://github.com/Igorr112323/Smarty_Chumkov/issues/45) tracker:open|**SCOPED PASS**|Не тот же объект, что model weights или полный Release.<br>[v5_control](model-session-v5-control-ci.json), [CI47491083237](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47491083237) / `9aee30fda4`|
|**I7** Windows offline build/smoke · [#46](https://github.com/Igorr112323/Smarty_Chumkov/issues/46) tracker:open|**PARTIAL / AWAITS PERMISSIONS**|Сборка не означает разрешения публикации.<br>[release](../releases/windows-publication-readiness.md)|
|**I8** Actions-only dashboard/STATUS · [#47](https://github.com/Igorr112323/Smarty_Chumkov/issues/47) tracker:open|**PARTIAL**|Данный отчётный snapshot генерируется CI; Pages/default-branch deployment не выполняется.<br>[curve](stage1-evidence/tradeoff.json), [CI47667187734](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47667187734) / `5d10226f31`; [final_val](v6-final-evidence/val.json), [CI47663928832](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47663928832) / `e49ccc244a`|
|**I9** Projects workflow · [#48](https://github.com/Igorr112323/Smarty_Chumkov/issues/48) tracker:open|**NOT VERIFIED**|Отчётная матрица не заменяет актуальный аудит Projects board; изменение board не выполнялось.<br>[gate31](gate-31-01-status.md)|
|**I10** Версионированный полный Release/SHA256SUMS · [#49](https://github.com/Igorr112323/Smarty_Chumkov/issues/49) tracker:open|**BLOCKED / NOT PUBLISHED**|#25 permissions и совокупные gates остаются блокерами; tag/assets не изменяются.<br>[release](../releases/windows-publication-readiness.md); [v5_control](model-session-v5-control-ci.json), [CI47491083237](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47491083237) / `9aee30fda4`|

Закрытые scoped #15/#26 не переоткрываются. Численное прохождение на development
не закрывает protected acceptance. Статус issue OPEN/CLOSED — организационный
факт, не автоматическая интерпретация quality gate; здесь указаны оба scope.
Отсутствие данных отображается как отсутствие подтверждения, не нулевые ошибки.

## 10. Выводы и готовые формулировки для НТО

1. Создан и исследован локальный interval detector с проверяемыми признаками,
   исходными координатами и раздельными уровнями метрик. Реализованы механизмы
   воспроизводимости, source isolation, independent refits и honest reporting.
2. Финальный V6 не достиг совместной цели. Это завершённый отрицательный
   исследовательский результат; сохранены CI, counts, CIs, решения и инциденты.
   Не получено основания для новой product/held декларации.
3. OOF trade-off количественно показывает observed стоимость снижения tokenFPR.
   Development frontier и disjoint-policy transfer имеют разные границы вывода;
   ни один из них не заменяет независимую окончательную оценку.
4. Большинство рассмотренных вмешательств не дали достаточного измеренного
   выигрыша; это не теорема о невозможности улучшения. Современный трек
   ограничен заранее, его отрицательная/неосуществимая развязка также результат.
5. Held остаётся закрыт. Любое финальное held-измерение требует отдельной явной
   команды пользователя и отдельного frozen protocol; этот отчёт не выдаёт
   разрешение и не обещает качество будущего этапа2.
6. Незакрытые speed/browser/publication требования отражены без переименования
   FAIL в PASS. Научная добросовестность отчёта не равна готовности продукта.

**Оригинальность текста:** изложение подготовлено как самостоятельный
технический материал с первичными ссылками. Проверка системой антиплагиата не
выполнена; норматив ≥80% не удостоверяется. Перед официальной сдачей остаются
только организационная редактура по форме НТО/титульный лист/подписи/проверка
оригинальности и отдельно отмеченные невыполненные требования, а не переписывание
методики или скрытие отрицательных результатов.

## 11. Первичные материалы и воспроизводимость

- [phaseS](v6-parallel-evidence/v6-front-study.json), [CI47513062018](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47513062018) / `6291d025bf`; SHA256 `a2bf5831e5a117ad5220bc49b9c40f6f91d2244fc1845c3aa6433cc940fcb67d`
- [noise](v6-next-evidence/v6-next-noise.json), [CI47518532150](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47518532150) / `424a6a6647`; SHA256 `a5358a572731233d5059822c7f0cba36ee26e33b21184f918003ab54fbbe0051`
- [curriculum](v6-next-evidence/v6-next-experiment.json), [CI47521087736](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47521087736) / `a838d57ed9`; SHA256 `86403995c7e49444db5890f1913059cd1e4af91fb160b50b9cc9e3a1ec14bff2`
- [oof](v6-oof-evidence/v6-oof-selection.json), [CI47531723018](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47531723018) / `544bb929e0`; SHA256 `ff8ea766e0beff1f67ef83a4213581ef04c80431305268a9c9c99fcc8a4c1b23`
- [contract](v6-contract40-evidence/completed-selection.json), [CI47558515498](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47558515498) / `e80373c668`; SHA256 `9697b465de7f3f41dd6b9cb8eb05b3f55e5f5757d415c97682f433c36f3f6ccb`
- [qc](v6-qc-evidence/ordinary-completed-selection.json), [CI47638961113](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47638961113) / `e274889dda`; SHA256 `44440b727529f483eab042b7aa3748da6df51013c4b42d8ba03afbbe09aef653`
- [final_silver](v6-final-evidence/silver.json), [CI47654004154](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47654004154) / `ae59756758`; SHA256 `def52047cf0e65b6e80949f3fba10b42bba120d750a9f70ec9aa09a92d3d5f72`
- [final_stack](v6-final-evidence/stack.json), [CI47656167404](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47656167404) / `72fc14b483`; SHA256 `288728dc104cf6576abcce5dd5b20866892c9501e72f939a2a5348422b3e7081`
- [final_freeze](v6-final-evidence/freeze.json), [CI47663197437](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47663197437) / `263f95bdb2`; SHA256 `ccef1de43b9e7d49e938f680276c86772687454cbae469677f01b2cbc173c078`
- [final_val](v6-final-evidence/val.json), [CI47663928832](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47663928832) / `e49ccc244a`; SHA256 `3b5766ea4f8871ad27f7c7e4d593df7d62f0ca379ce206e242338438c65f72e3`
- [adapter](negative-results-evidence/adapter-training.json), [CI47251252079](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47251252079) / `c4ef7881a2`; SHA256 `40ab98a49b1bfc29ac6fb67fdf8904e8fbf7b18cbce585b850186b26de8cf537`
- [encoder177](negative-results-evidence/encoder-comparison.json), [CI47352197219](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47352197219) / `be374e46bf`; SHA256 `87e8378df96fe5b6fcaedbc5b53eb46eedeb3f3c306f3d340f70804a9b3c270e`
- [paired](negative-results-evidence/paired-training.json), [CI47485728162](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47485728162) / `57f6f8b92f`; SHA256 `5bbe5e05592359d6db63110900a4edea0b8f90965cfbeaf982a682ca62cce2c1`
- [v5_control](model-session-v5-control-ci.json), [CI47491083237](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47491083237) / `9aee30fda4`; SHA256 `be5b45d59397403e207f78fc4870557c3caec51afc5d1545318a92b2ce5aee2a`
- [v5_repair](model-session-v5-part4-ci.json), [CI47489396680](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47489396680) / `40cf4484ac`; SHA256 `0ee5572e97a58163547825dc84aa779a5dd808709c5ddf933d6bd9c68b4838ac`
- [data](../../data/frozen_manifest.json); SHA256 `902f690f40c0a6ba8f30d935b30efddd682617fd66c20c85afab772c4edc2dcb`
- [gate31](gate-31-01-status.md); SHA256 `97a7abeb0c459a26bb8513a9d6c5fbbd441b211f53eba1fe9fa054530a19e304`
- [browser](../../data/v6_authored_browser_incident.json); SHA256 `956b3365fc3d30de3c05ccf40a533a07a2eacb29a096777f15bc989c094a1b10`
- [release](../releases/windows-publication-readiness.md); SHA256 `871193214947554ca0d48c9e489c60c14b84f9733ca32da974a6546e80eee377`
- [curve](stage1-evidence/tradeoff.json), [CI47667187734](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47667187734) / `5d10226f31`; SHA256 `b05ea6a53e1e247b9dac520a4da4c56d93ecdd1048b85a2867a738dae8e406d5`
- [modern](stage1-evidence/modern-encoder.json), [CI47671179178](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47671179178) / `3f5bba46fa`; SHA256 `6978a153905d91a31fde123c70716fcc042f43f386533333baa31687e203985a`
- [modern_preflight](stage1-evidence/modern-preflight.json), [CI47670742618](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47670742618) / `7dfce40ca8`; SHA256 `19b9b24ddd485d4bb38664c3b49a3b18cc931db2ba733b5c7110cd17d1fa64de`
- [modern_fixtures](stage1-evidence/modern-fixtures.json), [CI47670532191](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47670532191) / `1fe58bf1a4`; SHA256 `8b195ef7c66716a636c27b079ed252be12224b76ac90cc263739a75ce657e4c4`
- [modern_fixture_incident](stage1-evidence/modern-authored-failure-diagnostic.json), [CI47670364522](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47670364522) / `78e1b11688`; SHA256 `eb42fb67e138c14c10f2f600335990ac591a8eb663556d81cf2598bbff71184a`
- [registration_scope](../../data/stage1_registration_PR_scope_audit.json); SHA256 `4af769880a39b4638c65f54a0283d6b9de734ba10f2bbf382609392815914842`

Сводный отчёт заменяет разрозненные материалы как текущую точку входа; сами
исторические документы сохранены для аудита: [stage1-materials](stage1-materials.md),
[negative-results](negative-results.md), [закрытый V6](v6-final-campaign.md).
Повторять закрытые numerical stages для сборки отчёта не требуется и запрещено.

Регистрационные push-workflows имели pre-armed cancellation guards для
автоматических legacy PR jobs. [Scoped metadata audit](../../data/stage1_registration_PR_scope_audit.json)
содержит полные jobs/steps только для сохранённых created windows; это **не**
сертификат отсутствия экспозиции за всю историю. Cancellation сама по себе не
доказывает, что source/data не были прочитаны. Выходы таких PR не использованы
как научные доказательства; ранее зарегистрированные экспозиции/сбои сохранены
в закрытом V6 отчёте и его receipts. Технический отчёт не «очищает» историю.
