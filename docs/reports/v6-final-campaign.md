# V6 — доклад куратору: финальная кампания

**Статус: кампания продолжается; продуктовая приёмка не объявлена.**
Все250 silver annotations завершены и допущены в фактическом no-fit CI.
Silver OOF завершён: отрицательная point-оценка прироста, CI включает0.
Единственный nested stack выполняется; final freeze/retrain и final VAL пока
не завершены. Пустое поле не означает ноль. Далее будут внесены только
аутентифицированные terminal CI-результаты.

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
- [Silver47654004154](v6-final-evidence/silver.json): **18fresh+18exact**;
  [sole nested stack47656167404](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47656167404)
  запущен только после terminal silver SUCCESS.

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
всё историческое multiple testing или перенос на другой домен.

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

**Nested stack/freeze/final VAL ещё не завершены; итоговые таблицы ожидают terminal CI.**

<!-- FINAL_NUMBERS_FROM_AUTHENTICATED_CI -->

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
| Genuinely nested stack |Mean/logistic/GBM winner+silver+baseline зарегистрированы;ещё не измерены |Никакого pooled base-OOF→in-sample meta score |
| Final train/freeze/VAL |Ещё не выполнены в этой новой кампании |Нет промежуточного VAL/held/rescue |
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
| Границы/типы/confidence |Inclusive Unicode slices;7annotation types;independent type_accuracy |Span match type-agnostic,поэтому32/32 не100% typed accuracy;новая stack risk не откалибрована как probability-of-correctness |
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
