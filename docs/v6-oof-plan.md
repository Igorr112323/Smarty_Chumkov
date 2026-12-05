# gold551-oof-v1 — отдельная перспективная регистрация

**До нового corpus-fit. Не результат и не перезапуск закрытого V6-next.**
Нормативная методика: [protocol §10](protocol.md#10-новый-исследовательский-отбор-gold551-oof-v1-пререгистрация),
исполняемые параметры/source SHA: [v6_oof_plan.json](../data/v6_oof_plan.json).
PR50 остаётся draft, held/default runtime не меняются.

## Порядок CI и терминальные границы

1. Commit/push плана и исходников. `train.yml component=v6-oof,oof_stage=fixtures`:
   только authored tests, без corpora/качества/fit. Обычный PR CI включает real
   Chrome UI fixtures; UI/guide старых пакетов не редактируются.
2. Ровно один `oof_stage=select`, attempt1: immutable source approvals → fixture
   tests → approved development rebuild → exposure-aware human allocation/snapshot
   proposal → five arms gold551 OOF,32 fresh fit bundles,32 independent exact
   numerical repeats → selected recipe/full TRAIN models/policies frozen.
   **Никакого VAL inference/selection.** Original loaders читают VAL только для
   проверки immutable byte/membership/isolation locks; из неё не строится pool.
3. Проверить terminal Actions metadata, public report SHA, private artifact ID/
   digest, исходный commit, all refits и cohort coverage. Commit отдельного
   `data/v6_oof_selection_receipt.json` и human proposal receipt. Не скачивать
   private corpus/matrix artifacts локально. Никакого ручного выбора победителя
   вместо решения пререгистрированного retention rule.
4. Только затем один `oof_stage=confirm`, attempt1: загрузить exact sealed
   artifact, проверить выбранный model/policy SHA, один final candidate + control
   на unchanged VAL150; zero fits/threshold searches/rescue. Commit terminal
   `data/v6_oof_confirmation_receipt.json` и все публичные points/CIs, в том числе
   неудачные. No held/product promotion независимо от point gates.

Отдельный `fixtures` retry допустим только если подтверждено, что corpus stage
не начинался; это не разрешение повторять select/confirm. Source pin mismatch
и corpus failure останавливают прогон. Никаких `--auto`, silent reruns, выбора
удачных checkpoints/seeds или замены прежних terminal receipts.

## Рецепты и контроль

| Arm | Training endpoint labels | Pretraining | Final fine-tune | Роль |
|---|---|---|---|---|
| common_control | corrected | нет, fresh HGB | leakage-safe parent+fit-only lexical microclaims; parent-only fresh head | новый OOF comparator, **не** прежний full2584 control |
| rufacts_before_endpoints_w1 | before proposal | RuFacts weak.2,120trees |3gold-only passes ×40,weight1 | explicit decomposition baseline, не «новая старая RuFacts» |
| rufacts_endpoints_w1 | corrected | то же | то же,weight1 | mandatory data-quality layer; training-only ablation |
| plus_filtered800 | previous retained corrected | RuFacts+fixed800,80/20 effective mass,120trees | то же gold-only | keep only strict OOF gain/FPR budget |
| plus_gold_weight4 | previous retained corrected | previous retained | gold×4, всё ещё gold-only | keep only strict OOF gain/FPR budget |

RuFacts UNKNOWN rows weight0, no empty spans interpreted as clean. Positive-row
weight×4 из прежнего target rule сохраняется у всех; новый last-layer gold×4 —
отдельный dataset-level multiplier при fixed L2. Fixed filtered800 — тот же
SHA-проверенный quality-filtered набор; никакого нового отбора из6000 по OOF.
Контроль консервативно исключает v19 с неразрешимыми donor documents. Это
методическое отличие раскрывается в числах, а прежний VAL F1.4369747899159664
сохраняется как дополнительный non-regression guard, не удобный новый baseline.

## Условия v2 и интерпретация

Основное gate пользователя: primary outer OOF F1≥new-control+.01 absolute,
final VAL не хуже control. Дополнительно VAL не ниже прежнего control.43697479
(защита от его ослабления lineage exclusions). Точное arithmetic сравнение
без округления, CI рядом; CI excludes0 не является дополнительным условием,
но широкая неопределённость явно исключает утверждение «доказано улучшение».

OOF groups и inner calibration защищают selection от собственного внешнего
фолда, но не делают старый gold безошибочным. Три внешних модели используют
перекрывающиеся fit-популяции; conditional pair/cluster bootstrap не моделирует
их training variance. Adaptive layer/winner bias также не снят bootstrap.
Final policy selection на TRAIN OOF — development, не отдельный честный score.
VAL исторически неоднократно использована и тоже не является fresh blind test.
Нет обещания лучшего point, более узкого CI, label-noise floor или потолка.

## Human followup — только подготовка

В том же CI без model calls для annotation inputs создаются **отдельные**
exposure-aware100/150 proposal и exact-input reference snapshot. Cohort/guide/
source locks старых250 не меняются; reviews0, κ=null до настоящих passes.
[Научное обоснование/handback contract](annotation/new-gold-v6-allocation-proposal.md).
Результат не даёт новым250 независимости задним числом и не допускает TRAIN.


## Инцидент до первого fit: прозрачная техническая диагностика

Initial preregistration@f98f34f /planSHA aec7c2b8… сохраняется
[без изменений](reports/v6-oof-evidence/initial-preregistration-plan.json).
Dispatch47529265599/job145702587261 остановлен на human proposal step13;
OOF fit step14 **SKIPPED**, selection/proposal artifacts отсутствуют.0новых
fit/OOF points/bootstrap/VAL inference. Log-only diagnostics47529633216 и
47529789308 не получили redirect job-log; второй опубликовал redacted transport
failure. Это не повтор обученной arm и не отрицательный model result.

[Incident ledger](../data/v6_oof_pre_fit_incidents.json) фиксирует все IDs и
нулевой доступ к новым model outcomes. До первого fit добавлены always-published
preparation exception metadata и **prepare-only** CI: только проверка исходных
immutable inputs/proposal, model step явно skipped. Это техническая диагностика
source/preparation, не изменение численных recipes/selection/bootstrap gates.
Никакой favorable retry не разрешён; измеренных кандидатов здесь ещё нет.
