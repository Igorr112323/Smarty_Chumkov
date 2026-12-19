# V6 — доклад куратору: финальная кампания

**Конечная разрешённая кампания завершена; цель не достигнута.**
Все250 AI-assisted silver annotations допущены, silver и настоящий nested stack
оценены, одна конфигурация `stack_gbm` окончательно переобучена и заморожена,
затем выполнен один новый финальный VAL. **F1 0.324786 [0.207547; 0.440678]**
при **tokenFPR 0.452830 [0.343919; 0.556159]**: обе point-цели .50/.40 не
выполнены. Это ветвь **B: VAL<.45**, а не приёмка продукта. Held закрыт,
runtime не продвинут. Завершён именно перечисленный конечный протокол, не
«все возможные ресурсы машинного обучения».

[Итоговая metadata-квитанция](../../data/v6_final_campaign/completion-receipt.json)
связывает unchanged CI reports/artifacts, frozen config/policy и SHA этого доклада.

[Полномочия](../../data/v6_final_campaign_authorization.json) ·
[последовательность](../protocol/v6-final-continuation.md) ·
[численный протокол](../protocol/v6-final-numerical.md) ·
[численные SHA/параметры/бюджеты](../../data/v6_final_numerical_plan.json).
Использованная численная регистрация SHA
`db9538b2494091c8899398653fe2ae56c6ebee3bd6f97932333b53828096ca38`;
initial registration SHA
`a3b9864df3f4cba7dd4fffe0fc77128d4870b9fbe02cde2a8b4e209be4591e80`
сохранён отдельно. Работа только на текущей Arena-ветке; без merge, deployment и runtime promotion.
Последовательность выполнена по исходному полномочию, без нового согласования;
это не разрешение на дальнейшие эксперименты, held или promotion.

## 1. Что уже доказано, а что не следует из зелёного CI

- Exact исходные TRAIN payloads восстановлены в47636261727; целиком совпали
  SHA и bytes четырёх payloads. Этот replay и закрытые SELECT/QC не повторяются.
- QC47638961113:18fresh+18independent-process exact bundles, retained0refits.
  Исправление1300 synthetic labels — измеренный **нулевой training effect**
  в зафиксированном learner interface, не пропущенная работа. Отдельный эффект
  девяти endpoint-правок evaluation reference не называется приростом модели.
- AI250: A250→CI seal→архив; затем B250 другим порядком/answer-first→CI seal→
  архив; лишь затем сравнение и75 explicit source-rechecked разрешений.
  [Arbitration47650283391](v6-final-evidence/arbitrate.json) SUCCESS.
- [Первоначальные численные fixtures47652047037](v6-final-evidence/numerical-fixtures.json):
  **69PASS,0failed/errors/skipped**, без десериализации corpus/VAL/held. Это
  тесты механики, не detector quality. Часть искусственных тестов действительно
  обучает estimators и проверяет независимый subprocess: общее шаблонное поле
  `model_operations_performed:false` в неизменённом CI JSON относится к
  отсутствию **корпусных** операций, а не к отсутствию fixture-estimator calls;
  это уточнено в [initial receipt](../../data/v6_final_campaign/numerical-fixtures-initial-receipt.json).
- Фактический [no-fit47652188775](v6-final-evidence/silver-preflight.json):
  **all250 admitted**,18base populations,18future nested-population exclusions,
  ноль model fits/inference/OOF metrics/VAL/held. Retired125old weak duplicates,
  remaining625не добавлены; gold551/213 не заменён silver.
- После read-only source audit, до stack/freeze/VAL, исправлен **input-only JSON
  roundtrip** границ предложений/клауз; их arrays восстанавливаются в tuple sets
  тем же frozen helper перед final OOF-development selection. Decoder, scores,
  параметры, labels, folds и fit budgets не менялись. Initial plan404pins и
  его69-test SUCCESS сохранены byte-for-byte; новая регистрация407pins требует
  равенства всех прежних научных полей и42AST identities. Silver18fit bundles
  в памяти не затрагивались и не повторялись. [Amendment и coverage gap](../protocol/v6-final-numerical-serialization.md).
- [Amended fixtures47654571802](v6-final-evidence/numerical-fixtures-serialization.json):
  **74PASS,0failed/errors/skipped**, в том числе точный JSON prediction roundtrip
  двух независимых spans. Это не74корпусные quality tests и не повтор silver.
- [Silver47654004154](v6-final-evidence/silver.json): **18fresh+18exact**,
  principal increment отрицателен по point, CI включает0.
- [Nested stack47656167404](v6-final-evidence/stack.json): **54fresh+54exact base,
  12fresh+12exact meta**;18retained silver target bundles без refit. Шесть chains,
  в каждой ещё3component subfolds для meta-training; весь base→meta chain
  исключён из outer и policy-calibration components. In-sample pooled meta
  scoring **не использовался**. Положительный GBM point не подтверждён CI/Holm.
- [Final freeze47663197437](v6-final-evidence/freeze.json): **одна выбранная
  конфигурация**,3full eligible-TRAIN base bundles+1meta, каждый с независимым
  exact proof. Это не четыре выбора/попытки финальной модели. Final meta учится
  по base outer-OOF; final bases — по разрешённому TRAIN, не по VAL.
- [Final VAL47663928832](v6-final-evidence/val.json): **1frozen configuration,
  0fits,0search/rescue, labels/membership unchanged**,150pairs/49spans,
  131document/source components. GitHub `SUCCESS` здесь означает успешное
  исполнение/архивацию протокола, **не** quality PASS.

