# V6 — доклад куратору: финальная кампания

**Статус: выполнение продолжается, это ещё не итоговая приёмка.** Новая
численная регистрация прошла69 authored-тестов в CI; выполняется фактический
no-fit допуск silver. Прирост silver, nested stacking, финальное обучение и
новая финальная VAL пока **не измерены**. Пустое поле не означает ноль.

[Полномочия](../../data/v6_final_campaign_authorization.json) ·
[последовательность](../protocol/v6-final-continuation.md) ·
[численный протокол](../protocol/v6-final-numerical.md) ·
[численные SHA/параметры/бюджеты](../../data/v6_final_numerical_plan.json).
Работа только на текущей Arena-ветке; без merge, deployment и runtime promotion.
Нового согласования для оставшихся уже разрешённых этапов не требуется.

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
- [Численные fixtures47652047037](v6-final-evidence/numerical-fixtures.json):
  **69PASS,0failed/errors/skipped**, без десериализации corpus/VAL/held. Это
  тесты механики, не detector quality. Часть искусственных тестов действительно
  обучает estimators и проверяет независимый subprocess: общее шаблонное поле
  `model_operations_performed:false` в неизменённом CI JSON относится к
  отсутствию **корпусных** операций, а не к отсутствию fixture-estimator calls;
  это уточнено в [квитанции](../../data/v6_final_campaign/numerical-fixtures-receipt.json).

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

## 2. Метрики и неопределённость: разные знаменатели

Frozen evaluator1.0.0: inclusive Unicode offsets; однозначный greedy matching
по IoU≥.5, в порядке predictions. Primary — span F1=2TP/(2TP+FP+FN).
У span нет конечного negative-interval universe: **TN/FPR=null**, не0.
TokenFPR=FP/(FP+TN), whitespace tokens `\\S+`, фиксированное правило покрытия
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
всё историческое multiple testing или перенос на другой домен.

Будут раздельно представлены:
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

