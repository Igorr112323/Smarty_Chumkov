# P1A-AC-EVIDENCE / ZERO-FIT — P1A-R1

**ACCESS-BLOCKED / NO NEW FIT AUTHORIZED. Полный STOP.**

## 1. Изоляция checkout и scope

Старый checkout не ремонтировался. Stale HEAD `b3b97f418e701d1f9d0d1936b5af7ed2779bc6d8` остался на исходной branch. Bounded fingerprint до/после совпал: 39 modified, 5 deleted, 499 untracked; status SHA256 `52880cf572403ac691efa7734a0f11f07f3de23424c631b291a1c354a9cd3699`, binary diff HEAD SHA256 `d7777da150892eab46ed55e9ad0ea8de8090b0a7bf3a9bb301382b6db21f0d58`. Ничего из dirty tree не копировалось; tests/collector там не запускались.

Разрешённые fetch + новый sibling detached worktree дали чистый base `f5c1c2af87aa07a0ebeebbe482b513f00367197e`: пустые status/staged/unstaged diff до работы. Собственная новая `.venv`; tools/spanver/tests разрешаются из нового worktree. P0B reports, annotations, workflows и CI не менялись.

Прочитаны исходный P1 report/JSON, W7/W8/calibration/repair/budget/transport/seal code и планы/receipts. P1 JSON SHA256 `e04ef68cf1752aa11b1867358d18f6514823a35bf14c491783ab3b6e1c86f144` совпал; все 19 mechanistic code pins и три plan SHA совпали. Дополнительно 8 W7 и 3 W8 файла побайтно сравнены с source commits. Исторический P1 base — контекст, не base нового diff.

## 2. Genuine sources: metadata доступна, ZIP transport заблокирован

Authenticated API независимо подтвердил completed/success, attempt 1, workflow_dispatch и exact source:
- W7 run **49262227885**, SHA `749166a9ae0a29ca1f3b2ee45af86a45306c3669`, workflow `v7-wave7-selection-continue.yml`.
- W8 run **49266076106**, SHA `d1d5a1c303bad4e02bbd9ac28a6f8595116880ad`, workflow `v7-wave8-fixed-policy-gate.yml`.

W7 names/digests сверены с P1 JSON и W8 parent plan; W8 единственный FULL5 artifact — с runner/workflow, authentication/publication receipt и run API. W8 folds являются members одного FULL5 ZIP, не пятью выдуманными artifacts.

| Source | Artifact ID | ZIP bytes (API/receipt) | Expected ZIP SHA256 |
|---|---:|---:|---|
|W7 fold 0|16738244324|13152858|`cf7cd848d06299030e9647fbf140615ecacfe668e331b5710b24ebc0f6d85bc3`|
|W7 fold 1|16738792885|13147393|`5eb5fefd0509ad501a89144bfffe611122f6b96517017460a137d9ceeeae5a66`|
|W7 fold 2|16738826149|13174197|`e8b042c5217412a1e9e297e916ffad9e0e044c30674bea6e27bc0390551dc3cb`|
|W7 fold 3|16739700438|13179432|`52835ed5715157ddbe9107d905501a99d4cfaa44cd4b20fedbfc847c8f20ac23`|
|W7 fold 4|16738353893|13177648|`f2b2dd637f56789aa2360290c37ec0f3588e5e1c5fa1aa5c7ce2366704f73c80`|
|W8 FULL5|16739813923|5757006|`b8f07aeb50da23422f946f2a16bd4ba99ad0d69be7e1f3a20da4ee2625223145`|

**Не выдаётся за доступ:** совпадение API digest не означает локально проверенные ZIP bytes. Две попытки только для W7 fold 0: `gh api .../zip` → exit 1 / TLS EOF; затем альтернативный authenticated REST reader (алгоритм Location-only/no-follow → direct signed GET) → transport error. Достигнутая фаза второго способа отдельно не зафиксирована; успешное получение 302/ZIP не заявляется. Raw error первого способа не сохранён; его SHA256 — `21217a4473a1fdbf6f7ad3fa52068bc25454d78cd6ad53777b1c1617fb4ffdea`. Token и signed URL оставались только в памяти; не печатались и не передавались сторонним сервисам. Anonymous/browser/proxy обхода не было.

