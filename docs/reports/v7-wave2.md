<!-- SPDX-License-Identifier: MIT; original report scope: LICENSE-V7. -->
# V7 — wave2 по завершённой диагностике

**Статус: код и восемь профилей подготовлены; dispatch ещё не выполнен.** Новых результатов качества wave2 пока нет. Эта запись будет дополнена точным run/source/attempt после запуска. [Полная wave1 и диагностика](v7-wave1-full-and-diagnosis.md) · [Регистрация wave2](../../data/v7_learning_wave2_001_plan.json).

## Почему выбрана эта ветка

Все **6 runs /30outer fits /6OOF collectors** wave1 и оба обязательных диагностических блока завершены SUCCESS. Повторные запуски этих runs не нужны и не выполняются.

| Измерение, полный объём | SpanF1 | tokenFPR | Область вывода |
|---|---:|---:|---|
| Исторический **GBM, gold551** | **0.371560** | **0.376339** | Сохраняется как benchmark; другая fold/procedure, не paired test |
| Лучший full wave1: CE×2,5epochs, lexical50:50 | 0.214905 | 0.327381 | Ниже пользовательской планки .372 |
| Diagnostic same-protocol lexical projection-only, gold551 | 0.306849 | 0.329464 | Контроль, **не замена историческому GBM** |
| Exact CE737, synthetic-dev1008, fixedτ.5 | **0.978495** | 0.000494 | Высокий synthetic-dev без подбора порога |
| Exact CE737, synthetic-dev1008, world-crosscal | **0.995305** | 0.000055 | Отдельная cross-calibrated проверка |

Synthetic gold: все638spans касаются1–2слов; gold551:178/213spans длиннее10слов. Среди FP исходного long CE1360/2164=62.85% касаются1–2слов. Это согласуется с **domain/target-style gap**, не доказывает единственную причину. Unrestricted DL raw .353403 при tokenFPR1.0 не является рабочим улучшением. Все слабые arms и counts сохранены в full report.

## Общий pretrain — один, полный, gold-free

- **20 016 TRAIN pairs ×2полных epochs =40 032presentations /5 004optimizer updates**. Начало с ранее принятого immutable upstream small encoder, не с task-weights V6 или CE737. Старый CE737 остаётся prefix-сравнением, не final pretrain.
- Hosted-CI limit обходится **четырьмя последовательными секциями по1 251update**, а не четырьмя повторными fits. Весь двухэпоховый schedule и LR warmup заданы до первой секции.
- Между секциями сохраняются/проверяются **model +все AdamW moments +scheduler +CPU/Python/numpy RNG +cursor +consumed-ID ledger +history**. Parent report SHA приходит через job output, manifest/tensor bytes проверяются до `weights_only=True` загрузки. Исходная initialization asset тоже передаётся без изменения.
- Старый strict loader не разрешает смену runtime. Отдельный явный adapter допускает только CPU identity/capability при одинаковых source/data/schedule/loss/versions/dtype/thread settings. Полный numerical-state digest до/после handoff должен совпасть. **Bitwise-эквивалентность дальнейшего обучения на разных CPU непрерывному homogeneous fit не заявляется.** Сброс optimizer/scheduler или скрытый restart не разрешён.
- Receipt допускается к gold lanes только при фактических5 004updates /20 016unique /40 032presentations /2epochs /0gold и трёх успешных stateful handoffs. В каждом gold consumer — **0новых synthetic-pretrain updates**.
- Common pretrain не использует gold style statistics. Synthetic-dev не становится train; VAL/held закрыты.

## Восемь фиксированных gold-профилей

После общего initializer — матрица8profiles ×5outer folds, **max-parallel8**. В каждом fold: refit-A и3настоящих inner encoder+lexical+IDF fits. Итого при полном выполнении —160gold encoder nodes и160lexical/IDF nodes; это не160synthetic pretrains.

| Profile | Gold loss/weight | Gold+replay epochs | Synthetic replay style |
|---|---|---:|---|
| `wave2-ce-w2-e5-minimal` | CE×2 | 5 | Исходные минимальные value spans |
| `wave2-ce-w2-e5-goldstyle` | CE×2 | 5 | Own-A assertion/boundary/length style |
| `wave2-ce-w4-e5-minimal` | CE×4 | 5 | Исходный style |
| `wave2-ce-w4-e5-goldstyle` | CE×4 | 5 | Own-A style |
| `wave2-ce-w4-e6-minimal` | CE×4 | **6** | Исходный style |
| `wave2-ce-w4-e6-goldstyle` | CE×4 | **6** | Own-A style |
| `wave2-ce-w2-e6-goldstyle` | CE×2 | **6** | Own-A style |
| `wave2-focal-w4-e5-goldstyle` | focalγ2×4 | 5 | Own-A style; один exploratory slot |