| Источник silver | Количество / результат | Ограничение |
|---|---|---|
| Полностью размеченный cohort |250пар,209positive/41clean,352spans | TRAIN-only, не новая evaluation выборка |
| Полностью совпавшие A/B span sets |175/250 | Совпадение стратегий, не accuracy |
| Расхождения / explicit arbitration |75/75разрешены | Исходные A/B не перезаписаны |
| Pair-binary agreement |.972 | Коррелированные стратегии одного AI |
| Token-binary agreement |.947891806,17598tokens | Не detector tokenFPR |
| Typed span agreement |exact symmetric F1 .752624;IoU≥.5 .818591 | Не F1 обученного детектора |
| Новые human labels / humanκ |0 / null | Независимая annotation quality не установлена |
| Типы итоговых spans |addition163,contradiction51,scope45,entity40,temporal34,number14,omission5 | Guide не менялся |

Финальный JSONL SHA:
`ed57c3d02548e730239876f9315a23c18779a2fc74b0478f1494c5b081977ce3`.
Обычные derived TRAIN files/artifacts разрешены; transport/key/storage gate
отменён навсегда. Тексты не публикуются в issue-комментариях. Замороженные guide
и `.gitignore` сохранены; старое cipher-only описание не восстановлено как gate.

В silver arm применён **sample weight .2 относительно gold1** к lexical scorer
и pair gate. Head получает только реальные пять каналов исходного parent,
не выдуманные silver tensors; refreshed lexical risk может косвенно менять его
вход. Все250 допущены до fold-local исключений: это не обещание наличия250 в
каждом fit. Из base/IDF/meta/calibration исключены полные известные source,
donor и ancestor keys целевых components. Exact weak125 заменены, остальные625
не добавлены. Winner/baseline сохраняют approved front TRAIN labels согласно
закрытому выбору; evaluation — один неизменённый human-origin QC gold551/213,
SHA `3f4a86cea1f8c32cd8cb3a1d528a56707abfdb099e45d12d0e85e812117736b8`.
Разница нового control с архивной QC-точкой не является изолированным эффектом
silver: matched silver−winner contrast и его CI представлены отдельно.

## 2. Метрики и неопределённость: разные знаменатели

Frozen evaluator1.0.0: inclusive Unicode offsets; однозначный greedy matching
по IoU≥.5, в порядке predictions. Primary — span F1=2TP/(2TP+FP+FN).
У span нет конечного negative-interval universe: **TN/FPR=null**, не0.
TokenFPR=FP/(FP+TN), whitespace tokens `\S+`, фиксированное правило покрытия
endpoint. Pair-existence и finite fragment-candidate уровни считаются отдельно;
их TN/FPR нельзя переносить в span metric. Type accuracy — отдельная величина.

Новая цель: **spanF1≥.50 при tokenFPR≤.40**. Правило финального запаса:
по OOF максимизировать feasible F1; предпочесть лучший≤.38 point, если потеря
не более.005 **абсолютного** F1, иначе явно объявить отсутствие запаса.
Search bounded, не доказательство глобального continuous optimum.

Новые CIs:20000 whole document/source-component draws (primary,seed20261204),
whole-pair sensitivity (seed20261203); paired delta CIs и Holm отдельно для
3silver и9stack contrasts, отдельно по двум endpoints. CIs условны на fits,
labels и policies; не включают annotation noise, повтор training/selection,
всё историческое multiple testing или перенос на другой домен. Для OOF
использованы551pairs/533components; для VAL150pairs/131components. Отдельный arm
имеет честные out-of-fit/out-of-calibration predictions, но последующий выбор
самого arm из6 и вся история development не становятся unbiased evaluation.

Раздельно представляются:
1. честный disjoint-policy outer OOF;
2. финальная **OOF-development** точка выбора config/cuts — selection-optimistic,
   не подмена первого показателя;
3. один frozen final VAL point+CI; это **исторически reused VAL150/49**, не
   untouched test и не held.

### Закрытая QC: все точки на неизменном QC-reference

| Arm | Span TP/FP/FN | F1 [component95%CI] | TokenFPR [component95%CI] | .50/.40 |
|---|---|---|---|---|
| Retained SELECT winner |81/146/132 |.368182 [.306604;.429908] |.397024 [.335399;.457462] |F1FAIL;FPRpointPASS,CIне гарантирует |
| Endpoint-QC |75/133/138 |.356295 [.294736;.417978] |.375893 [.313875;.436379] |F1FAIL;FPRpointPASS |
| Matched6000 BEFORE diagnostic |64/118/149 |.324051 [.261728;.387097] |.367188 [.304829;.427486] |F1FAIL;FPRpointPASS |
| Matched6000 AFTER |64/118/149 |.324051 [.261728;.387097] |.367188 [.304829;.427486] |F1FAIL;FPRpointPASS |

Principal AFTER−BEFORE: ΔF1=**0[0;0]**,ΔFPR=**0[0;0]**,Holm6p1.
All6000/1300 oracle:221300candidate rows,0binary-target changes,15400IoU-quality
changes; frozen synthetic learner не потребляет quality. Это не универсальная
эквивалентность исправленных и старых annotations.
Endpoint-QC−retained:ΔF1−.011887[−.045983;.021401],Holm6p.973451.
Отдельный reference-only эффект девяти правок на retained frozen predictions:
ΔF1−.004545[−.014286;0],Holm4p1. Новых fits у reference-only comparison нет.
[Все6training/4reference contrasts, raw и ограничения](v6-qc-evidence/ordinary-completed-selection-results.md).

### Новые silver / stack / freeze / VAL

