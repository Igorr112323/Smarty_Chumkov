# P4: аудит потолка — C-only dev, НЕ результат

## Доступность и provenance

Разрешённые W7 own-C members содержат порядки, gate, policy и seven-counts, но не собственную C candidate×gold IoU матрицу, C gold-границы или предсказанные spans. W7 A-inner-matrix содержит candidate coordinates и `qualities` как максимум IoU кандидата по всем gold; A-design содержит выбранный anchor на gold, а не все рёбра candidate×gold. Объединение по pair ID с cardinality из C не доказывает, что геометрия A — это candidate pool собственного C: источник и соответствие см. `tools/v7_ac_collect.py` (`load_C`, `A_facts`) и `spanver/v7_selection_repair.py`. Mixed C/T, VAL и held не открывались.

Следовательно **запрошенный C joint oracle не вычислен**: ни по фолдам, ни pooled. Аналогично настоящий C top-1, обе IoU-корзины и количественная оценка label noise недоступны. Seven-counts не восстанавливают привязку предсказаний или расстояния границ. Anchor не раскрывает полную IoU-матрицу; `qualities` нельзя подменять индивидуальным IoU каждого gold. Отсутствие данных в allowlist не доказывает их физическое отсутствие вне разрешённого объёма. Никакой новый gold или меняющийся протокол не использован.

## Доступный A-occurrence proxy, не C oracle

Связанные по pair ID A-occurrence факты сгруппированы по собственному C fold; числитель — число gold с индивидуальным anchor IoU≥.5 в A, знаменатель — число gold согласно C cardinality. Это **не** измерение C top-1 и не совместное оптимальное matching. Exact — число gold с exact A anchor. Идентичность A-представлений проверена существующим collector; не устанавливает равенство A и C пулов.

| C fold (группировка) | pairs | gold | A индивидуально ≥.5 | доля | A exact | без A anchor | C joint F1 | C top-1 | C IoU .5–.7 / ≥.7 |
|---:|---:|---:|---:|---:|---:|---:|---|---|---|
| 0 | 110 | 35 | 35 | 1.000 | 30 | 0 | N/A | N/A | N/A |
| 1 | 110 | 51 | 48 | .941 | 45 | 3 | N/A | N/A | N/A |
| 2 | 110 | 41 | 41 | 1.000 | 41 | 0 | N/A | N/A | N/A |
| 3 | 110 | 48 | 48 | 1.000 | 47 | 0 | N/A | N/A | N/A |
| 4 | 111 | 38 | 38 | 1.000 | 38 | 0 | N/A | N/A | N/A |
| pooled | 551 | 213 | 210 | .985915 | 201 | 3 | N/A | N/A | N/A |

