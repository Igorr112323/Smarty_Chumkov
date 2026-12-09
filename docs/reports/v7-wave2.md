<!-- SPDX-License-Identifier: MIT; original report scope: LICENSE-V7. -->
# V7 — wave2: goldstyle, clause-scale decoder и честный stacking

> **Финал wave2: 40/40folds,8/8full5foldOOF,40fold-starts/160actual base-update1 commits.** Общий pretrain **5004updates/20016unique×2=40032presentations,0gold**, без повтора префиксов. Только потерянный runner ce-w2-e6-goldstyle/outer1 заменён в **run48223495408 SUCCESS**. Незавершённых folds нет. [Итоговые числа всех208arms](v7-wave2-results.md) · [Финальная квитанция/точные skipped jobs и причины](../../data/v7_learning_wave2_complete_receipt.json).
>
> Бывший partial **.380645→full .354571**, actual tokenFPR **.303869**, spans **64–84–149**: снизился на **.026075**. Лучший unrestricted **focal/native stacking+DL .385356/.554315**,100–206–113. Literal ANY>.372 выбирает положительную ветку wave3; при FPR≤.40 порог>.372 и контракт≥.50 **не достигнуты**. Ниже сохранена **история**, не текущие counters/ETA/gates.

## Историческая observation1252 — не текущий статус

**[Recovery003 run47875391772](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47875391772), attempt1, source `1587a233253b034291441882539b5f770e825c2a` действительно продолжает тот же fit.** [Plan004/90pins](../../data/v7_learning_wave2_004_plan.json) · [Authenticated observation receipt](../../data/v7_learning_wave2_004_observation.json) · [Status](../../data/v7_learning_wave2_001_status.json).

- Последняя сохранённая observation **2026-12-07T17:16:11.773762+00:00**: **1252/5004updates,10016synthetic presentations,0gold**. Из них только **1новый update** после original1251; section0 **SKIPPED**, не повторена. На этой observation остаётся3752updates. Это snapshot, не live counter и не полный epoch.
- **Реальный no-step handoff на cursor1251 SUCCESS**: model/AdamW moments/scheduler/Python+numpy+torch RNG сохранены, численный digest до/после одинаков: `a4f4b5e06eef032301494241067199097dbdbded3b935b352caa2d7a570745ac`. Cursor/consumed-source ledger и parent-linked history проверены. CPU изменился AMD EPYC9V74→9V45; остальные runtime fields совпали. Bitwise equivalence дальнейшему uninterrupted heterogeneous fit **не заявляется**. [Handoff aggregate](v7-evidence/learning-wave2-004/shared-section-1-handoff.json).
- Отдельный source-matched code-only [run47875005039](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47875005039) **242/242**, встроенный gate **242/242**,0failures/errors/skips. Включены численные checkpoint/source-transition и JSON-representation tests. [Code receipt](../../data/v7_learning_wave2_004_code_receipt.json).
- Реальный current-source preflight **20/20views PASS**,0model/tokenizer,0updates. Audit digests всех20views совпали с предыдущим successful preflight: транспортное исправление не изменило generator output/audit. [Текущий aggregate](v7-evidence/learning-wave2-004/style-preflight.json).
- Первый resumed batch:6.238s; линейная оценка **оставшегося общего pretrain≈6.5h**, **без setup/transfer/gold jobs**, по одному batch, не обещание завершения. [Progress1252](v7-evidence/learning-wave2-004/shared-section-1-progress-1252.json).
- **Общий pretrain ещё не завершён; successful state handoffs1из3; gold jobs пока не стартовали. Новых gold SpanF1/tokenFPR результатов нет.** После5004updates DAG запускает8профилей/5folds с max-parallel8 и тем же единственным initializer. Планки>.372,условная.45+ и контракт≥.50/≤.40 неизменны.

## История исходного failure и подготовительных ревизий — не live status

**Качество новой wave2 ещё не измерено.** Исходный [run47789657418](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47789657418), attempt1, source `f10d5c12bdd82c9bc0de9fb0f1ca3296bc16c37d` завершился **FAILURE** на handoff к section1. Section0 завершена **SUCCESS:1251/5004updates,10008unique synthetic,0gold,0полных epochs**. Это половина первого synthetic epoch, не полный pretrain. На исходном failure оставалось **3753updates**; checkpoint, initialization и consumed ledger сохранены (актуальное продолжение — выше). [Prefix receipt](../../data/v7_learning_wave2_001_prefix_receipt.json) · [Исходный plan — не изменён](../../data/v7_learning_wave2_001_plan.json).

