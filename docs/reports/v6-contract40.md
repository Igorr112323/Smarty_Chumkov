# V6 · contract40-v1 / honest historical re-baseline

> **Prospective strategy update:** external human A/B handback is no longer on
> the critical path. The curator authorized proof-only automatic QC, explicitly
> `ai_assisted` TRAIN-only silver250 and honest nested ensembles before the final
> freeze. [New campaign status](v6-auto-campaign.md),
> [stage boundaries](../protocol/v6-auto-final-campaign.md). Do **not** repeat the
> existing SELECT or dispatch its intermediate CONFIRM: reserve a single final
> VAL for the QC→silver→ensemble winner. This update does not change the original
> study's source/plan. Its actual failed terminal outcome is archived below. Original human proposals
> below remain groundwork, not blockers or completed annotations.

**Статус:** authored CI (1172 tests) и отдельный zero-fit input preflight
**SUCCESS**. Первый OOF SELECT
[47545219874](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47545219874)
на `64e0530ee77b4c2e22593f2a497cadd83b3dff64` **completed/failure**.
Ошибка: `ValueError: exact forest feature index out of bounds`;18/19 arms имеют
завершённые outer OOF points и raw matrices, `common_union_features` не завершён,
общие CI/bootstrap/выбор не выполнены. [Точный архив/таблица](v6-contract40-evidence/failed-select-status.md),
[terminal FAIL receipt](../../data/v6_contract40_selection_receipt.json).
**FAIL ≠ no-feasible-points**; эта неполная таблица не использовалась для
выбора. Теперь отдельно разрешённое technical completion закрыто (ниже).
Исходный SELECT не повторялся. Read-only CI audit47556127857 **SUCCESS**:108completed fresh bundles
+108exact independent refits сохранены; union-head matrix123features против
legacy-export78, модели incomplete bundle не сохранены. Audit не разрешает
fitting, VAL или переход к следующему lever. Для6недостающих union bundles
куратор отдельно разрешил technical completion с обязательным no-refit re-export
semantic parity одного готового bundle **до первого нового fit**. [Регистрация](../protocol/v6-contract40-technical-completion.md)
не разрешает108bundle rerun, новые recipes, full-TRAIN fit или VAL/held.
Authored prerequisite47558381600:57zero-skip tests **SUCCESS**. Разрешённое
technical completion47558515498@e80373c **SUCCESS**: no-fit re-export parity
4269rows/max|Δ|=0,6missing bundles+6exact refits,108retained без повторного fit.
[Полная19arm таблица/CIs/raw matrices](v6-contract40-evidence/completed-selection-results.md),
[собственный receipt](../../data/v6_contract40_completion_receipt.json).
**Point-winner `lexical_fuzzy_entities`**: F1 .372727 [.309795;.434968],
tokenFPR .398785 [.336511;.458989]; ΔF1+.020304 [−.029354;+.070061], Holm30p=1.
Это admissible measured point, не populationFPR guarantee/доказанный прирост,
не цель.50 и не product promotion. Все493 original pins неизменны. Новая campaign VAL не запускалась; legacy VAL exposure
раскрыта отдельно в [campaign status](v6-auto-campaign.md#val-exposure-distinction--no-claim-that-legacy-ci-never-reads-val).

Machine-plan SHA:
`3ac41dbc479e209244ee86a4371cfb674f00bc071bd1c0f9d8856371af6ad775`.
Preflight receipt зафиксирован commit `64e0530` **до первого SELECT**; численные
правила и все зарегистрированные source pins неизменны. Дополнительные test-only
CLI fixtures на `2194bec` также прошли ordinary CI; они не меняют importer или
численные правила. [Execution log](../../data/v6_contract40_execution_log.json)
хранит dispatch identity, а не разрешение повторить запущенную стадию.

- [Prospective contract](../v6-contract40-plan.md),
  [machine plan](../../data/v6_contract40_plan.json).
- [Historical inventory42rows](../../data/v6_historical_rebaseline_inventory.json):
 18mapped conservative recipe reconstructions /24not measured in current scope.
 Exact historical-model rebaseline **не завершён**. Маппинг не делает разные
 TRAIN populations/recipes matched threshold-only ablation.
- [Human readiness](../annotation/new-gold-v6-handback-readiness.md),
  [costed fresh50–100eval proposal](../annotation/new-gold-v6-fresh-eval-proposal.md).

## Что уже измерено в старой закрытой стадии (не результаты contract40)

| Evidence | Control SpanF1 [document95%CI] | Control tokenFPR [95%CI] |
|---|---|---|
| v1 honest outer OOF551, CI47531723018 |.359712 [.297482;.421053]|.385290 [.324184;.446004]|
| v1 TRAIN-calibrated frozen final VAL150, CI47537915308 |.343434 [.204545;.476190]|.307983 [.209376;.409205]|
| Historical VAL150selected, **selection-inflated**; old whole-pair CI |.436975 [.317757;.548394]|.298403 [.220394;.384908]|

.437/.343разница **не изолирует selection bias**: parent2584→946,1638excluded
opaque-lineage v19rows, fit-local augmentation/head scope тоже изменились.
Reused VAL не независим; held.38–.42не измерен. Старые optional800/weight4outer
FPR.457940/.474059выше.40, не могут быть ретроспективно приняты.

## Новое исполнение: только через CI

| Фаза | Run /attempt /source | Outcome | Разрешённые вычисления |
|---|---|---|---|
| Authored fixtures |47542154875/job145742630964, attempt1@1909edb|**SUCCESS**,1172tests/0fail/4skip|только authored mechanics, не corpus evaluation |
| Input preflight |47542356471/job145743280298, attempt1@1909edb|**SUCCESS**, source mechanics only|7 populations × 19 recipes, 0 fits/inference/policy/bootstrap |
| OOF selection |47545219874/job145752264792, attempt1@64e0530|**FAIL**,18/19 completed arm points, no general CI/valid winner|108fresh+108exact completed bundles verified by later read-only audit;1abandoned unsealed bundle,6missing union bundles; no VAL |
| Existing artifact audit |47556127857/job145786651983, attempt1@a9bec81|**SUCCESS**,17authored fixtures|1500original artifact files, file/model/refit hashes and projected-head matrix shapes only;0model operations |
| Technical completion fixtures |47558381600/job145793749864, attempt1@19fa8e3|**SUCCESS**,57tests/0failure/0skip|no corpus; declaration-only/parity/whole-TRAIN-cache/no-repeat regressions |
| Technical completion of same registered SELECT |47558515498/job145794170119, attempt1@e80373c|**SUCCESS**,19arms/CIs; selected fuzzy_entities F1.372727/FPR.398785|no-fit parity4269rows exact;6missing+6exact refits,108retained unchanged; original all19/bootstrap30, no full-TRAIN/VAL/held |
| Final frozen VAL winner | ещё не запускалась | locked |только после SELECT→QC→silver→nested→single-final-retrain/freeze, не intermediate CONFIRM |

Primary results нового исследования заполняются только из публичных CI JSON:
`v6-contract40-selection.json` и `v6-contract40-historical.json`. Старый
`v6-contract40-confirmation.json` сейчас **не запрашивается**: промежуточный
CONFIRM запрещён, single final VAL только после всей новой цепочки. Каждый получает durable
copy/SHA и terminal receipt. Отсутствие результата — `не измерено`, не0.

Selection: maximum observed honest outer OOF F1 subject to tokenFPR≤.40;
.35только exact-F1-tie preference. Ни одна arm не настраивает threshold на своих
outer labels. Full-data TRAIN-OOF policy-selection maximum отдельно помечен как
optimistic/development, не primary honest OOF. Point contract F1≥.50/FPR≤.40,
research-v2 gates и product acceptance не смешиваются. Если все outer points
выше.40 — winner=null, no full fit/VAL, никакого rescue.

### Что фактически доказал input preflight

[Receipt](../../data/v6_contract40_preflight_receipt.json),
[неизменённый public JSON](v6-contract40-evidence/v6-contract40-inputs.json).
Artifact `15942703303`, GitHub digest
`sha256:36e40bb9cd82028e5606c532a8086146829006507f9b99fcecf2649af2cb4763`.
Общий gold fold assignment: 184/184/183 pairs, 533 document/source components.
Во всех семи fit populations сохранены ровно **800 filtered + 750 MT weak +
1000 RuFacts**; после exclusions нет известного parent/document/donor overlap.
Это проверка известных lineage keys, не доказательство отсутствия неизвестных
paraphrase/pretraining overlaps. Все 19 numeric recipes и реальные frozen-input
head channels проверены; IDF — отдельный fit-local preprocessing, без full-TRAIN
IDF для fold models. Final sequential stages — gold-only, без checkpoint search.
**Это не OOF-качество, не CI метрики и не human agreement.**

В gold-only стадиях множитель ×4 применяется ко всем gold row weights, а не
создаёт новые независимые labels и не задаёт gold:silver ratio в финальной
смеси (смеси там нет). В некоторых learners общее масштабирование весов может
сокращаться; independent refits и все результаты будут показаны, даже если
точки совпадут. Это не точная реплика старого simultaneous gold-heavy опыта.

### Mechanical validation и раскрытые zero-fit incidents

[Authored receipt](../../data/v6_contract40_authored_receipt.json),
[public JSON](v6-contract40-evidence/authored-success.json).
Ordinary CI47542160643@1909edb **SUCCESS**:3.10/3.11clean/full и real-Chrome
annotation fixtures. Это механика/изолированные authored примеры, не quality PASS.

Первая authored попытка47541443634имела2fixture errors: неполный synthetic
confirmation receipt и JSONpointer с literal dot. Read-only diagnosis47541740949
сохранила original JUnit; ни данных, ни моделей не пересчитывала.47541897770уже
прошёл tests, но упал evidence publisher: отсутствовал job-level GH_TOKENдля
`github.token`. Исправлено до corpus preflight; user credentials не запрашивались.
[Incident record](../../data/v6_contract40_pre_fit_incidents.json) и initial plan
сохранены. Numerical recipes/folds/budget/seed/checkpoints/comparisons неизменны;
никаких favorable numerical retries.

### Отдельный Chrome harness incident (не study retry)

Ordinary CI47545206803@64e0530: все четыре Python job **SUCCESS**, но browser
job145752213264 — **FAIL** (1/4 authored tests). Read-only
[diagnosis47546249257](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47546249257)
проверила точный существующий artifact15942833179 и опубликовала original JUnit
без повторного запуска tests/browser/models:
[trace](v6-contract40-evidence/browser-failure-diagnostic.json),
[incident receipt](../../data/v6_authored_browser_incident.json).

Причина в trace: `Page.wait_for_function` при ожидании resume status пытается
вычислить JS string, что запрещено sealed UI CSP (`unsafe-eval`). Следующий
ordinary CI47545709085@e24763e прошёл, но при неизменных UI/test bytes это **не
исправление причины**. Harness repair (locator assertions без string eval)
пока не применён: текущие prospective source pins не переписываются во время
SELECT. CSP/guide/packets не ослаблены; нет доказанного runtime UI regression.
Исходный FAIL не скрыт; никаких дополнительных numerical study attempts.

## Human / независимый контроль / продукт

Новых human labels0, κ=null, curator allocation отсутствует; реального
`data/reviews/v6-new/transport.json` нет. Fixtures не заменяют handback.
Полный CLI import также проверен 6 authored сценариями в ordinary
[CI47544639831](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47544639831)
([receipt](../../data/v6_human_entrypoint_validation_receipt.json)), не только
прямыми вызовами followup helper. После arrival import формирует
A/Bκ/status/diff и post-arbitration change log/
human-priority retrain **proposal**, но не admission/training.125MTweak
comparable references /125«нет эталона»; это не error rate human gold551.

Куратору рекомендуется separate100fresh pairs(≈18.7–32.8человеко-часа), либо
50pilot(≈10.3–18.4), на новых TRAIN-unexposed documents с prior quarantine.
Иллюстративная Bernoulli half-width50→100уменьшается на29.3%, **не обещание
F1 CI**; exposed250дают0новых independent-eval pairs.

Speed warm1k/cold50k **red/frozen**, unchanged limits/runtime. Последний архивный
benchmark47538403753не проходит lexical/model speed; его failing1k cold timing
не объявляется новым measured cold50k. Held untouched; PR50 OPEN/DRAFT,
никакого merge/promotion. Contradiction0VAL — **«непроверенный сценарий»**,
новых specialist experiments нет. Исторические source pins/terminal results
не переписываются; это новая, а не повторно открытая стадия.
