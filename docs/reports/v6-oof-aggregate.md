# gold551 OOF → единственная VAL confirmation: новый агрегат

## Краткий итог: OOF и единственная VAL confirmation завершены

**Все point gates v2 НЕ выполнены; нового research-candidate v2 нет.**
Пререгистрированная цепочка оставила
`rufacts_endpoints_w1`: RuFacts→gold-only, исправленные endpoints, gold weight1,
без filtered800 и без gold×4. Это выбор по фиксированным правилам, не лучшая
сырая F1-точка и не заявление о превосходстве над контролем.

- Selected outer OOF **F1.339207 [.278049;.400000]**; новый control
  **.359712 [.297482;.421053]**. Δ **−.020505**, paired95% document-component
  CI **[−.082006;+.042095]**, Holm7p=1. Порог **+.01 absoluteF1** не достигнут.
- Обе optional layers имеют положительную marginal F1, но **отклонены по
  tokenFPR>.35**. У всех пяти arms outer OOF tokenFPR>.35, включая контроль.
  Бюджет на inner calibration не стал гарантией на внешнем фолде.
- **32fresh fit bundles +32independent-process exact repeats**,96supervised
  components/192с повторами; все совпали точно,32различных model hashes.
- Только два final full-TRAIN model/policy bundles frozen для одной VAL
  confirmation. На момент этого OOF freeze **VAL inference=false**.
  Отдельная final VAL confirmation завершена без fit/search: selected
  **F1.315789 [.193548;.431818]**, новый control **.343434 [.204545;.476190]**.
  Δ **−.027645**, paired95% CI **[−.146668;+.098928]**. Не пройдены ни VAL≥new
  control, ни historical floor.4369747899159664. Никакого rescue не выполнено.
- Human proposal готово, но **labels0, κ=null, curator decision=null,
  applied=false**. Product/runtime/held не менялись, PR50 остаётся draft.

Полная точность, все matrices/refits/traces/policies/intervals:
[public OOF JSON](v6-oof-evidence/v6-oof-selection.json),
[OOF terminal receipt](../../data/v6_oof_selection_receipt.json),
[final VAL JSON](v6-oof-evidence/v6-oof-confirmation.json),
[VAL terminal receipt](../../data/v6_oof_confirmation_receipt.json).
Raw per-pair predictions/count arrays, draws и weights остаются в запечатанном
CI artifact, не скачивались локально и не вошли в default runtime.

## Регистрация, инциденты и фактический CI

