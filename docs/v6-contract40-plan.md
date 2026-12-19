# V6 · contract40-v1: honest re-baseline и раздельный факториал

**Отдельная перспективная регистрация.** Не повтор gold551-oof-v1, Phase S,
Phase P, MT/probe или C/T. Их plans, SHA, terminal receipts, старый hard .35 и
результаты не переписываются. Никакого favorable retry, held или promotion.
Machine contract: [`data/v6_contract40_plan.json`](../data/v6_contract40_plan.json).
Текущий статус исполнения и фактические CI identities —
[отчёт стадии](reports/v6-contract40.md), не этот prospective contract.

## 1. Основная метрика и предел сопоставимости

1. Пороги выбираются **только на внутреннем TRAIN CV**. Honest outer OOF —
   основной результат каждой recipe. Рецепт выбирается по outer OOF; затем
   full-TRAIN model и policy фиксируются до единственной финальной VAL проверки.
2. Исторический VAL-selected результат всегда рядом как **`selection-inflated`**.
   Это предупреждение об adaptive selection, **не измеренная величина inflation**.
   Historical .4369747899 против нового frozen-control .3434343434 не изолируют
   threshold-selection bias:2584→946parent,1638непрослеживаемых v19 исключены,
   fit-local microclaims и отсутствие generated head units тоже меняют модель.
3. Reused VAL150 не становится независимым от новой заморозки. Прежние decoder,
   alpha и исследовательские решения уже имеют VAL exposure. Outer551 и VAL150
   не одна выборка; их прямую разность нельзя выдавать за bias estimate.
4. Досье хранит **все42 существенные исторические строки** в
   [инвентаре](../data/v6_historical_rebaseline_inventory.json).18строк получают
   явно помеченную conservative recipe reconstruction;24остаются **не измерено**
   в текущем scope. Это не «весь исторический re-baseline выполнен».
   Доступные старые CI копируются из своего evidence; отсутствующие CI — `null`,
   не соседняя модель/ноль.106старых selective policies — не106новых моделей.
5. Exact old simultaneous gold+silver mixing не восстанавливается вопреки новому
   требованию sequential→gold-only.6000не маскируются под800. MLP/joint/177M
   требуют собственных fold-excluded inputs/refits; full-TRAIN predictions этих
   моделей **не являются OOF**. Specialist/contradiction experiments не добавлены:
   старые0VAL candidates — **«непроверенный сценарий»**.

## 2. Контракт и выбор без outer-label подгонки

Hard operating budget **tokenFPR≤.40**; quality target **SpanF1≥.50**.
`.35` — **только soft preference при абсолютно равном F1**, не фильтр и не
штраф, способный выбросить более высокий F1 в диапазоне(.35;.40].

- Сначала измерить **все19 зарегистрированных arms**.
- Feasible: наблюдаемый honest outer OOF tokenFPR≤.40, без округления и без
  использования границы CI для спасения точки.
- Выбрать максимум measured outer OOF F1 среди feasible; exact tie → preference
  FPR≤.35 → fixed preregistered simplicity/order. Это bounded policy search,
  **не обещание глобального optimum** по всем возможным cuts.
- При отсутствии feasible arms: winner=null, **нет full fit/VAL/rescue**.
- Никакой корректировки порогов по outer labels. Они используются только для
  оценки и заранее разрешённого выбора recipe. Inner cuts строятся отдельно.
- FPR(.35;.40] — в пределах **FPR-части** point contract; это не выполнение
  F1≥.50 и не population guarantee. Всегда публиковать F1/FPR point+CI.
- Research-v2: как минимум OOF≥matched control+.01 и frozen VAL≥new control.
  Старый дополнительный historical .436975 non-regression guard сохранён
  для названия v2 и показывается отдельно как нематченный/exposure-qualified,
  не критерий выбора OOF winner. Старые v1 gates/results не изменяются. Даже v2 point gates
  не доказывают uplift: CI/multiplicity и историческая exposure остаются рядом.

Архивные optional points .457940/.474059 превышают **и .40**. Они не принимаются
ретроспективно. Здесь — новые refits и TRAIN-only calibration, а не новая подпись
под прежними предсказаниями.

## 3. Зафиксированная решётка19 arms

- Fresh conservative common_control; independently refit native lexical(alpha0).
- Gold-only HGB weight1.
- Полный **2×2×2**: RuFacts absent/present × synthetic800 absent/present ×
  gold weight1/4. Названия восьми arms и все12edges — machine plan.
- Sequential MT750→gold×4 и RuFacts+MT750+**800**→gold×4 (не старые6000).
- Четыре lexical families отдельно + их union, с fit-local TRAIN-document IDF.
- Один common_union_features ranker/head; **не** четыре specialist routes.

Все corrected endpoints обязательны: ошибочные координаты не возвращаются ради
F1. Scoring reference fixed corrected TRAIN gold551/213; VAL150/49 неизменён.
Gold×4 — реальное изменение effective weights lexical/gate/head, не replication
людей. Synthetic **тот же fixed800**, не новая генерация/перевыбор по outcomes.