Silver negative point сохранён: ΔF1(silver−winner)=−.0203465
[−.0619067;+.0210972], Holm3p=.999550; ΔtokenFPR=+.00639881
[−.0524772;+.0645197], Holm3p=1. Никакого confirmed silver gain или
статистически доказанного вреда вне этого протокола. Честные outer OOF FPR
у winner .415848, silver .422247, baseline .435640 **выше .40**: ограничение
калибровочного TRAIN fold не гарантирует его соблюдение на следующем fold.
Это не основание ослаблять gate, скрывать FPR или повторять подбор по outer
ошибкам. Финальный OOF-development point отдельно требует≤.40/.38 по
зарегистрированному правилу, но является selection-optimistic.

| Configuration | Honest outer spanTP/FP/FN | SpanF1 [component95%CI] | TokenFPR [component95%CI] | Point .50/.40 |
|---|---|---|---|---|
| `baseline` | 87/165/126 | 0.374194 [0.312775; 0.433841] | 0.435640 [0.376534; 0.493859] | F1FAIL / FPRFAIL |
| `silver` | 86/183/127 | 0.356846 [0.296942; 0.415094] | 0.422247 [0.363288; 0.478633] | F1FAIL / FPRFAIL |
| `winner` | 86/157/127 | 0.377193 [0.315784; 0.438182] | 0.415848 [0.357304; 0.473324] | F1FAIL / FPRFAIL |
| `stack_average` | 83/168/130 | 0.357759 [0.296804; 0.418103] | 0.404762 [0.346582; 0.462997] | F1FAIL / FPRFAIL |
| `stack_gbm` | 89/163/124 | 0.382796 [0.321838; 0.443548] | 0.434896 [0.373804; 0.493478] | F1FAIL / FPRFAIL |
| `stack_logistic` | 82/179/131 | 0.345992 [0.286316; 0.405567] | 0.429762 [0.371331; 0.487162] | F1FAIL / FPRFAIL |

### Все3silver contrasts — paired component bootstrap

| Contrast | ΔSpanF1 [paired95%CI] | Holm p | ΔtokenFPR [paired95%CI] | Holm p |
|---|---|---|---|---|
| `silver__vs__baseline` | -0.017347 [-0.058295; +0.023702] | 0.999550 | -0.013393 [-0.070122; +0.042314] | 1.000000 |
| `silver__vs__winner` | -0.020347 [-0.061907; +0.021097] | 0.999550 | +0.006399 [-0.052477; +0.064520] | 1.000000 |
| `winner__vs__baseline` | +0.002999 [-0.027548; +0.034863] | 0.999550 | -0.019792 [-0.061037; +0.020890] | 1.000000 |

### Все9nested-stack contrasts — paired component bootstrap

| Contrast | ΔSpanF1 [paired95%CI] | Holm p | ΔtokenFPR [paired95%CI] | Holm p |
|---|---|---|---|---|
| `stack_average__vs__baseline` | -0.016435 [-0.050173; +0.017075] | 1.000000 | -0.030878 [-0.086760; +0.023358] | 1.000000 |
| `stack_average__vs__silver` | +0.000912 [-0.037699; +0.039114] | 1.000000 | -0.017485 [-0.073049; +0.038094] | 1.000000 |
| `stack_average__vs__winner` | -0.019434 [-0.052654; +0.012573] | 1.000000 | -0.011086 [-0.060130; +0.036207] | 1.000000 |
| `stack_gbm__vs__baseline` | +0.008602 [-0.034449; +0.053379] | 1.000000 | -0.000744 [-0.056156; +0.054063] | 1.000000 |
| `stack_gbm__vs__silver` | +0.025949 [-0.017017; +0.068564] | 1.000000 | +0.012649 [-0.027031; +0.054243] | 1.000000 |
| `stack_gbm__vs__winner` | +0.005603 [-0.033983; +0.046097] | 1.000000 | +0.019048 [-0.040313; +0.078714] | 1.000000 |
| `stack_logistic__vs__baseline` | -0.028202 [-0.067853; +0.012074] | 1.000000 | -0.005878 [-0.064827; +0.053175] | 1.000000 |
| `stack_logistic__vs__silver` | -0.010855 [-0.043873; +0.021937] | 1.000000 | +0.007515 [-0.036622; +0.051604] | 1.000000 |
| `stack_logistic__vs__winner` | -0.031201 [-0.073878; +0.010917] | 1.000000 | +0.013914 [-0.042732; +0.072232] | 1.000000 |

### Финальный выбор и один VAL

Selected configuration: `stack_gbm`.
Frozen configuration SHA `a6a0c181f63ac44d62b31921043fe796f841cd2621693a529db08f35a5743b1e`; policy SHA `10fe9e2acc620c388fda93abda2ed7af196d6891108565b688a3c8d290f743e8`.

| Role | SpanTP/FP/FN | F1 [95%CI] | TokenFPR [95%CI] |
|---|---|---|---|
| Honest disjoint-policy outer OOF | 89/163/124 | 0.382796 [0.321838; 0.443548] | 0.434896 [0.373804; 0.493478] |
| OOF-development selected point — optimistic, NOT unbiased outer OOF | 87/141/126 | 0.394558 [0.331095; 0.456763] | 0.375893 [0.315390; 0.434641] |
| Single frozen final reused VAL | 19/49/30 | 0.324786 [0.207547; 0.440678] | 0.452830 [0.343919; 0.556159] |

#### Все6конфигураций: selected-within-configuration OOF-development points

