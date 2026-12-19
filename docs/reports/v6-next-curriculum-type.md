# V6-C/T · Численные curriculum и per-type эксперименты после noise-first

> Редакционное уточнение нового стандарта (не изменение закрытого опыта):
> исторические VAL-selected значения этого отчёта — **selection-inflated**;
> их CI условны, не selection-corrected. Primary для новых studies — inner
> TRAIN CV → honest outer OOF → frozen final VAL. Старые runs/rules/results
> неизменны; [новая таблица и ограничения re-baseline](v6-contract40.md).

## Решение и границы вывода

**Study завершён. Один manual CI, attempt1; повторов ради лучшего результата нет.**
Из семи новых вмешательств только **RuFacts → gold-only** прошёл заранее
заданный практический порог **+0,005 абсолютного F1** относительно fresh control:

- SpanF1 **0,444444** против **0,436975**, Δ **+0,007470** (**+0,747 п.п.**).
- 95% whole-pair CI разности **[−0,105232; +0,122803]**, Holm15 **p=1,0**.
- tokenFPR **0,302177 [0,210540; 0,401670]**: point≤0,35, но верхняя граница
  не подтверждает population FPR≤0,35.
- Сохранён **исследовательский кандидат**, не доказанное устойчивое улучшение
  продукта. Default model/config не менялись; PR50 остаётся draft, held закрыт.

Нельзя написать «все технические рецепты не сработали»: один прошёл point
criterion. Нельзя и объявить победу curriculum: основной парный CI широк и
содержит ноль. После Holm15 **0 значимых F1-изменений и 0 FPR-изменений**;
тот же вывод при document-component sensitivity. Остальные шесть вмешательств
практический порог не прошли, но не объявляются доказанно вредными вообще.

## 1. Полная идентичность проспективного исследования

- [CI47521087736](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47521087736),
  **SUCCESS**, actual job145677383941, 33m39s,
  source **`a838d57ed92c284fb28fa7543d99e57d625d6ec0`**, attempt1.
