# Серия 45. Воспроизведение

Волна 45: новый инструмент `tools/rule45.py` (клаузальный `wu` + несколько фрагментов; выбранная на
открытых срезах конфигурация `nonov, max_spans = 1, t_loc = 0,805, t_cl = None`; база гейта — 43b).
Оба новых рычага отклонены на открытых срезах; выбранная конфигурация координатно тождественна волне 44
(0 расхождений на 150 + 551 парах). Отложенная часть 351 измерена **один раз** (шестое измерение по счёту;
все предыдущие раскрыты в `README.md`). `tools/rule42.py`, `tools/rule42b.py`, `tools/rule43b.py`,
`tools/rule44.py`, `spanver/`, веса, `package.sha256`, `docs/protocol.md`, `data/` не менялись.

## Окружение

```sh
python3 -m venv /tmp/venv_pin
/tmp/venv_pin/bin/pip install -q numpy==1.26.4 scipy==1.14.1 scikit-learn==1.5.2 joblib==1.4.2 threadpoolctl==3.5.0 pyyaml pytest
export PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
```

Закреплённые версии: numpy 1.26.4, scipy 1.14.1, scikit-learn 1.5.2.

## Данные и пакет

```sh
/tmp/venv_pin/bin/python -m tools.freeze_data --out out/data --fingerprints data/protected_fingerprints.json
/tmp/venv_pin/bin/python -m tools.build_package --out out/tmpbuild
```

Ожидается `all_pass: true` (`train.jsonl` SHA-256 `9d435b3a…fa00a`, `val.jsonl` `d2f1bccd…016e6`) и
`spanver-0.2.3.zip` 392 364 байта, SHA-256 `d9143888…a52b7ec`.

## Открытые срезы (база, 42b, 43b, 44, 45)

```sh
/tmp/venv_pin/bin/python -m tools.rule45 dry --out out/rule45
```

Пишет `out/rule45_open.json` (копия в отчёте — `evidence/open_baselines_45.json`). Строки 45 на открытых
срезах совпадают со строками 44:

- val: покрытие 0,6346 (33/22/16), 1:1 0,6346, строгий IoU 0,5192, токены 0,6503/0,2145
  (1088/739/431/2706), ответы 0,7216/0,1538 (35/16/11/88);
- gold_v3 551: покрытие 0,5400 (145/179/68), 1:1 0,5263, строгий IoU 0,4586, токены 0,5823/0,3674
  (5093/4901/2405/8437), ответы 0,6695/0,3230 (156/115/39/241);
- база / 42b / 43b — как в `docs/reports/release44/REPRODUCE.md`.

## Единственный замер отложенной части

```sh
/tmp/venv_pin/bin/python -m tools.rule45 once --out out/rule45
```

Пишет `out/rule45_once.json` (копия — `evidence/rule45_once.json`), только счётчики. Ожидается (строки
45 совпадают со строками 44):

- база: покрытие 0,3950 (95/138/153), 1:1 0,3254, строгий 0,2386, токены 0,4166/0,3547
  (2536/3513/3590/6392), ответы 0,6163/0,4541 (106/94/38/113);
- 43b: покрытие 0,4367 (100/110/148), 1:1 0,3616 (79/110/169), строгий 0,2563 (56/133/192), токены
  0,4522/0,3754 (2876/3718/3250/6187), ответы 0,6316/0,3720 (102/77/42/130);
- **45**: покрытие 0,4515 (107/119/141), 1:1 0,3797 (86/119/162), строгий 0,2781 (63/142/185), токены
  0,4663/0,3811 (3010/3775/3116/6130), ответы 0,6316/0,3720 (102/77/42/130); вердикт: строка «Ответы»
  остаётся закрытой (F1 ≥ 0,50 и FPR ≤ 0,40), «Фрагменты» и «Токены» — нет, закрывающая строка не
  пишется.

Провенанс: `source_blob f6a99da1…`, `held_sha256 27be1f7e…` (2 394 677 байт), совпадает с
`data/frozen_manifest.json`.