| Configuration | SpanF1 | TokenFPR | CI status |
|---|---|---|---|
| `baseline` | 0.366516 | 0.379390 | Conditional CI только у итоговой точки выше;для остальных development points не измерен |
| `silver` | 0.366133 | 0.372693 | Conditional CI только у итоговой точки выше;для остальных development points не измерен |
| `stack_average` | 0.369458 | 0.286235 | Conditional CI только у итоговой точки выше;для остальных development points не измерен |
| `stack_gbm` | 0.394558 | 0.375893 | Conditional CI только у итоговой точки выше;для остальных development points не измерен |
| `stack_logistic` | 0.390909 | 0.394717 | Conditional CI только у итоговой точки выше;для остальных development points не измерен |
| `winner` | 0.394299 | 0.377604 | Conditional CI только у итоговой точки выше;для остальных development points не измерен |

Правило запаса **сработало**: лучшая hard≤.40 development F1=.3981693364;
лучшая≤.38 — .3945578231; loss=.0036115133≤.005. Выбран tokenFPR=.3758928571.
Это эмпирический запас на OOF-development, не гарантия на VAL/held: верхний
conditional OOF FPR CI=.434641, а фактический final VAL FPR=.452830. Пороги
после этого результата не менялись. Все6honest outer points выше .40FPR и
ни один не достигает .50F1; положительный GBM ΔF1=.005603 не подтверждён
paired CI [−.033983;+.046097], Holm9p=1.
VAL branch: `B_VAL_below_045_honest_Fund_wording`. Point targets met: `False`.

### Raw counts: разные определения не смешиваются

| Configuration / role | Span TP/FP/FN/TN | Token TP/FP/FN/TN | Pair-existence TP/FP/FN/TN | Finite-fragment-candidate TP/FP/FN/TN |
|---|---|---|---|---|
| `baseline` | 87/165/126/null | 4688/5855/2708/7585 | 127/121/68/235 | 87/164/315/5188 |
| `silver` | 86/183/127/null | 4360/5675/3036/7765 | 132/132/63/224 | 86/183/316/5169 |
| `winner` | 86/157/127/null | 4630/5589/2766/7851 | 125/117/70/239 | 85/156/317/5196 |
| `stack_average` | 83/168/130/null | 4304/5440/3092/8000 | 127/120/68/236 | 81/166/321/5186 |
| `stack_gbm` | 89/163/124/null | 4567/5845/2829/7595 | 131/120/64/236 | 89/163/313/5189 |
| `stack_logistic` | 82/179/131/null | 4326/5776/3070/7664 | 127/129/68/227 | 82/179/320/5173 |
| `OOF_development` | 87/141/126/null | 4399/5052/2997/8388 | 121/106/74/250 | 86/141/316/5211 |
| `final_VAL` | 19/49/30/null | 1083/1560/436/1885 | 33/34/13/70 | 19/49/66/1240 |

### Whole-pair bootstrap sensitivity — те же frozen points,не новый выбор

| Configuration / role | F1 [pair95%CI] | TokenFPR [pair95%CI] |
|---|---|---|
| `baseline` | 0.374194 [0.314928; 0.431535] | 0.435640 [0.376414; 0.495210] |
| `silver` | 0.356846 [0.299610; 0.414226] | 0.422247 [0.365408; 0.479367] |
| `stack_average` | 0.357759 [0.298901; 0.416309] | 0.404762 [0.347448; 0.462235] |
| `stack_gbm` | 0.382796 [0.322869; 0.442780] | 0.434896 [0.374612; 0.493354] |
| `stack_logistic` | 0.345992 [0.288414; 0.404041] | 0.429762 [0.373349; 0.486360] |
| `winner` | 0.377193 [0.316785; 0.436681] | 0.415848 [0.356486; 0.475183] |
| `OOF_development` | 0.394558 [0.332574; 0.455533] | 0.375893 [0.315838; 0.435177] |
| `final_VAL` | 0.324786 [0.212389; 0.436975] | 0.452830 [0.346268; 0.556032] |

### Exact raw resource identity

| Stage | CI / source | Manifest-listed files / bytes | Manifest SHA |
|---|---|---|---|
| silver-preflight | 47652188775 / `e544467ffc499ee25d81163947d991686222a630` | 58 / 96441921 | `9a0fd969ae74ca330accc861adf0e68366f3794a64e7cac533121486c38ba432` |
| silver | 47654004154 / `ae59756758736ddec6a9dbb85bff71be9f44714d` | 318 / 499890069 | `42b0bf1a442a8f3e8d7598c9e246b49b143bcdf21ed20d12e37ab04563ab4a55` |
| stack | 47656167404 / `72fc14b483e0e08722fbd1f6fda050d5eaf31ac5` | 924 / 1144504419 | `21f680e37667e3fdc50f91253721e7d16eb2dff749a05a8627901495fae6dc8b` |
| freeze | 47663197437 / `263f95bdb2a9fd6440d13d4b65f916651d8495ab` | 64 / 73869063 | `022b3b55a22004456c233ede39e4cb373a1223913b7043645aa395ac7c9d542f` |
| val | 47663928832 / `e49ccc244afaa1634d7d8bd66f9b88228e1041e3` | 5 / 10075533 | `df14b8a07a9eeac1fa196b45abacfe4e598a66d26994b3c0a4a9a530395b579f` |

Числа raw-ресурсов выше — из CI manifest,без самого manifest и позднего aggregate stage receipt;не размер сжатого artifact ZIP. Все matrices/row-orders/exclusion ledgers/models/draw weights сохраняются в raw artifacts,не добавляются в Git. Конфигурационные search cells доступны в соответствующем raw artifact;их label-conditional points не объявляются независимыми проверками или отдельными approved методами.


## 3. Точный инвентарь ресурсов и рычагов — без «исчерпано вообще всё»