Отдельный [zero-fit diagnostic47859989057](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47859989057) завершён **SUCCESS**, без новых updates/inference/corpus decoding. Он подтвердил точную исходную ошибку: `ValueError: identical pinned versions, dtype, deterministic/thread controls required` — **до restore/train**. `runtime_differences:{}` относится к **новому инспектору**, а не к упавшему section1-host. Какое поле отличалось на том host, неизвестно. [Оригинальный aggregate](v7-evidence/learning-wave2-001/handoff-diagnostic.json) · [Diagnostic receipt](../../data/v7_learning_wave2_001_handoff_diagnostic_receipt.json).

Первый отдельный code-only [run47870503151](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47870503151) на `e4d2d89` прошёл **240/240,0skips**, включая численные checkpoint/source-transition tests. Но последующий [recovery-001 run47870977648](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47870977648) завершился **FAILURE:1/240authored tests**. Все8downstream jobs, включая preflight/все shared sections/gold, были **SKIPPED**: **0campaign IO,0restore,0новых updates**. [Code-only receipt](../../data/v7_learning_wave2_002_code_receipt.json) · [Failed-gate receipt](../../data/v7_learning_wave2_002_zero_IO_failure_receipt.json). Оригинальный1251prefix не тронут.

Локально воспроизведено расхождение теста `test_local_campaign_scope_refuses_before_api_or_payload`: inherited recovery flag выбирал другой запретительный guard, а regex ждал ordinary-guard message. Оба пути отказали до API/payload. Remote testcase traceback недоступен через транспорт; это **локальный env-reproducer, не authenticated remote traceback**. Тест теперь явно проверяет оба режима; отдельный code-only CI использует тот же recovery env. В aggregate добавлены имена failed authored cases без raw traces.

Подготовлена отдельная ревизия **`wave2-domain-001-recovery-002`**, [87source pins + plan003](../../data/v7_learning_wave2_003_plan.json), `stage=wave2-recovery-002`. [Plan002](../../data/v7_learning_wave2_002_plan.json) и failed run остаются неизменёнными. Это не retry старого fit: до следующего restore дополнительно проверяется, что в предыдущем recovery все campaign jobs были skipped. Это была регистрация перед запуском recovery002; её фактический исход приведён в следующем разделе. [Статус](../../data/v7_learning_wave2_001_status.json).

## Actual20-view preflight и дополнительный pre-restore blocker

Ревизия002 прошла отдельный и встроенный CPU CI: **241/241,0skips**. Реальный preflight run47872663364 завершил **20/20views**, без model/tokenizer и новых updates:5refit-A (330–331pairs),15inner-A (220–221pairs). Все exact quotas/length/support-mode/lineage/strict-QC gates прошли. Matched histogram TV к своему A: **.00982–.01786**; по3short-control slots/view. [Оригинальный aggregate](v7-evidence/learning-wave2-003/style-preflight.json) · [Receipt](../../data/v7_learning_wave2_003_style_preflight_receipt.json). Это приёмка генератора, не измеренное качество модели.

| Outer refit | A gold p50 / matched p50 words | A gold p95 / matched p95 | Matched histogram TV |
|---|---|---|---:|
| 0 |23.5 /23.5 |100.0 /98.9 |.01508|
| 1 |24.0 /23.5 |105.1 /101.6 |.01411|
| 2 |21.0 /20.5 |103.0 /104.35 |.01664|
| 3 |18.0 /18.0 |99.85 /99.45 |.01344|
| 4 |18.0 /16.5 |98.1 /96.8 |.01455|

