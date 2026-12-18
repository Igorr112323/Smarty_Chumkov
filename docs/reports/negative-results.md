# НТО · Отрицательные результаты архитектурных, признаковых и датасетных абляций

**P54 — факт-карта: v1 и v2 проверены, угол закрыт.** V2 span F1 0,074713 < 0,369; итерация 2 на тех же TRAIN фолдах не слепая, возможна оптимистичность. [Результат](p54-factmap-v2-results.md). Гибрид правил и статистики не исследовался.


**P53 — угол правил факт-карт проверен:** внешний OOF на TRAIN, не слепой; token F1 0,014077, answer F1 0,343434, span F1 0,000000. Ни один F1 не достиг 0,50, span также ниже 0,372; [матрицы и ограничения](p52-factmap-results.md). Это результат конкретных эвристик, а не опровержение всех семантических методов.


**P50 — external HELD measurement: not executed (blockers + receipts p42–p49).** Этап закрыт с раскрытием; историческое потенциальное раскрытие HELD и создание сплита в середине разработки исключают заявление независимости. [Технический статус](held-external-measurement.md), [P48](p48-final.md).


**Актуализация P28:** задачи 1–4 закрыты отчётами по сверке заказчика; задача 5 закрыта с исключениями P28-CLOSE. [Чек-лист](tz-checklist.md), [P28](p28-laboratory.md). Метрические волны закрыты, VAL/held не открывать; формулировку применять с документированными исключениями P28-CLOSE.

> **Актуальное продолжение V6:** [обычные TRAIN/QC files и точный replay](v6-qc-plaintext.md).
> Шифрованный транспорт отменён куратором; прежние storage-ограничения ниже исторические.
> QC **47638961113 SUCCESS**: isolated1300 training ΔF1=0 [0;0]; separate
> retained-prediction gold-reference ΔF1−.004545 [−.014286;0]. [All QC results](v6-qc-evidence/ordinary-completed-selection-results.md).
> Silver/stacking gains ещё не измерены; coverage **42 исторических / 18 mapped /
> 24 unmeasured** и donor-lineage ограничения сохраняются. [Автоматический legacy PR
> scope-инцидент](../../data/v6_automatic_legacy_PR_scope_incident.json) раскрыт отдельно;
> его outputs не являются новыми campaign evidence.

**Статус:** воспроизводимый материал главы этапа1; измеренные CI-результаты,
не отчёт о прохождении всех продуктовых требований. Held не открыт, product
model не заменён, PR50 остаётся draft. «Отрицательный» здесь означает
**не получен требуемый измеренный прирост / не принят candidate**, а не
статистически доказанную бесполезность архитектуры или качество≤некоторого потолка.

## Основной стандарт метрик: TRAIN-only selection, не максимум на VAL

Для новых исследований primary evidence — honest outer TRAIN OOF, пороги из
внутреннего TRAIN CV, затем только заранее frozen финальная VAL confirmation.
**Все исторические VAL-selected points ниже — `selection-inflated`**, включая
контроль.436975и старый RuFacts.444444. Старые CI условны и не корректируют
adaptive selection; этот ярлык не означает, что величина inflation измерена.
[Новая отдельная регистрация contract40](../v6-contract40-plan.md) и
[историческая таблица/статус](v6-contract40.md) не переоткрывают closed studies.

## Краткое резюме

1. Старые pooled-MLP adapter и замена на177Mencoder не улучшили соответствующие
   контроли. Они **не дообучали базовый encoder**; их нельзя выдавать за
   исчерпывающую проверку cross-encoder fine-tuning.
2. Отдельный настоящий joint document–candidate verifier **реально дообучил**
   последний BERT block+CLS,767 497параметров. Loss снизился, independent refit
   побитово воспроизвёл tensors, но лучший активный blend получил F1.420168
   против.436975. Дешёвым или автоматически полезным он не оказался.
3. Устранён реальный selector-floor bug; переоценены все12recoverable clean-lineage
   head rows/45blend cells. Выигрыша над retained learned ensemble не получено.
  106unique selective policies также не восстановили ни одного наблюдаемого FN.
4. Phase S проверила13arms, **из них2controls и11новых вмешательств**:6000synthetic,
   TRAIN-only OOF mining,4lexical families+union,3RuFacts weights,combined.
   Все11F1точек ниже контроля, но **0/11потерь значимы после Holm11**. Старую
   формулу «13/13методов доказанно ухудшают» использовать нельзя.
5. Noise-first CI: контроль SpanF1 **.436975 [95%CI .317757;.548394]**, tokenFPR
   **.298403 [.220394;.384908]**. Выборка150пар/49gold spans не даёт автоматически
   мощности на+.005. Неотвержение нуля — не эквивалентность и не «шум доказал,
   что вреда нет». Продукт не меняется по неулучшившемуся point.
6. Отдельный завершённый **V6-C/T CI47521087736** проверил10arms с independent
   refits и настоящим silver→gold-only продолжением. **RuFacts→gold дал F1.444444,
   Δ+.007470**, прошёл practical+.005 и сохранён как research candidate;
   paired95%CIΔ[−.105232;+.122803], Holm15p=1. Остальные новые arms не прошли
   inclusion, но «всё доказанно бесполезно» также неверно. Четыре отдельные
   scorer/head модели реально обучены; важный0VALcontradiction-route limit
   опубликован, не скрыт за overall point (раздел8).

## 1. Общий протокол и границы сопоставимости

### Что именно измеряется

Общая development reference — approved VAL150,46пар с49gold spans и104clean
pairs; repeatedly reused, **не независимая held-out выборка**. Protocol1.0.0:
inclusive Unicode code-point coordinates, IoU≥.5, predicted-order greedy
one-to-one match к max-IoU gold с прежним tie-break. Общий SpanF1 не требует
совпадения type. Семиклассовые FN/FP tables и новые typed diagnostics не меняют
этого evaluator. При span-level отсутствует конечный universe отрицательных
интервалов: **TN/FPR=null**, не0. Token universe — прежний `\S+` и неизменённое
endpoint-coverage rule; его ограничения не исправлялись ради метрик.