**Пока не измерены.** Данные будут внесены только из authenticated terminal CI
reports после успешного последовательного прохождения этапов. Нет обещания
uplift и нет права заменить отрицательную точку другой попыткой.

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
| Natural silver replacement |125из250 — те же прежние weak MT inputs | Exact weak duplicates подлежат удалению, не conflicting copies |
| Controlled silver |125новых controlled answers от прежних gold TRAIN docs | TRAIN exposure;не независимый evaluation set |
| AI250 A/B+arbitration |250полностью разрешены;75source-rechecked discrepancies | Same-AI correlation;независимых humans0 |
| TRAIN microclaims |Fit-local units и vocabulary/donors regenerated;limit1400 — units,не pairs | Ни full-TRAIN vocabulary leakage в folds,ни invented head channels |
| TRAIN OOF hard-negative mining |Закрытая Phase-S arm |VAL-selected F1.382609,Δ−.054366,не uplift |
| Lexical families |context/fuzzy/phrase/IDF/all-four измерены в PhaseS и contract40 |В PhaseS все ниже control;OOF fuzzy point+.020304,CI содержит0 |
| Curriculum |Настоящие sequential pretrain→3gold-only leaf/bias updates+trees;10arms |RuFacts point+.007470 на reusedVAL,Holm15p1;не confirmed gain |
| Gold weight/source factorial |Contract40:19arms завершены,5point-feasible/14infeasible |Winner F1.372727 [.309795;.434968],FPR.398785 [.336511;.458989] на old reference |
| Per-type scorers |4отдельных forests+4heads;own feature projections |VALF1.346154 vs common-union.413793;contradiction route использован0раз — router limit |
| New silver250 increment |Отдельно зарегистрирован;ещё не измерен |.2 vs gold1;не заменяет gold reference |
| Genuinely nested stack |Mean/logistic/GBM winner+silver+baseline зарегистрированы;ещё не измерены |Никакого pooled base-OOF→in-sample meta score |
| Final train/freeze/VAL |Ещё не выполнены в этой новой кампании |Нет промежуточного VAL/held/rescue |
| Historical dossier |42строки:18conservative mappings/24unmeasured |Не42из42 exact honest rebaselines |
| Большая177M база / pooled adapters / genuine paired fit |Реальные отрицательные опыты,не только планы |Не подтверждено улучшение;точные ограничения ниже/в досье |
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
| Границы/типы/confidence |Inclusive Unicode slices;7annotation types;independent type_accuracy |Span match type-agnostic,поэтому32/32 не100% typed accuracy;новая stack risk не откалибрована как probability-of-correctness |
| `ai_share` calibration |[CI47249260028](../../data/share_calibration_evidence.json):lexical synthetic-mixture max error.05,source-group LOO0,exact independent repeat |Оценка source-mixture в authored calibration contract,**не детектор авторства AI**;model estimator experimental/not shipped |
| Semantic authored32/32 |[V5 frozen control47491083237](model-session-v5-summary.md):clean8/8,error24/24;ранние lexical/model controls тоже32/32 |Historical frozen runtime PASS;не новый250 annotation accuracy,не held и **не acceptance нового final V6 research config** |
| Lexical / model speed |[V5 full timings](model-session-v5-part4.md),[V4 timings](model-session-v4-results.md) |Model warm1k иcold50k FAIL;warm1k≠50k;новая research stack не benchmarked |
| CLI/Python/API/UI/offline delivery |[Actual delivery47478725241](model-session-v4-results.md),[V5 network-denied clean-extraction CLI](model-session-v5-summary.md);SHA-bound external head/encoder |Historical delivered runtime engineering evidence;новый финальный training artifact не production delivery |
| Пять token features |[Определения и meaning tests](stage1-materials.md#2-актуальные-пять-каналов-и-их-влияние):document attention share,normalized entropy,cosine,token-specific overlap,local uncertainty |**3transformer-derived+2lexical**,не5нейронных;4summary stats/channel;все окна ответа;meanings≠causal contribution |
| CI/SHA/reproducibility |Pinned source/data/cache/AST;portable predictor parity;independent-process exact refits;raw orders/counts/draws |Механика отдельно от quality/speed PASS;69new authored tests не независимая корпусная оценка |
| Annotation browser / CSP |[Incident47545206803 и diagnostic47546249257](../../data/v6_authored_browser_incident.json) |4browser tests/1CSP unsafe-eval harness failure;поздний green безfix не ремонт;CSP не ослаблялась |
| Rights / scope |Approved derived TRAIN research scope;RuFacts restrictions;RAGTruth underlying/MT terms;mFAVA license/guide unresolved |Нет blanket redistribution/license clearance;existing safe2mFAVA не разрешение новых imports |

Уже измеренные speed values относятся к конкретным source/runtime, а не к
новому статистическому blend. Например V5 combined warm1k48.671961ms,
cold50k1.822888524s — FAIL исходных25ms и session30ms/cold1s gates. Инициализация
измерена отдельно, но не вычитается из cold timer. Ни PASS длинного сценария,
ни маленький source ZIP не доказывают passing short latency или footprint всех
внешних весов. Последний архивный benchmark47538403753 также **не проходит
lexical/model speed** ([зафиксированный статус](v6-contract40.md));
его failing1k timing не превращается в measured cold50k. Нового50k benchmark в
этой численной кампании нет. Процент оригинальности текста отчёта не измерялся.

## 5. Финальное решение, held forecast и обе ветви — пока ожидают final VAL

**Не заполнено до единственного final freeze→VAL.** Текущий статус не позволяет
написать ни «цель достигнута», ни «кампания завершена», ни «все ресурсы исчерпаны».

- При **VAL≥.45**: только план последующего отдельно разрешённого held-control;
  не открывать held сейчас, не объявлять target.50 по порогу.45.
- При **VAL<.45**: для Фонда указать targetF1.50,фактическийX иегоCI,FPR иегоCI,
  явный precision/recall trade-off,неподтверждённые gains,точный перечисленный
  объём выполненных попыток и незакрытые ресурсы. Отрицательный результат
  ограниченного протокола не architectural ceiling.
- Qualified held range будет **прогнозом для планирования**, не measured result,
  гарантией,CI независимого теста или основанием менять модель после VAL.

Историческое VAL exposure не скрыто, включая принудительно отменённый legacy
PR-run47635612364, который успел восстановить TRAIN/VAL и начать development
fits/[инцидент](../../data/v6_automatic_legacy_PR_scope_incident.json). Его outputs
не были декодированы/выбраны; cancellation не делает exposure несуществующим.
Held закрыт, current-branch-only; старые SELECT/QC/annotation seal runs закрыты
навсегда и не используются как повод для повторных fits или более удачной точки.