Однако section1 остановилась **до restore/fit** на exact known message `original saved section report differs from authenticated public bytes`. [Pre-restore failure receipt](../../data/v7_learning_wave2_003_pre_restore_failure_receipt.json). **0новых updates; prefix1251 не повторялся.** Был ошибочно сравнён SHA original insertion-order JSON с SHA sorted-key публичной сериализации. SHA всего original ZIP уже проверен. Исправление оставляет этот внешний byte pin и все literal checkpoint/fit/initialization/ledger hashes, а отчёты сравнивает по **typed canonical JSON content**; duplicate keys и даже подмена integer1→float1.0 отвергаются regression test. Original-member byte SHA и canonical-content SHA сохраняются раздельно.

Для этой конкретной правки подготовлена **`wave2-domain-001-recovery-003` /stage=wave2-recovery-003**, [plan004/90code pins](../../data/v7_learning_wave2_004_plan.json); предыдущие plans/runs не переписаны. Full91-file inventory по-прежнему проходит исходный numerical-AST/recipe proof. Добавлено metadata-only runtime preview до restore, без отмены strict checks. Эта ревизия теперь прошла242/242CI и выполнила реальный handoff1251→1252, см. текущий snapshot выше; полного pretrain/gold OOF пока нет.

## Основание: измеренная диагностика, не смена архитектуры

Все **6runs /30outer fits /6full5foldOOF** wave1 и оба обязательных диагностических блока завершены. Их не перезапускаем. [Полные таблицы, counts, слабые arms и ограничения](v7-wave1-full-and-diagnosis.md).

| Измерение | SpanF1 | tokenFPR | Область вывода |
|---|---:|---:|---|
| Исторический **GBM,551pairs/213spans** | **.371560** | **.376339** | Отдельный GBM-anchor; другая fold/procedure, не paired comparison |
| Лучший full wave1: CE×2/e5, lexical50:50 | .214905 | .327381 | Пользовательская планка .372 не достигнута |
| Diagnostic fresh lexical projection-only, gold551 | .306849 | .329464 | Same-protocol контроль, не замена историческому GBM |
| Frozen exact CE737, synthetic-dev1008, fixedτ.5 | **.978495** | .000494 | Высокий synthetic-dev без подбора порога |
| Тот же frozen CE737, world-crosscal | **.995305** | .000055 | Отдельная cross-calibrated диагностика |

В synthetic-dev все638gold spans касаются1–2слов; в gold551178/213spans длиннее10слов. Среди FP исходного long CE1360/2164=62.85% касаются1–2слов. Это поддерживает рабочую гипотезу **domain/target-span-style gap**, но не доказывает единственную причину. Unrestricted DL .353403 при tokenFPR1.0 не считается рабочим улучшением.

## Продолжение общего fit: строго с1251

- Сохраняется исходный numerical recipe: **20016TRAIN×2epochs=40032presentations /5004updates**, CE. Common pretrain не использует gold-style statistics. CE737 — старое неполное сравнение, не новый initializer.
- Ревизия начинает с original committed1251; `shared_0` в recovery-DAG **SKIPPED**. Оставшиеся три секции по1251 продолжают тот же глобальный schedule/LR warmup.
- До десериализации проверяются original run/source, успешный section0-job, artifact archive digest/size, aggregate, initialization, checkpoint manifest/state и consumed ledger. Читается только известный committed parent, не failed scratch.
- Проверка совместимости последнего дерева с original source прошла: **61original file pin неизменён;12изменённых pins относятся к отдельно рассмотренным gold/orchestration/resume/test/legal файлам**. Полный AST численного модуля/fit совпадает после удаления только inventory body и точного optional resume-admission shim. Recipe/input/window/label/optimizer/scheduler/step/save зависимости не меняются. Полный91-file inventory и доказательство сохраняются в CI.
- Handoff сохраняет **model,все AdamW moments,scheduler,Python/numpy/torch CPU RNG,cursor,counts,consumed-ID/source ledger,hash-linked history**. Source-only compatibility proof привязывается к новой history; старое происхождение не стирается. Численный digest до/после no-step handoff обязан совпасть.
- Нормализуется только точная CPU-capability строка внутри `torch.__config__.show`, согласованная с отдельным runtime capability. Остальные версии/static build/dtype/determinism/thread controls остаются строгими. Python закреплён на3.11.18. Точный failed-host diff original run остаётся неизвестным; фактический новый handoff успешен при различии только CPU identity.
- Strict checkpoint loader не ослаблен. Новая явная source-only admission не разрешает менять данные, loss, schedule или optimizer. **Bitwise-эквивалентность последующего heterogeneous-CPU fit непрерывному homogeneous fit не заявляется.**
- Final initializer допускается только при actual5004updates/20016unique/40032presentations/2epochs/0gold и **трёх настоящих no-step preserved-state handoffs на1251/2502/3753**. Пустые handoff dictionaries и restarted cursor отвергаются тестами.