Нормативная [методика §10](../protocol.md#10-новый-исследовательский-отбор-gold551-oof-v1-пререгистрация),
[план](../v6-oof-plan.md), [initial plan](v6-oof-evidence/initial-preregistration-plan.json).
Исходные численные поля/fit/selection functions не менялись после регистрации;
[pre-fit incident ledger](../../data/v6_oof_pre_fit_incidents.json) сохраняет
первоначальный SELECT47529265599 (human preparation failure, fit **SKIPPED**) и
все diagnostics. Исправлено ошибочное предположение об однородности document
components по human stratum, не model recipe. Никаких fitted outcomes до repair.

| Этап | Run / job / source | Фактический результат |
|---|---|---|
| Authored preregistration preflight |47528999248 /145701787370 /f98f34f|PASS, без corpora/fit|
| Original pre-fit incident |47529265599 /145702587261 /f98f34f|human step fail, fit SKIPPED|
| Joint-component proposal + input-only preflight |47530771426 /145707240073 /1c8df1e|SUCCESS;7source/cache populations; zero fit/inference|
| Gold551 OOF selection |47531723018 /145710196240 /544bb92|SUCCESS; all5arms;32+32exact bundles; no VAL|
| Final frozen VAL confirmation |47537915308 /145729416802 /fc63321|SUCCESS execution;1final candidate+1comparator, zero fit/search; allv2 gatesFAIL|

OOF artifact **15938969637**, `v6-gold551-oof-selection`,91351620bytes,
digest `sha256:ae390d27ed284219aa21870d547c32490c750ad78e813a4335338ca493dc43c4`.
Plan SHA256 `7afb430c34f1eb28cc5c688bafe1fb5d13cb181ffd91690344b45798ace34c13`;
OOF report SHA256 `ff8ea766e0beff1f67ef83a4213581ef04c80431305268a9c9c99fcc8a4c1b23`.
VAL artifact **15940486107**, `v6-gold551-once-VAL-confirmation`,2716672bytes,
digest `sha256:e845c1e23f989ef2413e06d7d8d5b7665d33b9ff16cc7ee4a5cfa2ad60e1bf21`;
VAL report SHA256 `6495dd152cf5e9f9f6207a0c6ea4f1ce932e21638bb9df79688f36f4a49df8bf`.
Все runs first attempt; **selection и confirmation закрыты**, повтор запрещён.
Technical CI SUCCESS означает завершённый честный протокол, не quality gatePASS.

## Популяция и честная переопора контроля

551existing gold-only TRAIN pairs/213spans (195positive pairs,356negative), не
новая human разметка.3label-blind grouped folds184/184/183,533known document/
source components, largest2. Для каждой arm3inner fits без evaluation+calibration
folds и3outer fits без evaluation fold; собственные inner TRAIN policies.
Полные7source pools проверены в [input-only CI](v6-oof-evidence/v6-oof-inputs.json).

Из parent исключены **1638historical v19** rows с неполной donor lineage.
Full parent/control head **946**, не исторические2584; lexical control
**7639=946+6693**fresh fit-only microclaims. No globally generated head augmentation,
old task risks/heads/gates/configs discarded, IDF не используется. Frozen encoder
channels — input-only, но неизвестная внешняя/pretrained экспозиция не доказана
отсутствующей. Доступная transitive source/donor isolation проверена; это не
полная история всех внешних источников. Новый comparator существенно отличается
от старого, поэтому historical VAL **.4369747899159664** — дополнительный guard,
не подмена новым более удобным контролем. Разницу с прежним VAL нельзя причинно
приписать одной новой layer, одному OOF или объёму данных.

## Все пять outer OOF arms: point + primary95% CI

Primary CI:20 000whole document/source-component draws,seed20261204.
Whole-pair sensitivity:20 000shared draws,seed20261203; интервалы условны на
observed labels и уже fitted inner/outer models/policies, без повторного обучения
или recipe selection внутри bootstrap. Это не independent human evaluation.

| Arm | SpanTP/FP/FN | F1 [95%CI] | tokenFPR [95%CI] | ΔF1 vs control |
|---|---|---|---|---:|
|Новый common control|75/129/138|0.359712 [0.297482; 0.421053]|0.385290 [0.324184; 0.446004]|+0.000000|
|RuFacts→gold, before endpoints, ×1|77/163/136|0.339956 [0.278761; 0.400844]|0.456140 [0.395251; 0.516606]|-0.019756|
|RuFacts→gold, corrected, ×1 — **selected**|77/164/136|0.339207 [0.278049; 0.400000]|0.453291 [0.392152; 0.513705]|-0.020505|
|+fixed filtered800 — rejected|80/147/133|0.363636 [0.301703; 0.425056]|0.457940 [0.396411; 0.518923]|+0.003924|
|+gold×4 без800 — rejected|82/166/131|0.355748 [0.295652; 0.416486]|0.474059 [0.412963; 0.533729]|-0.003964|

### Raw token matrices и whole-pair F1 sensitivity

Token columns TP/FP/FN/TN; denominator FP+TN=13338 у всех arms. Span TN
не определён и не превращается в ноль; остальные pair/fragment matrices и
точный frozen evaluator1.0.0 также сохранены в полном JSON.

| Arm | TokenTP/FP/FN/TN | Whole-pair95% F1CI | Whole-pair95% tokenFPRCI |
|---|---|---|---|
|common_control|4080/5139/3418/8199|[0.297767; 0.420561]|[0.322427; 0.446153]|
|rufacts_before_endpoints_w1|4368/6084/3130/7254|[0.281319; 0.400000]|[0.396193; 0.515947]|
|rufacts_endpoints_w1|4352/6046/3146/7292|[0.280869; 0.399113]|[0.393099; 0.513461]|
|plus_filtered800|4524/6108/2974/7230|[0.302752; 0.424116]|[0.394500; 0.517942]|
|plus_gold_weight4|4502/6323/2996/7015|[0.296629; 0.414940]|[0.412706; 0.532725]|

## Решения по слоям — без выбора удобной arm после факта

1. Endpoint corrections **retained mandatory**, как independently evidenced
   data quality, не оптимизация эталона под F1.14raw fixes меняли7TRAIN/5VALpairs;
   OOF ablation меняет только training labels, scoring reference fixed corrected.
   Marginal ΔF1−.000749, CI[−.003434;+.001647]; это не повод вернуть известные
   coordinate errors ради удобной метрики и не оценка семантического noise rate.
2. +fixed800: F1+.024429 к corrected RuFacts, CI[−.022861;+.072967], но
   tokenFPR **.457940>.35** → **rejected**. Это максимальная сырая F1-точка,
   но к control лишь+.003924 (<+.01) и бюджет нарушен. Не подменять ею выбор.
3. +gold×4 строился поверх **предыдущего retained без800**, а не rejected слоя:
   F1+.016541, CI[−.022741;+.056963], tokenFPR **.474059>.35** → **rejected**.
   Каждый вариант имеет собственные refits; simultaneous mixing не использовалось.

Таким образом, все три слоя не были механически объединены вопреки retention
rule: финальный допустимый цепочкой рецепт содержит mandatory corrections,
но **ни один рецепт не получил статус budget-qualified/v2 по outer OOF**.

## Все7paired comparisons и multiplicity

Nominal paired95% CIs; F1 Holm7 и tokenFPR separate Holm7. Bonferroni simultaneous
CIs, centered bootstrap p, MDE и whole-pair sensitivity — в полном JSON.

| Сравнение A vs B | ΔF1 [95%CI] | Holm7p F1 | ΔtokenFPR [95%CI] | Separate Holm7p FPR |
|---|---|---:|---|---:|
|rufacts_before_endpoints_w1 vs common_control|-0.019756 [-0.081379; 0.042941]|1.000000|+0.070850 [-0.014768; 0.155679]|0.510724|
|rufacts_endpoints_w1 vs common_control|-0.020505 [-0.082006; 0.042095]|1.000000|+0.068001 [-0.017401; 0.152542]|0.510724|
|plus_filtered800 vs common_control|+0.003924 [-0.051807; 0.059878]|1.000000|+0.072650 [0.020983; 0.123776]|0.043398|
|plus_gold_weight4 vs common_control|-0.003964 [-0.060078; 0.054157]|1.000000|+0.088769 [0.019773; 0.157221]|0.071096|
|rufacts_endpoints_w1 vs rufacts_before_endpoints_w1|-0.000749 [-0.003434; 0.001647]|1.000000|-0.002849 [-0.015449; 0.005799]|1.000000|
|plus_filtered800 vs rufacts_endpoints_w1|+0.024429 [-0.022861; 0.072967]|1.000000|+0.004648 [-0.065352; 0.075341]|1.000000|
|plus_gold_weight4 vs rufacts_endpoints_w1|+0.016541 [-0.022741; 0.056963]|1.000000|+0.020768 [-0.042109; 0.084332]|1.000000|

**0/7Holm-significant F1 differences**, не эквивалентность и не доказанный
ceiling/бесполезность RuFacts. Selected vs control CI допускает оба знака;
paired approximate MDE80=.088444 для наблюдаемой covariance, не universal power
и не гарантированная различимость+.01. Endpoint-ablation MDE гораздо меньше
из-за почти совпадающих predictions; его нельзя переносить на общий выигрыш.

Есть **один unfavorable secondary signal**: +800 vs control tokenFPR
Δ+.072650, nominal CI[+.020983;+.123776], Holm7p=.043398;
simultaneous CI[+.000909;+.143646]. Whole-pair sensitivity сохраняет знак/
Holm p=.041298. Это conditional evidence о росте tokenFPR в данном протоколе,
не irreducible noise floor/универсальное свойство synthetic данных. Номинальная
FPR-разница gold×4 не проходит Holm(p=.071096). Ни одна arm не прошла outer
point budget. Threshold budget на inner calibration не является внешней гарантией.

## Freeze перед единственным VAL

Только два full TRAIN fits и их TRAIN-OOF-selected policies сохраняются для VAL.
No alternative candidate/full model и no VAL tuning/checkpoint selection.

| Роль | Arm | Model SHA256 | Policy SHA256 |
|---|---|---|---|
|control|common_control|`731adf81e6bcaa78bc7bb323ba64a2ff72e65d8f9f879de23ae66b7c77b2c534`|`fa2338a0c88bf1ca0d99a46cad6e0af94037d545e179728736f29d2ea23c9fa9`|
|selected|rufacts_endpoints_w1|`7bb83ae203b2e5f0cb35e98c6c3b2cba154dd5a345068f69f8dac200e62993e4`|`88e940e32d7db29933d826bce246ea76acc147d7d817cc8b276f1bec26277e70`|

Отдельный **оптимистичный development policy-selection** на pooled TRAIN OOF
даёт F1.393285/control и.370558/selected, tokenFPR.319838/.349528. Это **не**
primary outer OOF и не замена.339207/−.020505 в gate. Frozen final full-TRAIN
модель не имеет собственного нового честного TRAIN test; её один VAL результат
ниже — описательная confirmation на исторически многократно использованной VAL.

## Единственная final VAL confirmation — без fit и без спасения результата

[CI47537915308](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47537915308),
first attempt@fc63321, job145729416802 **SUCCESS**. Проверены source run/artifact
и exact model/policy SHA из OOF freeze выше; до corpus access требовались
committed selection receipt и отсутствие terminal confirmation receipt.
Scoring только selected+control, **zero fits/threshold searches**, неизменный
VAL150/49spans (46positive pairs/104negative). Other OOF arms не измерялись на VAL.

Primary95% CI:20 000whole known-document-component draws,131components,
seed20261204; pair sensitivity150whole pairs/seed20261203. В VAL CI условны
на **frozen full TRAIN models/policies** и labels, не full selection/training variance.

| Роль | SpanTP/FP/FN | F1 [primary95%CI] | TokenTP/FP/FN/TN | tokenFPR [primary95%CI] |
|---|---|---|---|---|
| Новый control |17/33/32|.343434 [.204545;.476190]|835/1061/684/2384|.307983 [.209376;.409205]|
| Selected corrected RuFacts×1 |15/31/34|.315789 [.193548;.431818]|810/969/709/2476|.281277 [.184572;.383103]|

- Paired selected−control **ΔF1−.027645 [−.146668;+.098928]**, p=.656767,
  family1. ΔtokenFPR **−.026705 [−.117556;+.058049]**, p=.544573. Ни
  устойчивый проигрыш F1, ни снижение FPR статистически не установлены.
- Whole-pair sensitivity: selected F1CI[.190476;.439571], control
  [.217811;.464646], paired ΔCI[−.153416;+.096401]. Полная точность и pair/
  fragment/legacy matrices сохранены в public JSON; никакого изменения evaluator.
- Final VAL tokenFPR point≤.35, но selected upper95% bound **.383103>.35**:
  это **не гарантия бюджета**, и VAL не использована для повторной настройки.
- Point gates: OOFΔ−.020505<+.01; VAL selected.315789<newcontrol.343434;
  VAL selected.315789<historical.436975. **Все триFAIL → research_candidate_v2=false**.
  Ни выбор.363636 OOF arm+800 задним числом, ни старой VAL.444444 RuFacts×4,
  ни попытка другого threshold/model после этого не разрешены.

Прежняя practical RuFacts точка+.007470 относится к другому историческому
рецепту/контролю/выбору policy; её не выдаём за новый результат и не объявляем
логически опровергнутой этим новым исследованием. Смена comparator и protocol
не позволяет причинно разложить разницу одними слоями или объёмом TRAIN.

## интерпретация результата с учётом доверительного интервала

Точка.48 при95% CI[.42;.55] — **не гарантированное качество.48**, не нижняя
граница и не обещание на каждом новом запуске/домене. Это оценка и условная
sampling uncertainty при допущениях метода; нельзя читать CI как95% вероятность
именно.48 или гарантию будущего production F1. В текущем selected OOF точка
.339207 и CI[.278049;.400000] также допускают существенно разное качество.
CIΔ[−.082006;+.042095] не доказывает ни устойчивый проигрыш, ни выигрыш, ни
эквивалентность. При этом заранее заданный **point gate** всё равно не выполнен.

551TRAIN pairs/213spans против150VAL/49spans — мотивация получить больше OOF
наблюдений, не доказательство чистых labels или заранее более узкого CI. Здесь
bootstrap не переобучает модели, не повторяет adaptive selection и не включает
annotation/domain/pretrained-history uncertainty; fold training пересекается.
Публикуем эту ограниченную неопределённость, не выдаём её за полную coverage.
Historical controls/studies и новые OOF результаты — разные сравнения.

## Human100/150 — готовое предложение, не активация

[Public preparation report](v6-oof-evidence/v6-human-proposal.json),
[точные100/150opaque IDs](v6-oof-evidence/human-allocation-proposal.json),
[научное обоснование и handback contract](../annotation/new-gold-v6-allocation-proposal.md).

Получено **feasible exact-quota proposal**: reserved100=10×5controlled+50natural;
TRAIN-after-QC candidates150.248known document components,2mixed-stratum groups
сохранены целиком, quota relaxation/component splitting запрещены. Куратор
не ответил: **applied=false, TRAIN admission=false, labels0, κ=null**.
Все роли лишь предложены; handback без отдельного curator decision пишет все250
в quarantine/unassigned, не в TRAIN. Исходные packet/cohort/guide/source locks
не редактировались; private reference/source artifacts локально не скачивались.

**Ни одна из250не является новым independent eval input**: документы controlled
ранее exposed gold TRAIN, natural — прежний weak MT TRAIN. Reserved100 — exposed
reannotation audit, никогда в новом TRAIN, не независимая оценка. Для настоящего
independent100 нужна новая prospectively quarantined unexposed когорта/approval.

Reference coverage теперь точно известна: **125 exact MT-weak references,
125 new inputs без exact reference, 0 exact old-human-gold references**. Поэтому
будущий diff на этой когорте нельзя выдать за долю ошибок старого gold551.
Observed discrepancy/Wilson denominators, A/B Cohen κ, independent sealed passes,
post-seal arbitration и before/after/reason audit подготовлены/fixture-tested;
настоящего handback ещё нет, noise rate/irreducible floor не установлены.


## Граница завершения и дальнейших действий

Зарегистрированные OOF selection и единственная VAL confirmation **завершены
и не повторяются**. Все пять arms/интервалы/матрицы/retention decisions и frozen
VAL результат сохранены, включая gateFAIL. No research-v2, no product promotion.
Реальные human arrivals/curator allocation/TRAIN approval ещё не получены;
автоматический handback path подготовлен и fixture-tested, не является реальным
независимым human исследованием. Свежий independent100 требует отдельной когорты.
Необходимость human QC не даёт права переписать этот study или автоматически
допустить labels/переобучить модели.

Held/product не открывались/не продвигались. Архив/receipts проверены обычным
[CI47537701634@fc63321](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47537701634)
(Python3.10/3.11clean+full, real Chrome annotation fixtures), без corpus quality
re-evaluation. Финальные consistency/terminal regressions добавлены в
`tests/test_v6_oof_receipts.py`; статус CI final archive доступен в PR50. Это
не означает всех зелёных deployment gates: при неизменном runtime
[model-speed47531725709](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47531725709)
остаётся FAIL (warm1k max.060248s против.025/.030s лимитов).
Эти существующие runtime gates не ослаблялись ради research результата.
Contradiction specialist0VAL candidates — **«непроверенный сценарий»**,
без новых специализированных экспериментов. PR50 draft, no merge/promotion.