CI [49808909878](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49808909878), job 153460412104 success, neutral check [153463558726](https://github.com/Igorr112323/Smarty_Chumkov/runs/153463558726), raw rows SHA-256 `92cfbaa71006ccbd3cc6a54158c6bb8769e3b9fd8804e7ec0a0b46d484dd9b7e`; core aggregate check 153461702868. Existing P1A3 aggregate also reports no pair with reused A anchor, but this does not establish C geometry, full edge set, or evaluator greedy matching. The A figures must not be promoted to a joint F1 ceiling.

## Noise и границы

Число не представленных A anchor (3) не является оценкой шума меток: возможны геометрия кандидатов и иные причины. Нет независимой повторной разметки или доступных C gold-границ; уровни шума и направления смещений неизвестны. Никакие записи не карантинизированы: критериев QC по сохранённым агрегатам недостаточно.

## Продолжение P4: поиск за исходным allowlist

Мандат расширен до поиска собственных C members; это **не** разрешение открывать mixed C/T, T, VAL или held. В этой сессии проверены GitHub metadata и код создания перечисленных ниже сохранённых artifacts; payload архивов локально не доставлялся и members за пределами прежних проверенных source-bound aggregates не открывались.

| Источник | Проверенный след | Доступное по producer / публикации |
|---|---|---|
| P1A3 `49601847023`, artifact `16909571919`; P2a `49795522042`, `16997922895`; P3 `49798728392`, `16999732480` | `ci.yml` upload и `tools/v7_ac_collect.py:collect` | публичные aggregate JSON/MD; исходные приватные ZIP и выбранные bytes удаляются; candidate×gold таблица не публикуется |
| W7 `49262227885`, пять fold artifacts `16738244324`, `16738792885`, `16738826149`, `16739700438`, `16738353893` | `tools/v7_wave7_selection.py:fold`, `tools/v7_selection_calibration.py:calibrate`, `tools/v7_wave2.py:native_choose` | own-C writer сохраняет orders, empty/gate, policy grids и seven-counts; matrix координат в `C-T-unlabelled-design.npz`, emissions в `C-T-emissions.json`, оба mixed и не открывались |
| W8 `49266076106`, artifact `16739813923` | `tools/v7_wave8_fixed_policy_gate.py` | C-order/grid/policy и seven-counts; gate probabilities записаны в mixed `C-T-gate-probabilities.json` |
| Native TV0/e6 source и frozen binding | `tools/v7_next_product_sweep.py:fold_inputs`, `spanver/v7_inputs.py:nested_graph` | исходный reader проверяет координаты через общий `C-T` emissions member и original gold; он сначала открывает весь mixed member, так что его нельзя без изменений исполнить в данном разрешении |
| Original gold `47636261727`, artifact `15981936605` | `tools/v7_train_inputs.py:GOLD_SOURCE`, `tools/v7_wave7_selection.py:load_gold` | сохранён `registry/gold-qc.json` на все 551 TRAIN пары; существующий loader полностью читает и декодирует документ до выделения C, в том числе для текущего fold T. Сам gold member не открывался |

Чтение имен producer и metadata — не полная инспекция central directory всех возможных исторических ZIP. Поэтому не утверждается, что отдельного C geometry member физически нет в каком-либо ином артефакте. Из перечисленных связей пока **не найден source-bound собственный C-only member**, предоставляющий и координаты frozen pool, и gold geometry. P1A3/P2a/P3 содержат ранее опубликованные агрегаты, не исходные IoU.

Один разрешённый новый шаг collector-а может преобразовать уже разделённый C-only вход, но не может восстановить утраченные границы из seven-counts; вызов исторического `load_gold`/`fold_inputs` открыл бы запрещённые общий gold и mixed C/T emissions. Поэтому новый CI-шаг не запускался, а пропуск не объявляется технической проверкой. Геометрия, joint/top-1/IoU bins и tokenFPR цена остаются не измерены; из этого не следует ни значение потолка, ни отсутствие рычагов. Даже с IoU-матрицей глобальный tokenFPR требует token coverage; greedy F1 — достижимая эвристика, а не автоматически доказанный глобальный максимум под бюджетом.

Label-noise C-dev: N/A — нет независимой разметки или разрешённой C boundary geometry для диагностики.

## Продолжение-2: разрешение на фильтрацию при загрузке

Пользователь разрешил ограниченное CI-чтение общих gold и C-T при условии механически доказанного отбора C по аутентифицированным C IDs до разбора T-полей, вычислений и публикации. Проверены существующие пути чтения: `tools/v7_train_inputs.py:_read_gold_bytes` читает полный member в `raw`, затем `spanver/v7_inputs.py:decode_gold` вызывает `json.loads(raw)`; `tools/v7_next_product_sweep.py:fold_inputs` читает целиком C-T JSON и затем обращается к T predictions. Эти пути **не реализуют требуемый фильтр**. Обычный `tools/v7_ac_collect.py:collect` анализирует также A. Их нельзя запускать как подтверждение C-only изоляции.

В этой сессии не реализован и не проверен потоковый reader, который индексирует ID и отбрасывает T поля до разбора координат, проверяет source hashes и доказывает отсутствие T ID в опубликованном артефакте. Фундаментальная невозможность такого reader не доказана; не найден готовый исполняемый путь, удовлетворяющий всем условиям. Поэтому mixed/gold payload не открывался и новый CI не запускался. Результат — **резервная ветка: аудит с невычислимым потолком в рамках выполненного доступа**, а не измеренное свойство модели.

| Fold | C joint oracle F1 | C top-1 / top-1 F1 | IoU [.5,.7) / ≥.7 | gold без кандидата | tokenFPR цена |
|---:|---|---|---|---|---|
| 0 | N/A | N/A | N/A | N/A | N/A |
| 1 | N/A | N/A | N/A | N/A | N/A |
| 2 | N/A | N/A | N/A | N/A | N/A |
| 3 | N/A | N/A | N/A | N/A | N/A |
| 4 | N/A | N/A | N/A | N/A | N/A |
| pooled | N/A | N/A | N/A | N/A | N/A |

N/A не означает, что значение равно нулю или меньше .50. Ранее представленный A-occurrence proxy не подменяет эти C величины.

## P4-финал: разрешённый read-then-filter — частичная реализация

По новой команде чтение целого mixed member в CI разрешено до отбора по C IDs, но T-данные не могут использоваться в вычислениях/выводах. В существующий `tools/v7_ac_collect.py` добавлены чистые функции `p4_filter_c` и `p4_c_row`: первый отбирает записи по списку C IDs до доступа к полям C-строк и не запрашивает значения словаря emissions вне C; второй отказывает в запросе non-C ID. Они **не аутентифицируют** C order и входы и пока **не подключены** к CI-коллектору или реальным источникам. Это не read-then-filter прогон и не доказательство свойств всей цепочки.

В зарегистрированный файл `tests/test_v7_ac_saved_evidence.py` добавлена синтетическая канарейка `test_p4_read_then_filter_authored_t_canary`: poison-record падает при доступе к полям non-C, прямой запрос non-C запрещён, маркера нет в одном тестовом агрегате/перехваченном stdout. Локально после обновления точной привязки плана: offline verify PASS, **410 passed / 3 xfailed**, без deselection; тест не выполнялся в CI и не доказывает отсутствие T ID во всех реальных файлах/логах. Первый локальный полный suite до обновления `runner_parent`: 409 passed, 1 failed, 3 xfailed; затем исправлена привязка к актуальному parent и пройден полный suite.

Получение аутентифицированных исходных C orders, ограниченное чтение соответствующих gold/emissions в CI, journal member SHA/C/drop и публикация только агрегатов остаются не выполнены. Ни один mixed или gold member этой волны не открывался. Формат исходных members **не признан физически непригодным**: преждевременно закрывать потолок по условию п.5 команды. Таблица N/A выше остаётся актуальной; oracle, top-1, IoU bins и tokenFPR не измерялись.

## P4-финал-2: фактический filtered-C oracle — C-only dev

**Этот раздел заменяет прежние статусы N/A выше.** [CI 49820850979](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49820850979), job `153502517487`, [Checks 153503424981](https://github.com/Igorr112323/Smarty_Chumkov/runs/153503424981), source `337dadcf974dba2dc76636812e43b4f115c6f8cd`; SHA-256 aggregate `36094813249a14724eb619215b7ea2d05136aaf6ef39e6e2454de4c54bfb0b77`. Проверен digest текста Checks; это development, не outer-OOF и не protected acceptance.

| Fold | pairs | gold | joint TP/FP/FN | joint F1 | top-1 TP | top-1 F1 | top-1 пары | best IoU [.5,.7) | ≥.7 | <.5 | gold без кандидата вообще | tokenFPR joint |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 110 | 35 | 35/0/0 | 1.000000000 | 32 | 0.955223881 | 32/110 | 3 | 32 | 0 | 0 | 0.007876835 |
| 1 | 110 | 51 | 48/0/3 | 0.969696970 | 44 | 0.926315789 | 44/110 | 0 | 48 | 3 | 0 | 0.015753938 |
| 2 | 110 | 41 | 41/0/0 | 1.000000000 | 35 | 0.921052632 | 35/110 | 0 | 41 | 0 | 0 | 0.013496933 |
| 3 | 110 | 48 | 48/0/0 | 1.000000000 | 45 | 0.967741935 | 45/110 | 0 | 48 | 0 | 0 | 0.000457038 |
| 4 | 111 | 38 | 38/0/0 | 1.000000000 | 36 | 0.972972973 | 36/111 | 0 | 38 | 0 | 0 | 0.008290565 |
| pooled | 551 | 213 | 210/0/3 | 0.992907801 | 192 | 0.948148148 | 192/551 | 3 | 207 | 3 | 0 | 0.009672619 |

Best-IoU≥.5 per gold: **210/213**; из них 3 в [.5,.7), 207 в ≥.7. У трёх gold есть кандидаты, но лучший IoU<.5; ни у одного gold candidate pool не пуст. Top-1 выбирает не более одного совпадающего span на пару и при отсутствии совпадения воздерживается: 192/551 пар (192/195 positive), 192/213 gold, F1=384/(192+213)=.948148. Это gold-aware oracle, не scorer.

Joint enumerates ordered subsets, rejecting candidate reuse, using frozen evaluator’s predicted-order greedy max-IoU matching and IoU≥.5. For each pair maximizes TP; picks no unmatched candidates, hence FP=0. Since no matching can exceed maximal TP and F1 increases with TP at FP=0, this is exact unconstrained current-pool span F1. Reported tokenFPR is for one deterministic maximizer, **not** minimum price: pooled 130/13440=.009672619, satisfying ≤.40, so this maximizer also proves the budget-constrained maximum equals the unconstrained one. Full frozen production decoder count/NMS limits were not imposed: this is selection from raw native pool, not a claim that frozen decoder can output the oracle set.

Source-bound C order from five W7 own-C orders; gold SHA `346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9`; frozen TV0/e6 emissions identities from pinned `data/v7_parallel_product_sweep_plan.json` SHA `c47006c8f288face9bad67e14b083b20488c50b8cecf5b508eecfcede66591d9`. Frozen candidate geometry linkage relies on the original source-bound `fold_inputs` validation of the label-free candidate generator, not a fresh generator invocation. Full mixed member JSON read is user-authorized; C order filters before candidate/gold field access; other entries are discarded, no T computations or IDs in public output. Gold non-C includes A and T; T emissions count is separate. No fits, scorer or inference. The recorded aggregate is one build: the inherited job name mentions two builds but the P4-specific branch does not repeat them.

| fold | emission member SHA-256 | C-pairs | T emission records dropped | non-C gold dropped |
|---:|---|---:|---:|---:|
| 0 | `dae9a2a6aff526c7e5a9845157d1c6a347277b5ca3e134674f02190102b47cfb` | 110 | 111 | 441 |
| 1 | `0e10a13ca9dcd9b228bcf36413465125253079ea5673e04dec601731ff29c24d` | 110 | 110 | 441 |
| 2 | `179eb64b8d2ffc08f6be49c261a932a8a9b29111753360cdf863bd06c55ad119` | 110 | 110 | 441 |
| 3 | `8c50a635c53390340fc148a151bab51b5bd9e7c2ae548196c6bec50be57d89d1` | 110 | 110 | 441 |
| 4 | `bf5787ed35c3cd3ebe6ebca22c7598dd185b9a3816c4b89c48b63507bdc40591` | 111 | 110 | 440 |

Synthetic canary and authored oracle test ran within CI’s registered suite: 411 passed, 3 historical xfailed, 0 skipped/deselected. The canary checks rejected non-C row access and absence in its output/stdout; the real output additionally checks all T emission IDs against the serialized aggregate. The CI job’s API-only diagnostic check is neutral; workflow/job succeeded. Prior probe `49820098203` failed with 404 before any artifact IO; bounded same-endpoint retry and history binding are recorded in `data/p2_ac_evidence_plan.json`. Label noise: N/A — no independent relabeling.