Публикуются span/token/pair-existence/fixed-fragment-candidate matrices,
не только выбранный F1. Candidate-level TN нельзя переносить в span-level.
Full raw counts и denominators — [каталог evidence](#9-raw-evidence-и-воспроизводимость).
Исторические разные decoder/label/policy версии сохраняют свою CI identity:
сравниваются matched controls, а не случайные лучшие строки разных протоколов.

Fit только на approved TRAIN, selection на VAL и явно объявленных dev-контролях
в соответствующем историческом протоколе. Новая free-selector методика исключает
старый F1/dev floor. Участие dev в старом критерии не скрывается задним числом.
Same-run экспорт/stdlib parity и fresh independent-process refit проверяют
воспроизводимость, **не** переносимость/обобщение. CI `all_pass=true` может
значить «эксперимент исполнен», хотя quality/speed/integration PASS=false.

### Признаки и компоненты не смешиваются в одно слово «нейросеть»

Основная pipeline: input-only candidate generation →57lexical features →fresh
lexical ranker иpair-existence gate →true-five-channel quality head →document
precision evidence →structured decoder с VAL cuts. В retained blend90%веса
имеет lexical score и10%head, поэтому отсутствие downstream gain у head не
равно отсутствию любых полезных transformer representations.

Пять token channels=`doc_attention_share`,`attention_entropy`,`cos_proximity`,
`doc_overlap`,`uncertainty`. **Первые три — transformer-derived, последние два
— lexical per-token**, не ещё два нейронных слоя. Overlap — поддержка своего
слова, не substring/number-missing proxy; uncertainty — маркеры неопределённости
на конкретных cue tokens, не константа всего candidate. Attention share/entropy
и cosine — evidence proxies, не вероятности истинности/доказательства entailment.
Все answer windows сохраняются; learned head получает mean/max/min/std каждого
канала плюс lexical features/risk, а не один признак «ответ целиком».

Четыре feature-meaning CI tests и reference/optimized equality проверяют эти
определения на authored fixtures/полном VAL без смены labels. Их PASS —
инженерная проверка, **не** независимая точность детектора. В новых per-type
models части feature vectors расходятся по своему schema, а5cached channels
остаются теми же3neural+2lexical — не fabrication для auxiliary данных.

### Данные не называют более сильными, чем позволяет provenance

Approved parent:2584TRAIN, включая human-origin RusHallu/C1-derivatives,
2safe historical mFAVA rows и явные programmatic источники. C1/C1U/P1 —
механические clause/union/positive-reconciliation rules, не новая human
semantic annotation. Phase P отдельно исправила14доказанных source-exclusive
endpoints; это изменило7TRAIN+5VAL inputs' labels, **не тексты/membership**.
Post-C1U equality `span.text==slice` сама не удостоверяет исходную human boundary.
67+1unresolved supplied strings раскрыты, не «исправлены» угадыванием.

[Data inventory](data-inventory.md), [coordinate audit](v6-parallel-front.md#1-координаты-сначала-ci-audit-затем-подготовка-без-fitinference)
различают historical artifacts и CURRENT training sources. В частности,
archived512v26 spans были exclusive; **current regenerated395** — независимо
подтверждённые inclusive, двойной`−1` для них не найден. Некоторые старые
mFAVA/v19 derivatives пересекались с historical-held; они не стали допустимыми
потому, что файл содержит слово gold. Нынешние loaders проверяют opaque raw/
normalized/component/document-ID/pair-ID/known-donor fingerprints без held texts.
Отсутствующий historical donor lineage не называется paraphrase independence.

## 2. Архитектурные отрицательные результаты

### 2.1. Pooled-hidden MLP adapter: encoder оставался frozen

[Anchored fit47251252079](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47251252079)
и предыдущий interval experiment47249792458 обучали новую MLP по pooled hidden
representations frozen tiny2.8393sampled TRAIN candidates,3265positive,
positive replication3×;16hidden/ReLU/Adam,120iterations,seed0. Два fresh fits
экспортировали одинаковые learned weights; sklearn/stdlib error≤4.56e−15.
Это обучение отдельного adapter, **не** изменение BERT tensors.

| Matched decoder | β=0control F1 | Лучший β>0, F1 | Лучший общий β | Решение |
|---|---:|---:|---:|---|
| interval-evidence | .363636 | .352941 (β.1) | 0 | Не принят |
| anchored-claims | .365079 | .346154 (β.25) | 0 | Не принят |
| V5free shared decoder,original MLP | .436975 | .410256 | 0 | Не принят |
| V5free shared decoder,anchored MLP | .436975 | .400000 | 0 | Не принят |

Первые два controls ниже delivered max1.416667 **из-за смены decoder**; всю
разность нельзя приписать adapter. В V5 обе MLP сохранены как **разные** модели,
архивные score tables переоценены без нового base fit или runtime promotion.
[Raw training/cells](negative-results-evidence/adapter-training.json),
[все head/blend matrices](model-session-v5-part1-ci.json).

**Интерпретация:** корректное обучение/паритет не гарантируют релевантного
семантического сигнала. Pooled representations+overlap-derived targets могли
терять локальный контекст, но данный эксперимент не изолирует это причинно.
Из него не следует, что task fine-tuning всего encoder бесполезен.

### 2.2.177Mencoder: matched control, размер и скорость отдельно от семантики

[CI47352197219](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47352197219):
DeepPavlov/rubert-base-cased@`4036cab694767a299f2b9e6492909664d9414229`,
177 853 440parameters,12layers/12heads/768hidden. Frozen pretrained tensors,
dynamic-int8 Linear, float embeddings; fresh three HGB heads×three alphas,
original five channels, all answer windows. Bundle460 203 349bytes, не runtime RAM.

| Вариант | Span TP/FP/FN | F1 | tokenFPR | Что менялось |
|---|---|---:|---:|---|
| tiny2 delivered v3 |26/44/23|.436975|.280987| Исходная policy |
| tiny2 matched v4 |26/45/23|.433333|.280987| Тот же decoder/search, что replacement |
|177M matched v4 |26/45/23|.433333|.280987| Новый frozen encoder+fresh head |

Gain vs matched encoder control **0**, vs delivered−.003641; требовалось+.02.
Semantic32/32 у replacement не доказательство encoder gain: тот же результат
дал **tiny2 с matched decoder**. Поздняя V5free переоценка его quality-head
достигла.436975, не превзошла tiny2 и не сняла runtime/rights blockers.

Warm1k max.228178s против.069859s tiny2,50k1.031827s против.414775s,
cold50k6.370031s; исходные .025/.8gates и новые.03/1gates не закрыты.
License metadata upstream null/unresolved. Ни больший parameter count,
ни head refit, ни semantic control не разрешают promotion при этих ограничениях.
[Полный отчёт/9cells](encoder-swap-v3.md),
[raw matrices+all integration checks](negative-results-evidence/encoder-comparison.json).

### 2.3. Настоящий joint cross-encoder verifier: дообучение действительно было

[CI47485728162](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47485728162):
joint `[CLS] document [SEP] candidate [SEP]`, trainable last block+CLS,
**767 497parameters**, embeddings/первые2blocks frozen. AdamW2epochs,seed0,
blockLR2e−5/classifierLR.001,dropoutoff; не frozen-pooled MLP.

18 428selected TRAIN rows/18 496windows,14 678unambiguous encoded inputs,
6049positive;126identical-encoded-input label conflicts quarantined. Labels
из inclusive TRAIN IoU≥.5, **не независимо размеченный NLI entailment**.
TRAIN loss.520861→.468592; actual last-block hashes изменились, frozen tensors
не изменились. Второй process повторил learned tensors exactly
`5fd4fa82ac37f34881a91809228c7b7c82cb8a719ee931c541c7a6f247e5b47e`.

| Результат15blend cells | Span TP/FP/FN | F1 | tokenFPR |
|---|---|---:|---:|
| Лучший overall, α.1/β0 |26/44/23|.436975|.298403|
| Лучший **активный** verifier,α.1/β.05 |25/45/24|.420168|.316401|

Gain−.016807 вместо≥+.015. Отключённый β0 не считается удачным новым verifier.
Candidate AUC.749718/logloss.429022 не заменяют SpanF1. Current integrity code
дал warm1k.260385s/cold50k2.499701s; более ранние stat-cache timings отдельно
сохранены и не выдаются за цену every-call SHA checking.

**Интерпретация:** ни «обучение не состоялось», ни «transformer доказанно
не способен» не соответствуют evidence. Реально уменьшился TRAIN loss, но
не выполнен downstream adoption criterion. Weak overlap targets/conflicting
encoded windows/domain mismatch — правдоподобные ограничения, не доказанная
единственная причина. [Протокол/15строк](model-session-v5-part2.md),
[сырые все15matrices/curves/refit hashes](negative-results-evidence/paired-training.json).

## 3. Head registry и исправленный selector

[CI47484044178](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47484044178)
переоценил12recoverable rows:3original,3expanded-TRAIN,3replacement177M,
2разные MLP,1native lexical reference.11distinct learned models;45blend cells.
Все9forests refit с нуля и independent-process exact; MLP score archives с
раскрытой lineage. Pre-clean v15–v29 fits с неподходящими source lineage не
легитимизируются переоценкой и явно исключены, не названы «провалившими тест».

| Семейство | Лучший наблюдавшийся F1 | Span TP/FP/FN | Уточнение |
|---|---:|---|---|
| original three heads |.436975|26/44/23| Actual runtime rechecked |
| expanded-TRAIN three heads |.426230|26/47/23| Прежде.423729; selector улучшил процедуру, не превзошёл retained |
| replacement three heads |.436975|26/44/23| Archived score recheck, не новый licensed runtime |
| original/anchored MLP |.436975|26/44/23| Только β0; активные blends хуже point |
| native lexical own-cuts |**.440678**|26/43/23| Старый результат воспроизведён, не новый выигрыш |

Real floor bug исправлен: old-F1/dev-feasible bit больше не блокирует search,
несколько starts/soft penalties/full-range two-sided type cuts/coupled moves;
только конечный winner обязан tokenFPR≤.35. Bounded search, не глобальный
многомерный optimum. Removal floor не объяснил retained плато в проверенной сетке.

Отдельная correction **[47484708744](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47484708744)**
исправила lexical reference: первоначально alpha0 ошибочно использовал ensemble
cuts и дал.416667. Исправлена **только** native lexical строка;11learned workers
не повторялись. [Original summary](negative-results-evidence/head-registry-original.json)
сохранён byte-for-byte с этой исторической ошибкой; актуальная строка —
[separate correction receipt](negative-results-evidence/native-lexical-correction.json)
и [reconciled45cells/12rows](model-session-v5-part1-ci.json). Не выбирать удобную
из двух несовместимых reference policies и не скрывать method correction.

## 4.106selective policies: point accounting, а не только winners

[CI47488751524](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47488751524),
53unique policies на retained и53на active paired. Четыре documented conditions
(number+context/entity+lexical/operator+alignment/novel-clause),2strictness,
δ.025/.05/.1/.2,16subsets лучших изолированных условий,9boundary mode/slack
settings. Дедупликация identical policy не отбрасывала проигравшие исходы.

| Baseline moderate δ=.2 | Затронуто candidates | FN recovered /TP lost | FP added /removed | F1 |
|---|---:|---|---|---:|
| number_context |11|0/0|3/0|.426230|
| entity_lexical |5|0/0|3/0|.426230|
| operator_context |1|0/0|1/0|.433333|
| novel_clause |0|0/0|0/0|.436975|

**В каждой из106измеренных cells FN recovered=0.** Лучшие rules — no-op;
novel-clause не решил addition misses, потому что0below-cut rows прошли его
corroboration. Clause snapping увеличил exact-IoU17→18, но не SpanF1/recall:
3/7/10FP coordinates moved при столько же removed, net FP не улучшился.
Typed numeric/entity atom snapping также не восстановил FN.

Stage accounting retained:26matched /18below-type-cut /4joint-selection /
1filtered;49/49gold raw-reachable. Это направляет анализ на scores/selection,
не доказывает полноту candidate generation на будущих ошибках. Нельзя объявить
cosmetic exact-IoU прирост улучшением frozen IoU≥.5 metric. [Все106raw matrices,
transition ledgers,IoU](negative-results-evidence/selective-recall-all106.json),
[таблицы по обоим backend](model-session-v5-part3.md).

## 5. Данные и признаки Phase S: отрицательные points с новой оценкой шума

[CI47513062018](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47513062018),
13arms с независимыми fresh lexical/gate/head triplets;3extra independent
OOF fits. Alpha.1, свои free type operating points; same corrected VAL,
raw all-four matrices/FN-FP ledgers опубликованы. Новые sources обучали lexical
90%+pair scorer; true-five-channel head refit на оригинальном cached TRAIN,
не на выдуманных auxiliary channel values. Это ограничение scope, не whole-
transformer fine-tuning всех data arms.

| Arm | Span TP/FP/FN | F1 | tokenFPR |
|---|---|---:|---:|
| coordinate control |26/44/23|.436975|.298403|
| +6000synthetic |21/45/28|.365217|.256894|
| +TRAIN OOF mining |22/44/27|.382609|.343977|
| context compatibility |18/29/31|.375000|.205515|
| fuzzy entities |17/17/32|.409639|.155298|
| phrase coverage |25/48/24|.409836|.283309|
| IDF overlap |17/31/32|.350515|.242380|
| allfour lexical families |20/37/29|.377358|.215675|
| RuFacts weak.1 |25/53/24|.393701|.330044|
| RuFacts weak.2 |25/55/24|.387597|.338752|
| RuFacts weak.3 |21/40/28|.381818|.300145|
| combined without RuFacts |22/44/27|.382609|.308273|

Вторая original-reference control arm совпадает по выбранным counts; она не
двенадцатое вмешательство. Все model/policy points и4matrices —
[durable Phase-S JSON](v6-parallel-evidence/v6-front-study.json),
[полный report](v6-parallel-front.md). No inclusion≥+.005, product unchanged.

### 5.1.6000synthetic и прежняя expanded-TRAIN augmentation

Новые6000pairs/6500spans — explicit authored controlled worlds,4domains,
5styles, balanced clean/easy/near-boundary/multi-error regimes. Это не6000human
answers и не доказанная реальная domain diversity. Прежняя отдельная expanded-
TRAIN попытка дала1114extra constructed pairs/711spans, F1.423729; после free
selector лучший тот же head-family.426230. Она не то же, что V6-6000.

Naive mixing могло усилить template/weak-label priors и не перенести качество
на реальные ошибки, но это **гипотеза**, а не доказанный causal failure mode.
Отрицательная смесь не проверяла silver→gold-only curriculum. Поэтому новая
последовательная проверка и очищенный800subset поставлены отдельно (раздел8).

### 5.2. TRAIN-only OOF mining

2584TRAIN,1775known document/donor components,3folds862/861/861. Каждый fold
заново генерировал microclaims только из своей training part. Никакого all-TRAIN
fitted risk или VAL mining.1714hard candidates=1524**FP-like** negatives+
190missed-existing-gold positives, multiplier2. Existing labels не менялись,
новые границы/семантические gold не создавались. F1.382609 против.436975.

Mining воспроизводим и изолирован, но отбирает трудность относительно текущей
модели и **существующих** labels. FP-like не обязательно semantic false positive
при спорном gold; OOF не создаёт независимую ручную истину и не устраняет
неизвестный historical donor exposure. [Все fold/refit/raw ledgers](v6-parallel-evidence/v6-front-mining.json).

### 5.3. Четыре lexical families

Context compatibility различает «число/имя есть глобально» и контекст его связи;
fuzzy entities — exact/stem/orthographic/abbreviation proximity; phrase coverage
— clause/ngram support; TRAIN-only IDF — редкость/совместное покрытие content.
Все32features имеют фиксированный schema; они **не дополнительные transformer
channels**. Ни isolated, ни allfour не получили+.005. Fuzzy снижает FP44→17,
но TP26→17: низкий FPR сам не компенсирует потерю recall. Общий ranker с такими
features — не четыре отдельных per-type scorer-модели; это новая архитектурная
гипотеза следующего исследования, не уже отвергнутая схема.

### 5.4. RuFacts — weak classification, не короткие boundary-gold spans

Claim/evidence fact units не являются hallucination boundaries. В V6 positive
супервизируют только содержащие anchors содержательные clauses/whole answer;
прочие candidates unknown/weight0, а не clean. Label0 поддерживает explicit
negatives. Проверены веса.1/.2/.3; ни один не улучшил control. RuFacts не вошёл
в combined по prospective rule, а не по послерезультатной лицензионной отговорке.

Гипотеза task/label mismatch правдоподобна, но небольшой reuseVAL и weak labels
не позволяют объявить весь RuFacts источник бесполезным. Conditions/rights
организаторов сохраняются; source scope не равен unrestricted redistribution.

## 6. Отдельный MT silver supplement: не human gold и не curriculum

[CI47504236560](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47504236560):
approved750MTpairs=600positive+150negative, weak weight.20. Same encoder/
fivechannels/model params/**fixed policy**, fresh control+candidate и оба
independent refits. Контроль F1.436975, silver.423729, Δ−.013246; rejected.
Это fixed-policy simultaneous augmentation, **не** free-policy lexical
pretraining→gold-only continuation, и не проверка всех7500available MTpairs.

Bounds QC не доказывает русский semantic alignment. Это перенесённые EN labels,
не «12kпроверенных русских human spans»; естественность MT/RU boundary correctness
не подтверждена людьми. English originals — human EN, не RU gold. Прежний
полный translation workflow завершён, не перезапускался ради этого досье.
[Raw control/silver matrices](v6-auxiliary-evidence/auxiliary-experiment.json),
[rights/lineage/MT audit](data-inventory.md).

Original-human mFAVA diagnostic n=2/F1.285714 имел **prior TRAIN exposure у обоих**,
independent examples0. Это не оценка на новом human gold и не A/B agreement.
Отсутствующие external review200passes/guide нельзя ретроактивно изготовить.

## 7. Noise-first переинтерпретация: что можно утверждать статистически

[Пререгистрированный CI47518532150](v6-next-noise.md) переиспользовал **только
сохранённые Phase-S predictions**.20 000whole-pair shared draws,seed20261203;
все frozen full matrices воспроизведены точно **до** bootstrap. No refit,
inference или новый threshold search. Document sensitivity:131components,
largest2pairs, те же20 000draws.

| Контроль | Point |95%pair CI |95%component CI |
|---|---:|---|---|
| SpanF1 |.436975|**[.317757;.548394]**|[.311927;.554622]|
| tokenFPR |.298403|**[.220394;.384908]**|[.219103;.382455]|

Primary11paired F1 tests, separate secondary11FPR tests; each Holm-FWER.05.
All11F1points negative; only synthetic6000unadjusted95%ΔCI excludes0:
Δ−.071757,CI[−.140619;−.010695],Holmp=.343733. **0/11significantly worse,
0/11better,11indistinguishable under this conditional procedure.** FPR fuzzy/
allfour nominal reductions также не проходят separate Holm11. Component
sensitivity сохраняет этот вывод. Bonferroni simultaneous CIs/raw p в JSON.

Approximate paired F1 MDE80 зависит от observed covariance: **.052322–.167346**.
Distinct two-independent-equal-precision approximation даёт F1.234234/FPR.166212;
это не paired MDE и не универсальная гарантия мощности. Порог+.005 — практическая
полезность, не доказательство возможности обнаружить столь малую разность.

CI условны на trained models, VAL-selected policies и нынешнем gold. Они **не**
учитывают selection optimism, training randomness, annotation errors или domain
shift. Нельзя использовать нахождение.50в CI как достижение target, а FPR point
≤.35при верхнем CI>.35как population bound. Старым adapter/encoder/MT experiments
задним числом не присваиваются Phase-S paired intervals: для них здесь не
проводился предзарегистрированный bootstrap своих frozen predictions.

**Обоснованный вывод этой Phase-S переинтерпретации:** в ней не получен
требуемый point gain; losses не доказаны как11отдельных устойчивых ухудшений.
Это не подменяет отдельно измеренный небольшой положительный V6-C/T point
ниже. Широкая неопределённость — основание для лучшей разметки/проспективной
оценки, не для объявления победы, безвредности или архитектурного потолка.

## 8. Новые antidote-рецепты и человеческий TRAIN: отдельные фазы

[Проспективный V6-C/T protocol](../v6-next-experiment-plan.md) исполнен в единственном
**[CI47521087736](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47521087736)**,
attempt1@a838d57:10arms,10independent exact refits,36components (72с повторами),
1082mechanicalPASS. Каждому — свои free cuts+pair gate. Это новая зарегистрированная
кампания, **не** повтор закрытых MT/Phase-S. [Полные numerical tables/все15paired
comparisons/typed measurements](v6-next-curriculum-type.md),
[raw aggregate](v6-next-evidence/v6-next-experiment.json),
[terminal no-repeat receipt](../../data/v6_next_experiment_receipt.json).

- **Sequential RuFacts→gold:**24/35/25, F1 **.444444 [.321429;.560748]**,
  tokenFPR **.302177 [.210540;.401670]**, Δvs fresh common **+.007470**.
  Это единственный arm выше inclusion+.005; **исследовательский кандидат сохранён**.
  Но pairedCIΔ **[−.105232;+.122803]**, Holm15p=1, document sensitivity также
  включает0. Не объявлять ни «все рецепты провалились», ни доказанное улучшение.
- Synthetic6000→gold.403846, MT750→gold.372549, pooled→gold.380952,
  отдельная gold-heavy filtered800.363636. Gold-only controls:HGB.400000,
  capacity-matched GBT.344828. Реальные3gold-only passes обновили old leaves и
  добавили40trees/pass без silver replay; weights/trace SHA/паритет опубликованы.
  Слабый matched comparator не заменяет основной strong common control.436975.
- Common-union102features/123-wide head:.413793; **4отдельных lexical+4heads**:
  .346154, Δ−.067639 [−.198856;+.066374] к union, Holm15p=1. Own lexical widths
  66/71/77/78, heads87/92/98/99. Это не четыре thresholds одного forest.
- **Router limitation:**0из2467raw VAL candidates пошли в contradiction/scope
  route. Specialist обучен (3623head rows/1043positive), но не задействован на
  VAL. Нулевой typed contradiction recall не доказывает плохую способность
  самого learned specialist. Hard-routing+projection+sample sizes меняются
  вместе, нельзя изолировать один causal architecture factor.

Все15F1 и separate15FPR tests после Holm незначимы; known-document131component
sensitivity сохраняет вывод. Conditional CIs не исправляют VAL-selection
optimism и не заменяют human label uncertainty/independent evaluation.
Default product не изменён, held не открыт, кампанийный ceiling не установлен.

Human expansion **готова к передаче, не размечена**: new250/250unique normalized
documents,125controlled new answers+125natural upstream RAG-generated MT answers,
locked cohort/input/guide SHA. Нет model predictions, weak/prior spans или
intended stratum в A/B пакетах; prior TRAIN exposure раскрыт. [Готовые пакеты и
handoff](../annotation/new-gold-v6-handoff.md), [strict guide/schema/import/
agreement](../annotation/new-gold-v6-guide.md), [TRAIN-priority assimilation](../annotation/new-gold-v6-assimilation.md).
Human labels0,agreementnull; старые200review не переименованы новыми250.
Отдельный manual CI-entry `component=new-human-v6` готов для реально supplied
SHA-pinned handback artifact: transport/ZIP safety →strict validation →sealed
A/B agreement →arbitrated TRAIN candidate. Он не запущен без настоящих файлов;
Git содержит только schema/инструкции, не выдуманные reviewer IDs/passes.

Highest priority после реальных независимых A/B+арбитража — новые human TRAIN
labels, не ещё большая доля weak supervision. Человеческий source label
заменяет lower-priority target через versioned audited sidecar, не silent merge.
Новые250TRAIN не становятся дополнительными VAL spans. На одинаковом VAL
сравнивать fresh control/+human с point+CI и документными группами; independent
prospective evaluation планировать отдельно. [Финальный stage2point+CI template](../templates/stage2-quality-with-ci.md)
уже содержит **future held placeholders**, не измерения/разрешение held opening.

## 9. Raw evidence и воспроизводимость

**Всё численное — CI, локально только чтение/архивация опубликованных aggregates
и редактура.** Original reports ниже сохранены byte-for-byte, не вычислены
заново. SHA/run/head/attempt в [public archive index](negative-results-evidence/index.json).
Ни private corpus artifact, ни held texts ради досье не скачивались.

| Объект | Все измеренные cells /матрицы | Полный разбор |
|---|---|---|
| Anchored pooled MLP |[4cells+refit+params](negative-results-evidence/adapter-training.json)|[v2historical protocol](model-session-v2-results.md)|
|177Mencoder |[9cells+matched controls+all timers/integration checks](negative-results-evidence/encoder-comparison.json)|[encoder-swap](encoder-swap-v3.md)|
| Head registry |[original45cells](negative-results-evidence/head-registry-original.json),[native correction](negative-results-evidence/native-lexical-correction.json),[reconciled source-specific snapshot](model-session-v5-part1-ci.json)|[V5Part1](model-session-v5-part1.md)|
| Genuine joint verifier |[all15cells/raw four matrices/curves/refit](negative-results-evidence/paired-training.json)|[V5Part2](model-session-v5-part2.md)|
| Selective policies |[all106cells/transitions/IoU](negative-results-evidence/selective-recall-all106.json)|[V5Part3](model-session-v5-part3.md)|
| Expanded-TRAIN legacy synthesis |[V4raw receipt](model-session-v4-ci.json),[free3heads](model-session-v5-part1-ci.json)|[V4study](model-session-v4-results.md)|
| Phase Ssynthetic/OOF/lexical/RuFacts |[13arms raw matrices](v6-parallel-evidence/v6-front-study.json),[mining](v6-parallel-evidence/v6-front-mining.json)|[V6front](v6-parallel-front.md)|
| MT.20 |[raw candidate/control](v6-auxiliary-evidence/auxiliary-experiment.json)|[data inventory](data-inventory.md)|
| Noise |[all points/paired CIs/MDE/p/Holm](v6-next-evidence/v6-next-noise.json)|[noise report](v6-next-noise.md)|
| New250/filter preparation |[input hashes/quotas/outputSHA](v6-next-evidence/v6-next-prepare.json)|[handoff](../annotation/new-gold-v6-handoff.md)|
| New sequential/type study |[all10arms/40typedgroups/15pairedcomparisons](v6-next-evidence/v6-next-experiment.json)|[V6-C/T full numerical report](v6-next-curriculum-type.md)|

Проверка досье и offline UI — [CI47522531029](negative-results-evidence/editorial-receipt.json):
четыре Python3.10/3.11clean/full job и отдельный настоящий Chrome job пройдены.
Это authored regression и integrity checking public receipts, не новое обучение
или review250. Отдельный automatic PR benchmark47522531028 **всё ещё FAIL**:
model warm1k.043603s выше.025/.03, cold50k1.586051s выше1. Успех тестов главы
не устраняет product speed gates и не разрешает promotion.

Raw numerical training matrices/row orders/predictions/weights/compiled bundles
остаются в respective CI artifacts с receipts/digests/retention. В Git — public
aggregates, не крупные веса или исходные restricted datasets. Exact reproduction
старой закрытой фазы требует отдельного разрешения, не обхода её no-repeat guard.

### Готовый самостоятельный абзац для главы этапа1

> В работе раздельно исследованы преобразование представлений, candidate scoring,
> пороговая селекция и качество обучающих targets. Ни увеличение frozen encoder
> до177Mпараметров, ни отдельный pooled adapter, ни дообученный joint verifier
> не дали требуемого прироста в сопоставимых development-протоколах. Снятие
> искусственного selector-floor и106ограниченных policy checks также не
> улучшили сохранённый результат. Расширение слабой/синтетической супервизии
> и дополнительные lexical features дали отрицательные точечные абляции,
> однако парная оценка неопределённости не подтвердила отдельное значимое
> ухудшение11новых Phase-S вмешательств после multiplicity correction.
> Последующая отдельно зарегистрированная последовательная адаптация
> RuFacts→gold-only дала F1.444444 против.436975, прирост+.007470 и прошла
> практический порог включения+.005. Однако парный95%CI[−.105232;+.122803]
> и Holm15p=1 не подтверждают устойчивость этого небольшого выигрыша.
> Он сохранён как исследовательский кандидат, не продвинут в продукт.
> Результат не устанавливает предел архитектуры. Следующий приоритет —
> новые независимые человеческие TRAIN-проходы с арбитражем, неизменяемыми
> входами, сохранением прав источников и prospectively locked оценкой point+CI.

Формулировка предназначена для адаптации под шаблон НТО с сохранением ссылок,
не является проверкой оригинальности/антиплагиата или утверждением о held quality.

## Новая OOF-стадия: граница вывода до human labels

Прежние отрицательные точки не означают, что найден архитектурный потолок.
Phase S:11 отрицательных ΔSpanF1, но после whole-pair bootstrap и **Holm11 —
0 значимо хуже,0 значимо лучше**; это не эквивалентность. Sampling uncertainty малого
VAL (control.436975,95% CI [.317757;.548394]) оценена; собственно annotation
noise floor **не идентифицирован** без сопоставимых независимых human checks.
Ширина sampling CI, A/B κ и доля reference corrections — разные величины.

В закрытой следующей curriculum/type стадии **единственный прежний положительный
практический кандидат — RuFacts→gold-only**: Δ+.00746965, парный95% CI
[−.10523167;.12280340], Holm15=1. Он проходит старое point+.005 inclusion,
но не доказан как population gain/product improvement. Номинальная разница
RuFacts vs matched GBT не сохраняется после Holm; отрицательные arms не
скрываются. Contradiction route0VAL candidates — **«непроверенный сценарий»**,
без новых специализированных экспериментов.

Теперь отдельно пререгистрирован [gold551-oof-v1](../v6-oof-plan.md): новые
recipe/policy решения только на TRAIN OOF, одна sealed финальная VAL confirmation,
point+CI каждой arm, conservative lineage exclusions и контроль selection bias.
Результаты/terminal identities сохранены в [отдельном отчёте](v6-oof-aggregate.md).
Эта запись не переоткрывает старые studies, не обещает сужения CI или отсутствия
label noise и не разрешает product/held promotion.


### Численное закрытие gold551-oof-v1: gateFAIL, не архитектурный потолок

[OOF47531723018](v6-oof-evidence/v6-oof-selection.json) и единственная
[VAL47537915308](v6-oof-evidence/v6-oof-confirmation.json) завершились технически
SUCCESS, first attempt, с отдельными terminal receipts.32fit bundles +32
independent exact repeats; каждый supervised component обучен заново, old task
risks/heads/gates не переиспользовались. Исходные numerical rules сохранены;
нулевые pre-fit human-proposal инциденты раскрыты, не скрытые model retries.

| Primary scope | Control F1 [document95%CI] | Selected corrected RuFacts×1 F1 [95%CI] | Paired ΔF1 [95%CI] |
|---|---|---|---|
| gold551 outer OOF |.359712 [.297482;.421053]|.339207 [.278049;.400000]|−.020505 [−.082006;+.042095]|
| frozen final VAL150 |.343434 [.204545;.476190]|.315789 [.193548;.431818]|−.027645 [−.146668;+.098928]|

Endpoint quality corrections обязательны независимо от training ablation
Δ−.000749: scoring reference не менялся ради F1. Optional+800 и gold×4 имели
marginal F1+.024429/+.016541, но **отклонены** по outer tokenFPR.457940/.474059
против лимита.35. Все пять outer FPR points выше.35, включая control.385290 и
selected.453291: inner calibration budget не гарантировал внешний operating point.
Raw all5arms/7comparisons, pair sensitivity, Bonferroni/20kdraws и model/policy
SHA сохранены; rejected arm не допущена к VAL вместо заранее выбранной.

В новой primary OOF family **0/7значимых F1 differences после Holm**, а отдельная
secondary FPR family даёт **одно ухудшение**: +800 vs control ΔFPR+.072650,
95%CI[+.020983;+.123776], Holmp=.043398 (whole-pairp=.041298). Это conditional
неблагоприятный signal данного протокола, не универсальная бесполезность synthetic
и не label-noise floor. Gold×4 nominal FPR contrast не проходит Holm(p=.071096).
В final VAL F1 pairedp=.656767/FPRp=.544573; CIΔ содержат0 — не доказанный
устойчивый проигрыш/эквивалентность. Gate тем не менее point-based: OOF gain<+.01,
VAL ниже нового control и historical.436975 → **research-v2 НЕ получен**.

Новый контроль не воспроизводит исторический2584parent:1638v19rows исключены
из-за incomplete donor lineage, parent/head946, augmentation fold-local. Поэтому
разницу с прежним RuFacts+.007470 нельзя приписать одной layer или объявить
опровержением того старого conditional point. Historical RuFacts остаётся
**единственным qualified prior practical positive** в закрытой curriculum/type
стадии, с прежним широким CI/Holm caveat; новый агрегат её не улучшил по gate.
Contradiction specialist0VAL candidates — **«непроверенный сценарий»**, никаких
новых специализированных опытов.

OOF/VAL интервалы условны на fitted/frozen models, policies и observed labels;
они не переобучают модели/selection в bootstrap и не измеряют истинность labels.
Gold551/213spans — больше наблюдений, не автоматическое сужение CI или очищение
noise. Для human250 создано только неприменённое100/150 предложение с248whole
document components;0independent-eval eligible,0labels/κnull. Snapshot coverage
**125MT-weak и125no-exact-reference,0exact old-human-gold references**, поэтому
будущий cohort discrepancy нельзя назвать error rate gold551. Настоящий fresh
independent100 требует новых unexposed документов и отдельного curator approval.
Held/product без изменений, PR50 draft, никакого rescue/rerun/promotion.


## selection bias val150: чему учат .437 и .343, а чему — нет

**Основной новый стандарт:** threshold selection только на TRAIN internal CV;
recipe selection по честному outer OOF; model/policy freeze до финальной VAL.
При future held все thresholds фиксируются **до** доступа; held нельзя
использовать для tuning, повторного выбора winner или изменения labels.

| Evidence /роль | SpanF1 [доступный95%CI] | tokenFPR [95%CI] | Статус selection |
|---|---|---|---|
| Historical control VAL150, CI47521087736 |.436975 [.317757;.548394]|.298403 [.220394;.384908]|**selection-inflated**; historical whole-pair conditional CI|
| New v1 honest outer OOF551control, CI47531723018 |.359712 [.297482;.421053]|.385290 [.324184;.446004]|primary honest outer predictions; document/source CI|
| New v1 TRAIN-calibrated frozen final VAL150control, CI47537915308 |.343434 [.204545;.476190]|.307983 [.209376;.409205]|no new VAL threshold search; reused/exposed VAL, document CI|

**Нельзя приписать всю разницу≈.094 исключительно selection bias.** Старый и
новый control не matched:2584vs946parent/head,1638v19rows исключены за неполную
source/donor lineage, lexical augmentation fit-local, generated head
augmentation0; decoder history/labels/политика также требуют своей identity.
По этим двум точкам не оценены causal inflation, population F1≈.34или величина
будущего held. Ожидание held.38–.42 — **не измерение и не установленный диапазон**.

При этом val150многократно использовался для thresholds/blends/decoder/recipe:
максимум на нём должен быть помечен selection-inflated, а не сохранён главным
показателем. Новый frozen confirmation честнее по текущему threshold selection,
но не делает старый VAL независимым. CI conditional fixed model/labels не
удаляет adaptive-selection optimism или annotation noise. Разность CIpoints
из разных популяций не является paired threshold-only experiment.

[Historical inventory42rows](../../data/v6_historical_rebaseline_inventory.json)
различает conservative OOF reconstructions и unavailable honest rows; joint,
MLP,177M нельзя «пересчитать честно» на frozen full-TRAIN supervised scores.
Отсутствующие результаты/CI остаются missing, не0; **весь historical rebaseline
не объявляется завершённым** по одному новому контролю. Таблица нового CI будет
содержать old selection-inflated рядом с honest OOF, объясняя смену population/
recipe, а не обещая изоляцию bias. Новые numerical результаты — только CI,
без локального corpus fit/eval/bootstrap.

Новый contract40: max measured outer OOF F1 при tokenFPR≤.40; .35только soft
preference, неhardgate. Архивные800/weight4FPR.457940/.474059не проходят и.40,
не переименовываются в accepted. Все8factorial combinations зарегистрированы
до результатов, final curriculum только silver/synthetic→gold-only. Speed
warm1k/cold50k остаётся **red/frozen**, product не меняется;0VALcontradiction —
**«непроверенный сценарий»**, без новых specialist experiments.


### Текущее исполнение contract40 — ещё не новый результат качества

[Zero-fit preflight47542356471](v6-contract40-evidence/v6-contract40-inputs.json)
**SUCCESS**: семь fit populations × 19 recipes; точные 800 synthetic / 750 MT weak
сохранены после известных lineage exclusions; fold-local IDF и реальные frozen
input channels проверены без study fits/inference/metrics/bootstrap. Receipt
зафиксирован **до** первого [SELECT47545219874](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47545219874).
SELECT теперь **completed/failure**: ошибка export feature index,18/19 arm points
с raw matrices сохранены, union-arm/общий bootstrap/valid winner не завершены.
[Terminal error и partial table](v6-contract40-evidence/failed-select-status.md).
Это технический сбой, **не no-feasible-points и не отрицательный F1-эффект**.
Исходный SELECT закрыт без rerun. Read-only audit47556127857 **SUCCESS**:
108fresh+108exact completed bundles сохранены, union-head matrix123vs exported78;
ни fitting, ни bootstrap в audit не выполнялись.6незавершённых union bundles
требуют отдельного technical-completion CI run: узкое разрешение уже явно дано
куратором при обязательном no-refit re-export semantic parity готового bundle
до первого нового fit.108completed bundles не повторяются, первоначальный FAIL
сохранён; нового результата/исчерпания ресурсов пока нет. [Status report](v6-contract40.md) отделяет механику от quality и сохраняет24
unmeasured historical rows, не объявляя весь re-baseline готовым. Новая campaign
VAL не запускалась; legacy exposed-VAL reproducibility описана ниже.
Полный human import entrypoint прошёл 6 authored fixtures в ordinary CI47544639831;
это не реальные human labels/κ/admission и не новый independent eval.


## Prospective automatic final route — not yet a numerical result

External human A/B reviewers are explicitly no longer expected. The original
manual packets/importer remain groundwork, not a blocker for separately
registered `ai_assisted` silver250 TRAIN research. Genuine human labels0,
AI-assisted completed labels0. Two strategies by the same assistant will not be
presented as independent human review or human κ.

[New campaign status](v6-auto-campaign.md) and
[proof/annotation/nested-exclusion protocol](../protocol/v6-auto-final-campaign.md)
register QC/transport first: source-independent endpoint evidence, outer-whitespace
only, exact typed duplicates, and a closed-world entity-clause correction whose
counts/effects have not yet been measured. Keep ambiguous natural labels and
generator non-support heuristics honestly unresolved; model consensus is a
triage queue, not relabeling authority. No observed QC F1 gain is asserted.

The now terminal-failed contract40 SELECT47545219874 is not repeated. The curator
requires strict sequential work: its complete valid19-arm OOF closure first,
then the isolated1300synthetic-fix QC ablation, AI250, nested ensembles and
single-final-retrain/freeze before a single new-campaign VAL check. Intermediate
CONFIRM is forbidden; no further annotation or later lever starts while SELECT
is unresolved. A technical failure is not permission for the no-feasible exception. All-candidate coverage still42/18mapped/24unmeasured until admissible
OOF measurements exist. No automatic extension currently has a silver increment,
stacking CI, final VAL point or exhausted-resources outcome. Held remains closed;
VAL≥.45 would allow preparation only, never actual held without another curator
command. Target.50, known speed failures/red gates and protocol§9.1 stay unchanged.

### Automatic QC terminal evidence — not an F1 result

The new proof-only stage is now closed successfully, not pending:
[CI47551713243](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47551713243),
source22f7669, attempt1, preceded by83zero-skip authored fixtures in47551548343.
[Exact QC aggregate](v6-auto-evidence/qc.json) and
[receipt](../../data/v6_auto_label_qc_receipt.json) retain actual counts:
67raw-gold+1mFAVA residual mismatches were reproduced;9anchored text endpoint
corrections changed9TRAIN pairs, leaving58+1unmatched and32overlap/type-conflict
records unchanged. These records are not a measured human-error rate.

All6000authored closed-world pairs were audited;1300pairs (including200of the
unchanged filtered800 cohort) received the proof-bound entity first-conjunct
correction.395active donor pairs and400/1400microclaim rules passed implementation/
geometry checks, not semantic truth certification. No old source/reference was
overwritten. The private before/after/reason ledger and candidate registries are
ciphertext, not publicly exposed source or annotations.

Only the exact prediction-free250 tasks were opened privately for the assistant.
Document-first A annotation work has started but is unsealed; B/arbitration,
final250labels and TRAIN admission are **not completed**. QC F1 effects, a silver
increment, honest nested-stacking points+CI and final VAL remain unmeasured.
No additional numerical SELECT/CONFIRM, held evaluation or promotion occurred.


Exposure qualification: ordinary PR `metrics.yml` still performs unchanged
canonical-runtime refit/VAL-config reproduction. Those automatic legacy checks
are not new QC/silver/ensemble confirmations and their outputs are not used for
new selection, but it would be false to describe VAL as never read by CI. The
reserved final new-campaign confirmation is once-only **on reused/exposed VAL**,
not a fresh independent test; no interval removes that adaptive-exposure limit.


### Contract4019arm OOF closure — point gain, no confirmed improvement

Первоначальный SELECT47545219874 **FAIL навсегда сохранён**. Разрешённое
technical completion[47558515498](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47558515498),
attempt1@e80373c, **SUCCESS**: перед первым новым fit реальный no-fit re-export
parity4269rows/max|Δ|=0 и modelSHA exact;6missing union bundles+6exact refits,
108ready bundles не переобучались. Исходный artifact manifest неизменён.
[Все19points/conditionalCIs/raw matrices](v6-contract40-evidence/completed-selection-results.md),
[отдельный receipt](../../data/v6_contract40_completion_receipt.json).

Observed max F1 при tokenFPR≤.40: `lexical_fuzzy_entities`, **F1 .372727
[.309795;.434968]**, tokenFPR **.398785 [.336511;.458989]**. Это не hard.35
selection: .35только exact-F1tie. ΔF1к common_control **+.020304365238285937**,
paired95%CI **[−.029353939350131905;+.07006103015303018]**, simultaneous30CI
[−.057339556175368525;+.09896564745577774], Holm30p=1. Point gain≥.01,
**не statistically confirmed**. FPRCI пересекает.40; нет population guarantee,
независимой fresh evaluation или целиF1≥.50. No product promotion.
Union arm .361386 [.297870;.424390]/FPR.361673 [.299462;.422696] допустима,
но не winner.14из19arms point-infeasible и остаются в полной таблице.

QC1300/9label-fix effect, silver increment и nested stacking всё ещё **unmeasured**;
следующая стадия только isolated QC OOF ablation, не исчерпание lever map.
Historical42/18conservative mappings/24unmeasured остаётся. No full-TRAIN fit,
no final freeze, no new-campaign VAL, no held. Legacy exposed VAL caveat выше
сохраняется; speed red/protocol§9.1 не изменены. Это закрытие пункта1, не кампании.


### QC OOF preflight failure — no quality measurement or numerical retry

Authored CI47564754764 SUCCESS140tests/0failure/0skip; the initial authored
missing-receipt exception assertion incident is archived, runtime guard not
relaxed. The separate no-fit preflight47564905803/job145814341359 attempt1@6262b27
**FAIL**, `FileNotFoundError`, **before any authenticated TRAIN-key challenge**.
[Terminal receipt](../../data/v6_qc_ablation_preflight_receipt.json),
[public failure](v6-qc-evidence/preflight-failure.json). Source guards, authored
recheck and5artifact downloads passed. No source AES keys forwarded, no QC TRAIN
plaintext opened, no model fits/inference/OOF metrics/bootstrap/full-TRAIN/VAL/held.
Curator-authorized read-only diagnosis47567374088/job145822098463@7fbe627
**SUCCESS**, seven authored zero-skip tests: actual QC artifact prefix
`v6-auto-public/`, all four unchanged TRAIN ciphertexts verified. Only the original
encrypted failure trace was privately opened; it proves the missing unprefixed
`registry/train-qc.encrypted.json` in `checked_headers → stat`, before challenge.
[Diagnosis receipt](../../data/v6_qc_preflight_diagnosis_receipt.json).
The [separate path-only no-fit technical completion](../protocol/v6-qc-preflight-path-completion.md)
passed182zero-skip authored regressions, but its sole actual preflight
**47568258964/job145824907367@4172098 also FAIL/ValueError**;
[separate receipt](../../data/v6_qc_ablation_preflight_completion_receipt.json).
A local `/user` identity-route404 was corrected only through a separate six-test
corpus/key-free CI adapter, preserving dispatch-actor equality; the same run's
four-TRAIN-key response was posted, no CI retry. Read-only trace recovery
**47569672689/job145829361795@10ee29c SUCCESS**,5zero-skip tests,
[receipt](../../data/v6_qc_completion_failure_trace_receipt.json), confirms the
new cause: `all6000 R4b changed labels must actually reach pretraining`
(`run_qc_ablation_v6.py:218`). A matched pretraining binary-label fingerprint
remained identical and violated the preregistered inequality guard. Source TRAIN
admission and pre-fit signature generation completed in CI, but no successful
signature manifest/raw target diagnostics were archived; the480byte failure
archive contains only the trace. No actual quality-array difference or target
change count is inferred. Binary IoU≥.5 targets need not change when span
boundaries change; the frozen sequential classifier consumes vectors/labels/
weights, not synthetic IoU quality. This static explanation is **not a measured
null OOF effect**. Do not manufacture a difference by altering labels/thresholds/
learner/weights. That change exceeded path-only repair, so a new curator
decision was requested and **explicitly granted**:
`authorize_target_aware_guard_completion`. A [separate predicate-only completion](../protocol/v6-qc-target-completion.md)
is now preregistered: independent exact target/weight/source oracle, disclosed
binary/quality equality and learner channel use, raw encrypted matrices and
no-op/refusal regressions. No numerical inputs/recipe change, forced effect or
retroactive old PASS. New target-aware authored CI
**47625684995/job146006495927@6f1abfb SUCCESS235tests/0failure/error/skip**;
[receipt](../../data/v6_qc_ablation_target_fixtures_receipt.json).
Before any manual target preflight, the required original private transport key
and private campaign directory were found absent in the current workspace;
[resource incident](../../data/v6_qc_target_completion_transport_blocker.json).
No key regeneration, packet substitution or source reconstruction was attempted.
Repository Actions-secret public-key metadata returned403. The curator then
authorized **`authorize_transport_recovery_feasibility_plan`**, not execution.
[Read-only audit47631491433@0d6c585 SUCCESS62zero-skip tests](v6-qc-transport-feasibility.md)
reverified four retained artifact metadata/digests without source downloads;
session and CI-token403 remain separate, environments count0. Initial authored
FAIL47631032568/59tests/1failure and saved-JUnit-only diagnosis47631239538 are
preserved in the linked formal repair ledger. Original-key backup existence,
protected escrow/cold-restore proof and exact TRAIN-only payload reconstruction
remain unestablished. Closed prepare consumes VAL; raw-output evidence sealing
also targets the old key, so input-only rekey cannot solve the blocker. The
[storage-first protocol](../protocol/v6-qc-transport-recovery-proposal.md) remains
a proposal needing separate storage/execution approvals; no key generation/
retrieval, secret writes, reconstruction, prepare repeat or model run occurred.
This is a resource blocker, not a third failed preflight or measured
negative QC effect. New target workflow manual preflight dispatch count0. Previously local blind
inputs/unsealed A drafts are not currently available; sealed/admitted AI labels0.
Zero new fits/inference/OOF metrics/bootstrap/full-TRAIN/VAL/held; both FAILs and
all old pins are preserved. Numerical QC OOF remains blocked.1300fix ΔF1 remains
unmeasured, not zero/negative; original SELECT closure is unaffected. No lever-
exhaustion/target achievement/campaign closure is inferred.

Subsequent curator decision **`approve_storage_only_protocol`** permits only
protected backend setup and authored fresh-context primary/backup restore tests,
key operations conditional on confirmed protected access. [Storage-only status](v6-qc-transport-storage.md):
backend not named/connected, session Secrets403; GitHub connector lookup unsupported,
while CLI repo/CI access works. No key/canary/configuration operations or storage
restore proof. This new authority is not source recovery, preflight or model
permission and adds no QC quality measurement; no repeated approval is requested.

## P2: native decoder caps, own-C only

[CI 49795522042](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49795522042), [12-arm table](p2a-decoder-sweep.md): max_spans 1→3 recovers 0 TP and costs 2 FP; nms=.5 costs 13 FP versus CONFIGS[0] for the compared max_spans=3 row. TP=68/FN=145 for every arm. This is C-development evidence, not an OOF claim; P2b cancelled by curator, no T evaluation.

## Исторический W3 TV0/e6: token-run до P3

[CI 48278920323](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/48278920323), TRAIN FULL5 551/213, уже оценил серии токенов через `v7_decoding.decode_policy` и own-C выбор token-grid (min-run 1/2/3, gap 0/1; также другие unit-merge конфигурации). `stack_token_inner_OOF__fpr_budget`: span 69/173/144, F1 .303296703 @ tokenFPR .369419643; `no_unit_merge`: 69/252/144, .258426966 @ .385714286. [Проверяемая таблица](v7-evidence/learning-wave3-complete/bounded-primary-C40.csv). Это другой scorer (`stack_token_inner_OOF`), не утверждение эквивалентности native frozen-профилю. Конкретные gap=2 и объединение с кандидатами этим не доказаны бесполезными.

## P4: ограничение свидетельств, не отрицательный результат модели

[P4 tails](p4-p3-tails.md): source-bound frozen native token probabilities, paired token-run predictions и C candidate/gold geometry в разрешённом наборе не найдены; gap/union и C oracle не измерены. Запрет на заключение об отсутствии всех возможных рычагов по одним отсутствующим данным: [decision](p4-ceiling-decision.md).

### Продолжение P4: provenance поиск

Проверенные producer paths пишут C policy/seven-counts, а кандидатные emissions — в mixed C-T; исторический gold loader читает общий 551-row member. Подробности и границы поиска — [аудит](p4-ceiling-audit.md#продолжение-p4-поиск-за-исходным-allowlist). Это блокер доступа к данным, не модельный отрицательный результат.

### P4 продолжение-2: резервная ветка, не результат модели

Разрешение на фильтрацию mixed предоставлено, но механически подтверждённый pre-parse C reader не реализован; существующие loaders полностью читают mixed либо gold до фильтра. [Аудит](p4-ceiling-audit.md#продолжение-2-разрешение-на-фильтрацию-при-загрузке). Значение oracle и существование рычагов остаются неизвестны; не утверждается принципиальная невозможность безопасного reader.

### P4-финал: незавершённое измерение

Локальная канарейка read-then-filter пройдена, но реальный collector не подключён и oracle не измерен; этот пункт не является отрицательным результатом метода или доказательством физической невозможности формения C-подмножества.

### P4-финал-2: новый C oracle, не отрицательный результат

Предыдущие сообщения о недоступной C геометрии историчны: [filtered-C audit](p4-ceiling-audit.md#p4-финал-2-фактический-filtered-c-oracle--c-only-dev) измерил joint .992907801. Этот показатель не является качеством новой модели. Зарегистрированная гипотеза quality-supervision не тестировалась на FULL5 и потому не добавлена в negative-results как результат.

## P5: двухголовый candidate ranker

[CI 49824164324](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49824164324), [доклад](p5-twohead-ranker.md): фиксированные A BCE+IoU MSE, C-selected policy, adaptive TRAIN FULL5 .299754300 @ .336086310; 61/133/152 против frozen 72/105/141. Это IoU-quality supervision на candidate ranker, не ранее проверенные boundary heads. Предел охвата — одна preregistered objective/initialization/policy, не весь класс двухголовых сетей.

## P5 / P6 policy-only (adaptive TRAIN development)

P5 two-head ranker: `.299754300 @ tokenFPR .336086310`, `61/133/152`, против frozen `.369230769 @ .313318452`; без переноса на VAL/held. P6b: зарегистрированный поиск F1 по frozen saved C-grid вернул во всех folds исходную policy; FULL5 `72/105/141`, `.369230769 @ .313318452`, Δ к frozen ноль. Потенциальный pooled C TP-oracle +46 имел 1154 span FP и не являлся прогнозом F1. Подробности, исходные счётчики, missing-signal и provenance: [P5](p5-twohead-ranker.md), [P6](p6-first-loss-audit.md). Это не доказательство бесполезности всех новых признаков; расширенный scorer требует отдельного разрешения на fit.

## P7 — forced emission по сохранённому W7 answer gate

[CI 49834680612](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49834680612): adaptive FULL5 `.361858191 @ tokenFPR .384895833`, span `74/122/139`, против frozen `.369230769 @ .313318452`; ΔSpanF1 `−.007372579`, ΔFPR `+.071577381`. Это добавление spans на пустых ответах, не повтор W8 suppress-only. Сохранённый W7 gate не аутентифицирован как упомянутый пользователем detector `.694/.304`, поэтому результат не переносится на неизвестный detector. Все fold/raw и источник: [P7](p7-forced-emission.md).

## Финальная сверка P2–P7 (F1)

P2 [49795522042](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49795522042) — decoder без прироста TP; P3 [49798728392](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49798728392) — C-only учёт FP, не новая модель; P4 [49820850979](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49820850979) — C-only gold-aware oracle, не качество модели; P5 [49824164324](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49824164324) — `.299754300`; P6 [49827505535](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49827505535) — first-loss, P6b [49831663985](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49831663985) — frozen без прироста; P7 [49834680612](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49834680612) — `.361858191`. Все области и raw: [итог кампании](campaign-final-2026-12.md). Это закрытие проверенных классов по решению заказчика, а не статистическое доказательство невозможности дальнейшего улучшения.

## P8–P10: новые grounded головы (adaptive TRAIN development)

P8 candidate BCE `.264264264 @ .370610119`; P9 pair existence + forcing `.367647059 @ .373660714`; P10 residual pairwise `.355000000 @ .382663690`: все три ниже frozen `.369230769 @ .313318452` по SpanF1. Все 5-fold/pool raw counts, paired point differences, CI IDs, отличие от прежних волн и ограничения — в [P8–P10](p8-p10-program-summary.md). Лексические grounding признаки не равны entailment, не оценены teacher/новые данные; VAL/held не открывались. P9 не выдаётся за неаутентифицированный `.694/.304` detector.

- P11: поиск teacher и данных начат; измерение не выполнено, см. [статус](p11-research-status.md). P8–P10 закрывают исследованный класс признаков, но не доказывают отрицательный результат teacher.

- P11a/b, P12, P13: отдельные зарегистрированные NLI-методы ниже frozen; см. [P11](p11-teacher-results.md), [P12–P13](p12-p13-results.md). Это не отрицание всех учителей или генераторов. Отклонение доступа и исправление — [журнал](p11-p13-embargo-repair.md).

- Заказчик закрыл ранее проверенные классы моделей, признаков, teacher/distillation/new sentence candidates и класс данных до нового легального источника после P11–P13; это не доказательство исчерпания всех возможных моделей/источников. mFAVA с известными пересечениями исключена из рассмотрения. [Итоги P11](p11-teacher-results.md), [P12–P13](p12-p13-results.md), [аудит данных](p11c-data-rights.md).

- P14 lexical/logic-функции (замена неидентифицированного семантического слоя) + token runs + native и answer votes: .215053763@.104315476; условно P15 sliding windows/teacher/native/token/gate: .338095238@.273586310. Это конкретные выборы и TRAIN adaptive FULL5, не исчерпывающий тест ensemble/window families; [матрицы и ограничение embargo](p14-p15-results.md).

- P16a listwise ListNet .280487805@.341592262; P16b differentiable F1 с max1 .000@.000 из-за all-fold abstain; P17 BIO Viterbi .259818731@.291071429. Это результаты конкретных зарегистрированных surrogate/decoder, не доказательство для всех listwise, F1 или CRF/HMM методов. [Матрицы и paired](p16-p17-results.md).

- P18 локальный instruct Qwen2.5-0.5B Q4_K_M + fixed few-shot exact-substring parsing: TRAIN FULL5 .077071291@.120610119. На 113 документах доступен лишь префикс, 52 вывода не прошли JSON parser; результат относится к этой модели, prompt и бюджету, а не классу LLM вообще. [Матрицы](p18-results.md).

- P21 English-only RAGTruth→RU, XLM-R-base all-parameter CPU fit: .000@.000 из-за abstain, выбранного всеми пятью C; это патология конкретной политики/ограниченного fit, не заключение обо всём cross-lingual transfer. Документный префикс 96 tokens усекал 548/551 RU T documents. [Матрицы](p21-crosslingual-results.md). P19/P20 не являются отрицательными качественными результатами: только synthetic resource estimates [admission](p19-p21-admission.md).

### Final P20 / P19b / P21b engineering repairs

See [campaign addendum](campaign-final-2026-12.md#final-engineering-repair-campaign-addendum-p20-p19b-p21b) and raw fold reports [P20](p20-recovered-results.md), [P19b](p19b-results.md), [P21b](p21b-results.md). Adaptive TRAIN FULL5: P20 .042105/.066592; P19b and P21b .000/.000 (all C abstain). P20 has a disclosed nonblind targeted shard replay; P21b full-document presentation is 551/551 T, but training retains 96-token EN prefixes. The P21b coarse score bins do not prove absence of within-bin class separation. No new >.372@≤.40 winner, no new VAL, held closed. Stop new classes without separate authorization.

### P22–P23 gate-only addendum

[P22](p22-gate-results.md): token AUC .529564, answer AUC .650591 after 256/256 full-document EN chunk training; preregistered joint C gate fails. Answer-level separation exists in this exploratory statistic; no P22 T. [P23](p23-gate-results.md): emitted frozen TP/FP 68/93; best pooled candidate AUC .557559 (P9), so **complementarity gate failed**, no P23 T or veto evaluation. Both are adaptive TRAIN and neither is evidence about all related approaches. CI 50095230864 and 50106294451; no new VAL, held closed. [Campaign consolidation](campaign-final-2026-12.md#p22p23-gate-addendum).

### P24-A fixed C-selected boundary snap

[Authorized FULL5](p24a-results.md): the single composite identity/shrink/identity/identity/identity policy changed zero T spans; pooled 72/105/141, .369230769/.313318452, identical to frozen. C had changed one span but no span F1 gain. Completed negative for this registered policy, not every boundary adjustment. Adaptive TRAIN; CI 50127498305 job 154565627221; no VAL/held. Other P24 fallback and upstream-token limitations remain in [C report](p24-c-gates-results.md).

### P26 fixed common threshold: authorized one-shot reused VAL

[Result](p26-val-results.md): .65 fallback, 150 pairs/49 gold, span **15/34/34**, F1 **.306122449** at tokenFPR **.353265602**; below the specified .372. Frozen .25/.299274311, GBM+small .343434343/.381712627. CI 50136890721 job 154598739880; paired and fixed before VAL, no rerun or retuning. P25 TRAIN .375/.327158 remains adaptive development. VAL was historically reused/exposed, so this is not a blind independent validation; held remains closed. Applies to this registered profile, not all fallback methods.

### P27 deterministic seed bag / fixed regularization

[FULL5](p27-results.md), CI 50143410344 job 154621519690: three scorer heads (seeds 20261203/17/29, identical A matrices and parameters) had zero probability diversity and reproduced frozen 72/105/141, .369230769/.313318452; no conclusion about independently seeded encoders. Regularized head 59/84/154, .331460674/.284375. Its fold-F1 population SD .090657 vs frozen .102124 is merely descriptive (n=5), with lower F1. Neither arm passes strict .372; no new VAL/held, adaptive TRAIN. Historical P25 TRAIN win and P26 separate exposed VAL retained without conflation.


## ФИНАЛЬНЫЙ ВНЕШНИЙ ЗАМЕР — P58

Замер не проведён: доступные hash-overlap сравнения нулевые, но prereg P55 требует доказанных lineage, прав и совместимого gold; полное покрытие AI250 claims тоже не установлено. Открытие только для хеш-экспорта (P58), содержимое не отображалось; VAL/HELD/AI250: 150/351/250. Матриц внешнего замера нет; нельзя заявлять доказанное неиспользование. Исторический HELD потенциально раскрыт, split создан в середине разработки; влияние на обучение не доказано. [Полная квитанция и таблица](p58-final.md). Строка научрука: работы выполнены в полном объёме (задачи 1–5 ТЗ), цель достигнута по двум уровням из трёх, по третьему фактическое значение 0.369.