Private temp dirs/ZIP удалены finally после обеих попыток. ZIP digest locally verified: **0**; selected/forbidden members opened: **0/0**; selected bytes: **0**; mixed ZIP persisted: **0**; T/VAL/held payloads opened: **0**. Число потенциально полученных transport bytes не измерено и оставлено `null`, не объявлено нулём. W7 folds 1–4 и W8 ZIP не скачивались после общего blocker.

## 3. Что реализовано и что реально измерено

Новый diagnostic-only stdlib reader не использует общий transport. До payload IO проверяет source binding, outer size/SHA, весь central directory на safety и однозначный exact allowlist; ZipFile.open вызывается только с allowlisted ZipInfo. Не читает ci-handoff, mixed C-T members, heads, gold или T. Разрешён один необязательный wrapper; traversal/дубликаты/aliases/links/special/encryption/неподдержанное сжатие отклоняются до открытия.

Заранее заданные bounds: ZIP ≤64 MiB, ≤4096 entries, member ≤64 MiB, total ≤256 MiB, ratio ≤1000. Temp dir 0700, ZIP 0600, cleanup failure terminal. Raw selected bytes могут возвращаться только в память; reusable cache/extraction отсутствуют. W7 allowlist — 18 необходимых members/fold; W8 — 25 C-only members в FULL5 ZIP. A-inner-records не открывался: optional coverage evidence нельзя объявить наличествующим по одному имени.

Добавлены count-identity, fixed-ten-choice cross-binding и selector-equality auditors. **Они проверены только synthetic тестами, не исполнены на campaign данных.** Это не завершённый A/C analyzer и не COLLECTED_PARTIAL.

Новые реальные A/C universe/anchor/feature profiles, C policy/count/gate tables, five-fold stability и W7↔W8 parity: **всё `null / access_blocked`**, не нули. Никаких fitted-A scores или heads не реконструировалось. Candidate probability/rank/first-loss statistics из семи counts не идентифицируются.

### W8 fold 4

Из committed P1 известно только `.4/.4/.4/.4/null`. **Причина fold 4 остаётся `null / access_blocked`**: 10×5 сохранённых C totals не прочитаны. Таблица не восстановлена из T-контекста, а synthetic tie пример не назван историческим результатом.

`gate_threshold=null` = **gate disabled / original frozen baseline**, не whole-answer empty. Исходный audit key среди FPR≤.40: `(SpanF1, tokenFPR≤.38, −tokenFPR, candidate_threshold is None, −grid_index)`. Четвёртый компонент относится к base candidate threshold, не gate threshold; при fixed nonempty base он постоянен. Требуемая цепочка eligible → F1 ties → ≤.38 → lower FPR → earlier index реализована для equality audit, но её фактические counts/reason для fold 4 неизвестны.

## 4. Остаточные null — availability, не отрицательный scientific результат

`not_physically_saved` ниже означает «нет в разрешённых физически отдельных members согласно коду записи», не отсутствие любых bytes в запрещённых mixed artifacts. Coverage, существование которого не проверено, отмечено access_blocked, а не fabricated not-saved.