## Тесты и целостность

```sh
/tmp/venv_pin/bin/python -m pytest tests/test_rule45.py tests/test_rule44.py tests/test_rule43b.py tests/test_rule42b.py tests/test_rule42.py tests/test_rule39.py tests/test_package.py -q
git status --short   # новые файлы серии 45: tools/rule45.py, tests/test_rule45.py, docs/reports/release45/
sha256sum docs/reports/release45/evidence/*.json
```

Ожидается 40 passed (9 из них — `tests/test_rule45.py`); `tools/rule42.py`, `tools/rule42b.py`,
`tools/rule43b.py`, `tools/rule44.py`, `spanver/`, `data/` без изменений.

## Лаборатория отбора (`out/lab45/`, git-игнорируется)

Скрипты требуют `sys.path` на `out/lab45` и корень репозитория; запускать из корня. Порядок:

```sh
cd /home/user/Smarty_Chumkov
export PYTHONHASHSEED=0 OPENBLAS_CORETYPE=Haswell OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/tmp/venv_pin/bin/python
$PY out/lab45/build45.py           # кэш строк cache_val.jsonl / cache_g3.jsonl (продукт + wu + предложения + клаузы)
$PY out/lab45/prep45.py            # сторона «добавить» 43b для непомеченных пар -> add_side.json
$PY out/lab45/check_base.py        # база 0.2.3 на открытых срезах: val 0,5932, g3 0,5000
$PY out/lab45/check_folds.py       # GroupKFold(5) doc-изоляция; partial 62 пары/80 спанов, multi 12/30
$PY out/lab45/folds45.py           # то же + распределение подвыборок по фолдам
$PY out/lab45/refine45.py          # официальный отбор: грубая сетка 1140 -> уточнение 51 -> chosen -> refine45.json
$PY out/lab45/clause_trig45.py     # гипотеза clause_trig (360) -> clause_trig45.json
$PY out/lab45/build_diag45.py      # сборка evidence/diagnostics_open.json (до замера отложенной части)
```

Ключевые ожидаемые числа: грубая сетка 1140 → 38 проходят ограничения → 38 проходят фолды; уточнение
51 → 29; выбранная конфигурация `{variant: nonov, max_spans: 1, t_loc: 0.805, t_cl: null}` с главным
критерием +0,055580 (partial +0,062264, multi +0,055580), дельтами фолдов partial
`[0; 0,001898; 0,091667; 0,046798; 0,153846]` и multi `[0; 0; 0; 0; 0,136223]`, глобальным запасом
+0,040037, D1 — 5/5. `build45.py` даёт 0 расхождений `wu` с `tools.rule42.unsupported_share` на 150+551;
`check_base.py` — val 0,5932 (35/34/14), g3 0,5000 (143/216/70); `check_folds.py` — 62 пары/80 спанов и
12 пар/30 спанов. Отказы: `clause_only` — 0 из 30 проходят ограничения (лучший `t_cl = 0,85`: g3 покрытие
0,5027, val 0,5893); `nonov` с `t_cl ≠ None` — 0; `replace` — 0 из 360; `nonov_greedy` — 12 из 360, лучший
главный критерий +0,028369; `clause_trig` — 13 из 360 с `t_cl = None`, 0 с `t_cl ≠ None`; `max_spans`
2–3 — 1 пара g3 (`rusci000075`) с 2+ прошедшими предложениями при `t_loc = 0,825`.

## Примечания

- `evidence/diagnostics_open.json` собирается из `out/lab45/{refine45,clause_trig45}.json` и
  `out/rule45_open.json`; `out/rule45_once.json` копируется в `evidence/` после `once`.
- В `diagnostics_open.json` поля `chosen` (включая `identical_to_wave44_on_open`), `grids`, `rejected`
  (в т. ч. `clause_to_sentence`), `funnel`, `selection_rule`, `open_slices`, `held_measurement`;
  `held_not_measured: true` — диагностика собрана до замера отложенной части.