| Ресурс / рычаг | Что фактически выполнено | Результат / граница |
|---|---|---|
| Approved parent |2584TRAIN/1940spans;150VAL/49 | Не новые human labels |
| Консервативная source-safe recipe reconstruction |Eligible parent946;gold551/213;533gold components | Старые непрозрачные donor sources исключены, не скрытая full-parent equivalence |
| Coordinate audit |14доказанных raw E→I;7TRAIN/5VAL pairs изменены | Исторический label-only VAL effect0;uncertain strings не исправлялись догадкой |
| Контролируемая синтетика |6000пар/6500spans,4template-domains/5styles | Не доказанная natural domain coverage |
| Fixed filtered800 |200clean+600single-error;800содержат200из1300поправок | Не заменяет все6000/1300 |
| QC proof / residuals |9TRAIN endpoint fixes+1300controlled fixes;63rows/69C1Ugroups восстановлены при exact replay |46text-offset+27overlap/type TRAIN residuals сохранены;59mismatch+32conflicts в audit не noise-rate |
| Weak RuFacts |1000пар,500positive/500negative;weights.1/.2/.3;unknown candidates weight0 | Fact units не IoU boundary gold;ограниченные права |
| Old MT sidecar |750weak TRAIN,weight.2 в закрытых опытах | Не human-RU gold;625не добавляются заново к winner |
| Natural silver replacement |125из250 — те же прежние weak MT inputs;125duplicates retired в actual CI | Не conflicting copies;remaining625не добавлены к winner |
| Controlled silver |125новых controlled answers от прежних gold TRAIN docs | TRAIN exposure;не независимый evaluation set |
| AI250 A/B+arbitration |250полностью разрешены;75source-rechecked discrepancies | Same-AI correlation;независимых humans0 |
| TRAIN microclaims |Fit-local units и vocabulary/donors regenerated;limit1400 — units,не pairs | Ни full-TRAIN vocabulary leakage в folds,ни invented head channels |
| TRAIN OOF hard-negative mining |Закрытая Phase-S arm |VAL-selected F1.382609,Δ−.054366,не uplift |
| Lexical families |context/fuzzy/phrase/IDF/all-four измерены в PhaseS и contract40 |В PhaseS все ниже control;OOF fuzzy point+.020304,CI содержит0 |
| Curriculum |Настоящие sequential pretrain→3gold-only leaf/bias updates+trees;10arms |RuFacts point+.007470 на reusedVAL,Holm15p1;не confirmed gain |
| Gold weight/source factorial |Contract40:19arms завершены,5point-feasible/14infeasible |Winner F1.372727 [.309795;.434968],FPR.398785 [.336511;.458989] на old reference |
| Per-type scorers |4отдельных forests+4heads;own feature projections |VALF1.346154 vs common-union.413793;contradiction route использован0раз — router limit |
| New silver250 increment |18fresh+18exact bundles,all250 admitted;fold-local ancestor exclusions |F1.356846;Δ−.020347[−.061907;+.021097],Holm3p≈1;FPR.422247FAIL |
| Genuinely nested stack |54fresh+54exact base,12fresh+12exact meta;mean/logistic/GBM |GBM F1.382796,Δ+.005603[−.033983;+.046097],Holm9p1;FPR.434896FAIL |
| Final train/freeze/VAL |1configuration;3eligible-TRAIN bases+1meta+exact proofs;then1VAL |F1.324786[.207547;.440678],FPR.452830[.343919;.556159];обе целиFAIL;без rescue |
| Historical dossier |42строки:18conservative mappings/24unmeasured |Не42из42 exact honest rebaselines |
| Pooled adapters |2разные MLP;8393sampled TRAIN candidates/3265positive |Frozen encoder;β0 лучший,не full-encoder fine-tune |
| Большая177M база |177853440params;3heads×3alpha,460203349-byte bundle |0gain vs matched tiny2;speed/license не пройдены |
| Genuine paired verifier |18428selected TRAIN rows/18496windows;767497trainable last-block+CLS params;126encoded-input conflicts quarantined |Real tensors changed/exact repeat;active F1.420168 vs.436975control,не принят |
| V5 head/selector registry |12recoverable rows/11distinct learned models;9fresh forests+independent exact;45blend cells |Floor bug и native lexical own-cuts correction раскрыты;не новый uplift |
| V5 selective decoding |106unique policies,53+53 для2controls |0наблюдаемых FN restored в этой сетке;не architectural ceiling |
| Speed repair |Реальные same-weight compiled/batching/forest attempts |Ни current1k gate,ни cold50k полностью не закрыты |
| Independent new human gold / exact historical42 / clean per-feature LOFO / independent held |**Не выполнены** |Не заполнять нулями,не считать исчерпанными ресурсами |

Полные неусечённые таблицы и CIs всех измеренных rows:
[contract40,19arms](v6-contract40-evidence/completed-selection-results.md),
[historical42 join,18mapped/24unmeasured](v6-contract40-evidence/completed-historical.json),
[Phase-S13arms и11новых point-negative contrasts](v6-parallel-front.md),
[Phase-S component/pair CIs и Holm11](v6-next-noise.md),
[curriculum/per-type10arms и15contrasts](v6-next-curriculum-type.md),
[первый честный gold-OOF aggregate](v6-oof-aggregate.md),
[V5 learned/selector/boundary/speed dossier](model-session-v5-summary.md),
[negative-results ledger](negative-results.md).
Исторические VAL-selected points **selection-inflated**, CIs conditional; новые
OOF controls отличаются source population/augmentation/threshold budget, так
что разность с historical VAL не является чистым threshold-bias experiment.

## 4. ТЗ: evidence-bound функциональная инвентаризация