| Запрос | Статус | Machine reason | Минимальный будущий member/protocol |
|---|---|---|---|
|A_universe_anchor_counts|access_blocked|`A_members_unread`|`A_only_design`|
|A_anchor_reuse_multiplicity|access_blocked|`A_members_unread`|`A_only_design`|
|A_BCE_competitor_role_counts|access_blocked|`A_members_unread`|`A_only_design`|
|A_excluded_feature_profiles|access_blocked|`A_members_unread`|`A_only_features`|
|A_document_coverage_profiles|access_blocked|`optional_A_record_not_opened`|`A_only_coverage_if_saved`|
|A_full_gold_multiplicity_by_pair|not_physically_saved|`anchors_omit_unrepresentable_gold`|`A_only_gold_cardinalities`|
|A_genuine_head_OOF_scores_ranks_margins_stage|not_genuine_head_oof|`head_fitted_on_all_A_no_nested_head_oof_saved`|`nested_upstream_and_head_exclusions`|
|C_policy_seven_counts_emission_multiplicities|access_blocked|`C_members_unread`|`C_only_counts`|
|C_gate_quantiles_AUROC_AUPRC_confusion|access_blocked|`C_members_unread`|`cross_bound_C_gate`|
|C_policy_fixed_gate_contrast|access_blocked|`C_members_unread`|`C_only_counts`|
|C_same_index_and_own_policy_scorer_contrasts|access_blocked|`C_members_unread`|`C_only_counts`|
|C_threshold_decoder_sensitivity|access_blocked|`C_members_unread`|`C_only_counts`|
|C_candidate_quantiles_AUROC_AUPRC_ranks_margins|not_physically_saved|`candidate_scores_only_in_forbidden_mixed_member`|`C_only_candidate_scores_and_matching`|
|C_all_candidates_high_or_low|not_physically_saved|`zero_emission_does_not_imply_all_candidates_low`|`C_only_candidate_scores`|
|C_universe_absence_and_full_per_gold_first_loss|not_physically_saved|`seven_counts_do_not_identify_candidate_or_gold_stages`|`C_only_stage_journal`|
|C_paired_span_identity_transitions|not_physically_saved|`seven_counts_do_not_identify_span_identity`|`C_only_stage_journal`|
|A_C_four_gold_type_breakdowns|access_blocked|`type_labels_only_mixed_gold`|`separate_A_C_type_aggregates`|
|A_C_candidate_score_calibration_shift|not_genuine_head_oof|`A_head_OOF_absent_and_C_scores_mixed`|`nested_A_head_OOF_and_C_only_scores`|
|W7_W8_cross_binding|access_blocked|`C_members_unread`|`cross_bound_C_gate`|
|W8_fifty_choice_table|access_blocked|`W8_members_unread`|`W8_C_only_ten_choice_counts`|
|W8_fold4_null_reason|access_blocked|`W8_members_unread`|`W8_C_only_ten_choice_counts`|

Identifiable при успешном source-bound доступе: A universe/anchor/design facts; C final counts, policy-fixed whole-answer gate effect, emission multiplicities и bounded threshold/decoder contrasts. Нельзя смешивать same-policy-index scorer contrast с each-arm-own-policy contrast: второй включает C policy choice и не является causal scorer effect.

Неидентифицируемы из семи C counts: per-gold top-k → threshold → NMS/count/min-length first-loss и paired span identity transitions. Zero emission не доказывает all-candidates-below-threshold. A anchor multiplicity — не полный gold multi-span histogram; fold-occurrences — не unique population. Scores разных folds не считаются сопоставимо откалиброванными.

## 5. Механизмы и границы вывода

| Механизм | Новый P1A вердикт | Основание |
|---|---|---|
| Pair gate / clean abstention | unresolved | C-only policy-fixed effects не прочитаны |
| Nonexclusive anchors, ranking/localization | unresolved | Допустимость по source известна; эмпирическая частота не измерена |
| C threshold/decoder/gate instability | unresolved | Нет C policies/counts для сравнения folds |
| Candidate universe absence | unresolved по новым данным | Старые A cardinalities 210 representable / 201 exact / 3 absent ослабляют absence-only объяснение, но не заменяют C stage attribution |
| Feature/document coverage limitation | unresolved | 16-feature profiles/coverage не прочитаны; сжатые lexical/DL inputs не равны отсутствию document информации |

Факты W7/W8 из исходного P1 отделены от новых измерений (их нет). Исторические T `exact TP 50→54`, `nonexact TP 22→3` не доказывают paired transitions или причинность localization loss. Нового T per-pair/per-type анализа нет.

