# V6 · contract40-v1 / honest historical re-baseline

**Статус:** authored CI1172tests прошёл; input preflight запущен отдельно,
ещё без результата. Новых OOF/VAL численных результатов пока нет. Текущий source
`1909edbd8bac52d958cfb91d880a1a174342ac28`; machine-plan SHA
`3ac41dbc479e209244ee86a4371cfb674f00bc071bd1c0f9d8856371af6ad775`.
Ни один corpus model fit этого исследования ещё не выполнялся.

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
| Input preflight |47542356471, attempt1@1909edb|**in progress**, не PASS|7populations×19recipes,0fits/inference/policy/bootstrap |
| OOF selection | ещё не запускалась | pending |114fresh+114independent exact inner/outer bundles,19arms,30contrasts |
| Frozen VAL winner | ещё не запускалась | locked |только после terminal selection receipt; не при no-feasible winner |

Primary results нового исследования заполняются только из публичных CI JSON:
`v6-contract40-selection.json`, `v6-contract40-historical.json` и (если есть
feasible winner) `v6-contract40-confirmation.json`. Каждый получает durable
copy/SHA и terminal receipt. Отсутствие результата — `не измерено`, не0.

Selection: maximum observed honest outer OOF F1 subject to tokenFPR≤.40;
.35только exact-F1-tie preference. Ни одна arm не настраивает threshold на своих
outer labels. Full-data TRAIN-OOF policy-selection maximum отдельно помечен как
optimistic/development, не primary honest OOF. Point contract F1≥.50/FPR≤.40,
research-v2 gates и product acceptance не смешиваются. Если все outer points
выше.40 — winner=null, no full fit/VAL, никакого rescue.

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

## Human / независимый контроль / продукт

Новых human labels0, κ=null, curator allocation отсутствует; реального
`data/reviews/v6-new/transport.json` нет. Fixtures не заменяют handback.
После arrival import формирует A/Bκ/status/diff и post-arbitration change log/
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