- [Регистрация до dispatch](https://github.com/Igorr112323/Smarty_Chumkov/issues/28#issuecomment-7438154674),
  [prospective protocol](../v6-next-experiment-plan.md),
  [119source pins/parameters](../../data/v6_next_experiment_plan.json).
  Plan SHA `5238917b9c61f6973a718de2e8f484c6c9ba11282ae626f8e134de5749579101`.
- Noise47518532150 и preparation47520037661 были закрыты **раньше** этого fit;
  старые Phase-S/fixed-MT/V5-control receipts не переоткрывались.
- **10/10 arms** завершены; каждый с fresh fit и **exact independent-process
  refit**. Всего36отдельных компонентов в первом процессе/72с учётом повторов;
  не10повторных seeds и не72независимых quality evaluations.
- **1082 mechanical tests PASS, 0failed/0errors/0skipped**, четыре feature-meaning
  проверки PASS. Это authored fixtures, не semantic/held acceptance нового candidate.
  [Исходный публичный тестовый отчёт](v6-next-evidence/v6-next-experiment-feature-semantics.json).
- [Terminal receipt/no-repeat](../../data/v6_next_experiment_receipt.json),
  [полный неусечённый CI JSON](v6-next-evidence/v6-next-experiment.json),
  SHA **`86403995c7e49444db5890f1913059cd1e4af91fb160b50b9cc9e3a1ec14bff2`**.

Все quality numbers получены в CI. Локально — только проверка API/публичных
агрегатов, их SHA и редакционное форматирование; **никаких новых fits,
corpus inference, threshold selection или bootstrap draws**. Документационные/
UI/handback commits после a838d57 не становятся source этого эксперимента.

### Фактический объём, а не неоднозначное «+400»

Parent остаётся2584TRAIN. `generate(limit=1400)` ограничивает **source units**,
не число итоговых ответов:6973построенных microclaim pairs → **9557** lexical
training pairs/130587candidate rows. Аналогично head `limit=400` дал2001derived
pairs → **4585** head pairs/79989rows. Это ровно прежние Phase-S/cached источники,
не новая незарегистрированная data expansion. Original-policy **все четыре
контрольные матрицы точно воспроизведены**. Новый free-selected контроль имеет
тот же overall point; selected gate0 — другая допустимая policy observation,
не доказательство единственности/оптимальности параметров.

Gold-only551pairs/213spans =549RusHallu-origin+2safe existing mFAVA, с раскрытыми
C1/C1U/P1/coordinate derivatives. Это **не новые double-human labels**. В final
curriculum/gold/filter head использованы10085реальных cached candidate rows,
460positive, effective gold weight9939,723239. New human labels used=0,
A/B agreement=null. Held/reference membership/evaluator остаются прежними.

## 2. Все10arms: overall point и95% whole-pair CI

VAL150/49gold spans, frozen protocol1.0.0, type-agnostic greedy IoU≥0,5.
CI условны на обученных моделях/уже выбранных VAL policies. Порог включения —
ΔF1≥0,005 и point tokenFPR≤0,35, не статистическая мощность и не promotion.

| Arm | Span TP/FP/FN | SpanF1 [95%CI] | tokenFPR [95%CI] | ΔF1 vs fresh control | Point inclusion |
|---|---|---|---|---:|---|
| Fresh common control | 26/44/23 | 0.436975 [0.317757; 0.548394] | 0.298403 [0.220394; 0.384908] | — | reference |
| Gold-only HGB (control) | 21/35/28 | 0.400000 [0.274510; 0.520833] | 0.199129 [0.135426; 0.272214] | -0.036975 | нет |
| Gold-only GBT (control) | 20/47/29 | 0.344828 [0.227642; 0.460177] | 0.314078 [0.224147; 0.409629] | -0.092147 | нет |
| Synthetic6000 → gold | 21/34/28 | 0.403846 [0.277778; 0.523364] | 0.335849 [0.229968; 0.440914] | -0.033129 | нет |
| MT750 → gold | 19/34/30 | 0.372549 [0.247423; 0.491525] | 0.323077 [0.221856; 0.425990] | -0.064426 | нет |
| RuFacts → gold | 24/35/25 | 0.444444 [0.321429; 0.560748] | 0.302177 [0.210540; 0.401670] | +0.007470 | **PASS, research only** |
| All three sources → gold | 20/36/29 | 0.380952 [0.255814; 0.503823] | 0.333527 [0.229603; 0.438658] | -0.056022 | нет |
| Gold-heavy filtered800 | 18/32/31 | 0.363636 [0.236559; 0.486957] | 0.326270 [0.220598; 0.430712] | -0.073338 | нет |
| Common union features | 18/20/31 | 0.413793 [0.275862; 0.545455] | 0.207837 [0.116039; 0.302705] | -0.023182 | нет |
| Four separate scorers | 18/37/31 | 0.346154 [0.222222; 0.468085] | 0.203483 [0.139713; 0.274282] | -0.090821 | нет |

### Все четыре raw matrices, не смешивая их знаменатели

Порядок всегда **TP/FP/FN/TN**. У span TN/FPR **null**, не0. Fixed fragment-
candidate universe не равен всем возможным интервалам; его TN не переносится
в span metric. В полном JSON сохранены formulas/denominators/precision/recall.

| Arm | Span | Token | Pair-existence | Fixed-fragment-candidate |
|---|---|---|---|---|
| Fresh common control | 26/44/23/null | 1085/1028/434/2417 | 38/32/8/72 | 26/44/59/1245 |
| Gold-only HGB (control) | 21/35/28/null | 1041/686/478/2759 | 33/22/13/82 | 20/34/65/1255 |
| Gold-only GBT (control) | 20/47/29/null | 1048/1082/471/2363 | 35/31/11/73 | 20/47/65/1242 |
| Synthetic6000 → gold | 21/34/28/null | 1007/1157/512/2288 | 30/25/16/79 | 20/32/65/1257 |
| MT750 → gold | 19/34/30/null | 928/1113/591/2332 | 30/22/16/82 | 18/34/67/1255 |
| RuFacts → gold | 24/35/25/null | 1134/1041/385/2404 | 33/24/13/80 | 23/35/62/1254 |
| All three sources → gold | 20/36/29/null | 986/1149/533/2296 | 32/24/14/80 | 20/36/65/1253 |
| Gold-heavy filtered800 | 18/32/31/null | 893/1124/626/2321 | 28/22/18/82 | 18/32/67/1257 |
| Common union features | 18/20/31/null | 901/716/618/2729 | 25/13/21/91 | 18/20/67/1269 |
| Four separate scorers | 18/37/31/null | 817/701/702/2744 | 31/22/15/82 | 18/36/67/1253 |

### Каждый arm получил собственную operating point

Free type cuts+полный собственный pair-gate frontier, без old-F1/dev floor.
Три type-search phases, одинаковые caps32/global96/passes2; fixed90/10blend,
тот же structured decoder. Bounded alternating search, **не exhaustive joint
optimum**, и не независимая от selection оценка. Ниже **raw cut**: effective
cut=raw+margin0,01; −0,01 означает effective0, не некорректную вероятность.
Полные search curves/stability/predictions находятся в artifact.

| Arm | number cut | entity cut | addition cut | contradiction cut | scope cut | Pair gate |
|---|---:|---:|---:|---:|---:|---:|
| Fresh common control | 0.288722 | 0.600000 | 0.275298 | 0.289851 | 0.289851 | 0.000000 |
| Gold-only HGB (control) | 0.804102 | 0.019881 | 0.292799 | 0.292799 | 0.292799 | 0.000031 |
| Gold-only GBT (control) | 0.718869 | 0.214305 | 0.315997 | 0.289851 | 0.289851 | 0.004936 |
| Synthetic6000 → gold | 0.679754 | 0.214060 | 0.548868 | 0.603433 | 0.603433 | 0.043778 |
| MT750 → gold | 0.609585 | 0.692876 | 0.445231 | 0.558287 | 0.558287 | 0.150932 |
| RuFacts → gold | 0.718551 | 0.514049 | 0.379551 | 0.514049 | 0.514049 | 0.059704 |
| All three sources → gold | 0.581434 | 0.448439 | 0.596855 | 0.581434 | 0.581434 | 0.098807 |
| Gold-heavy filtered800 | 0.305798 | 0.819761 | 0.467823 | 0.483594 | 0.483594 | 0.000094 |
| Common union features | 0.269057 | 0.659113 | 0.788749 | 0.269057 | 0.269057 | 0.037854 |
| Four separate scorers | 0.776622 | 0.509900 | 0.277584 | -0.010000 | 0.289851 | 0.024942 |

## 3. Curriculum действительно последовательный, не переименованная смесь

Для каждого source:120raw-logistic CART trees только на pretraining source;
затем **три gold-only прохода** по одним551pairs/10085rows. Каждый проход
обновляет **bias и значения старых листьев**, добавляет40новых деревьев; итого
240. В continuation **0silver/synthetic/OOF rows**, gold×4, никакого replay или
VAL-selected checkpoint. Final gate и true-five-channel head обучены только
на том же gold551. Это boosting passes, не утверждение о SGD epochs BERT.

Matched gold-only GBT имеет ту же240tree capacity/schedule, но вообще без
silver; gold-only HGB отделяет влияние другого алгоритма. Хэш continuation
matrix у всех пяти sequential arms одинаков:
`df71ee6096923dbdfb306992d8e05bf2c5edbd66d94b9f65a26cd15cd8f46b94`.
Second process повторил **и models, и stage traces exactly**. Parity в traces
≤1,73e−15, существенно ниже заранее заданных1e−10.

| Arm | Active pretrain candidate rows | Старых leaf values изменено на gold pass1/2/3 | Gold train logloss pass1/2/3 |
|---|---:|---|---|
| Gold-only GBT (control) | 10085 | 883 / 1164 / 1459 | 0.183071 / 0.151492 / 0.125414 |
| Synthetic6000 → gold | 221300 | 952 / 1252 / 1541 | 0.263878 / 0.216738 / 0.183822 |
| MT750 → gold | 54958 | 856 / 1156 / 1433 | 0.263126 / 0.224037 / 0.189982 |
| RuFacts → gold | 8043 | 600 / 894 / 1191 | 0.272058 / 0.224755 / 0.188182 |
| All three sources → gold | 284301 | 843 / 1154 / 1439 | 0.261424 / 0.212298 / 0.178845 |

RuFacts имеет9560raw candidate rows:1517unknown с **weight0** исключены,
8043active. Короткие fact units **не** назначались IoU boundary-gold:
положительные targets — только содержательные anchor-containing clauses/whole
answer, остальные unknown; label0 — explicit negatives. На MT750weight0,20,
на RuFacts0,20, synthetic base0,35; gold×4 и positive boost заранее зафиксированы.
Падение TRAIN loss не заменяет downstream quality. Loss разных populations
до/после переключения сравнивать как одну однородную learning curve нельзя.

### Отдельная разрешённая смесь filtered800

800source-only очищенных constructed pairs:200clean+600single errors. Отбор
до результатов, без model-confidence/VAL screening; это **механическая
boundary/type purity, не human review**.551gold+800filtered,80%effective
candidate/pair-gate gold mass (observed candidate fraction0,7999999999999999),
gold-only head. F1 **0,363636**, против matched gold-only HGB **0,400000**;
paired Δ−0,036364 [−0,152454; +0,076007], Holm15p=1. Рецепт не включён,
но вред всех возможных отфильтрованных синтетик из этого не следует.

### Что именно улучшилось у RuFacts → gold

F1 gain обеспечен trade-off, не ростом всех компонентов: **TP26→24, FP44→35,
FN23→25**; precision0,371429→0,406780, recall0,530612→0,489796. Raw token
TP1085→1134, FP1028→1041; снижение span FP не означает снижение tokenFPR.
Ledger vs control: **6FN recovered /8TP lost /25FP added /34FP removed**.
Это coordinate-set transitions, не25/34независимых семантических исправления:
перемещение границы может одновременно добавить и удалить FP.

Все четыре curricula выше своего weaker matched gold-only GBT point, но
в основном сравнении с fresh common control только RuFacts пересёк+.005.
RuFacts vs GBT Δ+.099617 имеет nominal CI[+.005295;+.200000], nominalp=.045098,
**Holm15p=.676466**: не выдавать удобный comparator/uncorrected test за победу.
Тождественной GBT simultaneous-RuFacts-mixture control здесь не было, поэтому
разность с прежней Phase-S HGB смесью нельзя причинно приписать только schedule.

## 4. Настоящие раздельные scorer models: результат и важный router limit

Обучены **4отдельных lexical forests И4отдельных quality heads**, без shared-
forest fallback; общий pair-existence gate refit. У каждого семейства свой
feature projection и свободные cuts. Common-union comparator имеет весь102-
признаковый union+те же20real cached statistics+own refreshed risk (123head
features), а не урезанный контроль. Five channels сохранены как **3transformer-
derived+2lexical per-token**, не5нейронных сигналов и не выдуманные auxiliary0s.

| Family | Lexical features | Head features | Lexical TRAIN routed rows | Head TRAIN routed rows | Head positive rows | VAL routed rows |
|---|---:|---:|---:|---:|---:|---:|
| number | 66 | 87 | 32494 | 20661 | 2230 | 646 |
| entity | 71 | 92 | 14423 | 11163 | 1741 | 247 |
| unsupported_addition | 77 | 98 | 71003 | 44542 | 3805 | 1574 |
| contradiction | 78 | 99 | 12667 | 3623 | 1043 | 0 |

**Существенное ограничение, не спрятанное за overall F1:** из2467raw VAL
candidates **0попали в contradiction/scope route** input-only evidence router.
Соответствующие4-й scorer/head реально обучены (3623head rows,1043positive),
но **не были непосредственно задействованы на VAL**. Contradiction cut здесь
не идентифицируется данными; ни его значение, ни нулевой typed recall не
доказывают плохую выученную способность этого специалиста. Это bottleneck
проверенной hard-routing architecture, не опровержение всех per-type моделей.

Overall separate F1 **0,346154** vs common-union **0,413793**:
Δ−0,067639 [−0,198856;+0,066374], Holm15p=1. Относительно main control
Δ−0,090821 [−0,189089;+0,004552], Holm15p=.913454. Point inclusion нет;
значимое ухудшение после multiplicity correction также не доказано.
Проекции/регуляризация/effective sample sizes/hard routing меняются вместе:
это не чистая причинная оценка одного лишь числа моделей.

### Все per-type VAL measurements (тот же150pair cohort)

Детерминированный diagnostic mapping: temporal→number, omission→addition,
scope→contradiction. Gold span denominators12/5/22/10. Typed one-vs-rest
удаляет other-type spans/predictions **симметрично**. Поэтому суммы typedTP/FP
**не равны** untyped overall matrix: правильная локализация с другим predicted
type остаётся TP в product evaluator, но не в typed diagnostic. Original seven-
type FN/FP coordinate tables также сохранены в полном JSON; matcher не менялся.

| Arm | Typed group | TP/FP/FN | Typed SpanF1 | Typed tokenFPR |
|---|---|---|---:|---:|
| Fresh common control | number | 7/15/5 | 0.411765 | 0.103887 |
| Fresh common control | entity | 2/2/3 | 0.444444 | 0.025790 |
| Fresh common control | unsupported_addition | 7/37/15 | 0.212121 | 0.188508 |
| Fresh common control | contradiction | 0/0/10 | 0.000000 | 0.000000 |
| Gold-only HGB (control) | number | 5/1/7 | 0.555556 | 0.016659 |
| Gold-only HGB (control) | entity | 2/13/3 | 0.200000 | 0.068844 |
| Gold-only HGB (control) | unsupported_addition | 7/28/15 | 0.245614 | 0.142176 |
| Gold-only HGB (control) | contradiction | 0/0/10 | 0.000000 | 0.000000 |
| Gold-only GBT (control) | number | 5/9/7 | 0.384615 | 0.090930 |
| Gold-only GBT (control) | entity | 1/9/4 | 0.133333 | 0.052205 |
| Gold-only GBT (control) | unsupported_addition | 7/36/15 | 0.215385 | 0.176925 |
| Gold-only GBT (control) | contradiction | 0/0/10 | 0.000000 | 0.000000 |
| Synthetic6000 → gold | number | 6/12/6 | 0.400000 | 0.155021 |
| Synthetic6000 → gold | entity | 2/8/3 | 0.266667 | 0.056780 |
| Synthetic6000 → gold | unsupported_addition | 5/22/17 | 0.204082 | 0.121735 |
| Synthetic6000 → gold | contradiction | 0/0/10 | 0.000000 | 0.000000 |
| MT750 → gold | number | 6/14/6 | 0.375000 | 0.167746 |
| MT750 → gold | entity | 0/2/5 | 0.000000 | 0.022047 |
| MT750 → gold | unsupported_addition | 5/26/17 | 0.188679 | 0.139677 |
| MT750 → gold | contradiction | 0/0/10 | 0.000000 | 0.000000 |
| RuFacts → gold | number | 6/8/6 | 0.461538 | 0.085609 |
| RuFacts → gold | entity | 1/7/4 | 0.153846 | 0.051789 |
| RuFacts → gold | unsupported_addition | 7/30/15 | 0.237288 | 0.183057 |
| RuFacts → gold | contradiction | 0/0/10 | 0.000000 | 0.000000 |
| All three sources → gold | number | 6/16/6 | 0.352941 | 0.166127 |
| All three sources → gold | entity | 1/5/4 | 0.181818 | 0.045549 |
| All three sources → gold | unsupported_addition | 6/22/16 | 0.240000 | 0.112650 |
| All three sources → gold | contradiction | 0/0/10 | 0.000000 | 0.000000 |
| Gold-heavy filtered800 | number | 7/17/5 | 0.388889 | 0.206849 |
| Gold-heavy filtered800 | entity | 0/1/5 | 0.000000 | 0.016223 |
| Gold-heavy filtered800 | unsupported_addition | 5/20/17 | 0.212766 | 0.096525 |
| Gold-heavy filtered800 | contradiction | 0/0/10 | 0.000000 | 0.000000 |
| Common union features | number | 8/14/4 | 0.470588 | 0.153864 |
| Common union features | entity | 2/3/3 | 0.400000 | 0.027870 |
| Common union features | unsupported_addition | 3/8/19 | 0.181818 | 0.033841 |
| Common union features | contradiction | 0/0/10 | 0.000000 | 0.000000 |
| Four separate scorers | number | 5/3/7 | 0.500000 | 0.021981 |
| Four separate scorers | entity | 2/5/3 | 0.333333 | 0.032654 |
| Four separate scorers | unsupported_addition | 6/34/16 | 0.193548 | 0.160799 |
| Four separate scorers | contradiction | 0/0/10 | 0.000000 | 0.000000 |

Числовой typed F1 у separate scorer выше control point (.500000 vs .411765),
но это малый12gold denominator и trade-off TP7→5/FP15→3. Typed measurements
описательные: отдельная per-type multiplicity/CI family здесь не регистрировалась.
Не объявлять type-wise significance и не собирать после просмотра VAL новый
«лучший hybrid» из выбранных специалистов без нового проспективного протокола.

## 5. Uncertainty: все15пререгистрированных сравнений, не только удобные

20 000общих whole-pair bootstrap draws, seed20261203. Все spans/tokens одной
пары переносятся вместе. Primary15SpanF1 tests; separate secondary15tokenFPR
tests, Holm-FWER0,05 внутри каждой семьи.95%percentile CIs ниже **номинальные**,
Bonferroni simultaneous95%intervals и centered bootstrap p/SE/MDE/zero-denominator
counts доступны в raw JSON. Во всех15сравнениях zero-denominator draws=0.

| Сравнение | ΔSpanF1 [95%paired CI] | Holm15 p(F1) | ΔtokenFPR [95%paired CI] | Separate Holm15 p(FPR) |
|---|---|---:|---|---:|
| Gold-only HGB (control) vs Fresh common control | -0.036975 [-0.158249; 0.084920] | 1.000000 | -0.099274 [-0.190709; -0.010736] | 0.437478 |
| Gold-only GBT (control) vs Fresh common control | -0.092147 [-0.212279; 0.029852] | 1.000000 | +0.015675 [-0.090643; 0.123379] | 1.000000 |
| Synthetic6000 → gold vs Fresh common control | -0.033129 [-0.132707; 0.062734] | 1.000000 | +0.037446 [-0.092161; 0.163823] | 1.000000 |
| MT750 → gold vs Fresh common control | -0.064426 [-0.172533; 0.041635] | 1.000000 | +0.024673 [-0.099686; 0.147889] | 1.000000 |
| RuFacts → gold vs Fresh common control | +0.007470 [-0.105232; 0.122803] | 1.000000 | +0.003774 [-0.096211; 0.101594] | 1.000000 |
| All three sources → gold vs Fresh common control | -0.056022 [-0.166749; 0.053294] | 1.000000 | +0.035123 [-0.090590; 0.161184] | 1.000000 |
| Gold-heavy filtered800 vs Fresh common control | -0.073338 [-0.175059; 0.023331] | 1.000000 | +0.027866 [-0.095940; 0.150652] | 1.000000 |
| Common union features vs Fresh common control | -0.023182 [-0.135258; 0.085805] | 1.000000 | -0.090566 [-0.207901; 0.029819] | 1.000000 |
| Four separate scorers vs Fresh common control | -0.090821 [-0.189089; 0.004552] | 0.913454 | -0.094920 [-0.171199; -0.025687] | 0.188991 |
| Synthetic6000 → gold vs Gold-only GBT (control) | +0.059019 [-0.037070; 0.158315] | 1.000000 | +0.021771 [-0.093641; 0.139554] | 1.000000 |
| MT750 → gold vs Gold-only GBT (control) | +0.027721 [-0.069308; 0.124740] | 1.000000 | +0.008999 [-0.107113; 0.126809] | 1.000000 |
| RuFacts → gold vs Gold-only GBT (control) | +0.099617 [0.005295; 0.200000] | 0.676466 | -0.011901 [-0.088301; 0.059920] | 1.000000 |
| All three sources → gold vs Gold-only GBT (control) | +0.036125 [-0.064419; 0.140289] | 1.000000 | +0.019448 [-0.091448; 0.134125] | 1.000000 |
| Gold-heavy filtered800 vs Gold-only HGB (control) | -0.036364 [-0.152454; 0.076007] | 1.000000 | +0.127141 [-0.004151; 0.253956] | 0.700015 |
| Four separate scorers vs Common union features | -0.067639 [-0.198856; 0.066374] | 1.000000 | -0.004354 [-0.126477; 0.115590] | 1.000000 |

Document sensitivity:131known-document components, seed20261204, те же20 000
cluster draws. Для RuFacts vs fresh control ΔF1+.007470,
CI **[−.108953;+.122908]**, Holm15p=1. Для обеих metric families0Holm-significant
изменений, как и при pair bootstrap. Компоненты описывают известные связи,
не доказывают отсутствие неизвестного donor/domain overlap.

Observed paired F1 MDE80 **.137773–.189365** (Wald/local-shift, по15comparisons);
это covariance-dependent approximation, не universal power bound. Порог
+.005 существенно меньше; нельзя превращать широкий CI в equivalence/no-effect
или объявлять его evidence of target achievement.

**Граница применимости:** final trained models/VAL-selected policies/нынешние
labels фиксированы. CI не включает training randomness, model/policy selection
optimism, annotation uncertainty или domain shift. VAL многократно использован:
результат exploratory/descriptive, не independent held assessment. Номинальные
FPR reductions у gold-only HGB и separate scorers не проходят separate Holm15.

## 6. Новая human TRAIN-разметка и следующий шаг

Новая250input cohort готова, но **human labels0/agreementnull**.125controlled
новых ответов+125natural upstream RAG-after-MT,250unique documents, TRAIN-only,
prior source/MT exposure раскрыт. Это не250native human-written answers и не
расширение независимой VAL. Пакеты без model predictions и without intended
labels, одинаковый SHA-locked состав/guide и разный A/B порядок.

- [Готовый handoff с artifact/ZIP/cohort/guide SHA](../annotation/new-gold-v6-handoff.md).
- [Guide](../annotation/new-gold-v6-guide.md), [strict schema](../annotation/new-gold-v6.schema.json),
  [приоритетная ассимиляция](../annotation/new-gold-v6-assimilation.md).
- Real-Chrome authored UI CI47522531029 SUCCESS: Unicode, strict download/import,
  resume, explicit clean/uncertain и отсутствие сетевых обращений. Это не human review.
- Separate handback dispatcher `component=new-human-v6` готов, [transport schema](../annotation/new-gold-v6-transport.schema.json)
  и source/ZIP/manifest guards проверены PR CI47523601665@4ba854a, SUCCESS
  (clean/full Python3.10/3.11 и browser job). **Реальный handback не запускался**:
  нет supplied human files/IDs/record. Не сочинять seals/reviewer independence.

### Рекомендация без автоматического нового эксперимента

1. **Первый приоритет — реальные независимые A/B250passes и полный арбитраж.**
   Импорт создаёт candidate TRAIN sidecar; human evidence выше weak labels,
   но admission только отдельной audit/approval процедурой. Старый review200
   не засчитывается новой разметкой, uncertain не становится clean.
2. RuFacts→gold сохранить по point rule как **единственного нового research
   candidate**, с точными model/policy/recipe SHA этого run. Не смешивать его
   заново с Phase-S combined и не повторять selection ради более красивой точки.
3. После фактических human labels отдельно зарегистрировать matched fresh
   control/+human, уточнённый curriculum и prospective evaluation budget.
   Для router изучать input-only coverage/soft routing на новой честной разметке;
   **не** включать gold type, pair IDs или VAL-specific exceptions в inference.
4. Independent final evaluation и held — только после отдельной явной
   авторизации/freeze. [Stage2point+CI template](../templates/stage2-quality-with-ci.md)
   готов, future held placeholders остаются **не измерено**, не0.

Нынешний technical report **не устанавливает architecture ceiling**. Он
фиксирует один небольшой положительный, но неубедительный point result и
неулучшившиеся рецепты с открытой неопределённостью. Whole-product acceptance
не достигнута: новые candidates не проходили end-to-end integration/speed/
blind/held контроля; прежние runtime speed blockers остаются. Default модели
не заменены. [Полное НТО-досье архитектур/данных/признаков](negative-results.md)
сохраняет прежние negative experiments и отдельно этот qualified point candidate.

## 7. Evidence retention и no-repeat

Artifact **15934316910**, `v6-next-curriculum-type-study`, **99 506 453bytes**,
[GitHub artifact](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47521087736/artifacts/15934316910),
GitHub archive digest
`bf886425f6bacdd3c5ac8595e1a8d2f4671d04910b20f58e54a00e109d9e5268`,
retention до **2027-03-05T12:42:28Z**. Куратору сохранить research artifacts до
expiry: models, independent-repeat outputs, exact matrices+row orders, every
selected/fixed prediction, all search curves, paired counts/draw weights/cluster
membership, dependencies/unit.xml. В Git — только public aggregates/receipt,
не99MBweights/matrices и не private texts. Здесь этот artifact не скачивался.

Terminal receipt блокирует повтор **до** plan/matrix/corpus access. Новая
human tooling/doc evolution не переписывает119prospective source pins и не
меняет provenance завершённой кампании. Не делать favorable rerun/PR merge/
model promotion/held opening как часть закрытия этого исследования.
