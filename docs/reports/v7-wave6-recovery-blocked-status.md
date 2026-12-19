# Wave6 — missing-only recovery: terminal BLOCKED, принятые FULL5 результаты

**Wave6 INCOMPLETE / FAIL-closed: две mixed FULL5 и automated-consistency приняты, legal/self-training отсутствуют; это не отрицательный трёхветочный FULL5-вердикт и не разрешение на VAL.**

## 1. Терминальное состояние и точная граница полномочий

- Recovery [49169117855](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49169117855), attempt1, source `930b1a76c41bbd2c41ee7826cd5ec094d188e3b6`: **completed / failure**. GitHub updated_at `2026-12-13T22:03:21Z`.
- Admission151255522258 и raw-only adopted audit151255937176: **success**. Collector151257144131: **failure**, не «ещё выполняется». Аутентифицированный common report имеет `complete_wave6=false`, `all_pass=false`.
- Original [49164061914](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49164061914) тоже terminal failure; read-only полная API-страница содержит45 jobs:17 success/18 failure/10 skipped. Все16 исходных teacher-shard jobs завершились failure. Причины остальных15 здесь не диагностированы; они **не повторялись**. Прежний41-job nonterminal snapshot остаётся историческим.
- Dispatch original/recovery не повторялся. Useful jobs не отменялись. Приняты10 completed mixed-fold packets и5 diagnostic-fold packets; завершённые encoder/lexical/IDF/meta fits не переигрывались.
- Actual completed **новых** encoder fits по legal/gold_repeat_control/legal_clean_control/self_training: **0/0/0/0**. Missing collector entries: **100**. Scheduled counts не объявляются выполненными fits.

### Legal: прежний metadata-блок снят, новый source listing FAIL

Точечный exact-byte BSD-MD5 adapter уже активирован отдельным recovery commit; прежний GNU-only parser больше не является местом этого traceback. Approved revision `bb7469fad96be0ccbef44d2f22f03f0745948ee0`, пять lite volumes, оба notices, шесть исключений,8k+8k/eight-types/own-A TV≤.05 **не изменялись**.

Новый authenticated traceback `fee41b0feaee43faaa99b4b4286e712ead4e343ad0333d2a63423192a4015ab2`: `tools/v7_legal_transport.py:210`, **`subprocess.CalledProcessError`, `7z l -slt -ba`, exit2**. Это подтверждено read-only [49170690770](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49170690770), source `74260f44ed0f51e5acc87e8c7356b541c76f5388`, completed/success.

**Подробная причина utility exit2 пока не подтверждена**: job-log endpoint недоступен; checksum failure, неподдержанный split-ZIP или повреждение архива не угадываются. Первый read-only reader49170175110 упал; reader-only correction сохранила trace evidence независимо от log transport. Ни один diagnostic не скачивал source volumes/XML/models, не запускал новый intake или fit. На этом этапе не активирован новый archive/source retry.

### Self-training: единственный разрешённый retry исчерпан

Только shard6 был повторён после read-only исходного traceback. Job151255937210 снова FAILED с **`unmapped nonspace source characters; no silent truncation/normalization`**; trace SHA `252444ab3089676c972080fceefa10bc57bd281b57577a992faba02d37c161d6`.

Frozen offsets/windows/QC остались строгими. Нет Unicode normalization, расширения offsets, truncation, удаления примеров, понижения confidence/drift/quota minima или дополнительного retry. Pool2605 — изолированные unlabeled inputs, **не** уже принятые pseudo-labels и не human gold. Нет admitted all16 shards и self-students. Recovery driver явно отказывает self-training fits.

## 2. Primary scientific table — C.40, actual tokenFPR≤.40

Каждый готовый V7 FULL5 point: **551 пара/213 gold-spans**, token positives7396/negatives13440, прежние A/C/T. Historical GBM — отдельный3fold reference, **не paired same-protocol comparison**. Missing metrics обозначены «—», не нулями.