Арифметика, не прогноз: frozen `72/105/141`; удалить даже все 81 исторических clean FP-spans → `72/24/141`, SpanF1 `144/309≈.4660<.50`. Удаление 40 FP + recovery 21 FN дало бы `93/65/120`, `186/371≈.50135`, но неизвестный actual tokenFPR. Поэтому gate-only не предлагается как достаточное SpanF1 решение. Нужны FN recovery **и** FP control; contractual actual FPR≤.40 остаётся обязательным.

## 6. Ровно одно предложение следующего GO — НЕ разрешение его выполнять

**P1B-IOU-SET-NULL-SINGLE-ATTEMPT** — минимальный forward diagnostic-producing эксперимент с одной содержательной гипотезой: independent candidate BCE + exact-localization pressure может ухудшать evaluator-consistent IoU≥.5 multi-span recall при конкурирующих positive anchors; set-level error и empty-set competition могут уменьшить FN без uncontrolled clean FP. Это source-мотивированная гипотеза, **не установленная P1A причина**. Новые данные не позволяют честно объявить intervention выбранным по измеренному bottleneck.

**Один основной intervention:** заменить только loss существующего W7 residual MLP на IoU-set structured hinge с ∅. Native universe, 16 excluded features, MLP 24 hidden units, initialization/400 updates/optimizer/seed и inference decoder grid заморожены; новых features, encoder/lexical/IDF fits, gate wave или generic pairwise ranker нет. Frozen TV0/e6 — неизменный control.

До отдельного GO фиксируется target construction: на A gold сформировать детерминированный evaluator-best feasible native multi-span set S* с **injective** candidate↔gold matching при IoU≥.5; только исходные candidates и геометрии существующего decoder family, без invented spans. Tie: evaluator SpanF1, total matched IoU, затем исходные indices. Nonrepresentable/conflicting gold не удалять, документировать aggregate ceiling. Clean target — ∅. Hard sets берутся только из неизменного native decoder grid плюс feasible target и ∅; set score — сумма тех же residual candidate logits, loss `max(0, max_S[SpanF1_A(S*,G)−SpanF1_A(S,G)+score(S)−score(S*)])`, fixed pair normalization. Relative delta не выдаёт unavoidable absence за устранимый loss. Match/SpanF1 для delta — неизменный evaluator; discrete hard-set construction detached. Нет exact-boundary бонуса; не softmax с принудительным одним span. Это одно изменение objective, labels derived only from A, не предложение новой candidate lattice или T error mining.

**Почему SpanF1:** loss оценивает matched whole multi-span sets и ∅, а не token union/existence; injectivity не награждает один candidate за несколько anchors. На clean loss требует предпочесть ∅. Улучшение не гарантировано; mismatch training set scores vs frozen inference threshold/decoder — заранее признанный риск, который C diagnostics обязаны показать.

**C и единственная попытка:** только genuinely excluded C scores; исходный C grid, budget .40, tie preference .38 и остальные tuple components неизменны. Ни pooling fold score scales, ни extra search/fallback. До запуска зафиксировать C success condition: каждый fold соблюдает actual tokenFPR≤.40; pooled **counts**, не scores, дают ≥.02 абсолютного SpanF1 прироста над frozen control и positive matched-TP не снижается; суммарные clean FP-spans не растут. Одновременно публиковать fold counts, clean multiplicities, per-gold universe/threshold/NMS/count/min-length losses, anchor conflicts и gate-disabled contrast. Публикация отрицательного результата обязательна; без favorable rerun, подбора seed или второго intervention.

**FULL5 не разрешён сейчас.** Лишь отдельный прямой GO может заранее зарегистрировать одну единственную FULL5 попытку после C condition выше и полностью сохранённых C diagnostics. При провале C — terminal negative report, никакого FULL5. При успехе T открывается только после lock policies в той future authorized attempt, однократно. Даже положительный FULL5 не разрешает VAL, held, successor или contractual PASS; held≥.50 при actual tokenFPR≤.40 и speed contract проверяются отдельно.