### Стадии fitting

Parent-HGB control: lineage-safe parent+fit-local1400-unit augmentation для
lexical/gate; head — только eligible original parent, реальные cached20input
statistics. Generated head microclaims0. Gold recipes — existing human-origin
551, не новые A/B labels. Head сохраняет actual frozen encoder summaries,
но supervised risk/old gate/old model/old config удалены и заново обучаются.

Sequential:120raw-threshold logistic trees на объявленном pretraining source;
далее3gold-only passes, каждый обновляет bias/all existing leaves и добавляет40
новых деревьев. **Последний checkpoint всегда**, нет выбора по VAL/outer folds.
Если silver отсутствует, initial120 тоже gold-only. Gold weight4 применяется
ко всем gold stages и fresh gate/head; при silver pretraining gold отсутствует.

RuFacts: weak classification weight.2, unknown candidates weight0, anchors не
boundary gold. MT750: weak transferred targets×.2, не русская human разметка.
Filtered800 candidate weights исходного фильтра; при объединении с другими
silver источниками нормируются до20%total pretraining effective mass
(`synthetic mass=.25×other-source mass`). Если800единственный pretraining
source — исходные source-balanced synthetic weights, без скрытого gold replay.

## 4. Isolation / calibration / uncertainty

Три label-blind whole-document/source folds на gold; ровно один outer prediction
на каждую из551пар. Для outer fold f: calibration=(f+1)%3; inner model исключает
**оба** этих folds, outer model исключает outer. Transitive document/parent/donor
isolation применяется ко всем fit sources. Full-TRAIN IDF/augmentation запрещены
в fold models; IDF строится только по retained parent documents данного fit.
Fixed800/MT750 не уменьшаются тихо при overlap: preflight fail closed.

Политика: neutral per-type cuts.5/gate0, fixed decoder/alpha, два bounded
multistart walks с hard.40 и полный pair-gate frontier. `.35` не hardcoded в
новом selector; старые `operating_point.py`/`oof_v6.py` **не изменены**.

Всего114fresh inner/outer bundles +114independent-process exact repeats.
Каждый bundle содержит3supervised components. После выбора — только winner+
control full fits (или один control, если он победитель), также exact refits.
Ни одна другая arm не получает VAL. Full-data policy выбирается на TRAIN
pooled OOF tables, **её selection metric не honest outer OOF** и помечена отдельно.

20 000shared whole-document/source-component bootstrap draws(seed20261204)
primary; whole-pair sensitivity(seed20261203). Семь count fields, все matrices,
points и CI. Fixed family **30contrasts**:18non-controls vs control +12factorial
edges. SpanF1 Holm30 и Bonferroni simultaneous CI; tokenFPR отдельная family30.
Winner — всё ещё максимум по19recipes, не selection-corrected estimate; bootstrap
не повторяет fitting/policy/recipe selection и не измеряет annotation noise.
Перекрывающиеся fit-folds, decoder history, domains и unknown upstream exposure
ограничивают generalization. Non-significance≠equivalence/ceiling.

## 5. Последовательность CI и receipts

`train.yml component=v6-contract40 contract40_stage=`

1. `fixtures`: source pins и все authored mechanics, без corpus access.
2. `preflight`: отдельно once-only, все7full/outer/inner populations ×19recipes;
   реальные inputs/lineage/cache/IDF checks, **0fits/inference/policy/metrics**.
   После SUCCESS архивируется отдельный receipt с plan/report/artifact identities.
3. `select`: только после committed same-plan preflight receipt; first attempt,
   полная решётка, uncertainty/table, frozen winner/control; **0VAL inference**.
4. `confirm`: только после committed selection receipt+hashes и feasible winner;
   zero fit/search, одна VAL confirmation. При no-feasible stage не dispatch.

Все ошибки публикуются; повтор после numerical fit не разрешён. Zero-fit repair
требует раскрытого incident, не молчаливого retry. Reports small/public; raw data,
weights/npz и human files — Actions artifacts, не Git и не public annotations.

## 6. Human / fresh evaluation / product

Human handback идёт собственным CI: два sealed independent complete passes,
κ pair/token/by-type, reference diff, pending/validated arbitration status,
before/after/reason.125MTweak references и125«нет эталона» не объединяются в
«ошибку gold551». После полного арбитража появляется **proposal**, не retrain.
No automatic TRAIN admission; curator allocation и отдельное TRAIN authorization
обязательны. Принятые human labels получают высший приоритет в будущем rebuild.

[Costed fresh-eval proposal](annotation/new-gold-v6-fresh-eval-proposal.md):
50–100реально новых пар на TRAIN-unexposed documents, separate quarantine до
любого model access; exposed250 остаются train+audit с caveat, не independent eval.

Held untouched. Future held — только отдельное разрешение и frozen policy/model
**до** доступа; никакого tuning. Warm1k/cold50k speed gates остаются **red/frozen**;
runtime/thresholds не ослабляются. PR50 draft, merge/promotion не выполняются.