| Требование | Доказательство | Статус / не переносить на новый research model |
|---|---|---|
| Вход документ+ответ(+необязательный question); ответ и ошибочные fragments |Public `verify`/`verify_model`,frozen evaluator;отдельные pair/span/token/finite-candidate matrices |Реализовано;не гарантия всех ошибок и не targetF1≥.50 |
| Границы/типы/confidence |Inclusive Unicode slices;7annotation types;separate type_accuracy |Span match type-agnostic,поэтому32/32 не100% typed accuracy;новая stack risk не откалибрована как probability-of-correctness |
| `ai_share` calibration |[CI47249260028](../../data/share_calibration_evidence.json):lexical synthetic-mixture max error.05,source-group LOO0,exact independent repeat |Оценка source-mixture в authored calibration contract,**не детектор авторства AI**;model estimator experimental/not shipped |
| Semantic authored32/32 |[V5 frozen control47491083237](model-session-v5-summary.md):clean8/8,error24/24;ранние lexical/model controls тоже32/32 |Historical frozen runtime PASS;не новый250 annotation accuracy,не held и **не acceptance нового final V6 research config** |
| Lexical / model speed |[V5 full timings](model-session-v5-part4.md),[V4 timings](model-session-v4-results.md) |Model warm1k иcold50k FAIL;warm1k≠50k;новая research stack не benchmarked |
| CLI/Python/API/UI/offline delivery |[Actual delivery47478725241](model-session-v4-results.md),[V5 network-denied clean-extraction CLI](model-session-v5-summary.md);SHA-bound external head/encoder |Historical runtime engineering evidence;новый финальный training artifact не production delivery |
| Distribution / Windows |Historical delivery artifact15915538146/110362015bytes;Windows publication#25 paused403 |Source ZIP не равен total external-weight footprint;новый EXE/deployment не выполнен |
| Пять token features |[Определения и meaning tests](stage1-materials.md#2-актуальные-пять-каналов-и-их-влияние):document attention share,normalized entropy,cosine,token-specific overlap,local uncertainty |**3transformer-derived+2lexical**,не5нейронных;4summary stats/channel;все окна ответа;meanings≠causal contribution |
| CI/SHA/reproducibility |407pinned source/data/cache files;42unchanged scientific AST identities;portable predictor parity;independent exact refits;raw orders/counts/draws |Механика отдельно от quality/speed PASS;74authored tests не независимая корпусная оценка |
| Annotation browser / CSP |[Incident47545206803 и diagnostic47546249257](../../data/v6_authored_browser_incident.json) |4browser tests/1CSP unsafe-eval harness failure;поздний green безfix не ремонт;CSP не ослаблялась |
| Rights / scope |Approved derived TRAIN research scope;RuFacts restrictions;RAGTruth underlying/MT terms;mFAVA license/guide unresolved |Нет blanket redistribution/license clearance;existing safe2mFAVA не разрешение новых imports |

Уже измеренные speed values относятся к конкретным source/runtime, а не к
новому статистическому blend. В delivery47478628248 lexical warm1k12.455073ms/
cold50k58.367069ms; это **старый** PASS и не право объявить нынешний speed gate
зелёным. Например V5 combined model warm1k48.671961ms,
cold50k1.822888524s — FAIL исходных25ms и session30ms/cold1s gates. Инициализация
измерена отдельно, но не вычитается из cold timer. Ни PASS длинного сценария,
ни маленький source ZIP не доказывают passing short latency или footprint всех
внешних весов. Последний архивный benchmark47538403753 также **не проходит
lexical/model speed** ([зафиксированный статус](v6-contract40.md));
его failing1k timing не превращается в measured cold50k. Нового50k benchmark в
этой численной кампании нет. Процент оригинальности текста отчёта не измерялся.

## 5. Финальное решение, qualified held forecast и обе ветви

### Фактическое решение: B — VAL<.45

Последовательность завершена без нового согласования и без дополнительных
научных рычагов. Новый final VAL F1=.3247863248, tokenFPR=.4528301887:
**F1≥.50 FAIL, tokenFPR≤.40 FAIL**, также F1<.45. Span precision=.2794117647,
recall=.3877551020;19matched spans,49false positives,30missed gold. Pair-existence
recall=.717391 не подменяет span recall/F1; тип правильно определён у13из19
matched spans, type_accuracy=.684211 — не «32/32 на новом корпусе».

Silver gain не подтверждён; его отрицательный point также не доказывает
универсальный вред silver. Stacking дал небольшой положительный GBM F1 point,
но нет Holm-significant gain и outer FPR выше лимита. Final development choice
тоже не достиг.50; его≤.38FPR запас не перенёсся на VAL. Нельзя назвать разницу
между двумя выборками чистой оценкой threshold-selection bias. После VAL нет
повторных fits, порогов, label repair, второго candidate или promotion.

**Формулировка для Фонда:**

> Цель исследовательской кампании — spanF1≥0.50 при tokenFPR≤0.40. В одном
> финальном CI-контроле заранее замороженной `stack_gbm` на исторически
> использовавшейся VAL150/49 получены F1 **0.324786**, условный95% интервал по
> документным/source components **[0.207547;0.440678]**, и tokenFPR **0.452830**
> **[0.343919;0.556159]**. Цель не достигнута; интервал не является независимой
> held-out сертификацией. Span precision0.279412 / recall0.387755 показывают
> незакрытый FP/FN trade-off. Качество на закрытом held не измерялось.
>
> Выполнен конечный зарегистрированный объём: закрытая QC18fresh+18exact,
> all250AI-assisted TRAIN annotations с75reasoned discrepancy resolutions,
> silver18fresh+18exact, genuinely nested54fresh+54exact base и12fresh+12exact
> meta, одно final TRAIN обучение конфигурации с exact proofs и один final VAL.
> Новых независимых human labels0. Нулевой QC training effect и отрицательные/
> неподтверждённые effects сохранены. Исторические42строки — лишь18conservative
> recipe mappings и24не rebaselined; чистая five-feature LOFO, независимая новая
> human оценка, held quality и незакрытые speed/browser задачи не объявляются
> выполненными. Это отрицательный результат заданного протокола, не доказанный
> архитектурный потолок и не «исчерпаны все возможные ресурсы».

### Ветвь A — если бы final VAL была≥.45: только будущий held-control plan

Условие **не наступило**. Даже.45≤F1<.50 не исполняет target.50, а отдельно
нужен tokenFPR≤.40. Никакая из этих точек сама не даёт права открыть held.
Сохраняемый план без исполнения:

1. Не менять выбранные weights/policy/data/source SHA после final VAL; не
   выбирать другую конфигурацию по её ошибкам.
2. Только после отдельной команды куратора зарегистрировать однократный
   protected held CI: exact frozen configuration, access log, current source,
   no-fit/no-selection/no-rescue и неизменный evaluator. Held351/248 — лишь
   прежняя manifest-структура, не новые прочитанные тексты или метрики.
3. В этом отдельно разрешённом контроле выдать aggregate raw matrices и
   pair/component CIs vs.50/.40; не использовать отдельные ошибки для tuning
   или пересмотра gold. Его outcome, licence/speed/browser и delivery gates
   рассматривать отдельно от зелёного статуса research workflow.

### Ожидаемый held диапазон — только сценарий для планирования

**Рабочий экспертный сценарий, не результат и не статистический prediction
interval:** spanF1 примерно **.20–.45**, tokenFPR примерно **.30–.60** при
сопоставимом составе/правиле разметки. Основание — наблюдённые в CI honest OOF
и final reused-VAL points/условные интервалы, не fit прогнозной модели и не
расчёт по held. Это качественное округлённое ожидание, а не ещё один численный
эксперимент; ему не приписываются95%coverage, вероятность успеха, потолок.45
или гарантия FPR.40. Доменный/annotation shift и prior adaptive exposure могут
вывести реальное значение за обе границы. **Надёжно обещать .50/.40 на held
оснований нет; сами held metrics остаются null/unmeasured.**

### Exposure, сбои и незавершённые требования не стираются

- Это **одна новая финальная VAL в этой кампании**, не первый в истории доступ
  к VAL. [Отдельная закрытая OOF/VAL кампания](v6-oof-aggregate.md) уже имела
  OOF47531723018:selectedF1.339207 vs.359712control, Δ−.020505
  [−.082006;+.042095], Holm7p1; historical final VAL47537915308:selectedF1.315789
  [.193548;.431818] vs.343434control, Δ−.027645[−.146668;+.098928]. Эти старые
  результаты не смешиваются с новым47663928832 и не повторялись.
- Принудительно отменённый legacy PR-run47635612364 успел восстановить
  TRAIN/VAL и начать development fits; его `val.json`/outputs не декодировались
  и не использовались для выбора. [Инцидент](../../data/v6_automatic_legacy_PR_scope_incident.json)
  остаётся; cancellation не возвращает zero-exposure.
- [Exact-full-head metadata audit](../../data/v6_final_campaign/numerical-continuation-legacy-PR-audit.json)
  относится к указанному created-window и головам, не к отсутствию инцидентов
  во всей истории. Неполный unbounded REST-count и прежние short-SHA проверки
  не выдаются за полный audit.
- Исходные FAIL SELECT47545219874, QC-preflights47564905803/47568258964,
  plaintext fixtures47635608231/47635764464, ordinary fixtures47637202773,
  browser47545206803 сохранены в соответствующих receipts/negative ledgers.
  Поздние исправления/green CI не превращают их в первоначальные успехи.
- Input-only JSON serialization correction, initial69fixture coverage gap,
  unchanged original plan и новые74fixtures явно зарегистрированы; ни один
  закрытый корпусный этап для этой поправки не повторялся.
- Speed red и CSP harness cause не закрыты; новый research final не проходил
  semantic32/offline-delivery/speed qualification. Held закрыт, PR50 остаётся
  OPEN/DRAFT, main не merged, deployment/runtime promotion отсутствуют.

## 6. Исторические42: полный явный статус строк


Из неизменённого `completed-historical.json`; historical points selection-inflated,
mapping означает только консервативную реконструкцию recipe на другой популяции.
Наличие нескольких mappings к одному arm не означает столько новых независимых fits.

| Historical ID | Prospective mapped arm | Статус |
|---|---|---|
| `PhaseS/original_reference` | `common_control` | Conservative recipe mapping, **не exact refit** |
| `PhaseS/coordinate_control` | `common_control` | Conservative recipe mapping, **не exact refit** |
| `PhaseS/plus_synthetic6000` | — | **Не rebaselined** в текущем scope |
| `PhaseS/plus_TRAIN_OOF_mining` | — | **Не rebaselined** в текущем scope |
| `PhaseS/lexical_context_compatibility` | `lexical_context_compatibility` | Conservative recipe mapping, **не exact refit** |
| `PhaseS/lexical_fuzzy_entities` | `lexical_fuzzy_entities` | Conservative recipe mapping, **не exact refit** |
| `PhaseS/lexical_phrase_coverage` | `lexical_phrase_coverage` | Conservative recipe mapping, **не exact refit** |
| `PhaseS/lexical_idf_overlap` | `lexical_idf_overlap` | Conservative recipe mapping, **не exact refit** |
| `PhaseS/lexical_all_four` | `lexical_all_four` | Conservative recipe mapping, **не exact refit** |
| `PhaseS/RuFacts_weak_0.1` | — | **Не rebaselined** в текущем scope |
| `PhaseS/RuFacts_weak_0.2` | — | **Не rebaselined** в текущем scope |
| `PhaseS/RuFacts_weak_0.3` | — | **Не rebaselined** в текущем scope |
| `PhaseS/combined_without_RuFacts` | — | **Не rebaselined** в текущем scope |
| `CT/fresh_common_control` | `common_control` | Conservative recipe mapping, **не exact refit** |
| `CT/matched_gold_only_HGB` | `gold_hgb_w1` | Conservative recipe mapping, **не exact refit** |
| `CT/matched_gold_only_GBT` | `gold_gbt_w4` | Conservative recipe mapping, **не exact refit** |
| `CT/curriculum_synthetic6000` | — | **Не rebaselined** в текущем scope |
| `CT/curriculum_MT750` | `MT750_gold_w4` | Conservative recipe mapping, **не exact refit** |
| `CT/curriculum_RuFacts` | `rufacts_gold_w4` | Conservative recipe mapping, **не exact refit** |
| `CT/curriculum_all_sources` | `all_sources800_gold_w4` | Conservative recipe mapping, **не exact refit** |
| `CT/gold_heavy_filtered800` | `synthetic800_gold_w4` | Conservative recipe mapping, **не exact refit** |
| `CT/common_union_features` | `common_union_features` | Conservative recipe mapping, **не exact refit** |
| `CT/separate_type_scorers` | — | **Не rebaselined** в текущем scope |
| `native_lexical_own_cuts` | `native_lexical` | Conservative recipe mapping, **не exact refit** |
| `head_registry/adapter-anchored/0` | — | **Не rebaselined** в текущем scope |
| `head_registry/adapter-original/0` | — | **Не rebaselined** в текущем scope |
| `head_registry/augmented/0` | — | **Не rebaselined** в текущем scope |
| `head_registry/augmented/1` | — | **Не rebaselined** в текущем scope |
| `head_registry/augmented/2` | — | **Не rebaselined** в текущем scope |
| `head_registry/base177/0` | — | **Не rebaselined** в текущем scope |
| `head_registry/base177/1` | — | **Не rebaselined** в текущем scope |
| `head_registry/base177/2` | — | **Не rebaselined** в текущем scope |
| `head_registry/lexical/2` | `native_lexical` | Conservative recipe mapping, **не exact refit** |
| `head_registry/original/0` | — | **Не rebaselined** в текущем scope |
| `head_registry/original/1` | — | **Не rebaselined** в текущем scope |
| `head_registry/original/2` | — | **Не rebaselined** в текущем scope |
| `encoder177M_matched` | — | **Не rebaselined** в текущем scope |
| `pooled_MLP_active_anchored` | — | **Не rebaselined** в текущем scope |
| `joint_verifier_active` | — | **Не rebaselined** в текущем scope |
| `MT_simultaneous/same_data_fresh_control` | `common_control` | Conservative recipe mapping, **не exact refit** |
| `MT_simultaneous/plus_MT_silver_weight_0.20` | — | **Не rebaselined** в текущем scope |
| `MT_simultaneous/unchanged_lexical_alpha0_same_fixed_policy` | — | **Не rebaselined** в текущем scope |

## 7. Где лежит точное свидетельство

Основные неизменённые CI aggregates:
[silver-preflight](v6-final-evidence/silver-preflight.json),
[silver](v6-final-evidence/silver.json), [stack](v6-final-evidence/stack.json),
[freeze](v6-final-evidence/freeze.json), [val](v6-final-evidence/val.json).
Каждый связан с `data/v6_final_campaign/<stage>-receipt.json`: полный run/head,
manual event/first attempt, raw/public artifact IDs, GitHub digests, expires_at,
report SHA; итоговая completion receipt связывает также SHA этого документа.

| Original source role | Run | Artifact | Source head |
|---|---|---|---|
| `front` | 47511311367 | 15928673606 `v6-front-preparation` | `8d33ca1ebbfeb411f9297d79db09de9cdd7191a6` |
| `features` | 47240687476 | 15791293536 `model-head-candidate` | `0c7dfce115e3c245d6511c7229f8f4157fecc782` |
| `prepared` | 47520037661 | 15932751322 `v6-next-preparation` | `4cbee20793a8a8961c349ca0c28f80b95a8683d8` |
| `auxiliary` | 47502932121 | 15925431496 `v6-auxiliary-qc` | `2ff5ed46cbf53374118c49f65cedc9786efcad14` |
| `qc` | 47636261727 | 15981936605 `v6-QC-original-canonical-TRAIN-plaintext` | `9f9bf647c0a74290b06246b9034d86f071cab37d` |

Original `qc` означает ordinary canonical TRAIN plaintext15981936605, **не**
QC-fit15984849400. Prepared15932751322 использован для прежней sealed lineage,
не для регенерации cohort. В TRAIN head используются только исходные parent
cached channels; в единственном final VAL явно допущены его исходные реальные
cached channels. Старые cached risks отброшены, никаких zero/fake tensors для
silver не добавлено. В промежуточных стадиях VAL reference payloads/inference
не были допущены; historical exposure отдельно раскрыто выше.

Большие matrices/models/predictions/orders/исключения и20kdraw weights остаются
в ordinary CI artifacts, не в Git. У artifacts конечный retention90days;
точный срок каждого — в receipt, не обещание вечного хранения. Отмена
transport/key/storage gate постоянна и этим сроком не отменяется. Для будущего
воспроизведения после TTL понадобятся сохранённые ordinary raw bytes; Git
сейчас хранит код, планы, annotations и неизменённые aggregate evidence.