**Физическая изоляция с первого запуска:** отдельные A-only/C-only/T-only score и stage members с независимыми row orders, receipts и digests; никаких C-T containers. C-only содержит candidate probabilities/matching labels, policy-fixed per-gold stage loss, clean/positive gate data и aggregate type fields; source/run/fold/policy bindings обязательны. T-only записывается только в разрешённой future FULL5 фазе, не читается для выбора. Публичный exporter выдаёт только guarded bounded aggregates.

**A head-OOF не нужен для выбора этого intervention и не заявляется.** A training scores остаются in-sample; диагностический выбор опирается на genuinely excluded C. Если позже понадобится genuine nested head-OOF, held head partition исключается не только из head fit: для features всех head-training rows upstream encoder/lexical/IDF fits тоже обязаны исключать held head partition; held features строятся upstream fit без него. Разделение текущей A-inner-matrix этого не обеспечивает. Такой nested protocol требует отдельной регистрации и не входит в предложенную минимальную попытку.

**Стоимость:** новых тяжёлых dependencies нет. Нужен тот же W7 residual MLP по native candidates, asymptotic inference O(N×16×24); set construction/hinge — training-only, inference decoder прежний. Дополнительное время против frozen control **не измерено**, скорость не объявляется бесплатной. Договорный speed debt и lineage debt остаются открыты.

## 7. Проверки, воспроизводимость, commit и STOP

JSON — captured sanitized receipt + availability, не повторный network collector. Две независимые offline сборки из одних committed inputs byte-identical; raw A/C bytes недоступны, поэтому regeneration из прочитанных native members **не заявляется**. Recursive schema закрыта: exact keys/enums/hashes/scalars и ограниченные source/residual tables; blocked measurement fields обязаны быть null. MD генерируется только после guard, внешние strings не интерполируются.

Focused synthetic tests охватывают reader isolation/security, cleanup, count identities, W7↔W8 parity, exact selector equality/tie chain, null semantics, leak canaries и deterministic output. Существующие P1 14 cases не менялись. Из W7/W8 запускаются только явно перечисленные runnable authored calibration/gate tests без model fitting, fake GITHUB context или закрытых payloads; полные файлы с такими операциями не запускаются. Нет skip/xfail/deselect и CI-repair.

Фактические локальные команды (Python 3.11.2, собственная новая venv; каждый запуск без skip/xfail/deselect):
- `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q tests/test_v7_ac_saved_evidence.py` — **74 passed**.
- `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q tests/test_v7_span_mechanism_diagnostic.py` — **14 passed**, исходные cases/файл не изменены.
- Команда ниже — **11 passed** (один W7 calibration и десять W8 gate cases с параметризацией):
```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q  tests/test_v7_selection_repair.py::test_fixed_C_grid_and_gate_factorization_match_every_frozen_decoder_on_authored_inputs  tests/test_v7_wave8_fixed_policy_gate.py::test_only_gate_threshold_changes_and_every_C_pair_count_is_retained  tests/test_v7_wave8_fixed_policy_gate.py::test_whole_answer_subset_and_per_pair_FP_tokenFP_monotonicity  tests/test_v7_wave8_fixed_policy_gate.py::test_all_ties_keep_no_gate_and_exact_original_predictions  tests/test_v7_wave8_fixed_policy_gate.py::test_T_gold_cannot_change_the_C_choice_or_the_target_decisions  tests/test_v7_wave8_fixed_policy_gate.py::test_C_order_scope_and_finite_gate_guards  tests/test_v7_wave8_fixed_policy_gate.py::test_base_recalibration_is_prohibited
```

JSON SHA256 приведён в финальном ответе. Diff/AST/scope guard и `git diff --check` выполняются перед единственным commit/push. Message включает `[skip ci]`, чтобы не открыть automatic VAL workflow. Parent должен быть exact clean base; origin проверяется до/после push, старый fingerprint — повторно.

**NO NEW FIT AUTHORIZED. Полный STOP.** Ни предложенный research GO, ни FULL5/VAL/held/dispatch/rerun/watchers/merge/tag/release/successor не исполняются. P1 не снят полностью, contractual/held/VAL PASS не объявляется.