### Ворота перед новым update

1. Отдельный manual **code-only CI на том же commit**, завершённый SUCCESS до recovery dispatch. Это новый regression gate для изменённого кода, не повтор training/diagnostic runs. Recovery отвергнет старый или несовпадающий source, skips/failures, попытку2 и отсутствующий gate.
2. Повторная authored regression внутри recovery-DAG — тоже до campaign IO.
3. **Все20own-A/inner-A style views** в отдельном job: без model/tokenizer и optimizer updates. Проверяются quota/support/coordinates/lineage; raw views и агрегат загружаются раздельно. Только после SUCCESS стартует shared section1.
4. Каждый goldstyle base до собственного gold update заново воспроизводит digest **своего** preflight audit, а не общего outer-A/global551.

## Goldstyle: явные критерии приёмки, не donor cap

Гистограмма, тип-условный выбор donor, границы и длины оцениваются **заново на собственном A каждого base**. Для inner fit — только inner-A. Все участвовавшие в статистическом fit IDs входят в transitive lineage, не только выбранный donor. C/T/global551 и outer-A statistics для inner base запрещены.

В прежних120replay rows/epoch присутствуют **оба масштаба**:

- короткие подстановки значения/слова; отдельный control stratum примерно5% positive span slots;
- длинные10+word annotation units: целиком unsupported и partially unsupported clause/sentence/multiple-sentence blocks. В partial unit намеренно остаются supported assertions; это отдельная декларация единицы разметки, не утверждение о ложности каждого токена.

Для matched stratum используются bins **1 /2 /3–5 /6–10 /11–20 /21–40 /41–80 /81–160 /161+words**. Приёмка требует:

1. **Точного** равенства фактических bin counts own-A largest-remainder integer quotas.
2. **Точного** равенства длины каждого constructed span назначенной stratified donor length.
3. Точных объявленных quotas и для **всей смеси matched+short-control**; pure-gold matching всей смеси не заявляется.
4. Наличия short substitution и обоих10+word support modes; independent atom-truth recomputation, same-answer/opposite-context contrasts, strict coordinate QC и полной source/donor isolation.

Сохраняются exact-length frequencies, p10/p25/p50/p75/p90/p95/p99, histogram TV и quantile deltas к своему A — отдельно matched, control и overall. **96word cap удалён**;4096word resource guard завершает генерацию ошибкой, не клиппирует tail и не перераспределяет его молча. Long units строятся из полных restricted-world assertions, не произвольного word padding.

Нет копирования gold text, exact gold type-frequency claim или universal semantic-zero-noise claim. Composite unit имеет primary error kind; atom kinds и независимо пересчитанные support statuses учитываются отдельно. Augmentation добавляет независимые wrong facts, поэтому minimal/goldstyle — **не чистый length-only causal ablation**. Human semantic review не объявлен выполненным.

## Clause-scale decoder и проверка fragmentation

Сохраняется полный прежний token/native grid, включая **genuine one-token/min1** и word pooling/min≥2/adjacent merge. Дополнительные C-кандидаты:

- input-only approximate **clause /sentence /paragraph** merge, gap4/8negative words;
- postmerge minimum3/6/10 и bounded half-own-A-p25 hypothesis;
- input-only clause/sentence boundary expansion;
- own-A-p95 guard32…256words для **новых** unions/expansions, без обрезки уже длинного model prediction.

Это пунктуационные эвристики, не новый parser/архитектура. Любой включённый negative gap оплачивается actual C/T tokenFPR. Статистика grid — только A; family/threshold выбираются только C. Сохраняются два раздельных objectives: Cbudget.35 и **unrestricted maxSpanF1 без FPR eligibility**, всегда с actual tokenFPR. Per-type thresholds не добавлены.

