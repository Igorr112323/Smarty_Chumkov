# gold551 OOF → единственная VAL confirmation: новый агрегат

**Текущий статус: входы проверены в CI, модельные измерения ещё не выполнены.**
Нет новых OOF/VAL points/CIs или v2. PR50 draft, product/held без изменений.

Метод: [protocol §10](../protocol.md#10-новый-исследовательский-отбор-gold551-oof-v1-пререгистрация),
[план](../v6-oof-plan.md), [initial plan](v6-oof-evidence/initial-preregistration-plan.json).
Все исходные численные правила сохранены; технические pre-fit инциденты и
amendments открыто зафиксированы в [ledger](../../data/v6_oof_pre_fit_incidents.json).
Первый SELECT47529265599 остановился на human proposal, fit **SKIPPED**.
Последующие diagnostics/prepare-only не выполняли fit или inference. Никакой
неудавшийся/частично обученный кандидат не заменён удобным повтором.

## Успешная подготовка перед первым fit

[CI47530771426](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47530771426),
first attempt@1c8df1e, job145707240073 **SUCCESS**. Authored mechanics, including
mixed-stratum/exhaustive-solver/quarantine/import/κ/arbitration fixtures, прошли
**до corpus access**. [Receipt](../../data/v6_human_proposal_receipt.json),
[полный source/pool report](v6-oof-evidence/v6-oof-inputs.json).

- Gold551/213spans;3label-blind grouped folds **184/184/183**,533known document/
  source components, largest2. Проверены все7full/outer/inner input populations.
- Frozen input-only channels/coordinates проверены; old task risks/heads/gates/
  configs отброшены. Zero model fits, scoring, policy search, bootstrap или VAL
  inference. Успешная подготовка **не** результат качества/reproducibility fit.
- Из common comparator исключены **1638v19** rows с неполной donor lineage.
  Full parent946 (а не исторические2584), parent-only head946; lexical control
  7639=946+6693 freshly generated microclaims. Это существенно иной comparator,
  не «воспроизведённый старый контроль». Historical VAL floor.4369747899159664
  остаётся дополнительной защитой; влияние exclusions ещё не измерено.
- Источники RuFacts1000/fixed filtered800 прошли isolation во всех7популяциях.
  Это механическая доступная lineage-проверка, не доказательство отсутствия
  неизвестной внешней/pretrained экспозиции.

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

## Следующий измерительный этап

SELECT заблокирован без committed same-plan успешного preparation receipt.
После его проверки допускается **первый model-fit** по зарегистрированной
пятиarm цепочке,32fresh bundles+32independent exact repeats. Не новый seed/recipe
и не повтор измеренного результата. Публично будут сохранены все OOF points/CIs,
raw matrices и retention decisions, независимо от исхода. Только после terminal
selection/freeze — одна отдельная final VAL confirmation, никаких rescue arms.

Gate v2: primary OOFΔ≥+.01 absoluteF1, final VAL≥new control и historical floor;
CI рядом, no product promotion. Исторический RuFacts+.00746965 — не новый OOF
результат. Contradiction specialist0VAL candidates — **«непроверенный сценарий»**,
без новых экспериментов этой ветки.