|Arm / scope|SpanF1|Actual tokenFPR|Span TP / FP / FN|Статус|
|---|---:|---:|---|---|
|Historical GBM, C.35 / другой3fold procedure|0.3715596330|0.3763392857|81 / 142 / 132|historical, NOT paired|
|Frozen TV0/e6|0.3692307692|0.3133184524|72 / 105 / 141|adopted FULL5; within actual budget|
|Lexical native only|0.3324937028|0.3731398810|66 / 118 / 147|adopted FULL5; within actual budget|
|Lexical projection only|0.3443037975|0.3883184524|68 / 114 / 145|adopted FULL5; within actual budget|
|mixed-gbm-small-base-boundary|0.3341772152|0.3648065476|66 / 116 / 147|actual FULL5; within actual budget|
|mixed-gbm-base-boundary|0.3588390501|0.3176339286|68 / 98 / 145|actual FULL5; within actual budget|
|Legal quotation-fidelity distortions|—|—|—|NOT COMPLETED, не отрицательная метрика|
|Gold-repeat matched control|—|—|—|NOT COMPLETED, не отрицательная метрика|
|Legal-clean matched control|—|—|—|NOT COMPLETED, не отрицательная метрика|
|Self-training student|—|—|—|NOT COMPLETED, не отрицательная метрика|

Обе завершённые mixed primary точки не превысили frozen SpanF1.3692307692. Это факт об этих двух configurations, **не отрицательный итог всех трёх ветвей wave6**.

### Conditional CI95 для готовых mixed primary points

|Arm|SpanF1 CI95|tokenFPR CI95|
|---|---|---|
|mixed-gbm-small-base-boundary|[0.270557029, 0.397959184]|[0.302734251, 0.425048900]|
|mixed-gbm-base-boundary|[0.293628809, 0.423691170]|[0.257466789, 0.377482860]|

CI условны на frozen fits/C-policies, source-component bootstrap; не selection-corrected и не гарантия population FPR. Верхняя граница FPR CI может превышать.40 при допустимом point. Paired superiority над historical GBM не заявляется.

### Sensitivity C.35/.38 — только описательные, не T-selected rescue

|Arm|C-budget|SpanF1|Actual tokenFPR|Span TP / FP / FN|
|---|---:|---:|---:|---|
|mixed-gbm-small-base-boundary|0.35|0.3189189189|0.3107142857|59 / 98 / 154|
|mixed-gbm-small-base-boundary|0.38|0.3290488432|0.3517113095|64 / 112 / 149|
|mixed-gbm-base-boundary|0.35|0.3636363636|0.3030505952|68 / 93 / 145|
|mixed-gbm-base-boundary|0.38|0.3588390501|0.3176339286|68 / 98 / 145|

### Unrestricted — отдельно и ineligible для primary

|Arm|SpanF1|Actual tokenFPR|Span TP / FP / FN|
|---|---:|---:|---|
|mixed-gbm-small-base-boundary|0.3440453686|0.5522321429|91 / 225 / 122|
|mixed-gbm-base-boundary|0.3752577320|0.5037202381|91 / 181 / 122|

## 3. Token/answer points и raw counters, без нового threshold selection

|Configuration|Token F1 / FPR|Token TP / FP / FN / TN|Answer-existence F1 / FPR|Answer TP / FP / FN / TN|
|---|---|---|---|---|
|Frozen TV0/e6|0.5525626637 / 0.3133184524|4431 / 4211 / 2965 / 9229|0.5161290323 / 0.2275280899|96 / 81 / 99 / 275|
|Lexical native only|0.5087413638 / 0.3731398810|4234 / 5015 / 3162 / 8425|0.5305039788 / 0.2303370787|100 / 82 / 95 / 274|
|mixed-gbm-small-base-boundary|0.4930466213 / 0.3648065476|4024 / 4903 / 3372 / 8537|0.5092838196 / 0.2415730337|96 / 86 / 99 / 270|
|mixed-gbm-base-boundary|0.5091699150 / 0.3176339286|3984 / 4269 / 3412 / 9171|0.4944444444 / 0.2134831461|89 / 76 / 106 / 280|

**Дополнительная product token цель≥.50 при≤.40 уже эмпирически выполнена frozen point.5525626637@.3133184524**; answer existence той же конфигурации.5161290323@.2275280899. Формальный M2≥.58, scientific SpanF1>.372, VAL/held/generalization/release этим не закрываются. Измерена исходная own-T allocation, не произвольный production route.