Для всех26arms сохраняются selected predictions и отдельный **C-selected raw min1 control**. Диагностика показывает selected/raw/gold p50/p90/p95, FP1–2word count/fraction, F1/FPR/count deltas и genuine-short-gold recall. Сравнение с T-gold lengths — только после заморозки C-policy, не обратная настройка. Тест с empty prediction прямо проверяет: коротких FP меньше, **F1=0**, успех качества не засчитывается. **Реальное снижение fragmentation на campaign пока не измерено.**

## Восемь профилей и честный stacking

| Profile | Gold loss/weight | Epochs | Replay |
|---|---|---:|---|
| `wave2-ce-w2-e5-minimal` | CE×2 | 5 | Original minimal value spans |
| `wave2-ce-w2-e5-goldstyle` | CE×2 | 5 | Own-A histogram style |
| `wave2-ce-w4-e5-minimal` | CE×4 | 5 | Minimal |
| `wave2-ce-w4-e5-goldstyle` | CE×4 | 5 | Own-A style |
| `wave2-ce-w4-e6-minimal` | CE×4 | 6 | Minimal |
| `wave2-ce-w4-e6-goldstyle` | CE×4 | 6 | Own-A style |
| `wave2-ce-w2-e6-goldstyle` | CE×2 | 6 | Own-A style |
| `wave2-focal-w4-e5-goldstyle` | focalγ2×4 | 5 | Own-A style; exploratory |

Full5fold каждого профиля, **max-parallel8outer jobs**. A/C/T=330–331/110–111/110–111;≈440пар не означает разрешения обучаться на C. Каждый outer выполняет refit-A и3реальных inner encoder+lexical+IDF fits: при полном выполнении160gold encoder nodes и160lexical/IDF nodes, но **один synthetic pretrain**.

**Stacking — основной кандидат**, не переименованный blend:

- token logistic head на lexical+DL logits из полных A-inner-OOF;
- native-candidate GBM на lexical/geometry+DL evidence из A-inner-OOF;
- отдельный native lexical/geometry meta **без DL**;
- отдельный blend-grid lexical:DL **50:50/80:20/90:10/95:5**;
- отдельные lexical-only native/projection и pure-DL diagnostics;
- шесть явно выделенных short-error controls.

Всего **26arms/profile, уже включая обе objective-ветки**, с отдельными contractual counts. В таблице исторический **GBM-anchor .371560/.376339** — отдельная строка; слабый fresh lexical не подменяет его. Lexical обязателен в финальном ансамбле. Raw matrices, all C grids, A-inner emissions/membership, heads, journals, raw controls/predictions и provenance остаются в CI. Paired source-component deltas к same-protocol controls — условные, без full retraining/selection bootstrap.

## Приёмка и следующие действия

- Лучший **full5fold eligible arm должен превысить .372** при actual tokenFPR≤.40. Если goldstyle+merge дают скачок, условная следующая цель **.45+**.
- Исходный контракт **SpanF1≥.50/tokenFPR≤.40** не смягчается. Unrestricted arm не получает final eligibility за высокий F1.
- Если gap остаётся: **больше gold-span adaptation/epochs и ручное уточнение own-A synthetic length-histogram matching, не архитектура**.
- Каждая волна публикует full5fold либо явный PARTIAL, SpanF1→tokenFPR→TP/FP/FN и token counts; слабые/failed arms не исчезают. Нет fabricated missing folds.
- Последняя локальная проверка: **138passed/3deselected**; исключены требующие ModernBERT tests, а numerical checkpoint/continuation suites требуют точного CPU-PyTorch CI. Старые204CI PASS относятся к `f10d5c12`, **не к текущей ревизии**. Текущий source `1587a23` прошёл полный отдельный и встроенный CPU gate **242/242,zero skips**, включая numerical continuation tests.
- Первый1251prefix занял10539.095s numerical training. Прежний ETA failed run недействителен; новая оценка≈6.5h оставшегося shared pretrain получена по первому actual resumed batch и исключает gold. Progress/ETA и первый metadata-only handoff receipt публикуются отдельно, не после ожидания всей секции.
- VAL/held закрыты; runtime/release promotion запрещены. Нет таймера, deferred launcher, повторного запуска завершённых wave1/diagnostic runs или нового общего fit на каждый lane.