Focal — по полному point wave1, не по доказанной статистической победе. Во всех lanes общий synthetic pretrain — CE. Минимальный и goldstyle arms внутри matched-пар имеют одинаковые gold schedules/weights и120replay pairs/epoch; меняется rendering, а не presentation budget.

### Goldstyle не должен обучиться на T даже через гистограмму

Каждый base fit строит style только на **собственном A**; inner base — только на **inner-A**. Общая gold551 длина/тип/границы не используются как train statistics. A/C/T остаются330–331 /110–111 /110–111, C не добавляется в fit ради≈440пар.

Adapter строит более длинные явно false/unmentioned assertion blocks в прежних restricted fact-world contexts. Длина, тип-условный donor и начало/конец блока берутся из own-A; literal gold text не копируется. Настоящий тип сконструированной ошибки не переименовывается в произвольный gold type. **Точное совпадение частот типов не заявлено**: donor fallbacks и обе type histograms публикуются. Длина donor ограничена96словами; фактические длины/overshoot целого assertion учитываются. Это проверяемая target-style гипотеза, не human-verified zero-noise корпус.

Same-answer/opposite-context counterfactuals сохранены. Source/donor IDs входят в transitive lineage; исключения проверяются заново, coordinates проходят strict QC. Никаких C/T-derived style fits или per-type threshold routing.

## Stacking — отдельная основная проверка, не переименованный blend

**20arms/profile**, каждый с отдельными contractual counts и actual T tokenFPR:

1. **Token stacking**: logistic head на lexical logit +DL logit. Только полные A-inner-OOF base emissions; pair-normalized weights; затем refit-A bases для C/T. Коэффициенты не являются convex blend percentages.
2. **Native-candidate stacking**: фиксированный GBM meta на native lexical risk, геометрии candidates и DL evidence. Native boundaries не размываются max-проекцией на все BPE. Meta labels — IoU≥.5 только на A-inner-OOF. Отдельный **тот же native head без DL features** показывает, не объясняется ли прибавка одной геометрией/lexical recalibration.
3. **Blend-grid**: lexical:DL **50:50 /80:20 /90:10 /95:5**; веса зафиксированы до T. Отдельно pure DL diagnostic и lexical projection-only.
4. **Lexical-only**: native lexical decoder и token-projection decoder, плюс native lexical/geometry meta ablation. Это свежие same-protocol controls, **не исторический multi-base stack_gbm**.

Для каждого источника — C-only joint decoding и **два раздельных objectives**: maxSpanF1 при C-tokenFPR≤.35 и exploratory unrestricted maxSpanF1. Raw/word pooling, min1/2/3 и merge candidates сохранены; genuine short errors не запрещаются глобально. Native decoder выбирает NMS/count/minimum только на C. Никакие T labels не выбирают head, blend weight или decoder.

Полные raw matrices, A-inner emissions, membership/exclusions, fit journals, learned heads, C grids и T predictions остаются в CI. Paired source-component bootstrap deltas к same-protocol lexical controls показываются отдельно от historical anchor; uncertainty **условная**, без full retraining/selection bootstrap.

## Приёмка и публикация

- **Пользовательская планка пользы DL: >.372**, рядом неизменно показывается historical GBM .371560/.376339.
- **Контракт не смягчён: SpanF1≥.50 /tokenFPR≤.40.** Unrestricted arm не становится eligible из-за высокого F1.
- Full5-fold и partial обозначаются явно. Отсутствующие/failed folds не получают подставных scores. Failed/prefix artifacts и все слабые arms сохраняются.
- Это development OOF, не новый независимый held test. Ни runtime/release promotion, ни чтение VAL/held не разрешены.
- Нет таймера, deferred launcher, нового synthetic fit на каждый lane или повторного запуска завершённых runs.

## Проверки перед запуском

Локально: **101passed /3deselected** — только authored small bytes/probabilities и fresh lexical fixture fits. Три ModernBERT tests и новый stateful-resume regression требуют точного CPU PyTorch/Transformers CI environment; они не заменены другим локальным torch build. Полный CI regression, включая новый handoff/strict-checkpoint tests, стоит **до первого нового campaign fit**.

Real completion gate повторно проверен через GitHub metadata:6full profiles /30fits +exact1008dev +full gold FP/blend diagnostics — PASS. Source/plan hashes, точный run и актуальный первый progress добавляются после dispatch. Raw corpus/model payloads локально не скачивались.