Профиль сохранён в [data/v7_working_token_product_profile.json](../../data/v7_working_token_product_profile.json), [протоколе §12](../protocol.md) и [юридическом меморандуме A7](legal-memorandum.md#a7). User reference.694@.304 не аутентифицирован здесь по source/profile/metric scope и не подставляется.

## 4. Gold-consistency — отдельный AUTOMATED PROXY, не human agreement

|Automated comparison,551 пар|Span IoU.5 F1|TP / FP / FN|Token Cohen κ, automated views only|
|---|---:|---|---:|
|Gold vs rule|0.0000000000|0 / 210 / 213|0.0045274317|
|Gold vs frozen model|0.3692307692|72 / 105 / 141|0.2753584428|
|Gold vs paraphrased-document model|0.3462532300|67 / 107 / 146|0.2502369629|
|Frozen vs paraphrase model|0.8945868946|157 / 20 / 17|0.8816514542|
|Rule vs frozen model|0.0000000000|0 / 210 / 177|0.0093484592|

Paraphrase changed526/unchanged25. Frozen↔paraphrase exact-boundary-set agreement.9147005445; pair-existence agreement.9437386570. Все213 original gold-spans сохранены.

Это error-navigation/proxy, не независимое переаннотирование: **human-human agreement=null, proven annotation ceiling=null**. Потолок.45–.50 этими данными **не доказан**. Disagreement не доказывает ошибку gold; shared-weakness/data-bottleneck causal account остаётся гипотезой. Human semantic/legal review не проводился. **Дословная цитата ≠ свободный пересказ.**

Diagnostic `original_gold_reference_sha256` — digest отображения pair→gold-spans, не SHA исходного TRAIN ZIP/member и не попытка сменить reference. Native collector сверил unchanged original gold.

## 5. Следующая волна — подготовлена, но не выдана за исполненную

Созданы [пререгистрация](../protocol/v7-next-wave-token-product-sweep.md), unsealed plan `data/v7_next_wave_token_product_plan.json`, native-source runner и authored tests. Четыре заранее заданных profiles, original5 folds; exact token/answer curves по всем unrounded breakpoints+abstain, frozen geometry, честный own-C objective и отдельно labelled pooled TRAIN-OOF development selection. Raw11-count sparse matrices, CSV/JSON/SVG и conditional paired bootstrap предусмотрены кодом.

**Фактические новые token/answer CSV/SVG кривые ещё не выполнены; product workflow не dispatched.** `execution_sealed=false`, `actual_complete_wave6=null`; guard отказывает до API/payload IO. Authored fixture outputs не объявляются scientific results. Следующая activation не требует нового source/successor согласия, но требует настоящего complete-wave6 table/verdict; source/QC FAIL не превращён в отрицательный decision для обхода этого условия.

Нет нового обещанного60–90h ETA: при таком QC-блоке оно не обосновано. Не запускаются новые blanket retries, completed-fit replay или неразрешённые методические обходы.

## 6. Проверяемость

- [Terminal receipt](../../data/v7_wave6_recovery_terminal_receipt.json).
- [Authenticated terminal aggregates](v7-evidence/learning-wave6-recovery/actual-recovery-aggregates.json): exact run/head/attempt/bot/SHA frame binding, including collector FAIL.
- [Adopted raw-audited FULL5 summaries](v7-evidence/learning-wave6-recovery/actual-adopted-FULL5-diagnostics-and-combinations.json): пять folds, raw file/policy/head bindings и все confusion counts.
- [New legal trace authentication](v7-evidence/learning-wave6-recovery/new-legal-archive-diagnosis-authentication.json): точный existing failed artifact16699626787 и trace hash; no plaintext trace/log published.
- Original202, original146+7 и17 recovery execution pins не менялись; frozen readers/evaluator/windows не исправлялись и не ослаблялись.
- Authored local validation отдельно фиксируется в `v7-evidence/learning-wave6-recovery/product-authored-validation.json`; это не successful научная wave6.

**VAL: только complete eligible SpanF1 winner>.372 при actual tokenFPR≤.40 И новая прямая команда пользователя. Held закрыт.**
